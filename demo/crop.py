"""Cut the white below the content of a screenshot, keeping a margin.

Usage: crop.py PNG... (each file is written over). The content is what is not the page's white
right of the sidebar; the sidebar's lower part (Quit, the language) is cut with the white."""

import sys

from PIL import Image

MARGIN = 64  # pixels below the lowest content, at the 2x scale of the pictures


def crop(path: str) -> None:
    img = Image.open(path).convert("RGB")
    w, h = img.size
    left = int(w * 0.2)  # right of the sidebar
    page = img.crop((left, 0, w, h)).convert("L").point(lambda v: 255 if v > 250 else 0)
    inverted = page.point(lambda v: 255 - v)
    box = inverted.getbbox()
    bottom = min(h, (box[3] if box else h) + MARGIN)
    img.crop((0, 0, w, bottom)).save(path, optimize=True)
    print(f"{path}: {w}x{bottom}")


for p in sys.argv[1:]:
    crop(p)
