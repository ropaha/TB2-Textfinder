"""Shared GUI widget state updates."""


def set_widget_state(widgets, state):
    for widget in widgets:
        widget.configure(state=state)
