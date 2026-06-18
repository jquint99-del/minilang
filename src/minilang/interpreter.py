"""The tree-walking interpreter.

Walks the AST and executes it directly. Each expression node evaluates to a
Python value (``float``, ``str``, ``bool``, or ``None`` for nil); each statement
node performs an effect — printing, (re)binding a variable, branching, looping.
Runtime problems raise ``MiniRuntimeError`` carrying the offending line.

Function declarations, calls, and ``return`` are added in the next step; until
then those nodes fall through to a "cannot evaluate/execute" guard.
"""

from __future__ import annotations

from typing import TypeGuard

from minilang.environment import Environment, Value
from minilang.errors import MiniRuntimeError
from minilang.lexer import tokenize
from minilang.nodes import (
    Assign,
    Binary,
    Block,
    Expr,
    ExprStmt,
    If,
    Let,
    Literal,
    Logical,
    Print,
    Stmt,
    Unary,
    Variable,
    While,
)
from minilang.parser import parse
from minilang.tokens import Token, TokenType


class Interpreter:
    """Executes a parsed program against a global environment."""

    def __init__(self) -> None:
        self.globals = Environment()
        self.environment = self.globals
        self.output: list[str] = []  # every line printed, also echoed to stdout

    def interpret(self, statements: list[Stmt]) -> None:
        for statement in statements:
            self._execute(statement)

    # --- statements -------------------------------------------------------

    def _execute(self, stmt: Stmt) -> None:
        match stmt:
            case Print(expr):
                self._emit(stringify(self._evaluate(expr)))
            case ExprStmt(expr):
                self._evaluate(expr)
            case Let(name, initializer):
                self.environment.define(name, self._evaluate(initializer))
            case Block(statements):
                self._execute_block(statements, Environment(self.environment))
            case If(condition, then_branch, else_branch):
                if is_truthy(self._evaluate(condition)):
                    self._execute(then_branch)
                elif else_branch is not None:
                    self._execute(else_branch)
            case While(condition, body):
                while is_truthy(self._evaluate(condition)):
                    self._execute(body)
            case _:
                raise MiniRuntimeError(f"cannot execute {type(stmt).__name__}", 0)

    def _execute_block(self, statements: list[Stmt], scope: Environment) -> None:
        previous = self.environment
        self.environment = scope
        try:
            for statement in statements:
                self._execute(statement)
        finally:
            self.environment = previous

    def _emit(self, text: str) -> None:
        self.output.append(text)
        print(text)

    # --- expressions ------------------------------------------------------

    def _evaluate(self, expr: Expr) -> Value:
        match expr:
            case Literal(value):
                return value
            case Variable(name, line):
                return self.environment.get(name, line)
            case Assign(name, value_expr, line):
                result = self._evaluate(value_expr)
                self.environment.assign(name, result, line)
                return result
            case Logical(left, operator, right):
                return self._logical(operator, left, right)
            case Unary(operator, right):
                return self._unary(operator, self._evaluate(right))
            case Binary(left, operator, right):
                return self._binary(operator, self._evaluate(left), self._evaluate(right))
            case _:
                raise MiniRuntimeError(f"cannot evaluate {type(expr).__name__}", 0)

    def _logical(self, operator: Token, left: Expr, right: Expr) -> Value:
        left_value = self._evaluate(left)
        if operator.type is TokenType.OR:
            return left_value if is_truthy(left_value) else self._evaluate(right)
        return self._evaluate(right) if is_truthy(left_value) else left_value

    def _unary(self, operator: Token, right: Value) -> Value:
        if operator.type is TokenType.MINUS:
            if _is_number(right):
                return -right
            raise MiniRuntimeError("operand of '-' must be a number", operator.line)
        return not is_truthy(right)  # NOT

    def _binary(self, operator: Token, left: Value, right: Value) -> Value:
        op = operator.type
        if op is TokenType.PLUS:
            if _is_number(left) and _is_number(right):
                return left + right
            if isinstance(left, str) and isinstance(right, str):
                return left + right
            raise MiniRuntimeError("'+' needs two numbers or two strings", operator.line)
        if op is TokenType.EQUAL_EQUAL:
            return _equal(left, right)
        if op is TokenType.BANG_EQUAL:
            return not _equal(left, right)

        x = _as_number(left, operator)
        y = _as_number(right, operator)
        if op is TokenType.MINUS:
            return x - y
        if op is TokenType.STAR:
            return x * y
        if op is TokenType.SLASH:
            if y == 0.0:
                raise MiniRuntimeError("division by zero", operator.line)
            return x / y
        if op is TokenType.LESS:
            return x < y
        if op is TokenType.LESS_EQUAL:
            return x <= y
        if op is TokenType.GREATER:
            return x > y
        if op is TokenType.GREATER_EQUAL:
            return x >= y
        raise MiniRuntimeError(f"unknown operator {operator.lexeme!r}", operator.line)


def is_truthy(value: Value) -> bool:
    """nil and false are falsey; every other value (including 0 and "") is truthy."""
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    return True


def stringify(value: Value) -> str:
    """Render a value the way ``print`` shows it."""
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return str(int(value)) if value.is_integer() else repr(value)
    return str(value)


def _is_number(value: Value) -> TypeGuard[float]:
    # bool is a subclass of int but is not a number in minilang.
    return isinstance(value, float) and not isinstance(value, bool)


def _equal(left: Value, right: Value) -> bool:
    if type(left) is not type(right):
        return False
    return bool(left == right)


def _as_number(value: Value, operator: Token) -> float:
    if _is_number(value):
        return value
    raise MiniRuntimeError(f"operand of {operator.lexeme!r} must be a number", operator.line)


def run(source: str) -> Interpreter:
    """Lex, parse, and execute source. Returns the interpreter (with ``.output``)."""
    interpreter = Interpreter()
    interpreter.interpret(parse(tokenize(source)))
    return interpreter