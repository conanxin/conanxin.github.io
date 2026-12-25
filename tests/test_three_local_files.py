"""The 3D pages run unmodified npm files kept in this repository, never a CDN.

A commit in June 2026 cut the cinema page's three.js short. The page then quietly
used a CDN for six months, so the files are compared with the published ones here."""
from hashlib import sha256
from pathlib import Path
import json
import re
import unittest

PROJECTS = Path(__file__).resolve().parents[1] / 'projects'
ARCHIVIST = PROJECTS / 'automata-little-archivist'
CINEMA = PROJECTS / 'conan-ai-project-cinema/immersive'
# SHA-256 of the same files in the npm packages three 0.160.0 and three 0.169.0
FILES = {
    ARCHIVIST / 'vendor/three-0.160.0/three.module.min.js': '3e690ac7d180b0aadf0891bea39eec643e29e2d3e75c99b18689518665f69ba6',
    ARCHIVIST / 'vendor/three-0.160.0/addons/controls/OrbitControls.js': '5a44a9e86a2a0fb11933eed69bc2cd33c76a496854c1aed6ed776efa87d7b064',
    ARCHIVIST / 'vendor/three-0.160.0/addons/loaders/STLLoader.js': '896d006a48b8f125385a485ccae154dadee801a953f0b45ceffe7ddd8a29ca93',
    CINEMA / 'vendor/three.module.js': '0a3368c165eea773490aec7b77c22de70e3eac288503409256fdbf4d12578416',
}


class ThreeLocalFilesTests(unittest.TestCase):
    def test_library_files_are_the_published_ones(self):
        for file, published in FILES.items():
            # Git on Windows may check the files out with CRLF line endings; the npm files have none.
            self.assertEqual(sha256(file.read_bytes().replace(b'\r\n', b'\n')).hexdigest(), published, file.name)

    def test_archivist_pages_resolve_every_import_to_a_library_file(self):
        pages = sorted(ARCHIVIST.glob('v0_*/index.html'))
        self.assertEqual(len(pages), 7)
        for page in pages:
            imports = json.loads(re.search(r'<script type="importmap">(.*?)</script>', page.read_text(encoding='utf-8'), re.S)[1])['imports']
            code = ''.join(file.read_text(encoding='utf-8') for file in sorted(page.parent.glob('*.js')))
            names = set(re.findall(r"from '(three[^']*)'", code))
            self.assertEqual(len(names), 3, page)
            for name in names:
                target = imports.get(name) or imports['three/addons/'] + name.removeprefix('three/addons/')
                self.assertIn((page.parent / target).resolve(), FILES, f'{page}: {name} -> {target}')

    def test_cinema_loads_its_own_copy(self):
        self.assertEqual(re.findall(r"import\('([^']+)'\)", (CINEMA / 'immersive.js').read_text(encoding='utf-8')), ['./vendor/three.module.js'])

    def test_page_code_names_no_outside_script(self):
        outside = re.compile(r'''(?:\bfrom|\bimport|<script[^>]*\bsrc=|"three[^"]*":)\s*\(?["'](?:https?:)?//''')
        self.assertRegex('"three": "https://esm.sh/three@0.160.0"', outside)
        self.assertRegex("await import('https://esm.sh/three@0.169.0')", outside)
        for folder in (ARCHIVIST, CINEMA.parent):
            for file in sorted([*folder.rglob('*.html'), *folder.rglob('*.js')]):
                if 'vendor' not in file.parts:
                    self.assertNotRegex(file.read_text(encoding='utf-8'), outside, file)


if __name__ == '__main__':
    unittest.main()
