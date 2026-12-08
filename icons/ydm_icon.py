#!/usr/bin/env python3
"""Your Daily Me - show icon and banner generator ("Dawn" design system).

One design: a sun rising from behind layered waves (its bottom third hidden). Every module of the
show is one wave, in the module's colour. See icons/README.md for the rules.

    # a show's icon (SVG, and PNG if Pillow is installed)
    python3 icons/ydm_icon.py icon --modules news:1150,weather:125,almanac:250,sayings:50 \\
        --svg icon.svg --png icon.png --size 512

    # the small variant used below 32 px
    python3 icons/ydm_icon.py icon --modules news,weather --small --svg small.svg

    # colours, contrast and distinctness for a palette + module list
    python3 icons/ydm_icon.py report --modules news,almanac,almanac

    # the banner (SVG); the PNG is rendered from it by a browser
    python3 icons/ydm_icon.py banner --svg banner.svg [--wide] [--glow]

--palette takes a preset name (dawn, dracula, nord, catppuccin-mocha, gruvbox,
tokyo-night, solarized, dark-modern, risograph, tomorrow-night, chinese-colors,
rose-pine-dawn, one-dark) or a JSON file with the same keys as PALETTES["dawn"].
Standard library only; Pillow only for --png.
"""
import argparse
import colorsys
import json
import math
import sys

# ------------------------------------------------------------------ palettes
PALETTES = {
    "dawn": {                       # night giving way to morning
        "bg": "#23264A",            # icon background (and the tile in the banner)
        "page": "#1B1D3A",          # banner page, darker so the icon tile stands out
        "tile": "#2C3058",          # the icon tile inside the banner (one step lighter)
        "gap": "#23264A",           # thin gaps between waves
        "sun": "#FFE6A8",           # the brightest element, always
        "text": "#F3EAD9",          # title and tagline
        "label": "#B8B3CC",         # ribbon and stage labels
        "box_edge": "#5A5F8C",      # stage box outline
        "shadow": "#12142A",        # tile shadow
        "glow": ["#1B1D3A", "#3A2F55"],   # optional banner gradient: top -> horizon
        # slots: news, weather, almanac, interests, quote, spare (other / merged)
        "accents": ["#F28B82", "#8EC5E8", "#B9A3E3", "#F6A65B", "#E9B949", "#7FD1AE"],
    },
    "dracula": {
        "bg": "#282A36",
        "page": "#1E1F29",
        "tile": "#343746",
        "gap": "#282A36",
        "sun": "#F8F8F2",
        "text": "#F8F8F2",
        "label": "#BFBFBF",
        "box_edge": "#6272A4",
        "shadow": "#14151C",
        "accents": ["#BD93F9", "#FF79C6", "#8BE9FD", "#50FA7B", "#F1FA8C", "#FFB86C"],
    },
    "nord": {
        "bg": "#2E3440",
        "page": "#242933",
        "tile": "#3B4252",
        "gap": "#2E3440",
        "sun": "#ECEFF4",
        "text": "#ECEFF4",
        "label": "#D8DEE9",
        "box_edge": "#4C566A",
        "shadow": "#1A1E26",
        "accents": ["#81A1C1", "#88C0D0", "#B48EAD", "#A3BE8C", "#EBCB8B", "#BF616A"],
    },
    "catppuccin-mocha": {
        "bg": "#1E1E2E",
        "page": "#181825",
        "tile": "#313244",
        "gap": "#1E1E2E",
        "sun": "#FAF4ED",
        "text": "#CDD6F4",
        "label": "#BAC2DE",
        "box_edge": "#585B70",
        "shadow": "#11111B",
        "accents": ["#CBA6F7", "#94E2D5", "#F5C2E7", "#FAB387", "#F9E2AF", "#89B4FA"],
    },
    "gruvbox": {
        "bg": "#282828",
        "page": "#1D2021",
        "tile": "#3C3836",
        "gap": "#282828",
        "sun": "#FBF1C7",
        "text": "#EBDBB2",
        "label": "#BDAE93",
        "box_edge": "#665C54",
        "shadow": "#141617",
        "accents": ["#FE8019", "#FABD2F", "#B8BB26", "#8EC07C", "#D3869B", "#FB4934"],
    },
    "tokyo-night": {
        "bg": "#1A1B26",
        "page": "#16161E",
        "tile": "#24283B",
        "gap": "#1A1B26",
        "sun": "#ECEFF4",
        "text": "#C0CAF5",
        "label": "#A9B1D6",
        "box_edge": "#414868",
        "shadow": "#0F1016",
        "accents": ["#7AA2F7", "#BB9AF7", "#7DCFFF", "#9ECE6A", "#FF9E64", "#F7768E"],
    },
    "solarized": {
        "bg": "#002B36",
        "page": "#00212B",
        "tile": "#073642",
        "gap": "#002B36",
        "sun": "#FDF6E3",
        "text": "#EEE8D5",
        "label": "#93A1A1",
        "box_edge": "#586E75",
        "shadow": "#00141A",
        "accents": ["#2AA198", "#268BD2", "#B58900", "#CB4B16", "#D33682", "#859900"],
    },
    "dark-modern": {
        "bg": "#1F1F1F",
        "page": "#181818",
        "tile": "#2B2B2B",
        "gap": "#1F1F1F",
        "sun": "#F3F3F3",
        "text": "#CCCCCC",
        "label": "#9D9D9D",
        "box_edge": "#474747",
        "shadow": "#111111",
        "accents": ["#569CD6", "#4EC9B0", "#C586C0", "#CE9178", "#DCDCAA", "#6A9955"],
    },
    "risograph": {
        "bg": "#1D2230",
        "page": "#151924",
        "tile": "#293044",
        "gap": "#1D2230",
        "sun": "#FFF7D6",
        "text": "#F7F3E9",
        "label": "#C4C0B8",
        "box_edge": "#4D556E",
        "shadow": "#0E1118",
        "accents": ["#FF48B0", "#3CA4FF", "#3AD29F", "#FF6C2F", "#FFE838", "#9D7BFF"],
    },
    "tomorrow-night": {
        "bg": "#1D1F21",
        "page": "#161719",
        "tile": "#282A2E",
        "gap": "#1D1F21",
        "sun": "#F2F4F6",
        "text": "#C5C8C6",
        "label": "#969896",
        "box_edge": "#373B41",
        "shadow": "#0E0F10",
        "accents": ["#81A2BE", "#B294BB", "#8ABEB7", "#B5BD68", "#F0C674", "#DE935F"],
    },
    "chinese-colors": {
        "bg": "#1B242E",
        "page": "#141B23",
        "tile": "#263340",
        "gap": "#1B242E",
        "sun": "#F0F5F9",
        "text": "#EAE7DF",
        "label": "#B5BCC2",
        "box_edge": "#48596B",
        "shadow": "#0E1319",
        "accents": ["#ED5736", "#5CB3CC", "#CCA4E3", "#F9A633", "#F0C239", "#42B883"],
    },
    "rose-pine-dawn": {
        "bg": "#FAF4ED",
        "page": "#F2E9E1",
        "tile": "#EAE0D5",
        "gap": "#FAF4ED",
        "sun": "#EA9D34",
        "text": "#575279",
        "label": "#797593",
        "box_edge": "#9893A5",
        "shadow": "#CECACD",
        "accents": ["#B4637A", "#286983", "#907AA9", "#D7827E", "#575279", "#56949F"],
    },
    "one-dark": {
        "bg": "#282C34",
        "page": "#21252B",
        "tile": "#333842",
        "gap": "#282C34",
        "sun": "#F0F4F8",
        "text": "#ABB2BF",
        "label": "#9DA5B4",
        "box_edge": "#4B5263",
        "shadow": "#181A1F",
        "accents": ["#61AFEF", "#C678DD", "#56B6C2", "#98C379", "#E5C07B", "#E06C75"],
    },
}
DEFAULT_PALETTE = "dawn"

# Module kind -> accent slot. The same slot is used in the icon and the banner.
SLOT = {
    "news": 0,
    "weather": 1,
    "almanac": 2, "story": 2, "history": 2,
    "watchlist": 3, "games": 3, "books": 3, "interests": 3,
    "sayings": 4, "quote": 4,
}
SPARE = 5                 # any other kind, and the merged "rest" wave
MAX_WAVES = 5             # more modules than this: the extras merge into one wave
MIN_CONTRAST = 3.0        # WCAG 2.x non-text contrast, wave vs background
MIN_DELTA_E = 15.0        # CIE76 distance that keeps two colours apart at 64 px
# Repeats of a kind: 2nd darker (toward the background), 3rd lighter (toward
# the sun), then smaller steps each way. (target, amount)
TONE_STEPS = [("bg", 0.0), ("bg", 0.38), ("sun", 0.42), ("bg", 0.18), ("sun", 0.22)]

# Runtime weight (words) when a module is given without "kind:words": the
# midpoint of the segment's default_words, so the icon follows the show.
DEFAULT_WORDS = {"news": 1150, "weather": 125, "almanac": 250, "story": 250,
                 "history": 250, "watchlist": 150, "games": 150, "books": 150,
                 "interests": 150, "sayings": 50, "quote": 50}
DEFAULT_OTHER_WORDS = 150

# The project's own icon: all five module kinds, in a balanced show.
PROJECT_MODULES = "news:400,weather:160,almanac:300,watchlist:220,sayings:120"


# ------------------------------------------------------------- colour maths
def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_hex(rgb):
    return "#" + "".join("%02X" % max(0, min(255, round(c * 255))) for c in rgb)


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    r, g, b = (_lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(hex_rgb(a)), luminance(hex_rgb(b))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def lab(h):
    """sRGB hex -> CIE L*a*b* (D65)."""
    r, g, b = (_lin(c) for c in hex_rgb(h))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def fn(t):
        return t ** (1 / 3.0) if t > 0.008856 else 7.787 * t + 16 / 116.0
    fx, fy, fz = fn(x), fn(y), fn(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def delta_e(a, b):
    return math.dist(lab(a), lab(b))


def mix(a, b, t):
    ra, rb = hex_rgb(a), hex_rgb(b)
    return rgb_hex(tuple(x + (y - x) * t for x, y in zip(ra, rb)))


def ensure_contrast(color, bg, minimum=MIN_CONTRAST):
    """Move lightness (keeping hue) away from bg until contrast >= minimum."""
    if contrast(color, bg) >= minimum:
        return color, False
    h, l, s = colorsys.rgb_to_hls(*hex_rgb(color))
    darker = luminance(hex_rgb(bg)) > 0.4
    cand = color
    for _ in range(100):
        l = max(0.0, l - 0.01) if darker else min(1.0, l + 0.01)
        cand = rgb_hex(colorsys.hls_to_rgb(h, l, s))
        if contrast(cand, bg) >= minimum:
            break
    return cand, True


def complete(pal):
    """Fill optional palette keys from the required ones (bg, sun, accents)."""
    p = dict(pal)
    if "sun" not in p and "ink" in p:          # older palettes called it ink
        p["sun"] = p["ink"]
    for key in ("bg", "sun", "accents"):
        if key not in p:
            raise ValueError("palette needs bg, sun and accents")
    p.setdefault("tile", p["bg"])
    p.setdefault("page", p["bg"])
    p.setdefault("gap", p["bg"])
    p.setdefault("text", p["sun"])
    p.setdefault("label", mix(p["text"], p["bg"], 0.3))
    p.setdefault("box_edge", mix(p["bg"], p["text"], 0.3))
    p.setdefault("shadow", "#000000")
    p.setdefault("glow", None)
    return p


def load_palette(arg):
    if arg in PALETTES:
        return complete(PALETTES[arg])
    with open(arg) as fh:
        return complete(json.load(fh))


# --------------------------------------------------- modules -> waves
def parse_modules(text):
    return [m for m in (t.strip() for t in text.split(",")) if m]


def resolve(modules, palette, max_waves=MAX_WAVES):
    """Ordered modules ("kind" or "kind:words") -> list of waves.

    * one wave per module, first module nearest the sun
    * more than max_waves: the first max_waves-1 stay, the rest merge into ONE
      last wave (weights add up, spare colour slot)
    * colour = the palette accent of the module's kind; repeats of a kind are
      toned darker / lighter in turn (TONE_STEPS), distinct but related
    * every colour is held to >= 3:1 against the background and the tile (hue kept)
    """
    items = []
    for m in modules:
        kind, _, w = m.strip().lower().partition(":")
        if not kind:
            continue
        items.append((kind, float(w) if w else float(DEFAULT_WORDS.get(kind, DEFAULT_OTHER_WORDS))))
    if not items:
        raise ValueError("need at least one module")
    merged = False
    if len(items) > max_waves:
        rest = sum(w for _, w in items[max_waves - 1:])
        items = items[:max_waves - 1] + [("other", rest)]
        merged = True
    accents = palette["accents"]
    seen = {}
    out = []
    for kind, weight in items:
        slot = SLOT.get(kind, SPARE)
        n = seen.get(slot, 0)
        seen[slot] = n + 1
        base = accents[slot % len(accents)]
        target, amount = TONE_STEPS[min(n, len(TONE_STEPS) - 1)]
        col = mix(base, palette[target], amount) if amount else base
        col, nudged = ensure_contrast(col, palette["bg"])
        col, nudged_tile = ensure_contrast(col, palette.get("tile", palette["bg"]))
        nudged = nudged or nudged_tile
        out.append({"kind": kind, "slot": slot, "color": col, "weight": weight,
                    "nudged": nudged, "merged": merged and kind == "other"})
    return out


def check(waves, palette):
    """Report lines + a list of problems: contrast, sun brightest, distinctness."""
    lines, problems = [], []
    bg, tile, sun = palette["bg"], palette["tile"], palette["sun"]
    for w in waves:
        c_bg, c_tile = contrast(w["color"], bg), contrast(w["color"], tile)
        lines.append("%-9s slot %d  %s  %4.1f:1 bg  %4.1f:1 tile  weight %-6g%s%s" % (
            w["kind"], w["slot"], w["color"], c_bg, c_tile, w["weight"],
            "  (nudged)" if w["nudged"] else "", "  (merged rest)" if w["merged"] else ""))
        if min(c_bg, c_tile) < MIN_CONTRAST:
            problems.append("%s below %.0f:1" % (w["kind"], MIN_CONTRAST))
    lines.append("%-9s         %s  %4.1f:1 bg  (fixed sun, L* %.0f)" % (
        "sun", sun, contrast(sun, bg), lab(sun)[0]))
    brightest = max(luminance(hex_rgb(w["color"])) for w in waves)
    if luminance(hex_rgb(sun)) <= brightest:
        problems.append("the sun is not the brightest colour")
    named = [(w["kind"], w["color"]) for w in waves] + [("sun", sun)]
    worst = None
    for i in range(len(named)):
        for j in range(i + 1, len(named)):
            d = delta_e(named[i][1], named[j][1])
            if worst is None or d < worst[0]:
                worst = (d, named[i][0], named[j][0])
            if d < MIN_DELTA_E:
                problems.append("%s and %s too close (dE %.1f)" % (named[i][0], named[j][0], d))
    if worst:
        lines.append("closest pair: %s / %s, dE %.1f (minimum %.0f)" % (worst[1], worst[2], worst[0], MIN_DELTA_E))
    lines.append("checks: " + ("all pass" if not problems else "; ".join(problems)))
    return lines, problems


def small_waves(waves):
    """Below 32 px: the sun plus at most three waves - the three heaviest,
    kept in episode order."""
    if len(waves) <= 3:
        return list(waves)
    keep = sorted(range(len(waves)), key=lambda i: (-waves[i]["weight"], i))[:3]
    return [waves[i] for i in sorted(keep)]


# ---------------------------------------------------------------- geometry
# viewBox 0 0 256 256. The container is a rounded square inset 8 (rx 58); the
# full-bleed variant (podcast cover) fills the whole square. The sun sits low:
# roughly its bottom third is hidden behind the top wave (drawn over it).
FULL = dict(sun=(150, 115, 36), top=122, bottom=248, amp=9, lam=190, gap=4, minfrac=0.13)
SMALL = dict(sun=(148, 125, 44), top=134, bottom=248, amp=7, lam=170, gap=9, minfrac=0.0)
ENTRY = (66.0, 190.0)     # straight part of the tile's left edge (icon units)
TILE_X = 8.0              # the tile's left edge (icon units)
STEP = 3.0
BOTTOM_FAR = 280          # below the container: clipped away


WEIGHT_POWER = 0.4        # sublinear scaling (w**0.4) so long segments don't crush short ones


def band_heights(weights, minfrac, power=WEIGHT_POWER):
    """Shares of the wave area, scaled by w**power, none below minfrac."""
    n = len(weights)
    scaled = [float(w) ** power for w in weights]
    tot = float(sum(scaled))
    share = [w / tot for w in scaled]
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


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Layout:
    """Where each wave sits. ridge(k, x) is the wavy boundary above wave k;
    ridge(n, x) is the wavy bottom of the last wave (used by the banner)."""

    def __init__(self, waves, P, proportional=True):
        n = len(waves)
        self.n, self.P = n, P
        height = P["bottom"] - P["top"]
        minfrac = min(P["minfrac"], 0.8 / n)
        weights = [w["weight"] if proportional else 1.0 for w in waves]
        self.thick = [s * height for s in band_heights(weights, minfrac)]
        self.base = [P["top"]]
        for t in self.thick:
            self.base.append(self.base[-1] + t)
        self.amp = []
        for k in range(n + 1):
            above = self.thick[k - 1] if k else self.thick[0]
            below = self.thick[k] if k < n else self.thick[n - 1]
            self.amp.append(min(P["amp"], 0.5 * min(above, below)))
        self.phase = [0.30 + 0.09 * k for k in range(n + 1)]

    def ridge(self, k, x):
        return self.base[k] + self.amp[k] * math.sin(
            2 * math.pi * (x / self.P["lam"] + self.phase[k]))

    def centre(self, k):
        return (self.base[k] + self.base[k + 1]) / 2.0


def xs_range(x0, x1):
    out, x = [], float(x0)
    while x < x1:
        out.append(x)
        x += STEP
    out.append(float(x1))
    return out


def arc_pts(cx, cy, r, a0, a1, n=14):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


def build_scene(waves, palette, bleed=False, small=False, proportional=True):
    """The icon as plain geometry: sun, a gap underlay, one polygon per wave.
    The waves are inset by half a gap on each shared edge, so the underlay
    (gap colour) shows through as thin lines between them."""
    if small:
        waves = small_waves(waves)
        P, proportional = SMALL, False
    else:
        P = FULL
    lay = Layout(waves, P, proportional)
    n, g = lay.n, P["gap"] / 2.0
    xs = xs_range(-8.0, 264.0)
    bands = []
    for k, w in enumerate(waves):
        tops = [(x, lay.ridge(k, x) + (g if k else 0.0)) for x in xs]
        bots = [(x, lay.ridge(k + 1, x) - g if k < n - 1 else BOTTOM_FAR) for x in xs]
        bands.append((tops + bots[::-1], w["color"]))
    under = [(x, lay.ridge(0, x) + 0.5) for x in xs] + [(264.0, BOTTOM_FAR), (-8.0, BOTTOM_FAR)]
    return {"bleed": bleed, "bg": palette["bg"], "gap_color": palette["gap"],
            "sun": P["sun"] + (palette["sun"],), "under": under, "bands": bands,
            "layout": lay, "waves": waves, "small": small}


# ------------------------------------------------------------------- SVG out
def f(x):
    s = ("%.1f" % x).rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def path_d(pts):
    return "M" + " L".join("%s %s" % (f(x), f(y)) for x, y in pts) + " Z"


def container_attrs(bleed):
    return (0, 0, 256, 0) if bleed else (8, 8, 240, 58)


def scene_svg(scene):
    x, y, w, rx = container_attrs(scene["bleed"])
    rect = '<rect x="%d" y="%d" width="%d" height="%d" rx="%d"' % (x, y, w, w, rx)
    sx, sy, sr, sc = scene["sun"]
    body = ('%s fill="%s"/><g clip-path="url(#c)"><circle cx="%d" cy="%d" r="%d" fill="%s"/>'
            '<path d="%s" fill="%s"/>%s</g>') % (
        rect, scene["bg"], sx, sy, sr, sc, path_d(scene["under"]), scene["gap_color"],
        "".join('<path d="%s" fill="%s"/>' % (path_d(p), c) for p, c in scene["bands"]))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
            '<defs><clipPath id="c">%s/></clipPath></defs>%s</svg>\n' % (rect, body))


# ----------------------------------------------------------------- PNG out
def render_png(scene, size, path=None):
    """Rasterise the scene with Pillow (supersampled, LANCZOS down)."""
    from PIL import Image, ImageDraw
    ss = max(2, min(32, 2048 // size))
    S = size * ss
    k = S / 256.0

    def rgb(h):
        return tuple(round(c * 255) for c in hex_rgb(h))

    def sc(pts):
        return [(x * k, y * k) for x, y in pts]

    layer = Image.new("RGBA", (S, S), rgb(scene["bg"]) + (255,))
    d = ImageDraw.Draw(layer)
    sx, sy, sr, scol = scene["sun"]
    d.ellipse([(sx - sr) * k, (sy - sr) * k, (sx + sr) * k, (sy + sr) * k], fill=rgb(scol))
    d.polygon(sc(scene["under"]), fill=rgb(scene["gap_color"]))
    for pts, c in scene["bands"]:
        d.polygon(sc(pts), fill=rgb(c))
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    x, y, w, rx = container_attrs(scene["bleed"])
    if scene["bleed"]:
        md.rectangle([0, 0, S, S], fill=255)
    else:
        md.rounded_rectangle([x * k, y * k, (x + w) * k - 1, (y + w) * k - 1], radius=rx * k, fill=255)
    layer.putalpha(mask)
    out = layer.resize((size, size), Image.LANCZOS)
    if path:
        out.save(path)
    return out


# ---------------------------------------------------------------- the banner
FONT = "'Ubuntu Sans','Segoe UI','Helvetica Neue',Arial,sans-serif"
STAGES = ["Writer", "Checker", "Voice"]
RIBBON_LABELS = {"news": "news", "weather": "weather", "almanac": "almanac",
                 "story": "almanac", "history": "almanac",
                 "watchlist": "your interests", "games": "your interests",
                 "books": "your interests", "interests": "your interests",
                 "sayings": "quote", "quote": "quote", "other": "more"}
LAYOUTS = {
    # s: icon scale (tile = 240*s px); cy: centre line of the ribbon bundle (px);
    # sp: ribbon spacing at the labels (px); w_in: ribbon width before the tile
    "main": dict(W=1280, H=640, s=1.5, cy=358, box_w=120, box_rx=16, centers=[370, 540, 710],
                 ribbon_x=226, label_x=64, sp=28, w_in=11, pad=16, role=22, lab=20,
                 title=56, tagline=30, shadow=(7, 9)),
    "wide": dict(W=1280, H=320, s=0.95, cy=180, box_w=100, box_rx=12, centers=[420, 600, 780],
                 ribbon_x=180, label_x=56, sp=24, w_in=8, pad=12, role=17, lab=15,
                 title=30, tagline=None, shadow=(5, 7)),
}
BOX_STYLES = {"dim70": ("page", 0.7), "tile80": ("tile", 0.8)}
DEFAULT_BOX = "tile80"
MIN_RIBBON_GAP = 3.0      # px between neighbouring ribbons at the tile edge


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def landing(lay, s, width):
    """Where each ribbon's centre meets the tile edge (icon units), or None if
    the ribbons do not fit at this width.

    The waves fill to the tile's bottom, so the lower ones meet the left edge
    only in the rounded corner. The ribbons are therefore spread evenly, in
    wave order, over the straight part of the edge from the top wave's upper
    edge down to the end of the straight part, each one wholly on the straight
    part, with at least MIN_RIBBON_GAP between neighbours."""
    n = lay.n
    hw = width / 2.0 / s
    top = max(lay.ridge(0, TILE_X), ENTRY[0]) + hw
    bot = ENTRY[1] - hw
    if n == 1:
        return [(top + bot) / 2.0] if top <= bot else None
    step = (bot - top) / (n - 1)
    if step * s < width + MIN_RIBBON_GAP - 1e-9:
        return None
    return [top + k * step for k in range(n)]


def banner_svg(palette, modules=PROJECT_MODULES, layout="main", glow=False, box=DEFAULT_BOX):
    """Labelled module ribbons run left to right behind three translucent
    stage boxes, grow to one shared width after the last box, and slide under
    the icon tile, spread evenly down the straight part of its left edge. The tile shows the
    standalone icon, unchanged. Colour always means a module, never a stage."""
    L = LAYOUTS[layout]
    W, H, s, cy = L["W"], L["H"], L["s"], L["cy"]
    waves = resolve(parse_modules(modules) if isinstance(modules, str) else modules, palette)
    scene = build_scene(waves, palette)
    lay, n = scene["layout"], len(waves)

    # shared width at the edge: halfway between the incoming width and the
    # mean band thickness at this scale, reduced until every ribbon fits
    w_in = float(L["w_in"])
    want = (w_in + s * sum(lay.thick) / n) / 2.0
    w_edge, land = want, landing(lay, s, want)
    if land is None:
        lo_w, hi_w = 0.0, want
        for _ in range(40):
            mid = (lo_w + hi_w) / 2.0
            if landing(lay, s, mid) is None:
                hi_w = mid
            else:
                lo_w = mid
        w_edge, land = lo_w, landing(lay, s, lo_w)
    if w_edge < 2.0:
        raise ValueError("no room for the ribbons on the tile edge")

    ix = W - 64 - 248 * s
    iy = cy - s * sum(land) / n
    tile_left = ix + TILE_X * s
    end_x = tile_left + 12 * s                  # ribbons end hidden under the tile
    grow_x = L["centers"][-1] + L["box_w"] / 2.0
    left_c = [cy + (k - (n - 1) / 2.0) * L["sp"] for k in range(n)]
    land_px = [iy + y * s for y in land]
    wob_amp = 0.1 * L["sp"]

    def centre(k, x):
        u = smoothstep((x - L["ribbon_x"]) / (tile_left - L["ribbon_x"]))
        c = left_c[k] + (land_px[k] - left_c[k]) * u
        return c + wob_amp * (1 - u) * math.sin(2 * math.pi * x / 230.0 + 0.9 * k)

    def width(x):
        return w_in + (w_edge - w_in) * smoothstep((x - grow_x) / (tile_left - grow_x))

    xs = xs_range(L["ribbon_x"], end_x)
    ribbons = []
    for k, w in enumerate(waves):
        tops = [(x, centre(k, x) - width(x) / 2) for x in xs]
        bots = [(x, centre(k, x) + width(x) / 2) for x in xs]
        cap = arc_pts(L["ribbon_x"], centre(k, L["ribbon_x"]), w_in / 2, math.pi / 2, 3 * math.pi / 2)
        ribbons.append((tops + bots[::-1] + cap, w["color"]))
    # guards: no ribbon touches another, none shows past the tile's corners
    for x in xs:
        for k in range(n - 1):
            if centre(k + 1, x) - centre(k, x) - width(x) < MIN_RIBBON_GAP - 1e-6:
                raise ValueError("ribbons %d and %d touch at x=%d" % (k, k + 1, x))
    for k in range(n):
        if (land_px[k] - w_edge / 2 < iy + ENTRY[0] * s - 1e-6
                or land_px[k] + w_edge / 2 > iy + ENTRY[1] * s + 1e-6):
            raise ValueError("ribbon %d would show past the tile corner" % k)

    rect = '<rect x="8" y="8" width="240" height="240" rx="58"'
    dy, blur = L["shadow"]
    defs = ['<filter id="soft" x="-25%%" y="-25%%" width="150%%" height="150%%">'
            '<feGaussianBlur stdDeviation="%s"/></filter>' % f(blur / s)]
    page_fill = palette["page"]
    if glow and palette.get("glow"):
        top_c, horizon_c = palette["glow"]
        defs.append('<linearGradient id="glow" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="%s">'
                    '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % (
                        f(cy), top_c, horizon_c))
        page_fill = "url(#glow)"
    icon = scene_svg(scene).strip().replace(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">',
        '<svg x="%s" y="%s" width="%s" height="%s" viewBox="0 0 256 256">' % (f(ix), f(iy), f(256 * s), f(256 * s)), 1)

    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">' % (W, H, W, H),
           '<defs>%s</defs>' % "".join(defs),
           '<rect width="%d" height="%d" fill="%s"/>' % (W, H, page_fill)]
    out += ['<path d="%s" fill="%s"/>' % (path_d(p), c) for p, c in ribbons]
    # stage boxes in front of the ribbons, sized to the bundle + label + padding
    btop, bbot = 1e9, -1e9
    for cx in L["centers"]:
        for xx in xs_range(cx - L["box_w"] / 2.0, cx + L["box_w"] / 2.0):
            btop = min(btop, min(centre(k, xx) for k in range(n)) - width(xx) / 2)
            bbot = max(bbot, max(centre(k, xx) for k in range(n)) + width(xx) / 2)
    box_top = btop - L["pad"] - L["role"] - 4
    box_bot = bbot + L["pad"]
    fill_key, fill_op = BOX_STYLES[box]
    for role, cx in zip(STAGES, L["centers"]):
        out.append('<rect x="%s" y="%s" width="%d" height="%s" rx="%d" fill="%s" fill-opacity="%s" stroke="%s" stroke-width="1.5"/>' % (
            f(cx - L["box_w"] / 2.0), f(box_top), L["box_w"], f(box_bot - box_top), L["box_rx"],
            palette[fill_key], fill_op, palette["box_edge"]))
        out.append('<text x="%s" y="%s" text-anchor="middle" font-family="%s" font-size="%d" font-weight="700" fill="%s">%s</text>' % (
            f(cx), f(box_top + L["pad"] + L["role"] * 0.75), FONT, L["role"], palette["label"], esc(role)))
    # the tile on top: shadow, then the standalone icon itself
    out.append('<g transform="translate(%s %s) scale(%s)">%s fill="%s" opacity="0.85" transform="translate(0 %s)" filter="url(#soft)"/></g>' % (
        f(ix), f(iy), "%.4f" % s, rect, palette["shadow"], f(dy / s)))
    out.append(icon)
    for w, c in zip(waves, left_c):
        out.append('<text x="%d" y="%s" font-family="%s" font-size="%d" fill="%s">%s</text>' % (
            L["label_x"], f(c + L["lab"] * 0.33), FONT, L["lab"], palette["label"],
            esc(RIBBON_LABELS.get(w["kind"], w["kind"]))))
    if L["tagline"]:
        tag_y = box_top - 34
        out.append('<text x="%d" y="%s" font-family="%s" font-size="%d" font-weight="800" fill="%s">Your Daily Me</text>' % (
            L["label_x"], f(tag_y - 48), FONT, L["title"], palette["text"]))
        out.append('<text x="%d" y="%s" font-family="%s" font-size="%d" fill="%s">Here’s your morning.</text>' % (
            L["label_x"], f(tag_y), FONT, L["tagline"], palette["text"]))
    else:
        out.append('<text x="%d" y="%s" font-family="%s" font-size="%d" font-weight="800" fill="%s">Your Daily Me</text>' % (
            L["label_x"], f(box_top - 14), FONT, L["title"], palette["text"]))
    out.append("<!-- ribbon width %.1f px in, %.1f px at the tile edge (wanted %.1f) -->" % (w_in, w_edge, want))
    out.append("</svg>\n")
    return "\n".join(out)


# ----------------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("icon", "report", "banner"):
        p = sub.add_parser(name)
        p.add_argument("--palette", default=DEFAULT_PALETTE, help="preset name or a JSON palette file")
        p.add_argument("--modules", default=PROJECT_MODULES,
                       help="comma-separated, in episode order; 'kind' or 'kind:words'")
        if name == "icon":
            p.add_argument("--small", action="store_true", help="the variant for sizes below 32 px")
            p.add_argument("--bleed", action="store_true", help="full-bleed square (podcast cover)")
            p.add_argument("--equal", action="store_true", help="ignore runtime weights")
            p.add_argument("--svg")
            p.add_argument("--png")
            p.add_argument("--size", type=int, default=512)
        if name == "banner":
            p.add_argument("--wide", action="store_true")
            p.add_argument("--glow", action="store_true", help="faint pre-dawn gradient behind the scene")
            p.add_argument("--box", choices=sorted(BOX_STYLES), default=DEFAULT_BOX, help="stage box fill")
            p.add_argument("--svg", required=True)
    a = ap.parse_args(argv)
    pal = load_palette(a.palette)
    if a.cmd == "report":
        lines, problems = check(resolve(parse_modules(a.modules), pal), pal)
        print("\n".join(lines))
        return 1 if problems else 0
    if a.cmd == "icon":
        scene = build_scene(resolve(parse_modules(a.modules), pal), pal, bleed=a.bleed,
                            small=a.small, proportional=not a.equal)
        if a.svg:
            open(a.svg, "w").write(scene_svg(scene))
        if a.png:
            render_png(scene, a.size, a.png)
        return 0
    open(a.svg, "w").write(banner_svg(pal, a.modules, "wide" if a.wide else "main", a.glow, a.box))
    return 0


if __name__ == "__main__":
    sys.exit(main())
