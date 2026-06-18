# minilang

![CI](https://github.com/jquint99-del/minilang/actions/workflows/ci.yml/badge.svg)

A small, dynamically-typed programming language implemented from scratch in Python: a
hand-written **lexer**, a recursive-descent **parser**, and a **tree-walking
interpreter** — no parser generators, no third-party parsing libraries. The language
core depends only on the standard library; the only optional dependency (Typer) powers
the command-line interface.

```minilang
fn make_counter() {
  let count = 0;
  fn next() {
    count = count + 1;     // closes over `count`
    return count;
  }
  return next;
}

let c = make_counter();
print c();   // 1
print c();   // 2
print c();   // 3
```

## What it demonstrates

- A complete language pipeline — **source → tokens → AST → result** — with each stage
  isolated, separately tested, and readable.
- Operator precedence and associativity that fall out of the **shape of the grammar**
  rather than a precedence table.
- Lexical scoping and **closures** built on a single mechanism: a chain of environments.
- `return` implemented as **non-local control flow** (an exception that unwinds to the
  nearest call boundary).
- Strict typing throughout (`mypy --strict`), linting (`ruff`), 108 tests, and CI.

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[cli]"        # installs the `minilang` command
```

## Usage

Run a source file:

```bash
minilang run examples/fib.ml
```

Start the REPL (state persists across lines; bare expressions print their value):

```bash
minilang repl
>>> 6 * 7
42
>>> let x = 10;
>>> print x * x;
100
```

## The language

```minilang
// Comments run to end of line.

let greeting = "hello";        // numbers, strings, booleans, nil
let n = 3 * (4 + 5);           // arithmetic with real precedence

if (n > 10) {
  print greeting + ", world";
} else {
  print "small";
}

let i = 0;
while (i < 3) {
  print i;
  i = i + 1;
}

fn add(a, b) { return a + b; } // functions are first-class values
print add(2, 3);               // 5
```

- **Values:** numbers (floats), strings, `true` / `false`, `nil`.
- **Operators:** `+ - * /`, comparisons `< <= > >=`, equality `== !=`, logical
  `and` / `or` / `not`. `+` also concatenates two strings. `and`/`or` short-circuit.
- **Truthiness:** `nil` and `false` are falsey; everything else (including `0` and `""`)
  is truthy.
- **Statements:** `let`, assignment, `print`, `if` / `else`, `while`, `{ blocks }`,
  `fn` declarations, and `return`.
- **Functions** are first-class, can be passed and returned, recurse, and close over
  the scope they were defined in.

## How it works

```
source text                     "let x = 2 + 3 * 4;"
   │  lexer  (lexer.py)
   ▼
tokens                          LET IDENT EQUAL NUMBER PLUS NUMBER STAR NUMBER ; EOF
   │  parser (parser.py)
   ▼
abstract syntax tree            Let(x, Binary(2, +, Binary(3, *, 4)))
   │  interpreter (interpreter.py)
   ▼
effect / value                  x is bound to 14
```

- **Lexer** — a single left-to-right scan grouping characters into tokens, skipping
  whitespace and `//` comments, and tagging reserved words as keywords.
- **Parser** — recursive descent with one method per grammar rule. Precedence is encoded
  in the call chain (`term → factor → unary → …`), so tighter-binding operators land
  deeper in the tree. There is no precedence logic anywhere else.
- **Interpreter** — walks the AST. Expressions return values; statements perform effects.
  Scopes are a linked list of environments; a function value stores the environment it
  was defined in (its closure), and a call runs the body in a fresh child of that scope.

## Project layout

```
src/minilang/
  tokens.py        token types and the Token value object
  errors.py        typed errors (Lex / Parse / Runtime), each with a line number
  lexer.py         source text  -> tokens
  nodes.py         AST node definitions (expressions and statements)
  parser.py        tokens       -> AST  (recursive descent)
  environment.py   chained variable scopes
  interpreter.py   AST          -> effects/values  (tree-walking, with closures)
  cli.py           `minilang run` and the REPL  (optional, needs Typer)
tests/             one test module per source module (108 tests)
examples/          sample .ml programs
```

## Development

```bash
pip install -e ".[dev]"
ruff check src tests     # lint
mypy src                 # type-check (strict)
pytest -q                # tests
```

These three commands also run in CI on every push (`.github/workflows/ci.yml`).
