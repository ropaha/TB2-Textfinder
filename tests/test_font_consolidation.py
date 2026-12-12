from tb2.font_consolidation import consolidate_fonts, group_fonts, group_labels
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


def test_group_members_preserve_original_counts(tmp_path):
    data = catalog(tmp_path, {"A.FN3": b"a", "SUB/B.FN3": b"a", "C.FN3": b"c"})
    counts = {"A": 5, "SUB\\B": 7, "C": 3, "UNKNOWN": 0}
    groups = group_fonts(counts, data)
    assert groups == {"A": {"A": 5, "SUB\\B": 7}, "C": {"C": 3}, "UNKNOWN": {"UNKNOWN": 0}}
    assert {name: count for members in groups.values() for name, count in members.items()} == counts
    assert group_fonts(counts, None) == {name: {name: count} for name, count in counts.items()}


def test_canonical_directory_prefix_precedes_hyphenated_directory(tmp_path):
    data = catalog(tmp_path, {
        "Strassacker/Antikon.FN3": b"a",
        "Strassacker-2007/Antikon.FN3": b"a",
        "Bronze/Strassacker/Antikon.FN3": b"a",
    })
    counts = {"BRONZE\\STRASSACKER\\ANTIKON": 12}
    assert group_fonts(counts, data) == {"STRASSACKER\\ANTIKON": counts}


def test_group_labels_shorten_only_unique_expandable_groups():
    groups = {
        "STRASSACKER\\SCHWERE BLOCK": {"BRONZE\\SCHWERE BLOCK": 5, "STRASSACKER\\SCHWERE BLOCK": 7},
        "SUB\\SINGLE": {"SUB\\SINGLE": 3},
        "A\\ANTIKON": {"OLD\\ANTIKON": 2},
        "B\\ANTIKON": {"B\\ANTIKON": 4},
    }
    assert group_labels(groups) == {
        "STRASSACKER\\SCHWERE BLOCK": "SCHWERE BLOCK",
        "SUB\\SINGLE": "SUB\\SINGLE",
        "A\\ANTIKON": "A\\ANTIKON",
        "B\\ANTIKON": "B\\ANTIKON",
    }
