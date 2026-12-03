import re

from tb2.resource_paths import (
    CATALOG_EXTENSIONS, RESOURCE_DIRS, RESOURCE_EXTENSIONS,
    RESOURCE_SUFFIX_PATTERN, classify_resource_name,
)


def test_catalog_extensions_preserve_order_and_scope():
    assert CATALOG_EXTENSIONS == ("FNT", "FN2", "FN3", "ORN", "BAU", "STN")
    assert set(CATALOG_EXTENSIONS) == {ext for exts in RESOURCE_DIRS.values() for ext in exts}
    assert set(RESOURCE_EXTENSIONS) == set(CATALOG_EXTENSIONS) | {"ORNRN", "STNTN"}


def test_historical_extensions_remain_classifiable():
    assert classify_resource_name("old.ornrn") == ("Ornament", "old", "ORNRN")
    assert classify_resource_name("old.stntn") == ("Stein", "old", "STNTN")
    for ext in CATALOG_EXTENSIONS:
        assert re.fullmatch(RESOURCE_SUFFIX_PATTERN, ext.encode("ascii"))
    for ext in (b"ORNRN", b"STNTN", b"TB2"):
        assert not re.fullmatch(RESOURCE_SUFFIX_PATTERN, ext)
