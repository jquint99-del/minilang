"""Tests for the command-line interface."""

from pathlib import Path

from typer.testing import CliRunner

from minilang.cli import app

runner = CliRunner()


def test_run_a_file(tmp_path: Path) -> None:
    script = tmp_path / "prog.ml"
    script.write_text("print 1 + 2;\n", encoding="utf-8")
    result = runner.invoke(app, ["run", str(script)])
    assert result.exit_code == 0
    assert "3" in result.stdout


def test_run_reports_runtime_error(tmp_path: Path) -> None:
    script = tmp_path / "bad.ml"
    script.write_text("print 1 / 0;\n", encoding="utf-8")
    result = runner.invoke(app, ["run", str(script)])
    assert result.exit_code == 1


def test_run_missing_file_exits_nonzero() -> None:
    result = runner.invoke(app, ["run", "/no/such/file.ml"])
    assert result.exit_code != 0


def test_repl_evaluates_a_bare_expression() -> None:
    result = runner.invoke(app, ["repl"], input="1 + 2\n")
    assert "3" in result.stdout


def test_repl_state_persists_across_lines() -> None:
    result = runner.invoke(app, ["repl"], input="let x = 10;\nprint x * 2;\n")
    assert "20" in result.stdout