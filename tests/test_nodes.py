"""Tests for the AST node definitions."""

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
from minilang.tokens import Token, TokenType


def op(token_type: TokenType) -> Token:
    return Token(token_type, "", 1)


def test_literal_holds_each_value_type() -> None:
    assert Literal(42.0).value == 42.0
    assert Literal("hi").value == "hi"
    assert Literal(True).value is True
    assert Literal(None).value is None


def test_expression_nodes_are_exprs() -> None:
    nodes: list[Expr] = [
        Literal(1.0),
        Variable("x", line=1),
        Unary(op(TokenType.MINUS), Literal(1.0)),
        Binary(Literal(1.0), op(TokenType.PLUS), Literal(2.0)),
        Logical(Literal(True), op(TokenType.AND), Literal(False)),
        Assign("x", Literal(1.0), line=1),
        Call(Variable("f", line=1), [Literal(1.0)], line=1),
    ]
    assert all(isinstance(n, Expr) for n in nodes)


def test_statement_nodes_are_stmts() -> None:
    nodes: list[Stmt] = [
        ExprStmt(Literal(1.0)),
        Print(Literal(1.0)),
        Let("x", Literal(1.0)),
        Block([]),
        If(Literal(True), Print(Literal(1.0)), None),
        While(Literal(True), Block([])),
        Function("f", ["a"], []),
        Return(Literal(1.0), line=1),
    ]
    assert all(isinstance(n, Stmt) for n in nodes)


def test_nodes_compare_by_value() -> None:
    a = Binary(Literal(1.0), op(TokenType.PLUS), Literal(2.0))
    b = Binary(Literal(1.0), op(TokenType.PLUS), Literal(2.0))
    assert a == b


def test_tree_nesting_encodes_precedence() -> None:
    # 2 + 3 * 4  ->  Binary(2, +, Binary(3, *, 4))
    inner = Binary(Literal(3.0), op(TokenType.STAR), Literal(4.0))
    tree = Binary(Literal(2.0), op(TokenType.PLUS), inner)
    assert isinstance(tree.right, Binary)
    assert tree.right.operator.type is TokenType.STAR