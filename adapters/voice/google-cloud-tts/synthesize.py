"""Cloud TTS voice adapter using Google Cloud Text-to-Speech REST API (stdlib only)."""

from __future__ import annotations

import base64
import io
import json
import os
import re
import sys
import urllib.request
import wave
from pathlib import Path
from typing import Any

API_URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
SAMPLE_RATE = 24000


def split_chunks(text: str, max_chars: int = 3500) -> list[str]:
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
    voice = payload["voice"] or cfg.get("voice", "en-US-Chirp3-HD-Aoede")
    lang = cfg.get("language_code", "-".join(voice.split("-")[:2]) if "-" in voice else "en-US")
    rate = float(cfg.get("speaking_rate", 1.0))
    out_wav = Path(payload["out_wav"])

    api_key = os.environ.get("GOOGLE_TTS_API_KEY") or os.environ.get("TTS_API_KEY")
    if not api_key:
        raise SystemExit("GOOGLE_TTS_API_KEY (or TTS_API_KEY) environment variable is required")

    url = f"{cfg.get('api_url', API_URL)}?key={api_key}"
    pcm_parts: list[bytes] = []
    sr = SAMPLE_RATE

    for chunk in split_chunks(text):
        body = {
            "input": {"text": chunk},
            "voice": {"languageCode": lang, "name": voice},
            "audioConfig": {
                "audioEncoding": "LINEAR16",
                "sampleRateHertz": SAMPLE_RATE,
                "speakingRate": rate,
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        wav_bytes = base64.b64decode(data["audioContent"])
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            sr = wf.getframerate()
            pcm_parts.append(wf.readframes(wf.getnframes()))

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"".join(pcm_parts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
