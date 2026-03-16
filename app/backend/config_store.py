# -*- coding: utf-8 -*-
"""
config_store.py
Carga/guarda config.json con escritura atomica y validacion basica.
"""
from __future__ import annotations

import json
import os
import tempfile
from copy import deepcopy
from datetime import datetime
from typing import Any

from version import __version__

from .app_paths import get_config_path


DEFAULT_CONFIG: dict[str, Any] = {
    "app": {
        "version": __version__,
        "updated_at": "",
    },
    "ui": {
        "width": 760,
        "height": 620,
        "pos_x": 120,
        "pos_y": 80,
        "auto_start": False,
        "auto_close_enabled": False,
        "auto_close_seconds": 60,
    },
}


def _deep_merge(base: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(base)
    for key, value in extra.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _sanitize(cfg: dict[str, Any]) -> dict[str, Any]:
    out = _deep_merge(DEFAULT_CONFIG, cfg)
    ui = out["ui"]

    def _as_int(v: Any, fallback: int) -> int:
        try:
            return int(v)
        except (TypeError, ValueError):
            return fallback

    ui["width"] = max(640, min(1800, _as_int(ui.get("width"), 760)))
    ui["height"] = max(460, min(1200, _as_int(ui.get("height"), 620)))
    ui["pos_x"] = _as_int(ui.get("pos_x"), 120)
    ui["pos_y"] = _as_int(ui.get("pos_y"), 80)
    ui["auto_close_seconds"] = max(10, min(3600, _as_int(ui.get("auto_close_seconds"), 60)))
    ui["auto_start"] = bool(ui.get("auto_start", False))
    ui["auto_close_enabled"] = bool(ui.get("auto_close_enabled", False))

    out["app"]["version"] = __version__
    out["app"]["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return out


def load_config() -> dict[str, Any]:
    path = get_config_path()
    if not os.path.exists(path):
        cfg = _sanitize(DEFAULT_CONFIG)
        save_config(cfg)
        return cfg

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        cfg = _sanitize(data if isinstance(data, dict) else {})
    except (OSError, ValueError, json.JSONDecodeError):
        cfg = _sanitize(DEFAULT_CONFIG)

    save_config(cfg)
    return cfg


def save_config(config: dict[str, Any]) -> None:
    cfg = _sanitize(config)
    path = get_config_path()
    base_dir = os.path.dirname(path)
    os.makedirs(base_dir, exist_ok=True)

    fd, temp_path = tempfile.mkstemp(prefix="config_", suffix=".tmp", dir=base_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp:
            json.dump(cfg, tmp, indent=2, ensure_ascii=False)
            tmp.write("\n")
        os.replace(temp_path, path)
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
