"""Shared non-modal resource inventory dialog."""
import threading
import queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tb2.directory_validation import validate_directory
from .resource_catalog import EXTENSIONS, load_catalog, scan_resources, save_catalog, save_font_catalog
from .version import RESOURCE_SCHEMA_VERSION
from .window_position import center_window
from .i18n import _
from .formatting import format_datetime, format_number
from .settings import load_option, remember_directory, load_export_folder, remember_export_folder

def show_resource_catalog(parent, *, analyze_fonts=False):
    existing = getattr(parent, "_resource_dialog", None)
    if existing is not None and existing.winfo_exists():
        existing.lift()
        return
    dialog = tk.Toplevel(parent)
    parent._resource_dialog = dialog
    dialog.title(_("Signum-Ressourcen"))
    dialog.transient(parent)
    body = ttk.Frame(dialog, padding=12)
    body.pack(fill="both", expand=True)
    data = load_catalog()
    root = tk.StringVar(value=load_option("signum_root", "") or (data or {}).get("resource_root", ""))
    status = tk.StringVar()
    ttk.Label(body, text=_("Ressourcenordner (inkl. Unterordner)")).pack(anchor="w")
    row = ttk.Frame(body)
    row.pack(fill="x", pady=5)
    entry = ttk.Entry(row, textvariable=root, width=55)
    entry.pack(side="left", fill="x", expand=True)
    def choose():
        folder = filedialog.askdirectory(parent=dialog, title=_("Signum-Ordner …"), initialdir=root.get() or None)
        if folder and validate_directory(dialog, folder, "signum_root"):
            root.set(folder)
    choose_button = ttk.Button(row, text=_("Signum-Ordner …"), command=choose)
    choose_button.pack(side="left", padx=(5, 0))
    tree = ttk.Treeview(body, columns=("type", "count", "unique"), show="headings", height=6)
    tree.heading("type", text=_("Dateityp"))
    tree.heading("count", text=_("Anzahl"))
    tree.heading("unique", text=_("Unterschiedliche Inhalte"))
    tree.column("unique", width=180, anchor="e")
    tree.column("type", width=160)
    tree.column("count", width=100, anchor="e")
    tree.pack(fill="x", pady=5)
    ttk.Label(body, textvariable=status, wraplength=480).pack(anchor="w", pady=5)
    progress_bar = ttk.Progressbar(body, mode="determinate")
    progress_bar.pack(fill="x", pady=(0, 5))
    actions = ttk.Frame(body)
    actions.pack(fill="x")
    results = queue.Queue()
    progress_updates = queue.Queue(maxsize=1)
    running = False
    def refresh():
        tree.delete(*tree.get_children())
        for ext in EXTENSIONS:
            entries = data["resources"].get(ext, []) if data else []
            unique = len({item["sha256"] for item in entries}) if data and data.get("schema") == RESOURCE_SCHEMA_VERSION else "–"
            tree.insert("", "end", values=(ext, format_number(len(entries)), format_number(unique) if isinstance(unique, int) else unique))
        status.set(_("Katalog: {root}\nStand: {date} | Zugriffsprobleme: {count}").format(
            root=data["resource_root"], date=format_datetime(data["created_at"]), count=format_number(len(data.get("errors", []))))
            if data else _("Noch kein Katalog vorhanden."))
        if data and data.get("schema") == 1:
            status.set(status.get() + "\n" + _("Noch ohne Prüfsummen – bitte neu erfassen."))
        export_button.configure(state="normal" if data else "disabled")
    def report_progress(done, total):
        try:
            progress_updates.get_nowait()
        except queue.Empty:
            pass
        progress_updates.put_nowait((done, total))
    def worker(folder):
        try:
            fonts = [] if analyze_fonts else None
            result = scan_resources(folder, progress=report_progress, font_entries=fonts)
            if result["errors"]:
                raise OSError("; ".join(result["errors"]))
            save_catalog(result)
            if fonts is not None:
                save_font_catalog(result, fonts)
            results.put((result, None))
        except Exception as exc:
            results.put((None, str(exc)))
    def poll():
        nonlocal data, running
        try:
            done, total = progress_updates.get_nowait()
            progress_bar.stop()
            progress_bar.configure(mode="determinate", maximum=max(total, 1), value=done)
            status.set(_("Prüfsummen: {done} / {total}").format(done=format_number(done), total=format_number(total)))
        except queue.Empty:
            pass
        try:
            result, error = results.get_nowait()
        except queue.Empty:
            dialog.after(100, poll)
            return
        running = False
        progress_bar.stop()
        progress_bar.configure(mode="determinate", value=0)
        for widget in (entry, choose_button, scan_button):
            widget.configure(state="normal")
        if error is not None:
            messagebox.showerror(_("Ressourcenkatalog"), error, parent=dialog)
        else:
            data = result
            remember_directory("signum_root", data["resource_root"])
        refresh()
    def scan():
        nonlocal running
        if not root.get().strip():
            messagebox.showwarning(_("Ressourcenkatalog"), _("Bitte einen Ordner auswählen."), parent=dialog)
            return
        if not validate_directory(dialog, root.get(), "signum_root"):
            return
        running = True
        for widget in (entry, choose_button, scan_button, export_button):
            widget.configure(state="disabled")
        status.set(_("Ressourcendateien werden gesucht …"))
        progress_bar.configure(mode="indeterminate")
        progress_bar.start(15)
        threading.Thread(target=worker, args=(root.get(),), daemon=True).start()
        dialog.after(100, poll)
    def export():
        path = filedialog.asksaveasfilename(parent=dialog, initialdir=load_export_folder() or None,
                                            initialfile="resources.json", defaultextension=".json",
                                            filetypes=[("JSON", "*.json")])
        if path:
            try:
                save_catalog(data, path)
                from pathlib import Path
                remember_export_folder(Path(path).parent)
            except OSError as exc:
                messagebox.showerror(_("Export"), str(exc), parent=dialog)
    def close():
        if running:
            messagebox.showinfo(_("Ressourcenkatalog"), _("Bitte die Erfassung abwarten."), parent=dialog)
        else:
            dialog.destroy()
    scan_button = ttk.Button(actions, text=_("Ressourcen erfassen"), command=scan)
    scan_button.pack(side="left")
    export_button = ttk.Button(actions, text=_("Katalog exportieren …"), command=export)
    export_button.pack(side="left", padx=5)
    ttk.Button(actions, text=_("Schließen"), command=close).pack(side="right")
    dialog.protocol("WM_DELETE_WINDOW", close)
    refresh()
    dialog.update_idletasks()
    center_window(dialog, dialog.winfo_reqwidth(), dialog.winfo_reqheight(), parent=parent)
