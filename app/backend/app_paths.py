# -*- coding: utf-8 -*-
"""
app_paths.py
Resuelve rutas base de ejecucion para script (.py) y ejecutable (.exe).
"""
from __future__ import annotations

import os
import sys


def get_app_base_dir() -> str:
    """Directorio donde esta el .py o el .exe en ejecucion."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(sys.argv[0]))


def get_config_path() -> str:
    return os.path.join(get_app_base_dir(), "config.json")


def get_log_path() -> str:
    return os.path.join(get_app_base_dir(), "log.txt")
