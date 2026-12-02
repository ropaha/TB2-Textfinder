import json
import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

from tb2.analyzer import analyze, warning_code


class AnalyzerTests(unittest.TestCase):
    def test_aggregate_excludes_private_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "PRIVATE_CUSTOMER.TB2").write_bytes(b"PRIVATE_TEXT")
            with patch("tb2.analyzer.counter_lines", return_value=(
                    [("PRIVATE_FONT", b"ABC\xfa")], ["PRIVATE_WARNING"])):
                details = []
                report = analyze(root, details=details)
            self.assertEqual(details, [(str(root / "PRIVATE_CUSTOMER.TB2"), "unknown", 3, 1, True, ("other",))])
            self.assertEqual(report["warning_counts"], {"other": 1})
            self.assertEqual(report["format_warning_counts"], {"unknown": {"other": 1}})
            self.assertTrue(report["complete"])
            self.assertEqual(report["totals"]["characters"], 3)
            self.assertEqual(report["totals"]["lines"], 1)
            self.assertNotIn("PRIVATE", json.dumps(report))
            self.assertNotIn(str(root), json.dumps(report))

    def test_warning_categories(self):
        for message, code in (
            ("Kein bekanntes Schriftformat gefunden: nicht als 0 Zeichen interpretieren.", "unknown_font_format"),
            ("PRIVATE_FONT: historische Zeile unvollstaendig.", "incomplete_historical_line"),
            ("PRIVATE_FONT: Sicherheitslimit erreicht; moeglicherweise unvollstaendig.", "safety_limit"),
            ("PRIVATE_FONT bei Offset 42: unbekannte Struktur, nicht gezaehlt.", "unknown_structure"),
            ("PRIVATE_WARNING", "other"),
        ):
            self.assertEqual(warning_code(message), code)

    def test_cancelled_scan_is_incomplete(self):
        with tempfile.TemporaryDirectory() as folder:
            stop = Event()
            stop.set()
            self.assertFalse(analyze(folder, stop)["complete"])

    def test_error_does_not_export_exception_message(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "private.TBL").write_bytes(b"abc")
            with patch("tb2.analyzer.counter_lines", side_effect=ValueError("PRIVATE")):
                report = analyze(folder)
            self.assertFalse(report["complete"])
            self.assertEqual(report["errors"], {"analysis_error": 1})
            self.assertNotIn("PRIVATE", json.dumps(report))
