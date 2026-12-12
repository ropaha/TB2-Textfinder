"""Shared startup resource check, with delayed progress UI."""
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path

from tb2.directory_validation import validate_directory
from tb2.i18n import _
from tb2.resource_catalog import load_catalog, refresh_catalog
from tb2.settings import load_option
from tb2.window_position import center_window
from tb2.app_identity import apply_window_icon


def startup_resources(parent):
    root = load_option("signum_root", "")
    if not root:
        return
    if not validate_directory(parent, root, "signum_root"):
        return
    if not load_option("resource_auto_check", True):
        previous = load_catalog()
        if previous is not None and previous["resource_root"] == str(Path(root).resolve()):
            return

    results = queue.Queue()
    progress = queue.Queue(maxsize=1)
    finished = tk.BooleanVar(parent, value=False)
    dialog = None
    bar = None
    latest = None

    def report(done, total):
        try:
            progress.get_nowait()
        except queue.Empty:
            pass
        progress.put_nowait((done, total))

    def worker():
        try:
            refresh_catalog(root, progress=report)
            results.put(None)
        except Exception as exc:
            results.put(str(exc))

    def show_progress():
        nonlocal dialog, bar
        if finished.get():
            return
        dialog = tk.Toplevel(parent)
        dialog.title(_("Ressourcenkatalog"))
        apply_window_icon(dialog)
        dialog.protocol("WM_DELETE_WINDOW", lambda: None)
        body = ttk.Frame(dialog, padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=_("Ressourcendateien werden gesucht …")).pack(anchor="w")
        bar = ttk.Progressbar(body, length=340, mode="indeterminate")
        bar.pack(fill="x", pady=(12, 0))
        bar.start(15)
        center_window(dialog, 390, 100)
        dialog.grab_set()

    def poll():
        nonlocal latest
        try:
            latest = progress.get_nowait()
        except queue.Empty:
            pass
        if bar is not None and latest is not None:
            done, total = latest
            bar.stop()
            bar.configure(mode="determinate", maximum=max(total, 1), value=done)
        try:
            error = results.get_nowait()
        except queue.Empty:
            parent.after(50, poll)
            return
        if dialog is not None:
            bar.stop()
            dialog.destroy()
        if error is not None:
            messagebox.showerror(_("Ressourcenkatalog"), error, parent=parent)
        finished.set(True)

    parent.withdraw()
    threading.Thread(target=worker, daemon=True).start()
    delayed = parent.after(1500, show_progress)
    parent.after(0, poll)
    try:
        parent.wait_variable(finished)
    finally:
        parent.after_cancel(delayed)
        parent.deiconify()
