"""Local stdlib HTTP server for the StackShift web app."""

from __future__ import annotations

import json
import mimetypes
import sys
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from stackshift import signal

DEFAULT_PORT = 8460
WEB_DIR = (Path(__file__).resolve().parent.parent / "web").resolve()
_STATIC_ROUTES = {"/": "app.html", "/app.html": "app.html"}


class Handler(BaseHTTPRequestHandler):
    server_version = "stackshift/0.1"

    def _send_json(self, status: HTTPStatus, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _is_same_origin(self) -> bool:
        """True unless a browser tells us this request came from another site."""
        site = self.headers.get("Sec-Fetch-Site")
        if site is not None:
            return site in ("same-origin", "none")
        origin = self.headers.get("Origin")
        if origin is None:
            return True  # not a fetch()/XHR from a browser at all (curl, our own CLI)
        return origin == f"http://{self.headers.get('Host', '')}"

    def _serve_static(self, path: str) -> None:
        relative = _STATIC_ROUTES.get(path, unquote(path).lstrip("/"))
        target = (WEB_DIR / relative).resolve()
        if WEB_DIR not in target.parents or not target.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            return
        body = target.read_bytes()
        content_type, _ = mimetypes.guess_type(str(target))
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        try:
            self._route_get()
        except Exception:
            traceback.print_exc(file=sys.stderr)
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "internal server error"})

    def _route_get(self) -> None:
        parsed = urlsplit(self.path)
        if parsed.path == "/api/board":
            refresh = parse_qs(parsed.query).get("refresh", ["0"])[0] not in ("0", "", "false")
            if refresh and not self._is_same_origin():
                # A plain cross-site GET can't read the response, but it can still
                # make the server burn ~90s of GitHub search budget on a loop —
                # reserve the expensive refresh path for our own page's own fetches.
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "cross-origin refresh not allowed"})
                return
            self._send_json(HTTPStatus.OK, signal.build_board(refresh=refresh))
        elif parsed.path.startswith("/api/"):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        else:
            self._serve_static(parsed.path)

    def log_message(self, fmt: str, *args: object) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main(port: int = DEFAULT_PORT) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Serving on http://127.0.0.1:{port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
