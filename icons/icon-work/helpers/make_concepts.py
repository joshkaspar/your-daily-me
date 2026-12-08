#!/usr/bin/env python3
"""Generate the three concepts for the typical show and the review sheets."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ydm_icon as Y, render as R

W = R.WORK
TYPICAL = ["news", "weather", "almanac", "sayings"]
VARIANTS = {"2": ["news", "sayings"], "3": ["news", "weather", "sayings"],
            "4": TYPICAL, "5": TYPICAL + ["watchlist"],
            "6": TYPICAL + ["watchlist", "almanac"],
            "8": ["news", "weather", "almanac", "watchlist", "watchlist", "sayings", "almanac", "watchlist"]}

def gen(concept, pal, mods, name):
    svg, els = Y.build(concept, Y.PALETTES[pal], mods)
    p = os.path.join(W, "concepts", name + ".svg")
    open(p, "w").write(svg)
    return p, els

cells, bands = [], []
y = 8
sizes = [256, 64, 32, 16]
for c in "abc":
    for pal, bg in (("light", "#ffffff"), ("dark", "#1e1e1e")):
        p, els = gen(c, pal, TYPICAL, "%s-%s-typical" % (c, pal))
        bands.append((y - 4, 264, bg))
        x = 16
        for s in sizes:
            out = os.path.join(W, "png", "%s-%s-typical-%d.png" % (c, pal, s))
            R.render_svg(p, out, s)
            cells.append((x, y + (256 - s) // 2 if s == 256 else y + 256 - s - 0, s, "../png/%s-%s-typical-%d.png" % (c, pal, s), False) if False else (x, y + (256 - s) // 2, s, "../concepts/%s-%s-typical.svg" % (c, pal), False))
            x += s + 16
        cells.append((x, y + 64, 128, "../png/%s-%s-typical-16.png" % (c, pal), True))
        lab = "#222" if pal == "light" else "#ddd"
        cells.append(("text", 16, y + 262 - 6, "concept %s  %s palette" % (c.upper(), pal), lab))
        y += 268
R.sheet(cells, os.path.join(W, "sheet-1.png"), 16 + 256 + 16 + 64 + 16 + 32 + 16 + 16 + 16 + 128 + 16, y, bands)

# sheet 2: module-count variants at 112 px
cells, bands = [], []
y = 8
for c in "abc":
    for pal, bg in (("light", "#ffffff"), ("dark", "#1e1e1e")):
        bands.append((y - 4, 128, bg))
        x = 16
        for n, mods in VARIANTS.items():
            p, els = gen(c, pal, mods, "%s-%s-n%s" % (c, pal, n))
            cells.append((x, y, 112, "../concepts/%s-%s-n%s.svg" % (c, pal, n), False))
            x += 128
        y += 132
R.sheet(cells, os.path.join(W, "sheet-2.png"), 16 + 6 * 128, y, bands)
print("ok")
