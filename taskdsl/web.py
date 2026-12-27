"""Local web interface: python -m taskdsl.web [--port 8765]

The server is a thin layer over the interpreter. It keeps no state: every
request sends the whole script and receives the resulting task list.

Security: listens on 127.0.0.1 only, accepts only local Host headers (against
DNS rebinding) and only JSON bodies (against cross-site form posts), limits the
body size and serves a fixed list of files.
"""

import argparse
import json
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .ast_nodes import dump
from .errors import ScriptError, SyntaxErrors
from .interpreter import Interpreter
from .parsing import MAX_SOURCE_CHARS, parse

UI_DIR = Path(__file__).resolve().parent / "ui"
DEMO = Path(__file__).resolve().parent.parent / "samples" / "planner.todo"
MAX_BODY_BYTES = MAX_SOURCE_CHARS * 4 + 1000
STATIC = {
    "/": ("index.html", "text/html"),
    "/app.css": ("app.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
}


def evaluate(source: str, today: date) -> dict:
    """Run a script and describe the result.

    Precondition:  source is a str, today is a date.
    Postcondition: returns a JSON-ready dict. Script errors are reported in
                   "error"; tasks created before the failure are still listed.
    """
    interpreter = Interpreter(today)
    tree, error = "", None
    try:
        program = parse(source)
        tree = dump(program)
        interpreter.run(program)
    except ScriptError as problem:
        issues = problem.issues if isinstance(problem, SyntaxErrors) else [problem]
        error = {"message": str(problem), "line": issues[0].line}

    store = interpreter.store
    titles = {task.key: task.title for task in store.all()}
    tasks = [
        {
            "title": task.title,
            "priority": str(task.priority),
            "due": task.due.isoformat() if task.due else None,
            "tags": list(task.tags),
            "project": task.project,
            "done": task.done,
            "blocked": not task.done and store.is_blocked(task),
            "overdue": not task.done and task.due is not None and task.due < today,
            "needs": sorted(titles[key] for key in task.depends_on),
        }
        for task in store.all()
    ]
    return {
        "today": today.isoformat(), "tasks": tasks,
        "output": interpreter.output, "tree": tree, "error": error,
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "TaskScript"
    timeout = 10

    def _local_host(self) -> bool:
        port = self.server.server_address[1]
        return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, data: dict) -> None:
        self._send(status, json.dumps(data).encode("utf-8"), "application/json")

    def do_GET(self):
        if not self._local_host():
            self._json(403, {"error": "forbidden host"})
        elif self.path == "/api/demo":
            self._json(200, {"source": DEMO.read_text(encoding="utf-8")})
        elif self.path in STATIC:
            name, content_type = STATIC[self.path]
            self._send(200, (UI_DIR / name).read_bytes(), content_type)
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if not self._local_host():
            return self._json(403, {"error": "forbidden host"})
        if self.path != "/api/run":
            return self._json(404, {"error": "not found"})
        if self.headers.get_content_type() != "application/json":
            return self._json(415, {"error": "JSON required"})
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self._json(411, {"error": "length required"})
        if not 0 < length <= MAX_BODY_BYTES:
            return self._json(413, {"error": "script is too large"})
        try:
            request = json.loads(self.rfile.read(length).decode("utf-8"))
            source = request["source"]
            today = date.fromisoformat(request["today"]) if request.get("today") else date.today()
            if not isinstance(source, str):
                raise TypeError("source must be text")
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            return self._json(400, {"error": "bad request"})
        self._json(200, evaluate(source, today))

    def log_message(self, *args):
        pass


class HostedHandler(Handler):
    """For a public host such as Vercel, whose edge only forwards its own domains.

    The Host check protects a server on your own computer against DNS
    rebinding; a public site has no local Host name to compare with.
    """

    def _local_host(self) -> bool:
        return True


def make_server(port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main(argv=None) -> None:
    cli = argparse.ArgumentParser(prog="taskdsl.web", description="TaskScript web UI")
    cli.add_argument("--port", type=int, default=8765)
    args = cli.parse_args(argv)
    with make_server(args.port) as server:
        print(f"TaskScript is running at http://127.0.0.1:{args.port}  (Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
