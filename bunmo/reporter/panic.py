import typing
from dataclasses import dataclass
from enum import Enum


class PanicRegistry(Enum):
    UNKNOWN_TOKEN = 1
    BAD_FUNCTION_NAME = 2
    EXPECTED_VALUE = 3
    UNKNOWN_VARIABLE = 4
    NON_MUTABLE_VARIABLE = 5
    NON_VALID_TYPE = 6
    FUNCTION_ALREADY_EXISTS = 7
    VARIABLE_ALREADY_EXISTS = 8
    EXPECTED_TYPEOF = 9
    NO_VALUE_AFTER_KEY = 10
    INVALID_KEY = 11
    BAD_SYNTAX = 12
    EXPECTED_CALL_ARGUMENTS = 13


@dataclass
class PanicState:
    lineno: int
    colno: typing.Tuple[int, int]
    msg: str
    err: PanicRegistry


__all__ = ["PanicRegistry", "PanicState"]
