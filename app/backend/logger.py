# -*- coding: utf-8 -*-
"""
logger.py
Sistema de logging centralizado con soporte para callbacks en tiempo real
(permite que la UI reciba líneas de log sin acoplarse al backend).
"""
import os
import threading
from datetime import datetime

from .app_paths import get_log_path

# El log se crea junto al .py/.exe en un archivo fijo log.txt.
LOG_FILE = get_log_path()

# Lista de callbacks registrados para notificación en tiempo real
_callbacks: list = []
_lock = threading.Lock()


def register_callback(cb) -> None:
    """Registra una función que recibirá cada línea de log emitida."""
    if cb not in _callbacks:
        _callbacks.append(cb)


def init_log() -> None:
    """Limpia el archivo de log al inicio de una nueva ejecución."""
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with _lock:
        _callbacks.clear()
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            f.write("")


def log(msg: str) -> None:
    """Escribe una línea con timestamp en archivo y callbacks."""
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    with _lock:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    for cb in list(_callbacks):
        try:
            cb(line)
        except Exception:
            pass


def section(title: str) -> None:
    """Escribe un separador de sección visual en el log."""
    sep = "=" * 70
    block = f"\n{sep}\n{title}\n{sep}"
    with _lock:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(block + "\n")
    for cb in list(_callbacks):
        try:
            cb(f"\n{'=' * 50}\n{title}")
        except Exception:
            pass
