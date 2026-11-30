import unittest

from tb2.resource_validation import ResourceIndex, resource_references


def field(path):
    raw = path.encode("latin-1")
    return b"\x00" + bytes([len(raw)]) + raw + b"\x00"


class ResourceValidationTests(unittest.TestCase):
    def test_catalog(self):
        groups = {ext: [] for ext in ("FNT", "FN2", "FN3", "ORN", "BAU", "STN")}
        groups["ORN"] = [{"name": "rose.orn"}]
        groups["FNT"] = [{"name": "EVA.FNT"}, {"name": "eva.fnt"}]
        catalog = {"schema": 2, "resources": groups, "errors": []}
        data = field(r"C:\STEIN\SIGNUM\ORN\ROSE.ORN") + field(r"FNT\EVA.FNT") + field(r"BAU\MISSING.BAU")
        index = ResourceIndex(catalog)
        self.assertEqual({r["status"] for r in index.check(data)}, {"found", "ambiguous", "not_in_catalog"})
        catalog["errors"] = ["unreadable directory"]
        self.assertIn("unknown", {r["status"] for r in ResourceIndex(catalog).check(data)})
        self.assertEqual({r["status"] for r in ResourceIndex(None).check(data)}, {"unknown"})

    def test_jpeg_and_unprefixed(self):
        payload = field(r"ORN\ROSE.ORN")
        jpeg = b"\xff\xd8\xff\xe0" + (len(payload) + 2).to_bytes(2, "big") + payload + b"\xff\xd9"
        self.assertEqual(resource_references(jpeg), [])
        self.assertEqual(resource_references(b"ORN\\ROSE.ORN"), [])
