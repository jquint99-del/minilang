"""Tests for the tree-walking interpreter (expressions and core statements)."""

import pytest

from minilang.errors import MiniRuntimeError
from minilang.interpreter import is_truthy, run, stringify


def outputs(source: str) -> list[str]:
    return run(source).output


# --- arithmetic ------------------------------------------------------------

def test_print_addition() -> None:
    assert outputs("print 1 + 2;") == ["3"]


def test_arithmetic_precedence() -> None:
    assert outputs("print 2 + 3 * 4;") == ["14"]
    assert outputs("print (2 + 3) * 4;") == ["20"]


def test_division_gives_float() -> None:
    assert outputs("print 10 / 4;") == ["2.5"]


def test_whole_number_floats_drop_the_decimal() -> None:
    assert outputs("print 4 / 2;") == ["2"]


def test_division_by_zero_raises() -> None:
    with pytest.raises(MiniRuntimeError):
        run("print 1 / 0;")


def test_unary_minus() -> None:
    assert outputs("print -5 + 1;") == ["-4"]


# --- strings, comparison, equality ----------------------------------------

def test_string_concatenation() -> None:
    assert outputs('print "foo" + "bar";') == ["foobar"]


def test_plus_with_mixed_types_raises() -> None:
    with pytest.raises(MiniRuntimeError):
        run('print 1 + "x";')


def test_comparison() -> None:
    assert outputs("print 1 < 2;") == ["true"]
    assert outputs("print 2 <= 1;") == ["false"]


def test_equality() -> None:
    assert outputs("print 1 == 1;") == ["true"]
    assert outputs("print 1 != 2;") == ["true"]
    assert outputs('print "a" == "a";') == ["true"]


def test_nil_prints_as_nil() -> None:
    assert outputs("print nil;") == ["nil"]


# --- truthiness and logic --------------------------------------------------

def test_not_operator() -> None:
    assert outputs("print not false;") == ["true"]
    assert outputs("print not nil;") == ["true"]
    assert outputs("print not 0;") == ["false"]  # 0 is truthy in minilang


def test_or_short_circuits() -> None:
    # if 'or' touched the right side, undefined 'boom' would raise
    assert outputs("print true or boom;") == ["true"]


def test_and_short_circuits() -> None:
    assert outputs("print false and boom;") == ["false"]


def test_logical_yields_an_operand_value() -> None:
    assert outputs('print nil or "fallback";') == ["fallback"]


# --- variables and scope ---------------------------------------------------

def test_let_and_read() -> None:
    assert outputs("let x = 10; print x;") == ["10"]


def test_assignment() -> None:
    assert outputs("let x = 1; x = 5; print x;") == ["5"]


def test_undefined_variable_raises() -> None:
    with pytest.raises(MiniRuntimeError):
        run("print missing;")


def test_block_shadowing_then_restore() -> None:
    src = "let x = 1; { let x = 2; print x; } print x;"
    assert outputs(src) == ["2", "1"]


# --- control flow ----------------------------------------------------------

def test_if_then_branch() -> None:
    assert outputs("if (1 < 2) print 1;") == ["1"]


def test_if_else_branch() -> None:
    assert outputs("if (1 > 2) print 1; else print 2;") == ["2"]


def test_while_loop() -> None:
    src = "let i = 0; while (i < 3) { print i; i = i + 1; }"
    assert outputs(src) == ["0", "1", "2"]


# --- helpers ---------------------------------------------------------------

def test_is_truthy() -> None:
    assert is_truthy(1.0) is True
    assert is_truthy(0.0) is True
    assert is_truthy("") is True
    assert is_truthy(False) is False
    assert is_truthy(None) is False


def test_stringify() -> None:
    assert stringify(None) == "nil"
    assert stringify(True) == "true"
    assert stringify(3.0) == "3"
    assert stringify(3.5) == "3.5"
    assert stringify("hi") == "hi"