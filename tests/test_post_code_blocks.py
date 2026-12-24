"""Published code blocks must equal the Markdown original, line for line."""
from html import unescape
from pathlib import Path
import re
import textwrap
import unittest

REPO = Path(__file__).resolve().parents[1]


def fences(text: str) -> list[str]:
    blocks, current, mark = [], None, ''
    for line in text.split('\n'):
        opening = re.match(r'^\s*(`{3,})', line)
        if current is None and opening:
            current, mark = [], opening[1]
        elif current is not None and re.match(rf'^\s*{mark}`*\s*$', line):
            blocks.append('\n'.join(current))
            current = None
        elif current is not None:
            current.append(line)
    return blocks


class PostCodeBlockTests(unittest.TestCase):
    def test_code_blocks_match_markdown_original(self):
        checked = 0
        for page in sorted((REPO / 'posts').glob('*.html')):
            source = next((p for p in (REPO / d / (page.stem + '.md') for d in ('research', 'articles')) if p.exists()), None)
            if source is None:
                continue
            originals = fences(source.read_text(encoding='utf-8'))
            published = re.findall(r'<pre\b[^>]*>([\s\S]*?)</pre>', page.read_text(encoding='utf-8'))
            if not published:
                continue
            self.assertEqual(len(published), len(originals), page.name)
            for index, (html, code) in enumerate(zip(published, originals)):
                shown = unescape(re.sub(r'</?code\b[^>]*>', '', html))
                self.assertEqual(shown, textwrap.dedent(code), f'{page.name} block {index}')
                checked += 1
        self.assertGreater(checked, 400)

    def test_subtitles_have_no_raw_markdown(self):
        for page in (REPO / 'posts').glob('*.html'):
            for text in re.findall(r'post-subtitle">([^<]*)<', page.read_text(encoding='utf-8')):
                self.assertNotRegex(unescape(text), r'\*\*|```', page.name)


    def test_tables_are_not_flattened_into_paragraphs(self):
        for page in (REPO / 'posts').glob('*.html'):
            self.assertNotRegex(page.read_text(encoding='utf-8'), r'<p>\s*\|[^<]*\|\s*:?-{2,}', page.name)


if __name__ == '__main__':
    unittest.main()
