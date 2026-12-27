"""Source text -> AST, with readable syntax errors and resource limits."""

from antlr4 import CommonTokenStream, InputStream, Token
from antlr4.error.ErrorListener import ErrorListener

from . import ast_nodes as ast
from .ast_builder import AstBuilder
from .errors import LimitError, SyntaxErrors, SyntaxIssue
from .generated.TaskScriptLexer import TaskScriptLexer
from .generated.TaskScriptParser import TaskScriptParser

MAX_SOURCE_CHARS = 100_000
MAX_TOKENS = 20_000
MAX_NESTING = 30
MAX_ERRORS = 10

_FRIENDLY_NAMES = {
    "SEMI": "';'", "STRING": "a quoted text", "IDENT": "a name", "NUMBER": "a number",
    "DATE": "a date (YYYY-MM-DD)", "LBRACE": "'{'", "RBRACE": "'}'",
    "LBRACK": "'['", "RBRACK": "']'", "LPAREN": "'('", "RPAREN": "')'",
    "ASSIGN": "'='", "COMMA": "','", "EOF": "end of file",
}


class _Collector(ErrorListener):
    def __init__(self, source: str):
        super().__init__()
        self.lines = source.split("\n")
        self.issues = []

    def add(self, line: int, column: int, message: str) -> None:
        if len(self.issues) >= MAX_ERRORS:
            return
        text = self.lines[line - 1] if 0 < line <= len(self.lines) else ""
        self.issues.append(
            SyntaxIssue(line, column + 1, message, text.rstrip("\r").replace("\t", " "))
        )

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):
        found = "end of file"
        if offendingSymbol is not None and offendingSymbol.type != Token.EOF:
            found = f"'{offendingSymbol.text}'"
        expected = recognizer.getExpectedTokens() if e is None else e.getExpectedTokens()
        names = self._expected_names(recognizer, expected)
        if msg.startswith("missing"):
            message = f"missing {names} before {found}"
        else:
            message = f"unexpected {found}; expected {names}"
        self.add(line, column, message)

    @staticmethod
    def _expected_names(recognizer, interval_set) -> str:
        names = []
        for interval in interval_set.intervals or []:
            for token_type in interval:
                if token_type == Token.EOF:
                    names.append("end of file")
                    continue
                symbol = recognizer.symbolicNames[token_type]
                names.append(_FRIENDLY_NAMES.get(symbol, f"'{symbol.lower()}'"))
        if len(names) > 6:
            names = names[:6] + ["..."]
        return " or ".join(names) if names else "something else"


def _check_tokens(tokens, collector: _Collector) -> None:
    """Report lexical errors and enforce size and nesting limits."""
    if len(tokens) > MAX_TOKENS:
        raise LimitError(f"script has more than {MAX_TOKENS} tokens")
    depth = 0
    nots = 0  # length of the current run of consecutive 'not'
    for token in tokens:
        nots = nots + 1 if token.type == TaskScriptLexer.NOT else 0
        if token.type == TaskScriptLexer.UNTERMINATED_STRING:
            collector.add(token.line, token.column,
                          "text is missing its closing quote, or uses an unknown escape")
        elif token.type == TaskScriptLexer.UNKNOWN_CHAR:
            collector.add(token.line, token.column, f"unknown character {token.text!r}")
        elif token.type in (TaskScriptLexer.LBRACE, TaskScriptLexer.LPAREN):
            depth += 1
        elif token.type in (TaskScriptLexer.RBRACE, TaskScriptLexer.RPAREN):
            depth -= 1
        if depth + nots > MAX_NESTING:
            raise LimitError(f"nesting is deeper than {MAX_NESTING} levels",
                             token.line, token.column + 1)


def parse(source: str) -> ast.Program:
    """Parse a script.

    Precondition:  source is a str.
    Postcondition: returns a Program, or raises a ScriptError; never returns a
                   partial tree.
    """
    if not isinstance(source, str):
        raise TypeError("source must be a str")
    if len(source) > MAX_SOURCE_CHARS:
        raise LimitError(f"script is longer than {MAX_SOURCE_CHARS} characters")

    collector = _Collector(source)
    lexer = TaskScriptLexer(InputStream(source))
    lexer.removeErrorListeners()
    stream = CommonTokenStream(lexer)
    stream.fill()
    _check_tokens(stream.tokens, collector)
    if collector.issues:
        raise SyntaxErrors(collector.issues)

    parser = TaskScriptParser(stream)
    parser.removeErrorListeners()
    parser.addErrorListener(collector)
    try:
        tree = parser.program()
        if collector.issues:
            raise SyntaxErrors(collector.issues)
        return AstBuilder().visit(tree)
    except RecursionError:
        raise LimitError("expression is too long or too deeply nested") from None
