---
name: setup
description: Interview a new user (voice samples first, then segments, icon palette, and optional tweaks) and generate their personal my/ show config, cover, and workflow.
disable-model-invocation: true
---

# Set Up Your Daily Me

You set up the user's own copy of this show: you write a handful of files in `my/` plus the daily workflow, and you hand off with exact clicks for what only the user can do.

## Ground rules

- **Commit and open pull requests only in the user's fork.** A local clone of `joshkaspar/your-daily-me` is fine for trying the show locally; to run it on GitHub, the user forks first (README, Quick start step 1).
- **The files you write:** `my/show.yaml`, `my/watchlist.md`, `my/sayings.md`, `my/cover.png` and `.github/workflows/daily.yml`. Everything else (`core/`, `segments/`, `adapters/`, `icons/`, `my.example/`, other workflows and docs) is shared with every user and arrives through the `update` skill, so leave it as it is. When a choice doesn't fit something there, such as the news brief's beats, tell the user instead of editing it.
- **`daily.yml` is a straight copy** of `adapters/schedule/github-actions/daily.yml`. The only line you change is `cron:`. Its steps install every voice and pass every secret, so keep them all.
- **Secrets go in GitHub, never in files.** The user adds keys under Settings → Secrets and variables → Actions.
- **Ask about hardware and preferences in this conversation**, even if you remember something about the user from elsewhere.

## Steps

1. **Resume or start.** If `my/show.yaml` already exists in the fork or on an open setup pull request, or the user pastes a setup summary, continue from those choices instead of asking again.

2. **Pick a path.** Offer **quick setup** (one message of questions, defaults for the rest) or the **full interview**. Use quick setup when the user asks for "easy" or "fast", or when you are a chat assistant working through a GitHub connector without a terminal. Done when the user has picked one.

3. **Interview.**
   - **Quick setup:** ask all of these in one message, each with its default:
     1. Show name (default `Your Daily Me`).
     2. News topics, for example politics, world, local, tech, sports (default Technology, AI, Economics, Science).
     3. City or region, for local news and weather (default: none, and no weather segment).
     4. Extras: weather, watchlist (5–10 shows, games, books, films or artists to follow), almanac (a story from this day in history), sayings (a closing quote). Default: all four.
     5. Length: brief ~5 min, standard ~8–10 min, deep ~12–15 min (default standard).
     6. Voice: listen at https://joshkaspar.github.io/your-daily-me/ (default Juniper, a free local voice).

     Fixed defaults: `cloud-api` writer with Gemini (one free `GEMINI_API_KEY`), `phonon-31m` voice, `gh-pages-rss` publisher, `github-actions` schedule, `dawn` palette, the example's opening and sign-off, listener `you`, cron at about 6 am in the user's time zone.
   - **Full interview:** Steps A–D in [reference.md](reference.md). Present each choice as a question with its options, and let the user choose.

   Done when every choice above has an answer or a default the user has seen. Then post a **setup summary**: one short block listing every choice, so a new chat can resume from it if this one runs out of room.

4. **Write the files.**
   - Start `my/show.yaml` from `my.example/show.yaml` and change only what the user chose. Set `show.words` from the length (table in [reference.md](reference.md), Step B).
   - News feeds come from [segments/news/feeds.md](../../../segments/news/feeds.md): tested feeds for common topics, and Google News search feeds for a city or anything else.
   - Weather needs `lat`, `lon`, `timezone` and `units` for the city.
   - Write `my/watchlist.md` and `my/sayings.md` only for the segments the user picked.
   - Cover: if you can run Python, generate `my/cover.png` (command in [reference.md](reference.md), Step C). If you can't, skip it: the publisher uses the default cover, and the user can make theirs later with an agent that runs commands. Tell them which happened.
   - Copy the workflow as the ground rules say.

   Done when every file the choices need exists and `daily.yml` differs from the template only in its `cron:` line.

5. **Check.** If you can run commands, run `python3 core/validate.py` and `python3 core/run.py --config my/show.yaml --dry-run` (in a network-isolated sandbox, run validate plus `python3 -c "import sys; sys.path.insert(0, 'core'); from config import load_show_config; load_show_config('my/show.yaml')"`). If you can't, say so plainly: the first workflow run is then the test.

6. **Hand off.** Commit the files to a branch of the fork and open a pull request whose base is the **fork's** `main`, never the upstream project. Then give the user the [handoff steps](reference.md#handoff-steps) with their fork's names filled in. Done when the user has every click from merging the pull request to subscribing to the feed. For a show that runs on the user's own machine, point them to the local path in [docs/setup.md](../../../docs/setup.md) instead.
