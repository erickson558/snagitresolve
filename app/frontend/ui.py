# -*- coding: utf-8 -*-
"""
ui.py
Interfaz gráfica de SnagIt Resolver usando Tkinter.
La reparación se ejecuta en un hilo secundario para mantener la UI responsiva.
"""
import os
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

from version import __version__
from ..backend import snagit_repair
from ..backend.logger import LOG_FILE, init_log, register_callback

# Total de pasos que ejecuta run_full_repair (7 pasos + detect + 2 lanzamientos)
_TOTAL_STEPS = 10


class SnagitRepairApp(tk.Tk):
    """Ventana principal de la aplicación."""

    def __init__(self) -> None:
        super().__init__()
        self.title(f"SnagIt Resolver  v{__version__}")
        self.resizable(False, False)
        self._build_ui()
        self._center_window()

    # ------------------------------------------------------------------
    # Construcción de la UI
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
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
        self._status_var = tk.StringVar(value="Listo para iniciar la reparación.")
        tk.Label(
            status_frame,
            textvariable=self._status_var,
            font=("Segoe UI", 10),
            anchor="w",
        ).pack(fill=tk.X)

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
            text="▶  Iniciar reparación",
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
            text="📄  Abrir log",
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

        tk.Label(
            btn_frame,
            text=f"v{__version__}",
            font=("Segoe UI", 8),
            fg="#aaaaaa",
        ).pack(side=tk.RIGHT, padx=(0, 4))

    def _center_window(self) -> None:
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"+{(sw - w) // 2}+{(sh - h) // 2}")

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
            self.after(0, lambda: self._start_btn.configure(state="normal"))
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

        self.after(0, lambda: self._start_btn.configure(state="normal"))

    def _open_log(self) -> None:
        try:
            os.startfile(LOG_FILE)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir el log:\n{e}")
