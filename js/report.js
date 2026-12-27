// Fills the sample report from js/sample.js, the same data the home page uses.
import * as D from './sample.js';

const $ = (s) => document.querySelector(s);
const num = (v) => v.toLocaleString('en-US');
const pct = (v) => `${Math.round(v * 100)}%`;
const sum = (list, k) => list.reduce((n, x) => n + x[k], 0);

const before = D.totals('before'), after = D.totals('after');
const okBefore = before.first + before.second, okAfter = after.first + after.second;
const recorded = sum(D.RECORDED, 'recorded'), kept = sum(D.RECORDED, 'kept');
const near = { ok: 0, n: 0 }, far = { ok: 0, n: 0 };
for (const t of D.TURNS) for (const c of D.squares('before', t)) {
  const d = Math.hypot(c.x, c.y), b = d < 6.5 ? near : d > 12.5 ? far : null;
  if (b) { b.ok += c.first + c.second; b.n += D.TRIES; }
}
const left = D.causeCounts('after');
const stepped = D.limits().reduce((n, l) => n + (l.steps?.length ?? 0) * D.STEP_TRIES, 0);   // shelf, lights and camera, for one policy

// ---- every number in the text that comes from the data
const N = {
  tries: num(before.tries), all: num(before.tries + after.tries + D.AGAIN.tries + 2 * stepped),
  'before.rate': pct(okBefore / before.tries), 'after.rate': pct(okAfter / after.tries),
  'before.first': pct(before.first / before.tries), 'after.first': pct(after.first / after.tries),
  'before.miss': num(before.miss), 'after.miss': num(after.miss),
  'area.before.0': pct(D.area('before', 0)), 'area.after.0': pct(D.area('after', 0)),
  'area.before.90': pct(D.area('before', 90)), 'area.after.90': pct(D.area('after', 90)),
  near: pct(near.ok / near.n), far: pct(far.ok / far.n),
  recorded: num(recorded), kept: num(kept), dropped: num(recorded - kept), varied: num(kept * D.VARIATIONS), variations: D.VARIATIONS,
  'drop.speed': D.DROPPED.speed, 'drop.reach': D.DROPPED.reach, 'drop.collision': D.DROPPED.collision,
  'again.tries': num(D.AGAIN.tries), 'again.rate': pct(D.AGAIN.ok / D.AGAIN.tries),
  'left.reach': num(left.find((c) => c.name === 'Out of reach').n),
};
document.querySelectorAll('[data-n]').forEach((el) => { el.textContent = N[el.dataset.n]; });

// ---- maps
const tip = $('#float');
const where = (c) => [c.x ? `${Math.abs(c.x)} cm ${c.x < 0 ? 'left' : 'right'}` : '', c.y ? `${Math.abs(c.y)} cm ${c.y > 0 ? 'further' : 'nearer'}` : ''].filter(Boolean).join(', ') || 'Trained spot';
const NAMES = { 0: 'Handle straight', 45: 'Handle turned 45°', 90: 'Handle turned 90°' };
for (const phase of ['before', 'after']) {
  $(`#maps-${phase}`).innerHTML = D.TURNS.map((turn) => `<figure class="mini"><figcaption><span>${NAMES[turn]}</span><b>${pct(D.area(phase, turn))}</b></figcaption>
    <div class="mini__grid" role="img" aria-label="${phase === 'before' ? 'First test' : 'After the fix'}, ${NAMES[turn].toLowerCase()}: ${pct(D.area(phase, turn))} of the area works at least 8 times in 10." data-id="${phase}-${turn}">${D.squares(phase, turn).map((c) => `<i style="--m:${c.miss * 10}%;--r:${c.second * 10}%"></i>`).join('')}</div></figure>`).join('');
}
const show = (e) => {
  const cell = e.target.closest('.mini__grid i');
  if (!cell) { tip.hidden = true; return; }
  const grid = cell.parentElement, [phase, turn] = grid.dataset.id.split('-');
  const c = D.squares(phase, Number(turn))[[...grid.children].indexOf(cell)];
  tip.innerHTML = `<b>${where(c)}</b><br>${[c.first && `${c.first} first try`, c.second && `${c.second} second try`, c.miss && `${c.miss} missed`].filter(Boolean).join(', ')}`;
  tip.hidden = false;
  const b = cell.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.transform = `translate(${Math.min(innerWidth - w - 8, Math.max(8, b.left + b.width / 2 - w / 2))}px, ${b.top - h - 8 < 8 ? b.bottom + 8 : b.top - h - 8}px)`;
};
const maps = $('#maps');
if (!matchMedia('(hover: hover)').matches) $('#maps-how').textContent = 'Tap';
maps.addEventListener('pointermove', show);
maps.addEventListener('pointerdown', show);
maps.addEventListener('pointerleave', (e) => { if (e.pointerType !== 'touch') tip.hidden = true; }); // lifting a finger counts as leaving
addEventListener('scroll', () => { tip.hidden = true; }, { passive: true });

// ---- the same counts as a table, and as a file
const ok = (c) => c.first + c.second;
$('#counts').innerHTML = `<table class="grid-table"><thead><tr><th>Mug position</th>${['First test', 'After'].map((p) => D.TURNS.map((t) => `<th class="n">${p}, ${t}°</th>`).join('')).join('')}</tr></thead><tbody>${
  D.squares('before', 0).map((c, i) => `<tr><td>${where(c)}</td>${['before', 'after'].map((p) => D.TURNS.map((t) => `<td class="n">${ok(D.squares(p, t)[i])}</td>`).join('')).join('')}</tr>`).join('')}</tbody></table>`;
$('#csv').addEventListener('click', () => {
  const rows = ['policy,handle_deg,x_cm,y_cm,tries,first_try,second_try,missed'];
  for (const p of ['before', 'after']) for (const t of D.TURNS) for (const c of D.squares(p, t)) rows.push([p === 'before' ? 'old' : 'new', t, c.x, c.y, D.TRIES, c.first, c.second, c.miss].join(','));
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([`${rows.join('\n')}\n`], { type: 'text/csv' })); a.download = 'mug-to-shelf-sample.csv'; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});

// ---- causes
const WHY = {
  'Finger hit the handle': 'It always comes in with one finger left and one right. Turn the handle into that path and a finger lands on it.',
  'Finger landed on the rim': 'It follows a moved mug about three quarters of the way, then stops short and comes down on the edge.',
  'Closed beside the mug': 'The same habit, further out. The fingers close on nothing and the arm goes to the shelf empty.',
  'Pushed it over': 'It touched the mug early and kept going.',
};
const causes = D.causeCounts('before'), top = causes[0].n;
$('#reasons').innerHTML = causes.map((c) => `<div class="reason" style="--v:${(c.n / top) * 100}"><h3>${c.name}</h3><b>${num(c.n)}</b><i></i><p>${WHY[c.name]}</p></div>`).join('');

// ---- how far each thing can move
$('#holds').innerHTML = D.limits().map((l) => {
  const say = (v) => `${v}${l.unit}${v === l.tested ? ' or more' : ''}`;
  return `<div class="hold"><h3>${l.name}</h3><small>tested to ${l.tested}${l.unit}</small><div class="hold__track">
    <div style="--v:${(l.before / l.tested) * 100}"><i></i><span>${say(l.before)}</span></div><div style="--v:${(l.after / l.tested) * 100}"><i></i><span>${say(l.after)}</span></div></div></div>`;
}).join('');

// ---- recoveries
$('#recorded').innerHTML = D.RECORDED.map((r) => `<tr><td>${r.start}</td><td class="n">${num(r.recorded)}</td><td class="n">${num(r.kept)}</td><td class="n opt">${num(r.kept * D.VARIATIONS)}</td></tr>`).join('');
$('#recorded-sum').innerHTML = `<th scope="row">Total</th><td class="n">${num(recorded)}</td><td class="n">${num(kept)}</td><td class="n opt">${num(kept * D.VARIATIONS)}</td>`;

// ---- re-test
const bar = (name, n, first, second) => {
  const k = first + second, [lo, hi] = D.wilson(k, n), seg = (v, c) => (v ? `<span class="${c}" style="--v:${(v / n) * 100}">${pct(v / n)}</span>` : '');
  return `<div class="bar"><span><b>${name}</b>, ${num(n)} tries</span><span>${pct(k / n)} worked, ${Math.round(lo * 100)} to ${pct(hi)}</span><div class="bar__track">${seg(first, 'is-first')}${seg(second, 'is-second')}${seg(n - k, 'is-miss')}</div></div>`;
};
$('#bars').innerHTML = bar('Old policy, first test', before.tries, before.first, before.second)
  + bar('Old policy, blind', D.AGAIN.tries, D.AGAIN.ok, 0)
  + bar('New policy, blind', after.tries, after.first, after.second);
