// Retargeting viewer: one recorded recovery, replayed by the person who recorded it and by the
// robot of your choice. Joint angles are solved live, so the traces underneath are the real
// output of the kinematics, not drawings.
import {
  WebGLRenderer, Scene, PerspectiveCamera, Vector3, Matrix4, Quaternion, Euler, Mesh, Group,
  BoxGeometry, PlaneGeometry, TubeGeometry, CatmullRomCurve3, Color,
  MeshStandardMaterial, MeshBasicMaterial, ShadowMaterial, DirectionalLight, HemisphereLight,
  PMREMGenerator, NeutralToneMapping, SRGBColorSpace, PCFShadowMap, DoubleSide, RoomEnvironment,
} from '../vendor/three.js';
import { loadPack } from './meshpack.js';
import { solve, SHOULDER, L1, L2 } from './arm.js';

const DEG = 180 / Math.PI;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const mix = (a, b, t) => a + (b - a) * t;
const ease2 = (t) => clamp(t, 0, 1);
const ease = (t) => { t = clamp(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10); };

// ---- the clip, in metres, figure at the origin facing +z
const TOP = 1.0;
const MUG = { x: -0.24, y: TOP, z: 0.455 };
const SHELF = { x: 0.17, y: TOP + 0.17, z: 0.455 };
const SLIP = 0.042;
const OPEN = 0.150, HELD = 0.1085;

// t, x, y, z of the grasp point, tool pitch in degrees, jaw opening
const RIGHT = [
  [0.0, -0.33, 1.170, 0.330, -12, 0.090],
  [1.0, -0.24, 1.080, 0.320, -3, OPEN],
  [1.5, -0.24, 1.074, 0.455, -3, OPEN],
  [1.8, -0.24, 1.074, 0.455, -3, HELD],
  [2.5, -0.20, 1.235, 0.455, -5, HELD],
  [2.95, -0.19, 1.250, 0.455, -5, HELD],
  [3.55, -0.20, 1.064 + SLIP, 0.455, -3, HELD],
  [3.8, -0.20, 1.064 + SLIP, 0.455, -3, OPEN],
  [4.20, -0.20, 1.095, 0.345, -3, OPEN],
  [4.78, -0.20, 1.056, 0.455, -3, OPEN],
  [5.05, -0.20, 1.056, 0.455, -3, HELD],
  [5.90, -0.10, 1.310, 0.455, -5, HELD],
  [6.60, SHELF.x, 1.310, SHELF.z, -5, HELD],
  [7.05, SHELF.x, SHELF.y + 0.056, SHELF.z, -3, HELD],
  [7.30, SHELF.x, SHELF.y + 0.056, SHELF.z, -3, OPEN],
  [7.75, SHELF.x - 0.02, SHELF.y + 0.075, 0.330, -5, OPEN],
  [8.75, -0.33, 1.170, 0.330, -12, 0.090],
  [9.0, -0.33, 1.170, 0.330, -12, 0.090],
];
const LEFT = [
  [0.0, 0.34, 1.13, 0.27, -14, 0.080],
  [2.75, 0.34, 1.13, 0.27, -14, 0.080],
  [3.3, 0.03, 1.12, 0.40, -8, OPEN],
  [4.1, 0.05, 1.12, 0.38, -8, OPEN],
  [5.2, 0.33, 1.13, 0.27, -14, 0.080],
  [9.0, 0.34, 1.13, 0.27, -14, 0.080],
];
export const DURATION = 9;
export const EVENTS = [
  { t: 1.65, name: 'Grasp' },
  { t: 2.75, name: 'Slip', kind: 'miss' },
  { t: 3.7, name: 'Set down' },
  { t: 4.9, name: 'Regrasp', kind: 'hold' },
  { t: 7.15, name: 'Place' },
];
const T_GRAB = 1.72, T_SLIP = 2.66, T_DOWN = 3.62, T_REGRAB = 4.98, T_PLACE = 7.2;

function key(track, t, o) {
  let i = 0;
  while (i < track.length - 2 && t > track[i + 1][0]) i++;
  const a = track[i], b = track[i + 1], u = ease((t - a[0]) / (b[0] - a[0]));
  o.x = mix(a[1], b[1], u); o.y = mix(a[2], b[2], u); o.z = mix(a[3], b[3], u);
  o.pitch = mix(a[4], b[4], u) / DEG; o.grip = mix(a[5], b[5], u);
  return o;
}

function mugPose(t, hand, o) {
  o.tilt = 0; o.s = 1;
  const drop = SLIP * ease((t - T_SLIP) / 0.22);
  if (t < T_GRAB) { o.x = MUG.x; o.y = MUG.y; o.z = MUG.z; }
  else if (t < T_DOWN) { o.x = hand.x; o.z = hand.z; o.y = hand.y - 0.074 - drop + 0.010 * ease((t - 2.9) / 0.5); o.tilt = 0.24 * ease((t - T_SLIP) / 0.22) * (1 - ease((t - 3.15) / 0.4)); o.y = Math.max(TOP, o.y); }
  else if (t < T_REGRAB) { o.x = -0.20; o.y = TOP; o.z = 0.455; }
  else if (t < T_PLACE) { o.x = hand.x; o.z = hand.z; o.y = hand.y - 0.056; }
  else { o.x = SHELF.x; o.y = SHELF.y; o.z = SHELF.z; }
  if (t > DURATION - 0.35) o.s = 1 - ease((t - DURATION + 0.35) / 0.3);
  if (t < 0.4) o.s = ease(t / 0.35);
  return o;
}

// ---- robots on offer. `limits` are degrees; `vmax` is degrees per second.
export const ROBOTS = {
  humanoid: {
    label: 'Humanoid',
    joints: ['Shoulder pitch', 'Shoulder roll', 'Shoulder yaw', 'Elbow', 'Wrist yaw', 'Wrist pitch', 'Wrist roll'],
    limits: [[-170, 60], [-100, 25], [-100, 100], [0, 145], [-90, 90], [-85, 85], [-90, 90]], vmax: 300,
  },
  pair: {
    label: 'Two arms',
    joints: ['Base', 'Shoulder', 'Elbow', 'Wrist'],
    limits: [[-170, 170], [-10, 190], [-165, 10], [-150, 150]], vmax: 180,
  },
  single: {
    label: 'One arm',
    joints: ['Base', 'Shoulder', 'Elbow', 'Wrist'],
    limits: [[-170, 170], [-10, 190], [-165, 10], [-150, 150]], vmax: 180,
  },
};

const UPPER = 0.285, FORE = 0.255, SH = { x: 0.185, y: 1.405 };

export async function createViewer({ canvas, base, robot = 'humanoid', reduced = false, onTime }) {
  const [armP, person, bot] = await Promise.all(['arm', 'person', 'humanoid'].map((n) => loadPack(`${base}${n}.bin`)));

  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = NeutralToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.setClearColor(0, 0);
  const scene = new Scene();
  scene.environment = new PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.45;
  scene.add(new HemisphereLight('#FFFFFF', '#C9CDD2', 0.8));
  const sun = new DirectionalLight('#FFFFFF', 2.0);
  sun.position.set(-2.6, 5.2, 3.6);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, { left: -2.6, right: 2.6, top: 2.4, bottom: -2.2, near: 1, far: 12 });
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.radius = 4; sun.shadow.bias = -0.0003; sun.shadow.normalBias = 0.008;
  scene.add(sun, sun.target);
  sun.target.position.set(0, 0.7, 0);
  const camera = new PerspectiveCamera(24, 1, 0.5, 30);

  const skin = new MeshStandardMaterial({ vertexColors: true, roughness: 0.46, side: DoubleSide });
  const mesh = (g, m = skin, cast = true) => { const o = new Mesh(g, m); o.castShadow = cast; o.receiveShadow = true; return o; };
  const slab = new MeshStandardMaterial({ color: '#F6F7F4', roughness: 0.6 });
  const legM = new MeshStandardMaterial({ color: '#23262C', roughness: 0.5 });
  const mugM = new MeshStandardMaterial({ vertexColors: true, color: '#FFC21A', roughness: 0.38 });

  const floor = new Mesh(new PlaneGeometry(20, 20).rotateX(-Math.PI / 2), new ShadowMaterial({ color: '#10131A', opacity: 0.22 }));
  floor.receiveShadow = true;
  scene.add(floor);

  // ---- a station: worktop, shelf, mug, and the trail the mug leaves
  // The trail has three legs: carried, slipped, recovered.
  const legs = [[T_GRAB, T_SLIP + 0.1, '#14161B'], [T_SLIP + 0.1, T_DOWN, '#FF4A1C'], [T_REGRAB, T_PLACE, '#1F3DFF']].map(([t0, t1, color]) => {
    const h = {}, m = {}, pts = [];
    for (let i = 0; i <= 60; i++) {
      const t = mix(t0, t1, i / 60);
      mugPose(t, key(RIGHT, t, h), m);
      const p = new Vector3(m.x, m.y + 0.064, m.z);
      if (!pts.length || pts[pts.length - 1].distanceTo(p) > 0.004) pts.push(p);
    }
    return { t0, t1, color, geo: new TubeGeometry(new CatmullRomCurve3(pts, false, 'centripetal'), 90, 0.0062, 8) };
  });
  function station(own) {
    const g = new Group();
    const top = mesh(new BoxGeometry(1.08, 0.045, 0.52), slab); top.position.set(0.02, TOP - 0.0225, 0.46);
    g.add(top);
    const shelf = mesh(new BoxGeometry(0.42, 0.022, 0.30), slab); shelf.position.set(0.30, SHELF.y - 0.011, 0.46); g.add(shelf);
    for (const x of [0.115, 0.485]) { const p = mesh(new BoxGeometry(0.022, SHELF.y - TOP - 0.022, 0.26), legM); p.position.set(x, (SHELF.y + TOP - 0.022) / 2, 0.46); g.add(p); }
    for (const x of [-0.46, 0.50]) for (const z of [0.25, 0.67]) { const l = mesh(new BoxGeometry(0.036, TOP - 0.045, 0.036), legM); l.position.set(x, (TOP - 0.045) / 2, z); g.add(l); }
    const mug = mesh(armP.mug, mugM);
    const trail = legs.map((q) => {
      const geo = q.geo.clone();
      const o = new Mesh(geo, new MeshBasicMaterial({ color: own && q.t0 === T_REGRAB ? '#FFFFFF' : q.color, toneMapped: false }));
      o.userData = q; return o;
    });
    g.add(mug, ...trail);
    return { g, mug, trail };
  }

  // ---- figures
  const M = new Matrix4(), va = new Vector3(), vb = new Vector3(), vc = new Vector3(), pole = new Vector3(), e1 = new Euler(), qa = new Quaternion(), qb = new Quaternion();

  function figure(parts, isBot) {
    const g = new Group(), up = new Group();
    up.position.y = 0;
    g.add(mesh(parts.pelvis), up);
    up.add(mesh(parts.torso));
    const head = mesh(parts.head); head.position.set(0, 1.615, 0.012); up.add(head);
    for (const s of [1, -1]) {
      const th = mesh(parts.thighL), sh = mesh(parts.shinL);
      th.position.set(s * 0.095, 0.90, 0); sh.position.set(s * 0.095, 0.48, 0);
      g.add(th, sh);
    }
    const arms = [1, -1].map((s) => {
      const upper = mesh(parts.upperL), fore = mesh(parts.foreL), hand = new Group();
      upper.matrixAutoUpdate = fore.matrixAutoUpdate = false;
      let curl = null;
      if (isBot) {
        const inner = new Group();
        inner.scale.x = s; inner.rotation.x = -Math.PI / 2;
        const r0 = new Group(), r1 = new Group(), r2 = new Group();
        r0.position.set(0.001, -0.088, 0); r1.position.set(0, -0.036, 0); r2.position.set(0, -0.028, 0);
        r0.add(mesh(parts.row0), r1); r1.add(mesh(parts.row1), r2); r2.add(mesh(parts.row2));
        const thumb = new Group(); thumb.add(mesh(parts.thumb));
        inner.add(mesh(parts.palm), r0, thumb); hand.add(inner);
        curl = (grip) => { const c = clamp((0.155 - grip) / (0.155 - HELD), 0, 1.25); r0.rotation.z = -mix(0.02, 0.21, c); r1.rotation.z = -mix(0.12, 0.84, c); r2.rotation.z = -mix(0.10, 0.87, c); thumb.rotation.x = mix(0.35, 0, c); };
      } else {
        const fl = mesh(armP.fingerL), fr = mesh(armP.fingerR);
        for (const f of [fl, fr]) { f.rotation.y = -Math.PI / 2; f.scale.setScalar(0.92); }
        hand.add(mesh(parts.grip), mesh(parts.fist), fl, fr);
        curl = (grip) => { fl.position.set(grip / 2, 0, -0.082); fr.position.set(-grip / 2, 0, -0.082); };
      }
      g.add(upper, fore, hand);
      return { s, upper, fore, hand, curl, ang: [] };
    });
    return {
      g, isBot,
      pose(t, r, l) {
        const twist = clamp((r.x + 0.24) * 0.38, -0.05, 0.2);
        up.rotation.y = twist;
        const look = Math.atan2(r.x * 0.9, 0.52);
        head.rotation.set(0.42 - (r.y - 1.07) * 0.75, look * 0.75 - twist, 0);
        for (const a of arms) {
          const k = a.s > 0 ? l : r;
          // hand frame: z along the tool, y up
          a.hand.rotation.set(-k.pitch, 0, 0);
          a.hand.position.set(k.x, k.y, k.z);
          qa.setFromEuler(a.hand.rotation);
          const wrist = isBot ? va.set(-a.s * 0.0715, 0, 0.076) : va.set(0, 0.060, 0.192);
          if (isBot) { a.hand.position.sub(vb.copy(wrist).applyQuaternion(qa)); vc.copy(a.hand.position); }
          else { vc.copy(a.hand.position).sub(vb.copy(wrist).applyQuaternion(qa)); a.hand.position.sub(vb.set(0, 0, 0.142).applyQuaternion(qa)); }
          a.curl(k.grip);
          // shoulder follows the torso
          const S = vb.set(a.s * SH.x * Math.cos(twist), SH.y, -a.s * SH.x * Math.sin(twist));
          pole.set(a.s * 0.55, -1, -0.45);
          twoBone(S, vc, UPPER, FORE, pole, a);
          if (a.s < 0) angles(a, qa, a.ang);
        }
        return arms[1].ang;
      },
    };
  }

  const X = new Vector3(), Y = new Vector3(), Z = new Vector3(), E = new Vector3(), D = new Vector3();
  const mu = new Matrix4(), mf = new Matrix4();
  function twoBone(S, W, a, b, p, arm) {
    D.copy(W).sub(S);
    let d = D.length();
    if (d > a + b - 0.002) { D.multiplyScalar((a + b - 0.002) / d); d = a + b - 0.002; }
    const dir = D.clone().normalize();
    const h = (a * a - b * b + d * d) / (2 * d), k = Math.sqrt(Math.max(0, a * a - h * h));
    X.crossVectors(D, p).normalize();
    E.crossVectors(X, dir).normalize();
    if (E.dot(p) < 0) E.negate();
    const el = S.clone().addScaledVector(dir, h).addScaledVector(E, k);
    basis(mu, S, el); arm.upper.matrix.copy(mu); arm.upper.matrixWorldNeedsUpdate = true;
    basis(mf, el, W); arm.fore.matrix.copy(mf); arm.fore.matrixWorldNeedsUpdate = true;
    arm.flex = Math.acos(clamp(Y.dot(basisY(mu)), -1, 1));
  }
  const by = new Vector3();
  const basisY = (m) => by.set(m.elements[4], m.elements[5], m.elements[6]);
  function basis(m, from, to) {
    Y.copy(from).sub(to).normalize();
    Z.crossVectors(X, Y).normalize();
    m.makeBasis(X, Y, Z).setPosition(from);
  }
  function angles(arm, handQ, out) {
    e1.setFromRotationMatrix(mu, 'XZY');
    out[0] = e1.x * DEG; out[1] = e1.z * DEG; out[2] = e1.y * DEG;
    out[3] = arm.flex * DEG;
    // wrist: hand relative to forearm (hand's fingers run along +z, forearm along -y)
    qb.setFromRotationMatrix(mf).invert();
    const w = qb.multiply(handQ);
    e1.setFromQuaternion(w.multiply(qa.setFromAxisAngle(va.set(1, 0, 0), -Math.PI / 2)), 'YXZ');
    out[4] = e1.y * DEG; out[5] = e1.x * DEG; out[6] = e1.z * DEG;
  }

  function armUnit(x, z) {
    const g = new Group();
    const ped = mesh(new BoxGeometry(0.24, TOP, 0.24), slab); ped.position.set(0, TOP / 2, 0);
    const foot = mesh(new BoxGeometry(0.40, 0.03, 0.40), legM); foot.position.y = 0.015;
    const a = new Group(); a.position.y = TOP; a.rotation.y = -Math.PI / 2;
    const yaw = new Group(), sh = new Group(), el = new Group(), wr = new Group(), ro = new Group();
    sh.position.y = SHOULDER; el.position.x = L1; wr.position.x = L2;
    const fl = mesh(armP.fingerL), fr = mesh(armP.fingerR);
    a.add(mesh(armP.base), yaw); yaw.add(mesh(armP.turret), sh); sh.add(mesh(armP.upper), el); el.add(mesh(armP.forearm), wr); wr.add(mesh(armP.wrist), ro); ro.add(mesh(armP.palm), fl, fr);
    g.add(ped, foot, a); g.position.set(x, 0, z);
    const J = {}, ang = [];
    return {
      g,
      pose(k) {
        solve(k.z - z, k.y - TOP, x - k.x, k.pitch - 0.10, J);
        yaw.rotation.y = J.yaw; sh.rotation.z = J.shoulder; el.rotation.z = J.elbow; wr.rotation.z = J.wrist;
        fl.position.z = -k.grip / 2; fr.position.z = k.grip / 2;
        ang[0] = J.yaw * DEG; ang[1] = J.shoulder * DEG; ang[2] = J.elbow * DEG; ang[3] = J.wrist * DEG;
        return ang;
      },
    };
  }

  // ---- assemble
  const A = station(true), B = station(false);
  scene.add(A.g, B.g);
  const human = figure(person, false);
  A.g.add(human.g);
  const rigs = {
    humanoid: (() => { const f = figure(bot, true); return { g: f.g, pose: (t, r, l) => f.pose(t, r, l) }; })(),
    pair: (() => { const g = new Group(), R = armUnit(-0.26, -0.02), L = armUnit(0.30, -0.02); g.add(R.g, L.g); return { g, pose: (t, r, l) => { L.pose(l); return R.pose(r); } }; })(),
    single: (() => { const g = new Group(), R = armUnit(-0.05, -0.04); g.add(R.g); return { g, pose: (t, r) => R.pose(r) }; })(),
  };
  for (const r of Object.values(rigs)) { r.g.visible = false; B.g.add(r.g); }
  let active = robot;
  rigs[active].g.visible = true;

  const r = {}, l = {}, m = {};
  let time = reduced ? 5.9 : 0.4, angles_ = [];   // the mug is already on the table; stood still, show the recovery
  function apply(t) {
    key(RIGHT, t, r); key(LEFT, t, l); mugPose(t, r, m);
    for (const s of [A, B]) {
      s.mug.position.set(m.x, m.y, m.z); s.mug.rotation.set(m.tilt, 0.5, m.tilt * 0.6); s.mug.scale.setScalar(Math.max(0.001, m.s));
      for (const q of s.trail) q.geometry.setDrawRange(0, t > DURATION - 0.3 ? 0 : Math.floor(ease2((t - q.userData.t0) / (q.userData.t1 - q.userData.t0)) * 90) * 48);
    }
    human.pose(t, r, l);
    angles_ = rigs[active].pose(t, r, l);
  }

  // sample the whole clip for the traces
  function trace(name) {
    const n = 180, spec = ROBOTS[name], series = spec.joints.map(() => []), grip = [];
    for (let i = 0; i <= n; i++) {
      const t = (i / n) * DURATION;
      key(RIGHT, t, r); key(LEFT, t, l);
      const a = rigs[name].pose(t, r, l);
      a.forEach((v, j) => series[j]?.push(v));
      grip.push(r.grip);
    }
    let vmax = 0, vj = 0, inside = true;
    series.forEach((s, j) => {
      for (let i = 1; i < s.length; i++) { let dv = Math.abs(s[i] - s[i - 1]); if (dv > 180) dv = 360 - dv; const v = dv / (DURATION / n); if (v > vmax) { vmax = v; vj = j; } }
      const [lo, hi] = spec.limits[j]; if (Math.min(...s) < lo || Math.max(...s) > hi) inside = false;
    });
    return { series, grip, inside, speed: vmax / spec.vmax, fastest: spec.joints[vj] };
  }

  // ---- view
  let W = 1, H = 1;
  function layout() {
    const b = canvas.getBoundingClientRect();
    W = Math.max(1, b.width); H = Math.max(1, b.height);
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, W < 700 ? 1.75 : 2));
    renderer.setSize(W, H, false);
    camera.aspect = W / H;
    const gap = clamp((W / H) * 0.42, 0.60, 0.80);
    A.g.position.x = -gap; B.g.position.x = gap;
    const tan = Math.tan(camera.fov / 2 / DEG);
    const dist = Math.max((gap * 2 + 1.16) / (2 * tan * camera.aspect), 1.12 / (2 * tan)) + 0.35;
    const az = -0.30, el = 0.235;
    camera.position.set(dist * Math.sin(az) * Math.cos(el), 1.25 + dist * Math.sin(el), 0.25 + dist * Math.cos(az) * Math.cos(el));
    camera.lookAt(0, 1.225, 0.25);
    camera.updateProjectionMatrix();
  }
  const draw = () => { apply(time); renderer.render(scene, camera); onTime?.(time, angles_, r.grip); };

  let raf = 0, prev = 0, playing = !reduced, seen = false;
  const loop = (ms) => {
    raf = 0;
    const dt = Math.min(0.05, (ms - prev) / 1000); prev = ms;
    if (playing) time = (time + dt * 0.92) % DURATION;
    draw();
    if (playing && seen && !document.hidden) raf = requestAnimationFrame(loop);
  };
  const wake = () => { if (!raf && seen && !document.hidden) { prev = performance.now(); raf = requestAnimationFrame(loop); } };
  new ResizeObserver(() => { layout(); if (!raf) draw(); }).observe(canvas);
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; wake(); }).observe(canvas);
  document.addEventListener('visibilitychange', wake);
  layout(); draw();

  return {
    trace,
    setRobot(n) { rigs[active].g.visible = false; active = n; rigs[n].g.visible = true; draw(); },
    seek(t) { time = clamp(t, 0, DURATION - 0.001); if (!playing) draw(); },
    play(p) { playing = p; if (p) wake(); else draw(); },
    get playing() { return playing; },
    get time() { return time; },
  };
}
