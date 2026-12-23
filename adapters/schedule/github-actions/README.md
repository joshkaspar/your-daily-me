# GitHub Actions Schedule Adapter

Run Your Daily Me completely serverless on GitHub Actions, publishing to GitHub Pages (`gh-pages`).

> *Draft — pending maintainer review before it goes public.*

## Setup

The `setup` skill does steps 1 and 4 for you. To do it by hand:

1. Copy `daily.yml` from this folder to `.github/workflows/daily.yml` in your fork.
2. In your GitHub repo **Settings → Secrets and variables → Actions**, add the key for the provider in your `my/show.yaml`. The example show uses `provider: gemini`, so it needs `GEMINI_API_KEY`. The workflow passes along only these secrets, so a key under any other name never reaches the run:
   - `OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`
   - `DEEPGRAM_API_KEY`, `GOOGLE_TTS_API_KEY`
   - `COPILOT_GITHUB_TOKEN`, for the `copilot-cli` writer (see its [README](../../writer/copilot-cli/README.md))
   - `LLM_API_KEY` and `TTS_API_KEY`, for a custom OpenAI-compatible endpoint (see the [key order](../../../docs/configuration.md#api-keys-and-tokens))

   `GITHUB_TOKEN` is provided automatically. The [configuration guide](../../../docs/configuration.md) lists which key each adapter reads.
3. In **Settings → Pages**, set **Source** to **Deploy from a branch** → `gh-pages` / `/ (root)`.
4. Set the `cron` expression in `.github/workflows/daily.yml` for your timezone (see Timing).
5. Trigger a test run via **Actions → Daily Podcast → Run workflow**.

## What a run does

Each run, on a fresh Ubuntu runner:

1. Installs `ffmpeg`, Python 3.12 and the packages in `requirements.txt`. It adds `ptts` if your `show.yaml` names `phonon-31m`, and `kokoro-onnx` and `espeak-ng` if it names `kokoro-onnx`.
2. Restores the cached voice weights.
3. If your show has no `my/cover.png` or `my/cover.jpg` yet, draws `my/cover.png` from your segments and `show.cover_palette` (`icons/cover_from_show.py`). This happens once; delete the cover to have the next run draw a new one.
4. Runs `python3 core/run.py --config my/show.yaml`: the full pipeline in [how an episode gets made](../../../docs/how-it-works.md), including publishing to your feed.
5. Commits `my/episodes/*.txt` (the scripts), `my/sayings.md`, `my/state/sayings_packs_used.json` and `my/cover.png`, whichever exist, back to your fork's main branch.

To run it yourself, use **Actions → Daily Podcast → Run workflow**. The optional `day` box takes a date (`YYYY-MM-DD`) to make that day's episode.

## Timing

- **The schedule is in UTC.** The default, `0 10 * * *`, is 5 AM EST or 6 AM EDT in Florida. Daylight saving moves a fixed UTC time by an hour twice a year. For 6 AM Eastern, use `0 11 * * *` in winter and `0 10 * * *` in summer, or accept the one-hour drift.
- **Runs can start late.** In practice, scheduled runs on GitHub's free runners often start 10 to 30 minutes late, especially on the hour. Pick an odd minute, such as `17 10 * * *`, and schedule about 30 minutes before you want to listen.
- **The episode date comes from the runner's clock, which is UTC** (`core/run.py:302`). That's fine in the Americas and Europe. If your schedule crosses midnight UTC, such as 6 AM in Sydney (`0 20 * * *`), the episode gets yesterday's date.

## Why `daily.yml` is a template

The workflow lives here, not in `.github/workflows/`, on purpose:

- Upstream has no `my/show.yaml` or API keys. A live workflow would run and fail every morning, and so would every new fork before its owner ran setup.
- GitHub Actions is optional. If you run the show on your own machine, you don't want a cloud workflow running on your fork.
- `.github/workflows/` is a protected path in CI (`.github/workflows/validate.yml`). Copying the template keeps turning on the schedule an explicit step.

## Privacy

> **Privacy note:** free GitHub Pages sites are public, and in a public fork so are your `my/` files and the episode scripts this workflow commits to your fork. No private publish adapter exists yet. See [who can see your show](../../publish/gh-pages-rss/README.md#who-can-see-your-show).
