from unittest.mock import patch

from tb2.document_model import Diagnostic, Document, Glyph, ParseStatus, TextGroup, TextLine
from tb2.glyph_validation import index_fonts
from tools.Signum_Negativtester import inspect_counter_file


def test_negative_tester_explained_warning(tmp_path):
    path = tmp_path / "test.TB2"
    path.write_bytes(b"test")
    line = TextLine("A", 0, (Glyph(65, 0, 80), Glyph(44, 80, 80)))
    doc = Document("ABCD0350", ParseStatus.COMPLETE,
                   (TextGroup(0, (line,)),),
                   (Diagnostic("glyph_count_mismatch", "test"),),
                   expected_glyphs=1)
    index = index_fonts([dict(path="FNT/A.FN3", character_codes=[65])])
    with patch("tb2.document_parser.parse_document", return_value=doc):
        assert inspect_counter_file(path, font_index=index) == (
            "Erkannt", "1 Zeile(n), 1 Zeichen")
        category, detail = inspect_counter_file(path, font_index={})
        assert category == "Prüfen"
        assert "glyph_validation_unknown" in detail
        assert inspect_counter_file(path)[0] == "Prüfen"
