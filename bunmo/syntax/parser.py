from ..ast import node as nd
from ..scanner.token import TokenKind, TokenStack, Token
from ..reporter import stack
from ..reporter.panic import PanicState, PanicRegistry
import typing


def match(token: Token, *kinds: TokenKind) -> bool:
    """Return True if the token matches any of the given kinds."""
    return token.kind in kinds


class RecursiveDescentParser:
    def __init__(self,
                 tokens: TokenStack,
                 reporter_stack: stack.ErrorStack) -> None:
        self.tokens: TokenStack = tokens
        self.reporter: stack.ErrorStack = reporter_stack

    def __call__(self) -> nd.ProgramAST:
        ast = nd.ProgramAST([])
        self.parse_program(ast)
        return ast

    def parse_program(self, n: nd.CodeBlockAST):
        stmt = self.parse_statement()
        if stmt:
            assert self.tokens.peek().kind == TokenKind.EOF
            n.child(stmt)

        if match(self.tokens.peek(), TokenKind.END):
            self.tokens.next()
            return

        if match(self.tokens.peek(), TokenKind.EOF)\
                and not self.tokens.out_of_range():
            self.tokens.next()
            self.parse_program(n)

        if not match(self.tokens.peek(), TokenKind.EOF):
            self.tokens.next()
            self.parse_program(n)

    def parse_statement(self) -> nd.ExprAST | None:
        n = self.parse_function_defintion()
        if n:
            return n
        n = self.parse_variable_decl()
        if n:
            return n
        n = self.parse_variable_assignment()
        if n:
            return n
        n = self.parse_return()
        if n:
            return n
        n = self.parse_call()
        if n:
            return n
        return

    def parse_value_expr(self) -> nd.ExprAST | None:
        n = self.parse_call()
        if n:
            return n
        n = self.parse_binary_op()
        if n:
            return n

    def parse_call(self) -> nd.CallAST | None:
        if match(self.tokens.peek(), TokenKind.IDENTIFIER):
            if match(
                    self.tokens.lookahead(),
                    TokenKind.DOT, TokenKind.LPAREN):
                name = self.parse_identifier()
                assert name
                if match(self.tokens.peek(), TokenKind.LPAREN):
                    arguments = self.parse_call_argument_list()
                    if arguments is None:
                        cur = self.tokens.peek()
                        self.reporter.panic(
                            PanicState(
                                lineno=cur.lineno,
                                colno=(-1, -1),
                                msg="call doesn't have arguments...",
                                err=PanicRegistry.EXPECTED_CALL_ARGUMENTS,
                            )
                        )
                        return
                    return nd.CallAST(name, arguments)

    def parse_call_argument_list(self) -> typing.List[nd.ExprAST] | None:
        if match(self.tokens.peek(), TokenKind.LPAREN):
            self.tokens.next()
            result = []
            arg = self.parse_call_argument()

            while arg:
                result.append(arg)
                if match(self.tokens.peek(), TokenKind.COMMA):
                    self.tokens.next()
                arg = self.parse_call_argument()

            if not match(self.tokens.peek(), TokenKind.RPAREN):
                raise NotImplementedError("add syntax err.")
            else:
                self.tokens.next()

            return result

    def parse_call_argument(self) -> nd.CallArgumentAST | None:
        expr = self.parse_value_expr()
        if not expr:
            return

        if match(self.tokens.peek(), TokenKind.EQUALS):
            if not isinstance(expr, nd.IdentifierAST):
                cur = self.tokens.peek()
                self.reporter.panic(
                    PanicState(
                        lineno=cur.lineno,
                        colno=(-1, -1),
                        msg="key needs to be an identifier...",
                        err=PanicRegistry.INVALID_KEY,
                    )
                )
                return
            self.tokens.next()
            val = self.parse_value_expr()
            if not val:
                cur = self.tokens.peek()
                self.reporter.panic(
                    PanicState(
                        lineno=cur.lineno,
                        colno=cur.column,
                        msg="expected a value after key.",
                        err=PanicRegistry.NO_VALUE_AFTER_KEY,
                    )
                )
                return
            return nd.CallArgumentAST(key=expr, val=val)
        return nd.CallArgumentAST(val=expr, key=None)

    def parse_function_defintion(self):
        if match(self.tokens.peek(), TokenKind.FUNCTION):
            self.tokens.next()
            if match(self.tokens.eat(), TokenKind.AT_SIGN):
                name = self.parse_identifier()
                if not name:
                    cur = self.tokens.peek()
                    self.reporter.panic(
                        PanicState(
                            lineno=cur.lineno,
                            colno=cur.column,
                            msg="expected a name...",
                            err=PanicRegistry.BAD_FUNCTION_NAME,
                        )
                    )
                    return
                typeof = self.parse_path()
                if not typeof:
                    cur = self.tokens.peek()
                    self.reporter.panic(
                        PanicState(
                            lineno=cur.lineno,
                            colno=cur.column,
                            msg="expected a type.",
                            err=PanicRegistry.EXPECTED_TYPEOF,
                        )
                    )
                    return
                parameters = self.parse_function_parameter_list([])
                node = nd.FunctionAST(name, typeof, parameters)
                self.parse_program(node)
                return node

    def parse_function_parameter_list(self, params: list):
        if match(self.tokens.peek(), TokenKind.LPAREN):
            self.tokens.next()
            while True:
                parameter = self.parse_function_parameter()
                if parameter:
                    params.append(parameter)
                if match(self.tokens.peek(), TokenKind.COMMA):
                    self.tokens.next()
                    continue
                break
        if not match(self.tokens.peek(), TokenKind.RPAREN):
            cur = self.tokens.peek()
            self.reporter.critcal(
                PanicState(
                    lineno=cur.lineno,
                    colno=cur.column,
                    msg="expected right paren...",
                    err=PanicRegistry.BAD_SYNTAX,
                )
            )
            return
        self.tokens.next()
        return params

    def parse_function_parameter(self):
        name = self.parse_identifier()
        if name:
            typeof = self.parse_path()
            if not typeof:
                cur = self.tokens.peek()
                self.reporter.panic(
                    PanicState(
                        lineno=cur.lineno,
                        colno=cur.column,
                        msg="expected a type here.",
                        err=PanicRegistry.EXPECTED_TYPEOF,
                    )
                )
                return
            return nd.FunctionParameterAST(name, typeof)

    def parse_return(self):
        if match(self.tokens.peek(), TokenKind.RETURN):
            self.tokens.next()
            val = self.parse_value_expr()
            return nd.ReturnAST(val)

    def parse_variable_decl(self) -> nd.VariableDeclarationAST | None:
        if match(self.tokens.peek(), TokenKind.MUTABLE):
            self.tokens.next()
            var = self.parse_variable_decl()
            if not var:
                cur = self.tokens.peek()
                self.reporter.critcal(
                    PanicState(
                        lineno=cur.lineno,
                        colno=cur.column,
                        msg="expected variable.",
                        err=PanicRegistry.BAD_SYNTAX,
                    )
                )
                return
            var.mutable = True
            return var

        if match(self.tokens.peek(), TokenKind.IDENTIFIER):
            if match(self.tokens.lookahead(), TokenKind.LBRACKET):
                name = self.parse_identifier()
                assert name
                typeof = self.parse_path()
                if not typeof:
                    cur = self.tokens.peek()
                    self.reporter.critcal(
                        PanicState(
                            lineno=cur.lineno,
                            colno=cur.column,
                            msg="expected a type here.",
                            err=PanicRegistry.BAD_SYNTAX,
                        )
                    )
                    return
                if match(self.tokens.peek(), TokenKind.EQUALS):
                    self.tokens.next()
                    val = self.parse_value_expr()
                    if not val:
                        cur = self.tokens.peek()
                        self.reporter.panic(
                            PanicState(
                                lineno=cur.lineno,
                                colno=cur.column,
                                msg="bad value, what is this supposed to be?",
                                err=PanicRegistry.EXPECTED_VALUE,
                            )
                        )
                        return
                    return nd.VariableDeclarationAST(name, typeof, val)

    def parse_variable_assignment(self) -> nd.VariableAssignmentAST | None:
        if match(self.tokens.peek(), TokenKind.IDENTIFIER):
            if match(self.tokens.lookahead(), TokenKind.EQUALS):
                name = self.parse_identifier()
                assert name
                self.tokens.next()
                val = self.parse_binary_op()
                if not val:
                    cur = self.tokens.peek()
                    self.reporter.critcal(
                        PanicState(
                            lineno=cur.lineno,
                            colno=cur.column,
                            msg="bad value, what is this supposed to be?",
                            err=PanicRegistry.EXPECTED_VALUE,
                        )
                    )
                    return
                return nd.VariableAssignmentAST(name, val)

    def parse_path(self) -> nd.PathAST | None:
        if match(self.tokens.peek(), TokenKind.LBRACKET):
            self.tokens.next()
            ident = self.parse_identifier()
            assert ident
            pathseg = nd.PathAST(ident)
            s = self.parse_path()
            if s:
                pathseg.argument(s)
            if not match(self.tokens.peek(), TokenKind.RBRACKET):
                raise NotImplementedError()
            self.tokens.next()
            return pathseg

    def parse_binary_op(self) -> nd.ExprAST | None:
        node = self.parse_nt_expr()
        if match(self.tokens.peek(), TokenKind.PLUS):
            self.tokens.next()
            node = nd.AdditionOpAST(node, self.parse_binary_op())
        if match(self.tokens.peek(), TokenKind.MINUS):
            self.tokens.next()
            node = nd.SubtractionOpAST(node, self.parse_binary_op())
        if match(self.tokens.peek(), TokenKind.TIMES):
            self.tokens.next()
            node = nd.MulpulticationOpAST(node, self.parse_binary_op())
        if match(self.tokens.peek(), TokenKind.DIVIDE):
            self.tokens.next()
            node = nd.DivisionOpAST(node, self.parse_binary_op())

        return node

    def parse_nt_expr(self) -> nd.CallAST | nd.LiteralAST | None:
        return (
            self.parse_call()
            or self.parse_identifier()
            or self.parse_numeric()
            or self.parse_float()
            or self.parse_string()
        )

    def parse_numeric(self) -> nd.NumericLiteralAST | None:
        if match(self.tokens.peek(), TokenKind.NUMBER):
            return nd.NumericLiteralAST(self.tokens.eat())

    def parse_float(self) -> nd.FloatLiteralAST | None:
        if match(self.tokens.peek(), TokenKind.REAL):
            return nd.FloatLiteralAST(self.tokens.eat())

    def parse_identifier(self) -> nd.IdentifierAST | None:
        if match(self.tokens.peek(), TokenKind.IDENTIFIER):
            return nd.IdentifierAST(self.tokens.eat())

    def parse_string(self) -> nd.StringLiteralAST | None:
        if match(self.tokens.peek(), TokenKind.STRING_LITERAL):
            return nd.StringLiteralAST(self.tokens.eat())