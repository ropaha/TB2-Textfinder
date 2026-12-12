import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tb2.resource_catalog import scan_resources, save_catalog, load_catalog, refresh_catalog
from tb2.version import RESOURCE_SCHEMA_VERSION

class ResourceCatalogTests(unittest.TestCase):
    def test_recursive_inventory_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "sub").mkdir()
            (root / "sub" / "EVA4.fn3").write_bytes(b"abc")
            (root / "EVA4.FN3").write_bytes(b"x")
            (root / "test.ORN").write_bytes(b"")
            (root / "ignore.TB2").write_bytes(b"")
            progress = []
            data = scan_resources(root, progress=lambda done, total: progress.append((done, total)))
            self.assertEqual(data["schema"], RESOURCE_SCHEMA_VERSION)
            self.assertEqual(progress, [(0, 3), (1, 3), (2, 3), (3, 3)])
            self.assertEqual(len(data["resources"]["FN3"]), 2)
            self.assertEqual(data["resources"]["ORN"][0]["size"], 0)
            self.assertIn({"name": "EVA4.fn3", "path": "sub/EVA4.fn3", "size": 3, "mtime_ns": (root / "sub" / "EVA4.fn3").stat().st_mtime_ns, "sha256": hashlib.sha256(b"abc").hexdigest()}, data["resources"]["FN3"])
            self.assertEqual(sum(map(len, data["resources"].values())), 3)
            self.assertEqual(data["errors"], [])
            path = root / "settings" / "resources.json"
            with patch("tb2.resource_catalog.catalog_path", return_value=path):
                self.assertIsNone(load_catalog())
                save_catalog(data)
                self.assertEqual(load_catalog(), data)
                legacy = dict(data, schema=1)
                path.write_text(json.dumps(legacy), encoding="utf-8")
                self.assertIsNone(load_catalog())
                path.write_text("invalid", encoding="utf-8")
                self.assertIsNone(load_catalog())

    def test_incremental_refresh(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "resources.json"
            unchanged = root / "a.FNT"
            changed = root / "b.FNT"
            deleted = root / "c.ORN"
            for file in (unchanged, changed, deleted):
                file.write_bytes(b"old")
            first = refresh_catalog(root, path=path)
            with patch("tb2.resource_catalog.hashlib.sha256", wraps=hashlib.sha256) as digest:
                self.assertEqual(refresh_catalog(root, path=path), first)
                self.assertEqual(digest.call_count, 0)
                changed.write_bytes(b"new content")
                deleted.unlink()
                (root / "d.BAU").write_bytes(b"added")
                second = refresh_catalog(root, path=path)
                self.assertEqual(digest.call_count, 2)
            self.assertEqual(second["resources"]["ORN"], [])
            self.assertEqual(len(second["resources"]["BAU"]), 1)
            self.assertEqual(second["resources"]["FNT"][0], first["resources"]["FNT"][0])
            self.assertEqual(second["resources"]["FNT"][1]["sha256"], hashlib.sha256(b"new content").hexdigest())
            save_catalog(dict(second, schema=2), path)
            with patch("tb2.resource_catalog.hashlib.sha256", wraps=hashlib.sha256) as digest:
                self.assertEqual(refresh_catalog(root, path=path)["schema"], RESOURCE_SCHEMA_VERSION)
                self.assertEqual(digest.call_count, 3)

    def test_forced_refresh_rehashes_unchanged_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "resources.json"
            (root / "dummy.ORN").write_bytes(b"test")
            refresh_catalog(root, path=path)
            with patch("tb2.resource_catalog.hashlib.sha256", wraps=hashlib.sha256) as digest:
                refresh_catalog(root, path=path, force=True)
                self.assertEqual(digest.call_count, 1)

    def test_failed_refresh_preserves_catalog(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "resources.json"
            first = refresh_catalog(root, path=path)
            with patch("tb2.resource_catalog.iter_resource_files") as walk:
                def fail(root, extensions, errors):
                    errors.append("unreadable directory")
                    return []
                walk.side_effect = fail
                with self.assertRaises(OSError):
                    refresh_catalog(root, path=path)
            self.assertEqual(load_catalog(path), first)

if __name__ == "__main__":
    unittest.main()
