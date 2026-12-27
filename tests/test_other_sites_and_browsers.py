"""Pages show at once, without waiting for another site, and work in Firefox and Safari as they do in Chromium.

Until 2026-12-27, 26 pages and style sheets took their fonts from Google and stayed blank until Google answered."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'scripts'))
from build_site import WEB_FONT_IMPORT, WEB_FONT_LINK, build, is_publishable, transform

GOOGLE = 'https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;500&display=swap'
PAGE = ('<!doctype html><html><head><title>T</title><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        f'<link href="{GOOGLE}" rel="stylesheet"><link rel="stylesheet" href="own.css">'
        f"<style>@import url('{GOOGLE}');\n@import url(own2.css);\nbody{{color:#222}}</style></head>"
        '<body><main><h1>T</h1><p>@import</p></main></body></html>')
OUTSIDE = r'(?:https?:)?//'


class OtherSites(unittest.TestCase):
    def test_no_kind_of_page_keeps_fonts_of_google(self):
        for path in ('posts/x.html', 'projects/pompidou-color-summit/index.html', 'podcast/ep06-emotional-arena/index.html',
                     'projects/wbw-spacex-mars-cn/index.html'):
            built, record = transform(PAGE, path)
            self.assertEqual(record['status'], 'themed')
            self.assertNotRegex(built, r'fonts\.(googleapis|gstatic)', path)
            for own in ('href="own.css"', '@import url(own2.css);', 'body{color:#222}', '<p>@import</p>'):
                self.assertIn(own, built, path)

    def test_every_way_to_write_the_import(self):
        for text in (f"@import url('{GOOGLE}');", f'@import url("{GOOGLE}") screen;', f'@import url({GOOGLE});',
                     f"@import '{GOOGLE}';", f"@import url('{GOOGLE.replace('https:', '')}');"):
            self.assertEqual(WEB_FONT_IMPORT.sub('', text + 'p{color:red}'), 'p{color:red}', text)
        for text in ("@import url('own.css');", '@import "theme/base.css" print;'):
            self.assertEqual(WEB_FONT_IMPORT.sub('', text), text)

    def test_style_sheets_lose_the_import_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'projects/x').mkdir(parents=True)
            (root / 'projects/x/index.html').write_text(PAGE, encoding='utf-8')
            (root / 'projects/x/own.css').write_text(f"/* 说明 */\n@import url('{GOOGLE}');\n:root{{--a:1}}\n", encoding='utf-8')
            (root / 'projects/x/plain.css').write_bytes(b'\xef\xbb\xbfp{color:red}\r\n')
            build(root, root / 'out')
            self.assertEqual((root / 'out/projects/x/own.css').read_text(encoding='utf-8'), '/* 说明 */\n:root{--a:1}\n')
            self.assertEqual((root / 'out/projects/x/plain.css').read_bytes(), b'\xef\xbb\xbfp{color:red}\r\n')

    def test_published_files_need_no_style_script_or_font_of_another_site(self):
        listed = subprocess.check_output(['git', 'ls-files', '-z'], cwd=REPO).decode().split('\0')
        for name in listed:
            if not name.endswith(('.html', '.css')) or not is_publishable(name) or not (REPO / name).is_file():
                continue
            text = WEB_FONT_IMPORT.sub('', (REPO / name).read_text(encoding='utf-8'))
            tags = [t for t in re.findall(r'<(?:link|script)\b[^>]*>', text, re.I) if not WEB_FONT_LINK.search(t)]
            needs = [t for t in tags if re.search(rf'\ssrc=["\']?{OUTSIDE}', t)
                     or 'stylesheet' in t and re.search(rf'\shref=["\']?{OUTSIDE}', t)]
            self.assertEqual(needs, [], name)
            if name.endswith('.css'):
                self.assertNotRegex(text, rf'@import\s+(?:url\()?\s*["\']?{OUTSIDE}|src:[^;}}]*url\(\s*["\']?{OUTSIDE}', name)


class OtherBrowsers(unittest.TestCase):
    def test_pull_requests_are_tried_in_firefox_and_safari(self):
        flow = (REPO / '.github/workflows/pages.yml').read_text(encoding='utf-8')
        job = flow[flow.index('  other-browsers:'):flow.index('  deploy:')]
        self.assertIn('browser: [firefox, webkit]', job)
        self.assertIn('verify_other_browsers.py .site-build ${{ matrix.browser }}', job)

    def test_columns_that_firefox_and_safari_draw_otherwise(self):
        def css(name):
            return (REPO / name).read_text(encoding='utf-8')
        self.assertRegex(css('projects/internet-builder-archive/styles.css'),
                         r'input\[type="text"\] \{\s*flex: 1;\s*min-width: 0;')
        self.assertIn('.sources-grid>*{min-width:0;', css('projects/pompidou-color-summit/styles.css'))
        self.assertIn('.evidence-table :is(th:nth-child(2), .level-name) { min-width: 6em; }', css('projects/uap-files/style.css'))


if __name__ == '__main__':
    unittest.main()
