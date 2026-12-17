"""Generate docs/assets/pipeline.svg illustrating the six stages of core/run.py."""

from __future__ import annotations

from html import escape
from pathlib import Path

OUT_PATH = Path(__file__).resolve().parent / "pipeline.svg"

STAGES = [
    ("1. Fetch", "#8EC5E8", ["segments/<n>/fetch.py", "feeds, forecast,", "almanac, lists"]),
    ("2. Write", "#FFE6A8", ["adapters/writer/<n>", "brief + daily prompt", "drafts one script"]),
    ("3. Check", "#F28B82", ["core/check.py +", "segments/<n>/check.py", "minor / fatal rules"]),
    ("4. Update state", "#B9A3E3", ["segments/<n>/after.py", "records used items", "in state/"]),
    ("5. Voice & master", "#F6A65B", ["adapters/voice/<n>", "core/render.py", "−16 LUFS, 96k MP3"]),
    ("6. Publish", "#8EC5E8", ["adapters/publish/<n>", "gh-pages-rss", "updates feed.xml"]),
]


def arrow_right(x1: int, x2: int, y: int, color: str) -> str:
    tip = x2
    base = x2 - 6
    return (
        f'  <line x1="{x1}" y1="{y}" x2="{base}" y2="{y}" stroke="{color}" stroke-width="1.6"/>\n'
        f'  <polygon points="{tip},{y} {base},{y - 3.8} {base},{y + 3.8}" fill="{color}"/>'
    )


def arrow_up(x: int, y_tip: int, color: str) -> str:
    base = y_tip + 6
    return f'  <polygon points="{x},{y_tip} {x - 3.8},{base} {x + 3.8},{base}" fill="{color}"/>'


def build_svg() -> str:
    w, h = 980, 376
    card_w, card_h, gap = 142, 112, 16
    start_x, card_y = 24, 86

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        'role="img" aria-labelledby="title desc">',
        '  <title id="title">Your Daily Me episode pipeline</title>',
        '  <desc id="desc">core/run.py reads my/show.yaml and runs Fetch, Write, Check (with rewrite passes '
        "up to max_passes), Update state, Voice and master (with optional Whisper check), and Publish, "
        "producing episodes/YYYY-MM-DD.txt, state/, episodes/YYYY-MM-DD.mp3, and feed.xml.</desc>",
        f'  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="#1B1D3A" '
        'stroke="#5A5F8C" stroke-opacity="0.55" stroke-width="1.5"/>',
        '  <rect x="24" y="20" width="932" height="42" rx="10" fill="#23264A" stroke="#5A5F8C" stroke-opacity="0.45"/>',
        '  <text x="42" y="46" fill="#FFE6A8" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
        'font-size="13" font-weight="700">core/run.py</text>',
        '  <text x="148" y="46" fill="#F3EAD9" font-family="system-ui, -apple-system, Segoe UI, sans-serif" '
        'font-size="13">reads</text>',
        '  <text x="190" y="46" fill="#8EC5E8" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
        'font-size="13" font-weight="600">my/show.yaml</text>',
        '  <text x="298" y="46" fill="#B8B3CC" font-family="system-ui, -apple-system, Segoe UI, sans-serif" '
        'font-size="12.5">(show settings, segment order, writer / voice / publish adapters)</text>',
    ]

    centers: list[int] = []
    for idx, (title, accent, lines) in enumerate(STAGES):
        x = start_x + idx * (card_w + gap)
        cx = x + card_w // 2
        centers.append(cx)
        parts.append(
            f'  <rect x="{x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="11" '
            'fill="#23264A" stroke="#5A5F8C" stroke-opacity="0.6" stroke-width="1.2"/>'
        )
        parts.append(f'  <rect x="{x}" y="{card_y}" width="{card_w}" height="4" rx="2" fill="{accent}"/>')
        parts.append(
            f'  <text x="{x + 11}" y="{card_y + 26}" fill="{accent}" '
            'font-family="system-ui, -apple-system, Segoe UI, sans-serif" '
            f'font-size="13" font-weight="700">{escape(title)}</text>'
        )
        for j, line in enumerate(lines):
            is_code = "/" in line or line.endswith(".xml")
            fam = (
                "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
                if is_code
                else "system-ui, -apple-system, Segoe UI, sans-serif"
            )
            size = "9.8" if is_code else "11.2"
            color = "#F3EAD9" if j == 0 else "#B8B3CC"
            parts.append(
                f'  <text x="{x + 11}" y="{card_y + 49 + j * 19}" fill="{color}" '
                f'font-family="{fam}" font-size="{size}">{escape(line)}</text>'
            )
        if idx > 0:
            ax1 = x - gap + 2
            ax2 = x - 2
            ay = card_y + card_h // 2
            parts.append(arrow_right(ax1, ax2, ay, "#B8B3CC"))

    c_write, c_check = centers[1], centers[2]
    loop_y = card_y + card_h + 26
    tip_y = card_y + card_h + 3
    parts.append(
        f'  <path d="M {c_check} {card_y + card_h + 2} L {c_check} {loop_y} '
        f'L {c_write} {loop_y} L {c_write} {tip_y + 5}" '
        'fill="none" stroke="#F28B82" stroke-width="1.5" stroke-dasharray="4 3"/>'
    )
    parts.append(arrow_up(c_write, tip_y, "#F28B82"))
    parts.append(
        f'  <text x="{(c_write + c_check) // 2}" y="{loop_y + 18}" text-anchor="middle" fill="#F28B82" '
        'font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="11">'
        "rewrite pass on check problems (up to max_passes, default 3)</text>"
    )

    c_voice = centers[4]
    parts.append(
        f'  <text x="{c_voice}" y="{loop_y + 2}" text-anchor="middle" fill="#F6A65B" '
        'font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="10.8">'
        "optional Whisper audio check</text>"
    )
    parts.append(
        f'  <text x="{c_voice}" y="{loop_y + 17}" text-anchor="middle" fill="#B8B3CC" '
        'font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.2">'
        "(whisper_url)</text>"
    )

    out_y = 284
    outputs = [
        (170, 224, (c_write + c_check) // 2, loop_y + 26, "episodes/YYYY-MM-DD.txt", "checked episode script", "#FFE6A8"),
        (456, 162, centers[3], card_y + card_h + 2, "state/", "segment memory", "#B9A3E3"),
        (
            640,
            316,
            (centers[4] + centers[5]) // 2,
            card_y + card_h + 2,
            "episodes/YYYY-MM-DD.mp3  →  feed.xml",
            "mastered audio & RSS feed",
            "#8EC5E8",
        ),
    ]
    for ox, ow, anchor_x, line_top_y, label, sub, color in outputs:
        parts.append(
            f'  <line x1="{anchor_x}" y1="{line_top_y}" x2="{anchor_x}" y2="{out_y - 3}" '
            'stroke="#5A5F8C" stroke-width="1.2" stroke-dasharray="3 3"/>'
        )
        parts.append(
            f'  <rect x="{ox}" y="{out_y}" width="{ow}" height="64" rx="10" '
            'fill="#2C3058" stroke="#5A5F8C" stroke-opacity="0.55"/>'
        )
        parts.append(
            f'  <text x="{ox + 14}" y="{out_y + 26}" fill="{color}" '
            'font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="11.5" font-weight="600">{escape(label)}</text>'
        )
        parts.append(
            f'  <text x="{ox + 14}" y="{out_y + 46}" fill="#B8B3CC" '
            'font-family="system-ui, -apple-system, Segoe UI, sans-serif" '
            f'font-size="11.2">{escape(sub)}</text>'
        )

    parts.append("</svg>\n")
    return "\n".join(parts)


def main() -> None:
    OUT_PATH.write_text(build_svg(), encoding="utf-8")
    print(f"Wrote {OUT_PATH.name} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
