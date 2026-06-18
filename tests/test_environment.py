"""Tests for the variable environment."""

import pytest

from minilang.environment import Environment
from minilang.errors import MiniRuntimeError


def test_define_and_get() -> None:
    env = Environment()
    env.define("x", 1.0)
    assert env.get("x", 1) == 1.0


def test_get_undefined_raises() -> None:
    env = Environment()
    with pytest.raises(MiniRuntimeError):
        env.get("nope", 1)


def test_redefining_overwrites() -> None:
    env = Environment()
    env.define("x", 1.0)
    env.define("x", 2.0)
    assert env.get("x", 1) == 2.0


def test_lookup_walks_outward() -> None:
    outer = Environment()
    outer.define("x", 1.0)
    inner = Environment(outer)
    assert inner.get("x", 1) == 1.0


def test_inner_define_shadows_outer() -> None:
    outer = Environment()
    outer.define("x", 1.0)
    inner = Environment(outer)
    inner.define("x", 2.0)
    assert inner.get("x", 1) == 2.0
    assert outer.get("x", 1) == 1.0


def test_assign_updates_existing_in_outer_scope() -> None:
    outer = Environment()
    outer.define("x", 1.0)
    inner = Environment(outer)
    inner.assign("x", 99.0, 1)
    assert outer.get("x", 1) == 99.0


def test_assign_undefined_raises() -> None:
    env = Environment()
    with pytest.raises(MiniRuntimeError):
        env.assign("nope", 1.0, 1)


def test_inner_define_does_not_leak_outward() -> None:
    outer = Environment()
    inner = Environment(outer)
    inner.define("y", 5.0)
    with pytest.raises(MiniRuntimeError):
        outer.get("y", 1)