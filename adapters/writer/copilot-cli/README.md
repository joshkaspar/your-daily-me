# `copilot-cli` writer adapter

Writes your daily episode with [GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli), using the AI credits included with a Copilot account (the Free plan includes 200 a month). You don't need a separate LLM API key.

## Setup

1. **Install the CLI** (needs Node.js): `npm install -g @github/copilot`. The GitHub Actions workflow in this repo does it for you when `my/show.yaml` mentions `copilot-cli`.
2. **Make a token.** In GitHub, go to Settings → Developer settings → Fine-grained personal access tokens, and generate one under your **personal account** (not an organization). On the **Account** tab, add the **Copilot Requests** permission. You don't need any repository permissions. Classic `ghp_` tokens don't work.
3. **Save it** as `COPILOT_GITHUB_TOKEN`: as a repository secret for GitHub Actions, or in your shell or `.env` for local runs.
4. **Set the writer** in `my/show.yaml`:

```yaml
adapters:
  writer:
    name: copilot-cli
    max_passes: 3
```

## Configuration options

| Key | Default | What it controls |
|---|---|---|
| `name` | *(required)* | Must be `copilot-cli`. |
| `model` | CLI default | Passed to `copilot --model`. Use `auto` to let Copilot pick. |
| `max_ai_credits` | `3` | Safety cap on AI credits for one pass (`--max-ai-credits`). |
| `max_passes` | `3` | Maximum write + check passes per episode (enforced by `core/run.py`). |

## How it works

- Each pass runs `copilot -p` once, in an empty temporary directory, with `shell`, `write`, `read`, `url` and `memory` tools denied, built-in MCP servers off and custom instructions off. The model can only answer.
- It drops anything before the first `Title:` line, because the CLI sometimes narrates before the script. If there is no `Title:` line, the run fails.
- It doesn't fetch full articles. The model writes from the RSS digest alone (`cloud-api`'s `fetch_articles` doesn't apply here).
- The log line shows the AI credits one pass used, from `--usage-output-file`.

## Cost and limits

In a test with a full prompt, one pass used about 0.3 AI credits, against 200 a month on Free. Cost goes up with a bigger prompt or a model that makes extra requests. Check your usage on the Copilot settings page on github.com. Copilot's plans and limits change, so confirm them there.

## Caveats

- **Experimental.** It was tested on a handful of runs. In earlier tests with a truncated prompt, the model read local files and followed links; the empty directory and denied tools exist to stop that, but check the first runs.
- The prompt goes on the command line, so it must stay under about 100,000 characters. Rewrite passes add the previous draft, so a very long episode can hit the limit.
- The token is personal and expires on the date you chose when you created it.
