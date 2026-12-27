"""Text and shapes that a browser drops without an error: readers miss them and no log shows it."""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXHIBITION = 'projects/shuge-exhibition-v1.0/'
COLOURS = 'projects/pompidou-color-summit/'


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


class Placeholders(unittest.TestCase):
    def test_limits_stand_as_text(self):
        # [<Limitation: ...>] was taken for a tag: the reader saw [] in place of 24 stated limits.
        for path in sorted((ROOT / EXHIBITION).rglob('*.html')):
            self.assertNotRegex(path.read_text(encoding='utf-8'), re.compile('<limitation:', re.I), path)
        self.assertEqual(read(EXHIBITION + 'publications/water-classic-digital-life/index.html').count('[&lt;Limitation: '), 9)

    def test_text_from_the_data_is_escaped(self):
        self.assertIn("window.esc = function", read(EXHIBITION + 'js/main.js'))
        for page, value in (('export', 'inv'), ('export', 'v'), ('publications', 'inv.description'), ('publications', 'inv.rationale'),
                            ('review', 'w'), ('articles/hydrology-river-distribution', 'w'), ('articles/architecture-pillar-diameter', 'w'),
                            ('articles/cross-hydrology-architecture', 'w'), ('cases/case1', 'cit.citation_format'), ('cases/case4', 'cit.format'),
                            ('cases/case5', 'cit.citation_id_format')):
            self.assertIn(f"' + esc({value}) + '", read(f'{EXHIBITION}{page}/index.html'), page)

    def test_a_list_of_records_is_not_printed_as_object(self):
        for page in ('articles', 'drafts', 'research-writing'):
            self.assertIn('.map(q => q.rq_id)', read(f'{EXHIBITION}{page}/index.html'), page)

    def test_the_browser_check_looks_for_both(self):
        measure = read('scripts/page_measures.py')
        self.assertIn('HTMLUnknownElement', measure)
        self.assertIn("n.data.includes('[object Object]')", measure)
        self.assertIn('page.evaluate(RENDERED)', read('scripts/verify_site_browser.py'))


class ColourExhibition(unittest.TestCase):
    def test_no_script_line_ends_inside_an_address(self):
        # Removing "// comments" cut xmlns="http://www.w3.org/2000/svg"> after "http:", and 86 cards lost their picture.
        files = subprocess.run(['git', 'ls-files', '*.js', '*.mjs', '*.css', '*.html'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split('\n')
        cut = re.compile(r'["\'(=]https?:[ \t]*$', re.M)
        self.assertEqual([name for name in files if name and (ROOT / name).is_file() and cut.search((ROOT / name).read_text(encoding='utf-8', errors='replace'))], [])

    def test_every_tag_has_a_chinese_name(self):
        script, works = read(COLOURS + 'script.js'), json.loads(read(COLOURS + 'data/exhibits.json'))['confirmed_site_guide_photo']
        for constant, field in (('MOOD_NAMES', 'mood_tags'), ('ROUTE_NAMES', 'route_tags')):
            names = dict(re.findall(r"(\w+): '([^']+)'", script.split(f'const {constant} = {{')[1].split('};')[0]))
            for tag in {tag for work in works for tag in work.get(field, [])}:
                self.assertRegex(names.get(tag, ''), '[\u4e00-\u9fff]', (field, tag))

    def test_a_random_route_ends_with_the_next_filter(self):
        script = read(COLOURS + 'script.js')
        self.assertEqual(script.count('window._randomRouteIds = null;'), 5)  # search, area, route, quick view, clear


if __name__ == '__main__':
    unittest.main()
