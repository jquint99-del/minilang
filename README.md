# minilang

A small programming language with a hand-written **lexer**, **recursive-descent
parser**, and **tree-walking interpreter** — no parser libraries. Built from
scratch in Python.

> Work in progress. Currently implemented: token types and the error hierarchy.
> Next: the lexer, then the parser, then the evaluator.

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

ruff check src tests   # lint
mypy src               # type-check (strict)
pytest -q              # tests
```

CI runs all three on every push.
