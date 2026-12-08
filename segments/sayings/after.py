"""Move the chosen saying to Used (in sayings.md or pack state) and rotate skipped sayings."""

from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path


def norm(t: str) -> str:
    return " ".join(re.findall(r"[a-z']+", t.lower().replace("\u2019", "'")))


def parse_bullet_items(text: str) -> list[str]:
    return [line[2:].strip() for line in text.splitlines() if line.startswith("- ") and line[2:].strip()]


def main() -> int:
    payload = json.loads(sys.stdin.read())
    day = payload["day"]
    text = payload.get("text", "")
    meta = payload.get("meta", {})
    choices = meta.get("choices", [])
    if not choices:
        return 0

    text_norm = norm(text)
    quoted = [c for c in choices if norm(c.rsplit(" | ", 1)[0]) in text_norm]
    if len(quoted) != 1:
        print("No single offered saying matched; sayings state unchanged.")
        return 0

    chosen = quoted[0]

    file_str = meta.get("file") or ""
    path = Path(file_str) if file_str else None
    if path and path.exists():
        raw = path.read_text(encoding="utf-8")
        head, _, rest = raw.partition("## Queue")
        queue_s, _, used_s = rest.partition("## Used")
        q, u = parse_bullet_items(queue_s), parse_bullet_items(used_s)
        if not q and u:
            q, u = u, []
            random.Random(day).shuffle(q)

        if chosen in q or chosen in u:
            skipped = [x for x in q if x in choices and x != chosen]
            q = [x for x in q if x != chosen and x not in skipped] + skipped
            u = [x for x in u if x != chosen] + [chosen]
            fmt = lambda xs: "".join(f"- {x}\n" for x in xs)
            path.write_text(head + "## Queue\n\n" + fmt(q) + "\n## Used\n\n" + fmt(u), encoding="utf-8")
            print(f"Moved saying to Used ({len(q)} left in Queue).")
            return 0

    pack_state_str = meta.get("pack_state_file") or ""
    if pack_state_str:
        state_path = Path(pack_state_str)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        used: list[str] = []
        if state_path.exists():
            try:
                loaded = json.loads(state_path.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    used = loaded
            except json.JSONDecodeError:
                used = []
        if chosen not in used:
            used.append(chosen)
        state_path.write_text(json.dumps(used, indent=2) + "\n", encoding="utf-8")
        print(f"Recorded pack saying as used ({len(used)} total).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
