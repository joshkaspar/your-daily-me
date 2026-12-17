# Deepgram Aura Voice Adapter (`deepgram-aura`)

> *Draft — pending maintainer review before public launch.*

Cloud TTS via Deepgram Aura-2 / Aura-1 REST API (stdlib-only, zero extra SDKs). Deepgram's $200 non-expiring starter credit requires no credit card and covers roughly 15–31 months of daily Aura-2 episodes before stopping cleanly at $0.

## Voice Samples (Aura-2)

Rendered with the default `broadcast` mastering chain (`core/render.py`):

| Voice | Accent / Style | Sample |
|---|---|---|
| **aura-2-thalia-en** *(default)* | US Female | [samples/thalia.mp3](samples/thalia.mp3) |
| **aura-2-neptune-en** | US Male | [samples/neptune.mp3](samples/neptune.mp3) |

## Setup

1. Sign up at [console.deepgram.com](https://console.deepgram.com/signup) (no credit card required for the $200 starter credit).
2. Create an API key under **Settings → API Keys** and export it as `DEEPGRAM_API_KEY` in your shell (or add it to GitHub Actions secrets). If you keep keys in a local `.env` file, source it first (`set -a; source .env; set +a`; automatic `.env` loading is tracked in [issue #2](https://github.com/joshkaspar/ydm-public/issues/2)).
