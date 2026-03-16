# SnagIt Resolver

<div align="center">

![Version](https://img.shields.io/badge/version-1.0.1-blue)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey)
![Python](https://img.shields.io/badge/python-3.10%2B-brightgreen)
![License](https://img.shields.io/badge/license-Apache%202.0-orange)

</div>

Herramienta de diagnóstico y reparación automática para **Snagit de TechSmith** cuando deja de responder o no abre tras salir del modo de **hibernación** en Windows.

Ahora incluye modo silencioso (sin ventanas CMD), configuración persistente y controles avanzados en la GUI.

---

## El problema que resuelve

Después de que Windows entra en hibernación o suspensión profunda, Snagit puede:

- No abrir al hacer doble clic en el icono
- Quedar como proceso "zombie" en memoria sin responder
- Bloquear la captura (`SnagitCapture.exe` marcado como ocupado)
- Mostrar errores COM/OLE o simplemente no hacer nada

**SnagIt Resolver** automatiza la reparación completa en ~30 segundos **sin necesidad de reiniciar Windows**.

---

## ¿Qué hace el programa?

| Paso | Acción |
|------|--------|
| 1 | Verifica que se ejecute con privilegios de Administrador |
| 2 | Recopila información del sistema y del último evento de energía/hibernación |
| 3 | Lista todos los procesos activos de Snagit / TechSmith / Explorer |
| 4 | Consulta el log de eventos de Windows (errores de Snagit, COM u OLE) |
| 5 | Mata forzosamente todos los procesos de Snagit y TechSmith |
| 6 | Reinicia `explorer.exe` (limpia el shell de Windows) |
| 7 | Renombra/respalda las carpetas de configuración y caché de Snagit |
| 8 | Detecta automáticamente la ruta del ejecutable de Snagit (2023 y 2024) |
| 9 | Lanza `SnagitCapture.exe` y `SnagitEditor.exe` |
| 10 | Genera un log detallado en el Escritorio |

Nota: desde la versión `1.0.1`, el log principal se guarda como `log.txt` junto al `.py` o `.exe`, con timestamp en cada línea.

---

## Requisitos

- Windows 10 / 11 (64-bit)
- Snagit 2023 o Snagit 2024 instalado
- Ejecutar como **Administrador** *(el programa lo solicita automáticamente)*
- Python 3.10+ *(solo si ejecutas desde el código fuente)*

---

## Instalación y uso

### Opción A — Ejecutable portátil (recomendado)

1. Descarga `SnagitResolver.exe` desde la sección [**Releases**](../../releases/latest)
2. Haz clic derecho → **Ejecutar como administrador**
3. Presiona **▶ Iniciar reparación**
4. Espera ~30 segundos hasta ver el mensaje de resultado
5. El log detallado queda guardado en tu **Escritorio**

### Opción B — Desde el código fuente

```bash
# 1. Clonar el repositorio
git clone https://github.com/TU_USUARIO/snagitresolve.git
cd snagitresolve

# 2. (Opcional) Crear entorno virtual
python -m venv .venv
.venv\Scripts\activate

# 3. Instalar dependencias de desarrollo
pip install -r requirements.txt

# 4. Ejecutar directamente (pide elevación automáticamente)
python main.py
```

---

## Compilar el ejecutable

```bash
pip install pyinstaller

pyinstaller --onefile --windowed ^
    --icon=Snagit_23539.ico ^
    --name=SnagitResolver ^
    --add-data "Snagit_23539.ico;." ^
    --distpath "." ^
    main.py
```

El ejecutable queda en `SnagitResolver.exe` en la misma carpeta del proyecto. Es completamente portátil y no requiere instalación de Python.

---

## Configuración (`config.json`)

Al iniciar, la app lee o crea `config.json` en el mismo directorio del `.py` o `.exe`.

Parámetros soportados:

- `ui.auto_start`: inicia reparación automáticamente al abrir.
- `ui.auto_close_enabled`: habilita autocierre.
- `ui.auto_close_seconds`: segundos del autocierre (10-3600).
- `ui.width`, `ui.height`, `ui.pos_x`, `ui.pos_y`: tamaño y posición de ventana.

Todos los cambios de GUI se autoguardan en tiempo real.

---

## Estructura del proyecto

```
snagitresolve/
├── main.py                      # Entry point
├── version.py                   # Versión única de la app (fuente de verdad)
├── app/
│   ├── backend/
│   │   ├── constants.py         # Rutas y constantes de Snagit
│   │   ├── logger.py            # Logging centralizado con callbacks en tiempo real
│   │   ├── system_utils.py      # Admin check, run_cmd, relaunch_as_admin
│   │   └── snagit_repair.py     # Lógica principal de diagnóstico y reparación
│   └── frontend/
│       └── ui.py                # Interfaz gráfica Tkinter
├── .github/
│   └── workflows/
│       └── release.yml          # CI/CD: build + release automático en cada push a main
├── requirements.txt             # Dependencias (solo PyInstaller para build)
├── LICENSE                      # Apache License 2.0
└── README.md
```

---

## Versionamiento

Este proyecto sigue [**Semantic Versioning**](https://semver.org/) (`MAJOR.MINOR.PATCH`):

| Tipo | Cuándo usarlo | Ejemplo |
|------|---------------|---------|
| `PATCH` | Corrección de bugs, ajustes menores | `1.0.0` → `1.0.1` |
| `MINOR` | Nueva funcionalidad compatible | `1.0.0` → `1.1.0` |
| `MAJOR` | Cambios incompatibles o rediseño | `1.0.0` → `2.0.0` |

La versión se define **en un único lugar**: [`version.py`](version.py).  
La UI, el ejecutable compilado y el release de GitHub todos la leen de ahí.

**Para crear una nueva versión:**
1. Edita `version.py` → cambia `__version__`
2. `git commit -am "chore: bump version to vX.X.X"`
3. `git push origin main`
4. El workflow de GitHub Actions crea el tag y el release automáticamente

---

## CI/CD (GitHub Actions)

Cada push a `main` dispara automáticamente:

1. Setup de Python 3.12 en Windows
2. Compilación del ejecutable con PyInstaller
3. Creación del tag `vX.X.X` (si no existe)
4. Publicación del release en GitHub con `SnagitResolver.exe` adjunto

Ver [`.github/workflows/release.yml`](.github/workflows/release.yml).

---

## Dependencias

| Herramienta | Versión mínima | Propósito |
|-------------|---------------|-----------|
| Python | 3.10+ | Runtime |
| PyInstaller | 6.0+ | Compilar ejecutable |

El programa **no tiene dependencias de terceros en runtime** — usa solo la librería estándar de Python (`tkinter`, `subprocess`, `ctypes`, `threading`, etc.).

---

## Contribuciones

Las contribuciones son bienvenidas:

1. Haz un fork del repositorio
2. Crea una rama descriptiva: `git checkout -b feature/soporte-snagit-2025`
3. Haz commit con mensajes claros: `git commit -m "feat: soporte para Snagit 2025"`
4. Abre un Pull Request describiendo el cambio

---

## Changelog

### v1.0.0 — 2026-03-16
- Versión inicial funcional
- Separación de backend y frontend (arquitectura en capas)
- Interfaz gráfica con Tkinter (log en tiempo real, barra de progreso)
- Sistema de logging centralizado con callbacks
- CI/CD con GitHub Actions para build y release automático
- Licencia Apache 2.0

### v1.0.1 — 2026-03-16
- Modo silencioso completo: sin ventanas CMD externas
- `log.txt` en carpeta de ejecución con timestamp por línea
- `config.json` persistente y autoguardado en cambios de GUI
- Botón `Salir`
- Auto inicio opcional con checkbox
- Auto cierre configurable con checkbox y countdown en barra de estado
- Menú superior con `About`
- Atajos de teclado (`Ctrl+R`, `Ctrl+L`, `Esc`, `F1`)
- La app recuerda tamaño y ubicación de la ventana

---

## Licencia

```
Copyright 2026 SnagIt Resolver Contributors

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0
```

Ver el archivo [LICENSE](LICENSE) para el texto completo.
