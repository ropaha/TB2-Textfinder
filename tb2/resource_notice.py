"""Shared footer notice for disabled automatic resource checks."""
from tkinter import ttk

from tb2.i18n import _
from tb2.settings import load_option


class ResourceNotice(ttk.Label):
    def __init__(self, parent):
        super().__init__(parent, foreground="#b45309")
        self.refresh()

    def refresh(self):
        self.configure(text=_("Automatische Ressourcenprüfung deaktiviert"))
        if load_option("resource_auto_check", True):
            self.pack_forget()
        else:
            self.pack(side="left", anchor="w", padx=(0, 8))
