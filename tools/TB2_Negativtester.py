#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TB2-Negativtester: prüft Dateien auf bislang bekannte TB2-Textmuster."""
from __future__ import annotations

import os
import sys
import queue
import threading
import traceback
from time import perf_counter
import zipfile
import hashlib
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tb2.metadata import extract_metadata
from tb2.resource_catalog import load_catalog, save_catalog
from tb2.resource_catalog_dialog import show_resource_catalog
from tb2.resource_validation import ResourceIndex
from tb2.font_repair import font_candidates, repair_target, copy_font, grouped_font_candidates
from tb2.scanner import discover_files
from tb2.directory_validation import validate_directory
from tb2.version import APP_VERSION
from tb2.build_identity import window_title
from tb2 import dialogs
from tb2.formatting import format_number
from tb2.i18n import _ as tr
from tb2.i18n import LanguageBindings, LocalizedText, set_language
from tb2.settings_dialog import show_settings
from tb2.result_rows import configure_result_rows, row_tags
from tb2 import ignore as tb2_ignore
from tb2.settings import load_last_folder, remember_last_folder, load_option, bind_option, load_export_folder, remember_export_folder
from tb2.glyphs import PROFILES, find_all, has_glyph_80_marker_80_pattern, has_glyph_80_marker_81_pattern, has_glyph_587_variable_pattern, has_glyph_80_marker_82_pattern, has_glyph_98_variable_pattern, has_glyph_106_variable_pattern
from tb2.counter import counter_lines, SPACE_CODE
from tb2.window_position import center_window
from tb2.app_identity import configure_app_identity, apply_window_icon
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, font as tkfont


MIN_CHARACTERS = 3
def info_text():
    return tr("Schnell überspringt erkannte JPEG-Daten und kann Textmuster übersehen. Vollständig prüft alle Bytes. "
             "Erkannt: mindestens 3 zusammenhängende Zeichen im bekannten TB2-Muster. "
             "Fragment: 2 Zeichen in passender Struktur – könnte Text enthalten, muss analysiert werden. "
             "Ohne Treffer: enthält vermutlich keinen Text. Dies ist keine sichere Aussage; "
             "unbekannte Kodierungen können übersehen werden. Leer und Fehler werden separat gemeldet.")

_find_all = find_all


def _printable_codes() -> set[int]:
    result: set[int] = set()
    for encoding in ("cp850", "cp437", "cp1252", "latin-1"):
        for value in range(256):
            try:
                char = bytes([value]).decode(encoding)
            except UnicodeDecodeError:
                continue
            if char.isprintable() or char.isspace():
                result.add(value)
    return result


PRINTABLE_CODES = _printable_codes()


def has_known_glyph_pattern(data: bytes, minimum: int = MIN_CHARACTERS) -> bool:
    """Mindestens N Zeichen müssen im bekannten Markerabstand aufeinanderfolgen."""
    if not data or minimum < 1:
        return False
    for _name, marker, strides in PROFILES:
        marker_length = len(marker)
        for stride in strides:
            offsets = (1, 7) if stride == 0x50 and marker == b"\x81\x00\x00" else ((7,) if stride == 0x62 else (1,))
            for marker_offset in offsets:
                for marker_pos in _find_all(data, marker):
                    first_char_pos = marker_pos - marker_offset
                    if first_char_pos < 0 or data[first_char_pos] not in PRINTABLE_CODES:
                        continue
                    matched = True
                    for index in range(1, minimum):
                        char_pos = first_char_pos + index * stride
                        next_marker_pos = char_pos + marker_offset
                        if (char_pos >= len(data)
                                or data[char_pos] not in PRINTABLE_CODES
                                or data[next_marker_pos:next_marker_pos + marker_length] != marker):
                            matched = False
                            break
                    if matched:
                        return True
    return (has_glyph_80_marker_81_pattern(data, minimum)
            or has_glyph_587_variable_pattern(data, minimum)
            or has_glyph_80_marker_80_pattern(data, minimum)
            or has_glyph_80_marker_82_pattern(data, minimum)
            or has_glyph_98_variable_pattern(data, minimum)
            or has_glyph_106_variable_pattern(data, minimum))


COUNTER_REVIEW = {"Prüfen", "Unbekanntes Schriftformat", "Unbekannte Struktur"}

def counter_warning_category(warnings):
    if any("unbekannte struktur" in w.casefold() for w in warnings):
        return "Unbekannte Struktur"
    if any(w.startswith("Kein bekanntes Schriftformat gefunden:") for w in warnings):
        return "Unbekanntes Schriftformat"
    return "Prüfen"


def inspect_counter_file(path: Path, search_mode: str = "full") -> tuple[str, str]:
    """Separate Counter-Diagnose; keine Aussage über garantierte Vollständigkeit."""
    try:
        data = path.read_bytes()
    except OSError as exc:
        return "Fehler", str(exc)
    if not data:
        return "Leer", "Datei enthält 0 Bytes"
    from tb2.muster import historical_resource_document
    resources = historical_resource_document(data)
    if resources is not None:
        detail = ", ".join(f"{resources.count(kind)} {kind}"
                           for kind in ("STN", "ORN", "BAU") if kind in resources)
        return "Kein Text erkannt", f"Historisches Ressourcendokument: {detail}; keine Schriftobjekte."
    lines, warnings = counter_lines(data, search_mode)
    count = sum(sum(code != SPACE_CODE for code in glyphs) for _, glyphs in lines)
    if warnings:
        return counter_warning_category(warnings), f"{format_number(len(lines), language='de')} Zeile(n), {format_number(count, language='de')} Zeichen; " + "; ".join(warnings[:3])
    if lines:
        return "Erkannt", f"{format_number(len(lines), language='de')} Zeile(n), {format_number(count, language='de')} Zeichen (Vollständigkeit nicht garantiert)"
    if has_pattern_in_mode(data, search_mode, minimum=2):
        return "Prüfen", "Bekannte Textmuster, aber keine zählbaren Textzeilen"
    return "Kein Text erkannt", "Keine bekannten Textmuster; Textfreiheit nicht bewiesen"


def has_pattern_in_mode(data, search_mode, minimum=MIN_CHARACTERS):
    if search_mode != "fast":
        return has_known_glyph_pattern(data, minimum)
    from tb2.jpeg_fast import jpeg_ranges
    previous = 0
    for start, end in jpeg_ranges(data):
        if start > previous and has_known_glyph_pattern(data[previous:start], minimum):
            return True
        previous = end
    return previous < len(data) and has_known_glyph_pattern(data[previous:], minimum)


def inspect_file(path: Path, search_mode: str = "full") -> tuple[str, str]:
    try:
        data = path.read_bytes()
    except OSError as exc:
        return "Fehler", str(exc)
    if not data:
        return "Leer", "Datei enthält 0 Bytes"
    if has_pattern_in_mode(data, search_mode):
        return "Erkannt", "Bekanntes Muster (mindestens 3 Zeichen)"
    if has_pattern_in_mode(data, search_mode, minimum=2):
        return "Fragment", "Könnte Text enthalten, muss analysiert werden"
    return "Vermutlich kein Text", "Enthält vermutlich keinen Text"


def category_label(value):
    labels = {
        "Erkannt": tr("Erkannt"),
        "Fehler": tr("Fehler"),
        "Leer": tr("Leer"),
        "Fragment": tr("Fragment"),
        "Vermutlich kein Text": tr("Vermutlich kein Text"),
        "Prüfen": tr("Prüfen"),
        "Unbekanntes Schriftformat": tr("Unbekanntes Schriftformat"),
        "Unbekannte Struktur": tr("Unbekannte Struktur"),
        "Kein Text erkannt": tr("Kein Text erkannt"),
    }
    return labels.get(value, value)


def filter_label(value):
    labels = {
        "Alle auffälligen Dateien": tr("Alle auffälligen Dateien"),
        "Könnte Text enthalten, muss analysiert werden": tr("Könnte Text enthalten, muss analysiert werden"),
        "Enthält vermutlich keinen Text": tr("Enthält vermutlich keinen Text"),
        "Lesefehler / Leere Dateien": tr("Lesefehler / Leere Dateien"),
        "Ignoriert": tr("Ignoriert"),
        "Prüfen (Textcounter)": tr("Prüfen (Textcounter)"),
        "Unbekanntes Schriftformat (Textcounter)": tr("Unbekanntes Schriftformat (Textcounter)"),
        "Unbekannte Struktur (Textcounter)": tr("Unbekannte Struktur (Textcounter)"),
        "Kein Text erkannt": tr("Kein Text erkannt"),
        "Textfinder-Prüfung": tr("Textfinder-Prüfung"),
        "Textcounter-Prüfung": tr("Textcounter-Prüfung"),
        "Alle Versionen": tr("Alle Versionen"),
        "Alle Ressourcen": tr("Alle Ressourcen"),
        "Schrift nicht im Katalog": tr("Schrift nicht im Katalog"),
        "Schrift mehrdeutig": tr("Schrift mehrdeutig"),
        "Nicht im Katalog": tr("Nicht im Katalog"),
        "Mehrdeutig": tr("Mehrdeutig"),
        "Gefunden": tr("Gefunden"),
        "Nicht bestimmbar": tr("Nicht bestimmbar"),
    }
    return labels.get(value, value)


MODE_KEYS = ("Textfinder-Prüfung", "Textcounter-Prüfung")
RESOURCE_FILTER_KEYS = ("Alle Ressourcen", "Schrift nicht im Katalog", "Schrift mehrdeutig", "Nicht im Katalog", "Mehrdeutig", "Gefunden", "Nicht bestimmbar")


class App(tk.Tk):
    def _localized(self, widget_type, parent, *, text, **kwargs):
        widget = widget_type(parent, text=text(), **kwargs)
        self.language_bindings.bind(lambda: widget.configure(text=text()))
        return widget

    def open_settings(self):
        if self.scanning or self.exporting:
            return
        changes = show_settings(self)
        if changes is None:
            return
        if "last_folder" in changes:
            self.folder_var.set(changes["last_folder"])
        language_changed = "language" in changes
        mode_index = self.mode_box.current()
        filter_index = self.filter_box.current()
        resource_index = self.resource_filter.current()
        version_index = self.version_filter.current()
        if language_changed:
            set_language(changes["language"])
            self.language_bindings.refresh()
            for child in self.winfo_children():
                if isinstance(child, tk.Toplevel):
                    child.destroy()
        self.recursive_var.set(load_option("recursive", True))
        self.search_mode_var.set(load_option("search_mode", "fast"))
        if language_changed:
            self.mode_box.configure(values=tuple(map(filter_label, MODE_KEYS)))
            self.mode_box.current(max(0, mode_index))
            self.filter_box.configure(values=tuple(map(filter_label, self.filter_options)))
            self.filter_box.current(max(0, filter_index))
            self.resource_filter.configure(values=tuple(map(filter_label, RESOURCE_FILTER_KEYS)))
            self.resource_filter.current(max(0, resource_index))
            versions = list(self.version_filter.cget("values"))
            if versions:
                versions[0] = filter_label("Alle Versionen")
                self.version_filter.configure(values=versions)
                self.version_filter.current(max(0, version_index))
            self._refresh_scan_summary()
            self.apply_filter()

    def __init__(self):
        configure_app_identity("ropaha.TB2Negativtester")
        super().__init__()
        self.language_bindings = LanguageBindings()
        apply_window_icon(self)
        self.title(window_title("TB2-Negativtester", APP_VERSION))
        center_window(self, 900, 560)
        self.minsize(800, 480)
        self.events: queue.Queue = queue.Queue()
        self.scanning = False
        self.exporting = False
        self.cancel_scan_event = threading.Event()
        self.exit_after_scan = False
        self.protocol("WM_DELETE_WINDOW", self.request_exit)
        self.rows: list[tuple[str, str, str]] = []
        self.ignored_paths: set[str] = set()
        self.metadata = {}
        self.resource_results = {}
        self.filter_var = tk.StringVar(value=filter_label("Alle auffälligen Dateien"))
        self.filter_options = {
            "Alle auffälligen Dateien": None,
            "Könnte Text enthalten, muss analysiert werden": {"Fragment"},
            "Enthält vermutlich keinen Text": {"Vermutlich kein Text"},
            "Lesefehler / Leere Dateien": {"Fehler", "Leer"},
            "Ignoriert": {"Ignoriert"},
        }
        self.scan_summary = ""
        self.scan_totals = None
        self.access_issues = []
        self._build_ui()
        self.folder_var.trace_add("write", self._update_scan_button)
        self._update_scan_button()
        self.after(100, self._poll_events)

    def _build_ui(self):
        frame = ttk.Frame(self, padding=14)
        frame.pack(fill="both", expand=True)
        self._localized(ttk.Label, frame, text=lambda: tr("Zu prüfender Ordner:")).grid(row=0, column=0, sticky="w")
        self.folder_var = tk.StringVar(value=load_last_folder())
        self.folder_entry = ttk.Entry(frame, textvariable=self.folder_var)
        self.folder_entry.grid(row=0, column=1, sticky="ew", padx=10)
        self.folder_button = self._localized(ttk.Button, frame, text=lambda: tr("Signum-TBL-Ordner …"), command=self.choose_folder)
        self.folder_button.grid(row=0, column=2)
        self.mode_var = tk.StringVar(value=filter_label(MODE_KEYS[0]))
        self._localized(ttk.Label, frame, text=lambda: tr("Prüfmodus:")).grid(row=1, column=0, sticky="w")
        self.mode_box = ttk.Combobox(frame, textvariable=self.mode_var,
                                     state="readonly", width=27,
                                     values=tuple(map(filter_label, MODE_KEYS)))
        self.mode_box.grid(row=1, column=1, sticky="w", padx=10)
        self.recursive_var = tk.BooleanVar(value=load_option("recursive", True))
        bind_option(self.recursive_var, "recursive")
        self.search_mode_var = tk.StringVar(value=load_option("search_mode", "fast"))
        bind_option(self.search_mode_var, "search_mode")
        self._localized(ttk.Label, frame, text=lambda: tr("Suchmodus:")).grid(row=2, column=0, sticky="w")
        mode_options = ttk.Frame(frame)
        mode_options.grid(row=2, column=1, columnspan=2, sticky="w", padx=10, pady=(6, 2))
        self.fast_radio = self._localized(ttk.Radiobutton, mode_options, text=lambda: tr("Schnell (JPEG überspringen)"), variable=self.search_mode_var, value="fast")
        self.fast_radio.pack(side="left", padx=(0, 14))
        self.full_radio = self._localized(ttk.Radiobutton, mode_options, text=lambda: tr("Vollständig (alle Bytes)"), variable=self.search_mode_var, value="full")
        self.full_radio.pack(side="left")
        actions = ttk.Frame(frame)
        actions.grid(row=3, column=0, columnspan=3, sticky="w", pady=(12, 10))
        self.scan_button = self._localized(ttk.Button, actions, text=lambda: tr("Ordner prüfen"), command=self.scan_or_cancel, state="disabled")
        self.scan_button.pack(side="left")
        self.issues_button = self._localized(ttk.Button,
            actions, text=lambda: tr("Zugriffsprobleme"), command=self.show_access_issues)
        # Erst nach einer Prüfung mit Zugriffsproblemen sichtbar.
        self.open_button = self._localized(ttk.Button, actions, text=lambda: tr("Datei öffnen"), command=self.open_selected, state="disabled")
        self.open_button.pack(side="left", padx=(8, 0))
        self.ignore_button = self._localized(ttk.Button, actions, text=lambda: tr("Ignorieren"), command=self.toggle_ignore, state="disabled")
        self.ignore_button.pack(side="left", padx=(8, 0))
        self.copy_button = self._localized(ttk.Button, actions, text=lambda: tr("Pfade kopieren"), command=self.copy_paths, state="disabled")
        self.copy_button.pack(side="left", padx=(8, 0))
        self.copy_row_button = self._localized(ttk.Button, actions, text=lambda: tr("Zeile kopieren"), command=self.copy_selected_rows, state="disabled")
        self.copy_row_button.pack(side="left", padx=(8, 0))
        self.save_button = self._localized(ttk.Button, actions, text=lambda: tr("TXT und ZIP speichern …"), command=self.save_report, state="disabled")
        self.save_button.pack(side="left", padx=(8, 0))
        self.clear_button = self._localized(ttk.Button, actions, text=lambda: tr("Leeren"), command=self.clear, state="disabled")
        self.clear_button.pack(side="left", padx=(8, 0))
        self.progress = ttk.Progressbar(frame, mode="determinate")
        self.progress.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(0, 7))
        self.status_var_localized = LocalizedText(tk.StringVar(), lambda: tr("Bereit. Ordner auswählen und Prüfung starten."))
        self.status_var = self.status_var_localized.variable
        self.language_bindings.bind(self.status_var_localized.refresh)
        status_frame = ttk.Frame(frame)
        status_frame.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(0, 8))
        status_label = ttk.Label(status_frame, textvariable=self.status_var, justify="left", anchor="w")
        status_label.pack(fill="x", expand=True)
        status_frame.bind("<Configure>", lambda event: status_label.configure(wraplength=max(100, event.width - 8)))

        filters = ttk.Frame(frame)
        filters.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(3, 7))
        self._localized(ttk.Label, filters, text=lambda: tr("Trefferliste filtern:")).pack(side="left", padx=(0, 9))
        self.filter_box = ttk.Combobox(filters, textvariable=self.filter_var, state="disabled",
                                       values=tuple(map(filter_label, self.filter_options)), width=42)
        self.filter_box.pack(side="left")
        self.version_filter = ttk.Combobox(filters, state="disabled", width=16, values=(filter_label("Alle Versionen"),))
        self.version_filter.current(0)
        self.version_filter.pack(side="left", padx=(8, 0))
        self.version_filter.bind("<<ComboboxSelected>>", self.apply_filter)
        self.resource_filter = ttk.Combobox(filters, state="disabled", width=22, values=tuple(map(filter_label, RESOURCE_FILTER_KEYS)))
        self.resource_filter.current(0)
        self.resource_filter.pack(side="left", padx=(8, 0))
        self.resource_filter.bind("<<ComboboxSelected>>", self.apply_filter)
        self.mode_box.bind("<<ComboboxSelected>>", self._on_mode_change)
        self.filter_box.bind("<<ComboboxSelected>>", self.apply_filter)
        self.visible_count_var_localized = LocalizedText(tk.StringVar(), lambda: tr("Noch keine Ergebnisse"))
        self.visible_count_var = self.visible_count_var_localized.variable
        self.language_bindings.bind(self.visible_count_var_localized.refresh)
        ttk.Label(filters, textvariable=self.visible_count_var).pack(side="left", padx=(14, 0))
        results_frame = ttk.Frame(frame)
        results_frame.grid(row=7, column=0, columnspan=3, sticky="nsew")
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(results_frame, columns=("category", "path", "detail", "file_version", "exe_version", "resources"), show="headings")
        configure_result_rows(self.tree)
        self.tree.heading("category", text=tr("Status"))
        self.language_bindings.bind(lambda: self.tree.heading("category", text=tr("Status")))
        self.tree.heading("path", text=tr("Dateipfad"))
        self.language_bindings.bind(lambda: self.tree.heading("path", text=tr("Dateipfad")))
        self.tree.heading("detail", text=tr("Hinweis"))
        self.language_bindings.bind(lambda: self.tree.heading("detail", text=tr("Hinweis")))
        for column, title in (("file_version", lambda: tr("Dateiversion")), ("exe_version", lambda: tr("Programmversion"))):
            self.tree.heading(column, text=title())
            self.language_bindings.bind(lambda column=column, title=title: self.tree.heading(column, text=title()))
            self.tree.column(column, width=120, stretch=False)
        self.tree.heading("resources", text=tr("Ressourcenstatus"))
        self.language_bindings.bind(lambda: self.tree.heading("resources", text=tr("Ressourcenstatus")))
        self.tree.column("resources", width=260, stretch=False)
        self.tree.column("category", width=150, minwidth=120, stretch=False, anchor="w")
        self.tree.column("path", width=100, minwidth=100, stretch=False, anchor="w")
        self.tree.column("detail", width=190, minwidth=130, stretch=False, anchor="w")
        self.tree.tag_configure("ignored", foreground="#777777")
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll = ttk.Scrollbar(results_frame, orient="vertical", command=self.tree.yview)
        yscroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=yscroll.set)
        xscroll = ttk.Scrollbar(results_frame, orient="horizontal", command=self.tree.xview)
        xscroll.grid(row=1, column=0, sticky="ew")
        self.tree.configure(xscrollcommand=xscroll.set)
        self.tree.after_idle(self._fit_result_columns)
        self.tree.bind("<Double-1>", self.open_result)
        self.tree.bind("<<TreeviewSelect>>", self.update_buttons)
        self.tree.bind("<Control-c>", self.copy_selected_rows)

        footer = ttk.Frame(frame)
        footer.grid(row=8, column=0, columnspan=3, sticky="ew", pady=(10, 0))
        self._localized(ttk.Button, footer, text=lambda: tr("Programm beenden"), command=self.request_exit).pack(side="right")
        self.settings_button = self._localized(ttk.Button, footer, text=lambda: tr("Einstellungen"), command=self.open_settings)
        self.settings_button.pack(side="right", padx=(0, 8))
        self._localized(ttk.Button, footer, text=lambda: tr("Info"), command=self.show_info).pack(side="right", padx=(0, 8))

        self.resource_button = self._localized(ttk.Button, footer, text=lambda: tr("Ressourcen"), command=lambda: show_resource_catalog(self))
        self.resource_button.pack(side="right", padx=(0, 8))
        self.repair_button = self._localized(ttk.Button, footer, text=lambda: tr("Schrifthilfe"), command=self.show_font_repair)
        self.repair_button.pack(side="right", padx=(0, 8))
        self.selected_repair_button = self._localized(ttk.Button, footer, text=lambda: tr("Schrift reparieren …"), command=self.repair_selected_file, state="disabled")
        self.selected_repair_button.pack(side="left")
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(7, weight=1)

    def _on_mode_change(self, *_args):
        if self.scanning or self.exporting:
            return
        counter = MODE_KEYS[max(0, self.mode_box.current())] == "Textcounter-Prüfung"
        self.filter_options = (
            {"Alle auffälligen Dateien": None,
             "Prüfen (Textcounter)": COUNTER_REVIEW,
             "Unbekanntes Schriftformat (Textcounter)": {"Unbekanntes Schriftformat"},
             "Unbekannte Struktur (Textcounter)": {"Unbekannte Struktur"},
             "Kein Text erkannt": {"Kein Text erkannt"},
             "Lesefehler / Leere Dateien": {"Fehler", "Leer"},
             "Ignoriert": {"Ignoriert"}}
            if counter else
            {"Alle auffälligen Dateien": None,
             "Könnte Text enthalten, muss analysiert werden": {"Fragment"},
             "Enthält vermutlich keinen Text": {"Vermutlich kein Text"},
             "Lesefehler / Leere Dateien": {"Fehler", "Leer"},
             "Ignoriert": {"Ignoriert"}}
        )
        self.filter_box.configure(values=tuple(map(filter_label, self.filter_options)))
        self.filter_box.current(0)
        self.rows = []
        self.metadata = {}
        self.resource_results = {}
        self.version_filter.current(0)
        self.resource_filter.current(0)
        self.scan_totals = None
        self.scan_summary = ""
        self.apply_filter()
        self.status_var_localized.set(lambda: tr("Prüfmodus gewechselt. Bitte Ordner erneut prüfen."))

    def show_info(self):
        dialogs.show_info(self, "TB2-Negativtester", info_text())

    def show_access_issues(self):
        dialogs.show_access_issues(self, "TB2-Negativtester", self.access_issues, tr("übersprungene Verzeichnisse/Listen"))

    def choose_folder(self):
        folder = filedialog.askdirectory(title=tr("Ordner mit TB2-/TBL-Dateien auswählen"), initialdir=self.folder_var.get() or None)
        if folder and validate_directory(self, folder, "last_folder"):
            self.folder_var.set(folder)
            remember_last_folder(folder)

    def _update_scan_button(self, *_args):
        """Ordner prüfen anbieten oder laufende Prüfung abbrechbar halten."""
        if self.scanning or self.exporting:
            if self.exporting:
                self.scan_button.configure(state="disabled")
                return
            if self.cancel_scan_event.is_set():
                self.scan_button.configure(state="disabled", text=tr("Abbruch läuft …"))
            else:
                self.scan_button.configure(state="normal", text=tr("Prüfung abbrechen"))
        else:
            self.scan_button.configure(
                state="normal" if self.folder_var.get().strip() else "disabled",
                text=tr("Ordner prüfen"))

    def request_exit(self):
        """Während einer Prüfung Rückfrage stellen und kontrolliert beenden."""
        if self.exporting:
            messagebox.showinfo(tr("Export läuft"), tr("Bitte warten, bis TXT und ZIP gespeichert sind."))
            return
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
        self._update_scan_button()
        self.status_var_localized.set(lambda: tr("Programm wird nach Abbruch der laufenden Arbeit beendet …"))

    def scan_or_cancel(self):
        """Prüfung starten oder kooperativen Abbruch anfordern."""
        if self.scanning:
            if not self.cancel_scan_event.is_set():
                self.cancel_scan_event.set()
                self._update_scan_button()
                self.status_var_localized.set(lambda: tr("Abbruch angefordert – laufender Verzeichniszugriff bzw. aktuelle Datei wird abgeschlossen …"))
            return
        self.start_scan()

    def _set_inputs_locked(self, locked):
        for widget in (self.folder_entry, self.folder_button, self.settings_button, self.fast_radio, self.full_radio):
            widget.configure(state="disabled" if locked else "normal")
        self.resource_button.configure(state="disabled" if locked else "normal")
        self.repair_button.configure(state="disabled" if locked else "normal")
        if locked:
            self.selected_repair_button.configure(state="disabled")
        self.mode_box.configure(state="disabled" if locked else "readonly")
        self.filter_box.configure(state="disabled" if locked or not self.rows else "readonly")

    def start_scan(self):
        folder_text = self.folder_var.get().strip()
        if not folder_text or not Path(folder_text).is_dir():
            messagebox.showwarning(tr("Ordner fehlt"), tr("Bitte einen gültigen Ordner auswählen."))
            return
        if not validate_directory(self, folder_text, "last_folder"):
            return
        if self.scanning:
            return
        remember_last_folder(folder_text)
        self.scan_root = Path(folder_text).resolve()
        self.cancel_scan_event.clear()
        self.scan_started_at = perf_counter()
        self.scanning = True
        self._set_inputs_locked(True)
        self.rows = []
        self.metadata = {}
        self.resource_results = {}
        self.version_filter.current(0)
        self.ignored_paths = set()
        self.scan_summary = ""
        self.scan_totals = None
        self.scan_search_mode = self.search_mode_var.get()
        self.access_issues = []
        self.issues_button.pack_forget()
        self.clear_button.configure(state="disabled")
        self.apply_filter()
        self._update_scan_button()
        self.copy_button.configure(state="disabled")
        self.copy_row_button.configure(state="disabled")
        self.save_button.configure(state="disabled")
        self.open_button.configure(state="disabled")
        self.ignore_button.configure(state="disabled")
        self.progress.configure(mode="indeterminate", value=0)
        self.progress.start(12)
        self.status_var_localized.set(lambda: tr("Durchsuche Verzeichnisstruktur nach TB2-/TBL-Dateien …"))
        threading.Thread(target=self._worker, args=(Path(folder_text), self.recursive_var.get(),
                                                    MODE_KEYS[max(0, self.mode_box.current())], self.search_mode_var.get()),
                         daemon=True).start()

    def _worker(self, root: Path, recursive: bool, mode: str, search_mode: str):
        """Dateisuche, Ignorierlisten und Prüfung vollständig außerhalb der GUI."""
        ignored = set()
        skipped = []

        def on_walk_error(exc):
            skipped.append(f"{exc.filename or 'Unbekannter Ordner'}: {exc}")

        try:
            files, checked_dirs = discover_files(
                root, recursive, self.cancel_scan_event, on_walk_error,
                legacy_links=True,
                progress=lambda dirs, total: self.events.put(("discovery", dirs, total)))
            ignore_data = tb2_ignore.load()
            if not self.cancel_scan_event.is_set():
                tb2_ignore.import_legacy(ignore_data, {path.parent for path in files},
                                         root, self.cancel_scan_event, skipped)
            self.events.put(("discovery_done", len(files), checked_dirs))
            flagged = []
            metadata = {}
            resource_results = {}
            catalog = ResourceIndex(load_catalog())
            recognized = errors = empty = fragments = probably_no_text = 0
            processed = 0
            for index, path in enumerate(files, start=1):
                if self.cancel_scan_event.is_set():
                    break
                category, detail = (inspect_counter_file(path, search_mode) if mode == "Textcounter-Prüfung"
                                    else inspect_file(path, search_mode))
                processed = index
                if category not in ("Erkannt", "Fehler"):
                    try:
                        if tb2_ignore.matching(ignore_data, path):
                            ignored.add(self._path_key(path))
                    except OSError as exc:
                        skipped.append(f"{path}: {exc}")
                if category == "Erkannt":
                    recognized += 1
                else:
                    flagged.append((category, str(path.absolute()), detail))
                    try:
                        with path.open("rb") as stream:
                            metadata[str(path.absolute())] = extract_metadata(stream.read(268))
                            if catalog.digest and category not in ("Fehler", "Leer"):
                                stream.seek(0)
                                resource_results[str(path.absolute())] = catalog.check(stream.read())
                    except OSError:
                        metadata[str(path.absolute())] = {}
                    if category == "Fehler":
                        errors += 1
                    elif category == "Leer":
                        empty += 1
                    elif category == "Fragment" or category in COUNTER_REVIEW:
                        fragments += 1
                    elif category in ("Vermutlich kein Text", "Kein Text erkannt"):
                        probably_no_text += 1
                self.events.put(("progress", index, len(files), path.name))
            self.events.put(("finished", flagged, processed, len(files), recognized,
                             fragments, probably_no_text, empty, errors,
                             self.cancel_scan_event.is_set(), ignored, skipped, checked_dirs,
                             perf_counter() - self.scan_started_at, metadata, resource_results, catalog.digest))
        except Exception as exc:
            self.events.put(("worker_error", str(exc)))

    def _poll_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "discovery":
                    _, directories, found = event
                    if not self.cancel_scan_event.is_set():
                        self.status_var.set(
                            tr("Durchsuche Verzeichnisse: {directories} Ordner, {found} TB2-/TBL-Datei(en) gefunden …").format(directories=format_number(directories), found=format_number(found)))
                elif event[0] == "discovery_done":
                    _, total, directories = event
                    self.progress.stop()
                    self.progress.configure(mode="determinate", maximum=max(total, 1), value=0)
                    if not self.cancel_scan_event.is_set():
                        self.status_var.set(
                            tr("Dateisuche abgeschlossen: {directories} Ordner, {total} TB2-/TBL-Datei(en). Prüfung läuft …").format(directories=format_number(directories), total=format_number(total)))
                elif event[0] == "progress":
                    _, current, total, name = event
                    self.progress.configure(value=current)
                    if not self.cancel_scan_event.is_set():
                        self.status_var_localized.set(lambda current=current, total=total, name=name: tr("Datei {current}/{total}: {name}").format(current=format_number(current), total=format_number(total), name=name))
                elif event[0] == "finished":
                    if self.exit_after_scan:
                        self.destroy()
                        return
                    (_, flagged, processed, total, recognized, fragments,
                     probably_no_text, empty, errors, cancelled,
                     ignored, skipped, checked_dirs, self.scan_elapsed, self.metadata, self.resource_results, self.resource_digest) = event
                    self.scan_cancelled = cancelled
                    self.scan_discovered = total
                    self.progress.stop()
                    self.ignored_paths = ignored
                    self.rows = flagged
                    self.version_filter.configure(values=(filter_label("Alle Versionen"), *sorted({self.version_values(row[1])[0] for row in flagged})))
                    self.version_filter.current(0)
                    self.font_repair_candidates = {}
                    current_catalog = load_catalog()
                    if current_catalog and ResourceIndex(current_catalog).digest == self.resource_digest:
                        self.font_repair_candidates = {ref["path"]: bool(font_candidates(current_catalog, ref["path"]))
                            for refs in self.resource_results.values() for ref in refs
                            if ref["kind"] == "Schrift" and ref["status"] == "not_in_catalog"}
                    self.resource_filter.current(0)
                    self.scanning = False
                    self._set_inputs_locked(False)
                    self.apply_filter()
                    self._fit_result_columns()
                    self._update_scan_button()
                    self.scan_totals = (processed, recognized, fragments,
                                        probably_no_text, empty, errors)
                    self._refresh_scan_summary()
                    if not cancelled and not total:
                        self.scan_summary = tr("Keine TB2-/TBL-Dateien gefunden ({count} Ordner durchsucht). | Dauer: {seconds} s").format(
                            count=format_number(checked_dirs), seconds=format_number(self.scan_elapsed, 2))
                        self.status_var_localized.set(lambda: self.scan_summary)
                    self.access_issues = skipped
                    if skipped:
                        self.issues_button.configure(
                            text=tr("Zugriffsprobleme ({count})").format(count=format_number(len(skipped))))
                        self.issues_button.pack(side="left", padx=(8, 0), after=self.scan_button)
                elif event[0] == "export_progress":
                    _, current, total = event
                    self.status_var_localized.set(lambda current=current, total=total: tr("Diagnose-ZIP: {current}/{total} Dateien verarbeitet …").format(current=format_number(current), total=format_number(total)))
                elif event[0] == "export_done":
                    _, result, error = event
                    self.exporting = False
                    self._set_inputs_locked(False)
                    self._update_scan_button()
                    self.apply_filter()
                    if error:
                        messagebox.showerror(tr("Export fehlgeschlagen"), error)
                    else:
                        self.status_var_localized.set(lambda result=result: result)
                        messagebox.showinfo(tr("Export abgeschlossen"), result)
                elif event[0] == "worker_error":
                    if self.exit_after_scan:
                        self.destroy()
                        return
                    self.progress.stop()
                    self.scanning = False
                    self._set_inputs_locked(False)
                    self.apply_filter()
                    self._update_scan_button()
                    messagebox.showerror(tr("Prüfung fehlgeschlagen"), event[1])
        except queue.Empty:
            pass
        self.after(100, self._poll_events)

    def _refresh_scan_summary(self):
        """Gesamtzahlen und ignorierte Einträge je Ergebniskategorie anzeigen."""
        if self.scan_totals is None:
            return
        total, recognized, fragments, probably_no_text, empty, errors = self.scan_totals
        prefix = (tr("Abgebrochen: {total}/{discovered}").format(total=format_number(total), discovered=format_number(self.scan_discovered))
                  if self.scan_cancelled else tr("Fertig: {total}").format(total=format_number(total)))
        duration = tr(" | Dauer: {seconds} s").format(seconds=format_number(self.scan_elapsed, 2))
        ignored = {"Fragment": 0, "Vermutlich kein Text": 0,
                   "Prüfen": 0, "Unbekanntes Schriftformat": 0, "Unbekannte Struktur": 0,
                   "Kein Text erkannt": 0,
                   "Leer": 0, "Fehler": 0}
        for category, path, _ in self.rows:
            if category in ignored and self.is_ignored(path):
                ignored[category] += 1
        if MODE_KEYS[max(0, self.mode_box.current())] == "Textcounter-Prüfung":
            review_counts = {category: sum(row[0] == category for row in self.rows)
                             for category in COUNTER_REVIEW}
            review_ignored = sum(ignored[category] for category in COUNTER_REVIEW)
            self.scan_summary = (
                tr("{prefix} Datei(en) geprüft | {count} gezählt").format(prefix=prefix, count=format_number(recognized)) + duration + "\n" +
                tr("{fragments} prüfen ({review_ignored} ignoriert) | "
                   "{no_text} kein Text erkannt ({no_text_ignored} ignoriert) | "
                   "{empty} leer | {errors} Lesefehler\n").format(
                       fragments=format_number(fragments), review_ignored=format_number(review_ignored),
                       no_text=format_number(probably_no_text), no_text_ignored=format_number(ignored["Kein Text erkannt"]),
                       empty=format_number(empty), errors=format_number(errors)) +
                " | ".join(tr("{count} {category} ({ignored} ignoriert)").format(
                               count=format_number(review_counts[category]), category=category_label(category),
                               ignored=format_number(ignored[category]))
                           for category in ("Unbekanntes Schriftformat", "Unbekannte Struktur", "Prüfen")))
            self.status_var_localized.set(lambda: self.scan_summary)
            return
        self.scan_summary = (
            tr("{prefix} Datei(en) geprüft | {count} erkannt").format(prefix=prefix, count=format_number(recognized)) + duration + "\n" +
            tr("{fragments} Fragmente ({fragment_ignored} ignoriert) | "
               "{no_text} vermutlich ohne Text ({no_text_ignored} ignoriert) | "
               "{empty} leer ({empty_ignored} ignoriert) | "
               "{errors} Lesefehler ({error_ignored} ignoriert)").format(
                   fragments=format_number(fragments), fragment_ignored=format_number(ignored["Fragment"]),
                   no_text=format_number(probably_no_text), no_text_ignored=format_number(ignored["Vermutlich kein Text"]),
                   empty=format_number(empty), empty_ignored=format_number(ignored["Leer"]),
                   errors=format_number(errors), error_ignored=format_number(ignored["Fehler"])))
        self.status_var_localized.set(lambda: self.scan_summary)

    @staticmethod
    def _path_key(path: Path) -> str:
        return os.path.normcase(os.path.abspath(path))

    def is_ignored(self, path: str) -> bool:
        return self._path_key(Path(path)) in self.ignored_paths

    def version_values(self, path):
        meta = self.metadata.get(path, {})
        return (meta.get("file_version") or "Unbekannt", meta.get("created_exe_version") or "Unbekannt")

    def repair_selected_file(self):
        try:
            self._repair_selected_file()
        except Exception:
            details = traceback.format_exc()
            print(details, file=sys.stderr)
            messagebox.showerror(tr("Schriftreparatur – Programmfehler"), details, parent=self)

    def _repair_selected_file(self):
        paths = self.selected_paths()
        if self.scanning or self.exporting:
            messagebox.showinfo(tr("Schrift reparieren"), tr("Bitte laufende Prüfung oder Export abwarten."), parent=self)
            return
        if len(paths) != 1:
            messagebox.showinfo(tr("Schrift reparieren"), tr("Bitte genau eine Datei markieren."), parent=self)
            return
        catalog = load_catalog()
        if not catalog or ResourceIndex(catalog).digest != getattr(self, "resource_digest", None):
            messagebox.showinfo(tr("Schrift reparieren"), tr("Bitte zuerst mit dem aktuellen Ressourcenkatalog prüfen."), parent=self)
            return
        root = Path(catalog["resource_root"]).resolve()
        options = []
        rejected = []
        for reference in sorted({ref["path"] for ref in self.resource_results.get(paths[0], [])
                                 if ref["kind"] == "Schrift" and ref["status"] == "not_in_catalog"}):
            for entry in grouped_font_candidates(catalog, reference):
                try:
                    source = (root / entry["path"]).resolve(strict=True)
                    target = repair_target(root, source, reference)
                    if not target.exists():
                        options.append((reference, entry, source, target))
                    else:
                        rejected.append(f"Ziel existiert bereits: {target}")
                except (OSError, ValueError) as exc:
                    rejected.append(f"{entry['path']}: {exc}")
        if not options:
            messagebox.showinfo(tr("Schrift reparieren"), tr("Keine kopierbaren Ersatzkandidaten gefunden.\n\n") + "\n".join(rejected[:8]), parent=self)
            return

        def confirm(option, parent):
            reference, entry, source, target = option
            if not messagebox.askyesno(tr("Fehlende Schrift reparieren"),
                tr("Fehlende Schrift:\n{reference}\n\n"
                   "Vorgeschlagene Ersatzschrift ({reason}):\n{source}\n\n"
                   "Inhaltsgleiche vorhandene Kandidaten: {copies}\n\n"
                   "Ziel:\n{target}\n\n"
                   "Die historische Identität ist nicht nachgewiesen. Schrift kopieren?").format(
                       reference=reference, reason=entry["reason"], source=source,
                       copies=format_number(entry["copies"]), target=target),
                parent=parent, default="no"):
                self.status_var_localized.set(lambda: tr("Schriftreparatur abgebrochen – keine Datei kopiert."))
                return
            try:
                current = load_catalog()
                if not current or ResourceIndex(current).digest != ResourceIndex(catalog).digest:
                    raise ValueError("Ressourcenkatalog wurde geändert. Bitte erneut prüfen.")
                if repair_target(root, source, reference) != target:
                    raise ValueError("Zielpfad wurde geändert.")
                copied = copy_font(source, target, entry.get("sha256"))
            except (OSError, ValueError) as exc:
                messagebox.showerror(tr("Schrift reparieren"), str(exc), parent=parent)
                return
            try:
                copied["path"] = target.relative_to(root).as_posix()
                current["resources"][target.suffix[1:].upper()].append(copied)
                save_catalog(current)
            except (OSError, ValueError, KeyError) as exc:
                messagebox.showwarning(tr("Schrift reparieren"), tr("Kopie verifiziert, Katalogaktualisierung fehlgeschlagen: {error}\nBitte Katalog neu erstellen.").format(error=exc), parent=parent)
            else:
                messagebox.showinfo(tr("Schrift reparieren"), tr("Schrift kopiert und SHA256 verifiziert. Katalog ergänzt. Bitte in Signum prüfen und erneut scannen."), parent=parent)
            if parent is not self:
                parent.destroy()

        if len(options) == 1:
            confirm(options[0], self)
            return
        win = tk.Toplevel(self)
        win.title(tr("Ersatzschrift auswählen"))
        win.transient(self)
        frame = ttk.Frame(win, padding=12)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=tr("Bitte einen Ersatzkandidaten auswählen:")).pack(anchor="w")
        choice = tk.IntVar(value=0)
        for i, (reference, entry, source, target) in enumerate(options):
            ttk.Radiobutton(frame, variable=choice, value=i,
                text=f"{reference} — {entry['reason']} ({entry['copies']} Kopien)\\n{source}").pack(anchor="w", pady=4)
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(10, 0))
        ttk.Button(buttons, text=tr("Abbrechen"), command=win.destroy).pack(side="right")
        def proceed():
            if 0 <= choice.get() < len(options):
                confirm(options[choice.get()], win)
            else:
                messagebox.showinfo(tr("Schrift reparieren"), tr("Bitte einen Kandidaten auswählen."), parent=win)
        ttk.Button(buttons, text=tr("Weiter"), command=proceed).pack(side="right", padx=8)
        win.update_idletasks()
        center_window(win, win.winfo_reqwidth(), win.winfo_reqheight(), parent=self)
        win.grab_set()

    def show_font_repair(self, selected_path=None):
        catalog = load_catalog()
        if not catalog or ResourceIndex(catalog).digest != getattr(self, "resource_digest", None):
            messagebox.showinfo(tr("Schrifthilfe"), tr("Bitte zuerst mit dem aktuellen Ressourcenkatalog prüfen."), parent=self)
            return
        groups = self.resource_results.values() if selected_path is None else [self.resource_results.get(selected_path, [])]
        missing = sorted({ref["path"] for refs in groups
                          for ref in refs if ref["kind"] == "Schrift" and ref["status"] == "not_in_catalog"}, key=str.casefold)
        if not missing:
            messagebox.showinfo(tr("Schrifthilfe"), tr("Keine fehlenden Schriftreferenzen im Prüfbericht."), parent=self)
            return
        win = tk.Toplevel(self)
        win.title(tr("Schrifthilfe – mögliche Ersatzdateien"))
        win.geometry("1100x460")
        if selected_path is not None:
            ttk.Label(win, text=tr("Ausgewählte Datei: {path}").format(path=selected_path), wraplength=1000).pack(padx=10, pady=(8, 0))
        ttk.Label(win, text=tr("Namensähnlichkeit ist kein Identitätsnachweis. SHA256 vergleicht nur vorhandene Kandidaten.")).pack(padx=10, pady=8)
        frame = ttk.Frame(win)
        frame.pack(fill="both", expand=True, padx=10)
        columns = ("reference", "status", "reason", "path", "size", "hash")
        tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="extended")
        configure_result_rows(tree)
        for key, label, width in zip(columns, (tr("Gesuchte Schrift"), tr("Ressourcenstatus"), tr("Namensabgleich"), tr("Kandidatenpfad"), tr("Bytes"), "SHA256"), (240, 260, 200, 400, 80, 460)):
            tree.heading(key, text=label)
            tree.column(key, width=width, stretch=False)
        y = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        x = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        tree.grid(row=0, column=0, sticky="nsew")
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        root = Path(catalog["resource_root"]).resolve()
        paths = {}
        for reference in missing:
            candidates = font_candidates(catalog, reference)
            if not candidates:
                tree.insert("", "end", values=(reference, "Fehlt – kein Ersatzkandidat", "", "", "", ""))
            for entry in candidates:
                candidate = root / entry["path"]
                iid = tree.insert("", "end", values=(reference, "Fehlt – Ersatzkandidat gefunden", entry["reason"], str(candidate), format_number(entry["size"]) if isinstance(entry.get("size"), int) else entry.get("size", ""), entry.get("sha256", "")))
                paths[iid] = candidate
        def open_folder(event=None):
            selected = tree.selection()
            candidate = paths.get(selected[0]) if selected else None
            if candidate is None:
                return
            try:
                resolved = candidate.resolve(strict=True)
                if not resolved.is_relative_to(root) or not resolved.is_file():
                    raise OSError("Ungültiger Ressourcenpfad")
                os.startfile(str(resolved.parent))
            except OSError as exc:
                messagebox.showerror(tr("Schrifthilfe"), str(exc), parent=win)
        def repair_selected():
            selected = tree.selection()
            if len(selected) != 1 or selected[0] not in paths:
                messagebox.showinfo(tr("Schrifthilfe"), tr("Bitte genau einen Kandidaten auswählen."), parent=win)
                return
            item = selected[0]
            reference, _, reason, _, _, expected_hash = tree.item(item, "values")
            try:
                current = load_catalog()
                if not current or ResourceIndex(current).digest != ResourceIndex(catalog).digest:
                    raise ValueError("Ressourcenkatalog wurde geändert. Bitte erneut prüfen.")
                source = paths[item].resolve(strict=True)
                target = repair_target(root, source, reference)
                if target.exists():
                    raise FileExistsError(str(target))
                if not messagebox.askyesno(tr("Fehlende Schriftressource ersetzen"),
                    tr("Gesuchte Schrift (nicht im Katalog):\n{reference}\n\n"
                       "Vorhandene Schrift ({reason}):\n{source}\n\n"
                       "Ziel der Kopie:\n{target}\n\n"
                       "Die Übereinstimmung mit der ursprünglich verwendeten Schrift ist nicht nachweisbar.\n\n"
                       "Soll die Schrift unter dem fehlenden Namen kopiert werden?").format(
                           reference=reference, reason=reason, source=source, target=target), parent=win, default="no"):
                    return
                entry = copy_font(source, target, expected_hash)
            except (OSError, ValueError) as exc:
                messagebox.showerror(tr("Schrifthilfe"), str(exc), parent=win)
                return
            try:
                entry["path"] = target.relative_to(root).as_posix()
                current["resources"][target.suffix[1:].upper()].append(entry)
                save_catalog(current)
            except (OSError, ValueError, KeyError) as exc:
                messagebox.showwarning(tr("Schrifthilfe"), tr("Kopie verifiziert, Katalogaktualisierung fehlgeschlagen: {error}\nBitte Katalog neu erstellen.").format(error=exc), parent=win)
                win.destroy()
                return
            messagebox.showinfo(tr("Schrifthilfe"), tr("Schrift kopiert und SHA256 verifiziert. Katalog ergänzt. Bitte in Signum prüfen und anschließend einen neuen Prüflauf starten."), parent=win)
            win.destroy()

        for index, item in enumerate(tree.get_children()):
            tree.item(item, tags=row_tags(index))
        style = ttk.Style(tree)
        body_font = tkfont.Font(root=tree, font=style.lookup("Treeview", "font") or "TkDefaultFont")
        heading_font = tkfont.Font(root=tree, font=style.lookup("Treeview.Heading", "font") or "TkHeadingFont")
        padding = max(12, round(body_font.measure("  ")))
        for i, key in enumerate(columns):
            width = max([heading_font.measure(tree.heading(key, "text"))] +
                        [body_font.measure(str(tree.item(item, "values")[i]))
                         for item in tree.get_children()]) + padding
            tree.column(key, width=width, minwidth=20, stretch=False)
        def copy_rows(event=None):
            rows = ["\t".join(map(str, tree.item(item, "values"))) for item in tree.selection()]
            if rows:
                win.clipboard_clear()
                win.clipboard_append("\n".join(rows))
            return "break"
        tree.bind("<Control-c>", copy_rows)
        tree.bind("<Double-1>", open_folder)
        buttons = ttk.Frame(win)
        buttons.pack(fill="x", padx=10, pady=10)
        ttk.Button(buttons, text=tr("Schließen"), command=win.destroy).pack(side="right")
        ttk.Button(buttons, text=tr("Schrift kopieren"), command=repair_selected).pack(side="right", padx=(0, 8))
        ttk.Button(buttons, text=tr("Ordner öffnen"), command=open_folder).pack(side="right", padx=(0, 8))

    def resource_value(self, path):
        refs = self.resource_results.get(path, [])
        labels = {"found": "Gefunden", "not_in_catalog": "Nicht im Katalog", "ambiguous": "Mehrdeutig", "unknown": "Nicht bestimmbar"}
        parts = []
        for ref in refs:
            label = labels[ref["status"]]
            if ref["kind"] == "Schrift" and ref["status"] == "not_in_catalog":
                candidates = getattr(self, "font_repair_candidates", {}).get(ref["path"])
                if candidates is not None:
                    label += " – Ersatzkandidat gefunden" if candidates else " – kein Ersatzkandidat"
            parts.append(f"{label} ({ref['kind']}): {ref['path']}")
        return "; ".join(parts) or "Nicht bestimmbar"

    def filtered_rows(self):
        selected_filter = tuple(self.filter_options)[max(0, self.filter_box.current())]
        version = "Alle Versionen" if self.version_filter.current() <= 0 else self.version_filter.get()
        rows = [row for row in self.rows if version == "Alle Versionen" or self.version_values(row[1])[0] == version]
        resource = RESOURCE_FILTER_KEYS[max(0, self.resource_filter.current())]
        if resource in ("Schrift nicht im Katalog", "Schrift mehrdeutig"):
            status = "not_in_catalog" if resource == "Schrift nicht im Katalog" else "ambiguous"
            rows = [row for row in rows if any(ref["kind"] == "Schrift" and ref["status"] == status for ref in self.resource_results.get(row[1], []))]
        elif resource != "Alle Ressourcen":
            status = {"Nicht im Katalog": "not_in_catalog", "Mehrdeutig": "ambiguous", "Gefunden": "found", "Nicht bestimmbar": "unknown"}[resource]
            rows = [row for row in rows if any(ref["status"] == status for ref in self.resource_results.get(row[1], [])) or (status == "unknown" and not self.resource_results.get(row[1]))]
        if selected_filter == "Ignoriert":
            return [row for row in rows if self.is_ignored(row[1])]
        allowed = self.filter_options.get(selected_filter)
        return [row for row in rows if allowed is None or
                (not self.is_ignored(row[1]) and row[0] in allowed)]

    def apply_filter(self, _event=None):
        selected_paths = set(self.selected_paths()) if hasattr(self, "tree") else set()
        if not hasattr(self, "tree"):
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.filter_box.configure(state="readonly" if self.rows and not self.scanning and not self.exporting else "disabled")
        self.version_filter.configure(state="readonly" if self.rows and not self.scanning and not self.exporting else "disabled")
        self.resource_filter.configure(state="readonly" if self.rows and not self.scanning and not self.exporting else "disabled")
        visible = self.filtered_rows()
        for index, (category, path, detail) in enumerate(visible):
            ignored = self.is_ignored(path)
            iid = self.tree.insert("", "end", values=(
                filter_label("Ignoriert") if ignored else category_label(category), path, detail, *self.version_values(path), self.resource_value(path)),
                tags=row_tags(index, "ignored") if ignored else row_tags(index))
            if path in selected_paths:
                self.tree.selection_add(iid)
        self._fit_result_columns()
        self.visible_count_var_localized.set(lambda visible=visible: tr("{visible} von {total} angezeigt").format(visible=format_number(len(visible)), total=format_number(len(self.rows))))
        self.clear_button.configure(state="normal" if self.rows and not self.scanning and not self.exporting else "disabled")
        state = "normal" if self.rows and not self.scanning and not self.exporting else "disabled"
        self.copy_button.configure(state=state)
        self.save_button.configure(state=state)
        self.update_buttons()

    def _fit_result_columns(self, rows=None):
        """Alle sichtbaren Spalten an Überschrift und Inhalt anpassen."""
        style = ttk.Style(self.tree)
        body = tkfont.Font(root=self.tree, font=style.lookup("Treeview", "font") or "TkDefaultFont")
        heading = tkfont.Font(root=self.tree, font=style.lookup("Treeview.Heading", "font") or "TkHeadingFont")
        padding = max(12, body.measure("  "))
        for i, column in enumerate(self.tree["columns"]):
            width = max([heading.measure(self.tree.heading(column, "text"))] +
                        [body.measure(str(self.tree.item(item, "values")[i]))
                         for item in self.tree.get_children()]) + padding
            self.tree.column(column, width=width, minwidth=20, stretch=False)

    def selected_paths(self):
        """Dateipfade aller ausgewählten Zeilen, auch bei Mehrfachauswahl."""
        paths = []
        for item in self.tree.selection():
            values = self.tree.item(item, "values")
            if len(values) > 1:
                paths.append(str(values[1]))
        return paths

    def update_buttons(self, _event=None):
        paths = self.selected_paths()
        can_repair = len(paths) == 1 and not self.scanning and not self.exporting and any(
            ref["kind"] == "Schrift" and ref["status"] == "not_in_catalog"
            and getattr(self, "font_repair_candidates", {}).get(ref["path"], False)
            for ref in self.resource_results.get(paths[0], [])
        )
        self.selected_repair_button.configure(state="normal" if can_repair else "disabled")
        self.open_button.configure(
            state="normal" if len(paths) == 1 and not self.scanning else "disabled")
        states = {self.is_ignored(path) for path in paths}
        uniform = bool(paths) and len(states) == 1 and not self.scanning
        self.copy_row_button.configure(state="normal" if paths and not self.scanning else "disabled")
        self.ignore_button.configure(
            state="normal" if uniform else "disabled",
            text=tr("Ignorieren aufheben") if uniform and True in states else tr("Ignorieren"))

    def copy_selected_rows(self, _event=None):
        """Vollstaendige Ergebniszeilen einschliesslich ungekürztem Hinweis kopieren."""
        selected = self.tree.selection()
        lines = []
        for item in selected:
            values = self.tree.item(item, "values")
            if len(values) == 6:
                lines.append("\t".join(map(str, values)))
        if lines:
            self.clipboard_clear()
            self.clipboard_append("\n".join(lines))
            self.status_var_localized.set(lambda lines=lines: tr("{count} vollständige Ergebniszeile(n) kopiert.").format(count=format_number(len(lines))))

    def toggle_ignore(self):
        paths = self.selected_paths()
        states = {self.is_ignored(path) for path in paths}
        if self.scanning or not paths or len(states) != 1:
            return
        should_ignore = True not in states
        try:
            tb2_ignore.toggle(paths, should_ignore, self.scan_root)
        except (OSError, ValueError) as exc:
            messagebox.showerror(tr("Ignorierliste nicht gespeichert"), str(exc))
            return
        keys = {self._path_key(Path(path)) for path in paths}
        self.ignored_paths = (self.ignored_paths | keys if should_ignore
                              else self.ignored_paths - keys)
        self.apply_filter()
        self._refresh_scan_summary()

    def selected_path(self):
        selected = self.tree.selection()
        if len(selected) != 1:
            return None
        values = self.tree.item(selected[0], "values")
        return str(values[1]) if len(values) > 1 else None

    def open_selected(self):
        path = self.selected_path()
        if path:
            self.open_path(path)

    def open_result(self, event):
        row = self.tree.identify_row(event.y)
        if row:
            values = self.tree.item(row, "values")
            if len(values) > 1:
                self.open_path(str(values[1]))

    def open_path(self, path):
        if not Path(path).is_file():
            messagebox.showerror(tr("Datei nicht gefunden"), tr("Datei nicht erreichbar:\n\n{path}").format(path=path))
            return
        try:
            if not hasattr(os, "startfile"):
                messagebox.showerror(tr("Nicht verfügbar"), tr("Das Öffnen über Dateizuordnung benötigt Windows."))
                return
            os.startfile(path)
        except OSError as exc:
            messagebox.showerror(tr("Öffnen fehlgeschlagen"), str(exc))

    def copy_paths(self):
        paths = [row[1] for row in self.filtered_rows()]
        if paths:
            self.clipboard_clear()
            self.clipboard_append("\n".join(paths))
            self.status_var_localized.set(lambda paths=paths: tr("{count} Pfad/Pfade kopiert.").format(count=format_number(len(paths))))

    def _report_text(self):
        """Der vollständige Bericht bleibt unabhängig von Filter und ZIP-Limit."""
        mode = MODE_KEYS[max(0, self.mode_box.current())]
        lines = [
            f"TB2-Negativtester – vollständiger Prüfbericht ({mode})",
            f"Prüfmodus: {mode}",
            "Suchmodus: " + ("Schnell (JPEG überspringen)" if self.scan_search_mode == "fast" else "Vollständig (alle Bytes)"),
            f"Ordner: {self.folder_var.get()}",
            f"Unterordner einbeziehen: {'Ja' if self.recursive_var.get() else 'Nein'}",
            f"Gesamtzahl auffälliger Einträge: {format_number(len(self.rows), language='de')}",
            f"GUI-Filter (Status): {tuple(self.filter_options)[max(0, self.filter_box.current())]}",
            f"GUI-Filter (Dateiversion): {self.version_filter.get() if self.version_filter.current() > 0 else 'Alle Versionen'}",
            f"GUI-Filter (Ressourcen): {RESOURCE_FILTER_KEYS[max(0, self.resource_filter.current())]}",
            f"Ressourcenkatalog SHA256: {getattr(self, 'resource_digest', None) or 'Nicht geladen'}",
            f"Zusammenfassung: {self.scan_summary or 'Keine Zusammenfassung verfügbar'}",
            "Hinweis: 'Erkannt' garantiert keine vollständige Texterkennung.",
            "Ein Nichttreffer beweist nicht, dass die Datei keinen Text enthält.",
            "",
            "Status\tDateipfad\tHinweis\tDateiversion\tProgrammversion\tProgrammname\tRessourcenstatus",
        ]
        lines.extend(
            f"{'Ignoriert (' + category + ')' if self.is_ignored(path) else category}\t{path}\t{detail}\t" + "\t".join((*self.version_values(path), self.metadata.get(path, {}).get("created_exe_name") or "Unbekannt", self.resource_value(path)))
            for category, path, detail in self.rows
        )
        if self.access_issues:
            lines.extend(["", f"Zugriffsprobleme ({format_number(len(self.access_issues), language='de')}):"])
            lines.extend(self.access_issues)
        return "\n".join(lines) + "\n"

    def save_report(self):
        """Speichert TXT und eine größenbegrenzte Diagnose-ZIP nach DSGVO-Hinweis."""
        if self.scanning or self.exporting or self.scan_totals is None:
            return
        consent = messagebox.askyesno(
            tr("Datenschutzhinweis – Export"),
            tr("Die von Ihnen exportierten Daten könnten personenbezogene Daten "
            "enthalten.\n\nSind Sie sicher, dass Sie die Funktion ausführen "
            "möchten?\n\nEine unzulässige Verarbeitung oder Weitergabe "
            "könnte gegen die Datenschutz-Grundverordnung (DSGVO) verstoßen."),
            icon="warning", default="no", parent=self)
        if not consent:
            return
        options = tk.Toplevel(self)
        options.title(tr("Diagnose-ZIP – Exportoptionen"))
        options.transient(self)
        scope = tk.StringVar(value="all")
        deduplicate = tk.BooleanVar(value=True)
        accepted = []
        panel = ttk.Frame(options, padding=16)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text=tr("Dateien im Diagnose-ZIP")).pack(anchor="w")
        ttk.Radiobutton(panel, text=tr("Alle auffälligen Dateien"), variable=scope, value="all").pack(anchor="w")
        ttk.Radiobutton(panel, text=tr("Nur gefilterte Dateien"), variable=scope, value="filtered").pack(anchor="w")
        ttk.Checkbutton(panel, text=tr("Inhaltsgleiche Duplikate überspringen (SHA-256)"), variable=deduplicate).pack(anchor="w", pady=8)
        ttk.Label(panel, text=tr("Der TXT-Bericht bleibt vollständig.")).pack(anchor="w")
        buttons = ttk.Frame(panel)
        buttons.pack(fill="x", pady=(12, 0))
        def accept():
            accepted.append((scope.get(), deduplicate.get()))
            options.destroy()
        ttk.Button(buttons, text=tr("Weiter"), command=accept).pack(side="right")
        ttk.Button(buttons, text=tr("Abbrechen"), command=options.destroy).pack(side="right", padx=8)
        options.update_idletasks()
        center_window(options, options.winfo_reqwidth(), options.winfo_reqheight(), parent=self)
        options.grab_set()
        self.wait_window(options)
        if not accepted:
            return
        export_scope, skip_duplicates = accepted[0]
        destination = filedialog.asksaveasfilename(
            title=tr("TXT und Diagnose-ZIP speichern"), defaultextension=".txt",
            filetypes=[(tr("Textdatei"), "*.txt")],
            initialfile="TB2_Negativtester_Bericht.txt", initialdir=load_export_folder() or None, parent=self)
        if not destination:
            return
        txt_path = Path(destination).with_suffix(".txt")
        zip_path = txt_path.with_suffix(".zip")
        if zip_path.exists() and not messagebox.askyesno(
                tr("ZIP überschreiben?"),
                tr("Die ZIP-Datei existiert bereits:\n{path}\n\nÜberschreiben?").format(path=zip_path),
                icon="warning", default="no", parent=self):
            return
        report = self._report_text()
        rows = list(self.filtered_rows() if export_scope == "filtered" else self.rows)
        root = Path(self.folder_var.get()).resolve()
        self.exporting = True
        self._set_inputs_locked(True)
        self._update_scan_button()
        self.apply_filter()
        self.status_var_localized.set(lambda: tr("TXT und Diagnose-ZIP werden erstellt …"))
        threading.Thread(
            target=self._export_worker,
            args=(txt_path, zip_path, report, rows, root, frozenset(self.ignored_paths), skip_duplicates, export_scope),
            daemon=True).start()

    def _export_worker(self, txt_path, zip_path, report, rows, root, ignored_paths, skip_duplicates=False, export_scope='all'):
        """ZIP mit max. 300 Dateien / 100 MiB Originaldaten, ohne erneuten Scan."""
        max_files = 300
        max_bytes = 100 * 1024 * 1024
        selected = []
        skipped = []
        used_bytes = 0
        seen_hashes = {}
        try:
            # Null-Erkennungen priorisieren, dann andere Prüffälle.
            # Innerhalb einer Gruppe Jahrgänge mischen, statt einen Jahrgang
            # vollständig vor dem nächsten zu exportieren.
            def priority(row):
                detail = row[2]
                return 0 if ("0 Zeile(n), 0 Zeichen" in detail or
                             row[0] in ("Kein Text erkannt", "Vermutlich kein Text")) else 1

            def year(row):
                parts = Path(row[1]).parts
                for part in parts:
                    if re.fullmatch(r"(19|20)\d{2}", part):
                        return part
                return "Sonstige"

            buckets = {}
            for row in rows:
                if row[0] in ("Fehler", "Leer") or self._path_key(Path(row[1])) in ignored_paths:
                    continue
                buckets.setdefault((priority(row), year(row)), []).append(row)
            # Beide Diagnosegruppen abwechselnd berücksichtigen:
            # Null-Erkennungen und Teilzählungen/Warnungen. Die bisherige
            # Sortierung exportierte praktisch nur Null-Erkennungen.
            groups = {}
            for p in (0, 1):
                keys = sorted(k for k in buckets if k[0] == p)
                group = []
                while any(buckets[k] for k in keys):
                    for k in keys:
                        if buckets[k]:
                            group.append(buckets[k].pop(0))
                groups[p] = group
            ordered = []
            while groups[0] or groups[1]:
                for p in (0, 1):
                    if groups[p]:
                        ordered.append(groups[p].pop(0))

            zip_tmp = zip_path.with_name(zip_path.name + ".tmp")
            txt_path.write_text(report, encoding="utf-8")
            try:
                with zipfile.ZipFile(zip_tmp, "w", compression=zipfile.ZIP_DEFLATED,
                                     compresslevel=6, allowZip64=True) as archive:
                    archive.writestr("Pruefbericht.txt", report)
                    for index, (category, filename, detail) in enumerate(ordered, 1):
                        path = Path(filename)
                        try:
                            relative = path.resolve().relative_to(root)
                            if not path.is_file() or path.is_symlink():
                                raise OSError("Datei fehlt oder ist ein symbolischer Link")
                            size = path.stat().st_size
                            if len(selected) >= max_files:
                                skipped.append((filename, "Dateianzahl-Limit erreicht"))
                            elif size > max_bytes - used_bytes:
                                skipped.append((filename, "Größenlimit erreicht"))
                            else:
                                arcname = "Dateien/" + relative.as_posix()
                                digest = None
                                if skip_duplicates:
                                    hasher = hashlib.sha256()
                                    with path.open("rb") as stream:
                                        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                                            hasher.update(chunk)
                                    digest = hasher.hexdigest()
                                if digest is not None and digest in seen_hashes:
                                    skipped.append((filename, "Inhaltsgleich mit " + seen_hashes[digest]))
                                else:
                                    archive.write(path, arcname)
                                    selected.append((filename, arcname, size))
                                    used_bytes += size
                                    if digest is not None:
                                        seen_hashes[digest] = arcname
                        except (OSError, ValueError) as exc:
                            skipped.append((filename, str(exc)))
                        if index % 10 == 0 or index == len(ordered):
                            self.events.put(("export_progress", index, len(ordered)))
                    manifest = [
                        "TB2-Negativtester – Diagnosepaket",
                        "Auswahl: " + ("Nur gefilterte Dateien" if export_scope == "filtered" else "Alle auffälligen Dateien"),
                        "Duplikate überspringen: " + ("Ja" if skip_duplicates else "Nein"),
                        f"Enthaltene TB2/TBL-Dateien: {format_number(len(selected), language='de')} (maximal {format_number(max_files, language='de')})",
                        f"Originaldaten: {format_number(used_bytes, language='de')} Byte (Limit {format_number(max_bytes, language='de')} Byte)",
                        f"Nicht enthalten: {format_number(len(skipped), language='de')}",
                        "Vollständiger Prüfbericht: Pruefbericht.txt",
                        "",
                        "ENTHALTEN\tZIP-Pfad\tOriginalpfad\tBytes",
                    ]
                    manifest.extend(f"ENTHALTEN\t{arc}\t{src}\t{size}"
                                    for src, arc, size in selected)
                    manifest.append("")
                    manifest.append("NICHT ENTHALTEN\tOriginalpfad\tGrund")
                    manifest.extend(f"NICHT ENTHALTEN\t{src}\t{reason}"
                                    for src, reason in skipped)
                    archive.writestr("ZIP_Inhalt.txt", "\n".join(manifest) + "\n")
                zip_tmp.replace(zip_path)
            finally:
                if zip_tmp.exists():
                    zip_tmp.unlink()
            result = tr("TXT und ZIP gespeichert: {rows} ZIP-Kandidaten, "
                         "{selected} Dateien im ZIP, {skipped} nicht aufgenommen.\n"
                         "TXT: {txt}\nZIP: {zip}").format(
                             rows=format_number(len(rows)), selected=format_number(len(selected)),
                             skipped=format_number(len(skipped)), txt=txt_path, zip=zip_path)
            remember_export_folder(txt_path.resolve().parent)
            self.events.put(("export_done", result, None))
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            self.events.put(("export_done", None, str(exc)))

    def clear(self):
        if self.scanning or not self.rows:
            return
        self.rows = []
        self.metadata = {}
        self.resource_results = {}
        self.version_filter.current(0)
        self.clear_button.configure(state="disabled")
        self.scan_summary = ""
        self.apply_filter()
        self.copy_button.configure(state="disabled")
        self.open_button.configure(state="disabled")
        self.ignore_button.configure(state="disabled")
        self.save_button.configure(state="disabled")
        self.status_var_localized.set(lambda: tr("Ergebnisliste geleert."))


if __name__ == "__main__":
    from tb2.i18n import initialize_language
    initialize_language()
    from tb2.resource_startup import startup_resources
    app = App()
    startup_resources(app)
    app.mainloop()