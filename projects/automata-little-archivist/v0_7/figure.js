// 小档案员本身：九个打印零件，加上让它像一个“人”的披肩。
// 坐标沿用零件文件：毫米，Z 向上，Y 是它面向的方向。
import * as THREE from 'three';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { smooth } from './life.js';

const DEG = Math.PI / 180;
const TORSO = { y: -0.23, z: 27.4 };   // 躯干底部中心，也是前倾的支点
const NECK = 50, PIVOT = 57.4, HEAD = 70.5; // 沿躯干轴线的高度：颈套、点头的支点、头的中心
const FULL_LIFT = 5;                    // 凸轮升程 5 毫米

// STL 的每个三角面各自独立。夹角小于 40° 的相邻面共用法线，圆的地方才圆，棱角仍是棱角。
export function soften(geometry) {
  const p = geometry.attributes.position, faces = new Map(), normals = [];
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const key = i => `${Math.round(p.getX(i) * 40)},${Math.round(p.getY(i) * 40)},${Math.round(p.getZ(i) * 40)}`;
  for (let i = 0; i < p.count; i += 3) {
    a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1); c.fromBufferAttribute(p, i + 2);
    const n = b.sub(a).cross(c.sub(a)).clone();
    n.unit = n.clone().normalize();
    normals.push(n);
    for (let j = i; j < i + 3; j++) { const k = key(j); if (!faces.has(k)) faces.set(k, []); faces.get(k).push(n); }
  }
  const out = new Float32Array(p.count * 3), limit = Math.cos(40 * DEG);
  for (let i = 0; i < p.count; i++) {
    const own = normals[Math.floor(i / 3)].unit;
    a.set(0, 0, 0);
    for (const n of faces.get(key(i))) if (n.unit.dot(own) > limit) a.add(n);
    a.normalize().toArray(out, i * 3);
  }
  geometry.setAttribute('normal', new THREE.BufferAttribute(out, 3));
  return geometry;
}

// 披肩：从脖子往下展开的一圈布，每层是一个圆角方形，越往下褶皱越明显。
function shawlGeometry() {
  const rings = [ // 高度, 半宽 x, 半深 y, 圆 2 → 方 4, 褶皱
    [58.6, 3.5, 3.5, 2, 0], [57.6, 4.3, 4.2, 2, 0], [56.2, 5.4, 5.0, 2, 0], [54.4, 7.8, 6.2, 2.05, 0.02], [52, 11.2, 7.8, 2.15, 0.06], [49, 14.0, 9.6, 2.3, 0.14],
    [45, 15.4, 11.4, 2.5, 0.28], [39, 15.9, 13.0, 2.7, 0.5], [31, 16.2, 14.6, 3.1, 0.7], [23, 16.7, 15.7, 3.5, 0.9], [16.5, 17.3, 16.4, 3.6, 1.1]];
  const N = 96, positions = [], index = [];
  rings.forEach(([z, hx, hy, power, fold], r) => {
    for (let i = 0; i <= N; i++) {
      const t = i / N * Math.PI * 2, cos = Math.cos(t), sin = Math.sin(t);
      const k = 1 / Math.pow(Math.abs(cos) ** power + Math.abs(sin) ** power, 1 / power);
      const wave = fold * (0.55 * Math.sin(t * 9 + 0.6) + 0.35 * Math.sin(t * 14 + 2.1) + 0.3 * Math.sin(t * 5 + 4));
      const hem = r === rings.length - 1 ? 1.1 * Math.sin(t * 3 + 1) + 0.6 * Math.sin(t * 7) : 0;
      positions.push(cos * k * (hx + wave), sin * k * (hy + wave), z + hem);
    }
  });
  for (let r = 0; r < rings.length - 1; r++) for (let i = 0; i < N; i++) {
    const a = r * (N + 1) + i, b = a + 1, c = a + N + 1, d = c + 1;
    index.push(a, c, b, b, c, d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  g.setIndex(index);
  g.computeVertexNormals();
  // 首尾两列是同一条线，法线取平均，背后才不会有接缝。
  const n = g.attributes.normal, v = new THREE.Vector3(), w = new THREE.Vector3();
  for (let r = 0; r < rings.length; r++) {
    const a = r * (N + 1), b = a + N;
    v.fromBufferAttribute(n, a).add(w.fromBufferAttribute(n, b)).normalize();
    n.setXYZ(a, v.x, v.y, v.z); n.setXYZ(b, v.x, v.y, v.z);
  }
  return g;
}

export async function createFigure(config, progress) {
  const loader = new STLLoader();
  let done = 0;
  const parts = new Map(await Promise.all(config.map(async cfg => {
    const geometry = soften(await loader.loadAsync(`../assets/models/${cfg.filename}`));
    const ivory = cfg.id === 'torso_shell' || cfg.id === 'head_shell' || cfg.id === 'neck_sleeve' || cfg.id === 'follower';
    const material = new THREE.MeshStandardMaterial({ color: cfg.color_hint, roughness: ivory ? 0.62 : 0.5, metalness: ivory ? 0 : 0.12, side: THREE.DoubleSide, shadowSide: THREE.BackSide });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.castShadow = mesh.receiveShadow = true;
    geometry.computeBoundingSphere();
    progress(++done, config.length);
    return [cfg.id, { cfg, mesh, center: geometry.boundingSphere.center.clone(), home: new THREE.Vector3(...cfg.position), away: new THREE.Vector3(...cfg.explode) }];
  })));

  const figure = new THREE.Group(), body = new THREE.Group(), head = new THREE.Group();
  const get = id => parts.get(id).mesh;
  for (const id of ['base_shell', 'partition', 'access_panel', 'breathing_cam', 'follower']) figure.add(get(id));
  const crank = new THREE.Group();
  get('crank').rotation.y = Math.PI / 2;
  crank.add(get('crank'));
  const steel = new THREE.MeshStandardMaterial({ color: '#aeb2b6', roughness: 0.38, metalness: 0.35 });
  const axle = new THREE.Mesh(new THREE.CylinderGeometry(2, 2, 9, 24), steel);
  axle.rotation.z = Math.PI / 2;
  axle.position.x = 3;
  crank.add(axle);
  figure.add(crank, body);

  const pin = new THREE.Mesh(new THREE.CylinderGeometry(2, 2, 22, 24), steel);
  pin.rotation.x = Math.PI / 2;
  const cloth = new THREE.MeshStandardMaterial({ color: '#46536a', roughness: 0.96, side: THREE.DoubleSide, shadowSide: THREE.BackSide });
  const shawl = new THREE.Mesh(shawlGeometry(), cloth);
  for (const m of [axle, pin, shawl]) m.castShadow = m.receiveShadow = true;
  get('head_shell').position.z = HEAD - PIVOT;
  head.add(get('head_shell'));
  body.add(get('torso_shell'), get('neck_sleeve'), pin, shawl, head);

  // 披肩下面看不到的躯干上半截不画，否则方形的肩角会穿出布料。
  const hidden = new THREE.Plane(new THREE.Vector3(0, 0, -1), 21), cut = hidden.clone();
  get('torso_shell').material.clipShadows = true;

  const shells = ['base_shell', 'torso_shell', 'head_shell', 'neck_sleeve'].map(id => [id, get(id).material]);
  const up = (id, amount) => parts.get(id).away.z * amount;

  // structure：0 是平常的样子，1 是看结构；explode：零件拆开多少。
  function update({ pose, breath, neckBreath, headBreath, scan, structure, explode, selected }) {
    const lift = breath.lift * FULL_LIFT, spread = smooth(explode);
    for (const id of ['base_shell', 'partition', 'access_panel', 'breathing_cam', 'follower']) {
      const part = parts.get(id);
      part.mesh.position.copy(part.home).addScaledVector(part.away, spread);
    }
    get('follower').position.z += lift;
    get('breathing_cam').rotation.z = breath.turn * Math.PI * 2;
    const c = parts.get('crank');
    crank.position.copy(c.home).addScaledVector(c.away, spread);
    crank.rotation.x = breath.turn * Math.PI * 2;

    body.position.set(0, TORSO.y, TORSO.z + up('torso_shell', spread));
    body.rotation.x = -(pose.lean - breath.lift * 0.5) * DEG;
    const chest = 1 + breath.lift * 0.02;
    get('torso_shell').position.z = lift * 0.25 - pose.sink;
    get('neck_sleeve').position.z = NECK + neckBreath.lift * FULL_LIFT * 0.18 - pose.sink + up('neck_sleeve', spread);
    pin.position.z = 57 + neckBreath.lift * FULL_LIFT * 0.18 - pose.sink;
    pin.visible = spread < 0.02;
    head.position.z = PIVOT + headBreath.lift * FULL_LIFT * 0.12 - pose.sink * 0.8 + up('head_shell', spread);
    head.rotation.set(-(pose.head + scan - headBreath.lift * 0.9) * DEG, pose.roll * DEG, 0);
    shawl.position.z = get('torso_shell').position.z;
    shawl.scale.set(chest * (1 + breath.lift * 0.02), chest * (1 + breath.lift * 0.032), 1); // 布跟着胸口撑开，比零件更看得出呼吸

    cloth.transparent = structure > 0;
    cloth.opacity = 1 - structure;
    shawl.visible = structure < 0.98;
    body.updateWorldMatrix(true, false);
    cut.copy(hidden).applyMatrix4(body.matrixWorld);
    get('torso_shell').material.clippingPlanes = structure > 0 ? null : [cut];
    const see = structure * (1 - smooth(explode * 4));
    for (const [id, m] of shells) {
      const clear = id === selected ? 0 : see;
      m.transparent = clear > 0.01;
      m.opacity = 1 - clear * 0.82;
      m.depthWrite = clear < 0.5;
    }
    for (const [id, { mesh }] of parts) mesh.material.emissive.set(structure > 0.5 && id === selected ? '#5a3412' : '#000');
  }
  return { figure, parts, update };
}
