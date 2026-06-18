"""Tests for the error hierarchy."""

import pytest

from minilang.errors import LexError, MiniLangError, MiniRuntimeError, ParseError


def test_errors_carry_line_and_message() -> None:
    err = LexError("unexpected character '@'", line=7)
    assert err.line == 7
    assert "unexpected character" in err.message
    assert "line 7" in str(err)


def test_error_hierarchy() -> None:
    assert issubclass(LexError, MiniLangError)
    assert issubclass(ParseError, MiniLangError)
    assert issubclass(MiniRuntimeError, MiniLangError)


def test_all_subtypes_catchable_via_base() -> None:
    for exc in (LexError, ParseError, MiniRuntimeError):
        with pytest.raises(MiniLangError):
            raise exc("boom", line=1)
