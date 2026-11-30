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



def test_verified_copy(tmp_path):
    import pytest
    from tb2.font_repair import repair_target, copy_font, file_hash
    source = tmp_path / "FNT" / "Ordner-1" / "Font-1.FN3"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"font")
    target = repair_target(tmp_path, source, r"Ordner-2\Font-2")
    assert target == tmp_path / "FNT" / "Ordner-2" / "Font-2.FN3"
    digest = file_hash(source)
    entry = copy_font(source, target, digest)
    assert entry["sha256"] == file_hash(target) == digest
    with pytest.raises(FileExistsError):
        copy_font(source, target, digest)
    assert target.read_bytes() == b"font"
    with pytest.raises(ValueError):
        copy_font(source, target.with_name("other.FN3"), "wrong")
    for reference in (r"..\escape", r"C:\escape", r"Ordner\CON", r"Ordner\Font.FNT"):
        with pytest.raises(ValueError):
            repair_target(tmp_path, source, reference)


def test_grouped_candidates():
    from tb2.font_repair import grouped_font_candidates
    catalog = {"resources": {"FN3": [
        {"name": "Font.FN3", "path": "FNT/Bronze/Strassacker/Font.FN3", "sha256": "a"},
        {"name": "Font.FN3", "path": "FNT/Strassacker/Font.FN3", "sha256": "a"},
        {"name": "Font.FN3", "path": "FNT/Other/Font.FN3", "sha256": "b"},
    ]}}
    result = grouped_font_candidates(catalog, r"Strassacker\Font_1")
    assert len(result) == 2
    assert result[0]["copies"] == 2
    assert result[0]["path"] == "FNT/Strassacker/Font.FN3"


def test_modern_reserved_name_api(monkeypatch):
    import os
    from tb2.font_repair import _reserved_windows_name
    monkeypatch.setattr(os.path, "isreserved", lambda name: name == "CON", raising=False)
    assert _reserved_windows_name("CON")
    assert not _reserved_windows_name("Antiqua Parabel_1.FN3")
