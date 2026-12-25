#!/usr/bin/env python3
"""Find links and pictures of the built site that lead nowhere.

    python3 scripts/check_links.py .site-build

Every address inside the site must have a file, and every #anchor must exist on its page. Entries that a
page draws from its data with a script are looked up in that data (DRAWN)."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urljoin, urlsplit

SITE = 'conanxin.github.io'
# Old versions that are kept as they were; the current version of each one is checked.
ARCHIVED = ('projects/shuge-exhibition-v0', 'drafts/how-to-ai-almost-anything-cn/', 'drafts/conan-ai-project-cinema/')

DRAWN = {  # page: (its data, keys whose values name the entries, what the id has in front of the name)
    'projects/internet-builder-archive/index.html': ('projects/internet-builder-archive/data/paths.json', {'id'}, 'path-'),
}
for folder, data, keys in (
    ('bibliography', 'bibliography', {'citation_id'}),
    ('field-notes', 'field_notes', {'field_note_id'}),
    ('projects', 'research_projects', {'project_id'}),
    ('places', 'places', {'place_id'}),
    ('places-profile', 'place_profiles', {'place_id'}),
    ('workspaces', 'research_workspaces', {'workspace_id', 'rq_id'}),
    ('drafts', 'research_drafts', {'draft_id'}),
):
    exhibition = 'projects/shuge-exhibition-v1.0'
    DRAWN[f'{exhibition}/{folder}/index.html'] = (f'{exhibition}/data/{data}.json', keys, '')


class Page(HTMLParser):
    def __init__(self, markup):
        super().__init__(convert_charrefs=True)
        self.ids, self.links, self.base = set(), [], ''
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for name in ('id', 'name'):
            if attrs.get(name) and (name == 'id' or tag == 'a'):
                self.ids.add(attrs[name])
        if tag == 'base':
            self.base = attrs.get('href') or ''
        address = attrs.get('href') if tag in ('a', 'area', 'link') else attrs.get('src')
        if address and not (tag == 'link' and attrs.get('rel') in ('preconnect', 'dns-prefetch', 'canonical')):
            self.links.append((tag, address.strip()))

    handle_startendtag = handle_starttag


def values(data, keys):
    if isinstance(data, dict):
        for key, value in data.items():
            if key in keys and isinstance(value, str):
                yield value
            yield from values(value, keys)
    elif isinstance(data, list):
        for item in data:
            yield from values(item, keys)


def locate(root, path):
    """The file that GitHub Pages serves for a path, or None"""
    target = root / unquote(path).lstrip('/')
    for candidate in ((target / 'index.html',) if path.endswith('/') else (target, target / 'index.html', Path(f'{target}.html'))):
        if candidate.is_file():
            return candidate
    return None


class Site:
    """The built site, asked one question: does this address lead somewhere?"""

    def __init__(self, root):
        self.root, self.pages = Path(root), {}

    def page(self, file):
        if file not in self.pages:
            self.pages[file] = Page(file.read_text(encoding='utf-8', errors='replace'))
            drawn = DRAWN.get(file.relative_to(self.root).as_posix())
            if drawn:
                data = json.loads((self.root / drawn[0]).read_text(encoding='utf-8'))
                self.pages[file].ids.update(drawn[2] + name for name in values(data, drawn[1]))
        return self.pages[file]

    def problem(self, address):
        """What is wrong with a full address: '' for nothing, None if it is outside the site"""
        parts = urlsplit(address)
        if parts.netloc != SITE or parts.scheme not in ('http', 'https'):
            return None
        target = locate(self.root, parts.path)
        if target is None:
            return 'no such file'
        anchor = unquote(parts.fragment)
        if not anchor or target.suffix != '.html' or anchor == 'top' or anchor.startswith('/'):
            return ''  # "/…" is an address that the page's own script reads
        there = self.page(target).ids
        return '' if anchor in there or parts.fragment in there else 'no such anchor'


def check(root):
    site, problems, checked = Site(root), [], 0
    for file in sorted(Path(root).rglob('*.html')):
        rel = file.relative_to(root).as_posix()
        if rel.startswith(ARCHIVED):
            continue
        page = site.page(file)
        here = urljoin(f'https://{SITE}/{rel}', page.base)
        for tag, address in page.links:
            if '${' in address or '{{' in address:  # a pattern inside a <template>
                continue
            if address.startswith('#') and not page.base:
                full = f'https://{SITE}/{rel}{address}'
            else:
                full = urljoin(here, address)
            wrong = site.problem(full if tag == 'a' else full.split('#')[0])
            checked += wrong is not None
            if wrong:
                problems.append((rel, address, wrong))
    return checked, problems


if __name__ == '__main__':
    root = Path(sys.argv[1]).resolve()
    checked, problems = check(root)
    for rel, address, reason in problems:
        print(f'{rel}: {address} ({reason})')
    print(f'LINK_CHECK {checked} links and pictures, {len(problems)} lead nowhere')
    sys.exit(bool(problems))
