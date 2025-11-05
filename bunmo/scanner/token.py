import re
from collections import UserString
from enum import Enum
from dataclasses import dataclass

from .character import Character


class TokenKind(Enum):
    MUTABLE = r"mut"

    RETURN = r"return"
    FUNCTION = r"func"
    END = r"end"

    STRING = r"'"
    STRING_LITERAL = r"'.*'"

    DOT = r'\.'
    AT_SIGN = r"@"
    COMMA = r","
    LBRACKET = r"\["
    RBRACKET = r"\]"
    LPAREN = r"\("
    RPAREN = r"\)"

    EQUALS = r"="
    PLUS = r"\+"
    TIMES = r"\*"
    MINUS = r"-"
    DIVIDE = r"/"
    REAL = r"-?\d*\.\d+"
    NUMBER = r"-?\d+"
    IDENTIFIER = r"\w+"

    NULL = r".+"
    EOF = r""

    @staticmethod
    def from_str(s: str):
        for t in TokenKind:
            if re.fullmatch(t.value, s):
                return t
        return TokenKind.NULL


@dataclass
class Token:
    value: str
    kind: TokenKind
    lineno: int
    column: tuple[int, int]

    def __eq__(self, other: object) -> bool:
        if isinstance(other, TokenKind):
            return self.kind == other
        if isinstance(other, list):
            return self.kind in other
        return False


class TokenStringBuilder(UserString):
    def __init__(self, seq: object) -> None:
        super().__init__(seq)
        self._start_col: int = -1
        self._last_char = None

    def add(self, char: Character):
        if self._start_col == -1:
            self._start_col = char.column
        self.data += char.value
        self._last_char = char

    def flush(self, lineno: int) -> Token:
        end_col = 0
        if self._last_char:
            end_col = self._last_char.column
        start_col = self._start_col
        val = self.data
        self.data = ""
        self._start_col = -1
        self._last_char = None
        return\
            Token(val, TokenKind.from_str(val), lineno, (start_col, end_col))


class TokenStack:
    def __init__(self, program: str) -> None:
        self.program: str = program
        self.data: list[Token] = []
        self._idx: int = 0

    def __str__(self) -> str:
        return str(self.data)

    def __repr__(self) -> str:
        return str(self)

    def __getitem__(self, i: int) -> Token:
        return self.data[i]

    def __iter__(self):
        yield from self.data

    def newline(self, s: str):
        self.program += s + "\n"

    def push(self, t: Token):
        self.data.append(t)

    def out_of_range(self) -> bool:
        return self._idx >= len(self.data) - 1

    def peek(self) -> Token:
        if self._idx < len(self.data):
            return self.data[self._idx]
        return Token("", TokenKind.EOF, 0, (-1, -1))

    def next(self, step: int = 1):
        self._idx += step
        return self.peek()

    def eat(self):
        token = self.peek()
        self.next()
        return token

    def lookahead(self, steps: int = 1):
        index = self._idx + steps
        if index < len(self.data):
            return self.data[index]
        return Token("", TokenKind.EOF, 0, (-1, -1))
