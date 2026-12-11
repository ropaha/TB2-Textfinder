"""Reproducible whole-word search benchmark; no real customer data required."""
from __future__ import annotations

import argparse
import cProfile
import hashlib
import platform
import pstats
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tb2.jpeg_fast import search_data  # noqa: E402
from tb2.whole_words import contains_whole_word  # noqa: E402


def cases(scale):
    rng = random.Random(23108)
    partial = b"Das Hausmeister ist gross. " * (100_000 * scale)
    utf8 = "ÄÖÜ Hausmeister ".encode() * (100_000 * scale)
    utf16 = "😀 Hausmeister ".encode("utf-16le") * (100_000 * scale)
    glyph = bytearray(106 * 4)
    for i, char in enumerate(b"Haus"):
        glyph[i * 106:i * 106 + 4] = bytes((char, 0x81, 0, 0))
    return {
        "partial": (partial, "Haus", False),
        "late-hit": (partial + b" Haus ", "Haus", True),
        "utf8": (utf8, "Haus", False),
        "utf16": (utf16, "Haus", False),
        "random": (rng.randbytes(20_000_000 * scale), "Hausmeister", None),
        "repeated": (b"H" * (3_000_000 * scale), "Haus", False),
        "glyph": (bytes(glyph), "Haus", True),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", default="all",
                        choices=("all", "partial", "late-hit", "utf8", "utf16",
                                 "random", "repeated", "glyph"))
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--scale", type=int, default=1)
    parser.add_argument("--profile", action="store_true")
    parser.add_argument("--mode", choices=("core", "pipeline"), default="core")
    args = parser.parse_args()
    if args.repeat < 1 or args.scale < 1:
        parser.error("--repeat and --scale must be positive")
    search = contains_whole_word if args.mode == "core" else (
        lambda data, term: search_data(data, term, whole_word=True)
    )
    print(f"Python {platform.python_version()} | {platform.platform()}")
    print(f"mode={args.mode} repeat={args.repeat} scale={args.scale}")
    root = Path(__file__).resolve().parents[1]
    for name in ("whole_words.py", "glyphs.py", "search_engine.py", "jpeg_fast.py"):
        print(f"{name}: {hashlib.sha256((root / 'tb2' / name).read_bytes()).hexdigest()}")
    for name, (data, term, expected) in cases(args.scale).items():
        if args.case not in ("all", name):
            continue
        timings = []
        results = []
        for _ in range(args.repeat):
            started = time.perf_counter()
            results.append(search(data, term))
            timings.append(time.perf_counter() - started)
        if len(set(results)) != 1 or (expected is not None and results[0] != expected):
            raise AssertionError((name, results, expected))
        print(f"\n{name}: {len(data):,} bytes, result={results[0]}, "
              f"median={statistics.median(timings):.6f}s, "
              f"min={min(timings):.6f}s, max={max(timings):.6f}s", flush=True)
        if args.profile:
            profiler = cProfile.Profile()
            result = profiler.runcall(search, data, term)
            assert result == results[0]
            pstats.Stats(profiler).strip_dirs().sort_stats("cumulative").print_stats(20)


if __name__ == "__main__":
    main()
