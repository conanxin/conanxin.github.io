// 小档案员的一天。
// 这一天里的姿势、呼吸、光线、翻页和字幕，全部由时间 t（秒）直接算出。
// 所以暂停、拖动时间条、重播，看到的都是同一个画面。

const clamp01 = x => Math.min(1, Math.max(0, x));
export const smooth = x => { x = clamp01(x); return x * x * (3 - 2 * x); };
export const mix = (a, b, k) => Array.isArray(a) ? a.map((v, i) => mix(v, b[i], k)) : a + (b - a) * k;
const hex = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16) / 255);

function seeded(seed) {
  return () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; };
}

// 在关键点之间平滑过渡，一天的末尾接回开头。
function track(keys, length) {
  const last = keys[keys.length - 1];
  const all = [{ ...last, t: last.t - length }, ...keys, { ...keys[0], t: keys[0].t + length }];
  const names = Object.keys(keys[0]).filter(n => n !== 't');
  return t => {
    let i = 1;
    while (i < all.length - 1 && all[i].t <= t) i++;
    const a = all[i - 1], b = all[i], k = b.t > a.t ? smooth((t - a.t) / (b.t - a.t)) : 1;
    return Object.fromEntries(names.map(n => [n, mix(a[n], b[n], k)]));
  };
}

const find = (list, t) => list.find(e => t >= e.start && t < e.end);

export function createLife(config) {
  const random = seeded(20260511);
  const states = new Map(config.states.map(s => [s.id, s]));
  const segments = [];
  let length = 0;
  for (const d of config.day) {
    segments.push({ ...d, state: states.get(d.state), start: length, end: length + d.seconds });
    length += d.seconds;
  }
  const wrap = t => ((t % length) + length) % length;

  // ── 呼吸 ── 每一次的长短、深浅都略有不同，但每个状态正好包含整数次呼吸。
  const breaths = [];
  for (const s of segments) {
    const b = s.state.breath, natural = b.in + b.hold + b.out + b.rest;
    const sizes = Array.from({ length: Math.max(1, Math.round(s.seconds / natural)) }, () => 1 + (random() - 0.5) * 2 * b.vary);
    const fit = s.seconds / sizes.reduce((sum, x) => sum + x, 0) / natural;
    let at = s.start;
    for (const size of sizes) {
      const k = size * fit;
      breaths.push({ start: at, end: at + natural * k, in: b.in * k, hold: b.hold * k, out: b.out * k,
        depth: Math.min(1, b.depth * (1 + (random() - 0.5) * b.vary)), index: breaths.length });
      at += natural * k;
    }
  }
  // 吸气平缓，屏息片刻，呼气先快后慢，然后停一停。返回 0–1：凸轮把从动件顶起了多少。
  function breathAt(time) {
    const t = wrap(time), b = find(breaths, t) || breaths[breaths.length - 1], u = t - b.start;
    let level = 0;
    if (u < b.in) level = (1 - Math.cos(Math.PI * u / b.in)) / 2;
    else if (u < b.in + b.hold) level = 1;
    else if (u < b.in + b.hold + b.out) level = (1 + Math.cos(Math.PI * Math.pow((u - b.in - b.hold) / b.out, 0.82))) / 2;
    return { lift: level * b.depth, turn: b.index + u / (b.end - b.start), inhaling: u < b.in, breath: b };
  }

  // ── 阅读 ── 目光顺着一列列字往下，头跟着低 4° 左右再抬回来；读完几列，翻一页。
  const TOP = -1.8, BOTTOM = 2.1, pages = [], scanKeys = [];
  for (const s of segments.filter(x => x.state.id === 'reading')) {
    let at = s.start + 3, first = true;
    scanKeys.push({ t: s.start + 1, scan: 0 });
    while (at < s.end - 14) {
      for (let n = first ? 2 : 3 + Math.floor(random() * 2); n > 0; n--) {
        const len = 5 + random() * 2.2;
        scanKeys.push({ t: at + 0.8, scan: TOP }, { t: at + len, scan: BOTTOM });
        at += len;
      }
      first = false;
      if (at > s.end - 7) break;
      pages.push({ start: at, end: at + 3 });
      scanKeys.push({ t: at + 1.5, scan: TOP }, { t: at + 3, scan: TOP });
      at += 3;
    }
    scanKeys.push({ t: Math.max(at, s.end - 3) + 2, scan: 0 });
  }
  const scan = track(scanKeys, length);
  function readingAt(time) {
    const t = wrap(time), page = find(pages, t);
    return { scan: scan(t).scan, page: page ? (t - page.start) / (page.end - page.start) : null, turned: pages.filter(p => p.end <= t).length };
  }

  // ── 姿势 ──
  const poseKeys = [];
  for (const s of segments) {
    for (const { at, ...pose } of s.state.pose) poseKeys.push({ t: s.start + at, ...pose });
    const { at, ...held } = s.state.pose[s.state.pose.length - 1];
    if (at < s.seconds) poseKeys.push({ t: s.end, ...held });
  }
  const pose = track(poseKeys, length);
  const twitches = segments.filter(s => s.state.id === 'sleeping').flatMap(s => [0.47, 0.71].map(k => s.start + s.seconds * k));
  function poseAt(time) {
    const t = wrap(time), p = pose(t);
    for (const at of twitches) if (t > at && t < at + 1.6) p.roll += Math.sin((t - at) / 1.6 * Math.PI) ** 2 * -1.3;
    return p;
  }

  // ── 光线 ──
  const light = track(segments.flatMap(s => s.light.map(({ at, ...k }) =>
    ({ t: s.start + at, ...k, color: hex(k.color), skyColor: hex(k.skyColor) }))), length);

  // ── 字幕 ── 每句停留到下一句出现，最长 6.5 秒；说完就安静下来。
  function lineAt(time) {
    const t = wrap(time), s = find(segments, t), lines = s.state.lines, u = t - s.start;
    const i = lines.findLastIndex ? lines.findLastIndex(l => l.at <= u) : lines.filter(l => l.at <= u).length - 1;
    if (i < 0) return '';
    const end = Math.min(lines[i].at + 6.5, i + 1 < lines.length ? lines[i + 1].at - 0.5 : s.seconds - 0.4);
    return u < end ? lines[i].text : '';
  }

  return { length, segments, breaths, pages, wrap, breathAt, readingAt, poseAt, lineAt,
    segmentAt: t => find(segments, wrap(t)), lightAt: t => light(wrap(t)) };
}
