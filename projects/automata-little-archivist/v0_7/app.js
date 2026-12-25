import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { createLife, smooth } from './life.js';
import { createFigure } from './figure.js';
import { createRoom } from './room.js';
import { createSound } from './sound.js';

const $ = id => document.getElementById(id);
const main = $('main'), picture = $('picture'), line = $('line'), time = $('time'), panel = $('panel');
const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const DEG = Math.PI / 180, FOV = 26;

let life, figure, room, renderer, scene, camera, controls;
let t = 0, playing = !calm, open = false, structure = 0, explode = 0, selected = 'breathing_cam';
let follow = true, touching = false, released = 0, lastTouch = performance.now();
const sound = createSound();

// ── 开始 ──
const status = text => { $('status').textContent = text; };

// 画不出 3D 时，仍然可以看到它，读到它的一天。
function fallback(reason, states) {
  const message = $('message');
  message.replaceChildren(document.querySelector('.intro')); // 标题和“全部版本”还在，其余换成照片和文字
  const add = (tag, text, className) => { const e = document.createElement(tag); if (text) e.textContent = text; if (className) e.className = className; message.append(e); return e; };
  const image = add('img');
  image.src = 'poster.jpg';
  image.alt = '傍晚，没有脸的小档案员披着蓝布，低头对着桌上摊开的书，影子落在墙上。';
  add('p', reason);
  for (const d of states ? states.day : []) {
    const state = states.states.find(s => s.id === d.state);
    add('p', `${d.label}。${state.lines.map(l => l.text).join('')}`, 'story');
  }
  main.classList.add('still');
}

async function start() {
  const load = url => fetch(url).then(r => { if (!r.ok) throw new Error(`${url} ${r.status}`); return r.json(); });
  let states;
  try {
    const [s, parts] = await Promise.all([load('states_config.json'), load('models/parts_config.json')]);
    states = s;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true });
    } catch {
      return fallback('这个浏览器没有打开 3D 显示（WebGL），所以只能给你看一张它的照片。换一个浏览器，或打开“硬件加速”，就能看到它活动。下面是它的一天。', states);
    }
    life = createLife(states);
    buildScene();
    figure = await createFigure(parts, (done, total) => status(`正在摆放零件 ${done}/${total}`));
    room = createRoom();
    const stage = new THREE.Group(); // 零件坐标是毫米、Z 向上；页面里 1 单位是 1 厘米、Y 向上
    stage.rotation.x = -Math.PI / 2;
    stage.scale.setScalar(0.1);
    stage.add(room.room, figure.figure);
    scene.add(stage);
  } catch (error) {
    console.error(error);
    return fallback('零件没有全部送到，可能是网络断了。刷新页面再试一次。', states);
  }
  buildDay();
  buildPanel();
  if (calm) t = 70;
  resize();
  window.addEventListener('resize', resize);
  lastTouch = performance.now();
  requestAnimationFrame(now => { last = now; frame(now); });
  main.classList.add('ready');
}

function buildScene() {
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.localClippingEnabled = true;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, window.innerWidth < 800 ? 1.75 : 2));
  const canvas = renderer.domElement;
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', '小档案员坐在桌前。拖动可以换个角度看它。');
  picture.append(canvas);
  scene = new THREE.Scene();
  scene.background = new THREE.Color('#12130f');
  scene.fog = new THREE.Fog('#12130f', 45, 110);
  camera = new THREE.PerspectiveCamera(FOV, 1, 1, 300);
  controls = new OrbitControls(camera, canvas);
  controls.enablePan = false;
  controls.enableDamping = true;
  controls.dampingFactor = 0.07;
  controls.minDistance = 18;
  controls.minPolarAngle = 35 * DEG;
  controls.maxPolarAngle = 88 * DEG;
  controls.minAzimuthAngle = -165 * DEG; // 背后是墙
  controls.maxAzimuthAngle = -15 * DEG;
  controls.addEventListener('start', () => { touching = true; before.copy(camera.position); });
  controls.addEventListener('end', () => { noticeTurn(); touching = false; released = performance.now(); });
}

// ── 镜头 ── 没有人拖动时，镜头跟着当前的视图走；拖动后就停在原处，按“回到原位”再接上。
const eye = { az: -12, el: 13, d: 37, x: 0, y: 6, z: 34 }, before = new THREE.Vector3();
// 只有镜头真的转了才算；点一下不算
function noticeTurn() {
  if (!follow || camera.position.distanceTo(before) < 0.15) return;
  follow = false;
  $('home').hidden = false;
}
function wanted() {
  const w = picture.clientWidth, h = picture.clientHeight, aspect = w / h, k = Math.tan(FOV / 2 * DEG) * 2;
  const fit = (height, width) => Math.max(height / k, width / (k * aspect)) / 10;
  if (!open) return aspect < 1 ? { az: -14, el: 13, d: fit(185, 128), x: 0, y: 27, z: 30 } : { az: -12, el: 13, d: fit(178, 190), x: 0, y: 8, z: 37 };
  const spread = smooth(explode), side = window.innerWidth >= 800; // 面板在右边占 360 像素，手机上占下半屏、顶上还有一排按钮
  const free = side ? [1, Math.max(0.4, 1 - 360 / w)] : [Math.max(0.3, 0.5 - 76 / h), 1];
  return { az: -34, el: 17 - spread * 7, d: fit((165 + 125 * spread) / free[0], 110 / free[1]), x: 0, y: 6, z: 42 + 62 * spread };
}
function placeCamera(dt, jump) {
  if (follow && !touching) {
    const goal = wanted(), k = jump ? 1 : 1 - Math.exp(-dt * 2.6);
    for (const n of Object.keys(eye)) eye[n] += (goal[n] - eye[n]) * k;
    controls.target.set(eye.x, eye.z, -eye.y).multiplyScalar(0.1);
    camera.position.set(-Math.cos(eye.az * DEG) * Math.cos(eye.el * DEG), Math.sin(eye.el * DEG), -Math.sin(eye.az * DEG) * Math.cos(eye.el * DEG)).multiplyScalar(eye.d).add(controls.target);
  }
  controls.maxDistance = Math.max(95, open ? 220 : eye.d); // 拆开后要退得更远，才放得下
  controls.update();
  if (touching) noticeTurn();
  const distance = camera.position.distanceTo(controls.target);
  scene.fog.near = distance + 8;
  scene.fog.far = distance + 75;
  if (!follow || touching) { // 记住拖到了哪里，再接上时从这里出发
    const o = camera.position.clone().sub(controls.target);
    Object.assign(eye, { d: distance, el: Math.asin(o.y / distance) / DEG, az: Math.atan2(-o.z, -o.x) / DEG, x: controls.target.x * 10, y: -controls.target.z * 10, z: controls.target.y * 10 });
  }
  // 看结构时，把画面让到面板旁边
  const w = picture.clientWidth, h = picture.clientHeight, k = smooth(structure);
  const side = window.innerWidth >= 800;
  camera.setViewOffset(w, h, side ? k * 180 : 0, side ? 0 : k * (h / 4 - 38), w, h);
}
function resize() {
  const w = picture.clientWidth, h = picture.clientHeight;
  if (!w || !h) return;
  camera.aspect = w / h;
  renderer.setSize(w, h);
  if (follow) placeCamera(0, true);
}

// ── 时间条 ── 七个时段一样宽，方便点；所以刻度和秒数不是等比的。
const toBar = s => { const i = life.segments.indexOf(life.segmentAt(s)), g = life.segments[i]; return (i + (life.wrap(s) - g.start) / g.seconds) * 100; };
const toTime = v => { const i = Math.min(life.segments.length - 1, Math.floor(v / 100)), g = life.segments[i]; return g.start + (v / 100 - i) * g.seconds; };
const moments = [];
function buildDay() {
  time.max = life.segments.length * 100 - 1;
  for (const g of life.segments) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = g.label;
    b.setAttribute('aria-label', `${g.label}：${g.state.label}`);
    b.addEventListener('click', () => { t = g.start + 0.01; });
    $('moments').append(b);
    moments.push(b);
  }
  time.addEventListener('input', () => { t = toTime(+time.value); });
  $('play').addEventListener('click', () => { playing = !playing; });
  $('home').addEventListener('click', () => { follow = true; $('home').hidden = true; });
  $('sound').addEventListener('click', e => {
    const on = sound.toggle();
    e.currentTarget.setAttribute('aria-pressed', on);
    e.currentTarget.textContent = on ? '声音：开' : '声音：关';
  });
  $('structure').addEventListener('click', () => {
    open = !open;
    follow = true;
    $('home').hidden = true;
    panel.hidden = !open;
    main.classList.toggle('open', open);
    if (!open) $('explode').value = 0;
    $('structure').setAttribute('aria-expanded', open);
    $('structure').textContent = open ? '回到它的一天' : '看结构';
  });
  // 按钮退下以后，手机上的第一下只用来叫醒它们，不算点按钮
  let woken = -1000;
  main.addEventListener('pointerdown', e => { if (e.pointerType === 'touch' && main.classList.contains('quiet')) woken = performance.now(); }, true);
  main.addEventListener('click', e => { if (performance.now() - woken < 500) { e.preventDefault(); e.stopPropagation(); } }, true);
  for (const type of ['pointermove', 'pointerdown', 'keydown', 'wheel', 'focusin']) main.addEventListener(type, () => { lastTouch = performance.now(); }, { passive: true });
}

// ── 结构面板 ──
const tags = new Map();
function buildPanel() {
  for (const [id, { cfg }] of figure.parts) {
    const b = document.createElement('button'), tag = document.createElement('span');
    b.type = 'button';
    b.textContent = tag.textContent = cfg.label;
    b.addEventListener('click', () => select(id));
    $('parts').append(b);
    $('tags').append(tag);
    tags.set(id, { b, tag });
  }
  select(selected);
}
function select(id) {
  selected = id;
  const { cfg } = figure.parts.get(id);
  for (const [k, { b }] of tags) b.setAttribute('aria-pressed', k === id);
  const rows = [['作用', cfg.role], ['意义', cfg.artifact_role], ['动作', cfg.motion_note], ['材料', cfg.material_hint], ['打印要点', cfg.print_risk]];
  const list = document.createElement('dl'), title = document.createElement('h3');
  title.textContent = cfg.label;
  for (const [k, v] of rows) {
    const dt = document.createElement('dt'), dd = document.createElement('dd');
    dt.textContent = k; dd.textContent = v;
    list.append(dt, dd);
  }
  $('part').replaceChildren(title, list);
}
const point = new THREE.Vector3();
function placeTags() {
  const shown = structure > 0.6;
  for (const [id, { tag }] of tags) {
    const visible = shown && (id === selected || explode > 0.55);
    tag.className = [visible && 'on', visible && id === selected && 'selected', id === 'crank' && 'left'].filter(Boolean).join(' '); // 手摇柄在左侧，名字也放左边
    if (!visible) continue;
    const { mesh, center } = figure.parts.get(id);
    mesh.localToWorld(point.copy(center)).project(camera);
    tag.style.transform = `translate(${((point.x + 1) / 2 * picture.clientWidth).toFixed(1)}px, ${((1 - point.y) / 2 * picture.clientHeight).toFixed(1)}px)`;
  }
}

// ── 每一帧 ──
let last = 0, shownLine = null, shownPlay = null, shownMoment = null, slow = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const gap = now - last, moving = touching || now - released < 1500 || Math.abs(structure - (open ? 1 : 0)) > 0.001;
  if (gap < (moving ? 12 : 30)) return; // 它动得很慢，平时每秒 30 帧就够，省电
  last = now;
  const dt = Math.min(0.25, gap / 1000);
  if (playing) t = life.wrap(t + dt);
  const goal = open ? 1 : 0;
  structure += Math.sign(goal - structure) * Math.min(Math.abs(goal - structure), dt / 0.9);
  explode += (+$('explode').value / 100 - explode) * (1 - Math.exp(-dt * 7));

  const breath = life.breathAt(t), reading = life.readingAt(t), k = smooth(structure);
  room.update(life.lightAt(t), reading, k, t);
  figure.update({ pose: life.poseAt(t), breath, neckBreath: life.breathAt(t - 0.18), headBreath: life.breathAt(t - 0.35), scan: reading.scan, structure: k, explode, selected });
  placeCamera(dt);
  renderer.render(scene, camera);
  placeTags();

  const segment = life.segmentAt(t);
  sound.update({ playing, flow: (breath.lift - life.breathAt(t - 0.1).lift) * 10, turning: reading.page, sinceNoise: segment.state.id === 'observer' ? t - segment.start : 99 });
  const text = open ? '' : life.lineAt(t);
  if (text !== shownLine) { shownLine = text; if (text) line.textContent = text; line.classList.toggle('on', !!text); }
  if (document.activeElement !== time || playing) time.value = toBar(t);
  if (segment !== shownMoment) {
    shownMoment = segment;
    moments.forEach((b, i) => { if (life.segments[i] === segment) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current'); });
    time.setAttribute('aria-valuetext', `${segment.label}：${segment.state.label}`);
  }
  if (playing !== shownPlay) { shownPlay = playing; $('play').textContent = playing ? '暂停' : '继续'; }
  main.classList.toggle('quiet', playing && !open && follow && now - lastTouch > 6000 && !main.querySelector(':focus-visible'));

  // 设备吃力时降低清晰度，而不是让它卡住
  slow = gap > 70 ? slow + 1 : Math.max(0, slow - 1);
  if (slow > 45 && renderer.getPixelRatio() > 1) { renderer.setPixelRatio(Math.max(1, renderer.getPixelRatio() * 0.7)); slow = 0; }
}

start();
