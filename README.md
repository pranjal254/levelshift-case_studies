# LevelShift Success Stories — Markdown Archive

A structured Markdown archive of the **262 public customer success stories** from
[levelshift.com/success-stories](https://levelshift.com/success-stories), plus the
scraper that produces it.

> Content © LevelShift. Scraped from public, crawl-permitted pages (`robots.txt` allows it)
> for internal archival / sales-review purposes. Verify against the live source before external use.

## Contents

| Path | What |
| --- | --- |
| [`case-studies/`](case-studies/) | The archive — start at [`case-studies/README.md`](case-studies/README.md) |
| [`case-studies/INDEX.md`](case-studies/INDEX.md) | Full alphabetical index of all 262 |
| [`case-studies/indexes/`](case-studies/indexes/) | Cross-reference views (industry / technology / service) |
| `scrape.py` | Phase 1 — enumerate via sitemap, fetch (cached), parse → `_data/all.json` |
| `build_md.py` | Phase 2 — render the Markdown tree from `_data/all.json` (offline) |
| `_data/all.json` | Machine-readable dataset (source of truth for the build) |

Each case study is grouped into one of **29 category folders** (derived from the page's
primary tag) and contains YAML frontmatter (title, tags, industries, technologies, tech
stack, source URL, image) followed by the *About the client / Client challenges / Solution
/ Benefits* sections.

## Rebuild

```bash
python -m venv .venv
.venv/Scripts/python -m pip install "httpx[http2]" beautifulsoup4 lxml markdownify

# Refresh from the live site (delete cache to force re-fetch), then rebuild the tree:
rm -rf _cache
.venv/Scripts/python scrape.py       # -> _data/all.json  (+ _cache/ raw HTML)
.venv/Scripts/python build_md.py     # -> case-studies/
```

`build_md.py` is fully offline — re-running it never re-hits the site.

**Stack:** Python 3.11 · httpx (HTTP/2) · BeautifulSoup (lxml) · markdownify.
