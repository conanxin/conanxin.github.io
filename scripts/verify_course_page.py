"""Course page "How to AI (Almost) Anything": what a reader writes, ticks and answers is kept and can be taken away.

Until December 2026 the page loaded without any script error, yet of its nine exports one failed, three saved a file
that held nothing but its own name, one left out most of the reader's work, one called everything done and one was
garbled; wrong quiz answers were never remembered, a copied route link did not open the route, and links from a route
to a session or a reading did nothing."""

URL = '/projects/how-to-ai-almost-anything-cn/'


def check_course_page(browser, base):
    context = browser.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True)
    context.route('**/*', lambda r: r.continue_() if r.request.url.startswith((base, 'blob:')) else r.abort())
    page = context.new_page()
    page.set_default_timeout(8000)
    failures = []
    page.on('pageerror', lambda e: failures.append(str(e)))
    page.on('dialog', lambda d: d.accept())

    def opened(address=URL):
        page.goto('about:blank')
        page.goto(base + address, wait_until='load', timeout=25000)
        page.wait_for_function('typeof thematicRoutes !== "undefined" && document.querySelector(".route-card")')

    def saved(selector):
        with page.expect_download() as waiting:
            page.locator(selector).first.evaluate('e => e.click()')
        text = open(waiting.value.path(), encoding='utf-8-sig').read()
        name = waiting.value.suggested_filename
        assert name.endswith('.md') and len(name) < 90 and text.startswith('# ') and len(text) > 90, (selector, name, text[:80])
        assert not any(bad in text for bad in ('&#x', 'undefined', '[object')), (selector, 'garbled text')
        return text

    opened()
    session, reading = page.evaluate('[courseData[0], curatedReadings[0]]')
    # a note on a session, a finished reading, notes on a paper in two roles, two steps of the project
    page.evaluate('id => openNotes(id)', session['id'])
    page.fill('#noteTextarea', '第一节课的笔记')
    page.locator('#notesBody button', has_text='保存笔记').click()
    page.evaluate('closeNotes()')
    page.locator(f'.reading-card[data-id="{reading["id"]}"] .status-btn', has_text='已读').click()
    assert page.locator(f'.reading-card[data-id="{reading["id"]}"] .active-done').count() == 1, 'the reading does not show its new state'
    paper = page.locator('#workbenchPaperSelect')
    paper.select_option(index=1)
    title = page.evaluate('currentWorkbenchPaper.zh_title')
    page.fill('#workbenchTextarea', '评审：方法清楚')
    page.click('#workbenchTabs [data-role=Hacker]')
    page.fill('#workbenchTextarea', '原型：一周能做')
    page.click('#saveWorkbenchBtn')
    for step in ('topic', 'proposal'):
        page.locator(f'#pp-{step}').evaluate('e => e.click()')

    everything = saved('[onclick="exportAllNotes()"]')
    for part in (session['zh_title'], '第一节课的笔记', reading['zh_title'] + '：已读', '- [x] 选题方向', '评审：方法清楚', '原型：一周能做'):
        assert part in everything, ('missing in the export of all notes', part)
    one_paper = saved('#exportWorkbenchBtn')
    assert title in one_paper and '评审：方法清楚' in one_paper and '原型：一周能做' in one_paper, 'paper notes are not exported'
    assert '- [x] 选题方向' in saved('#exportProjectNotesBtn'), 'project steps are not exported'
    assert '研究问题' in saved('[onclick="exportProjectProposalTemplate()"]')
    assert '## Abstract' in saved('[onclick="exportFinalReportTemplate()"]')
    saved('[onclick="exportLectureNotesMarkdown()"]')

    # a link copied from a route opens that route; its links lead to the session and to the reading
    route = page.evaluate('thematicRoutes[1]')
    opened(f'{URL}#route-{route["id"]}')
    card = f'.route-card[data-route-id="{route["id"]}"]'
    page.wait_for_function('s => document.querySelector(s).classList.contains("expanded")', arg=card)
    assert '适合对象' in saved(f'{card} .btn-export-route') and '里程碑' in saved(f'{card} .btn-route-report')
    page.locator(f'{card} .route-reading-link').first.click()
    page.wait_for_selector('.reading-card.highlight')
    page.locator(f'{card} .route-session-link').first.click()
    page.wait_for_selector(f'.session-card.open[data-id="{route["session_ids"][0]}"]')

    # answers stay after a reload; "mistakes only" keeps the right ones; "again" clears all
    for number, question in enumerate(route['quiz']):
        choice = question['answer'] if number else (question['answer'] + 1) % len(question['options'])
        page.locator(f'input[name="q-{route["id"]}-{number}"]').nth(choice).evaluate('e => e.click()')
    ticked = f'#quiz-{route["id"]} input:checked'
    opened(f'{URL}#route-{route["id"]}')
    assert page.locator(ticked).count() == len(route['quiz']) and page.locator(f'{card} .mr-item').count() == 1, 'answers are forgotten'
    page.locator(f'{card} .quiz-retry-mistakes-btn').evaluate('e => e.click()')
    assert page.locator(ticked).count() == len(route['quiz']) - 1, 'the right answers should stay'
    page.locator(f'{card} .quiz-retake-btn').evaluate('e => e.click()')
    assert page.locator(ticked).count() == 0, 'the quiz is not cleared'

    page.locator('#mode-paper').evaluate('e => e.click()')
    assert page.locator('.mode-rec-btn').count() == 2, 'no routes are recommended for the learning mode'
    assert not failures, failures
    context.close()
    print('COURSE_PAGE PASS')
