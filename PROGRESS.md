# Progress: make setup work for smaller agents (ChatGPT free test findings, items A, B, C, E)

Asked by Josh, started 2026-12-22 21:10Z by claude. Branch `setup-for-smaller-agents`.

## Steps

- [x] 2026-12-22 21:40Z (claude) A. Skip the protected-path CI check in forks (`.github/workflows/validate.yml`)
- [x] 2026-12-22 21:40Z (claude) C. News sources guide with tested feeds (`segments/news/feeds.md`)
- [x] 2026-12-22 21:40Z (claude) B. Setup guardrails: allowed files, copy `daily.yml` as is, cover fallback, merge walkthrough
- [x] 2026-12-22 21:40Z (claude) E. Quick setup path: one batch of questions, catalog from README, resume from `my/show.yaml`
- [x] 2026-12-22 21:50Z (claude) Validate (validate.py and dry run pass) and commit on the branch
- [ ] Josh reviews the human-facing docs and merges the branch

## Notes

- 2026-12-22 21:10Z (claude) Test fork: mr-kaspar/your-daily-me PR #1. CI failed on `my/` and `.github/workflows/daily.yml`, not on `segments/news/brief.md`.
- 2026-12-22 21:10Z (claude) D (news brief hardcodes tech/economics/science beats), F (cover in workflow) and G (which agent to use) are deferred; Josh decides later.
