"""Regenerate the Windows icon from the original vector artwork.

Developer-only dependencies: pip install cairosvg pillow
Run from any directory: python images/generate_icon.py
"""
from pathlib import Path
from io import BytesIO

import cairosvg
from PIL import Image

ROOT = Path(__file__).resolve().parent
SIZES = [(n, n) for n in (16, 24, 32, 48, 64, 128, 256)]

def main():
    png = cairosvg.svg2png(url=str(ROOT / "logo.svg"),
                           output_width=1024, output_height=1024)
    with Image.open(BytesIO(png)) as image:
        image.save(ROOT / "logo.ico", sizes=SIZES)
    with Image.open(ROOT / "logo.ico") as icon:
        assert icon.ico.sizes() == set(SIZES)

if __name__ == "__main__":
    main()
