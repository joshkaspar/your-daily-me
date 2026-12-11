"""Cloud TTS voice adapter using Deepgram Aura-2 / Aura-1 REST API (stdlib only)."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
import urllib.request
import wave
from pathlib import Path
from typing import Any

API_URL = "https://api.deepgram.com/v1/speak"
SAMPLE_RATE = 24000


def split_chunks(text: str, max_chars: int = 1800) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks: list[str] = []
    cur = ""
    for s in sentences:
        if not s:
            continue
        if len(cur) + len(s) + 1 <= max_chars:
            cur = f"{cur} {s}".strip()
        else:
            if cur:
                chunks.append(cur)
            cur = s
    if cur:
        chunks.append(cur)
    return chunks or [text.strip()]


def main() -> int:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    cfg = payload["config"]
    text = payload["text"]
    voice = payload["voice"] or cfg.get("voice", "aura-2-thalia-en")
    out_wav = Path(payload["out_wav"])

    api_key = os.environ.get("DEEPGRAM_API_KEY") or os.environ.get("TTS_API_KEY")
    if not api_key:
        raise SystemExit("DEEPGRAM_API_KEY (or TTS_API_KEY) environment variable is required")

    params = urllib.parse.urlencode(
        {
            "model": voice,
            "encoding": "linear16",
            "sample_rate": SAMPLE_RATE,
            "container": "none",
        }
    )
    url = f"{cfg.get('api_url', API_URL)}?{params}"
    headers = {
        "Authorization": f"Token {api_key}",
        "Content-Type": "application/json",
    }

    pcm_parts: list[bytes] = []
    for chunk in split_chunks(text):
        body = json.dumps({"text": chunk}).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=120) as resp:
            pcm_parts.append(resp.read())

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(b"".join(pcm_parts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
