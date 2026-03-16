# -*- coding: utf-8 -*-
"""
logger.py
Sistema de logging centralizado con soporte para callbacks en tiempo real
(permite que la UI reciba líneas de log sin acoplarse al backend).
"""
import os
from datetime import datetime

# El log se crea en el Escritorio del usuario con timestamp de sesión
DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop")
_SESSION_TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG_FILE = os.path.join(DESKTOP, f"Snagit_Diagnostico_{_SESSION_TIMESTAMP}.log")

# Lista de callbacks registrados para notificación en tiempo real
_callbacks: list = []


def register_callback(cb) -> None:
    """Registra una función que recibirá cada línea de log emitida."""
    if cb not in _callbacks:
        _callbacks.append(cb)


def init_log() -> None:
    """Limpia el archivo de log al inicio de una nueva ejecución."""
    _callbacks.clear()
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("")


def log(msg: str) -> None:
    """Escribe una línea con timestamp en consola, archivo y callbacks."""
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line)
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
    print(block)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(block + "\n")
    for cb in list(_callbacks):
        try:
            cb(f"\n{'=' * 50}\n{title}")
        except Exception:
            pass
