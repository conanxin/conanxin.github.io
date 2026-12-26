"""Chinese interface labels, put in during the build.

Article templates and the daily Artvee refresh write fixed English labels (RESEARCH, 5 min, Latest Digest). They are
replaced in the published copy, so a new article or the next refresh cannot bring them back. Only a text or an
attribute that equals an entry as a whole is replaced: titles, names, prose, data and code stay as they are.

The exhibition keeps its table in its own js/main.js, because most of its text is drawn in the browser."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from html import escape, unescape
from pathlib import Path

ARTICLE = {
    'RESEARCH': '研究', 'ESSAY': '随笔', 'FUTURE': '未来', 'ENGINEERING': '工程', 'LOCAL-AI': '本地 AI', 'WRITING': '写作',
    'TAGS:': '标签：',
}
ARTICLE_LABEL = re.compile(r'(<span class="(?:meta-tag|meta-read|post-tag|tag-label)"[^>]*>)([^<]*)(</span>)')
MINUTES = [(re.compile(r'(\d+) min(?: read)?'), r'\1 分钟')]

ARTVEE_CATEGORIES = {'posters-design': '海报设计', 'japanese-prints': '日本版画', 'book-illustrations': '书籍插画', 'botanical-charts': '植物图谱'}
ARTVEE = {
    **ARTVEE_CATEGORIES,
    # every page
    'Open-source repository': '开源仓库', 'Release:': '版本：', 'Artists:': '画家：', 'diverse': '多样化',
    # the page of the day
    'Artvee Daily Digest': 'Artvee 每日精选',
    'A lightweight daily inspiration page generated from a local Artvee Gallery workflow. Source data is public-domain (artvee.com). '
    'Each day selects 1–5 works with artist diversity and near-duplicate awareness.':
        '每天从本机的 Artvee Gallery 里选出 1–5 件作品，用来找灵感。图片来自公有领域图库 artvee.com，尽量选不同的画家，并避开几乎相同的图。',
    'Latest digest:': '最新一期：', 'Selected count:': '作品数：', 'Categories:': '分类：', 'Strategy:': '挑选方式：', '30-day entries:': '30 天内的记录：',
    'View HTML version of the latest digest': '查看最新一期', 'View Markdown source of the latest digest': '查看最新一期的 Markdown 原文',
    'Digest index (data/digests.json)': '各期索引（data/digests.json）', 'Browse the 30-day digest archive': '浏览 30 天存档', '(': '（', 'days)': '天）',
    'Browse the public Artvee Gallery demo': '浏览公开的 Artvee 图库', '(curated thumbnail subset)': '（精选缩略图）',
    'Public-domain source:': '公有领域来源：',
    '. This bundle contains only thumbnails (no full original assets, no per-artwork metadata, no local paths).': '。这里只有缩略图，不含原图、单件作品的元数据和本机路径。',
    'Prompt seed': '提示词',
    # the 30-day archive
    'Artvee Daily Digest · Archive': 'Artvee 每日精选 · 存档', 'Artvee Daily Digest · 30-day Archive': 'Artvee 每日精选 · 30 天存档',
    "Every day's picks, surfaced as browsable cards. Filter by artist or category, or search by title fragment. "
    'The history is regenerated daily from the local-first Artvee Gallery pipeline; this page is read-only.':
        '每天选出的作品，按日期排成卡片。可以按画家、分类筛选，也可以搜索标题。记录由本机的 Artvee Gallery 流程每天生成，这个页面只供浏览。',
    'Archive navigation': '存档导航', 'Archive summary': '存档概况', 'Archive filters': '存档筛选',
    '📄 Latest Digest': '📄 最新一期', '🎨 Gallery Demo': '🎨 图库', 'Archive': '存档',
    'Window:': '范围：', 'Entries available:': '已有记录：',
    '(out of a 30-day window). The archive will fill up as more daily digests run.': '（最多保留 30 天）。每天生成新的精选后，这里会逐渐补满。',
    'Total days:': '天数：', 'Total picks:': '作品数：', 'Unique artists:': '画家数：', 'Available range:': '日期范围：', 'Top categories:': '主要分类：',
    'Artist:': '画家：', 'Category:': '分类：', 'Search:': '搜索：', 'All': '全部', 'title / artist fragment': '标题或画家的一部分',
    'Clear': '清除', '↑ Jump to latest': '↑ 跳到最新一天', 'No archive entries match the current filters.': '没有符合条件的记录。',
    'Back to the latest digest': '返回最新一期',
    # the gallery
    'Artvee Library': 'Artvee 图库', 'Artvee Gallery · Public Demo · 数据来自 artvee.com 公共领域艺术作品库': '公开演示 · 作品来自 artvee.com 公有领域图库',
    'About this demo': '关于这个演示', 'Artvee Gallery Demo': '关于这个图库', 'v': '版本 ', '· Last updated:': '· 更新于',
    'Records:': '收录：', 'public demo records ·': '件公开作品 ·', 'Source archive:': '本机图库：',
    '1306 in local-first archive (not fully published)': '1306 件（没有全部公开）', 'Links:': '链接：', 'Daily Digest': '每日精选',
    'GitHub repo': 'GitHub 仓库', 'v0.2.0 release': 'v0.2.0 发布说明', '搜索 title / artist / category / source_url…': '搜索标题、画家、分类或来源网址…',
}
ARTVEE_PATTERNS = [
    (re.compile(r'(\d+) picks?'), r'\1 件'), (re.compile(r'(\d+) days?'), r'\1 天'),
    (re.compile(r'History entries currently available: (\d+)'), r'目前有 \1 天的记录'),
    (re.compile(r'Artvee Daily Digest — (.+)'), r'Artvee 每日精选 — \1'), (re.compile(r'策略：diverse'), '策略：多样化'),
    (re.compile(r'(\d+) in local-first archive \(not fully published\)'), r'\1 件（没有全部公开）'),
    (re.compile(r'dominant palette: (.+)'), r'主色：\1'), (re.compile(r'cluster #cluster-(\d+)'), r'近似图组 \1'),
    *((re.compile(rf'((?:.*[：\s])?){slug}((?: ·|\().*)?'), rf'\g<1>{name}\g<2>') for slug, name in ARTVEE_CATEGORIES.items()),
    (re.compile(r'(?:\d+\. )?[^\s/]*_[^\s/]*'), lambda m: m[0].replace('_', ' ')),  # Edward_Penfield
]
ARTVEE_PATHS = ('projects/artvee-gallery-digest/', 'projects/artvee-gallery-demo/')

EXHIBITION = 'projects/shuge-exhibition-v1.0/'

KEEP = re.compile(r'<(script|style|pre|code)\b.*?</\1\s*>|<!--.*?-->', re.S | re.I)
TEXT = re.compile(r'(?:(?<=>)|\A)[^<>]+(?=<|\Z)')
HEAD = re.compile(r'(<th\b[^>]*>)(.*?)(</th>)', re.S)
TITLE = re.compile(r'(<title>)([^<]*)(</title>)')
ATTRIBUTE = re.compile(r'\b(aria-label|placeholder)="([^"]*)"')


@lru_cache
def exhibition() -> tuple[dict, dict, list]:
    script = (Path(__file__).resolve().parents[1] / EXHIBITION / 'js/main.js').read_text(encoding='utf-8')
    names = json.loads(script.split('/* names:start */')[1].split('/* names:end */')[0])
    keys = {mark + key + ':': mark + name + '：' for key, name in names['keys'].items() for mark in ('', '· ')}
    patterns = [(re.compile(source, re.A), re.sub(r'\$(\d)', r'\\\1', to)) for source, to in names['patterns']]
    return {**keys, **names['labels']}, names['heads'], patterns


def label(value: str, table: dict, patterns=(), fold=False) -> str:
    """The Chinese label for a whole text, or the text itself."""
    key = ' '.join(unescape(value).split())
    new = table.get(key.lower() if fold else key)
    if new is None:
        new = next((to(m) if callable(to) else m.expand(to) for pattern, to in patterns if (m := pattern.fullmatch(key))), None)
    return value if new is None else value.replace(value.strip(), escape(new, quote=False), 1)


def _labels(html: str, table: dict, patterns, heads: dict | None = None) -> str:
    def change(part: str) -> str:
        if heads:
            part = HEAD.sub(lambda th: th[1] + TEXT.sub(lambda m: label(m[0], heads, (), fold=True), th[2]) + th[3], part)
        part = TEXT.sub(lambda m: label(m[0], table, patterns), part)
        return ATTRIBUTE.sub(lambda m: f'{m[1]}="{escape(label(m[2], table, patterns))}"', part)
    out, end = [], 0
    for block in KEEP.finditer(html):
        out += [change(html[end:block.start()]), block[0]]
        end = block.end()
    return ''.join(out) + change(html[end:])


def chinese_interface(html: str, path: str) -> str:
    if path.startswith('posts/'):
        return ARTICLE_LABEL.sub(lambda m: m[1] + label(m[2], ARTICLE, MINUTES) + m[3], html)
    if path.startswith(ARTVEE_PATHS):
        return _labels(html, ARTVEE, ARTVEE_PATTERNS)
    if path.startswith(EXHIBITION):
        table, heads, patterns = exhibition()
        html = TITLE.sub(lambda m: m[1] + chinese_title(m[2], path) + m[3], html)
        return _labels(html, table, patterns, heads)
    return html


def chinese_title(title: str, path: str) -> str:
    if path.startswith(ARTVEE_PATHS):
        return label(title, ARTVEE, ARTVEE_PATTERNS)
    if path.startswith(EXHIBITION):  # Research Articles · 书格数字人文研究平台
        return ''.join(part if i % 2 else label(part, exhibition()[0]) for i, part in enumerate(re.split(r'( ?[·｜|] ?)', title)))
    return title
