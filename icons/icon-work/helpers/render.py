#!/usr/bin/env python3
"""Render SVGs to PNG through a wrapper (image mode) with headless Chromium.

Never opens an icon SVG directly: every picture is a wrapper SVG that places
the icon with <image>, so no script in a file could run.
"""
import os
import subprocess
import struct
import tempfile
import time
from xml.sax.saxutils import escape, quoteattr

CHROME = os.path.expanduser(
    "~/.cache/ms-playwright/chromium_headless_shell-1234/"
    "chrome-headless-shell-linux64/chrome-headless-shell")
_PROFILE = None
WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # icon-work/
HELPERS = os.path.join(WORK, "helpers")


def _profile():
    global _PROFILE
    if _PROFILE is None:
        _PROFILE = tempfile.mkdtemp(prefix="icon-creator-browser-")
    return _PROFILE


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    return struct.unpack(">II", head[16:24])


def shot(wrapper, out_png, w, h):
    """Screenshot a wrapper SVG at exactly w x h, transparent background."""
    if os.path.exists(out_png):
        os.remove(out_png)
    args = [CHROME, "--disable-gpu", "--hide-scrollbars", "--mute-audio",
            "--no-first-run", "--user-data-dir=" + _profile(),
            "--disable-extensions", "--disable-sync",
            "--disable-background-networking", "--disable-component-update",
            "--no-pings", "--default-background-color=00000000",
            "--window-size=%d,%d" % (w, h), "--screenshot=" + out_png,
            "file://" + os.path.abspath(wrapper)]
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, timeout=60)
    for _ in range(100):
        if os.path.exists(out_png) and os.path.getsize(out_png) > 0:
            break
        time.sleep(0.1)
    got = png_size(out_png)
    if got != (w, h):
        raise RuntimeError("%s is %s, wanted %s" % (out_png, got, (w, h)))
    return out_png


def write_wrapper(path, w, h, body):
    with open(path, "w") as fh:
        fh.write('<svg xmlns="http://www.w3.org/2000/svg" '
                 'xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d">%s</svg>\n'
                 % (w, h, body))


def render_svg(svg_path, out_png, size, wrapper_dir=None):
    """One icon SVG -> PNG of size x size."""
    wrapper_dir = wrapper_dir or HELPERS
    name = os.path.splitext(os.path.basename(out_png))[0]
    wrapper = os.path.join(wrapper_dir, "wrap-%s.svg" % name)
    rel = os.path.relpath(svg_path, wrapper_dir)
    write_wrapper(wrapper, size, size, '<image href=%s width="%d" height="%d"/>' % (
        quoteattr(rel), size, size))
    return shot(wrapper, out_png, size, size)


def render_rect(svg_path, out_png, w, h, wrapper_dir=None):
    """A non-square SVG (banner) -> PNG of w x h."""
    wrapper_dir = wrapper_dir or HELPERS
    name = os.path.splitext(os.path.basename(out_png))[0]
    wrapper = os.path.join(wrapper_dir, "wrap-%s.svg" % name)
    rel = os.path.relpath(svg_path, wrapper_dir)
    write_wrapper(wrapper, w, h, '<image href=%s width="%d" height="%d"/>' % (
        quoteattr(rel), w, h))
    return shot(wrapper, out_png, w, h)


def sheet(cells, out_png, w, h, bands, label_font=12):
    """cells: list of (x, y, size, href_rel_to_helpers, pixelated)
    bands: list of (y, height, fill). Labels: (x, y, text) via cells with size 0."""
    body = ['<rect width="%d" height="%d" fill="#ffffff"/>' % (w, h)]
    for y, bh, fill in bands:
        body.append('<rect x="0" y="%d" width="%d" height="%d" fill="%s"/>' % (y, w, bh, fill))
    for c in cells:
        if c[0] == "text":
            _, x, y, text, fill = c
            body.append('<text x="%d" y="%d" font-family="sans-serif" font-size="%d" fill="%s">%s</text>' % (
                x, y, label_font, fill, escape(text)))
        else:
            x, y, size, href, pix = c
            style = ' style="image-rendering:pixelated"' if pix else ""
            body.append('<image href=%s x="%d" y="%d" width="%d" height="%d"%s/>' % (
                quoteattr(href), x, y, size, size, style))
    wrapper = os.path.join(HELPERS, "wrap-" + os.path.splitext(os.path.basename(out_png))[0] + ".svg")
    write_wrapper(wrapper, w, h, "".join(body))
    return shot(wrapper, out_png, w, h)
