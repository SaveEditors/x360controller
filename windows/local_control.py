#!/usr/bin/env python3
"""Local-only management API discovery and HTTP helpers."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import time
from typing import Any
import urllib.error
import urllib.request


CONTROL_FILE_NAME = "x360-controller-local-api.json"
ENV_CONTROL_URL = "X360_CONTROL_URL"


def registry_path() -> Path:
    return Path(tempfile.gettempdir()) / CONTROL_FILE_NAME


def write_registry(url: str) -> Path:
    payload = {
        "url": url.rstrip("/"),
        "pid": os.getpid(),
        "updated_at": time.time(),
    }
    path = registry_path()
    tmp_path = path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(payload, ensure_ascii=True) + "\n", encoding="utf-8")
    tmp_path.replace(path)
    return path


def clear_registry(url: str | None = None) -> None:
    path = registry_path()
    if not path.exists():
        return
    if url is not None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            data = {}
        if str(data.get("url", "")).rstrip("/") != url.rstrip("/"):
            return
    try:
        path.unlink()
    except OSError:
        pass


def candidate_urls(explicit_url: str | None = None) -> list[str]:
    urls: list[str] = []
    for raw in (explicit_url, os.environ.get(ENV_CONTROL_URL)):
        if raw:
            urls.append(raw.rstrip("/"))

    path = registry_path()
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            url = str(data.get("url", "")).strip()
            if url:
                urls.append(url.rstrip("/"))
        except Exception:
            pass

    seen: set[str] = set()
    unique: list[str] = []
    for url in urls:
        if url and url not in seen:
            unique.append(url)
            seen.add(url)
    return unique


def request_json(url: str, path: str, *, method: str = "GET", payload: Any | None = None, timeout: float = 2.0) -> dict[str, Any]:
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=True).encode("utf-8")
    request = urllib.request.Request(url.rstrip("/") + path, data=data, method=method)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def discover_api(explicit_url: str | None = None, *, timeout: float = 1.0) -> tuple[str, dict[str, Any]]:
    errors: list[str] = []
    for url in candidate_urls(explicit_url):
        try:
            return url, request_json(url, "/api/status", timeout=timeout)
        except urllib.error.HTTPError as exc:
            errors.append(f"{url}: HTTP {exc.code}")
        except Exception as exc:
            errors.append(f"{url}: {exc}")
    detail = "; ".join(errors) if errors else f"no registry at {registry_path()}"
    raise RuntimeError(f"local x360 GUI/backend API not found ({detail})")
