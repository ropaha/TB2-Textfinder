"""Local Signum Analyzer prototype (Tkinter)."""
from pathlib import Path
import os
from time import perf_counter

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from threading import Thread, Event
from queue import Queue, Empty
from tb2.analyzer import analyze, export_report, WARNING_LABELS
from tb2.counter import counter_lines, SPACE_CODE
from tb2.app_identity import configure_app_identity, apply_window_icon
from tb2.version import APP_VERSION
from tb2 import dialogs, analyzer_review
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
        self.minsize(850, 440)
        self.folder = tk.StringVar(value=load_folder())
        self.status = tk.StringVar(value="Ordner auswählen.")
        self.report = None
        self.details = []
        self.fingerprints = {}
        self.reviews = {}
        self.review_renderers = {}
        self.detail_windows = {}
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
        self.warning_button = ttk.Button(row, text="Dateien mit Warnungen",
                                         command=lambda: self.show_details(True), state="disabled")
        self.empty_button = ttk.Button(row, text="Dateien ohne Zeilen",
                                       command=lambda: self.show_details(False), state="disabled")
        for button in (self.start, self.cancel, self.warning_button, self.empty_button, self.export):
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

    def is_reviewed(self, path):
        return analyzer_review.matching(self.reviews, path, self.fingerprints.get(path))

    def update_review_stats(self):
        if self.report is None:
            return
        stats = {}
        for label, rows in (("warnings", [r for r in self.details if r[4]]),
                            ("without_lines", [r for r in self.details if r[3] == 0]),
                            ("unique", self.details)):
            checked = sum(self.is_reviewed(r[0]) for r in rows)
            stats[label] = {"total": len(rows), "reviewed_no_text": checked, "open": len(rows) - checked}
        self.report["review_statistics"] = stats

    def show_details(self, warnings):
        existing = self.detail_windows.get(warnings)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            return
        rows = [r for r in self.details if (r[4] if warnings else r[3] == 0)]
        dialog = tk.Toplevel(self)
        self.detail_windows[warnings] = dialog
        title = "Dateien mit Warnungen" if warnings else "Dateien ohne Zeilen"
        dialog.title(f"{title} – {APP_TITLE}")
        center_window(dialog, 1050, 550, parent=self)
        dialog.minsize(650, 320)
        dialog.transient(self)
        apply_window_icon(dialog)
        body = ttk.Frame(dialog, padding=12)
        body.pack(fill="both", expand=True)
        summary = tk.StringVar()
        ttk.Label(body, textvariable=summary).pack(anchor="w", pady=(0, 8))
        filter_row = ttk.Frame(body)
        filter_row.pack(fill="x", pady=(0, 6))
        review_filter = tk.StringVar(value="open")
        for label, value in (("Offene Prüffälle", "open"), ("Ignorierte Dateien", "checked"), ("Alle", "all")):
            ttk.Radiobutton(filter_row, text=label, value=value, variable=review_filter,
                            command=lambda: render()).pack(side="left", padx=(0, 12))
        footer = ttk.Frame(body)
        footer.pack(side="bottom", fill="x", pady=(8, 0))
        table = ttk.Frame(body)
        table.pack(fill="both", expand=True)
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        columns = ("name", "version", "chars", "lines", "reason", "status", "path") if warnings else ("name", "version", "chars", "lines", "status", "path")
        tree = ttk.Treeview(table, columns=columns, show="headings", selectmode="browse")
        configure_result_rows(tree)
        tree.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(table, orient="vertical", command=tree.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(table, orient="horizontal", command=tree.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        paths = {}
        sort = ["name", False]
        titles = {"name": "Dateiname", "version": "Dateiversion", "chars": "Zeichen",
                  "lines": "Zeilen", "reason": "Warnungsgrund", "status": "Prüfstatus", "path": "Dateipfad"}
        titles = {col: titles[col] for col in columns}
        def reason(codes):
            return "; ".join(WARNING_LABELS[c] for c in codes)
        def render(column=None):
            if column is not None:
                sort[1] = not sort[1] if sort[0] == column else column in ("chars", "lines")
                sort[0] = column
            tree.delete(*tree.get_children())
            paths.clear()
            for key, label in titles.items():
                arrow = (" ▼" if sort[1] else " ▲") if key == sort[0] else ""
                tree.heading(key, text=label + arrow, command=lambda c=key: render(c))
            def key(row):
                path, version, chars, lines, _, codes = row
                return {"name": Path(path).name.casefold(), "version": version.casefold(),
                        "chars": chars, "lines": lines, "reason": reason(codes).casefold(), "status": self.is_reviewed(path), "path": path.casefold()}[sort[0]]
            checked = sum(self.is_reviewed(r[0]) for r in rows)
            summary.set(f"{format_number(len(rows))} Dateien | {format_number(len(rows)-checked)} offen | {format_number(checked)} geprüft")
            visible = [r for r in rows if review_filter.get() == "all" or
                       self.is_reviewed(r[0]) == (review_filter.get() == "checked")]
            for index, (path, version, chars, lines, _, codes) in enumerate(sorted(visible, key=key, reverse=sort[1])):
                item = tree.insert("", "end", values=(Path(path).name, version, format_number(chars),
                                   format_number(lines), *((reason(codes),) if warnings else ()), "Kein Text" if self.is_reviewed(path) else "Offen", path), tags=row_tags(index))
                paths[item] = path
            open_button.configure(state="disabled")
            data_button.configure(state="disabled")
            ignore_button.configure(state="disabled")
            undo_button.configure(state="disabled")
        for col in columns:
            width = {"name": 145, "version": 95, "chars": 65, "lines": 60, "reason": 205, "status": 95, "path": 420}[col]
            tree.column(col, width=width, minwidth=45 if col in ("chars", "lines") else 70, stretch=col == "path",
                        anchor="e" if col in ("chars", "lines") else "w")
        def open_file(event=None):
            if event is not None:
                item = tree.identify_row(event.y)
                if tree.identify_region(event.x, event.y) != "cell" or not item:
                    return
            else:
                selected = tree.selection()
                if not selected:
                    return
                item = selected[0]
            try:
                os.startfile(paths[item])
            except (OSError, AttributeError):
                messagebox.showerror("Öffnen", "Datei konnte nicht geöffnet werden. Bitte Dateizuordnung und Pfad prüfen.", parent=dialog)
        ttk.Button(footer, text="Schließen", command=dialog.destroy).pack(side="right")
        open_button = ttk.Button(footer, text="Öffnen", command=open_file, state="disabled")
        open_button.pack(side="right", padx=(0, 8))
        def show_data():
            selected = tree.selection()
            if selected:
                self.show_found_data(dialog, paths[selected[0]])
        data_button = ttk.Button(footer, text="Gefundene Daten", command=show_data, state="disabled")
        data_button.pack(side="right", padx=(0, 8))
        def toggle_review(checked):
            selected = tree.selection()
            if not selected:
                return
            path = paths[selected[0]]
            if checked and not messagebox.askyesno("Manuelle Prüfung", "Bestätigen, dass diese Datei keinen Text enthält?", parent=dialog):
                return
            try:
                self.reviews = analyzer_review.toggle(path, self.fingerprints.get(path), checked, self.scan_root)
            except (OSError, ValueError) as exc:
                messagebox.showerror("Prüfstatus", str(exc), parent=dialog)
                return
            self.update_review_stats()
            for flag, refresh in list(self.review_renderers.items()):
                if self.detail_windows[flag].winfo_exists():
                    refresh()
        undo_button = ttk.Button(footer, text="Ignorieren aufheben", command=lambda: toggle_review(False), state="disabled")
        undo_button.pack(side="right", padx=(0, 8))
        ignore_button = ttk.Button(footer, text="Ignorieren", command=lambda: toggle_review(True), state="disabled")
        ignore_button.pack(side="right", padx=(0, 8))
        def selection_changed(_):
            state = "normal" if tree.selection() else "disabled"
            open_button.configure(state=state)
            data_button.configure(state=state)
            selected = tree.selection()
            checked = bool(selected and self.is_reviewed(paths.get(selected[0], "")))
            ignore_button.configure(state="normal" if selected and not checked else "disabled")
            undo_button.configure(state="normal" if checked else "disabled")
        tree.bind("<<TreeviewSelect>>", selection_changed)
        tree.bind("<Double-1>", open_file)
        self.review_renderers[warnings] = render
        render()

    def show_found_data(self, parent, path):
        try:
            lines, warnings = counter_lines(Path(path).read_bytes(), "fast")
        except Exception:
            messagebox.showerror("Gefundene Daten", "Datei konnte nicht ausgewertet werden.", parent=parent)
            return
        dialog = tk.Toplevel(parent)
        dialog.title(f"Gefundene Daten – {Path(path).name}")
        center_window(dialog, 900, 480, parent=parent)
        dialog.minsize(550, 300)
        dialog.transient(parent)
        apply_window_icon(dialog)
        body = ttk.Frame(dialog, padding=12)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=path, wraplength=800).pack(anchor="w", pady=(0, 6))
        count = sum(sum(c != SPACE_CODE for c in glyphs) for _, glyphs in lines)
        ttk.Label(body, text=f"{format_number(len(lines))} erkannte Zeilen | {format_number(count)} Zeichen").pack(anchor="w")
        options = ttk.Frame(body)
        options.pack(fill="x", pady=8)
        ttk.Label(options, text="Zeichencodierung:").pack(side="left", padx=(0, 8))
        encoding = tk.StringVar(value="cp850")
        combo = ttk.Combobox(options, textvariable=encoding, values=("cp850", "cp437", "cp1252", "latin-1"),
                             state="readonly", width=12)
        combo.pack(side="left")
        ttk.Label(options, text="Textdarstellung kann je nach Schrift abweichen.").pack(side="left", padx=8)
        footer = ttk.Frame(body)
        footer.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(footer, text="Schließen", command=dialog.destroy).pack(side="right")
        if not lines:
            ttk.Label(body, text="Keine Textzeilen erkannt.").pack(anchor="w", pady=6)
        table = ttk.Frame(body)
        table.pack(fill="both", expand=True)
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        tree = ttk.Treeview(table, columns=("line", "font", "text", "count"), show="headings")
        configure_result_rows(tree)
        for col, label, width in (("line", "Zeile", 65), ("font", "Schriftart", 220),
                                  ("text", "Erkannter Text", 480), ("count", "Zeichen", 80)):
            tree.heading(col, text=label)
            tree.column(col, width=width, minwidth=50, stretch=col == "text",
                        anchor="e" if col in ("line", "count") else "w")
        tree.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(table, orient="vertical", command=tree.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(table, orient="horizontal", command=tree.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        def render(event=None):
            tree.delete(*tree.get_children())
            for index, (font, glyphs) in enumerate(lines):
                decoded = bytes(glyphs).replace(bytes([SPACE_CODE]), b" ").decode(encoding.get(), errors="replace")
                decoded = "".join(c if c.isprintable() else f"\\x{ord(c):02X}" for c in decoded)
                tree.insert("", "end", values=(format_number(index + 1), font, decoded,
                            format_number(sum(c != SPACE_CODE for c in glyphs))), tags=row_tags(index))
        combo.bind("<<ComboboxSelected>>", render)
        render()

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
        self.details = []
        for dialog in self.detail_windows.values():
            if dialog.winfo_exists():
                dialog.destroy()
        self.detail_windows.clear()
        self.review_renderers.clear()
        self.fingerprints = {}
        self.scan_root = root
        try:
            self.reviews = analyzer_review.load()
        except (OSError, ValueError):
            self.reviews = {}
            messagebox.showwarning("Prüfliste", "Prüfliste konnte nicht geladen werden. Alle Fälle werden als offen angezeigt.", parent=self)
        self.stop.clear()
        self.started_at = perf_counter()
        self.tree.delete(*self.tree.get_children())
        for widget in (self.start, self.choose, self.entry, self.export, self.warning_button, self.empty_button):
            widget.configure(state="disabled")
        self.cancel.configure(state="normal")
        self.status.set("Dateien werden gesucht …")
        self.bar.configure(value=0, maximum=1)
        def work():
            try:
                def progress(i, total):
                    if i == 1 or i == total or i % 20 == 0:
                        self.events.put(("progress", (i, total)))
                details = []
                fingerprints = {}
                report = analyze(root, self.stop, progress, details=details, fingerprints=fingerprints)
                self.events.put(("done", (report, details, fingerprints)))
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
                    self.report, self.details, self.fingerprints = value
                    self.update_review_stats()
                    value = self.report
                    totals = value["totals"]
                    self.warning_button.configure(state="normal" if totals.get("with_warnings") else "disabled")
                    self.empty_button.configure(state="normal" if totals.get("without_lines") else "disabled")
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
