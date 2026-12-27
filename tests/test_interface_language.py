"""The interface speaks Chinese: labels, buttons and filters, not titles, names or quotations."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_site import transform  # noqa: E402
from interface_zh import ARTVEE, EXHIBITION, chinese_interface, chinese_title, exhibition, label  # noqa: E402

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
        # The latest day is found by its date: the page lists the oldest day first and even calls it latest-day.
        self.assertNotIn('document.querySelector(".day-card:not(.hidden)")', script)
        self.assertIn('if (date > day) { day = date; latest = shown[i]; }', script)
        page = read('projects/artvee-gallery-digest/archive.html')
        cards = re.findall(r'<section class="day-card"[^>]*>', page)
        self.assertGreater(len(cards), 20)
        for card in cards:
            self.assertRegex(card, r'data-search="\d{4}-\d\d-\d\d ')


class Exhibition(unittest.TestCase):
    """The browser and the build use one table, which stands in the exhibition's own js/main.js."""

    def test_the_table_has_no_doubles_and_every_name_is_chinese(self):
        def unique(pairs):
            keys = [key for key, _ in pairs]
            self.assertEqual([key for key in set(keys) if keys.count(key) > 1], [])
            return dict(pairs)
        names = json.loads(read(EXHIBITION + 'js/main.js').split('/* names:start */')[1].split('/* names:end */')[0], object_pairs_hook=unique)
        for part in ('labels', 'keys', 'heads'):
            self.assertEqual([key for key, name in names[part].items() if not re.search(r'[\u4e00-\u9fff（）]', name)], [], part)
        for source, name in names['patterns']:
            self.assertEqual(set(re.findall(r'\$(\d)', name)), {str(i + 1) for i in range(re.compile(source).groups)}, source)

    def test_labels_change_and_codes_do_not(self):
        table, heads, patterns = exhibition()
        for before, after in (('DRAFT', '草稿'), ('title_zh:', '中文标题：'), ('Sections:5', '章节：5'), ('rq_id', 'rq_id'),
                              ('SHUGE:p124575:1', 'SHUGE:p124575:1'), ('River Distribution in 水经注', 'River Distribution in 水经注')):
            self.assertEqual(label(before, table, patterns), after)
        page = '<th>Status</th><td>Status</td><code>DRAFT</code><td>DRAFT</td><a href="DRAFT">rq_id</a>'
        self.assertEqual(chinese_interface(page, EXHIBITION + 'a/index.html'),
                         '<th>状态</th><td>状态</td><code>DRAFT</code><td>草稿</td><a href="DRAFT">rq_id</a>')
        self.assertEqual(chinese_title('Research Articles · 书格数字人文研究平台', EXHIBITION + 'articles/index.html'), '研究文章 · 书格数字人文研究平台')

    def test_links_ids_code_and_scripts_are_unchanged(self):
        for path in sorted((ROOT / EXHIBITION).rglob('*.html')):
            before = path.read_text(encoding='utf-8')
            after = chinese_interface(before, path.relative_to(ROOT).as_posix())
            for find in (r'\s(?:href|src|id|class|value|data-[\w-]+)="[^"]*"', r'(?s)<(?:code|pre|script|style)\b.*?</(?:code|pre|script|style)>'):
                self.assertEqual(re.findall(find, before), re.findall(find, after), path)

    def test_the_english_line_of_a_bilingual_entry_stays_english(self):
        table, _, patterns = exhibition()

        def check(value, name):
            if isinstance(value, dict):
                for key, text in value.items():
                    chinese = value.get(key[:-3] + '_zh')
                    # section_label_en is not printed; where both lines are the same English, the page prints one of them
                    if key.endswith('_en') and key != 'section_label_en' and isinstance(text, str) and text != chinese:
                        self.assertEqual(label(text, table, patterns), text, (name, key))
                    check(text, name)
            elif isinstance(value, list):
                for item in value:
                    check(item, name)
        for path in sorted((ROOT / EXHIBITION / 'data').glob('*.json')):
            check(json.loads(path.read_text(encoding='utf-8')), path.name)


if __name__ == '__main__':
    unittest.main()
