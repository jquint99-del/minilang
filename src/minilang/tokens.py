"""Token types and the Token value object.

A token is the smallest meaningful unit of source code — a number, a string, an
identifier, a keyword, an operator, or punctuation. The lexer turns raw source
text into a list of these; the parser consumes them.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    # literals
    NUMBER = auto()
    STRING = auto()
    IDENT = auto()

    # keywords
    LET = auto()
    PRINT = auto()
    IF = auto()
    ELSE = auto()
    WHILE = auto()
    FN = auto()
    RETURN = auto()
    TRUE = auto()
    FALSE = auto()
    NIL = auto()
    AND = auto()
    OR = auto()
    NOT = auto()

    # operators (one or two characters)
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    EQUAL = auto()  # =
    EQUAL_EQUAL = auto()  # ==
    BANG_EQUAL = auto()  # !=
    LESS = auto()  # <
    LESS_EQUAL = auto()  # <=
    GREATER = auto()  # >
    GREATER_EQUAL = auto()  # >=

    # punctuation
    LPAREN = auto()
    RPAREN = auto()
    LBRACE = auto()
    RBRACE = auto()
    COMMA = auto()
    SEMICOLON = auto()

    # end of input
    EOF = auto()


# Reserved words that the lexer recognises as keywords rather than identifiers.
KEYWORDS: dict[str, TokenType] = {
    "let": TokenType.LET,
    "print": TokenType.PRINT,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "fn": TokenType.FN,
    "return": TokenType.RETURN,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
    "nil": TokenType.NIL,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
}


@dataclass(frozen=True)
class Token:
    """A single token: its type, the exact source text, the line, and (for
    number/string literals) the parsed value."""

    type: TokenType
    lexeme: str
    line: int
    literal: float | str | None = None
