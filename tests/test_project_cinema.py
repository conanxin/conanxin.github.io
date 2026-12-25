"""Conan AI Project Cinema: the interface is Chinese and every link on it leads somewhere."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

REPO = Path(__file__).resolve().parents[1]
FOLDER = REPO / 'projects/conan-ai-project-cinema'
CHINESE = re.compile('[\u4e00-\u9fff]')
# Chapter titles are English by design (DESIGN_NOTES.md, section 4) and have a Chinese line below them.
CHAPTERS = {'Complex Ideas', 'AI Beyond Chat', 'Projects Become Artifacts', 'Agents Join the Workflow', 'Control Tower', 'Artifact Archive'}
NAMES = {'Conan AI Project Cinema', 'conanxin.github.io', 'OpenClaw', 'Hermes', 'Codex', 'AGENT', '04 Agent', 'GitHub — conanxin',
         'Attention Is All You Need', 'The Art of Doing Science and Engineering'}
# English lines that stand beside the Chinese text, and quoted commands and commits.
BESIDE = {'hero-sub-en', 'scene-body-en', 'tb-sample', 'tb-hash'}


class Texts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip, self.classes, self.texts = 0, [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.skip += tag in {'script', 'style'}
        if tag not in {'br', 'img', 'input', 'link', 'meta'}:
            self.classes.append(set((attrs.get('class') or '').split()))
        self.texts += [attrs[k] for k in ('aria-label', 'title', 'alt', 'placeholder', 'data-title') if attrs.get(k)]

    def handle_endtag(self, tag):
        self.skip -= tag in {'script', 'style'}
        if self.classes:
            self.classes.pop()

    def handle_data(self, data):
        if not self.skip and not (self.classes and self.classes[-1] & BESIDE):
            self.texts.append(' '.join(data.split()))


class ProjectCinemaTests(unittest.TestCase):
    def test_interface_is_in_chinese(self):
        for page in ('index.html', 'immersive/index.html'):
            parser = Texts()
            parser.feed((FOLDER / page).read_text(encoding='utf-8'))
            english = [t for t in parser.texts if re.search('[A-Za-z]{3}', t) and not CHINESE.search(t) and t not in CHAPTERS | NAMES]
            self.assertEqual(english, [], page)

    def test_messages_written_by_the_programs_are_in_chinese(self):
        for name in ('app.js', 'immersive/immersive.js', 'immersive/index.html'):
            code = (FOLDER / name).read_text(encoding='utf-8')
            shown = re.findall(r"(?:textContent|innerHTML) =\s*'([^']*)'", code) + re.findall(r"showBootFallback\(\s*'([^']*)'", code) + re.findall(r"reason: '([^']*)'", code)
            self.assertEqual([t for t in shown if re.search('[A-Za-z]{3}', re.sub('<[^>]*>?|WebGL', '', t)) and not CHINESE.search(t)], [], name)

    def test_links_lead_to_published_files(self):
        links = re.findall(r"href: '(/[^']*)'", (FOLDER / 'artifacts.js').read_text(encoding='utf-8'))
        links += re.findall(r'href="(/[^"]*)"', (FOLDER / 'index.html').read_text(encoding='utf-8'))
        self.assertGreater(len(links), 20)
        for link in links:
            self.assertFalse(link.endswith('.md'), f'{link}: link to the page, not to its Markdown source')
            target = REPO / link.lstrip('/')
            self.assertTrue((target / 'index.html').is_file() if link.endswith('/') else target.is_file(), link)


if __name__ == '__main__':
    unittest.main()
