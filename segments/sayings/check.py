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

    body_norm = norm("\n".join(sections))
    quoted = [c for c in choices if norm(c.rsplit(" | ", 1)[0]) in body_norm]

    if not quoted:
        print("The sayings section must quote one of the offered sayings verbatim, word for word.")
        return 1
    if len(quoted) > 1:
        print("The sayings section quotes more than one saying; choose only one.")
        return 1

    saying = quoted[0].rsplit(" | ", 1)[0]
    saying_norm = norm(saying)
    target_section = next((s for s in reversed(sections) if saying_norm in norm(s)), sections[-1])
    framed = any(
        re.match(r'^["\u201c].*["\u201d]$', " ".join(p.split())) and saying_norm in norm(p)
        for p in PAUSE_RE.split(target_section)
    )
    if not framed:
        print(
            "The saying must be in double quotation marks on its own line, with a line containing only ... before and after it."
        )
        return 1

    # Catch closing lead-ins that spoil the saying by repeating its phrasing or key words.
    cparts = [p.strip() for p in PAUSE_RE.split(target_section) if p.strip()]
    qidx = next((i for i, p in enumerate(cparts) if re.match(r'^["\u201c].*["\u201d]$', " ".join(p.split()))), None)
    if qidx is not None and qidx > 0:
        lead_w = norm(" ".join(cparts[:qidx])).split()
        quote_w = norm(cparts[qidx]).split()
        src_w = set(norm(quoted[0].rsplit(" | ", 1)[1]).split()) if " | " in quoted[0] else set()
        stop = set(
            "the a an of to in on for and or but is are was were be been being that it its "
            "we you your our they their them with from by as at this these those not no than "
            "more most how why what who when where if his her him she he have has had do does "
            "did can could will would should may might must just about into over out up down "
            "all one two".split()
        )
        stem = lambda w: re.sub(r"(ing|ed|es|s)$", "", w) if len(w) > 5 else re.sub(r"s$", "", w)
        run3 = (
            {" ".join(lead_w[i : i + 3]) for i in range(len(lead_w) - 2)}
            & {" ".join(quote_w[i : i + 3]) for i in range(len(quote_w) - 2)}
        )
        run3 = {r for r in run3 if not all(w in src_w or w in stop for w in r.split())}
        src_s = {stem(w) for w in src_w}
        lc = {stem(w) for w in lead_w if len(w) >= 4 and w not in stop} - src_s
        qc = {stem(w) for w in quote_w if len(w) >= 4 and w not in stop} - src_s
        if run3 or len(lc & qc) >= 2:
            print(
                "The closing lead-in gives away the saying: introduce the speaker, source, and broad "
                "topic without repeating phrases or key words from the quote itself."
            )
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
