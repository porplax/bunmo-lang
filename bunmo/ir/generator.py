from typing import Any
from ..semantic import symbol as hir
import llvmlite.ir as ll
import llvmlite.binding as llvm


class IRGenerator(hir.HIRVisitor):
    def __init__(self, table: hir.SymbolTable, name: str = "") -> None:
        super().__init__()
        llvm.initialize_native_target()
        llvm.initialize_native_asmprinter()

        self.table: hir.SymbolTable = table
        self._cursor: hir.SymbolTable = table
        self.name: str = name

        self.module: ll.Module = ll.Module(name=name)
        self.builder: ll.IRBuilder = ll.IRBuilder()
        self.module.triple = llvm.Target.from_default_triple().triple
        
        self._str_cont: int = 0

    def __call__(self, hir: hir.HIRProgram) -> ll.Module:
        self.visit_program(hir)
        return self.module

    def visit_program(self, node: hir.HIRProgram) -> Any:
        sym = self.table.find_table("main")
        if sym:
            self._cursor = sym
        func = ll.Function(
            self.module,
            ll.FunctionType(node.ir_type, []),
            name="main")

        bb_entry = func.append_basic_block(name="entry")
        self.builder.position_at_end(bb_entry)
        for child in node.entries:
            child.accept(self)
        self.builder.ret(ll.Constant(typ=node.ir_type, constant=0))
        return

    def visit_function(self, node: hir.HIRFunction) -> Any:
        prev_sym = self._cursor
        sym = self.table.find_table(node.name)
        if sym:
            self._cursor = sym
        _globals = self.table.find_table("globals")
        assert _globals
        sym = _globals.lookup(node.name)
        func = ll.Function(
            self.module, ll.FunctionType(node.ir_type, []), name=node.name
        )
        sym.location = func
        arguments = []
        for arg in node.parameters:
            ll_arg = ll.Argument(parent=func, typ=arg.ir_type, name=arg.name)
            self._cursor.lookup(arg.name).location = ll_arg
            arguments.append(ll_arg)

        func.args = tuple(arguments)

        prev_block = self.builder.block

        bb_entry = func.append_basic_block(name="entry")
        self.builder.position_at_end(bb_entry)
        for child in node.entries:
            child.accept(self)
        self.builder.position_at_end(prev_block)
        self._cursor = prev_sym
        return super().visit_function(node)

    def visit_function_parameter(self, node: hir.HIRFunctionParameter) -> Any:
        return node

    def visit_call(self, node: hir.HIRCall) -> Any:
        # todo: implement calls with attributes!
        sym = self.table.lookup(node.name)
        return self.builder.call(
            sym.location, [x.accept(self) for x in node.arguments])

    def visit_call_argument(self, node: hir.HIRCallArgument) -> Any:
        # todo: implement key arguments.
        return node.value.accept(self)

    def visit_return(self, node: hir.HIRReturn) -> Any:
        if node.ir_type == ll.VoidType():
            return self.builder.ret_void()
        return self.builder.ret(node.value.accept(self))

    def visit_var_decl(self, node: hir.HIRVarDecl) -> ll.AllocaInstr:
        sym = self._cursor.lookup(node.name)
        assert sym
        variable = self.builder.alloca(typ=node.ir_type, name=node.name)
        sym.location = variable
        val = node.value.accept(self)
        self.builder.store(val, variable)
        return variable

    def visit_var_assign(self, node: hir.HIRVarAssign) -> ll.StoreInstr:
        sym = self._cursor.lookup(node.name)
        node.symbol = sym
        val = node.value.accept(self)
        variable = self.builder.store(val, node.symbol.location)
        return variable

    def visit_var_ref(self, node: hir.HIRVarRef) -> Any:
        sym = self._cursor.lookup(node.name)
        node.symbol = sym
        if isinstance(node.symbol.location, ll.Argument):
            return node.symbol.location
        return self.builder.load(node.symbol.location)

    def visit_binary_op(self, node: hir.HIRBinaryOp) -> Any:
        lhs = node.lhs.accept(self)
        rhs = node.rhs.accept(self)
        if node.op == "+":
            match node.ir_type:
                case ll.DoubleType():
                    return self.builder.fadd(lhs, rhs)
                case _:
                    return self.builder.add(lhs, rhs)
        if node.op == "-":
            match node.ir_type:
                case ll.DoubleType():
                    return self.builder.fsub(lhs, rhs)
                case _:
                    return self.builder.sub(lhs, rhs)
        if node.op == "*":
            match node.ir_type:
                case ll.DoubleType():
                    return self.builder.fmul(lhs, rhs)
                case _:
                    return self.builder.mul(lhs, rhs)
        if node.op == "/":
            match node.ir_type:
                case ll.DoubleType():
                    return self.builder.fdiv(lhs, rhs)
                case _:
                    return self.builder.sdiv(lhs, rhs)
        return super().visit_binary_op(node)

    def visit_const(self, node: hir.HIRConst) -> ll.Constant | ll.GEPInstr:
        if node.ir_type == ll.IntType(8):
            return self._handle_string_const(node)
        return ll.Constant(typ=node.ir_type, constant=node.value)

    #######################
    # Helper functions
    #######################
    
    def _handle_string_const(self, node: hir.HIRConst) -> ll.GEPInstr:
        string_val = node.value[1:-1] + '\n\00'
        string_len = len(string_val)
        string_type = ll.ArrayType(node.ir_type, string_len)
        
        global_str = ll.GlobalVariable(self.module, string_type, name=self._get_global_str_name())
        global_str.linkage = 'internal'
        global_str.global_constant = True
        global_str.unnamed_addr = True
        global_str.initializer = ll.Constant(string_type, bytearray(string_val.encode("utf8"))) # type: ignore
        
        return self.builder.gep(
            global_str, 
            [ll.Constant(ll.IntType(32), 0), ll.Constant(ll.IntType(32), 0)])
    
    def _get_global_str_name(self) -> str:
        self._str_cont += 1
        return f'.str!{self._str_cont}'


__all__ = ["IRGenerator"]
