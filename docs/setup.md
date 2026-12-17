# Setting up Your Daily Me

You can set up your show two ways. Either way, you finish by checking that it builds a first episode prompt.

- **In the cloud.** GitHub runs the show every morning and hosts the feed. You need a GitHub account and one free API key for the writer. You don't need a computer that stays on, or a terminal.
- **On your own machine.** You run the same pipeline locally, or point it at a local LLM and a local voice.

Fork this repository if you want GitHub to run and host your show; to try it locally first, a plain clone is enough. Either way, open it with a coding agent: the agent handles the editing.

## What you need

| Need | Cloud path | Local path |
|---|---|---|
| GitHub account and a fork of this repo | yes | yes, to publish to GitHub Pages |
| Python 3.12 | provided by GitHub Actions | install it yourself (CI and the daily workflow use 3.12; the check below also passed on 3.14, but rendering audio on other versions is untested) |
| Python's `venv` module | provided | on Debian and Ubuntu, a separate package: `sudo apt install python3.12-venv` |
| `ffmpeg` | installed by the workflow | install it yourself; needed to render audio, not for the check |
| `git` | provided | needed by the `gh-pages-rss` publisher |
| Internet access | provided | needed even for a dry run: segments fetch feeds, weather and Wikipedia |
| A writer API key | yes, one of the keys below | yes, unless you point the writer at a local LLM server |

### The writer key

The default writer, `cloud-api`, reads its key from the environment. It tries `LLM_API_KEY` first, then the key for its provider:

| `provider:` in `my/show.yaml` | Key it reads |
|---|---|
| `gemini` (the example show's choice) | `GEMINI_API_KEY` |
| `openai` (also any OpenAI-compatible server) | `OPENAI_API_KEY` |
| `anthropic` | `ANTHROPIC_API_KEY` |

The default voice, `phonon-31m`, runs on the CPU and needs no key. Cloud voices need their own key. Each voice's README covers its key, and [the configuration guide](configuration.md) lists every variable the code reads.

## Cloud path (no terminal)

1. **Fork** this repository on GitHub.
2. Open your fork in **Claude Code on the web** or **Codex Web** and paste:
   > `Read .agents/skills/setup/SKILL.md and help me set up my daily podcast.`

   The agent interviews you about voice, episode length, segments and cover palette. It writes `my/`, copies the daily workflow to `.github/workflows/daily.yml`, and opens a pull request on your fork.
3. **Merge that pull request** on your fork. Never open it against the upstream repository: `my/` holds your personal settings.
4. In your fork, open **Settings → Secrets and variables → Actions** and add your writer key, for example `GEMINI_API_KEY`.
5. Open **Settings → Pages** and choose **Deploy from a branch** → `gh-pages` / `/ (root)`.
6. Open **Actions → Daily Podcast → Run workflow** to make your first episode now, without waiting for the morning run.
7. Subscribe in any podcast app to `https://<your-username>.github.io/<your-repo>/feed.xml`.

The workflow runs every day at 10:00 UTC. To change the time, edit the `cron` line in `.github/workflows/daily.yml`. After each run, it commits the episode script and the sayings state back to your fork.

> **Privacy:** on a free GitHub account, GitHub Pages sites are public, so anyone with the link can find and listen to your feed. Your topics and listener name are public, and in a public fork so are your `my/` files. Keep personal details out of your show. See [who can see your show](../adapters/publish/gh-pages-rss/README.md#who-can-see-your-show).

## Local path

1. Fork and clone the repository (or just clone it to try it out), then open it with your coding agent.
2. Create a virtual environment and install the Python packages into it:
   ```bash
   python3 -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   ```
   If `python3 -m venv` says `ensurepip is not available`, install your system's venv package first (on Ubuntu 24.04: `sudo apt install python3.12-venv`).
3. Install the package for your voice, if it needs one:
   - `phonon-31m` (the default): `pip install ptts`
   - `kokoro-onnx`: `pip install kokoro-onnx`, and the system package `espeak-ng`
   - Cloud voices need no extra package, only their key.
4. Install `ffmpeg` with your system's package manager, for example `sudo apt install ffmpeg` on Ubuntu or Debian. The check below works without it; a full episode doesn't.
5. Create your show. Ask your agent to run the setup skill (`.agents/skills/setup/SKILL.md`). Or set it up by hand: run `cp -r my.example my` (the folder must be named `my`, because `show.yaml` points at `my/watchlist.md` and `my/sayings.md`), then edit `my/show.yaml` to make the show yours. The copy alone is enough for the check below.
6. Export your writer key in the shell, for example `export GEMINI_API_KEY=...`.

## Check that it works

Run these from the repository root, with the virtual environment active. Neither uses an API key or spends credits.

```bash
python3 core/validate.py
python3 core/run.py --config my/show.yaml --dry-run
```

To check the project before you create your show, run the dry run with `--config my.example/show.yaml` instead.

**It worked if:**
- `validate.py` prints `Validation OK: <n> segment(s), <n> adapter(s).`
- The dry run prints one `Fetching segment '<name>'...` line per segment, then `=== DRY RUN: COMPOSED BRIEF ===` and `=== DRY RUN: DAILY PROMPT ===`, followed by today's fetched material. Each part is cut short (the brief after 1,500 characters, the prompt after 2,500), so you may see only the first segment's news items; that's expected.

The dry run fetches every segment's data, then stops before the writer, the voice and the publisher. It creates empty `episodes/` and `state/` folders next to the `show.yaml` you pass it, ready for real runs. If a feed or the network is down, it fails here.

To make a full episode locally, drop `--dry-run`. This calls the writer (and spends API credits if it's a cloud API), renders an MP3 into `my/episodes/`, and publishes it. Add `--skip-publish` to keep it on your machine.
