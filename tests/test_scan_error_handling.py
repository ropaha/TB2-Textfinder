"""A bad file must not terminate a batch scan."""
from queue import Queue
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch

from Signum_Textfinder import App
from Signum_Textcounter import scan
from tb2.analyzer import analyze
from tb2.document_model import Document, ParseStatus, TextGroup, TextLine, Glyph


def test_finder_continues_after_parser_error(tmp_path):
    paths = [tmp_path / f"{i}.TB2" for i in range(3)]
    for path in paths:
        path.write_bytes(b"test")
    worker = SimpleNamespace(events=Queue(), cancel_scan_event=Event())
    with patch("Signum_Textfinder.search_bytes",
               side_effect=[True, IndexError("bad record"), True]):
        App._scan_worker(worker, paths, "test", False, False)
    events = list(worker.events.queue)
    assert ("file_error", f"{paths[1]}: IndexError: bad record") in events
    finished = events[-1]
    assert finished[0] == "finished"
    assert finished[1] == [str(paths[0].resolve()), str(paths[2].resolve())]
    assert finished[2:4] == (3, 1)
    assert finished[5:] == (3, False)


def test_counter_continues_after_parser_error(tmp_path):
    paths = [tmp_path / f"{i}.TB2" for i in range(3)]
    for path in paths:
        path.write_bytes(b"test")
    events = Queue()
    with patch("Signum_Textcounter.discover_files", return_value=(paths, 1)), \
         patch("Signum_Textcounter.structural_counter_lines",
               side_effect=[([("FONT", b"A")], []), IndexError("bad record"),
                            ([("FONT", b"B")], [])]):
        scan(tmp_path, True, Event(), events)
    result = list(events.queue)
    assert ("error", f"{paths[1]}: bad record") in result
    assert result[-1] == ("done", {"FONT": 2}, 3, 2, 0, 1, False)


def document(code):
    return Document("ABCD1114", ParseStatus.COMPLETE,
                    (TextGroup(0, (TextLine("FONT", 0, (Glyph(code, 0, 1),)),)),))


def test_analyzer_continues_after_parser_error(tmp_path):
    paths = [tmp_path / f"{i}.TB2" for i in range(3)]
    for path in paths:
        path.write_bytes(b"test")
    with patch("tb2.analyzer.discover_files", return_value=(paths, 1)), \
         patch("tb2.analyzer.parse_document",
               side_effect=[document(65), IndexError("bad record"), document(66)]):
        report = analyze(tmp_path)
    assert report["totals"]["processed"] == 3
    assert report["totals"]["characters"] == 2
    assert report["errors"] == {"analysis_error": 1}
    assert not report["complete"]
