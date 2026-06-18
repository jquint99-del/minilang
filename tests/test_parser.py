"""Tests for the parser.

Expression shape is checked by rendering the tree to a parenthesised
s-expression — a compact way to assert precedence and associativity without
building expected trees by hand. ``(+ 2 (* 3 4))`` reads as "2 plus (3 times 4)".
"""

import pytest

from minilang.errors import ParseError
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
    Unary,
    Variable,
    While,
)
from minilang.parser import parse, parse_expression


def _lit(value: float | str | bool | None) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "nil"
    if isinstance(value, str):
        return f'"{value}"'
    return f"{value:g}"


def sexpr(node: Expr) -> str:
    match node:
        case Literal(value=value):
            return _lit(value)
        case Variable(name=name):
            return name
        case Unary(operator=operator, right=right):
            return f"({operator.lexeme} {sexpr(right)})"
        case Binary(left=left, operator=operator, right=right):
            return f"({operator.lexeme} {sexpr(left)} {sexpr(right)})"
        case Logical(left=left, operator=operator, right=right):
            return f"({operator.lexeme} {sexpr(left)} {sexpr(right)})"
        case Assign(name=name, value=value):
            return f"(= {name} {sexpr(value)})"
        case Call(callee=callee, arguments=arguments):
            inner = " ".join(sexpr(a) for a in arguments)
            return f"(call {sexpr(callee)} [{inner}])"
        case _:
            return "?"


def expr(source: str) -> str:
    return sexpr(parse_expression(tokenize(source)))


# --- precedence and associativity ----------------------------------------

def test_factor_binds_tighter_than_term() -> None:
    assert expr("2 + 3 * 4") == "(+ 2 (* 3 4))"


def test_factor_on_the_left() -> None:
    assert expr("2 * 3 + 4") == "(+ (* 2 3) 4)"


def test_grouping_overrides_precedence() -> None:
    assert expr("(2 + 3) * 4") == "(* (+ 2 3) 4)"


def test_subtraction_is_left_associative() -> None:
    assert expr("1 - 2 - 3") == "(- (- 1 2) 3)"


def test_comparison_below_term() -> None:
    assert expr("1 + 2 < 3") == "(< (+ 1 2) 3)"


def test_equality_below_comparison() -> None:
    assert expr("1 < 2 == true") == "(== (< 1 2) true)"


def test_and_below_equality() -> None:
    assert expr("1 == 1 and 2 == 2") == "(and (== 1 1) (== 2 2))"


def test_or_below_and() -> None:
    assert expr("a or b and c") == "(or a (and b c))"


# --- unary -----------------------------------------------------------------

def test_unary_minus() -> None:
    assert expr("-5") == "(- 5)"


def test_unary_binds_tighter_than_factor() -> None:
    assert expr("-2 * 3") == "(* (- 2) 3)"


def test_unary_not() -> None:
    assert expr("not true") == "(not true)"


def test_double_unary() -> None:
    assert expr("- -5") == "(- (- 5))"


# --- assignment ------------------------------------------------------------

def test_assignment_is_right_associative() -> None:
    assert expr("a = b = 1") == "(= a (= b 1))"


def test_invalid_assignment_target_raises() -> None:
    with pytest.raises(ParseError):
        parse_expression(tokenize("1 = 2"))


# --- primaries and calls ---------------------------------------------------

def test_string_literal() -> None:
    assert expr('"hi"') == '"hi"'


def test_boolean_and_nil_literals() -> None:
    assert expr("true") == "true"
    assert expr("false") == "false"
    assert expr("nil") == "nil"


def test_call_with_arguments() -> None:
    assert expr("f(1, 2)") == "(call f [1 2])"


def test_call_with_no_arguments() -> None:
    assert expr("f()") == "(call f [])"


def test_chained_calls() -> None:
    assert expr("f()(3)") == "(call (call f []) [3])"


# --- expression-level errors ----------------------------------------------

def test_unclosed_group_raises() -> None:
    with pytest.raises(ParseError):
        parse_expression(tokenize("(1 + 2"))


def test_trailing_tokens_raise() -> None:
    with pytest.raises(ParseError):
        parse_expression(tokenize("1 2"))


# --- statements ------------------------------------------------------------

def test_let_statement() -> None:
    stmts = parse(tokenize("let x = 1;"))
    assert stmts == [Let("x", Literal(1.0))]


def test_print_statement() -> None:
    (stmt,) = parse(tokenize("print 42;"))
    assert isinstance(stmt, Print)
    assert sexpr(stmt.expression) == "42"


def test_if_else_statement() -> None:
    (stmt,) = parse(tokenize("if (true) print 1; else print 2;"))
    assert isinstance(stmt, If)
    assert isinstance(stmt.then_branch, Print)
    assert isinstance(stmt.else_branch, Print)


def test_if_without_else() -> None:
    (stmt,) = parse(tokenize("if (true) print 1;"))
    assert isinstance(stmt, If)
    assert stmt.else_branch is None


def test_while_statement() -> None:
    (stmt,) = parse(tokenize("while (x < 10) x = x + 1;"))
    assert isinstance(stmt, While)
    assert isinstance(stmt.body, ExprStmt)


def test_function_statement() -> None:
    (stmt,) = parse(tokenize("fn add(a, b) { return a + b; }"))
    assert isinstance(stmt, Function)
    assert stmt.name == "add"
    assert stmt.params == ["a", "b"]
    assert len(stmt.body) == 1
    assert isinstance(stmt.body[0], Return)


def test_return_without_value() -> None:
    (stmt,) = parse(tokenize("fn f() { return; }"))
    assert isinstance(stmt, Function)
    ret = stmt.body[0]
    assert isinstance(ret, Return)
    assert ret.value is None


def test_block_statement() -> None:
    (stmt,) = parse(tokenize("{ let x = 1; print x; }"))
    assert isinstance(stmt, Block)
    assert len(stmt.statements) == 2


def test_expression_statement() -> None:
    (stmt,) = parse(tokenize("f(1);"))
    assert isinstance(stmt, ExprStmt)
    assert isinstance(stmt.expression, Call)


def test_program_with_multiple_statements() -> None:
    stmts = parse(tokenize("let x = 1; print x;"))
    assert len(stmts) == 2
    assert isinstance(stmts[0], Let)
    assert isinstance(stmts[1], Print)


# --- statement-level errors ------------------------------------------------

def test_missing_semicolon_raises() -> None:
    with pytest.raises(ParseError):
        parse(tokenize("let x = 1"))


def test_missing_paren_in_if_raises() -> None:
    with pytest.raises(ParseError):
        parse(tokenize("if true) print 1;"))