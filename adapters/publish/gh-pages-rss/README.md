# gh-pages-rss

> *Draft — pending maintainer review before it goes public.*

Publishes your episodes as a podcast feed on GitHub Pages. Each day it adds the new MP3 to your feed and removes episodes older than `keep_days`. Any podcast app can subscribe to the result.

## What it publishes

The adapter keeps a dedicated branch (default `gh-pages`) that holds only the finished site:

- `feed.xml`, the podcast feed you subscribe to
- `episodes/<date>.mp3`, one MP3 per kept day
- `index.html`, a plain page listing the recent episodes
- `episodes.json`, the adapter's own record of which episodes are kept
- your cover image

The feed branch does not hold your script, your `show.yaml` or your keys. Episode titles come from the script's `Title:` line and appear in the feed.

Your feed's address is `https://<your-username>.github.io/<your-repo>/feed.xml`. The adapter works out `<your-username>/<your-repo>` from `GITHUB_REPOSITORY` (set automatically in GitHub Actions) or, locally, from your `origin` remote (`publish.py:36-47`). If it can find neither, the feed is built with a placeholder `example.github.io` address, so set `base_url` yourself in that case.

## Settings

In `my/show.yaml`:

```yaml
adapters:
  publish:
    name: gh-pages-rss
    branch: gh-pages
    keep_days: 21
    # base_url: https://your-username.github.io/your-repo
```

| Key | Default | What it does |
|---|---|---|
| `branch` | `gh-pages` | The branch the site is published to. Use a branch that exists only for this (see the warning below). In **Settings → Pages**, pick the same branch and `/ (root)`. |
| `keep_days` | `21` | Episodes older than this many days are deleted from the feed and the branch. Every episode is a few MB, so a long show kept for many days makes the branch large. |
| `base_url` | worked out from git | Set this if you use a custom domain, or if the address can't be worked out. |
| `dry_run` | off | `true` builds the feed and prints how many episodes it holds, then stops before pushing. Not set by `--dry-run` on `core/run.py`, which stops earlier. |

> **Never set `branch` to `main`, or to any branch that holds your code.** Every run creates a brand-new single-commit branch and force-pushes it over the old one (`publish.py:204-210`). Pointed at `main`, that replaces your whole repository on GitHub with a feed and some MP3s. Use a branch that exists only for the feed.

## Cover art

The feed's cover is the first of these that exists: `my/cover.png`, `my/cover.jpg`, then the repo's stock cover. The daily workflow draws `my/cover.png` from your segments on its first run and commits it (see [icons/README.md](../../../icons/README.md)). Without one, your show uses the stock cover.

## Running it

In the cloud, [the schedule adapter](../../schedule/github-actions/README.md) runs this for you each day. It needs `contents: write` permission and passes `GITHUB_TOKEN`, which the adapter uses to push.

On your own machine, a full run (`python3 core/run.py`, no `--skip-publish`) pushes to your `origin` using your own git credentials. Add `--skip-publish` to keep the MP3 local.

## Who can see your show

On a free GitHub account, GitHub Pages sites are public. Anyone with your feed's address can listen, and so can anyone who finds it. The feed has no password. No private publish adapter ships with the project, so `gh-pages-rss` is the only publisher today.

What that means in practice: it is public in the way talking to yourself on a crowded street is public. Everyone could hear you, and almost nobody will care. The risk is the same as for any public page: something in it you'd rather not be tied to you.

Think about your show's topics before you publish:

- A roundup of snail news reads as a podcast about snails. Few people would conclude anything about you.
- A show built from topics you'd rather keep to yourself (hobbies, politics, a guilty pleasure) is easy to read as a portrait of you if your name is on it.

Things the public can see:

- **The feed and episodes.** That includes your show name, description and every episode's audio.
- **The listener name.** `listener` in `show.yaml` becomes the feed's author tag. If you leave it as "you", the feed says "you". Use a name or handle you're comfortable with.
- **Your repository, if it's public.** In the cloud setup, `my/show.yaml`, `my/watchlist.md` and `my/sayings.md` live in your fork. They hold your feed lists, your weather location and your watchlist. They are not on the feed branch, but anyone who can open a public fork can read them. The daily workflow also commits each episode's script (`my/episodes/*.txt`) to your fork, so in a public fork the scripts are readable too (`adapters/schedule/github-actions/daily.yml:73`).

If that's a problem, keep personal details out of `my/` and out of the topics you pick, or run the show on your own machine with `--skip-publish` and put the MP3s where you want them.

## Troubleshooting

- **"MP3 not found":** the render step didn't produce an MP3. Look at the lines above the error.
- **Push rejected or permission denied:** in GitHub Actions, check that the workflow has `contents: write` (the shipped `daily.yml` does). Locally, check that `git push` works for your `origin`.
- **Feed shows the wrong address:** set `base_url` (see Settings).
- **Podcast app can't find the feed:** check **Settings → Pages** points at the same branch you set in `branch`, then open the feed address in a browser.
