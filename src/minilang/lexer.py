"""The lexer: turn source text into a list of tokens.

Scans the source left to right, one character at a time, grouping characters into
tokens. Whitespace and ``//`` line comments are skipped. An identifier that
matches a reserved word becomes a keyword token. The list always ends with EOF.
"""

from __future__ import annotations

from minilang.errors import LexError
from minilang.tokens import KEYWORDS, Token, TokenType

_SINGLE_CHAR = {
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    ",": TokenType.COMMA,
    ";": TokenType.SEMICOLON,
}


class Lexer:
    """Scans one source string into tokens. One instance per source."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.tokens: list[Token] = []
        self.start = 0  # index where the current token began
        self.current = 0  # index of the next character to read
        self.line = 1

    def tokenize(self) -> list[Token]:
        while not self._at_end():
            self.start = self.current
            self._scan_token()
        self.tokens.append(Token(TokenType.EOF, "", self.line))
        return self.tokens

    def _at_end(self) -> bool:
        return self.current >= len(self.source)

    def _advance(self) -> str:
        ch = self.source[self.current]
        self.current += 1
        return ch

    def _peek(self) -> str:
        return "\0" if self._at_end() else self.source[self.current]

    def _peek_next(self) -> str:
        nxt = self.current + 1
        return "\0" if nxt >= len(self.source) else self.source[nxt]

    def _match(self, expected: str) -> bool:
        if self._at_end() or self.source[self.current] != expected:
            return False
        self.current += 1
        return True

    def _add(self, token_type: TokenType, literal: float | str | None = None) -> None:
        text = self.source[self.start : self.current]
        self.tokens.append(Token(token_type, text, self.line, literal))

    def _scan_token(self) -> None:
        ch = self._advance()

        if ch in " \t\r":
            return
        if ch == "\n":
            self.line += 1
            return
        if ch == "/":
            if self._match("/"):  # a // line comment: skip to end of line
                while self._peek() != "\n" and not self._at_end():
                    self._advance()
            else:
                self._add(TokenType.SLASH)
            return
        if ch == "=":
            self._add(TokenType.EQUAL_EQUAL if self._match("=") else TokenType.EQUAL)
            return
        if ch == "!":
            if self._match("="):
                self._add(TokenType.BANG_EQUAL)
                return
            raise LexError("unexpected character '!' (did you mean '!='?)", self.line)
        if ch == "<":
            self._add(TokenType.LESS_EQUAL if self._match("=") else TokenType.LESS)
            return
        if ch == ">":
            self._add(TokenType.GREATER_EQUAL if self._match("=") else TokenType.GREATER)
            return
        if ch in _SINGLE_CHAR:
            self._add(_SINGLE_CHAR[ch])
            return
        if ch == '"':
            self._string()
            return
        if ch.isdigit():
            self._number()
            return
        if ch.isalpha() or ch == "_":
            self._identifier()
            return

        raise LexError(f"unexpected character {ch!r}", self.line)

    def _string(self) -> None:
        while self._peek() != '"' and not self._at_end():
            if self._peek() == "\n":
                self.line += 1
            self._advance()
        if self._at_end():
            raise LexError("unterminated string", self.line)
        self._advance()  # consume the closing quote
        value = self.source[self.start + 1 : self.current - 1]
        self._add(TokenType.STRING, value)

    def _number(self) -> None:
        while self._peek().isdigit():
            self._advance()
        if self._peek() == "." and self._peek_next().isdigit():
            self._advance()  # consume the "."
            while self._peek().isdigit():
                self._advance()
        text = self.source[self.start : self.current]
        self._add(TokenType.NUMBER, float(text))

    def _identifier(self) -> None:
        while self._peek().isalnum() or self._peek() == "_":
            self._advance()
        text = self.source[self.start : self.current]
        self._add(KEYWORDS.get(text, TokenType.IDENT))


def tokenize(source: str) -> list[Token]:
    """Tokenize source text into a list of tokens (always ending with EOF)."""
    return Lexer(source).tokenize()