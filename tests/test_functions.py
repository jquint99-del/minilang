"""Tests for functions, calls, return, and closures."""

import pytest

from minilang.errors import MiniRuntimeError
from minilang.interpreter import run


def outputs(source: str) -> list[str]:
    return run(source).output


def test_define_and_call() -> None:
    assert outputs("fn add(a, b) { return a + b; } print add(2, 3);") == ["5"]


def test_function_without_return_yields_nil() -> None:
    assert outputs('fn greet() { print "hi"; } print greet();') == ["hi", "nil"]


def test_recursion() -> None:
    src = """
    fn fact(n) {
      if (n <= 1) return 1;
      return n * fact(n - 1);
    }
    print fact(5);
    """
    assert outputs(src) == ["120"]


def test_early_return() -> None:
    src = """
    fn classify(n) {
      if (n < 0) return "negative";
      if (n == 0) return "zero";
      return "positive";
    }
    print classify(-5);
    print classify(0);
    print classify(7);
    """
    assert outputs(src) == ["negative", "zero", "positive"]


def test_functions_are_first_class() -> None:
    src = """
    fn apply(f, x) { return f(x); }
    fn double(n) { return n * 2; }
    print apply(double, 21);
    """
    assert outputs(src) == ["42"]


def test_nested_function_sees_outer_param() -> None:
    src = """
    fn outer(x) {
      fn inner() { return x + 1; }
      return inner();
    }
    print outer(10);
    """
    assert outputs(src) == ["11"]


def test_closure_captures_and_mutates_environment() -> None:
    src = """
    fn make_counter() {
      let count = 0;
      fn increment() {
        count = count + 1;
        return count;
      }
      return increment;
    }
    let c = make_counter();
    print c();
    print c();
    print c();
    """
    assert outputs(src) == ["1", "2", "3"]


def test_closures_are_independent() -> None:
    src = """
    fn make_counter() {
      let count = 0;
      fn increment() { count = count + 1; return count; }
      return increment;
    }
    let a = make_counter();
    let b = make_counter();
    print a();
    print a();
    print b();
    """
    assert outputs(src) == ["1", "2", "1"]


def test_arity_mismatch_raises() -> None:
    with pytest.raises(MiniRuntimeError):
        run("fn f(a, b) { return a; } f(1);")


def test_calling_a_non_function_raises() -> None:
    with pytest.raises(MiniRuntimeError):
        run("let x = 5; x(1);")


def test_return_outside_function_raises() -> None:
    with pytest.raises(MiniRuntimeError):
        run("return 1;")