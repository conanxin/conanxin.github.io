// ============================================
// SpaceX Mars WBW Chinese page - app.js
// No frameworks, no build, native browser only
// ============================================

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

// ====== State ======
const READING_MODE_KEY = "wbw-reading-mode";
const VALID_READING_MODES = ["immersive", "annotated", "compact"];

const state = {
  theme: localStorage.getItem('wbw-theme') || 'deep-space',
  readingMode: (() => {
    const saved = localStorage.getItem(READING_MODE_KEY);
    return VALID_READING_MODES.includes(saved) ? saved : 'immersive';
  })(),
  data: { sections: [], glossary: [], timeline: [], sources: {} }
};

// ====== Markdown renderer (minimal, no external dep) ======
function renderMarkdown(md) {
  if (!md) return '';
  const lines = md.split('\n');
  const out = [];
  let inList = null;
  let inOL = null;
  let inBlockquote = null;
  let para = [];

  function flushPara() {
    if (para.length) {
      out.push('<p>' + inlineMd(para.join(' ')) + '</p>');
      para = [];
    }
  }
  function flushList() {
    if (inList) { out.push('</ul>'); inList = null; }
    if (inOL) { out.push('</ol>'); inOL = null; }
  }
  function flushBlockquote() {
    if (inBlockquote) { out.push('</blockquote>'); inBlockquote = null; }
  }
  function flushAll() { flushPara(); flushList(); flushBlockquote(); }

  function inlineMd(text) {
    // image
    text = text.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, (m, alt, src) =>
      `<img src="${esc(src)}" alt="${esc(alt)}" loading="lazy" onerror="this.alt='[图片加载失败] '+this.alt;this.style.opacity=.3">`);
    // footnote: ![N](#footnote-...) or [N](#footnote...)
    text = text.replace(/\[(\d+)\]\(#footnote-(\d+-\d+)\)/g, '<sup><a href="#fn-$2" id="fnref-$2">$1</a></sup>');
    text = text.replace(/\[(\d+)\]\(#footnote2-(\d+-\d+)\)/g, '<sup><a href="#fn2-$2" id="fnref2-$2">$1</a></sup>');
    // link
    text = text.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (m, t, u) => `<a href="${esc(u)}" target="_blank" rel="noopener">${inlineMd(t)}</a>`);
    // bold then italic
    text = text.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    text = text.replace(/\*([^*]+)\*/g, '<em>$1</em>');
    return text;
  }

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) { flushAll(); continue; }

    // Horizontal rule
    if (/^---+$/.test(trimmed) || /^\*\*\*+$/.test(trimmed)) {
      flushAll();
      out.push('<hr>');
      continue;
    }

    // Headings
    const h = trimmed.match(/^(#{1,6})\s+(.+)$/);
    if (h) {
      flushAll();
      const level = h[1].length;
      const text = h[2].trim();
      const id = text.replace(/[^\w一-鿿]+/g, '-').toLowerCase().substring(0, 60);
      out.push(`<h${level} id="${esc(id)}">${inlineMd(text)}</h${level}>`);
      continue;
    }

    // Bold-only line as H4 (sub-section)
    const boldLine = trimmed.match(/^\*\*([^*]+)\*\*\s*[:：]?\s*(.*)$/);
    if (boldLine && boldLine[2]) {
      flushAll();
      out.push(`<h4><strong>${inlineMd(boldLine[1])}</strong>${boldLine[2] ? ' ' + inlineMd(boldLine[2]) : ''}</h4>`);
      continue;
    }

    // Blockquote
    if (trimmed.startsWith('>')) {
      flushList();
      flushPara();
      if (!inBlockquote) { out.push('<blockquote>'); inBlockquote = true; }
      out.push(inlineMd(trimmed.slice(1).trim()));
      out.push('<br>');
      continue;
    }

    // Lists
    if (/^[-*+]\s+/.test(trimmed)) {
      flushBlockquote();
      flushPara();
      if (inOL) { out.push('</ol>'); inOL = null; }
      if (!inList) { out.push('<ul>'); inList = true; }
      out.push('<li>' + inlineMd(trimmed.replace(/^[-*+]\s+/, '')) + '</li>');
      continue;
    }
    if (/^\d+\.\s+/.test(trimmed)) {
      flushBlockquote();
      flushPara();
      if (inList) { out.push('</ul>'); inList = null; }
      if (!inOL) { out.push('<ol>'); inOL = true; }
      out.push('<li>' + inlineMd(trimmed.replace(/^\d+\.\s+/, '')) + '</li>');
      continue;
    }

    // Image-only line
    if (trimmed.startsWith('![')) {
      flushAll();
      out.push('<div class="article-img-wrap">' + inlineMd(trimmed) + '</div>');
      continue;
    }

    // Default: paragraph
    flushList();
    flushBlockquote();
    para.push(trimmed);
  }
  flushAll();
  return out.join('\n');
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}

// ====== Data loaders ======
async function loadTranslation() {
  try {
    const res = await fetch('content/translation.zh.md');
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const md = await res.text();
    return md;
  } catch (e) {
    console.error('Translation load failed:', e);
    return null;
  }
}

async function loadSections() {
  try {
    const res = await fetch('content/translation.sections.json');
    return await res.json();
  } catch (e) { return { sections: [] }; }
}

async function loadBackground() {
  try {
    const res = await fetch('content/background.json');
    return await res.json();
  } catch (e) { return null; }
}

// ====== Renderers ======
function renderArticle(md) {
  const article = $('#article');
  if (!md) {
    article.innerHTML = '<div class="loading">⚠️ 译文加载失败。请检查 content/translation.zh.md 是否可访问。</div>';
    return;
  }
  // Remove the title (we have hero) and the first TOC block
  // Skip lines until the first horizontal rule or "Part 1"
  let content = md;
  // Find the start of Part 1
  const part1Idx = content.indexOf('# 第 1 部分');
  if (part1Idx > 0) content = content.substring(part1Idx);
  // Convert Phase 1 to have a proper H1 too
  article.innerHTML = renderMarkdown(content);
}

function renderGlossary(bg) {
  const grid = $('#glossaryGrid');
  if (!bg?.glossary?.length) {
    grid.innerHTML = '<p class="loading">术语加载失败</p>';
    return;
  }
  grid.innerHTML = bg.glossary.map(g => `
    <div class="glossary-item">
      <h4 class="glossary-term">${esc(g.term)}</h4>
      <p class="glossary-def">${esc(g.definition)}</p>
    </div>
  `).join('');
  state.data.glossary = bg.glossary;
}

function renderTimeline(bg) {
  const tl = $('#timeline');
  if (!bg?.timeline?.length) {
    tl.innerHTML = '<li class="loading">时间线加载失败</li>';
    return;
  }
  const sorted = [...bg.timeline].sort((a, b) => a.date.localeCompare(b.date));
  state.data.timeline = sorted;
  drawTimeline('all');
}

function drawTimeline(cat) {
  const tl = $('#timeline');
  const filtered = cat === 'all' ? state.data.timeline : state.data.timeline.filter(t => t.category === cat);
  tl.innerHTML = filtered.map(t => `
    <li data-cat="${esc(t.category)}">
      <span class="timeline-date">${esc(t.date)}</span>
      <span class="timeline-event">${esc(t.event)}</span>
      <span class="timeline-cat">${esc(t.category)}</span>
    </li>
  `).join('');
}

// The source cards are part of index.html, so they can be read without
// JavaScript. They are only built from background.json if they are missing.
function renderSources(bg) {
  const grid = $('#sourcesGrid');
  if (!grid || grid.querySelector('.source-card')) return;
  const sources = Array.isArray(bg?.sources) ? bg.sources : [];
  if (!sources.length) {
    grid.innerHTML = '<p class="loading">资料加载失败</p>';
    return;
  }
  grid.innerHTML = sources.map(s => `
    <article class="source-card">
      <h3 class="source-card-title">${esc(s.title)}</h3>
      <p>${esc(s.note || '')}</p>
      <p class="source-card-link"><a href="${esc(s.url)}" target="_blank" rel="noopener">打开来源</a></p>
    </article>
  `).join('');
}

// ====== Footnotes ======
// The notes are in closed <details>. Open the right group before the jump;
// not every browser does that by itself.
function openNoteGroup(hash) {
  const note = hash.startsWith('#note-') && document.getElementById(hash.slice(1));
  const group = note && note.closest('details');
  if (!group || group.open) return null;
  group.open = true;
  return note;
}

function setupFootnotes() {
  document.addEventListener('click', (e) => {
    const link = e.target.closest('.footnote-ref a');
    if (link) openNoteGroup(link.hash);
  });
  openNoteGroup(location.hash)?.scrollIntoView();
}

// ====== Theme + Reading Mode ======
function applyTheme(theme) {
  state.theme = theme;
  document.documentElement.setAttribute('data-theme', theme);
  localStorage.setItem('wbw-theme', theme);
  $$('[data-theme]').forEach(b => b.classList.toggle('active', b.dataset.theme === theme));
}

function updateReadingModeHint(mode) {
  const hint = document.getElementById("readingModeHint");
  if (!hint) return;
  const labels = {
    immersive: "沉浸：隐藏目录，正文居中",
    annotated: "注释：突出脚注、链接与资料",
    compact: "紧凑：缩小间距，一屏更多内容",
  };
  hint.textContent = labels[mode] || labels.immersive;
}

function applyReadingMode(mode) {
  const normalized = VALID_READING_MODES.includes(mode) ? mode : 'immersive';
  state.readingMode = normalized;
  document.documentElement.dataset.readingMode = normalized;
  document.body.dataset.readingMode = normalized;
  localStorage.setItem(READING_MODE_KEY, normalized);

  document.querySelectorAll("[data-reading-mode]").forEach((button) => {
    const active = button.dataset.readingMode === normalized;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", active ? "true" : "false");
  });

  updateReadingModeHint(normalized);
}

function initReadingModes() {
  applyReadingMode(state.readingMode);
  document.querySelectorAll("[data-reading-mode]").forEach((button) => {
    button.addEventListener("click", () => {
      applyReadingMode(button.dataset.readingMode);
    });
  });
}

// ====== Progress bar ======
function updateProgress() {
  const article = $('#article');
  if (!article) return;
  const top = article.getBoundingClientRect().top;
  const h = article.offsetHeight;
  const scrolled = Math.max(0, -top);
  const pct = Math.min(100, (scrolled / Math.max(1, h - window.innerHeight)) * 100);
  $('#progressFill').style.width = pct + '%';
}

// ====== TOC scroll spy ======
function updateTOC() {
  // A chapter counts as reached once its heading is just under the toolbar,
  // which is also where a click on the table of contents puts it.
  const reached = 140;
  let active = null;
  for (const link of $$('.toc-link')) {
    const target = document.getElementById(link.hash.slice(1));
    if (target && target.getBoundingClientRect().top <= reached) active = link;
  }
  $$('.toc-link').forEach(a => a.classList.toggle('active', a === active));
}

// ====== Starfield ======
function startStarfield() {
  const c = $('#starfield');
  if (!c) return;
  const ctx = c.getContext('2d');
  let stars = [];
  function resize() {
    c.width = c.offsetWidth;
    c.height = c.offsetHeight;
    stars = Array.from({ length: 120 }, () => ({
      x: Math.random() * c.width,
      y: Math.random() * c.height,
      r: Math.random() * 1.5,
      v: Math.random() * 0.3 + 0.1
    }));
  }
  resize();
  window.addEventListener('resize', resize);
  function draw() {
    ctx.clearRect(0, 0, c.width, c.height);
    ctx.fillStyle = '#fff';
    for (const s of stars) {
      ctx.globalAlpha = 0.4 + Math.random() * 0.6;
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fill();
      s.y += s.v;
      if (s.y > c.height) { s.y = 0; s.x = Math.random() * c.width; }
    }
    ctx.globalAlpha = 1;
    requestAnimationFrame(draw);
  }
  draw();
}

// ====== Search ======
function setupSearch() {
  const overlay = $('#searchOverlay');
  const input = $('#searchInput');
  const results = $('#searchResults');
  // Ensure overlay is hidden by default
  overlay.hidden = true;
  // Disable body scroll when search is open
  const setBodyScroll = (enabled) => {
    document.body.style.overflow = enabled ? '' : 'hidden';
  };
  const open = () => {
    overlay.hidden = false;
    setBodyScroll(false);
    setTimeout(() => input.focus(), 50);
  };
  const close = () => {
    overlay.hidden = true;
    setBodyScroll(true);
    input.value = '';
    say(HINT);
  };

  $('#searchToggle')?.addEventListener('click', open);
  $('#searchClose')?.addEventListener('click', close);
  overlay.addEventListener('click', (e) => { if (e.target === overlay) close(); });
  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') { e.preventDefault(); open(); }
    if (e.key === 'Escape' && !overlay.hidden) close();
  });

  const HINT = '输入关键词后搜索全文、脚注与术语。';
  const say = (text) => { results.innerHTML = `<div class="hit search-hint">${esc(text)}</div>`; };
  say(HINT);

  // The places that can be found, with their text but without the note numbers
  let places = null;
  const collect = () => [...$$('#article :is(h1, h2, p, li), .footnote-item, .glossary-item')]
    .filter(el => !el.querySelector('p, li'))
    .map(el => {
      const copy = el.cloneNode(true);
      copy.querySelectorAll('sup.footnote-ref, .footnote-backref, figure').forEach(x => x.remove());
      return { el, text: copy.textContent.replace(/\s+/g, ' ').trim() };
    })
    .filter(p => p.text);

  const goTo = (el) => {
    close();
    const group = el.closest('details');
    if (group) group.open = true;
    el.scrollIntoView({ block: 'center' });
    el.classList.add('found');
    setTimeout(() => el.classList.remove('found'), 3000);
  };

  input.addEventListener('input', () => {
    const q = input.value.trim().toLowerCase();
    if (!q) { say(HINT); return; }
    places = places || collect();
    const hits = places.filter(p => p.text.toLowerCase().includes(q));
    if (!hits.length) { say('无结果'); return; }
    results.innerHTML = '';
    hits.slice(0, 50).forEach(({ el, text }) => {
      const at = text.toLowerCase().indexOf(q);
      const from = Math.max(0, at - 50);
      const to = Math.min(text.length, at + q.length + 110);
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'hit';
      button.innerHTML = (from ? '…' : '') + esc(text.slice(from, at))
        + `<mark>${esc(text.slice(at, at + q.length))}</mark>`
        + esc(text.slice(at + q.length, to)) + (to < text.length ? '…' : '');
      button.addEventListener('click', () => goTo(el));
      results.append(button);
    });
    if (hits.length > 50) {
      results.insertAdjacentHTML('beforeend', `<div class="hit search-hint">共 ${hits.length} 处，只列出前 50 处；多输入几个字可以缩小范围。</div>`);
    }
  });
}

// ====== Image error fallback (V8) ======
function setupImageFallbacks() {
  $$('.article img').forEach(img => {
    img.addEventListener('error', () => {
      const fig = img.closest('.article-figure');
      if (!fig) return;
      // Skip if already converted
      if (fig.querySelector('.image-fallback')) return;
      const alt = img.alt || '图片';
      fig.classList.add('img-broken');
      // Replace img with clean fallback div
      const fallback = document.createElement('div');
      fallback.className = 'image-fallback';
      fallback.textContent = '图片暂不可用：' + alt;
      img.replaceWith(fallback);
    }, { once: true });
  });
}

// ====== Init ======
async function init() {
  applyTheme(state.theme);
  initReadingModes();

  // Theme buttons
  $$('[data-theme]').forEach(b => b.addEventListener('click', () => applyTheme(b.dataset.theme)));

  // Contents: a sidebar on wide screens, a drawer on phones and in the immersive mode
  const toc = $('#toc');
  const tocToggle = $('#tocToggle');
  const showToc = (open) => {
    toc.classList.toggle('open', open);
    tocToggle.setAttribute('aria-expanded', String(open));
  };
  tocToggle.addEventListener('click', () => showToc(!toc.classList.contains('open')));
  document.addEventListener('click', (e) => {
    if (e.target.closest('#tocToggle')) return;
    if (!toc.contains(e.target) || e.target.closest('.toc-link')) showToc(false);
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') showToc(false); });

  // Load data
  const [md, bg] = await Promise.all([loadTranslation(), loadBackground()]);
  // The article body is pre-rendered inline in index.html for no-JS readability.
  // JS only enhances it; we don't overwrite unless fetch returns newer content.
  const articleEl = $('#article');
  const hasPrerendered = articleEl && articleEl.children.length > 1;
  if (md) {
    if (!hasPrerendered) {
      renderArticle(md);
    }
    // V8: add image error fallback for any img in the article
    setupImageFallbacks();
    updateProgress();
    updateTOC();
  } else if (!hasPrerendered) {
    articleEl.innerHTML = '<div class="loading">⚠️ 译文加载失败</div>';
  }
  if (bg) {
    renderGlossary(bg);
    renderTimeline(bg);
    renderSources(bg);
    // Update hero stat with actual char count
    if (md) {
      const cc = (md.match(/[\u4e00-\u9fff]/g) || []).length;
      const el = $('#stat-chars');
      if (el) el.textContent = cc.toLocaleString();
    }
  }

  // Scroll listeners
  window.addEventListener('scroll', () => {
    updateProgress();
    updateTOC();
  }, { passive: true });

  // Filter buttons
  $$('.filter-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      $$('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      drawTimeline(btn.dataset.cat);
    });
  });

  // Glossary search
  $('#glossarySearch')?.addEventListener('input', (e) => {
    const q = e.target.value.trim().toLowerCase();
    $$('.glossary-item').forEach(item => {
      const text = item.textContent.toLowerCase();
      item.style.display = text.includes(q) ? '' : 'none';
    });
  });

  startStarfield();
  setupSearch();
  setupFootnotes();
}

// Boot
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}
