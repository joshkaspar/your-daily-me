#!/usr/bin/env python3
"""Draw a show's cover from its show.yaml: one wave per segment, in episode order.

    python3 icons/cover_from_show.py                    # my/show.yaml -> my/cover.png
    python3 icons/cover_from_show.py path/to/show.yaml  # cover.png next to that show.yaml

The palette is `show.cover_palette` (default dawn). Each wave's weight is the
midpoint of the segment's `words` range. The daily workflow runs this only when
the show has no cover yet, so a cover stays the same until you remake it.
"""

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ydm_icon  # noqa: E402


def main() -> int:
    show_path = Path(sys.argv[1] if len(sys.argv) > 1 else "my/show.yaml")
    cfg = yaml.safe_load(show_path.read_text(encoding="utf-8"))
    palette = cfg["show"].get("cover_palette", ydm_icon.DEFAULT_PALETTE)
    modules = []
    for seg in cfg["segments"]:
        words = seg.get("words")
        modules.append(f"{seg['use']}:{(words[0] + words[1]) // 2}" if words else seg["use"])
    out = show_path.parent / "cover.png"
    ydm_icon.main(
        ["icon", "--palette", palette, "--modules", ",".join(modules), "--bleed", "--size", "3000", "--png", str(out)]
    )
    print(f"Wrote {out} (palette {palette}, waves {','.join(modules)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
