import typing
from abc import ABC, abstractmethod
from dataclasses import dataclass
import llvmlite.ir as ll

TYPE_HIERARCHY = ["int", "float"]
TYPE_MAPPING = {"int": ll.IntType(32), "float": ll.DoubleType()}


@dataclass
class SymbolAttribute:
    name: str
    param: typing.List
    data_type: ll.Type | None
    return_type: ll.Type | None
    location: ll.AllocaInstr | ll.LoadInstr | ll.Argument | ll.Function | None
    mutable: bool


class SymbolTable:
    def __init__(self,
                 parent,
                 name: str = "",
                 attribute_table: dict[str, SymbolAttribute] = {}) -> None:
        self.name: str = name
        self.parent: SymbolTable | None = parent
        self.attribute_table: dict[str, SymbolAttribute] = attribute_table

    def __str__(self) -> str:
        return f"SymbolTable\
            (\nname={self.name}, \nparent={self.parent}),\
            \nattributes={self.attribute_table}"

    def __repr__(self) -> str:
        return str(self)

    def _non_recursive_contain(self, name: str) -> bool:
        return name in list(self.attribute_table)

    def install(self, name: str, attr: SymbolAttribute):
        self.attribute_table[name] = attr

    def lookup(self, name: str) -> SymbolAttribute:
        if not self._non_recursive_contain(name):
            if self.parent:
                return self.parent.lookup(name)
            else:
                raise KeyError(name)
        return self.attribute_table[name]

    def contains(self, name: str) -> bool:
        cond = name in list(self.attribute_table)
        if not cond:
            if self.parent:
                cond = self.parent.contains(name)
        return cond

    def find_table(self, name: str):
        if self.name == name:
            return self
        else:
            if self.parent:
                return self.parent.find_table(name)


class HIRVisitor(ABC):
    @abstractmethod
    def visit_program(self, node) -> typing.Any:
        pass

    @abstractmethod
    def visit_const(self, node) -> typing.Any:
        pass

    @abstractmethod
    def visit_var_decl(self, node) -> typing.Any:
        pass

    @abstractmethod
    def visit_var_assign(self, node) -> typing.Any:
        pass

    @abstractmethod
    def visit_var_ref(self, node) -> typing.Any:
        pass

    @abstractmethod
    def visit_binary_op(self, node) -> typing.Any:
        pass

    @abstractmethod
    def visit_function_parameter(self, node) -> typing.Any:
        pass

    @abstractmethod
    def visit_function(self, node) -> typing.Any:
        pass

    @abstractmethod
    def visit_call_argument(self, node) -> typing.Any:
        pass

    @abstractmethod
    def visit_call(self, node) -> typing.Any:
        pass

    @abstractmethod
    def visit_return(self, node) -> typing.Any:
        pass


class HIRExpr(ABC):
    def __init__(self,
                 ir_type: ll.Type) -> None:
        super().__init__()
        self.ir_type: ll.Type = ir_type

    @abstractmethod
    def accept(self, visitor: HIRVisitor):
        pass


class HIRBlock(HIRExpr):
    def __init__(self,
                 ir_type: ll.Type) -> None:
        super().__init__(ir_type)
        self.entries: typing.List[HIRExpr] = []

    def entry(self, expr: HIRExpr):
        self.entries.append(expr)


class HIRProgram(HIRBlock):
    def __init__(self,
                 ir_type: ll.Type) -> None:
        super().__init__(ir_type)

    def accept(self, visitor: HIRVisitor):
        return visitor.visit_program(self)


class HIRConst(HIRExpr):
    def __init__(self,
                 value: typing.Any,
                 ir_type: ll.Type) -> None:
        super().__init__(ir_type)
        self.value: typing.Any = value

    def accept(self, visitor: HIRVisitor):
        return visitor.visit_const(self)


class HIRVarDecl(HIRExpr):
    def __init__(self,
                 name: str,
                 value: HIRExpr,
                 ir_type: ll.Type) -> None:
        super().__init__(ir_type)
        self.name: str = name
        self.value: HIRExpr = value

    def accept(self, visitor: HIRVisitor):
        return visitor.visit_var_decl(self)


class HIRVarAssign(HIRExpr):
    def __init__(self,
                 name: str,
                 value: HIRExpr,
                 ir_type: ll.Type,
                 symbol: SymbolAttribute) -> None:
        super().__init__(ir_type)
        self.name: str = name
        self.value: HIRExpr = value
        self.symbol: SymbolAttribute = symbol

    def accept(self, visitor: HIRVisitor):
        return visitor.visit_var_assign(self)


class HIRVarRef(HIRExpr):
    def __init__(self,
                 name: str,
                 ir_type: ll.Type,
                 symbol: SymbolAttribute) -> None:
        super().__init__(ir_type)
        self.name: str = name
        self.symbol: SymbolAttribute = symbol

    def accept(self, visitor: HIRVisitor):
        return visitor.visit_var_ref(self)


class HIRBinaryOp(HIRExpr):
    def __init__(self,
                 op: str,
                 lhs: HIRExpr,
                 rhs: HIRExpr,
                 ir_type: ll.Type) -> None:
        super().__init__(ir_type)
        self.op: str = op
        self.lhs: HIRExpr = lhs
        self.rhs: HIRExpr = rhs

    def accept(self, visitor: HIRVisitor):
        return visitor.visit_binary_op(self)


class HIRFunctionParameter(HIRExpr):
    def __init__(self,
                 name: str,
                 ir_type: ll.Type,
                 symbol: SymbolAttribute) -> None:
        super().__init__(ir_type)
        self.name: str = name
        self.symbol: SymbolAttribute = symbol

    def accept(self, visitor: HIRVisitor):
        return visitor.visit_function_parameter(self)


class HIRFunction(HIRBlock):
    def __init__(
        self,
        name: str,
        ir_type: ll.Type,
        parameters: list[HIRFunctionParameter],
        symbol: SymbolAttribute,
    ) -> None:
        super().__init__(ir_type)
        self.name: str = name
        self.parameters: list[HIRFunctionParameter] = parameters
        self.symbol: SymbolAttribute = symbol

    def accept(self, visitor: HIRVisitor):
        return visitor.visit_function(self)


class HIRCallArgument(HIRExpr):
    def __init__(self,
                 value: HIRExpr,
                 ir_type: ll.Type,
                 key: str | None = None) -> None:
        super().__init__(ir_type)
        self.value: HIRExpr = value
        self.key: str | None = key

    def accept(self, visitor: HIRVisitor):
        return visitor.visit_call_argument(self)


class HIRCall(HIRExpr):
    def __init__(self,
                 name: str,
                 ir_type: ll.Type,
                 arguments: list,
                 child: HIRExpr | None = None) -> None:
        super().__init__(ir_type)
        self.name: str = name
        self.arguments = arguments
        self.child: HIRExpr | None = child

    def accept(self, visitor: HIRVisitor):
        return visitor.visit_call(self)


class HIRReturn(HIRConst):
    def __init__(self,
                 value: typing.Any,
                 ir_type: ll.Type) -> None:
        super().__init__(value, ir_type)

    def accept(self, visitor: HIRVisitor):
        return visitor.visit_return(self)


__all__ = [
    "HIRVisitor",
    "HIRExpr",
    "HIRBlock",
    "HIRConst",
    "HIRProgram",
    "HIRVarDecl",
    "HIRVarAssign",
    "HIRVarRef",
    "HIRBinaryOp",
    "HIRFunctionParameter",
    "HIRFunction",
    "HIRCall",
    "HIRCallArgument",
    "HIRReturn",
    "TYPE_MAPPING",
    "TYPE_HIERARCHY",
    "SymbolTable",
    "SymbolAttribute",
]
