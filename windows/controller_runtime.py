#!/usr/bin/env python3
"""Runtime wrapper used by the web GUI and local management API."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
import socket
import sys
import threading
import time
from typing import Any

from wireless_controller_server import (
    ACTION_LABELS,
    ACTION_NAMES,
    ACTION_ORDER,
    DEFAULT_LOG_FILE,
    DEFAULT_PORT,
    KEY_LABELS,
    NEUTRAL_DISCONNECT,
    SETTINGS_FILE_NAME,
    ControllerChord,
    ControllerSettings,
    ControllerState,
    EventLogger,
    KeyboardPoller,
    RuntimeLogState,
    WirelessInputServer,
    XInputPoller,
    copy_controller_state,
    default_settings,
    format_vk_label,
    load_settings,
    merged_state,
    normalize_action_name,
    resolve_settings_path,
    resolve_runtime_path,
    save_settings,
    serialize_settings,
)


LABEL_TO_ACTION = {label.upper(): action for action, label in ACTION_LABELS.items()}
LABEL_TO_VK = {label.upper(): vk for vk, label in KEY_LABELS.items()}
LOG_FULL_TS_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2})\s+(.*)$")
LOG_TIME_RE = re.compile(r"^(\d{2}:\d{2}:\d{2})\s+(.*)$")
LOG_SCOPE_RE = re.compile(r"^\[([^\]]+)\]\s*(.*)$")
LOG_LEVELS = {
    "OK": "ok",
    "SUCCESS": "ok",
    "INFO": "info",
    "WARN": "warn",
    "WARNING": "warn",
    "ERR": "err",
    "ERROR": "err",
}


def display_log_scope(scope: str) -> str:
    if scope.strip().upper() == "WS":
        return "CONSOLE"
    return scope


def parse_log_line(line: str) -> dict[str, Any]:
    text = line.strip()
    time_text = ""

    match = LOG_FULL_TS_RE.match(text)
    if match:
        time_text = match.group(2)
        text = match.group(3).strip()
    else:
        match = LOG_TIME_RE.match(text)
        if match:
            time_text = match.group(1)
            text = match.group(2).strip()

    level = "info"
    scope = ""
    scope_match = LOG_SCOPE_RE.match(text)
    if scope_match:
        scope = scope_match.group(1).strip()
        text = scope_match.group(2).strip()
        level = LOG_LEVELS.get(scope.upper(), "info")
        if level != "info":
            scope = ""
        else:
            scope = display_log_scope(scope)
    else:
        parts = text.split(maxsplit=1)
        if parts:
            parsed_level = LOG_LEVELS.get(parts[0].upper())
            if parsed_level:
                level = parsed_level
                text = parts[1].strip() if len(parts) > 1 else ""

    return {"time": time_text, "level": level, "scope": scope, "message": text}
LABEL_TO_VK.update(
    {
        "SPACE": 0x20,
        "UP ARROW": 0x26,
        "DOWN ARROW": 0x28,
        "LEFT ARROW": 0x25,
        "RIGHT ARROW": 0x27,
    }
)


@dataclass
class RuntimeConfig:
    host: str = "0.0.0.0"
    port: int = DEFAULT_PORT
    slot: int = 0
    rate: float = 60.0
    log_file: str = DEFAULT_LOG_FILE
    settings: str = SETTINGS_FILE_NAME
    no_keyboard: bool = False
    no_xinput: bool = False
    ui_scale: str = "compact"
    theme: str = "dark"
    auto_start: bool = True


def action_id(value: object) -> str:
    text = str(value).strip()
    if not text:
        raise ValueError("empty action")
    upper = text.upper().replace("-", "_").replace(" ", "_")
    try:
        return normalize_action_name(upper)
    except ValueError:
        pass
    if text.upper() in LABEL_TO_ACTION:
        return LABEL_TO_ACTION[text.upper()]
    raise ValueError(f"unknown action {value!r}")


def vk_id(value: object) -> int:
    if isinstance(value, int):
        return value
    text = str(value).strip()
    if not text:
        raise ValueError("empty key")
    upper = text.upper()
    if upper in LABEL_TO_VK:
        return LABEL_TO_VK[upper]
    if len(text) == 1:
        return ord(text.upper())
    if upper.startswith("VK_"):
        return int(upper[3:], 16)
    return int(text, 16 if text.lower().startswith("0x") else 10)


def local_ipv4_address() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def state_payload(state: ControllerState) -> dict[str, Any]:
    def axis(value: int) -> float:
        return round(max(-1.0, min(1.0, value / 32767.0)), 4)

    active = {
        "A": state.a,
        "B": state.b,
        "X": state.x,
        "Y": state.y,
        "Guide": state.guide,
        "Start": state.start,
        "Back": state.back,
        "LB": state.lb,
        "RB": state.rb,
        "LS": state.ls,
        "RS": state.rs,
        "Up": state.dpad_up,
        "Down": state.dpad_down,
        "Left": state.dpad_left,
        "Right": state.dpad_right,
        "DPAD_UP": state.dpad_up,
        "DPAD_DOWN": state.dpad_down,
        "DPAD_LEFT": state.dpad_left,
        "DPAD_RIGHT": state.dpad_right,
        "LT": state.lt > 0,
        "RT": state.rt > 0,
        "L_UP": state.ly > 0,
        "L_DOWN": state.ly < 0,
        "L_LEFT": state.lx < 0,
        "L_RIGHT": state.lx > 0,
        "R_UP": state.ry > 0,
        "R_DOWN": state.ry < 0,
        "R_LEFT": state.rx < 0,
        "R_RIGHT": state.rx > 0,
    }
    return {
        "active": active,
        "triggers": {
            "LT": round(state.lt * 100 / 255),
            "RT": round(state.rt * 100 / 255),
        },
        "triggerRaw": {"LT": state.lt, "RT": state.rt},
        "sticks": {
            "L": {"x": axis(state.lx), "y": axis(state.ly)},
            "R": {"x": axis(state.rx), "y": axis(state.ry)},
        },
        "axes": {"lx": state.lx, "ly": state.ly, "rx": state.rx, "ry": state.ry},
        "actions": [action for action in ACTION_ORDER if state.has_action(action)],
    }


def packet_bytes(packet: str) -> str:
    text = str(packet or "")
    if len(text) % 2:
        return text
    return " ".join(text[i : i + 2] for i in range(0, len(text), 2))


class ControllerRuntime:
    def __init__(self, config: RuntimeConfig):
        self.config = config
        self.lock = threading.RLock()
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None
        self.server: WirelessInputServer | None = None
        self.logger: EventLogger | None = None
        self.runtime_log = RuntimeLogState()
        self.keyboard: KeyboardPoller | None = None
        self.xinput: XInputPoller | None = None
        self.last_state = ControllerState()
        self.last_packet = self.last_state.to_wireless_packet(self.config.slot)
        self.last_actions: set[str] = set()
        self.last_chords: tuple[str, ...] = ()
        self.last_controller_index: int | None = None
        self.started_at: float | None = None
        self.update_count = 0
        self.error: str | None = None
        self.events: list[dict[str, Any]] = []
        self.tested: set[str] = set()
        self.manual_until: dict[str, float] = {}
        self.manual_last_actions: set[str] = set()
        self.settings_obj = self._load_controller_settings()
        self._load_runtime_fields()

    def _load_controller_settings(self) -> ControllerSettings:
        try:
            return load_settings(self.config.settings)
        except Exception as exc:
            self._event("warn", f"Settings load failed: {exc}; using defaults.")
            return default_settings()

    def _load_runtime_fields(self) -> None:
        path = resolve_settings_path(self.config.settings)
        if not path.exists():
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return
        runtime = data.get("runtime", data) if isinstance(data, dict) else {}
        if not isinstance(runtime, dict):
            return
        self.config.host = str(runtime.get("host", self.config.host))
        self.config.port = int(runtime.get("port", self.config.port))
        self.config.slot = max(0, min(3, int(runtime.get("slot", self.config.slot))))
        self.config.rate = float(runtime.get("rate", self.config.rate))
        self.config.ui_scale = str(runtime.get("ui_scale", self.config.ui_scale))
        self.config.theme = str(runtime.get("theme", self.config.theme))
        self.config.auto_start = bool(runtime.get("auto_start", self.config.auto_start))

    def _event(self, level: str, message: str) -> None:
        item = {
            "time": time.strftime("%H:%M:%S"),
            "level": level,
            "message": message,
        }
        with self.lock:
            self.events.append(item)
            self.events = self.events[-300:]

    def _active_manual_actions(self) -> set[str]:
        now = time.monotonic()
        with self.lock:
            expired = [action for action, until in self.manual_until.items() if until <= now]
            for action in expired:
                self.manual_until.pop(action, None)
            actions = set(self.manual_until)
            self.manual_last_actions = set(actions)
            return actions

    def inject_manual_input(self, actions: list[Any], *, ms: int = 120, force: bool = False) -> dict[str, Any]:
        normalized = [action_id(action) for action in actions]
        if not normalized:
            raise ValueError("manual input requires at least one button")
        duration_ms = max(1, min(60000, int(ms)))
        if not self.is_running and not force:
            raise ValueError("Controller server is not running. Start GUI/backend first or pass --force.")
        with self.lock:
            until = time.monotonic() + (duration_ms / 1000.0)
            for action in normalized:
                self.manual_until[action] = until
            self.manual_last_actions = set(self.manual_until)
            preview_state = copy_controller_state(self.last_state)
            preview_state.apply_actions(set(normalized))
            self.last_state = preview_state
            self.last_packet = preview_state.to_wireless_packet(self.config.slot)
            self.last_actions = set(self.last_actions).union(normalized)
            for action in normalized:
                self.tested.add(action)
        labels = "+".join(normalized)
        self._event("info", f"Manual input {labels} for {duration_ms} ms.")
        if self.logger:
            self.logger.log(f"[cli] manual input {labels} for {duration_ms} ms")
        return {
            "ok": True,
            "manual": {
                "actions": normalized,
                "ms": duration_ms,
                "active": sorted(self.manual_last_actions),
            },
            "status": self.lean_state(),
        }

    def clear_manual_input(self) -> dict[str, Any]:
        with self.lock:
            self.manual_until.clear()
            self.manual_last_actions.clear()
        self._event("info", "Manual input cleared.")
        return {"ok": True, "status": self.lean_state()}

    def start(self) -> dict[str, Any]:
        with self.lock:
            if self.is_running:
                return self.snapshot()
            self.stop_event.clear()
            self.error = None
            self.logger = EventLogger(self.config.log_file)
            self.keyboard = None
            self.xinput = None
            try:
                if not self.config.no_keyboard:
                    self.keyboard = KeyboardPoller(self.settings_obj.keyboard_bindings)
            except Exception as exc:
                self._event("warn", f"Keyboard polling unavailable: {exc}")
            try:
                if not self.config.no_xinput:
                    self.xinput = XInputPoller()
            except Exception as exc:
                self._event("warn", f"XInput polling unavailable: {exc}")
            self.server = WirelessInputServer(self.config.host, int(self.config.port))
            try:
                self.server.start()
            except Exception as exc:
                self.server = None
                self.error = str(exc)
                if self.logger:
                    self.logger.close()
                    self.logger = None
                self._event("err", f"Server failed to listen on {self.config.host}:{self.config.port}: {exc}")
                return self.snapshot()
            self.started_at = time.monotonic()
            self.thread = threading.Thread(target=self._loop, name="x360-runtime", daemon=True)
            self.thread.start()
            self._event("ok", f"Server started on {self.config.host}:{self.config.port}.")
            if self.logger:
                self.logger.log(
                    f"[server] listening on {self.config.host}:{self.config.port} slot={self.config.slot} rate={self.config.rate:g}Hz"
                )
            return self.snapshot()

    def stop(self) -> dict[str, Any]:
        thread: threading.Thread | None
        server: WirelessInputServer | None
        logger: EventLogger | None
        with self.lock:
            thread = self.thread
            server = self.server
            logger = self.logger
            self.stop_event.set()
        if server is not None:
            for _ in range(3):
                try:
                    server.broadcast(f"1{self.config.slot}{NEUTRAL_DISCONNECT}")
                except OSError:
                    pass
                time.sleep(0.02)
            server.close()
        if thread is not None and thread.is_alive():
            thread.join(timeout=1.5)
        if logger is not None:
            logger.log("[server] stopped")
            logger.close()
        with self.lock:
            self.thread = None
            self.server = None
            self.logger = None
            self.keyboard = None
            self.xinput = None
            self.started_at = None
        self._event("info", "Server stopped.")
        return self.snapshot()

    @property
    def is_running(self) -> bool:
        return self.thread is not None and self.thread.is_alive()

    def _loop(self) -> None:
        while not self.stop_event.is_set():
            interval = 1.0 / max(1.0, float(self.config.rate))
            server = self.server
            if server is None:
                break
            try:
                server.poll_clients()
                android_state, android_live = server.android_state_snapshot()
                state, controller_index, actions, chord_events = merged_state(
                    self.xinput,
                    self.keyboard,
                    self.settings_obj.controller_chords,
                    android_state=android_state,
                    android_live=android_live,
                )
                manual_actions = self._active_manual_actions()
                state.apply_actions(manual_actions)
                actions.update(manual_actions)
                packet = state.to_wireless_packet(self.config.slot)
                server.broadcast(packet)
                if self.logger:
                    self.runtime_log.observe(
                        self.logger,
                        server,
                        controller_index,
                        self.config.slot,
                        chord_events,
                        state=state,
                    )
                with self.lock:
                    self.last_state = state
                    self.last_packet = packet
                    self.last_actions = actions
                    self.last_chords = chord_events
                    self.last_controller_index = controller_index
                    self.update_count += 1
                    for action in ACTION_ORDER:
                        if state.has_action(action):
                            self.tested.add(action)
                server.poll_clients()
            except Exception as exc:
                self.error = str(exc)
                self._event("err", f"Runtime loop error: {exc}")
            time.sleep(interval)

    def _settings_json(self) -> dict[str, Any]:
        payload = serialize_settings(self.settings_obj)
        payload["runtime"] = {
            "host": self.config.host,
            "port": self.config.port,
            "slot": self.config.slot,
            "rate": self.config.rate,
            "ui_scale": self.config.ui_scale,
            "theme": self.config.theme,
            "auto_start": self.config.auto_start,
        }
        return payload

    def persist(self) -> Path:
        path = resolve_settings_path(self.config.settings)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self._settings_json(), indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        self._event("ok", f"Settings saved to {path}.")
        return path

    def settings_payload(self) -> dict[str, Any]:
        return {
            "host": self.config.host,
            "port": self.config.port,
            "slot": self.config.slot,
            "rate": self.config.rate,
            "ui_scale": self.config.ui_scale,
            "theme": self.config.theme,
            "auto_start": self.config.auto_start,
            "settings_file": str(resolve_settings_path(self.config.settings)),
            "log_file": str(resolve_runtime_path(self.config.log_file, DEFAULT_LOG_FILE).resolve()),
        }

    def update_settings(self, data: dict[str, Any], *, persist: bool = True) -> dict[str, Any]:
        network_keys = {"host", "port", "slot", "rate"}
        if self.is_running and network_keys.intersection(data):
            raise ValueError("Stop the server before changing bind address, port, rate, or slot.")
        with self.lock:
            if "host" in data:
                self.config.host = str(data["host"]).strip() or "0.0.0.0"
            if "port" in data:
                self.config.port = max(1, min(65535, int(data["port"])))
            if "slot" in data:
                self.config.slot = max(0, min(3, int(data["slot"])))
            if "rate" in data:
                self.config.rate = max(1.0, min(240.0, float(data["rate"])))
            if "ui_scale" in data:
                self.config.ui_scale = str(data["ui_scale"])
            if "theme" in data:
                self.config.theme = str(data["theme"])
            if "auto_start" in data:
                self.config.auto_start = bool(data["auto_start"])
        if persist:
            self.persist()
        return self.snapshot()

    def hotkeys_payload(self) -> list[dict[str, Any]]:
        return [
            {
                "vk": vk,
                "key": format_vk_label(vk),
                "action": action,
                "label": ACTION_LABELS.get(action, action),
            }
            for vk, action in sorted(self.settings_obj.keyboard_bindings.items())
        ]

    def update_hotkeys(self, items: list[Any], *, persist: bool = True) -> dict[str, Any]:
        bindings: dict[int, str] = {}
        for item in items:
            if isinstance(item, dict):
                raw_key = item.get("vk", item.get("key"))
                raw_action = item.get("action", item.get("label"))
            elif isinstance(item, list) and len(item) >= 2:
                raw_key, raw_action = item[0], item[1]
            else:
                raise ValueError("hotkey entries must be objects or [key, action]")
            bindings[vk_id(raw_key)] = action_id(raw_action)
        with self.lock:
            self.settings_obj.keyboard_bindings = dict(sorted(bindings.items()))
            if self.keyboard is not None:
                self.keyboard.bindings = self.settings_obj.keyboard_bindings
        if persist:
            self.persist()
        self._event("info", "Hotkeys updated.")
        return {"hotkeys": self.hotkeys_payload(), "status": self.snapshot()}

    def chords_payload(self) -> list[dict[str, Any]]:
        return [
            {
                "components": list(chord.components),
                "target": chord.action,
                "action": chord.action,
                "label": ACTION_LABELS.get(chord.action, chord.action),
                "enabled": True,
                "consume": chord.consume,
            }
            for chord in self.settings_obj.controller_chords
        ]

    def update_chords(self, items: list[Any], *, persist: bool = True) -> dict[str, Any]:
        chords: list[ControllerChord] = []
        for item in items:
            if not isinstance(item, dict):
                raise ValueError("chord entries must be objects")
            if item.get("enabled", True) is False:
                continue
            components = item.get("components", [])
            if not isinstance(components, list) or not components:
                raise ValueError("chord components must be a non-empty list")
            action = item.get("target", item.get("action"))
            chords.append(
                ControllerChord(
                    tuple(action_id(component) for component in components),
                    normalize_action_name(action_id(action)),
                    bool(item.get("consume", True)),
                )
            )
        with self.lock:
            self.settings_obj.controller_chords = chords
        if persist:
            self.persist()
        self._event("info", "Chords updated.")
        return {"chords": self.chords_payload(), "status": self.snapshot()}

    def logs_payload(self) -> list[dict[str, Any]]:
        lines = list(self.events)
        path = resolve_runtime_path(self.config.log_file, DEFAULT_LOG_FILE)
        if path.exists():
            try:
                tail = path.read_text(encoding="utf-8", errors="replace").splitlines()[-80:]
                for line in tail:
                    lines.append(parse_log_line(line))
            except OSError:
                pass
        return lines[-200:]

    def reset_test(self) -> dict[str, Any]:
        with self.lock:
            self.tested.clear()
        return self.test_payload()

    def test_payload(self) -> dict[str, Any]:
        with self.lock:
            tested = sorted(self.tested)
            state = state_payload(self.last_state)
        return {"tested": tested, "state": state}

    def rol_payload(self, console_clients: int | None = None) -> dict[str, Any]:
        selected = max(0, min(3, int(self.config.slot)))
        if console_clients is None:
            server = self.server
            console_clients = server.console_client_count() if server else 0
        active = self.is_running and int(console_clients or 0) > 0
        return {
            "selected": selected,
            "selected_number": selected + 1,
            "active": active,
            "slots": [
                {
                    "slot": slot,
                    "number": slot + 1,
                    "selected": slot == selected,
                    "active": active and slot == selected,
                }
                for slot in range(4)
            ],
        }

    def lean_state(self) -> dict[str, Any]:
        with self.lock:
            state = state_payload(self.last_state)
            server = self.server
            console_clients = server.console_client_count() if server else 0
            android_clients = server.android_client_count() if server else 0
            clients = server.client_count() if server else 0
            return {
                "running": self.is_running,
                "error": self.error,
                "slot": self.config.slot,
                "selected_slot": self.config.slot,
                "selected_slot_number": self.config.slot + 1,
                "rol": self.rol_payload(console_clients),
                "clients": clients,
                "console_clients": console_clients,
                "android_clients": android_clients,
                "state": state,
                "packet": self.last_packet,
                "packet_bytes": packet_bytes(self.last_packet),
                "updates": self.update_count,
                "controller_index": self.last_controller_index,
                "actions": sorted(self.last_actions),
                "chords_active": list(self.last_chords),
                "manual_active": sorted(self.manual_last_actions),
                "test": {"tested": sorted(self.tested), "state": state},
            }

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            server = self.server
            uptime = 0 if self.started_at is None else max(0, int(time.monotonic() - self.started_at))
            android_state, android_live = (None, False)
            clients = 0
            console_clients = 0
            android_clients = 0
            console_peer = None
            client_peer = None
            if server is not None:
                android_state, android_live = server.android_state_snapshot()
                clients = server.client_count()
                console_clients = server.console_client_count()
                android_clients = server.android_client_count()
                console_peer = server.latest_console_client_address()
                client_peer = server.latest_client_address()
            return {
                "running": self.is_running,
                "error": self.error,
                "host": self.config.host,
                "port": self.config.port,
                "slot": self.config.slot,
                "selected_slot": self.config.slot,
                "selected_slot_number": self.config.slot + 1,
                "rol": self.rol_payload(console_clients),
                "rate": self.config.rate,
                "pc_ip": local_ipv4_address(),
                "uptime": uptime,
                "clients": clients,
                "console_clients": console_clients,
                "android_clients": android_clients,
                "console_peer": list(console_peer) if console_peer else None,
                "client_peer": list(client_peer) if client_peer else None,
                "android_live": android_live,
                "state": state_payload(self.last_state),
                "android_state": state_payload(android_state) if android_state else None,
                "packet": self.last_packet,
                "packet_bytes": packet_bytes(self.last_packet),
                "updates": self.update_count,
                "controller_index": self.last_controller_index,
                "actions": sorted(self.last_actions),
                "chords_active": list(self.last_chords),
                "manual_active": sorted(self.manual_last_actions),
                "settings": self.settings_payload(),
                "hotkeys": self.hotkeys_payload(),
                "chords": self.chords_payload(),
                "logs": self.logs_payload()[-40:],
                "test": self.test_payload(),
            }

    def close(self) -> None:
        if self.is_running:
            self.stop()
        else:
            logger = self.logger
            if logger is not None:
                logger.close()


def config_from_args(args: Any) -> RuntimeConfig:
    return RuntimeConfig(
        host=getattr(args, "host", "0.0.0.0"),
        port=int(getattr(args, "port", DEFAULT_PORT)),
        slot=int(getattr(args, "slot", 0)),
        rate=float(getattr(args, "rate", 60.0)),
        log_file=getattr(args, "log_file", DEFAULT_LOG_FILE),
        settings=getattr(args, "settings", SETTINGS_FILE_NAME),
        no_keyboard=bool(getattr(args, "no_keyboard", False)),
        no_xinput=bool(getattr(args, "no_xinput", False)),
        auto_start=not bool(getattr(args, "no_auto_start", False)),
    )
