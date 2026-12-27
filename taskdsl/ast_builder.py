"""Turns the ANTLR parse tree into our AST and validates literal values.

Precondition: the parse tree was produced without any syntax error.
Postcondition: the result is a well-formed ast_nodes.Program.
"""

from datetime import date

from . import ast_nodes as ast
from .errors import SemanticError
from .generated.TaskScriptParser import TaskScriptParser
from .generated.TaskScriptVisitor import TaskScriptVisitor

MAX_TEXT_LENGTH = 200
MAX_NUMBER_DIGITS = 9


def _text(token, name: bool = True) -> str:
    """Decode a quoted STRING token and reject oversized text.

    Names (titles, tags, projects) are trimmed and must not be blank; other
    text is kept exactly as written.
    """
    value = token.text[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    line, column = token.line, token.column + 1
    if name and not value.strip():
        raise SemanticError("text in quotes must not be empty", line, column)
    if len(value) > MAX_TEXT_LENGTH:
        raise SemanticError(f"text is longer than {MAX_TEXT_LENGTH} characters", line, column)
    if not value.isprintable():
        raise SemanticError("text must not contain control characters", line, column)
    return value.strip() if name else value


def _date(token) -> date:
    try:
        return date.fromisoformat(token.text)
    except ValueError:
        raise SemanticError(
            f"'{token.text}' is not a real calendar date", token.line, token.column + 1
        ) from None


class AstBuilder(TaskScriptVisitor):
    def visitProgram(self, ctx):
        return ast.Program(1, self._statements(ctx))

    def _statements(self, ctx):
        return tuple(self.visit(statement) for statement in ctx.statement())

    def visitStatement(self, ctx):
        return self.visit(ctx.getChild(0))

    def visitAddStmt(self, ctx):
        return ast.AddTask(
            ctx.start.line, _text(ctx.STRING().symbol), self._attributes(ctx)
        )

    def visitUpdateStmt(self, ctx):
        return ast.UpdateTask(
            ctx.start.line, _text(ctx.STRING().symbol), self._attributes(ctx)
        )

    def _attributes(self, ctx) -> ast.Attributes:
        found = {}
        for item in ctx.attribute():
            name = item.start.text
            if name in found:
                raise SemanticError(
                    f"'{name}' is given twice", item.start.line, item.start.column + 1
                )
            if isinstance(item, TaskScriptParser.PriorityAttrContext):
                found[name] = ast.Priority[item.priorityLevel().getText().upper()]
            elif isinstance(item, TaskScriptParser.DueAttrContext):
                found[name] = self.visit(item.dateValue())
            else:
                tags = (self._tag(tag) for tag in item.tag())
                found[name] = tuple(dict.fromkeys(tags))
        return ast.Attributes(
            ctx.start.line, found.get("priority"), found.get("due"), found.get("tags")
        )

    def _tag(self, ctx) -> str:
        if ctx.STRING():
            return _text(ctx.STRING().symbol).lower()
        return ctx.getText().lower()

    def visitDateValue(self, ctx):
        if ctx.DATE():
            return ast.Literal(ctx.start.line, _date(ctx.DATE().symbol))
        return ast.Variable(ctx.start.line, ctx.getText())

    def visitStateStmt(self, ctx):
        action = ctx.action.text
        target = ctx.target()
        if isinstance(target, TaskScriptParser.OneTargetContext):
            return ast.ChangeState(ctx.start.line, action, _text(target.STRING().symbol), None)
        return ast.ChangeState(ctx.start.line, action, None, self.visit(target.condition()))

    def visitDependStmt(self, ctx):
        return ast.Depend(
            ctx.start.line, _text(ctx.STRING(0).symbol), _text(ctx.STRING(1).symbol)
        )

    def visitListStmt(self, ctx):
        condition = self.visit(ctx.condition()) if ctx.condition() else None
        sort_key = ctx.sortKey().getText() if ctx.sortKey() else None
        return ast.ListTasks(ctx.start.line, condition, sort_key)

    def visitPrintStmt(self, ctx):
        return ast.Print(ctx.start.line, tuple(self.visit(v) for v in ctx.value()))

    def visitLetStmt(self, ctx):
        return ast.Let(ctx.start.line, ctx.IDENT().getText(), self.visit(ctx.literal()))

    def visitIfStmt(self, ctx):
        comparison = ctx.comparisonExpr()
        blocks = ctx.block()
        return ast.If(
            ctx.start.line,
            self.visit(comparison.value(0)),
            comparison.compOp().getText(),
            self.visit(comparison.value(1)),
            self._statements(blocks[0]),
            self._statements(blocks[1]) if len(blocks) > 1 else (),
        )

    def visitProjectBlock(self, ctx):
        return ast.Project(
            ctx.start.line, _text(ctx.STRING().symbol), self._statements(ctx.block())
        )

    # values ----------------------------------------------------------------
    def visitLiteral(self, ctx):
        line = ctx.start.line
        if ctx.STRING():
            return ast.Literal(line, _text(ctx.STRING().symbol, name=False))
        if ctx.NUMBER():
            if len(ctx.getText()) > MAX_NUMBER_DIGITS:
                raise SemanticError("number is too large", line, ctx.start.column + 1)
            return ast.Literal(line, int(ctx.getText()))
        if ctx.DATE():
            return ast.Literal(line, _date(ctx.DATE().symbol))
        return ast.Literal(line, ast.Priority[ctx.getText().upper()])

    def visitLiteralValue(self, ctx):
        return self.visit(ctx.literal())

    def visitVariableValue(self, ctx):
        return ast.Variable(ctx.start.line, ctx.getText())

    def visitCountValue(self, ctx):
        condition = self.visit(ctx.condition()) if ctx.condition() else None
        return ast.Count(ctx.start.line, condition)

    # conditions ------------------------------------------------------------
    def visitNotCond(self, ctx):
        return ast.Not(ctx.start.line, self.visit(ctx.condition()))

    def visitAndCond(self, ctx):
        return self._bool_op(ctx, "and")

    def visitOrCond(self, ctx):
        return self._bool_op(ctx, "or")

    def _bool_op(self, ctx, operator):
        return ast.BoolOp(
            ctx.start.line, operator,
            self.visit(ctx.condition(0)), self.visit(ctx.condition(1)),
        )

    def visitParenCond(self, ctx):
        return self.visit(ctx.condition())

    def visitDoneCond(self, ctx):
        return ast.Flag(ctx.start.line, "done")

    def visitOverdueCond(self, ctx):
        return ast.Flag(ctx.start.line, "overdue")

    def visitBlockedCond(self, ctx):
        return ast.Flag(ctx.start.line, "blocked")

    def visitPriorityCond(self, ctx):
        line = ctx.start.line
        if ctx.IDENT():
            value = ast.Variable(line, ctx.IDENT().getText())
        else:
            value = ast.Literal(line, ast.Priority[ctx.priorityLevel().getText().upper()])
        return ast.FieldCompare(line, "priority", ctx.compOp().getText(), value)

    def visitDueCond(self, ctx):
        return ast.FieldCompare(
            ctx.start.line, "due", ctx.compOp().getText(), self.visit(ctx.dateValue())
        )

    def visitTagCond(self, ctx):
        return ast.HasTag(ctx.start.line, self._tag(ctx.tag()))

    def visitTitleCond(self, ctx):
        return ast.TitleContains(ctx.start.line, _text(ctx.STRING().symbol))

    def visitProjectCond(self, ctx):
        return ast.InProject(ctx.start.line, _text(ctx.STRING().symbol))
