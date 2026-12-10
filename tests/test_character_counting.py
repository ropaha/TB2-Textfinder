from collections import Counter

from tb2.counter import add_font_count, count_characters, count_glyphs


def test_signum_spaces_are_not_counted():
    assert count_glyphs(bytes([65, 0xFA, 66, 32, 0xFA])) == 3
    assert count_glyphs([]) == 0
    assert count_glyphs([0xFA, 0xFA]) == 0


def test_font_counts_preserve_case_grouping_and_zero_entries():
    lines = [("Eva4", [65, 0xFA]), ("EVA4", [66, 67]),
             ("Grotesk", [0xFA]), ("Empty", [])]
    counts = Counter()
    for font, glyphs in lines:
        add_font_count(counts, font, glyphs)
    assert dict(counts) == {"EVA4": 3, "GROTESK": 0, "EMPTY": 0}
    assert count_characters(lines) == sum(counts.values()) == 3
    assert count_characters([]) == 0
