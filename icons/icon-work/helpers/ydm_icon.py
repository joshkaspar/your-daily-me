#!/usr/bin/env python3
"""Your Daily Me - modular show icon generator (stdlib only).

Turns a palette and an ordered module list into a standalone SVG
(viewBox 0 0 256 256, no text, no external references).

    python3 ydm_icon.py --concept a --palette light \
        --modules news,weather,almanac,sayings --out icon.svg

The mapping rules live in resolve_elements() and in each concept function;
docs for people are in icons/README.md.
"""
import argparse
import colorsys
import json
import math
import sys

# ---------------------------------------------------------------- palettes
# A palette = a background, an "ink" (the one fixed neutral: the listener
# core / the sun) and six accents, one per module slot.
PALETTES = {
    "light": {   # "Morning": warm cream paper, deep accents
        "bg": "#FBF1E3", "ink": "#3A2C2A",
        "accents": ["#C8452D", "#2F7F9E", "#7B5EA7", "#3E8E5A", "#B9740F", "#5B6B7A"],
    },
    "dark": {    # "Early": night blue, soft glowing accents
        "bg": "#1F2233", "ink": "#F6E9D8",
        "accents": ["#FF8A65", "#6EC1E4", "#B79CED", "#7BD389", "#FFC857", "#9FB0C0"],
    },
}

# Module kind -> accent slot. Same slot in the icon and in the banner.
SLOT = {
    "news": 0,
    "weather": 1,
    "almanac": 2, "story": 2, "history": 2,
    "watchlist": 3, "games": 3, "books": 3, "interests": 3,
    "sayings": 4, "quote": 4,
}
# Default runtime weight (words) per module kind: midpoint of the segments'
# default_words, used by concept D when a module has no explicit "kind:words".
DEFAULT_WORDS = {"news": 1150, "weather": 125, "almanac": 250, "story": 250,
                 "history": 250, "watchlist": 150, "games": 150, "books": 150,
                 "interests": 150, "sayings": 50, "quote": 50}
DEFAULT_OTHER_WORDS = 150
SPARE = 5            # any other module kind, and the merged "rest" element
MAX_ELEMENTS = 6
MIN_CONTRAST = 3.0   # WCAG 2.x non-text contrast, element vs background
TONE_STEPS = [0.0, 0.35, 0.60, 0.75]   # repeat of a kind mixes toward ink


# ------------------------------------------------------------ colour maths
def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_hex(rgb):
    return "#" + "".join("%02X" % max(0, min(255, round(c * 255))) for c in rgb)


def luminance(rgb):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(hex_rgb(a)), luminance(hex_rgb(b))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def mix(a, b, t):
    ra, rb = hex_rgb(a), hex_rgb(b)
    return rgb_hex(tuple(x + (y - x) * t for x, y in zip(ra, rb)))


def ensure_contrast(color, bg, minimum=MIN_CONTRAST):
    """Move lightness (keeping hue) away from bg until contrast >= minimum."""
    if contrast(color, bg) >= minimum:
        return color, False
    h, l, s = colorsys.rgb_to_hls(*hex_rgb(color))
    darker = luminance(hex_rgb(bg)) > 0.4
    for _ in range(100):
        l = max(0.0, l - 0.01) if darker else min(1.0, l + 0.01)
        cand = rgb_hex(colorsys.hls_to_rgb(h, l, s))
        if contrast(cand, bg) >= minimum:
            return cand, True
    return cand, True


# ------------------------------------------------------ module -> elements
def resolve_elements(modules, palette):
    """Ordered module kinds -> list of dicts {kind, color, nudged}.

    * one element per module, in episode order
    * more than 6 modules: the first 5 stay, the rest merge into ONE sixth
      element (spare slot)
    * colour = palette accent for the module's kind; a repeated kind is
      toned toward ink (so repeats stay distinct but visibly related)
    * every colour is checked against the background (>= 3:1) and nudged
    """
    items = []
    for m in modules:
        m = m.strip().lower()
        if not m:
            continue
        kind, _, w = m.partition(":")
        items.append((kind, float(w) if w else float(DEFAULT_WORDS.get(kind, DEFAULT_OTHER_WORDS))))
    if len(items) < 1:
        raise ValueError("need at least one module")
    merged = False
    if len(items) > MAX_ELEMENTS:
        rest = sum(w for _, w in items[MAX_ELEMENTS - 1:])
        items = items[:MAX_ELEMENTS - 1] + [("other", rest)]
        merged = True
    accents = palette["accents"]
    seen = {}
    out = []
    for k, weight in items:
        slot = SLOT.get(k, SPARE)
        n = seen.get(slot, 0)
        seen[slot] = n + 1
        base = accents[slot % len(accents)]
        tone = TONE_STEPS[min(n, len(TONE_STEPS) - 1)]
        col = mix(base, palette["ink"], tone) if tone else base
        col, nudged = ensure_contrast(col, palette["bg"])
        out.append({"kind": k, "slot": slot, "color": col, "nudged": nudged, "weight": weight,
                    "merged": merged and k == "other"})
    return out


def report(elements, palette):
    lines = []
    for e in elements:
        lines.append("%-10s slot %d %s  %.1f:1%s" % (
            e["kind"], e["slot"], e["color"], contrast(e["color"], palette["bg"]),
            "  (nudged)" if e["nudged"] else ""))
    lines.append("ink        %s  %.1f:1" % (palette["ink"], contrast(palette["ink"], palette["bg"])))
    return "\n".join(lines)


# ------------------------------------------------------------------ helpers
def f(x):
    s = ("%.2f" % x).rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def container(palette, bleed, cid):
    """The fixed container: rounded square (or full-bleed square for covers)."""
    rx = 0 if bleed else 58
    x = 0 if bleed else 8
    w = 256 if bleed else 240
    rect = '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s"/>' % (
        x, x, w, w, rx, palette["bg"])
    clip = '<clipPath id="%s"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>' % (
        cid, x, x, w, w, rx)
    return rect, clip


def svg_doc(defs, body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
            '<defs>%s</defs>%s</svg>\n' % (defs, body))


# ---------------------------------------------------------------- concept A
def concept_a(elements, palette, bleed=False):
    """Daybreak fan: a half-sun split into one wedge per module, left to right,
    sitting on a horizon bar. Fixed ink core = the listener."""
    n = len(elements)
    cx, cy = 128, 166
    R, r = 104, 34          # outer / inner radius of the wedge ring
    stroke = 8              # rounding stroke (round joins)
    vis_gap = 6             # visible gap between neighbours
    g = vis_gap + stroke    # geometry gap
    Ro, ri = R - stroke / 2, r + stroke / 2
    rect, clip = container(palette, bleed, "c")

    def pt(rad, th):
        return cx + rad * math.cos(th), cy - rad * math.sin(th)

    parts = []
    for i, e in enumerate(elements):
        t0 = math.pi - i * math.pi / n          # left edge angle
        t1 = math.pi - (i + 1) * math.pi / n    # right edge angle
        # parallel gaps: offset each radial edge by g/2 perpendicular
        o0, o1 = t0 - math.asin(min(1, (g / 2) / Ro)), t1 + math.asin(min(1, (g / 2) / Ro))
        i0, i1 = t0 - math.asin(min(1, (g / 2) / ri)), t1 + math.asin(min(1, (g / 2) / ri))
        xo0, yo0 = pt(Ro, o0)
        xo1, yo1 = pt(Ro, o1)
        xi1, yi1 = pt(ri, i1)
        xi0, yi0 = pt(ri, i0)
        d = ("M%s %s A%s %s 0 0 1 %s %s L%s %s A%s %s 0 0 0 %s %s Z" % (
            f(xo0), f(yo0), f(Ro), f(Ro), f(xo1), f(yo1),
            f(xi1), f(yi1), f(ri), f(ri), f(xi0), f(yi0)))
        parts.append('<path d="%s" fill="%s" stroke="%s" stroke-width="%d" stroke-linejoin="round"/>' % (
            d, e["color"], e["color"], stroke))
    # fixed core (the listener) and horizon
    core = 24
    parts.append('<path d="M%s %s A%d %d 0 0 1 %s %s Z" fill="%s" stroke="%s" stroke-width="%d" stroke-linejoin="round"/>' % (
        f(cx - core), f(cy - 3), core, core, f(cx + core), f(cy - 3), palette["ink"], palette["ink"], 6))
    parts.append('<rect x="36" y="178" width="184" height="14" rx="7" fill="%s"/>' % palette["ink"])
    return svg_doc(clip, rect + "".join(parts))


# ---------------------------------------------------------------- concept B
def concept_b(elements, palette, bleed=False):
    """Dial ring: a ring of round-capped arcs, one per module, clockwise from
    12 o'clock; a fixed ink dot in the middle (the listener)."""
    n = len(elements)
    cx = cy = 128
    ring_r, sw = 76, 44
    gap = 8                              # visible gap along the ring
    rect, clip = container(palette, bleed, "c")
    parts = []
    full = 2 * math.pi
    for i, e in enumerate(elements):
        a0 = -math.pi / 2 + i * full / n
        a1 = -math.pi / 2 + (i + 1) * full / n
        m = (gap / 2 + sw / 2) / ring_r
        s, t = a0 + m, a1 - m
        if t - s < 0.02:                 # keep a visible dot at minimum
            mid = (s + t) / 2
            s, t = mid - 0.01, mid + 0.01
        x0, y0 = cx + ring_r * math.cos(s), cy + ring_r * math.sin(s)
        x1, y1 = cx + ring_r * math.cos(t), cy + ring_r * math.sin(t)
        large = 1 if (t - s) > math.pi else 0
        d = "M%s %s A%d %d 0 %d 1 %s %s" % (f(x0), f(y0), ring_r, ring_r, large, f(x1), f(y1))
        parts.append('<path d="%s" fill="none" stroke="%s" stroke-width="%d" stroke-linecap="round"/>' % (
            d, e["color"], sw))
    parts.append('<circle cx="128" cy="128" r="30" fill="%s"/>' % palette["ink"])
    return svg_doc(clip, rect + "".join(parts))


# ---------------------------------------------------------------- concept C
def concept_c(elements, palette, bleed=False):
    """Ridgelines: a sun rising behind layered hills, one ridge per module,
    farthest (first module) at the back, nearest (last) in front."""
    n = len(elements)
    rect, clip = container(palette, bleed, "c")
    top, bottom = 124, 236
    step = (bottom - top) / n
    parts = ['<circle cx="150" cy="96" r="44" fill="%s"/>' % palette["ink"]]
    for i, e in enumerate(elements):
        base = top + i * step
        amp = 11 if n <= 4 else 8
        lam = 210 - 22 * (i % 3)
        phase = 0.35 + 0.31 * i
        pts = []
        x = -8.0
        while x <= 264.0:
            y = base + amp * math.sin(2 * math.pi * (x / lam + phase))
            pts.append((x, y))
            x += 3
        d = "M%s %s" % (f(pts[0][0]), f(pts[0][1]))
        d += "".join(" L%s %s" % (f(px), f(py)) for px, py in pts[1:])
        d += " L264 264 L-8 264 Z"
        parts.append('<path d="%s" fill="%s" stroke="%s" stroke-width="7" stroke-linejoin="round"/>' % (
            d, e["color"], palette["bg"]))
    body = rect + '<g clip-path="url(#c)">' + "".join(parts) + "</g>"
    return svg_doc(clip, body)


# ---------------------------------------------------------------- concept D
def band_heights(weights, minfrac):
    """Shares of the sun's height, proportional to weights, none below minfrac."""
    n = len(weights)
    tot = float(sum(weights))
    share = [w / tot for w in weights]
    fixed = set()
    while True:
        free = [i for i in range(n) if i not in fixed]
        rem = 1.0 - minfrac * len(fixed)
        ssum = sum(share[i] for i in free)
        out = [minfrac if i in fixed else rem * share[i] / ssum for i in range(n)]
        low = [i for i in free if out[i] < minfrac - 1e-9]
        if not low:
            return out
        fixed.update(low)


def concept_d(elements, palette, bleed=False, proportional=True):
    """Sunrise bands: a half-sun on a horizon, stacked bands, one per module,
    first module nearest the horizon. Band thickness ~ the module's share of
    the runtime (minimum thickness enforced). Soft sky gradient derived from
    the palette; darker ground below the horizon."""
    n = len(elements)
    cx, hy, R = 128, 184, 104
    stroke, vis_gap = 5, 4
    gg = vis_gap + stroke
    Rg = R - stroke / 2.0
    minfrac = min(0.13, 0.8 / n)
    weights = [e["weight"] if proportional else 1.0 for e in elements]
    hs = band_heights(weights, minfrac)
    bg = palette["bg"]
    # sky glow = background pulled toward the average of the module colours
    cols = [hex_rgb(e["color"]) for e in elements]
    avg = rgb_hex(tuple(sum(c[i] for c in cols) / n for i in range(3)))
    glow = mix(bg, avg, 0.38)
    bg_light = luminance(hex_rgb(bg)) > 0.4
    ground = mix(bg, palette["ink"] if bg_light else "#000000", 0.30 if bg_light else 0.40)
    rect, clip = container(palette, bleed, "c")
    defs = clip + ('<radialGradient id="sky" gradientUnits="userSpaceOnUse" cx="128" cy="%d" r="160">'
                   '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></radialGradient>' % (hy, glow, bg))
    parts = ['<rect x="0" y="0" width="256" height="%d" fill="url(#sky)"/>' % hy,
             '<rect x="0" y="%d" width="256" height="%d" fill="%s"/>' % (hy, 256 - hy, ground)]
    acc = 0.0
    for i, e in enumerate(elements):
        col, _ = ensure_contrast(e["color"], glow)     # hold up on the glow too
        h0 = acc * R
        acc += hs[i]
        h1 = acc * R
        lo = h0 + (gg / 2.0 if i > 0 else 6)
        hi = (h1 - gg / 2.0) if i < n - 1 else Rg
        wl = math.sqrt(max(Rg * Rg - lo * lo, 0))
        wh = math.sqrt(max(Rg * Rg - hi * hi, 0))
        d = ("M%s %s A%s %s 0 0 1 %s %s L%s %s A%s %s 0 0 1 %s %s Z" % (
            f(cx - wl), f(hy - lo), f(Rg), f(Rg), f(cx - wh), f(hy - hi),
            f(cx + wh), f(hy - hi), f(Rg), f(Rg), f(cx + wl), f(hy - lo)))
        parts.append('<path d="%s" fill="%s" stroke="%s" stroke-width="%d" stroke-linejoin="round"/>' % (
            d, col, col, stroke))
        e["color"] = col
    body = rect + '<g clip-path="url(#c)">' + "".join(parts) + "</g>"
    return svg_doc(defs, body)


CONCEPTS = {"a": concept_a, "b": concept_b, "c": concept_c, "d": concept_d}


def build(concept, palette, modules, bleed=False):
    els = resolve_elements(modules, palette)
    return CONCEPTS[concept](els, palette, bleed), els


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--concept", default="a", choices=sorted(CONCEPTS))
    p.add_argument("--palette", default="light",
                   help="light, dark, or a path to a JSON file {bg, ink, accents[]}")
    p.add_argument("--modules", required=True, help="comma-separated, in episode order")
    p.add_argument("--bleed", action="store_true", help="full-bleed square (podcast cover)")
    p.add_argument("--out", required=True)
    p.add_argument("--report", action="store_true")
    a = p.parse_args(argv)
    pal = PALETTES.get(a.palette)
    if pal is None:
        with open(a.palette) as fh:
            pal = json.load(fh)
    svg, els = build(a.concept, pal, a.modules.split(","), a.bleed)
    with open(a.out, "w") as fh:
        fh.write(svg)
    if a.report:
        print(report(els, pal))


if __name__ == "__main__":
    main()
