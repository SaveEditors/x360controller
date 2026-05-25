#!/usr/bin/env python3
"""
PC keyboard/XInput controller server for WirelessInput360.

WirelessInput360 runs on the Xbox 360 as a DashLaunch plugin and connects back
to this process over WebSocket. This server sends the same packet format as the
upstream Windows app, but uses only Python stdlib and Win32/XInput.
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
import select
import socket
import struct
import sys
import threading
import time
import urllib.error

from local_control import discover_api, request_json

if __name__ == "__main__":
    sys.modules.setdefault("wireless_controller_server", sys.modules[__name__])


GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
DEFAULT_PORT = 3000
DEFAULT_LOG_FILE = "controlleremu_pc.log"
SETTINGS_FILE_NAME = "controlleremu_settings.json"
PRESETS_FILE_NAME = "controlleremu_presets.json"
NEUTRAL_DISCONNECT = "80807f7f0800000000"
ANDROID_REMOTE_TIMEOUT_SECONDS = 2.0
ANDROID_HELLO = "HELLO:android"
CONSOLE_ROLE_GRACE_SECONDS = 0.35


XINPUT_GAMEPAD_DPAD_UP = 0x0001
XINPUT_GAMEPAD_DPAD_DOWN = 0x0002
XINPUT_GAMEPAD_DPAD_LEFT = 0x0004
XINPUT_GAMEPAD_DPAD_RIGHT = 0x0008
XINPUT_GAMEPAD_START = 0x0010
XINPUT_GAMEPAD_BACK = 0x0020
XINPUT_GAMEPAD_LEFT_THUMB = 0x0040
XINPUT_GAMEPAD_RIGHT_THUMB = 0x0080
XINPUT_GAMEPAD_LEFT_SHOULDER = 0x0100
XINPUT_GAMEPAD_RIGHT_SHOULDER = 0x0200
XINPUT_GAMEPAD_GUIDE = 0x0400
XINPUT_GAMEPAD_A = 0x1000
XINPUT_GAMEPAD_B = 0x2000
XINPUT_GAMEPAD_X = 0x4000
XINPUT_GAMEPAD_Y = 0x8000


ACTION_NAMES = {
    "A",
    "B",
    "X",
    "Y",
    "GUIDE",
    "START",
    "BACK",
    "LB",
    "RB",
    "LT",
    "RT",
    "LS",
    "RS",
    "DPAD_UP",
    "DPAD_DOWN",
    "DPAD_LEFT",
    "DPAD_RIGHT",
    "L_UP",
    "L_DOWN",
    "L_LEFT",
    "L_RIGHT",
    "R_UP",
    "R_DOWN",
    "R_LEFT",
    "R_RIGHT",
}

ACTION_ORDER = [
    "A",
    "B",
    "X",
    "Y",
    "LB",
    "RB",
    "LT",
    "RT",
    "BACK",
    "START",
    "GUIDE",
    "LS",
    "RS",
    "DPAD_UP",
    "DPAD_DOWN",
    "DPAD_LEFT",
    "DPAD_RIGHT",
    "L_UP",
    "L_DOWN",
    "L_LEFT",
    "L_RIGHT",
    "R_UP",
    "R_DOWN",
    "R_LEFT",
    "R_RIGHT",
]

ACTION_LABELS = {
    "A": "A",
    "B": "B",
    "X": "X",
    "Y": "Y",
    "LB": "Left Bumper",
    "RB": "Right Bumper",
    "LT": "Left Trigger",
    "RT": "Right Trigger",
    "BACK": "Back",
    "START": "Start",
    "GUIDE": "Guide",
    "LS": "Left Stick Click",
    "RS": "Right Stick Click",
    "DPAD_UP": "D-pad Up",
    "DPAD_DOWN": "D-pad Down",
    "DPAD_LEFT": "D-pad Left",
    "DPAD_RIGHT": "D-pad Right",
    "L_UP": "Left Stick Up",
    "L_DOWN": "Left Stick Down",
    "L_LEFT": "Left Stick Left",
    "L_RIGHT": "Left Stick Right",
    "R_UP": "Right Stick Up",
    "R_DOWN": "Right Stick Down",
    "R_LEFT": "Right Stick Left",
    "R_RIGHT": "Right Stick Right",
}

ACTION_ALIASES = {
    "UP": "DPAD_UP",
    "DOWN": "DPAD_DOWN",
    "LEFT": "DPAD_LEFT",
    "RIGHT": "DPAD_RIGHT",
    "DPADUP": "DPAD_UP",
    "DPADDOWN": "DPAD_DOWN",
    "DPADLEFT": "DPAD_LEFT",
    "DPADRIGHT": "DPAD_RIGHT",
    "D_UP": "DPAD_UP",
    "D_DOWN": "DPAD_DOWN",
    "D_LEFT": "DPAD_LEFT",
    "D_RIGHT": "DPAD_RIGHT",
    "L3": "LS",
    "R3": "RS",
    "SELECT": "BACK",
    "MENU": "START",
    "LEFT_BUMPER": "LB",
    "RIGHT_BUMPER": "RB",
    "LEFT_TRIGGER": "LT",
    "RIGHT_TRIGGER": "RT",
    "LEFT_STICK": "LS",
    "RIGHT_STICK": "RS",
    "LEFT_STICK_UP": "L_UP",
    "LEFT_STICK_DOWN": "L_DOWN",
    "LEFT_STICK_LEFT": "L_LEFT",
    "LEFT_STICK_RIGHT": "L_RIGHT",
    "RIGHT_STICK_UP": "R_UP",
    "RIGHT_STICK_DOWN": "R_DOWN",
    "RIGHT_STICK_LEFT": "R_LEFT",
    "RIGHT_STICK_RIGHT": "R_RIGHT",
    "LS_UP": "L_UP",
    "LS_DOWN": "L_DOWN",
    "LS_LEFT": "L_LEFT",
    "LS_RIGHT": "L_RIGHT",
    "RS_UP": "R_UP",
    "RS_DOWN": "R_DOWN",
    "RS_LEFT": "R_LEFT",
    "RS_RIGHT": "R_RIGHT",
}


def runtime_root() -> Path:
    if getattr(sys, "frozen", False):
        try:
            return Path(sys.executable).resolve().parent
        except OSError:
            pass
    return Path.cwd()


def resolve_runtime_path(path: str | None, default_name: str) -> Path:
    raw_path = (path or default_name).strip()
    resolved = Path(raw_path).expanduser()
    if resolved.is_absolute():
        return resolved
    return runtime_root() / resolved


PRESS_EVENT_BUTTONS: tuple[tuple[str, str], ...] = (
    ("a", "A"),
    ("b", "B"),
    ("x", "X"),
    ("y", "Y"),
    ("lb", "LB"),
    ("rb", "RB"),
    ("ls", "LS"),
    ("rs", "RS"),
    ("start", "Start"),
    ("back", "Back"),
    ("guide", "Guide"),
    ("dpad_up", "D-pad Up"),
    ("dpad_down", "D-pad Down"),
    ("dpad_left", "D-pad Left"),
    ("dpad_right", "D-pad Right"),
)

PRESS_EVENT_TRIGGERS: tuple[tuple[str, str], ...] = (
    ("lt", "Left trigger"),
    ("rt", "Right trigger"),
)


VK_ESCAPE = 0x1B
VK_RETURN = 0x0D
VK_BACK = 0x08
VK_LEFT = 0x25
VK_UP = 0x26
VK_RIGHT = 0x27
VK_DOWN = 0x28
VK_OEM_4 = 0xDB
VK_OEM_6 = 0xDD
VK_NUMPAD2 = 0x62
VK_NUMPAD4 = 0x64
VK_NUMPAD5 = 0x65
VK_NUMPAD6 = 0x66
VK_NUMPAD8 = 0x68


DEFAULT_KEY_BINDINGS = {
    0x41: "A",
    0x42: "B",
    0x58: "X",
    0x59: "Y",
    0x47: "GUIDE",
    VK_RETURN: "START",
    VK_BACK: "BACK",
    0x31: "LT",
    0x32: "LB",
    0x33: "RB",
    0x34: "RT",
    VK_OEM_4: "LS",
    VK_OEM_6: "RS",
    VK_UP: "DPAD_UP",
    VK_DOWN: "DPAD_DOWN",
    VK_LEFT: "DPAD_LEFT",
    VK_RIGHT: "DPAD_RIGHT",
    VK_NUMPAD8: "L_UP",
    VK_NUMPAD5: "L_DOWN",
    VK_NUMPAD4: "L_LEFT",
    VK_NUMPAD6: "L_RIGHT",
    0x49: "R_UP",
    0x4B: "R_DOWN",
    0x4A: "R_LEFT",
    0x4C: "R_RIGHT",
}


KEY_LABELS = {
    0x41: "A",
    0x42: "B",
    0x58: "X",
    0x59: "Y",
    0x47: "G",
    VK_RETURN: "Enter",
    VK_BACK: "Backspace",
    0x31: "1",
    0x32: "2",
    0x33: "3",
    0x34: "4",
    VK_OEM_4: "[",
    VK_OEM_6: "]",
    VK_UP: "Up",
    VK_DOWN: "Down",
    VK_LEFT: "Left",
    VK_RIGHT: "Right",
    VK_NUMPAD8: "Numpad8",
    VK_NUMPAD5: "Numpad5",
    VK_NUMPAD4: "Numpad4",
    VK_NUMPAD6: "Numpad6",
    0x49: "I",
    0x4B: "K",
    0x4A: "J",
    0x4C: "L",
}


@dataclass(frozen=True)
class ControllerChord:
    components: tuple[str, ...]
    action: str
    consume: bool = True

    def display_label(self) -> str:
        components = " + ".join(ACTION_LABELS.get(component, component) for component in self.components)
        target = ACTION_LABELS.get(self.action, self.action)
        return f"{components} -> {target}"


@dataclass
class ControllerSettings:
    keyboard_bindings: dict[int, str]
    controller_chords: list[ControllerChord]


@dataclass
class PresetStore:
    active: str
    presets: dict[str, ControllerSettings]


def normalize_action_name(action: str) -> str:
    normalized = str(action).strip().upper().replace("-", "_").replace(" ", "_")
    normalized = ACTION_ALIASES.get(normalized, normalized)
    if normalized not in ACTION_NAMES:
        raise ValueError(f"Unknown action {action!r}")
    return normalized


def default_settings() -> ControllerSettings:
    return ControllerSettings(
        keyboard_bindings=dict(DEFAULT_KEY_BINDINGS),
        controller_chords=[ControllerChord(("LB", "RB", "START"), "GUIDE", True)],
    )


def clone_settings(settings: ControllerSettings) -> ControllerSettings:
    return ControllerSettings(
        keyboard_bindings=dict(settings.keyboard_bindings),
        controller_chords=[
            ControllerChord(tuple(chord.components), chord.action, bool(chord.consume))
            for chord in settings.controller_chords
        ],
    )


def default_preset_store(base_settings: ControllerSettings | None = None) -> PresetStore:
    return PresetStore("Default", {"Default": clone_settings(base_settings or default_settings())})


def resolve_settings_path(path: str | None = None) -> Path:
    return resolve_runtime_path(path, SETTINGS_FILE_NAME)


def resolve_presets_path(path: str | None = None, *, settings_path: str | None = None) -> Path:
    raw_path = (path or "").strip()
    if raw_path:
        return resolve_runtime_path(raw_path, PRESETS_FILE_NAME)
    if settings_path is not None:
        return resolve_settings_path(settings_path).with_name(PRESETS_FILE_NAME)
    return resolve_runtime_path(None, PRESETS_FILE_NAME)


def format_vk_label(vk: int) -> str:
    return KEY_LABELS.get(vk, f"VK_{vk:02X}")


def format_chord(chord: ControllerChord) -> str:
    return chord.display_label()


def parse_vk_value(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError("empty key code")
        base = 16 if text.lower().startswith("0x") else 10
        return int(text, base)
    raise ValueError(f"Unsupported key code type: {type(value).__name__}")


def parse_keyboard_bindings(raw: object | None) -> dict[int, str]:
    if raw is None:
        return dict(DEFAULT_KEY_BINDINGS)

    items: list[tuple[object, object]]
    if isinstance(raw, dict):
        items = list(raw.items())
    elif isinstance(raw, list):
        items = []
        for entry in raw:
            if not isinstance(entry, dict):
                raise ValueError("keyboard_bindings list entries must be objects")
            items.append((entry.get("vk"), entry.get("action")))
    else:
        raise ValueError("keyboard_bindings must be an object or list")

    bindings: dict[int, str] = {}
    for raw_vk, raw_action in items:
        vk = parse_vk_value(raw_vk)
        action = normalize_action_name(raw_action)
        bindings[vk] = action
    return dict(sorted(bindings.items()))


def _chord_entry_values(entry: dict[str, object]) -> tuple[object | None, object | None, object]:
    component_keys = ("components", "input", "inputs", "combo", "buttons", "chord")
    action_keys = ("action", "output", "target", "binding")
    enabled_keys = ("enabled", "active", "consume")

    components_raw: object | None = None
    for key in component_keys:
        if key in entry:
            components_raw = entry.get(key)
            break

    action_raw: object | None = None
    for key in action_keys:
        if key in entry:
            action_raw = entry.get(key)
            break

    enabled_raw: object = True
    for key in enabled_keys:
        if key in entry:
            enabled_raw = entry.get(key, True)
            break

    return components_raw, action_raw, enabled_raw


def parse_controller_chords(raw: object | None) -> list[ControllerChord]:
    if raw is None:
        return [ControllerChord(("LB", "RB", "START"), "GUIDE", True)]
    if not isinstance(raw, list):
        raise ValueError("controller_chords must be a list")

    chords: list[ControllerChord] = []
    for entry in raw:
        if not isinstance(entry, dict):
            raise ValueError("controller_chords list entries must be objects")
        components_raw, action_raw, enabled_raw = _chord_entry_values(entry)
        if not isinstance(components_raw, list) or not components_raw:
            raise ValueError("controller chord components must be a non-empty list")
        components = tuple(normalize_action_name(component) for component in components_raw)
        action = normalize_action_name(action_raw)
        chords.append(ControllerChord(components, action, bool(enabled_raw)))
    return chords


def _settings_payload(settings: ControllerSettings) -> dict[str, object]:
    return {
        "keyboard_bindings": [
            {"vk": vk, "action": action}
            for vk, action in sorted(settings.keyboard_bindings.items())
        ],
        "controller_chords": [
            {
                "components": list(chord.components),
                "action": chord.action,
                "consume": chord.consume,
            }
            for chord in settings.controller_chords
        ],
    }


def settings_from_preset_data(data: object) -> ControllerSettings:
    if not isinstance(data, dict):
        raise ValueError("preset entry must contain a JSON object")
    if "hotkeys" in data or "chords" in data:
        keyboard_bindings = parse_keyboard_bindings(data.get("hotkeys"))
        controller_chords = parse_controller_chords(data.get("chords"))
        return ControllerSettings(keyboard_bindings, controller_chords)
    return settings_from_data(data)


def settings_from_data(data: object) -> ControllerSettings:
    if not isinstance(data, dict):
        raise ValueError("settings file must contain a JSON object")

    if "keyboard_bindings" in data or "controller_chords" in data:
        keyboard_bindings = parse_keyboard_bindings(data.get("keyboard_bindings"))
        controller_chords = parse_controller_chords(data.get("controller_chords"))
        return ControllerSettings(keyboard_bindings, controller_chords)

    if "hotkeys" in data or "chords" in data:
        keyboard_bindings = parse_keyboard_bindings(data.get("hotkeys"))
        controller_chords = parse_controller_chords(data.get("chords"))
        return ControllerSettings(keyboard_bindings, controller_chords)

    keyboard_bindings = parse_keyboard_bindings(data)
    controller_chords = default_settings().controller_chords
    return ControllerSettings(keyboard_bindings, controller_chords)


def load_settings(path: str | None = None) -> ControllerSettings:
    resolved = resolve_settings_path(path)
    if not resolved.exists():
        return default_settings()
    data = json.loads(resolved.read_text(encoding="utf-8"))
    return settings_from_data(data)


def serialize_settings(settings: ControllerSettings) -> dict[str, object]:
    return {
        "version": 1,
        **_settings_payload(settings),
    }


def save_settings(path: str | None, settings: ControllerSettings) -> Path:
    resolved = resolve_settings_path(path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(
        json.dumps(serialize_settings(settings), indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    return resolved


def serialize_preset_store(store: PresetStore) -> dict[str, object]:
    presets: dict[str, object] = {}
    for name, settings in store.presets.items():
        presets[name] = {
            "hotkeys": _settings_payload(settings)["keyboard_bindings"],
            "chords": _settings_payload(settings)["controller_chords"],
        }
    active = store.active if store.active in presets else next(iter(presets), "Default")
    return {
        "version": 1,
        "active": active,
        "presets": presets,
    }


def load_presets(
    path: str | None = None,
    *,
    settings_path: str | None = None,
    base_settings: ControllerSettings | None = None,
) -> PresetStore:
    resolved = resolve_presets_path(path, settings_path=settings_path)
    if not resolved.exists():
        return default_preset_store(base_settings)

    data = json.loads(resolved.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("presets file must contain a JSON object")

    presets_raw = data.get("presets")
    if not isinstance(presets_raw, dict):
        raise ValueError("presets file must contain a presets object")

    presets: dict[str, ControllerSettings] = {}
    for raw_name, raw_entry in presets_raw.items():
        name = str(raw_name).strip()
        if not name:
            continue
        presets[name] = settings_from_preset_data(raw_entry)

    if not presets:
        return default_preset_store(base_settings)

    active = str(data.get("active", "Default")).strip() or "Default"
    if active not in presets:
        active = next(iter(presets))
    return PresetStore(active, presets)


def save_presets(
    path: str | None,
    store: PresetStore,
    *,
    settings_path: str | None = None,
) -> Path:
    resolved = resolve_presets_path(path, settings_path=settings_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(
        json.dumps(serialize_preset_store(store), indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    return resolved


class XINPUT_GAMEPAD(ctypes.Structure):
    _fields_ = [
        ("wButtons", ctypes.c_ushort),
        ("bLeftTrigger", ctypes.c_ubyte),
        ("bRightTrigger", ctypes.c_ubyte),
        ("sThumbLX", ctypes.c_short),
        ("sThumbLY", ctypes.c_short),
        ("sThumbRX", ctypes.c_short),
        ("sThumbRY", ctypes.c_short),
    ]


class XINPUT_STATE(ctypes.Structure):
    _fields_ = [
        ("dwPacketNumber", ctypes.c_uint),
        ("Gamepad", XINPUT_GAMEPAD),
    ]


def trim_text(text: str, limit: int = 120) -> str:
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)] + "..."


@dataclass
class ControllerPressTracker:
    trigger_on_threshold: int = 64
    trigger_off_threshold: int = 56
    _initialized: bool = False
    _button_states: dict[str, bool] = field(default_factory=dict)
    _trigger_states: dict[str, bool] = field(default_factory=dict)

    @staticmethod
    def _trigger_percent(value: int) -> int:
        return max(0, min(100, int(round(int(value) * 100.0 / 255.0))))

    def observe(self, state: "ControllerState") -> tuple[str, ...]:
        if not self._initialized:
            self._initialized = True
            self._button_states = {attr: bool(getattr(state, attr)) for attr, _ in PRESS_EVENT_BUTTONS}
            self._trigger_states = {
                attr: int(getattr(state, attr)) >= self.trigger_on_threshold for attr, _ in PRESS_EVENT_TRIGGERS
            }
            return ()

        events: list[str] = []

        for attr, label in PRESS_EVENT_BUTTONS:
            active = bool(getattr(state, attr))
            previous = self._button_states.get(attr, False)
            if active and not previous:
                events.append(f"{label} pressed")
            self._button_states[attr] = active

        for attr, label in PRESS_EVENT_TRIGGERS:
            value = max(0, min(255, int(getattr(state, attr))))
            active = self._trigger_states.get(attr, False)
            if active:
                if value <= self.trigger_off_threshold:
                    active = False
            elif value >= self.trigger_on_threshold:
                active = True
                events.append(f"{label} pressed ({self._trigger_percent(value)}%)")
            self._trigger_states[attr] = active

        return tuple(events)


class EventLogger:
    def __init__(self, path: str | None):
        self.requested_path = (path or "").strip()
        self.path = ""
        self._fh = None
        self._lock = threading.Lock()

        if not self.requested_path:
            return

        try:
            resolved = resolve_runtime_path(self.requested_path, DEFAULT_LOG_FILE).resolve()
            resolved.parent.mkdir(parents=True, exist_ok=True)
            self._fh = resolved.open("a", encoding="utf-8", newline="\n")
            self.path = str(resolved)
        except OSError as exc:
            print(f"[log] disabled: {exc}", file=sys.stderr)

    @property
    def enabled(self) -> bool:
        return self._fh is not None

    @property
    def label(self) -> str:
        return self.path if self.enabled else "off"

    def log(self, message: str) -> None:
        if self._fh is None:
            return
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            self._fh.write(f"{timestamp} {message}\n")
            self._fh.flush()

    def close(self) -> None:
        if self._fh is None:
            return
        with self._lock:
            self._fh.close()
            self._fh = None


@dataclass
class RuntimeLogState:
    last_client_count: int = 0
    last_android_client_count: int = 0
    last_android_active: bool = False
    last_controller_index: int | None = None
    last_slot: int | None = None
    last_vibration: str = ""
    last_chords: tuple[str, ...] = ()
    press_tracker: ControllerPressTracker = field(default_factory=ControllerPressTracker)

    def observe(
        self,
        logger: EventLogger | None,
        server: "WirelessInputServer",
        controller_index: int | None,
        slot: int,
        chord_events: tuple[str, ...] = (),
        state: ControllerState | None = None,
    ) -> tuple[str, ...]:
        press_events: tuple[str, ...] = ()
        if state is not None:
            press_events = self.press_tracker.observe(state)

        logger_enabled = logger is not None and logger.enabled
        if logger_enabled:
            for event in server.drain_connection_events():
                logger.log(event)

        if self.last_slot is None:
            self.last_slot = slot
            if logger_enabled:
                logger.log(f"[server] slot={slot}")
        elif self.last_slot != slot:
            self.last_slot = slot
            if logger_enabled:
                logger.log(f"[server] slot={slot}")

        client_count = server.console_client_count()
        if client_count != self.last_client_count:
            if logger_enabled:
                if self.last_client_count > 0 and client_count == 0:
                    logger.log("[ws] console disconnected")
                elif self.last_client_count == 0 and client_count > 0:
                    logger.log("[ws] console connected")
                else:
                    logger.log(f"[ws] clients={client_count}")
            self.last_client_count = client_count

        android_client_count = server.android_client_count()
        if android_client_count != self.last_android_client_count:
            if logger_enabled:
                if self.last_android_client_count > 0 and android_client_count == 0:
                    logger.log("[android] disconnected")
                elif self.last_android_client_count == 0 and android_client_count > 0:
                    logger.log("[android] connected")
                else:
                    logger.log(f"[android] clients={android_client_count}")
            self.last_android_client_count = android_client_count

        android_active = server.android_remote_live()
        if android_active != self.last_android_active:
            if logger_enabled:
                if android_active:
                    logger.log("[android] remote input active")
                else:
                    logger.log("[android] remote input idle")
            self.last_android_active = android_active

        if controller_index != self.last_controller_index:
            if logger_enabled:
                if controller_index is None:
                    logger.log("[xinput] controller disconnected")
                else:
                    logger.log(f"[xinput] controller connected index={controller_index}")
            self.last_controller_index = controller_index

        if logger_enabled and press_events:
            for event in press_events:
                logger.log(f"[input] {event}")

        if chord_events != self.last_chords:
            if logger_enabled:
                for chord in chord_events:
                    if chord not in self.last_chords:
                        logger.log(f"[chord] {chord}")
            self.last_chords = chord_events

        vibration = server.last_vibration
        if vibration and vibration != self.last_vibration:
            if logger_enabled:
                logger.log(f"[vibration] {trim_text(vibration)}")
            self.last_vibration = vibration

        return press_events


def clamp_byte(value: int) -> int:
    return max(0, min(255, int(value)))


def axis_to_byte(value: int) -> int:
    value = max(-32768, min(32767, int(value)))
    if value >= 0:
        return 128 + ((value * 127) // 32767)
    return 128 + ((value * 128) // 32768)


def y_axis_to_byte(value: int) -> int:
    value = max(-32768, min(32767, int(value)))
    if value >= 0:
        return 127 - ((value * 127) // 32767)
    return 127 - ((value * 128) // 32768)


def axis_from_byte(value: int) -> int:
    value = clamp_byte(value)
    if value == 128:
        return 0
    if value > 128:
        return int(round((value - 128) * 32767 / 127))
    return -int(round((128 - value) * 32768 / 128))


def y_axis_from_byte(value: int) -> int:
    value = clamp_byte(value)
    if value == 127:
        return 0
    if value < 127:
        return int(round((127 - value) * 32767 / 127))
    return -int(round((value - 127) * 32768 / 128))


def controller_state_from_wireless_bytes(raw: bytes) -> ControllerState:
    if len(raw) != 9:
        raise ValueError(f"expected 9 payload bytes, got {len(raw)}")

    hat = raw[4] & 0x0F
    lt_value = clamp_byte(raw[7])
    rt_value = clamp_byte(raw[8])
    lt_active = bool(raw[5] & 0x04) or lt_value > 0
    rt_active = bool(raw[5] & 0x08) or rt_value > 0

    state = ControllerState(
        lx=axis_from_byte(raw[0]),
        ly=y_axis_from_byte(raw[1]),
        rx=axis_from_byte(raw[2]),
        ry=y_axis_from_byte(raw[3]),
        lt=lt_value if lt_value > 0 else (255 if lt_active else 0),
        rt=rt_value if rt_value > 0 else (255 if rt_active else 0),
        a=bool(raw[4] & 0x20),
        b=bool(raw[4] & 0x40),
        x=bool(raw[4] & 0x10),
        y=bool(raw[4] & 0x80),
        guide=bool(raw[6] & 0x01),
        start=bool(raw[5] & 0x20),
        back=bool(raw[5] & 0x10),
        lb=bool(raw[5] & 0x01),
        rb=bool(raw[5] & 0x02),
        ls=bool(raw[5] & 0x40),
        rs=bool(raw[5] & 0x80),
        dpad_up=hat in (0, 1, 7),
        dpad_down=hat in (3, 4, 5),
        dpad_left=hat in (5, 6, 7),
        dpad_right=hat in (1, 2, 3),
    )
    return state


def decode_wireless_packet(packet: str) -> tuple[int | None, ControllerState]:
    text = str(packet).strip()
    slot: int | None = None
    payload_hex = text

    if len(text) == 20 and text[0] == "0" and text[1] in "0123":
        slot = int(text[1])
        payload_hex = text[2:]
    elif len(text) == 18:
        payload_hex = text
    else:
        raise ValueError("expected 18 payload hex digits or a 20-character wireless frame")

    try:
        raw = bytes.fromhex(payload_hex)
    except ValueError as exc:
        raise ValueError("invalid wireless packet hex") from exc

    return slot, controller_state_from_wireless_bytes(raw)


def copy_controller_state(state: ControllerState) -> ControllerState:
    return ControllerState(**vars(state))


def merge_android_state(
    base_state: ControllerState,
    android_state: ControllerState | None,
    android_live: bool,
) -> ControllerState:
    if not android_live or android_state is None:
        return base_state

    merged = copy_controller_state(base_state)
    if android_state.lx:
        merged.lx = android_state.lx
    if android_state.ly:
        merged.ly = android_state.ly
    if android_state.rx:
        merged.rx = android_state.rx
    if android_state.ry:
        merged.ry = android_state.ry
    if android_state.lt > 0:
        merged.lt = android_state.lt
    if android_state.rt > 0:
        merged.rt = android_state.rt

    merged.a = merged.a or android_state.a
    merged.b = merged.b or android_state.b
    merged.x = merged.x or android_state.x
    merged.y = merged.y or android_state.y
    merged.guide = merged.guide or android_state.guide
    merged.start = merged.start or android_state.start
    merged.back = merged.back or android_state.back
    merged.lb = merged.lb or android_state.lb
    merged.rb = merged.rb or android_state.rb
    merged.ls = merged.ls or android_state.ls
    merged.rs = merged.rs or android_state.rs
    merged.dpad_up = merged.dpad_up or android_state.dpad_up
    merged.dpad_down = merged.dpad_down or android_state.dpad_down
    merged.dpad_left = merged.dpad_left or android_state.dpad_left
    merged.dpad_right = merged.dpad_right or android_state.dpad_right
    return merged


def signed_axis_from_keys(negative: bool, positive: bool) -> int:
    if negative == positive:
        return 0
    return -32768 if negative else 32767


def hat_from_buttons(up: bool, down: bool, left: bool, right: bool) -> int:
    if up and right:
        return 1
    if down and right:
        return 3
    if down and left:
        return 5
    if up and left:
        return 7
    if up:
        return 0
    if right:
        return 2
    if down:
        return 4
    if left:
        return 6
    return 8


@dataclass
class ControllerState:
    lx: int = 0
    ly: int = 0
    rx: int = 0
    ry: int = 0
    lt: int = 0
    rt: int = 0
    a: bool = False
    b: bool = False
    x: bool = False
    y: bool = False
    guide: bool = False
    start: bool = False
    back: bool = False
    lb: bool = False
    rb: bool = False
    ls: bool = False
    rs: bool = False
    dpad_up: bool = False
    dpad_down: bool = False
    dpad_left: bool = False
    dpad_right: bool = False

    def apply_action(self, action: str) -> None:
        action = str(action).upper()
        if action == "A":
            self.a = True
        elif action == "B":
            self.b = True
        elif action == "X":
            self.x = True
        elif action == "Y":
            self.y = True
        elif action == "GUIDE":
            self.guide = True
        elif action == "START":
            self.start = True
        elif action == "BACK":
            self.back = True
        elif action == "LB":
            self.lb = True
        elif action == "RB":
            self.rb = True
        elif action == "LS":
            self.ls = True
        elif action == "RS":
            self.rs = True
        elif action == "LT":
            self.lt = 255
        elif action == "RT":
            self.rt = 255
        elif action == "DPAD_UP":
            self.dpad_up = True
        elif action == "DPAD_DOWN":
            self.dpad_down = True
        elif action == "DPAD_LEFT":
            self.dpad_left = True
        elif action == "DPAD_RIGHT":
            self.dpad_right = True
        elif action == "L_UP":
            self.ly = 32767
        elif action == "L_DOWN":
            self.ly = -32768
        elif action == "L_LEFT":
            self.lx = -32768
        elif action == "L_RIGHT":
            self.lx = 32767
        elif action == "R_UP":
            self.ry = 32767
        elif action == "R_DOWN":
            self.ry = -32768
        elif action == "R_LEFT":
            self.rx = -32768
        elif action == "R_RIGHT":
            self.rx = 32767

    def has_action(self, action: str) -> bool:
        action = str(action).upper()
        if action == "A":
            return self.a
        if action == "B":
            return self.b
        if action == "X":
            return self.x
        if action == "Y":
            return self.y
        if action == "GUIDE":
            return self.guide
        if action == "START":
            return self.start
        if action == "BACK":
            return self.back
        if action == "LB":
            return self.lb
        if action == "RB":
            return self.rb
        if action == "LS":
            return self.ls
        if action == "RS":
            return self.rs
        if action == "LT":
            return self.lt > 0
        if action == "RT":
            return self.rt > 0
        if action == "DPAD_UP":
            return self.dpad_up
        if action == "DPAD_DOWN":
            return self.dpad_down
        if action == "DPAD_LEFT":
            return self.dpad_left
        if action == "DPAD_RIGHT":
            return self.dpad_right
        if action == "L_UP":
            return self.ly > 0
        if action == "L_DOWN":
            return self.ly < 0
        if action == "L_LEFT":
            return self.lx < 0
        if action == "L_RIGHT":
            return self.lx > 0
        if action == "R_UP":
            return self.ry > 0
        if action == "R_DOWN":
            return self.ry < 0
        if action == "R_LEFT":
            return self.rx < 0
        if action == "R_RIGHT":
            return self.rx > 0
        return False

    def clear_action(self, action: str) -> None:
        action = str(action).upper()
        if action == "A":
            self.a = False
        elif action == "B":
            self.b = False
        elif action == "X":
            self.x = False
        elif action == "Y":
            self.y = False
        elif action == "GUIDE":
            self.guide = False
        elif action == "START":
            self.start = False
        elif action == "BACK":
            self.back = False
        elif action == "LB":
            self.lb = False
        elif action == "RB":
            self.rb = False
        elif action == "LS":
            self.ls = False
        elif action == "RS":
            self.rs = False
        elif action == "LT":
            self.lt = 0
        elif action == "RT":
            self.rt = 0
        elif action == "DPAD_UP":
            self.dpad_up = False
        elif action == "DPAD_DOWN":
            self.dpad_down = False
        elif action == "DPAD_LEFT":
            self.dpad_left = False
        elif action == "DPAD_RIGHT":
            self.dpad_right = False
        elif action == "L_UP" and self.ly > 0:
            self.ly = 0
        elif action == "L_DOWN" and self.ly < 0:
            self.ly = 0
        elif action == "L_LEFT" and self.lx < 0:
            self.lx = 0
        elif action == "L_RIGHT" and self.lx > 0:
            self.lx = 0
        elif action == "R_UP" and self.ry > 0:
            self.ry = 0
        elif action == "R_DOWN" and self.ry < 0:
            self.ry = 0
        elif action == "R_LEFT" and self.rx < 0:
            self.rx = 0
        elif action == "R_RIGHT" and self.rx > 0:
            self.rx = 0

    def apply_actions(self, actions: set[str]) -> None:
        for action in sorted(actions):
            self.apply_action(action)

    def to_wireless_packet(self, slot: int) -> str:
        face = 0
        if self.x:
            face |= 0x10
        if self.a:
            face |= 0x20
        if self.b:
            face |= 0x40
        if self.y:
            face |= 0x80

        hat = hat_from_buttons(
            self.dpad_up,
            self.dpad_down,
            self.dpad_left,
            self.dpad_right,
        )
        byte5 = face | (hat & 0x0F)

        byte6 = 0
        if self.lb:
            byte6 |= 0x01
        if self.rb:
            byte6 |= 0x02
        if self.lt > 0:
            byte6 |= 0x04
        if self.rt > 0:
            byte6 |= 0x08
        if self.back:
            byte6 |= 0x10
        if self.start:
            byte6 |= 0x20
        if self.ls:
            byte6 |= 0x40
        if self.rs:
            byte6 |= 0x80

        byte7 = 0x01 if self.guide else 0

        values = [
            axis_to_byte(self.lx),
            y_axis_to_byte(self.ly),
            axis_to_byte(self.rx),
            y_axis_to_byte(self.ry),
            byte5,
            byte6,
            byte7,
            clamp_byte(self.lt),
            clamp_byte(self.rt),
        ]
        return f"0{slot}" + "".join(f"{value:02x}" for value in values)


class XInputPoller:
    def __init__(self, preferred_index: int = 0):
        self.preferred_index = preferred_index
        self.dll = self._load_xinput()
        self.last_connected_index: int | None = None

    @staticmethod
    def _load_xinput():
        for dll_name in ("xinput1_4.dll", "xinput9_1_0.dll", "xinput1_3.dll"):
            try:
                dll = ctypes.WinDLL(dll_name)
                dll.XInputGetState.argtypes = [ctypes.c_uint, ctypes.POINTER(XINPUT_STATE)]
                dll.XInputGetState.restype = ctypes.c_uint
                return dll
            except OSError:
                continue
        return None

    def read(self) -> tuple[ControllerState | None, int | None]:
        if not self.dll:
            return None, None

        indexes = [self.preferred_index] + [i for i in range(4) if i != self.preferred_index]
        for index in indexes:
            state = XINPUT_STATE()
            result = self.dll.XInputGetState(index, ctypes.byref(state))
            if result != 0:
                continue
            self.last_connected_index = index
            gp = state.Gamepad
            buttons = int(gp.wButtons)
            out = ControllerState(
                lx=int(gp.sThumbLX),
                ly=int(gp.sThumbLY),
                rx=int(gp.sThumbRX),
                ry=int(gp.sThumbRY),
                lt=int(gp.bLeftTrigger),
                rt=int(gp.bRightTrigger),
                a=bool(buttons & XINPUT_GAMEPAD_A),
                b=bool(buttons & XINPUT_GAMEPAD_B),
                x=bool(buttons & XINPUT_GAMEPAD_X),
                y=bool(buttons & XINPUT_GAMEPAD_Y),
                guide=bool(buttons & XINPUT_GAMEPAD_GUIDE),
                start=bool(buttons & XINPUT_GAMEPAD_START),
                back=bool(buttons & XINPUT_GAMEPAD_BACK),
                lb=bool(buttons & XINPUT_GAMEPAD_LEFT_SHOULDER),
                rb=bool(buttons & XINPUT_GAMEPAD_RIGHT_SHOULDER),
                ls=bool(buttons & XINPUT_GAMEPAD_LEFT_THUMB),
                rs=bool(buttons & XINPUT_GAMEPAD_RIGHT_THUMB),
                dpad_up=bool(buttons & XINPUT_GAMEPAD_DPAD_UP),
                dpad_down=bool(buttons & XINPUT_GAMEPAD_DPAD_DOWN),
                dpad_left=bool(buttons & XINPUT_GAMEPAD_DPAD_LEFT),
                dpad_right=bool(buttons & XINPUT_GAMEPAD_DPAD_RIGHT),
            )
            return out, index

        self.last_connected_index = None
        return None, None


class KeyboardPoller:
    def __init__(self, bindings: dict[int, str]):
        if sys.platform != "win32":
            raise RuntimeError("Keyboard polling uses Win32 GetAsyncKeyState.")
        self.bindings = bindings
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
        self.user32.GetAsyncKeyState.restype = ctypes.c_short

    def is_down(self, vk: int) -> bool:
        return bool(self.user32.GetAsyncKeyState(vk) & 0x8000)

    def read_actions(self) -> set[str]:
        return {action for vk, action in self.bindings.items() if self.is_down(vk)}

    def should_quit(self) -> bool:
        return self.is_down(VK_ESCAPE)


class WirelessInputServer:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.clients: dict[socket.socket, tuple[str, int]] = {}
        self.client_roles: dict[socket.socket, str] = {}
        self.client_buffers: dict[socket.socket, bytes] = {}
        self.client_connected_at: dict[socket.socket, float] = {}
        self.connection_events: list[str] = []
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.started_event = threading.Event()
        self.start_error: OSError | None = None
        self.last_vibration = ""
        self.android_state: ControllerState | None = None
        self.android_last_update = 0.0
        self.thread = threading.Thread(target=self._serve, daemon=True)

    def start(self) -> None:
        self.thread.start()
        if not self.started_event.wait(timeout=2.0):
            raise TimeoutError("server thread did not start")
        if self.start_error is not None:
            raise self.start_error

    def client_count(self) -> int:
        self._promote_pending_clients()
        with self.lock:
            return len(self.clients)

    def android_client_count(self) -> int:
        self._promote_pending_clients()
        with self.lock:
            return sum(1 for role in self.client_roles.values() if role == "android")

    def console_client_count(self) -> int:
        self._promote_pending_clients()
        with self.lock:
            return sum(1 for client in self.clients if self.client_roles.get(client) not in {"android", "pending"})

    def latest_client_address(self) -> tuple[str, int] | None:
        self._promote_pending_clients()
        with self.lock:
            if not self.clients:
                return None
            return list(self.clients.values())[-1]

    def latest_console_client_address(self) -> tuple[str, int] | None:
        self._promote_pending_clients()
        with self.lock:
            for client in reversed(list(self.clients)):
                if self.client_roles.get(client) not in {"android", "pending"}:
                    return self.clients[client]
        return None

    def drain_connection_events(self) -> list[str]:
        with self.lock:
            events = self.connection_events[:]
            self.connection_events.clear()
        return events

    def android_remote_live(self) -> bool:
        with self.lock:
            if self.android_state is None:
                return False
            age = time.monotonic() - self.android_last_update
        return age <= ANDROID_REMOTE_TIMEOUT_SECONDS

    def android_state_snapshot(self) -> tuple[ControllerState | None, bool]:
        with self.lock:
            if self.android_state is None:
                return None, False
            state = copy_controller_state(self.android_state)
            age = time.monotonic() - self.android_last_update
        return state, age <= ANDROID_REMOTE_TIMEOUT_SECONDS

    def wait_for_client(self, timeout: float | None = None) -> bool:
        start = time.monotonic()
        while not self.stop_event.is_set():
            if self.console_client_count() > 0:
                return True
            if timeout is not None and time.monotonic() - start >= timeout:
                return False
            time.sleep(0.05)
        return False

    def close(self) -> None:
        self.stop_event.set()
        with self.lock:
            clients = list(self.clients)
            self.clients.clear()
            self.client_roles.clear()
            self.client_buffers.clear()
            self.client_connected_at.clear()
        for client in clients:
            try:
                client.close()
            except OSError:
                pass
        if self.thread.is_alive():
            self.thread.join(timeout=1.0)

    def broadcast(self, message: str) -> None:
        self._send_text_to_clients(message)

    def poll_clients(self) -> None:
        self._promote_pending_clients()
        with self.lock:
            clients = list(self.clients)
        dead: list[socket.socket] = []
        for client in clients:
            try:
                self._drain_client(client)
            except OSError:
                dead.append(client)
        if dead:
            self._remove_dead_clients(dead)

    def _send_text_to_clients(self, message: str, *, role: str | None = None) -> None:
        data = message.encode("ascii")
        if len(data) < 126:
            frame = bytes([0x81, len(data)]) + data
        elif len(data) <= 0xFFFF:
            frame = bytes([0x81, 126]) + struct.pack("!H", len(data)) + data
        else:
            frame = bytes([0x81, 127]) + struct.pack("!Q", len(data)) + data

        dead: list[socket.socket] = []
        with self.lock:
            if role is None:
                clients = list(self.clients)
            else:
                clients = [client for client in self.clients if self.client_roles.get(client) == role]
        for client in clients:
            try:
                client.sendall(frame)
            except OSError:
                dead.append(client)
        if dead:
            self._remove_dead_clients(dead)

    def _remove_dead_clients(self, dead: list[socket.socket]) -> None:
        with self.lock:
            for client in dead:
                self.clients.pop(client, None)
                self.client_roles.pop(client, None)
                self.client_buffers.pop(client, None)
                self.client_connected_at.pop(client, None)
        for client in dead:
            try:
                client.close()
            except OSError:
                pass

    def _close_clients(self, clients: list[socket.socket], reason: str) -> None:
        if not clients:
            return
        with self.lock:
            for client in clients:
                address = self.clients.pop(client, None)
                self.client_roles.pop(client, None)
                self.client_buffers.pop(client, None)
                self.client_connected_at.pop(client, None)
                if address is not None:
                    event = f"[ws] {reason} {address[0]}:{address[1]}"
                    self.connection_events.append(event)
                    print(event)
        for client in clients:
            try:
                client.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                client.close()
            except OSError:
                pass

    def _enforce_single_console_client(self, keeper: socket.socket) -> None:
        with self.lock:
            stale = [
                client
                for client in self.clients
                if client is not keeper and self.client_roles.get(client) != "android"
            ]
        self._close_clients(stale, "closed duplicate console client")

    def _promote_pending_clients(self) -> None:
        now = time.monotonic()
        keepers: list[socket.socket] = []
        with self.lock:
            for client, role in list(self.client_roles.items()):
                if role != "pending":
                    continue
                connected_at = self.client_connected_at.get(client, now)
                if now - connected_at >= CONSOLE_ROLE_GRACE_SECONDS:
                    self.client_roles[client] = "plugin"
                    keepers.append(client)
        for client in keepers:
            self._enforce_single_console_client(client)

    def _serve(self) -> None:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
                server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                server.bind((self.host, self.port))
                server.listen(4)
                server.settimeout(0.25)
                self.started_event.set()
                while not self.stop_event.is_set():
                    try:
                        client, address = server.accept()
                    except socket.timeout:
                        continue
                    except OSError:
                        break
                    try:
                        self._handshake(client)
                        client.setblocking(False)
                        with self.lock:
                            self.clients[client] = address
                            self.client_roles[client] = "pending"
                            self.client_buffers[client] = b""
                            self.client_connected_at[client] = time.monotonic()
                        print(f"[ws] client connected from {address[0]}:{address[1]}")
                    except OSError as exc:
                        print(f"[ws] rejected client {address[0]}:{address[1]}: {exc}")
                        try:
                            client.close()
                        except OSError:
                            pass
        except OSError as exc:
            self.start_error = exc
            self.started_event.set()

    def _handshake(self, client: socket.socket) -> None:
        client.settimeout(5.0)
        request = b""
        while b"\r\n\r\n" not in request:
            chunk = client.recv(4096)
            if not chunk:
                raise OSError("empty handshake")
            request += chunk
            if len(request) > 16384:
                raise OSError("oversized handshake")

        headers = request.decode("latin1", errors="replace").split("\r\n")
        key = ""
        for line in headers:
            if line.lower().startswith("sec-websocket-key:"):
                key = line.split(":", 1)[1].strip()
                break
        if not key:
            raise OSError("missing websocket key")

        accept = base64.b64encode(hashlib.sha1((key + GUID).encode("ascii")).digest()).decode("ascii")
        response = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept}\r\n"
            "\r\n"
        )
        client.sendall(response.encode("ascii"))

    def _drain_client(self, client: socket.socket) -> None:
        while True:
            ready, _, _ = select.select([client], [], [], 0)
            if not ready:
                return
            try:
                data = client.recv(4096)
            except BlockingIOError:
                return
            if not data:
                raise OSError("client disconnected")
            with self.lock:
                buffer = self.client_buffers.get(client, b"") + data
            messages, leftover = self._split_ws_text_messages(buffer)
            with self.lock:
                self.client_buffers[client] = leftover
            for text in messages:
                self._handle_client_text(client, text)

    def _handle_client_text(self, client: socket.socket, text: str) -> None:
        message = text.strip()
        if not message:
            return

        lower = message.lower()
        if lower == ANDROID_HELLO.lower():
            self._set_client_role(client, "android")
            return

        if message.startswith("R:"):
            payload = message[2:].strip()
            try:
                _, state = decode_wireless_packet(payload)
            except ValueError:
                return
            self._set_client_role(client, "android")
            with self.lock:
                self.android_state = state
                self.android_last_update = time.monotonic()
            return

        if message.startswith("V:"):
            self._set_client_role(client, "plugin")
            with self.lock:
                self.last_vibration = message
            self._send_text_to_clients(message, role="android")

    def _set_client_role(self, client: socket.socket, role: str) -> None:
        with self.lock:
            self.client_roles[client] = role
        if role != "android":
            self._enforce_single_console_client(client)

    @staticmethod
    def _split_ws_text_messages(data: bytes) -> tuple[list[str], bytes]:
        messages: list[str] = []
        offset = 0
        length = len(data)

        while True:
            if length - offset < 2:
                break

            first = data[offset]
            second = data[offset + 1]
            opcode = first & 0x0F
            masked = bool(second & 0x80)
            payload_len = second & 0x7F
            header_len = 2

            if payload_len == 126:
                if length - offset < 4:
                    break
                payload_len = struct.unpack("!H", data[offset + 2 : offset + 4])[0]
                header_len = 4
            elif payload_len == 127:
                if length - offset < 10:
                    break
                payload_len = struct.unpack("!Q", data[offset + 2 : offset + 10])[0]
                header_len = 10

            mask = b""
            if masked:
                if length - offset < header_len + 4:
                    break
                mask = data[offset + header_len : offset + header_len + 4]
                header_len += 4

            if length - offset < header_len + payload_len:
                break

            payload = data[offset + header_len : offset + header_len + payload_len]
            offset += header_len + payload_len

            if opcode != 1:
                continue

            if masked:
                payload = bytes(byte ^ mask[i % 4] for i, byte in enumerate(payload))
            messages.append(payload.decode("ascii", errors="ignore"))

        return messages, data[offset:]


def merged_state(
    xinput: XInputPoller | None,
    keyboard: KeyboardPoller | None,
    controller_chords: list[ControllerChord] | None = None,
    android_state: ControllerState | None = None,
    android_live: bool = False,
) -> tuple[ControllerState, int | None, set[str], tuple[str, ...]]:
    state = ControllerState()
    controller_index: int | None = None

    if xinput is not None:
        xinput_state, controller_index = xinput.read()
        if xinput_state is not None:
            state = xinput_state

    actions: set[str] = set()
    if keyboard is not None:
        actions = keyboard.read_actions()
        state.apply_actions(actions)

    state, actions, chord_events = apply_controller_chords(state, actions, controller_chords or [])
    state = merge_android_state(state, android_state, android_live)
    return state, controller_index, actions, chord_events


def apply_controller_chords(
    state: ControllerState,
    actions: set[str],
    controller_chords: list[ControllerChord],
) -> tuple[ControllerState, set[str], tuple[str, ...]]:
    active_chords: list[str] = []
    for chord in controller_chords:
        if not chord.components:
            continue
        if all(state.has_action(component) for component in chord.components):
            active_chords.append(chord.display_label())
            if chord.consume:
                for component in chord.components:
                    state.clear_action(component)
                    actions.discard(component)
            state.apply_action(chord.action)
            actions.add(chord.action)
    return state, actions, tuple(active_chords)


def print_bindings(bindings: dict[int, str]) -> None:
    print("[keys] ESC quits")
    for vk, action in sorted(bindings.items()):
        label = format_vk_label(vk)
        print(f"[keys] {label:<10} -> {ACTION_LABELS.get(action, action)}")


def print_chords(controller_chords: list[ControllerChord]) -> None:
    if not controller_chords:
        print("[chords] none")
        return
    for chord in controller_chords:
        consume = "consume" if chord.consume else "pass-through"
        print(f"[chords] {format_chord(chord)} ({consume})")


def print_settings(settings: ControllerSettings) -> None:
    print_bindings(settings.keyboard_bindings)
    print_chords(settings.controller_chords)


def run_demo_sequence(server: WirelessInputServer, slot: int, rate: float) -> None:
    if not server.wait_for_client(timeout=60):
        print("[demo] no console connected within 60s")
        return

    def send_for(duration: float, actions: set[str]) -> None:
        end = time.monotonic() + duration
        while time.monotonic() < end:
            state = ControllerState()
            state.apply_actions(actions)
            server.broadcast(state.to_wireless_packet(slot))
            time.sleep(rate)

    print("[demo] Guide, then A")
    send_for(0.25, {"GUIDE"})
    send_for(0.25, set())
    send_for(0.18, {"A"})
    send_for(0.20, set())
    print("[demo] done")


CONTROL_COMMANDS = {"status", "tap", "hold", "combo", "sequence"}


def parse_button_combo(value: str) -> list[str]:
    actions: list[str] = []
    for raw in str(value).split("+"):
        text = raw.strip()
        if not text:
            continue
        action = normalize_action_name(text)
        if action not in actions:
            actions.append(action)
    if not actions:
        raise ValueError("button list is empty")
    return actions


def parse_wait_ms(token: str) -> int | None:
    text = str(token).strip().lower()
    if text.startswith("wait:"):
        raw = text.split(":", 1)[1]
    elif text.startswith("wait="):
        raw = text.split("=", 1)[1]
    else:
        return None
    return max(0, min(60000, int(raw)))


def add_control_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--management-url", help="local GUI/backend API URL, default: auto-discover")
    parser.add_argument("--json", action="store_true", help="print JSON")


def parse_control_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Control a running local x360 GUI/backend.")
    add_control_common(parser)
    subparsers = parser.add_subparsers(dest="control_command", required=True)

    status = subparsers.add_parser("status", help="print local backend and console status")
    add_control_common(status)

    tap = subparsers.add_parser("tap", help="tap one button")
    add_control_common(tap)
    tap.add_argument("button")
    tap.add_argument("--ms", type=int, default=120, help="tap duration in milliseconds, default: 120")
    tap.add_argument("--force", action="store_true", help="send even when console status is not ready")

    hold = subparsers.add_parser("hold", help="hold one button for N milliseconds")
    add_control_common(hold)
    hold.add_argument("button")
    hold.add_argument("--ms", type=int, required=True, help="hold duration in milliseconds")
    hold.add_argument("--force", action="store_true", help="send even when console status is not ready")

    combo = subparsers.add_parser("combo", help="press BUTTON+BUTTON together")
    add_control_common(combo)
    combo.add_argument("buttons")
    combo.add_argument("--ms", type=int, default=120, help="combo duration in milliseconds, default: 120")
    combo.add_argument("--force", action="store_true", help="send even when console status is not ready")

    sequence = subparsers.add_parser("sequence", help="run steps like: A wait:500 B wait:250 START")
    add_control_common(sequence)
    sequence.add_argument("steps", nargs=argparse.REMAINDER)
    sequence.add_argument("--ms", type=int, default=120, help="duration for each button step, default: 120")
    sequence.add_argument("--force", action="store_true", help="send even when console status is not ready")

    return parser.parse_args(argv)


def parse_args() -> argparse.Namespace:
    argv = sys.argv[1:]
    if argv and argv[0].lower() in CONTROL_COMMANDS:
        return parse_control_args(argv)

    parser = argparse.ArgumentParser(description="Keyboard/XInput server for WirelessInput360.")
    parser.add_argument("--host", default="0.0.0.0", help="bind address, default: 0.0.0.0")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="listen port, default: 3000")
    parser.add_argument("--slot", type=int, default=0, choices=range(4), help="Xbox controller slot, default: 0")
    parser.add_argument("--rate", type=float, default=60.0, help="packet rate in Hz, default: 60")
    parser.add_argument("--log-file", default=DEFAULT_LOG_FILE, help="write timestamped PC-side events to this file, default: controlleremu_pc.log")
    parser.add_argument("--settings", default=SETTINGS_FILE_NAME, help="hotkey settings file, default: controlleremu_settings.json")
    parser.add_argument("--no-keyboard", action="store_true", help="disable PC keyboard polling")
    parser.add_argument("--no-xinput", action="store_true", help="disable PC Xbox controller polling")
    parser.add_argument("--show-keys", action="store_true", help="print effective keyboard bindings and controller chords")
    parser.add_argument("--demo-guide-a", action="store_true", help="press Guide then A once after console connects")
    parser.add_argument("--once-packet", action="store_true", help="print one neutral packet and exit")
    parser.add_argument("--run-seconds", type=float, default=0.0, help="stop automatically after N seconds")
    parser.add_argument("--management-port", type=int, default=0, help="local management API port, default: random free port")
    return parser.parse_args()


def status_summary(status: dict, *, api_url: str) -> str:
    console_peer = status.get("console_peer")
    active = status.get("actions") or []
    manual = status.get("manual_active") or []
    rol = status.get("rol") or {}
    rol_text = f"slot {rol.get('selected_number', int(status.get('slot', 0)) + 1)}"
    rol_text += " active" if rol.get("active") else " inactive"
    lines = [
        f"API: {api_url}",
        f"Server: {'running' if status.get('running') else 'stopped'} {status.get('host')}:{status.get('port')} slot={status.get('slot')}",
        f"ROL: {rol_text}",
        f"Console: {status.get('console_clients', 0)} connected" + (f" peer={console_peer[0]}:{console_peer[1]}" if console_peer else ""),
        f"Clients: total={status.get('clients', 0)} android={status.get('android_clients', 0)}",
        f"Updates: {status.get('updates', 0)} packet={status.get('packet')}",
    ]
    if status.get("error"):
        lines.append(f"Error: {status.get('error')}")
    if active:
        lines.append("Active: " + "+".join(active))
    if manual:
        lines.append("Manual: " + "+".join(manual))
    return "\n".join(lines)


def control_error(message: str, *, json_output: bool = False) -> int:
    if json_output:
        print(json.dumps({"ok": False, "error": message}, ensure_ascii=True))
    else:
        print(f"[control] {message}", file=sys.stderr)
    return 1


def fetch_status_for_control(args: argparse.Namespace) -> tuple[str, dict] | tuple[None, None]:
    try:
        return discover_api(getattr(args, "management_url", None))
    except Exception as exc:
        if getattr(args, "json", False):
            print(json.dumps({"ok": False, "running": False, "error": str(exc)}, ensure_ascii=True))
        else:
            print(f"[control] {exc}", file=sys.stderr)
        return None, None


def ensure_control_ready(api_url: str, status: dict, args: argparse.Namespace) -> tuple[bool, dict]:
    force = bool(getattr(args, "force", False))
    if not status.get("running"):
        if not force:
            print("[control] controller server is stopped; start GUI/backend or use --force", file=sys.stderr)
            return False, status
        try:
            status = request_json(api_url, "/api/start", method="POST", payload={})
            time.sleep(0.1)
            status = request_json(api_url, "/api/status")
        except Exception as exc:
            print(f"[control] could not start controller server: {exc}", file=sys.stderr)
            return False, status
    if status.get("error") and not force:
        print(f"[control] backend error: {status.get('error')}; use --force to send anyway", file=sys.stderr)
        return False, status
    if int(status.get("console_clients", 0) or 0) <= 0 and not force:
        print("[control] no Xbox console client connected; use --force to send anyway", file=sys.stderr)
        return False, status
    return True, status


def post_manual_input(api_url: str, actions: list[str], ms: int, *, force: bool) -> dict:
    return request_json(
        api_url,
        "/api/input",
        method="POST",
        payload={"actions": actions, "ms": max(1, min(60000, int(ms))), "force": force},
    )


def print_control_result(args: argparse.Namespace, payload: dict, message: str) -> None:
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=True))
    else:
        print(message)


def run_control_command(args: argparse.Namespace) -> int:
    found = fetch_status_for_control(args)
    api_url, status = found
    if api_url is None or status is None:
        return 1

    command = args.control_command
    if command == "status":
        if args.json:
            payload = {"ok": True, "api_url": api_url, **status}
            print(json.dumps(payload, ensure_ascii=True))
        else:
            print(status_summary(status, api_url=api_url))
        return 0

    ready, status = ensure_control_ready(api_url, status, args)
    if not ready:
        return 1

    try:
        if command == "tap":
            actions = parse_button_combo(args.button)
            payload = post_manual_input(api_url, actions, args.ms, force=args.force)
            time.sleep(max(0.0, int(args.ms)) / 1000.0 + 0.05)
            print_control_result(args, payload, f"[control] tapped {'+'.join(actions)} for {int(args.ms)} ms")
            return 0
        if command == "hold":
            actions = parse_button_combo(args.button)
            payload = post_manual_input(api_url, actions, args.ms, force=args.force)
            time.sleep(max(0.0, int(args.ms)) / 1000.0 + 0.05)
            print_control_result(args, payload, f"[control] held {'+'.join(actions)} for {int(args.ms)} ms")
            return 0
        if command == "combo":
            actions = parse_button_combo(args.buttons)
            payload = post_manual_input(api_url, actions, args.ms, force=args.force)
            time.sleep(max(0.0, int(args.ms)) / 1000.0 + 0.05)
            print_control_result(args, payload, f"[control] combo {'+'.join(actions)} for {int(args.ms)} ms")
            return 0
        if command == "sequence":
            if not args.steps:
                return control_error("sequence requires at least one step", json_output=args.json)
            events: list[dict[str, object]] = []
            for token in args.steps:
                wait_ms = parse_wait_ms(token)
                if wait_ms is not None:
                    time.sleep(wait_ms / 1000.0)
                    events.append({"wait_ms": wait_ms})
                    continue
                actions = parse_button_combo(token)
                post_manual_input(api_url, actions, args.ms, force=args.force)
                time.sleep(max(0.0, int(args.ms)) / 1000.0 + 0.03)
                events.append({"actions": actions, "ms": int(args.ms)})
            payload = {"ok": True, "events": events, "status": request_json(api_url, "/api/state")}
            print_control_result(args, payload, f"[control] sequence ran {len(events)} steps")
            return 0
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return control_error(f"API error HTTP {exc.code}: {body}", json_output=args.json)
    except Exception as exc:
        return control_error(str(exc), json_output=args.json)

    return control_error(f"unknown command {command}", json_output=args.json)


def main() -> int:
    args = parse_args()
    if hasattr(args, "control_command"):
        return run_control_command(args)

    if args.once_packet:
        print(ControllerState().to_wireless_packet(args.slot))
        return 0

    from controller_runtime import ControllerRuntime, config_from_args
    from gui_api import GuiApiServer

    runtime = ControllerRuntime(config_from_args(args))
    api = GuiApiServer(runtime, Path(__file__).resolve().parent / "gui", port=args.management_port)
    api_url = api.start().rstrip("/")
    status = runtime.start()
    if status.get("error"):
        print(f"[ws] failed to listen on {args.host}:{args.port}: {status.get('error')}", file=sys.stderr)
        api.stop()
        runtime.close()
        return 1

    interval = 1.0 / max(1.0, args.rate)
    print(f"[ws] listening on {args.host}:{args.port}")
    print(f"[api] local management API {api_url}")
    print("[ini] controlleremu.ini should use this PC IPv4 and same port")
    if args.show_keys:
        print_settings(runtime.settings_obj)
    if runtime.xinput is not None and runtime.xinput.dll is None:
        print("[xinput] no XInput DLL found; keyboard still works")

    demo_thread = None
    if args.demo_guide_a and runtime.server is not None:
        demo_thread = threading.Thread(target=run_demo_sequence, args=(runtime.server, args.slot, interval), daemon=True)
        demo_thread.start()

    stop_at = time.monotonic() + args.run_seconds if args.run_seconds > 0 else None
    try:
        while True:
            if stop_at is not None and time.monotonic() >= stop_at:
                break
            if runtime.keyboard is not None and runtime.keyboard.should_quit():
                break
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        if demo_thread and demo_thread.is_alive():
            demo_thread.join(timeout=0.2)
        runtime.close()
        api.stop()
    print("[exit] disconnected virtual controller")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
