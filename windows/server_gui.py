#!/usr/bin/env python3
"""Thin launcher for the x360 Controller web GUI."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile
import time
import urllib.request
import urllib.error
import webbrowser

from controller_runtime import (
    ACTION_LABELS,
    ACTION_ORDER,
    DEFAULT_LOG_FILE,
    DEFAULT_PORT,
    SETTINGS_FILE_NAME,
    ControllerRuntime,
    config_from_args,
)
from gui_api import GuiApiServer


def bundled_gui_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        frozen_gui = Path(sys._MEIPASS) / "gui"  # type: ignore[attr-defined]
        if frozen_gui.exists():
            return frozen_gui
    return Path(__file__).resolve().parent / "gui"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Windows GUI for x360 Controller.")
    parser.add_argument("--host", default="0.0.0.0", help="controller bind address, default: 0.0.0.0")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="controller port, default: 3000")
    parser.add_argument("--slot", type=int, default=0, choices=range(4), help="Xbox controller slot, default: 0")
    parser.add_argument("--rate", type=float, default=60.0, help="packet rate in Hz, default: 60")
    parser.add_argument("--log-file", default=DEFAULT_LOG_FILE, help="PC event log file")
    parser.add_argument("--settings", default=SETTINGS_FILE_NAME, help="settings JSON file")
    parser.add_argument("--no-keyboard", action="store_true", help="disable PC keyboard polling")
    parser.add_argument("--no-xinput", action="store_true", help="disable PC Xbox controller polling")
    parser.add_argument("--no-auto-start", action="store_true", help="open GUI without starting controller server")
    parser.add_argument("--management-port", type=int, default=0, help="local GUI/API port, default: random free port")
    parser.add_argument("--headless", action="store_true", help="run controller runtime without opening GUI")
    parser.add_argument("--run-seconds", type=float, default=0.0, help="auto-close after N seconds")
    parser.add_argument("--self-test", action="store_true", help="print launch/self-test details and exit")
    parser.add_argument("--api-smoke", action="store_true", help="start local API, exercise endpoints, and exit")
    return parser.parse_args(argv)


def self_test_report() -> list[str]:
    gui_dir = bundled_gui_dir()
    lines = [
        "[self-test] x360 Controller web GUI launcher",
        f"[self-test] gui_dir={gui_dir}",
        f"[self-test] gui_exists={gui_dir.exists()}",
        f"[self-test] index_exists={(gui_dir / 'index.html').exists()}",
        "[self-test] controls=" + ",".join(ACTION_ORDER),
        "[self-test] labels=" + ",".join(ACTION_LABELS[action] for action in ACTION_ORDER),
    ]
    try:
        import webview  # type: ignore

        lines.append(f"[self-test] pywebview=available {getattr(webview, '__version__', 'unknown')}")
    except Exception:
        lines.append("[self-test] pywebview=missing browser fallback enabled")
    return lines


def fetch_json(url: str, method: str = "GET", payload: bytes | None = None) -> dict:
    request = urllib.request.Request(url, data=payload, method=method)
    if payload is not None:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=5) as response:
        return __import__("json").loads(response.read().decode("utf-8"))


def api_smoke(args: argparse.Namespace) -> int:
    args.no_auto_start = True
    if args.port == DEFAULT_PORT:
        args.port = 0
    with tempfile.TemporaryDirectory(prefix="x360-api-smoke-") as temp_dir:
        temp_path = Path(temp_dir)
        args.settings = str(temp_path / SETTINGS_FILE_NAME)
        args.log_file = str(temp_path / DEFAULT_LOG_FILE)
        Path(args.log_file).write_text(
            "2026-05-25 05:26:45 [server] listening on 0.0.0.0:3000\n"
            "05:26:46 OK startup complete\n"
            "05:26:47 [ws] client connected\n",
            encoding="utf-8",
        )
        runtime = ControllerRuntime(config_from_args(args))
        api = GuiApiServer(runtime, bundled_gui_dir(), port=args.management_port)
        url = api.start().rstrip("/")
        try:
            checks = [
                ("status", lambda: fetch_json(url + "/api/status")),
                ("state", lambda: fetch_json(url + "/api/state")),
                ("settings", lambda: fetch_json(url + "/api/settings")),
                ("hotkeys", lambda: fetch_json(url + "/api/hotkeys")),
                ("chords", lambda: fetch_json(url + "/api/chords")),
                ("logs", lambda: fetch_json(url + "/api/logs")),
                ("test", lambda: fetch_json(url + "/api/test")),
                ("start", lambda: fetch_json(url + "/api/start", "POST", b"{}")),
                ("input", lambda: fetch_json(url + "/api/input", "POST", json.dumps({"actions": ["A"], "ms": 50}).encode("utf-8"))),
            ]
            for name, call in checks:
                payload = call()
                if not isinstance(payload, dict):
                    print(f"[api-smoke] {name}: invalid payload", file=sys.stderr)
                    return 1
                print(f"[api-smoke] {name}: ok")
            parsed_logs = fetch_json(url + "/api/logs").get("logs", [])
            if not any(
                item.get("time") == "05:26:45"
                and item.get("scope") == "server"
                and item.get("message") == "listening on 0.0.0.0:3000"
                for item in parsed_logs
            ):
                print("[api-smoke] log-parse-full-timestamp: invalid payload", file=sys.stderr)
                return 1
            if not any(
                item.get("time") == "05:26:46"
                and item.get("level") == "ok"
                and item.get("message") == "startup complete"
                for item in parsed_logs
            ):
                print("[api-smoke] log-parse-time-level: invalid payload", file=sys.stderr)
                return 1
            if not any(
                item.get("time") == "05:26:47"
                and item.get("scope") == "CONSOLE"
                and item.get("message") == "client connected"
                and "|" not in item.get("message", "")
                for item in parsed_logs
            ):
                print("[api-smoke] log-parse-ws-scope: invalid payload", file=sys.stderr)
                return 1
            print("[api-smoke] log-parse: ok")
            before = fetch_json(url + "/api/status")
            blocked_payload = json.dumps({
                "host": "127.0.0.1",
                "port": int(before["port"]) + 1,
                "rate": float(before["rate"]) + 1,
                "slot": (int(before["slot"]) + 1) % 4,
            }).encode("utf-8")
            try:
                fetch_json(url + "/api/settings", "POST", blocked_payload)
                print("[api-smoke] settings-while-running: expected error", file=sys.stderr)
                return 1
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8")
                if exc.code != 400 or "Stop the server" not in body:
                    print(f"[api-smoke] settings-while-running: unexpected error {exc.code} {body}", file=sys.stderr)
                    return 1
            after = fetch_json(url + "/api/status")
            for key in ("host", "port", "rate", "slot"):
                if after[key] != before[key]:
                    print(f"[api-smoke] settings-while-running: {key} changed", file=sys.stderr)
                    return 1
            print("[api-smoke] settings-while-running: ok")
            payload = fetch_json(url + "/api/stop", "POST", b"{}")
            if not isinstance(payload, dict):
                print("[api-smoke] stop: invalid payload", file=sys.stderr)
                return 1
            print("[api-smoke] stop: ok")
            stopped_payload = json.dumps({
                "host": before["host"],
                "port": before["port"],
                "rate": before["rate"],
                "slot": before["slot"],
            }).encode("utf-8")
            payload = fetch_json(url + "/api/settings", "POST", stopped_payload)
            if not isinstance(payload, dict):
                print("[api-smoke] settings-after-stop: invalid payload", file=sys.stderr)
                return 1
            print("[api-smoke] settings-after-stop: ok")
            return 0
        finally:
            runtime.close()
            api.stop()


def run_headless(args: argparse.Namespace) -> int:
    runtime = ControllerRuntime(config_from_args(args))
    if runtime.config.auto_start:
        runtime.start()
    stop_at = time.monotonic() + args.run_seconds if args.run_seconds > 0 else None
    try:
        while stop_at is None or time.monotonic() < stop_at:
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        runtime.close()
    return 0


def launch_webview(url: str) -> bool:
    try:
        import webview  # type: ignore
    except Exception:
        return False
    try:
        webview.create_window("x360 Controller", url, width=1280, height=820, min_size=(900, 560))
        webview.start()
        return True
    except Exception as exc:
        print(f"[gui] pywebview failed: {exc}")
        return False


def launch_browser(url: str, run_seconds: float) -> None:
    print("[gui] pywebview unavailable; opened local browser fallback")
    print(f"[gui] {url}")
    webbrowser.open(url)
    stop_at = time.monotonic() + run_seconds if run_seconds > 0 else None
    try:
        while stop_at is None or time.monotonic() < stop_at:
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.self_test:
        for line in self_test_report():
            print(line)
        return 0
    if args.api_smoke:
        return api_smoke(args)
    if args.headless:
        return run_headless(args)

    gui_dir = bundled_gui_dir()
    if not gui_dir.exists():
        print(f"GUI assets missing: {gui_dir}", file=sys.stderr)
        return 1

    runtime = ControllerRuntime(config_from_args(args))
    api = GuiApiServer(runtime, gui_dir, port=args.management_port)
    url = api.start()
    if runtime.config.auto_start:
        runtime.start()
    try:
        if not launch_webview(url):
            launch_browser(url, args.run_seconds)
    finally:
        runtime.close()
        api.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
