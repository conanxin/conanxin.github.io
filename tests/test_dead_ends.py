"""Links that lead nowhere, and page heads cut short by a quotation mark."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'scripts'))
from build_site import is_publishable
from check_links import DRAWN, check, values


class LinkCheckTests(unittest.TestCase):
    def problems(self, files):
        with tempfile.TemporaryDirectory() as folder:
            for name, markup in files.items():
                file = Path(folder, name)
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(markup, encoding='utf-8')
            return [(page, address) for page, address, _ in check(folder)[1]]

    def test_missing_files_and_anchors_are_found(self):
        self.assertEqual(self.problems({
            'index.html': '<a href="/a/">a</a><a href="/a/#there">b</a><a href="#here">c</a><h2 id="here">h</h2>'
                          '<a href="/a/#gone">d</a><a href="/gone/">e</a><img src="gone.png"><a href="#nowhere">f</a>',
            'a/index.html': '<h2 id="there">t</h2><a href="../">up</a><a href="../../">too far is still the site</a>',
        }), [('index.html', '/a/#gone'), ('index.html', '/gone/'), ('index.html', 'gone.png'), ('index.html', '#nowhere')])

    def test_other_sites_and_script_addresses_are_left_alone(self):
        self.assertEqual(self.problems({
            'index.html': '<a href="https://example.com/x#y">x</a><a href="mailto:a@b.c">m</a><a href="#/volumes">route</a>'
                          '<a href="#top">top</a><a href="https://conanxin.github.io/">home</a>',
        }), [])

    def test_entries_drawn_from_data_exist(self):
        import json
        for page, (data, keys, _) in DRAWN.items():
            self.assertTrue((REPO / page).is_file(), page)
            self.assertTrue(list(values(json.loads((REPO / data).read_text(encoding='utf-8')), keys)), data)


class HeadTests(unittest.TestCase):
    def test_descriptions_are_not_cut_by_a_quotation_mark(self):
        # content="…:"…" ends at the second quotation mark; the rest once appeared at the top of an article.
        pages = subprocess.check_output(['git', 'ls-files', '-z', '*.html'], cwd=REPO).decode().split('\0')
        for name in filter(None, pages):
            if not is_publishable(name) or not (REPO / name).is_file():
                continue
            head = (REPO / name).read_text(encoding='utf-8', errors='replace').split('</head>')[0][:20000]
            self.assertNotRegex(head, r'<meta\b[^>]*?\bcontent="[^"]*"[^\s/>]', name)


if __name__ == '__main__':
    unittest.main()
