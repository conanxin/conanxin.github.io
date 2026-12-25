"""Conan AI Project Cinema: every section has content, nothing covers it, and the page can be scrolled.

From June to December 2026 two sections were empty because app.js called a function that nobody had
written. The error was caught and only logged, so the pages still "loaded" and no check noticed."""

URL = '/projects/conan-ai-project-cinema/'
FILLED = '''() => Object.fromEntries(['featuredStrip', 'previewWall', 'projectGrid', 'artifactGrid', 'constellation']
  .map(id => [id, document.getElementById(id).childElementCount]))'''
LAYOUT = '''() => {
  const box = e => e.getBoundingClientRect(), shown = e => e.getClientRects().length > 0;
  const nav = document.querySelector('.scene-nav-inner'), right = shown(nav) ? box(nav).right : 0;
  const parts = [...document.querySelectorAll('.scene-inner > *, .featured-header, .featured-strip')].filter(shown);
  const wide = [...document.querySelectorAll('.scene-inner > :is(.artifact-grid, .control-tower, .agent-strip)')];
  return { covered: parts.filter(e => box(e).left < right).map(e => e.className),
           narrow: wide.filter(e => box(e).width < box(e.parentElement).width * .97).map(e => e.className) };
}'''


def check_project_cinema(browser, base):
    for width in (1440, 1280, 390):
        page = browser.new_page(viewport={'width': width, 'height': 900}, device_scale_factor=1)
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        failures = []
        page.on('pageerror', lambda e: failures.append(str(e)))
        page.on('console', lambda m: failures.append(m.text) if '[Cinema]' in m.text else None)
        page.goto(base + URL, wait_until='load', timeout=25000)
        page.wait_for_timeout(300)
        assert not failures, (width, failures)
        filled = page.evaluate(FILLED)
        assert all(filled.values()), (width, 'empty section', filled)
        layout = page.evaluate(LAYOUT)
        assert layout == {'covered': [], 'narrow': []}, (width, layout)
        page.evaluate("document.documentElement.style.scrollBehavior='auto';document.getElementById('agentStrip').scrollIntoView({block:'center'})")
        page.wait_for_timeout(150)
        before, box = page.evaluate('scrollY'), page.locator('#agentStrip').bounding_box()
        page.mouse.move(box['x'] + box['width'] / 2, 450)
        page.mouse.wheel(0, 300)
        page.wait_for_timeout(250)
        assert page.evaluate('scrollY') > before, (width, 'the wheel does not scroll the page over the agent row')
        page.close()
    print('PROJECT_CINEMA PASS')
