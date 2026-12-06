"""Verify that the closing section quotes exactly one offered saying verbatim, framed by `...`."""
from __future__ import annotations

import json
import re
import sys

PAUSE_RE = re.compile(r"^\s*\.\.\.\s*$", re.M)


def norm(t: str) -> str:
    return " ".join(re.findall(r"[a-z']+", t.lower().replace("\u2019", "'")))


def main() -> int:
    payload = json.loads(sys.stdin.read())
    sections = payload.get("sections", [])
    choices = payload.get("meta", {}).get("choices", [])
    if not choices or not sections:
        return 0

    closing = sections[-1]
    closing_norm = norm(closing)
    quoted = [c for c in choices if norm(c.rsplit(" | ", 1)[0]) in closing_norm]

    if not quoted:
        print("The closing section must quote one of the offered sayings verbatim, word for word.")
        return 1
    if len(quoted) > 1:
        print("The closing section quotes more than one saying; choose only one.")
        return 1

    saying = quoted[0].rsplit(" | ", 1)[0]
    framed = any(
        re.match(r'^["\u201c].*["\u201d]$', " ".join(p.split())) and norm(saying) in norm(p)
        for p in PAUSE_RE.split(closing)
    )
    if not framed:
        print('The saying must be in double quotation marks on its own line, with a line containing only ... before and after it.')
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
