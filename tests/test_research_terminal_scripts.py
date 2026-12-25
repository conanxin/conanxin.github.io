"""The Research Terminal pages take a password and hold tokens, so they may run only scripts served from this site."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import unittest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'scripts'))
from build_site import transform

LIBRARY = '/research-terminal/vendor/supabase-js-2.120.1.js'
# SHA-256 of dist/umd/supabase.js in the npm package @supabase/supabase-js 2.120.1
LIBRARY_SHA256 = 'cd6b2c20154d569a06b18f3e73493db0e2d59b2ae44dd8317a046a8613ca5246'
CONSENT = 'research-terminal/oauth/consent/index.html'
IMPORTED = re.compile(r'''\bimport\b[^'"`;]*['"`]([^'"`]+)''')


class Scripts(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.files, self.inline, self.maps, self._open = [], [], 0, False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag != 'script':
            return
        attrs = dict(attrs)
        self.maps += attrs.get('type') == 'importmap'
        self._open = not attrs.get('src')
        if attrs.get('src'):
            self.files.append(attrs['src'])
        else:
            self.inline.append('')

    def handle_data(self, data):
        if self._open:
            self.inline[-1] += data

    def handle_endtag(self, tag):
        if tag == 'script':
            self._open = False


def outside_scripts(html):
    """Addresses of scripts that the page would load from another site."""
    page = Scripts(html)
    found = page.files + [address for code in page.inline for address in IMPORTED.findall(code)]
    found = [address for address in found if not re.match(r'/(?!/)|\.\.?/', address)]
    return found + ['importmap'] * page.maps


class ResearchTerminalScriptTests(unittest.TestCase):
    def pages(self):
        for file in sorted((REPO / 'research-terminal').rglob('*.html')):
            path = file.relative_to(REPO).as_posix()
            yield path, file.read_text(encoding='utf-8')

    def test_outside_scripts_are_recognised(self):
        for html in ("<script type=module>import { a } from 'https://esm.sh/x@2';</script>",
                     '<script>import("https://esm.sh/x")</script>', "<script type=module>import 'supabase'</script>",
                     '<script src="https://cdn.example/x.js"></script>', '<script src="//cdn.example/x.js"></script>',
                     '<script type="importmap">{"imports":{"x":"https://esm.sh/x"}}</script>'):
            self.assertTrue(outside_scripts(html), html)
        for html in ('<script src="/a.js"></script>', "<script type=module>import x from './x.js'</script>",
                     '<script>const important = "https://example.org"</script>'):
            self.assertEqual(outside_scripts(html), [], html)

    def test_pages_run_only_scripts_from_this_site(self):
        checked = 0
        for path, source in self.pages():
            for stage, html in (('source', source), ('built', transform(source, path)[0])):
                with self.subTest(path=path, stage=stage):
                    self.assertEqual(outside_scripts(html), [], '登录与令牌页面只能加载本站脚本')
                    for address in Scripts(html).files:
                        self.assertTrue((REPO / address.lstrip('/')).is_file(), address)
            checked += 1
        self.assertGreaterEqual(checked, 3)

    def test_sign_in_library_is_the_published_file(self):
        # Git on Windows may check the file out with CRLF line endings; the npm file has none.
        library = (REPO / LIBRARY.lstrip('/')).read_bytes().replace(b'\r\n', b'\n')
        self.assertEqual(sha256(library).hexdigest(), LIBRARY_SHA256)
        self.assertIn(LIBRARY, Scripts((REPO / CONSENT).read_text(encoding='utf-8')).files)


if __name__ == '__main__':
    unittest.main()
