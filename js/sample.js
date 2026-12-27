// Sample data for the example project: a two-arm robot picking up a mug from 99 spots.
// It's generated here, and the home page and the sample report both draw from it, so they always agree.

export const XS = [-15, -12, -9, -6, -3, 0, 3, 6, 9, 12, 15];   // cm, left to right
export const YS = [12, 9, 6, 3, 0, -3, -6, -9, -12];            // cm, far to near
export const TURNS = [0, 45, 90];                               // degrees the handle is turned
export const TRIES = 10;

const rng = (seed) => () => { seed |= 0; seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const logistic = (x) => 1 / (1 + Math.exp(-x));

// chance of success at one spot: { first try, second try }
function chance(x, y, turn, phase) {
  const k = turn / 90;
  const d = Math.hypot((x + 1.4 * k) / 1.12, y - 0.8 * k);
  const reach = y > 7 && Math.abs(x) > 10 ? 0.35 : 1;
  const r1 = phase === 'before' ? 9.6 - 4.6 * k : 10.6 - 4.4 * k;
  const first = 0.985 * logistic((r1 - d) / 0.95);
  if (phase === 'before') return { first, second: 0 };
  const save = 0.965 * logistic((18.6 - 2.7 * k - d) / 1.2) * reach;
  return { first, second: (1 - first) * save };
}

const memo = {};
// All 99 squares for one policy and one handle angle: [{ x, y, first, second, miss }]
export function squares(phase, turn) {
  const id = phase + turn;
  if (memo[id]) return memo[id];
  const out = [];
  YS.forEach((y, j) => XS.forEach((x, i) => {
    const r = rng(911 * i + 77 * j + turn * 13 + (phase === 'before' ? 5 : 1009));
    const p = chance(x, y, turn, phase);
    let first = 0, second = 0;
    for (let n = 0; n < TRIES; n++) { const u = r(); if (u < p.first) first++; else if (u < p.first + p.second) second++; }
    out.push({ x, y, i, j, first, second, miss: TRIES - first - second });
  }));
  return (memo[id] = out);
}

// Share of squares that work at least 8 times in 10.
export function area(phase, turn) {
  const s = squares(phase, turn);
  return s.filter((c) => c.miss <= 2).length / s.length;
}

export function totals(phase, turns = TURNS) {
  const t = { tries: 0, first: 0, second: 0, miss: 0 };
  for (const turn of turns) for (const c of squares(phase, turn)) { t.tries += TRIES; t.first += c.first; t.second += c.second; t.miss += c.miss; }
  return t;
}

// Why it missed, as shares of all misses at that handle angle.
const CAUSES = {
  0: [['Finger landed on the rim', 46], ['Closed beside the mug', 31], ['Pushed it over', 15], ['Finger hit the handle', 8]],
  45: [['Finger hit the handle', 38], ['Finger landed on the rim', 33], ['Closed beside the mug', 18], ['Pushed it over', 11]],
  90: [['Finger hit the handle', 57], ['Finger landed on the rim', 21], ['Pushed it over', 13], ['Closed beside the mug', 9]],
};
const CAUSES_AFTER = {
  0: [['Out of reach', 52], ['Closed beside the mug', 25], ['Finger landed on the rim', 15], ['Finger hit the handle', 8]],
  45: [['Out of reach', 44], ['Finger hit the handle', 27], ['Closed beside the mug', 18], ['Finger landed on the rim', 11]],
  90: [['Finger hit the handle', 41], ['Out of reach', 34], ['Closed beside the mug', 14], ['Finger landed on the rim', 11]],
};
export const causes = (phase, turn) => (phase === 'before' ? CAUSES : CAUSES_AFTER)[turn].map(([name, share]) => ({ name, share }));

// The same, as whole misses across all three handle angles, biggest first.
export function causeCounts(phase) {
  const sum = {};
  for (const turn of TURNS) { const { miss } = totals(phase, [turn]); for (const c of causes(phase, turn)) sum[c.name] = (sum[c.name] ?? 0) + (miss * c.share) / 100; }
  // round down, then hand the leftovers to the largest remainders, so the parts add up
  const list = Object.entries(sum).map(([name, v]) => ({ name, n: Math.floor(v), rest: v % 1 }));
  let left = totals(phase).miss - list.reduce((t, c) => t + c.n, 0);
  for (const c of [...list].sort((x, y) => y.rest - x.rest)) if (left-- > 0) c.n++;
  return list.map(({ name, n }) => ({ name, n })).sort((x, y) => y.n - x.n);
}

// How far the mug can move along one axis, handle straight, before a square drops under 8 in 10.
export function reach(phase, axis) {
  const line = squares(phase, 0).filter((c) => (axis === 'x' ? c.y : c.x) === 0);
  const steps = [...new Set(line.map((c) => Math.abs(c[axis])))].sort((x, y) => x - y);
  let far = 0;
  for (const d of steps) { if (line.some((c) => Math.abs(c[axis]) === d && c.miss > 2)) break; far = d; }
  return far;
}

// Everything else that was moved, one thing at a time. The mug rows come from the maps above;
// the rest were run separately, STEP_TRIES at each step, for both policies.
export const STEP_TRIES = 50;
export const limits = () => [
  { name: 'Mug moved sideways', tested: 15, unit: ' cm', before: reach('before', 'x'), after: reach('after', 'x') },
  { name: 'Mug moved nearer or further', tested: 12, unit: ' cm', before: reach('before', 'y'), after: reach('after', 'y') },
  { name: 'Shelf raised or lowered', tested: 10, unit: ' cm', steps: [3, 5, 8, 10], before: 3, after: 8 },
  { name: 'Lights turned down', tested: 95, unit: '%', steps: [60, 75, 85, 95], before: 60, after: 85 },
  { name: 'Head camera shifted', tested: 5, unit: ' cm', steps: [1, 1.5, 3, 5], before: 1, after: 1.5 },
];

// Recoveries acted out from each starting point, and how many the robot could really have made.
export const RECORDED = [
  { start: 'Finger pressed against the handle', recorded: 360, kept: 318 },
  { start: 'Finger resting on the rim', recorded: 420, kept: 391 },
  { start: 'Jaws closed on nothing', recorded: 260, kept: 247 },
  { start: 'Mug tipping or on its side', recorded: 200, kept: 171 },
];
export const DROPPED = { speed: 58, reach: 34, collision: 21 };
export const VARIATIONS = 35;

// The old policy went back in with the new one, to check that nothing in the room had changed.
export const AGAIN = { tries: 600, ok: 142 };

// 95% Wilson interval for k successes in n tries.
export function wilson(k, n, z = 1.96) {
  const p = k / n, d = 1 + (z * z) / n;
  const c = (p + (z * z) / (2 * n)) / d, h = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  return [Math.max(0, c - h), Math.min(1, c + h)];
}

// Two-sided p-value for a difference between two success rates (pooled z test).
export function pvalue(k1, n1, k2, n2) {
  const p = (k1 + k2) / (n1 + n2), se = Math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2));
  if (!se) return 1;
  const z = Math.abs(k1 / n1 - k2 / n2) / se;
  // Abramowitz and Stegun 7.1.26
  const t = 1 / (1 + 0.3275911 * (z / Math.SQRT2)), x = z / Math.SQRT2;
  return t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) * Math.exp(-x * x);
}
