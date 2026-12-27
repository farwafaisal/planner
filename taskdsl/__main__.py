"""Command line: python -m taskdsl {run,check,ast} FILE [--today YYYY-MM-DD]"""

import argparse
import sys
from datetime import date
from pathlib import Path

from .ast_nodes import dump
from .errors import LimitError, ScriptError
from .interpreter import Interpreter
from .parsing import MAX_SOURCE_CHARS, parse

EXIT_OK, EXIT_SCRIPT_ERROR, EXIT_USAGE = 0, 1, 2


def _read(path: Path) -> str:
    if path.stat().st_size > MAX_SOURCE_CHARS * 4:
        raise LimitError("file is too large")
    return path.read_text(encoding="utf-8-sig")


def main(argv=None) -> int:
    cli = argparse.ArgumentParser(prog="taskdsl", description="TaskScript interpreter")
    cli.add_argument("command", choices=["run", "check", "ast"])
    cli.add_argument("file", type=Path)
    cli.add_argument("--today", type=date.fromisoformat, help="fix the current date")
    args = cli.parse_args(argv)

    interpreter = Interpreter(args.today)
    try:
        program = parse(_read(args.file))
        if args.command == "ast":
            print(dump(program))
        elif args.command == "check":
            print("OK: no syntax errors")
        else:
            try:
                interpreter.run(program)
            finally:
                # Show what was printed before a failure.
                for line in interpreter.output:
                    print(line, flush=True)
    except ScriptError as error:
        print(error, file=sys.stderr)
        return EXIT_SCRIPT_ERROR
    except (OSError, UnicodeDecodeError) as error:
        print(f"Cannot read {args.file}: {error}", file=sys.stderr)
        return EXIT_USAGE
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
