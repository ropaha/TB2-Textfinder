"""Gemeinsame empirische TB2-Glyphenprofile und Byte-Suchhilfe."""

import re
from tb2.resource_paths import classify_resource_name

PROFILES = (
    # Neue und mittlere Generation: Zeichen + Marker, Abstand 106 Bytes.
    ("SignumNext-Profil A", b"\x81\x00\x00", (0x6A,)),
    ("SignumNext-Profil B", b"\x81\x67\x66\x66\x66\x66\x81", (0x6A,)),
    # Ältere Generation (Mitte der 1990er-Jahre):
    # gleicher Zeichenmarker, aber nur 80 Bytes Abstand.
    ("Signum-Altformat", b"\x81\x00\x00", (0x50,)),
    # Sehr frühe Generation (Ende der 1980er-Jahre):
    # eigener Marker direkt hinter jedem Zeichen; ebenfalls 80 Bytes Abstand.
    ("Signum-Frühformat", b"\x81\x7C\xE9\xE4\x58\x09", (0x50,)),
    # 1990–1993: 98-Byte-Datensaetze, variabler 6-Byte-Vorspann
    # zwischen Zeichen und festem Marker 81 00 00.
    ("Signum-90er-Profil", b"\x81\x00\x00", (0x62,)),
)


def find_all(data: bytes, needle: bytes):
    start = 0
    while True:
        pos = data.find(needle, start)
        if pos < 0:
            return
        yield pos
        start = pos + 1


def _glyph_80_marker_81(data: bytes, pos: int) -> bool:
    """Ältere 80-Byte-Glyphen: variable 5-Byte-Felder nach 0x81.

    Das Folgesteuerbyte an +7 ist
    0x80 oder 0x81. Diese Struktur vermeidet blindes Stride-Matching.
    """
    return (pos >= 0 and pos + 8 <= len(data)
            and data[pos + 1] == 0x81
            and data[pos + 7] in (0x80, 0x81))



def _glyph_80_marker_80(data: bytes, pos: int) -> bool:
    """Frühes 80-Byte-Profil mit 0x80 direkt nach dem Zeichen.

    Die 5 variablen
    Steuerbytes werden nicht als feste Signatur interpretiert.
    """
    return (0 <= pos and pos + 8 <= len(data)
            and data[pos + 1] == 0x80
            and data[pos + 7] in (0x80, 0x81))



def has_glyph_80_marker_80_pattern(data: bytes, minimum: int = 3) -> bool:
    minimum = max(3, minimum)
    for marker_pos in find_all(data, b"\x80"):
        start = marker_pos - 1
        if start < 0 or start + (minimum - 1) * 80 + 8 > len(data):
            continue
        if all(_glyph_80_marker_80(data, start + i * 80)
               and (32 <= data[start + i * 80] <= 126
                    or data[start + i * 80] >= 0x80)
               for i in range(minimum)):
            return True
    return False



def has_glyph_80_marker_81_pattern(data: bytes, minimum: int = 3) -> bool:
    """Mindestens drei plausible Datensätze mit variablem Marker."""
    if minimum < 3:
        minimum = 3
    for marker_pos in find_all(data, b"\x81"):
        start = marker_pos - 1
        if start < 0:
            continue
        if all(_glyph_80_marker_81(data, start + i * 80)
               and (32 <= data[start + i * 80] <= 126
                    or data[start + i * 80] >= 0x80)
               for i in range(minimum)
               if start + i * 80 < len(data)):
            if start + (minimum - 1) * 80 + 8 <= len(data):
                return True
    return False


def _glyph_587_variable(data: bytes, pos: int) -> bool:
    """587-Byte-Glyphen mit beobachteten Steuerbytes 7E/7F/80/81/84."""
    return (0 <= pos and pos + 8 <= len(data)
            and data[pos + 1] in (0x7E, 0x7F, 0x80, 0x81, 0x84)
            and data[pos + 7] in (0x80, 0x81))



def has_glyph_587_variable_pattern(data: bytes, minimum: int = 3) -> bool:
    """Mindestens drei aufeinanderfolgende plausible 587-Byte-Zeichen."""
    minimum = max(3, minimum)
    for marker in (b"\x7e", b"\x7f", b"\x80", b"\x81", b"\x84"):
        for marker_pos in find_all(data, marker):
            start = marker_pos - 1
            if start < 0 or start + (minimum - 1) * 587 + 8 > len(data):
                continue
            if all(_glyph_587_variable(data, start + i * 587)
                   and (32 <= data[start + i * 587] <= 126
                        or data[start + i * 587] >= 0x80)
                   for i in range(minimum)):
                return True
    return False





def _glyph_80_marker_82(data: bytes, pos: int) -> bool:
    """80-Byte-Zeichendatensatz mit 0x82 nach dem Zeichen.

    Der Vorspann an +2..+6
    kann variieren; +7 ist bei diesem Datensatz 0x80 oder 0x81.
    """
    return (0 <= pos and pos + 8 <= len(data)
            and data[pos + 1] == 0x82
            and data[pos + 7] in (0x80, 0x81))



def has_glyph_80_marker_82_pattern(data: bytes, minimum: int = 3) -> bool:
    minimum = max(3, minimum)
    for marker_pos in find_all(data, b"\x82"):
        start = marker_pos - 1
        if start < 0 or start + (minimum - 1) * 80 + 8 > len(data):
            continue
        if all(_glyph_80_marker_82(data, start + i * 80)
               and (32 <= data[start + i * 80] <= 126
                    or data[start + i * 80] >= 0x80)
               for i in range(minimum)):
            return True
    return False




def _glyph_98_variable(data: bytes, pos: int) -> bool:
    """98-Byte-Zeichen: variables Steuerfeld und 0x80/0x81 an Position +7.

    Beobachtet in einem Dokument aus dem Jahr 2006.
    Erfordert 0x80/0x81 an +1 und 0x80/0x81 an +7; kein blindes Stride-Matching.
    """
    return (0 <= pos and pos + 8 <= len(data)
            and data[pos + 1] in (0x80, 0x81)
            and data[pos + 7] in (0x80, 0x81))



def has_glyph_98_variable_pattern(data: bytes, minimum: int = 3) -> bool:
    minimum = max(3, minimum)
    for marker in (b"\x80", b"\x81"):
        for marker_pos in find_all(data, marker):
            start = marker_pos - 1
            if start < 0 or start + (minimum - 1) * 98 + 8 > len(data):
                continue
            if all(_glyph_98_variable(data, start + i * 98)
                   and (32 <= data[start + i * 98] <= 126
                        or data[start + i * 98] >= 0x80)
                   for i in range(minimum)):
                return True
    return False


def _glyph_106_variable(data: bytes, pos: int) -> bool:
    """106-Byte-Glyphen mit variablen Steuerdaten.

    Beobachtet in Dokumenten aus den Jahren 2018 und 2020.
    Das Steuerbyte an +1 darf 0x81 oder 0x82
    sein; die 5 folgenden Bytes sind variabel. Die beobachtete
    Abschlussstruktur +7..+9 bleibt verpflichtend.
    """
    return (0 <= pos and pos + 10 <= len(data)
            and data[pos + 1] in (0x81, 0x82)
            and data[pos + 7:pos + 10] == b"\x81\x00\x00")



def has_glyph_106_variable_pattern(data: bytes, minimum: int = 3) -> bool:
    minimum = max(3, minimum)
    for marker in (b"\x81", b"\x82"):
        for marker_pos in find_all(data, marker):
            start = marker_pos - 1
            if start < 0 or start + (minimum - 1) * 106 + 10 > len(data):
                continue
            if all(_glyph_106_variable(data, start + i * 106)
                   and (32 <= data[start + i * 106] <= 126
                        or data[start + i * 106] >= 0x80)
                   for i in range(minimum)):
                return True
    return False





def fixed_glyph_profiles():
    """Expand fixed profiles into (stride, marker, marker offset) variants."""
    for _, marker, strides in PROFILES:
        for stride in strides:
            offsets = (1, 7) if stride == 80 and marker == b"\x81\x00\x00" else ((7,) if stride == 98 else (1,))
            for offset in offsets:
                yield stride, marker, offset


def _fixed_record(marker, offset):
    def matches(data, pos):
        return (0 <= pos and pos + offset + len(marker) <= len(data)
                and data[pos + offset:pos + offset + len(marker)] == marker)
    return matches


def _whole_word_fixed_profiles():
    profiles = tuple(fixed_glyph_profiles())
    # The 98-byte profile historically precedes the early 80-byte profile.
    return profiles[:4] + profiles[5:] + profiles[4:5]


# Preserve the historical whole-word profile order; validators own their bounds.
WHOLE_WORD_PROFILES = tuple(
    (stride, _fixed_record(marker, offset))
    for stride, marker, offset in _whole_word_fixed_profiles()
) + (
    (80, _glyph_80_marker_81),
    (80, _glyph_80_marker_80),
    (80, _glyph_80_marker_82),
    (98, _glyph_98_variable),
    (106, _glyph_106_variable),
    (587, _glyph_587_variable),
)


# Textcounter: strukturell bestaetigte Schrift-Eintraege.

_COUNTER_FONT = re.compile(rb"Signum Standard\\([A-Za-z0-9_. -]{1,64})")
_LEGACY_TEXT = re.compile(rb"[A-Za-z0-9_ .\\/-]+")


# Originally identified in font EVA2P12.
def _glyph_80_marker_83_84(data, pos):
    g = data[pos:pos+10]
    return (len(g) == 10 and (32 <= g[0] <= 126 or g[0] >= 128)
            and g[1] in (0x83, 0x84)
            and (g[7:] == b'\x81\x00\x00'
                 or (g[0] == 46 and g[7:] == b'\x81\x49\x92')))


# Originally identified in font GROTESK1.
def _glyph_98_numeric_7c(data, pos):
    return (pos + 10 <= len(data) and 48 <= data[pos] <= 57
            and data[pos + 1] == 0x7C
            and data[pos + 7:pos + 10] == b"\x81\x00\x00")


def _glyph_single_font_specific(raw, data, pos):
    if pos + 10 > len(data) or data[pos + 7:pos + 10] != b"\x81\x00\x00":
        return False
    char, marker = data[pos:pos + 2]
    if raw == b"EK":
        return data[:4] == b"\x25\x07\xcd\xab" and 32 <= char <= 126 and data[pos + 1:pos + 10] == b"\x81\x00\x00\x00\x00\x00\x81\x00\x00"
    if raw == b"GROTESK1":
        return 65 <= char <= 90 and (marker == 0x7D or data[pos + 1:pos + 10] == bytes.fromhex("810000000020810000"))
    if raw == b"BERENTZ1":
        return 48 <= char <= 57 and data[pos + 1:pos + 10] == bytes.fromhex("830000000020810000")
    if raw == b"Signum Standard\\ANTIQUA1":
        return char == 46 and marker in (0x80, 0x81)
    if raw == b"Signum Standard\\EVA12":
        return 65 <= char <= 90 and marker == 0x7F
    return False


def _glyph_counter_profile(data, pos, profile):
    if pos < 0 or pos + 10 > len(data):
        return False
    g = data[pos:pos + 10]
    if not (32 <= g[0] <= 126 or g[0] >= 128):
        return False
    # Historical profile: eva2neu854.
    if profile == "98_extended_suffix":
        return (g[1], g[7:]) in ((0x80, b"\x81\xab\xaa"), (0x81, b"\x81\x8f\xe3"), (0x81, b"\x81\xab\xaa"), (0x80, b"\x81\x00\x00"),
                                 (0x81, b"\x81\x00\x00"), (0x80, b"\x80\x00\x00"),
                                 (0x81, b"\x81\xba\xe8"), (0x81, b"\x81\x8c\x2e"), (0x81, b"\x81\x92\x24"))
    # Historical profile: lucida98.
    if profile == "98_variable_suffix":
        return ((g[1] in (0x7F, 0x80, 0x81) and g[7:] == b"\x81\x00\x00")
                or (g[1] == 0x80 and g[7:] in (b"\x80\x81\x64", b"\x80\x49\x10", b"\x80\x58\xa4", b"\x80\x1c\x0f"))
                or (g[1] == 0x7F and g[7:] in (b"\x81\x32\x29", b"\x80\xf0\xfb", b"\x81\x12\x12")))
    # Historical profile: cg98.
    if profile == "98_suffix_1142":
        return g[1] in (0x80, 0x81) and g[7:] in (b"\x81\x00\x00", b"\x81\x11\x42")
    # Historical profile: kaptal98.
    if profile == "98_variable_marker_suffix":
        return (g[1], g[7:]) in ((0x80, b"\x80\x96\xa8"), (0x81, b"\x81\x00\x00"),
                                (0x81, b"\x80\x19\x9c"), (0x7F, b"\x80\x55\x55"),
                                (0x7F, b"\x81\x00\x00"))
    # Historical profile: bronze106.
    if profile == "106_period_suffix_dbb6":
        return ((g[1] in (0x80, 0x81) and g[7:] == b"\x81\x00\x00")
                or (g[0] == 0x2E and g[1] == 0x81 and g[7:] == b"\x81\xdb\xb6"))
    # Historical profile: classica106.
    if profile == "106_marker_80_81":
        return g[1] in (0x80, 0x81) and g[7:] == b"\x81\x00\x00"
    # Historical profile: grotesk1_106.
    if profile == "106_marker_7d":
        return g[1] == 0x7D and g[7:] == b"\x81\x00\x00"
    # Historical profile: rustikal_single.
    if profile == "106_single_marker_82":
        return g[1] == 0x82 and g[7:] == b"\x81\x00\x00"
    # Historical profile: pape_single.
    if profile == "106_single_marker_83":
        return g[1] == 0x83 and g[7:] == b"\x81\x00\x00"
    if profile == "106_marker_7f":
        return g[1] == 0x7F and g[7:] == b"\x81\x00\x00"
    # Historical profile: eva4_106.
    if profile == "106_marker_7d_7f":
        return g[1] in (0x7D, 0x7F) and g[7:] == b"\x81\x00\x00"
    # Historical profile: lapidar106.
    if profile == "106_marker_84":
        return g[1] == 0x84 and g[7:] == b"\x81\x00\x00"
    # Historical profile: breitnut98.
    if profile == "98_mixed_suffix":
        return ((g[1] in (0x80, 0x81) and g[7] in (0x80, 0x81))
                or (g[1] in (0x84, 0x85) and g[7:] == b"\x81\x00\x00"))
    # Historical profile: brush587.
    if profile == "587_fixed_suffix":
        return g[1] in (0x80, 0x81, 0x82) and g[7:] == b"\x81\x00\x00"
    if profile == "98_marker_7f_82":
        # Historical TrueType lines also use marker 0x82 (ABCD0820).
        return g[1] in (0x7F, 0x80, 0x81, 0x82) and g[7:] == b"\x81\x00\x00"
    # Historical profile: eva106.
    if profile == "106_suffix_27b7":
        return ((g[1] in (0x7D, 0x80) and g[7:] == b"\x81\x00\x00")
                or (g[1] == 0x7D and g[7:] == b"\x80\x27\xb7"))
    # Historical profile: eva98.
    if profile == "98_marker_7c_7e":
        return g[1] in (0x7C, 0x7E) and g[7:] == b"\x81\x00\x00"
    # Historical profile: block98.
    if profile == "98_suffix_abaa":
        return g[1] in (0x80, 0x81) and g[7:] in (b"\x81\x00\x00", b"\x81\xab\xaa")
    if profile == "98_marker_80_81":
        return g[1] in (0x80, 0x81) and g[7:] == b"\x81\x00\x00"
    return g[1] in (0x84, 0x85) and g[7:] == b"\x81\x00\x00"


def _glyph_variable_contour_72(data, start, boundary, file_header=None):
    """ABCD0853: length-prefixed contour blocks followed by 72-byte glyphs (EVA2NEU)."""
    if (file_header if file_header is not None else data[:4]) != b"\x53\x08\xcd\xab" or start + 359 > boundary:
        return None
    count = data[start + 285]
    if not count:
        return None
    p = start + 355
    glyphs = bytearray()
    signature = None
    for _ in range(count):
        if p + 8 > boundary:
            return None
        size = int.from_bytes(data[p:p + 4], "little")
        q = p + 8 + size
        if not size or size % 5 or q + 72 > boundary:
            return None
        g = data[q:q + 72]
        if (not (32 <= g[0] <= 126 or g[0] >= 128)
                or g[1] != 0x80 or g[7:10] != b"\x81\x00\x00"
                or g[51] != g[0] or g[52:56] * 5 != g[52:72]):
            return None
        if signature is None:
            signature = g[2:7]
        elif g[2:7] != signature:
            return None
        glyphs.append(g[0])
        p = q + 141
    return bytes(glyphs)


def _counter_font_entries(data: bytes, file_header=None):
    """(Position, Schrift, erster Glyphenoffset, Abstand, Altformat).

    Die historischen Felder beginnen mit einem Laengenbyte. Ein Dateipfad
    ist optional; Ressourcen mit Nicht-Schrift-Endung sind ausgeschlossen.
    """
    entries = []
    for match in _COUNTER_FONT.finditer(data):
        pos = match.start() + 343
        # Ressourcen-Strings in eingebetteten Daten sind keine Textzeilen.
        # Nur Kandidaten mit mindestens zwei echten Glyphen uebernehmen.
        if (pos + 116 <= len(data)
                and all(data[q + 1] in (0x7E, 0x80, 0x81, 0x82)
                        and data[q + 7:q + 10] == b"\x81\x00\x00"
                        for q in (pos, pos + 106))):
            start = match.start()
            font = match.group(1).decode("ascii")
            # A validated length-prefixed header takes precedence over
            # printable bytes left in the fixed-size font field.
            if start:
                length = data[start - 1]
                prefix = len(b"Signum Standard\\")
                if prefix + 2 <= length < len(match.group(0)):
                    leaf = data[start + prefix:start + length]
                    count = data[start + 285]
                    if (re.fullmatch(rb"[A-Za-z][A-Za-z0-9_-]{1,30}", leaf)
                            and count >= 2
                            and pos + (count - 1) * 106 + 10 <= len(data)
                            and all(data[q + 1] in (0x7E, 0x80, 0x81, 0x82)
                                    and data[q + 7:q + 10] == b"\x81\x00\x00"
                                    for q in range(pos, pos + count * 106, 106))):
                        font = leaf.decode("ascii")
            entries.append((start, font, pos, 106, False))

    # EVA2NEU V1.1 (Dokument von 2008): 98-Byte-Glyphen
    # mit Steuerbyte 0x7D und festem Abschlussmarker. Der Schriftname
    # besitzt ein Laengenbyte und darf Leerzeichen/Punkte enthalten.
    # Nur mit zwei aufeinanderfolgenden strukturell gueltigen Glyphen.
    for match in re.finditer(rb"\x0cEVA2NEU V1\.1", data):
        start = match.start() + 1
        pos = start + 343
        if (pos + 108 <= len(data)
                and all(data[q + 1] in (0x7D, 0x80, 0x81)
                        and data[q + 7:q + 10] == b"\x81\x00\x00"
                        for q in (pos, pos + 98))):
            entries.append((start, "EVA2NEU V1.1", pos, 98, False))

    # Bei den alten Formaten kommt der Glyphenbeginn je nach Feldlayout
    # nach 98 oder 105 Bytes. Nur durch zwei gueltige Glyphen bestaetigen.
    for start in range(1, len(data)):
        length = data[start - 1]
        if not (2 <= length <= 90 and start + length <= len(data)
                and 65 <= data[start] <= 122):
            continue
        raw = data[start:start + length]
        if _LEGACY_TEXT.fullmatch(raw) is None and raw not in (b"BRONZE\\STRASSACKER\\PR\xc4GNANT", b"CG TIMES (W1)", b"STRASSACKER\\PR\xe4GNANT", b"STRASSACKER-2007\\PR\xe4GNANT"):
            continue
        value = raw.decode("latin-1")
        if raw == b"EVA2NEU" and (file_header if file_header is not None else data[:4]) == b"\x53\x08\xcd\xab":
            if _glyph_variable_contour_72(data, start, len(data), file_header) is not None:
                entries = [e for e in entries if e[0] != start]
                entries.append((start, value, start + 355, 0, "variable_contour_72"))
                continue
        # Count-bounded 106-byte records with marker 0x7F, independent of font.
        pos = start + 343
        if (pos + 116 <= len(data)
                and classify_resource_name(value) is None
                and re.fullmatch(r"[A-Za-z0-9_ .-]+(?:[\\/][A-Za-z0-9_ .-]+)*", value)
                and re.fullmatch(r"[A-Za-z][A-Za-z0-9_ .-]{1,63}", re.split(r"[\\/]", value)[-1])):
            count = data[start + 285]
            if (count >= 2 and pos + (count - 1) * 106 + 10 <= len(data)
                    and all(_glyph_counter_profile(data, pos + k * 106, "106_marker_7f")
                            for k in range(count))):
                entries = [e for e in entries if e[0] != start]
                entries.append((start, re.split(r"[\\/]", value)[-1], pos, 106, "106_marker_7f"))
                continue
        # Kurze Schriftnamen nur mit vollstaendig bestaetigter
        # 106-Byte-Zeile akzeptieren; historische EK-Regel bleibt erhalten.
        short_font = re.split(r"[\\/]", value)[-1]
        if short_font != "EK" and re.fullmatch(r"[A-Za-z][A-Za-z0-9]", short_font):
            pos = start + 343
            if pos + 116 <= len(data):
                count = data[start + 285]
                if (count >= 2 and pos + (count - 1) * 106 + 10 <= len(data)
                        and all(data[q] >= 32
                                and data[q + 1] in (0x7E, 0x80, 0x81, 0x82)
                                and data[q + 7:q + 10] == b"\x81\x00\x00"
                                for q in range(pos, pos + count * 106, 106))):
                    entries = [e for e in entries if e[0] != start]
                    entries.append((start, short_font, pos, 106, "106_short_font"))
            continue
        if length == 2 and raw != b"EK":
            continue
        # Count-bounded profiles confirmed against Signum text entry.
        profile = None
        if raw == b"LUCIDA CALLIGRAPHY":
            profile, offset, stride, count_offset = "98_variable_suffix", 343, 98, 285
        elif raw == b"CG TIMES (W1)":
            profile, offset, stride, count_offset = "98_suffix_1142", 343, 98, 285
        elif raw == b"KAPTAL2":
            profile, offset, stride, count_offset = "98_variable_marker_suffix", 343, 98, 285
        elif raw == b"ZUSATZSCHRIFTEN\\CLASSICA BOLD":
            profile, offset, stride, count_offset = "106_marker_80_81", 343, 106, 285
        elif raw == b"GROTESK1" and start + 285 < len(data) and data[start + 285] >= 2 and all(
                _glyph_counter_profile(data, start + 343 + k * 106, "106_marker_7d")
                for k in range(data[start + 285])):
            profile, offset, stride, count_offset = "106_marker_7d", 343, 106, 285
        elif raw == b"BRONZE\\STRASSACKER\\RUSTIKAL" and (file_header if file_header is not None else data[:4]) == b"\x14\x11\xcd\xab":
            profile, offset, stride, count_offset = "106_single_marker_82", 343, 106, 285
        elif raw == b"PAPE" and (file_header if file_header is not None else data[:4]) == b"\x54\x08\xcd\xab":
            profile, offset, stride, count_offset = "106_single_marker_83", 343, 106, 285
        elif raw in (b"BRONZE\\STRASSACKER\\SCHWERE BLOCK HELL DUNKEL", b"BRONZE\\STRASSACKER\\SCHWERE BLOCK", b"BRONZE\\STRASSACKER\\PR\xc4GNANT"):
            profile, offset, stride, count_offset = "106_period_suffix_dbb6", 343, 106, 285
        elif raw == b"LAPIDAR1":
            profile, offset, stride, count_offset = "106_marker_84", 343, 106, 285
        elif raw == b"EVA4" and start + 285 < len(data) and data[start + 285] >= 2 and all(
                _glyph_counter_profile(data, start + 343 + k * 106, "106_marker_7d_7f")
                for k in range(data[start + 285])):
            profile, offset, stride, count_offset = "106_marker_7d_7f", 343, 106, 285
        elif raw == b"BREITNUT":
            profile, offset, stride, count_offset = "98_mixed_suffix", 343, 98, 285
        elif raw == b"TTF\\BRUSH" and start + 285 < len(data) and data[start + 285] >= 2 and all(
                _glyph_counter_profile(data, start + 343 + k * 587, "587_fixed_suffix")
                for k in range(data[start + 285])):
            profile, offset, stride, count_offset = "587_fixed_suffix", 343, 587, 285
        elif raw.startswith(b"TTF\\") and re.fullmatch(rb"[A-Za-z0-9_. -]{3,64}", raw[4:]):
            profile, offset, stride, count_offset = "98_marker_7f_82", 343, 98, 285
        elif raw == b"EVA2NEU V1.1":
            profile, offset, stride, count_offset = "106_suffix_27b7", 343, 106, 285
        elif raw == b"EVA2NEU" and start + 285 < len(data) and data[start + 285] >= 2 and all(
                _glyph_counter_profile(data, start + 343 + k * 98, "98_extended_suffix")
                for k in range(data[start + 285])):
            profile, offset, stride, count_offset = "98_extended_suffix", 343, 98, 285
        elif raw in (b"EVA12", b"EVA4", b"GROTESK3", b"EVA2NEU", b"KAPTALIS", b"ANGIE-REGULAR"):
            profile, offset, stride, count_offset = "98_marker_7c_7e", 343, 98, 285
        elif raw in (b"STRASSACKER\\ANTIQUA PRISMA", b"STRASSACKER-2007\\ANTIQUA PRISMA", b"STRASSACKER-2007\\ANTIQUA PARABEL", b"EK",
                     b"STRASSACKER\\ANTIQUA PARABEL_1", b"STRASSACKER\\SCHWERE BLOCK_1",
                     b"STRASSACKER\\PR\xe4GNANT", b"STRASSACKER-2007\\SCHWERE BLOCK",
                     b"STRASSACKER-2007\\PR\xe4GNANT"):
            profile, offset, stride, count_offset = "98_marker_80_81", 343, 98, 285
        elif raw == b"STRASSACKER\\SCHWERE BLOCK":
            profile, offset, stride, count_offset = "98_suffix_abaa", 343, 98, 285
        elif raw == b"EHRFRIED":
            profile, offset, stride, count_offset = "80_marker_84_85", 105, 80, 47
        if profile and start + count_offset < len(data):
            count = data[start + count_offset]
            pos = start + offset
            if ((count == 1 if profile in ("106_single_marker_82", "106_single_marker_83") else 2 <= count <= 255)
                    and pos + (count - 1) * stride + 10 <= len(data)
                    and all(_glyph_counter_profile(data, pos + k * stride, profile)
                            for k in range(count))):
                entries = [e for e in entries if e[0] != start]
                entries.append((start, value.rsplit("\\", 1)[-1], pos, stride, profile))
                continue
        pos = start + 343
        if (pos + 10 <= len(data) and data[start + 285] == 1
                and _glyph_single_font_specific(raw, data, pos)
                and not any(e[0] == start for e in entries)):
            entries.append((start, value.rsplit("\\", 1)[-1], pos, 98, "98_single_font_specific"))
            continue
        if raw == b"GROTESK1":
            pos = start + 343
            if (pos + 206 <= len(data) and data[start + 285] == 3
                    and all(_glyph_98_numeric_7c(data, pos + k * 98) for k in range(3))):
                entries = [e for e in entries if e[0] != start]
                entries.append((start, "GROTESK1", pos, 98, "98_numeric_7c"))
                continue
        if value == "ABLAGE\\EVA2P12" and start + 343 <= len(data):
            pos = start + 343
            count = data[start + 285]
            if (count and pos + (count - 1) * 80 + 10 <= len(data)
                    and all(_glyph_80_marker_83_84(data, pos + k * 80) for k in range(count))):
                entries = [e for e in entries if e[0] != start]
                entries.append((start, "EVA2P12", pos, 80, "80_marker_83_84"))
                continue
        # Historisches 587-Byte-Raster (z.B. GROTESK1, GROTESK3,
        # EVA2NEU V1.1): kein Schluss vom Schriftnamen auf den Stride.
        # Die gespeicherte Zeilenlaenge bei +285 und *alle* Glyphen
        # muessen die erwartete Struktur bestaetigen.
        wide_font = value[7:] if value.upper().startswith("ABLAGE\\") else value
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_. -]{2,40}", wide_font):
            pos = start + 343
            if start + 285 < len(data):
                count = data[start + 285]
                if (2 <= count <= 255
                        and pos + (count - 1) * 587 + 10 <= len(data)
                        and all(_glyph_587_variable(data, pos + k * 587)
                                and (32 <= data[pos + k * 587] <= 126
                                     or data[pos + k * 587] >= 0x80)
                                for k in range(count))):
                    entries = [e for e in entries if e[0] != start]
                    entries.append((start, wide_font, pos, 587, True))
                    continue
        resource = classify_resource_name(value)
        leaf = re.split(r"[\\/]", value)[-1]
        if "." in leaf and resource is None:
            continue
        if resource is not None:
            kind, font, _extension = resource
            if kind != "Schrift":
                continue
        else:
            font = leaf
        # SignumNext kann auch einen laengenpraefigierten Schriftnamen
        # ohne "Signum Standard"-Pfad verwenden (z.B. GROTESK3D BT).
        modern_pos = start + 343
        if (modern_pos + 116 <= len(data)
                and all(data[q + 1] in (0x7E, 0x80, 0x81, 0x82)
                        and data[q + 7:q + 10] == b"\x81\x00\x00"
                        for q in (modern_pos, modern_pos + 106))):
            modern_font = re.sub(r"D BT$", "", leaf).strip()
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{2,30}", modern_font):
                entries.append((start, modern_font, modern_pos, 106, False))
                continue
        # Altformat mit 98-Byte-Glyphen und 343-Byte-Vorspann,
        # bestaetigt an einem Dokument von 1990.
        if (modern_pos + 108 <= len(data)
                and all(data[q + 1] in (0x7D, 0x7F, 0x80, 0x81, 0x82)
                        and data[q + 7:q + 10] == b"\x81\x00\x00"
                        for q in (modern_pos, modern_pos + 98))):
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{2,30}", font):
                entries.append((start, font, modern_pos, 98, False))
                continue
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{2,30}", font) is None:
            continue
        if font.endswith("SK") and value.casefold() != "ablage\\grotesk":
            font = font[:-2]
        if font.endswith("i") and font[:-1].upper().startswith("GROTESK"):
            font = font[:-1]
        for offset in (98, 105, 343):
            pos = start + offset
            if pos + 88 > len(data):
                continue
            if all((data[q + 1] in (0x80, 0x81, 0x82)
                    and data[q + 7] in (0x80, 0x81))
                   or (data[q + 1] in (0x7E, 0x7F)
                       and data[q + 7] == 0x81)
                   
                   for q in (pos, pos + 80)):
                entries.append((start, font, pos, 80, True))
                break
    # Derselbe Schriftsatz kann sowohl vom Pfad- als auch vom
    # Laengenfeld-Detektor erkannt werden. Doppelte Eintraege haben
    # sonst dieselbe Startposition und erzeugen durch die Grenzbildung
    # eine falsche Warnung (beobachtet bei Eva4 im Jahrgang 2025).
    entries.sort(key=lambda entry: entry[0])
    unique = []
    seen = set()
    for entry in entries:
        signature = (entry[0], entry[2], entry[3], entry[4])
        if signature not in seen:
            seen.add(signature)
            unique.append(entry)
    # Embedded header strings can align with later glyphs of a real line.
    # Suppress only zero-count candidates aligned within a fully validated
    # 80/98-byte line with the same header layout.
    filtered = []
    for entry in unique:
        start, font, pos, stride, legacy = entry
        if (stride in (80, 98) and pos == start + 343
                and data[start + 285] == 0):
            overlap = False
            for s, f, p, t, l in reversed(filtered):
                if t != stride or p != s + 343:
                    continue
                confirmed_profile = l in ("98_mixed_suffix", "98_marker_7f_82", "98_marker_7c_7e", "98_marker_80_81", "98_suffix_abaa", "98_suffix_1142", "98_variable_marker_suffix", "98_variable_suffix", "98_extended_suffix")
                if l != legacy and not confirmed_profile:
                    continue
                if confirmed_profile and not (s < start < p):
                    continue
                count = data[s + 285]
                delta = start - s
                if not (2 <= count <= 255 and 0 < delta < count * t
                        and delta % t == 0 and p + (count - 1) * t + 10 <= len(data)):
                    continue
                def valid(q):
                    if confirmed_profile:
                        return _glyph_counter_profile(data, q, l)
                    if not (32 <= data[q] <= 126 or data[q] >= 128):
                        return False
                    if l:
                        return ((data[q + 1] in (0x80, 0x81, 0x82) and data[q + 7] in (0x80, 0x81))
                                or (data[q + 1] in (0x7E, 0x7F) and data[q + 7] == 0x81))
                    return (data[q + 1] in (0x7D, 0x7F, 0x80, 0x81, 0x82)
                            and data[q + 7:q + 10] == b"\x81\x00\x00")
                if all(valid(p + k * t) for k in range(count)):
                    overlap = True
                    break
            if overlap:
                continue
        filtered.append(entry)
    return filtered


def historical_resource_339(data):
    if len(data) < 375 or data[:4] not in (b'\x00\x05\xcd\xab', b'\x25\x07\xcd\xab'):
        return None
    count = data[35]
    if not count or len(data) != 36 + count * 339:
        return None
    types = {1: 'STN', 2: 'ORN', 3: 'BAU'}
    result = []
    for p in range(36, len(data), 339):
        ext = types.get(data[p+40])
        n = data[p+57]
        if ext is None or data[p+41:p+57] != bytes(16) or not 5 <= n <= 56:
            return None
        path = data[p+58:p+58+n].decode('latin-1').upper()
        prefix = 'F:\\STEIN\\SIGNUM\\' + ext + '\\'
        if not path.startswith(prefix) or not re.fullmatch(r'(?:[A-ZÄÖÜ0-9_ .-]+\\)*[A-ZÄÖÜ0-9_ .-]+\.' + ext, path[len(prefix):]):
            return None
        result.append(ext)
    return tuple(result)


def historical_resource_613(data):
    if len(data) < 1158 or data[:4] != bytes.fromhex('5408cdab'):
        return None
    count = data[544]
    if not count:
        return None
    p = 545
    images = 0
    # Consume complete image objects from the beginning, never search
    # backwards from an arbitrary JPEG end marker.
    while images < count and p + 1162 <= len(data):
        kind = data[p+40]
        if kind != (1 if images == 0 else 4):
            break
        start = p + 1162
        if data[start:start+3] != b'\xff\xd8\xff':
            break
        size = int.from_bytes(data[p+902:p+906], 'little')
        end = start + size
        if (size < 4 or end + 268 > len(data)
                or data[end-2:end] != b'\xff\xd9'
                or data[end:end+268] != bytes(260) + b'\xff\xff\xff\xff\x78\x00\x00\x00'):
            return None
        p = end + 268
        images += 1
    # Keep image-only documents pending independent confirmation.
    if count <= images or len(data) != p + (count - images) * 613:
        return None
    resource_start = p
    types = {1: 'STN', 2: 'ORN', 3: 'BAU'}
    result = []
    for p in range(resource_start, len(data), 613):
        ext = types.get(data[p+40])
        n = data[p+57]
        if (ext is None or data[p+41:p+53] != bytes(12)
                or data[p+53] not in (0, 0x02, 0x20)
                or data[p+54:p+57] != b'\x02\x00\x00'
                or not 5 <= n <= 255 or data[p+58+n] != 0):
            return None
        path = data[p+58:p+58+n].decode('latin-1').upper()
        if not re.fullmatch(r'[A-Z]:\\STEIN\\SIGNUM\\' + ext + r'\\(?:[A-ZÄÖÜ0-9_ .#-]+\\)*[A-ZÄÖÜ0-9_ .#-]+\.' + ext, path):
            return None
        result.append(ext)
    return tuple(result)


def historical_resource_document(data):
    """Return resource types for a fully matched historical document, else None."""
    if data[:4] == bytes.fromhex("5408cdab"):
        return historical_resource_613(data)
    if data[:4] in (b'\x00\x05\xcd\xab', b'\x25\x07\xcd\xab'):
        return historical_resource_339(data)
    if len(data) < 150 or data[:4] != bytes.fromhex('5003cdab'):
        return None
    count = data[35]
    if not count or len(data) != 36 + count * 114:
        return None
    types = {1: b'STN', 2: b'ORN', 3: b'BAU'}
    result = []
    for p in range(36, len(data), 114):
        ext = types.get(data[p+40])
        n = data[p+57]
        if ext is None or data[p+41:p+57] != bytes(16) or not 5 <= n <= 56:
            return None
        path = data[p+58:p+58+n].upper()
        if not re.fullmatch(rb'[A-Z0-9_ .\\-]+\.' + ext, path) or not path.startswith(ext + b'\\'):
            return None
        result.append(ext.decode('ascii'))
    return tuple(result)


def extract_counter_lines(data: bytes, *, file_header=None):
    """Liefert ([(Schriftsatz, Glyphenbytes)], Warnungen)."""
    if historical_resource_document(data) is not None:
        return [], []
    entries = _counter_font_entries(data, file_header)
    lines = []
    warnings = []
    if not entries:
        warnings.append(
            "Kein bekanntes Schriftformat gefunden: nicht als 0 Zeichen interpretieren."
        )
    for i, (start, font, pos, stride, legacy) in enumerate(entries):
        boundary = entries[i + 1][0] if i + 1 < len(entries) else len(data)
        if legacy == "variable_contour_72":
            variable = _glyph_variable_contour_72(data, start, boundary, file_header)
            if variable is None:
                warnings.append(f"{font}: historische Zeile unvollstaendig.")
            else:
                lines.append((font, variable))
            continue
        glyphs = bytearray()
        confirmed = legacy in ("98_mixed_suffix", "98_marker_7f_82", "80_marker_84_85", "98_marker_7c_7e", "98_marker_80_81", "98_suffix_abaa", "106_suffix_27b7", "98_suffix_1142", "98_variable_marker_suffix", "98_variable_suffix", "106_period_suffix_dbb6", "106_marker_7d_7f", "106_marker_84", "98_extended_suffix", "106_marker_7f", "587_fixed_suffix", "106_marker_80_81", "106_marker_7d", "106_single_marker_82", "106_single_marker_83")
        limit = data[start + (47 if legacy == "80_marker_84_85" else 285)] if confirmed else data[start + 285] if stride == 587 or legacy in ('106_short_font', '80_marker_83_84', '98_numeric_7c', '98_single_font_specific') else 10000
        while pos + 10 <= len(data) and pos < boundary and len(glyphs) < limit:
            if confirmed:
                valid = _glyph_counter_profile(data, pos, legacy)
            elif legacy == '98_single_font_specific':
                valid = _glyph_single_font_specific(data[start:start + data[start - 1]], data, pos)
            elif legacy == '98_numeric_7c':
                valid = _glyph_98_numeric_7c(data, pos)
            elif legacy == '80_marker_83_84':
                valid = _glyph_80_marker_83_84(data, pos)
            elif stride == 587:
                valid = _glyph_587_variable(data, pos)
            elif font == "EVA2NEU V1.1" and stride == 98:
                valid = (data[pos + 1] in (0x7D, 0x80, 0x81)
                         and data[pos + 7:pos + 10] == b"\x81\x00\x00")
            elif legacy and legacy != '106_short_font':
                valid = ((data[pos + 1] in (0x80, 0x81, 0x82)
                          and data[pos + 7] in (0x80, 0x81))
                         or (data[pos + 1] in (0x7E, 0x7F)
                             and data[pos + 7] == 0x81))
            else:
                valid = (data[pos + 1] in ((0x7D, 0x7F, 0x80, 0x81, 0x82) if stride == 98 else (0x7E, 0x80, 0x81, 0x82))
                         and data[pos + 7:pos + 10] == b"\x81\x00\x00")
            if not valid:
                break
            glyphs.append(data[pos])
            pos += stride
        if glyphs:
            # Preserve the directory of the accepted font header, without
            # changing glyph validation or the established leaf normalization.
            raw = data[start:start + data[start - 1]] if start else b""
            if b"\\" in raw or b"/" in raw:
                value = raw.decode("latin-1").replace("/", "\\")
                directory, leaf = value.rsplit("\\", 1)
                if (directory and (leaf.casefold() == font.casefold()
                        or leaf.casefold().startswith(font.casefold() + ".")
                        or re.sub(r"D BT$", "", leaf).strip().casefold() == font.casefold())):
                    font = directory + "\\" + font
            elif data[start:start + 16] == b"Signum Standard\\":
                font = "Signum Standard\\" + font
            lines.append((font, bytes(glyphs)))
            if (confirmed or stride == 587 or legacy in ('106_short_font', '80_marker_83_84', '98_numeric_7c', '98_single_font_specific')) and len(glyphs) != limit:
                warnings.append(f"{font}: historische Zeile unvollstaendig.")
            if len(glyphs) == 10000:
                warnings.append(f"{font}: Sicherheitslimit erreicht; moeglicherweise unvollstaendig.")
        else:
            warnings.append(f"{font} bei Offset {start}: unbekannte Struktur, nicht gezaehlt.")
    return lines, warnings
