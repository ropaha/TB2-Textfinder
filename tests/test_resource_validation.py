import unittest
from tb2.version import RESOURCE_SCHEMA_VERSION

from tb2.resource_validation import ResourceIndex, resource_references


def field(path):
    raw = path.encode("latin-1")
    return b"\x00" + bytes([len(raw)]) + raw + b"\x00"


class ResourceValidationTests(unittest.TestCase):
    def test_catalog(self):
        groups = {ext: [] for ext in ("FNT", "FN2", "FN3", "ORN", "BAU", "STN")}
        groups["ORN"] = [{"name": "rose.orn"}]
        groups["FNT"] = [{"name": "EVA.FNT"}, {"name": "eva.fnt"}]
        catalog = {"schema": RESOURCE_SCHEMA_VERSION, "resources": groups, "errors": []}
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


    def test_font_and_duplicate_resolution(self):
        groups = {ext: [] for ext in ("FNT", "FN2", "FN3", "ORN", "BAU", "STN")}
        groups["ORN"] = [
            {"name": "rose.orn", "path": "ORN/A/rose.orn", "sha256": "a"},
            {"name": "rose.orn", "path": "ORN/B/rose.orn", "sha256": "b"},
        ]
        index = ResourceIndex({"schema": RESOURCE_SCHEMA_VERSION, "resources": groups, "errors": []})
        self.assertEqual(index.check(field(r"ORN\A\ROSE.ORN"))[0]["status"], "found")
        self.assertEqual(index.check(field(r"ORN\ROSE.ORN"))[0]["status"], "ambiguous")
        groups["ORN"][1]["sha256"] = "a"
        self.assertEqual(index.check(field(r"ORN\ROSE.ORN"))[0]["status"], "found")
        raw = b"STRASSACKER\\SCHWERE BLOCK_1"
        data = bytearray(344 + 2 * 98)
        data[0] = len(raw)
        data[1:1+len(raw)] = raw
        data[286] = 2
        for p in (344, 442):
            data[p:p+10] = b"A\x81\x00\x00\x00\x00\x00\x81\x00\x00"
        refs = index.check(bytes(data))
        self.assertIn({"path": raw.decode(), "kind": "Schrift", "status": "not_in_catalog"}, refs)


    def test_font_paths_relative_to_fnt(self):
        groups = {ext: [] for ext in ("FNT", "FN2", "FN3", "ORN", "BAU", "STN")}
        groups["FN3"] = [
            {"name": "Eva4.fn3", "path": "FNT/Eva4.fn3", "sha256": "a"},
            {"name": "Eva4.fn3", "path": "FNT/Signum Standard/Eva4.fn3", "sha256": "a"},
            {"name": "EVA4.FN3", "path": "FNT/Demo-Antiqua/EVA4.FN3", "sha256": "b"},
            {"name": "EVA4P12.FN3", "path": "FNT/ABLAGE/EVA4P12.FN3", "sha256": "c"},
        ]
        catalog = {"schema": RESOURCE_SCHEMA_VERSION, "resources": groups, "errors": []}

        def check(name):
            raw = name.encode("latin-1")
            data = bytearray(344 + 2 * 98)
            data[0] = len(raw)
            data[1:1+len(raw)] = raw
            data[286] = 2
            for p in (344, 442):
                data[p:p+10] = b"A\x81\x00\x00\x00\x00\x00\x81\x00\x00"
            return ResourceIndex(catalog).check(bytes(data))[0]["status"]

        for name in ("EVA4", r"Signum Standard\Eva4", r"DEMO-ANTIQUA\EVA4", r"ABLAGE\EVA4P12"):
            with self.subTest(name=name):
                self.assertEqual(check(name), "found")
        self.assertEqual(check(r"Missing\EVA4"), "not_in_catalog")
        self.assertEqual(check("EVA4P12"), "not_in_catalog")
        groups["FN2"] = [{"name": "EVA4.FN2", "path": "FNT/EVA4.FN2", "sha256": "d"}]
        self.assertEqual(check("EVA4"), "ambiguous")
        groups["FN2"][0]["sha256"] = "a"
        self.assertEqual(check("EVA4"), "found")
        groups["FN2"].clear()
        groups["FN3"].pop(0)
        self.assertEqual(check("EVA4"), "not_in_catalog")
        catalog["errors"] = ["incomplete"]
        self.assertEqual(check("EVA4"), "unknown")

    def test_counted_fonts_and_explicit_resources(self):
        groups = {ext: [] for ext in ("FNT", "FN2", "FN3", "ORN", "BAU", "STN")}
        groups["FN3"] = [
            {"name": "G4.FN3", "path": "FNT/DEMO-BANDZUG/G4.FN3"},
            {"name": "EVA4.FN3", "path": "FNT/Signum Standard/EVA4.FN3"},
        ]
        groups["ORN"] = [{"name": "rose.orn"}]
        index = ResourceIndex({"schema": RESOURCE_SCHEMA_VERSION, "resources": groups, "errors": []})
        refs = index.check(field(r"ORN\ROSE.ORN"), [
            r"DEMO-BANDZUG\G4", r"demo-bandzug\g4",
            r"Signum Standard\EVA4", r"DEMO-ANTIQUA\EVA4", r"TTF\Arial",
        ])
        self.assertEqual(len(refs), 5)
        self.assertEqual({r["path"]: r["status"] for r in refs}, {
            r"ORN\ROSE.ORN": "found",
            r"DEMO-BANDZUG\G4": "found",
            r"Signum Standard\EVA4": "found",
            r"DEMO-ANTIQUA\EVA4": "not_in_catalog",
            r"TTF\Arial": "system_font",
        })

    def test_long_binary_run_and_bounded_paths(self):
        path = r"ORN\ROSE.ORN"
        data = b"A" * 400000 + field(path) + b"B" * 400000
        self.assertEqual(resource_references(data), [path])
        self.assertEqual(resource_references(b"A" * 400000 + b".ORN"), [])
        self.assertEqual(resource_references(field(r"C:\STEIN\BAU\TEST.BAU")),
                         [r"C:\STEIN\BAU\TEST.BAU"])

    def test_windows_resource_path_encoding(self):
        for raw, expected in (
            (b"ORN\\W_S\x9aFD01.ORN", "ORN\\W_SšFD01.ORN"),
            (b"ORN\\J\x84GER.ORN", "ORN\\J„GER.ORN"),
            (b"ORN\\J\xe4ger.ORN", "ORN\\Jäger.ORN"),
            (b"ORN\\A\x81\x9a.ORN", "ORN\\A\u0081š.ORN"),
        ):
            with self.subTest(raw=raw):
                data = bytes([len(raw)]) + raw
                self.assertEqual(resource_references(data), [expected])
                groups = {ext: [] for ext in ("FNT", "FN2", "FN3", "ORN", "BAU", "STN")}
                groups["ORN"] = [{"name": expected.split("\\")[-1], "path": expected}]
                index = ResourceIndex({"schema": RESOURCE_SCHEMA_VERSION, "resources": groups, "errors": []})
                self.assertEqual(index.check(data)[0]["status"], "found")
