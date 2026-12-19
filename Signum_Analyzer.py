"""Local Signum Analyzer prototype (Tkinter)."""
from pathlib import Path
import os
from time import perf_counter

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font as tkfont
from threading import Thread, Event
from queue import Queue, Empty
from tb2.directory_validation import validate_directory
from tb2.unsupported_dialog import show_unsupported_files
from tb2.analyzer import analyze, WARNING_LABELS
from tb2.glyph_validation import load_font_index
from tb2.analyzer_resources import find_resource_root
from tb2.analyzer_resource_dialog import show_resources
from tb2.app_identity import configure_app_identity, apply_window_icon
from tb2.version import APP_VERSION
from tb2 import dialogs, analyzer_review
from tb2.formatting import format_number
from tb2.i18n import _ as tr
from tb2.i18n import LanguageBindings, LocalizedText, set_language
from tb2.settings_dialog import show_settings
from tb2.help_viewer import open_help
from tb2.resource_notice import ResourceNotice
from tb2.widget_state import set_widget_state
from tb2.result_rows import configure_result_rows, row_tags, update_sort_headings, next_sort
from tb2.folder_combobox import FolderCombobox
from tb2.settings import load_last_folder, load_option, bind_option
from tb2.window_geometry import remember_window
from tb2.build_identity import window_title

APP_TITLE = "Signum Analyzer"
def info_text():
    return tr("Analysiert Signum-Dokumente und verwaltet offene Prüffälle. Quelldateien werden ausschließlich gelesen. Die Erkennung ist noch nicht vollständig.")


def normalize_path(path):
    return os.path.normpath(path) if path else ""


class App(tk.Tk):
    def _localized(self, widget_type, parent, *, text, **kwargs):
        widget = widget_type(parent, text=text(), **kwargs)
        self.language_bindings.bind(lambda: widget.configure(text=text()))
        return widget

    def open_settings(self):
        if self.worker is not None:
            return
        changes = show_settings(self)
        if changes is None:
            return
        self.resource_notice.refresh()
        if "signum_root" in changes:
            self.folder.set(load_last_folder())
        self.entry.refresh()
        language_changed = "language" in changes
        if language_changed:
            set_language(changes["language"])
            self.language_bindings.refresh()
            for child in self.winfo_children():
                if isinstance(child, tk.Toplevel):
                    child.destroy()
        self.include_ignored.set(load_option("analyzer_include_ignored", False))
        self.resource_enabled.set(load_option("analyzer_resource_enabled", False))
        self.resource_root.set(load_option("signum_root", ""))
        if language_changed:
            self.update_sort_headings()
        self.render_results()

    def __init__(self):
        super().__init__()
        self.language_bindings = LanguageBindings()
        self.title(window_title(APP_TITLE, APP_VERSION))
        apply_window_icon(self)
        self.minsize(850, 550)
        remember_window(self, "analyzer")
        self.folder = tk.StringVar(value=normalize_path(load_last_folder()))
        self.status_localized = LocalizedText(tk.StringVar(), lambda: tr("Ordner auswählen."))
        self.status = self.status_localized.variable
        self.language_bindings.bind(self.status_localized.refresh)
        self.include_ignored = tk.BooleanVar(value=load_option("analyzer_include_ignored", False))
        bind_option(self.include_ignored, "analyzer_include_ignored")
        self.review_summary = tk.StringVar(value="")
        self.resource_enabled = tk.BooleanVar(value=load_option("analyzer_resource_enabled", False))
        bind_option(self.resource_enabled, "analyzer_resource_enabled")
        self.resource_root = tk.StringVar(value=normalize_path(load_option("signum_root", "")))
        bind_option(self.resource_root, "signum_root")
        self.resource_details = []
        self.report = None
        self.details = []
        self.fingerprints = {}
        self.reviews = {}
        self.detail_window = None
        self.sort_column = "version"
        self.sort_descending = False
        self.started_at = None
        self.stop = Event()
        self.events = Queue()
        self.worker = None
        self.closing = False
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=6)
        self.entry = FolderCombobox(row, textvariable=self.folder)
        self.entry.pack(side="left", fill="x", expand=True)
        self.choose = self._localized(ttk.Button, row, text=lambda: tr("Signum-TBL-Ordner …"), command=self.pick, width=24)
        self.choose.pack(side="left", padx=(8, 0))
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=6)
        self.start = self._localized(ttk.Button, row, text=lambda: tr("Analyse starten"), command=self.run_scan)
        self.review_button = self._localized(ttk.Button, row, text=lambda: tr("Zu prüfende Dateien"), command=self.show_details, state="disabled")
        self.resource_button = self._localized(ttk.Button, row, text=lambda: tr("Ressourcen"), command=self.show_resource_results, state="disabled")
        for button in (self.start, self.review_button, self.resource_button):
            button.pack(side="left", padx=(0, 8))
        self.bar = ttk.Progressbar(frame, mode="determinate")
        self.bar.pack(fill="x", pady=6)
        ttk.Label(frame, textvariable=self.status, wraplength=680).pack(anchor="w")
        self._localized(ttk.Label, frame, text=lambda: tr("Dateiformate – erkannte Werte, keine Vollständigkeitsgarantie")).pack(anchor="w", pady=(12, 4))
        options = ttk.Frame(frame)
        options.pack(fill="x", pady=(0, 6))
        ttk.Label(options, textvariable=self.review_summary).pack(side="right")
        columns = ("version", "files", "chars", "lines", "warnings", "empty")
        table = ttk.Frame(frame)
        self.tree = ttk.Treeview(table, columns=columns, show="headings")
        self.headings = dict(zip(columns, (tr("Dateiversion"), tr("Dateien"), tr("Zeichen"), tr("Zeilen"), tr("Mit Warnung"), tr("Ohne Zeilen"))))
        self.language_bindings.bind(lambda: setattr(self, 'headings', dict(zip(columns, (tr("Dateiversion"), tr("Dateien"), tr("Zeichen"), tr("Zeilen"), tr("Mit Warnung"), tr("Ohne Zeilen"))))))
        configure_result_rows(self.tree, total=True)
        for key in columns:
            self.tree.column(key, width=110, anchor="w" if key == "version" else "e")
        self.update_sort_headings()
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        footer = ttk.Frame(frame)
        footer.pack(side="bottom", fill="x", pady=(10, 0))
        self._localized(ttk.Label, frame, text=lambda: tr("Nur lesender Zugriff auf Signum-Dokumente. Prüfentscheidungen werden lokal gespeichert.")).pack(side="bottom", anchor="w", pady=8)
        self._localized(ttk.Button, footer, text=lambda: tr("Programm beenden"), command=self.close).pack(side="right")
        self.settings_button = self._localized(ttk.Button, footer, text=lambda: tr("Einstellungen"), command=self.open_settings)
        self.settings_button.pack(side="right", padx=(0, 8))
        self._localized(ttk.Button, footer, text=lambda: tr("Info"), command=self.show_info).pack(side="right", padx=(0, 8))
        self._localized(ttk.Button, footer, text=lambda: tr("Hilfe"), command=lambda: open_help(self, "analyzer")).pack(side="left")
        self.bind("<F1>", lambda event: open_help(self, "analyzer"))
        self.resource_notice = ResourceNotice(footer)
        self.language_bindings.bind(self.resource_notice.refresh)
        table.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(100, self.poll)

    def update_sort_headings(self):
        update_sort_headings(self.tree, self.headings.items(), self.sort_column,
                             self.sort_descending, self.sort_results)

    def sort_results(self, column):
        self.sort_column, self.sort_descending = next_sort(
            column, self.sort_column, self.sort_descending, column != "version")
        self.update_sort_headings()
        self.render_results()

    def render_results(self):
        self.tree.delete(*self.tree.get_children())
        if self.report is None:
            return
        keys = ("files", "characters", "lines", "with_warnings", "without_lines")
        groups = {version: dict(group) for version, group in self.report["formats"].items()}
        totals = dict(self.report["totals"])
        checked = 0
        for path, version, chars, lines, warnings, codes in self.details:
            if not self.is_reviewed(path):
                continue
            checked += 1
            if not self.include_ignored.get():
                for key, subtract in (("with_warnings", bool(warnings)), ("without_lines", not lines and not set(codes).intersection(("incomplete", "invalid", "unsupported")))):
                    groups[version][key] = groups[version].get(key, 0) - subtract
                    totals[key] = totals.get(key, 0) - subtract
        self.review_summary.set(tr("{open} offen | {checked} geprüft").format(open=format_number(len(self.details) - checked), checked=format_number(checked)))
        rows = sorted(groups.items(), key=lambda item: item[0].casefold())
        if self.sort_column == "version":
            rows.sort(key=lambda item: item[0].casefold(), reverse=self.sort_descending)
        else:
            key = dict(zip(("files", "chars", "lines", "warnings", "empty"), keys))[self.sort_column]
            rows.sort(key=lambda item: item[1].get(key, 0), reverse=self.sort_descending)
        self.tree.insert("", "end", values=(tr("Gesamt"), format_number(totals.get("processed", 0)),
                         *(format_number(totals.get(k, 0)) for k in keys[1:])), tags=("row_total",))
        for index, (version, group) in enumerate(rows):
            self.tree.insert("", "end", values=(version, *(format_number(group.get(k, 0)) for k in keys)),
                             tags=row_tags(index))

    def is_reviewed(self, path):
        return analyzer_review.matching(self.reviews, path, self.fingerprints.get(path))

    def show_details(self):
        existing = self.detail_window
        if existing is not None and existing.winfo_exists():
            existing.lift()
            return
        rows = list(self.details)
        dialog = tk.Toplevel(self)
        self.detail_window = dialog
        dialog.protocol("WM_DELETE_WINDOW", self.close_details)
        title = tr("Zu prüfende Dateien")
        dialog.title(tr("{title} – {app_title}").format(title=title, app_title=APP_TITLE))
        dialog.minsize(650, 320)
        remember_window(dialog, "analyzer_details", parent=self)
        dialog.transient(self)
        apply_window_icon(dialog)
        body = ttk.Frame(dialog, padding=12)
        body.pack(fill="both", expand=True)
        summary = tk.StringVar()
        ttk.Label(body, textvariable=summary).pack(anchor="w", pady=(0, 8))
        filter_row = ttk.Frame(body)
        filter_row.pack(fill="x", pady=(0, 6))
        review_filter = tk.StringVar(value="open")
        for label, value in ((tr("Offene Prüffälle"), "open"), (tr("Ignorierte Dateien"), "checked"), (tr("Alle"), "all")):
            ttk.Radiobutton(filter_row, text=label, value=value, variable=review_filter,
                            command=lambda: render()).pack(side="left", padx=(0, 12))
        footer = ttk.Frame(body)
        footer.pack(side="bottom", fill="x", pady=(8, 0))
        table = ttk.Frame(body)
        table.pack(fill="both", expand=True)
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        columns = ("name", "version", "chars", "lines", "reason", "status", "path")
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
        titles = {"name": tr("Dateiname"), "version": tr("Dateiversion"), "chars": tr("Zeichen"),
                  "lines": tr("Zeilen"), "reason": tr("Warnungsgrund"), "status": tr("Prüfstatus"), "path": tr("Dateipfad")}
        titles = {col: titles[col] for col in columns}
        warning_labels = {code: tr(label) for code, label in WARNING_LABELS.items()}
        def reason(codes, lines):
            return "; ".join(([tr("Keine Zeilen")] if not lines and not set(codes).intersection(("incomplete", "invalid", "unsupported")) else []) + [warning_labels.get(c, c) for c in codes])
        def render(column=None):
            if column is not None:
                sort[:] = next_sort(column, sort[0], sort[1], column in ("chars", "lines"))
            tree.delete(*tree.get_children())
            paths.clear()
            update_sort_headings(tree, titles.items(), sort[0], sort[1], render)
            def key(row):
                path, version, chars, lines, _, codes = row
                return {"name": Path(path).name.casefold(), "version": version.casefold(),
                        "chars": chars, "lines": lines, "reason": reason(codes, lines).casefold(), "status": self.is_reviewed(path), "path": path.casefold()}[sort[0]]
            checked = sum(self.is_reviewed(r[0]) for r in rows)
            summary.set(tr("{files} Dateien | {open} offen | {checked} geprüft").format(files=format_number(len(rows)), open=format_number(len(rows)-checked), checked=format_number(checked)))
            visible = [r for r in rows if review_filter.get() == "all" or
                       self.is_reviewed(r[0]) == (review_filter.get() == "checked")]
            for index, (path, version, chars, lines, _, codes) in enumerate(sorted(visible, key=key, reverse=sort[1])):
                item = tree.insert("", "end", values=(Path(path).name, version, format_number(chars),
                                   format_number(lines), reason(codes, lines), tr("Kein Text") if self.is_reviewed(path) else tr("Offen"), path), tags=row_tags(index))
                paths[item] = path
            open_button.configure(state="disabled")
            ignore_button.configure(state="disabled")
            undo_button.configure(state="disabled")
        style = ttk.Style(tree)
        body_font = tkfont.Font(root=tree, font=style.lookup("Treeview", "font") or "TkDefaultFont")
        heading_font = tkfont.Font(root=tree, font=style.lookup("Treeview.Heading", "font") or "TkHeadingFont")
        reason_width = max([heading_font.measure(titles["reason"] + " ▼")] + [body_font.measure(reason(r[5], r[3])) for r in rows]) + 24
        for col in columns:
            width = {"name": 145, "version": 95, "chars": 65, "lines": 60, "reason": reason_width, "status": 95, "path": 420}[col]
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
                messagebox.showerror(tr("Öffnen"), tr("Datei konnte nicht geöffnet werden. Bitte Dateizuordnung und Pfad prüfen."), parent=dialog)
        ttk.Button(footer, text=tr("Schließen"), command=self.close_details).pack(side="right")
        open_button = ttk.Button(footer, text=tr("Öffnen"), command=open_file, state="disabled")
        open_button.pack(side="right", padx=(0, 8))
        def toggle_review(checked):
            selected = tree.selection()
            if not selected:
                return
            path = paths[selected[0]]
            if checked and not messagebox.askyesno(tr("Manuelle Prüfung"), tr("Bestätigen, dass diese Datei keinen Text enthält?"), parent=dialog):
                return
            try:
                self.reviews = analyzer_review.toggle(path, self.fingerprints.get(path), checked, self.scan_root)
            except (OSError, ValueError) as exc:
                messagebox.showerror(tr("Prüfstatus"), str(exc), parent=dialog)
                return
            self.render_results()
            render()
        undo_button = ttk.Button(footer, text=tr("Ignorieren aufheben"), command=lambda: toggle_review(False), state="disabled")
        undo_button.pack(side="right", padx=(0, 8))
        ignore_button = ttk.Button(footer, text=tr("Ignorieren"), command=lambda: toggle_review(True), state="disabled")
        ignore_button.pack(side="right", padx=(0, 8))
        def selection_changed(_):
            state = "normal" if tree.selection() else "disabled"
            open_button.configure(state=state)
            selected = tree.selection()
            checked = bool(selected and self.is_reviewed(paths.get(selected[0], "")))
            ignore_button.configure(state="normal" if selected and not checked else "disabled")
            undo_button.configure(state="normal" if checked else "disabled")
        tree.bind("<<TreeviewSelect>>", selection_changed)
        tree.bind("<Double-1>", open_file)
        render()

    def close_details(self):
        dialog = self.detail_window
        self.detail_window = None
        if dialog is not None and dialog.winfo_exists():
            dialog.destroy()

    def pick(self):
        path = filedialog.askdirectory(parent=self, title=tr("Ordner mit TB2-/TBL-Dateien auswählen"), initialdir=self.folder.get() or None)
        if path and validate_directory(self, path, "last_folder"):
            self.folder.set(normalize_path(path))
            self.entry.remember(path)

    def show_resource_results(self):
        show_resources(self, self.report, self.resource_details)

    def run_scan(self):
        if self.worker is not None:
            self.stop.set()
            self.start.configure(state="disabled", text=tr("Abbruch läuft …"))
            return
        if not self.folder.get().strip() or not Path(self.folder.get()).is_dir():
            messagebox.showerror(tr("Ordner"), tr("Bitte einen gültigen Ordner auswählen."), parent=self)
            return
        if not validate_directory(self, self.folder.get().strip(), "last_folder"):
            return
        root = normalize_path(self.folder.get().strip())
        self.folder.set(root)
        self.entry.remember(root)
        resource_root = None
        if self.resource_enabled.get():
            detected = find_resource_root(root)
            resource_root = self.resource_root.get().strip() or detected
            if not resource_root or not Path(resource_root).is_dir():
                self.pick_resource()
                resource_root = self.resource_root.get().strip()
            if not resource_root or not Path(resource_root).is_dir():
                messagebox.showerror(tr("Ressourcen"), tr("Bitte einen gültigen Signum-Stammordner auswählen."), parent=self)
                return
            self.resource_root.set(normalize_path(str(resource_root)))
        self.resource_details = []
        self.resource_button.configure(state="disabled")
        self.report = None
        self.review_summary.set("")
        self.details = []
        self.close_details()
        self.fingerprints = {}
        self.scan_root = root
        try:
            self.reviews = analyzer_review.load()
        except (OSError, ValueError):
            self.reviews = {}
            messagebox.showwarning(tr("Prüfliste"), tr("Prüfliste konnte nicht geladen werden. Alle Fälle werden als offen angezeigt."), parent=self)
        self.stop.clear()
        self.started_at = perf_counter()
        self.tree.delete(*self.tree.get_children())
        set_widget_state((self.choose, self.entry, self.review_button, self.settings_button), "disabled")
        self.start.configure(text=tr("Abbrechen"))
        self.status_localized.set(lambda: tr("Dateien werden gesucht …"))
        self.bar.configure(value=0, maximum=1)
        def work():
            try:
                def progress(i, total):
                    if i == 1 or i == total or i % 20 == 0:
                        self.events.put(("progress", (i, total)))
                details = []
                fingerprints = {}
                resource_details = []
                unsupported = []
                report = analyze(root, self.stop, progress, details=details, fingerprints=fingerprints,
                                 resource_root=resource_root, resource_details=resource_details,
                                 unsupported_files=unsupported, font_index=load_font_index(load_option("signum_root", "")))
                if unsupported:
                    self.events.put(("unsupported_files", unsupported))
                self.events.put(("done", (report, details, fingerprints, resource_details)))
            except Exception as exc:
                self.events.put(("error", f"{type(exc).__name__}: {exc}"))
        self.worker = Thread(target=work, daemon=True)
        self.worker.start()

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "progress":
                    i, total = value
                    self.bar.configure(maximum=max(total, 1), value=i)
                    self.status_localized.set(lambda i=i, total=total: tr("Analysiere {current} / {total} Dateien").format(current=format_number(i), total=format_number(total)))
                elif kind == "unsupported_files":
                    if not self.closing:
                        self.after_idle(show_unsupported_files, self, value)
                else:
                    self.worker = None
                    if self.closing:
                        self.destroy()
                        return
                    set_widget_state((self.start, self.choose, self.entry, self.settings_button), "normal")
                    self.start.configure(text=tr("Analyse starten"))
                    if kind == "error":
                        self.status_localized.set(lambda: tr("Analyse fehlgeschlagen."))
                        messagebox.showerror(tr("Analyse"), value, parent=self)
                        continue
                    self.report, self.details, self.fingerprints, self.resource_details = value
                    self.resource_button.configure(state="normal" if self.report["resource_checked"] else "disabled")
                    value = self.report
                    totals = value["totals"]
                    self.review_button.configure(state="normal" if self.details else "disabled")
                    state = tr("Fertig") if value["complete"] else tr("Unvollständig / abgebrochen")
                    elapsed = perf_counter() - self.started_at
                    self.status_localized.set(lambda value=value, totals=totals, elapsed=elapsed: tr("{state}: {files} Dateien | {characters} Zeichen | {lines} Zeilen | {errors} Fehler | Dauer: {duration} s").format(
                        state=tr("Fertig") if value["complete"] else tr("Unvollständig / abgebrochen"), files=format_number(totals.get("processed", 0)),
                        characters=format_number(totals.get("characters", 0)),
                        lines=format_number(totals.get("lines", 0)),
                        errors=format_number(sum(value["errors"].values())), duration=format_number(elapsed, 2)))
                    self.render_results()
        except Empty:
            pass
        self.after(100, self.poll)

    def show_info(self):
        dialogs.show_info(self, APP_TITLE, info_text())

    def close(self):
        if self.worker is not None:
            if self.closing or not messagebox.askyesno(tr("Programm beenden"), tr("Analyse abbrechen und Programm beenden?"), parent=self):
                return
            self.closing = True
            self.stop.set()
            self.start.configure(state="disabled", text=tr("Abbruch läuft …"))
            self.status_localized.set(lambda: tr("Analyse wird beendet …"))
        else:
            self.destroy()


if __name__ == "__main__":
    from tb2.i18n import initialize_language
    initialize_language()
    configure_app_identity("Signum.Analyzer")
    from tb2.resource_startup import ensure_signum_root, startup_resources
    if not ensure_signum_root():
        raise SystemExit(0)
    app = App()
    if not startup_resources(app):
        app.destroy()
        raise SystemExit(0)
    app.mainloop()
