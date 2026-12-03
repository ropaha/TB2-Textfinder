"""Grouped resource issues and affected documents."""
import os
import tkinter as tk
from tkinter import ttk, messagebox

from tb2.result_rows import configure_result_rows, row_tags
from tb2.window_position import center_window
from tb2.app_identity import apply_window_icon
from tb2.i18n import _ as tr
from tb2.formatting import format_number

def resource_labels():
    return {"not_in_catalog": tr("Fehlend"), "ambiguous": tr("Mehrdeutig"),
            "unknown": tr("Nicht überprüfbar")}


def show_resources(parent, report, details):
    dialog = tk.Toplevel(parent)
    dialog.title(tr("Ressourcenprüfung – Signum Analyzer"))
    center_window(dialog, 1050, 550, parent=parent)
    apply_window_icon(dialog)
    body = ttk.Frame(dialog, padding=12)
    body.pack(fill="both", expand=True)
    counts = report["resource_counts"]
    labels = resource_labels()
    kinds = {"Schrift": tr("Schrift"), "Stein": tr("Stein"),
             "Ornament": tr("Ornament"), "Baustein": tr("Baustein")}
    summary = " | ".join(f"{label}: {format_number(counts.get(key, 0))}" for key, label in labels.items())
    ttk.Label(body, text=tr("{summary} (Referenzen)").format(summary=summary)).pack(anchor="w")
    if report["resource_errors"] or not report["complete"]:
        ttk.Label(body, text=tr("Prüfung teilweise unvollständig; fehlende Verzeichnisse oder Abbruch beachten.")).pack(anchor="w")
    groups = {}
    for path, ref in details:
        key = (ref["kind"], ref["path"].casefold(), ref["status"])
        group = groups.setdefault(key, (ref["path"], set()))
        group[1].add(path)
    tree = ttk.Treeview(body, columns=("kind", "status", "count"), show="tree headings")
    tree.heading("#0", text=tr("Ressource / betroffene Datei"))
    for key, title in (("kind", tr("Typ")), ("status", tr("Status")), ("count", tr("Dateien"))):
        tree.heading(key, text=title)
        tree.column(key, width=120, stretch=False)
    tree.column("#0", width=650)
    configure_result_rows(tree)
    scroll = ttk.Scrollbar(body, command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    tree.pack(fill="both", expand=True, pady=8)
    paths = {}
    for i, ((kind, _, status), (name, files)) in enumerate(sorted(groups.items())):
        item = tree.insert("", "end", text=name, values=(kinds.get(kind, kind), labels[status], format_number(len(files))), tags=row_tags(i))
        for path in sorted(files, key=str.casefold):
            child = tree.insert(item, "end", text=path)
            paths[child] = path

    def open_file(event=None):
        selected = tree.identify_row(event.y) if event else next(iter(tree.selection()), "")
        if selected in paths:
            try:
                os.startfile(paths[selected])
            except (OSError, AttributeError):
                messagebox.showerror(tr("Öffnen"), tr("Datei konnte nicht geöffnet werden."), parent=dialog)

    tree.bind("<Double-1>", open_file)
    ttk.Button(body, text=tr("Schließen"), command=dialog.destroy).pack(side="right")
    open_button = ttk.Button(body, text=tr("Datei öffnen"), command=open_file, state="disabled")
    open_button.pack(side="right", padx=8)

    def selection_changed(_event):
        selected = tree.selection()
        open_button.configure(state="normal" if len(selected) == 1 and selected[0] in paths else "disabled")

    tree.configure(selectmode="browse")
    tree.bind("<<TreeviewSelect>>", selection_changed)
