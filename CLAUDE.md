# CLAUDE.md — conanxin/conanxin.github.io

> **仓库**: `conanxin/conanxin.github.io` (Conan Xin · 数字花园)
> **Agent 主入口**: [`AGENTS.md`](AGENTS.md)
> **设计规范**: [`docs/SITE_DESIGN.md`](docs/SITE_DESIGN.md)
> **视觉权威源**: [`assets/site/design.css`](assets/site/design.css)
> **本文件只列工程性约束**,不维护设计规则。

---

## 1. 当你在本仓库工作时

1. **Per-file `git add`** — 永远不要 `git add .` 或 `git add -A`。本仓库 `projects/` `drafts/` `research-terminal/` 等目录下有大量子项目,选择性暂存避免误带无关改动。
2. **不引入 web 字体** — 系统字体栈 (`Noto Sans CJK SC`, `Noto Serif CJK SC`, `PingFang SC`, `Microsoft YaHei`) 是中文优先内容站点的正确选择;不提议 Google Fonts 或自托管 web 字体。源文件里残留的 Google 字体链接和 `@import` 由 `scripts/build_site.py` 在构建时删掉：这类样式会让整页一直空白，直到 Google 回应。任何页面都不能依赖其他网站的样式、脚本或字体，`scripts/verify_site_browser.py` 会在 PR 里拦住。
3. **不重设全站 `body` / 标题 / 导航 / 按钮 / 正文宽度** — 走 [`assets/site/design.css`](assets/site/design.css) 的 `.site-*` 共享类与 `body.site-unified` 全局规则。需要特殊布局时用**局部作用域**(页内 `<style>` 或局部 class 前缀),不污染其他页面。
4. **新增正式网页必须自行包含完整 HTML、`<head>` 与 `<body>`** — `scripts/build_site.py` 的 `transform()` 在缺失 `<head>` / `<body>` 时返回 `status: 'fragment-unmodified'`,页面不会获得 `body.site-unified`、nav、面包屑、页脚或共享 CSS。**当前不存在自动包装内容片段的构建流程**;不能提交内容片段作为公开页。**但不要重复手写全站导航、页脚、面包屑和公共 CSS 引用** — 这些由 `scripts/build_site.py` 自动注入;源码中重复会出现两套 chrome。
5. **不要手写全站结构** — `<header class="site-header">` / `<footer class="site-footer">` / `<link rel="stylesheet" href="/assets/site/design.css">` / `.site-skip` / `.site-breadcrumb` / `.site-heading` 由 `scripts/build_site.py` 自动注入,源码中重复会出现两套 chrome。**不要**主动写入 `Xin Conan` / `hello@xin-conan.me` / `https://github.com/xin-conan` 等旧值作为占位身份——新页面的源码直接使用 `Conan Xin` / `conanxin@gmail.com` / `https://github.com/conanxin`;`scripts/personalize_site.py` 仅承担历史页面兼容。
6. **不要创建第二套全站样式系统** — 不新建 `/design-system/`、`/styles/site.css`、独立的 `:root` 块、不引入 `sd-*` `theme-*` `custom-*` 类前缀。
7. **不要修改 `styles/main.css` / `styles/post.css` 现有 token**(过渡期旧主题保留,新页面走 `body.site-unified`)。
8. **不要改动已有研究数据 / 引文 / 文章正文 / 专业交互 / 图像** — `tests/test_*.py` 覆盖身份规范化、构建排除、专题兼容等工程约束，**不全面验证研究资产内容**；研究正文与引文的修改仍须单独走 PR 审阅及人工核对。
9. **不要直接 push `main` 或 force push**(除非用户明确同意);see 5.

---

## 2. 构建与发布机制

实际流水线(`.github/workflows/pages.yml`):

```
pull_request → pr-checks（不发布到 Pages）:
1) python3 -m unittest discover -s tests -p 'test_*.py' -v
2) python3 scripts/build_site.py --output .site-build
3) python3 scripts/personalize_site.py .site-build，再检查站内链接和脚本里的名字
4) 安装 Playwright/Chromium 和 Noto CJK 字体
5) python3 scripts/verify_site_browser.py .site-build（1440 / 390）
6) 上传 screenshots + checks.json 工件
同时运行 other-browsers：python3 scripts/verify_other_browsers.py .site-build（Firefox、WebKit 各一个任务）

push main 或 workflow_dispatch(main) → deploy:
1) 相同全量测试 → build → personalize → Playwright
2) upload-pages-artifact (.site-build) → deploy-pages
3) Verify public reader pages（实际公网页面身份 / 样式检查）
```

- **构建与模板排除** — `scripts/build_site.py` 遍历仓库中的 HTML；排除路径段包括 `{.git, .github, .cursor, .site-build, node_modules, __pycache__, templates}`。Stage 2A 已提供四类完整模板 `templates/site/{article,project,exhibition,reference}/index.html`，**templates 不会发布**，由 `tests/test_build_templates.py` 验证。但仓库其他路径里的不完整 HTML 片段仍可能被复制公开；禁止将内容片段直接提交到公开目录。
- **`scripts/personalize_site.py` 的 Person JSON-LD 只在指定路径注入** — 当前规则:`{'index.html', 'about.html', 'src/index.html', 'src/about.html'}`;其他路径不会注入 `<script type="application/ld+json" id="site-person">`(见 `personalize_site.py:85`)。
- **`_config.yml` 与 `Gemfile`** 是 Jekyll 时代遗留(主题 `jekyll-theme-minimal` + 三个插件 + `github-pages` gem);根目录有 `.nojekyll`(0 字节,Mar 31 2026),Jekyll 不运行。**当前发布链路不读取它们**(发布链路由 `.github/workflows/pages.yml` 定义,与 Jekyll 无关);**不声称它们正在生成 RSS 或 sitemap**。本阶段不修改它们。

---

- **登记即发布**：首页“文章与思考”“项目”最新列表、文章计数和 `feed.xml` 由 `scripts/latest.py` 在构建时生成，来源只有 `posts/index.html`（文章）和 `projects/data.json`（项目）。新增文章或项目必须登记，否则 `tests/test_publish_guards.py` 失败。`sitemap.xml` 由 `personalize_site.py` 生成；仓库里的 `feed.xml`、`sitemap.xml` 会被构建结果覆盖，不要手改。文章列表和订阅里的一句话摘要取自文章自己的 `<meta name="description">`，要写成一两句完整的话，不能是截取的开头几行；由 `tests/test_post_pages.py` 检查。
- **由 Markdown 生成的文章**：55 篇的原稿在 `articles/` 和 `research/`。改正文先改原稿，再同步网页；`tests/test_post_pages.py`、`tests/test_post_code_blocks.py` 逐一比对编号和代码块。读书笔记的原文网址要写成看得见的“原文”链接：`$ curl …` 那一行会被全站样式隐藏。
- **发布范围**：`build_site.py` 的 `is_publishable()` 不发布 `src/` `tests/` `scripts/` `tools/` `docs/` `reports/`、根目录说明文件，以及 `drafts/` 与 `projects/` 下的 `backups/`、`*.bak.*`。`drafts/` 与 `projects/` 下 `work/`、`reports/` 里的网页是工作记录，也不发布（其他类型的文件照常发布）。`source/` 目录里的网页抓取副本（`.html`）也不发布：它们会在本站域名下运行原网站的广告和统计脚本。
- **防误删**：`scripts/check_mass_deletion.py` 在 PR 和部署前运行；删除已发布页面，或一次删除超过 20 个内容文件会失败。确需删除时在 PR 标题加入 `[allow-delete]`。
- **失效链接和页面错误**：`scripts/check_links.py .site-build` 检查站内死链、失效锚点和缺失图片，在 PR 里会拦住合并，部署时只报告；`scripts/verify_site_browser.py` 打开每个页面，检查脚本报错、站内 404，露出来的 `undefined`、`[object Object]`、`NaN`、`**`，被脚本整张藏起来的表格和列表，以及被当成标签吞掉的文字和图形：正文里写 `&lt;post_id&gt;`，不写 `<post_id>`；脚本把数据写进 `innerHTML` 时先转义（书格展览用 `js/main.js` 里的 `esc()`）。
- **按钮和脚本**：缺少的函数要等读者点到才报错，页面打开时看不出来。`scripts/check_script_names.py` 用 ESLint 核对每个页面的脚本和 `onclick` 里用到的名字都存在，在 PR 里会拦住合并；本地先 `npm install --prefix <目录> eslint globals`，再运行 `python3 scripts/check_script_names.py .site-build <目录>`。课程页（`projects/how-to-ai-almost-anything-cn/`）的导出、测验、笔记和路线由 `scripts/verify_course_page.py` 逐项操作检查。
- **表格列宽**：`scripts/verify_site_browser.py` 在 390、1024 和 1280 三种宽度下逐页展开折叠内容，检查有没有被挤成一字一行的列、有没有从中间断开的短词和编号（如 `p000/1`），在 PR 里会拦住合并。直接写在页面里的表格，构建时自动套上横向滚动容器；脚本画的三列以上表格，以及放在自带 `overflow` 的框里的表格，要自己加 `site-table-scroll`，由 `tests/test_tables.py` 检查。表头宽度不要写百分比，除非列数固定。
- **Firefox 和 Safari**：`scripts/verify_other_browsers.py` 在 PR 里用 Firefox 和 WebKit（Safari 和 iPhone 上所有浏览器的内核）打开每个页面，检查脚本报错、手机上横向溢出、被挤成一字一行的列和看不清的文字，会拦住合并。`flex` 或 `grid` 里的输入框、长内容要写 `min-width:0`；手机上的窄列要写 `min-width`，Safari 会把没写的列挤成一字一行。
- **文字要看得清**：`scripts/verify_site_browser.py` 逐页计算文字和底色的对比度，低于 1.8 会拦住合并；图片上的文字、停用的控件和装饰数字不算。全站样式会把标题、正文和链接改成深色字，页面里写死的深色方框要改用 `var(--bg-secondary)`、`var(--text-primary)` 等变量。整页是深色设计的项目，加进 `scripts/build_site.py` 的 `NATIVE_PROJECTS`（播客用 `NATIVE_PODCASTS`），保留原配色。做成按钮的链接用 `btn` 类名。
- **公共导航**：顶栏、面包屑和页脚由构建加上，`assets/site/design.css` 会先还原它们，页面里的 `header{}`、`nav{}`、`a{}` 影响不到。页面自己的顶栏和页脚不要叫 `site-header`、`site-footer`；自带的吸顶导航用 `position:sticky`，用 `fixed` 会盖住公共导航。
- **界面文字用中文**：按钮、标签、筛选、栏目名一律写中文；书名、人名、产品名、代码和引文保留原文。文章页的 `RESEARCH`、`5 min` 和 Artvee 每次刷新带来的英文标签，由 `scripts/interface_zh.py` 在构建时换成中文，源文件不用改；出现新标签时在表里加一行，漏加会让 `tests/test_interface_language.py` 失败。书格展览 v1.0 的对照表在它自己的 `js/main.js` 里（`names:start` 到 `names:end`，必须是合法 JSON），构建和浏览器共用；数据、编号、字段名和 `_en` 字段保留原文。`projects/data.json` 新增类型时，在 `projects/index.html` 的 `LABELS` 里补中文名。
- **书格展览的更正**：`projects/shuge-exhibition-v1.0/data/` 的原始数据已冻结，不要改。更正写进同目录的 `label_corrections.json`，页面先显示更正后的名称，再注明原始记录；冻结文件的哈希、更正和 `shuge-source-crosswalk` 的核对结果是否一致，由 `tests/test_label_corrections.py` 检查。
- **登录页脚本**：`research-terminal/` 的页面会接收密码和令牌，只能加载本站脚本，由 `tests/test_research_terminal_scripts.py` 检查；登录流程由 `scripts/verify_research_terminal_login.py` 在 CI 里用模拟服务重放。升级 supabase-js 时，从 npm 包取 `dist/umd/supabase.js`，以新版本号命名放进 `research-terminal/vendor/`，再更新页面引用和测试里的文件名与哈希。登录状态存在 localStorage，同一域名下任何页面运行的外部脚本都能读到，所以其他页面需要的库（如 three.js）也放在本站，不引用 CDN。
- **全屏工具页**：自带样式的页面如果把 `<body>` 本身设为左右布局，构建时会把原内容放进 `.site-app`，导航在上、页脚在下，否则导航会挤占画面。CI 的手机宽度扫描会拦住导航被挤成一列的页面。

---

## 3. 文档维护规则

- `assets/site/design.css` 的 `:root` token 名与 `.site-*` 共享组件类一旦写入,**禁止改名 / 删除**;只允许追加新工具类。命名空间保留作未来扩展。
- 修改 `scripts/build_site.py` / `scripts/personalize_site.py` / `scripts/verify_site_browser.py` 前,必须先在 `tests/test_site_identity.py`(或其他 `tests/test_*.py`)新增或更新对应 unittest,确保 CI 拦截回归。
- 任何 Agent 引入新的"全站级"颜色 / 字体 / 间距 / 装饰之前,**先读** [`docs/SITE_DESIGN.md`](docs/SITE_DESIGN.md) + [`assets/site/design.css`](assets/site/design.css) 是否已支持;若没有,**先**在 `assets/site/design.css` 里加工具类,不要在页面里 inline。

---

## 4. 专题例外与规则优先级

- **全站规则**(本文件 + `AGENTS.md` + `docs/SITE_DESIGN.md` + `.cursor/rules/site-design.mdc`)始终生效:**站点品牌身份、基本无障碍、引用与数据保护**(`scripts/personalize_site.py` + `tests/test_site_identity.py` 强制)。
- **恢复项目的原生主题**：`scripts/build_site.py` 的 `NATIVE_PROJECTS` 列出 11 个自带配色的恢复项目（杜甫路线、庞加莱回归、蓬皮杜、UAP 等），整个项目目录按 `special` / `project-native` 构建，避免统一样式的 `!important` 颜色让深色页标题不可读。新增条目需先在 1440px / 390px 下目视确认。
- **已验收的专题例外**：除上述恢复项目外，只有 `projects/wbw-spacex-mars-cn/index.html` 被 `classify()` 精确标记为 `special` / `data-site-theme="project-native"`，不添加 `body.site-unified`，从而保留专题已有的 `<html data-theme>` 深空/火星沙配色与阅读模式。**其他路径仍使用 `unified-v1`**，且所有路径均保留全站身份、导航、跳过链接与基本无障碍。Stage 2B PR #12 的 Playwright 覆盖 1440px/390px 及模式交互；以实际 CI 与生产部署结果为准。`.cursor/rules/wbw-spacex-mars-cn-taste.mdc` 的 glob `projects/wbw-spacex-mars-cn/**` 保持不变。
- **全屏例外**：`projects/conan-ai-project-cinema/immersive/` 是全屏 3D 页，由该页的 `styles.css` 隐藏全站导航、面包屑和页脚；欢迎画面、场景和报错画面都有自己的 Back 链接返回项目页。其他页面不适用。
- **不同 Agent 同时加载全局规则与项目级专题规则时**,必须**识别适用范围**;`projects/wbw-spacex-mars-cn/` 内**允许**深色 + 玻璃效果 + 字体大标题(实际渲染是否如预期,在 Stage 2 验证),但**不能**修改全站 `assets/site/design.css` 的 `:root` token,不能绕过 `personalize_site.py` 的身份规范化,不能破坏研究正文 + 引用 + 数据。
- **冲突处理**:发生冲突,**报告并请求用户裁决**,不擅自覆盖已有设计。
- **不假定** 加载器对规则的优先级保证(不声称 "globs 越具体越优先" 由 Cursor / 其他工具强制)。

---

## 5. Git 行为

- `git add` 永远 per-file;不 `git add .` / `git add -A` / `git add --all`。
- `git commit` 时,消息明确说明:
  - 涉及的目录与文件
  - 是否影响全站视觉 / 构建 / 测试 / 旧资产
- `git push` 默认**只推独立审阅分支**(如 `review/<topic>`);**禁止** `git push origin main` **或** `git push --force` 或 `git push --force-with-lease`,除非用户明确同意。
- `git reset --hard` 在本仓库默认禁止;修复错误用 amend / revert / 修正再提交。
- `restore` / `rm` / 移动已存在的研究资产(`articles/` `projects/` `posts/` `research/` `drafts/` `future/` `research-terminal/` 等)默认禁止;如有需要,先备份到 `archive/` 子目录。

---

## 6. 测试与 CI

- `tests/test_site_identity.py` 是 `scripts/personalize_site.py` 的有限单元测试，验证身份规范化、受保护标签、JSON-LD 路径与 `public_route()` 样本。`tests/test_build_templates.py` 验证模板排除与构建幂等，`tests/test_spacex_theme.py` 验证专题精准分类、原生模式及原始脚本/控件保全。自动化不能代替逐篇研究内容的人工审校。
- 现有 7 项 unittest:
  - `test_brand_and_contact` — `Xin Conan → Conan Xin`、`hello@xin-conan.me → conanxin@gmail.com`、注入 `data-site-identity="conan-xin-v1"`
  - `test_code_and_scripts_are_not_rewritten` — PROTECTED tag(`script` `style` `pre` `code` `textarea` `kbd` `samp`)内文本不被改写
  - `test_research_titles_dates_and_links_unchanged` — 研究标题 / 日期 / 链接 / `<input>` 值原样保留(样本断言)
  - `test_old_logo_text_and_placeholder_account` — `XIN_CONAN → CONAN_XIN`、`@xin-conan → @conanxin`、`https://github.com/xin-conan → https://github.com/conanxin`
  - `test_metadata_person_only_on_profile_pages` — Person JSON-LD 只在 `index.html` `about.html` `src/index.html` `src/about.html` 上注入
  - `test_idempotence` — 二次运行结果稳定
  - `test_navigation_excludes_technical_copies` — `public_route()` 排除 `projects/wbw-spacex-mars-cn/source/` `drafts/x/backups/` `projects/yarvin-moldbug-cn/work/` `src/` 等
- 本地完整运行：`python3 -m unittest discover -s tests -p 'test_*.py' -v`。
- `.github/workflows/pages.yml` 的 PR 与 main 发布流水线均运行全部 `test_*.py`，并执行 Playwright 双视口检测；PR **不部署**，合并到 main 后才部署。

**`public_route()` 与 `build_site.py` 的职责边界**:`public_route(path)` **主要控制阅读目录收录**(站点导航 / 面包屑 / 收录列表)——决定哪些路径出现在目录中、哪些被排除;它**不负责**全部 HTML 的构建与发布。文件筛选、HTML 转换、统一外壳注入(导航 / 页脚 / 共享 CSS / `body.site-unified`)全部由 `scripts/build_site.py` 的 `transform()` 完成;被 `public_route()` 排除的路径仍可能被 `transform()` 处理(以 `fragment-unmodified` 或 `themed` 状态出现在 `.site-build/`),只是不会出现在阅读目录里。

---

## 7. 不要改的资产(只读)

- `articles/` `posts/` `projects/` `research/` `drafts/` `future/` `research-terminal/` 下的研究 / 文章 / 项目内容
- `assets/audio/` `assets/images/` 下的原始音频与图像
- `_config.yml`(Jekyll 元数据,本阶段不改)
- `Gemfile`(Jekyll 依赖,本阶段不改)
- `docs/taste-rules.md`(项目级专题,过时但保留作历史专题说明,**不**作全站默认)
- `.cursor/rules/wbw-spacex-mars-cn-taste.mdc`(项目级专题规则,globs 限定 `projects/wbw-spacex-mars-cn/**`,**不**作全站默认)
- `styles/main.css` `styles/post.css`(过渡期旧主题)
- `assets/site/design.css` 的 `:root` token 名(只允许追加工具类)
- `scripts/build_site.py` `scripts/personalize_site.py` `scripts/verify_site_browser.py` `.github/workflows/pages.yml` 是工程实现入口：允许在**独立 PR + 对应回归测试**中改进；不是永久只读资产。