"""What the browser checks measure on a page. Each constant is a function that runs inside the page.

Used by verify_site_browser.py (Chromium) and verify_other_browsers.py (Firefox and WebKit, the engine of Safari)."""
# Links, ids, and leftovers of templates and Markdown that readers would see.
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
# characters, and three lines or more. No cell may break inside a short word (PLACE/S, p000/1); long file names,
# paths and codes may break. Folded and hidden parts are opened first, readers open them too.
CRUSHED=r"""()=>{
  document.querySelectorAll('details').forEach(d=>d.open=true);
  document.querySelectorAll('[hidden]').forEach(e=>{if(e.querySelector('table'))e.hidden=false});
  return [...document.querySelectorAll('table')].filter(t=>t.offsetParent).flatMap(t=>{
    const cell=[...t.querySelectorAll('th,td')].find(c=>{
      const s=getComputedStyle(c),size=parseFloat(s.fontSize),text=document.createRange();text.selectNodeContents(c);
      return c.innerText.trim().length>3&&c.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight)<size*2
        &&text.getBoundingClientRect().height>size*3.6;
    });
    const broken=[...t.querySelectorAll('th,td')].flatMap(c=>{
      const text=document.createTreeWalker(c,NodeFilter.SHOW_TEXT),found=[];
      for(let n;n=text.nextNode();)for(const m of n.data.matchAll(c.tagName==='TH'?/[A-Za-z0-9]{2,12}/g:/(?<![\w./-])[A-Za-z0-9]{2,12}(?![\w./-])/g)){
        const word=document.createRange();word.setStart(n,m.index);word.setEnd(n,m.index+m[0].length);
        // WebKit adds an empty box at the end of the line above
        if(new Set([...word.getClientRects()].filter(r=>r.width).map(r=>Math.round(r.top))).size>1)found.push(m[0]);
      }
      return found;
    });
    return [...(cell?[cell.innerText.trim().slice(0,20)]:[]),...broken.slice(0,3)];
  });
}"""
# A table or list that readers see empty although the page holds its rows: a script has hidden every one of them.
EMPTIED=r"""()=>[...document.querySelectorAll('tbody,ul,ol')].filter(box=>{
  const rows=[...box.children],seen=box.tagName==='TBODY'?box.closest('table'):box;
  return rows.length>2&&seen.checkVisibility()&&!rows.some(r=>r.getClientRects().length)&&box.textContent.trim().length>20;
}).map(box=>box.textContent.trim().replace(/\s+/g,' ').slice(0,30))"""
