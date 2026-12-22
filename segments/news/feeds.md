# Choosing news feeds

The `news` segment reads only RSS or Atom feeds listed under `feeds:` in `my/show.yaml`. Each key is a beat (any name you like), and each beat lists one or more feed URLs:

```yaml
feeds:
  World:
    - https://feeds.bbci.co.uk/news/world/rss.xml
  Local:
    - "https://news.google.com/rss/search?q=Jacksonville+Florida+when:1d&hl=en-US&gl=US&ceid=US:en"
```

## Rules for agents

1. **A feed URL, not a web page.** A news site's homepage or section page doesn't work. The URL must return RSS or Atom XML (it starts with `<?xml` or `<rss` or `<feed`).
2. **Prefer a feed from the tested list below.** These were fetched through `fetch.py` on 2026-12-22, and each had stories from the previous 24 hours.
3. **For a place or a topic not on the list, use a Google News search feed** (below). It works for any city, team, company or subject.
4. **Test any other feed before you add it**, if you can run commands:
   ```bash
   curl -sL -A "YourDailyMe/1.0" "<url>" | head -c 300
   ```
   It should print XML. A `403`, an HTML page or nothing at all means the feed won't work from GitHub Actions either.
5. **If you can't fetch URLs, don't guess.** Use a feed from the tested list or a Google News search feed, and tell the user which feeds you couldn't check.
6. **Two or three feeds per beat is plenty.** The segment takes up to `max_items_per_feed` stories from each feed, and the writer picks five or six stories for the whole segment.
7. **Put a URL that contains `&` or `?` in double quotes** in YAML.

## Tested feeds

| Beat | Feed |
|---|---|
| Top stories (US) | `https://feeds.npr.org/1001/rss.xml` (NPR News) |
| Top stories (UK and world) | `https://feeds.bbci.co.uk/news/rss.xml` (BBC News) |
| US news | `https://feeds.npr.org/1003/rss.xml` (NPR National), `https://www.theguardian.com/us-news/rss`, `https://news.kagi.com/usa.xml` |
| US politics | `https://feeds.npr.org/1014/rss.xml` (NPR Politics), `https://www.pbs.org/newshour/feeds/rss/politics`, `https://www.theguardian.com/us-news/us-politics/rss`, `https://thehill.com/homenews/feed/` |
| UK politics | `https://feeds.bbci.co.uk/news/politics/rss.xml` |
| World | `https://feeds.bbci.co.uk/news/world/rss.xml`, `https://feeds.npr.org/1004/rss.xml` (NPR World), `https://www.theguardian.com/world/rss`, `https://www.aljazeera.com/xml/rss/all.xml`, `https://www.france24.com/en/rss`, `https://news.kagi.com/world.xml` |
| Business and economics | `https://feeds.npr.org/1006/rss.xml`, `https://feeds.bbci.co.uk/news/business/rss.xml`, `https://news.kagi.com/business.xml` |
| Technology | `https://feeds.arstechnica.com/arstechnica/index`, `https://feeds.bbci.co.uk/news/technology/rss.xml`, `https://www.theverge.com/rss/index.xml`, `https://news.kagi.com/tech.xml` |
| AI | `https://simonwillison.net/atom/everything/`, `https://www.technologyreview.com/feed/` |
| Science | `https://www.quantamagazine.org/feed/`, `https://feeds.npr.org/1007/rss.xml`, `https://www.sciencedaily.com/rss/top/science.xml`, `https://news.kagi.com/science.xml` |
| Health | `https://feeds.npr.org/1128/rss.xml`, `https://feeds.bbci.co.uk/news/health/rss.xml`, `https://www.statnews.com/feed/` |
| Climate and environment | `https://www.theguardian.com/environment/rss`, `https://insideclimatenews.org/feed/`, `https://feeds.bbci.co.uk/news/science_and_environment/rss.xml` |
| Sports | `https://www.espn.com/espn/rss/news`, `https://feeds.bbci.co.uk/sport/rss.xml`, `https://www.theguardian.com/sport/rss`, `https://news.kagi.com/sports.xml` |
| Culture and entertainment | `https://feeds.npr.org/1008/rss.xml` (NPR Culture), `https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml`, `https://variety.com/feed/`, `https://deadline.com/feed/` |

Feeds that failed on 2026-12-22: `https://www.politico.com/rss/politicopicks.xml` (403), `https://news.kagi.com/health.xml` and `https://news.kagi.com/environment.xml` (404).

## Local news and any other topic: Google News search feeds

Build the URL from a search, with `+` between words:

```
https://news.google.com/rss/search?q=<words>+when:1d&hl=en-US&gl=US&ceid=US:en
```

- `when:1d` keeps only the last day's stories. On a weekdays-only show, use `when:3d` so Monday covers the weekend.
- For a city, add its state or country to the search: `Jacksonville+Florida`, `Portland+Oregon`, `Leeds+England`.
- For an exact phrase, wrap it in `%22`: `%22Jacksonville+Jaguars%22`.
- Outside the US, change `hl`, `gl` and `ceid` to your language and country, for example `hl=en-GB&gl=GB&ceid=GB:en`.
- Each headline ends with the outlet's name (`... - The Florida Times-Union`), so the writer can name the real source.
- Search results are noisy, with sports scores and nearby towns mixed in. If the place has a local outlet with a working feed (a city paper, public radio station or TV station), add it to the same beat; set `max_items_per_feed` to 5 or 6 so one search doesn't crowd out the rest.

## Matching the brief to your beats

The news brief (`segments/news/brief.md`) asks for a lead story, at most two tech and AI stories, an economics "indicator" and one or two science stories. With other beats, parts of the brief won't match your feeds. Don't edit `brief.md` during setup: it's shared with every user, and `update` pulls new versions of it.
