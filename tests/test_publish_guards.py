"""Regression tests: mass-deletion check, publish scope and generated latest lists."""
from pathlib import Path
import json
import re
import sys
import unittest
import xml.dom.minidom

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'scripts'))
from build_site import is_publishable
from check_mass_deletion import problems
from latest import feed, fill, home_rows, read_posts, read_projects, with_counts


class MassDeletionTests(unittest.TestCase):
    def test_single_page_deletion_is_reported(self):
        self.assertTrue(problems(['projects/demo/index.html']))
        self.assertTrue(problems(['posts/a.html']))

    def test_bulk_deletion_is_reported(self):
        self.assertTrue(problems([f'projects/demo/img/{i}.jpg' for i in range(21)]))

    def test_small_cleanups_and_artvee_refresh_pass(self):
        self.assertEqual(problems(['projects/demo/old.css', 'docs/note.md']), [])
        self.assertEqual(problems([f'projects/artvee-gallery-demo/assets/{i}.jpg' for i in range(300)]), [])
        self.assertTrue(problems(['projects/artvee-gallery-demo/index.html']))


class PublishScopeTests(unittest.TestCase):
    def test_repository_material_is_not_published(self):
        for path in ('src/index.html', 'tests/test_x.py', 'scripts/latest.py', 'docs/SITE_DESIGN.md', 'reports/a.md',
                     'SESSION-2026-03-30-SUMMARY.md', 'CLAUDE.md', 'Gemfile', '.gitignore',
                     'drafts/a/backups/x/index.html', 'projects/a/backups/x/index.html', 'drafts/a/b.bak.1/index.html',
                     'projects/a/source/original/page-1.html', 'projects/a/work/article.body.html',
                     'drafts/a/reports/phase5/index.online.html'):
            self.assertFalse(is_publishable(path), path)

    def test_reader_material_is_published(self):
        for path in ('index.html', '404.html', 'feed.xml', 'sitemap.xml', 'robots.txt', '.nojekyll', 'styles/main.css',
                     'posts/a.html', 'research/a.md', 'projects/a/docs/b.md', 'projects/a/scripts/b.js', 'drafts/a/index.html',
                     'projects/a/source/original/notes.md', 'projects/a/sources/index.html',
                     'projects/a/assets/reports/tts.txt', 'projects/work/index.html'):
            self.assertTrue(is_publishable(path), path)


class PipelineTests(unittest.TestCase):
    def test_checks_of_two_pull_requests_do_not_cancel_each_other(self):
        flow = (REPO / '.github/workflows/pages.yml').read_text(encoding='utf-8')
        group = next(line for line in flow.splitlines() if line.strip().startswith('group:'))
        self.assertIn("'deploy' || github.ref", group)
        self.assertIn("cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}", flow)  # deploys wait, never stop

    def test_a_failed_deployment_can_be_run_again(self):
        # Two packages with one name in the same run make GitHub refuse the second attempt.
        flow = (REPO / '.github/workflows/pages.yml').read_text(encoding='utf-8')
        self.assertIn('          name: github-pages-${{ github.run_attempt }}\n', flow)
        self.assertIn('          artifact_name: github-pages-${{ github.run_attempt }}\n', flow)


class LatestTests(unittest.TestCase):
    def setUp(self):
        self.listing = (REPO / 'posts/index.html').read_text(encoding='utf-8')
        self.posts = read_posts(self.listing)
        self.projects = read_projects(json.loads((REPO / 'projects/data.json').read_text(encoding='utf-8')))

    def test_every_post_is_listed_once(self):
        files = sorted('/posts/' + p.name for p in (REPO / 'posts').glob('*.html') if p.name != 'index.html')
        self.assertEqual(sorted(p['url'] for p in self.posts), files, '新文章需要登记到 posts/index.html')

    def test_every_project_page_is_in_catalog(self):
        listed = {p['url'] for p in read_projects([dict(x, updated='2026-01-01') for x in
                  json.loads((REPO / 'projects/data.json').read_text(encoding='utf-8'))])}
        pages = {f'/projects/{p.parent.name}/' for p in (REPO / 'projects').glob('*/index.html')
                 if not p.parent.name.startswith('shuge-exhibition-v0.')}
        self.assertEqual(pages - listed, set(), '新项目需要登记到 projects/data.json')

    def test_counts_match_listing(self):
        html = with_counts(self.listing, self.posts)
        self.assertIn(f'共 {len(self.posts)} 篇', html)
        numbers = [int(n) for n in re.findall(r'(?:研究|随笔) (\d+) 篇', html)]
        self.assertEqual(sum(numbers), len(self.posts))

    def test_homepage_markers_and_rows(self):
        home = (REPO / 'index.html').read_text(encoding='utf-8')
        for name in ('latest-posts', 'latest-projects'):
            self.assertIn('class="home-row"', fill(home, name, home_rows(self.posts[:2])))
        with self.assertRaises(AssertionError):
            fill('<p></p>', 'latest-posts', '')

    def test_feed_is_valid_and_newest_first(self):
        rows = [dict(r, description='a & <b>') for r in (self.posts[:2] + self.projects[:2])]
        doc = xml.dom.minidom.parseString(feed(rows).encode('utf-8'))
        self.assertEqual(len(doc.getElementsByTagName('item')), 4)
        self.assertEqual([p['date'] for p in self.posts], sorted((p['date'] for p in self.posts), reverse=True))


if __name__ == '__main__':
    unittest.main()
