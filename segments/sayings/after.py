"""Move the chosen saying to Used and rotate the other offered sayings to the back of Queue."""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path


def norm(t: str) -> str:
    return " ".join(re.findall(r"[a-z']+", t.lower().replace("\u2019", "'")))


def main() -> int:
    payload = json.loads(sys.stdin.read())
    day = payload["day"]
    text = payload.get("text", "")
    meta = payload.get("meta", {})
    choices = meta.get("choices", [])
    file_str = meta.get("file")
    if not choices or not file_str:
        return 0

    path = Path(file_str)
    if not path.exists():
        return 0

    text_norm = norm(text)
    quoted = [c for c in choices if norm(c.rsplit(" | ", 1)[0]) in text_norm]
    if len(quoted) != 1:
        print("No single offered saying matched; sayings.md unchanged.")
        return 0

    chosen = quoted[0]
    raw = path.read_text(encoding="utf-8")
    head, _, rest = raw.partition("## Queue")
    queue_s, _, used_s = rest.partition("## Used")
    items = lambda t: [l[2:].strip() for l in t.splitlines() if l.startswith("- ") and l[2:].strip()]
    q, u = items(queue_s), items(used_s)
    if not q:
        q, u = u, []
        random.Random(day).shuffle(q)

    skipped = [x for x in q if x in choices and x != chosen]
    q = [x for x in q if x != chosen and x not in skipped] + skipped
    u = [x for x in u if x != chosen] + [chosen]
    fmt = lambda xs: "".join(f"- {x}\n" for x in xs)
    path.write_text(head + "## Queue\n\n" + fmt(q) + "\n## Used\n\n" + fmt(u), encoding="utf-8")
    print(f"Moved saying to Used ({len(q)} left in Queue).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
