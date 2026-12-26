"""Tables stay readable: no column with one character to the line, on phones and on wide screens."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHOW = ROOT / 'projects/shuge-exhibition-v1.0'
SCROLL = '<div class="site-table-scroll" role="region" aria-label="可横向滚动的数据表" tabindex="0"'


def read(path):
    return path.read_text(encoding='utf-8')


class TableColumns(unittest.TestCase):
    def test_column_heads_share_the_width(self):
        # `.meta-table th{width:30%}` is for a heading beside its value. With six column heads the first three took 90 %.
        css = read(SHOW / 'css/style.css')
        beside, above = css.index('.meta-table th {'), css.index('.meta-table thead th {')
        self.assertLess(beside, above)
        self.assertRegex(css[above:css.index('}', above)], r'width:\s*auto')

    def test_tables_drawn_by_scripts_can_scroll(self):
        # build_site.py puts the tables that stand in the page into a scroll box; it cannot see those a script draws.
        drawn = 0
        for page in sorted(SHOW.rglob('index.html')):
            for script in re.findall(r'<script\b[^>]*>(.*?)</script>', read(page), re.S):
                for table in re.finditer(r'<table\b[^>]*>\s*<thead>.*?</thead>', script, re.S):
                    if len(re.findall(r'<th[ >]', table[0])) < 3:
                        continue  # two columns fit a phone
                    drawn += 1
                    with self.subTest(page=page.relative_to(ROOT).as_posix(), table=table[0][:90]):
                        self.assertTrue(script[:table.start()].endswith(SCROLL + '>'))
        self.assertGreaterEqual(drawn, 11)

    def test_a_box_with_a_height_limit_scrolls_sideways_too(self):
        # A box with an overflow of its own is left alone by build_site.py, so it has to name the class itself.
        for room in (2, 3, 4):
            with self.subTest(room=room):
                self.assertRegex(read(SHOW / f'rooms/room{room}/index.html'), re.escape(SCROLL) + r' style="max-height:600px;overflow:auto;[^"]*">\s*<table')

    def test_words_and_codes_stay_whole_on_phones(self):
        phone = re.sub(r'\s+', '', read(ROOT / 'assets/site/design.css'))
        self.assertIn('.site-table-scroll:is(th,td){min-width:4.5em}', phone)
        self.assertIn('.site-table-scroll:is(th,td,code,.mono){overflow-wrap:break-word}', phone)

    def test_a_wide_table_does_not_widen_its_card(self):
        css = read(SHOW / 'css/style.css')
        for card in ('.article-card {', '.draft-card {'):
            start = css.index('\n' + card)
            self.assertIn('min-width: 0', css[start:css.index('}', start)], card)

    def test_the_browser_check_measures_every_page(self):
        check = read(ROOT / 'scripts/verify_site_browser.py')
        self.assertIn('crushed+=', check)
        self.assertIn("assert not crushed", check)


class CaseHeadings(unittest.TestCase):
    css = read(SHOW / 'css/reader.css')

    def test_the_number_does_not_cover_the_heading(self):
        rule = re.search(r'\.case-section \.section-num\{([^}]*)\}', self.css)[1]
        self.assertIn('position:static', rule)
        self.assertRegex(rule, r'background:(none|transparent)')

    def test_folded_parts_show_a_triangle_not_a_number(self):
        # `auto` is no list style: browsers take it for the name of a counter and print "0.".
        for sheet in [*SHOW.glob('css/*.css'), ROOT / 'assets/site/design.css']:
            self.assertNotRegex(read(sheet), r'list-style(-type)?:\s*auto', sheet.name)


if __name__ == '__main__':
    unittest.main()
