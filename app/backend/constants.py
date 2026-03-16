# -*- coding: utf-8 -*-
"""
constants.py
Rutas y constantes globales de Snagit / TechSmith.
"""
import os

# Rutas conocidas de ejecutables de Snagit (2023 y 2024)
SNAGIT_PATHS = [
    r"C:\Program Files\TechSmith\Snagit 2024\SnagitCapture.exe",
    r"C:\Program Files\TechSmith\Snagit 2024\SnagitEditor.exe",
    r"C:\Program Files\TechSmith\Snagit 2023\SnagitCapture.exe",
    r"C:\Program Files\TechSmith\Snagit 2023\SnagitEditor.exe",
]

# Carpetas de configuración y caché de Snagit
LOCAL_SNAGIT = os.path.join(os.environ.get("LOCALAPPDATA", ""), r"TechSmith\Snagit")
ROAMING_SNAGIT = os.path.join(os.environ.get("APPDATA", ""), r"TechSmith\Snagit")
LOCAL_LOGS = os.path.join(os.environ.get("LOCALAPPDATA", ""), r"TechSmith\Logs")

# Procesos a detener forzosamente
PROCESS_NAMES_TO_KILL = [
    "SnagitCapture.exe",
    "SnagitEditor.exe",
    "SnagPriv.exe",
    "Snagit32.exe",
    "TechSmithUpdater.exe",
    "TechSmith.Helper.exe",
]

# Directorios base donde buscar Snagit si las rutas conocidas fallan
TECHSMITH_SEARCH_BASES = [
    r"C:\Program Files\TechSmith",
    r"C:\Program Files (x86)\TechSmith",
]
