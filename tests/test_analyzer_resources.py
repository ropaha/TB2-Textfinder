from threading import Event

from tb2.analyzer_resources import find_resource_root, inventory_resources


def test_inventory(tmp_path):
    for name in ("FNT", "STN", "ORN", "BAU"):
        (tmp_path / name).mkdir()
    documents = tmp_path / "TBL" / "Archiv"
    documents.mkdir(parents=True)
    (tmp_path / "FNT" / "Unterordner").mkdir()
    (tmp_path / "FNT" / "Unterordner" / "Test.fn3").touch()
    (tmp_path / "ORN" / "Wappen.ORN").touch()
    (documents / "fremd.ORN").touch()
    assert find_resource_root(documents) == tmp_path
    result = inventory_resources(tmp_path)
    assert all(result["complete_directories"].values())
    assert result["errors"] == []
    assert result["resources"]["FN3"] == [
        {"name": "Test.fn3", "path": "FNT/Unterordner/Test.fn3"}]
    assert len(result["resources"]["ORN"]) == 1


def test_missing_directory(tmp_path):
    (tmp_path / "FNT").mkdir()
    result = inventory_resources(tmp_path)
    assert result["complete_directories"]["FNT"]
    assert not result["complete_directories"]["ORN"]
    assert result["errors"]
    assert find_resource_root(tmp_path) is None


def test_cancelled_inventory(tmp_path):
    stop = Event()
    stop.set()
    result = inventory_resources(tmp_path, stop)
    assert not any(result["complete_directories"].values())
