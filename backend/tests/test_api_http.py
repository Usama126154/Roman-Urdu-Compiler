"""Phase 6 tests: the HTTP layer of the Roman Urdu Compiler API.

These tests spin up the real server (bound to an ephemeral loopback port) and
talk to it over a socket, so routing, request validation and status codes are
exercised end to end. Compiler errors are program data and therefore travel
with HTTP 200; only transport-level problems use 4xx/5xx.
"""

import http.client
import json
import socket
import threading
from urllib.parse import urlparse

import pytest

from roman_urdu.api.server import (
    DEFAULT_PORT,
    HOST,
    MAX_BODY_BYTES,
    create_server,
)
from roman_urdu.api.service import MAX_SOURCE_LENGTH, SERVICE_NAME, STAGES

VALID = """\
kaam adad jama(adad a, adad b) [
    wapas a + b
]

shuru [
    adad n = jama(3, 4)
    dikhao(n)
]
khatam
"""


# ---------------------------------------------------------------------------
# Fixtures and helpers
# ---------------------------------------------------------------------------
@pytest.fixture()
def server():
    srv = create_server(0)  # 0 -> an ephemeral free port
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield srv
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=5)


def _address(server):
    return server.server_address[0], server.server_address[1]


def request(server, method, path, *, body=None, headers=None, timeout=10):
    """Send one request and return ``(status, headers, body_bytes)``."""
    host, port = _address(server)
    connection = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        payload = response.read()
        return response.status, dict(response.getheaders()), payload
    finally:
        connection.close()


def json_request(server, method, path, data=None, *, headers=None):
    """Send a JSON request and return the decoded ``(status, payload)``."""
    body = None if data is None else json.dumps(data).encode("utf-8")
    request_headers = {"Content-Type": "application/json"}
    if headers:
        request_headers.update(headers)
    status, _headers, payload = request(
        server, method, path, body=body, headers=request_headers
    )
    decoded = json.loads(payload.decode("utf-8")) if payload else None
    return status, decoded


def raw_request(server, raw_bytes, timeout=10):
    """Send raw bytes (for requests http.client refuses to build)."""
    host, port = _address(server)
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.sendall(raw_bytes)
        chunks = []
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break
            chunks.append(chunk)
    return b"".join(chunks)


# ---------------------------------------------------------------------------
# Binding
# ---------------------------------------------------------------------------
def test_server_binds_to_loopback_only():
    assert HOST == "127.0.0.1"


def test_default_port():
    assert DEFAULT_PORT == 8000


def test_created_server_reports_the_loopback_address(server):
    host, port = _address(server)
    assert host == "127.0.0.1"
    assert isinstance(port, int) and port > 0


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
def test_health_returns_service_metadata(server):
    status, payload = json_request(server, "GET", "/api/health")

    assert status == 200
    assert payload["status"] == "ok"
    assert payload["service"] == SERVICE_NAME
    assert payload["stages"] == list(STAGES)
    assert payload["maxSourceLength"] == MAX_SOURCE_LENGTH
    assert payload["version"]


def test_health_content_type_is_json(server):
    _status, headers, _body = request(server, "GET", "/api/health")
    assert headers["Content-Type"] == "application/json; charset=utf-8"


def test_health_rejects_post(server):
    status, payload = json_request(server, "POST", "/api/health", {})
    assert status == 405
    assert payload["error"]


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------
def test_compile_rejects_get(server):
    status, payload = json_request(server, "GET", "/api/compile")
    assert status == 405
    assert payload["error"]


def test_unknown_get_path_is_not_found(server):
    status, payload = json_request(server, "GET", "/api/nope")
    assert status == 404
    assert payload["path"] == "/api/nope"


def test_unknown_post_path_is_not_found(server):
    status, payload = json_request(server, "POST", "/api/nope", {"source": VALID})
    assert status == 404
    assert payload["path"] == "/api/nope"


def test_query_string_is_ignored_when_routing(server):
    status, payload = json_request(server, "GET", "/api/health?verbose=1")
    assert status == 200
    assert payload["status"] == "ok"


# ---------------------------------------------------------------------------
# Compile - success paths
# ---------------------------------------------------------------------------
def test_compile_only_returns_200_and_every_artifact(server):
    status, payload = json_request(server, "POST", "/api/compile", {"source": VALID})

    assert status == 200
    assert payload["ok"] is True
    assert payload["stage"] == "codegen"
    assert payload["execute"] is False
    assert payload["tokens"]
    assert payload["ast"]["node"] == "Program"
    assert payload["symbolTable"]["scopes"]
    assert payload["tac"]["main"]["instructions"]
    assert payload["execution"] is None


def test_run_returns_the_program_output(server):
    status, payload = json_request(
        server, "POST", "/api/compile", {"source": VALID, "execute": True}
    )

    assert status == 200
    assert payload["stage"] == "execution"
    assert payload["execution"]["output"] == "7\n"


def test_stdin_is_forwarded_to_lo(server):
    source = 'shuru [\n    adad x = lo("x: ")\n    dikhao(x)\n]\nkhatam\n'
    status, payload = json_request(
        server, "POST", "/api/compile", {"source": source, "stdin": "42", "execute": True}
    )

    assert status == 200
    assert payload["execution"]["output"] == "x: 42\n"


def test_empty_object_uses_execute_false_by_default(server):
    _status, payload = json_request(
        server, "POST", "/api/compile", {"source": "shuru [\n]\nkhatam\n"}
    )
    assert payload["execute"] is False
    assert payload["stage"] == "codegen"


def test_explicit_null_stdin_is_accepted(server):
    status, payload = json_request(
        server, "POST", "/api/compile", {"source": VALID, "stdin": None}
    )
    assert status == 200
    assert payload["ok"] is True


# ---------------------------------------------------------------------------
# Compile - compiler errors still return 200
# ---------------------------------------------------------------------------
def test_lexical_error_returns_200_with_partial_tokens(server):
    status, payload = json_request(
        server, "POST", "/api/compile", {"source": "shuru [\n    adad x = @\n]\nkhatam\n"}
    )

    assert status == 200
    assert payload["ok"] is False
    assert payload["stage"] == "lexer"
    assert [token["lexeme"] for token in payload["tokens"]] == [
        "shuru",
        "[",
        "adad",
        "x",
        "=",
    ]
    error = payload["errors"][0]
    assert error["kind"] == "LexicalError"
    assert (error["line"], error["column"]) == (2, 14)


def test_parse_error_returns_200_with_tokens(server):
    status, payload = json_request(
        server, "POST", "/api/compile", {"source": "shuru [\n    adad x = 5\n]\n"}
    )
    assert status == 200
    assert payload["stage"] == "parser"
    assert payload["tokens"]
    assert payload["ast"] is None


def test_runtime_error_returns_200_with_unavailable_output(server):
    source = "shuru [\n    dikhao(\"a\")\n    adad x = 1 / 0\n]\nkhatam\n"
    status, payload = json_request(
        server, "POST", "/api/compile", {"source": source, "execute": True}
    )

    assert status == 200
    assert payload["stage"] == "execution"
    assert payload["errors"][0]["kind"] == "RomanUrduRuntimeError"
    assert payload["execution"]["output"] is None
    assert payload["execution"]["partialOutputAvailable"] is False


# ---------------------------------------------------------------------------
# Request validation
# ---------------------------------------------------------------------------
def test_missing_content_length_is_411(server):
    raw = b"POST /api/compile HTTP/1.1\r\nHost: loopback\r\n\r\n"
    response = raw_request(server, raw)
    assert response.startswith(b"HTTP/1.1 411")


def test_invalid_json_is_400(server):
    status, _headers, _body = request(
        server,
        "POST",
        "/api/compile",
        body=b"{ this is not json",
        headers={"Content-Type": "application/json", "Content-Length": "17"},
    )
    assert status == 400


def test_non_object_json_is_400(server):
    status, payload = json_request(server, "POST", "/api/compile", [1, 2, 3])
    assert status == 400
    assert "object" in payload["error"]


def test_missing_source_is_400(server):
    status, payload = json_request(server, "POST", "/api/compile", {"execute": True})
    assert status == 400
    assert "source" in payload["error"]


def test_source_wrong_type_is_400(server):
    status, payload = json_request(server, "POST", "/api/compile", {"source": 123})
    assert status == 400
    assert "source" in payload["error"]


def test_stdin_wrong_type_is_400(server):
    status, payload = json_request(
        server, "POST", "/api/compile", {"source": VALID, "stdin": 7}
    )
    assert status == 400
    assert "stdin" in payload["error"]


def test_execute_wrong_type_is_400(server):
    status, payload = json_request(
        server, "POST", "/api/compile", {"source": VALID, "execute": "yes"}
    )
    assert status == 400
    assert "execute" in payload["error"]


def test_source_too_long_is_413(server):
    oversized = "a" * (MAX_SOURCE_LENGTH + 1)
    status, payload = json_request(
        server, "POST", "/api/compile", {"source": oversized}
    )
    assert status == 413
    assert payload["maxSourceLength"] == MAX_SOURCE_LENGTH
    assert payload["length"] == MAX_SOURCE_LENGTH + 1


def test_oversized_body_is_413(server):
    padding = "a" * (MAX_BODY_BYTES + 1)
    body = json.dumps({"source": padding}).encode("utf-8")
    status, _headers, _body = request(
        server,
        "POST",
        "/api/compile",
        body=body,
        headers={
            "Content-Type": "application/json",
            "Content-Length": str(len(body)),
        },
    )
    assert status == 413


# ---------------------------------------------------------------------------
# Safety net
# ---------------------------------------------------------------------------
def test_unexpected_exception_becomes_a_500(server, monkeypatch):
    import roman_urdu.api.server as server_module

    def boom(*_args, **_kwargs):
        raise RuntimeError("kaboom")

    monkeypatch.setattr(server_module, "compile_source", boom)

    status, payload = json_request(
        server, "POST", "/api/compile", {"source": "shuru [\n]\nkhatam\n"}
    )

    assert status == 500
    assert payload["ok"] is False
    assert payload["stage"] == "internal"
    assert payload["errors"][0]["kind"] == "InternalError"


# ---------------------------------------------------------------------------
# Fresh state per request
# ---------------------------------------------------------------------------
def test_each_request_gets_independent_compiler_state(server):
    _status, first = json_request(
        server, "POST", "/api/compile", {"source": VALID, "execute": True}
    )
    _status, second = json_request(
        server, "POST", "/api/compile", {"source": "shuru [\n]\nkhatam\n"}
    )
    _status, third = json_request(
        server, "POST", "/api/compile", {"source": VALID, "execute": True}
    )

    assert first["execution"]["output"] == "7\n"
    assert second["symbolTable"]["scopes"]
    assert second["execution"] is None
    assert third["execution"]["output"] == "7\n"


def test_url_parsing_ignores_the_authority():
    # urlparse is what the handler uses to isolate the path.
    assert urlparse("http://127.0.0.1:8000/api/health?x=1").path == "/api/health"
