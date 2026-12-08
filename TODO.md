# Your Daily Me — Roadmap & TODO

## Voice & Audio Quality
- [ ] Investigate better-sounding free TTS alternatives that work on GitHub Actions (e.g. `edge-tts` neural voices, Google Cloud TTS Chirp 3 HD / Neural2 free tier, Kokoro voice/pacing tuning, or other CPU-friendly options)

## Reference Setups (Adapters)
- [ ] Add **Mac mini** (Apple Silicon) setup (`launchd` + Ollama/MLX writer + local voice adapter)
- [ ] Add **8–12GB local GPU** setup (Ollama/llama.cpp + local TTS)
- [ ] Add **`wopr`** setup (local Qwen + VibeVoice-7B + Whisper drift check + XML/RSS feed publishing)

## Editorial & Segment Flexibility
- [x] Generalize default opening and closing text in `my.example/show.yaml` (less tied to one person's taste)
- [x] Make most segments optional so users can compose any subset of segments
- [x] Add more generic / starter sources of quotes for `segments/sayings/`

## Agent Skills (`.agents/skills/`)
- [ ] Build `setup` skill (interview user → generate `my/show.yaml`, watchlist, sayings, and adapters)
  - *Open design question:* Keep a single strong default tone, or offer tone/persona choices (e.g. addressing the listener directly by name, dry vs. warm, brief vs. deep)?
- [x] Build `contribute` skill (strip personal data → conform to `segments/` or `adapters/` contract → run `core/validate.py` → open PR)
- [x] Build `update` skill (pull upstream → show newly contributed segments & setups)

## Branding & Launch Prep
- [x] Make a new cover logo (`cover.jpg`)
- [x] Add terminal palette themes to icon generator
- [ ] Integrate icon generating script into the onboarding process (`setup` skill)
- [ ] Upload `icons/banner/banner.png` as GitHub Social Preview (Settings → General → Social preview) when making the repo public
- [ ] Remove test `my/` config and `.github/workflows/daily.yml` before making the repo public and migrating/archiving the private `your-daily-me`
