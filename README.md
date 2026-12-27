# TaskScript - an advanced to-do list interpreter (ANTLR 4 + Python)

Software Construction lab, Option A: Parser and Robust Module Construction.

TaskScript is a small language for managing tasks: priorities, due dates, tags,
projects, dependencies, filters, variables and `if/else`.

```
project "SCD Lab" {
    add task "Write grammar" priority high due 2026-12-27 tags [antlr];
    add task "Build AST" priority high;
}
depend "Build AST" on "Write grammar";
complete all where tag has antlr;
list where not done sort by due;
```

## Run it (Python 3.10+)

```
pip install -r requirements.txt
python -m taskdsl run samples/demo.todo --today 2026-12-28
python -m taskdsl ast samples/rule_violation.todo
python -m taskdsl run samples/syntax_errors.todo
python -m pytest -v
```

Commands: `run`, `check` (syntax only), `ast` (print the tree).
Exit codes: 0 success, 1 script error, 2 file or usage error.
The generated parser is committed, so Java is **not** needed to run or test.

## Web interface

```
python -m taskdsl.web
```

Then open http://127.0.0.1:8765. It shows a timeline and a priority board,
filters, the script editor, printed output and the syntax tree. Every button
adds a TaskScript statement to the script, so the same parser and task rules
apply. The server listens on this computer only and needs no extra packages.
The layout is inspired by a medical dashboard concept by Ron Design.

![Timeline](docs/screenshots/6_web_timeline.png)

## Deploy on Vercel

Import the repository in Vercel and deploy it with the default settings.
`vercel.json` serves `taskdsl/ui` as the site, and `api/` holds the two Python
functions. Anyone with the link can run scripts, within the interpreter's limits.

## Regenerate the parser (only after editing the grammar; needs Java)

```
cd grammar
java -jar antlr-4.13.2-complete.jar -Dlanguage=Python3 -visitor -no-listener -o ../taskdsl/generated TaskScript.g4
```

## Layout

| Path | Content |
|---|---|
| `grammar/TaskScript.g4` | lexer and parser rules |
| `taskdsl/parsing.py` | syntax errors and input limits |
| `taskdsl/ast_nodes.py`, `ast_builder.py` | AST and validation |
| `taskdsl/interpreter.py`, `store.py` | evaluation and task rules |
| `taskdsl/web.py`, `taskdsl/ui/` | local web interface |
| `tests/` | unit tests (valid, invalid, rules, limits, CLI) |
| `docs/SPECIFICATION.md` | language, preconditions, postconditions, invariants |
| `docs/screenshots/` | sample runs |
| `.github/workflows/ci.yml` | CI: regenerate parser, run tests |

## Construction practices

* **Clean code:** parsing, AST, evaluation and rules are separate modules.
* **Defensive programming:** explicit validation, a typed error hierarchy, atomic changes.
* **Testing:** pytest, run in CI on every push.
* **Debugging:** defects found and fixed during testing:
  * the demo script lacked a `;` after `let` (reported by the parser);
  * printed text lost its leading and trailing spaces because every string was
    trimmed; only names are trimmed now, with a regression test.
* **AI assistance:** the code was written with an AI tool (Claude). It was checked
  by running the tests and the sample scripts; review it before relying on it.
