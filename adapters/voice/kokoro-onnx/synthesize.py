"""Local CPU/ONNX TTS voice adapter using Kokoro-82M (kokoro-onnx).

Downloads kokoro-v1.0.onnx and voices-v1.0.bin once into `cache_dir` (default:
~/.cache/ydm-kokoro or YDM_KOKORO_CACHE) and synthesizes native 24 kHz WAV.
Splits long inputs cleanly on sentence boundaries so Kokoro stays within its
phoneme window.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"


def ensure_file(url: str, dest: Path) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"kokoro-onnx: downloading {dest.name}...", file=sys.stderr, flush=True)
    urllib.request.urlretrieve(url, tmp)
    tmp.replace(dest)
    return dest


def split_chunks(text: str, max_chars: int = 450) -> list[str]:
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
    voice = payload["voice"] or cfg.get("voice", "am_michael")
    out_wav = Path(payload["out_wav"])

    if "threads" in cfg:
        os.environ.setdefault("OMP_NUM_THREADS", str(cfg["threads"]))

    try:
        from kokoro_onnx import Kokoro
    except ImportError as e:
        raise SystemExit(
            "kokoro-onnx is not installed. Run: pip install kokoro-onnx (and install espeak-ng)."
        ) from e

    cache_dir = Path(
        cfg.get("cache_dir")
        or os.environ.get("YDM_KOKORO_CACHE")
        or (Path.home() / ".cache" / "ydm-kokoro")
    )
    model_path = ensure_file(cfg.get("model_url", MODEL_URL), cache_dir / "kokoro-v1.0.onnx")
    voices_path = ensure_file(cfg.get("voices_url", VOICES_URL), cache_dir / "voices-v1.0.bin")

    kokoro = Kokoro(str(model_path), str(voices_path))
    speed = float(cfg.get("speed", 1.0))
    lang = cfg.get("lang", "en-us")

    pieces: list[np.ndarray] = []
    sr = 24000
    for chunk in split_chunks(text):
        samples, sr = kokoro.create(chunk, voice=voice, speed=speed, lang=lang)
        pieces.append(samples)

    audio = np.concatenate(pieces) if len(pieces) > 1 else pieces[0]
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), audio, sr, format="WAV", subtype="PCM_16")
    return 0


if __name__ == "__main__":
    sys.exit(main())
