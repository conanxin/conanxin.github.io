"""Regression tests: restored projects, native themes, web fonts, 404 and sitemap."""
from pathlib import Path
import json
import re
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'scripts'))
from build_site import NATIVE_PROJECTS, classify, transform
from personalize_site import public_route, write_sitemap

PAGE = ('<!doctype html><html><head><title>T</title>'
        '<link rel="preconnect" href="https://fonts.gstatic.com">'
        '<link href="https://fonts.googleapis.com/css2?family=Inter" rel="stylesheet">'
        '<link rel="stylesheet" href="own.css"></head><body><main><h1>T</h1></main></body></html>')


class SiteOptimizationTests(unittest.TestCase):
    def test_catalog_projects_are_not_placeholders(self):
        for row in json.loads((REPO / 'projects/data.json').read_text(encoding='utf-8')):
            url = row['entry_url'].replace('./', '/projects/', 1) if row['entry_url'].startswith('./') else row['entry_url']
            if not url.startswith('/') or not url.endswith('/'):
                continue
            html = (REPO / url.strip('/') / 'index.html').read_text(encoding='utf-8')
            self.assertNotIn('RESTORED ENTRY', html, url)

    def test_native_projects_keep_palette_and_fonts(self):
        for slug in NATIVE_PROJECTS:
            path = f'projects/{slug}/index.html'
            self.assertEqual(classify(path), 'special')
            built, _ = transform(PAGE, path)
            self.assertIn('data-site-theme="project-native"', built)
            self.assertIn('fonts.googleapis.com', built)
            self.assertIn('id="site-main-start"', built)

    def test_unified_pages_drop_remote_fonts_only(self):
        built, _ = transform(PAGE, 'posts/x.html')
        self.assertNotIn('fonts.googleapis.com', built)
        self.assertNotIn('fonts.gstatic.com', built)
        self.assertIn('href="own.css"', built)

    def test_body_used_as_text_column_keeps_width_and_margins(self):
        with tempfile.TemporaryDirectory() as tmp:
            css = Path(tmp) / 'projects/x/own.css'
            css.parent.mkdir(parents=True)
            for rule, column in (('body{max-width:900px;margin:0 auto;padding:0 20px}', '900'),
                                 ('body{max-width:900px;padding:0}', None), ('p{max-width:900px;padding:9px}', None)):
                css.write_text(rule, encoding='utf-8')
                built, _ = transform(PAGE, 'projects/x/index.html', Path(tmp))
                self.assertEqual(f'data-site-column="{column}"' in built, column is not None, rule)
                self.assertEqual('data-site-column' in built, column is not None, rule)

    def test_header_and_footer_stay_out_of_a_body_laid_out_as_a_row(self):
        path = 'projects/automata-little-archivist/x/index.html'
        page = PAGE.replace('<main>', '<div id="ui"></div><main>')
        with tempfile.TemporaryDirectory() as tmp:
            css = Path(tmp) / path.replace('index.html', 'own.css')
            css.parent.mkdir(parents=True)
            for rule, app in (('html, body {height:100%}\nbody {display: flex; color:red}', True), ('body{display:block}', False),
                              ('body{display:flex;flex-direction:column}', False), ('main{display:flex}', False)):
                css.write_text(rule, encoding='utf-8')
                built, _ = transform(page, path, Path(tmp))
                self.assertEqual('data-site-layout="app"' in built, app, rule)
                if app:
                    order = [built.index(x) for x in ('class="site-app-screen"', '<header class="site-header"', 'class="site-app"',
                                                      'id="ui"', '</main>', 'class="site-footer"')]
                    self.assertEqual(order, sorted(order))
                    self.assertIn('</main></div></div><div class="site-footer">', built)
                else:
                    self.assertNotIn('site-app', built)

    def test_little_archivist_pages_use_the_app_layout(self):
        for version in range(1, 8):
            path = f'projects/automata-little-archivist/v0_{version}/index.html'
            built, _ = transform((REPO / path).read_text(encoding='utf-8'), path, REPO)
            self.assertIn('data-site-layout="app"', built, path)

    def test_cinema_without_site_navigation_always_offers_a_way_back(self):
        folder = REPO / 'projects/conan-ai-project-cinema/immersive'
        css = (folder / 'styles.css').read_text(encoding='utf-8')
        self.assertIn('body > :is(.site-header, .site-breadcrumb, .site-footer) { display: none; }', css)
        # The scroll layer fills the screen; the bar with the Back button has to stay above it to be clickable.
        top, story = (int(re.search(r'(?m)^\.' + name + r' \{[^}]*?z-index: (\d+)', css)[1]) for name in ('hud-top', 'scroll-story'))
        self.assertGreater(top, story)
        page = (folder / 'index.html').read_text(encoding='utf-8')
        entry, scenes = page.split('<div class="hud" id="hud">')
        for part in (entry[entry.index('id="entryOverlay"'):], scenes):
            self.assertRegex(part, r'<a href="\.\./" class="hud-back[^"]*"')
        self.assertIn('Back to Project Cinema', (folder / 'immersive.js').read_text(encoding='utf-8'))

    def test_cinema_cards_follow_the_scene(self):
        # A rewrite in June 2026 lost the lines that mark the current card; five of the six cards were never seen again.
        folder = REPO / 'projects/conan-ai-project-cinema/immersive'
        page, code, data = ((folder / name).read_text(encoding='utf-8') for name in ('index.html', 'immersive.js', 'scene-data.js'))
        update = code[code.index('ImmersiveApp.prototype._updateSceneControl = function'):]
        update = update[:update.index('ImmersiveApp.prototype.', 1)]
        self.assertRegex(update, r"querySelectorAll\('\.scroll-scene'\)\.forEach\(function \(card, i\) \{\s*card\.classList\.toggle\('is-active', i === cur\)")
        self.assertIn("document.addEventListener('keydown'", code, 'keys have to work without a click on the picture first')
        # Phones hide the cards, so the bars must say the same as the cards.
        cards = re.findall(r'<h2 class="ss-title">(.*?)</h2>\s*<p class="ss-sub">(.*?)</p>\s*<p class="ss-body">(.*?)</p>', page)
        scenes = re.findall(r"title: '(.*?)',\s*titleZh: '(.*?)',\s*description: '(.*?)'", data)
        self.assertEqual(len(cards), 6)
        self.assertEqual(cards, scenes)

    def test_404_exists_and_stays_out_of_directory(self):
        self.assertTrue((REPO / '404.html').is_file())
        self.assertFalse(public_route('404.html'))

    def test_sitemap_lists_public_pages_and_skips_noindex(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'posts').mkdir()
            (root / 'posts/a.html').write_text(PAGE, encoding='utf-8')
            (root / 'posts/b.html').write_text(PAGE.replace('<head>', '<head><meta name="robots" content="noindex">'), encoding='utf-8')
            write_sitemap(root, {'文章': [{'path': 'posts/a.html'}, {'path': 'posts/b.html'}]})
            xml = (root / 'sitemap.xml').read_text(encoding='utf-8')
        self.assertIn('/posts/a.html</loc>', xml)
        self.assertNotIn('/posts/b.html', xml)


if __name__ == '__main__':
    unittest.main()
