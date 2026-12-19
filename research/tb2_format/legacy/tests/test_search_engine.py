"""Tests for the GUI-independent search modules."""
from __future__ import annotations

import subprocess
import sys
import unittest

from research.tb2_format.legacy.search_engine import contains_term
from research.tb2_format.legacy.jpeg_search import contains_term_fast, search_data


class SearchEngineTests(unittest.TestCase):
    def test_plain_text_search(self):
        self.assertTrue(contains_term(b"Auftrag Hagen", "Hagen"))
        self.assertTrue(contains_term(b"Auftrag HAGEN", "Hagen"))
        self.assertFalse(contains_term(b"Auftrag Hagen", "Meyer"))

    def test_mixed_case_plaintext(self):
        for encoding in ("utf-8", "utf-16le", "latin-1"):
            for text, term in (("HaGeN", "hagen"), ("mÜlLeR", "Müller")):
                with self.subTest(encoding=encoding, text=text):
                    data = text.encode(encoding)
                    self.assertTrue(contains_term(data, term))
                    self.assertTrue(contains_term_fast(data, term))
                    self.assertFalse(contains_term(data, term, True))
                    self.assertTrue(contains_term(data, text, True))
                    self.assertFalse(contains_term(data, term + "x"))
                    self.assertTrue(search_data(data, term, False, True))
                    self.assertFalse(search_data(data, term, True, True))

    def test_search_modules_do_not_import_the_gui(self):
        for module in (
            "research.tb2_format.legacy.search_engine",
            "research.tb2_format.legacy.whole_words",
            "tb2.jpeg_fast",
        ):
            with self.subTest(module=module):
                code = (
                    "import importlib, sys; "
                    "importlib.import_module(sys.argv[1]); "
                    "assert 'tkinter' not in sys.modules; "
                    "assert 'Signum_Textfinder' not in sys.modules"
                )
                result = subprocess.run(
                    [sys.executable, "-c", code, module],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
