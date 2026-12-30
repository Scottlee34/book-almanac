#!/usr/bin/env python3
"""Build script for 人文与科学 · 书目年鉴.

Reads canonical data sources:
  - awards-base.txt       (12 awards data, awards metadata, quotes)
  - oxford-compiled.json  (The Year's Work in Critical and Cultural Theory reviews & 166 books)
  - extra-books.json      (journal book reviews & symposia)
  - pub-years.json        (publication years for awards & Oxford review books)
  - site-template.html    (HTML/CSS/JS shell)

Outputs:
  - index.html            (primary website homepage for GitHub Pages / Cloudflare Pages)
  - annual.html           (local-compatible copy synced with index.html)
  - archive.html, awards-2024-2026.html, humanities.html, oxford.html (lightweight redirects)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Subtle, transparent labels for non-traditional venues (webzines, doctoral review journals, magazines, indexing DBs)
SPECIAL_SOURCE_LABELS: dict[tuple[str, str], str] = {
    ("Universa", "书评"): "博士项目书评刊 · Universa",
    ("Actu Philosophia", "书评"): "书评网刊 · Actu Philosophia",
    ("Notre Dame Philosophical Reviews", "书评"): "书评网刊 · Notre Dame Philosophical Reviews",
    ("Bryn Mawr Classical Review", "书评"): "书评网刊 · Bryn Mawr Classical Review",
    ("Philosophy in Review", "书评"): "书评网刊 · Philosophy in Review",
    ("BJPS Review of Books", "书评"): "书评网刊 · BJPS Review of Books",
    ("New Left Review", "书评"): "思想杂志 · New Left Review",
    ("New Left Review", "研讨会"): "思想杂志研讨 · New Left Review",
    ("Senses of Cinema", "书评"): "影评网刊 · Senses of Cinema",
    ("zbMATH Open", "书评"): "数学文摘库 · zbMATH Open",
}

INFORMAL_DOMAINS = (
    "momoxbooks.com",
    "jpc.de",
    "decitre.fr",
    "mollat.com",
    "side-ecom-prod-export.cdi.ch",
    "podcast.ausha.co",
)

LEGACY_REDIRECT_FILES = (
    "archive.html",
    "awards-2024-2026.html",
    "humanities.html",
    "oxford.html",
)

REDIRECT_HTML = """<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<title>人文与科学 · 书目年鉴</title>
<meta http-equiv="refresh" content="0; url=index.html">
<link rel="canonical" href="index.html">
<p>页面已整合至主入口：<a href="index.html">点击进入书目年鉴</a></p>
</html>
"""


def parse_awards_base(path: Path) -> tuple[list, list, dict]:
    text = path.read_text(encoding="utf-8")
    m_data = re.search(r"const data=(\[.*?\])(?=,\s*awards=)", text, re.S)
    m_awards = re.search(r",\s*awards=(\[\[.*?\]\])(?=,\s*quotes=)", text, re.S)
    m_quotes = re.search(r",\s*quotes=(\{.*?\})(?=;\s*\n)", text, re.S)
    if not (m_data and m_awards and m_quotes):
        raise ValueError("Could not parse data/awards/quotes from awards-base.txt")
    return (
        json.loads(m_data.group(1)),
        json.loads(m_awards.group(1)),
        json.loads(m_quotes.group(1)),
    )


def parse_domains(template: str) -> set[str]:
    """Read the allowed field names from the page's own filter list."""
    m = re.search(r"const domains=\[(.*?)\];", template, re.S)
    names = set(re.findall(r"'([^']+)'", m.group(1))) if m else set()
    if not names:
        raise ValueError("Could not parse the domains list from site-template.html")
    return names


def format_source_label(kind: str, source: str) -> str:
    if (source, kind) in SPECIAL_SOURCE_LABELS:
        return SPECIAL_SOURCE_LABELS[(source, kind)]
    return f"{kind}提及 · {source}"


def build_extra_rows(extra: list[dict], pub_years: dict, domains: set[str]) -> tuple[list, dict]:
    merged_pub_years = dict(pub_years)
    rows = []
    warnings = []

    for idx, item in enumerate(extra):
        for req in ("topic", "zh", "title", "author", "summary", "fields", "sources"):
            if req not in item:
                raise ValueError(f"extra-books.json[{idx}] missing required field: {req}")
            value = item[req]
            if not (value.strip() if isinstance(value, str) else value):
                raise ValueError(f"extra-books.json[{idx}] ({item.get('title')}) has empty required field: {req}")
        if "pub_year" not in item:
            raise ValueError(f"extra-books.json[{idx}] ({item['title']}) missing pub_year (use null if unknown)")
        if isinstance(item["pub_year"], str) and not item["pub_year"].strip():
            raise ValueError(f"extra-books.json[{idx}] ({item['title']}) has empty pub_year (use null if unknown)")
        if not isinstance(item["fields"], list):
            raise ValueError(f"extra-books.json[{idx}] ({item['title']}) fields must be a list")
        unknown = [f for f in item["fields"] if f not in domains]
        if unknown:
            raise ValueError(f"extra-books.json[{idx}] ({item['title']}) has unknown fields: {', '.join(map(str, unknown))}")

        title = item["title"]
        py = item["pub_year"]
        if py is not None:
            if title in merged_pub_years and merged_pub_years[title] != py:
                raise ValueError(
                    f"pub_year mismatch for '{title}': pub-years.json={merged_pub_years[title]}, extra-books.json={py}"
                )
            merged_pub_years[title] = py

        book_url = item.get("book_url") or ""
        if any(dom in book_url for dom in INFORMAL_DOMAINS):
            warnings.append(f"Informal book_url on '{title}': {book_url}")

        sources = sorted(item["sources"], key=lambda s: int(s["year"]), reverse=True)
        if not sources:
            raise ValueError(f"extra-books.json[{idx}] ({title}) has empty sources")

        primary = sources[0]
        award_idx = 14 if primary["kind"] == "研讨会" else 13
        src_entries = []
        for s in sources:
            kind = s["kind"]
            if kind not in ("书评", "综述", "研讨会"):
                raise ValueError(f"Invalid kind '{kind}' on '{title}'")
            kind_id = 2 if kind == "研讨会" else 1
            src_entries.append([
                kind_id,
                format_source_label(kind, s["source"]),
                str(s["year"]),
                s["url"],
            ])

        rows.append([
            str(primary["year"]),
            award_idx,
            0,
            item["topic"],
            item["zh"],
            title,
            item["author"],
            item["summary"],
            item.get("note") or "",
            book_url,
            primary["url"],
            1 if item.get("classic") else 0,
            [],
            item["fields"],
            src_entries,
        ])

    for w in warnings:
        print(f"[WARN] {w}", file=sys.stderr)
    return rows, merged_pub_years


def main() -> None:
    base_data, awards, quotes = parse_awards_base(ROOT / "awards-base.txt")
    oxford = json.loads((ROOT / "oxford-compiled.json").read_text(encoding="utf-8"))
    extra = json.loads((ROOT / "extra-books.json").read_text(encoding="utf-8"))
    pub_years = json.loads((ROOT / "pub-years.json").read_text(encoding="utf-8"))
    template = (ROOT / "site-template.html").read_text(encoding="utf-8")

    extra_rows, merged_pub_years = build_extra_rows(extra, pub_years, parse_domains(template))
    pushed_data = oxford["rows"] + extra_rows

    def dump(obj) -> str:
        return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")

    html = (
        template
        .replace("__BASE_DATA__", dump(base_data))
        .replace("__AWARDS__", dump(awards))
        .replace("__QUOTES__", dump(quotes))
        .replace("__REVIEWS__", dump(oxford["reviews"]))
        .replace("__PUSHED_DATA__", dump(pushed_data))
        .replace("__PUB_YEARS__", dump(merged_pub_years))
    )

    for token in ("__BASE_DATA__", "__AWARDS__", "__QUOTES__", "__REVIEWS__", "__PUSHED_DATA__", "__PUB_YEARS__"):
        if token in html:
            raise RuntimeError(f"Unreplaced template token: {token}")

    (ROOT / "index.html").write_text(html, encoding="utf-8")
    (ROOT / "annual.html").write_text(html, encoding="utf-8")
    for legacy in LEGACY_REDIRECT_FILES:
        (ROOT / legacy).write_text(REDIRECT_HTML, encoding="utf-8")

    unique_titles = len({r[5] for r in base_data + pushed_data})
    print(
        f"Built index.html & annual.html successfully: "
        f"{unique_titles} unique books, {len(base_data) + len(pushed_data)} records "
        f"(awards={len(base_data)}, oxford={len(oxford['rows'])}, extra={len(extra_rows)})."
    )


if __name__ == "__main__":
    main()
