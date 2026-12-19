"""Local, read-only Signum regression inventory."""
import sys
import os
import json
import hashlib
import queue
import threading
from pathlib import Path
from collections import Counter
from datetime import datetime
from time import perf_counter
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tb2.metadata import extract_metadata, summarize_metadata
from tb2.counter import structural_counter_lines, add_font_count
from tb2.glyph_validation import font_index_for_catalog
from tb2.document_parser import detect_format
from tb2.window_position import center_window
from tb2.window_geometry import remember_window
from tb2.app_identity import configure_app_identity, apply_window_icon
from tb2.scanner import discover_files
from tb2.directory_validation import validate_directory
from tb2.version import APP_VERSION
from tb2.build_identity import window_title
from tb2 import dialogs
from tb2.file_preview import FilePreview
from tb2.formatting import format_number
from tb2.i18n import N_, _ as tr
from tb2.i18n import LanguageBindings, LocalizedText, set_language
from tb2.settings_dialog import show_settings
from tb2.widget_state import set_widget_state
from tb2.result_rows import configure_result_rows, row_tags
from tb2.resource_catalog_dialog import show_resource_catalog
from tb2.resource_catalog import load_catalog
from tb2.resource_validation import ResourceIndex
from tb2.folder_combobox import FolderCombobox
from tb2.settings import load_last_folder, load_export_folder, remember_export_folder, load_option

REFERENCE_SCHEMA = 2
REFERENCE_MODE = "structure"


def validate_reference(reference):
    if not isinstance(reference, dict):
        raise ValueError(tr("Die JSON-Datei enthält keine gültige Referenz."))
    if reference.get("report_type") == "compact_comparison":
        raise ValueError(tr("Diese Datei ist ein Kompaktbericht und enthält keine vollständigen Referenzdaten. Bitte eine Referenz laden."))
    if "current" in reference and "changes" in reference:
        raise ValueError(tr("Diese Datei ist ein Vergleichsbericht, keine Referenz. Bitte eine Referenz laden oder den Vergleichslauf als neue Referenz speichern."))
    if reference.get("schema") != REFERENCE_SCHEMA or reference.get("mode") != REFERENCE_MODE:
        raise ValueError(tr("Referenz verwendet eine andere Erkennungsmethode. Bitte neue Referenz erstellen."))
    if not isinstance(reference.get("files"), dict) or not isinstance(reference.get("root"), str) or not isinstance(reference.get("version"), str):
        raise ValueError(tr("Die JSON-Datei enthält keine gültige Referenz."))


def parser_hashes():
    base = Path(__file__).resolve().parents[1]
    names = ("Signum_Textcounter.py", "tb2/counter.py", "tb2/glyph_validation.py", "tb2/fonts.py", "tb2/scanner.py", "tb2/metadata.py", "tb2/document_model.py", "tb2/document_parser.py", "tb2/reader_1114.py", "tb2/reader_0854.py", "tb2/reader_fa408904.py", "tb2/structure_modern.py", "tb2/structure_historical.py", "tb2/structure_ancient.py", "tb2/jpeg_fast.py", "tb2/resource_paths.py", "tb2/resource_validation.py", "tb2/resource_catalog.py", "tools/Signum_Regressiontester.py")
    return {name: hashlib.sha256((base / name).read_bytes()).hexdigest()
            for name in names if (base / name).is_file()}

def compact_report(result):
    current = result["current"]
    rows = current["files"].values()
    summary = dict(file_count=len(current["files"]),
                   statuses=dict(Counter(row["status"] for row in rows)),
                   characters=sum(sum(row.get("fonts", {}).values()) for row in rows),
                   lines=sum(row.get("lines", 0) for row in rows),
                   bytes=sum(row.get("size", 0) for row in rows))
    return dict(report_type="compact_comparison", reference_version=result["reference_version"],
                reference_parser_hashes=result.get("reference_parser_hashes"),
                current={k: v for k, v in current.items() if k != "files"},
                summary=summary, metadata_summary=summarize_metadata(rows), changes=result["changes"],
                resource_comparison=result.get("resource_comparison"))

def compare_resources(old, new):
    a, b = old.get("resource_check"), new.get("resource_check")
    if not a or not b or not a.get("complete") or not b.get("complete"):
        return dict(comparable=False, reason=N_("Keine vollständigen Ressourcendaten in beiden Läufen."), changes=[])
    changes = []
    compared = 0
    for path in sorted(old["files"].keys() & new["files"].keys()):
        x, y = old["files"][path], new["files"][path]
        if x.get("sha256") != y.get("sha256") or "resource_references" not in x or "resource_references" not in y:
            continue
        compared += 1
        def reference_key(ref):
            return (ref["path"], ref["kind"], ref["status"])
        if sorted(map(reference_key, x["resource_references"])) != sorted(map(reference_key, y["resource_references"])):
            changes.append(dict(path=path, before=x["resource_references"], after=y["resource_references"]))
    return dict(comparable=True, compared=compared, changes=changes, reference_catalog=a["digest"], current_catalog=b["digest"])

def resource_display_rows(current, comparison=None, show_all=False):
    """Return one display row per reference, including removed references."""
    changed = {}
    for change in (comparison or {}).get("changes", []):
        before = {(r["path"], r["kind"]): r["status"] for r in change["before"]}
        after = {(r["path"], r["kind"]): r["status"] for r in change["after"]}
        for key in before.keys() | after.keys():
            if before.get(key) != after.get(key):
                changed[(change["path"], *key)] = (before.get(key, "—"), after.get(key, "—"))
    rows = dict(changed)
    for path, row in current["files"].items():
        for ref in row.get("resource_references", []):
            key = (path, ref["path"], ref["kind"])
            if show_all or ref["status"] not in ("found", "system_font"):
                rows.setdefault(key, ("", ref["status"]))
    return [(path, reference, before, after)
            for (path, reference, kind), (before, after) in sorted(rows.items())]

def scan(root, mode, stop, notify):
    if mode != REFERENCE_MODE:
        raise ValueError("Unsupported regression mode")
    rows = {}
    errors = []
    started = perf_counter()
    hashes = parser_hashes()
    catalog_data = load_catalog()
    catalog = ResourceIndex(catalog_data)
    font_index = font_index_for_catalog(load_option("signum_root", ""), catalog_data)
    resource_counts = Counter()
    resource_errors = []
    checked = 0
    paths, _ = discover_files(root, True, stop, lambda e: errors.append(str(e)))
    if stop.is_set():
        return None
    for i, path in enumerate(sorted(paths), 1):
        if stop.is_set():
            return None
        key = path.relative_to(root).as_posix()
        t = perf_counter()
        row = {}
        try:
            data = path.read_bytes()
            row["sha256"] = hashlib.sha256(data).hexdigest()
            row["size"] = len(data)
            row["metadata"] = extract_metadata(data)
            row["metadata"]["file_version"] = detect_format(data) or row["metadata"]["file_version"]
            from tb2.jpeg_fast import jpeg_ranges
            spans = jpeg_ranges(data) if catalog.digest else None
            lines, warnings = structural_counter_lines(data, font_index=font_index)
            counts = Counter()
            sequence = hashlib.sha256()
            for font, glyphs in lines:
                add_font_count(counts, font, glyphs)
                sequence.update(json.dumps([font.upper(), list(glyphs)], ensure_ascii=True, separators=(",", ":")).encode("ascii"))
                sequence.update(b"\n")
            row.update(fonts=dict(counts), lines=len(lines), warnings=warnings,
                       sequence_sha256=sequence.hexdigest(),
                       status="Prüfen" if warnings else "Gezählt" if lines else "Leer")
        except Exception as exc:
            row.update(status="Fehler", error=str(exc))
        if catalog.digest and row.get("status") != "Fehler":
            try:
                row["resource_references"] = catalog.check(data, row.get("fonts", {}),
                                                          fallback=row["status"] == "Prüfen", spans=spans)
                resource_counts.update(ref["status"] for ref in row["resource_references"])
                checked += 1
            except Exception as exc:
                resource_errors.append(dict(path=key, error=str(exc)))
        row["seconds"] = perf_counter()-t
        rows[key] = row
        if i == 1 or i % 10 == 0 or i == len(paths):
            notify(("progress", i, len(paths)))
    return dict(schema=REFERENCE_SCHEMA, version=APP_VERSION, mode=REFERENCE_MODE, root=str(root),
                seconds=perf_counter()-started, walk_errors=errors, files=rows, parser_hashes=hashes, metadata_summary=summarize_metadata(rows.values()),
                glyph_validation=dict(enabled=font_index is not None, catalog_digest=catalog.digest if font_index is not None else None),
                resource_check=dict(digest=catalog.digest, complete=catalog.complete and not resource_errors and not errors and checked == len(rows),
                                    scope="Alle Dateien", checked=checked, statuses=dict(resource_counts), errors=resource_errors))

def compare(old, new):
    validate_reference(old)
    validate_reference(new)
    a, b = old["files"], new["files"]
    changes = []
    for key in sorted(a.keys() | b.keys()):
        x, y = a.get(key), b.get(key)
        if x is None:
            kind = "Neue Datei"
        elif y is None:
            kind = "Fehlende Datei"
        elif x.get("status") == "Fehler" or y.get("status") == "Fehler":
            kind = "Lesefehler"
        elif x.get("sha256") != y.get("sha256"):
            kind = "Datei verändert"
        elif (any(x.get(k) != y.get(k) for k in ("fonts", "lines", "warnings", "status"))
              or (x.get("sequence_sha256") is not None and y.get("sequence_sha256") is not None
                  and x["sequence_sha256"] != y["sequence_sha256"])):
            kind = ("Neu erkannt" if x["status"] == "Prüfen" and y["status"] == "Gezählt"
                    else "Nicht mehr sicher erkannt" if x["status"] == "Gezählt" and y["status"] != "Gezählt"
                    else "Ergebnis verändert")
        else:
            continue
        changes.append(dict(path=key, category=kind, before=x, after=y))
    return changes

def save_new(path, root, payload):
    path = Path(path).resolve()
    if path == root or root in path.parents or path.suffix.lower() != ".json":
        raise ValueError(tr("JSON-Datei außerhalb des Quellordners wählen."))
    with path.open("x", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

def category_label(category):
    labels = {
        "Neue Datei": tr("Neue Datei"),
        "Fehlende Datei": tr("Fehlende Datei"),
        "Lesefehler": tr("Lesefehler"),
        "Datei verändert": tr("Datei verändert"),
        "Neu erkannt": tr("Neu erkannt"),
        "Nicht mehr sicher erkannt": tr("Nicht mehr sicher erkannt"),
        "Ergebnis verändert": tr("Ergebnis verändert"),
    }
    return labels.get(category, category)


class App(tk.Tk):
    def _localized(self, widget_type, parent, *, text, **kwargs):
        widget = widget_type(parent, text=text(), **kwargs)
        self.language_bindings.bind(lambda: widget.configure(text=text()))
        return widget

    def open_settings(self):
        if self.running:
            return
        changes = show_settings(self)
        if changes is None:
            return
        if "signum_root" in changes:
            self.rootdir.set(load_last_folder())
        self.entry.refresh()
        language_changed = "language" in changes
        filter_index = self.filter.current()
        if language_changed:
            set_language(changes["language"])
            self.language_bindings.refresh()
            for child in self.winfo_children():
                if isinstance(child, tk.Toplevel):
                    child.destroy()
        if language_changed:
            self.filter.configure(values=(tr("Alle"), *(category_label(c) for c in self.filter_categories[1:])))
            self.filter.current(max(0, filter_index))
            self.render_results()

    def __init__(self):
        configure_app_identity("ropaha.SignumRegressiontester")
        super().__init__()
        self.language_bindings = LanguageBindings()
        apply_window_icon(self)
        self.title(window_title(tr("Signum Regressionstester"), APP_VERSION))
        self.minsize(820, 480)
        remember_window(self, "regressiontester")
        self.rootdir = tk.StringVar(value=load_last_folder())
        self.status_localized = LocalizedText(tk.StringVar(), lambda: tr("Quellordner wählen."))
        self.status = self.status_localized.variable
        self.language_bindings.bind(self.status_localized.refresh)
        self.operation_localized = LocalizedText(tk.StringVar(), lambda: tr("Vorgang: Noch nicht gestartet"))
        self.operation = self.operation_localized.variable
        self.language_bindings.bind(self.operation_localized.refresh)
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.running = False
        self.active_button = None
        self.result = None
        self.preview = None
        frame = ttk.Frame(self, padding=14)
        frame.pack(fill="both", expand=True)
        folder = ttk.Frame(frame)
        folder.pack(fill="x")
        self._localized(ttk.Label, folder, text=lambda: tr("Ordner:")).pack(side="left")
        self.entry = FolderCombobox(folder, textvariable=self.rootdir)
        self.entry.pack(side="left", fill="x", expand=True, padx=10)
        self.choose = self._localized(ttk.Button, folder, text=lambda: tr("Signum-TBL-Ordner …"), command=self.pick)
        self.choose.pack(side="right")
        self.controls = [self.choose, self.entry]
        bar = ttk.Frame(frame)
        bar.pack(fill="x", pady=(12,10))
        self.reference_button = self._localized(ttk.Button, bar, text=lambda: tr("Referenz erstellen"), command=lambda: self.start(False))
        self.compare_button = self._localized(ttk.Button, bar, text=lambda: tr("Vergleich starten"), command=lambda: self.start(True))
        for w in (self.reference_button, self.compare_button):
            w.pack(side="left", padx=(0,8))
            self.controls.append(w)
        self.open_button = self._localized(ttk.Button, bar, text=lambda: tr("Öffnen"), command=self.open_selected, state="disabled")
        self.open_button.pack(side="left", padx=(0,8))
        self.preview_button = self._localized(ttk.Button, bar, text=lambda: tr("Vorschau"), command=self.show_preview, state="disabled")
        self.preview_button.pack(side="left", padx=(0,8))
        exports = ttk.Frame(frame)
        exports.pack(fill="x", pady=(0, 10))
        self.save = self._localized(ttk.Button, exports, text=lambda: self.save_label(), command=self.export, state="disabled")
        self.save.pack(side="left")
        self.compact = self._localized(ttk.Button, exports, text=lambda: tr("Kompaktbericht speichern"), command=lambda: self.export(True), state="disabled")
        self.compact.pack(side="left", padx=(8,0))
        self.promote = self._localized(ttk.Button, exports, text=lambda: tr("Vergleichslauf als neue Referenz speichern"), command=lambda: self.export(as_reference=True), state="disabled")
        self.promote.pack(side="left", padx=(8,0))
        ttk.Label(frame, textvariable=self.operation, font=("TkDefaultFont", 10, "bold"),
                  wraplength=680).pack(fill="x", pady=(0, 5))
        self.progress = ttk.Progressbar(frame, mode="determinate")
        self.progress.pack(fill="x", pady=(0,7))
        ttk.Label(frame, textvariable=self.status, wraplength=880).pack(fill="x")
        filters = ttk.Frame(frame)
        filters.pack(fill="x", pady=(4,8))
        self._localized(ttk.Label, filters, text=lambda: tr("Filter:")).pack(side="left")
        self.filter_categories = [None]
        self.filter = ttk.Combobox(filters, state="readonly", values=(tr("Alle"),), width=32)
        self.filter.current(0)
        self.filter.pack(side="left", padx=8)
        self.filter.bind("<<ComboboxSelected>>", lambda _: self.render_results())
        footer = ttk.Frame(frame)
        footer.pack(side="bottom", fill="x", pady=(10,0))
        self._localized(ttk.Button, footer, text=lambda: tr("Programm beenden"), command=self.close).pack(side="right")
        self.settings_button = self._localized(ttk.Button, footer, text=lambda: tr("Einstellungen"), command=self.open_settings)
        self.settings_button.pack(side="right", padx=(0, 8))
        self.controls.append(self.settings_button)
        self._localized(ttk.Button, footer, text=lambda: tr("Info"), command=self.show_info).pack(side="right", padx=(0,8))
        self.resources_button = self._localized(ttk.Button, footer, text=lambda: tr("Ressourcen"), command=lambda: show_resource_catalog(self))
        self.resources_button.pack(side="right", padx=(0, 8))
        self.controls.append(self.resources_button)
        self.resource_check_button = self._localized(ttk.Button, footer, text=lambda: tr("Ressourcenprüfung"), command=self.show_resource_check, state="disabled")
        self.resource_check_button.pack(side="right", padx=(0, 8))
        self.metadata_button = self._localized(ttk.Button, footer, text=lambda: tr("Dateiversionen"), command=self.show_metadata, state="disabled")
        self.metadata_button.pack(side="right", padx=(0, 8))
        self.result_controls = (self.resource_check_button, self.metadata_button)
        results = ttk.Frame(frame)
        results.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(results, columns=("category","path","old","new"), show="headings")
        configure_result_rows(self.tree)
        for k, label, width in [("category",lambda: tr("Kategorie"),180),("path",lambda: tr("Datei"),420),("old",lambda: tr("Vorher"),90),("new",lambda: tr("Nachher"),90)]:
            self.tree.heading(k,text=label())
            self.language_bindings.bind(lambda k=k, label=label: self.tree.heading(k, text=label()))
            self.tree.column(k,width=width, anchor="e" if k in ("old","new") else "w")
        scrollbar = ttk.Scrollbar(results, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda _: self.update_selection())
        self.tree.bind("<Double-1>", lambda _: self.open_selected())
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(100,self.poll)

    def show_resource_check(self):
        if self.running or not self.result:
            messagebox.showinfo(tr("Ressourcenprüfung"), tr("Bitte zuerst einen Scan durchführen."), parent=self)
            return
        current = self.result.get("current", self.result)
        info = current.get("resource_check", {})
        comparison = self.result.get("resource_comparison")
        window = tk.Toplevel(self)
        window.title(tr("Ressourcenprüfung"))
        center_window(window, 850, 420, parent=self)
        labels = {"found": tr("Gefunden"), "ambiguous": tr("Mehrdeutig"), "not_in_catalog": tr("Nicht im Katalog"), "unknown": tr("Unbekannt"), "system_font": tr("Systemschrift (nicht geprüft)")}
        summary = tr("Katalog: {state}").format(state=tr("vollständig") if info.get("complete") else tr("fehlt / unvollständig"))
        summary += tr(" | Geprüfte Dokumente: {count}").format(count=format_number(info.get("checked", 0)))
        summary += " | " + ", ".join(f"{labels.get(k,k)}: {format_number(v)}" for k,v in sorted(info.get("statuses", {}).items()))
        if comparison:
            reason = comparison.get("reason", "")
            summary += "\n" + (tr("Verglichene Dokumente: {compared} | Ressourcenänderungen: {changes}").format(compared=format_number(comparison["compared"]), changes=format_number(len(comparison["changes"]))) if comparison["comparable"] else tr(reason))
        ttk.Label(window, text=summary, wraplength=810).pack(fill="x", padx=10, pady=10)
        tree = ttk.Treeview(window, columns=("file","reference","before","after"), show="headings", selectmode="browse")
        for key, label, width in (("file",tr("Datei"),320),("reference",tr("Ressource"),240),("before",tr("Vorher"),120),("after",tr("Aktuell"),120)):
            tree.heading(key,text=label)
            tree.column(key,width=width)
        configure_result_rows(tree)
        show_all = tk.BooleanVar(window, value=False)
        source = Path(current["root"]).resolve()

        def open_selected():
            selected = tree.selection()
            if selected:
                self.open_document(tree.item(selected[0], "values")[0], source, window)

        def on_double_click(event):
            item = tree.identify_row(event.y)
            if item and tree.identify_region(event.x, event.y) == "cell":
                tree.selection_set(item)
                open_selected()

        def refresh():
            tree.delete(*tree.get_children())
            open_button.configure(state="disabled")
            for index, (path, reference, before, after) in enumerate(resource_display_rows(current, comparison, show_all.get())):
                tree.insert("", "end", values=(path, reference, labels.get(before, before or ""), labels.get(after, after or "—")), tags=row_tags(index))
        ttk.Checkbutton(window, text=tr("Alle Ressourcen anzeigen"), variable=show_all, command=refresh).pack(anchor="w", padx=10)
        scrollbar = ttk.Scrollbar(window, orient="vertical", command=tree.yview)
        scrollbar.pack(side="right", fill="y")
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(fill="both", expand=True, padx=10)
        buttons = ttk.Frame(window)
        buttons.pack(pady=10)
        open_button = ttk.Button(buttons, text=tr("Datei öffnen"), command=open_selected, state="disabled")
        open_button.pack(side="left", padx=4)
        ttk.Button(buttons, text=tr("Schließen"), command=window.destroy).pack(side="left", padx=4)
        tree.bind("<<TreeviewSelect>>", lambda _: open_button.configure(state="normal" if tree.selection() else "disabled"))
        tree.bind("<Double-1>", on_double_click)
        refresh()

    def show_metadata(self):
        if self.running or not self.result:
            messagebox.showinfo(tr("Dateiversionen"), tr("Bitte zuerst einen Scan durchführen."), parent=self)
            return
        current = self.result.get("current", self.result)
        summary = current.get("metadata_summary", {})
        window = tk.Toplevel(self)
        window.title(tr("Dateiversionen"))
        center_window(window, 760, 420, parent=self)
        tree = ttk.Treeview(window, columns=("version", "files", "counted", "review", "empty", "rate"), show="headings")
        for key, label in zip(tree["columns"], (tr("Dateiversion"), tr("Dateien"), tr("Gezählt"), tr("Prüfen"), tr("Leer"), tr("Prüfquote"))):
            tree.heading(key, text=label)
            tree.column(key, width=110, anchor="e" if key != "version" else "w")
        configure_result_rows(tree, total=True)
        for i, (version, group) in enumerate(sorted(summary.items())):
            statuses = group["statuses"]
            review = statuses.get("Prüfen", 0)
            tree.insert("", "end", values=(version, format_number(group["files"]),
                        format_number(statuses.get("Gezählt", 0)), format_number(review),
                        format_number(statuses.get("Leer", 0)),
                        format_number(100 * review / group["files"], 2) + " %"), tags=row_tags(i))
        total = sum(group["files"] for group in summary.values())
        counted, review, empty = (sum(group["statuses"].get(status, 0) for group in summary.values())
                                      for status in ("Gezählt", "Prüfen", "Leer"))
        tree.insert("", 0, values=(tr("Gesamt"), format_number(total), format_number(counted),
                    format_number(review), format_number(empty),
                    format_number(100 * review / total if total else 0, 2) + " %"), tags=("row_total",))
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        ttk.Button(window, text=tr("Schließen"), command=window.destroy).pack(pady=(0, 10))

    def show_info(self):
        dialogs.show_info(self, "Signum Regressionstester", tr("Vergleicht die Erkennung von TB2- und TBL-Dateien mit einer gespeicherten Referenz. Unterordner werden immer einbezogen. Quelldateien werden ausschließlich gelesen. JSON-Berichte werden außerhalb des Quellordners gespeichert."), compact=True)

    def selected_path(self):
        if self.running or not self.result or not self.tree.selection():
            return None
        rel = self.tree.item(self.tree.selection()[0], "values")[1]
        try:
            source = self.source.resolve()
            path = (source / rel).resolve()
            if source in path.parents and path.is_file():
                return str(path)
        except (OSError, RuntimeError, ValueError):
            pass
        return None

    def update_selection(self):
        path = self.selected_path()
        self.open_button.configure(state="normal" if self.tree.selection() and not self.running else "disabled")
        self.preview_button.configure(state="normal" if path else "disabled")
        if self.preview is not None and self.preview.winfo_exists():
            self.preview.select(path)

    def show_preview(self):
        path = self.selected_path()
        if path is None:
            return
        if self.preview is None or not self.preview.winfo_exists():
            self.preview = FilePreview(self, lambda p: self.open_document(p, self.source, self))
        self.preview.select(path)
        self.preview.lift()

    def open_selected(self):
        if self.running or not self.result or not self.tree.selection():
            return
        rel = self.tree.item(self.tree.selection()[0], "values")[1]
        self.open_document(rel, self.source, self)

    def open_document(self, rel, source, parent):
        try:
            source = source.resolve()
            path = (source / rel).resolve()
            if source not in path.parents or not path.is_file():
                messagebox.showwarning(tr("Öffnen"), tr("Datei nicht vorhanden oder außerhalb des Quellordners."), parent=parent)
                return
            os.startfile(str(path))
        except (OSError, AttributeError, RuntimeError) as exc:
            messagebox.showerror(tr("Öffnen"), str(exc), parent=parent)

    def render_results(self):
        self.tree.delete(*self.tree.get_children())
        self.open_button.configure(state="disabled")
        self.preview_button.configure(state="disabled")
        if self.preview is not None and self.preview.winfo_exists():
            self.preview.select(None)
        index = 0
        for c in (self.result or {}).get("changes", []):
            if self.filter.current() > 0 and self.filter_categories[self.filter.current()] != c["category"]:
                continue
            total = lambda r: format_number(sum((r or {}).get("fonts", {}).values()))
            self.tree.insert("", "end", values=(category_label(c["category"]), c["path"], total(c["before"]), total(c["after"])), tags=row_tags(index))
            index += 1

    def pick(self):
        p = filedialog.askdirectory(title=tr("Ordner mit TB2-/TBL-Dateien auswählen"), initialdir=self.rootdir.get() or None)
        if p and validate_directory(self, p, "last_folder"):
            self.rootdir.set(p)
            self.entry.remember(p)
    def close(self):
        if self.running:
            self.cancel_scan()
            self.status_localized.set(lambda: tr("Abbruch angefordert. Nach Ende erneut schließen."))
        else:
            self.destroy()
    def cancel_scan(self):
        self.stop.set()
        if self.active_button is not None:
            self.active_button.configure(state="disabled", text=tr("Abbruch läuft …"))

    def start(self, comparison):
        if self.running: return
        if not self.rootdir.get().strip() or not Path(self.rootdir.get()).is_dir():
            messagebox.showerror(tr("Ordner"), tr("Gültigen Quellordner wählen."))
            return
        if not validate_directory(self, self.rootdir.get().strip(), "last_folder"):
            return
        root = Path(self.rootdir.get()).resolve()
        mode = REFERENCE_MODE
        self.entry.remember(root)
        old = None
        if comparison:
            p = filedialog.askopenfilename(filetypes=[("JSON","*.json")], initialdir=load_export_folder() or None)
            if not p: return
            try:
                with open(p,encoding="utf-8") as f: old = json.load(f)
                validate_reference(old)
                reference_root = Path(old["root"]).resolve()
                if reference_root != root:
                    if not messagebox.askyesno(
                        tr("Abweichender Quellordner"),
                        tr("Quellordner der Referenz:\n{reference}\n\n"
                           "Aktuell ausgewählter Quellordner:\n{current}\n\n"
                           "Die Dateien werden anhand ihrer relativen Pfade verglichen.\n"
                           "Möchtest du die unterschiedlichen Datenbestände trotzdem vergleichen?").format(reference=reference_root, current=root),
                        default="no", parent=self,
                    ):
                        return
                remember_export_folder(Path(p).resolve().parent)
            except Exception as e:
                messagebox.showerror(tr("Referenz"),str(e))
                return
        if comparison:
            self.operation_localized.set(lambda old=old, p=p: tr("Vorgang: Vergleich mit Referenz {version} – {name}").format(version=old.get("version", tr("unbekannt")), name=Path(p).name))
        else:
            self.operation_localized.set(lambda: tr("Vorgang: Referenz erstellen"))
        self.running = True
        self.open_button.configure(state="disabled")
        self.preview_button.configure(state="disabled")
        if self.preview is not None and self.preview.winfo_exists():
            self.preview.select(None)
        self.filter_categories = [None]
        self.filter.configure(values=(tr("Alle"),))
        self.filter.current(0)
        self.filter.configure(state="disabled")
        self.stop.clear()
        self.result = None
        self.save.configure(text=self.save_label())
        set_widget_state(self.result_controls, "disabled")
        self.save.configure(state="disabled")
        self.compact.configure(state="disabled")
        self.promote.configure(state="disabled")
        set_widget_state(self.controls, "disabled")
        self.active_button = self.compare_button if comparison else self.reference_button
        self.active_button.configure(state="normal", text=tr("Abbrechen"), command=self.cancel_scan)
        self.tree.delete(*self.tree.get_children())
        self.status_localized.set(lambda: tr("Dateien werden ermittelt …"))
        self.progress.configure(value=0)
        def worker():
            try:
                new = scan(root,mode,self.stop,self.events.put)
                if new is None or self.stop.is_set():
                    self.events.put(("done",None,root))
                else:
                    result = new if old is None else dict(reference_version=old["version"], reference_parser_hashes=old.get("parser_hashes"), current=new, changes=compare(old,new), resource_comparison=compare_resources(old,new))
                    self.events.put(("done",result,root))
            except Exception as e:
                self.events.put(("error",str(e)))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            while True:
                e = self.events.get_nowait()
                if e[0] == "progress":
                    self.progress.configure(maximum=max(1,e[2]),value=e[1])
                    self.status_localized.set(lambda e=e: tr("{current} von {total} Dateien analysiert ({percent} %)").format(current=format_number(e[1]), total=format_number(e[2]), percent=format_number(100 * e[1] / e[2], 1)))
                else:
                    self.running = False
                    self.filter.configure(state="readonly")
                    self.active_button = None
                    self.reference_button.configure(text=tr("Referenz erstellen"), command=lambda: self.start(False))
                    self.compare_button.configure(text=tr("Vergleich starten"), command=lambda: self.start(True))
                    set_widget_state(self.controls, "normal")
                    if e[0] == "error":
                        self.status_localized.set(lambda e=e: e[1])
                        continue
                    self.result,self.source = e[1:]
                    if self.result is None:
                        self.status_localized.set(lambda: tr("Abgebrochen – kein Ergebnis gespeichert."))
                        continue
                    set_widget_state(self.result_controls, "normal")
                    self.save.configure(state="normal", text=self.save_label())
                    self.compact.configure(state="normal" if "changes" in self.result else "disabled")
                    self.promote.configure(state="normal" if "changes" in self.result else "disabled")
                    current = self.result.get("current",self.result)
                    changes = self.result.get("changes",[])
                    counts = Counter(c["category"] for c in changes)
                    self.status_localized.set(lambda current=current, counts=counts: tr("{files} Dateien | {seconds} s | {errors} Ordnerfehler | ").format(files=format_number(len(current["files"])), seconds=format_number(current["seconds"], 2), errors=format_number(len(current["walk_errors"]))) + ((" | ".join(f"{category_label(k)}: {format_number(v)}" for k, v in counts.items()) or tr("{count} Abweichungen").format(count=format_number(0))) if "changes" in self.result else tr("Referenz bereit")))
                    self.filter_categories = [None, *sorted(counts)]
                    self.filter.configure(values=(tr("Alle"), *(category_label(c) for c in self.filter_categories[1:])))
                    self.filter.current(0)
                    self.render_results()
        except queue.Empty:
            pass
        self.after(100,self.poll)
    def save_label(self):
        if self.result is not None and "changes" in self.result:
            return tr("Vergleichsbericht speichern")
        return tr("Referenz speichern")

    def export(self, compact=False, *, as_reference=False):
        if self.running or self.result is None:
            return
        if as_reference:
            if "changes" not in self.result:
                return
            payload = self.result["current"]
            prefix = tr("Referenz")
        elif compact:
            payload = compact_report(self.result)
            prefix = tr("Kompaktbericht")
        elif "changes" in self.result:
            payload = self.result
            prefix = tr("Vergleichsbericht")
        else:
            payload = self.result
            prefix = tr("Referenz")
        filename = f"{prefix}-{datetime.now():%Y-%m-%d-%H-%M}.json"
        p = filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")], initialdir=load_export_folder() or None, initialfile=filename)
        if p:
            try:
                save_new(p,self.source,payload)
                remember_export_folder(Path(p).resolve().parent)
                self.status_localized.set(lambda p=p: tr("Gespeichert: {path}").format(path=p))
            except Exception as e:
                messagebox.showerror(tr("Speichern"),str(e))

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
