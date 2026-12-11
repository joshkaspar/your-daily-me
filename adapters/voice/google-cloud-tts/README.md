# Google Cloud Text-to-Speech Adapter (`google-cloud-tts`)

> *Draft — pending maintainer review before public launch.*

Permanent free tier: **1,000,000 characters/month** for Chirp 3: HD or Neural2 voices (roughly 2× a daily 14-minute show). Requires a Google Cloud billing account (credit card on file), though usage under 1M chars/month is billed at $0.

## Setup (High-Level)

1. In Google Cloud Console, create or select a project with billing enabled and enable the **Cloud Text-to-Speech API**.
2. Create an **API key** (recommended: restrict it to the Cloud Text-to-Speech API) and set a low monthly budget alert.
3. Add the key as `GOOGLE_TTS_API_KEY` in your `.env` or GitHub Actions secrets.

For current Console steps, see Google's official [Cloud Text-to-Speech Quickstart](https://cloud.google.com/text-to-speech/docs/before-you-begin).
