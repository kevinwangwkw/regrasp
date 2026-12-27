// Reads the small binary written by studio/lib.py pack(): one file, many meshes,
// quantised positions, normals, colours with baked ambient occlusion.
import { BufferGeometry, BufferAttribute } from '../vendor/three.js';

const toLinear = new Float32Array(256).map((_, i) => {
  const c = i / 255;
  return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
});

export async function loadPack(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  const buf = await res.arrayBuffer();
  const hlen = new DataView(buf).getUint32(0, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, hlen)));
  const base = 4 + hlen;
  const out = {};
  for (const m of head) {
    let o = base + m.off;
    const p16 = new Int16Array(buf, o, m.nv * 4); o += m.nv * 8;
    const n8 = new Int8Array(buf, o, m.nv * 4); o += m.nv * 4;
    const c8 = new Uint8Array(buf, o, m.nv * 4); o += m.nv * 4;
    const idx = new Uint16Array(buf, o, m.ni);
    const pos = new Float32Array(m.nv * 3), nor = new Float32Array(m.nv * 3), col = new Float32Array(m.nv * 3);
    for (let i = 0; i < m.nv; i++) {
      const ao = c8[i * 4 + 3] / 252;
      for (let k = 0; k < 3; k++) {
        pos[i * 3 + k] = p16[i * 4 + k] * m.scale;
        nor[i * 3 + k] = n8[i * 4 + k] / 127;
        col[i * 3 + k] = toLinear[c8[i * 4 + k]] * ao;
      }
    }
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(pos, 3));
    g.setAttribute('normal', new BufferAttribute(nor, 3));
    g.setAttribute('color', new BufferAttribute(col, 3));
    g.setIndex(new BufferAttribute(new Uint16Array(idx), 1));
    out[m.name] = g;
  }
  return out;
}
