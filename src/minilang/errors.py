"""Typed errors for minilang.

Each stage of the pipeline raises its own error type, and every error carries the
source line where it occurred so messages can point the user at the problem. The
runtime error is named ``MiniRuntimeError`` to avoid shadowing the builtin
``RuntimeError``.
"""

from __future__ import annotations


class MiniLangError(Exception):
    """Base class for every error raised by minilang."""

    def __init__(self, message: str, line: int) -> None:
        super().__init__(f"[line {line}] {message}")
        self.message = message
        self.line = line


class LexError(MiniLangError):
    """The lexer hit an unexpected or malformed character."""


class ParseError(MiniLangError):
    """The parser encountered an unexpected token."""


class MiniRuntimeError(MiniLangError):
    """An error during evaluation (undefined name, type mismatch, etc.)."""
