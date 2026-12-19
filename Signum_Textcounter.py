"""Read-only experimental Signum inventory counter."""
from __future__ import annotations
import queue
import threading
from time import perf_counter
from collections import Counter
from tb2.directory_validation import validate_directory
from tb2.scanner import discover_files
from tb2.version import APP_VERSION
from tb2.build_identity import window_title
from tb2 import dialogs
from tb2.formatting import format_number
from tb2.i18n import _ as tr
from tb2.i18n import LanguageBindings, LocalizedText, set_language
from tb2.settings_dialog import show_settings
from tb2.help_viewer import open_help
from tb2.resource_notice import ResourceNotice
from tb2.resource_catalog import load_catalog
from tb2.font_consolidation import group_fonts, group_labels
from tb2.widget_state import set_widget_state
from tb2.result_rows import configure_result_rows, row_tags, update_sort_headings, next_sort
from tb2.folder_combobox import FolderCombobox
from tb2.settings import load_last_folder, load_option, bind_option
from tb2.window_geometry import remember_window
from tb2.app_identity import configure_app_identity, apply_window_icon
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from tb2.unsupported_files import unsupported_file
from tb2.unsupported_dialog import show_unsupported_files
from tb2.counter import structural_counter_lines, add_font_count
from tb2.glyph_validation import load_font_index
APP_TITLE = 'Signum Textcounter'
def info_text():
    return tr('Zählt erkannte Schriftzeichen je Schriftart in TB2- und TBL-Dateien. Leerzeichen werden nicht gezählt. Erkannte JPEG-Bereiche werden übersprungen. Die Erkennung ist noch nicht vollständig. Quelldateien werden ausschließlich binär gelesen.')

def scan(root, recursive, stop, events):
    counts, unsupported = Counter(), []
    files = lines_total = uncertain = errors = 0
    def walk_error(exc):
        events.put(("error", str(exc)))
    try:
        font_index = load_font_index(load_option("signum_root", ""))
        paths, _ = discover_files(root, recursive, stop, walk_error)
        if stop.is_set():
            return
        total = len(paths)
        events.put(("discovered", total))
        for path in paths:
            if stop.is_set():
                return
            files += 1
            try:
                with path.open("rb") as source:
                    data = source.read()
                entry = unsupported_file(path, data)
                if entry is not None:
                    unsupported.append(entry)
                lines, warnings = structural_counter_lines(data, font_index=font_index)
                lines_total += len(lines)
                if warnings:
                    uncertain += 1
                for font, glyphs in lines:
                    add_font_count(counts, font, glyphs)
            except Exception as exc:
                errors += 1
                events.put(("error", f"{path}: {exc}"))
            if files == 1 or files % 10 == 0 or files == total:
                events.put(("progress", files, total))
    except Exception as exc:
        errors += 1
        events.put(("error", str(exc)))
    finally:
        if unsupported:
            events.put(("unsupported_files", unsupported))
        events.put(("done", dict(counts), files, lines_total, uncertain, errors, stop.is_set()))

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
        self.recursive.set(load_option("recursive", True))
        if language_changed:
            self.update_sort_headings()
        self.render_results()
        self.status_localized.refresh()

    def __init__(self):
        configure_app_identity("ropaha.SignumTextcounter")
        super().__init__()
        self.language_bindings = LanguageBindings()
        apply_window_icon(self)
        self.title(window_title(APP_TITLE, APP_VERSION))
        self.minsize(720, 480)
        remember_window(self, "textcounter")
        self.folder = tk.StringVar(value=load_last_folder())
        self.recursive = tk.BooleanVar(value=load_option("recursive", True))
        bind_option(self.recursive, "recursive")
        self.status_localized = LocalizedText(tk.StringVar(), lambda: tr("Bereit. Ordner auswählen und Zählung starten."))
        self.status = self.status_localized.variable
        self.language_bindings.bind(self.status_localized.refresh)
        self.summary_localized = LocalizedText(tk.StringVar(), lambda: tr("Noch keine Ergebnisse."))
        self.summary = self.summary_localized.variable
        self.language_bindings.bind(self.summary_localized.refresh)
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.running = False
        self.access_issues = []
        self.exit_after_scan = False
        self.protocol("WM_DELETE_WINDOW", self.request_exit)
        frame = ttk.Frame(self, padding=14)
        frame.pack(fill="both", expand=True)
        self._localized(ttk.Label, frame, text=lambda: tr("Ordner:")).grid(row=0, column=0, sticky="w")
        self.entry = FolderCombobox(frame, textvariable=self.folder)
        self.entry.grid(row=0, column=1, sticky="ew", padx=10)
        self.choose_button = self._localized(ttk.Button, frame, text=lambda: tr("Signum-TBL-Ordner …"), command=self.choose)
        self.choose_button.grid(row=0, column=2)
        actions = ttk.Frame(frame)
        actions.grid(row=3, column=0, columnspan=3, sticky="w", pady=(12,10))
        self.button = self._localized(ttk.Button, actions, text=lambda: tr("Zählen"), command=self.start, state="disabled")
        self.button.pack(side="left")
        self.clear_button = self._localized(ttk.Button, actions, text=lambda: tr("Leeren"), command=self.clear, state="disabled")
        self.clear_button.pack(side="left", padx=8)
        self.toggle_groups_button = ttk.Button(actions, text=tr("Alle aufklappen"),
            command=self.toggle_groups, state="disabled")
        self.toggle_groups_button.pack(side="left", padx=(0, 8))
        self.language_bindings.bind(self.refresh_group_button)
        self.issues_button = self._localized(ttk.Button, actions, text=lambda: tr("Zugriffsprobleme"), command=self.show_access_issues, state="disabled")
        
        self.progress = ttk.Progressbar(frame, mode="determinate")
        self.progress.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(0,7))
        ttk.Label(frame, textvariable=self.status).grid(row=5, column=0, columnspan=3, sticky="w")
        ttk.Label(frame, textvariable=self.summary, wraplength=680).grid(row=6, column=0, columnspan=3, sticky="w", pady=(4,8))
        results = ttk.Frame(frame)
        results.grid(row=7, column=0, columnspan=3, sticky="nsew")
        results.columnconfigure(0, weight=1)
        results.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(results, columns=("count",), show="tree headings")
        configure_result_rows(self.tree, total=True)
        for event in ("<<TreeviewOpen>>", "<<TreeviewClose>>"):
            self.tree.bind(event, lambda _: self.after_idle(self.refresh_group_button), add="+")
        self.result_counts = {}
        self.has_results = False
        self.sort_column = "count"
        self.sort_descending = True
        self.update_sort_headings()
        self.tree.column("#0", width=450, anchor="w")
        self.tree.column("count", width=150, anchor="e", stretch=False)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(results, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        footer = ttk.Frame(frame)
        footer.grid(row=8, column=0, columnspan=3, sticky="ew", pady=(10,0))
        self._localized(ttk.Button, footer, text=lambda: tr("Programm beenden"), command=self.request_exit).pack(side="right")
        self.settings_button = self._localized(ttk.Button, footer, text=lambda: tr("Einstellungen"), command=self.open_settings)
        self.settings_button.pack(side="right", padx=(0, 8))
        self._localized(ttk.Button, footer, text=lambda: tr("Info"), command=self.show_info).pack(side="right", padx=(0,8))
        self._localized(ttk.Button, footer, text=lambda: tr("Hilfe"), command=lambda: open_help(self, "textcounter")).pack(side="left")
        self.bind("<F1>", lambda event: open_help(self, "textcounter"))
        self.resource_notice = ResourceNotice(footer)
        self.language_bindings.bind(self.resource_notice.refresh)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(7, weight=1)
        self.folder.trace_add("write", self.update_button)
        self.update_button()
        self.after(100, self.poll)

    def choose(self):
        selected = filedialog.askdirectory(title=tr("Ordner mit TB2-/TBL-Dateien auswählen"), initialdir=self.folder.get() or None)
        if selected and validate_directory(self, selected, "last_folder"):
            self.folder.set(selected)
            self.entry.remember(selected)

    def update_button(self, *_):
        if not self.running:
            self.button.configure(state="normal" if self.folder.get().strip() else "disabled")

    def update_sort_headings(self):
        update_sort_headings(self.tree, (("#0", tr("Schriftart")), ("count", tr("Zeichenanzahl"))),
                             self.sort_column, self.sort_descending, self.sort_results)

    def sort_results(self, column):
        if self.running:
            return
        self.sort_column, self.sort_descending = next_sort(
            column, self.sort_column, self.sort_descending, column == "count")
        self.update_sort_headings()
        self.render_results()

    def display_groups(self):
        catalog = load_catalog()
        root = load_option("signum_root", "")
        if not catalog or not root or Path(catalog["resource_root"]) != Path(root):
            catalog = None
        return group_fonts(self.result_counts, catalog)

    def expandable_groups(self):
        return [item for item in self.tree.get_children() if self.tree.get_children(item)]

    def refresh_group_button(self):
        groups = self.expandable_groups()
        all_open = bool(groups) and all(self.tree.item(item, "open") for item in groups)
        self.toggle_groups_button.configure(
            text=tr("Alle zuklappen") if all_open else tr("Alle aufklappen"),
            state="normal" if groups else "disabled")

    def toggle_groups(self):
        groups = self.expandable_groups()
        opened = not all(self.tree.item(item, "open") for item in groups)
        for item in groups:
            self.tree.item(item, open=opened)
        self.refresh_group_button()

    def render_results(self):
        opened = {item for item in self.tree.get_children()
                  if self.tree.item(item, "open")}
        for item in self.tree.get_children():
            self.tree.delete(item)
        if not self.has_results:
            return
        groups = self.display_groups()
        labels = group_labels(groups)
        rows = sorted(groups.items(), key=lambda x: (labels[x[0]].casefold(), x[0].casefold()))
        if self.sort_column == "count":
            rows.sort(key=lambda x: sum(x[1].values()), reverse=self.sort_descending)
        elif self.sort_descending:
            rows.reverse()
        self.tree.insert("", "end", text=tr("GESAMT (erkannte Zeichen)"),
                         values=(format_number(sum(self.result_counts.values())),), tags=("row_total",))
        for index, (font, members) in enumerate(rows):
            tags = row_tags(index)
            parent = self.tree.insert("", "end", iid="font:" + font, text=labels[font],
                values=(format_number(sum(members.values())),), tags=tags, open=("font:" + font) in opened)
            if len(members) > 1 or font not in members:
                children = sorted(members.items(), key=lambda x: (x[0].casefold(), x[0]))
                if self.sort_column == "count":
                    children.sort(key=lambda x: x[1], reverse=self.sort_descending)
                elif self.sort_descending:
                    children.reverse()
                for name, count in children:
                    self.tree.insert(parent, "end", text=name, values=(format_number(count),), tags=tags)
        self.refresh_group_button()

    def clear(self):
        self.result_counts = {}
        self.has_results = False
        self.sort_column = "count"
        self.sort_descending = True
        self.update_sort_headings()
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.progress.configure(mode="determinate", value=0)
        self.summary_localized.set(lambda: tr("Noch keine Ergebnisse."))
        self.status_localized.set(lambda: tr("Bereit. Ordner auswählen und Zählung starten."))
        self.access_issues.clear()
        self.clear_button.configure(state="disabled")
        self.refresh_group_button()
        self.issues_button.pack_forget()

    def start(self):
        if self.running:
            self.stop.set()
            self.button.configure(state="disabled", text=tr("Abbruch läuft …"))
            self.status_localized.set(lambda: tr("Abbruch angefordert …"))
            return
        if not self.folder.get().strip() or not Path(self.folder.get()).is_dir():
            messagebox.showwarning(tr("Ordner fehlt"), tr("Bitte einen gültigen Ordner auswählen."), parent=self)
            return
        if not validate_directory(self, self.folder.get().strip(), "last_folder"):
            return
        self.entry.remember(self.folder.get().strip())
        self.clear()
        self.started_at = perf_counter()
        self.running = True
        self.stop.clear()
        self.button.configure(text=tr("Abbrechen"))
        set_widget_state((self.entry, self.choose_button, self.settings_button), "disabled")
        self.status_localized.set(lambda: tr("Dateien werden ermittelt …"))
        self.progress.configure(mode="indeterminate", value=0)
        self.progress.start(12)
        threading.Thread(target=scan, args=(Path(self.folder.get()), self.recursive.get(), self.stop, self.events), daemon=True).start()

    def request_exit(self):
        if not self.running:
            self.destroy()
        elif messagebox.askyesno(tr("Programm beenden"), tr("Zählung abbrechen und Programm beenden?"), parent=self):
            self.exit_after_scan = True
            self.stop.set()
            self.button.configure(state="disabled", text=tr("Abbruch läuft …"))

    def poll(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "discovered":
                    total = event[1]
                    self.progress.stop()
                    self.progress.configure(mode="determinate", maximum=max(total, 1), value=0)
                    if not self.stop.is_set():
                        self.status_localized.set(lambda total=total: tr("{total} Dateien ermittelt. Zählung läuft …").format(total=format_number(total)))
                elif event[0] == "progress":
                    _, current, total = event
                    self.progress.configure(value=current)
                    if not self.stop.is_set():
                        self.status_localized.set(lambda current=current, total=total: tr("{current} von {total} Dateien analysiert ({percent} %)").format(
                            current=format_number(current), total=format_number(total),
                            percent=format_number(100 * current / total, 1)))
                elif event[0] == "error":
                    self.access_issues.append(event[1])
                elif event[0] == "unsupported_files":
                    if not self.exit_after_scan:
                        self.after_idle(show_unsupported_files, self, event[1])
                elif event[0] == "done":
                    _, counts, files, lines, uncertain, errors, cancelled = event
                    if self.exit_after_scan:
                        self.destroy()
                        return
                    elapsed = perf_counter() - self.started_at
                    duration = format_number(elapsed, 2)
                    total = sum(counts.values())
                    self.result_counts = counts
                    self.has_results = True
                    self.render_results()
                    self.status_localized.set(lambda cancelled=cancelled, files=files, counts=counts, total=total, elapsed=elapsed: tr("{state}: {files} Dateien | {fonts} Schriftarten | {characters} Zeichen | Dauer: {duration} s").format(
                        state=tr("Abgebrochen") if cancelled else tr("Fertig"), files=format_number(files),
                        fonts=format_number(len(self.display_groups())), characters=format_number(total), duration=format_number(elapsed, 2)))
                    self.summary_localized.set(lambda lines=lines, uncertain=uncertain, errors=errors: tr("{lines} erkannte Zeilen | {uncertain} unsichere Dateien | {errors} Dateifehler | {issues} Fehlermeldungen. Ergebnis möglicherweise unvollständig.").format(
                        lines=format_number(lines), uncertain=format_number(uncertain), errors=format_number(errors),
                        issues=format_number(len(self.access_issues))))
                    self.running = False
                    self.progress.stop()
                    self.progress.configure(mode="determinate", value=files)
                    self.button.configure(text=tr("Zählen"))
                    self.clear_button.configure(state="normal")
                    if self.access_issues:
                        self.issues_button.configure(state="normal")
                        self.issues_button.pack(side="left")
                    else:
                        self.issues_button.pack_forget()
                    set_widget_state((self.entry, self.choose_button, self.settings_button), "normal")
                    self.update_button()
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def show_info(self):
        dialogs.show_info(self, APP_TITLE, info_text())

    def show_access_issues(self):
        dialogs.show_access_issues(self, APP_TITLE, self.access_issues, tr("Zugriffs- und Lesefehler"))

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
