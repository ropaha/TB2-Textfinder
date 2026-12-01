"""Local Signum Analyzer prototype (Tkinter)."""
from pathlib import Path

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from threading import Thread, Event
from queue import Queue, Empty
from tb2.analyzer import analyze, export_report
from tb2.app_identity import configure_app_identity, apply_window_icon
from tb2.version import APP_VERSION
from tb2 import dialogs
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
        columns = ("version", "files", "chars", "lines", "warnings", "empty")
        table = ttk.Frame(frame)
        table.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(table, columns=columns, show="headings")
        for key, title in zip(columns, ("Dateiversion", "Dateien", "Zeichen", "Zeilen", "Mit Warnung", "Ohne Zeilen")):
            self.tree.heading(key, text=title)
            self.tree.column(key, width=110, anchor="w" if key == "version" else "e")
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
                    self.status.set(f"Analysiere {i:,} / {total:,} Dateien")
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
                    self.status.set(f"{state}: {totals.get('processed', 0)} Dateien | "
                                    f"{totals.get('characters', 0)} Zeichen | "
                                    f"{totals.get('lines', 0)} Zeilen | "
                                    f"{sum(value['errors'].values())} Fehler")
                    for version, group in sorted(value["formats"].items()):
                        self.tree.insert("", "end", values=(version, *(group.get(k, 0) for k in
                            ("files", "characters", "lines", "with_warnings", "without_lines"))))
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
                                            initialfile="Signum-Diagnose.zip",
                                            filetypes=[("ZIP", "*.zip")])
        if path:
            try:
                export_report(self.report, path)
                messagebox.showinfo("Export", "Diagnosepaket gespeichert.", parent=self)
            except FileExistsError:
                messagebox.showerror("Export", "Datei existiert bereits. Bitte neuen Namen wählen.", parent=self)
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
