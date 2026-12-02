"""Local Signum Analyzer prototype (Tkinter)."""
from pathlib import Path
from time import perf_counter

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from threading import Thread, Event
from queue import Queue, Empty
from tb2.analyzer import analyze, export_report
from tb2.app_identity import configure_app_identity, apply_window_icon
from tb2.version import APP_VERSION
from tb2 import dialogs
from tb2.formatting import format_number
from tb2.result_rows import configure_result_rows, row_tags
from tb2.settings import load_folder, remember_folder
from tb2.window_position import center_window
from tb2.build_identity import window_title

APP_TITLE = "Signum Analyzer"
INFO_TEXT = "Analysiert Signum-Dokumente und erstellt datensparsame technische Diagnosepakete. Quelldateien werden ausschließlich gelesen. Die Erkennung ist noch nicht vollständig."


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(window_title(APP_TITLE, APP_VERSION))
        apply_window_icon(self)
        center_window(self, 920, 600)
        self.minsize(720, 440)
        self.folder = tk.StringVar(value=load_folder())
        self.status = tk.StringVar(value="Ordner auswählen.")
        self.report = None
        self.result_filter = tk.StringVar(value="Alle")
        self.sort_column = "version"
        self.sort_descending = False
        self.started_at = None
        self.stop = Event()
        self.events = Queue()
        self.worker = None
        self.closing = False
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Signum-Dokumentordner (TB2/TBL):").pack(anchor="w")
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=6)
        self.entry = ttk.Entry(row, textvariable=self.folder)
        self.entry.pack(side="left", fill="x", expand=True)
        self.choose = ttk.Button(row, text="Ordner wählen …", command=self.pick)
        self.choose.pack(side="left", padx=(8, 0))
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=6)
        self.start = ttk.Button(row, text="Analyse starten", command=self.run_scan)
        self.cancel = ttk.Button(row, text="Abbrechen", command=self.stop.set, state="disabled")
        self.export = ttk.Button(row, text="Diagnose-ZIP speichern …", command=self.save, state="disabled")
        for button in (self.start, self.cancel, self.export):
            button.pack(side="left", padx=(0, 8))
        self.bar = ttk.Progressbar(frame, mode="determinate")
        self.bar.pack(fill="x", pady=6)
        ttk.Label(frame, textvariable=self.status, wraplength=680).pack(anchor="w")
        ttk.Label(frame, text="Dateiformate – erkannte Werte, keine Vollständigkeitsgarantie").pack(anchor="w", pady=(12, 4))
        filter_row = ttk.Frame(frame)
        filter_row.pack(fill="x", pady=(0, 6))
        ttk.Label(filter_row, text="Filter:").pack(side="left", padx=(0, 8))
        for option in ("Alle", "Mit Warnungen", "Ohne Zeilen"):
            ttk.Radiobutton(filter_row, text=option, value=option, variable=self.result_filter,
                            command=self.render_results).pack(side="left", padx=(0, 12))
        columns = ("version", "files", "chars", "lines", "warnings", "empty")
        table = ttk.Frame(frame)
        table.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(table, columns=columns, show="headings")
        self.headings = dict(zip(columns, ("Dateiversion", "Dateien", "Zeichen", "Zeilen", "Mit Warnung", "Ohne Zeilen")))
        configure_result_rows(self.tree, total=True)
        for key in columns:
            self.tree.column(key, width=110, anchor="w" if key == "version" else "e")
        self.update_sort_headings()
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        ttk.Label(frame, text="Nur lesender Zugriff. Export enthält keine Namen, Pfade, Texte oder Binärdaten.").pack(anchor="w", pady=8)
        footer = ttk.Frame(frame)
        footer.pack(fill="x", pady=(10, 0))
        ttk.Button(footer, text="Programm beenden", command=self.close).pack(side="right")
        ttk.Button(footer, text="Info", command=self.show_info).pack(side="right", padx=(0, 8))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(100, self.poll)

    def update_sort_headings(self):
        for key, title in self.headings.items():
            arrow = (" ▼" if self.sort_descending else " ▲") if key == self.sort_column else ""
            self.tree.heading(key, text=title + arrow, command=lambda col=key: self.sort_results(col))

    def sort_results(self, column):
        if column == self.sort_column:
            self.sort_descending = not self.sort_descending
        else:
            self.sort_column = column
            self.sort_descending = column != "version"
        self.update_sort_headings()
        self.render_results()

    def render_results(self):
        self.tree.delete(*self.tree.get_children())
        if self.report is None:
            return
        keys = ("files", "characters", "lines", "with_warnings", "without_lines")
        rows = sorted(self.report["formats"].items(), key=lambda item: item[0].casefold())
        if self.sort_column == "version":
            rows.sort(key=lambda item: item[0].casefold(), reverse=self.sort_descending)
        else:
            key = dict(zip(("files", "chars", "lines", "warnings", "empty"), keys))[self.sort_column]
            rows.sort(key=lambda item: item[1].get(key, 0), reverse=self.sort_descending)
        filter_key = {"Mit Warnungen": "with_warnings", "Ohne Zeilen": "without_lines"}.get(
            self.result_filter.get())
        if filter_key:
            rows = [(version, group) for version, group in rows if group.get(filter_key, 0) > 0]
        if filter_key:
            self.tree.insert("", "end", values=("Teilsumme",
                             *(format_number(sum(group.get(k, 0) for _, group in rows)) for k in keys)),
                             tags=("row_total",))
        else:
            totals = self.report["totals"]
            self.tree.insert("", "end", values=("Gesamt", format_number(totals.get("processed", 0)),
                             *(format_number(totals.get(k, 0)) for k in keys[1:])), tags=("row_total",))
        for index, (version, group) in enumerate(rows):
            self.tree.insert("", "end", values=(version, *(format_number(group.get(k, 0)) for k in keys)),
                             tags=row_tags(index))

    def pick(self):
        path = filedialog.askdirectory(parent=self, initialdir=self.folder.get() or None)
        if path:
            self.folder.set(path)
            remember_folder(path)

    def run_scan(self):
        if not self.folder.get().strip() or not Path(self.folder.get()).is_dir():
            messagebox.showerror("Ordner", "Bitte einen gültigen Ordner auswählen.", parent=self)
            return
        root = self.folder.get().strip()
        remember_folder(root)
        self.report = None
        self.stop.clear()
        self.started_at = perf_counter()
        self.tree.delete(*self.tree.get_children())
        for widget in (self.start, self.choose, self.entry, self.export):
            widget.configure(state="disabled")
        self.cancel.configure(state="normal")
        self.status.set("Dateien werden gesucht …")
        self.bar.configure(value=0, maximum=1)
        def work():
            try:
                def progress(i, total):
                    if i == 1 or i == total or i % 20 == 0:
                        self.events.put(("progress", (i, total)))
                self.events.put(("done", analyze(root, self.stop, progress)))
            except Exception:
                self.events.put(("error", None))
        self.worker = Thread(target=work, daemon=True)
        self.worker.start()

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "progress":
                    i, total = value
                    self.bar.configure(maximum=max(total, 1), value=i)
                    self.status.set(f"Analysiere {format_number(i)} / {format_number(total)} Dateien")
                else:
                    self.worker = None
                    if self.closing:
                        self.destroy()
                        return
                    for widget in (self.start, self.choose, self.entry):
                        widget.configure(state="normal")
                    self.cancel.configure(state="disabled")
                    if kind == "error":
                        self.status.set("Analyse fehlgeschlagen.")
                        continue
                    self.report = value
                    totals = value["totals"]
                    state = "Fertig" if value["complete"] else "Unvollständig / abgebrochen"
                    elapsed = perf_counter() - self.started_at
                    self.status.set(f"{state}: {format_number(totals.get('processed', 0))} Dateien | "
                                    f"{format_number(totals.get('characters', 0))} Zeichen | "
                                    f"{format_number(totals.get('lines', 0))} Zeilen | "
                                    f"{format_number(sum(value['errors'].values()))} Fehler | "
                                    f"Dauer: {format_number(elapsed, 2)} s")
                    self.render_results()
                    self.export.configure(state="normal")
        except Empty:
            pass
        self.after(100, self.poll)

    def save(self):
        if self.report is None:
            return
        if not messagebox.askyesno("Diagnoseexport", "Aggregierte technische Daten als ZIP speichern? "
                                  "Bitte vor Weitergabe prüfen.", parent=self):
            return
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".zip",
                                            initialfile="Signum-Diagnose.zip", confirmoverwrite=True,
                                            filetypes=[("ZIP", "*.zip")])
        if path:
            try:
                export_report(self.report, path, overwrite=True)
                messagebox.showinfo("Export", "Diagnosepaket gespeichert.", parent=self)
            except OSError:
                messagebox.showerror("Export", "Diagnosepaket konnte nicht gespeichert werden.", parent=self)

    def show_info(self):
        dialogs.show_info(self, APP_TITLE, INFO_TEXT)

    def close(self):
        if self.worker is not None:
            if self.closing or not messagebox.askyesno("Programm beenden", "Analyse abbrechen und Programm beenden?", parent=self):
                return
            self.closing = True
            self.stop.set()
            self.status.set("Analyse wird beendet …")
        else:
            self.destroy()


if __name__ == "__main__":
    configure_app_identity("Signum.Analyzer")
    App().mainloop()
