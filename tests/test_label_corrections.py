"""Six labels corrected on 2026-12-27, approved by the owner.

The data of the SHUGE exhibition is frozen (docs/STAGE2F_PRIMARY_CATALOG_AUDIT.md). A correction goes into a file of
its own, and the pages show the right name together with what the frozen record says."""
import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHUGE = ROOT / 'projects/shuge-exhibition-v1.0'
COLOURS = ROOT / 'projects/pompidou-color-summit'
FROZEN = {
    'bibliography.json': '1829b1eee02ecd25ad93584f8ef37920b11eadf6c1c568231840ba8858c2b34c',
    'institution_roles_v1.0.json': '4e6b58a83534d18c763f236cf3644feaed641c939835a1069c0ffcc5de438256',
}


def data(path):
    return json.loads(path.read_text(encoding='utf-8'))


def page(path):
    return (SHUGE / path / 'index.html').read_text(encoding='utf-8')


class ExhibitionLabels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fix = data(SHUGE / 'data/label_corrections.json')
        cls.record = data(SHUGE / 'data/bibliography.json')

    def test_frozen_files_are_unchanged(self):
        for name, digest in FROZEN.items():
            self.assertEqual(hashlib.sha256((SHUGE / 'data' / name).read_bytes()).hexdigest(), digest, name)

    def test_every_record_has_its_correction(self):
        self.assertEqual({w['work_id'] for w in self.record['works']}, set(self.fix['works']))
        self.assertEqual({i['institution_id'] for i in self.record['institutions']}, set(self.fix['institutions']))
        self.assertEqual(self.fix['institutions']['inst-shuge']['kind'], '来源平台')

    def test_works_agree_with_the_source_check(self):
        rows = data(ROOT / 'projects/site-design-lab/shuge-source-crosswalk/crosswalk.json')['rows']
        for row in rows:
            right, checked = self.fix['works'][row['work_id']], row['archived_post_record']
            self.assertEqual(right['name'], f'《{checked["title"]}》')
            self.assertEqual(right['kind'] + '代', checked['era'])
            self.assertIn(checked['shuge_url'], right['evidence'])
            year = re.search(r'\d{4}', checked['edition_description']).group()
            self.assertIn(year, right['edition'])

    def test_archives_and_library_are_not_mixed_up(self):
        fault, = self.fix['audit_files']
        entry, = [i for i in data(SHUGE / fault['file'])['institution_roles'] if i['institution_id'] == fault['institution_id']]
        self.assertEqual(entry[fault['field']], fault['recorded'])
        self.assertEqual(fault['corrected'], 'National Archives of Japan')
        linking = [p for p in SHUGE.rglob('*.html') if re.search(r'href="[^"]*institution_roles_v1\.0\.json"', p.read_text(encoding='utf-8'))]
        self.assertGreaterEqual(len(linking), 4)
        for path in linking:
            self.assertIn('应为 National Archives of Japan', path.read_text(encoding='utf-8'), str(path.relative_to(ROOT)))

    def test_pages_say_what_was_corrected(self):
        articles = [f'articles/{name}' for name in ('hydrology-river-distribution', 'architecture-pillar-diameter', 'cross-hydrology-architecture')]
        paper = 'publications/water-classic-digital-life'
        for path in ('bibliography', *articles, paper, paper + '/evidence'):
            text = page(path)
            for part in ('更正（2026-12-27）', 'P168491 是《园冶》，属明代，不是《水经注》', 'P211203 是《天工开物》，属明代，不是宋代', '来源平台，不是出版社',
                         'data/label_corrections.json', '/projects/site-design-lab/shuge-source-crosswalk/'):
                self.assertIn(part, text, path)
        for path in articles:  # the list of sources is drawn from the frozen record and the correction together
            self.assertIn('correctedLabel(fix.works[w.work_id], w.title_zh', page(path))
            self.assertIn('correctedLabel(fix.institutions[i.institution_id], i.name_zh', page(path))
        self.assertIn('原始记录：${w.title_zh}（${w.dynasty}）', page('bibliography'))
        self.assertIn('data-dynasty="${right.dynasty}"', page('bibliography'))

    def test_export_examples_warn_about_the_publisher(self):
        self.assertIn('书海出版社', (SHUGE / 'data/export_specs.json').read_text(encoding='utf-8'))
        self.assertRegex(page('export'), r'更正（2026-12-27）：[^<]*“书海出版社”[^<]*应为“书格”[^<]*不是出版社')

    def test_papers_on_the_water_classic_name_their_sources(self):
        cited = {c['work_id'] for c in self.record['citations']}
        names = [self.fix['works'][work]['name'] for work in cited]
        self.assertNotIn('《水经注》', names)
        for path in ('articles/hydrology-river-distribution', 'publications/water-classic-digital-life', 'publications/water-classic-digital-life/evidence'):
            notice = re.search(r'更正（2026-12-27）.*?</p>', page(path)).group()
            self.assertIn(f'{len(self.record["citations"])} 条引文', notice)
            self.assertIn('没有一条出自《水经注》', notice)
            for name in names:
                self.assertIn(name, notice)


class ColourExhibitionLabels(unittest.TestCase):
    def test_chinese_tag_matches_the_sixteen_artists_of_the_route(self):
        shown = data(COLOURS / 'data/exhibits.json')
        route, = [r['artists'] for r in shown['viewing_routes'] if r['id'] == 'route-china']
        tagged = {w['artist'] for w in shown['confirmed_site_guide_photo'] if 'chinese_response' in w['route_tags']}
        self.assertEqual(len(route), 16)
        self.assertEqual(tagged, set(route))

    def test_page_loads_the_same_data(self):
        text = (COLOURS / 'data.js').read_text(encoding='utf-8')
        embedded, _ = json.JSONDecoder().raw_decode(text, text.index('{'))
        self.assertEqual(embedded, data(COLOURS / 'data/exhibits.json'))
        self.assertIn('更正（2026-12-27）', (COLOURS / 'index.html').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
