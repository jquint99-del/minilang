"""Abstract syntax tree node definitions.

The parser builds a tree out of these; the interpreter walks it. Nodes split into
*expressions* (which produce a value) and *statements* (which perform an action).
They are plain immutable dataclasses with no behaviour — all logic lives in the
interpreter, keeping the tree a pure data structure.

This module is named ``nodes`` rather than ``ast`` to avoid shadowing Python's
standard-library ``ast`` module.
"""

from __future__ import annotations

from dataclasses import dataclass

from minilang.tokens import Token


class Expr:
    """Base class for expression nodes (they evaluate to a value)."""


@dataclass(frozen=True)
class Literal(Expr):
    value: float | str | bool | None


@dataclass(frozen=True)
class Variable(Expr):
    name: str
    line: int


@dataclass(frozen=True)
class Unary(Expr):
    operator: Token
    right: Expr


@dataclass(frozen=True)
class Binary(Expr):
    left: Expr
    operator: Token
    right: Expr


@dataclass(frozen=True)
class Logical(Expr):
    left: Expr
    operator: Token
    right: Expr


@dataclass(frozen=True)
class Assign(Expr):
    name: str
    value: Expr
    line: int


@dataclass(frozen=True)
class Call(Expr):
    callee: Expr
    arguments: list[Expr]
    line: int


class Stmt:
    """Base class for statement nodes (they perform an action)."""


@dataclass(frozen=True)
class ExprStmt(Stmt):
    expression: Expr


@dataclass(frozen=True)
class Print(Stmt):
    expression: Expr


@dataclass(frozen=True)
class Let(Stmt):
    name: str
    initializer: Expr


@dataclass(frozen=True)
class Block(Stmt):
    statements: list[Stmt]


@dataclass(frozen=True)
class If(Stmt):
    condition: Expr
    then_branch: Stmt
    else_branch: Stmt | None


@dataclass(frozen=True)
class While(Stmt):
    condition: Expr
    body: Stmt


@dataclass(frozen=True)
class Function(Stmt):
    name: str
    params: list[str]
    body: list[Stmt]


@dataclass(frozen=True)
class Return(Stmt):
    value: Expr | None
    line: int