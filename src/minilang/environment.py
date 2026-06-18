"""Variable scopes for the interpreter.

An ``Environment`` is a map of name -> value with an optional reference to an
enclosing scope. Looking up a name walks outward through the chain of enclosing
scopes; this single mechanism gives the language block scoping and, later,
closures. ``define`` always binds in the current (innermost) scope, while
``assign`` updates the binding wherever it was first defined.
"""

from __future__ import annotations

from minilang.errors import MiniRuntimeError

# A minilang value is a float, string, bool, nil (None), or — once functions
# arrive — a callable. We keep this loose as ``object`` to avoid a circular
# import with the interpreter, which narrows the type at each use site.
Value = object


class Environment:
    """A single lexical scope, optionally nested inside an enclosing one."""

    def __init__(self, enclosing: Environment | None = None) -> None:
        self.enclosing = enclosing
        self._values: dict[str, Value] = {}

    def define(self, name: str, value: Value) -> None:
        """Bind a name in this scope (creating it or shadowing an outer one)."""
        self._values[name] = value

    def get(self, name: str, line: int) -> Value:
        """Return the value of a name, searching enclosing scopes outward."""
        env: Environment | None = self
        while env is not None:
            if name in env._values:
                return env._values[name]
            env = env.enclosing
        raise MiniRuntimeError(f"undefined variable {name!r}", line)

    def assign(self, name: str, value: Value, line: int) -> None:
        """Update an existing binding in the nearest scope that defines it."""
        env: Environment | None = self
        while env is not None:
            if name in env._values:
                env._values[name] = value
                return
            env = env.enclosing
        raise MiniRuntimeError(f"undefined variable {name!r}", line)