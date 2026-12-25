"""SpaceX long read: the contents, the notes, the search and the sources work for a real visitor.

Until December 2026 the page loaded without any script error, yet the contents button did nothing in the
default reading mode, a chapter link ended dozens of screens away from the chapter (pictures without a size
kept loading during the smooth scroll), two reading modes squeezed the text on phones and the list of
sources was emptied by the script."""

URL = '/projects/wbw-spacex-mars-cn/'
TOP = "id => Math.round(document.getElementById(id).getBoundingClientRect().top)"
CONTENTS_SHOWN = '''() => { const t = document.getElementById('toc'), r = t.getBoundingClientRect();
  return getComputedStyle(t).display !== 'none' && r.width > 0 && r.right > 5 && r.left < innerWidth; }'''
TEXT_WIDTH = '''() => { const p = [...document.querySelectorAll('#article > p')]
  .find(e => e.getClientRects().length && e.textContent.length > 200); return p.getBoundingClientRect().width / innerWidth; }'''


def settle(page):
    """Wait until the page has stopped scrolling."""
    last, still = None, 0
    for _ in range(80):
        page.wait_for_timeout(100)
        y = page.evaluate('Math.round(scrollY)')
        still = still + 1 if y == last else 0
        last = y
        if still >= 8:
            return
    raise AssertionError('the page does not stop scrolling')


def check_spacex_reader(browser, base):
    for width, height in ((1280, 900), (390, 844)):
        page = browser.new_page(viewport={'width': width, 'height': height}, device_scale_factor=1)
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        failures = []
        page.on('pageerror', lambda e: failures.append(str(e)))
        page.goto(base + URL, wait_until='load', timeout=25000)
        page.wait_for_timeout(400)
        assert page.locator('#sourcesGrid .source-card').count() == 6, (width, 'the source cards are gone')

        for mode in ('annotated', 'compact', 'immersive'):  # ends in the default mode
            page.locator(f'button[data-reading-mode={mode}]').click()
            page.wait_for_timeout(100)
            if width < 769:
                assert page.evaluate(TEXT_WIDTH) > .8, (width, mode, 'the text is squeezed', page.evaluate(TEXT_WIDTH))
            if not page.evaluate(CONTENTS_SHOWN):
                page.locator('#tocToggle').click()
                page.wait_for_timeout(350)
            assert page.evaluate(CONTENTS_SHOWN), (width, mode, 'the contents cannot be opened')
            if page.locator('#tocToggle').is_visible():
                page.keyboard.press('Escape')
                page.wait_for_timeout(350)
                assert not page.evaluate(CONTENTS_SHOWN), (width, mode, 'the contents cannot be closed')

        # From the top of the page, with smooth scrolling and pictures that load on the way
        page.locator('#tocToggle').click()
        page.wait_for_timeout(350)
        page.locator('.toc-link[href="#phase-3"]').click()
        settle(page)
        assert 60 <= page.evaluate(TOP, 'phase-3') <= 200, (width, 'a chapter link misses its chapter', page.evaluate(TOP, 'phase-3'))
        active = page.evaluate("[...document.querySelectorAll('.toc-link.active')].map(a => a.hash)")
        assert active == ['#phase-3'], (width, 'wrong chapter marked', active)

        page.locator('#ref-p5-n10 a').click()
        settle(page)
        note = page.locator('#note-p5-n10')
        assert note.is_visible() and 0 < page.evaluate(TOP, 'note-p5-n10') < height, (width, 'the note is not in view')
        note.locator('.footnote-backref').click()
        settle(page)
        assert 0 < page.evaluate(TOP, 'ref-p5-n10') < height, (width, 'the back link does not return')

        page.locator('#searchToggle').click()
        page.locator('#searchInput').fill('奶牛')
        page.locator('#searchResults button.hit').first.click()
        settle(page)
        assert page.locator('#searchOverlay').is_hidden() and page.locator('.found').is_visible(), (width, 'a search result leads nowhere')
        assert not failures, (width, failures)
        page.close()
    print('SPACEX_READER PASS')
