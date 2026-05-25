#!/usr/bin/env python3
"""Local-only HTTP API and static file server for the x360 web GUI."""

from __future__ import annotations

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import threading
from typing import Any
from urllib.parse import urlparse

from controller_runtime import ControllerRuntime
from local_control import clear_registry, write_registry


class GuiApiServer:
    def __init__(self, runtime: ControllerRuntime, gui_dir: Path, host: str = "127.0.0.1", port: int = 0):
        self.runtime = runtime
        self.gui_dir = gui_dir
        self.host = host
        self.port = port
        self.httpd: ThreadingHTTPServer | None = None
        self.thread: threading.Thread | None = None

    @property
    def url(self) -> str:
        if self.httpd is None:
            return f"http://{self.host}:{self.port}/"
        host, port = self.httpd.server_address[:2]
        return f"http://{host}:{port}/"

    def start(self) -> str:
        handler = self._handler_class()
        self.httpd = ThreadingHTTPServer((self.host, self.port), handler)
        self.httpd.daemon_threads = True
        self.thread = threading.Thread(target=self.httpd.serve_forever, name="x360-gui-api", daemon=True)
        self.thread.start()
        url = self.url
        write_registry(url)
        return url

    def stop(self) -> None:
        if self.httpd is not None:
            clear_registry(self.url)
            self.httpd.shutdown()
            self.httpd.server_close()
            self.httpd = None
        if self.thread is not None and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        self.thread = None

    def _handler_class(self) -> type[SimpleHTTPRequestHandler]:
        runtime = self.runtime
        gui_dir = self.gui_dir

        class Handler(SimpleHTTPRequestHandler):
            server_version = "X360GuiAPI/1.0"

            def log_message(self, _format: str, *args: Any) -> None:
                return

            def end_headers(self) -> None:
                self.send_header("Access-Control-Allow-Origin", "http://127.0.0.1")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Cache-Control", "no-store")
                super().end_headers()

            def do_OPTIONS(self) -> None:
                self.send_response(204)
                self.end_headers()

            def do_GET(self) -> None:
                parsed = urlparse(self.path)
                if parsed.path.startswith("/api/"):
                    self._handle_api("GET", parsed.path)
                    return
                self._serve_static(parsed.path)

            def do_POST(self) -> None:
                self._handle_api("POST", urlparse(self.path).path)

            def do_PUT(self) -> None:
                self._handle_api("PUT", urlparse(self.path).path)

            def _read_json(self) -> Any:
                length = int(self.headers.get("Content-Length", "0") or "0")
                if length <= 0:
                    return {}
                raw = self.rfile.read(length).decode("utf-8")
                return json.loads(raw) if raw else {}

            def _json(self, status: int, payload: Any) -> None:
                data = json.dumps(payload, ensure_ascii=True).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _handle_api(self, method: str, path: str) -> None:
                try:
                    if method == "GET" and path == "/api/status":
                        self._json(200, runtime.snapshot())
                    elif method == "GET" and path == "/api/state":
                        self._json(200, runtime.lean_state())
                    elif method == "POST" and path == "/api/input":
                        payload = self._read_json()
                        if not isinstance(payload, dict):
                            raise ValueError("input payload must be an object")
                        actions = payload.get("actions", payload.get("buttons", []))
                        if isinstance(actions, str):
                            actions = [actions]
                        self._json(
                            200,
                            runtime.inject_manual_input(
                                actions,
                                ms=int(payload.get("ms", 120)),
                                force=bool(payload.get("force", False)),
                            ),
                        )
                    elif method == "POST" and path == "/api/input/clear":
                        self._json(200, runtime.clear_manual_input())
                    elif method == "POST" and path == "/api/start":
                        self._json(200, runtime.start())
                    elif method == "POST" and path == "/api/stop":
                        self._json(200, runtime.stop())
                    elif method == "GET" and path == "/api/settings":
                        self._json(200, runtime.settings_payload())
                    elif method in ("POST", "PUT") and path == "/api/settings":
                        payload = self._read_json()
                        self._json(200, runtime.update_settings(payload))
                    elif method == "GET" and path == "/api/hotkeys":
                        self._json(200, {"hotkeys": runtime.hotkeys_payload()})
                    elif method in ("POST", "PUT") and path == "/api/hotkeys":
                        payload = self._read_json()
                        items = payload.get("hotkeys", payload) if isinstance(payload, dict) else payload
                        self._json(200, runtime.update_hotkeys(items))
                    elif method == "GET" and path == "/api/chords":
                        self._json(200, {"chords": runtime.chords_payload()})
                    elif method in ("POST", "PUT") and path == "/api/chords":
                        payload = self._read_json()
                        items = payload.get("chords", payload) if isinstance(payload, dict) else payload
                        self._json(200, runtime.update_chords(items))
                    elif method == "GET" and path == "/api/logs":
                        self._json(200, {"logs": runtime.logs_payload()})
                    elif method == "GET" and path == "/api/test":
                        self._json(200, runtime.test_payload())
                    elif method == "POST" and path == "/api/test/reset":
                        self._json(200, runtime.reset_test())
                    else:
                        self._json(404, {"error": "not found"})
                except Exception as exc:
                    self._json(400, {"error": str(exc)})

            def _serve_static(self, request_path: str) -> None:
                rel = request_path.lstrip("/") or "index.html"
                target = (gui_dir / rel).resolve()
                try:
                    target.relative_to(gui_dir.resolve())
                except ValueError:
                    self.send_error(403)
                    return
                if not target.exists() or not target.is_file():
                    self.send_error(404)
                    return
                ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
                if target.suffix == ".jsx":
                    ctype = "text/javascript"
                data = target.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        return Handler
