# Setup Skill Reference

## Step A: Target Setup & Voice Selection

Help the user hear the real quality difference between zero-key local CPU TTS and API voices before committing:
- **Zero-hardware (GitHub Actions):** Default local voice is `phonon-31m` (`Juniper`, Apache 2.0, no API key). Curated news-ready voice samples live in `adapters/voice/phonon-31m/samples/` (`juniper.mp3` US F, `miles.mp3` US M, `bryony.mp3` UK F, `edwin.mp3` UK M; table in `adapters/voice/phonon-31m/README.md`). Cloud alternatives (`openai-tts`, etc.) require an API key.
- **Local hardware:** Show any local voice adapters discovered under `adapters/voice/`.
- **Auditioning:** Play the sample MP3s locally if your environment supports audio playback, or direct the user to `adapters/voice/phonon-31m/README.md` on GitHub so they can listen before choosing.

## Step B: Segment-Specific Prompts

- **`news`**: Offer starter beats from `my.example/show.yaml` (Technology, AI, Economics, Science) or swap in user-chosen beats and RSS/Atom URLs.
- **`weather`**: Ask for city/region, look up `lat`/`lon`/`timezone`, and confirm `fahrenheit` or `celsius`.
- **`watchlist`**: Ask for 5–10 favorite games, books, authors, shows, films, or musicians; write `- Item` lines under `## Watching` in `my/watchlist.md`.
- **`almanac`**: Default `source: wikipedia` (or `writers_almanac`).
- **`sayings`**: Offer built-in starter packs (`general`, `science`, `stoics`, `literature`) via `packs:` and/or personal quotes in `my/sayings.md`.

## Step C: Procedural Cover & Palette

Explain that the podcast cover is generated procedurally from their exact segment lineup (one wave per segment, thickness scaled from word count). Point them to `icons/preview/terminal-palettes.png` to browse the built-in palettes in `icons/ydm_icon.py`.

Build `--modules` from the user's ordered `segments:` in `my/show.yaml`, using the midpoint of each segment's `words` range (e.g. `words: [1000, 1300]` → `news:1150`):

```bash
python3 icons/ydm_icon.py icon \
  --palette <chosen-palette> \
  --modules <seg1:mid1,seg2:mid2,...> \
  --bleed --size 3000 \
  --png my/cover.png
```

- `adapters/publish/gh-pages-rss/publish.py` publishes `my/cover.png` automatically (falling back to `icons/your-daily-me/cover/cover-3000.png`).
- If Pillow isn't installed locally, generate `my/cover.svg` (`--svg my/cover.svg`) or let the user install Pillow (`pip install pillow`) to render `my/cover.png`.

## Step D: Optional Tweaks (`show.*`)

Keep the repo's strong default radio-host tone; only customize what the user asks for:

| Preset | Runtime | `show.words` | Notes |
|---|---|---|---|
| Brief | ~5–6 min | `[750, 1200]` | Tight news or 2–3 segments |
| Standard (default) | ~8–10 min | `[1100, 2250]` | Default 4–5 segments |
| Deep | ~12–15 min | `[1800, 2600]` | Longer news + full lineup |

Default opening & sign-off templates (`{weekday}`, `{month}`, `{day_ordinal}`, `{day}`, `{year}`, `{show_name}`):

```yaml
open: "Good morning. It's {weekday}, {month} {day_ordinal}. This is {show_name}, made this morning, just for you."
sign_off: "That's {show_name}. Until next time."
```

## GitHub Actions Handoff Checklist

After `python3 core/run.py --config my/show.yaml --dry-run` passes:
1. Commit `my/` and `.github/workflows/daily.yml` to the user's fork (never open an upstream PR with `my/`).
2. Add the required API key(s) (e.g. `GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`) in **GitHub → Settings → Secrets and variables → Actions**.
3. Enable **Settings → Pages → Deploy from a branch → `gh-pages` / `/ (root)`**.
4. Run **Actions → Daily Podcast → Run workflow** to produce the first episode.
5. Subscribe in any podcast app to `https://<username>.github.io/<repo>/feed.xml`.
