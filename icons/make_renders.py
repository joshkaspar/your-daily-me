#!/usr/bin/env python3
"""Render the test configurations in the Dawn palette, with checks.

    python3 icons/make_renders.py        # writes icons/renders/
Needs Pillow for the PNGs.
"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ydm_icon as Y
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(HERE, "renders")
PALETTE = "dawn"
CONFIGS = {
    "typical": "news,weather,almanac,sayings",
    "story-only": "almanac,almanac,sayings",
    "overloaded-8": "news,weather,almanac,watchlist,watchlist,sayings,almanac,watchlist",
}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SHEET_BG = "#1E1E1E"
FG = "#DDDDDD"


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def main():
    os.makedirs(OUT, exist_ok=True)
    pal = Y.load_palette(PALETTE)
    report, failed = [], False
    scenes = {}
    for name, mods in CONFIGS.items():
        waves = Y.resolve(Y.parse_modules(mods), pal)
        full, small = Y.build_scene(waves, pal), Y.build_scene(waves, pal, small=True)
        scenes[name] = (full, small)
        base = "%s-%s" % (name, PALETTE)
        open(os.path.join(OUT, base + ".svg"), "w").write(Y.scene_svg(full))
        open(os.path.join(OUT, base + "-small.svg"), "w").write(Y.scene_svg(small))
        Y.render_png(full, 512, os.path.join(OUT, base + ".png"))
        lines, problems = Y.check(waves, pal)
        failed |= bool(problems)
        report.append("== %s (%s) ==\n%s\n" % (name, mods, "\n".join(lines)))
    open(os.path.join(OUT, "checks.txt"), "w").write("\n".join(report))

    # sheet 1: each config at 256 and 64 px
    cell, pad = 256, 28
    W = pad + len(CONFIGS) * (cell + pad)
    H = pad + cell + 16 + 64 + 40
    sheet = Image.new("RGB", (W, H), SHEET_BG)
    d = ImageDraw.Draw(sheet)
    for i, name in enumerate(CONFIGS):
        x = pad + i * (cell + pad)
        full, _ = scenes[name]
        im = Y.render_png(full, cell)
        sheet.paste(im, (x, pad), im)
        sm = Y.render_png(full, 64)
        sheet.paste(sm, (x, pad + cell + 16), sm)
        d.text((x + 76, pad + cell + 36), name, font=font(15), fill=FG)
    sheet.save(os.path.join(OUT, "test-configs.png"))

    # sheet 2: sizes. full 64/32, small 32/24/16, both 16 px enlarged x8
    rh = 150
    W2, H2 = 820, rh * len(CONFIGS) + 10
    s2 = Image.new("RGB", (W2, H2), SHEET_BG)
    d2 = ImageDraw.Draw(s2)
    for i, name in enumerate(CONFIGS):
        y0 = 8 + i * rh
        full, small = scenes[name]
        d2.text((12, y0), name, font=font(12), fill=FG)
        x = 12
        for label, scene, size in (("full 64", full, 64), ("full 32", full, 32), ("small 32", small, 32),
                                   ("small 24", small, 24), ("small 16", small, 16), ("full 16", full, 16)):
            im = Y.render_png(scene, size)
            s2.paste(im, (x, y0 + 24), im)
            d2.text((x, y0 + 28 + size), label, font=font(10), fill=FG)
            x += max(size, 56) + 14
        for scene, ex, label in ((small, 540, "small 16 x8"), (full, 680, "full 16 x8")):
            im = Y.render_png(scene, 16).resize((128, 128), Image.NEAREST)
            s2.paste(im, (ex, y0 + 2), im)
            d2.text((ex, y0 + 134), label, font=font(10), fill=FG)
    s2.save(os.path.join(OUT, "size-check.png"))
    print("wrote", OUT, "- checks:", "PROBLEMS, see checks.txt" if failed else "all pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
