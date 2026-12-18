"""Render an episode script to MP3 using the configured voice adapter.

Usage:
    python3 core/render.py <episode.txt> <out.mp3> --config my/show.yaml

Script format:
    Optional first line "Title: <episode title>" (becomes the MP3 ID3 title).
    Sections separated by lines containing only "===".
    Short pauses within a section marked by lines containing only "...".

Voice adapter contract:
    adapters/voice/<name>/synthesize.py reads JSON on stdin:
        {"text": "...", "voice": "...", "out_wav": "/tmp/...", "config": {...}}
    and writes a WAV file to out_wav. core/render.py resamples to 24 kHz mono
    automatically, adds pauses/music/stings, optionally checks drift via Whisper,
    and encodes to MP3 with ID3 tags.
"""

from __future__ import annotations

import argparse
import difflib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf  # pyright: ignore[reportMissingTypeStubs]

from config import REPO_ROOT, load_dotenv, load_show_config

SR = 24000
PAUSE_LINE = re.compile(r"^\s*\.\.\.\s*$", re.M)
SECTION_LINE = re.compile(r"^\s*===\s*$", re.M)
SPEAKER_LINE = re.compile(r"^\s*Speaker\s+(\d+):", re.IGNORECASE)


def _post(url: str, body: bytes, content_type: str, timeout: int) -> bytes:
    req = urllib.request.Request(url, data=body, headers={"Content-Type": content_type})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _load_wav_24k_mono(wav_path: Path) -> np.ndarray:
    a, sr = sf.read(str(wav_path), dtype="float64")
    if a.ndim > 1:
        a = a.mean(axis=1)
    if sr != SR:
        raw = subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-i", str(wav_path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "pipe:1"],
            capture_output=True,
            check=True,
        ).stdout
        a = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    return a / max(1e-9, np.max(np.abs(a))) * 0.9


def speak_with_adapter(
    text: str,
    voice_cfg: dict[str, Any],
    voices: list[str],
    retries: int = 3,
) -> np.ndarray:
    adapter_name = voice_cfg["name"]
    synth_script = REPO_ROOT / "adapters" / "voice" / adapter_name / "synthesize.py"
    if not synth_script.exists():
        raise FileNotFoundError(f"Voice adapter not found: {synth_script}")

    lines = [p.strip() for p in text.splitlines() if p.strip()]
    nums: list[str] = []
    for line in lines:
        m = SPEAKER_LINE.match(line)
        if m and m.group(1) not in nums:
            nums.append(m.group(1))
    if nums:
        voice = ",".join(voices[int(n) - 1] for n in nums)
        spoken_text = "\n".join(lines)
    else:
        voice = voices[0] if voices else voice_cfg.get("voice", "alloy")
        spoken_text = " ".join(lines)

    for attempt in range(retries):
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            payload = {
                "text": spoken_text,
                "voice": voice,
                "out_wav": str(tmp_path),
                "config": voice_cfg,
            }
            proc = subprocess.run(
                [sys.executable, str(synth_script)],
                input=json.dumps(payload),
                text=True,
                capture_output=True,
                timeout=1800,
            )
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or f"exit {proc.returncode}")
            if not tmp_path.exists() or tmp_path.stat().st_size == 0:
                raise RuntimeError("voice adapter produced an empty WAV file")
            return _load_wav_24k_mono(tmp_path)
        except Exception as e:
            print(f"  TTS attempt {attempt + 1}/{retries} failed: {e}", flush=True)
            if attempt + 1 < retries:
                time.sleep(min(30, 5 * (attempt + 1)))
        finally:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
    raise SystemExit("TTS failed after retries; giving up on this episode")


def _words(t: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", t.lower())


def _transcribe(a: np.ndarray, whisper_url: str) -> dict[str, Any]:
    a16 = np.interp(np.arange(0, len(a), SR / 16000), np.arange(len(a)), a)
    wav = io.BytesIO()
    sf.write(wav, a16, 16000, format="WAV", subtype="PCM_16")
    b = uuid.uuid4().hex

    def field(k: str, v: str) -> bytes:
        return f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()

    body = (
        field("model", "whisper")
        + field("response_format", "verbose_json")
        + f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="act.wav"\r\n'
        f"Content-Type: audio/wav\r\n\r\n".encode()
        + wav.getvalue()
        + f"\r\n--{b}--\r\n".encode()
    )
    return json.loads(_post(whisper_url, body, f"multipart/form-data; boundary={b}", 600))


def _speech_span(segments: list[dict[str, Any]]) -> tuple[float, float] | None:
    spoken = [g for g in segments if re.search(r"[a-z0-9]", re.sub(r"\[.*?\]|\(.*?\)", "", g["text"].lower()))]
    if not spoken:
        return None
    first = spoken[0].get("words") or [spoken[0]]
    return first[0]["start"], spoken[-1]["end"]


def _trim(a: np.ndarray, margin: float = 0.08) -> np.ndarray:
    env = np.convolve(np.abs(a), np.ones(240) / 240, mode="same")
    loud = np.nonzero(env > 0.02)[0]
    if not len(loud):
        return a
    m = int(margin * SR)
    return a[max(0, loud[0] - m) : loud[-1] + m]


def _fade(x: np.ndarray, sec: float = 0.02) -> np.ndarray:
    n = min(int(sec * SR), len(x) // 2)
    if n > 0:
        x = x.copy()
        x[:n] *= np.linspace(0, 1, n)
        x[len(x) - n :] *= np.linspace(1, 0, n)
    return x


def _cut(
    a: np.ndarray, span: tuple[float, float] | None, lead: float = 0.1, tail: float = 0.15, keep: float = 1.0
) -> np.ndarray:
    env = np.convolve(np.abs(a), np.ones(240) / 240, mode="same")
    loud = np.nonzero(env > env.max() * 10 ** (-40 / 20))[0]
    if not len(loud):
        return a
    i = max(0, loud[0] - int(lead * SR))
    j = min(len(a), loud[-1] + int(tail * SR))
    if span is not None and j > (span[1] + keep) * SR:
        end = int((span[1] + keep) * SR)
        lo = max(i, end - int(0.3 * SR))
        j = lo + int(np.argmin(env[lo:end])) if end > lo else end
    return _fade(a[i:j])


NUMBER_WORDS = set(
    """zero oh one two three four five six seven eight nine ten eleven twelve thirteen
fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty
ninety hundred thousand million billion trillion point and a percent dollar dollars cent cents
first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth
fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth thirtieth fortieth
fiftieth sixtieth seventieth eightieth ninetieth hundredth thousandth millionth""".split()
)


def _just_a_number(script_run: list[str], heard_run: list[str]) -> bool:
    """True when a mismatch is only a number written two ways: the script spells it out
    ("eighteen thirty") and Whisper wrote digits ("1830"). Every script word must be a
    number word, so a long skipped run that happens to end on a year isn't excused."""
    return (
        bool(script_run)
        and any(c.isdigit() for w in heard_run for c in w)
        and all(w in NUMBER_WORDS for w in script_run)
    )


def _check_drift(
    act: str, a: np.ndarray, whisper_url: str, max_drift: int
) -> tuple[list[str], float, tuple[float, float] | None]:
    ref = _words("\n".join(SPEAKER_LINE.sub("", l) for l in act.splitlines()))
    w = _transcribe(a, whisper_url)
    hyp = _words(w["text"])
    sm = difflib.SequenceMatcher(None, ref, hyp, autojunk=False)
    limit = min(max_drift, max(2, len(ref) // 3))
    problems: list[str] = []
    tail = a[-int(0.06 * SR) :]
    if len(tail) and np.sqrt(np.mean(tail**2)) > 0.9 * 10 ** (-30 / 20):
        problems.append("take ends mid-word (the voice model stopped early)")
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal" or _just_a_number(ref[i1:i2], hyp[j1:j2]):
            continue
        if max(i2 - i1, j2 - j1) >= limit:
            problems.append(f'script "{" ".join(ref[i1:i2])[:80]}" / heard "{" ".join(hyp[j1:j2])[:80]}"')
    return problems, sm.ratio(), _speech_span(w.get("segments", []))


def _best_take(
    act: str,
    voice_cfg: dict[str, Any],
    voices: list[str],
    whisper_url: str,
    retries: int,
    max_drift: int,
) -> np.ndarray:
    if not whisper_url:
        return _fade(_trim(speak_with_adapter(act, voice_cfg, voices)))

    takes: list[tuple[int, float, int, np.ndarray[Any, Any]]] = []
    extra = 2 if len(_words(act)) < 40 else 0
    for attempt in range(retries + extra + 1):
        a = speak_with_adapter(act, voice_cfg, voices)
        try:
            problems, ratio, span = _check_drift(act, a, whisper_url, max_drift)
        except Exception as e:
            print(f"  WARNING: Whisper check unavailable ({e}); keeping take unchecked", flush=True)
            return _fade(_trim(a))
        print(f"  take {attempt + 1}: {ratio:.3f} word match, {len(problems)} drift run(s)", flush=True)
        a = _cut(a, span)
        takes.append((len(problems), -ratio, attempt, a))
        if not problems:
            return a
    n, _, attempt, a = min(takes, key=lambda t: (t[0], t[1], t[2]))
    print(f"  WARNING: no clean take; keeping take {attempt + 1} ({n} drift run(s))", flush=True)
    return a


def _pad(sec: float) -> np.ndarray:
    t = np.arange(int(sec * SR)) / SR
    env = np.sin(np.pi * t / t[-1]) ** 2
    freqs = [146.83, 220.0, 293.66, 369.99]
    x = sum(
        np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.2 * t)) * (0.6 if i else 1) for i, f in enumerate(freqs)
    )
    return env * x / len(freqs)


def _theme(sec: float, fade_in: float, fade_out: float, theme_path: Path | None) -> np.ndarray:
    if theme_path and theme_path.exists():
        raw = subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-i",
                str(theme_path),
                "-t",
                str(sec),
                "-ac",
                "1",
                "-ar",
                str(SR),
                "-f",
                "f32le",
                "pipe:1",
            ],
            capture_output=True,
            check=True,
        ).stdout
        x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
        t = np.arange(len(x)) / SR
        x = x * np.clip(np.minimum(t / fade_in, (t[-1] - t) / fade_out), 0, 1)
    else:
        x = _pad(sec)
    return x / max(1e-9, np.max(np.abs(x))) * 0.45


def render_episode(src: Path, out: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    text = src.read_text(encoding="utf-8")
    show = cfg["show"]
    voice_cfg = cfg["adapters"]["voice"]
    my_dir = Path(cfg.get("_my_dir", REPO_ROOT / "my"))

    show_name = show.get("name", "Your Daily Me")
    music = voice_cfg.get("music", os.environ.get("MUSIC", "intro_outro"))
    pause = float(voice_cfg.get("pause", 1.1))
    section_pause = float(voice_cfg.get("section_pause", 1.6))
    whisper_url = voice_cfg.get("whisper_url", os.environ.get("WHISPER_URL", ""))
    retries = int(voice_cfg.get("retries", 1))
    max_drift = int(voice_cfg.get("max_drift", 6))
    voice_str = str(voice_cfg.get("voice", "alloy"))
    voices = [v.strip() for v in voice_str.split(",") if v.strip()]

    theme_path = next(
        (p for p in (src.parent / "theme.mp3", my_dir / "theme.mp3") if p.exists()),
        None,
    )

    title = None
    first, _, rest = text.partition("\n")
    m = re.match(r"^\s*Title:\s*(.+)$", first)
    if m:
        title, text = m.group(1).strip(), rest

    dated = re.match(r"(\d{4}-\d{2}-\d{2})\.txt$", src.name)
    ep_date = dated.group(1) if dated else date.today().isoformat()
    if not title:
        title = ep_date

    acts = [s.strip() for s in SECTION_LINE.split(text) if s.strip()]
    t0 = time.time()
    takes: list[np.ndarray] = []

    for i, act in enumerate(acts):
        parts = [p.strip() for p in PAUSE_LINE.split(act) if p.strip()]
        print(f"Section {i + 1}/{len(acts)} ({len(act.split())} words, {len(parts)} part(s))", flush=True)
        part_clips: list[np.ndarray] = []
        for k, part in enumerate(parts):
            a = _best_take(part, voice_cfg, voices, whisper_url, retries, max_drift)
            part_clips.append(a)
            if k < len(parts) - 1:
                part_clips.append(np.zeros(int(pause * SR)))
        takes.append(np.concatenate(part_clips))

    def S(sec: float) -> int:
        return int(sec * SR)

    if music == "intro_outro":
        clips: list[tuple[int, np.ndarray]] = [(0, _theme(7.0, 0.5, 3.0, theme_path))]
        pos = S(4.5)
        for i, a in enumerate(takes):
            clips.append((pos, a))
            pos += len(a)
            if i < len(takes) - 1:
                clips.append((pos + S(0.6), _theme(5.0, 0.3, 2.0, theme_path)))
                pos += S(4.4)
        clips.append((pos + S(0.8), _theme(9.0, 1.0, 5.0, theme_path)))
        mix = np.zeros(max(s + len(c) for s, c in clips))
        for s, c in clips:
            mix[s : s + len(c)] += c
    else:
        gap = np.zeros(S(section_pause))
        vo = np.concatenate([x for i, a in enumerate(takes) for x in ([a, gap] if i < len(takes) - 1 else [a])])
        mix = np.concatenate([np.zeros(S(0.5)), vo, np.zeros(S(1.0))])

    mix /= max(1e-9, np.max(np.abs(mix))) / 0.89

    mastering = voice_cfg.get("mastering", "broadcast")
    af_args = (
        ["-af", "highpass=f=85,equalizer=f=200:t=q:w=1.2:g=2.0,lowpass=f=9500,loudnorm=I=-16:TP=-1.5:LRA=11"]
        if mastering == "broadcast"
        else []
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    wav = io.BytesIO()
    sf.write(wav, mix, SR, format="WAV", subtype="PCM_16")
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "wav",
            "-i",
            "pipe:0",
            *af_args,
            "-ac",
            "1",
            "-b:a",
            "96k",
            "-id3v2_version",
            "4",
            "-metadata",
            f"title={title}",
            "-metadata",
            f"artist={show_name}",
            "-metadata",
            f"album={show_name}",
            "-metadata",
            f"date={ep_date}",
            "-f",
            "mp3",
            str(out),
        ],
        input=wav.getvalue(),
        check=True,
    )
    duration_sec = len(mix) / SR
    print(f"Rendered {duration_sec / 60:.1f} min in {(time.time() - t0):.1f}s -> {out}", flush=True)
    return {
        "title": title,
        "date": ep_date,
        "duration_seconds": int(round(duration_sec)),
        "mp3_path": str(out),
        "script_path": str(src),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Render an episode script to MP3.")
    ap.add_argument("src", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--config", default="my/show.yaml")
    args = ap.parse_args()

    load_dotenv()
    cfg = load_show_config(args.config)
    render_episode(args.src, args.out, cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
