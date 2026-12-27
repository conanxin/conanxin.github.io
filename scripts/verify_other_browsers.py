#!/usr/bin/env python3
"""Open every page in Firefox and in WebKit, the engine of Safari and of every browser on an iPhone.

verify_site_browser.py tries the pages out in Chromium. This check only looks for what differs from engine to engine:
script errors, pages wider than a phone, table columns crushed to one character to the line (the evidence table of
/projects/uap-files/ was, in WebKit only) and text that cannot be told from its background.

Usage: verify_other_browsers.py SITE [firefox] [webkit]"""
import re, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from check_links import ARCHIVED
from page_measures import CRUSHED, UNSEEN

PORT = 8766
BASE = f'http://127.0.0.1:{PORT}'


def look_at(page, path, notes):
    """Load one page at phone width, then widen it; add what is wrong to notes."""
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto(BASE + path, wait_until='load', timeout=30000)
    page.wait_for_timeout(250)
    wide = page.evaluate('document.documentElement.scrollWidth')
    if wide > 395:
        notes.append((path, 'wider than a phone', wide))
    for width in (390, 1280):
        page.set_viewport_size({'width': width, 'height': 844})
        notes += [(path, f'table column at {width}', text) for text in page.evaluate(CRUSHED)]
    notes += [(path, 'text like its background', text) for text in page.evaluate(UNSEEN)[:3]]


def check(browser, listed):
    notes, current = [], ['']
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(BASE) else r.abort())
    page.on('pageerror', lambda e: notes.append((current[0], 'script error', str(e).split('\n')[0][:160])))
    for path in listed:
        current[0] = path
        look_at(page, path, notes)
    page.close()
    return [n for n in notes if not n[0].lstrip('/').startswith(ARCHIVED)]


def main(root, names):
    root = Path(root).resolve()
    listed = re.findall(r'<loc>https://conanxin\.github\.io([^<]*)</loc>', (root / 'sitemap.xml').read_text(encoding='utf-8'))
    server = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--directory', str(root)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wrong = {}
    try:
        time.sleep(.6)
        with sync_playwright() as p:
            for name in names:
                browser = getattr(p, name).launch()
                wrong[name] = check(browser, listed)
                print(name.upper(), browser.version, len(listed), 'pages, wrong:', wrong[name] or 'none', flush=True)
                browser.close()
    finally:
        server.terminate()
    return any(wrong.values())


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.site-build', sys.argv[2:] or ['firefox', 'webkit']))
