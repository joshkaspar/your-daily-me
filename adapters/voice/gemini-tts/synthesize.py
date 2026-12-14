"""Cloud TTS voice adapter using Google AI Studio Gemini TTS Interactions API (stdlib only).

Reuses GEMINI_API_KEY from the default writer setup and passes structured
`speech_metadata.style` annotations so tone is controlled in code without ever
reading instructions aloud. Supports optional automatic fallback to a local
voice adapter (e.g. phonon-31m) on HTTP 429 / 5xx / 404.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any

API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
DEFAULT_STYLE = "calm, understated, natural public-radio news host"
SAMPLE_RATE = 24000


def split_chunks(text: str, max_chars: int = 2400) -> list[str]:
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


def _extract_audio_b64(data: dict[str, Any]) -> str:
    for step in data.get("steps") or []:
        for part in step.get("content") or []:
            if isinstance(part, dict) and part.get("data"):
                return str(part["data"])
    out_audio = data.get("output_audio")
    if isinstance(out_audio, dict) and out_audio.get("data"):
        return str(out_audio["data"])
    raise RuntimeError("Gemini TTS Interactions response contained no audio data")


def synth_chunk(text: str, model: str, voice: str, style: str, api_key: str) -> tuple[bytes, int]:
    url = f"{API_URL}?key={api_key}"
    part: dict[str, Any] = {"type": "text", "text": text}
    if style:
        part["annotations"] = [{"type": "speech_metadata", "style": style}]

    body = {
        "model": model,
        "input": [{"type": "user_input", "content": [part]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voice}]},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    raw = base64.b64decode(_extract_audio_b64(data))
    # Gemini 3.8+ returns a full WAV container with trailing C2PA metadata;
    # unwrap via wave so metadata chunks are never played as audio static.
    if raw.startswith(b"RIFF"):
        with wave.open(io.BytesIO(raw), "rb") as wf:
            return wf.readframes(wf.getnframes()), wf.getframerate()
    return raw, SAMPLE_RATE


def run_fallback(payload: dict[str, Any], adapter_name: str, fallback_voice: str) -> int:
    synth_script = Path(__file__).resolve().parents[1] / adapter_name / "synthesize.py"
    if not synth_script.exists():
        raise FileNotFoundError(f"Fallback voice adapter not found: {synth_script}")
    fb_payload = dict(payload)
    fb_payload["voice"] = fallback_voice
    fb_cfg = dict(payload["config"])
    fb_cfg["name"] = adapter_name
    fb_cfg["voice"] = fallback_voice
    fb_payload["config"] = fb_cfg
    proc = subprocess.run([sys.executable, str(synth_script)], input=json.dumps(fb_payload), text=True)
    return proc.returncode


def main() -> int:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    cfg = payload["config"]
    text = payload["text"]
    model = cfg.get("model", "gemini-3.8-flash-tts")
    voice = payload["voice"] or cfg.get("voice", "Charon")
    style = cfg.get("style", DEFAULT_STYLE)
    out_wav = Path(payload["out_wav"])

    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("TTS_API_KEY")
    if not api_key:
        raise SystemExit("GEMINI_API_KEY (or TTS_API_KEY) environment variable is required")

    try:
        chunks = [synth_chunk(chunk, model, voice, style, api_key) for chunk in split_chunks(text)]
    except (urllib.error.HTTPError, urllib.error.URLError) as e:
        fallback = cfg.get("fallback_adapter")
        if fallback:
            print(f"gemini-tts: API error ({e}); falling back to {fallback}", file=sys.stderr, flush=True)
            return run_fallback(payload, str(fallback), str(cfg.get("fallback_voice", "Juniper")))
        raise

    sr = chunks[0][1] if chunks else SAMPLE_RATE
    pcm_parts = [pcm for pcm, _ in chunks]
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"".join(pcm_parts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
