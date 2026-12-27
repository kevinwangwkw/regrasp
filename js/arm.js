// Arm kinematics. Link lengths match studio/arm.py.
export const SHOULDER = 0.27, L1 = 0.40, L2 = 0.36, TOOL = 0.236;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

// Joint angles that put the fingertips at (x, y up, z) with the tool pitched `pitch` radians
// from horizontal. Base at the origin, reaching along +x.
export function solve(x, y, z, pitch, out) {
  const r = Math.hypot(x, z);
  const wr = r - TOOL * Math.cos(pitch);
  const wy = y - SHOULDER - TOOL * Math.sin(pitch);
  const d = Math.min(Math.hypot(wr, wy), L1 + L2 - 1e-3);
  const a = Math.acos(clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1));
  const b = Math.acos(clamp((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1));
  out.yaw = Math.atan2(-z, x);
  out.shoulder = Math.atan2(wy, wr) + a;
  out.elbow = b - Math.PI;
  out.wrist = pitch - out.shoulder - out.elbow;
  return out;
}
