# Setting up Your Daily Me

You can set up your show two ways. Either way, you finish by making a first episode: in the cloud by running the workflow, locally by a dry run that builds the first episode prompt.

- **In the cloud.** GitHub runs the show every morning and hosts the feed. You need a GitHub account and one free API key for the writer. You don't need a terminal or a computer that stays on.
- **On your own machine.** You run the same pipeline locally, or point it at a local LLM and a local voice.

To run and host your show on GitHub, fork this repository; to try it locally first, a plain clone is enough. Either way, open the repository with a coding agent, which handles the editing.

## What you need

| Need | Cloud path | Local path | Check it locally |
|---|---|---|---|
| GitHub account and a fork of this repo | yes | yes, to publish to GitHub Pages | |
| Python 3.12 | provided by GitHub Actions | install it yourself. CI and the daily workflow use 3.12. The check below also passed on 3.14.9, but rendering audio has only been tried on 3.12. | `python3 --version` |
| Python's `venv` module | provided | on Debian and Ubuntu, a separate package: `sudo apt install python3.12-venv` | `python3 -m venv --help` |
| `ffmpeg` | installed by the workflow | install it yourself; needed to render audio, not for the check | `ffmpeg -version` |
| `git` | provided | needed by the `gh-pages-rss` publisher | `git --version` |
| Internet access | provided | needed even for a dry run: segments fetch feeds, weather and Wikipedia | |
| Writer API key | yes, one of the keys below | yes, unless you point the writer at a local LLM server | |

### API keys

The default writer, `cloud-api`, reads its key from the environment. It tries the key for its provider first, then `LLM_API_KEY`:

| `provider:` in `my/show.yaml` | Key it reads |
|---|---|
| `gemini` (the example show's choice) | `GEMINI_API_KEY` |
| `openai` (also any OpenAI-compatible server) | `OPENAI_API_KEY` |
| `anthropic` | `ANTHROPIC_API_KEY` |

The default voice, `phonon-31m`, runs on the CPU and needs no key. Each cloud voice documents its required key in its README, and [the configuration guide](configuration.md) lists every variable the code reads.

## Cloud path (no terminal)

1. **Fork** this repository on GitHub.
2. Open your fork in **Claude Code on the web** or **Codex Web** and paste:
   > `Read .agents/skills/setup/SKILL.md and help me set up my daily podcast.`

   The agent interviews you about voice, episode length, segments and cover palette. Add `Use quick setup.` to the message to answer one short list of questions instead and take the defaults for the rest. The agent writes `my/`, copies the daily workflow to `.github/workflows/daily.yml`, and opens a pull request on your fork.
3. **Merge that pull request** on your fork: open the **Pull requests** tab, open the pull request, click **Merge pull request**, then **Confirm merge**. Never open it against the upstream repository: `my/` holds your personal settings.
4. Get a writer key. For Gemini, open [Google AI Studio](https://aistudio.google.com), sign in with a Google account, click **Get API key**, then **Create API key**, and copy it. Then, in your fork, open **Settings → Secrets and variables → Actions → New repository secret** and add it with the name `GEMINI_API_KEY`.
5. Open **Actions → Daily Podcast → Run workflow** to make your first episode now, without waiting for the morning run. Wait for the run to finish: its publish step creates the `gh-pages` branch.
6. Open **Settings → Pages** and choose **Deploy from a branch** → `gh-pages` / `/ (root)`.
7. Subscribe in any podcast app to `https://<your-username>.github.io/<your-repo>/feed.xml`.

The workflow runs every day at 10:00 UTC, and after each run it commits the episode script and the sayings state back to your fork. The first run also draws your cover art from your segments and commits it as `my/cover.png`; it stays the same after that, and deleting it makes the next run draw a new one. To change the time, edit the `cron` line in `.github/workflows/daily.yml`.

> **Privacy:** On a free GitHub account, GitHub Pages sites are public, so anyone with the link can find and listen to your feed. The feed exposes your topics and listener name, and a public fork also exposes your `my/` files. Keep personal details out of your show. See [who can see your show](../adapters/publish/gh-pages-rss/README.md#who-can-see-your-show).

## Local path

1. Fork and clone the repository (or just clone it to try it out), then open it with your coding agent.
2. Create and activate a virtual environment, then install the Python packages:
   ```bash
   python3 -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   ```
   If `python3 -m venv` says `ensurepip is not available`, install your system's venv package first (on Ubuntu 24.04: `sudo apt install python3.12-venv`).
3. Install any extra packages your voice needs:
   - `phonon-31m` (the default): `pip install ptts`
   - `kokoro-onnx`: `pip install kokoro-onnx`, plus the `espeak-ng` system package
   - Cloud voices: no extra package, only their key
4. Install `ffmpeg` with your system's package manager, for example `sudo apt install ffmpeg` on Ubuntu or Debian. The check below works without `ffmpeg`; rendering a full episode requires it.
5. Create your show:
   - **With your agent:** ask it to run the setup skill (`.agents/skills/setup/SKILL.md`).
   - **By hand:** run `cp -r my.example my` (keep the folder name `my`, because `show.yaml` points at `my/watchlist.md` and `my/sayings.md`), then edit `my/show.yaml` to make the show yours. The copy alone is enough for the check below.
6. Put your writer key in a `.env` file at the repository root, for example `GEMINI_API_KEY=...`, or export it in your shell. A key exported in the shell wins over `.env`.

## Check that it works

Run these from the repository root, with the virtual environment active. Neither uses an API key or spends credits.

```bash
python3 core/validate.py
python3 core/run.py --config my/show.yaml --dry-run
```

To check the project before you create your show, pass `--config my.example/show.yaml` instead.

**It worked if** you see output like this, with today's material in place of the `...` lines:

```text
Validation OK: 5 segment(s), 9 adapter(s).
Fetching segment 'news'...
Fetching segment 'weather'...
Fetching segment 'watchlist'...
Fetching segment 'almanac'...
Fetching segment 'sayings'...
=== DRY RUN: COMPOSED BRIEF ===
# Your Daily Me: writing brief
...
... [truncated]

=== DRY RUN: DAILY PROMPT ===
...
... [truncated]
```

In detail:
- `validate.py` prints `Validation OK: <n> segment(s), <n> adapter(s).`
- The dry run prints one `Fetching segment '<name>'...` line per segment, then `=== DRY RUN: COMPOSED BRIEF ===` and `=== DRY RUN: DAILY PROMPT ===`, followed by today's fetched material. It truncates the brief after 1,500 characters and the prompt after 2,500, so you may see only the first segment's news items; that's expected.

![Terminal running validate.py, which prints Validation OK, then a dry run that fetches five segments and previews the brief and prompt](assets/first-check.svg)

The dry run fetches every segment's data, then stops before the writer, the voice and the publisher. It creates empty `episodes/` and `state/` folders next to the `show.yaml` you pass it, ready for real runs. If a feed or the network is down, the run doesn't stop: it prints a `WARNING:` for that segment and its data shows as `(data unavailable today)`. A fetch that hangs past 120 seconds does stop the run with an error.

To make a full episode locally and keep it on your machine, drop `--dry-run` and add `--skip-publish`:

```bash
python3 core/run.py --config my/show.yaml --skip-publish
```

This calls the writer (spending API credits if you use a cloud API) and renders an MP3 into `my/episodes/`.

> **Warning:** Without `--skip-publish`, a full run also publishes. It force-pushes a one-commit `gh-pages` branch to your `origin` remote, replacing that branch and its history, and the feed it serves is public on a free GitHub account. In a plain clone of this repository, `origin` is the upstream project, not your fork. Publish only from a clone of your own fork.
