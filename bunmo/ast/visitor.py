from typing import Any
from abc import ABC, abstractmethod


class ASTVisitor(ABC):
    @abstractmethod
    def visit_program(self, node) -> Any:
        pass

    @abstractmethod
    def visit_variable_declaration(self, node) -> Any:
        pass

    @abstractmethod
    def visit_variable_assignment(self, node) -> Any:
        pass

    @abstractmethod
    def visit_path(self, node) -> Any:
        pass

    @abstractmethod
    def visit_addition_op(self, node) -> Any:
        pass

    @abstractmethod
    def visit_subtraction_op(self, node) -> Any:
        pass

    @abstractmethod
    def visit_mulpultication_op(self, node) -> Any:
        pass

    @abstractmethod
    def visit_division_op(self, node) -> Any:
        pass

    @abstractmethod
    def visit_number(self, node) -> Any:
        pass

    @abstractmethod
    def visit_float(self, node) -> Any:
        pass
    
    @abstractmethod
    def visit_string(self, node) -> Any:
        pass

    @abstractmethod
    def visit_identifier(self, node) -> Any:
        pass

    @abstractmethod
    def visit_function(self, node) -> Any:
        pass

    @abstractmethod
    def visit_function_param(self, node) -> Any:
        pass
    
    @abstractmethod
    def visit_call(self, node) -> Any:
        pass
    
    @abstractmethod
    def visit_call_argument(self, node) -> Any:
        pass

    @abstractmethod
    def visit_return(self, node) -> Any:
        pass
