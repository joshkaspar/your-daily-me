"""Check that weather is not split into its own === section when merge_with_previous is true."""

from __future__ import annotations

import json
import re
import sys

PAUSE_RE = re.compile(r"^\s*\.\.\.\s*$", re.M)
OPEN_WEATHER_RE = re.compile(r"\b(weather|forecast)\b", re.I)
WEATHER_TERMS_RE = re.compile(
    r"\b(high|low|rain|showers|sunny|cloudy|skies|breeze|gusts|windy|temperatures|umbrella|humid|storm|snow|chilly|warmer|cooler)\b",
    re.I,
)


def main() -> int:
    payload = json.loads(sys.stdin.read())
    if not payload.get("merge_with_previous", True):
        return 0

    for sec in payload.get("sections", [])[1:]:
        if len(sec.split()) >= 250 or PAUSE_RE.search(sec) or '"' in sec:
            continue
        opening = " ".join(sec.split()[:25])
        if not OPEN_WEATHER_RE.search(opening):
            continue
        terms = {m.group(0).lower() for m in WEATHER_TERMS_RE.finditer(sec)}
        if len(terms) >= 2:
            print(
                "Weather is configured with merge_with_previous: true; "
                "close the previous section with a ... line before weather instead of starting a new === section."
            )
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
