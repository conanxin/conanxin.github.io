"""Articles: a written summary, and lists and links as in the Markdown original."""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import unittest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'scripts'))
from content_index import MetaReader
from latest import CARD, with_excerpts

POSTS = [p for p in sorted((REPO / 'posts').glob('*.html')) if p.name != 'index.html']
SKIP = {'pre', 'code', 'script', 'style', 'head'}


class Reader(HTMLParser):
    """Visible text without code, and the number shown in front of each list item."""
    def __init__(self, markup):
        super().__init__(convert_charrefs=True)
        self.text, self.numbers, self.lists, self.skipped = [], [], [], 0
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skipped += 1
            self.text.append('`')
        elif tag in ('ol', 'ul'):
            self.lists.append(int(dict(attrs).get('start', 1)) if tag == 'ol' else None)
        elif tag == 'li' and self.lists and self.lists[-1] is not None:
            self.numbers.append(self.lists[-1])
            self.lists[-1] += 1
        if tag in ('p', 'li', 'br'):
            self.text.append('¶')

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skipped -= 1
        elif tag in ('ol', 'ul') and self.lists:
            self.lists.pop()

    def handle_data(self, data):
        if not self.skipped:
            self.text.append(data)


def original(page):
    """The Markdown an article was generated from; two articles were written as HTML and only share a name."""
    source = next((p for p in (REPO / 'articles' / f'{page.stem}.md', REPO / 'research' / f'{page.stem}.md') if p.is_file()), None)
    return source if source and 'cat ./article.md' in page.read_text(encoding='utf-8') else None


class SummaryTests(unittest.TestCase):
    def test_every_article_has_a_written_summary(self):
        cut = re.compile(r'(作者|来源|日期|时间|版本|状态|链接|GitHub|Stars)\s*[:：]|https?://|\.\.\.\s*$|…\s*$|\*\*|^\W*$')
        for page in POSTS:
            markup = page.read_text(encoding='utf-8')
            texts = [MetaReader(markup).meta.get('description', '')] + re.findall(r'class="post-subtitle">([^<]*)<', markup)
            for text in texts:
                self.assertNotRegex(text, cut, page.name)
                self.assertTrue(12 <= len(text.strip()) <= 160, f'{page.name}: {text}')

    def test_list_shows_a_summary_for_every_article(self):
        html = (REPO / 'posts/index.html').read_text(encoding='utf-8')
        shown = with_excerpts(html, lambda url: f'<{url}>')
        self.assertEqual(shown.count('class="post-excerpt"'), len(CARD.findall(html)))
        self.assertIn('<p class="post-excerpt">&lt;/posts/tool-shaped-objects.html&gt;</p>', shown)
        self.assertIn('观察一个被 AGI 狂热与身份焦虑同时驱动的群体', shown)  # a text written in the list stays
        self.assertEqual(with_excerpts(shown, lambda url: 'x'), shown)


class LayoutTests(unittest.TestCase):
    def test_no_markdown_marks_are_shown(self):
        for page in POSTS:
            text = ''.join(Reader(page.read_text(encoding='utf-8')).text)
            for mark in (r'\[\[[a-z0-9-]+\]\]', r'¶\s*\[[ xX]\] ', r'¶\s*[-*] \S', r'\*\*'):
                found = re.search(mark, text)
                self.assertIsNone(found, f'{page.name}: {found and text[found.start():found.start() + 60]!r}')

    def test_numbered_lists_count_as_in_the_original(self):
        # Items with details below them once started again at 1 each: 1. 1. 1. instead of 1. 2. 3.
        checked = 0
        for page in POSTS:
            source = original(page)
            if source is None:
                continue
            plain = re.sub(r'^[ \t]*(`{3,}|~{3,})[\s\S]*?^[ \t]*\1[ \t]*$', '', source.read_text(encoding='utf-8'), flags=re.M)
            wanted = [int(n) for n in re.findall(r'^[ >]*(\d+)\. ', plain, flags=re.M)]
            self.assertEqual(Reader(page.read_text(encoding='utf-8')).numbers, wanted, page.name)
            checked += len(wanted)
        self.assertGreater(checked, 500)

    def test_reading_notes_show_where_the_original_is(self):
        # The address stands in a terminal line that the site style hides.
        for page in POSTS:
            markup = page.read_text(encoding='utf-8')
            for url in re.findall(r'class="cmd-text">curl (https?://[^<]+)<', markup):
                self.assertNotIn('...', url, page.name)
                self.assertIn(f'<strong>原文</strong>：<a href="{url}">', markup, page.name)


if __name__ == '__main__':
    unittest.main()
