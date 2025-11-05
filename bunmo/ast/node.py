from typing import Any
from abc import ABC, abstractmethod

from .visitor import ASTVisitor
from ..scanner.token import Token


class ExprAST(ABC):
    def __init__(self) -> None:
        super().__init__()

    def __str__(self) -> str:
        return f"{self.__class__.__name__}()"

    def __repr__(self) -> str:
        return str(self)

    @abstractmethod
    def accept(self, visitor: ASTVisitor) -> Any:
        pass


class CodeBlockAST(ExprAST):
    def __init__(self, children: list[ExprAST]) -> None:
        super().__init__()
        self.children: list[ExprAST] = children

    def child(self, n: ExprAST):
        self.children.append(n)

    def __str__(self) -> str:
        return f"{self.__class__.__name__}(children={self.children})"

    def __repr__(self) -> str:
        return str(self)

    def __iter__(self):
        yield from self.children


class LiteralAST(ExprAST):
    def __init__(self, token: Token) -> None:
        super().__init__()
        self.value: str = token.value
        self._token: Token = token
        self.typeof: str = ""

    def __str__(self) -> str:
        return f"{self.__class__.__name__}(value={self.value})"

    def __repr__(self) -> str:
        return str(self)


class ProgramAST(CodeBlockAST):
    def __init__(self, children: list[ExprAST]) -> None:
        super().__init__(children)

    def accept(self, visitor: ASTVisitor):
        return visitor.visit_program(self)


class NumericLiteralAST(LiteralAST):
    def __init__(self, token: Token) -> None:
        super().__init__(token)
        self.typeof = "int"

    def accept(self, visitor: ASTVisitor):
        return visitor.visit_number(self)


class FloatLiteralAST(LiteralAST):
    def __init__(self, token: Token) -> None:
        super().__init__(token)
        self.typeof = "float"

    def accept(self, visitor: ASTVisitor):
        return visitor.visit_float(self)


class StringLiteralAST(LiteralAST):
    def __init__(self, token: Token) -> None:
        super().__init__(token)
        self.typeof = "string"
    
    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_string(self)


class IdentifierAST(LiteralAST):
    def __init__(self, token: Token) -> None:
        super().__init__(token)

    def accept(self, visitor: ASTVisitor):
        return visitor.visit_identifier(self)


class BinaryOpAST(ExprAST):
    def __init__(self, lhs: ExprAST | None, rhs: ExprAST | None) -> None:
        super().__init__()
        assert lhs
        assert rhs
        self.lhs: ExprAST = lhs
        self.rhs: ExprAST = rhs
        self.typeof: str = ""


class AdditionOpAST(BinaryOpAST):
    def __init__(self, lhs: ExprAST | None, rhs: ExprAST | None) -> None:
        super().__init__(lhs, rhs)

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_addition_op(self)


class SubtractionOpAST(BinaryOpAST):
    def __init__(self, lhs: ExprAST | None, rhs: ExprAST | None) -> None:
        super().__init__(lhs, rhs)

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_subtraction_op(self)


class MulpulticationOpAST(BinaryOpAST):
    def __init__(self, lhs: ExprAST | None, rhs: ExprAST | None) -> None:
        super().__init__(lhs, rhs)

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_mulpultication_op(self)


class DivisionOpAST(BinaryOpAST):
    def __init__(self, lhs: ExprAST | None, rhs: ExprAST | None) -> None:
        super().__init__(lhs, rhs)

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_division_op(self)


class PathAST(ExprAST):
    def __init__(self, identifier: IdentifierAST) -> None:
        super().__init__()
        self.identifier: IdentifierAST = identifier
        self.arguments: list[ExprAST] = []

    def __str__(self) -> str:
        return f"{self.__class__.__name__}\
(identifier={self.identifier}, arguments={self.arguments})"

    def __repr__(self) -> str:
        return str(self)

    def argument(self, a: ExprAST):
        self.arguments.append(a)

    def accept(self, visitor: ASTVisitor):
        return visitor.visit_path(self)


class VariableDeclarationAST(ExprAST):
    def __init__(
        self, name: IdentifierAST,
        typeof: PathAST,
        init: ExprAST, mutable: bool = False
    ) -> None:
        super().__init__()
        self.name = name.value
        self.name_ast = name
        self.typeof = typeof
        self.init: ExprAST = init
        self.mutable: bool = mutable

    def __str__(self) -> str:
        return f"{self.__class__.__name__}\
(name={self.name}, typeof={self.typeof},\
init={self.init}, mutable={self.mutable})"

    def __repr__(self) -> str:
        return str(self)

    def accept(self, visitor: ASTVisitor):
        return visitor.visit_variable_declaration(self)


class VariableAssignmentAST(ExprAST):
    def __init__(self, name: IdentifierAST, val: ExprAST) -> None:
        super().__init__()
        self.name = name.value
        self.name_ast = name
        self.val: ExprAST = val

    def __str__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name}, val={self.val})"

    def __repr__(self) -> str:
        return str(self)

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_variable_assignment(self)


class FunctionParameterAST(ExprAST):
    def __init__(self, name: IdentifierAST, typeof: PathAST) -> None:
        super().__init__()
        self.name = name.value
        self.name_ast = name
        self.typeof = typeof

    def __str__(self) -> str:
        return f"{self.__class__.__name__}\
(name={self.name}, typeof={self.typeof})"

    def __repr__(self) -> str:
        return str(self)

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_function_param(self)


class FunctionAST(CodeBlockAST):
    def __init__(
        self,
        name: IdentifierAST,
        typeof: PathAST,
        parameters: list[FunctionParameterAST],
    ) -> None:
        super().__init__([])
        self.name = name.value
        self.name_ast = name
        self.typeof = typeof
        self.parameters: list[FunctionParameterAST] = parameters

    def __str__(self) -> str:
        return f"{self.__class__.__name__}\
(name={self.name}, typeof={self.typeof},\
parameters={self.parameters}, body={self.children})"

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_function(self)


class CallArgumentAST(ExprAST):
    def __init__(self, val: ExprAST, key: IdentifierAST | None) -> None:
        super().__init__()
        self.val: ExprAST = val
        self.key: IdentifierAST | None = key

    def __str__(self) -> str:
        if self.key:
            return f"{self.__class__.__name__}\
(key={self.key}, value={self.val})"
        return f"{self.__class__.__name__}(value={self.val})"

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_call_argument(self)


class CallAST(ExprAST):
    def __init__(self, name: IdentifierAST,
                 arguments: list[ExprAST] = []) -> None:
        super().__init__()
        self.name: str = name.value
        self.name_ast = name
        self.child: ExprAST | None = None
        self.arguments: list[ExprAST] = arguments

    def __str__(self) -> str:
        return f"{self.__class__.__name__}\
(name={self.name}, arguments={self.arguments}, child={self.child})"

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_call(self)


class ReturnAST(ExprAST):
    def __init__(self, value: ExprAST | None) -> None:
        super().__init__()
        self.value = value

    def __str__(self) -> str:
        return f"{self.__class__.__name__}(value={self.value})"

    def __repr__(self) -> str:
        return str(self)

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_return(self)


__all__ = [
    "ExprAST",
    "CodeBlockAST",
    "LiteralAST",
    "ProgramAST",
    "NumericLiteralAST",
    "FloatLiteralAST",
    "IdentifierAST",
    "BinaryOpAST",
    "AdditionOpAST",
    "SubtractionOpAST",
    "MulpulticationOpAST",
    "DivisionOpAST",
    "PathAST",
    "VariableDeclarationAST",
    "VariableAssignmentAST",
    "FunctionParameterAST",
    "FunctionAST",
    "CallArgumentAST",
    "CallAST",
    "ReturnAST",
]
