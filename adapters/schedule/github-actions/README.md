# GitHub Actions Schedule Adapter

Run Your Daily Me completely serverless on GitHub Actions, publishing to GitHub Pages (`gh-pages`).

## Setup
1. Copy `daily.yml` from this folder to `.github/workflows/daily.yml` in your fork.
2. In your GitHub repo **Settings → Secrets and variables → Actions**, add:
   - `OPENAI_API_KEY` (or separate `LLM_API_KEY` and `TTS_API_KEY` if mixing providers, e.g. Anthropic + OpenAI TTS).
3. In **Settings → Pages**, set **Source** to **Deploy from a branch** → `gh-pages` / `/ (root)`.
4. Adjust the `cron` expression in `.github/workflows/daily.yml` for your timezone (UTC).
5. Trigger a test run via **Actions → Daily Podcast → Run workflow**.

> **Privacy note:** Free GitHub Pages sites are public. If you want a private feed, use a private publish adapter (such as Cloudflare R2 or Audiobookshelf) instead of `gh-pages-rss`.
