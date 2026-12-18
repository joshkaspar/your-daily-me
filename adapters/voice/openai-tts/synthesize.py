"""OpenAI-compatible /v1/audio/speech voice adapter.

Automatically splits inputs longer than `max_chars` (default 3800) on sentence
boundaries so long sections never hit OpenAI's 4096-character limit.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def split_chunks(text: str, max_chars: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks: list[str] = []
    cur = ""
    for s in sentences:
        if len(cur) + len(s) + 1 <= max_chars:
            cur = f"{cur} {s}".strip()
        else:
            if cur:
                chunks.append(cur)
            cur = s
    if cur:
        chunks.append(cur)
    return chunks


def fetch_wav(
    url: str,
    api_key: str,
    model: str,
    voice: str,
    text: str,
    speed: float,
    instructions: str = "",
) -> bytes:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    payload_obj: dict[str, Any] = {
        "model": model,
        "voice": voice,
        "input": text,
        "response_format": "wav",
        "speed": speed,
    }
    if instructions:
        payload_obj["instructions"] = instructions
    body = json.dumps(payload_obj).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="ignore")[:500]
        raise RuntimeError(f"HTTP {e.code} from {url}: {detail}") from e


def main() -> int:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    cfg = payload["config"]
    text = payload["text"]
    voice = payload["voice"]
    out_wav = Path(payload["out_wav"])

    custom_url = cfg.get("base_url") or os.environ.get("TTS_BASE_URL")
    base_url = (custom_url or "https://api.openai.com/v1").rstrip("/")
    # A custom base_url may be a third-party server; never send it OPENAI_API_KEY first.
    if custom_url:
        api_key = os.environ.get("TTS_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
    else:
        api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("TTS_API_KEY") or ""
    url = base_url if base_url.endswith("/audio/speech") else f"{base_url}/audio/speech"
    model = cfg.get("model", "gpt-4o-mini-tts")
    speed = float(cfg.get("speed", 1.0))
    instructions = str(cfg.get("instructions") or "")
    max_chars = int(cfg.get("max_chars", 3800))

    chunks = split_chunks(text, max_chars)
    if len(chunks) == 1:
        out_wav.write_bytes(fetch_wav(url, api_key, model, voice, chunks[0], speed, instructions))
        return 0

    with tempfile.TemporaryDirectory() as td:
        tmp_dir = Path(td)
        list_file = tmp_dir / "concat.txt"
        entries = []
        for idx, chunk in enumerate(chunks):
            p = tmp_dir / f"c{idx:03d}.wav"
            p.write_bytes(fetch_wav(url, api_key, model, voice, chunk, speed, instructions))
            entries.append(f"file '{p}'")
        list_file.write_text("\n".join(entries) + "\n", encoding="utf-8")
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_file),
                "-c",
                "copy",
                str(out_wav),
            ],
            check=True,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
