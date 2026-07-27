"""
LevelShift Success Stories scraper — Phase 1: fetch + parse -> structured JSON.

- Enumerates all /success-stories/* detail pages from the sitemap.
- Fetches concurrently, politely (ClaudeBot UA, capped workers, retry/backoff).
- Caches raw HTML under _cache/ so re-parsing never needs a re-fetch.
- Parses each page into a structured record and writes _data/all.json.

Public data, robots.txt fully allows crawling (ClaudeBot explicitly permitted).
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import re
import sys
import time
from pathlib import Path

import httpx
from bs4 import BeautifulSoup
from markdownify import markdownify as md

ROOT = Path(__file__).parent
CACHE = ROOT / "_cache"
DATA = ROOT / "_data"
SITEMAP = "https://levelshift.com/sitemap.xml"
BASE = "https://levelshift.com"
UA = "ClaudeBot/1.0 (+levelshift internal case-study archival; owner=ai_team_claude@levelshift.com)"
HEADERS = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml"}
WORKERS = 8
RETRIES = 3

CACHE.mkdir(exist_ok=True)
DATA.mkdir(exist_ok=True)

# Sections that belong to the case-study body (order preserved in output).
BODY_HEADINGS = ["about the client", "client challenges", "solution", "benefits"]


def get(client: httpx.Client, url: str) -> str:
    last = None
    for attempt in range(RETRIES):
        try:
            r = client.get(url)
            r.raise_for_status()
            return r.text
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"GET failed {url}: {last}")


def list_story_urls(client: httpx.Client) -> list[str]:
    xml = get(client, SITEMAP)
    urls = sorted(set(re.findall(r"https://levelshift\.com/success-stories/[^<\s]+", xml)))
    # Drop the index page itself if present and any trailing-slash dupes.
    urls = [u.rstrip("/") for u in urls if u.rstrip("/") != f"{BASE}/success-stories"]
    return sorted(set(urls))


def meta(soup: BeautifulSoup, key: str, attr: str = "property") -> str | None:
    el = soup.find("meta", attrs={attr: key})
    return el.get("content").strip() if el and el.get("content") else None


def fix_text(s: str | None) -> str | None:
    """Repair a Windows-1252 smart-quote byte that arrived in a UTF-8 page as U+FFFD."""
    if not s:
        return s
    s = re.sub(r"(?<=\w)�(?=\w)", "’", s)  # SPINX�s -> SPINX’s
    s = s.replace("�", "")
    return s


def clean_md(html: str) -> str:
    """Convert a content fragment to markdown, dropping Word-paste cruft."""
    text = md(
        html,
        heading_style="ATX",
        bullets="-",
        strip=["span", "svg"],
    )
    # Collapse runaway whitespace/newlines left by Word spans.
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return fix_text(text).strip()


def parse(slug: str, html: str) -> dict:
    soup = BeautifulSoup(html, "lxml")

    title = meta(soup, "og:title") or (soup.h1.get_text(strip=True) if soup.h1 else slug)
    title = re.sub(r"\s*[|–-]\s*LevelShift\s*$", "", title).strip()  # drop site-name suffix
    description = meta(soup, "og:description") or meta(soup, "description", "name")
    image = meta(soup, "og:image")
    canonical = meta(soup, "og:url") or f"{BASE}/success-stories/{slug}"
    keywords = meta(soup, "keywords", "name")

    # Hero tag line (Service / Industry / Technology chips), just above the H1.
    tags: list[str] = []
    tag_span = soup.select_one("span.font-semibold.text-md")
    if tag_span:
        tags = [t.strip() for t in tag_span.get_text().split(",") if t.strip()]

    # Body sections live inside <article>; sidebar CTAs/Technology sit outside it.
    sections: list[dict] = []
    article = soup.find("article")
    if article:
        for sec in article.find_all("section"):
            h = sec.find(["h2", "h3"])
            if not h:
                continue
            heading = h.get_text(strip=True)
            h.extract()  # drop the heading; convert everything else in the section
            body = clean_md(str(sec))
            if heading and body:
                sections.append({"heading": heading, "body": body})

    # Technology box (sidebar): the <h3>Technology</h3> followed by a text div.
    technology: list[str] = []
    for h3 in soup.find_all("h3"):
        if h3.get_text(strip=True).lower() == "technology":
            sib = h3.find_next_sibling()
            if sib:
                technology = [t.strip() for t in re.split(r"[,\n]", sib.get_text(" ", strip=True)) if t.strip()]
            break

    # Best-effort dates from the embedded JSON-LD (lives in the RSC stream).
    date_pub = _first(re.findall(r'datePublished\\?"\s*:\s*\\?"([^"\\]+)', html))
    date_mod = _first(re.findall(r'dateModified\\?"\s*:\s*\\?"([^"\\]+)', html))

    return {
        "slug": slug,
        "title": fix_text(title),
        "url": canonical,
        "description": fix_text(description),
        "image": image,
        "keywords": keywords,
        "tags": tags,
        "primary_category": tags[0] if tags else "Uncategorized",
        "technology": technology,
        "date_published": date_pub,
        "date_modified": date_mod,
        "sections": sections,
    }


def _first(lst):
    return lst[0] if lst else None


def fetch_one(client: httpx.Client, url: str) -> tuple[str, str]:
    slug = url.rstrip("/").split("/")[-1]
    cache_file = CACHE / f"{slug}.html"
    if cache_file.exists() and cache_file.stat().st_size > 1000:
        return slug, cache_file.read_text(encoding="utf-8")
    html = get(client, url)
    cache_file.write_text(html, encoding="utf-8")
    time.sleep(0.15)  # politeness jitter
    return slug, html


def main() -> None:
    with httpx.Client(headers=HEADERS, timeout=40.0, follow_redirects=True, http2=True) as client:
        urls = list_story_urls(client)
        print(f"[sitemap] {len(urls)} success-story URLs")

        records: list[dict] = []
        errors: list[dict] = []

        def work(url: str):
            slug, html = fetch_one(client, url)
            return parse(slug, html)

        with cf.ThreadPoolExecutor(max_workers=WORKERS) as pool:
            futs = {pool.submit(work, u): u for u in urls}
            for i, fut in enumerate(cf.as_completed(futs), 1):
                url = futs[fut]
                try:
                    rec = fut.result()
                    records.append(rec)
                    ok = len(rec["sections"])
                    print(f"[{i:>3}/{len(urls)}] ok  {rec['slug'][:52]:54} ({ok} sections)")
                except Exception as e:  # noqa: BLE001
                    errors.append({"url": url, "error": str(e)})
                    print(f"[{i:>3}/{len(urls)}] ERR {url}: {e}")

        records.sort(key=lambda r: r["slug"])
        (DATA / "all.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
        (DATA / "errors.json").write_text(json.dumps(errors, indent=2, ensure_ascii=False), encoding="utf-8")

        print(f"\n[done] {len(records)} parsed, {len(errors)} errors -> _data/all.json")
        no_sections = [r["slug"] for r in records if not r["sections"]]
        if no_sections:
            print(f"[warn] {len(no_sections)} pages had 0 body sections: {no_sections[:10]}")


if __name__ == "__main__":
    sys.exit(main())
