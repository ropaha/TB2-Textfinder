from tools.Signum_Regressiontester import compare_resources, resource_display_rows

def snapshot(status="found", digest="a", complete=True, sha="same"):
    return {"resource_check": {"complete": complete, "digest": digest},
            "files": {"Atos.TB2": {"sha256": sha, "resource_references": [
                {"path": "ATOS.BAU", "kind": "Baustein", "status": status},
                {"path": "BA0002.STN", "kind": "Stein", "status": "found"}]}}}

def test_unchanged_references_with_new_catalog():
    result = compare_resources(snapshot(), snapshot(digest="b"))
    assert result["comparable"] and result["compared"] == 1
    assert result["changes"] == []
    assert result["reference_catalog"] != result["current_catalog"]

def test_missing_and_restored_resource():
    old, new = snapshot(), snapshot("not_in_catalog", "b")
    result = compare_resources(old, new)
    assert result["compared"] == 1
    assert result["changes"] == [{"path": "Atos.TB2",
        "before": old["files"]["Atos.TB2"]["resource_references"],
        "after": new["files"]["Atos.TB2"]["resource_references"]}]
    assert compare_resources(new, old)["changes"][0]["after"] == result["changes"][0]["before"]

def test_incomplete_or_legacy_reference():
    assert not compare_resources(snapshot(complete=False), snapshot())["comparable"]
    assert not compare_resources({"files": {}}, snapshot())["comparable"]

def test_changed_document_is_excluded():
    assert compare_resources(snapshot(), snapshot("not_in_catalog", sha="changed"))["compared"] == 0

def test_display_filter_and_no_duplicate_changes():
    old, new = snapshot(), snapshot("not_in_catalog")
    comparison = compare_resources(old, new)
    assert resource_display_rows(old) == []
    assert len(resource_display_rows(old, show_all=True)) == 2
    assert resource_display_rows(new, comparison) == [
        ("Atos.TB2", "ATOS.BAU", "found", "not_in_catalog")]
    assert len(resource_display_rows(new, comparison, True)) == 2

def test_reference_order_is_irrelevant():
    old, new = snapshot(), snapshot()
    new["files"]["Atos.TB2"]["resource_references"].reverse()
    assert compare_resources(old, new)["changes"] == []
    new["files"]["Atos.TB2"]["resource_references"][0]["status"] = "ambiguous"
    assert len(compare_resources(old, new)["changes"]) == 1
