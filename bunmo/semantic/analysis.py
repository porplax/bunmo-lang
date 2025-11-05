from typing import Any
from . import symbol as hir
from ..ast.visitor import ASTVisitor
from ..ast import node
from ..reporter import stack
from ..reporter.panic import PanicRegistry, PanicState
import llvmlite.ir as ll


def llvm_type_conversion(typ: str) -> ll.Type:
    # TODO: implement subtyping...
    # TODO: implement a type system to make management of types easier and in one place.
    match typ:
        case "int":
            return ll.IntType(32)
        case "string":
            return ll.IntType(8).as_pointer()
        case "float":
            return ll.DoubleType()
    raise NotImplementedError(typ)


def binary_type_inference(lhs: hir.HIRExpr, rhs: hir.HIRExpr):
    def get_name(t: hir.HIRExpr):
        for name, llvm_t in hir.TYPE_MAPPING.items():
            if t.ir_type == llvm_t:
                return name
        raise Exception(f"unknown type: {t.ir_type}")

    a = get_name(lhs)
    b = get_name(rhs)

    higher = max(a, b, key=lambda x: hir.TYPE_HIERARCHY.index(x))
    return hir.TYPE_MAPPING[higher]


class HIRTransformer(ASTVisitor):
    def __init__(self, reporter_stack: stack.ErrorStack) -> None:
        super().__init__()
        self.sym_table: hir.SymbolTable = hir.SymbolTable(
            parent=hir.SymbolTable(
                parent=None,
                name="reserved",
                attribute_table={
                    "int": hir.SymbolAttribute(
                        "int", [], ll.IntType(32), ll.IntType(32), None, False
                    ),
                    "float": hir.SymbolAttribute(
                        "float", [], ll.DoubleType(), ll.DoubleType(), None, False
                    ),
                    "printf": hir.SymbolAttribute(
                        "printf", [], ll.IntType(32), None, None, False
                    )
                },
            ),
            name="globals",
        )
        self._cursor: hir.SymbolTable = hir.SymbolTable(parent=None)
        self.reporter: stack.ErrorStack = reporter_stack

    def __call__(self, ast: node.ProgramAST) -> tuple[hir.HIRProgram, hir.SymbolTable]:
        program: hir.HIRProgram = self.visit_program(ast)
        return program, self.sym_table

    def visit_program(self, node: node.ProgramAST) -> hir.HIRProgram:
        self.sym_table = hir.SymbolTable(parent=self.sym_table, name="main")
        self._cursor = self.sym_table
        expr = hir.HIRProgram(ll.IntType(32))
        for child in node:
            expr.entry(child.accept(self))
        return expr

    def visit_function(self, node: node.FunctionAST) -> hir.HIRFunction:
        prev_table = self._cursor
        self.sym_table = hir.SymbolTable(parent=self.sym_table, name=node.name)
        _globals = self.sym_table.find_table("globals")
        assert _globals

        if _globals.contains(node.name):
            self.reporter.critcal(
                PanicState(
                    lineno=node.name_ast._token.lineno,
                    colno=(-1, -1),
                    msg=f"{node.name} is redefined here...",
                    err=PanicRegistry.FUNCTION_ALREADY_EXISTS,
                )
            )

        self._cursor = self.sym_table

        parameters = []
        for param in node.parameters:
            parameters.append(param.accept(self))
        ir_type = node.typeof.accept(self)
        _globals.install(
            node.name,
            hir.SymbolAttribute(
                name=node.name,
                param=[self.sym_table.lookup(x.name) for x in node.parameters],
                data_type=ir_type,
                return_type=ir_type,
                location=None,
                mutable=False,
            ),
        )
        expr = hir.HIRFunction(
            name=node.name,
            ir_type=ir_type,
            parameters=parameters,
            symbol=_globals.lookup(node.name),
        )
        for child in node.children:
            expr.entry(child.accept(self))

        self._cursor = prev_table
        return expr

    def visit_function_param(self, node: node.FunctionParameterAST) -> hir.HIRFunctionParameter:
        ir_type = node.typeof.accept(self)
        self.sym_table.install(
            node.name,
            hir.SymbolAttribute(
                name=node.name,
                param=[],
                data_type=ir_type,
                return_type=None,
                location=None,
                mutable=False,
            ),
        )
        return hir.HIRFunctionParameter(
            name=node.name, ir_type=ir_type, symbol=self.sym_table.lookup(node.name)
        )

    def visit_call(self, node: node.CallAST) -> Any:
        if not self.sym_table.contains(node.name):
            raise NotImplementedError('add err: call not found...')
        sym = self.sym_table.lookup(node.name)
        assert(sym.data_type)
        child = None
        if node.child:
            child = node.child.accept(self)
        return hir.HIRCall(node.name, sym.data_type, [x.accept(self) for x in node.arguments], child)
    
    def visit_call_argument(self, node: node.CallArgumentAST) -> Any:
        val = node.val.accept(self)
        assert(val)
        key = None
        if node.key:
            key = node.key.value
        return hir.HIRCallArgument(value=val, ir_type=val.ir_type, key=key)
    
    def visit_return(self, node: node.ReturnAST) -> hir.HIRReturn:
        _globals = self.sym_table.find_table("globals")
        assert _globals
        sym = _globals.lookup(self.sym_table.name)
        assert sym.data_type
        assert node.value
        return hir.HIRReturn(value=node.value.accept(self), ir_type=sym.data_type)

    def visit_variable_declaration(self, node: node.VariableDeclarationAST) -> hir.HIRVarDecl:
        if self._cursor.contains(node.name):
            self.reporter.critcal(
                PanicState(
                    lineno=node.name_ast._token.lineno,
                    colno=(-1, -1),
                    msg=f"{node.name} is redefined here...",
                    err=PanicRegistry.VARIABLE_ALREADY_EXISTS,
                )
            )
        self.sym_table.install(
            node.name,
            hir.SymbolAttribute(
                node.name, [], node.typeof.accept(self), None, None, node.mutable
            ),
        )

        var_ir_type: ll.Type = node.typeof.accept(self)
        val: hir.HIRExpr = node.init.accept(self)
        
        if val.ir_type != var_ir_type and not var_ir_type.as_pointer() != val.ir_type:
            raise Exception(
                f"{val.ir_type} does not match {node.name}'s type: {var_ir_type}"
            )

        return hir.HIRVarDecl(
            name=node.name,
            value=node.init.accept(self),
            ir_type=node.typeof.accept(self),
        )

    def visit_variable_assignment(self, 
                                  node: node.VariableAssignmentAST) -> hir.HIRVarAssign:
        sym = self._cursor.lookup(node.name)
        if not sym:
            self.reporter.critcal(
                PanicState(
                    lineno=node.name_ast._token.lineno,
                    colno=(-1, -1),
                    msg=f"{node.name} is not defined...did you define it somewhere else? or did you meant to declare it first?",
                    err=PanicRegistry.UNKNOWN_VARIABLE,
                )
            )
            return
        if not sym.mutable:
            self.reporter.panic(
                PanicState(
                    lineno=node.name_ast._token.lineno,
                    colno=(-1, -1),
                    msg=f"{node.name} is not mutable.",
                    err=PanicRegistry.NON_MUTABLE_VARIABLE,
                )
            )
        if not sym.data_type:
            self.reporter.critcal(
                PanicState(
                    lineno=node.name_ast._token.lineno,
                    colno=(-1, -1),
                    msg=f"{node.name} does not have a valid data type...",
                    err=PanicRegistry.NON_VALID_TYPE,
                )
            )
            return
        return hir.HIRVarAssign(
            name=node.name,
            value=node.val.accept(self),
            ir_type=sym.data_type,
            symbol=sym,
        )

    def visit_path(self, node: node.PathAST) -> ll.Type:
        return llvm_type_conversion(node.identifier.value)

    def visit_addition_op(self, node: node.AdditionOpAST) -> hir.HIRBinaryOp:
        lhs = node.lhs.accept(self)
        rhs = node.rhs.accept(self)
        return hir.HIRBinaryOp(
            op="+", lhs=lhs, rhs=rhs, ir_type=binary_type_inference(lhs, rhs)
        )

    def visit_subtraction_op(self, node: node.SubtractionOpAST) -> hir.HIRBinaryOp:
        lhs = node.lhs.accept(self)
        rhs = node.rhs.accept(self)
        return hir.HIRBinaryOp(
            op="-", lhs=lhs, rhs=rhs, ir_type=binary_type_inference(lhs, rhs)
        )

    def visit_mulpultication_op(self, node: node.MulpulticationOpAST) -> hir.HIRBinaryOp:
        lhs = node.lhs.accept(self)
        rhs = node.rhs.accept(self)
        return hir.HIRBinaryOp(
            op="*", lhs=lhs, rhs=rhs, ir_type=binary_type_inference(lhs, rhs)
        )

    def visit_division_op(self, node: node.DivisionOpAST) -> hir.HIRBinaryOp:
        lhs = node.lhs.accept(self)
        rhs = node.rhs.accept(self)
        return hir.HIRBinaryOp(op="/", lhs=lhs, rhs=rhs, ir_type=ll.DoubleType())

    def visit_identifier(self, node: node.IdentifierAST) -> hir.HIRVarRef | None:
        if not self.sym_table.contains(node.value):
            self.reporter.critcal(
                PanicState(
                    node._token.lineno,
                    (-1, -1),
                    f'"{node.value}" is undefined.',
                    PanicRegistry.UNKNOWN_VARIABLE
                )
            )
            return
        sym = self.sym_table.lookup(node.value)
        assert sym.data_type
        return hir.HIRVarRef(name=node.value, ir_type=sym.data_type, symbol=sym)

    def visit_number(self, node: node.NumericLiteralAST) -> hir.HIRConst:
        return hir.HIRConst(value=node.value, ir_type=ll.IntType(32))

    def visit_float(self, node: node.FloatLiteralAST) -> hir.HIRConst:
        return hir.HIRConst(value=node.value, ir_type=ll.DoubleType())
    
    def visit_string(self, node: node.StringLiteralAST) -> Any:
        return hir.HIRConst(value=node.value, ir_type=ll.IntType(8))
