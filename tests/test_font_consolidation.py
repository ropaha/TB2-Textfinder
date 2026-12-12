from tb2.font_consolidation import consolidate_fonts
from tb2.resource_catalog import scan_resources


def catalog(tmp_path, files):
    for name, data in files.items():
        path = tmp_path / "FNT" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return scan_resources(tmp_path)


def test_shallowest_name_even_if_unused(tmp_path):
    data = catalog(tmp_path, {"Z.FN3": b"a", "A/OLD.FN3": b"a", "B/COPY.FN2": b"a"})
    counts = {"A\\OLD": 5, "B\\COPY": 7, "UNKNOWN": 3}
    assert consolidate_fonts(counts, data) == {"Z": 12, "UNKNOWN": 3}
    assert sum(counts.values()) == 15


def test_tie_break_and_different_hashes(tmp_path):
    data = catalog(tmp_path, {"B.FN3": b"a", "A.FN3": b"a", "SUB/A.FN3": b"b"})
    assert consolidate_fonts({"B": 4, "A": 1, "SUB\\A": 2}, data) == {"A": 5, "SUB\\A": 2}


def test_ambiguous_names_and_system_fonts(tmp_path):
    data = catalog(tmp_path, {"A.FN3": b"a", "A.FN2": b"b", "B.FN3": b"a", "SUB/C.FN3": b"a"})
    counts = {"A": 2, "SUB\\C": 3, "C": 4, "TTF\\ARIAL": 5}
    assert consolidate_fonts(counts, data) == {"A": 2, "B": 3, "C": 4, "TTF\\ARIAL": 5}
    assert consolidate_fonts(counts, None) == counts
    data["errors"] = ["read error"]
    assert consolidate_fonts(counts, data) == counts
