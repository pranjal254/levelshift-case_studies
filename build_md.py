"""
LevelShift Success Stories — Phase 2: build the markdown tree from _data/all.json.

Layout produced under case-studies/:
    README.md                 master index (stats + browse-by-category/industry/technology)
    INDEX.md                  full flat table of every case study
    indexes/by-*.md           cross-reference views (industry / technology / service)
    <category>/README.md      per-category index
    <category>/<slug>.md       one file per case study (YAML frontmatter + sections)

Re-runnable without re-fetching (reads the cached JSON only).
"""
from __future__ import annotations

import json
import re
import shutil
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "_data" / "all.json"
OUT = ROOT / "case-studies"
SCRAPED_AT = "2026-07-27"
SOURCE_INDEX = "https://levelshift.com/success-stories"

# Tag taxonomy — used to split the flat tag list into meaningful axes.
INDUSTRY = {
    "Manufacturing", "Healthcare", "Technology", "Financial Services", "Non-profit",
    "Real Estate", "Education", "Retail", "Professional Services", "Market Research",
}
TECHNOLOGY = {
    "Salesforce", "Sales Cloud", "Service Cloud", "Revenue Cloud", "Marketing Cloud",
    "Microsoft Dynamics 365", "Power Platform", "Microsoft Azure", "Microsoft Fabric",
    "Power BI", "Boomi", "MuleSoft", "Jitterbit", "Perforce Delphix", "SAP", "Tableau",
    "Finance and Operations",
}
# Everything else is treated as a Service / Solution capability.


def slugify(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-") or "uncategorized"


def short_name(slug: str, seen: set[str], limit: int = 80) -> str:
    """Cap a file stem so full Windows paths stay under the 260-char limit."""
    name = slug
    if len(name) > limit:
        name = name[:limit]
        if "-" in name:
            name = name[:name.rfind("-")]  # trim to a word boundary
    base, i = name, 2
    while name in seen:
        name = f"{base}-{i}"
        i += 1
    seen.add(name)
    return name


def split_tags(tags: list[str]) -> tuple[list[str], list[str], list[str]]:
    ind = [t for t in tags if t in INDUSTRY]
    tech = [t for t in tags if t in TECHNOLOGY]
    svc = [t for t in tags if t not in INDUSTRY and t not in TECHNOLOGY]
    return ind, tech, svc


def yaml_val(v) -> str:
    """Emit a YAML-safe value (YAML is a JSON superset, so JSON encoding is valid)."""
    return json.dumps(v, ensure_ascii=False)


def rel(from_dir: Path, to_file: Path) -> str:
    return to_file.relative_to(from_dir).as_posix() if to_file.is_relative_to(from_dir) \
        else Path(*([".."] * len(from_dir.relative_to(OUT).parts))).joinpath(to_file.relative_to(OUT)).as_posix()


def build_case_md(r: dict, ind: list[str], tech: list[str], svc: list[str]) -> str:
    fm = [
        "---",
        f"title: {yaml_val(r['title'])}",
        f"slug: {yaml_val(r['slug'])}",
        f"source_url: {yaml_val(r['url'])}",
        f"category: {yaml_val(r['primary_category'])}",
        f"tags: {yaml_val(r['tags'])}",
        f"industries: {yaml_val(ind)}",
        f"technologies: {yaml_val(tech)}",
        f"services: {yaml_val(svc)}",
        f"technology_stack: {yaml_val(r['technology'])}",
        f"image: {yaml_val(r['image'])}",
        f"scraped_at: {yaml_val(SCRAPED_AT)}",
        "provider: LevelShift",
        "---",
        "",
    ]
    lines = fm[:]
    lines.append(f"# {r['title']}")
    lines.append("")
    if r["description"]:
        lines.append(f"> {r['description']}")
        lines.append("")

    meta_rows = [
        ("Category", r["primary_category"]),
        ("Industries", ", ".join(ind) or "—"),
        ("Technologies", ", ".join(tech) or "—"),
        ("Services", ", ".join(svc) or "—"),
        ("Tech stack", ", ".join(r["technology"]) or "—"),
        ("Source", f"[levelshift.com]({r['url']})"),
    ]
    lines.append("| Field | Value |")
    lines.append("| --- | --- |")
    for k, v in meta_rows:
        lines.append(f"| **{k}** | {v} |")
    lines.append("")
    if r["image"]:
        lines.append(f"![{r['title']}]({r['image']})")
        lines.append("")

    for s in r["sections"]:
        lines.append(f"## {s['heading']}")
        lines.append("")
        lines.append(s["body"])
        lines.append("")

    lines.append("---")
    lines.append(f"*Source: [{r['url']}]({r['url']}) · Archived {SCRAPED_AT} · Public content, © LevelShift.*")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    recs = json.load(open(DATA, encoding="utf-8"))
    recs.sort(key=lambda r: r["title"].lower())

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / "indexes").mkdir()

    by_cat: dict[str, list] = defaultdict(list)
    by_ind: dict[str, list] = defaultdict(list)
    by_tech: dict[str, list] = defaultdict(list)
    by_svc: dict[str, list] = defaultdict(list)
    rows = []  # (title, category, industries, tech, relpath, url)
    names_by_cat: dict[str, set[str]] = defaultdict(set)

    for r in recs:
        ind, tech, svc = split_tags(r["tags"])
        cat = r["primary_category"] or "Uncategorized"
        cat_dir = OUT / slugify(cat)
        cat_dir.mkdir(exist_ok=True)
        stem = short_name(r["slug"], names_by_cat[cat])
        fpath = cat_dir / f"{stem}.md"
        fpath.write_text(build_case_md(r, ind, tech, svc), encoding="utf-8")

        relp = fpath.relative_to(OUT).as_posix()
        by_cat[cat].append((r, relp))
        for t in ind:
            by_ind[t].append((r, relp))
        for t in tech:
            by_tech[t].append((r, relp))
        for t in svc:
            by_svc[t].append((r, relp))
        rows.append((r["title"], cat, ", ".join(ind), ", ".join(tech), relp, r["url"]))

    # ---- per-category README ----
    for cat, items in by_cat.items():
        d = OUT / slugify(cat)
        lines = [f"# {cat}", "", f"{len(items)} case stud{'y' if len(items)==1 else 'ies'}.", ""]
        for r, relp in sorted(items, key=lambda x: x[0]["title"].lower()):
            fname = Path(relp).name
            lines.append(f"- [{r['title']}]({fname})")
            if r["description"]:
                lines.append(f"  <br><sub>{r['description']}</sub>")
        lines.append("")
        (d / "README.md").write_text("\n".join(lines), encoding="utf-8")

    # ---- cross-reference index views ----
    def write_axis(fname: str, title: str, mapping: dict):
        lines = [f"# {title}", "",
                 f"Case studies grouped by {title.split('by ')[-1].lower()}. "
                 f"Counts in parentheses.", ""]
        for key in sorted(mapping, key=lambda k: (-len(mapping[k]), k)):
            items = mapping[key]
            lines.append(f"## {key} ({len(items)})")
            lines.append("")
            for r, relp in sorted(items, key=lambda x: x[0]["title"].lower()):
                lines.append(f"- [{r['title']}](../{relp})")
            lines.append("")
        (OUT / "indexes" / fname).write_text("\n".join(lines), encoding="utf-8")

    write_axis("by-industry.md", "Browse by Industry", by_ind)
    write_axis("by-technology.md", "Browse by Technology", by_tech)
    write_axis("by-service.md", "Browse by Service & Solution", by_svc)

    # ---- INDEX.md (flat table) ----
    idx = ["# Full Index — All Case Studies", "",
           f"{len(recs)} success stories, alphabetical by title.", "",
           "| Case Study | Category | Industry | Technology |",
           "| --- | --- | --- | --- |"]
    for title, cat, ind, tech, relp, url in sorted(rows, key=lambda x: x[0].lower()):
        idx.append(f"| [{title}]({relp}) | {cat} | {ind or '—'} | {tech or '—'} |")
    idx.append("")
    (OUT / "INDEX.md").write_text("\n".join(idx), encoding="utf-8")

    # ---- master README ----
    m = [
        "# LevelShift — Success Stories & Case Studies",
        "",
        f"A structured Markdown archive of **{len(recs)} customer success stories** published at "
        f"[{SOURCE_INDEX}]({SOURCE_INDEX}).",
        "",
        "> **Provenance & use.** Scraped from public, crawl-permitted pages on "
        f"`levelshift.com` on **{SCRAPED_AT}**. Content © LevelShift. This is an "
        "internal archival/reference copy for sales and review purposes — verify against the "
        "live source before external use.",
        "",
        "## At a glance",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Case studies | {len(recs)} |",
        f"| Categories | {len(by_cat)} |",
        f"| Industries | {len(by_ind)} |",
        f"| Technologies | {len(by_tech)} |",
        "",
        "## Browse",
        "",
        "- **[Full alphabetical index →](INDEX.md)**",
        "- **[By industry →](indexes/by-industry.md)**",
        "- **[By technology →](indexes/by-technology.md)**",
        "- **[By service & solution →](indexes/by-service.md)**",
        "",
        "## By category",
        "",
        "Each category is a folder; open its `README.md` for the list, or a slug file for the full story.",
        "",
        "| Category | Count |",
        "| --- | --- |",
    ]
    for cat in sorted(by_cat, key=lambda c: (-len(by_cat[c]), c)):
        m.append(f"| [{cat}]({slugify(cat)}/) | {len(by_cat[cat])} |")
    m += [
        "",
        "## How this was built",
        "",
        "- `scrape.py` — enumerates detail pages from `sitemap.xml`, fetches concurrently "
        "(HTTP/2, polite, cached to `_cache/`), parses each into `_data/all.json`.",
        "- `build_md.py` — renders this tree from `_data/all.json` (re-runnable offline).",
        "- Stack: Python 3.11 · httpx · BeautifulSoup (lxml) · markdownify.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(m), encoding="utf-8")

    print(f"Wrote {len(recs)} case studies across {len(by_cat)} categories -> {OUT}")
    print("Categories:", ", ".join(f"{c}({len(v)})" for c, v in
                                    sorted(by_cat.items(), key=lambda x: -len(x[1]))))


if __name__ == "__main__":
    main()
