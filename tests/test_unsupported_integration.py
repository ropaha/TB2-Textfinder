from queue import Queue
from threading import Event
from types import SimpleNamespace

from Signum_Textcounter import scan
from Signum_Textfinder import App as Finder
from tb2.analyzer import analyze


def test_counter_reports_unknown(tmp_path):
    path = tmp_path / "unknown.TBL"
    path.write_bytes(bytes.fromhex("1511cdab"))
    events = Queue()
    scan(tmp_path, True, Event(), events)
    items = list(events.queue)
    assert items[-1][0] == "done"
    assert items[-2][0] == "unsupported_files"
    assert items[-2][1][0].path == str(path)


def test_analyzer_reports_unknown(tmp_path):
    path = tmp_path / "unknown.TBL"
    path.write_bytes(bytes.fromhex("1511cdab"))
    entries = []
    analyze(tmp_path, unsupported_files=entries)
    assert len(entries) == 1
    assert entries[0].signature == "ABCD1115"


def test_finder_reports_unknown(tmp_path):
    path = tmp_path / "unknown.TBL"
    path.write_bytes(bytes.fromhex("1511cdab"))
    app = SimpleNamespace(events=Queue(), cancel_scan_event=Event())
    Finder._scan_worker(app, [path], "Test", False, False)
    items = list(app.events.queue)
    assert items[-1][0] == "finished"
    assert items[-2][0] == "unsupported_files"
    assert items[-2][1][0].path == str(path)
