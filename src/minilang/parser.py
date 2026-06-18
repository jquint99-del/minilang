"""The parser: turn a flat token list into an AST.

A hand-written recursive-descent parser. Operator precedence is encoded directly
in the call chain: each rule calls the next-higher-precedence rule, so
lower-precedence operators end up nearer the root of the tree and bind more
loosely. There is roughly one method per grammar rule.

Expression precedence, lowest to highest::

    assignment -> or -> and -> equality -> comparison
               -> term -> factor -> unary -> call -> primary
"""

from __future__ import annotations

from minilang.errors import ParseError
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
    Stmt,
    Unary,
    Variable,
    While,
)
from minilang.tokens import Token, TokenType

_EQUALITY = frozenset({TokenType.EQUAL_EQUAL, TokenType.BANG_EQUAL})
_COMPARISON = frozenset(
    {TokenType.LESS, TokenType.LESS_EQUAL, TokenType.GREATER, TokenType.GREATER_EQUAL}
)
_TERM = frozenset({TokenType.PLUS, TokenType.MINUS})
_FACTOR = frozenset({TokenType.STAR, TokenType.SLASH})
_UNARY = frozenset({TokenType.MINUS, TokenType.NOT})


class Parser:
    """Consumes a token list and produces statements (or a single expression)."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.current = 0

    # --- public entry points ---------------------------------------------

    def parse(self) -> list[Stmt]:
        statements: list[Stmt] = []
        while not self._at_end():
            statements.append(self._statement())
        return statements

    def parse_expression(self) -> Expr:
        expr = self._expression()
        if not self._at_end():
            tok = self._peek()
            raise ParseError(f"unexpected {tok.lexeme!r} after expression", tok.line)
        return expr

    # --- token cursor helpers --------------------------------------------

    def _peek(self) -> Token:
        return self.tokens[self.current]

    def _previous(self) -> Token:
        return self.tokens[self.current - 1]

    def _at_end(self) -> bool:
        return self._peek().type is TokenType.EOF

    def _check(self, token_type: TokenType) -> bool:
        return not self._at_end() and self._peek().type is token_type

    def _advance(self) -> Token:
        if not self._at_end():
            self.current += 1
        return self._previous()

    def _match(self, *types: TokenType) -> bool:
        for token_type in types:
            if self._check(token_type):
                self._advance()
                return True
        return False

    def _consume(self, token_type: TokenType, message: str) -> Token:
        if self._check(token_type):
            return self._advance()
        raise ParseError(message, self._peek().line)

    # --- statements -------------------------------------------------------

    def _statement(self) -> Stmt:
        if self._match(TokenType.LET):
            return self._let_statement()
        if self._match(TokenType.FN):
            return self._function_statement()
        if self._match(TokenType.PRINT):
            return self._print_statement()
        if self._match(TokenType.IF):
            return self._if_statement()
        if self._match(TokenType.WHILE):
            return self._while_statement()
        if self._match(TokenType.RETURN):
            return self._return_statement()
        if self._match(TokenType.LBRACE):
            return Block(self._block())
        return self._expression_statement()

    def _let_statement(self) -> Stmt:
        name = self._consume(TokenType.IDENT, "expected a name after 'let'")
        self._consume(TokenType.EQUAL, "expected '=' in let declaration")
        initializer = self._expression()
        self._consume(TokenType.SEMICOLON, "expected ';' after let declaration")
        return Let(name.lexeme, initializer)

    def _function_statement(self) -> Stmt:
        name = self._consume(TokenType.IDENT, "expected a function name")
        self._consume(TokenType.LPAREN, "expected '(' after function name")
        params: list[str] = []
        if not self._check(TokenType.RPAREN):
            params.append(self._param_name())
            while self._match(TokenType.COMMA):
                params.append(self._param_name())
        self._consume(TokenType.RPAREN, "expected ')' after parameters")
        self._consume(TokenType.LBRACE, "expected '{' before function body")
        return Function(name.lexeme, params, self._block())

    def _param_name(self) -> str:
        return self._consume(TokenType.IDENT, "expected a parameter name").lexeme

    def _print_statement(self) -> Stmt:
        value = self._expression()
        self._consume(TokenType.SEMICOLON, "expected ';' after print value")
        return Print(value)

    def _if_statement(self) -> Stmt:
        self._consume(TokenType.LPAREN, "expected '(' after 'if'")
        condition = self._expression()
        self._consume(TokenType.RPAREN, "expected ')' after if condition")
        then_branch = self._statement()
        else_branch = self._statement() if self._match(TokenType.ELSE) else None
        return If(condition, then_branch, else_branch)

    def _while_statement(self) -> Stmt:
        self._consume(TokenType.LPAREN, "expected '(' after 'while'")
        condition = self._expression()
        self._consume(TokenType.RPAREN, "expected ')' after while condition")
        return While(condition, self._statement())

    def _return_statement(self) -> Stmt:
        keyword = self._previous()
        value = None if self._check(TokenType.SEMICOLON) else self._expression()
        self._consume(TokenType.SEMICOLON, "expected ';' after return value")
        return Return(value, keyword.line)

    def _block(self) -> list[Stmt]:
        statements: list[Stmt] = []
        while not self._check(TokenType.RBRACE) and not self._at_end():
            statements.append(self._statement())
        self._consume(TokenType.RBRACE, "expected '}' after block")
        return statements

    def _expression_statement(self) -> Stmt:
        expr = self._expression()
        self._consume(TokenType.SEMICOLON, "expected ';' after expression")
        return ExprStmt(expr)

    # --- expressions (the precedence cascade) -----------------------------

    def _expression(self) -> Expr:
        return self._assignment()

    def _assignment(self) -> Expr:
        expr = self._or()
        if self._match(TokenType.EQUAL):
            equals = self._previous()
            value = self._assignment()  # right-associative: a = b = c
            if isinstance(expr, Variable):
                return Assign(expr.name, value, equals.line)
            raise ParseError("invalid assignment target", equals.line)
        return expr

    def _or(self) -> Expr:
        expr = self._and()
        while self._match(TokenType.OR):
            operator = self._previous()
            expr = Logical(expr, operator, self._and())
        return expr

    def _and(self) -> Expr:
        expr = self._equality()
        while self._match(TokenType.AND):
            operator = self._previous()
            expr = Logical(expr, operator, self._equality())
        return expr

    def _equality(self) -> Expr:
        expr = self._comparison()
        while self._peek().type in _EQUALITY:
            operator = self._advance()
            expr = Binary(expr, operator, self._comparison())
        return expr

    def _comparison(self) -> Expr:
        expr = self._term()
        while self._peek().type in _COMPARISON:
            operator = self._advance()
            expr = Binary(expr, operator, self._term())
        return expr

    def _term(self) -> Expr:
        expr = self._factor()
        while self._peek().type in _TERM:
            operator = self._advance()
            expr = Binary(expr, operator, self._factor())
        return expr

    def _factor(self) -> Expr:
        expr = self._unary()
        while self._peek().type in _FACTOR:
            operator = self._advance()
            expr = Binary(expr, operator, self._unary())
        return expr

    def _unary(self) -> Expr:
        if self._peek().type in _UNARY:
            operator = self._advance()
            return Unary(operator, self._unary())
        return self._call()

    def _call(self) -> Expr:
        expr = self._primary()
        while self._match(TokenType.LPAREN):
            expr = self._finish_call(expr)
        return expr

    def _finish_call(self, callee: Expr) -> Expr:
        paren = self._previous()
        arguments: list[Expr] = []
        if not self._check(TokenType.RPAREN):
            arguments.append(self._expression())
            while self._match(TokenType.COMMA):
                arguments.append(self._expression())
        self._consume(TokenType.RPAREN, "expected ')' after arguments")
        return Call(callee, arguments, paren.line)

    def _primary(self) -> Expr:
        token = self._peek()
        if self._match(TokenType.NUMBER, TokenType.STRING):
            return Literal(self._previous().literal)
        if self._match(TokenType.TRUE):
            return Literal(True)
        if self._match(TokenType.FALSE):
            return Literal(False)
        if self._match(TokenType.NIL):
            return Literal(None)
        if self._match(TokenType.IDENT):
            return Variable(self._previous().lexeme, token.line)
        if self._match(TokenType.LPAREN):
            expr = self._expression()
            self._consume(TokenType.RPAREN, "expected ')' after expression")
            return expr
        raise ParseError(f"unexpected {token.lexeme!r}", token.line)


def parse(tokens: list[Token]) -> list[Stmt]:
    """Parse a token list into a list of statements."""
    return Parser(tokens).parse()


def parse_expression(tokens: list[Token]) -> Expr:
    """Parse a token list holding a single expression (handy for tests/REPL)."""
    return Parser(tokens).parse_expression()