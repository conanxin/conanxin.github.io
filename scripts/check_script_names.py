#!/usr/bin/env python3
"""Every name that a page's scripts use must exist.

A misspelt or missing function does not show when a page loads, only when a reader presses the button that needs it.
In December 2026 this check found 10 such names on two pages; five exports, the memory for wrong answers and
a whole story check had never worked.

All scripts of a page are read together, with its onclick="..." attributes and those that its scripts write into the
page. ESLint then looks for names that nothing defines.
Usage: check_script_names.py SITE LINT, where LINT is a folder with node_modules/eslint and node_modules/globals."""
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import subprocess
import sys
import tempfile

from check_links import ARCHIVED

# Set on window by a script, so ESLint does not see a declaration.
SET_ON_WINDOW = re.compile(r'\b(?:window|globalThis|self)\.([A-Za-z_$][\w$]*)\s*=(?!=)')
HANDLER = re.compile(r'''\bon[a-z]+=\\?"((?:[^"\\]|\\.)*)"''')
CALL = re.compile(r'''(?<![.\w$'"])([A-Za-z_$][\w$]*)\s*\(''')
LIBRARIES = {'THREE', 'L', 'supabase', 'bootstrap', 'MathJax', 'katex', 'renderMathInElement', 'mermaid', 'marked'}
WORDS = {'if', 'for', 'while', 'switch', 'return', 'function', 'catch', 'typeof', 'new', 'void', 'await', 'in', 'of'}
RULES = {name: 'error' for name in ('no-undef', 'no-const-assign', 'no-dupe-keys', 'no-dupe-args', 'no-dupe-else-if',
                                    'no-unreachable', 'no-self-assign', 'no-invalid-regexp', 'valid-typeof', 'use-isnan')}
CONFIG = '''import {createRequire} from 'node:module';
const {default: globals} = await import(createRequire(%(lint)s + '/').resolve('globals'));
const part = (files, sourceType) => ({files, linterOptions: {reportUnusedDisableDirectives: 'off'},
  languageOptions: {ecmaVersion: 'latest', sourceType, globals: {...globals.browser, module: 'readonly'}}, rules: %(rules)s});
export default [part(['**/*.js'], 'script'), part(['**/*.mjs'], 'module')];
'''


class Scripts(HTMLParser):
    """The scripts of a page in their order, and its on... attributes."""

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.parts, self.handlers, self.open = [], [], None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        got = dict(attrs)
        self.handlers += [value for name, value in attrs if name.startswith('on') and value]
        kind = (got.get('type') or '').lower()
        if tag == 'script' and kind in ('', 'module', 'text/javascript', 'application/javascript'):
            if got.get('src'):
                self.parts.append((kind == 'module', 'src', got['src']))
            else:
                self.open = [kind == 'module', 'inline', '']

    def handle_data(self, data):
        if self.open:
            self.open[2] += data

    def handle_endtag(self, tag):
        if tag == 'script' and self.open:
            self.parts.append(tuple(self.open))
            self.open = None


def written_handlers(code):
    """Functions called by onclick="..." attributes that a script writes: 'onclick="show(\\'' + id + '\\')"' gives show."""
    return sorted({name for text in HANDLER.findall(code) for name in CALL.findall(text)} - WORDS)


def bundles(root, page):
    """[(is it a module, code)] for one page. A module and the other scripts share only the names put on window."""
    scripts, plain, modules = Scripts(page.read_text(encoding='utf-8', errors='replace')), [], []
    for module, kind, value in scripts.parts:
        where = 'inline script'
        if kind == 'src':
            if re.match(r'(?:https?:)?//', value):
                continue
            path = value.split('?')[0]
            file = root / path.lstrip('/') if path.startswith('/') else page.parent / path
            if not file.is_file() or 'vendor' in file.parts or '.min.' in file.name:
                continue
            where, value = file.resolve().relative_to(root).as_posix(), file.read_text(encoding='utf-8', errors='replace')
        value = f'/*@@ {where} */\n{value}'
        modules.append(value) if module else plain.append(value)
    calls = [f'(function(event) {{ {text}\n}});' for text in scripts.handlers]
    calls += [f'{name};' for name in written_handlers('\n'.join(plain + modules))]
    if calls:
        plain.append('/*@@ onclick and other attributes */\n' + '\n'.join(calls))
    # Libraries in vendor folders put their one name on window, too.
    shared = LIBRARIES | set(SET_ON_WINDOW.findall('\n'.join(plain + modules)))
    head = f"/* global {', '.join(sorted(shared))} */\n"
    return [(module, head + code.replace('eslint-', 'eslint_')) for module, code in
            [(False, '\n;\n'.join(plain))] * bool(plain) + [(True, code) for code in modules]]


def check(root, lint):
    root, found = Path(root).resolve(), {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp, pages = Path(tmp), {}
        for page in sorted(root.rglob('*.html')):
            rel = page.relative_to(root).as_posix()
            if rel.startswith(ARCHIVED):
                continue
            for module, code in bundles(root, page):
                name = f'{len(pages):04d}.' + ('mjs' if module else 'js')
                (tmp / name).write_text(code, encoding='utf-8')
                pages[name] = rel
        lint = str(Path(lint).resolve())
        (tmp / 'eslint.config.mjs').write_text(CONFIG % {'lint': json.dumps(lint), 'rules': json.dumps(RULES)})
        run = subprocess.run(['node', f'{lint}/node_modules/eslint/bin/eslint.js', '-c', 'eslint.config.mjs', '-f', 'json', '.'],
                             cwd=tmp, capture_output=True, text=True)
        if not run.stdout.startswith('['):
            raise SystemExit('ESLint did not run: ' + run.stderr[:1500])
        for result in json.loads(run.stdout):
            name = Path(result['filePath']).name
            if name not in pages:
                continue
            lines = (tmp / name).read_text(encoding='utf-8').split('\n')
            for message in result['messages']:
                at = message['line'] - 1
                start = next((i for i in range(at, -1, -1) if lines[i].startswith('/*@@ ')), 0)
                key = (lines[start][5:-3], at - start, message['message'])
                found.setdefault(key, (pages[name], lines[at].strip()[:110]))
    return len(pages), found


if __name__ == '__main__':
    count, found = check(sys.argv[1], sys.argv[2])
    print('SCRIPT_NAME_CHECK', count, 'bundles of scripts,', len(found), 'names or lines that cannot work')
    for (where, line, message), (page, text) in sorted(found.items()):
        print(f'  /{page}: {where}, line {line}: {message}  {text}')
    sys.exit(bool(found))
