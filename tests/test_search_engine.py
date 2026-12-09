"""Tests for the GUI-independent search modules."""
from __future__ import annotations

import subprocess
import sys
import unittest

from tb2.search_engine import contains_term


class SearchEngineTests(unittest.TestCase):
    def test_plain_text_search(self):
        self.assertTrue(contains_term(b"Auftrag Hagen", "Hagen"))
        self.assertTrue(contains_term(b"Auftrag HAGEN", "Hagen"))
        self.assertFalse(contains_term(b"Auftrag Hagen", "Meyer"))

    def test_search_modules_do_not_import_the_gui(self):
        for module in (
            "tb2.search_engine",
            "tb2.whole_words",
            "tb2.jpeg_fast",
        ):
            with self.subTest(module=module):
                code = (
                    "import importlib, sys; "
                    "importlib.import_module(sys.argv[1]); "
                    "assert 'tkinter' not in sys.modules; "
                    "assert 'TB2_Textfinder' not in sys.modules"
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
