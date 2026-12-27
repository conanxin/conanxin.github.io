"""Buttons, filters and checklists do what they say (found broken in December 2026)."""
from pathlib import Path
import re
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'scripts'))
from check_script_names import bundles, written_handlers


def read(name):
    return (REPO / name).read_text(encoding='utf-8')


class NameCheck(unittest.TestCase):
    def test_functions_called_from_attributes_that_a_script_writes(self):
        code = r"""html += '<a onclick="open_(\'' + id + '\'); setTimeout(function(){ show(1); }, 9)">';
        c.innerHTML = `<button onclick="pick('${r.id}','done')" class="a(b)">x</button><i onclick="this.closest('p').remove()">`;"""
        self.assertEqual(written_handlers(code), ['open_', 'pick', 'setTimeout', 'show'])

    def test_a_page_is_read_with_its_own_scripts_and_attributes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / 'x').mkdir()
            (root / 'x/own.js').write_text('window.shown = 1; // eslint-disable-line', encoding='utf-8')
            (root / 'x/index.html').write_text('<button onclick="go(&quot;a&quot;)">x</button><script src="own.js?v=2"></script>'
                                               '<script src="https://a.b/c.js"></script><script>let a = 1</script>'
                                               '<script type="application/ld+json">{}</script><script type="module">let m = 2</script>', encoding='utf-8')
            (plain, classic), (module, late) = bundles(root, root / 'x/index.html')
        self.assertEqual((plain, module), (False, True))
        for part in ('/*@@ x/own.js */', 'let a = 1', 'go("a")'):
            self.assertIn(part, classic)
        self.assertNotIn('eslint-disable', classic)
        for code in (classic, late):
            self.assertRegex(code, r'^/\* global [^*]*\bshown\b')
        self.assertIn('let m = 2', late)
        self.assertNotIn('let a = 1', late)

    def test_pull_requests_run_the_check(self):
        job = read('.github/workflows/pages.yml').split('  other-browsers:')[0]
        self.assertRegex(job, r'npm install [^\n]*eslint@\d+\.\d+\.\d+ globals@\d+\.\d+\.\d+\n\s+python3 scripts/check_script_names\.py \.site-build')
        self.assertIn('check_course_page(browser,base)', read('scripts/verify_site_browser.py'))
        self.assertIn('page.evaluate(EMPTIED)', read('scripts/verify_site_browser.py'))


class Pages(unittest.TestCase):
    def test_certification_page_shows_its_resources_and_keeps_every_tick(self):
        page, script = read('projects/claude-certified-architect-cn/index.html'), read('projects/claude-certified-architect-cn/app.js')
        # The option 全部 is empty; compared with 'all' it hid the 23 rows of the table.
        self.assertEqual(len(re.findall(r'<option value="">全部</option>', page)), 3)
        self.assertNotIn("'all'", script)
        # Five of 27 ticks were kept: the list was named, not the section with all the lists.
        self.assertIn("$('#checklist')", script)
        section = page[page.index('<section id="checklist">'):]
        self.assertEqual(section[:section.index('</section>')].count('type="checkbox"'), page.count('type="checkbox"'))

    def test_story_check_is_connected_to_its_button(self):
        for folder in ('projects', 'drafts'):
            page, script = read(f'{folder}/aftergift-prototype/index.html'), read(f'{folder}/aftergift-prototype/app.js')
            for name in re.findall(r"getElementById\('(aiReview\w+|previewBtn)'\)", script):
                self.assertIn(f'id="{name}"', page, folder)
            self.assertIn("getElementById('aiReviewBtn')", script)
            # A set of single characters called every 家 or 路 an address.
            self.assertNotIn('[小区楼栋', script)

    def test_course_page_saves_the_content_not_the_name(self):
        script = read('projects/how-to-ai-almost-anything-cn/assets/js/app.js')
        for call in re.findall(r'(?<!function )downloadMarkdown\((.+)\);', script):
            self.assertRegex(call, r"""^(?:md|lines\.join\(''\)), """, 'content first, then the file name')
        self.assertNotRegex(script, r'&#x[0-9A-Fa-f]+;')
        self.assertEqual(script.count('function exportAllNotes'), 1)
        self.assertNotIn('window.exportAllNotes', script)

    def test_course_page_defines_the_colours_it_uses(self):
        folder = 'projects/how-to-ai-almost-anything-cn/'
        style = read(folder + 'assets/css/styles.css')
        used = set(re.findall(r'var\((--[\w-]+)\)', style + read(folder + 'assets/js/app.js') + read(folder + 'index.html')))
        defined = set(re.findall(r'(--[\w-]+)\s*:', style + read(folder + 'index.html')))
        self.assertEqual(used - defined, set())


if __name__ == '__main__':
    unittest.main()
