"""Minimal HTTP API for the Roman Urdu Compiler (Phase 6).

Uses only the Python standard library (``http.server``), so no new dependency
is introduced. The server is bound to the loopback interface only.

Endpoints
---------
``GET  /api/health``   -> service metadata
``POST /api/compile``  -> run the pipeline over a submitted program

The request body is ``{"source": str, "stdin": str|null, "execute": bool}``.
Compiler errors are returned with HTTP 200 because they are program data, not
transport failures; only malformed requests (400), oversized sources (413),
unknown paths (404) and wrong methods (405) use non-2xx status codes.
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

from .. import __version__
from .service import (
    MAX_SOURCE_LENGTH,
    SERVICE_NAME,
    STAGES,
    compile_source,
    internal_error_payload,
)

__all__ = ["HOST", "DEFAULT_PORT", "create_server", "main"]

#: Loopback only - the server is never exposed on other interfaces.
HOST = "127.0.0.1"
DEFAULT_PORT = 8000

#: Maximum accepted request body, to fail fast on absurd payloads.
MAX_BODY_BYTES = 1_000_000

#: Hard ceiling on how many bytes of a rejected oversized body are drained, so
#: a bogus Content-Length cannot pin a worker thread indefinitely.
_MAX_DISCARD_BYTES = 8 * MAX_BODY_BYTES

_COMPILE_PATH = "/api/compile"
_HEALTH_PATH = "/api/health"

_JSON_CONTENT_TYPE = "application/json; charset=utf-8"


class _ApiHandler(BaseHTTPRequestHandler):
    """Request handler for the two API routes."""

    server_version = "RomanUrduCompiler/1.0"
    protocol_version = "HTTP/1.1"

    # ------------------------------------------------------------------
    # Plumbing
    # ------------------------------------------------------------------
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Keep the default stderr logging but drop the client address noise.
        print(f"[api] {format % args}")

    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", _JSON_CONTENT_TYPE)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _path(self) -> str:
        return urlparse(self.path).path

    # ------------------------------------------------------------------
    # Routing
    # ------------------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802 - http.server API
        path = self._path()
        if path == _HEALTH_PATH:
            self._send_json(
                200,
                {
                    "status": "ok",
                    "service": SERVICE_NAME,
                    "version": __version__,
                    "stages": list(STAGES),
                    "maxSourceLength": MAX_SOURCE_LENGTH,
                },
            )
        elif path == _COMPILE_PATH:
            self._send_json(405, {"error": "method not allowed", "path": path})
        else:
            self._send_json(404, {"error": "not found", "path": path})

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        path = self._path()
        if path == _HEALTH_PATH:
            self._send_json(405, {"error": "method not allowed", "path": path})
            return
        if path != _COMPILE_PATH:
            self._send_json(404, {"error": "not found", "path": path})
            return

        body, error = self._read_body()
        if error is not None:
            status, message = error
            self._send_json(status, {"error": message})
            return

        assert body is not None
        try:
            data = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"error": "request body must be valid JSON"})
            return
        if not isinstance(data, dict):
            self._send_json(400, {"error": "request body must be a JSON object"})
            return

        source, error = _validate_str(data, "source", required=True)
        if error is not None:
            self._send_json(400, {"error": error})
            return
        assert source is not None

        stdin, error = _validate_str(data, "stdin", required=False)
        if error is not None:
            self._send_json(400, {"error": error})
            return

        execute, error = _validate_bool(data, "execute")
        if error is not None:
            self._send_json(400, {"error": error})
            return

        if len(source) > MAX_SOURCE_LENGTH:
            self._send_json(
                413,
                {
                    "error": "source exceeds the maximum length",
                    "maxSourceLength": MAX_SOURCE_LENGTH,
                    "length": len(source),
                },
            )
            return

        try:
            payload = compile_source(source, stdin=stdin, execute=execute)
        except Exception as unexpected:  # noqa: BLE001 - defensive safety net
            self._send_json(500, internal_error_payload(unexpected))
            return

        self._send_json(200, payload)

    # ------------------------------------------------------------------
    # Body helpers
    # ------------------------------------------------------------------
    def _read_body(self) -> Tuple[Optional[bytes], Optional[Tuple[int, str]]]:
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            self.close_connection = True
            return None, (411, "Content-Length header is required")
        try:
            length = int(raw_length)
        except ValueError:
            self.close_connection = True
            return None, (400, "invalid Content-Length header")
        if length < 0:
            self.close_connection = True
            return None, (400, "invalid Content-Length header")
        if length > MAX_BODY_BYTES:
            self.close_connection = True
            self._discard_body(length)
            return None, (413, "request body is too large")
        return self.rfile.read(length), None

    def _discard_body(self, length: int) -> None:
        """Read and drop a rejected oversized body before the socket closes.

        Closing with unread request bytes still pending makes the OS send a TCP
        reset, which can abort the client before it reads our 413 response.
        """
        remaining = min(length, _MAX_DISCARD_BYTES)
        while remaining > 0:
            chunk = self.rfile.read(min(remaining, 65536))
            if not chunk:
                break
            remaining -= len(chunk)


def _validate_str(
    data: Dict[str, Any], key: str, *, required: bool
) -> Tuple[Optional[str], Optional[str]]:
    if key not in data or data[key] is None:
        if required:
            return None, f"'{key}' is required and must be a string"
        return None, None
    value = data[key]
    if isinstance(value, str):
        return value, None
    return None, f"'{key}' must be a string or null"


def _validate_bool(data: Dict[str, Any], key: str) -> Tuple[bool, Optional[str]]:
    if key not in data or data[key] is None:
        return False, None
    value = data[key]
    if isinstance(value, bool):
        return value, None
    return False, f"'{key}' must be a boolean"


def create_server(port: int = DEFAULT_PORT) -> ThreadingHTTPServer:
    """Create the API server bound to loopback on *port* (0 = ephemeral)."""
    server = ThreadingHTTPServer((HOST, port), _ApiHandler)
    server.daemon_threads = True
    return server


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="roman_urdu.api",
        description="HTTP API for the Roman Urdu Compiler (loopback only).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"TCP port to listen on (default: {DEFAULT_PORT})",
    )
    args = parser.parse_args(argv)

    server = create_server(args.port)
    host, port = server.server_address[0], server.server_address[1]
    print(f"{SERVICE_NAME} API listening on http://{host}:{port}")
    print(f"  GET  http://{host}:{port}{_HEALTH_PATH}")
    print(f"  POST http://{host}:{port}{_COMPILE_PATH}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        server.server_close()
    return 0
