import re
from enum import Enum
from dataclasses import dataclass


class CharacterKind(Enum):
    STRING = r"'"
    DELIMITER = r"-|\+|\*|/|\(|\)|\[|\]|,|@|\."
    SPACE = r"\t|\s|\n"
    ANY = r".+"

    @staticmethod
    def from_str(s: str):
        for t in CharacterKind:
            if re.fullmatch(t.value, s):
                return t
        return CharacterKind.ANY


@dataclass
class Character:
    value: str
    kind: CharacterKind
    column: int


def string_to_characters(program: str) -> list[Character]:
    return [
        Character(char, CharacterKind.from_str(char), column)
        for column, char in enumerate(list(program))
    ]
