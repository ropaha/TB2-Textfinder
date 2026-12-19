#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Signum Textfinder

Durchsucht .TB2-Dateien nach lesbarem Text und bislang beobachteten
SignumNext-Glyphenprofilen mehrerer Formatgenerationen. Treffer werden
als vollständige Dateipfade ausgegeben; interne Offsets bleiben verborgen.
"""
from __future__ import annotations

import os
import queue
import threading
from time import perf_counter
from tb2.directory_validation import validate_directory
from tb2.scanner import discover_files
from tb2.version import APP_VERSION
from tb2.build_identity import window_title
from tb2 import dialogs
from tb2.file_preview import FilePreview
from tb2.settings_dialog import show_settings
from tb2.help_viewer import open_help
from tb2.resource_notice import ResourceNotice
from tb2.formatting import format_number
from tb2.i18n import _ as tr
from tb2.i18n import LanguageBindings, LocalizedText, set_language
from tb2.widget_state import set_widget_state
from tb2.result_rows import configure_result_rows, row_tags
from tb2.folder_combobox import FolderCombobox
from tb2.settings import load_last_folder, load_option, load_export_folder, remember_export_folder
from tb2.unsupported_files import unsupported_file
from tb2.unsupported_dialog import show_unsupported_files
from tb2.structural_search import compile_query, search_bytes
from pathlib import Path
from tb2.window_geometry import remember_window
from tb2.app_identity import configure_app_identity, apply_window_icon
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, font as tkfont

APP_TITLE = "Signum Textfinder"


def info_text():
    return tr(
        "Erkannte JPEG-Daten werden übersprungen. "
        "Datei in der Trefferliste markieren und auf 'Datei öffnen' klicken – "
        "oder den Treffer doppelt anklicken. Die TB2-Datei wird mit dem in Windows "
        "verknüpften Programm geöffnet. Suche in Klartext sowie in untersuchten TB2-Glyphenmustern mehrerer Generationen "
        "(Datensatzabstände 80, 98, 106 und 587 Byte, mit unterschiedlichen Markern). Umlaute und weitere Ein-Byte-Zeichen werden "
        "berücksichtigt. Die Groß-/Kleinschreibung wird standardmäßig ignoriert – auch bei "
        "Umlauten. Die Dateiformate werden weiter untersucht; ein Nichttreffer ist daher "
        "noch kein Beweis, dass der Text fehlt. Die experimentelle Ganzwortsuche "
        "prüft Wortgrenzen in bekannten Datenmustern; bei unbekannten Formaten "
        "kann sie Treffer übersehen. Bindestriche gelten als Wortgrenzen."
    )




class App(tk.Tk):
    def __init__(self):
        configure_app_identity("ropaha.TB2Textfinder")
        super().__init__()
        apply_window_icon(self)
        self.title(window_title(APP_TITLE, APP_VERSION))
        self.minsize(720, 420)
        remember_window(self, "textfinder")
        self.events: queue.Queue = queue.Queue()
        self.scanning = False
        self.cancel_scan_event = threading.Event()
        self.exit_after_scan = False
        self.protocol("WM_DELETE_WINDOW", self.request_exit)
        self.result_paths: list[str] = []
        self.access_issues: list[str] = []
        self.language_bindings = LanguageBindings()
        self._issues_renderer = lambda: None
        self.preview = None
        self._build_ui()
        self.folder_var.trace_add("write", self._update_search_button)
        self._update_search_button()
        self.term_var.trace_add("write", self._update_search_button)
        self.after(100, self._poll_events)

    def _localized(self, widget_type, parent, *, text, **kwargs):
        widget = widget_type(parent, text=text(), **kwargs)
        self.language_bindings.bind(lambda: widget.configure(text=text()))
        return widget

    def _build_ui(self):
        frame = ttk.Frame(self, padding=14)
        frame.pack(fill="both", expand=True)

        self._localized(ttk.Label, frame, text=lambda: tr("Gesuchter Text:")).grid(row=0, column=0, sticky="w")
        self.term_var = tk.StringVar()
        self.term_entry = ttk.Entry(frame, textvariable=self.term_var, width=38)
        self.term_entry.grid(row=0, column=1, sticky="ew", padx=(10, 10))

        self._localized(ttk.Label, frame, text=lambda: tr("Ordner:")).grid(row=1, column=0, sticky="w", pady=(12, 0))
        self.folder_var = tk.StringVar(value=load_last_folder())
        self.folder_entry = FolderCombobox(frame, textvariable=self.folder_var)
        self.folder_entry.grid(
            row=1, column=1, sticky="ew", padx=(10, 10), pady=(12, 0)
        )
        self.folder_button = self._localized(ttk.Button, frame, text=lambda: tr("Signum-TBL-Ordner …"), command=self.choose_folder)
        self.folder_button.grid(
            row=1, column=2, pady=(12, 0)
        )

        self.recursive_var = tk.BooleanVar(value=load_option("recursive", True))
        self.case_var = tk.BooleanVar(value=load_option("case_sensitive", False))
        self.whole_word_var = tk.BooleanVar(value=load_option("whole_word", True))

        actions = ttk.Frame(frame)
        actions.grid(row=4, column=0, columnspan=3, sticky="w", pady=(12, 10))
        self.search_button = ttk.Button(actions, text=tr("Suchen"), command=self.search_or_cancel, state="disabled")
        self.search_button.pack(side="left")
        self.issues_button = ttk.Button(actions, text=tr("Zugriffsprobleme"), command=self.show_access_issues)
        self.open_button = self._localized(ttk.Button,
            actions, text=lambda: tr("Datei öffnen"), command=self.open_selected_file, state="disabled"
        )
        self.open_button.pack(side="left", padx=(8, 0))
        self.preview_button = self._localized(ttk.Button, actions, text=lambda: tr("Vorschau"),
                                              command=self.show_preview, state="disabled")
        self.preview_button.pack(side="left", padx=(8, 0))
        self.copy_button = self._localized(ttk.Button, actions, text=lambda: tr("Pfade kopieren"), command=self.copy_paths, state="disabled")
        self.copy_button.pack(side="left", padx=(8, 0))
        self.save_button = self._localized(ttk.Button, actions, text=lambda: tr("TXT speichern …"), command=self.save_paths, state="disabled")
        self.save_button.pack(side="left", padx=(8, 0))
        self.clear_button = self._localized(ttk.Button, actions, text=lambda: tr("Leeren"), command=self.clear_results, state="disabled")
        self.clear_button.pack(side="left", padx=(8, 0))

        self.progress = ttk.Progressbar(frame, mode="determinate")
        self.progress.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(0, 6))
        self.status_text = LocalizedText(tk.StringVar(), lambda: tr("Bereit. Suchtext und Ordner auswählen."))
        self.status_var = self.status_text.variable
        self.language_bindings.bind(self.status_text.refresh)
        ttk.Label(frame, textvariable=self.status_var).grid(row=6, column=0, columnspan=3, sticky="w", pady=(0, 4))
        self.summary_text = LocalizedText(tk.StringVar(), lambda: tr("Noch keine Suche abgeschlossen."))
        self.summary_var = self.summary_text.variable
        self.language_bindings.bind(self.summary_text.refresh)
        ttk.Label(frame, textvariable=self.summary_var).grid(row=7, column=0, columnspan=3, sticky="w", pady=(0, 8))

        self._localized(ttk.Label, frame, text=lambda: tr("Gefundene Dateien (vollständiger Pfad):")).grid(row=8, column=0, columnspan=3, sticky="w", pady=(4, 4))
        results_frame = ttk.Frame(frame)
        results_frame.grid(row=9, column=0, columnspan=3, sticky="nsew")
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(results_frame, columns=("path",), show="headings")
        configure_result_rows(self.tree)
        self.language_bindings.bind(lambda: self.tree.heading("path", text=tr("Dateipfad")))
        self.language_bindings.refresh()
        self.tree.column("path", width=80, minwidth=80, anchor="w", stretch=False)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll = ttk.Scrollbar(results_frame, orient="vertical", command=self.tree.yview)
        yscroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=yscroll.set)
        xscroll = ttk.Scrollbar(results_frame, orient="horizontal", command=self.tree.xview)
        xscroll.grid(row=1, column=0, sticky="ew")
        self.tree.configure(xscrollcommand=xscroll.set)
        self.tree.after_idle(self._fit_path_column)
        # Doppelklick oder die Schaltfläche öffnen die TB2-Datei mit dem in Windows verknüpften Programm.
        self.tree.bind("<Double-1>", self.open_result_file)
        self.tree.bind("<<TreeviewSelect>>", self._update_open_button_state)

        footer = ttk.Frame(frame)
        footer.grid(row=10, column=0, columnspan=3, sticky="ew", pady=(10, 0))
        self._localized(ttk.Button, footer, text=lambda: tr("Programm beenden"), command=self.request_exit).pack(side="right")
        self.settings_button = self._localized(ttk.Button, footer, text=lambda: tr("Einstellungen"), command=self.open_settings)
        self.settings_button.pack(side="right", padx=(0, 8))
        self._localized(ttk.Button, footer, text=lambda: tr("Info"), command=self.show_info).pack(side="right", padx=(0, 8))
        self._localized(ttk.Button, footer, text=lambda: tr("Hilfe"), command=lambda: open_help(self, "textfinder")).pack(side="left")
        self.bind("<F1>", lambda event: open_help(self, "textfinder"))
        self.resource_notice = ResourceNotice(footer)
        self.language_bindings.bind(self.resource_notice.refresh)

        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(9, weight=1)
        self.term_entry.focus_set()

    def open_settings(self):
        if self.scanning:
            return
        changes = show_settings(self)
        if changes is None:
            return
        self.resource_notice.refresh()
        if "signum_root" in changes:
            self.folder_var.set(load_last_folder())
        self.folder_entry.refresh()
        self.recursive_var.set(load_option("recursive", True))
        self.case_var.set(load_option("case_sensitive", False))
        self.whole_word_var.set(load_option("whole_word", True))
        if "language" in changes:
            set_language(changes["language"])
            self.language_bindings.refresh()
            self._update_search_button()
            if self.access_issues:
                self._issues_renderer()
            for child in self.winfo_children():
                if isinstance(child, tk.Toplevel):
                    child.destroy()

    def show_info(self):
        dialogs.show_info(self, APP_TITLE, info_text())

    def show_access_issues(self):
        dialogs.show_access_issues(self, APP_TITLE, self.access_issues, tr("übersprungene Dateien/Verzeichnisse"))

    def choose_folder(self):
        folder = filedialog.askdirectory(title=tr("Ordner mit TB2-/TBL-Dateien auswählen"), initialdir=self.folder_var.get() or None)
        if folder and validate_directory(self, folder, "last_folder"):
            self.folder_var.set(folder)
            self.folder_entry.remember(folder)

    def _update_search_button(self, *_args):
        """Suche nur mit eingetragenem Ordner starten; Abbruchmodus bewahren."""
        if not self.scanning:
            self.search_button.configure(
                state="normal" if self.folder_var.get().strip() and self.term_var.get().strip() else "disabled",
                text=tr("Suchen"))

    def request_exit(self):
        """Während einer Prüfung Rückfrage stellen und kontrolliert beenden."""
        if not self.scanning:
            self.destroy()
            return
        if self.exit_after_scan:
            return
        if not messagebox.askyesno(
                tr("Programm beenden"),
                tr("Sind Sie sicher, dass Sie die Suche abbrechen und das Programm beenden möchten?"),
                parent=self):
            return
        self.exit_after_scan = True
        self.cancel_scan_event.set()
        self.search_button.configure(state="disabled", text=tr("Abbruch läuft …"))
        self.status_text.set(lambda: tr("Programm wird nach Abbruch der laufenden Arbeit beendet …"))

    def search_or_cancel(self):
        """Start a scan, or request cooperative cancellation."""
        if self.scanning:
            if not self.cancel_scan_event.is_set():
                self.cancel_scan_event.set()
                self.search_button.configure(state="disabled", text=tr("Abbruch läuft …"))
                self.status_text.set(lambda: tr("Abbruch angefordert – laufender Verzeichniszugriff bzw. aktuelle Datei wird abgeschlossen …"))
            return
        self.start_scan()

    def _set_inputs_locked(self, locked):
        set_widget_state((self.term_entry, self.folder_entry, self.folder_button, self.settings_button), "disabled" if locked else "normal")

    def start_scan(self):
        folder_text = self.folder_var.get().strip()
        term = self.term_var.get().strip()
        if not folder_text or not Path(folder_text).is_dir():
            messagebox.showwarning(tr("Ordner fehlt"), tr("Bitte einen gültigen Ordner auswählen."))
            return
        if not validate_directory(self, folder_text, "last_folder"):
            return
        if not term:
            messagebox.showwarning(tr("Suchtext fehlt"), tr("Bitte einen Suchtext eingeben."))
            return
        if self.scanning:
            return
        self.folder_entry.remember(folder_text)
        self.cancel_scan_event.clear()
        self.scanning = True
        self._set_inputs_locked(True)
        self.result_paths = []
        self.access_issues = []
        self.issues_button.pack_forget()
        self.search_button.configure(state="normal", text=tr("Abbrechen"))
        self.clear_button.configure(state="disabled")
        self.copy_button.configure(state="disabled")
        self.open_button.configure(state="disabled")
        self.preview_button.configure(state="disabled")
        if self.preview is not None and self.preview.winfo_exists():
            self.preview.select(None)
        self.save_button.configure(state="disabled")
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._fit_path_column([])
        self.progress.configure(mode="indeterminate", value=0)
        self.progress.start(12)
        self.summary_text.set(lambda: tr("Suche läuft – Ergebnis folgt nach Abschluss oder Abbruch."))
        self.status_text.set(lambda: tr("Durchsuche Verzeichnisstruktur nach TB2-/TBL-Dateien …"))
        threading.Thread(
            target=self._discover_and_scan,
            args=(Path(folder_text), self.recursive_var.get(), term,
                  self.case_var.get(), self.whole_word_var.get()),
            daemon=True,
        ).start()

    def _discover_and_scan(self, root: Path, recursive: bool, term: str,
                           case_sensitive: bool, whole_word: bool):
        skipped = []

        def on_walk_error(exc):
            skipped.append(f"{exc.filename or tr('Unbekannter Ordner')}: {exc}")

        try:
            files, directories_checked = discover_files(
                root, recursive, self.cancel_scan_event, on_walk_error,
                legacy_links=True,
                progress=lambda dirs, total: self.events.put(("discovery", dirs, total)))
            self.events.put(("discovery_done", len(files), directories_checked, skipped))
            if self.cancel_scan_event.is_set() or not files:
                self.events.put(("finished", [], len(files), 0, 0.0, 0,
                                 self.cancel_scan_event.is_set()))
                return
            self._scan_worker(files, term, case_sensitive, whole_word)
        except Exception as exc:
            self.events.put(("worker_error", str(exc)))

    def _scan_worker(self, files: list[Path], term: str, case_sensitive: bool, whole_word: bool):
        regex = compile_query(term, case_sensitive, whole_word)
        found: list[str] = []
        errors = 0
        unsupported = []
        started = perf_counter()
        processed = 0
        for index, path in enumerate(files, start=1):
            if self.cancel_scan_event.is_set():
                break
            try:
                data = path.read_bytes()
                entry = unsupported_file(path, data)
                if entry is not None:
                    unsupported.append(entry)
                hit = search_bytes(data, regex)
                if hit is None:
                    errors += 1
                elif hit:
                    found.append(str(path.resolve()))
            except Exception as exc:
                errors += 1
                self.events.put(("file_error", f"{path}: {type(exc).__name__}: {exc}"))
            processed = index
            self.events.put(("progress", index, len(files), path.name))
        if unsupported:
            self.events.put(("unsupported_files", unsupported))
        self.events.put(("finished", found, len(files), errors, perf_counter() - started,
                         processed, self.cancel_scan_event.is_set()))

    def _poll_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "discovery":
                    _, directories, found = event
                    if not self.cancel_scan_event.is_set():
                        self.status_text.set(lambda: 
                            tr("Durchsuche Verzeichnisse: {directories} Ordner, {found} TB2-/TBL-Datei(en) gefunden …").format(
                                directories=format_number(directories), found=format_number(found)))
                elif event[0] == "discovery_done":
                    _, total, directories, skipped = event
                    self.access_issues = skipped
                    self.progress.stop()
                    self.progress.configure(mode="determinate", maximum=max(total, 1), value=0)
                    if not self.cancel_scan_event.is_set():
                        self.status_text.set(lambda: 
                            tr("Dateisuche abgeschlossen: {directories} Ordner, {total} TB2-/TBL-Datei(en). Suche läuft …").format(
                                directories=format_number(directories), total=format_number(total)))
                elif event[0] == "file_error":
                    self.access_issues.append(event[1])
                elif event[0] == "progress":
                    _, current, total, filename = event
                    self.progress.configure(value=current)
                    if not self.cancel_scan_event.is_set():
                        self.status_text.set(lambda current=current, total=total, filename=filename: tr("Datei {current}/{total}: {filename}").format(current=format_number(current), total=format_number(total), filename=filename))
                elif event[0] == "finished":
                    if self.exit_after_scan:
                        self.destroy()
                        return
                    _, found, total, errors, seconds, processed, cancelled = event
                    self.progress.stop()
                    self.result_paths = found
                    for index, path in enumerate(found):
                        self.tree.insert("", "end", values=(path,), tags=row_tags(index))
                    self._fit_path_column(found)
                    self.scanning = False
                    self._set_inputs_locked(False)
                    self._update_search_button()
                    self.clear_button.configure(state="normal" if found else "disabled")
                    state = "normal" if found else "disabled"
                    self.copy_button.configure(state=state)
                    self.save_button.configure(state=state)
                    # Die Datei-Öffnen-Schaltfläche wird erst nach Auswahl eines Treffers aktiviert.
                    self.open_button.configure(state="disabled")
                    def render_summary(found=found, total=total, errors=errors,
                                       seconds=seconds, processed=processed, cancelled=cancelled):
                        if cancelled:
                            msg = tr("Abgebrochen: {processed}/{total} Dateien geprüft, {found} Treffer – {seconds} s.").format(
                                processed=format_number(processed), total=format_number(total),
                                found=format_number(len(found)), seconds=format_number(seconds, 2))
                        else:
                            msg = tr("Fertig: {found} Treffer in {total} Datei(en) – {seconds} s.").format(
                                found=format_number(len(found)), total=format_number(total), seconds=format_number(seconds, 2))
                        if errors:
                            msg += tr(" {errors} Datei(en) konnten nicht verarbeitet werden.").format(errors=format_number(errors))
                        return msg
                    self.summary_text.set(render_summary)
                    self.status_text.set(lambda cancelled=cancelled: tr("Suche abgebrochen.") if cancelled else tr("Suche abgeschlossen."))
                    if not cancelled and not total:
                        self.status_text.set(lambda: tr("Keine TB2-/TBL-Dateien gefunden."))
                    if self.access_issues:
                        self._issues_renderer = lambda: self.issues_button.configure(
                            text=tr("Zugriffsprobleme ({count})").format(count=format_number(len(self.access_issues))))
                        self._issues_renderer()
                        self.issues_button.pack(side="left", padx=(8, 0), after=self.search_button)
                elif event[0] == "unsupported_files":
                    if not self.exit_after_scan:
                        self.after_idle(show_unsupported_files, self, event[1])
                elif event[0] == "worker_error":
                    if self.exit_after_scan:
                        self.destroy()
                        return
                    self.progress.stop()
                    self.scanning = False
                    self._set_inputs_locked(False)
                    self._update_search_button()
                    self.status_text.set(lambda: tr("Suche fehlgeschlagen."))
                    self.summary_text.set(lambda: tr("Keine Ergebnisse – Suche fehlgeschlagen."))
                    messagebox.showerror(tr("Suche fehlgeschlagen"), event[1])
        except queue.Empty:
            pass
        self.after(100, self._poll_events)

    def _fit_path_column(self, paths=None):
        """Spaltenbreite an den längsten sichtbaren Dateipfad anpassen."""
        if paths is None:
            paths = self.result_paths
        style = ttk.Style(self)
        font_name = style.lookup("Treeview", "font") or "TkDefaultFont"
        font = tkfont.nametofont(font_name) if font_name in tkfont.names(self) else tkfont.nametofont("TkDefaultFont")
        heading_width = font.measure(tr("Dateipfad")) + 32
        content_width = max((font.measure(path) for path in paths), default=0) + 24
        # Feste Spaltenbreite: manuelle Änderungen bleiben erhalten;
        # lange Pfade können horizontal gescrollt werden.
        self.tree.column("path", width=max(heading_width, content_width, 80))

    def _update_open_button_state(self, _event=None):
        """Enable 'Datei öffnen' only when one result is selected."""
        selected = self.tree.selection()
        state = "normal" if len(selected) == 1 and not self.scanning else "disabled"
        self.open_button.configure(state=state)
        self.preview_button.configure(state=state)
        if self.preview is not None and self.preview.winfo_exists():
            self.preview.select(self.selected_path())

    def selected_path(self):
        selected = self.tree.selection()
        if self.scanning or len(selected) != 1:
            return None
        values = self.tree.item(selected[0], "values")
        return str(values[0]) if values else None

    def show_preview(self):
        path = self.selected_path()
        if path is None:
            return
        if self.preview is None or not self.preview.winfo_exists():
            self.preview = FilePreview(self, self._open_file_path)
        self.preview.select(path)
        self.preview.lift()

    def open_selected_file(self):
        """Open the selected result using the Windows file association."""
        selected = self.tree.selection()
        if len(selected) != 1:
            messagebox.showinfo(
                tr("Datei auswählen"),
                tr("Bitte zuerst eine Datei in der Trefferliste markieren."),
            )
            return

        values = self.tree.item(selected[0], "values")
        if values:
            self._open_file_path(str(values[0]))

    def open_result_file(self, event):
        """Open the double-clicked result using Windows file associations."""
        row_id = self.tree.identify_row(event.y)
        if not row_id:
            return

        values = self.tree.item(row_id, "values")
        if values:
            self._open_file_path(str(values[0]))

    def _open_file_path(self, file_path: str):
        """Open a TB2 file through the normal Windows file association."""
        if not Path(file_path).is_file():
            messagebox.showerror(
                tr("Datei nicht gefunden"),
                tr("Die gefundene Datei ist nicht mehr vorhanden oder nicht erreichbar:\n\n{path}").format(path=file_path),
            )
            return

        try:
            if not hasattr(os, "startfile"):
                messagebox.showerror(
                    tr("Nur unter Windows verfügbar"),
                    tr("Das Öffnen über die Dateizuordnung ist nur unter Windows verfügbar."),
                )
                return
            # os.startfile nutzt die Windows-Dateizuordnung, genau wie ein Doppelklick
            # auf die Datei im Explorer.
            os.startfile(file_path)
            self.status_text.set(lambda: tr("Datei geöffnet: {path}").format(path=file_path))
        except OSError as exc:
            messagebox.showerror(
                tr("Datei konnte nicht geöffnet werden"),
                tr("Windows konnte für diese TB2-Datei keine passende Anwendung starten. "
                   "Prüfe bitte die Dateizuordnung.\n\nDatei: {path}\n\nFehler: {error}").format(path=file_path, error=exc),
            )

    def copy_paths(self):
        if not self.result_paths:
            return
        self.clipboard_clear()
        self.clipboard_append("\n".join(self.result_paths))
        self.status_text.set(lambda: tr("{count} Pfad/Pfade in die Zwischenablage kopiert.").format(count=format_number(len(self.result_paths))))

    def save_paths(self):
        if not self.result_paths:
            return
        destination = filedialog.asksaveasfilename(
            title=tr("Trefferpfade speichern"),
            defaultextension=".txt",
            filetypes=[(tr("Textdatei"), "*.txt"), (tr("Alle Dateien"), "*.*")],
            initialfile="TB2_Treffer.txt",
            initialdir=load_export_folder() or None,
        )
        if not destination:
            return
        try:
            Path(destination).write_text("\n".join(self.result_paths) + "\n", encoding="utf-8")
        except OSError as exc:
            messagebox.showerror(tr("Speichern fehlgeschlagen"), str(exc))
            return
        remember_export_folder(Path(destination).resolve().parent)
        self.status_text.set(lambda: tr("Pfadliste gespeichert: {path}").format(path=destination))

    def clear_results(self):
        if self.scanning:
            return
        self.result_paths = []
        self.access_issues = []
        self.issues_button.pack_forget()
        self.clear_button.configure(state="disabled")
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.copy_button.configure(state="disabled")
        self.open_button.configure(state="disabled")
        self.save_button.configure(state="disabled")
        self._fit_path_column([])
        self.status_text.set(lambda: tr("Ergebnisliste geleert."))
        self.summary_text.set(lambda: tr("Noch keine Suche abgeschlossen."))


if __name__ == "__main__":
    from tb2.i18n import initialize_language
    initialize_language()
    from tb2.resource_startup import ensure_signum_root, startup_resources
    if not ensure_signum_root():
        raise SystemExit(0)
    app = App()
    if not startup_resources(app):
        app.destroy()
        raise SystemExit(0)
    app.mainloop()