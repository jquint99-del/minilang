"""The tree-walking interpreter.

Walks the AST and executes it directly. Each expression node evaluates to a
Python value (``float``, ``str``, ``bool``, ``None`` for nil, or a
``MiniFunction``); each statement node performs an effect — printing, binding a
variable, branching, looping, declaring a function, returning. Runtime problems
raise ``MiniRuntimeError`` carrying the offending line.

Functions close over the environment they were defined in, so the same scope
chain that powers blocks also powers closures. ``return`` is implemented as an
internal exception (``_ReturnSignal``) that unwinds the call stack back to the
nearest function boundary.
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
    Call,
    Expr,
    ExprStmt,
    Function,
    If,
    Let,
    Literal,
    Logical,
    Print,
    Return,
    Stmt,
    Unary,
    Variable,
    While,
)
from minilang.parser import parse
from minilang.tokens import Token, TokenType


class _ReturnSignal(Exception):
    """Control-flow signal carrying a function's return value (not an error)."""

    def __init__(self, value: Value, line: int) -> None:
        super().__init__()
        self.value = value
        self.line = line


class MiniFunction:
    """A user-defined function together with the environment it closed over."""

    def __init__(self, declaration: Function, closure: Environment) -> None:
        self.declaration = declaration
        self.closure = closure

    @property
    def arity(self) -> int:
        return len(self.declaration.params)

    def call(self, interpreter: Interpreter, arguments: list[Value]) -> Value:
        scope = Environment(self.closure)
        for param, argument in zip(self.declaration.params, arguments, strict=True):
            scope.define(param, argument)
        try:
            interpreter.execute_block(self.declaration.body, scope)
        except _ReturnSignal as signal:
            return signal.value
        return None

    def __repr__(self) -> str:
        return f"<fn {self.declaration.name}>"


class Interpreter:
    """Executes a parsed program against a global environment."""

    def __init__(self) -> None:
        self.globals = Environment()
        self.environment = self.globals
        self.output: list[str] = []  # every line printed, also echoed to stdout

    def interpret(self, statements: list[Stmt]) -> None:
        try:
            for statement in statements:
                self._execute(statement)
        except _ReturnSignal as signal:
            raise MiniRuntimeError("'return' outside of a function", signal.line) from None

    # --- statements -------------------------------------------------------

    def _execute(self, stmt: Stmt) -> None:
        match stmt:
            case Print(expr):
                self._emit(stringify(self._evaluate(expr)))
            case ExprStmt(expr):
                self._evaluate(expr)
            case Let(name, initializer):
                self.environment.define(name, self._evaluate(initializer))
            case Function():
                self.environment.define(stmt.name, MiniFunction(stmt, self.environment))
            case Return(value, line):
                result = self._evaluate(value) if value is not None else None
                raise _ReturnSignal(result, line)
            case Block(statements):
                self.execute_block(statements, Environment(self.environment))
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

    def execute_block(self, statements: list[Stmt], scope: Environment) -> None:
        """Run statements in a given scope, restoring the previous one afterward."""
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
            case Call(callee, arguments, line):
                return self._call(callee, arguments, line)
            case _:
                raise MiniRuntimeError(f"cannot evaluate {type(expr).__name__}", 0)

    def _call(self, callee: Expr, arguments: list[Expr], line: int) -> Value:
        function = self._evaluate(callee)
        args = [self._evaluate(argument) for argument in arguments]
        if not isinstance(function, MiniFunction):
            raise MiniRuntimeError("can only call functions", line)
        if len(args) != function.arity:
            raise MiniRuntimeError(
                f"expected {function.arity} argument(s) but got {len(args)}", line
            )
        return function.call(self, args)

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
