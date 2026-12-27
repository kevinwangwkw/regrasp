// The failure map: 99 mug positions, ten tries each. Each square fills from the bottom with
// the share of tries that missed (red) or worked on the second attempt (blue).
import { XS, YS, TRIES, squares, area, causes } from './sample.js';

const $ = (s) => document.querySelector(s);
const REST = `Each square is ten tries with the mug in that spot. ${matchMedia('(hover: hover)').matches ? 'Point at' : 'Tap'} one.`;
const PITCH = 100, CM = PITCH / 3;             // drawing units per square, per centimetre
const at = (x, y) => [(x + 15) * CM + PITCH / 2, (12 - y) * CM + PITCH / 2];
const LAND = 0.78;                              // how far the first test's policy follows a moved mug

export function mount({ reduced }) {
  const plot = $('#map-plot');
  plot.innerHTML = `
    <p class="map__edge">12 cm further away</p>
    <div class="map__field">
      <div class="map__grid" tabindex="0" role="group" aria-label="Map of 99 mug positions. Use the arrow keys to read each one."></div>
      <svg class="map__over" viewBox="0 0 1100 900" aria-hidden="true">
        <path class="map__tape" d="M514 414l72 72M586 414l-72 72"/>
        <g class="map__mug"><g class="map__turn"><path d="M-22 170v52a22 22 0 0 0 44 0v-52" /></g><circle r="180"/><circle r="164"/></g>
        <g class="map__jaws"><rect x="-303" y="-68" width="57" height="136" rx="12"/><rect x="246" y="-68" width="57" height="136" rx="12"/></g>
      </svg>
    </div>
    <p class="map__edge map__edge--low"><span>15 cm left</span><span>Robot on this side</span><span>15 cm right</span></p>`;
  const grid = plot.querySelector('.map__grid'), over = plot.querySelector('.map__over');
  const mug = over.querySelector('.map__mug'), turnG = over.querySelector('.map__turn'), jaws = over.querySelector('.map__jaws');
  const read = $('#map-read'), score = $('#map-score b'), why = $('#map-causes');
  const cells = [];
  YS.forEach((y, j) => XS.forEach((x, i) => {
    const c = document.createElement('i');
    c.style.setProperty('--d', reduced ? '0s' : `${(Math.hypot(i - 5, j - 4) * 0.045).toFixed(3)}s`);
    grid.append(c); cells.push(c);
  }));

  let phase = 'before', turn = 0, pick = null;
  const where = (c) => {
    const a = [];
    if (c.x) a.push(`${Math.abs(c.x)} cm ${c.x < 0 ? 'left' : 'right'}`);
    if (c.y) a.push(`${Math.abs(c.y)} cm ${c.y > 0 ? 'further' : 'nearer'}`);
    return a.length ? `Mug ${a.join(' and ')}` : 'Mug on the trained spot';
  };
  function show() {
    const c = pick ?? { x: 0, y: 0 };
    const [mx, my] = at(c.x, c.y);
    const k = phase === 'before' ? LAND : 1;
    const [jx, jy] = at(c.x * k, c.y * k);
    mug.style.transform = `translate(${mx}px, ${my}px)`;
    turnG.style.transform = `rotate(${-turn}deg)`;
    jaws.style.transform = `translate(${jx}px, ${jy}px) rotate(${phase === 'after' ? -turn : 0}deg)`;
    if (!pick) { read.textContent = REST; return; }
    const parts = [c.first && `${c.first} worked first try`, c.second && `${c.second} worked on the second`, c.miss && `${c.miss} missed`].filter(Boolean);
    read.innerHTML = `<b>${where(c)}.</b> Of ${TRIES} tries, ${parts.join(', ')}.`;
  }
  function paint() {
    const data = squares(phase, turn);
    data.forEach((c, i) => { cells[i].style.setProperty('--m', `${c.miss * 10}%`); cells[i].style.setProperty('--r', `${c.second * 10}%`); });
    if (pick) pick = data[pick.j * XS.length + pick.i];
    score.textContent = `${Math.round(area(phase, turn) * 100)}%`;
    const missed = data.reduce((n, c) => n + c.miss, 0);
    why.innerHTML = `<h4>Why it missed, across ${missed} misses</h4>` + causes(phase, turn).map((c) => `<div style="--v:${c.share}"><span>${c.name}</span><b>${c.share}%</b><i></i></div>`).join('');
    show();
  }

  const choose = (i, j) => { pick = squares(phase, turn)[j * XS.length + i]; show(); };
  const point = (e) => {
    const r = grid.getBoundingClientRect();
    choose(Math.min(10, Math.max(0, Math.floor(((e.clientX - r.left) / r.width) * 11))), Math.min(8, Math.max(0, Math.floor(((e.clientY - r.top) / r.height) * 9))));
  };
  grid.addEventListener('pointermove', point);
  grid.addEventListener('pointerdown', point);
  grid.addEventListener('pointerleave', (e) => { if (e.pointerType === 'touch') return; pick = null; show(); });
  grid.addEventListener('blur', () => { pick = null; show(); });
  grid.addEventListener('keydown', (e) => {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (!step) return;
    e.preventDefault();
    const p = pick ?? { i: 5, j: 4 };
    choose(Math.min(10, Math.max(0, p.i + (pick ? step[0] : 0))), Math.min(8, Math.max(0, p.j + (pick ? step[1] : 0))));
  });
  document.querySelectorAll('input[name="map-phase"]').forEach((r) => r.addEventListener('change', () => { phase = r.value; paint(); }));
  document.querySelectorAll('input[name="map-turn"]').forEach((r) => r.addEventListener('change', () => { turn = Number(r.value); paint(); }));
  paint();
}
