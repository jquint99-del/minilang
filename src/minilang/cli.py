"""Command-line interface for minilang.

Two entry points:

* ``minilang run FILE`` executes a ``.ml`` source file.
* ``minilang repl`` starts an interactive prompt (also the default when no
  subcommand is given).

Depends on Typer, declared in the optional ``[cli]`` extra.
"""

from __future__ import annotations

from pathlib import Path

import typer

from minilang.errors import MiniLangError
from minilang.interpreter import Interpreter
from minilang.lexer import tokenize
from minilang.nodes import Print, Stmt
from minilang.parser import parse, parse_expression

app = typer.Typer(
    add_completion=False,
    help="A tiny language: hand-written lexer, recursive-descent parser, tree-walking interpreter.",
)


@app.command()
def run(path: Path) -> None:
    """Execute a minilang source file."""
    try:
        source = path.read_text(encoding="utf-8")
    except OSError as error:
        typer.echo(f"cannot read {path}: {error}", err=True)
        raise typer.Exit(code=1) from error

    interpreter = Interpreter()
    try:
        interpreter.interpret(parse(tokenize(source)))
    except MiniLangError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from error


@app.command()
def repl() -> None:
    """Start an interactive read-eval-print loop (state persists across lines)."""
    interpreter = Interpreter()
    typer.echo("minilang REPL — Ctrl-D to exit.")
    while True:
        try:
            line = input(">>> ")
        except EOFError:
            typer.echo("")
            return
        if line.strip():
            _run_line(interpreter, line)


def _run_line(interpreter: Interpreter, line: str) -> None:
    """Run one REPL line: as statements, or — failing that — as a bare expression."""
    try:
        tokens = tokenize(line)
        try:
            statements: list[Stmt] = parse(tokens)
        except MiniLangError:
            statements = [Print(parse_expression(tokens))]
        interpreter.interpret(statements)
    except MiniLangError as error:
        typer.echo(str(error), err=True)


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context) -> None:
    """Start the REPL when invoked with no subcommand."""
    if ctx.invoked_subcommand is None:
        repl()


if __name__ == "__main__":
    app()