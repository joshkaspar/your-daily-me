"""Offer the next N sayings from Queue in sayings.md (reshuffling Used when Queue is empty)."""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from typing import Any


def parse_sayings(text: str) -> tuple[str, list[str], list[str]]:
    head, _, rest = text.partition("## Queue")
    queue, _, used = rest.partition("## Used")
    items = lambda t: [l[2:].strip() for l in t.splitlines() if l.startswith("- ") and l[2:].strip()]
    return head, items(queue), items(used)


def main() -> None:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    day = payload["day"]
    cfg = payload.get("config", {})
    repo_root = Path(payload["repo_root"])
    my_dir = Path(payload.get("my_dir", repo_root / "my"))

    path = Path(cfg.get("file", "my/sayings.md"))
    if not path.is_absolute():
        candidate = repo_root / path
        path = candidate if candidate.exists() else (my_dir / path.name)

    if not path.exists():
        print(json.dumps({"prompt_data": "No sayings file configured.", "meta": {"choices": []}}))
        return

    _, q, u = parse_sayings(path.read_text(encoding="utf-8"))
    if not q and u:
        q = list(u)
        random.Random(day).shuffle(q)

    offer = int(cfg.get("offer", 12))
    offered = q[:offer]
    lines = ["Choose ONE of these sayings and quote it verbatim:"]
    for idx, line in enumerate(offered, start=1):
        if " | " in line:
            quote, source = line.rsplit(" | ", 1)
            lines.append(f'{idx}. "{quote}" ({source})')
        else:
            lines.append(f'{idx}. "{line}"')

    print(json.dumps({
        "prompt_data": "\n".join(lines),
        "meta": {"choices": offered, "file": str(path)},
    }))


if __name__ == "__main__":
    main()
