# TaskScript specification

## Language

A script is a list of statements. `#` starts a comment. Simple statements end with `;`.

| Statement | Form |
|---|---|
| Add | `add task "T" [priority P] [due D] [tags [a, "b c"]];` |
| Update | `update "T" priority P \| due D \| tags [...];` (at least one) |
| State | `complete \| reopen \| remove` + `"T";` or `all where C;` |
| Dependency | `depend "T" on "U";` |
| List | `list [where C] [sort by priority \| due \| title];` |
| Print | `print V + V + ...;` |
| Variable | `let name = literal;` |
| Branch | `if V op V { ... } else { ... }` |
| Grouping | `project "N" { ... }` |

* `P`: `low`, `medium` (default), `high`, `urgent`
* `D`: `YYYY-MM-DD` or a date variable (`today` is predefined and read-only)
* `C`: `done`, `overdue`, `blocked`, `priority op P`, `due op D`, `tag has x`,
  `title contains "x"`, `project = "x"`, combined with `not`, `and`, `or`, `( )`.
  Precedence: `not`, then `and`, then `or`.
* `V`: a literal, a variable, `count`, or `count(C)`
* `op`: `= != < <= > >=`. Both sides must have the same type.

Titles, tags and project names are trimmed. Titles and projects ignore case.

## Processing pipeline

source -> ANTLR lexer -> token checks -> ANTLR parser -> parse tree ->
`AstBuilder` (visitor) -> immutable AST -> `Interpreter` -> `TaskStore`

## Contracts of the core classes

### `parse(source)`
* **Precondition:** `source` is a `str`.
* **Postcondition:** returns a complete `Program`, or raises a `ScriptError`. No partial tree.

### `AstBuilder`
* **Precondition:** the parse tree has no syntax errors.
* **Postcondition:** every date is a real date, names are not blank, no attribute is repeated.

### `Interpreter`
* **Precondition:** `run` receives a `Program`.
* **Postcondition:** returns the output lines; stops at the first error.
* **Invariant:** between statements the `TaskStore` invariant holds. A failing
  statement changes nothing, including bulk `all where` changes (rolled back).

### `TaskStore`
**Invariant** (asserted by `check_invariant`):

1. Titles are unique, ignoring case.
2. Every dependency refers to a stored task.
3. The dependency graph has no cycle.
4. A completed task has only completed prerequisites.
5. At most 1000 tasks.

| Method | Precondition | Postcondition |
|---|---|---|
| `add` | title unused, store not full, task open with no dependencies | task stored |
| `complete` | task exists, prerequisites done | task done |
| `reopen` | task exists, no done task depends on it | task open |
| `remove` | task exists, nothing depends on it | task gone |
| `add_dependency` | both exist, no cycle, not (done task on open prerequisite) | edge added |

A broken precondition raises `TaskError` and leaves the store unchanged.

## Error handling

| Error | Meaning |
|---|---|
| `SyntaxErrors` | lexical and grammar errors, with line, column and a caret; up to 10 |
| `SemanticError` | bad date, unknown variable, type mismatch, repeated attribute |
| `TaskError` | a task rule would be broken |
| `LimitError` | input too large or too deeply nested |

`assert` is used only for internal invariants. User input is always checked with
explicit exceptions, so `python -O` does not disable validation.

## Secure coding

* The interpreter never uses `eval` or `exec`; it handles only known AST types.
* A script cannot access files, the network or the operating system.
* Limits: 100,000 characters, 20,000 tokens, 30 nesting levels, 1000 tasks,
  200 characters per text, 5000 output lines.
* Control characters in quoted text are rejected (no terminal escape injection).
