import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tb2.directory_validation import missing_root_directories, is_tbl_directory, validate_directory


class DirectoryValidationTests(unittest.TestCase):
    def test_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("tbl", "Fnt", "STN", "bau"):
                (root / name).mkdir()
            (root / "ORN").touch()
            self.assertEqual(missing_root_directories(root), ("ORN",))
            (root / "ORN").unlink()
            (root / "ORN").mkdir()
            self.assertEqual(missing_root_directories(root), ())

    def test_tbl(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tbl = root / "tBl"
            child = tbl / "2026"
            child.mkdir(parents=True)
            backup = root / "TBL_Backup"
            backup.mkdir()
            self.assertTrue(is_tbl_directory(tbl))
            self.assertTrue(is_tbl_directory(child))
            self.assertFalse(is_tbl_directory(root))
            self.assertFalse(is_tbl_directory(backup))
            self.assertFalse(is_tbl_directory(tbl / "missing"))

    @patch("tb2.directory_validation.messagebox.showerror")
    def test_invalid_selection(self, error):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(validate_directory(None, tmp, "signum_root"))
            self.assertFalse(validate_directory(None, tmp, "last_folder"))
            self.assertEqual(error.call_count, 2)
