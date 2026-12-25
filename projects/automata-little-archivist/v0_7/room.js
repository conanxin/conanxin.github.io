// 布景：桌子、灯、书、卡片柜和窗外的光。都不是打印零件，只为让它有个地方生活。
// 坐标和零件一致：毫米，Z 向上，Y 是小档案员面向的方向，镜头在 -X 一侧。
import * as THREE from 'three';
import { mix, smooth } from './life.js';

const DEG = Math.PI / 180;
const TABLE = -23;                                   // 桌面高度
const BOOK = { y: 37, z: 48.5, tilt: 31 * DEG, width: 20, height: 27 };
const LAMP = { x: 14, y: 72, z: 103 };

function canvasTexture(width, height, draw, repeat) {
  const canvas = document.createElement('canvas');
  canvas.width = width; canvas.height = height;
  draw(canvas.getContext('2d'), width, height);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  if (repeat) { texture.wrapS = texture.wrapT = THREE.RepeatWrapping; texture.repeat.set(...repeat); }
  return texture;
}
// 缩小再放大，等于轻轻模糊一次。Safari 的画布不支持 filter，所以不用它。
function blur(g, w, h, times) {
  const small = document.createElement('canvas'), s = small.getContext('2d');
  small.width = w / times; small.height = h / times;
  s.imageSmoothingQuality = g.imageSmoothingQuality = 'high';
  s.drawImage(g.canvas, 0, 0, small.width, small.height);
  g.drawImage(small, 0, 0, w, h);
}
function randomizer(seed) { return () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; }; }

const woodTexture = (base, dark, repeat) => canvasTexture(1024, 512, (g, w, h) => {
  const r = randomizer(11);
  g.fillStyle = base; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 260; i++) {
    const y = r() * h, amp = 2 + r() * 7, len = 0.004 + r() * 0.006, phase = r() * 9;
    g.strokeStyle = dark; g.globalAlpha = 0.05 + r() * 0.13; g.lineWidth = 0.6 + r() * 2.2;
    g.beginPath();
    for (let x = 0; x <= w; x += 16) g.lineTo(x, y + Math.sin(x * len + phase) * amp);
    g.stroke();
  }
}, repeat);

const plasterTexture = () => canvasTexture(512, 512, (g, w, h) => {
  const r = randomizer(5);
  g.fillStyle = '#fff'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 700; i++) {
    const x = r() * w, y = r() * h, s = 14 + r() * 70, tone = r() > 0.5 ? '255,255,255' : '96,100,92';
    const fill = g.createRadialGradient(x, y, 0, x, y, s);
    fill.addColorStop(0, `rgba(${tone},${0.05 + r() * 0.05})`); fill.addColorStop(1, `rgba(${tone},0)`);
    g.fillStyle = fill; g.fillRect(x - s, y - s, s * 2, s * 2);
  }
  blur(g, w, h, 4); // 抹掉浏览器画渐变时留下的网点
}, [3, 2]);

// 书页：竖排、朱丝栏。墨迹只是笔画的样子，没有真的字。
const pageTexture = seed => canvasTexture(512, 700, (g, w, h) => {
  const r = randomizer(seed), cols = 9, x0 = 44, y0 = 62, cw = (w - 2 * x0) / cols, bottom = h - 56;
  g.fillStyle = '#ece0c6'; g.fillRect(0, 0, w, h);
  g.strokeStyle = 'rgba(150,62,44,.5)'; g.lineWidth = 2; g.strokeRect(x0, y0, cw * cols, bottom - y0);
  g.lineWidth = 1.2;
  for (let c = 1; c < cols; c++) { g.beginPath(); g.moveTo(x0 + c * cw, y0); g.lineTo(x0 + c * cw, bottom); g.stroke(); }
  g.strokeStyle = 'rgba(38,32,28,.82)'; g.lineCap = 'round';
  for (let c = 0; c < cols; c++) {
    const end = r() < 0.2 ? 0.35 + r() * 0.4 : 1;
    for (let y = y0 + 20; y < y0 + (bottom - y0 - 12) * end; y += 27) {
      const x = x0 + (c + 0.5) * cw;
      for (let k = 3 + Math.floor(r() * 4); k > 0; k--) {
        g.lineWidth = 1.6 + r() * 1.8; g.beginPath();
        const px = x - 8 + r() * 16, py = y - 8 + r() * 16, flat = r() > 0.45;
        g.moveTo(px, py); g.lineTo(px + (flat ? 6 + r() * 9 : r() * 4 - 2), py + (flat ? r() * 3 - 1.5 : 6 + r() * 9)); g.stroke();
      }
    }
  }
});

// 窗格的影子
const windowTexture = () => canvasTexture(512, 512, (g, w, h) => {
  g.fillStyle = '#000'; g.fillRect(0, 0, w, h);
  g.fillStyle = '#fff';
  const cell = 136, bar = 13, start = (w - 3 * cell - 2 * bar) / 2; // 正中一格对着它
  for (let c = 0; c < 3; c++) for (let y = 0; y < 3; y++) g.fillRect(start + c * (cell + bar), start + y * (cell + bar), cell, cell);
  blur(g, w, h, 8);
});

function box(w, d, h, material, x, y, z) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, d, h), material);
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
  return m;
}

export function createRoom() {
  const room = new THREE.Group(), desk = new THREE.Group(); // desk：看结构时要收起来的东西
  const lacquer = new THREE.MeshStandardMaterial({ color: '#2b211b', roughness: 0.42, dithering: true }); // dithering：暗部不出现一圈圈色带
  const walnut = new THREE.MeshStandardMaterial({ map: woodTexture('#5a4636', '#241911', [3, 4]), roughness: 0.62, dithering: true });
  const brass = new THREE.MeshStandardMaterial({ color: '#a98a52', roughness: 0.36, metalness: 0.7 });

  // 桌面与墙
  const table = new THREE.Mesh(new THREE.PlaneGeometry(1500, 1500), walnut);
  table.position.set(0, 0, TABLE);
  table.receiveShadow = true;
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(2400, 1200), new THREE.MeshStandardMaterial({ color: '#5d6a62', map: plasterTexture(), roughness: 0.95, dithering: true }));
  wall.rotation.set(Math.PI / 2, -Math.PI / 2, 0);
  wall.position.set(165, 0, 500);
  wall.receiveShadow = true;
  room.add(table, wall);

  // 垫台：比底座窄一圈，给手摇柄留出转动的空间
  room.add(box(60, 46, -3 - TABLE, lacquer, 0, 0, (TABLE - 3) / 2));

  // 卡片柜
  const cabinet = new THREE.Group(), oak = new THREE.MeshStandardMaterial({ map: woodTexture('#54412f', '#21160e', [1, 1]), roughness: 0.66, dithering: true });
  const card = new THREE.MeshStandardMaterial({ color: '#cbbb98', roughness: 0.9 });
  const rows = 4, cols = 4, dw = 40, dh = 29, gap = 3;
  const W = cols * (dw + gap) + gap, H = rows * (dh + gap) + gap;
  cabinet.add(box(66, W, H, lacquer, 33, 0, H / 2));
  for (let c = 0; c < cols; c++) for (let r = 0; r < rows; r++) {
    const y = -W / 2 + gap + dw / 2 + c * (dw + gap), z = gap + dh / 2 + r * (dh + gap), out = c === 1 && r === 2 ? -9 : 0;
    cabinet.add(box(out ? 12 : 3, dw, dh, oak, -1 + out / 2, y, z));
    cabinet.add(box(0.8, 17, 9, brass, -2.9 + out, y, z + 4.6), box(0.9, 14.6, 6.8, card, -3 + out, y, z + 4.6));
    const knob = new THREE.Mesh(new THREE.SphereGeometry(2.3, 20, 14), brass);
    knob.position.set(-4.6 + out, y, z - 6.4);
    cabinet.add(knob);
  }
  cabinet.position.set(92, -128, TABLE);
  room.add(cabinet);

  // 桌板：盖住底座的敞口，书架在上面
  const shape = new THREE.Shape();
  shape.moveTo(-44, -33).lineTo(44, -33).lineTo(44, 57).lineTo(-44, 57).closePath();
  const hole = new THREE.Path();
  hole.moveTo(-15, -14).lineTo(-15, 17).lineTo(15, 17).lineTo(15, -14).closePath();
  shape.holes.push(hole);
  const board = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: 2.4, bevelEnabled: true, bevelSize: 0.5, bevelThickness: 0.5, bevelSegments: 2 }), lacquer);
  board.position.z = 30.4;
  board.castShadow = board.receiveShadow = true;
  desk.add(board);

  // 斜书架和书
  const stand = new THREE.Group();
  stand.position.set(0, BOOK.y, BOOK.z);
  stand.rotation.x = BOOK.tilt;
  stand.add(box(48, 31, 1.6, lacquer, 0, 0, -1.6), box(48, 1.6, 4.4, lacquer, 0, -15.6, 0.2));
  desk.add(stand, box(5, 5, 14, lacquer, 0, BOOK.y + 5, 39.5), box(26, 15, 1.6, lacquer, 0, BOOK.y + 5, 34));

  const T = 3.1, W2 = BOOK.width, H2 = BOOK.height;
  const rise = s => T * (1 - Math.exp(-s / 1.7)) * (1 - 0.22 * (s / W2) ** 2);
  const paper = new THREE.MeshStandardMaterial({ color: '#d9ccae', roughness: 0.95 });
  const leather = new THREE.MeshStandardMaterial({ color: '#5a2a22', roughness: 0.7 });
  const book = new THREE.Group();
  stand.add(book);
  book.position.z = -0.7;
  book.add(box(W2 * 2 + 2.4, H2 + 1.8, 0.8, leather, 0, 0, 0.3));
  for (const side of [-1, 1]) {
    const outline = new THREE.Shape();
    outline.moveTo(0, 0);
    for (let i = 0; i <= 24; i++) outline.lineTo(side * W2 * i / 24, rise(W2 * i / 24));
    outline.lineTo(side * W2, 0).closePath();
    const block = new THREE.Mesh(new THREE.ExtrudeGeometry(outline, { depth: H2, bevelEnabled: false }), paper);
    block.rotation.x = Math.PI / 2;
    block.position.set(0, H2 / 2, 0.7);
    block.castShadow = block.receiveShadow = true;
    const sheet = new THREE.PlaneGeometry(W2, H2, 24, 1), p = sheet.attributes.position;
    for (let i = 0; i < p.count; i++) { const s = p.getX(i) + W2 / 2; p.setXYZ(i, side * (side > 0 ? s : W2 - s), p.getY(i), rise(side > 0 ? s : W2 - s) + 0.06); }
    sheet.computeVertexNormals();
    const top = new THREE.Mesh(sheet, new THREE.MeshStandardMaterial({ map: pageTexture(side > 0 ? 3 : 8), roughness: 0.92, side: THREE.DoubleSide }));
    top.position.z = 0.7;
    top.receiveShadow = true;
    book.add(block, top);
  }
  // 正在翻的那一页：竖排书从左往右翻
  const leafGeometry = new THREE.PlaneGeometry(W2, H2, 24, 1), leafX = [...leafGeometry.attributes.position.array].filter((_, i) => i % 3 === 0).map(x => (x + W2 / 2) / W2);
  const leaf = new THREE.Mesh(leafGeometry, new THREE.MeshStandardMaterial({ map: pageTexture(21), roughness: 0.92, side: THREE.DoubleSide }));
  leaf.position.z = 0.7;
  leaf.castShadow = true;
  leaf.visible = false;
  book.add(leaf);
  function turnLeaf(u) {
    leaf.visible = u !== null;
    if (u === null) return;
    const k = smooth(u), base = Math.PI * (1 - k), curl = Math.sin(Math.PI * k) * 1.15, xs = [0], zs = [0.4], steps = 24;
    for (let i = 0; i < steps; i++) { // 沿书脊到页边一小段一小段接出去；页边总比书脊慢一点
      const angle = base + curl * ((i + 0.5) / steps - 0.15);
      xs.push(xs[i] + Math.cos(angle) * W2 / steps); zs.push(Math.max(0.5, zs[i] + Math.sin(angle) * W2 / steps));
    }
    const p = leafGeometry.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const s = leafX[i] * steps, j = Math.round(s), rest = rise(leafX[i] * W2) * (1 - Math.sin(Math.PI * k));
      p.setX(i, xs[j]); p.setZ(i, zs[j] + rest);
    }
    p.needsUpdate = true;
    leafGeometry.computeVertexNormals();
  }

  // 台灯
  const lamp = new THREE.Group(), enamel = new THREE.MeshStandardMaterial({ color: '#27413a', roughness: 0.35, metalness: 0.1, side: THREE.DoubleSide });
  const foot = new THREE.Mesh(new THREE.CylinderGeometry(13, 14, 3.4, 48), brass);
  foot.rotation.x = Math.PI / 2;
  foot.position.set(46, 104, TABLE + 1.7);
  const curve = new THREE.CatmullRomCurve3([[46, 104, TABLE + 2], [46, 105, 30], [44, 105, 86], [36, 96, 116], [LAMP.x + 6, LAMP.y + 8, 118], [LAMP.x, LAMP.y, LAMP.z + 9]].map(v => new THREE.Vector3(...v)));
  const stem = new THREE.Mesh(new THREE.TubeGeometry(curve, 80, 1.1, 12), brass);
  const down = new THREE.Vector3(-14, -34, -56).normalize();
  const shade = new THREE.Mesh(new THREE.LatheGeometry([[3.2, 9], [4.2, 9.4], [6, 7.5], [11, 1.5], [15.5, -5.5], [16, -6.4]].map(v => new THREE.Vector2(...v)), 64), enamel);
  shade.position.set(LAMP.x, LAMP.y, LAMP.z);
  shade.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), down);
  const lining = new THREE.Mesh(new THREE.LatheGeometry([[2.6, 8.6], [5.4, 6.9], [10.4, 1.1], [14.9, -5.7]].map(v => new THREE.Vector2(...v)), 64), new THREE.MeshStandardMaterial({ color: '#e9e2d2', roughness: 0.8, side: THREE.BackSide }));
  shade.add(lining);
  const glow = new THREE.MeshBasicMaterial({ color: '#000' });
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(4.6, 24, 16), glow);
  bulb.position.set(LAMP.x, LAMP.y, LAMP.z).addScaledVector(down, 0.5);
  for (const m of [foot, stem, shade]) m.castShadow = m.receiveShadow = true;
  lamp.add(foot, stem, shade, bulb);
  desk.add(lamp);
  room.add(desk);

  // 光
  const sky = new THREE.HemisphereLight('#fff', '#54463a', 1);
  const sun = new THREE.SpotLight('#fff', 0, 0, 20 * DEG, 0.25, 0);
  sun.map = windowTexture();
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  sun.shadow.camera.near = 20; sun.shadow.camera.far = 110;
  sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03; sun.shadow.radius = 3;
  sun.target.position.set(0, 4, 70);
  const bulbLight = new THREE.SpotLight('#ffb56a', 0, 0, 62 * DEG, 0.9, 2);
  bulbLight.position.copy(bulb.position);
  bulbLight.target.position.copy(bulb.position).addScaledVector(down, 40);
  bulbLight.castShadow = true;
  bulbLight.shadow.mapSize.set(1024, 1024);
  bulbLight.shadow.camera.near = 0.6; bulbLight.shadow.camera.far = 60;
  bulbLight.shadow.bias = -0.002; bulbLight.shadow.normalBias = 0.02; bulbLight.shadow.radius = 5;
  const spill = new THREE.PointLight('#ffb56a', 0, 0, 2); // 灯罩里漏出来的一点光
  spill.position.set(LAMP.x, LAMP.y - 6, LAMP.z - 10);
  const bounce = new THREE.PointLight('#ffe2b8', 0, 0, 2); // 书页映到它脸上的光
  bounce.position.set(-3, 29, 63);
  room.add(sky, sun, sun.target, bulbLight, bulbLight.target, spill, bounce);

  const deskMaterials = new Set();
  desk.traverse(o => { if (o.isMesh) deskMaterials.add(o); });

  // light：这一刻的光线；structure：0 平常，1 看结构（换成均匀的工作光，收起桌板、书和灯）
  function update(light, reading, structure, t) {
    const lamplight = light.lamp * (1 + 0.015 * Math.sin(t * 2.3) * Math.sin(t * 0.7)) * (1 - structure);
    sky.color.setRGB(...mix(light.skyColor, [0.86, 0.88, 0.87], structure), THREE.SRGBColorSpace);
    sky.intensity = mix(light.sky, 1.25, structure);
    sun.color.setRGB(...mix(light.color, [1, 0.95, 0.88], structure), THREE.SRGBColorSpace);
    sun.intensity = mix(light.window, 4.2, structure);
    const az = mix(light.azimuth, 150, structure) * DEG, el = mix(light.elevation, 38, structure) * DEG;
    sun.position.copy(sun.target.position).add(new THREE.Vector3(Math.cos(el) * Math.cos(az), Math.cos(el) * Math.sin(az), Math.sin(el)).multiplyScalar(600));
    bulbLight.intensity = 210 * lamplight;
    spill.intensity = 30 * lamplight;
    bounce.intensity = (3.2 * lamplight + 0.42 * light.window) * (1 - structure);
    glow.color.setRGB(3 * lamplight + 0.02, 2.1 * lamplight + 0.02, 1.15 * lamplight + 0.02);
    turnLeaf(reading.page);
    desk.visible = structure < 0.5;
  }
  return { room, update };
}
