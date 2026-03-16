# -*- coding: utf-8 -*-
"""
ui.py
Interfaz gráfica de SnagIt Resolver usando Tkinter.
La reparación se ejecuta en un hilo secundario para mantener la UI responsiva.
"""
import os
import threading
import tkinter as tk
from datetime import datetime
from tkinter import scrolledtext, ttk

from version import __version__
from ..backend import snagit_repair
from ..backend.logger import LOG_FILE, init_log, register_callback
from ..backend.config_store import load_config, save_config

# Total de pasos que ejecuta run_full_repair (7 pasos + detect + 2 lanzamientos)
_TOTAL_STEPS = 10


class SnagitRepairApp(tk.Tk):
    """Ventana principal de la aplicación."""

    def __init__(self) -> None:
        super().__init__()
        self._config = load_config()
        self._is_running = False
        self._autoclose_job = None
        self._save_job = None
        self._autoclose_remaining = 0

        self.title(f"SnagIt Resolver  v{__version__}")
        self.resizable(True, True)
        self._build_ui()
        self._load_window_geometry()
        self._bind_shortcuts()
        self.protocol("WM_DELETE_WINDOW", self._on_exit)
        self.bind("<Configure>", self._on_window_configure)
        self.after(250, self._auto_start_if_enabled)

    # ------------------------------------------------------------------
    # Construcción de la UI
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self._build_menu()

        # ── Cabecera ──────────────────────────────────────────────────
        header = tk.Frame(self, bg="#1e73be", pady=12)
        header.pack(fill=tk.X)
        tk.Label(
            header,
            text=f"SnagIt Resolver  v{__version__}",
            font=("Segoe UI", 16, "bold"),
            fg="white",
            bg="#1e73be",
        ).pack()
        tk.Label(
            header,
            text="Diagnóstico y reparación de Snagit tras hibernación en Windows",
            font=("Segoe UI", 9),
            fg="#d6eaf8",
            bg="#1e73be",
        ).pack()

        # ── Estado actual ─────────────────────────────────────────────
        status_frame = tk.Frame(self, padx=16, pady=6)
        status_frame.pack(fill=tk.X)
        self._status_var = tk.StringVar(value=f"Listo. v{__version__}")
        tk.Label(
            status_frame,
            textvariable=self._status_var,
            font=("Segoe UI", 10),
            anchor="w",
        ).pack(fill=tk.X)

        # ── Parametros persistentes ───────────────────────────────────
        params = tk.LabelFrame(self, text="Parámetros", padx=12, pady=8)
        params.pack(fill=tk.X, padx=16, pady=(0, 8))

        self._auto_start_var = tk.BooleanVar(value=bool(self._config["ui"].get("auto_start", False)))
        self._auto_close_enabled_var = tk.BooleanVar(
            value=bool(self._config["ui"].get("auto_close_enabled", False))
        )
        self._auto_close_seconds_var = tk.IntVar(
            value=int(self._config["ui"].get("auto_close_seconds", 60))
        )

        tk.Checkbutton(
            params,
            text="Auto iniciar reparación al abrir",
            variable=self._auto_start_var,
            command=self._on_settings_changed,
            takefocus=True,
        ).grid(row=0, column=0, sticky="w", padx=(2, 16), pady=(0, 4))

        tk.Checkbutton(
            params,
            text="Auto cerrar",
            variable=self._auto_close_enabled_var,
            command=self._on_settings_changed,
            takefocus=True,
        ).grid(row=1, column=0, sticky="w", padx=(2, 8), pady=(0, 2))

        tk.Label(params, text="Segundos:").grid(row=1, column=1, sticky="e")
        self._seconds_spin = tk.Spinbox(
            params,
            from_=10,
            to=3600,
            width=6,
            textvariable=self._auto_close_seconds_var,
            command=self._on_settings_changed,
        )
        self._seconds_spin.grid(row=1, column=2, sticky="w", padx=(6, 0))
        self._seconds_spin.bind("<KeyRelease>", lambda _e: self._on_settings_changed())
        self._seconds_spin.bind("<FocusOut>", lambda _e: self._on_settings_changed())

        # ── Barra de progreso ─────────────────────────────────────────
        self._progress = ttk.Progressbar(
            self, length=580, maximum=_TOTAL_STEPS, mode="determinate"
        )
        self._progress.pack(padx=16, pady=(0, 8))

        # ── Área de log en tiempo real ────────────────────────────────
        log_frame = tk.Frame(self, padx=16)
        log_frame.pack(fill=tk.BOTH, expand=True)
        self._log_box = scrolledtext.ScrolledText(
            log_frame,
            width=76,
            height=18,
            state="disabled",
            font=("Consolas", 8),
            bg="#0d1117",
            fg="#c9d1d9",
            insertbackground="white",
        )
        self._log_box.pack(fill=tk.BOTH, expand=True)

        # ── Botones ───────────────────────────────────────────────────
        btn_frame = tk.Frame(self, padx=16, pady=10)
        btn_frame.pack(fill=tk.X)

        self._start_btn = tk.Button(
            btn_frame,
            text="Iniciar (Ctrl+R)",
            font=("Segoe UI", 10, "bold"),
            bg="#1e73be",
            fg="white",
            activebackground="#1558a0",
            activeforeground="white",
            relief=tk.FLAT,
            padx=14,
            pady=6,
            cursor="hand2",
            command=self._start_repair,
        )
        self._start_btn.pack(side=tk.LEFT, padx=(0, 8))

        self._log_btn = tk.Button(
            btn_frame,
            text="Abrir log (Ctrl+L)",
            font=("Segoe UI", 10),
            bg="#e8e8e8",
            activebackground="#d0d0d0",
            relief=tk.FLAT,
            padx=14,
            pady=6,
            cursor="hand2",
            command=self._open_log,
        )
        self._log_btn.pack(side=tk.LEFT)

        self._exit_btn = tk.Button(
            btn_frame,
            text="Salir (Esc)",
            font=("Segoe UI", 10),
            bg="#f1d1d1",
            activebackground="#e7b8b8",
            relief=tk.FLAT,
            padx=14,
            pady=6,
            cursor="hand2",
            command=self._on_exit,
        )
        self._exit_btn.pack(side=tk.LEFT, padx=(8, 0))

        tk.Label(
            btn_frame,
            text=f"v{__version__}",
            font=("Segoe UI", 8),
            fg="#aaaaaa",
        ).pack(side=tk.RIGHT, padx=(0, 4))

    def _build_menu(self) -> None:
        menu = tk.Menu(self)

        file_menu = tk.Menu(menu, tearoff=0)
        file_menu.add_command(label="Iniciar reparación\tCtrl+R", command=self._start_repair)
        file_menu.add_command(label="Abrir log\tCtrl+L", command=self._open_log)
        file_menu.add_separator()
        file_menu.add_command(label="Salir\tEsc", command=self._on_exit)
        menu.add_cascade(label="Archivo", menu=file_menu)

        help_menu = tk.Menu(menu, tearoff=0)
        help_menu.add_command(label="About\tF1", command=self._show_about)
        menu.add_cascade(label="Ayuda", menu=help_menu)

        self.config(menu=menu)

    def _bind_shortcuts(self) -> None:
        self.bind_all("<Control-r>", lambda _e: self._start_repair())
        self.bind_all("<Control-l>", lambda _e: self._open_log())
        self.bind_all("<Escape>", lambda _e: self._on_exit())
        self.bind_all("<F1>", lambda _e: self._show_about())

    def _load_window_geometry(self) -> None:
        ui = self._config["ui"]
        width = int(ui.get("width", 760))
        height = int(ui.get("height", 620))
        pos_x = int(ui.get("pos_x", 120))
        pos_y = int(ui.get("pos_y", 80))
        self.geometry(f"{width}x{height}+{pos_x}+{pos_y}")

    def _show_about(self) -> None:
        year = datetime.now().year
        text = f"v{__version__} creado por Synyster Rick, {year} Derechos Reservados"
        self._status_var.set(text)

        dlg = tk.Toplevel(self)
        dlg.title("About")
        dlg.transient(self)
        dlg.resizable(False, False)
        dlg.grab_set()
        tk.Label(dlg, text=text, font=("Segoe UI", 10), padx=18, pady=14).pack()
        tk.Button(dlg, text="Cerrar", width=12, command=dlg.destroy).pack(pady=(0, 12))

    # ------------------------------------------------------------------
    # Lógica de la UI
    # ------------------------------------------------------------------

    def _append_log(self, msg: str) -> None:
        """Callback llamado por el logger; se agenda en el hilo principal de Tk."""
        def _do() -> None:
            self._log_box.configure(state="normal")
            self._log_box.insert(tk.END, msg + "\n")
            self._log_box.see(tk.END)
            self._log_box.configure(state="disabled")
        self.after(0, _do)

    def _start_repair(self) -> None:
        if self._is_running:
            return
        self._cancel_autoclose_countdown()
        self._is_running = True
        self._start_btn.configure(state="disabled")
        self._log_box.configure(state="normal")
        self._log_box.delete("1.0", tk.END)
        self._log_box.configure(state="disabled")
        self._progress["value"] = 0
        self._status_var.set("Iniciando…")

        init_log()
        register_callback(self._append_log)

        threading.Thread(target=self._run_repair_thread, daemon=True).start()

    def _run_repair_thread(self) -> None:
        def on_progress(step: int, total: int, desc: str) -> None:
            self.after(0, lambda: self._status_var.set(f"[{step}/{total}]  {desc}"))
            self.after(0, lambda: self._progress.configure(value=step))

        try:
            capture_ok, editor_ok = snagit_repair.run_full_repair(
                progress_callback=on_progress
            )
        except Exception as e:
            self.after(
                0, lambda: self._status_var.set(f"Error inesperado: {e}")
            )
            self.after(0, self._set_idle_state)
            return

        self.after(0, lambda: self._progress.configure(value=_TOTAL_STEPS))

        if capture_ok or editor_ok:
            self.after(
                0, lambda: self._status_var.set("✔  Reparación completada. Snagit iniciado.")
            )
        else:
            self.after(
                0, lambda: self._status_var.set("⚠  No se pudo iniciar Snagit. Revisa el log.")
            )

        self.after(0, self._set_idle_state)
        self.after(0, self._start_autoclose_if_enabled)

    def _set_idle_state(self) -> None:
        self._is_running = False
        self._start_btn.configure(state="normal")

    def _auto_start_if_enabled(self) -> None:
        if self._auto_start_var.get():
            self._status_var.set("Auto inicio habilitado. Ejecutando reparación...")
            self._start_repair()

    def _start_autoclose_if_enabled(self) -> None:
        if not self._auto_close_enabled_var.get():
            return

        seconds = self._safe_seconds()
        self._autoclose_remaining = seconds
        self._tick_autoclose()

    def _tick_autoclose(self) -> None:
        if self._autoclose_remaining <= 0:
            self._on_exit()
            return

        self._status_var.set(
            f"Auto cierre habilitado. Cerrando en {self._autoclose_remaining} segundos..."
        )
        self._autoclose_remaining -= 1
        self._autoclose_job = self.after(1000, self._tick_autoclose)

    def _cancel_autoclose_countdown(self) -> None:
        if self._autoclose_job:
            self.after_cancel(self._autoclose_job)
            self._autoclose_job = None

    def _safe_seconds(self) -> int:
        try:
            seconds = int(self._auto_close_seconds_var.get())
        except (ValueError, tk.TclError):
            seconds = 60
        seconds = max(10, min(3600, seconds))
        self._auto_close_seconds_var.set(seconds)
        return seconds

    def _on_settings_changed(self) -> None:
        self._safe_seconds()
        self._save_config()

    def _save_config(self) -> None:
        width = max(640, self.winfo_width())
        height = max(460, self.winfo_height())
        pos_x = self.winfo_x()
        pos_y = self.winfo_y()

        self._config["ui"]["width"] = int(width)
        self._config["ui"]["height"] = int(height)
        self._config["ui"]["pos_x"] = int(pos_x)
        self._config["ui"]["pos_y"] = int(pos_y)
        self._config["ui"]["auto_start"] = bool(self._auto_start_var.get())
        self._config["ui"]["auto_close_enabled"] = bool(self._auto_close_enabled_var.get())
        self._config["ui"]["auto_close_seconds"] = int(self._safe_seconds())
        save_config(self._config)

    def _on_window_configure(self, _event) -> None:
        if self._save_job:
            self.after_cancel(self._save_job)
        self._save_job = self.after(250, self._save_config)

    def _on_exit(self) -> None:
        if self._is_running:
            self._status_var.set("Proceso en ejecución. Espera a que finalice para salir.")
            return
        self._cancel_autoclose_countdown()
        self._save_config()
        self.destroy()

    def _open_log(self) -> None:
        try:
            os.startfile(LOG_FILE)
        except Exception as e:
            self._status_var.set(f"No se pudo abrir el log: {e}")
