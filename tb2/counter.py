"""GUI-independent Signum character counting core."""
from tb2.muster import extract_counter_lines

SPACE_CODE = 0xFA


def count_glyphs(glyphs):
    """Count glyphs excluding Signum spaces."""
    return sum(c != SPACE_CODE for c in glyphs)


def add_font_count(counts, font, glyphs):
    """Accumulate one line, retaining zero-count font entries."""
    counts[font.upper()] += count_glyphs(glyphs)


def count_characters(lines):
    """Count all non-space glyphs across extracted lines."""
    return sum(count_glyphs(glyphs) for _, glyphs in lines)

def counter_lines(data, mode, *, spans=None):
    if mode != "fast":
        return extract_counter_lines(data)
    from tb2.jpeg_fast import jpeg_ranges
    if spans is None:
        spans = jpeg_ranges(data)
    if not spans:
        return extract_counter_lines(data)
    lines, warnings = [], []
    previous = 0
    for begin, end in spans + [(len(data), len(data))]:
        if begin > previous:
            part_lines, part_warnings = extract_counter_lines(data[previous:begin], file_header=data[:4])
            lines.extend(part_lines)
            warnings.extend(w for w in part_warnings if not w.startswith("Kein bekanntes Schriftformat gefunden:"))
        previous = max(previous, end)
    if not lines:
        warnings.append("Kein bekanntes Schriftformat gefunden: nicht als 0 Zeichen interpretieren.")
    return lines, warnings
