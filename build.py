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

import html as html_lib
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

# Authority tier definitions (T1–T4)
TIER_META: list[tuple[str, str, str]] = [
    (
        "T1",
        "学科顶级旗舰",
        "各学科公认天花板级官方学会图书奖、国际核心旗舰同行评议顶刊（哲学四大/五大、学科头牌学会会刊等）及牛津大学出版社权威年度综述。",
    ),
    (
        "T2",
        "国际一流权威",
        "国际高声望同行评议核心期刊、英/法/德/日国家级学会会刊与官方书评平台、顶尖学府/学会主办的权威专业书评网刊（NDPR、BMCR、BJPS Review of Books），以及高知名度但评选机制或创设年限具特殊性的重要大赏（如 PROSE、纳伊夫·罗丹奖、克拉斯纳–克劳斯奖）。",
    ),
    (
        "T3",
        "专业垂类与新锐学刊",
        "正规同行评议专业期刊与细分方向会刊、特定学派学会奖（麦克卢汉媒介生态学奖）、创刊较新的国际出版社学刊，以及覆盖面较宽的跨界/区域书评平台（如 Leonardo Reviews、Philosophy in Review）。",
    ),
    (
        "T4",
        "非传统书评媒体与文摘库",
        "独立开放获取书评网刊（Actu Philosophia、Senses of Cinema）、大学博士项目书评刊（Universa）、思想文化杂志（New Left Review，非同行评议学刊且具鲜明政治立场），以及全量收录型权威文摘库（zbMATH Open，机构极权威但本身不作精选淘汰）。",
    ),
]

# Tier assignment for awards[0..12] (12 awards + index 12 Oxford Annual Review)
AWARD_TIERS: dict[int, str] = {
    0: "T1",   # 拉卡托斯奖 (LSE)
    1: "T1",   # 帕特里克·萨普斯奖 (APS)
    2: "T1",   # 肖恩菲尔德奖 · 图书 (ASL)
    3: "T1",   # 美国哲学会图书奖 (APA / Matchette)
    4: "T2",   # 纳伊夫·罗丹跨学科哲学奖 (Royal Institute of Philosophy, 2023年新创)
    5: "T2",   # PROSE 学术出版奖 (AAP, 出版社付费申报行业奖)
    6: "T1",   # 莫雷艺术史图书奖 (CAA)
    7: "T1",   # 美国美学学会杰出专著奖 (ASA)
    8: "T1",   # 格雷戈里·贝特森图书奖 (SCA / AAA)
    9: "T1",   # 《哲学史杂志》图书奖 (JHP)
    10: "T2",  # 克拉斯纳–克劳斯运动影像图书奖 (Kraszna-Krausz Foundation)
    11: "T3",  # 麦克卢汉媒介生态学图书奖 (Media Ecology Association)
    12: "T1",  # 牛津年评 (The Year's Work in Critical and Cultural Theory · OUP)
}

# Explicit authority tier assignment for every journal / review venue in extra-books.json
SOURCE_TIERS: dict[str, str] = {
    # Proposed ratings for newly encountered venues; confirm before publishing.
    "Annals of Science": "T2",
    "Historia Mathematica": "T2",
    "Studies in History and Philosophy of Science": "T2",
    "The Mathematical Intelligencer": "T3",
    # 2022 research draft: academic journals, provisional T2.
    'Deutsche Zeitschrift für Philosophie': 'T2',
    'Historical Studies in the Natural Sciences': 'T2',
    'Revue philosophique de la France et de l’étranger': 'T2',
    'The American Mathematical Monthly': 'T2',

    # --- T1: 学科顶级旗舰期刊 ---
    "The Philosophical Review": "T1",
    "The Journal of Philosophy": "T1",
    "Mind": "T1",
    "Philosophy and Phenomenological Research": "T1",
    "Ethics": "T1",
    "Philosophical Studies": "T1",
    "The Philosophical Quarterly": "T1",
    "Australasian Journal of Philosophy": "T1",
    "Analysis": "T1",
    "Philosophy of Science": "T1",
    "Journal of the History of Philosophy": "T1",
    "Archiv für Geschichte der Philosophie": "T1",
    "Revue de métaphysique et de morale": "T1",
    "Isis": "T1",
    "Speculum": "T1",
    "Renaissance Quarterly": "T1",
    "Gnomon": "T1",
    "The Art Bulletin": "T1",
    "Critical Inquiry": "T1",
    "Screen": "T1",
    "JCMS": "T1",
    "The Journal of Aesthetics and Art Criticism": "T1",
    "British Journal of Aesthetics": "T1",
    "Political Theory": "T1",
    "Bulletin of the AMS": "T1",
    "The Bulletin of Symbolic Logic": "T1",

    # --- T2: 国际一流专业期刊、国家级学会会刊与顶校/学会官方书评平台 ---
    "European Journal of Philosophy": "T2",
    "Inquiry": "T2",
    "British Journal for the History of Philosophy": "T2",
    "The Review of Metaphysics": "T2",
    "International Journal of Philosophical Studies": "T2",
    "Philosophy": "T2",
    "Ratio": "T2",
    "Philosophical Investigations": "T2",
    "Philosophical Psychology": "T2",
    "Phenomenology and the Cognitive Sciences": "T2",
    "Continental Philosophy Review": "T2",
    "Philosophia Mathematica": "T2",
    "History and Philosophy of Logic": "T2",
    "HOPOS": "T2",
    "Journal for General Philosophy of Science": "T2",
    "British Journal for the History of Science": "T2",
    "Metascience": "T2",
    "Ancient Philosophy": "T2",
    "Kant-Studien": "T2",
    "Kantian Review": "T2",
    "Hegel Bulletin": "T2",
    "Husserl Studies": "T2",
    "The Journal of Nietzsche Studies": "T2",
    "Dao": "T2",
    "Utilitas": "T2",
    "Journal of Moral Philosophy": "T2",
    "Ethical Theory and Moral Practice": "T2",
    "Journal of Applied Philosophy": "T2",
    "Law and Philosophy": "T2",
    "Business Ethics Quarterly": "T2",
    "Philosophy of the Social Sciences": "T2",
    "Environmental Values": "T2",
    "Faith and Philosophy": "T2",
    "Religious Studies": "T2",
    "Perspectives on Politics": "T2",
    "Constellations": "T2",
    "European Journal of Political Theory": "T2",
    "The Review of Politics": "T2",
    "Oxford Art Journal": "T2",
    "caa.reviews": "T2",
    "Notices of the AMS": "T2",
    "Ambix": "T2",
    "Aries": "T2",
    "Zeitschrift für philosophische Forschung": "T2",
    "sehepunkte": "T2",
    "Revue philosophique": "T2",
    "Archives de philosophie": "T2",
    "Revue d'histoire des sciences": "T2",
    "Revue des sciences philosophiques et théologiques": "T2",
    "1895. Revue d'histoire du cinéma": "T2",
    "Critique d'art": "T2",
    "Acta fabula": "T2",
    "映像学": "T2",
    "科学哲学": "T2",
    "美学": "T2",
    "Notre Dame Philosophical Reviews": "T2",
    "Bryn Mawr Classical Review": "T2",
    "BJPS Review of Books": "T2",

    # --- T3: 专业垂类、细分传统、教育/区域与新锐学刊 ---
    "Asian Journal of Philosophy": "T3",
    "Philosophy in Review": "T3",
    "Leonardo Reviews": "T3",
    "Film-Philosophy": "T3",
    "Correspondences": "T3",
    "History of European Ideas": "T3",
    "The European Legacy": "T3",
    "Journal of Social Philosophy": "T3",
    "Res Publica": "T3",
    "Jurisprudence": "T3",
    "Political Studies Review": "T3",
    "Criminal Justice Ethics": "T3",
    "The Journal of Value Inquiry": "T3",
    "Philosophia": "T3",
    "International Philosophical Quarterly": "T3",
    "Journal of Consciousness Studies": "T3",
    "Graduate Faculty Philosophy Journal": "T3",
    "Journal of Scottish Philosophy": "T3",
    "European Journal of Pragmatism and American Philosophy": "T3",
    "Plato Journal": "T3",
    "Idealistic Studies": "T3",
    "Erasmus Journal for Philosophy and Economics": "T3",
    "Radical Philosophy Review": "T3",
    "The Thomist": "T3",
    "American Catholic Philosophical Quarterly": "T3",
    "New Blackfriars": "T3",
    "The Heythrop Journal": "T3",
    "International Journal for Philosophy of Religion": "T3",
    "Sophia": "T3",
    "Teaching Philosophy": "T3",
    "Educational Philosophy and Theory": "T3",
    "Studies in Philosophy and Education": "T3",
    "Journal of Moral Education": "T3",
    "Theory and Research in Education": "T3",
    "Análisis": "T3",

    # --- T4: 非传统书评网刊、博士项目书评刊、思想杂志与全量文摘库 ---
    "Actu Philosophia": "T4",
    "Universa": "T4",
    "New Left Review": "T4",
    "Senses of Cinema": "T4",
    "zbMATH Open": "T4",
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


def format_source_label(kind: str, source: str, relation: str = "") -> str:
    # Distinguish collateral citations from the work under review; preserve all legacy labels.
    label = {"body": "正文提及", "bibliography": "参考文献提及", "mentioned": "提及（非主评）"}.get(relation)
    if label:
        return f"{kind}{label} · {source}"
    if relation == "primary":
        return SPECIAL_SOURCE_LABELS.get((source, kind), f"{kind} · {source}")
    if (source, kind) in SPECIAL_SOURCE_LABELS:
        return SPECIAL_SOURCE_LABELS[(source, kind)]
    return f"{kind}提及 · {source}"


def get_source_tier(source: str, unrated: set[str]) -> str:
    if source in SOURCE_TIERS:
        return SOURCE_TIERS[source]
    unrated.add(source)
    return "T3"


def build_rating_guide_html(awards: list, award_tiers_map: dict[int, str], extra: list[dict]) -> str:
    """Build the collapsible top rating guide HTML reflecting all active sources."""
    active_extra_sources = {s["source"] for item in extra for s in item.get("sources", [])}
    award_names = [a[0] for a in awards] + ["牛津年评（YWCCT）"]

    total_sources = len(award_names) + len(active_extra_sources)
    tier_blocks = []
    for code, title, desc in TIER_META:
        tier_awards = [award_names[i] for i in range(len(award_names)) if award_tiers_map.get(i) == code]
        tier_journals = sorted(s for s in active_extra_sources if SOURCE_TIERS.get(s, "T3") == code)
        count = len(tier_awards) + len(tier_journals)
        parts = []
        if tier_awards:
            parts.append(
                f"<b>奖项与年评（{len(tier_awards)}）：</b>"
                + "、".join(html_lib.escape(x) for x in tier_awards)
            )
        if tier_journals:
            parts.append(
                f"<b>期刊与平台（{len(tier_journals)}）：</b>"
                + "、".join(html_lib.escape(x) for x in tier_journals)
            )
        tier_blocks.append(
            f'<div class="tier-row">'
            f'<div><b class="tier {code.lower()}">{code}</b> <strong>{html_lib.escape(title)}</strong>'
            f' <small>（共 {count} 个来源）</small></div>'
            f'<p>{html_lib.escape(desc)}</p>'
            f'<p class="tier-list">{"<br>".join(parts)}</p>'
            f"</div>"
        )

    return (
        f'<details id="rating-guide" class="fold">'
        f"<summary>来源权威度评级与依据（T1–T4）　·　点击展开查看四级标准与全部 {total_sources} 个来源分级</summary>"
        f"<p>每张书卡顶部的来源徽章均标有 <b>T1–T4</b> 权威度评级，按以下四项学术标准综合评定："
        f"① <b>主办与出版背书</b>（国际/国家级学会、大学出版社与核心学术机构）；"
        f"② <b>同行评议与学界公认度</b>（参考学科旗舰共识、A&amp;HCI/Scopus 及各语种核心学会地位）；"
        f"③ <b>筛选门槛与独立性</b>（学会专家团评议与高门槛顶刊书评，高于出版社申报奖、开放宽口径书评栏或全量文摘库）；"
        f"④ <b>历史积淀与国际覆盖面</b>（长周期国际核心刊高于新创刊或区域/细分垂类刊）。</p>"
        f"{''.join(tier_blocks)}"
        f'<p class="tier-note">说明：评级衡量的是<b>来源媒介的学术权威度与筛选门槛</b>，不直接等同于单本著作的高低'
        f"（例如 <code>zbMATH Open</code> 机构本身极权威但属全量收录型数学文摘库，<code>New Left Review</code> 声望极大但属思想文化杂志而非同行评议学刊；"
        f"T4 单来源中也包含诸多一流学者名著）。同一本书若获多处提及，所有来源徽章会并列显示在书卡顶部以便交叉印证。</p>"
        f"</details>"
    )


def build_extra_awards(
    extra_awards: list[dict],
    awards: list,
    pub_years: dict,
    domains: set[str],
) -> tuple[list, dict[int, str], dict]:
    """Append additional awards from extra-awards.json and return their data rows & tier map."""
    merged_pub_years = dict(pub_years)
    award_tiers_map: dict[int, str] = {i: AWARD_TIERS.get(i, "T2") for i in range(len(awards))}
    rows = []

    for a_idx, aw in enumerate(extra_awards):
        for req in ("name", "en", "desc", "url", "tier", "books"):
            if req not in aw:
                raise ValueError(f"extra-awards.json[{a_idx}] missing required field: {req}")
        idx = len(awards)
        awards.append([aw["name"], aw["en"], aw["desc"], aw["url"]])
        award_tiers_map[idx] = aw["tier"]
        for b_idx, b in enumerate(aw["books"]):
            for req in ("year", "topic", "zh", "title", "author", "pub_year", "summary", "award_url", "fields"):
                if req not in b:
                    raise ValueError(f"extra-awards.json[{a_idx}].books[{b_idx}] missing required field: {req}")
            unknown = [f for f in b["fields"] if f not in domains]
            if unknown:
                raise ValueError(
                    f"extra-awards.json[{a_idx}].books[{b_idx}] ({b['title']}) unknown fields: {', '.join(unknown)}"
                )
            title = b["title"]
            py = b["pub_year"]
            if py is not None:
                if title in merged_pub_years and merged_pub_years[title] != py:
                    raise ValueError(
                        f"pub_year mismatch for '{title}': existing={merged_pub_years[title]}, extra-awards.json={py}"
                    )
                merged_pub_years[title] = py
            book_url = b.get("book_url") or b["award_url"]
            rows.append([
                str(b["year"]),
                idx,
                0,
                b["topic"],
                b["zh"],
                title,
                b["author"],
                b["summary"],
                b.get("note") or "",
                book_url,
                b["award_url"],
                1 if b.get("classic") else 0,
                [],
                b["fields"],
            ])

    # Index len(awards) is 牛津年评 (T1)
    award_tiers_map[len(awards)] = "T1"
    return rows, award_tiers_map, merged_pub_years


def build_extra_rows(
    extra: list[dict],
    pub_years: dict,
    domains: set[str],
    rev_idx: int = 13,
    sym_idx: int = 14,
) -> tuple[list, dict]:
    merged_pub_years = dict(pub_years)
    rows = []
    warnings = []
    unrated: set[str] = set()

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
        award_idx = sym_idx if primary["kind"] == "研讨会" else rev_idx
        src_entries = []
        for s in sources:
            kind = s["kind"]
            if kind not in ("书评", "综述", "研讨会"):
                raise ValueError(f"Invalid kind '{kind}' on '{title}'")
            kind_id = 2 if kind == "研讨会" else 1
            tier = get_source_tier(s["source"], unrated)
            src_entries.append([
                kind_id,
                format_source_label(kind, s["source"], s.get("relation", "")),
                str(s["year"]),
                s["url"],
                tier,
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
    if unrated:
        print(f"[WARN] Unrated sources defaulted to T3: {', '.join(sorted(unrated))}", file=sys.stderr)
    return rows, merged_pub_years



def assign_review_years(rows, extra, attachments, reviews, ox_idx, ox_tier="T1"):
    """Use best eligible source tier, then newest year at that tier.

    Explicit collateral references cannot decide the browse year. Historic
    journal entries lacking a relationship flag remain eligible (the legacy
    schema did not distinguish dedicated reviews). If no eligible review
    survives, classify explicit collateral-only evidence under 年份待核;
    the original collateral evidence is not relabelled or deleted.
    """
    from collections import defaultdict
    from award_identity import key

    ranks = {"T1": 1, "T2": 2, "T3": 3, "T4": 4}
    groups = defaultdict(list)
    eligible = defaultdict(list)
    structured = set()
    for row in rows:
        groups[key(row[5], row[6])].append(row)

    def add(k, tier, year):
        # Review publication years are actual integer years, not award ranges.
        try:
            y = int(year)
        except (TypeError, ValueError):
            return
        eligible[k].append((ranks.get(tier, 4), -y))

    # Keep the original relation values, rather than guessing from label text.
    for book in [*extra, *attachments]:
        k = key(book["title"], book["author"])
        for src in book.get("sources", ()):
            structured.add(k)
            if src.get("relation", "") not in ("", "primary"):
                continue
            add(k, get_source_tier(src["source"], set()), src["year"])

    # Oxford has separate reference IDs and per-reference role notes.
    exclusions = ("参考书目", "参考文献", "正文提及", "点名", "列名", "未证实",
                  "未作展开", "未展开", "仅评书中单章", "单章", "摘要提及")
    for row in rows:
        if row[1] != ox_idx:
            continue
        k = key(row[5], row[6])
        note_by_ref = (row[15] if len(row) > 15 else None) or {}
        for ref in row[12]:
            structured.add(k)
            rid = str(ref)
            role = note_by_ref.get(rid, "")
            # Per-reference evidence outranks the generic card-level note.
            if role:
                if role != "明确评述":
                    continue
            elif any(word in str(row[8] or "") for word in exclusions):
                continue
            add(k, ox_tier, reviews[rid][0])

    changed = fallback = 0
    for k, cards in groups.items():
        if eligible[k]:
            year = str(-min(eligible[k])[1])
        elif k in structured:
            year = "年份待核"
            fallback += 1
        else:
            # Legacy records with no structured source information.
            continue
        for row in cards:
            if row[0] != year:
                changed += 1
                row[0] = year
    print(f"Review-year priority: {changed} card years changed; {fallback} identities without eligible primary evidence (年份待核)")


def main() -> None:
    base_data, awards, quotes = parse_awards_base(ROOT / "awards-base.txt")
    oxford = json.loads((ROOT / "oxford-compiled.json").read_text(encoding="utf-8"))
    extra = json.loads((ROOT / "extra-books.json").read_text(encoding="utf-8"))
    extra_awards_path = ROOT / "extra-awards.json"
    extra_awards = json.loads(extra_awards_path.read_text(encoding="utf-8")) if extra_awards_path.exists() else []
    pub_years = json.loads((ROOT / "pub-years.json").read_text(encoding="utf-8"))
    template = (ROOT / "site-template.html").read_text(encoding="utf-8")

    domains = parse_domains(template)
    extra_award_rows, award_tiers_map, pub_years_after_awards = build_extra_awards(
        extra_awards, awards, pub_years, domains
    )
    base_data = base_data + extra_award_rows

    ox_idx = len(awards)
    rev_idx = ox_idx + 1
    sym_idx = ox_idx + 2

    ox_rows = []
    for r in oxford["rows"]:
        r_copy = list(r)
        r_copy[1] = ox_idx
        ox_rows.append(r_copy)

    # Attach new review sources to existing Oxford cards without duplicating books.
    attachment_path = ROOT / "review-attachments.json"
    attachments = []
    if attachment_path.exists():
        from award_identity import key
        attachments = json.loads(attachment_path.read_text(encoding="utf-8"))
        pending = {key(a["title"], a["author"]): a["sources"] for a in attachments}
        for row in ox_rows:
            k = key(row[5], row[6])
            if k not in pending:
                continue
            links = []
            # Original Oxford references (including their role notes) remain in
            # row[12]/row[15] and are rendered by oxLinks. Do not duplicate them.
            for src in pending.pop(k):
                kind = 2 if src["kind"] == "研讨会" else 1
                links.append([kind, format_source_label(src["kind"], src["source"], src.get("relation", "")),
                              str(src["year"]), src["url"], get_source_tier(src["source"], set())])
            row.extend([None] * max(0, 15 - len(row)))
            row[14] = links
        if pending:
            raise ValueError("Unmatched Oxford review attachments: " + str(list(pending)))

    extra_rows, merged_pub_years = build_extra_rows(
        extra, pub_years_after_awards, domains, rev_idx=rev_idx, sym_idx=sym_idx
    )
    pushed_data = ox_rows + extra_rows
    assign_review_years(pushed_data, extra, attachments, oxford["reviews"], ox_idx, award_tiers_map.get(ox_idx, "T1"))
    from award_identity import compact_latest
    base_data, pushed_data, _identity_audit = compact_latest(base_data, pushed_data, awards, award_tiers_map, oxford["reviews"], ox_idx, extra, attachments)
    print(f"Deduplicated: {len(_identity_audit)} identities; {sum(x['rows']-1 for x in _identity_audit)} redundant display rows")
    for row in base_data + pushed_data:
        if len(row) > 16 and row[16] and row[5] not in merged_pub_years:
            for alias in row[16].get("aliases", []):
                if alias in merged_pub_years:
                    merged_pub_years[row[5]] = merged_pub_years[alias]
                    break
    rating_guide_html = build_rating_guide_html(awards, award_tiers_map, extra)
    award_tiers_list = [award_tiers_map.get(i, "T2") for i in range(ox_idx + 1)]

    def dump(obj) -> str:
        return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")

    html = (
        template
        .replace("__RATING_GUIDE__", rating_guide_html)
        .replace("__AWARD_TIERS__", dump(award_tiers_list))
        .replace("__BASE_DATA__", dump(base_data))
        .replace("__AWARDS__", dump(awards))
        .replace("__QUOTES__", dump(quotes))
        .replace("__REVIEWS__", dump(oxford["reviews"]))
        .replace("__PUSHED_DATA__", dump(pushed_data))
        .replace("__PUB_YEARS__", dump(merged_pub_years))
    )

    for token in (
        "__RATING_GUIDE__",
        "__AWARD_TIERS__",
        "__BASE_DATA__",
        "__AWARDS__",
        "__QUOTES__",
        "__REVIEWS__",
        "__PUSHED_DATA__",
        "__PUB_YEARS__",
    ):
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
        f"(award cards={len(base_data)}, non-award cards={len(pushed_data)})."
    )


if __name__ == "__main__":
    main()
