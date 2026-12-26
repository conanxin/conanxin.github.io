"""The interface speaks Chinese: labels, buttons and filters, not titles, names or quotations."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_site import transform  # noqa: E402
from interface_zh import ARTVEE, chinese_interface, chinese_title  # noqa: E402

CHINESE = re.compile(r'[\u4e00-\u9fff]')


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


class ArticleLabels(unittest.TestCase):
    def test_labels_are_translated_and_the_text_is_not(self):
        page = ('<span class="meta-tag">RESEARCH</span><span class="meta-read">12 min read</span><span class="tag-label">TAGS:</span>'
                '<p>RESEARCH</p><td>5 min</td><code>ESSAY</code>')
        self.assertEqual(chinese_interface(page, 'posts/a.html'),
                         '<span class="meta-tag">研究</span><span class="meta-read">12 分钟</span><span class="tag-label">标签：</span>'
                         '<p>RESEARCH</p><td>5 min</td><code>ESSAY</code>')
        self.assertEqual(chinese_interface(page, 'projects/a/index.html'), page)

    def test_no_article_keeps_an_english_label(self):
        # A new article with a label that is not in the table fails here, not in front of a reader.
        for page in sorted((ROOT / 'posts').glob('*.html')):
            html = chinese_interface(page.read_text(encoding='utf-8'), f'posts/{page.name}')
            for text in re.findall(r'<span class="(?:meta-tag|meta-read|post-tag|tag-label)"[^>]*>([^<]+)<', html):
                self.assertRegex(text, CHINESE, page.name)


class Lists(unittest.TestCase):
    def test_article_groups_have_names_of_their_own(self):
        html, _ = transform(read('posts/index.html'), 'posts/index.html')
        labels = re.findall(r'<h2 class="site-section-label">([^<]+)</h2>', html)
        self.assertEqual(len(labels), len(set(labels)), labels)
        self.assertIn('研究', labels)
        self.assertIn('随笔', labels)

    def test_every_project_label_has_a_chinese_name(self):
        page = read('projects/index.html')
        names = json.loads(re.search(r'const LABELS = (\{.*?\n    \});', page, re.S)[1])
        for project in json.loads(read('projects/data.json')):
            for field in ('type', 'category', 'source_kind', 'status'):
                value = project.get(field) or ''
                if value and not CHINESE.search(value):
                    self.assertIn(value, names[field], f"{project['slug']}: {field}")

    def test_page_navigation_leaves_out_what_the_footer_has(self):
        html, _ = transform(read('posts/tool-shaped-objects.html'), 'posts/tool-shaped-objects.html')
        self.assertNotIn('本页相关导航', html)
        html, _ = transform(read('projects/personal-ai-leverage/index.html'), 'projects/personal-ai-leverage/index.html')
        nav = re.search(r'<nav class="site-local__links".*?</nav>', html, re.S)[0]
        self.assertEqual(re.findall(r'>([^<>]+)</a>', nav), ['概览', '理念', '开始使用'])


class Artvee(unittest.TestCase):
    pages = ('digest/index.html', 'digest/digest.html', 'digest/archive.html', 'demo/index.html')

    def published(self, name):
        path = f'projects/artvee-gallery-{name}'
        return chinese_interface(read(path), path)

    def test_labels_are_chinese_and_links_and_data_are_unchanged(self):
        for name in self.pages:
            before, after = read(f'projects/artvee-gallery-{name}'), self.published(name)
            for attribute in ('href', 'src', 'id', 'data-artists', 'data-categories', 'data-search', 'value'):
                find = re.compile(rf'\s{attribute}="([^"]*)"')
                self.assertEqual(find.findall(before), find.findall(after), (name, attribute))
            for word in ('Latest', 'Clear<', 'Filter by', 'picks', 'Browse', 'Release:', 'Prompt seed'):
                self.assertNotIn(word, after, name)

    def test_every_entry_is_in_use(self):
        text = ' '.join(' '.join(read(f'projects/artvee-gallery-{name}').split()) for name in self.pages)
        text = re.sub(r'\s*<[^>]*>\s*', '\n', text) + ' '.join(re.findall(r'(?:aria-label|placeholder)="([^"]*)"', text))
        self.assertEqual([key for key in ARTVEE if key not in text.replace('&amp;', '&')], [])

    def test_titles_in_the_site_directory(self):
        self.assertEqual(chinese_title('Artvee Daily Digest · Archive', 'projects/artvee-gallery-digest/archive.html'), 'Artvee 每日精选 · 存档')
        self.assertEqual(chinese_title('Tool Shaped Objects', 'posts/tool-shaped-objects.html'), 'Tool Shaped Objects')

    def test_archive_filter_and_jump(self):
        script = read('projects/artvee-gallery-digest/archive.js')
        # A day with several artists lists them as "A|B".
        self.assertIn('("|" + cardArtist + "|").indexOf("|" + artist + "|")', script)
        self.assertIn('("|" + cardCategory + "|").indexOf("|" + category + "|")', script)
        # The cards run from the oldest day to the newest.
        self.assertNotIn('document.querySelector(".day-card:not(.hidden)")', script)


if __name__ == '__main__':
    unittest.main()
