# `kokoro-onnx` voice adapter

Free, local CPU-only TTS using Kokoro-82M (`kokoro-onnx`). It outputs native 24 kHz WAV audio with no API key and runs on GitHub Actions free runners (~2–4 minutes per episode), macOS, or Linux.

> **Picking a local voice:** If you don't specifically want Kokoro, try the default [`phonon-31m`](../phonon-31m/README.md) adapter first — it needs no `espeak-ng`, caches smaller weights (~65 MB vs. ~310 MB), and is the author's preferred local voice for this project.

## Setup

1. Install the system package `espeak-ng`:
   - Ubuntu / Debian: `sudo apt install espeak-ng`
   - macOS: `brew install espeak-ng`
2. Install the Python package:
   ```bash
   pip install kokoro-onnx
   ```
   (`numpy` and `soundfile` are already in `requirements.txt`.)

On the first run, the adapter automatically downloads `kokoro-v1.0.onnx` and `voices-v1.0.bin` (~310 MB total) from the `thewh1teagle/kokoro-onnx` GitHub release into `~/.cache/ydm-kokoro`.

## Example configuration

```yaml
adapters:
  voice:
    name: kokoro-onnx
    voice: am_michael
    speed: 1.0
    lang: en-us
    music: intro_outro
```

## Configuration options

| Key | Default | What it controls |
|---|---|---|
| `name` | *(required)* | Must be `kokoro-onnx`. |
| `voice` | `am_michael` *(set explicitly; `core/render.py` defaults to `alloy` if omitted)* | Voice ID. Popular voices: `am_michael`, `am_adam`, `af_heart`, `af_bella`, `bf_emma`, `bm_george`. |
| `speed` | `1.0` | Speaking speed multiplier. |
| `lang` | `"en-us"` | Language code passed to `kokoro_onnx`. |
| `cache_dir` | `YDM_KOKORO_CACHE` env var, else `~/.cache/ydm-kokoro` | Directory where `kokoro-v1.0.onnx` and `voices-v1.0.bin` are cached. |
| `threads` | *(unset)* | Sets `OMP_NUM_THREADS` before loading ONNX Runtime (an existing `OMP_NUM_THREADS` env var takes precedence). |
| `model_url` | `kokoro-v1.0.onnx` GitHub release URL | Custom download URL for the ONNX model file. |
| `voices_url` | `voices-v1.0.bin` GitHub release URL | Custom download URL for the voices bundle. |

Core rendering options (`music`, `pause`, `section_pause`, `mastering`, `whisper_url`) also apply; see [docs/configuration.md](../../../docs/configuration.md#adaptersvoice).

## Notes

- Text is split on sentence boundaries at 450 characters (not configurable).
- Deterministic local engines like `kokoro-onnx` generally don't need the optional Whisper audio check.
