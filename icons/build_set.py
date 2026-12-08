#!/usr/bin/env python3
"""Export the project icon as a full cross-platform set.

    python3 icons/build_set.py [--palette light] [--modules ...] [--name your-daily-me]

Writes icons/<name>/ (never into a non-empty folder: -2, -3 ... are tried):
master PNG + SVGs, Windows .ico, macOS .icns, Linux hicolor tree + .desktop,
web favicons + manifest, and the 3000 px podcast cover. Sizes below 32 px use
the simplified variant (sun + at most three waves). Needs Pillow.
"""
import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ydm_icon as Y

TITLE = "Your Daily Me"
SMALL_BELOW = 32
HICOLOR = [16, 22, 24, 32, 48, 64, 96, 128, 192, 256, 512]
ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]
FAVICON_SIZES = [16, 32, 48]
ICNS = [("icp4", 16), ("icp5", 32), ("ic11", 32), ("icp6", 64), ("ic12", 64),
        ("ic07", 128), ("ic08", 256), ("ic13", 256), ("ic09", 512), ("ic14", 512), ("ic10", 1024)]


def fresh_dir(base):
    path, i = base, 1
    while os.path.exists(path) and os.listdir(path):
        i += 1
        path = "%s-%d" % (base, i)
    os.makedirs(path, exist_ok=True)
    return path


def write_ico(path, pngs):
    """pngs: {size: png path}; PNG-compressed entries, smallest first."""
    sizes = sorted(pngs)
    blobs = [open(pngs[s], "rb").read() for s in sizes]
    head = struct.pack("<HHH", 0, 1, len(sizes))
    off = 6 + 16 * len(sizes)
    entries = b""
    for s, b in zip(sizes, blobs):
        entries += struct.pack("<BBBBHHII", 0 if s >= 256 else s, 0 if s >= 256 else s,
                               0, 0, 1, 32, len(b), off)
        off += len(b)
    with open(path, "wb") as fh:
        fh.write(head + entries + b"".join(blobs))


def write_icns(path, pngs):
    body = b""
    for typ, size in ICNS:
        b = open(pngs[size], "rb").read()
        body += typ.encode() + struct.pack(">I", len(b) + 8) + b
    with open(path, "wb") as fh:
        fh.write(b"icns" + struct.pack(">I", len(body) + 8) + body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--palette", default=Y.DEFAULT_PALETTE)
    ap.add_argument("--modules", default=Y.PROJECT_MODULES)
    ap.add_argument("--name", default="your-daily-me")
    a = ap.parse_args()
    pal = Y.load_palette(a.palette)
    waves = Y.resolve(Y.parse_modules(a.modules), pal)
    full = Y.build_scene(waves, pal)
    small = Y.build_scene(waves, pal, small=True)
    bleed = Y.build_scene(waves, pal, bleed=True)

    root = fresh_dir(os.path.join(HERE, a.name))
    name = os.path.basename(root)
    work = os.path.join(HERE, "icon-work", "png")
    os.makedirs(work, exist_ok=True)

    # every PNG once, small variant below 32 px
    sizes = sorted(set(HICOLOR + ICO_SIZES + FAVICON_SIZES + [s for _, s in ICNS] + [192, 512, 1024]))
    png = {}
    for s in sizes:
        p = os.path.join(work, "%s-%d.png" % (name, s))
        Y.render_png(small if s < SMALL_BELOW else full, s, p)
        png[s] = p
    touch = os.path.join(work, name + "-apple-touch-180.png")
    Y.render_png(bleed, 180, touch)
    maskable = os.path.join(work, name + "-maskable-512.png")
    Y.render_png(bleed, 512, maskable)

    def put(rel, data=None, src=None):
        dst = os.path.join(root, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        mode = "wb" if (src or isinstance(data, bytes)) else "w"
        with open(dst, mode) as fh:
            fh.write(open(src, "rb").read() if src else data)
        return dst

    full_svg, small_svg = Y.scene_svg(full), Y.scene_svg(small)
    put("icon-1024.png", src=png[1024])
    put("icon.svg", full_svg)
    put("icon-small.svg", small_svg)
    os.makedirs(os.path.join(root, "cover"), exist_ok=True)
    Y.render_png(bleed, 3000, os.path.join(root, "cover", "cover-3000.png"))

    os.makedirs(os.path.join(root, "windows"), exist_ok=True)
    write_ico(os.path.join(root, "windows", name + ".ico"), {s: png[s] for s in ICO_SIZES})
    os.makedirs(os.path.join(root, "macos"), exist_ok=True)
    write_icns(os.path.join(root, "macos", name + ".icns"), png)

    for s in HICOLOR:
        put("linux/hicolor/%dx%d/apps/%s.png" % (s, s, name), src=png[s])
    put("linux/scalable/apps/%s.svg" % name, full_svg)
    put("linux/%s.desktop" % name,
        "[Desktop Entry]\nType=Application\nName=%s\n"
        "Comment=Install the hicolor folder into ~/.local/share/icons; Icon= is the icon name, not a path\n"
        "Icon=%s\nExec=%s\nCategories=AudioVideo;Audio;\n" % (TITLE, name, name))

    os.makedirs(os.path.join(root, "web"), exist_ok=True)
    write_ico(os.path.join(root, "web", "favicon.ico"), {s: png[s] for s in FAVICON_SIZES})
    put("web/favicon.svg", small_svg)
    put("web/apple-touch-icon.png", src=touch)
    put("web/icon-192.png", src=png[192])
    put("web/icon-512.png", src=png[512])
    put("web/icon-maskable-512.png", src=maskable)
    put("web/site.webmanifest", json.dumps({
        "name": TITLE, "short_name": TITLE,
        "icons": [
            {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]},
        indent=2) + "\n")
    put("web/head.html",
        '<link rel="icon" href="/favicon.ico" sizes="48x48">\n'
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
        '<link rel="manifest" href="/site.webmanifest">\n')
    print(root)


if __name__ == "__main__":
    main()
