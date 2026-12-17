# Google Cloud Text-to-Speech Adapter (`google-cloud-tts`)

> *Draft — pending maintainer review before public launch.*

Permanent free tier: **1,000,000 characters/month** for Chirp 3: HD or Neural2 voices (roughly 2× a daily 14-minute show). Requires a Google Cloud billing account (credit card on file), though usage under 1M chars/month is billed at $0.

## Voice Samples (Chirp 3: HD)

Rendered with the default `broadcast` mastering chain (`core/render.py`, fixed delivery — no style prompt):

| Voice | Sample |
|---|---|
| **en-US-Chirp3-HD-Kore** *(example config voice; `synthesize.py` defaults to `en-US-Chirp3-HD-Aoede` when unset)* | [samples/kore.mp3](samples/kore.mp3) |
| **en-US-Chirp3-HD-Charon** | [samples/charon.mp3](samples/charon.mp3) |

*(Compare with [adapters/voice/gemini-tts/README.md](../gemini-tts/README.md) to hear the same voices with `speech_metadata.style` control.)*

## Setup (High-Level)

1. In Google Cloud Console, create or select a project with billing enabled and enable the **Cloud Text-to-Speech API**.
2. Go to **APIs & Services → Credentials → + Create Credentials → API key** (no OAuth consent screen needed). Set **Application restrictions** to **None**, and under **API restrictions** restrict the key to **Cloud Text-to-Speech API**.
3. Export the key as `GOOGLE_TTS_API_KEY` in your shell (or add it to GitHub Actions secrets). If you keep keys in a local `.env` file, source it first (`set -a; source .env; set +a`; automatic `.env` loading is tracked in [issue #2](https://github.com/joshkaspar/ydm-public/issues/2)).

## Preventing Surprise Charges (Recommended)

- **Cap API usage (hard stop, non-destructive):** In **APIs & Services → Cloud Text-to-Speech API → Quotas**, edit the daily request/character quota to stay safely under your 1M/month free allowance. Excess calls bounce back cleanly with HTTP 429/403 instead of billing you.
- **Project-scoped budget alert (informational):** In **Billing → Budgets & alerts**, create a $1.00 budget scoped to *only* this project (not "All projects") with forecasted email alerts. Budget alerts are informational only and do not stop services on their own — pair them with an API quota cap rather than a destructive billing kill switch.

For current Console steps, see Google's official [Cloud Text-to-Speech Quickstart](https://cloud.google.com/text-to-speech/docs/before-you-begin).
