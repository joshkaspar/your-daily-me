"""Check that the news section uses `...` pauses between stories."""

from __future__ import annotations

import json
import re
import sys

PAUSE_RE = re.compile(r"^\s*\.\.\.\s*$", re.M)


def main() -> int:
    payload = json.loads(sys.stdin.read())
    sections = payload.get("sections", [])
    if sections and max(len(PAUSE_RE.findall(s)) for s in sections) < 3:
        print("The news section needs a line containing only ... before each new story.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
