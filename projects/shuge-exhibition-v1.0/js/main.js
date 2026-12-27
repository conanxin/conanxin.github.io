// SHUGE DH Exhibition v0.3 — main.js
// 继承 v0.2 的所有交互 + 新增 renderEvidenceCardV3 helper (v0.3 升级 evidence card)

(function() {
  'use strict';

  // Text from the data for innerHTML: without this, <post_id> is taken for a tag and disappears.
  window.esc = function(text) {
    return String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  };

  // An entry of data/label_corrections.json: the right name first, then what the frozen file says. That file is not changed.
  window.correctedLabel = function(right, recorded) {
    return right ? esc(right.name + '（' + right.kind + '）') + '<br><small>原始记录：' + esc(recorded) + '</small>' : esc(recorded);
  };

  // ============================================================
  // v0.3 NEW: renderEvidenceCardV3 — 4 个新字段:
  //   source_context / citation_path / collection / related_workspace
  // ============================================================
  window.renderEvidenceCardV3 = function(c) {
    var slug = c.collection || 'none';
    var collBadge;
    if (slug === 'historical-hydrology') {
      collBadge = '<span class="badge badge-collection-hydrology">' + slug + '</span>';
    } else if (slug === 'architecture-construction') {
      collBadge = '<span class="badge badge-collection-architecture">' + slug + '</span>';
    } else {
      collBadge = '<span class="badge badge-status-searching">no-collection</span>';
    }

    // source_context block
    var sc = c.source_context || {};
    var scHtml = '';
    if (sc.work_title) {
      scHtml = '<div class="source-context-block">';
      scHtml += '<div class="source-context-label">Source Context</div>';
      scHtml += '<div class="source-context-fields">';
      scHtml += '<span class="scf-work">' + sc.work_title + '</span>';
      if (sc.author) scHtml += '<span class="scf-author">' + sc.author + '</span>';
      if (sc.dynasty) scHtml += '<span class="scf-dynasty">' + sc.dynasty + '</span>';
      if (sc.page_label) scHtml += '<span class="scf-page mono">page_label=' + sc.page_label + '</span>';
      if (sc.ocr_engine) scHtml += '<span class="scf-ocr mono">OCR=' + (sc.ocr_engine || '') + (sc.ocr_model ? '/' + sc.ocr_model : '') + '</span>';
      scHtml += '</div>';
      if (sc.shuge_url) {
        scHtml += '<div class="source-context-link"><a href="' + sc.shuge_url + '">' + sc.shuge_url + '</a></div>';
      }
      if (sc.note) {
        scHtml += '<div class="source-context-note">' + sc.note + '</div>';
      }
      scHtml += '</div>';
    }

    // citation_path block
    var cp = c.citation_path || [];
    var cpHtml = '';
    if (cp.length > 0) {
      cpHtml = '<details class="citation-path-block">';
      cpHtml += '<summary>▸ Citation path (' + cp.length + ' steps)</summary>';
      cpHtml += '<ol class="citation-path-list">';
      cp.forEach(function(step) {
        cpHtml += '<li><span class="cp-step mono">step ' + step.step + '</span> · <span class="cp-action mono">' + step.action + '</span>';
        if (step.input) cpHtml += ' — <span class="cp-input">' + step.input + '</span>';
        if (step.collection_slug) cpHtml += ' · <span class="cp-coll mono">' + step.collection_slug + '</span>';
        if (step.mode) cpHtml += ' · <span class="cp-mode mono">' + step.mode + '</span>';
        if (step.support_count !== undefined) cpHtml += ' · support=' + step.support_count + ' evidence=' + step.evidence_count;
        if (step.citation_ids && step.citation_ids.length) {
          cpHtml += ' · <span class="cp-cite mono">' + step.citation_ids.join(', ') + '</span>';
        }
        cpHtml += '</li>';
      });
      cpHtml += '</ol>';
      cpHtml += '</details>';
    }

    // related_workspace line
    var rw = c.related_workspace || [];
    var rwHtml = '';
    if (rw.length > 0) {
      rwHtml = '<div class="evidence-card-workspace">workspace: ';
      rw.forEach(function(w, i) {
        rwHtml += '<span class="badge badge-status-open mono">' + w + '</span>';
        if (i < rw.length - 1) rwHtml += ' ';
      });
      rwHtml += '</div>';
    } else {
      rwHtml = '<div class="evidence-card-workspace dim">workspace: —</div>';
    }

    // claim cite line
    var cclHtml = '';
    if (c.citation_ids && c.citation_ids.length > 0) {
      cclHtml = '<div class="claim-cite mono">' + c.citation_ids.slice(0, 6).join(', ') + (c.citation_ids.length > 6 ? ' … (+' + (c.citation_ids.length - 6) + ')' : '') + '</div>';
    }

    // evidence ledger rows
    var elHtml = '';
    (c.evidence_preview || []).forEach(function(e, i) {
      var sel = e.selected_for_brief ? '<span class="selected-yes">✓</span>' : ' ';
      elHtml += '<div class="evidence-ledger-row" data-cid="' + e.citation_id + '" data-mtype="' + (e.match_type || '') + '" data-terms="' + (e.matched_terms || '') + '" data-score="' + (e.retrieval_score || 0).toFixed(3) + '" data-reliability="' + (e.text_reliability || '') + '" data-review="' + (e.review_status || '') + '" style="cursor:pointer" onclick="openCitationViewer(this, \'' + c.claim_id + '\', ' + c.run_id + ', ' + i + ')">';
      elHtml += '<span><span class="mono">' + sel + '</span></span>';
      elHtml += '<span class="mono">' + (e.match_type || '') + '</span>';
      elHtml += '<span class="mono">' + (e.matched_terms || '') + '</span>';
      elHtml += '<span class="mono">' + (e.retrieval_score || 0).toFixed(2) + '</span>';
      elHtml += '<span class="mono">' + (e.text_reliability || '') + '</span>';
      elHtml += '</div>';
    });

    // Build complete card
    var html = '<div class="evidence-card" data-run-id="' + c.run_id + '">';
    html += '<div class="evidence-card-header">';
    html += '<div class="evidence-card-question">' + c.question + '</div>';
    html += '<div class="evidence-card-meta"><span class="run-id">#' + c.run_id + '</span> · ' + collBadge + '</div>';
    html += '</div>';

    // v0.3 NEW: source context
    html += scHtml;

    // claim block
    html += '<div class="evidence-claim-block">';
    html += '<div class="evidence-claim-meta">' + c.claim_type + ' · ' + c.claim_id + ' · support=' + c.support_count + ' · evidence=' + c.evidence_count + '</div>';
    html += '<div class="evidence-claim-text">' + c.claim_text + '</div>';
    html += cclHtml;
    html += '</div>';

    // v0.3 NEW: citation path
    html += cpHtml;

    // ledger toggle
    html += '<div class="evidence-ledger-toggle">▸ show evidence ledger</div>';
    html += '<div class="evidence-ledger">';
    html += elHtml;
    html += '</div>';

    // v0.3 NEW: collection + workspace meta line
    html += '<div class="evidence-card-footer-meta">';
    html += '<span class="ecfm-coll">collection: <span class="mono">' + (c.collection || '—') + '</span></span>';
    html += '</div>';
    html += rwHtml;

    // citation viewer panel
    html += '<div class="citation-viewer">';
    html += '<div class="citation-viewer-close">✕ close</div>';
    html += '<div class="citation-viewer-field"><span class="citation-viewer-field-label">citation_id</span><span class="mono cv-citation-id">—</span></div>';
    html += '<div class="citation-viewer-field"><span class="citation-viewer-field-label">match_type</span><span class="mono cv-match-type">—</span></div>';
    html += '<div class="citation-viewer-field"><span class="citation-viewer-field-label">matched_terms</span><span class="mono cv-terms">—</span></div>';
    html += '<div class="citation-viewer-field"><span class="citation-viewer-field-label">retrieval_score</span><span class="mono cv-score">—</span></div>';
    html += '<div class="citation-viewer-field"><span class="citation-viewer-field-label">text_reliability</span><span class="mono cv-reliability">—</span></div>';
    html += '<div class="citation-viewer-field"><span class="citation-viewer-field-label">review_status</span><span class="mono cv-review">—</span></div>';
    html += '</div>';

    html += '</div>';
    return html;
  };

  // ============================================================
  // Evidence ledger toggle (v0.2 继承)
  // ============================================================
  document.addEventListener('click', function(e) {
    if (e.target && e.target.classList && e.target.classList.contains('evidence-ledger-toggle')) {
      var ledger = e.target.nextElementSibling;
      if (ledger && ledger.classList.contains('evidence-ledger')) {
        var isOpen = ledger.classList.toggle('open');
        e.target.textContent = isOpen ? '▾ hide evidence ledger' : '▸ show evidence ledger';
      }
    }
  });

  // ============================================================
  // Citation Viewer (v0.2 继承)
  // ============================================================
  window.openCitationViewer = function(rowEl, claimId, runId, evidenceIndex) {
    var card = rowEl.closest('.evidence-card');
    if (!card) return;
    var viewer = card.querySelector('.citation-viewer');
    if (!viewer) return;

    viewer.querySelector('.cv-citation-id').textContent = rowEl.getAttribute('data-cid');
    viewer.querySelector('.cv-match-type').textContent = rowEl.getAttribute('data-mtype');
    viewer.querySelector('.cv-terms').textContent = rowEl.getAttribute('data-terms');
    viewer.querySelector('.cv-score').textContent = rowEl.getAttribute('data-score');
    viewer.querySelector('.cv-reliability').textContent = rowEl.getAttribute('data-reliability');
    viewer.querySelector('.cv-review').textContent = rowEl.getAttribute('data-review');
    viewer.classList.add('open');
  };

  document.addEventListener('click', function(e) {
    if (e.target && e.target.classList && e.target.classList.contains('citation-viewer-close')) {
      var viewer = e.target.closest('.citation-viewer');
      if (viewer) viewer.classList.remove('open');
    }
  });

  // ============================================================
  // Map tooltip (v0.2 继承)
  // ============================================================
  document.addEventListener('mouseenter', function(e) {
    if (e.target && e.target.classList && e.target.classList.contains('map-point')) {
      var container = e.target.closest('.map-placeholder');
      var tooltip = container && container.querySelector('.map-tooltip');
      if (tooltip) {
        tooltip.textContent = e.target.getAttribute('data-name') + ' — ' + e.target.getAttribute('data-note');
        tooltip.style.opacity = '1';
      }
    }
  }, true);

  document.addEventListener('mouseleave', function(e) {
    if (e.target && e.target.classList && e.target.classList.contains('map-point')) {
      var container = e.target.closest('.map-placeholder');
      var tooltip = container && container.querySelector('.map-tooltip');
      if (tooltip) tooltip.style.opacity = '0';
    }
  }, true);

  // ============================================================
  // Links to one entry, such as ../field-notes/#FN-20260928-001
  // Entries are drawn after their data has arrived, so the browser cannot find
  // them when the page opens. Show the entry as soon as it is there.
  // ============================================================
  function showLinkedEntry() {
    var before = document.querySelector('.is-linked-entry');
    if (before) before.classList.remove('is-linked-entry');
    var id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (e) { return; }
    if (!id) return;
    var tries = 0;
    (function look() {
      var entry = document.getElementById(id);
      if (!entry) {
        if (tries++ < 100) setTimeout(look, 100);
        return;
      }
      // The entry can sit inside closed details, or have details of its own.
      [entry.closest('[id*="-detail-"]'), entry.querySelector('[id*="-detail-"]')].forEach(function (detail) {
        if (!detail || detail.style.display !== 'none') return;
        var button = document.querySelector('.toggle-btn[data-target="' + detail.id + '"]');
        if (button) button.click();
      });
      entry.classList.add('is-linked-entry');
      entry.scrollIntoView();
    })();
  }

  window.addEventListener('hashchange', showLinkedEntry);
  if (!document.getElementById(location.hash.slice(1))) showLinkedEntry();

})();

// ============================================================
// Chinese names (v1.0). The pages are drawn from research data with English field names and states. Readers see the
// Chinese name; the data, the ids and the code keep the original. scripts/interface_zh.py uses the same tables for the
// text that stands in the pages, so the part between the two marks has to stay valid JSON.
//   labels: a whole text          keys: a field name before a colon
//   heads:  column heads only     patterns: texts with a number in them
// ============================================================
(function() {
  'use strict';
  var NAMES = /* names:start */ {
    "labels": {
      "Overview": "总览", "Rooms": "展厅", "Cases": "案例", "Methods": "方法", "Place Profiles": "地点档案", "Field Note Input": "笔记录入",
      "FN Input": "笔记录入", "Archive Bridge": "档案对接", "SHUGE DH Research Platform": "书格数字人文研究平台",
      "Peer Review (Simulated)": "模拟评审", "Evidence Appendix": "证据附录", "Methods Note": "方法说明", "Further Reading": "延伸阅读",
      "Evidence Explorer": "证据浏览", "Research Workspaces": "研究工作区", "Research Projects": "研究项目", "Research Articles": "研究文章",
      "Research Drafts": "研究草稿", "Research Writing": "研究写作", "Publications": "发表流程", "Bibliography": "文献",
      "Export Layer": "导出", "Field Notebook": "田野笔记本", "Timeline Layer": "时间线", "Fieldwork Bridge": "田野对接",
      "Conan Xin Archive Bridge": "与 Conan Xin Archive 对接", "Field Note Input Specification": "田野笔记录入规范",
      "Citation-bound Historical Research": "受引用约束的历史研究", "3 Research Workspaces": "三个研究工作区", "3 Research Projects": "三个研究项目",
      "3 Research Drafts": "三份研究草稿", "3 Article Cards": "三篇文章", "4 Demo Notes": "四条示例笔记", "10 Place Profiles": "十个地点档案",
      "10 Place Entities": "十个地点", "10 Places": "十个地点", "Boundary Statement": "边界说明", "Boundary Notes": "边界说明",
      "Archive Reference": "档案库信息", "ID Naming Convention · 4 Types": "编号规则 · 4 类", "Contract Fields · 3": "约定字段 · 3 个",
      "Cross-Archive Invariants · 6": "跨库不变规则 · 6 条", "v0.6 Schema Additions · 2": "v0.6 新增字段 · 2 个",
      "v0.6 Bridge Demo · 2 RQ": "v0.6 对接示例 · 2 个研究问题", "Review Status Filter": "按评审状态筛选", "Status Filter": "按状态筛选",
      "Category Filter": "按类别筛选", "Filter by Category": "按类别筛选", "Layer Filter Bar": "按图层筛选", "Filter Bar": "筛选",
      "Articles Cross-Compare": "文章对比", "Drafts Cross-Compare": "草稿对比", "Cross-Workspace Compare": "工作区对比",
      "Cross-Project Compare": "项目对比", "Cross-Place Compare": "地点对比", "Cross-Layer Compare": "图层对比", "Institutions": "机构",
      "Works": "著作", "Citations": "引用", "Bibliography Stats": "文献统计", "Rebuild Test": "重建测试",
      "Cross-Collection Overlap": "专题集重叠", "cross-collection overlap": "专题集重叠", "cross-collection compare": "专题集对比",
      "Primary Work": "主要文献", "Terms Probed": "检索词", "Cross-textual Grid": "跨文献对照", "System Layers": "系统分层",
      "Governance Metrics": "治理指标", "Citation Topology Summary": "引用关系概况", "Evidence Ledger · 12 Cards": "证据台账 · 12 张卡片",
      "Place ↔ Card Cross-Reference": "地点与卡片对照", "Citation Path Examples · 4 Cards": "引用路径示例 · 4 张卡片",
      "Evidence Graph · Static Snapshot": "证据关系图 · 静态快照", "evidence cards (collection-scoped)": "证据卡片（限本专题集）",
      "12 evidence cards (v0.3)": "12 张证据卡片（v0.3）", "Citation Viewer (per card)": "逐卡查看引用", "snapshot chain": "快照链",
      "Format Tabs": "选择格式", "Format Specification": "格式说明", "5 Boundary Invariants": "5 条边界规则",
      "5-Step Export Workflow": "导出五步", "Input Pipeline Status": "录入流程状态",
      "Supported Input Methods (by design)": "支持的录入方式（设计）", "Manual Method · 5-Step Workflow": "手工录入 · 五步",
      "Required Fields · 7": "必填字段 · 7 个", "Optional Fields · 9": "选填字段 · 9 个", "v0.6 New Fields · 5": "v0.6 新增字段 · 5 个",
      "Validation Rules · 7": "校验规则 · 7 条", "YAML Frontmatter Example": "YAML 头信息示例", "v0.6 Boundary": "v0.6 的边界",
      "Cross-Note Distribution": "笔记分布", "Linking Map · Notes → RQ → Workspaces": "关联图 · 笔记 → 研究问题 → 工作区",
      "Fieldwork Record Schema": "田野记录的字段", "5 Phases Timeline": "五个阶段的时间安排", "Integration Points": "衔接位置",
      "v0.4 Status Note": "v0.4 状态说明", "Place ↔ Evidence Card Cross-Reference": "地点与证据卡片对照",
      "Place ↔ Collection Mapping": "地点与专题集对应", "1. Projects (3 items)": "1. 项目（3 项）",
      "2. Articles (6 items: 3 articles + 3 public pages)": "2. 文章（6 项：3 篇文章 + 3 个公开页面）",
      "3. Exhibitions (7 items)": "3. 展览（7 项）", "4. Methods (6 items)": "4. 方法（6 项）",
      "5. Infrastructure (6 items)": "5. 基础设施（6 项）", "5-Level Binding State": "五级绑定状态",
      "Evidence Explorer + Place Layer": "证据浏览与地点图层", "Evidence-Backed Paragraph": "有证据支撑的段落",
      "DRAFT/REVIEW/REVISED/PUBLISHED State Machine": "草稿／评议／修订／发表的状态流转", "Publication Dashboard": "发表概况",
      "Review Status Distribution": "评审状态分布", "Workflow State Machine": "状态流转", "Rubric Dimensions": "评分维度",
      "8 Archive Bridge Invariants (v0.8)": "档案对接的 8 条规则（v0.8）", "Research Dashboard": "研究概况",
      "Binding State Distribution": "绑定状态分布", "Multi-Track Timeline": "多轨时间线", "Event Detail": "事件详情",
      "Mapping to Cases & Places": "与案例、地点的对应",
      "2 · claim → citation → page → source → reliability": "2 · 论断 → 引用 → 页码 → 来源 → 可靠程度",
      "8 · v1.0 Boundary Audit": "8 · v1.0 边界审查",
      "9 · Claim Support Audit (SHUGE_DH_V1_0_FINALIZATION_R1)": "9 · 论断支持审查（SHUGE_DH_V1_0_FINALIZATION_R1）",
      "9.1 — Initial breakdown": "9.1 — 初次统计", "9.2 — Post-narrowing breakdown (final)": "9.2 — 收窄表述后的统计（最终）",
      "9.3 — Citation Resolution Summary": "9.3 — 引用核对概况", "9.4 — Hard Invariants (audit satisfied)": "9.4 — 硬性规则（审查通过）",
      "3 Research Articles · 完整结构": "三篇研究文章 · 完整结构", "3 Research Drafts · 完整结构": "三份研究草稿 · 完整结构",
      "三层证据结构 (Layered Evidence)": "三层证据结构", "Secondary Works (跨文本)": "对照文献（跨文本）", "Zero-text 页": "没有文字的页",
      "Collection 归属": "所属专题集", "Collection 绑定": "专题集绑定", "Workspace 关联": "关联工作区", "Evidence ledger 样本": "证据台账样本",
      "样本 citations": "样本引用", "WORK 种子": "著作种子", "PAGE 成员": "收录页", "Membership 分布": "收录分布",
      "Verification Status Legend · 4 类型": "核实状态说明 · 4 类", "Introduction · 为什么需要 Fieldwork?": "简介 · 为什么需要田野考察？",
      "Status Phases · 6 阶段": "状态 · 6 个阶段", "Demo Records · 2 个 mock 案例": "示例记录 · 2 个模拟案例",
      "§1 · 何为「Citation-bound」": "§1 · 什么是“受引用约束”", "§3 · Reliability Tier 标准": "§3 · 可靠程度的分级标准",
      "§4 · Citation-required-per-claim 工作流": "§4 · 每条论断都要有引用：工作流程", "§5 · Limitation 标记的必要性": "§5 · 为什么要标明限制",
      "§8 · 与 SHUGE DH Research Platform 的关系": "§8 · 与书格数字人文研究平台的关系", "claim 类别": "论断类别", "典型 limitation 标记": "典型的限制标记",
      "18 个一级栏目 HTML": "18 个一级栏目页面", "5 个展览房间 + 5 个 case study": "5 个展厅 + 5 个案例",
      "5 shared + 4 local-only ID namespaces (v0.8 基础; v0.9 维持)": "5 个共用 + 4 个仅限本库的编号空间（v0.8 建立，v0.9 沿用）",
      "关键 Citation (全部来自 v0.7)": "关键引用（全部来自 v0.7）",
      "📄 Selected Page Viewer · 《水经注》(work p124575) — 60 scanned pages, OCR QUEUED": "📄 选页浏览 · 《水经注》（p124575）— 60 页扫描，文字识别排队中",
      "1 · Reliability Tier 标准": "1 · 可靠程度的分级标准",
      "3 · Citation Manifest (全部 6 来自 v0.7,verbatim)": "3 · 引用清单（全部 6 条，原样来自 v0.7）",
      "4 · Work Manifest (全部 3 来自 v0.7,verbatim)": "4 · 著作清单（全部 3 部，原样来自 v0.7）",
      "5 · Field Note Manifest (全部 4 来自 v0.5,verbatim)": "5 · 田野笔记清单（全部 4 条，原样来自 v0.5）",
      "6 · Research Question Manifest (6 个,来自 v0.5)": "6 · 研究问题清单（6 个，来自 v0.5）",
      "7 · Evidence Paragraph Manifest (9 个 hydrology-river-distribution paragraphs,来自 v0.7)": "7 · 证据段落清单（河流分布 9 段，来自 v0.7）",
      "展开3 · Citation Manifest (全部 6 来自 v0.7,verbatim)的完整资料表": "展开 3 · 引用清单的完整资料表",
      "展开4 · Work Manifest (全部 3 来自 v0.7,verbatim)的完整资料表": "展开 4 · 著作清单的完整资料表",
      "展开5 · Field Note Manifest (全部 4 来自 v0.5,verbatim)的完整资料表": "展开 5 · 田野笔记清单的完整资料表",
      "展开6 · Research Question Manifest (6 个,来自 v0.5)的完整资料表": "展开 6 · 研究问题清单的完整资料表",
      "展开7 · Evidence Paragraph Manifest (9 个 hydrology-river-distribution paragraphs,来自 v0.7)的完整资料表": "展开 7 · 证据段落清单的完整资料表",
      "展开8 · v1.0 Boundary Audit的完整资料表": "展开 8 · v1.0 边界审查的完整资料表",
      "展开9 · Claim Support Audit (SHUGE_DH_V1_0_FINALIZATION_R1)的完整资料表": "展开 9 · 论断支持审查的完整资料表",
      "展开 outline + revision history": "展开提纲和修订记录", "Conan Xin Archive Bridge (v0.7 扩展)": "与 Conan Xin Archive 对接（v0.7 扩展）",
      "5 个 Page Image Viewer Framework": "5 个页面图像浏览框架", "2 WORK 种子": "2 部著作种子",
      "研究问答（6 个 collection-scoped samples · v0.3 升级）": "研究问答（6 个限本专题集的样例 · v0.3 升级）", "6 个系统层 (layer)": "6 个系统层",
      "12 个 Evidence Cards (v0.3 升级版)": "12 张证据卡片（v0.3 升级版）", "DRAFT": "草稿", "REVIEW": "评议中", "REVISED": "已修订",
      "PUBLISHED": "已发表", "OUTLINE": "提纲", "IN_PROGRESS": "进行中", "LOCKED": "已锁定", "ABANDONED": "已放弃", "VERIFIED": "已核实",
      "UNVERIFIED": "未核实", "NEEDS_REVIEW": "待核实", "CONTRADICTED": "有矛盾", "SUPPORTED": "支持", "PARTIAL": "部分支持",
      "NOT_SUPPORTED": "不支持", "HIGH": "高", "MEDIUM": "中", "LOW": "低", "UNKNOWN": "未知", "PASS": "通过", "PLANNED": "计划中",
      "ACTIVE": "进行中", "OPEN": "未解决", "RECOMMENDED": "推荐", "DESIGN_ONLY": "仅设计", "PLACEHOLDER": "占位", "QUEUED": "排队中",
      "NOT_CHECKED": "未检查", "REVIEWED": "已审核", "QUERY_RULE": "按查询规则", "APPROVE_TRANSITION": "同意进入下一阶段",
      "BLOCK_TRANSITION": "阻止进入下一阶段", "ACCEPTABLE": "合格", "STRONG": "良好", "SHARED": "共用", "LOCAL ONLY": "仅限本库", "NONE": "无",
      "NOTE_COLLECTED": "已采集", "TRANSCRIBED": "已转写", "ARCHIVED": "已归档", "STRICTLY READ-ONLY SCHEMA": "严格只读", "TEXT": "文献",
      "EVIDENCE": "证据", "PLACE": "地点", "COLLECTION": "专题集", "true": "是", "yes": "是", "none": "无", "unavailable": "无",
      "SHALL NOT": "禁止", "SHALL": "必须", "MAY": "可以", "no": "否", "ALL": "全部", "all": "全部", "sections": "章节",
      "archive links": "档案链接", "Archive Links": "档案链接", "claims index": "论断索引", "bibliography": "文献", "outline": "提纲",
      "evidence_links": "证据链接", "revisions": "修订记录", "Summary": "摘要", "Boundary Warnings": "边界提醒", "Northern Wei": "北魏",
      "(Northern Wei)": "（北魏）", "Song": "宋", "Ming": "明", "Qing": "清", "PRC": "当代", "natural_river": "自然河流",
      "historical_city": "历史城市", "architectural_type": "建筑类型", "infrastructure": "基础设施", "waterway": "水道", "Boundaries": "边界",
      "Take-away": "要点", "Notes (FN-*)": "田野笔记（FN-*）", "Research Questions (rq-*)": "研究问题（rq-*）", "Gaps (gap-*)": "缺口（gap-*）",
      "Source Context": "来源", "collection": "专题集", "Name": "名称", "Location": "位置", "Format": "格式", "Formats": "格式",
      "Estimated Size": "估计规模", "Access Pattern": "访问方式", "Articles": "文章", "Drafts": "草稿", "Evidence Links": "证据链接",
      "Sections (total)": "章节总数", "Paragraphs (total)": "段落总数", "Claims (total)": "论断总数", "Boundary Invariants": "边界规则",
      "Demo Article": "示例文章", "Current Status": "当前状态", "yes (since P5-B2)": "是（自 P5-B2 起）", "Phase A: Planning": "阶段 A：准备",
      "Phase B: Site visit": "阶段 B：实地考察", "Phase C: Transcription": "阶段 C：转写", "Phase D: Curator review": "阶段 D：策展人审核",
      "Phase E: Archive": "阶段 E：归档", "permits": "许可", "photos": "照片", "audio": "录音", "transcripts": "转写稿",
      "Fieldwork Context": "田野背景", "X. C. (curator)": "X. C.（策展人）", "N/A (archive)": "无（档案查阅）", "Clear": "晴",
      "digital_camera, scanner": "数码相机、扫描仪", "phone_camera, tape_measure": "手机、卷尺", "Linked Citations": "关联引用",
      "Curator Note + Verification": "策展人说明与核实", "📋 Evidence Appendix": "📋 证据附录", "📐 Methods Note": "📐 方法说明",
      "📦 Data Dossier": "📦 数据档案", "🏛 Institution Audit": "🏛 机构核查", "States": "状态", "Transitions": "流转",
      "author self-review": "作者自查", "peer review with rubric": "按评分表评审", "release + archive snapshot": "发布并存档快照",
      "Article ID": "文章编号", "Status": "状态", "Version": "版本", "Workspace": "工作区", "Project": "项目", "Research Questions": "研究问题",
      "Field Notes": "田野笔记", "Total Citations": "引用总数", "Total Claims": "论断总数", "Reviewed": "已评审",
      "page (water section)": "页（水部）", "(placeholder)": "（占位）", "⚠ Demo-only warning.": "⚠ 仅供演示。", "· local-only": "· 仅限本库",
      "· shareable with Archive": "· 可与档案库共用", "/5.0 · (PUBLISHED forbidden)": "/5.0 ·（不允许发表）", "PUBLISHED forbidden": "不允许发表",
      "En": "英文", "Zh": "中文", "Primary": "主要导航", "1. Projects": "1. 项目", "2. Articles": "2. 文章", "3. Exhibitions": "3. 展览",
      "4. Methods": "4. 方法", "5. Infrastructure": "5. 基础设施", "(6 items: 3 articles + 3 public pages)": "（6 项：3 篇文章 + 3 个公开页面）",
      "Format Demo ·": "格式示例 ·", "Schema · 16 字段": "字段 · 16 个", "v1.0 Candidate": "v1.0 候选版",
      "v1.0 Candidate Article · 重点文章": "v1.0 重点文章（候选版）",
      "STRICTLY READ-ONLY ID LINK · 不自动生成正文 · 不直接进入 PUBLISHED": "只引用编号 · 不自动生成正文 · 不直接进入发表",
      "8 invariants · PUBLISHED forbidden · 不自动生成正文": "8 条规则 · 不允许发表 · 不自动生成正文", "PUBLISHED (禁止)": "已发表（禁止）",
      "· 8 sections · 10 evidence callouts": "· 8 节 · 10 处证据提示",
      "· claim → citation → page → source → reliability": "· 论断 → 引用 → 页码 → 来源 → 可靠程度",
      "· citation-required-per-claim 政策": "· 每条论断都要有引用", "· machine-readable 合并证据集": "· 机器可读的合并证据集",
      "· 书格 = source platform (NOT publisher)": "· 书格是来源平台，不是出版者",
      "SIMULATED WORKFLOW — NOT EXTERNAL PEER REVIEW": "模拟流程，不是外部同行评审",
      "⚠️ SIMULATED WORKFLOW / NOT EXTERNAL PEER REVIEW": "⚠️ 模拟流程，不是外部同行评审",
      "⚠ Read-only ID reference only. No full text exposed.": "⚠ 只引用编号，不提供全文。",
      "Read-only ID reference only. No archive content fetched.": "只引用编号，没有读取档案内容。",
      "Full text unavailable — citation_id references only. (inherited from v0.7 bibliography.full_text_unavailable=true)": "没有全文，只引用编号。（沿用 v0.7 的 full_text_unavailable=true）",
      "Demo record only; P5-E will populate with actual archive visits.": "仅为示例；P5-E 才会填入真实的档案查阅记录。",
      "SHALL NOT expose full_text of any work/institution in any export": "任何导出都不得提供著作或机构的全文",
      "SHALL include Conan Xin Archive Bridge footer in every export": "每次导出都必须带上档案对接的页脚",
      "SHALL NOT export body_excerpt > 200 chars from v0.7 paragraphs": "不得导出超过 200 字的段落节选（v0.7）",
      "author selects article_id + review_status target (must be REVISED or above to export)": "作者选择文章和目标状态（已修订以上才能导出）",
      "author selects format (Markdown / CSL JSON / BibTeX)": "作者选择格式（Markdown / CSL JSON / BibTeX）",
      "export_specs renders article content into target format (read-only, no auto-generation)": "按所选格式生成文件（只读，不自动生成内容）",
      "research_team downloads exported file (manual, no API)": "研究人员手动下载文件（没有 API）",
      "SHALL NOT change Citation ID format (SHUGE:p<post_id>:<page_seq>) in any export": "任何导出都不得改变引用编号的格式（SHUGE:p<post_id>:<page_seq>）",
      "SHALL NOT auto-generate article 正文 (only render from existing draft paragraphs)": "不得自动生成文章正文，只能用已有的草稿段落",
      "exported file is marked with v0.8 watermark: \"Generated by SHUGE DH Research Platform v0.8 · READ-ONLY ID LINK\"": "导出的文件带有 v0.8 水印：“Generated by SHUGE DH Research Platform v0.8 · READ-ONLY ID LINK”",
      "(PUBLISHED forbidden)": "（不允许发表）", "中 (ZH)": "中文", "中 (Zh)": "中文", "3 (3 shared + 1 local)": "3 类共用，1 类仅限本库",
      "Total Works": "著作总数", "Total Institutions": "机构总数", "Citations Cited Once": "只引用过一次的",
      "Citations Cited Multiple Times": "引用过多次的", "Max Citation Count": "最多的引用次数", "Total Drafts Referenced": "涉及的草稿数",
      "Institutions Deduped": "去重后的机构数", "Evidence Cards": "证据卡片", "Place Entities": "地点", "Place ↔ Card Bindings": "地点与卡片的对应",
      "Graph Nodes": "图谱节点", "Graph Edges": "图谱连线", "Citations Referenced": "用到的引用", "A. Evidence": "A. 证据",
      "B. Place": "B. 地点", "C. Fieldwork": "C. 田野", "Demo Records": "示例记录", "Phases": "阶段", "Status Types": "状态类型",
      "Schema Fields": "字段", "Phase C: Transcription & matching": "阶段 C：转录与匹配", "Places": "地点", "Evidence Graph": "证据图谱",
      "Collections": "专题集", "Source Platform": "来源平台", "Original Holder": "原收藏者", "Original Creator": "原作者",
      "Limitation": "限制", "Embeddings / 向量数据库": "向量数据库", "自动 PUBLISHED": "自动发表", "Total Articles": "文章总数",
      "Articles in DRAFT": "草稿状态的文章", "Articles in REVIEW": "评议中的文章", "Articles in REVISED": "已修订的文章",
      "Articles in PUBLISHED": "已发表的文章", "Total Sections": "章节总数", "Total Paragraphs": "段落总数", "Total Word Count": "总字数",
      "Workflow States": "流程状态", "Workflow Transitions": "状态流转", "Archive Bridge Invariants": "对接规则",
      "Schema Additions v0.8": "v0.8 新增字段", "Total Drafts": "草稿总数", "Total Sections (所有 draft)": "章节总数（所有草稿）",
      "Total Paragraphs (所有 draft)": "段落总数（所有草稿）", "Total Citation Links (段落级)": "引用链接总数（段落级）",
      "Total Evidence Card Links (段落级)": "证据卡片链接总数（段落级）", "Total Field Note Bindings (段落级)": "田野笔记绑定总数（段落级）",
      "Total Word Count (estimated)": "总字数（估算）", "Total Revisions": "修订总数", "Bibliography: Works": "书目：著作",
      "Bibliography: Institutions": "书目：机构", "Bibliography: Citations": "书目：引用",
      "Conan Xin Bridge Invariants": "与 Conan Xin 的对接规则", "Section 总数": "章节总数", "Paragraph 总数": "段落总数", "Draft 链接": "草稿链接",
      "sections · 5 sections × 9 paragraphs": "章节 · 5 章 × 9 段", "outline · 5 sections 推荐结构": "提纲 · 建议分 5 章",
      "绑定原则 (Binding Principle):": "绑定原则：", "标识原则 (Identification Principle):": "标识原则：",
      "限制原则 (Limitation Principle):": "限制原则：", "步骤 1 · claim 起草:": "步骤 1 · 起草论断：", "步骤 2 · citation 绑定:": "步骤 2 · 绑定引用：",
      "步骤 3 · reliability 评级:": "步骤 3 · 评定可靠程度：", "步骤 4 · role 澄清:": "步骤 4 · 厘清角色：", "步骤 5 · provenance 不变:": "步骤 5 · 来源不变：",
      "Methods Note · Citation-bound Historical Research": "方法说明 · 受引用约束的历史研究",
      "SIMULATED WORKFLOW / NOT EXTERNAL PEER REVIEW": "模拟流程，不是外部同行评议", "Reliability Tier 标准": "可靠程度的分级标准",
      "📋 Reliability Tier 标准": "📋 可靠程度的分级标准", "SHALL MAY": "允许", "var(--seal-red)": "印泥红", "var(--status-green)": "状态绿",
      "var(--archival-brown)": "档案棕", "var(--ink-charcoal)": "墨灰", "work": "著作", "institution": "机构", "citation": "引用",
      "place": "地点", "— Field Note Input Spec": "— 田野笔记录入规范", "— Publication Workflow": "— 发表流程",
      "— Publication Workflow Hub": "— 发表流程", "— Export Layer": "— 导出", "— Research Portfolio": "— 研究作品集",
      "— Peer Review Records": "— 评审记录", "— Peer Review Records (v0.9)": "— 评审记录（v0.9）", "— Drafts (v0.7)": "— 草稿（v0.7）",
      "— Bibliography (v0.7)": "— 书目（v0.7）", "— Projects (v0.6)": "— 研究项目（v0.6）", "— Workspaces (v0.5)": "— 工作区（v0.5）",
      "— Conan Xin Archive Bridge": "— 与 Conan Xin Archive 对接",
      "— Markdown / CSL JSON / BibTeX Export": "— 导出 Markdown / CSL JSON / BibTeX",
      "— §3.1 Article schema · §5 boundaries": "— §3.1 文章的字段定义 · §5 边界",
      "— §3.1 Draft schema · §6 writing flow": "— §3.1 草稿的字段定义 · §6 写作流程",
      "— §3.2 Publication Workflow · §3.4 Bridge": "— §3.2 发表流程 · §3.4 对接", "— §3.3 Bibliography Layer": "— §3.3 书目层",
      "— §3.3 Export Layer · §5 boundaries": "— §3.3 导出层 · §5 边界", "— Research Writing hub": "— 研究写作",
      "— Research Writing (v0.7)": "— 研究写作（v0.7）", "— Research Projects (v0.6)": "— 研究项目（v0.6）",
      "— Research Articles (v0.8)": "— 研究文章（v0.8）", "— Evidence Explorer (v0.4)": "— 证据浏览（v0.4）",
      "— 3 Research Drafts": "— 3 份研究草稿", "— 3 Research Workspaces": "— 3 个研究工作区", "— ID-only Archive Bridge": "— 只引用编号的档案库对接",
      "— Archive Bridge schema": "— 档案库对接的字段定义", "— Works + Institutions + Citations": "— 著作、机构、引用",
      "— Fieldwork Bridge schema": "— 田野对接的字段定义", "— v0.4 Fieldwork Bridge (schema-only)": "— v0.4 田野对接（只有字段定义）",
      "— 4 demo field notes (v0.5)": "— 4 条示例田野笔记（v0.5）", "— schema + 4 demo notes (4.7 KB)": "— 字段定义 + 4 条示例笔记（4.7 KB）",
      "— Place schema + 10 records": "— 地点的字段定义 + 10 条记录", "— 19 bindings": "— 19 条对应关系", "no-collection": "未归专题集",
      "21 unique IDs": "21 个不同编号", "evidence card (12)": "证据卡片（12）", "place entity (10)": "地点（10）",
      "fieldwork record (schema)": "田野记录（字段定义）", "read-only JSON": "只读 JSON", "schema + 2 demo records": "字段定义 + 2 条示例",
      "place (10)": "地点（10）", "work (9)": "著作（9）", "citation (21)": "引用（21）", "collection (2)": "专题集（2）",
      "evidence_card (12)": "证据卡片（12）", "P5-E pipeline script": "P5-E 流程脚本", "folder.": "目录。", "page.": "页面。",
      "(empty array)": "（空数组）", "private": "不公开", "xin's discretion; v0.6 has zero read access": "由本人决定；v0.6 无法读取",
      "(ACTIVE)": "（使用中）", "· stable across 3 rebuilds": "· 三次重建结果一致", "FTS5 index": "FTS5 索引",
      "collection governance": "专题集管理", "research runs": "研究运行", "workspaces": "工作区", "exhibition site": "展览网站", "pages": "页",
      "pages ·": "页 ·", "chars ·": "字 ·", "rows ·": "行 ·", "memberships ·": "条收录关系 ·", "runs ·": "次运行 ·", "claims ·": "条论断 ·",
      "workspaces ·": "个工作区 ·", "PASS (12/12 negative controls)": "通过（12/12 个反例）",
      "12/12 negative control abstention": "12/12 个反例全部拒答",
      "summary: 12 terms probed · 0 with cross-work hits": "小结：查了 12 个词 · 0 个跨著作命中", "optional": "选填",
      "anonymized in v0.4": "v0.4 已匿名", "placeholder in v0.4": "v0.4 占位", "placeholder in v0.5": "v0.5 占位", "Phase C": "阶段 C",
      "Phase D": "阶段 D", "real GPS; placeholder if null": "真实坐标；空值表示占位", "natural language": "自然语言",
      "natural language observation": "用自然语言写的观察", "no actual photo files in v0.6; only count": "v0.6 没有照片文件，只有数量",
      "real name OR anonymized alias": "真名或化名", "audit trail ID — assigned by input pipeline (P5-E)": "审计编号，由录入流程分配（P5-E）",
      "deterministic ID, server-assigned or manual pre-allocated": "固定编号，由系统分配或事先手工分配",
      "canonical v0.4+ style — NO 'place-' prefix": "沿用 v0.4 以来的写法，不加 place- 前缀",
      "must match places.json place_id": "必须是 places.json 里的 place_id", "(linked)": "（已关联）", "page 1 (linked)": "第 1 页（已关联）",
      "page 50 (linked)": "第 50 页（已关联）", "(field note NEEDS_REVIEW)": "（田野笔记待复核）", "(field note UNVERIFIED)": "（田野笔记未核实）",
      "(method-level, not empirical)": "（方法层面，非实证）", "3 drafts": "3 份草稿", "3 pages · 2 works": "3 页 · 2 部著作",
      "NO (full_text_unavailable=true)": "否（full_text_unavailable=true）", "(architecture RQ)": "（建筑类问题）",
      "(cross-cutting RQ)": "（交叉类问题）", "❌ (cross-cutting)": "❌（交叉类）", "(none)": "（无）",
      "✅ PASS (audit recorded in": "✅ 通过（审查记录见", "✅ PASS (3 works explicit)": "✅ 通过（3 部著作均已写明）", "✅ PASS (9/9)": "✅ 通过（9/9）",
      "✅ PASS (6/6 verbatim)": "✅ 通过（6/6 原样）", "✅ PASS (15/15 v0.5-v0.9 files unchanged)": "✅ 通过（v0.5–v0.9 的 15 个文件均未改动）",
      "✅ PASS (no new images, no new pages)": "✅ 通过（没有新图像、新页面）", "✅ PASS (REVIEW — awaiting approval)": "✅ 通过（评议中，等待批准）",
      "✅ PASS (watermark in /review/ + main article)": "✅ 通过（/review/ 和主文章都有水印）", "✅ PASS (this file)": "✅ 通过（即本文件）",
      "Peer Review demo labeled SIMULATED": "评审示例已标明是模拟", "§1 intro": "§1 引言", "§2 physical-life": "§2 物质生命",
      "§3 rivers": "§3 河流", "§4 field-obs": "§4 田野观察", "§5 discussion": "§5 讨论", "§6 limitations": "§6 限制",
      "§7 ethics": "§7 伦理", "§8 closing": "§8 结语", "NARROW": "收窄", "KEEP": "保留", "SUPPORTED (dynasty only)": "有支持（仅朝代）",
      "SUPPORTED (profile)": "有支持（地点资料）", "SUPPORTED obs + LIMITATION (compared)": "观察有支持，比较有限制", "Total: 10": "共 10 条",
      "v1.0 Candidate · Evidence Appendix · 2026-09-28": "v1.0 候选版 · 证据附录 · 2026-09-28",
      "v1.0 Candidate · Methods Note · 2026-09-28": "v1.0 候选版 · 方法说明 · 2026-09-28", "DRAFT →": "草稿 →", "REVIEW →": "评议中 →",
      "REVISED →": "已修订 →", "DRAFT ·": "草稿 ·", "REVIEW ·": "评议中 ·", "REVISED ·": "已修订 ·", "claims ≥ 1": "论断 ≥ 1",
      "author revision + reviewer re-eval": "作者修订 + 评审人复评", "SHALL NOT change Citation ID": "改变引用编号",
      "SHALL NOT change Citation ID (SHUGE:p<post_id>:<page_seq> 原样)": "改变引用编号（SHUGE:p<post_id>:<page_seq> 保持原样）",
      "SHALL NOT auto-write content": "自动写正文", "SHALL NOT auto-write abstract/methods/limitations 内容": "自动写摘要、方法或限制",
      "SHALL NOT auto-publish (review_status=DRAFT, v0.9 boundary)": "自动发表（review_status=DRAFT，v0.9 边界）",
      "📎 Citation:": "📎 引用：", "📎 Citations:": "📎 引用：", "📎 Citation (anchor):": "📎 引用（锚点）：", "📎 Field Note:": "📎 田野笔记：",
      "· Linked Citation:": "· 关联引用：", "§6.1 · methodological limitation": "§6.1 · 方法上的限制", "(simulated workflow),": "（模拟流程），",
      "v1.0 Candidate · REVIEW · 2026-09-28": "v1.0 候选版 · 评议中 · 2026-09-28",
      "· 27 paragraphs · 5 binding_state": "· 27 段 · 5 种绑定状态",
      "· 3 works · 1 institution · 6 citations": "· 3 部著作 · 1 个机构 · 6 条引用", "· 12 evidence cards": "· 12 张证据卡片",
      "· language: zh-CN": "· 语言：中文", "prefix:": "前缀：", "· owner: v0.7 (local)": "· 归属：v0.7（本库）",
      "· owner: v0.5+ (shared)": "· 归属：v0.5+（共用）", "— §3 Peer Review Record Schema": "— §3 评审记录的字段定义",
      "Acquisition pilot": "采集试点", "5 works · OCR · COMPLETE": "5 部著作 · 文字识别 · 已完成", "Core corpus v1": "核心语料 v1",
      "Citation search": "引用检索", "research_search.py + run · COMPLETE": "research_search.py + 运行记录 · 已完成",
      "Case studies": "案例研究", "5 case studies + verified-false · COMPLETE": "5 个案例 + 反例核验 · 已完成",
      "Core corpus v2 (JDA)": "核心语料 v2（JDA）", "3 JDA works frozen · COMPLETE": "3 部 JDA 著作已冻结 · 已完成",
      "Citations + packs": "引用与资料包", "23 runs + 378 claims · COMPLETE": "23 次运行 + 378 条论断 · 已完成",
      "Thematic collections": "专题集", "2 collections + 283 memberships · COMPLETE": "2 个专题集 + 283 条收录关系 · 已完成",
      "Governance + workspaces": "管理规则与工作区", "3 workspaces + 20 QA · COMPLETE": "3 个工作区 + 20 组问答 · 已完成",
      "Prototype site": "网站原型", "4 pages + 6 JSON · COMPLETE": "4 页 + 6 个 JSON · 已完成", "5 exhibition rooms": "5 个展厅",
      "this prototype · IN PROGRESS": "即本原型 · 进行中",
      "Collection Governance · 283 memberships · 2 collections": "专题集管理 · 283 条收录关系 · 2 个专题集",
      "Public Exhibition (v0.1 → v0.2 → v0.3)": "公开展览（v0.1 → v0.2 → v0.3）",
      "GitHub Issue #8 (P5-C): collection schema + memberships": "GitHub Issue #8（P5-C）：专题集的字段定义与收录关系",
      "GitHub Issue #9 (P5-D): governance + precision + compare": "GitHub Issue #9（P5-D）：管理规则、准确率与比较",
      "GitHub Issue #9 (P5-D): rebuild idempotent + snapshot diff": "GitHub Issue #9（P5-D）：重建结果一致与快照对比",
      "GitHub Issue #9 (P5-D) Track D: cross-collection compare": "GitHub Issue #9（P5-D）D 组：跨专题集比较",
      "historical-hydrology (WORK scope)": "historical-hydrology（按著作收录）", "322,030 chars": "322,030 字",
      "933 (searchable=1)": "933（searchable=1）", "auto-rebuilt · REVIEWED · confidence ≥ 0.5": "自动重建 · 已复核 · 置信度 ≥ 0.5",
      "(active)": "（使用中）", "MANUAL=2 · REVIEWED=1039": "手工 2 · 复核 1039", "MANUAL=2 · REVIEWED=1181": "手工 2 · 复核 1181",
      "MANUAL（2 WORK seeds）+ REVIEWED（63 PAGE auto-rebuilt）": "手工（2 部著作种子）+ 复核（自动重建的 63 页）", "PENDING": "待处理",
      "· gate PASS": "· 关卡通过", "· 12/12 negative queries correctly INSUFFICIENT_EVIDENCE": "· 12/12 个反例都正确答为“证据不足”",
      "· since P5-B2": "· 自 P5-B2 起", "— 4 layers · 18 events (6.2 KB)": "— 4 个图层 · 18 个事件（6.2 KB）",
      "— 4 timeline layers · 18 events (v0.5)": "— 4 个时间线图层 · 18 个事件（v0.5）", "— Research Workspaces": "— 研究工作区",
      "— Field Notebook": "— 田野笔记", "— 6 RQ · all OPEN": "— 6 个研究问题 · 全部待研究",
      "🔍 Reliability: LOW (field note verification_status=UNVERIFIED)": "🔍 可靠程度：低（田野笔记未核实）",
      "🔍 Reliability: MEDIUM (field note verification_status=NEEDS_REVIEW)": "🔍 可靠程度：中（田野笔记待复核）"
    },
    "keys": {
      "title_zh": "中文标题", "title_en": "英文标题", "short_title_zh": "中文短标题", "short_title_en": "英文短标题", "draft_title_en": "英文标题",
      "owner": "负责人", "Abstract (zh)": "中文摘要", "Abstract (en)": "英文摘要", "Review notes": "评审意见", "type": "类型", "url": "网址",
      "dynasty": "朝代", "language": "语言", "collection_slug": "专题集", "collection": "专题集", "institution_id": "机构",
      "page_count_estimate": "估计页数", "Unique work_ids": "涉及文献", "Citation ID immutable": "引用编号不变",
      "evidence_card_count(v0.3)": "证据卡片数（v0.3）", "citation_id_format": "引用编号格式", "project_id": "项目",
      "research_question": "研究问题", "workspace": "工作区", "Unique ID": "唯一编号", "Valid Place": "有效地点", "Citation Format": "引用格式",
      "Optional IDs": "选填编号", "Enum Status": "状态取值", "Photo Count": "照片数量", "WGS84 Range": "WGS84 范围", "Worker": "记录人",
      "Weather": "天气", "Equipment": "设备", "Photos": "照片", "Audio": "录音", "Raw notes": "原始笔记", "Next action": "下一步",
      "verification": "核实", "linked_ws": "关联工作区", "linked_article": "关联文章", "linked_places": "关联地点",
      "linked_citations": "关联引用", "linked_notes": "关联笔记", "linked_rooms": "关联展厅", "linked_cases": "关联案例",
      "linked_cards": "关联卡片", "linked_card": "关联卡片", "gaps_open": "未解决缺口", "draft_id": "草稿", "sections": "章节",
      "paragraphs": "段落", "claims": "论断", "citations": "引用", "public_page": "公开页面", "description_zh": "中文说明",
      "description_en": "英文说明", "used_in": "用于", "label_zh": "中文名", "label_en": "英文名", "count": "数量", "examples": "示例",
      "size": "大小", "sources": "来源", "files": "文件", "namespaces": "命名空间", "Entry criteria": "进入条件", "Exit criteria": "完成条件",
      "Reviewer action": "评审动作", "Transitions from this state": "可以转到", "last_revised_at": "最近修订", "article": "文章",
      "draft": "草稿", "reviewer": "评审人", "started": "开始", "submitted": "提交", "overall_score": "总分",
      "next_state_recommendation": "建议的下一状态", "decision": "决定", "review_status": "评审状态", "Status": "状态", "Version": "版本",
      "project": "项目", "bibliography_works": "引用的著作", "bibliography_citations": "引用编号", "archive_note_ids": "档案库笔记",
      "archive_note_ids (FN-*)": "档案库笔记（FN-*）", "archive_rq_ids": "档案库问题", "archive_rq_ids (rq-*)": "档案库问题（rq-*）",
      "archive_gap_ids": "档案库缺口", "archive_gap_ids (gap-*)": "档案库缺口（gap-*）", "linked_workspace_id (ws-*)": "关联工作区（ws-*）",
      "linked_project_id (rp-*)": "关联项目（rp-*）", "archive IDs": "档案库编号", "sub_questions": "子问题", "research_questions": "研究问题",
      "open_questions": "未解决问题", "places": "地点", "evidence_cards": "证据卡片", "field_notes": "田野笔记", "timeline_events": "时间线事件",
      "citations/evidence_cards/field_notes": "引用 / 证据卡片 / 田野笔记", "paragraph_ids": "段落", "rqs": "研究问题", "gaps": "缺口",
      "rubric_dimensions_reviewed": "评审的维度", "workspace_id": "工作区", "works_in_collection": "专题集内的著作",
      "all_evidence_cards_have_v3_fields": "证据卡片字段齐全（v3）", "citation_ids_unchanged_since": "引用编号未变，起自"
    },
    "heads": {
      "type": "类型", "status": "状态", "field": "字段", "note": "说明", "count": "数量", "id": "编号", "label": "名称", "name": "名称",
      "title": "标题", "heading": "标题", "text": "内容", "date": "日期", "item": "项目", "place": "地点", "places": "地点",
      "category": "类别", "required": "必填", "optional": "选填", "method": "方式", "format": "格式", "description": "说明",
      "meaning": "含义", "example": "示例", "examples": "示例", "source": "来源", "file": "文件", "target": "对象", "tool": "工具",
      "scale": "规模", "color": "颜色", "total": "合计", "action": "处理", "weight": "权重", "section": "章节", "sections": "章节",
      "section_id": "章节", "paragraphs": "段落", "paragraph_id": "段落编号", "word_count": "字数", "claims": "论断", "claim_id": "论断编号",
      "citations": "引用", "citation_id": "引用编号", "citation ids": "引用编号", "citation_ids": "引用编号", "short_form": "简称",
      "short_form_zh": "中文简称", "short_form_en": "英文简称", "full_text": "全文", "cited_count": "引用次数", "cited_in_drafts": "用在哪些草稿",
      "include terms": "收录词", "min confidence": "最低可信度", "definition": "定义", "definition version": "定义版本",
      "corpus fingerprint": "语料指纹", "memberships": "收录页数", "membership review status": "收录审核状态", "inclusion method": "收录方式",
      "rebuild idempotent": "重建结果一致", "snapshot chain": "快照链", "collection": "专题集", "collections": "专题集",
      "cross-collection compare": "专题集对比", "slug": "代号", "created": "创建时间", "workspace": "工作区", "workspace_id": "工作区编号",
      "workspace runs": "工作区运行记录", "project": "项目", "projects": "项目", "works": "著作", "work": "著作", "work_id": "文献编号",
      "page": "页", "page_seq": "页序", "chars": "字数", "conf": "可信度", "ocr": "文字识别", "qa": "质检", "matched_terms": "命中词",
      "retrieval_score": "检索得分", "text_reliability": "文字可靠程度", "chapter pages": "本章页数", "shuge url": "书格链接",
      "abstention": "拒答", "abstention (negative controls)": "拒答（反例测试）", "review": "评审", "review status": "评审状态", "tier": "层级",
      "layer": "图层", "events": "事件", "time span": "时间范围", "sample event": "示例事件", "places (unique)": "地点（去重）",
      "citations (unique)": "引用（去重）", "case studies": "案例", "linked cases": "关联案例", "linked places": "关联地点",
      "linked rq": "关联问题", "linked_citation_ids": "关联引用", "linked_archive_rq_ids": "关联的档案库问题", "notes": "笔记",
      "notes count": "笔记数", "note_id": "笔记编号", "place_id": "地点编号", "rq": "研究问题", "rq_id": "问题编号",
      "rq (open/total)": "研究问题（未解决/总数）", "sub-questions": "子问题", "gaps": "缺口", "evidence": "证据", "evidence cards": "证据卡片",
      "bound cards": "绑定卡片", "total evidence_links": "证据链接总数", "unique citations": "引用（去重）", "reuse ratio": "复用率",
      "most_reused_citation": "复用最多的引用", "draft_id": "草稿编号", "static?": "是否静态", "node type": "节点类型", "edge type": "连线类型",
      "total fields": "字段总数", "validation rules": "校验规则", "future implementation": "以后的实现", "total notes": "笔记总数",
      "by place": "按地点", "by status": "按状态", "phase": "阶段", "duration": "时长", "deliverables": "产出", "link field": "关联字段",
      "citation-bound": "受引用约束", "dimension": "维度", "dimension_id": "维度编号", "passing score": "及格分", "dynasty": "朝代",
      "dynasty (era)": "朝代", "claim text (excerpt)": "论断（节选）", "page_id (work.page)": "页码（文献.页）", "source / work": "来源 / 文献",
      "reliability": "可靠程度", "limitation": "限制", "page_count_estimate": "估计页数", "v0.7 title_zh (placeholder)": "v0.7 中文标题（占位）",
      "verification_status": "核实状态", "binding_state": "绑定状态", "body_excerpt (max 200)": "正文节选（最多 200 字）", "rule_id": "规则编号",
      "requirement": "要求", "initial status": "初次状态", "post-narrowing status": "收窄后的状态", "resolve?": "能否定位",
      "v0.6 status": "v0.6 状态", "v0.6 value": "v0.6 取值", "v0.6 id": "v0.6 编号", "v0.6 new": "v0.6 新增",
      "v0.6 schema additions": "v0.6 新增字段", "v0.5 count": "v0.5 数量", "id type": "编号类型", "id types shared": "共用编号类型",
      "contract fields": "约定字段", "invariants": "不变规则", "bridge demo": "对接示例", "cross-archive namespace": "跨库命名空间",
      "read direction": "读取方向", "write direction": "写入方向", "added to": "加在哪里", "out_of_collection_leakage": "专题集外泄漏",
      "verified_false_regression": "已核实项的误报回归", "unsupported_claim_sentences": "无依据论断", "citation_ids_unchanged": "引用编号未变",
      "provenance_unchanged": "来源记录未变"
    },
    "patterns": [
      ["^([▶▼▸▾]) drilldown$", "$1 详情"],
      ["^([▶▼▸▾]) (\\d+)-section (?:drilldown|profile)$", "$1 $2 项详情"],
      ["^([▸▾]) show evidence ledger$", "$1 展开证据台账"],
      ["^([▸▾]) hide evidence ledger$", "$1 收起证据台账"],
      ["^([▸▾]) Citation path \\((\\d+) steps\\)$", "$1 引用路径（$2 步）"],
      ["^\\[?step (\\d+)\\]?$", "第 $1 步"],
      ["^Step (\\d+)(:?)$", "第 $1 步$2"],
      ["^(\\d+) (?:field )?notes?$", "$1 条笔记"],
      ["^(\\d+) (?:cites?|citations?)$", "$1 处引用"],
      ["^(\\d+) projects?$", "$1 个项目"],
      ["^(\\d+) cards?$", "$1 张卡片"],
      ["^(\\d+) places?$", "$1 个地点"],
      ["^(\\d+) gaps?$", "$1 个缺口"],
      ["^(\\d+) gaps? open$", "$1 个缺口未解决"],
      ["^(\\d+)/(\\d+) RQ open$", "$2 个问题中 $1 个未解决"],
      ["^(\\d+) photos?$", "$1 张照片"],
      ["^(\\d+) rec$", "$1 段录音"],
      ["^(\\d+)-(\\d+) weeks?$", "$1–$2 周"],
      ["^(\\d+) weeks?$", "$1 周"],
      ["^(\\d+) include terms$", "$1 个收录词"],
      ["^all \\((\\d+)\\)$", "全部（$1）"],
      ["^Comments \\((\\d+)\\)$", "评语（$1）"],
      ["^(?:article|Article) (\\d+)$", "文章 $1"],
      ["^(?:draft|Draft) (\\d+)$", "草稿 $1"],
      ["^Layer (\\d+)$", "第 $1 层"],
      ["^page (\\d+)$", "第 $1 页"],
      ["^round (\\d+)$", "第 $1 轮"],
      ["^Exh (v[\\d.]+)$", "展览 $1"],
      ["^Format Demo · (.+)$", "格式示例 · $1"],
      ["^workspace: —$", "工作区：—"],
      ["^(§[\\d.]+) · claim$", "$1 · 论断"],
      ["^(§[\\d.]+) · claim \\+ observation$", "$1 · 论断与观察"],
      ["^(§[\\d.]+) · conceptual reflection$", "$1 · 概念反思"],
      ["^NOT_SUPPORTED: (\\d+) ✓$", "不支持：$1 ✓"],
      ["^natural_river \\((\\d+)\\)$", "自然河流（$1）"],
      ["^historical_city \\((\\d+)\\)$", "历史城市（$1）"],
      ["^architectural_type \\((\\d+)\\)$", "建筑类型（$1）"],
      ["^infrastructure \\((\\d+)\\)$", "基础设施（$1）"],
      ["^waterway \\((\\d+)\\)$", "水道（$1）"],
      ["^\\((\\d+) items\\)$", "（$1 项）"],
      ["^Step (\\d+) · step_\\d+:$", "第 $1 步："],
      ["^(\\d+) sub[- ]questions?$", "$1 个子问题"],
      ["^score (\\d)/5$", "得分 $1/5"],
      ["^(.+) · Public Article Page$", "$1 · 公开页面"],
      ["^card (F\\d+) — (.+)$", "卡片 $1 — $2"],
      ["^(\\d+) PAGE 成员 \\(天工开物\\)$", "收录《天工开物》$1 页"],
      ["^Sections:(\\d+)$", "章节：$1"],
      ["^Paragraphs:(\\d+)$", "段落：$1"],
      ["^Claims:(\\d+)$", "论断：$1"],
      ["^Citations \\(unique\\):(\\d+)$", "不同引用：$1"],
      ["^Evidence Cards \\(unique\\):(\\d+)$", "不同证据卡片：$1"],
      ["^Field Notes \\(unique\\):(\\d+)$", "不同田野笔记：$1"],
      ["^Evidence Links \\(topology\\):(\\d+)$", "证据链接：$1"],
      ["^Revisions:(\\d+)$", "修订：$1"],
      ["^Word Count:(\\d+) 字$", "字数：$1"],
      ["^Word Count \\(估算\\):(\\d+) 字$", "字数（估算）：$1"],
      ["^Bibliography:works=(\\d+) · institutions=(\\d+)$", "书目：著作 $1 · 机构 $2"],
      ["^collections: (.+)$", "专题集：$1"],
      ["^sections/paragraphs/claims: (.+)$", "章节/段落/论断：$1"],
      ["^citations/evidence_cards/field_notes: (.+)$", "引用/证据卡片/田野笔记：$1"],
      ["^archive IDs: (.+)$", "档案编号：$1"],
      ["^: requires (.+)$", "：条件 $1"],
      ["^research workspace (\\d+)$", "研究工作区 $1"],
      ["^research workspace (\\d+) \\(cross\\)$", "研究工作区 $1（交叉）"]
    ]
  } /* names:end */;
  var patterns = NAMES.patterns.map(function(p) { return [new RegExp(p[0]), p[1]]; });
  var has = Object.prototype.hasOwnProperty;

  function chinese(text, head) {
    var key = text.replace(/\s+/g, ' ').trim();
    if (!/[A-Za-z]{2}/.test(key)) return text;
    var name = null, field = /^(· )?(.+):$/.exec(key);
    if (head && has.call(NAMES.heads, key.toLowerCase())) name = NAMES.heads[key.toLowerCase()];
    else if (has.call(NAMES.labels, key)) name = NAMES.labels[key];
    else if (field && has.call(NAMES.keys, field[2])) name = (field[1] || '') + NAMES.keys[field[2]] + '：';
    for (var i = 0; name === null && i < patterns.length; i++) {
      if (patterns[i][0].test(key)) name = key.replace(patterns[i][0], patterns[i][1]);
    }
    return name === null ? text : text.replace(text.trim(), function() { return name; });
  }

  function translate(node) {
    if (node.nodeType === 3) {
      var parent = node.parentElement;
      if (!parent || parent.closest('code,pre,script,style,textarea')) return;
      var name = chinese(node.data, !!parent.closest('th'));
      if (name !== node.data) node.data = name;
    } else if (node.nodeType === 1) {
      var walker = document.createTreeWalker(node, 4), texts = [];
      while (walker.nextNode()) texts.push(walker.currentNode);
      texts.forEach(translate);
    }
  }

  translate(document.body);
  new MutationObserver(function(records) {
    records.forEach(function(record) { record.addedNodes.forEach(translate); });
  }).observe(document.body, { childList: true, subtree: true });
})();
