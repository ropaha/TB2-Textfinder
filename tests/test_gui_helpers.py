from unittest.mock import Mock

from tb2.result_rows import next_sort, update_sort_headings
from tb2.widget_state import set_widget_state


def test_sort_direction():
    assert next_sort("font", "font", False, False) == ("font", True)
    assert next_sort("font", "font", True, False) == ("font", False)
    assert next_sort("count", "font", False, True) == ("count", True)
    assert next_sort("font", "count", True, False) == ("font", False)


def test_sort_headings_bind_each_column():
    tree = Mock()
    callback = Mock()
    headings = [("font", "Schriftart"), ("count", "Zeichen")]
    update_sort_headings(tree, headings, "count", True, callback)
    first, second = tree.heading.call_args_list
    assert first.args == ("font",)
    assert first.kwargs["text"] == "Schriftart"
    assert second.kwargs["text"] == "Zeichen ▼"
    first.kwargs["command"]()
    second.kwargs["command"]()
    assert [call.args for call in callback.call_args_list] == [("font",), ("count",)]
    update_sort_headings(tree, headings, "font", False, callback)
    assert tree.heading.call_args_list[-2].kwargs["text"] == "Schriftart ▲"


def test_widget_state():
    widgets = [Mock(), Mock()]
    for state in ("disabled", "normal"):
        set_widget_state(widgets, state)
        for widget in widgets:
            widget.configure.assert_called_with(state=state)
