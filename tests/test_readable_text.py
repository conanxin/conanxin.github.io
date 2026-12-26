"""Text can be told from its background, and a page's own rules do not reach the shared header and footer."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_site import NATIVE_PODCASTS, NATIVE_PROJECTS, classify  # noqa: E402


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


class SharedHeader(unittest.TestCase):
    css = read('assets/site/design.css')

    def test_page_rules_stop_at_the_shared_parts(self):
        reset = self.css.index('{all:revert;box-sizing:border-box}')
        for rule in ('.site-skip{', '.site-header{', '.site-header__inner{', '.site-nav{', '.site-breadcrumb{', '.site-footer{'):
            self.assertGreater(self.css.index(rule), reset, rule)  # same weight, so the shared rules have to come later
        parts = re.findall(r'([^{}]+)\{all:revert;box-sizing:border-box\}', self.css)
        self.assertGreaterEqual(len(parts), 2)
        for name in ('.site-nav', '.site-brand', '.site-footer', '.site-brand small', '.site-footer a'):
            self.assertIn(name, ','.join(parts).replace('\n', '').split(','))
        # Pages also write nav a:not(:first-child){display:none}: the links need more weight than that.
        self.assertIn('.site-header .site-nav a{all:revert;', self.css)

    def test_no_page_with_its_own_colours_uses_the_shared_class_names(self):
        name = re.compile(r'class="[^"]*\bsite-(?:header|footer|nav|brand|breadcrumb)\b|\.site-(?:header|footer|nav|brand|breadcrumb)\b')
        roots = [ROOT / 'projects' / slug for slug in NATIVE_PROJECTS] + [ROOT / 'drafts' / slug for slug in NATIVE_PROJECTS] + [ROOT / 'podcast' / slug for slug in NATIVE_PODCASTS]
        for root in roots:
            for path in root.rglob('*'):
                if path.suffix not in ('.html', '.css') or {'reports', 'backups', 'work', 'source'} & set(path.parts) or 'immersive' in path.parts:
                    continue  # the immersive cinema page hides the shared header on purpose
                self.assertIsNone(name.search(path.read_text(encoding='utf-8', errors='replace')), path)

    def test_own_navigation_does_not_cover_the_shared_one(self):
        for path, rule in (('projects/one-page-gallery/the-odyssey/index.html', '.top{position:sticky'), ('projects/poincare-recurrence/styles.css', '.navbar {\n  position: sticky'),
                           ('projects/wwdc26-keynote/assets/css/style.css', '.sticky-nav {\n  position: sticky')):
            self.assertIn(rule, read(path))


class Colours(unittest.TestCase):
    def test_dark_designs_keep_their_colours(self):
        for path in ('projects/yang-fudong-fragrant-river/index.html', 'projects/one-page-gallery/the-odyssey/index.html', 'podcast/ep06-emotional-arena/characters.html',
                     'podcast/ep08-scumbag-reflection/chapters.html', 'drafts/how-to-ai-almost-anything-cn/index.html'):
            self.assertEqual(classify(path), 'special', path)
        for path in ('podcast/index.html', 'podcast/inside-notion/index.html', 'projects/research-skill-stack/index.html'):
            self.assertNotEqual(classify(path), 'special', path)

    def test_links_made_as_buttons_keep_their_text_colour(self):
        rule = re.search(r'body\.site-unified a:where\(:not\(([^)]*)\)\)\{color:', read('assets/site/design.css'))
        self.assertIsNotNone(rule)
        self.assertLessEqual({'.btn', '.btn-primary', '.primary-link', '.hero-cta', '.skip', '.skip-link'}, set(rule[1].split(',')))

    def test_podcast_pages_have_no_boxes_left_from_the_dark_theme(self):
        for slug in ('education-broligarchy', 'inside-notion', 'overtime-1999'):
            page = re.sub(r'(?m)^\s*--[\w-]+\s*:.*$', '', read(f'podcast/{slug}/index.html'))
            self.assertEqual(re.findall(r'#(?:0d1117|11161c|161b22|c9d1d9)\b', page), [], slug)

    def test_reading_list_and_lecture_notes_have_rules_of_their_own(self):
        css = read('projects/how-to-ai-almost-anything-cn/assets/css/styles.css')
        self.assertEqual(len(re.findall(r'(?m)^\.reading-title\s*\{', css)), 1)
        self.assertIn('.lecture-notes-section .reading-title {', css)

    def test_the_browser_check_stops_unreadable_text(self):
        check = read('scripts/verify_site_browser.py')
        self.assertIn('assert not unseen', check)
        self.assertIn('page.evaluate(UNSEEN)', check)


if __name__ == '__main__':
    unittest.main()
