import typing
from dataclasses import dataclass
from enum import Enum

class WarningRegistry(Enum):
    UNUSED_VARIABLE = 1
    
@dataclass
class WarningState:
    lineno: int
    colno: typing.Tuple[int, int]
    msg: str
    warning: WarningRegistry
    
__all__ = [
    'WarningRegistry',
    'WarningState'
]