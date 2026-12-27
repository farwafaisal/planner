"""Evaluates the AST against a TaskStore. No eval/exec: only known node types."""

import operator
from datetime import date

from . import ast_nodes as ast
from .errors import LimitError, ScriptError, SemanticError, TaskError
from .parsing import parse
from .store import Task, TaskStore

MAX_OUTPUT_LINES = 5000

_OPERATORS = {
    "=": operator.eq, "!=": operator.ne, "<": operator.lt,
    "<=": operator.le, ">": operator.gt, ">=": operator.ge,
}


class Interpreter:
    """Runs programs.

    Invariant: self.store satisfies the TaskStore invariant between statements.
    """

    def __init__(self, today: date = None):
        self.today = today or date.today()
        self.store = TaskStore()
        self.variables = {"today": self.today}
        self.output = []
        self._project = None

    def run(self, program: ast.Program) -> list:
        """Pre: program comes from parse(). Post: returns all output lines.

        Execution stops at the first error. Statements already executed stay
        applied, and the failing statement has no effect.
        """
        if not isinstance(program, ast.Program):
            raise TypeError("run() needs a Program")
        self._execute_all(program.statements)
        return self.output

    def _execute_all(self, statements) -> None:
        for statement in statements:
            handler = getattr(self, f"_do_{type(statement).__name__}", None)
            assert handler is not None, f"no handler for {type(statement).__name__}"
            try:
                handler(statement)
            except ScriptError as error:
                if not error.line:
                    error.line = statement.line
                raise

    def _emit(self, text: str) -> None:
        if len(self.output) >= MAX_OUTPUT_LINES:
            raise LimitError(f"script printed more than {MAX_OUTPUT_LINES} lines")
        self.output.append(text)

    # statements ------------------------------------------------------------
    def _do_AddTask(self, node):
        attrs = node.attributes
        task = Task(title=node.title, project=self._project)
        self._apply(task, attrs, self._due_of(attrs))
        self.store.add(task)

    def _do_UpdateTask(self, node):
        task = self.store.get(node.title)
        due = self._due_of(node.attributes)  # evaluate first: may fail
        self._apply(task, node.attributes, due)

    def _due_of(self, attrs):
        return None if attrs.due is None else self._as_date(attrs.due)

    @staticmethod
    def _apply(task, attrs, due):
        if attrs.priority is not None:
            task.priority = attrs.priority
        if due is not None:
            task.due = due
        if attrs.tags is not None:
            task.tags = attrs.tags

    def _do_ChangeState(self, node):
        change = getattr(self.store, node.action)
        if node.condition is None:
            change(node.title)
            return
        chosen = [t for t in self.store.all() if self._test(node.condition, t)]
        self._change_many(node.action, chosen)

    def _change_many(self, action, chosen):
        """All-or-nothing bulk change, retried in dependency order."""
        saved = {t.key: (t.done, t) for t in self.store.all()}
        order = list(saved)
        pending = list(chosen)
        change = getattr(self.store, action)
        while pending:
            failed, last_error = [], None
            for task in pending:
                try:
                    change(task.title)
                except TaskError as error:
                    failed.append(task)
                    last_error = error
            if len(failed) == len(pending):
                self.store.restore(saved, order)
                raise last_error
            pending = failed

    def _do_Depend(self, node):
        self.store.add_dependency(node.title, node.prerequisite)

    def _do_ListTasks(self, node):
        tasks = self.store.all()
        if node.condition is not None:
            tasks = [t for t in tasks if self._test(node.condition, t)]
        if node.sort_key == "priority":
            tasks.sort(key=lambda t: -t.priority)
        elif node.sort_key == "due":
            tasks.sort(key=lambda t: (t.due is None, t.due or date.max))
        elif node.sort_key == "title":
            tasks.sort(key=lambda t: t.key)
        for task in tasks:
            self._emit(self.format_task(task))
        if not tasks:
            self._emit("(no tasks)")

    def format_task(self, task: Task) -> str:
        box = "[x]" if task.done else "[ ]"
        parts = [box, task.title, f"({task.priority})"]
        if task.due:
            parts.append(f"due {task.due}")
        if task.project:
            parts.append(f"@{task.project}")
        parts.extend(f"#{tag}" for tag in task.tags)
        if not task.done and self.store.is_blocked(task):
            parts.append("<blocked>")
        return " ".join(parts)

    def _do_Print(self, node):
        self._emit("".join(str(self._value(part)) for part in node.parts))

    def _do_Let(self, node):
        if node.name == "today":
            raise SemanticError("'today' is read-only")
        self.variables[node.name] = node.value.value

    def _do_If(self, node):
        left, right = self._value(node.left), self._value(node.right)
        branch = node.then if self._compare(node.operator, left, right) else node.otherwise
        self._execute_all(branch)

    def _do_Project(self, node):
        previous, self._project = self._project, node.name
        try:
            self._execute_all(node.body)
        finally:
            self._project = previous

    # values and conditions --------------------------------------------------
    def _value(self, node):
        if isinstance(node, ast.Literal):
            return node.value
        if isinstance(node, ast.Variable):
            if node.name not in self.variables:
                raise SemanticError(f"'{node.name}' is not defined; use 'let' first", node.line)
            return self.variables[node.name]
        assert isinstance(node, ast.Count), "unknown value node"
        return sum(
            1 for t in self.store.all()
            if node.condition is None or self._test(node.condition, t)
        )

    def _as_date(self, node) -> date:
        value = self._value(node)
        if not isinstance(value, date):
            raise SemanticError(f"expected a date, got '{value}'", node.line)
        return value

    def _compare(self, op, left, right) -> bool:
        if type(left) is not type(right):
            raise SemanticError(f"cannot compare '{left}' with '{right}': different types")
        return _OPERATORS[op](left, right)

    def _test(self, node, task: Task) -> bool:
        if isinstance(node, ast.Not):
            return not self._test(node.operand, task)
        if isinstance(node, ast.BoolOp):
            left = self._test(node.left, task)
            if node.operator == "and":
                return left and self._test(node.right, task)
            return left or self._test(node.right, task)
        if isinstance(node, ast.Flag):
            if node.name == "done":
                return task.done
            if node.name == "blocked":
                return not task.done and self.store.is_blocked(task)
            return not task.done and task.due is not None and task.due < self.today
        if isinstance(node, ast.FieldCompare):
            if node.field == "due":
                wanted = self._as_date(node.value)
                return task.due is not None and _OPERATORS[node.operator](task.due, wanted)
            return self._compare(node.operator, task.priority, self._value(node.value))
        if isinstance(node, ast.HasTag):
            return node.tag in task.tags
        if isinstance(node, ast.TitleContains):
            return node.text.casefold() in task.key
        assert isinstance(node, ast.InProject), "unknown condition node"
        return (task.project or "").casefold() == node.name.casefold()


def run_source(source: str, today: date = None) -> list:
    """Parse and run a script, returning its output lines."""
    return Interpreter(today).run(parse(source))
