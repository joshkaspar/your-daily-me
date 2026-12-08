"""Local CPU TTS voice adapter using Gradium Phonon 31M (ptts).

Uses prebuilt Rust wheels (`pip install ptts`, no PyTorch or espeak-ng required)
and downloads the Apache 2.0 Phonon 31M English checkpoint (~65 MB) once into
~/.cache/huggingface/hub. Synthesizes native 24 kHz WAV.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf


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
    voice = payload["voice"] or cfg.get("voice", "Juniper")
    out_wav = Path(payload["out_wav"])

    try:
        import ptts
    except ImportError as e:
        raise SystemExit("ptts is not installed. Run: pip install ptts") from e

    if "threads" in cfg:
        ptts.set_num_threads(int(cfg["threads"]))

    kwargs: dict[str, Any] = {"lang": cfg.get("lang", "en")}
    if cfg.get("model"):
        kwargs["model"] = cfg["model"]
    if cfg.get("quant"):
        kwargs["quant"] = cfg["quant"]
    if "temperature" in cfg:
        kwargs["temperature"] = float(cfg["temperature"])
    if "seed" in cfg:
        kwargs["seed"] = int(cfg["seed"])
    if "duration_delta" in cfg:
        kwargs["conditions"] = {"duration_delta": float(cfg["duration_delta"])}

    tts = ptts.TTS(**kwargs)
    max_chars = int(cfg.get("max_chars", 450))
    pieces: list[np.ndarray] = []
    for chunk in split_chunks(text, max_chars=max_chars):
        samples = tts.synth(chunk, voice=voice)
        pieces.append(np.asarray(samples, dtype=np.float32))

    audio = np.concatenate(pieces) if len(pieces) > 1 else pieces[0]
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), audio, tts.sample_rate, format="WAV", subtype="PCM_16")
    return 0


if __name__ == "__main__":
    sys.exit(main())
