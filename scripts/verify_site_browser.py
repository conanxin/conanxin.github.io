#!/usr/bin/env python3
"""Check the reader interface and public profile without submitting account forms."""
import json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from verify_yarvin_focus_p10 import check_reader_focus
from verify_research_terminal_login import check_research_terminal_login
from verify_project_cinema import check_project_cinema
from verify_spacex_reader import check_spacex_reader
from check_links import ARCHIVED,SITE,Site,locate
root=Path(sys.argv[1] if len(sys.argv)>1 else '.site-build').resolve()
out=Path(os.environ.get('RUNNER_TEMP',tempfile.gettempdir()))/'site-ui-check'
out.mkdir(parents=True,exist_ok=True)
server=subprocess.Popen([sys.executable,'-m','http.server','8765','--directory',str(root)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
base='http://127.0.0.1:8765'
RENDERED=r"""()=>{
  const text=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT),marks=[];
  for(let n;n=text.nextNode();){
    if(n.parentElement.closest('script,style,textarea,template,noscript'))continue;
    if(n.parentElement.closest('code,pre,kbd,samp')){if(n.data.includes('[object Object]'))marks.push(n.data.trim().slice(0,60));continue;}
    const m=n.data.match(/.{0,20}(?:\bundefined\b|\bNaN\b|\[object Object\]|\*\*(?=\S)[^*\n]{1,80}\*\*).{0,20}/);
    if(m)marks.push(m[0].trim());
  }
  // <post_id> written without &lt; is taken for a tag, and a shape outside an <svg> is not drawn: readers see neither.
  for(const e of document.body.querySelectorAll('*'))if(e instanceof HTMLUnknownElement)marks.push('swallowed <'+e.localName+'>');
  return [[...document.querySelectorAll('a[href]')].map(a=>a.href),[...document.querySelectorAll('[id]')].map(e=>e.id),marks.slice(0,3)];
}"""
# Text that cannot be told from its background: contrast below 1.8. The background is the nearest solid colour or the
# mean of a gradient. Left out: text on a picture or in a box that floats over something else, switched-off controls and
# faded parts (opacity below .5), and single numbers and numerals used as decoration.
UNSEEN=r"""()=>{
  for(const a of document.getAnimations())try{a.finish()}catch{}  // a colour on its way from one state to the next
  const rgb=c=>{const v=(c.match(/[\d.]+/g)||[]).map(Number);return c.startsWith('color(')?[v[0]*255,v[1]*255,v[2]*255,v[3]??1]:[v[0],v[1],v[2],v[3]??1]};
  const light=c=>{const [r,g,b]=c.map(x=>(x/=255)<=.03928?x/12.92:((x+.055)/1.055)**2.4);return .2126*r+.7152*g+.0722*b};
  const over=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3]));
  const found=[],text=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  for(let n;n=text.nextNode();){
    const t=n.data.trim(),e=n.parentElement;
    if(t.length<2||!/[\p{L}\p{N}]/u.test(t)||/^[\dIVX.\s/+]+$/.test(t)||e.closest('script,style,noscript,template,textarea,option,svg,:disabled,[aria-hidden=true],[aria-disabled=true]'))continue;
    if(!e.checkVisibility({visibilityProperty:true}))continue;
    const s=getComputedStyle(e);if((s.webkitBackgroundClip||s.backgroundClip).includes('text'))continue;
    const layers=[];let faded=1,known=true;
    for(let p=e;p;p=p.parentElement){
      const q=getComputedStyle(p),image=q.backgroundImage,own=rgb(q.backgroundColor);faded*=Number(q.opacity);
      if(image!=='none'){
        const stops=image.includes('url(')?null:image.match(/(?:rgba?|color)\([^()]*\)/g);
        if(!stops){known=false;break}
        const mean=stops.map(rgb).reduce((a,b)=>a.map((x,i)=>x+b[i]/stops.length),[0,0,0,0]);
        layers.push(mean);if(mean[3]>.98)break;
      }
      if(own[3]>0)layers.push(own);
      if(own[3]===1)break;
      if(q.position==='absolute'||q.position==='fixed'){known=false;break}
    }
    if(!known||faded<.5)continue;
    const back=layers.reverse().reduce((below,layer)=>over(layer,below),[255,255,255]),ink=rgb(s.webkitTextFillColor||s.color);ink[3]*=faded;
    const [a,b]=[light(over(ink,back)),light(back)].sort((x,y)=>y-x);
    if((a+.05)/(b+.05)<1.8)found.push(t.slice(0,24));
  }
  return found;
}"""
# A table column is crushed when its text stands about one character to the line: no room for two full-width
# characters, and three lines or more. A column head must not break inside a word (PLACE/S). Folded and hidden
# parts are opened first, readers open them too.
CRUSHED=r"""()=>{
  document.querySelectorAll('details').forEach(d=>d.open=true);
  document.querySelectorAll('[hidden]').forEach(e=>{if(e.querySelector('table'))e.hidden=false});
  return [...document.querySelectorAll('table')].filter(t=>t.offsetParent).flatMap(t=>{
    const cell=[...t.querySelectorAll('th,td')].find(c=>{
      const s=getComputedStyle(c),size=parseFloat(s.fontSize),text=document.createRange();text.selectNodeContents(c);
      return c.innerText.trim().length>3&&c.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight)<size*2
        &&text.getBoundingClientRect().height>size*3.6;
    });
    const broken=[...t.querySelectorAll('th')].flatMap(c=>{
      const text=document.createTreeWalker(c,NodeFilter.SHOW_TEXT),found=[];
      for(let n;n=text.nextNode();)for(const m of n.data.matchAll(/[A-Za-z0-9]{2,12}/g)){
        const word=document.createRange();word.setStart(n,m.index);word.setEnd(n,m.index+m[0].length);
        if(new Set([...word.getClientRects()].map(r=>Math.round(r.top))).size>1)found.push(m[0]);
      }
      return found;
    });
    return [...(cell?[cell.innerText.trim().slice(0,20)]:[]),...broken.slice(0,3)];
  });
}"""
paths=['/','/posts/','/projects/','/podcast/','/about.html','/projects/shuge/','/projects/shuge-exhibition-v1.0/','/projects/shuge-exhibition-v1.0/rooms/room2/','/projects/shuge-exhibition-v1.0/cases/case2/','/projects/shuge/research/water-classic/yishui/article/','/posts/chinese-ai-silicon-valley-power.html','/research-terminal/','/site-map/','/site-guide/','/podcast/education-broligarchy/','/projects/wbw-spacex-mars-cn/','/posts/site-design-evidence-layers.html','/projects/site-design-lab/','/content-index/','/projects/site-design-lab/shuge-evidence-exhibition/','/projects/site-design-lab/shuge-source-register/','/projects/site-design-lab/shuge-source-crosswalk/','/projects/site-design-lab/shuge-source-crosswalk/primary-catalog/','/projects/site-design-lab/shuge-source-crosswalk/scan-locator/','/projects/yarvin-moldbug-cn/']
results=[]
try:
 time.sleep(.6)
 with sync_playwright() as p:
  chrome=shutil.which('google-chrome') or shutil.which('chromium')
  browser=p.chromium.launch(executable_path=chrome,headless=True,args=['--no-sandbox']) if chrome else p.chromium.launch(headless=True)
  for width in (1440,390):
   for i,path in enumerate(paths):
    page=browser.new_page(viewport={'width':width,'height':900},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e,errs=errors:errs.append(str(e)))
    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) else r.abort())
    response=page.goto(base+path,wait_until='domcontentloaded',timeout=25000)
    page.wait_for_timeout(650)
    metrics=page.evaluate('''() => ({width:innerWidth,scroll:document.documentElement.scrollWidth,
    headers:Array.from(document.querySelectorAll('.site-header')).filter(n=>n.getClientRects().length>0).length,
    bg:getComputedStyle(document.body).backgroundColor,themed:document.body.dataset.siteTheme,
    identity:document.body.dataset.siteIdentity,text:document.body.innerText.length,
    brand:document.querySelector('.site-brand')?.innerText,
    visibleNav:Array.from(document.querySelectorAll('.site-nav a')).filter(n=>n.offsetWidth>0).length})''')
    assert response and response.status==200,(path,'HTTP',response.status if response else None)
    assert metrics['themed']==('project-native' if path=='/projects/wbw-spacex-mars-cn/' else 'unified-v1'),(path,'wrong theme',metrics)
    assert metrics['identity']=='conan-xin-v1',(path,'old identity')
    assert metrics['brand'].startswith('Conan Xin'),(path,'wrong brand',metrics)
    assert metrics['headers']==1,(path,'header count',metrics['headers'])
    assert metrics['text']>100,(path,'empty content')
    assert 'hello@xin-conan.me' not in page.locator('body').inner_text(),(path,'old contact')
    assert page.locator('.site-footer a[href="mailto:conanxin@gmail.com"]').count()==1,(path,'footer contact')
    if path in ('/','/projects/','/posts/','/about.html','/site-map/','/posts/site-design-evidence-layers.html','/projects/site-design-lab/','/content-index/','/projects/site-design-lab/shuge-evidence-exhibition/','/projects/site-design-lab/shuge-source-register/','/projects/site-design-lab/shuge-source-crosswalk/','/projects/site-design-lab/shuge-source-crosswalk/primary-catalog/','/projects/site-design-lab/shuge-source-crosswalk/scan-locator/','/projects/yarvin-moldbug-cn/'):
     if metrics['scroll']>width+5:
      offenders=page.evaluate("""() => Array.from(document.querySelectorAll('body *'))
       .map(el=>({el,rect:el.getBoundingClientRect()}))
       .filter(({rect})=>rect.width>0 && rect.right>innerWidth+5 && rect.left>=-5)
       .sort((a,b)=>b.rect.right-a.rect.right).slice(0,18)
       .map(({el,rect})=>({tag:el.tagName,cls:typeof el.className==='string'?el.className.slice(0,60):'svg',
         right:Math.round(rect.right),width:Math.round(rect.width),
         text:(el.innerText||'').slice(0,65)}))""")
      raise AssertionError((path,width,'horizontal overflow',metrics,offenders))
    interaction=None
    if path=='/':
     nav_link=page.locator('.site-nav a[href="/about.html"]').first
     nav_link.scroll_into_view_if_needed(timeout=10000)
     try:
      nav_link.click(timeout=15000,force=True)
     except Exception:
      nav_link.click(timeout=15000,no_wait_after=True)
     assert page.url.endswith('/about.html'),('home -> about failed',page.url)
     assert page.locator('h1').inner_text()=='关于 Conan Xin'
     assert page.locator('#contact a[href="mailto:conanxin@gmail.com"]').count()==1
     interaction='home -> about -> real contact link'
     page.goto(base+path,wait_until='domcontentloaded')
    if path=='/about.html':
     profile=json.loads(page.locator('#site-person').inner_text())
     assert profile['name']=='Conan Xin'
     assert profile['email']=='mailto:conanxin@gmail.com'
     body=page.locator('main').inner_text()
     for old in ('Windows 10','8GB','coming soon','Xin Conan','hello@xin-conan.me'):
      assert old not in body,(path,'stale profile',old)
    if path=='/projects/' and page.locator('.project-card').count()>0:
     before=page.locator('.project-card').count()
     page.locator('#project-search').fill('此关键词不应命中任何项目XYZ098')
     page.wait_for_timeout(350)
     assert page.locator('.project-card').count()==0
     page.locator('#project-search').fill('');page.wait_for_timeout(350)
     assert page.locator('.project-card').count()==before
     interaction='search -> no results -> restored'
    if path=='/projects/wbw-spacex-mars-cn/':
     native=page.evaluate("""() => ({
       rootTheme:document.documentElement.dataset.theme,
       readingMode:document.documentElement.dataset.readingMode,
       background:getComputedStyle(document.body).backgroundImage,
       textColor:getComputedStyle(document.body).color
     })""")
     assert native['rootTheme']=='deep-space',(path,'default theme',native)
     assert native['readingMode']=='immersive',(path,'default reading mode',native)
     assert 'rgb(10, 14, 26)' in native['background'],(path,'native dark gradient overridden',native)
     assert native['textColor']=='rgb(230, 237, 243)',(path,'native light text overridden',native)
     assert page.locator('header.hero').count()==1,(path,'hero missing')
     assert page.locator('#starfield').count()==1,(path,'starfield missing')
     assert page.locator('body.site-unified').count()==0,(path,'global overrides leaked')
     if width==390 and metrics['scroll']>width+5:
      offenders=page.evaluate("""() => Array.from(document.querySelectorAll('body *'))
        .map(el => ({el, rect:el.getBoundingClientRect()}))
        .filter(({rect}) => rect.width>0 && rect.right>innerWidth+8 && rect.left>=-5)
        .sort((a,b) => b.rect.right-a.rect.right)
        .slice(0,24)
        .map(({el,rect}) => ({tag:el.tagName, cls:String(el.className).slice(0,70),
          id:el.id, left:Math.round(rect.left), right:Math.round(rect.right),
          width:Math.round(rect.width), scroll:el.scrollWidth,
          text:(el.innerText||'').slice(0,40)}))""")
      raise AssertionError((path,'mobile horizontal overflow',width,metrics['scroll'],offenders))
     page.screenshot(path=str(out/f'{i}-{width}.png'),full_page=False)
     page.locator('button.tool-btn[data-theme="mars-sand"]').click()
     assert page.evaluate("document.documentElement.dataset.theme")=='mars-sand'
     assert 'rgb(244, 232, 212)' in page.evaluate("getComputedStyle(document.body).backgroundImage"),(path,'sand palette broken')
     page.locator('button.tool-btn[data-theme="deep-space"]').click()
     assert page.evaluate("document.documentElement.dataset.theme")=='deep-space'
     page.locator('button.tool-btn[data-reading-mode="annotated"]').click()
     assert page.evaluate("document.documentElement.dataset.readingMode")=='annotated'
     page.locator('button.tool-btn[data-reading-mode="immersive"]').click()
     assert page.evaluate("document.documentElement.dataset.readingMode")=='immersive'
     interaction='native deep-space -> mars-sand -> deep-space; immersive -> annotated -> immersive'
    if path in ('/posts/site-design-evidence-layers.html','/projects/site-design-lab/'):
     klass='template-article' if path.startswith('/posts/') else 'template-project'
     assert page.locator(f'article.{klass}').count()==1,(path,'missing real template article')
     for section in ('intro','evidence','citation'):
      assert page.locator(f'#{section}').count()==1,(path,'missing evidence section',section)
     details=page.locator('details.evidence-list' if klass=='template-article' else 'details.work-log').first
     details.locator('summary').click()
     assert details.get_attribute('open') is not None,(path,'details interaction failed')
     interaction='template article -> real citations -> expandable evidence'
    if path=='/content-index/':
     count=page.locator('[data-index-card]').count()
     assert count>15,(path,'too few discovered records',count)
     for href in ('/posts/site-design-evidence-layers.html',
                  '/projects/site-design-lab/shuge-evidence-exhibition/',
                  '/projects/site-design-lab/shuge-source-register/',
                  '/projects/site-design-lab/shuge-source-crosswalk/','/projects/site-design-lab/shuge-source-crosswalk/primary-catalog/','/projects/site-design-lab/shuge-source-crosswalk/scan-locator/'):
      assert page.locator(f'[data-index-card] a[href="{href}"]').count()==1,(path,'missing indexed URL',href)
     page.locator('#index-kind').select_option('exhibition')
     assert page.locator('[data-index-card]:not([hidden])').count()>=1
     assert page.locator('[data-index-card][data-kind="reference"]:not([hidden])').count()==0
     page.locator('#index-kind').select_option('reference')
     assert page.locator('[data-index-card][data-kind="reference"]:not([hidden])').count()>=1
     page.locator('#index-kind').select_option('')
     page.locator('#index-search').fill('此关键词不应命中任何文章ABC123')
     assert page.locator('[data-index-card]:not([hidden])').count()==0
     assert page.locator('#index-empty').is_visible()
     page.locator('#index-search').fill('')
     assert page.locator('[data-index-card]:not([hidden])').count()==count
     interaction='auto-index kinds -> search zero -> restored'
    if path in ('/projects/site-design-lab/shuge-evidence-exhibition/',
                '/projects/site-design-lab/shuge-source-register/',
                '/projects/site-design-lab/shuge-source-crosswalk/','/projects/site-design-lab/shuge-source-crosswalk/primary-catalog/','/projects/site-design-lab/shuge-source-crosswalk/scan-locator/'):
     kind='exhibition' if 'exhibition' in path else 'reference'
     assert page.locator(f'article.template-{kind}').count()==1,(path,'missing real template')
     sections=('intro','evidence','citation') if kind=='exhibition' else ('intro','source','citation')
     for section in sections:
      assert page.locator('#'+section).count()==1,(path,'missing research section',section)
     assert 'TEMPLATE_' not in page.locator('article').inner_text(),(path,'placeholder published')
     assert page.locator('a[href*="CLAIM_SUPPORT_AUDIT.md"]').count()>=1
     details=page.locator('article details').first
     details.locator('summary').click()
     assert details.get_attribute('open') is not None,(path,'evidence disclosure')
     interaction='real SHUGE template -> source link -> detail expanded'
    if path=='/projects/site-design-lab/shuge-source-crosswalk/':
     assert page.locator('main .work-card').count()==3,(path,'source cards missing')
     assert page.locator('main a[href^="https://www.shuge.org/view/"]').count()==3
     assert page.locator('main .status-line').count()==3
     assert 'UNVERIFIED' in page.locator('main .status-line').first.inner_text()
     assert page.locator('main .work-card details').first.get_attribute('open') is not None,(path,'standard template detail interaction did not open')
     response_json=page.request.get(base+path+'crosswalk.json')
     assert response_json.status==200,(path,'crosswalk json unreachable')
     crosswalk=response_json.json()
     assert len(crosswalk['rows'])==3
     assert all(r['archived_post_record']['status']=='VERIFIED' for r in crosswalk['rows'])
     assert all(r['external_page_observation']['status']=='VERIFIED' for r in crosswalk['rows'])
     assert all(r['institution_catalog_item']['status']=='UNVERIFIED' for r in crosswalk['rows'])
     assert crosswalk['corrected_prior_inference']['related_post_id']==124575
     interaction='three archived ID-to-URL matches -> archive holder unverified -> evidence expanded'
    if path=='/projects/site-design-lab/shuge-source-crosswalk/primary-catalog/':
     assert page.locator('article.template-reference').count()==1,(path,'standard reference template missing')
     assert page.locator('[data-audit-work]').count()==3,(path,'primary catalog work rows missing')
     assert page.locator('[data-citation-id]').count()==6,(path,'six citations missing')
     body_text=page.locator('article').inner_text()
     for key in ('子076-0004','Chinois 5563','史112-0007','297-0020','UNVERIFIED'):
      assert key in body_text,(path,'shelfmark or evidence boundary missing',key)
     audit_response=page.request.get(base+'/projects/site-design-lab/shuge-source-crosswalk/primary-catalog-audit.json')
     assert audit_response.status==200,(path,'audit JSON missing')
     audit=audit_response.json()
     assert audit['summary']['primary_repository_catalog_candidate_count']==4
     assert audit['summary']['citation_ids_occurring_in_citations_json_runs']==1
     assert audit['summary']['matching_shuge_to_exact_holder_scans_verified']==0
     assert all(row['claim_semantics']['status']=='UNVERIFIED' for row in audit['citation_audit'])
     interaction='four original catalog records -> six citation IDs -> original page mapping pending'
    if path=='/projects/site-design-lab/shuge-source-crosswalk/scan-locator/':
     assert page.locator('article.template-reference').count()==1,(path,'missing shared reference template')
     assert page.locator('[data-scan-work]').count()==3,(path,'scan holdings not rendered')
     assert page.locator('[data-scan-citation]').count()==6,(path,'citation hypotheses incomplete')
     assert page.locator('[data-scan-citation="SHUGE:p211203:1338"]').count()==1
     body_text=page.locator('article').inner_text()
     for word in ('C103160581800','C103160611900','f274','0 张','UNVERIFIED'):
      assert word in body_text,(path,'missing image locator or caveat',word)
     probe=page.request.get(base+'/projects/site-design-lab/shuge-source-crosswalk/scan-locator-audit.json')
     assert probe.status==200,(path,'sidecar JSON missing')
     ledger=probe.json()
     assert ledger['summary']['downloaded_original_image_binaries']==0
     assert ledger['summary']['verified_citation_claim_semantics']==0
     assert ledger['summary']['candidate_citation_ids']==6
     assert ledger['locator_hypothesis']['projection_is_forbidden']
     interaction='official viewer locators -> numeric offset hypothesis -> scan mapping remains unverified'
    if path=='/projects/yarvin-moldbug-cn/':
     # Content and interactive controls must coexist with the shared paper theme.
     page.wait_for_function("document.querySelector('#contextGrid')?.children.length > 0",timeout=10000)
     # P9: the 9 chapters and all 12 auxiliary sections must be reachable
     # from one grouped navigation in both desktop and mobile layouts.
     assert page.locator('#tocList .toc-list__group-label').count()==3,(path,'P9 grouped TOC headings missing')
     assert page.locator('#tocList a[href^="#"]').count()==21,(path,'P9 desktop TOC missing content')
     assert page.locator('#tocListDrawer .toc-list__group-label').count()==3,(path,'P9 mobile TOC headings missing')
     assert page.locator('#tocListDrawer a[href^="#"]').count()==21,(path,'P9 mobile TOC content missing')
     assert page.locator('.reader-transition__path').count()==3,(path,'P9 reading pathways missing')
     assert page.locator('.reader-transition__links a[href^="#"]').count()==12,(path,'P9 auxiliary links incomplete')
     bridge_gap=page.evaluate("""() => {
       const bridge=document.querySelector('.reader-transition');
       const context=document.getElementById('context-section');
       return Math.round(context.getBoundingClientRect().top-bridge.getBoundingClientRect().bottom);
     }""")
     if width==390:
      assert 20<=bridge_gap<=60,(path,'P9 excessive mobile bridge gap',bridge_gap)
     else:
      assert 20<=bridge_gap<=100,(path,'P9 desktop bridge gap',bridge_gap)
     targets=page.locator('#tocList a[href^="#"]').evaluate_all("(els)=>els.map(a=>a.getAttribute('href').slice(1))")
     assert len(set(targets))==21,(path,'P9 TOC duplicates',targets)
     missing=page.evaluate("(ids)=>ids.filter(id=>!document.getElementById(id))",targets)
     assert not missing,(path,'P9 dead anchor targets',missing)
     for section,context in (
       ('cathedral-section','背景与概念'),
       ('neocameralism-section','背景与概念'),
       ('source-ledger-section','证据与延伸'),
       ('tri-layer-section','证据与延伸'),
     ):
      page.evaluate("""id => {
        document.documentElement.style.scrollBehavior='auto';
        const target=document.getElementById(id);
        window.scrollTo(0,window.scrollY + target.getBoundingClientRect().top - 30);
      }""",section)
      page.wait_for_timeout(115)
      assert page.locator(f'#tocList a[href="#{section}"]').get_attribute('aria-current')=='location',(path,'P9 sidebar current section',section)
      assert page.locator(f'#tocListDrawer a[href="#{section}"]').get_attribute('aria-current')=='location',(path,'P9 drawer current section',section)
      assert page.locator('#tocList a[aria-current="location"]').count()==1,(path,'P9 ambiguous active TOC section',section)
      assert context in page.locator('#tocPosition').inner_text(),(path,'P9 location group not shown',section)
     if width==390:
      assert '三层原稿追溯' in page.locator('#floatingToc').get_attribute('aria-label'),(path,'P9 mobile location missing')
     page.locator('#btnToc').click()
     assert page.locator('#tocDrawer').is_visible(),(path,'P9 grouped TOC drawer did not open')
     assert page.locator('#tocListDrawer a[aria-current="location"]').count()==1,(path,'P9 drawer active row missing')
     page.locator('#btnTocClose').click()
     page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0,0)")
     page.wait_for_timeout(110)
     # Same source must drive the hero summary and rendered glossary.
     shown=int(page.locator('#statGlossary').inner_text().strip())
     glossary_count=page.locator('#glossaryGrid .glossary-card').count()
     assert shown==glossary_count and shown>0,(path,'glossary count drift',shown,glossary_count)
     # P4: a source page/anchor is not equivalent to a verified translation or claim.
     ledger_res=page.request.get(base+path+'content/source-ledger.json')
     assert ledger_res.status==200,(path,'source ledger JSON not served')
     ledger=ledger_res.json()
     assert ledger['audit']['chapter_total']==9
     assert ledger['audit']['located_source_pages']==10
     assert ledger['audit']['translation_paragraphs_verified']==0
     assert ledger['audit']['historical_political_claims_independently_verified']==0
     # P6: Spanish editorial original recovered, English publisher translation remains unavailable.
     p6_response=page.request.get(base+path+'content/three-layer-review.json')
     assert p6_response.status==200,(path,'P6 tri-layer sidecar not served')
     p6=p6_response.json()
     assert p6['audit']['spanish_original_article_retrieved'],(path,'P6 Spanish source not marked')
     assert not p6['audit']['english_421_version_retrieved'],(path,'P6 English edition asserted')
     assert p6['audit']['chinese_headings_mapped']==9,(path,'P6 9 title pairs missing')
     assert p6['audit']['three_layer_clause_cases']==3,(path,'P6 three quote paths missing')
     assert p6['audit']['human_approved_cases']==0,(path,'P6 human approval prematurely marked')
     assert p6['audit']['p7_preface_draft_paragraphs']==4
     assert p6['audit']['p7_editorial_decisions_approved']==0
     assert p6['audit']['p7_preface_paragraphs_published_to_article']==0
     assert p6['audit']['full_zh_translation_paragraphs_verified']==0
     assert p6['audit']['spanish_preface_present']
     assert not p6['audit']['chinese_preface_present_in_article']
     assert page.locator('#triLayerCases .tri-layer__case').count()==3,(path,'P6 no-JS cards missing')
     assert page.locator('#triLayerCases .tri-layer__case[data-human-approval="PENDING"]').count()==3
     for language in ('en','es','zh-CN'):
      assert page.locator(f'#triLayerCases .tri-layer__excerpt[lang="{language}"]').count()==3,(path,'P6 language lane missing',language)
     page.locator('#triLayerHeadings summary').click()
     assert page.locator('#triLayerHeadings').get_attribute('open') is not None,(path,'P6 chapter crosswalk not expandable')
     assert page.locator('#triLayerHeadings tbody tr').count()==9,(path,'P6 all heading rows missing')
     page.locator('#triLayerHeadings summary').click()
     # P7: candidate introduction and four decisions remain unapproved and outside the article.
     p7_res=page.request.get(base+path+'content/preface-draft-p7.json')
     assert p7_res.status==200,(path,'P7 draft sidecar missing')
     p7=p7_res.json()
     p7_audit=p7['audit']
     assert p7_audit['source_intro_narrative_paragraphs']==4
     assert p7_audit['source_repeated_pullquotes']==1
     assert p7_audit['chinese_preface_draft_paragraphs']==4
     assert p7_audit['draft_paragraphs_human_approved']==0
     assert p7_audit['editorial_decisions_approved']==0
     assert p7_audit['frozen_article_edits_applied']==0
     assert page.locator('#prefaceDraftParagraphs .preface-editorial__paragraph').count()==4,(path,'P7 cards missing')
     assert page.locator('#prefaceEditorialDecisions .preface-editorial__decision').count()==4,(path,'P7 decisions missing')
     first_preface=page.locator('#p7-preface-1')
     assert not first_preface.locator('.preface-editorial__zh-draft').is_visible(),(path,'P7 draft unexpectedly open')
     first_preface.locator('summary').click()
     assert first_preface.locator('.preface-editorial__zh-draft').is_visible(),(path,'P7 reviewer draft unavailable')
     assert '五年' in first_preface.locator('.preface-editorial__zh-draft').inner_text()
     assert not page.locator('#article').evaluate("(el)=>el.textContent.includes('这篇文章，我差不多拖了五年才动笔')"),(path,'P7 candidate silently published')
     first_preface.locator('summary').click()
     assert page.locator('#prefaceEditorialDecisions [data-approval="PENDING"]').count()==4
     assert page.locator('#sourceLedgerGrid .source-ledger__card').count()==9,(path,'missing no-JS provenance cards')
     # P5: source-quote excerpts are AI-preliminary, never a finished translation/claim verification.
     p5_res=page.request.get(base+path+'content/passage-alignments.json')
     assert p5_res.status==200,(path,'P5 passage sidecar missing')
     p5=p5_res.json()
     assert p5['audit']['candidate_pairs']==3,(path,'P5 pair count')
     assert p5['audit']['human_approved_pairs']==0,(path,'P5 human gate prematurely passed')
     assert p5['audit']['full_translation_paragraphs_verified']==0
     assert p5['audit']['political_historical_claims_verified']==0
     assert [x['chapter'] for x in p5['pairs']]==[5,7,9],(path,'P5 chapter identities changed')
     assert page.locator('#passageReviewList .passage-review__card').count()==3,(path,'P5 static cards missing')
     assert page.locator('#passage-review-ch9 a[href*="/2008/05/ol5-shortest-way-to-world-peace/"]').count()==1
     assert page.locator('#passage-review-ch7 a[href*="/2008/11/patchwork-positive-vision-part-1/"]').count()==1
     first_pair=page.locator('#passage-review-ch5')
     assert first_pair.locator('blockquote[lang="en"]').is_visible(),(path,'English quote unavailable')
     assert first_pair.locator('blockquote[lang="zh-CN"]').is_visible(),(path,'Chinese quote unavailable')
     first_pair.locator('details summary').click()
     assert first_pair.locator('details').get_attribute('open') is not None,(path,'Chinese full quote not expandable')
     first_pair.locator('details summary').click()
     assert page.locator('#sourceLedgerGrid .source-ledger__card:not([hidden])').count()==9
     page.locator('#ledgerState').select_option('PASSAGE_LOCATED')
     assert page.locator('#sourceLedgerGrid .source-ledger__card:not([hidden])').count()==3,(path,'passage-only filter incorrect')
     page.locator('#ledgerQuery').fill('国际法')
     assert page.locator('#sourceLedgerGrid .source-ledger__card:not([hidden])').count()==1,(path,'chapter keyword filter incorrect')
     page.locator('#ledgerQuery').fill('no-such-item-20261013')
     assert page.locator('#sourceLedgerGrid .source-ledger__card:not([hidden])').count()==0,(path,'empty source filter incorrect')
     page.locator('#ledgerState').select_option('all')
     page.locator('#ledgerQuery').fill('')
     assert page.locator('#sourceLedgerGrid .source-ledger__card:not([hidden])').count()==9,(path,'source filter restore failed')
     assert page.locator('#source-ledger-ch9 [data-source-id="S06"]').count()==1,(path,'world peace source not mapped')
     assert page.locator('#source-ledger-ch7 [data-source-id="S08"]').count()==1,(path,'Patchwork source not mapped')
     assert page.locator('#searchOverlay').is_hidden(),(path,'search overlay visible on load')
     assert page.locator('#tocDrawer').is_hidden(),(path,'TOC drawer visible on load')
     assert page.locator('#heroStars').count()==0,(path,'old starfield survived')
     assert page.locator('.article .article-h2').count()>=9,(path,'article chapters missing')
     assert metrics['bg']=='rgb(248, 247, 244)',(path,'warm site background missing',metrics['bg'])
     assert page.locator('.hero').is_visible(),(path,'hero not rendered')
     assert page.locator('.hero').evaluate("(el)=>el.getBoundingClientRect().height")<650,(path,'hero consumes full viewport')
     assert page.locator('.hero__cta .btn--primary').get_attribute('href')=='#mencius-moldbug',(path,'start reading points to missing section')
     assert page.locator('.reader-transition').count()==1,(path,'translation-to-research boundary missing')
     assert page.locator('.diagram-caption').count()>=3,(path,'diagram caveats missing')
     assert page.locator('.cathedral-diagram__arrows').is_hidden(),(path,'diagram arrows still overlap nodes')
     core_box=page.locator('.cathedral-diagram__core').bounding_box()
     node_box=page.locator('.cathedral-diagram__node--right').bounding_box()
     assert core_box and node_box and core_box['y'] >= node_box['y'] + node_box['height'] - 2,(path,'diagram core overlaps node',core_box,node_box)
     assert page.locator('#sourcesGrid .source-block li em').count()>=4,(path,'source-title italics not rendered')
     chapter_counter=page.locator('.article > h2.article-h2').first.evaluate("(el)=>getComputedStyle(el,'::before').content")
     assert 'CHAPTER ' in chapter_counter and 'counter(yarvin-chapter' in chapter_counter,(path,'chapter hierarchy missing',chapter_counter)
     assert page.locator('.compare-table[tabindex="0"]').count()==1,(path,'comparison horizontal reading region missing')
     assert page.locator('.article-figure:has(img[src=""])').first.is_hidden(),(path,'empty image placeholder showing')
     page.locator('#btnSearch').click()
     assert page.locator('#searchOverlay').is_visible(),(path,'search did not open',page.evaluate("""() => ({
       aria:document.getElementById('btnSearch').getAttribute('aria-expanded'),
       overlayHidden:document.getElementById('searchOverlay').hidden,
       display:getComputedStyle(document.getElementById('searchOverlay')).display,
       context:document.getElementById('contextGrid').textContent.slice(0,180),
       appInitialized:!!window.__yarvinApp, searchButtonListeners:'see aria expansion',
       src:document.querySelector('script[src*="app.js"]')?.src
     })"""),errors)
     assert page.locator('#btnSearch').get_attribute('aria-expanded')=='true'
     assert page.locator('#btnSearchClose').is_visible(),(path,'P11 explicit search close missing')
     assert page.locator('#searchInput').get_attribute('aria-controls')=='searchResults'
     assert page.evaluate("document.querySelector('.layout').inert"),(path,'P11 dialog background not inert')
     assert page.evaluate("document.activeElement.id==='searchInput'"),(path,'P11 search initial focus')
     page.keyboard.press('Escape')
     assert page.locator('#searchOverlay').is_hidden(),(path,'search did not close')
     assert not page.evaluate("document.querySelector('.layout').inert"),(path,'P11 inert state not restored')
     assert page.locator('#btnSearch').get_attribute('aria-expanded')=='false'
     assert page.evaluate("document.activeElement.id==='btnSearch'"),(path,'P11 Escape did not restore focus')
     # The reader promises arrows and Enter; exercise them as real keyboard actions.
     page.locator('#btnSearch').click()
     page.locator('#searchInput').fill('Patchwork')
     page.wait_for_function("document.querySelectorAll('#searchResults .search-result').length > 0",timeout=6000)
     first_href=page.locator('#searchResults .search-result').first.get_attribute('data-href')
     assert '匹配' in page.locator('#searchResultCount').inner_text(),(path,'P11 result status not announced')
     assert page.locator('#searchResultCount').get_attribute('aria-live')=='polite'
     page.keyboard.press('Shift+Tab')
     assert page.evaluate("document.activeElement.id==='btnSearchClose'"),(path,'P11 Shift+Tab missed close')
     page.keyboard.press('Shift+Tab')
     assert page.evaluate("document.activeElement.classList.contains('search-result')"),(path,'P11 modal focus escaped before last result')
     page.keyboard.press('Tab')
     assert page.evaluate("document.activeElement.id==='btnSearchClose'"),(path,'P11 dialog Tab wrap failed')
     page.locator('#searchInput').focus()
     page.locator('#searchInput').press('ArrowDown')
     assert page.evaluate("document.activeElement.classList.contains('search-result')"),(path,'ArrowDown did not focus search result')
     page.keyboard.press('Enter')
     assert page.locator('#searchOverlay').is_hidden(),(path,'Enter did not close search')
     assert page.evaluate('window.location.hash')=='#'+first_href,(path,'Enter did not navigate to result')
     page.wait_for_function("(id)=>document.activeElement.id===id || document.activeElement.closest('#'+id)!==null",arg=first_href,timeout=5000)
     # The same result must still focus the chapter when hashchange cannot fire.
     page.locator('#btnSearch').click()
     page.locator('#searchInput').fill('Patchwork')
     page.wait_for_function("document.querySelectorAll('#searchResults .search-result').length > 0",timeout=6000)
     page.locator(f'#searchResults .search-result[data-href="{first_href}"]').first.click()
     page.wait_for_function("(id)=>document.activeElement.id===id || document.activeElement.closest('#'+id)!==null",arg=first_href,timeout=5000)
     assert page.locator('#searchOverlay').is_hidden(),(path,'P11 same-hash result failed to close')
     page.locator('#btnSearch').click()
     page.locator('#searchInput').fill('this-phrase-will-not-match-xyzzq')
     page.wait_for_function("document.getElementById('searchResultCount').textContent.includes('没有匹配项')",timeout=5000)
     page.locator('#btnSearchClose').click()
     assert page.evaluate("document.activeElement.id==='btnSearch'"),(path,'P11 close button did not restore trigger')
     # P12: TOC is a true modal, with a labelled focus boundary and restored state.
     page.locator('#btnToc').click()
     assert page.locator('#tocDrawer').is_visible(),(path,'TOC did not open')
     assert page.locator('#tocDrawer').get_attribute('aria-labelledby')=='tocDrawerLabel'
     assert page.locator('#tocDrawer').get_attribute('aria-describedby')=='tocDrawerIntro'
     assert page.evaluate("document.activeElement.id==='btnTocClose'"),(path,'P12 TOC initial focus missing')
     assert page.evaluate("document.querySelector('.layout').inert"),(path,'P12 TOC background not inert')
     assert page.evaluate("document.getElementById('searchOverlay').inert"),(path,'P12 search is not isolated behind TOC')
     page.keyboard.press('Shift+Tab')
     assert page.evaluate("document.activeElement.getAttribute('href')==='#reading-paths'"),(path,'P12 drawer reverse tab escaped')
     page.keyboard.press('Tab')
     assert page.evaluate("document.activeElement.id==='btnTocClose'"),(path,'P12 drawer tab did not wrap')
     page.keyboard.press('Control+k')
     assert page.locator('#searchOverlay').is_hidden(),(path,'P12 nested search dialog opened behind TOC')
     assert page.locator('#tocDrawer').is_visible()
     page.keyboard.press('Escape')
     assert page.locator('#tocDrawer').is_hidden(),(path,'P12 TOC Escape did not close')
     assert not page.evaluate("document.querySelector('.layout').inert"),(path,'P12 TOC inert state not restored')
     assert not page.evaluate("document.getElementById('searchOverlay').inert"),(path,'P12 search inert state not restored')
     assert page.evaluate("document.activeElement.id==='btnToc'"),(path,'P12 TOC Escape did not restore trigger')
     page.locator('#btnToc').click()
     page.locator('#tocListDrawer a[href="#cathedral-section"]').click()
     assert page.locator('#tocDrawer').is_hidden(),(path,'P12 TOC link did not close')
     page.wait_for_function("document.activeElement.closest('#cathedral-section')!==null",timeout=5000)
     assert page.evaluate("location.hash")=='#cathedral-section',(path,'P12 TOC link did not navigate')
     assert not page.evaluate("document.querySelector('.layout').inert"),(path,'P12 TOC link left page inert')
     assert page.locator('.compare-table caption').count()==1,(path,'P12 comparison table caption missing')
     assert page.locator('.tri-layer__table caption').count()==1,(path,'P12 heading table caption missing')
     assert page.locator('.compare-table th[scope="col"]').count()==3
     assert page.locator('.tri-layer__table th[scope="col"]').count()==4
     assert page.locator('.compare-table th[scope="row"]').count()==6
     assert page.locator('.tri-layer__table th[scope="row"]').count()==9
     # P8 mainline design contract: all themes must visibly affect content, while the
     # unified site chrome and its green active controls remain stable.
     def reader_visual_state():
      return page.evaluate("""() => {
       const eyebrow=document.querySelector('.hero__eyebrow');
       const quote=document.querySelector('.article .article-quote');
       const meta=document.querySelector('.article .article-meta');
       const article=document.querySelector('.article');
       const style=e=>getComputedStyle(e);
       return {
        theme:document.documentElement.dataset.theme,
        mode:document.documentElement.dataset.readingMode,
        eyebrow:style(eyebrow).color,
        quoteBg:style(quote).backgroundColor,
        quoteBorder:style(quote).borderLeftColor,
        metaBorder:style(meta).borderLeftColor,
        fontSize:style(article).fontSize,
        lineHeight:parseFloat(style(article).lineHeight),
        activeThemeButtons:document.querySelectorAll('.toolbar__btn[data-theme].is-active').length,
        activeModeButtons:document.querySelectorAll('.toolbar__btn[data-reading-mode].is-active').length
       };
      }""")
     baseline=reader_visual_state()
     assert baseline['theme']=='cathedral' and baseline['mode']=='annotated',(path,'unexpected reader defaults',baseline)
     assert baseline['eyebrow']=='rgb(41, 75, 64)',(path,'cathedral emphasis drift',baseline)
     assert baseline['quoteBg']=='rgb(248, 247, 244)',(path,'cathedral paper surface drift',baseline)
     assert baseline['quoteBorder']=='rgb(153, 91, 63)',(path,'cathedral quote border drift',baseline)
     assert baseline['metaBorder']=='rgb(41, 75, 64)',(path,'cathedral metadata marker drift',baseline)
     assert baseline['fontSize']=='17px' and abs(baseline['lineHeight']-33.15)<0.2,(path,'annotated reading rhythm drift',baseline)
     assert baseline['activeThemeButtons']==1 and baseline['activeModeButtons']==1,(path,'default toolbar state',baseline)

     page.locator('button.toolbar__btn[data-theme="patchwork"]').click()
     patchwork=reader_visual_state()
     assert patchwork['theme']=='patchwork',(path,'Patchwork theme state missing',patchwork)
     assert patchwork['eyebrow']=='rgb(153, 91, 63)',(path,'Patchwork content accent ignored',patchwork)
     assert patchwork['quoteBg']=='rgb(255, 255, 255)',(path,'Patchwork paper surface ignored',patchwork)
     assert patchwork['quoteBorder']=='rgb(153, 91, 63)',(path,'Patchwork quote border drift',patchwork)
     assert patchwork['activeThemeButtons']==1 and patchwork['activeModeButtons']==1,(path,'Patchwork toolbar state',patchwork)

     page.locator('button.toolbar__btn[data-theme="ink"]').click()
     ink=reader_visual_state()
     assert ink['theme']=='ink',(path,'Ink theme state missing',ink)
     assert ink['eyebrow']=='rgb(41, 50, 46)',(path,'Ink content accent ignored',ink)
     assert ink['quoteBg']=='rgb(248, 247, 244)',(path,'Ink paper surface drift',ink)
     assert ink['quoteBorder']=='rgb(41, 50, 46)',(path,'Ink quote border ignored',ink)
     assert ink['metaBorder']=='rgb(41, 50, 46)',(path,'Ink metadata marker ignored',ink)
     assert ink['activeThemeButtons']==1 and ink['activeModeButtons']==1,(path,'Ink toolbar state',ink)

     page.locator('button.toolbar__btn[data-theme="cathedral"]').click()
     page.locator('button.toolbar__btn[data-reading-mode="immersive"]').click()
     immersive=reader_visual_state()
     assert immersive['mode']=='immersive' and immersive['fontSize']=='19px',(path,'immersive font size ignored',immersive)
     assert abs(immersive['lineHeight']-38.95)<0.2,(path,'immersive line height ignored',immersive)
     assert immersive['activeModeButtons']==1,(path,'immersive toolbar state',immersive)

     page.locator('button.toolbar__btn[data-reading-mode="compact"]').click()
     compact=reader_visual_state()
     assert compact['mode']=='compact' and compact['fontSize']=='16px',(path,'compact font size ignored',compact)
     assert abs(compact['lineHeight']-26.4)<0.2,(path,'compact line height ignored',compact)
     assert compact['activeModeButtons']==1,(path,'compact toolbar state',compact)

     page.locator('button.toolbar__btn[data-reading-mode="annotated"]').click()
     restored=reader_visual_state()
     assert restored['theme']=='cathedral' and restored['mode']=='annotated',(path,'reader controls did not restore defaults',restored)
     assert restored['fontSize']=='17px' and abs(restored['lineHeight']-33.15)<0.2,(path,'annotated mode did not restore',restored)
     interaction='P8 visual theme states: cathedral -> patchwork -> ink -> cathedral; annotated -> immersive -> compact -> annotated; computed tokens and active controls verified'
     if width==390:
      page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0,document.getElementById('glossary-section').offsetTop)")
      page.wait_for_timeout(170)
      assert page.locator('#floatingToc').is_visible(),(path,'floating mobile TOC missing while reading')
      page.locator('#floatingToc').click()
      assert page.locator('#tocDrawer').is_visible(),(path,'floating TOC did not open drawer')
      assert page.locator('#floatingToc').get_attribute('aria-expanded')=='true'
      page.keyboard.press('Escape')
      assert page.locator('#tocDrawer').is_hidden(),(path,'floating TOC Escape failed')
      assert page.locator('#floatingToc').get_attribute('aria-expanded')=='false'
     else:
      assert page.locator('#floatingToc').is_hidden(),(path,'mobile button exposed on desktop')
     page.locator('.hero__cta .btn--primary').click()
     assert page.evaluate('window.location.hash')=='#mencius-moldbug',(path,'start reading navigation failed')
     page.wait_for_function("document.activeElement.id==='mencius-moldbug'",timeout=5000)
     # An explicit deep link and keyboard focus must survive a fresh page load.
     page.goto(base+path+'#source-ledger-section',wait_until='domcontentloaded')
     page.wait_for_function("document.activeElement.closest('#source-ledger-section')!==null",timeout=5000)
     assert page.locator('#source-ledger-section h2').get_attribute('tabindex')=='-1',(path,'section heading not keyboard focusable')
     assert page.evaluate('location.hash')=='#source-ledger-section'
     page.evaluate("localStorage.setItem('yarvin-last-location-p10','source-ledger-section')")
     page.goto(base+path,wait_until='domcontentloaded')
     resume=page.locator('#resumeReading')
     assert resume.is_visible(),(path,'P10 resume link missing')
     assert resume.get_attribute('href')=='#source-ledger-section'
     resume.click()
     page.wait_for_function("document.activeElement.closest('#source-ledger-section')!==null",timeout=5000)
     assert page.evaluate('location.hash')=='#source-ledger-section',(path,'resume did not navigate')
     # P13: direct deep links open their native disclosure, focus summary and
     # make original Chinese/Spanish text available to keyboard readers.
     assert page.locator('#passageReviewList .passage-review__details').count()==3
     labels=page.locator('#passageReviewList .passage-review__details summary').all_inner_texts()
     assert len(set(labels))==3,(path,'P13 indistinguishable quote disclosure labels',labels)
     for region,hint in (('.compare-table','neocameralismTableHint'),('.tri-layer__table','triLayerTableHint')):
      assert page.locator(region).get_attribute('aria-describedby')==hint,(path,'P13 table hint disconnected',region)
      assert page.locator('#'+hint).is_visible() if region=='.compare-table' else page.locator('#'+hint).count()==1
     page.goto(base+path+'#passage-details-ch7',wait_until='domcontentloaded')
     page.wait_for_function("""() => {
       const el=document.getElementById('passage-details-ch7');
       return el?.open && document.activeElement===el.querySelector(':scope > summary');
     }""",timeout=5000)
     assert page.locator('#passage-details-ch7 blockquote').is_visible(),(path,'P13 deep-linked quotation remained collapsed')
     page.evaluate("location.hash='#p7-preface-3'")
     page.wait_for_function("""() => {
       const el=document.getElementById('p7-preface-3');
       return el?.open && document.activeElement===el.querySelector(':scope > summary');
     }""",timeout=5000)
     assert page.locator('#p7-preface-3 .preface-editorial__zh-draft').is_visible(),(path,'P13 pending preface deep link remained hidden')
     page.evaluate("location.hash='#triLayerHeadings'")
     page.wait_for_function("""() => {
       const el=document.getElementById('triLayerHeadings');
       return el?.open && document.activeElement===el.querySelector(':scope > summary');
     }""",timeout=5000)
     if width==390:
      for region in ('.tri-layer__table','.compare-table'):
       table=page.locator(region)
       table.scroll_into_view_if_needed()
       table.evaluate("(el)=>el.scrollLeft=0")
       table.focus()
       page.keyboard.press('ArrowRight')
       page.wait_for_timeout(260)
       geometry=table.evaluate("""el=>({left:el.scrollLeft,scrollWidth:el.scrollWidth,clientWidth:el.clientWidth,
        tableWidth:Math.round(el.querySelector('table').getBoundingClientRect().width),
        tableMinWidth:getComputedStyle(el.querySelector('table')).minWidth})""")
       assert geometry['scrollWidth']>geometry['clientWidth'],(path,'P13 table not overflowed despite guidance',region,geometry)
       assert geometry['left']>0,(path,'P13 ArrowRight did not scroll focused table',region,geometry)
       page.keyboard.press('End')
       page.wait_for_timeout(60)
       final=table.evaluate("(el)=>el.scrollLeft")
       assert final>=geometry['left'],(path,'P13 End did not advance table',region,geometry,final)
       page.keyboard.press('Home')
       page.wait_for_timeout(60)
       assert table.evaluate("(el)=>el.scrollLeft")==0,(path,'P13 Home failed to reset table',region)
     interaction='P13 unique disclosure labels + 3 direct hash expansions + scrollable research tables'
     interaction+=' + P11 search modal focus, live result counts, repeated deep links + P10 opt-in resume'
     if width==390:
      # 320 CSS px is equivalent to a 400%-zoomed 1280px browser layout.
      old_viewport=page.viewport_size.copy()
      page.set_viewport_size({'width':320,'height':720})
      page.emulate_media(reduced_motion='reduce')
      assert page.evaluate("getComputedStyle(document.documentElement).scrollBehavior")=='auto',(path,'P11 reduced-motion smooth scroll persisted')
      page.locator('#btnSearch').click()
      page.locator('#searchInput').fill('Patchwork')
      page.wait_for_function("document.querySelectorAll('#searchResults .search-result').length > 0",timeout=6000)
      bounds=page.evaluate("""() => {
       const r=document.querySelector('.search-overlay__panel').getBoundingClientRect();
       const x=document.querySelector('#btnSearchClose').getBoundingClientRect();
       return {screen:innerWidth,doc:document.documentElement.scrollWidth,
        left:r.left,right:r.right,top:r.top,bottom:r.bottom,closeRight:x.right};
      }""")
      assert bounds['doc']<=320+5,(path,'P11 zoomed page horizontal overflow',bounds)
      assert bounds['left']>=0 and bounds['right']<=320+1,(path,'P11 zoomed search panel clipped',bounds)
      assert bounds['bottom']<=720+2 and bounds['closeRight']<=320+1,(path,'P11 zoomed dialog close not accessible',bounds)
      page.screenshot(path=str(out/'yarvin-p11-search-320-reduced-motion.png'),full_page=False)
      page.locator('#btnSearchClose').click()
      # The 21-link TOC remains reachable and scrollable at 320 CSS pixels.
      page.locator('#btnToc').click()
      toc_bounds=page.evaluate("""() => {
       const panel=document.querySelector('.toc-drawer__panel');
       const r=panel.getBoundingClientRect();
       const close=document.querySelector('#btnTocClose').getBoundingClientRect();
       return {screen:innerWidth,doc:document.documentElement.scrollWidth,
        left:r.left,right:r.right,top:r.top,bottom:r.bottom,
        closeRight:close.right,scroll:panel.scrollHeight,client:panel.clientHeight};
      }""")
      assert toc_bounds['doc']<=325,(path,'P12 narrow TOC page overflow',toc_bounds)
      assert toc_bounds['left']>=0 and toc_bounds['right']<=321,(path,'P12 narrow TOC clipped horizontally',toc_bounds)
      assert toc_bounds['bottom']<=722 and toc_bounds['closeRight']<=321,(path,'P12 narrow TOC close inaccessible',toc_bounds)
      assert toc_bounds['scroll']>toc_bounds['client'],(path,'P12 long TOC not independently scrollable',toc_bounds)
      page.locator('#tocListDrawer a[href="#reading-paths"]').scroll_into_view_if_needed()
      assert page.evaluate("document.querySelector('.toc-drawer__panel').scrollTop")>0,(path,'P12 TOC could not scroll to final item')
      page.screenshot(path=str(out/'yarvin-p12-toc-320-reduced-motion.png'),full_page=False)
      page.keyboard.press('Escape')
      assert page.locator('#tocDrawer').is_hidden()
      assert page.evaluate("document.activeElement.id==='btnToc'"),(path,'P12 narrow TOC lost focus on close')
      page.emulate_media(reduced_motion='no-preference')
      page.set_viewport_size(old_viewport)
    if path=='/site-map/':
     page.locator('details.archive').first.locator('summary').click()
     assert page.locator('details.archive').first.get_attribute('open') is not None
     assert page.locator('main a[href^="/src/"]').count()==0
     assert page.locator('main a[href="/content-index/"]').count()==1
     interaction='directory section -> expand reader links'
    d=page.locator('details.site-local').first
    if d.count():
     d.locator('summary').click();assert d.get_attribute('open') is not None
     d.locator('summary').click()
    assert not errors,(path,width,'script errors',errors)
    if path=='/projects/yarvin-moldbug-cn/':
     page.evaluate("""offset => {
       document.documentElement.style.scrollBehavior='auto';
       const section=document.querySelector('.reader-transition');
       window.scrollTo(0,section.getBoundingClientRect().top + window.scrollY - offset);
     }""",92 if width==1440 else 16)
     page.wait_for_timeout(100)
     page.screenshot(path=str(out/f'yarvin-p9-reading-bridge-{width}.png'),full_page=False)
     if width==390:
      assert page.locator('#floatingToc').is_visible(),(path,'P9 mobile TOC not reachable after article')
      page.locator('#floatingToc').click()
      assert page.locator('#tocDrawer').is_visible()
      page.screenshot(path=str(out/'yarvin-p9-mobile-grouped-toc-390.png'),full_page=False)
      page.locator('#btnTocClose').click()
     page.evaluate("""offset => {
       document.documentElement.style.scrollBehavior='auto';
       const section=document.getElementById('preface-draft-section');
       window.scrollTo(0, section.getBoundingClientRect().top + window.scrollY - offset);
     }""",90 if width==1440 else 16)
     page.wait_for_timeout(95)
     page.screenshot(path=str(out/f'yarvin-p7-preface-editorial-{width}.png'),full_page=False)
     page.evaluate("""offset => {
       document.documentElement.style.scrollBehavior='auto';
       const section=document.getElementById('tri-layer-section');
       window.scrollTo(0, section.getBoundingClientRect().top + window.scrollY - offset);
     }""",95 if width==1440 else 18)
     page.wait_for_timeout(90)
     page.screenshot(path=str(out/f'yarvin-p6-three-layer-{width}.png'),full_page=False)
     page.evaluate("""offset => {
       document.documentElement.style.scrollBehavior='auto';
       const section=document.getElementById('passage-review-section');
       window.scrollTo(0, section.getBoundingClientRect().top + window.scrollY - offset);
     }""",95 if width==1440 else 18)
     page.wait_for_timeout(90)
     page.screenshot(path=str(out/f'yarvin-p5-passage-review-{width}.png'),full_page=False)
     page.evaluate("""offset => {
       document.documentElement.style.scrollBehavior='auto';
       const section=document.getElementById('source-ledger-section');
       window.scrollTo(0, section.getBoundingClientRect().top + window.scrollY - offset);
     }""",100 if width==1440 else 22)
     page.wait_for_timeout(90)
     page.screenshot(path=str(out/f'yarvin-source-ledger-{width}.png'),full_page=False)
     page.locator('#cathedral-section').scroll_into_view_if_needed()
     page.screenshot(path=str(out/f'yarvin-diagram-{width}.png'),full_page=False)
     page.locator('#passage-details-ch7').evaluate("(el)=>el.open=true")
     page.locator('#passage-details-ch7').scroll_into_view_if_needed()
     page.screenshot(path=str(out/f'yarvin-p13-expanded-source-{width}.png'),full_page=False)
     page.locator('#sources-section').scroll_into_view_if_needed()
     page.screenshot(path=str(out/f'yarvin-sources-{width}.png'),full_page=False)
    if path in ('/posts/site-design-evidence-layers.html','/projects/site-design-lab/','/content-index/','/projects/site-design-lab/shuge-evidence-exhibition/','/projects/site-design-lab/shuge-source-register/','/projects/site-design-lab/shuge-source-crosswalk/','/projects/site-design-lab/shuge-source-crosswalk/primary-catalog/','/projects/site-design-lab/shuge-source-crosswalk/scan-locator/','/projects/yarvin-moldbug-cn/'):
     page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0,0)")
     page.wait_for_timeout(100)
    if path in ('/','/about.html','/projects/','/projects/shuge-exhibition-v1.0/rooms/room2/','/posts/site-design-evidence-layers.html','/projects/site-design-lab/','/content-index/','/projects/site-design-lab/shuge-evidence-exhibition/','/projects/site-design-lab/shuge-source-register/','/projects/site-design-lab/shuge-source-crosswalk/','/projects/site-design-lab/shuge-source-crosswalk/primary-catalog/','/projects/site-design-lab/shuge-source-crosswalk/scan-locator/','/projects/yarvin-moldbug-cn/'):
     page.screenshot(path=str(out/f'{i}-{width}.png'),full_page=False)
    results.append({'path':path,'viewport':width,'http':response.status,'title':page.title(),'metrics':metrics,'interaction':interaction,'script_errors':errors})
    page.close()
  # Keyboard dialogs, destination focus and native history of the Yarvin reader (from PR #41).
  for width in (1440,390):
   check_reader_focus(browser,base,width,out)
  print('YARVIN_FOCUS_SCENARIOS PASS')
  check_research_terminal_login(browser,root)
  check_project_cinema(browser,base)
  check_spacex_reader(browser,base)
  # Every page in the sitemap must fit a phone screen. PR checks fail on this;
  # a production deploy only reports it, so a cosmetic issue cannot block publishing.
  # A squeezed header means it became a column of a page whose <body> is a row (body_is_row in build_site.py).
  # On the way: no page may stop with a script error, ask this site for a file that is not there, draw a link
  # that leads nowhere, or show readers the word undefined and other leftovers of templates and Markdown.
  # (check_links.py reads the pages as they are written; here their scripts have run.)
  # No table may have a crushed column, on a phone or on a wide screen (CRUSHED).
  # No text may have the colour of its background (UNSEEN).
  overflow=[];squeezed=[];crushed=[];unseen=[];broken=[];drawn=set()
  listed=re.findall(r'<loc>https://conanxin\.github\.io([^<]*)</loc>',(root/'sitemap.xml').read_text(encoding='utf-8'))
  page=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1)
  page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) else r.abort())
  for width,found in ((15,['远超预期']),(90,[])):  # the measure itself: a bad table inside a folded part, and a good one
   page.set_content(f'<details><table style="table-layout:fixed;width:300px"><tr><td style="width:{width}px;padding:0;overflow-wrap:anywhere">远超预期<td>x</table></details>')
   assert page.evaluate(CRUSHED)==found,('crushed column measure',width)
  page.set_content('<table style="table-layout:fixed;width:300px"><tr><th style="width:40px;padding:0;overflow-wrap:anywhere">PLACES<th>PLACES</table>')
  assert page.evaluate(CRUSHED)==['PLACES'],'a word broken in a column head'
  page.set_content('<p>SHUGE:p<post_id>:<page_seq></p><circle r="5"/><code>[object Object]</code><p>&lt;post_id&gt;</p><svg><circle r="5"/></svg>')
  assert page.evaluate(RENDERED)[2]==['[object Object]','swallowed <post_id>','swallowed <page_seq>'],'texts that readers do not see'
  page.set_content('<div style="background:#111"><p style="color:#222">dark on dark</p><p style="color:#ddd">fine</p></div><p style="background:linear-gradient(#000,#111);color:#222">dark on a gradient</p><p style="opacity:.3">switched off</p>')
  assert page.evaluate(UNSEEN)==['dark on dark','dark on a gradient'],'text that cannot be told from its background'
  current='';site=Site(root)
  page.on('pageerror',lambda e:broken.append((current,'script error',str(e).split('\n')[0][:160])))
  page.on('response',lambda r:broken.append((current,r.status,r.url[len(base):])) if r.status>=400 and r.url.startswith(base) else None)
  for path in listed:
   current=path
   page.goto(base+path,wait_until='load',timeout=25000)
   page.wait_for_timeout(200)
   links,ids,marks=page.evaluate(RENDERED)
   broken+=[(path,'shown to readers',m) for m in marks]
   drawn.update((path,a) for a in links);site.page(locate(root,path)).ids.update(ids)
   scroll,header=page.evaluate("[document.documentElement.scrollWidth,document.querySelector('.site-header')?.getBoundingClientRect().width??390]")
   if scroll>395:overflow.append((path,scroll))
   if header<290:squeezed.append((path,round(header)))
   for width in (1280,1024,390):
    page.set_viewport_size({'width':width,'height':844})
    crushed+=[(path,width,text) for text in page.evaluate(CRUSHED)]
   unseen+=[(path,text) for text in page.evaluate(UNSEEN)[:3]]
  page.close()
  archived=lambda path:path.lstrip('/').startswith(ARCHIVED)
  broken=[b for b in broken if not archived(b[0])]
  crushed=[c for c in crushed if not archived(c[0])]
  broken+=[(path,wrong,a[len(base):]) for path,a in sorted(drawn) if a.startswith(base) and not archived(path) and (wrong:=site.problem(f'https://{SITE}'+a[len(base):]))]
  print('PAGE_ERROR_SCAN',len(listed),'pages,',len(drawn),'links, broken:',broken or 'none')
  print('PHONE_WIDTH_SCAN',len(listed),'pages, overflow:',overflow or 'none',', squeezed header:',squeezed or 'none')
  print('TABLE_COLUMN_SCAN',len(listed),'pages, crushed columns:',crushed or 'none')
  print('READABLE_TEXT_SCAN',len(listed),'pages, text like its background:',unseen or 'none')
  if os.environ.get('STRICT_PHONE_WIDTH')=='true':
   assert not overflow,('phone horizontal overflow',overflow)
   assert not squeezed,('header squeezed into a column',squeezed)
   assert not crushed,('table columns with one character to the line',crushed)
   assert not unseen,('text that cannot be told from its background',unseen)
   assert not broken,('pages with errors or dead links',broken)
  browser.close()
finally:server.terminate()
report={'checked':len(results),'checks':'PASS','browser':'Chromium / Playwright','external_requests':'blocked for local render checks','remote_account_actions':0,'results':results}
(out/'checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False))
print('SCREENSHOTS_AND_REPORT='+str(out))
