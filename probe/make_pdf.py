"""Build the image-only probe PDFs with Pillow.

Page one carries the Latin string and page two the Japanese string,
both as large black text on a white page with no text layer, and a
second PDF carries the same Japanese page at half the pixel
resolution.  The strings themselves are written to a truth file.
"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

DPI = 150
PAGE_PX = (1275, 1650)
PAGE_PX_LOW = (638, 825)
STR_LATIN = "SIEVE 2026"
STR_JA = "\u7be9\u306e\u89b3\u6e2c"

LATIN_FONTS = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "C:\\Windows\\Fonts\\arial.ttf",
    "C:\\Windows\\Fonts\\calibri.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/chinese/LiberationSans-Regular.ttf",
]

JA_FONTS = [
    "/System/Library/Fonts/Hiragino Mincho ProN.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "C:\\Windows\\Fonts\\meiryo.ttc",
    "C:\\Windows\\Fonts\\YuGothR.ttc",
    "C:\\Windows\\Fonts\\msgothic.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto-serif-sc/NotoSerifSC-Medium.ttf",
    "/usr/share/fonts/truetype/chinese/NotoSansSC-Regular.ttf",
]


def _glyph_marks(font_path, chars, px=64):
    """Rendered byte images of the characters under one font, or None
    when the font cannot load or any character comes out blank or as
    a repeated missing-glyph box."""
    try:
        font = ImageFont.truetype(font_path, px)
    except Exception:
        return None
    marks = {}
    for ch in sorted(set(chars)):
        if ch.isspace():
            continue
        image = Image.new("L", (px * 3, px * 2), 255)
        ImageDraw.Draw(image).text((px, px // 2), ch, font=font, fill=0)
        marks[ch] = image.tobytes()
    if any(set(marks[ch]) == {255} for ch in marks):
        return None
    if len(set(marks.values())) != len(marks):
        return None
    return marks


def pick_font(candidates, chars):
    """The first candidate that renders every character with its own
    distinct inked glyph."""
    for path in candidates:
        if os.path.exists(path) and _glyph_marks(path, chars):
            return path
    raise SystemExit("no candidate font renders %r" % (list(chars),))


def draw_page(size_px, text, font_path):
    """One white page with the text in large black glyphs, sized to
    the same page fraction on the full and the half resolution page."""
    image = Image.new("RGB", size_px, "white")
    draw = ImageDraw.Draw(image)
    size = int(size_px[1] * 0.16)
    while True:
        font = ImageFont.truetype(font_path, size)
        left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
        if right - left <= size_px[0] * 0.86 and \
                bottom - top <= size_px[1] * 0.5:
            break
        size = int(size * 0.9)
    x = (size_px[0] - (right - left)) // 2 - left
    y = (size_px[1] - (bottom - top)) // 2 - top
    draw.text((x, y), text, font=font, fill="black")
    return image


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    latin_path = pick_font(LATIN_FONTS, STR_LATIN)
    ja_path = pick_font(JA_FONTS, STR_JA)
    page1 = draw_page(PAGE_PX, STR_LATIN, latin_path)
    page2 = draw_page(PAGE_PX, STR_JA, ja_path)
    pdf_path = os.path.join(out_dir, "probe.pdf")
    page1.save(pdf_path, "PDF", save_all=True, append_images=[page2],
               resolution=DPI)
    page2_low = draw_page(PAGE_PX_LOW, STR_JA, ja_path)
    pdf_low_path = os.path.join(out_dir, "probe_low.pdf")
    # The same 150 dpi as the full page keeps the physical page small,
    # so the 150 dpi raster of this page carries half the pixels of the
    # full page raster and the recognition sees half the glyph detail.
    page2_low.save(pdf_low_path, "PDF", resolution=DPI)
    truth = {
        "page1": STR_LATIN,
        "page2": STR_JA,
        "latin_font": latin_path,
        "ja_font": ja_path,
        "page_px": list(PAGE_PX),
        "page_px_low": list(PAGE_PX_LOW),
        "dpi": DPI,
    }
    with open(os.path.join(out_dir, "truth.json"), "w",
              encoding="utf-8") as handle:
        json.dump(truth, handle, ensure_ascii=False, indent=1)
    print("probe.pdf and probe_low.pdf written; fonts: %s, %s"
          % (os.path.basename(latin_path), os.path.basename(ja_path)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out")
