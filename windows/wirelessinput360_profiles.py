from __future__ import annotations

import configparser
import shutil
from pathlib import Path


WINDOWS_DIR = Path(__file__).resolve().parent
REPO_ROOT = WINDOWS_DIR.parent
PROFILE_DIR = WINDOWS_DIR / "profiles"
DIST_DIR = REPO_ROOT / "dist"
DIST_INI = DIST_DIR / "controlleremu.ini"

PROFILE_FILES = {
    "android": PROFILE_DIR / "controlleremu.android.ini",
    "multi": PROFILE_DIR / "controlleremu.multi.ini",
    "windows": PROFILE_DIR / "controlleremu.windows.ini",
}

PROFILE_ENDPOINTS = {
    "android": ("192.0.2.2", 3000),
    "multi": ("192.0.2.2", 3000),
    "windows": ("192.0.2.1", 3000),
}

PROFILE_FALLBACKS = {
    "multi": ("192.0.2.1", 3000),
}


def _read_profile_network(name: str) -> dict[str, str]:
    path = profile_path(name)
    if not path.exists():
        return {}
    parser = configparser.ConfigParser()
    parser.read(path, encoding="utf-8")
    if not parser.has_section("Network"):
        return {}
    return {key: value for key, value in parser.items("Network")}


def normalize_profile_name(name: str) -> str:
    profile = name.strip().lower()
    if profile not in PROFILE_FILES:
        expected = ", ".join(sorted(PROFILE_FILES))
        raise ValueError(f"unknown profile {name!r}; expected one of: {expected}")
    return profile


def list_profiles() -> tuple[str, ...]:
    return tuple(sorted(PROFILE_FILES))


def profile_path(name: str) -> Path:
    return PROFILE_FILES[normalize_profile_name(name)]


def profile_endpoint(name: str) -> tuple[str, int]:
    profile = normalize_profile_name(name)
    network = _read_profile_network(profile)
    host = network.get("ip")
    port_text = network.get("port")
    if host and port_text:
        try:
            return host, int(port_text)
        except ValueError:
            pass
    return PROFILE_ENDPOINTS[profile]


def copy_profile(name: str, target: Path = DIST_INI) -> Path:
    source = profile_path(name)
    if not source.exists():
        raise FileNotFoundError(f"missing profile file: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    return target


def profile_summary(name: str) -> str:
    profile = normalize_profile_name(name)
    network = _read_profile_network(profile)
    hosts = []
    for key in ("host1", "host2", "host3", "host4"):
        value = network.get(key)
        if value:
            parts = value.split("|")
            if len(parts) >= 3:
                hosts.append(f"{parts[0]}={parts[1]}:{parts[2]}")
    if hosts:
        return f"{profile} ({', '.join(hosts)})"

    host, port = profile_endpoint(profile)
    if not network and profile in PROFILE_FALLBACKS:
        fallback_host, fallback_port = PROFILE_FALLBACKS[profile]
        return f"{profile} ({host}:{port} -> {fallback_host}:{fallback_port})"
    return f"{profile} ({host}:{port})"
