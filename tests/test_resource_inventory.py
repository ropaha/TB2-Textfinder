from threading import Event
from unittest.mock import patch

from tb2.resource_inventory import iter_resource_files
from tb2.resource_catalog import scan_resources
from tb2.analyzer_resources import inventory_resources


def test_shared_walk_preserves_scope_and_order(tmp_path):
    for name in ("FNT", "ORN", "BAU", "STN", "TBL"):
        (tmp_path / name).mkdir()
    for name in ("z.fn3", "A.FN3", "ignore.TB2", "wrong.ORN"):
        (tmp_path / "FNT" / name).write_bytes(b"abc")
    (tmp_path / "TBL" / "outside.FN3").touch()
    catalog = scan_resources(tmp_path)
    inventory = inventory_resources(tmp_path)
    assert [r["path"] for r in catalog["resources"]["FN3"]] == [
        "FNT/A.FN3", "FNT/z.fn3", "TBL/outside.FN3"]
    assert inventory["resources"]["FN3"] == [
        {"name": r["name"], "path": r["path"]}
        for r in catalog["resources"]["FN3"][:2]]
    assert len(catalog["resources"]["ORN"]) == 1
    assert inventory["resources"]["ORN"] == []
    assert inventory["errors"] == catalog["errors"] == []


def test_walk_cancellation(tmp_path):
    stop = Event()
    stop.set()
    errors = []
    assert list(iter_resource_files(tmp_path, ("FN3",), errors, stop)) == []
    assert errors == ["Abgebrochen"]


def test_walk_error(tmp_path):
    def failed_walk(directory, **kwargs):
        kwargs["onerror"](OSError("unreadable"))
        return iter(())
    errors = []
    with patch("tb2.resource_inventory.os.walk", side_effect=failed_walk):
        assert list(iter_resource_files(tmp_path, ("FN3",), errors)) == []
    assert errors == ["unreadable"]
