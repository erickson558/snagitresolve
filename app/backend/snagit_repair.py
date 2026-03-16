# -*- coding: utf-8 -*-
"""
snagit_repair.py
Lógica principal de diagnóstico y reparación de Snagit.
Resuelve el problema de Snagit que deja de responder tras hibernación en Windows.

Todas las funciones usan el logger centralizado y aceptan un callback de
progreso opcional para mantener la UI actualizada sin acoplamiento directo.
"""
import os
import subprocess
import time
from datetime import datetime
from typing import Callable, Optional

from .constants import (
    LOCAL_LOGS,
    LOCAL_SNAGIT,
    PROCESS_NAMES_TO_KILL,
    ROAMING_SNAGIT,
    SNAGIT_PATHS,
    TECHSMITH_SEARCH_BASES,
)
from .logger import log, section
from .system_utils import run_cmd

# Tipo para el callback de progreso: fn(paso_actual, total_pasos, descripcion)
ProgressCallback = Optional[Callable[[int, int, str], None]]


# ---------------------------------------------------------------------------
# Helpers privados
# ---------------------------------------------------------------------------

def _file_exists(path: str) -> bool:
    return os.path.isfile(path)


def _dir_exists(path: str) -> bool:
    return os.path.isdir(path)


def _safe_rename_folder(path: str) -> Optional[str]:
    """Renombra una carpeta agregando sufijo .bak_TIMESTAMP para respaldarla."""
    if not _dir_exists(path):
        log(f"No existe: {path}")
        return None
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{path}.bak_{timestamp}"
    try:
        os.rename(path, backup_path)
        log(f"Respaldado: {path}  →  {backup_path}")
        return backup_path
    except Exception as e:
        log(f"No se pudo renombrar {path}: {e}")
        return None


# ---------------------------------------------------------------------------
# Funciones de diagnóstico y reparación
# ---------------------------------------------------------------------------

def show_related_processes() -> None:
    section("Procesos relacionados con Snagit / Explorer")
    ps_cmd = r"""
Get-Process | Where-Object {
    $_.ProcessName -match "snagit|techsmith|explorer"
} | Select-Object Name, Id, Responding, MainWindowTitle, StartTime |
Format-Table -AutoSize
"""
    _, output = run_cmd(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd])
    log(output if output else "(sin salida)")


def query_recent_events() -> None:
    section("Eventos recientes de Snagit / COM / OLE en el log de Windows")
    ps_cmd = r"""
Get-WinEvent -LogName Application -MaxEvents 200 |
Where-Object {
    $_.Message -match "Snagit|TechSmith|OLE|COM|busy|ocupado"
} |
Select-Object TimeCreated, ProviderName, Id, LevelDisplayName, Message |
Format-List
"""
    _, output = run_cmd(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd])
    log(output if output else "(sin salida)")


def kill_processes() -> None:
    section("Cerrando procesos de Snagit / TechSmith")
    for proc in PROCESS_NAMES_TO_KILL:
        _, output = run_cmd(["taskkill", "/f", "/im", proc])
        log(f"{proc}: {output}" if output else f"{proc}: sin salida")

    # Barrido adicional con PowerShell por si cambia el nombre del proceso
    ps_cmd = r"""
Get-Process | Where-Object {
    $_.ProcessName -match "snagit|techsmith"
} | ForEach-Object {
    try {
        Stop-Process -Id $_.Id -Force -ErrorAction Stop
        Write-Output ("Detenido: " + $_.ProcessName + " PID=" + $_.Id)
    } catch {
        Write-Output ("No se pudo detener: " + $_.ProcessName + " PID=" + $_.Id + " -> " + $_.Exception.Message)
    }
}
"""
    _, output = run_cmd(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd])
    log(output if output else "No se encontraron procesos adicionales.")


def restart_explorer() -> None:
    section("Reiniciando explorer.exe")
    _, output = run_cmd(["taskkill", "/f", "/im", "explorer.exe"])
    log(output if output else "explorer.exe finalizado o no estaba activo.")
    time.sleep(2)
    try:
        subprocess.Popen("explorer.exe")
        log("explorer.exe iniciado correctamente.")
    except Exception as e:
        log(f"No se pudo iniciar explorer.exe: {e}")
    time.sleep(3)


def backup_snagit_config() -> None:
    section("Respaldando configuración / caché de Snagit")
    _safe_rename_folder(LOCAL_SNAGIT)
    _safe_rename_folder(ROAMING_SNAGIT)
    _safe_rename_folder(LOCAL_LOGS)


def system_info() -> None:
    section("Información del sistema")
    _, output = run_cmd(["cmd", "/c", "ver"])
    log(output if output else "(sin salida)")
    _, output = run_cmd([
        "powershell", "-NoProfile", "-Command",
        "Get-ComputerInfo | Select-Object WindowsProductName, WindowsVersion, OsBuildNumber, OsArchitecture | Format-List"
    ])
    log(output if output else "(sin salida)")


def power_info() -> None:
    section("Último evento de energía / hibernación")
    _, output = run_cmd(["powercfg", "/lastwake"])
    log(output if output else "(sin salida)")
    _, output = run_cmd(["powercfg", "/a"])
    log(output if output else "(sin salida)")


def get_snagit_paths() -> tuple[Optional[str], Optional[str]]:
    """Detecta las rutas de SnagitCapture.exe y SnagitEditor.exe en el sistema."""
    capture: Optional[str] = None
    editor: Optional[str] = None

    # Primero revisa las rutas conocidas
    for p in SNAGIT_PATHS:
        if _file_exists(p):
            if p.lower().endswith("snagitcapture.exe"):
                capture = p
            elif p.lower().endswith("snagiteditor.exe"):
                editor = p

    # Si alguno no se encontró, busca dinámicamente en Program Files
    if not capture or not editor:
        for base in TECHSMITH_SEARCH_BASES:
            if os.path.isdir(base):
                for root, _, files in os.walk(base):
                    for name in files:
                        low = name.lower()
                        full = os.path.join(root, name)
                        if low == "snagitcapture.exe" and not capture:
                            capture = full
                        elif low == "snagiteditor.exe" and not editor:
                            editor = full

    return capture, editor


def launch_program(path: Optional[str]) -> bool:
    """Lanza un ejecutable. Retorna True si el lanzamiento fue exitoso."""
    if not path or not _file_exists(path):
        log(f"No encontrado: {path}")
        return False
    try:
        subprocess.Popen(path)
        log(f"Lanzado correctamente: {path}")
        return True
    except Exception as e:
        log(f"Error al lanzar {path}: {e}")
        return False


def final_status() -> None:
    section("Estado final de procesos de Snagit")
    ps_cmd = r"""
Get-Process | Where-Object {
    $_.ProcessName -match "snagit|techsmith"
} | Select-Object Name, Id, Responding, MainWindowTitle, StartTime |
Format-Table -AutoSize
"""
    _, output = run_cmd(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd])
    log(output if output else "(sin salida)")


# ---------------------------------------------------------------------------
# Función principal de orquestación
# ---------------------------------------------------------------------------

def run_full_repair(progress_callback: ProgressCallback = None) -> tuple[bool, bool]:
    """
    Ejecuta el proceso completo de diagnóstico y reparación de Snagit.

    Parámetros:
        progress_callback: fn(paso_actual, total_pasos, descripcion) — opcional.

    Retorna:
        (capture_ok, editor_ok) — True si el ejecutable correspondiente se lanzó.
    """
    steps = [
        ("Información del sistema",          system_info),
        ("Información de energía",           power_info),
        ("Mostrando procesos activos",       show_related_processes),
        ("Consultando eventos de Windows",   query_recent_events),
        ("Cerrando procesos de Snagit",      kill_processes),
        ("Reiniciando explorer.exe",         restart_explorer),
        ("Respaldando configuración",        backup_snagit_config),
    ]
    total = len(steps) + 3  # +detect +launch_capture +launch_editor

    for i, (desc, fn) in enumerate(steps, 1):
        if progress_callback:
            progress_callback(i, total, desc)
        fn()

    # Detectar rutas
    if progress_callback:
        progress_callback(len(steps) + 1, total, "Detectando rutas de Snagit")
    section("Detectando rutas de Snagit")
    capture_path, editor_path = get_snagit_paths()
    log(f"SnagitCapture.exe : {capture_path}")
    log(f"SnagitEditor.exe  : {editor_path}")

    # Lanzar SnagitCapture
    if progress_callback:
        progress_callback(len(steps) + 2, total, "Iniciando SnagitCapture")
    section("Abriendo SnagitCapture")
    capture_ok = launch_program(capture_path)
    time.sleep(5)

    # Lanzar SnagitEditor
    if progress_callback:
        progress_callback(len(steps) + 3, total, "Iniciando SnagitEditor")
    section("Abriendo SnagitEditor")
    editor_ok = launch_program(editor_path)
    time.sleep(5)

    final_status()

    section("Resultado")
    if capture_ok or editor_ok:
        log("Snagit lanzado correctamente.")
    else:
        log("No se logró lanzar Snagit. Revisa el log en el Escritorio.")
    log("Proceso finalizado.")

    return capture_ok, editor_ok
