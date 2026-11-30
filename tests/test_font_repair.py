from tb2.font_repair import font_candidates


def test_name_variant_and_hash_alias():
    catalog = {"resources": {"FNT": [
        {"name": "ANTIQUA PARABEL.FNT", "path": "A/ANTIQUA PARABEL.FNT", "sha256": "a"},
        {"name": "OTHER.FNT", "path": "B/OTHER.FNT", "sha256": "a"},
        {"name": "UNRELATED.FNT", "path": "C/UNRELATED.FNT", "sha256": "b"},
    ]}}
    result = font_candidates(catalog, r"STRASSACKER\ANTIQUA PARABEL_1")
    assert [e["reason"] for e in result] == ["Namensvariante", "SHA256-identisch mit Kandidat"]
    assert len(result) == 2
