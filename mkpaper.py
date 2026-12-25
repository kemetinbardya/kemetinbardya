#!/usr/bin/env python3
"""Builds one full book page of paper.

The paper of the book is the papyrus fibre (assets/papyrus-fibre.jpg, a strip of
882 x 5400), cropped to the page's shape, brought down to the page's own size
and to the colour the plates were blended against (230,218,196). Using the fibre
rather than the site's small paper tile keeps the weave even at print size,
with no seam and no streaking.

Output: assets/book-page.jpg (720 x 1280, the page at 100 dpi)
"""
import os
from PIL import Image, ImageFilter, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "assets", "papyrus-fibre.jpg")
OUT = os.path.join(HERE, "assets", "book-page.jpg")
W, H = 720, 1280
TARGET = (230, 218, 196)


def main():
    src = Image.open(SRC).convert("RGB")
    crop_h = round(src.width * H / W)
    top = (src.height - crop_h) // 2
    crop = src.crop((0, top, src.width, top + crop_h))
    page = crop.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    mean = ImageStat.Stat(page).mean
    shift = [TARGET[i] - mean[i] for i in range(3)]
    px = page.load()
    for y in range(H):
        for x in range(W):
            r, g, b = px[x, y]
            px[x, y] = (max(0, min(255, int(r + shift[0]))),
                        max(0, min(255, int(g + shift[1]))),
                        max(0, min(255, int(b + shift[2]))))
    page.save(OUT, "JPEG", quality=90, optimize=True)
    print("paper:", OUT, page.size, "mean", [round(v) for v in ImageStat.Stat(page).mean])


if __name__ == "__main__":
    main()
