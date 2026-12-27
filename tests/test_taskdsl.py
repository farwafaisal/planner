"""Unit tests: valid input, invalid input, rules, limits and the command line."""

from datetime import date
from pathlib import Path

import pytest

from taskdsl import (Interpreter, LimitError, SemanticError, SyntaxErrors,
                     TaskError, parse, run_source)
from taskdsl import ast_nodes as ast
from taskdsl.__main__ import main

TODAY = date(2026, 12, 28)
ROOT = Path(__file__).resolve().parent.parent


def run(source):
    return run_source(source, TODAY)


def store_of(source):
    interpreter = Interpreter(TODAY)
    interpreter.run(parse(source))
    return interpreter.store


# ------------------------------------------------------------- valid input
def test_empty_script_is_valid():
    assert run("  # only a comment\n") == []


def test_add_and_list_with_all_attributes():
    out = run('add task "A" priority high due 2027-01-01 tags [X, x, "y z"]; list;')
    assert out == ["[ ] A (high) due 2027-01-01 #x #y z"]


def test_defaults_and_escaped_quotes():
    assert run(r'add task "Say \"hi\""; list;') == ['[ ] Say "hi" (medium)']


def test_ast_shape():
    program = parse('add task "A" priority low; list where not done sort by due;')
    add, listing = program.statements
    assert isinstance(add, ast.AddTask) and add.attributes.priority == ast.Priority.LOW
    assert isinstance(listing.condition, ast.Not) and listing.sort_key == "due"


def test_and_binds_tighter_than_or():
    condition = parse("list where done or overdue and blocked;").statements[0].condition
    assert condition.operator == "or"
    assert condition.right.operator == "and"


def test_sort_by_priority_and_due():
    script = ('add task "late" priority low due 2027-02-01;'
              'add task "none" priority urgent;'
              'add task "soon" due 2027-01-01;')
    assert [line.split()[2] for line in run(script + "list sort by priority;")] == [
        "none", "soon", "late"]
    assert [line.split()[2] for line in run(script + "list sort by due;")] == [
        "soon", "late", "none"]


def test_overdue_uses_today_and_ignores_done():
    script = ('add task "old" due 2026-01-01; add task "older" due 2025-01-01;'
              'complete "older"; print count(overdue);')
    assert run(script) == ["1"]


def test_variables_and_if_else():
    script = ('let limit = 1; add task "A"; if count > limit { print "many"; }'
              ' else { print "few"; }')
    assert run(script) == ["few"]


def test_printed_text_keeps_its_spaces():
    assert run('print "a: " + 1 + " b";') == ["a: 1 b"]


def test_project_block_and_filter():
    script = 'project "Uni" { add task "A"; } add task "B"; list where project = "uni";'
    assert run(script) == ["[ ] A (medium) @Uni"]


def test_update_and_title_search():
    script = 'add task "Read book"; update "read book" priority urgent; list where title contains "BOOK";'
    assert run(script) == ["[ ] Read book (urgent)"]


def test_bulk_complete_follows_dependency_order():
    store = store_of('add task "B"; add task "A"; depend "B" on "A";'
                     'complete all where not done;')
    assert all(task.done for task in store.all())


def test_blocked_flag_and_reopen():
    store = store_of('add task "A"; add task "B"; depend "B" on "A";'
                     'complete "A"; complete "B"; reopen "B"; reopen "A";')
    assert store.is_blocked(store.get("B"))


def test_demo_sample_runs():
    out = run((ROOT / "samples" / "demo.todo").read_text(encoding="utf-8"))
    assert "Great, 3 tasks done" in out


# ----------------------------------------------------------- invalid input
@pytest.mark.parametrize("source, fragment", [
    ('add task "A"', "';'"),
    ('add task A;', "quoted text"),
    ('list where ;', "expected"),
    ('add task "A" priority huge;', "'huge'"),
    ('add task "oops;', "closing quote"),
    ('add task "A"; @', "unknown character"),
    ('if 1 = 1 { print "x";', "end of file"),
])
def test_syntax_errors_are_explained(source, fragment):
    with pytest.raises(SyntaxErrors) as caught:
        parse(source)
    assert fragment in str(caught.value)


def test_syntax_error_reports_position_and_caret():
    with pytest.raises(SyntaxErrors) as caught:
        parse('list;\n  add "A";')
    issue = caught.value.issues[0]
    assert (issue.line, issue.column) == (2, 7)
    assert str(issue).endswith("\n" + " " * 10 + "^")


def test_several_errors_are_reported_together():
    source = (ROOT / "samples" / "syntax_errors.todo").read_text(encoding="utf-8")
    with pytest.raises(SyntaxErrors) as caught:
        parse(source)
    assert len(caught.value.issues) >= 2


@pytest.mark.parametrize("source", [
    'add task "A" due 2026-02-30;',
    'add task "  ";',
    'add task "A" priority low priority high;',
    'add task "A" due nowhere;',
    'let today = 2027-01-01;',
    'if 1 = "1" { }',
    'add task "A" priority low; list where priority = missing;',
])
def test_semantic_errors(source):
    with pytest.raises(SemanticError):
        run(source)


@pytest.mark.parametrize("source, fragment", [
    ('add task "A"; add task "a";', "already exists"),
    ('complete "ghost";', "no task"),
    ('add task "A"; depend "A" on "A";', "cycle"),
    ('add task "A"; add task "B"; depend "A" on "B"; depend "B" on "A";', "cycle"),
    ('add task "A"; add task "B"; depend "B" on "A"; complete "B";', "before"),
    ('add task "A"; add task "B"; depend "B" on "A"; remove "A";', "needed by"),
])
def test_task_rules(source, fragment):
    with pytest.raises(TaskError) as caught:
        run(source)
    assert fragment in caught.value.message


def test_error_carries_line_number_and_keeps_earlier_work():
    interpreter = Interpreter(TODAY)
    with pytest.raises(TaskError) as caught:
        interpreter.run(parse('add task "A";\n\ncomplete "B";'))
    assert caught.value.line == 3
    assert len(interpreter.store) == 1


def test_failed_bulk_change_is_rolled_back():
    interpreter = Interpreter(TODAY)
    script = ('add task "A"; add task "B" tags [t]; add task "C" tags [t];'
              'depend "C" on "A"; complete all where tag has t;')
    with pytest.raises(TaskError):
        interpreter.run(parse(script))
    assert not any(task.done for task in interpreter.store.all())


def test_failed_update_changes_nothing():
    interpreter = Interpreter(TODAY)
    with pytest.raises(SemanticError):
        interpreter.run(parse('add task "A"; update "A" priority urgent due nowhere;'))
    assert interpreter.store.get("A").priority == ast.Priority.MEDIUM


# --------------------------------------------------- limits and interfaces
@pytest.mark.parametrize("source", [
    "#" * 100_001,
    "list where " + "(" * 40 + "done" + ")" * 40 + ";",
    "list where " + "not " * 40 + "done;",
    "list where " + " or ".join(["done"] * 3000) + ";",
])
def test_resource_limits(source):
    with pytest.raises(LimitError):
        run(source)


def test_many_separate_nots_are_allowed():
    assert run("list where not done;" * 50) == ["(no tasks)"] * 50


def test_parse_rejects_non_text():
    with pytest.raises(TypeError):
        parse(None)


def test_command_line_exit_codes(capsys, tmp_path):
    good = str(ROOT / "samples" / "demo.todo")
    assert main(["run", good, "--today", "2026-12-28"]) == 0
    assert main(["ast", good]) == 0
    assert main(["run", str(ROOT / "samples" / "rule_violation.todo")]) == 1
    assert main(["check", str(tmp_path / "missing.todo")]) == 2
    captured = capsys.readouterr()
    assert "trying to finish Code first" in captured.out
    assert "Task error at line 5" in captured.err
