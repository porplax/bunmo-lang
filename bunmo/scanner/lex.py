from typing import Iterator
from .token import Token, TokenKind, TokenStack, TokenStringBuilder
from .character import Character, CharacterKind, string_to_characters
from ..reporter import stack


def lex_program(program: str, reporter_stack: stack.ErrorStack) -> TokenStack:
    tokens: TokenStack = TokenStack(program)
    lineno: int = 1
    builder: TokenStringBuilder = TokenStringBuilder("")
    for line in program.splitlines():
        char_iter: Iterator[Character] = iter(string_to_characters(line))
        while True:
            char = next(char_iter, None)
            if char is None:
                if builder:
                    tokens.push(builder.flush(lineno))
                break

            match char.kind:
                case CharacterKind.STRING:
                    builder.add(char)
                    char = next(char_iter, None)
                    while True:
                        if not char:
                            break
                        if char.kind == CharacterKind.STRING:
                            builder.add(char)
                            break
                        builder.add(char)
                        char = next(char_iter, None)
                    tokens.push(builder.flush(lineno))
                case CharacterKind.DELIMITER:
                    if builder:
                        tokens.push(builder.flush(lineno))
                    tokens.push(
                        Token(
                            char.value,
                            TokenKind.from_str(char.value),
                            lineno,
                            (char.column, char.column),
                        )
                    )
                case CharacterKind.ANY:
                    builder.add(char)
                case CharacterKind.SPACE:
                    if builder:
                        tokens.push(builder.flush(lineno))
        tokens.push(Token("", TokenKind.EOF, lineno, (-1, -1)))
        lineno += 1

    return tokens
