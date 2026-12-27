"""Exception hierarchy. Every error a user can cause derives from ScriptError."""

from dataclasses import dataclass


class ScriptError(Exception):
    """Base class of all errors reported to the script author."""

    kind = "Error"

    def __init__(self, message: str, line: int = 0, column: int = 0):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def __str__(self) -> str:
        if not self.line:
            return f"{self.kind}: {self.message}"
        where = f"line {self.line}" + (f", column {self.column}" if self.column else "")
        return f"{self.kind} at {where}: {self.message}"


class SemanticError(ScriptError):
    """Grammatically correct but meaningless, e.g. an impossible date."""

    kind = "Semantic error"


class TaskError(ScriptError):
    """An operation that would break a rule of the task list."""

    kind = "Task error"


class LimitError(ScriptError):
    """The input exceeds a safety limit."""

    kind = "Limit error"


@dataclass(frozen=True)
class SyntaxIssue:
    line: int
    column: int
    message: str
    source_line: str

    def __str__(self) -> str:
        caret = " " * (self.column - 1) + "^"
        return (
            f"Syntax error at line {self.line}, column {self.column}: {self.message}\n"
            f"    {self.source_line}\n"
            f"    {caret}"
        )


class SyntaxErrors(ScriptError):
    """All syntax errors found in one script."""

    kind = "Syntax error"

    def __init__(self, issues: list):
        assert issues, "SyntaxErrors needs at least one issue"
        super().__init__(issues[0].message, issues[0].line, issues[0].column)
        self.issues = list(issues)

    def __str__(self) -> str:
        return "\n".join(str(issue) for issue in self.issues)
