// Hero: a field of robots all running the same pick, each with its mug somewhere slightly
// different. A light simulation rather than a full physics engine: outcomes come from how far each mug
// sits from the spot the policy was trained on.
import {
  WebGLRenderer, Scene, PerspectiveCamera, Color, Vector3, Matrix4, Quaternion, InstancedMesh,
  BufferGeometry, BufferAttribute, PlaneGeometry, Shape, ShapeGeometry, RingGeometry, Mesh,
  MeshStandardMaterial, MeshBasicMaterial, ShadowMaterial, DirectionalLight, HemisphereLight,
  PMREMGenerator, NeutralToneMapping, SRGBColorSpace, PCFShadowMap, DynamicDrawUsage, RoomEnvironment,
} from '../vendor/three.js';
import { loadPack } from './meshpack.js';
import { solve, SHOULDER, L1, L2 } from './arm.js';

const TILE = 1.16;
const BASE = { x: -0.33, z: -0.03 };          // robot base within a tile
const PICK = { x: 0.52, z: 0.21 };            // trained mug position, robot frame
const PLACE = { x: 0.50, z: -0.27 };          // where the mug should end up
const HOME = { x: 0.37, y: 0.50, z: 0.0, pitch: -1.12, roll: 0, grip: 0.07 };
const OPEN = 0.148, SHUT = 0.010, MUG_W = 0.1085;
const HOVER = 0.275, GRASP = 0.062, MUG_R = 0.054;
const RIM = 0.140;                             // fingertips resting on the mug's rim
const DOWN = -Math.PI / 2, PICK_YAW = Math.atan2(-PICK.z, PICK.x);

const COL = { idle: '#F6F7F4', miss: '#FF4A1C', second: '#1F3DFF' };
const MUG = '#FFC21A';

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const mix = (a, b, t) => a + (b - a) * t;
const ease = (t) => { t = clamp(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10); };
const rng = (seed) => () => { seed |= 0; seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

export async function createHero({ canvas, avoid, modelUrl, reduced = false, onCount, onHover, onReady }) {
  const parts = await loadPack(modelUrl);
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = NeutralToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.setClearColor(0x000000, 0);

  const scene = new Scene();
  const pm = new PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.42;
  scene.add(new HemisphereLight('#FFFFFF', '#C9CDD2', 0.75));
  const key = new DirectionalLight('#FFFFFF', 2.15);
  key.castShadow = true;
  scene.add(key, key.target);

  const camera = new PerspectiveCamera(17, 1, 1, 80);

  // ---- instanced meshes
  const MAX = 150;
  const bodyMat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.44, metalness: 0 });
  const mugMat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.38, metalness: 0 });
  const names = ['base', 'turret', 'upper', 'forearm', 'wrist', 'palm', 'fingerL', 'fingerR', 'mug'];
  const inst = {};
  for (const n of names) {
    const m = new InstancedMesh(parts[n], n === 'mug' ? mugMat : bodyMat, MAX);
    m.instanceMatrix.setUsage(DynamicDrawUsage);
    m.castShadow = true;
    m.receiveShadow = n !== 'fingerL' && n !== 'fingerR';
    m.frustumCulled = false;
    m.count = 0;
    inst[n] = m;
    scene.add(m);
  }

  const mugTint = new Color(MUG);
  for (let i = 0; i < MAX; i++) inst.mug.setColorAt(i, mugTint);

  const flat = (geo, opts) => {
    geo.rotateX(-Math.PI / 2);
    const m = new InstancedMesh(geo, new MeshBasicMaterial({ toneMapped: false, ...opts }), MAX);
    m.frustumCulled = false;
    m.count = 0;
    scene.add(m);
    return m;
  };
  const tiles = flat(roundedRect(TILE * 0.955, TILE * 0.955, 0.045), {});
  tiles.position.y = -0.004;
  const marks = flat(crossGeometry(0.125, 0.017), { color: '#14161B', transparent: true, opacity: 0.32 });
  marks.position.y = -0.001;
  const goals = flat(new RingGeometry(0.064, 0.072, 40), { color: '#14161B', transparent: true, opacity: 0.32 });
  goals.position.y = -0.001;
  const halo = flat(frameGeometry(TILE * 1.0, 0.022, 0.055), { color: '#14161B' });
  halo.position.y = -0.003;
  halo.count = 0;

  const ground = new Mesh(new PlaneGeometry(60, 60).rotateX(-Math.PI / 2), new ShadowMaterial({ color: '#10131A', opacity: 0.24 }));
  ground.receiveShadow = true;
  scene.add(ground);

  // ---- cells
  const N = 13;
  const all = [];
  for (let j = -N; j <= N; j++) {
    for (let i = -N; i <= N; i++) {
      const r = rng((i + 40) * 977 + (j + 40) * 131 + 7);
      const a = r() * Math.PI * 2;
      all.push({
        i, j, x: i * TILE, z: j * TILE,
        dir: { x: Math.cos(a), z: Math.sin(a) },
        mag: 0.10 + 0.90 * Math.pow(r(), 0.95),
        turn: (r() - 0.5) * 2,
        tol: 0.034 + (r() - 0.5) * 0.016,       // how far off clean-demo policies still cope
        tol2: 0.116 + (r() - 0.5) * 0.022,      // the same, with recovery data
        phase: r(), speed: 0.94 + r() * 0.12,
        color: new Color(COL.idle), drag: null,
        pose: { ...HOME }, held: null, from: null, fromT: 0,
      });
    }
  }
  let cells = [];
  let mode = 'clean', spread = 0.06;

  const mugAt = (c) => {
    if (c.drag) return c.drag;
    const d = c.mag * spread;
    return { x: PICK.x + c.dir.x * d, z: PICK.z + c.dir.z * d, yaw: PICK_YAW + c.turn * c.mag * Math.min(1.3, spread / 0.06) };
  };

  // Wrist roll that keeps the jaws clear of the mug's handle.
  const rollFor = (m) => { let r = Math.atan2(-m.z, m.x) - m.yaw; while (r > Math.PI / 2) r -= Math.PI; while (r < -Math.PI / 2) r += Math.PI; return r; };

  // Build one attempt as keyframes: [time, x, y, z, pitch, roll, grip]
  function plan(c) {
    const m = mugAt(c), learned = mode === 'recover';
    const off = Math.hypot(m.x - PICK.x, m.z - PICK.z);
    const first = off < c.tol;
    const again = !first && learned && off < c.tol2 && Math.hypot(m.x, m.z) < 0.74;
    const aim = first ? m : { x: PICK.x + (m.x - PICK.x) * 0.22, z: PICK.z + (m.z - PICK.z) * 0.22 };
    const roll1 = first ? rollFor(m) : 0;

    // does a finger come down on the mug?
    const dx = m.x - aim.x, dz = m.z - aim.z, th = Math.atan2(-aim.z, aim.x);
    const along = Math.abs(dx * Math.sin(th) + dz * Math.cos(th)), across = Math.abs(dx * Math.cos(th) - dz * Math.sin(th));
    const contact = !first && along < 0.137 && across < 0.078;

    const k = [[0, HOME.x, HOME.y, HOME.z, HOME.pitch, 0, HOME.grip], [0.95, aim.x, HOVER, aim.z, DOWN, roll1, OPEN]];
    let L, grab = 9, roll = roll1, g = SHUT, fail = 1.62;
    if (first || !(learned && contact)) {
      g = first ? MUG_W : SHUT;
      k.push([1.40, aim.x, GRASP, aim.z, DOWN, roll1, OPEN], [1.66, aim.x, GRASP, aim.z, DOWN, roll1, g], [2.06, aim.x, HOVER + 0.03, aim.z, DOWN, roll1, g]);
      L = 2.06;
      if (first) grab = 1.66;
      if (contact) fail = 1.27;
    } else {
      // felt the rim: stop, back off
      k.push([1.26, aim.x, RIM, aim.z, DOWN, roll1, OPEN], [1.48, aim.x, RIM, aim.z, DOWN, roll1, OPEN]);
      L = 1.48; fail = 1.27;
    }
    if (!first && learned) {
      const t = again ? m : { x: mix(aim.x, m.x, 0.6), z: mix(aim.z, m.z, 0.6) };
      roll = again ? rollFor(m) : roll1;
      g = again ? MUG_W : SHUT;
      k.push(
        [L + 0.38, aim.x, HOVER + 0.05, aim.z, DOWN + 0.2, roll1, OPEN], [L + 0.98, t.x, HOVER, t.z, DOWN, roll, OPEN],
        [L + 1.40, t.x, GRASP, t.z, DOWN, roll, OPEN], [L + 1.66, t.x, GRASP, t.z, DOWN, roll, g], [L + 2.08, t.x, HOVER + 0.03, t.z, DOWN, roll, g],
      );
      if (again) grab = L + 1.66;
      L += 2.08;
    }
    k.push(
      [L + 0.80, PLACE.x, HOVER + 0.03, PLACE.z, DOWN, 0, g], [L + 1.18, PLACE.x, GRASP, PLACE.z, DOWN, 0, g],
      [L + 1.40, PLACE.x, GRASP, PLACE.z, DOWN, 0, OPEN], [L + 1.72, PLACE.x, HOVER, PLACE.z, DOWN, 0, OPEN],
      [L + 2.35, HOME.x, HOME.y, HOME.z, HOME.pitch, 0, HOME.grip],
    );
    c.plan = {
      k, m, first, again, off, grab, fail, contact, ok: first || again, topples: contact && !learned,
      release: L + 1.36, end: L + 2.95, away: Math.atan2(dz, dx), grabYaw: Math.atan2(-m.z, m.x) - roll,
    };
  }

  function pose(c, t, out) {
    const k = c.plan.k;
    let i = 0;
    while (i < k.length - 2 && t > k[i + 1][0]) i++;
    const a = k[i], b = k[i + 1];
    const u = ease((t - a[0]) / (b[0] - a[0]));
    out.x = mix(a[1], b[1], u); out.y = mix(a[2], b[2], u); out.z = mix(a[3], b[3], u);
    out.pitch = mix(a[4], b[4], u); out.roll = mix(a[5], b[5], u); out.grip = mix(a[6], b[6], u);
    return out;
  }

  const outcome = (p) => (p.first ? 'idle' : p.again ? 'second' : 'miss');

  function restart(c, now, delay, blend = true) {
    if (blend) { c.from = { ...c.pose }; c.fromT = now; }
    c.t0 = now + delay;
    c.pop = c.t0 - 0.05;
    plan(c);
  }

  // ---- layout
  const v = new Vector3();
  let W = 1, H = 1, dpr = 1, quality = 1;
  const view = { az: 0.50, el: 0.60, span: 8.4, tx: 0, tz: 0 };
  function layout(now) {
    const r = canvas.getBoundingClientRect();
    W = Math.max(1, r.width); H = Math.max(1, r.height);
    dpr = Math.min(window.devicePixelRatio || 1, W < 700 ? 1.75 : 2);
    renderer.setPixelRatio(dpr * quality);
    renderer.setSize(W, H, false);
    camera.aspect = W / H;
    view.span = view.fix || (W < 700 ? 4.1 : clamp(W / 168, 6.2, 11.5));
    const dist = view.span / (2 * Math.tan((camera.fov * Math.PI) / 360) * camera.aspect);
    camera.position.set(
      view.tx + dist * Math.cos(view.el) * Math.sin(view.az),
      dist * Math.sin(view.el),
      view.tz + dist * Math.cos(view.el) * Math.cos(view.az),
    );
    camera.near = Math.max(1, dist - 16); camera.far = dist + 26;
    camera.lookAt(view.tx, 0.2, view.tz);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();

    const ext = Math.max(view.span * 0.9, (view.span / camera.aspect) * 1.2);
    key.position.set(-4.2, 9.5, 4.6);
    key.target.position.set(0, 0, 0);
    const s = key.shadow;
    s.camera.left = -ext; s.camera.right = ext; s.camera.top = ext; s.camera.bottom = -ext;
    s.camera.near = 1; s.camera.far = 30;
    const map = W < 700 || quality < 1 ? 2048 : 4096;
    s.mapSize.set(map, map);
    s.radius = 5; s.bias = -0.0004; s.normalBias = 0.012;
    if (s.map) { s.map.dispose(); s.map = null; }
    s.camera.updateProjectionMatrix();

    // keep a clearing around the text
    const holes = avoid().map((q) => ({ l: q.left - r.left, r: q.right - r.left, t: q.top - r.top, b: q.bottom - r.top, pad: q.pad || 0 }));
    const px = (x, y, z) => { v.set(x, y, z).project(camera); return [(v.x * 0.5 + 0.5) * W, (-v.y * 0.5 + 0.5) * H]; };
    const u = W / view.span;
    const next = all.filter((c) => {
      const [x, y] = px(c.x, 0, c.z);
      if (x < -u * 0.9 || x > W + u * 0.9 || y < -u * 0.5 || y > H + u * 0.95) return false;
      for (const h of holes) {
        const cx = clamp(x, h.l, h.r), cy = clamp(y - u * 0.16, h.t, h.b);
        const dx = (x - cx) / (u * 0.62), dy = (y - u * 0.16 - cy) / (u * 0.50);
        if (dx * dx + dy * dy < 1) return false;
      }
      return true;
    }).slice(0, MAX);
    const had = new Set(cells);
    for (const c of next) if (!had.has(c)) { plan(c); c.t0 = now - c.phase * c.plan.end; c.pop = -9; c.from = null; c.last = outcome(c.plan); c.color.set(COL[c.last]); }
    cells = next;
    for (const n of names) inst[n].count = cells.length;
    tiles.count = marks.count = goals.count = cells.length;
    cells.forEach((c, i) => {
      M.makeTranslation(c.x, 0, c.z);
      tiles.setMatrixAt(i, M); tiles.setColorAt(i, c.color);
      M.makeTranslation(c.x + BASE.x + PICK.x, 0, c.z + BASE.z + PICK.z); marks.setMatrixAt(i, M);
      M.makeTranslation(c.x + BASE.x + PLACE.x, 0, c.z + BASE.z + PLACE.z); goals.setMatrixAt(i, M);
    });
    for (const m of [tiles, marks, goals]) m.instanceMatrix.needsUpdate = true;
    tally();
  }

  function tally() {
    let ok = 0, second = 0;
    for (const c of cells) { if (c.last !== 'miss') ok++; if (c.last === 'second') second++; }
    onCount?.({ ok, second, total: cells.length });
  }

  // ---- per-frame
  const M = new Matrix4(), M2 = new Matrix4(), T = new Matrix4(), Q = new Quaternion(), S = new Vector3(), P = new Vector3();
  const J = {};
  const yAxis = new Vector3(0, 1, 0), axis = new Vector3();
  const tmpC = new Color(), Q2 = new Quaternion();
  const target = {};
  let hover = null, grabbed = null;

  function frame(now, dt, draw = true) {
    let changed = false;
    for (let i = 0; i < cells.length; i++) {
      const c = cells[i];
      let t = (now - c.t0) * c.speed;
      if (t > c.plan.end) { c.t0 = now; c.pop = now; c.from = null; plan(c); t = 0; }
      const p = c.plan;
      pose(c, Math.max(0, t), target);
      if (c.from) {
        const b = ease((now - c.fromT) / 0.55);
        for (const key of ['x', 'y', 'z', 'pitch', 'roll', 'grip']) target[key] = mix(c.from[key], target[key], b);
        if (b >= 1) c.from = null;
      }
      Object.assign(c.pose, target);
      solve(target.x, target.y, target.z, target.pitch, J);

      // outcome shows on the tile at the moment it happens
      let state = c.last;
      if (t > p.fail) state = p.first ? 'idle' : 'miss';
      if (t > p.grab - 0.04 && p.again) state = 'second';
      if (state !== c.last) {
        if (state !== 'idle' && c.last !== 'idle') c.color.set(COL[state]); // red to blue is a cut: a fade would pass through purple
        c.last = state; changed = true;
      }
      tmpC.set(COL[c.last]);
      c.color.lerp(tmpC, dt ? 1 - Math.exp(-dt * 11) : 1);
      tiles.setColorAt(i, c.color);

      // arm links
      const bx = c.x + BASE.x, bz = c.z + BASE.z;
      M.makeTranslation(bx, 0, bz); inst.base.setMatrixAt(i, M);
      M.multiply(T.makeRotationY(J.yaw)); inst.turret.setMatrixAt(i, M);
      M.multiply(T.makeTranslation(0, SHOULDER, 0)).multiply(T.makeRotationZ(J.shoulder)); inst.upper.setMatrixAt(i, M);
      M.multiply(T.makeTranslation(L1, 0, 0)).multiply(T.makeRotationZ(J.elbow)); inst.forearm.setMatrixAt(i, M);
      M.multiply(T.makeTranslation(L2, 0, 0)).multiply(T.makeRotationZ(J.wrist)); inst.wrist.setMatrixAt(i, M);
      M.multiply(T.makeRotationX(target.roll)); inst.palm.setMatrixAt(i, M);
      M2.copy(M).multiply(T.makeTranslation(0, 0, -target.grip / 2)); inst.fingerL.setMatrixAt(i, M2);
      M2.copy(M).multiply(T.makeTranslation(0, 0, target.grip / 2)); inst.fingerR.setMatrixAt(i, M2);

      // mug
      let mx = p.m.x, my = 0, mz = p.m.z, yaw = p.m.yaw, scale = 1;
      Q2.identity();
      if (p.ok && t > p.grab && t < p.release) {
        mx = target.x; mz = target.z; my = target.y - GRASP;
        yaw += J.yaw - target.roll - p.grabYaw;
      } else if (p.ok && t >= p.release) {
        mx = PLACE.x; mz = PLACE.z;
        yaw += Math.atan2(-PLACE.z, PLACE.x) - p.grabYaw;
      } else if (p.contact && t > 1.23) {
        const u = t - 1.23;
        axis.set(Math.sin(p.away), 0, -Math.cos(p.away));
        if (p.topples) {
          // tips about the far edge of its base, bounces once, slides a little
          const f = clamp(u / 0.32, 0, 1);
          const bounce = u > 0.32 ? Math.abs(Math.sin((u - 0.32) * 15)) * 0.16 * Math.exp(-(u - 0.32) * 8) : 0;
          const ang = f * f * (Math.PI / 2) - bounce, slide = MUG_R + ease(u / 0.8) * 0.05;
          Q2.setFromAxisAngle(axis, -ang);
          mx += Math.cos(p.away) * (slide - MUG_R * Math.cos(ang));
          mz += Math.sin(p.away) * (slide - MUG_R * Math.cos(ang));
          my = MUG_R * Math.sin(ang);
        } else Q2.setFromAxisAngle(axis, -Math.abs(Math.sin(u * 15)) * 0.13 * Math.exp(-u * 4.5));
      }
      if (t > p.end - 0.28) scale = 1 - ease((t - (p.end - 0.28)) / 0.26);
      if (now < c.pop + 0.36) {
        const u = clamp((now - c.pop) / 0.36, 0, 1);
        scale = u <= 0 ? (c.t0 > now ? 1 : 0) : 1 + 1.9 * Math.pow(u - 1, 3) + 0.9 * Math.pow(u - 1, 2);
      }
      if (c === grabbed) { scale = 1.06; my = 0.02; }
      Q.setFromAxisAngle(yAxis, yaw).premultiply(Q2);
      P.set(bx + mx, my, bz + mz); S.setScalar(Math.max(scale, 0.0001));
      M.compose(P, Q, S); inst.mug.setMatrixAt(i, M);
    }
    if (!draw) return;
    for (const n of names) inst[n].instanceMatrix.needsUpdate = true;
    tiles.instanceColor.needsUpdate = true;
    halo.count = hover ? 1 : 0;
    if (hover) { M.makeTranslation(hover.x, 0, hover.z); halo.setMatrixAt(0, M); halo.instanceMatrix.needsUpdate = true; }
    if (changed) tally();
    renderer.render(scene, camera);
  }

  // ---- run loop
  let clock = 100, prev = 0, raf = 0, onScreen = true, paused = reduced;
  const tick = (ms) => {
    raf = 0;
    const dt = Math.min(0.05, (ms - prev) / 1000 || 0.016);
    pace(ms - prev);
    prev = ms; clock += dt;
    frame(clock, dt);
    if (onScreen && !paused && !document.hidden) raf = requestAnimationFrame(tick);
  };
  // Slow graphics? Draw fewer pixels rather than fewer frames. Checked once, early on.
  let seenFrames = 0, spent = 0;
  function pace(ms) {
    if (seenFrames > 45) return;
    if (seenFrames++ > 5) spent += ms;
    if (seenFrames === 45 && spent / 39 > 30) { quality = 0.62; layout(clock); }
  }
  const wake = () => { if (!raf && onScreen && !document.hidden) { prev = performance.now(); raf = requestAnimationFrame(tick); } };
  const still = () => { for (const c of cells) { plan(c); c.from = null; c.pop = -9; c.t0 = clock - c.phase * c.plan.end / c.speed; c.last = outcome(c.plan); c.color.set(COL[c.last]); } tally(); frame(clock, 0); };
  const refresh = () => (paused ? still() : wake());

  function wave(ox, oz, step = 0.17) {
    if (paused) return still();
    for (const c of cells) restart(c, clock, 0.2 + Math.hypot(c.x - ox, c.z - oz) * step + c.phase * 0.5);
  }

  // ---- pointer
  const ndc = new Vector3(), origin = new Vector3(), grip = { x: 0, z: 0 };
  function floorPoint(e) {
    const r = canvas.getBoundingClientRect();
    ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1, 0.5).unproject(camera);
    origin.copy(camera.position);
    ndc.sub(origin).normalize();
    const k = -origin.y / ndc.y;
    return { x: origin.x + ndc.x * k, z: origin.z + ndc.z * k };
  }
  const cellAt = (p) => cells.find((c) => Math.abs(c.x - p.x) < TILE / 2 && Math.abs(c.z - p.z) < TILE / 2) || null;
  function report(c) {
    if (!c) return onHover?.(null);
    v.set(c.x, 0, c.z + TILE * 0.42).project(camera);
    const m = mugAt(c);
    onHover?.({
      x: (v.x * 0.5 + 0.5) * W, y: (-v.y * 0.5 + 0.5) * H,
      cm: Math.hypot(m.x - PICK.x, m.z - PICK.z) * 100, deg: Math.abs(m.yaw * 57.3), state: outcome(c.plan),
    });
  }
  const nearMug = (c, p, slack) => { const m = mugAt(c); return Math.hypot(c.x + BASE.x + m.x - p.x, c.z + BASE.z + m.z - p.z) < slack; };
  function move(e) {
    const p = floorPoint(e);
    if (grabbed) {
      const lx = p.x - grabbed.x - BASE.x + grip.x, lz = p.z - grabbed.z - BASE.z + grip.z;
      const x = clamp(lx, 0.30, 0.80), z = clamp(lz, -0.44, 0.48);
      grabbed.drag = { x, z, yaw: grabbed.drag?.yaw ?? mugAt(grabbed).yaw };
      plan(grabbed); report(grabbed);
      if (paused) frame(clock, 0);
      return;
    }
    const c = cellAt(p);
    if (c !== hover) { hover = c; if (paused) frame(clock, 0); }
    canvas.style.cursor = c && nearMug(c, p, 0.17) ? 'grab' : '';
    report(c);
  }
  canvas.addEventListener('pointermove', move);
  canvas.addEventListener('pointerleave', () => { if (!grabbed) { hover = null; report(null); if (paused) frame(clock, 0); } });
  canvas.addEventListener('pointerdown', (e) => {
    const p = floorPoint(e), c = cellAt(p);
    if (!c || !nearMug(c, p, e.pointerType === 'touch' ? 0.26 : 0.17)) return;
    grabbed = hover = c;
    const m = mugAt(c);
    grip.x = c.x + BASE.x + m.x - p.x; grip.z = c.z + BASE.z + m.z - p.z; // hold it where it was picked up
    canvas.setPointerCapture(e.pointerId);
    canvas.style.cursor = 'grabbing';
    c.from = { ...c.pose }; c.fromT = clock; c.t0 = clock + 1e6; c.pop = -9;
    move(e);
    e.preventDefault();
  });
  const drop = (e) => {
    if (!grabbed) return;
    const c = grabbed; grabbed = null;
    canvas.style.cursor = '';
    if (paused) { plan(c); c.t0 = clock - 1.7; c.last = outcome(c.plan); c.color.set(COL[c.last]); tally(); frame(clock, 0); } else { restart(c, clock, 0.1); c.pop = -9; }
    if (e.pointerType === 'touch') { hover = null; report(null); }
  };
  canvas.addEventListener('pointerup', drop);
  canvas.addEventListener('pointercancel', drop);
  // stop the page scrolling only when a finger lands on a mug
  canvas.addEventListener('touchstart', (e) => { const p = floorPoint(e.touches[0]), c = cellAt(p); if (c && nearMug(c, p, 0.26)) e.preventDefault(); }, { passive: false });

  let rt = 0;
  const ro = new ResizeObserver(() => { cancelAnimationFrame(rt); rt = requestAnimationFrame(() => { layout(clock); if (paused || !raf) frame(clock, 0); wake(); }); });
  ro.observe(canvas);
  new IntersectionObserver(([e]) => { onScreen = e.isIntersecting; if (!paused) wake(); }).observe(canvas);
  document.addEventListener('visibilitychange', () => { if (!paused) wake(); });

  layout(clock);
  frame(clock, 0);
  if (!paused) wake();
  onReady?.();

  return {
    setMode(m) { if (m === mode) return; mode = m; for (const c of cells) plan(c); wave(view.tx - 3, view.tz + 3); },
    setSpread(s, done) {
      spread = s;
      for (const c of cells) { c.drag = null; if (paused) continue; if (c.t0 < clock + 5e5) { c.from = { ...c.pose }; c.fromT = clock; } c.t0 = clock + 1e6; c.pop = -9; plan(c); }
      if (paused) return still();
      if (done) { for (const c of cells) { c.from = null; c.t0 = clock + 0.1 + c.phase * 1.4; } }
      wake();
    },
    predict() { let ok = 0; for (const c of cells) if (c.plan.ok) ok++; return { ok, total: cells.length }; },
    // pausing also settles any tile that is halfway between two colours
    setPaused(p) { paused = p; if (!p) return wake(); cancelAnimationFrame(raf); raf = 0; frame(clock, 0); },
    relayout() { layout(clock); refresh(); },
    get paused() { return paused; },
    skip(seconds) { for (let t = 0; t < seconds; t += 1 / 30) { clock += 1 / 30; frame(clock, 1 / 30, false); } frame(clock, 0); },
    debug: { view, get cells() { return cells; }, layout: () => layout(clock), at(ts) { cells.forEach((c, i) => { plan(c); c.from = null; c.pop = -9; c.t0 = clock - ts[i % ts.length] / c.speed; const p = c.plan, t = ts[i % ts.length]; c.last = t > p.grab - 0.04 && p.again ? 'second' : t > p.fail ? (p.first ? 'idle' : 'miss') : 'idle'; c.color.set(COL[c.last]); }); frame(clock, 0); } },
  };
}

// ---- small flat shapes

function roundedRect(w, h, r) {
  const s = new Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return new ShapeGeometry(s, 6);
}

function crossGeometry(size, w) {
  const a = size / 2, b = w / 2, g = new BufferGeometry();
  const q = (x0, y0, x1, y1) => [x0, y0, 0, x1, y0, 0, x1, y1, 0, x0, y0, 0, x1, y1, 0, x0, y1, 0];
  g.setAttribute('position', new BufferAttribute(new Float32Array([...q(-a, -b, a, b), ...q(-b, b, b, a), ...q(-b, -a, b, -b)]), 3));
  return g;
}

function frameGeometry(size, w, r) {
  const s = new Shape(), a = size / 2;
  const rr = (p, k, rad) => { p.moveTo(-k + rad, -k); p.lineTo(k - rad, -k); p.quadraticCurveTo(k, -k, k, -k + rad); p.lineTo(k, k - rad); p.quadraticCurveTo(k, k, k - rad, k); p.lineTo(-k + rad, k); p.quadraticCurveTo(-k, k, -k, k - rad); p.lineTo(-k, -k + rad); p.quadraticCurveTo(-k, -k, -k + rad, -k); };
  rr(s, a, r);
  const hole = new Shape(); rr(hole, a - w, r - w * 0.6); s.holes.push(hole);
  return new ShapeGeometry(s, 6);
}
