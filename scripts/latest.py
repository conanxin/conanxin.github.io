#!/usr/bin/env python3
"""Fill the homepage lists, post counts and feed.xml in the build output.

Single sources: posts/index.html (date, type, title of each article) and
projects/data.json. Publishing something new only needs its entry there.
The one-sentence summary in the article list and in the feed is the meta
description of the article itself.
Called by personalize_site.py; never edits the Git source.
"""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from html import escape, unescape
import json
from pathlib import Path
import re

SITE = 'https://conanxin.github.io'
HOME_POSTS, HOME_PROJECTS, FEED_ITEMS = 6, 4, 30
CARD = re.compile(r'<article class="post-item">[\s\S]*?class="post-date">\s*([\d-]{10})\s*<[\s\S]*?class="post-tag">\s*(\w+)\s*<'
                  r'[\s\S]*?<a href="(/posts/[^"]+)">([\s\S]*?)</a>[\s\S]*?</article>')


def read_posts(html: str) -> list[dict]:
    rows = [{'date': d, 'tag': tag, 'url': url, 'title': unescape(re.sub(r'<[^>]+>', '', title)).strip()}
            for d, tag, url, title in CARD.findall(html)]
    return sorted(rows, key=lambda r: r['date'], reverse=True)


def read_projects(catalog: list[dict]) -> list[dict]:
    rows = []
    for item in catalog:
        url = re.sub(r'^\./', '/projects/', item['entry_url'].replace(SITE, ''))
        if url.startswith('/') and re.fullmatch(r'\d{4}-\d\d-\d\d', item.get('updated', '')):
            rows.append({'date': item['updated'], 'url': url, 'title': item['title'],
                         'description': item.get('summary', ''), 'featured': bool(item.get('featured'))})
    return sorted(rows, key=lambda r: r['date'], reverse=True)


def home_rows(rows: list[dict]) -> str:
    return '\n'.join(
        f'<a class="home-row" href="{escape(r["url"], quote=True)}"><time datetime="{r["date"]}">{r["date"].replace("-", " · ")}</time>'
        f'<h3>{escape(r["title"])}</h3><span aria-hidden="true">↗</span></a>' for r in rows)


def fill(html: str, name: str, body: str) -> str:
    out, n = re.subn(rf'(<!-- {name}:start -->)[\s\S]*?(<!-- {name}:end -->)', lambda m: f'{m[1]}\n{body}\n{m[2]}', html)
    if n != 1:
        raise AssertionError(f'Homepage marker {name} must appear exactly once, found {n}')
    return out


def with_counts(html: str, posts: list[dict]) -> str:
    research = sum(p['tag'] in ('RESEARCH', '研究') for p in posts)  # the source, or the page with its Chinese labels
    essay = sum(p['tag'] in ('ESSAY', '随笔') for p in posts)
    for pattern, value in ((r'共 \d+ 篇', f'共 {len(posts)} 篇'), (r'研究 \d+ 篇', f'研究 {research} 篇'),
                           (r'随笔 \d+ 篇', f'随笔 {essay} 篇'), (r'(ls \./research/ \| wc -l → )\d+', rf'\g<1>{research}'),
                           (r'(ls \./articles/ \| wc -l → )\d+', rf'\g<1>{essay}')):
        html = re.sub(pattern, value, html)
    return html


def with_excerpts(html: str, describe) -> str:
    """Show each article's own description under its title; a row that already has a text keeps it."""
    def row(card: re.Match) -> str:
        text = '' if '<p' in card[0] else describe(card[3])
        return card[0].replace('</h3>', f'</h3>\n<p class="post-excerpt">{escape(text)}</p>', 1) if text else card[0]
    return CARD.sub(row, html)


def feed(rows: list[dict]) -> str:
    def stamp(date: str) -> str:
        return format_datetime(datetime.fromisoformat(date).replace(hour=12, tzinfo=timezone(timedelta(hours=8))))
    items = ''.join(
        f'    <item>\n      <title>{escape(r["title"])}</title>\n      <link>{SITE}{escape(r["url"])}</link>\n'
        f'      <guid isPermaLink="true">{SITE}{escape(r["url"])}</guid>\n      <pubDate>{stamp(r["date"])}</pubDate>\n'
        f'      <description>{escape(r["description"])}</description>\n    </item>\n' for r in rows)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n  <channel>\n'
            f'    <title>Conan Xin</title>\n    <link>{SITE}/</link>\n    <description>研究、田野与技术实践</description>\n'
            f'    <language>zh-CN</language>\n    <lastBuildDate>{stamp(rows[0]["date"])}</lastBuildDate>\n'
            f'    <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>\n{items}  </channel>\n</rss>\n')


def publish_latest(root: Path) -> dict:
    from content_index import MetaReader
    from personalize_site import normalize_text
    listing = root / 'posts/index.html'
    html = listing.read_text(encoding='utf-8')

    def describe(url: str) -> str:
        meta = MetaReader((root / url.lstrip('/')).read_text(encoding='utf-8')).meta
        return normalize_text(meta.get('description', '')).strip()

    posts = read_posts(html)
    projects = read_projects(json.loads((root / 'projects/data.json').read_text(encoding='utf-8')))
    listing.write_text(with_excerpts(with_counts(html, posts), describe), encoding='utf-8')
    home = root / 'index.html'
    page = fill(home.read_text(encoding='utf-8'), 'latest-posts', home_rows(posts[:HOME_POSTS]))
    page = fill(page, 'latest-projects', home_rows([p for p in projects if p['featured']][:HOME_PROJECTS]))
    home.write_text(page, encoding='utf-8')
    rows = sorted(posts + projects, key=lambda r: r['date'], reverse=True)[:FEED_ITEMS]
    for row in rows:
        if 'description' not in row:
            row['description'] = describe(row['url'])
    (root / 'feed.xml').write_text(feed(rows), encoding='utf-8')
    return {'posts': len(posts), 'projects': len(projects), 'feed_items': len(rows), 'newest': rows[0]['date']}
