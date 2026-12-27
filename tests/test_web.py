"""Tests for the web layer: results, errors and request checks."""

import json
import runpy
import threading
from datetime import date
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from taskdsl.web import DEMO, evaluate, make_server

TODAY = date(2026, 12, 28)


@pytest.fixture(scope="module")
def port():
    server = make_server(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_address[1]
    server.shutdown()
    server.server_close()


def request(port, method, path, body=None, headers=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    connection.request(method, path, body, headers or {})
    response = connection.getresponse()
    result = response.status, response.read()
    connection.close()
    return result


def test_sample_plan_has_no_errors():
    result = evaluate(DEMO.read_text(encoding="utf-8"), TODAY)
    assert result["error"] is None and len(result["tasks"]) == 10


def test_error_keeps_earlier_tasks():
    result = evaluate('add task "A";\ncomplete "B";', TODAY)
    assert result["error"]["line"] == 2
    assert [task["title"] for task in result["tasks"]] == ["A"]


def test_run_endpoint(port):
    body = json.dumps({"source": 'add task "A" due 2026-01-01;', "today": "2026-12-28"})
    status, raw = request(port, "POST", "/api/run", body, {"Content-Type": "application/json"})
    assert status == 200 and json.loads(raw)["tasks"][0]["overdue"] is True


@pytest.mark.parametrize("body, headers, expected", [
    ("{}", {"Content-Type": "text/plain"}, 415),
    ("not json", {"Content-Type": "application/json"}, 400),
    ('{"source": 5}', {"Content-Type": "application/json"}, 400),
    ("{}", {"Content-Type": "application/json", "Host": "evil.example"}, 403),
])
def test_bad_requests_are_rejected(port, body, headers, expected):
    assert request(port, "POST", "/api/run", body, headers)[0] == expected


def test_only_listed_files_are_served(port):
    assert request(port, "GET", "/")[0] == 200
    assert request(port, "GET", "/../web.py")[0] == 404


@pytest.mark.parametrize("name, method, body", [
    ("demo", "GET", None),
    ("run", "POST", '{"source": "list;"}'),
])
def test_vercel_functions_accept_a_public_host(name, method, body):
    path = Path(__file__).resolve().parent.parent / "api" / f"{name}.py"
    server = ThreadingHTTPServer(("127.0.0.1", 0), runpy.run_path(str(path))["handler"])
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        status, _ = request(server.server_address[1], method, f"/api/{name}", body,
                            {"Host": "planner.vercel.app", "Content-Type": "application/json"})
        assert status == 200
    finally:
        server.shutdown()
        server.server_close()
