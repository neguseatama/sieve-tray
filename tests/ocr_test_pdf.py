"""The image-only test PDF for the real OS verifications of the
2.31.0 OCR page: two pages with no text layer, the Latin string on
page one and the Japanese string on page two, drawn large and black
on white at 150 dpi page pixels.  The strings are the truth constants
the verifications compare the recognized text against.
"""

import os

from PIL import Image, ImageDraw, ImageFont

DPI = 150
PAGE_PX = (1275, 1650)
STR_PAGE1 = "SIEVE 2026"
STR_PAGE2 = "\u7be9\u306e\u89b3\u6e2c"  # 篩の観測

LATIN_FONTS = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "C:\\Windows\\Fonts\\arial.ttf",
    "C:\\Windows\\Fonts\\calibri.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

JA_FONTS = [
    "/System/Library/Fonts/Hiragino Mincho ProN.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "C:\\Windows\\Fonts\\meiryo.ttc",
    "C:\\Windows\\Fonts\\YuGothR.ttc",
    "C:\\Windows\\Fonts\\msgothic.ttc",
]


def _glyph_marks(font_path, chars, px=64):
    """Rendered byte images of the characters under one font, or
    ``None`` when the font cannot load or a character comes out blank
    or as a repeated missing-glyph box."""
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
    """One white page with the text in large black glyphs, centered."""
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


def build_test_pdf(out_path):
    """The two-page image-only PDF: page one carries the Latin string,
    page two the Japanese string."""
    page1 = draw_page(PAGE_PX, STR_PAGE1,
                      pick_font(LATIN_FONTS, STR_PAGE1))
    page2 = draw_page(PAGE_PX, STR_PAGE2,
                      pick_font(JA_FONTS, STR_PAGE2))
    page1.save(out_path, "PDF", save_all=True, append_images=[page2],
               resolution=DPI)
    return out_path
