"""mcp-registry-lite read-only discovery API (stdlib http.server, no dependencies).

Routes:
  GET /apis                      full catalog (optionally filtered)
  GET /apis/<name>               one entry
  GET /health                    liveness + count
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from .registry import query


def make_handler(registry: dict):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, payload) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            parts = [p for p in parsed.path.split("/") if p]
            try:
                if parsed.path == "/health":
                    return self._send(200, {"status": "ok", "count": len(registry["servers"])})
                if parts == ["apis"]:
                    qs = parse_qs(parsed.query)
                    one = lambda k: qs[k][0] if k in qs else None  # noqa: E731
                    servers = query(registry, type=one("type"), vendor=one("vendor"),
                                    category=one("category"), q=one("q"))
                    return self._send(200, {"count": len(servers), "servers": servers})
                if len(parts) == 2 and parts[0] == "apis":
                    for s in registry["servers"]:
                        if s["name"] == parts[1]:
                            return self._send(200, s)
                    return self._send(404, {"error": "not found"})
                return self._send(404, {"error": "not found"})
            except ValueError as e:
                return self._send(400, {"error": str(e)})

        def log_message(self, *args) -> None:  # silence stderr
            pass

    return Handler


def serve(registry: dict, host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    httpd = ThreadingHTTPServer((host, port), make_handler(registry))
    return httpd
