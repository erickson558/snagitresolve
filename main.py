# -*- coding: utf-8 -*-
"""
SnagIt Resolver — Entry point
Resuelve el problema de Snagit que deja de responder tras hibernacion en Windows.

Uso:
    python main.py           (pide elevacion automaticamente si es necesario)
    SnagitResolver.exe       (ejecutable compilado con PyInstaller)
"""
from app.backend.system_utils import is_admin, relaunch_as_admin
from app.frontend.ui import SnagitRepairApp


def main() -> None:
    if not is_admin():
        print("Se necesitan privilegios de administrador. Relanzando...")
        relaunch_as_admin()
        return

    app = SnagitRepairApp()
    app.mainloop()


if __name__ == "__main__":
    main()
