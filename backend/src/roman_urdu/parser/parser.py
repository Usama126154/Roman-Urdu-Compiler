"""Handwritten recursive-descent parser for the Roman Urdu language.

The parser consumes the token stream produced by
:class:`roman_urdu.lexer.Lexer` and builds an AST. It performs no lexical
analysis of its own.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from ..ast import nodes as ast
from ..errors.errors import ParseError
from ..lexer import Lexer, Token, TokenType

_TT = TokenType

_TYPE_TOKENS = (_TT.KW_ADAD, _TT.KW_JUMLA, _TT.KW_HARF)
_RETURN_TYPE_TOKENS = (
    _TT.KW_ADAD,
    _TT.KW_JUMLA,
    _TT.KW_HARF,
    _TT.KW_KHALI,
)
_EXPRESSION_START_TOKENS = (
    _TT.INT,
    _TT.STRING,
    _TT.CHAR,
    _TT.IDENTIFIER,
    _TT.KW_LO,
    _TT.KW_NAHI,
    _TT.MINUS,
    _TT.LPAREN,
)


class Parser:
    """Recursive-descent parser that turns tokens into an AST."""

    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def parse(self) -> ast.Program:
        program = self._parse_program()
        if not self._at_end():
            token = self._peek()
            raise self._error(
                token, f"Unexpected token {token.lexeme!r} after 'khatam'"
            )
        return program

    # ------------------------------------------------------------------
    # Token cursor helpers
    # ------------------------------------------------------------------
    def _peek(self) -> Token:
        return self.tokens[self.pos]

    def _previous(self) -> Token:
        return self.tokens[self.pos - 1]

    def _at_end(self) -> bool:
        return self._peek().type is _TT.EOF

    def _check(self, *types: TokenType) -> bool:
        return self._peek().type in types

    def _advance(self) -> Token:
        token = self._peek()
        if not self._at_end():
            self.pos += 1
        return token

    def _match(self, *types: TokenType) -> bool:
        if self._check(*types):
            self._advance()
            return True
        return False

    def _expect(self, token_type: TokenType, message: str) -> Token:
        if self._check(token_type):
            return self._advance()
        raise self._error(self._peek(), message)

    @staticmethod
    def _error(token: Token, message: str) -> ParseError:
        return ParseError(message, token.line, token.column)

    # ------------------------------------------------------------------
    # Program level
    # ------------------------------------------------------------------
    def _parse_program(self) -> ast.Program:
        functions: List[ast.FunctionDef] = []
        while self._check(_TT.KW_KAAM):
            functions.append(self._parse_function())

        shuru = self._expect(_TT.KW_SHURU, "Program must start with 'shuru'")
        self._expect(_TT.LBRACKET, "Expected '[' after 'shuru'")
        statements = self._parse_statement_list()
        self._expect(_TT.RBRACKET, "Expected ']' to close the program body")
        self._expect(_TT.KW_KHATAM, "Expected 'khatam' to end the program")

        main = ast.Block(
            line=shuru.line, column=shuru.column, statements=statements
        )
        return ast.Program(
            line=shuru.line,
            column=shuru.column,
            functions=functions,
            main=main,
        )

    def _parse_function(self) -> ast.FunctionDef:
        kaam = self._advance()  # 'kaam'
        return_type = self._parse_return_type()
        name = self._expect(_TT.IDENTIFIER, "Expected function name after return type")
        self._expect(_TT.LPAREN, "Expected '(' after function name")

        params: List[ast.Param] = []
        if not self._check(_TT.RPAREN):
            params.append(self._parse_param())
            while self._match(_TT.COMMA):
                params.append(self._parse_param())
        self._expect(_TT.RPAREN, "Expected ')' after function parameters")

        body = self._parse_block()
        return ast.FunctionDef(
            line=kaam.line,
            column=kaam.column,
            name=name.lexeme,
            return_type=return_type.lexeme,
            params=params,
            body=body,
        )

    def _parse_param(self) -> ast.Param:
        type_token = self._parse_type()
        name = self._expect(_TT.IDENTIFIER, "Expected parameter name")
        return ast.Param(
            line=type_token.line,
            column=type_token.column,
            name=name.lexeme,
            param_type=type_token.lexeme,
        )

    def _parse_type(self) -> Token:
        if self._check(*_TYPE_TOKENS):
            return self._advance()
        raise self._error(self._peek(), "Expected a type ('adad', 'jumla' or 'harf')")

    def _parse_return_type(self) -> Token:
        if self._check(*_RETURN_TYPE_TOKENS):
            return self._advance()
        raise self._error(
            self._peek(),
            "Expected a return type ('adad', 'jumla', 'harf' or 'khali')",
        )

    # ------------------------------------------------------------------
    # Statements
    # ------------------------------------------------------------------
    def _parse_statement_list(self) -> List[ast.Statement]:
        statements: List[ast.Statement] = []
        while not self._check(_TT.RBRACKET) and not self._at_end():
            statements.append(self._parse_statement())
        return statements

    def _parse_block(self) -> ast.Block:
        lbracket = self._expect(_TT.LBRACKET, "Expected '[' to start a block")
        statements = self._parse_statement_list()
        self._expect(_TT.RBRACKET, "Expected ']' to close the block")
        return ast.Block(
            line=lbracket.line, column=lbracket.column, statements=statements
        )

    def _parse_statement(self) -> ast.Statement:
        token_type = self._peek().type
        if token_type in _TYPE_TOKENS:
            return self._parse_declaration()
        if token_type is _TT.KW_DIKHAO:
            return self._parse_output()
        if token_type is _TT.KW_AGAR:
            return self._parse_if()
        if token_type is _TT.KW_DOHRAO:
            return self._parse_while()
        if token_type is _TT.KW_GINTI:
            return self._parse_for()
        if token_type is _TT.KW_WAPAS:
            return self._parse_return()
        if token_type is _TT.IDENTIFIER:
            return self._parse_assignment_or_call()
        if token_type is _TT.KW_KHALI:
            raise self._error(
                self._peek(),
                "'khali' is not a valid variable type "
                "(use 'adad', 'jumla' or 'harf')",
            )
        token = self._peek()
        raise self._error(
            token, f"Unexpected token {token.lexeme!r} at the start of a statement"
        )

    def _parse_declaration(self) -> ast.VarDecl:
        type_token = self._parse_type()
        name = self._expect(_TT.IDENTIFIER, "Expected variable name")
        self._expect(_TT.ASSIGN, "Expected '=' in variable declaration")
        value = self._parse_expression()
        return ast.VarDecl(
            line=type_token.line,
            column=type_token.column,
            var_type=type_token.lexeme,
            name=name.lexeme,
            value=value,
        )

    def _parse_assignment(self) -> ast.Assignment:
        name = self._expect(_TT.IDENTIFIER, "Expected an identifier")
        self._expect(_TT.ASSIGN, "Expected '=' in assignment")
        value = self._parse_expression()
        return ast.Assignment(
            line=name.line,
            column=name.column,
            name=name.lexeme,
            value=value,
        )

    def _parse_assignment_or_call(self) -> ast.Statement:
        name = self._advance()  # identifier
        if self._match(_TT.ASSIGN):
            value = self._parse_expression()
            return ast.Assignment(
                line=name.line, column=name.column, name=name.lexeme, value=value
            )
        if self._check(_TT.LPAREN):
            call = self._parse_call(name)
            return ast.CallStmt(line=name.line, column=name.column, call=call)
        raise self._error(
            self._peek(),
            f"Expected '=' or '(' after identifier {name.lexeme!r}",
        )

    def _parse_output(self) -> ast.OutputStmt:
        dikhao = self._advance()  # 'dikhao'
        self._expect(_TT.LPAREN, "Expected '(' after 'dikhao'")
        value = self._parse_expression()
        self._expect(_TT.RPAREN, "Expected ')' after 'dikhao' expression")
        return ast.OutputStmt(
            line=dikhao.line, column=dikhao.column, value=value
        )

    def _parse_if(self) -> ast.IfStmt:
        agar = self._advance()  # 'agar'
        self._expect(_TT.LPAREN, "Expected '(' after 'agar'")
        condition = self._parse_expression()
        self._expect(_TT.RPAREN, "Expected ')' after 'agar' condition")
        then_block = self._parse_block()

        elifs: List[Tuple[ast.Expr, ast.Block]] = []
        while self._match(_TT.KW_WARNA_AGAR):
            self._expect(_TT.LPAREN, "Expected '(' after 'warna_agar'")
            elif_condition = self._parse_expression()
            self._expect(_TT.RPAREN, "Expected ')' after 'warna_agar' condition")
            elifs.append((elif_condition, self._parse_block()))

        else_block: Optional[ast.Block] = None
        if self._match(_TT.KW_WARNA):
            else_block = self._parse_block()

        return ast.IfStmt(
            line=agar.line,
            column=agar.column,
            condition=condition,
            then_block=then_block,
            elifs=elifs,
            else_block=else_block,
        )

    def _parse_while(self) -> ast.WhileStmt:
        dohrao = self._advance()  # 'dohrao'
        self._expect(_TT.LPAREN, "Expected '(' after 'dohrao'")
        condition = self._parse_expression()
        self._expect(_TT.RPAREN, "Expected ')' after 'dohrao' condition")
        body = self._parse_block()
        return ast.WhileStmt(
            line=dohrao.line, column=dohrao.column, condition=condition, body=body
        )

    def _parse_for(self) -> ast.ForStmt:
        ginti = self._advance()  # 'ginti'
        self._expect(_TT.LPAREN, "Expected '(' after 'ginti'")

        if self._check(*_TYPE_TOKENS):
            init: ast.Statement = self._parse_declaration()
        elif self._check(_TT.IDENTIFIER):
            init = self._parse_assignment()
        else:
            raise self._error(
                self._peek(),
                "Expected a declaration or assignment in the 'ginti' initializer",
            )

        self._expect(_TT.SEMICOLON, "Expected ';' after the 'ginti' initializer")
        condition = self._parse_expression()
        self._expect(_TT.SEMICOLON, "Expected ';' after the 'ginti' condition")
        update = self._parse_assignment()
        self._expect(_TT.RPAREN, "Expected ')' after the 'ginti' clauses")
        body = self._parse_block()
        return ast.ForStmt(
            line=ginti.line,
            column=ginti.column,
            init=init,
            condition=condition,
            update=update,
            body=body,
        )

    def _parse_return(self) -> ast.ReturnStmt:
        wapas = self._advance()  # 'wapas'
        value: Optional[ast.Expr] = None
        if self._check(*_EXPRESSION_START_TOKENS):
            value = self._parse_expression()
        return ast.ReturnStmt(line=wapas.line, column=wapas.column, value=value)

    # ------------------------------------------------------------------
    # Expressions (precedence ladder, lowest to highest)
    # ------------------------------------------------------------------
    def _parse_expression(self) -> ast.Expr:
        return self._parse_or()

    def _parse_or(self) -> ast.Expr:
        expr = self._parse_and()
        while self._match(_TT.KW_YA):
            op = self._previous()
            right = self._parse_and()
            expr = ast.Binary(
                line=expr.line, column=expr.column, left=expr, op=op.lexeme, right=right
            )
        return expr

    def _parse_and(self) -> ast.Expr:
        expr = self._parse_equality()
        while self._match(_TT.KW_AUR):
            op = self._previous()
            right = self._parse_equality()
            expr = ast.Binary(
                line=expr.line, column=expr.column, left=expr, op=op.lexeme, right=right
            )
        return expr

    def _parse_equality(self) -> ast.Expr:
        expr = self._parse_relational()
        while self._check(_TT.EQ, _TT.NEQ):
            op = self._advance()
            right = self._parse_relational()
            expr = ast.Binary(
                line=expr.line, column=expr.column, left=expr, op=op.lexeme, right=right
            )
        return expr

    def _parse_relational(self) -> ast.Expr:
        expr = self._parse_additive()
        while self._check(_TT.LT, _TT.GT, _TT.LTE, _TT.GTE):
            op = self._advance()
            right = self._parse_additive()
            expr = ast.Binary(
                line=expr.line, column=expr.column, left=expr, op=op.lexeme, right=right
            )
        return expr

    def _parse_additive(self) -> ast.Expr:
        expr = self._parse_multiplicative()
        while self._check(_TT.PLUS, _TT.MINUS):
            op = self._advance()
            right = self._parse_multiplicative()
            expr = ast.Binary(
                line=expr.line, column=expr.column, left=expr, op=op.lexeme, right=right
            )
        return expr

    def _parse_multiplicative(self) -> ast.Expr:
        expr = self._parse_unary()
        while self._check(_TT.STAR, _TT.SLASH, _TT.PERCENT):
            op = self._advance()
            right = self._parse_unary()
            expr = ast.Binary(
                line=expr.line, column=expr.column, left=expr, op=op.lexeme, right=right
            )
        return expr

    def _parse_unary(self) -> ast.Expr:
        if self._check(_TT.KW_NAHI, _TT.MINUS):
            op = self._advance()
            operand = self._parse_unary()
            return ast.Unary(
                line=op.line, column=op.column, op=op.lexeme, operand=operand
            )
        return self._parse_primary()

    def _parse_primary(self) -> ast.Expr:
        token = self._peek()

        if self._match(_TT.INT):
            return ast.IntLiteral(
                line=token.line, column=token.column, value=token.literal
            )
        if self._match(_TT.STRING):
            return ast.StringLiteral(
                line=token.line, column=token.column, value=token.literal
            )
        if self._match(_TT.CHAR):
            return ast.CharLiteral(
                line=token.line, column=token.column, value=token.literal
            )
        if self._check(_TT.KW_LO):
            return self._parse_input()
        if self._match(_TT.IDENTIFIER):
            if self._check(_TT.LPAREN):
                return self._parse_call(token)
            return ast.Identifier(
                line=token.line, column=token.column, name=token.lexeme
            )
        if self._match(_TT.LPAREN):
            expr = self._parse_expression()
            self._expect(_TT.RPAREN, "Expected ')' after expression")
            return expr

        raise self._error(token, f"Unexpected token {token.lexeme!r} in expression")

    def _parse_call(self, name: Token) -> ast.Call:
        self._expect(_TT.LPAREN, "Expected '(' after function name")
        args: List[ast.Expr] = []
        if not self._check(_TT.RPAREN):
            args.append(self._parse_expression())
            while self._match(_TT.COMMA):
                args.append(self._parse_expression())
        self._expect(_TT.RPAREN, "Expected ')' after function arguments")
        return ast.Call(
            line=name.line, column=name.column, name=name.lexeme, args=args
        )

    def _parse_input(self) -> ast.Input:
        lo = self._advance()  # 'lo'
        self._expect(_TT.LPAREN, "Expected '(' after 'lo'")
        prompt = self._expect(_TT.STRING, "Expected a string prompt in 'lo(...)'")
        self._expect(_TT.RPAREN, "Expected ')' after the 'lo' prompt")
        return ast.Input(line=lo.line, column=lo.column, prompt=prompt.literal)


def parse(source: str) -> ast.Program:
    """Convenience helper: lex *source* and parse it into an AST."""
    tokens = Lexer(source).tokenize()
    return Parser(tokens).parse()
