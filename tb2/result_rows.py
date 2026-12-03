"""Consistent result row styling for the TB2 tools."""
import tkinter.font as tkfont
from tkinter import ttk


def configure_result_rows(tree, *, total=False):
    tree.tag_configure("row_even", background="#ffffff")
    tree.tag_configure("row_odd", background="#f0f0f0")
    if total:
        font = ttk.Style(tree).lookup("Treeview", "font") or "TkDefaultFont"
        tree._total_row_font = tkfont.Font(root=tree, font=font)
        tree._total_row_font.configure(weight="bold")
        tree.tag_configure("row_total", background="#d6e3f0", font=tree._total_row_font)


def row_tags(index, *extra):
    return ("row_odd" if index % 2 else "row_even", *extra)


def update_sort_headings(tree, headings, column, descending, on_sort):
    """Render the active sort arrow and bind each heading to its own column."""
    for key, label in headings:
        arrow = (" ▼" if descending else " ▲") if key == column else ""
        tree.heading(key, text=label + arrow, command=lambda col=key: on_sort(col))


def next_sort(column, current, descending, default_descending):
    """Toggle the active column or use the new column's default direction."""
    return column, not descending if column == current else default_descending
