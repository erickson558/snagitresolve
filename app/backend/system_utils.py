# -*- coding: utf-8 -*-
"""
system_utils.py
Utilidades de sistema: verificación de privilegios de administrador,
re-ejecución elevada y ejecución de comandos externos.
"""
import ctypes
import os
import subprocess
import sys


_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)


def is_admin() -> bool:
    """Retorna True si el proceso actual tiene privilegios de Administrador."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def relaunch_as_admin() -> None:
    """
    Relanza el proceso actual con privilegios de Administrador mediante
    ShellExecuteW(runas). Compatible tanto con el script .py como con
    el ejecutable compilado por PyInstaller.
    """
    if getattr(sys, "frozen", False):
        # Ejecutable compilado: el propio exe es el proceso a elevar
        executable = sys.executable
        params = ""
    else:
        # Script Python: relanzar con el intérprete + ruta del script
        executable = sys.executable
        params = f'"{os.path.abspath(sys.argv[0])}"'

    try:
        ctypes.windll.shell32.ShellExecuteW(None, "runas", executable, params, None, 0)
        sys.exit(0)
    except Exception as e:
        _ = e
        sys.exit(1)


def run_cmd(cmd, shell: bool = False) -> tuple[int, str]:
    """
    Ejecuta un comando y retorna (returncode, output_combinado).
    Nunca lanza excepciones; los errores se devuelven como string.
    """
    try:
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 0
        result = subprocess.run(
            cmd,
            shell=shell,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            startupinfo=startupinfo,
            creationflags=_CREATE_NO_WINDOW,
        )
        output = (result.stdout or "") + (result.stderr or "")
        return result.returncode, output.strip()
    except Exception as e:
        return 1, str(e)
