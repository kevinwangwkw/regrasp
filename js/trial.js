// How many tries until 60% against 80% means something? The statistics are worked out live.
import { wilson, pvalue } from './sample.js';

const $ = (s) => document.querySelector(s);
const OLD = 0.6, NEW = 0.8;

export function mount({ fillRange }) {
  const input = $('#trial-n'), out = $('#trial-out'), say = $('#trial-say'), plot = $('#trial-plot');
  const pct = (v) => `${Math.round(v * 100)}%`;
  let px = (p) => p, wide = 0;

  // Drawn at the panel's real width, so the lettering never shrinks with it.
  function build() {
    const w = Math.round(plot.clientWidth), small = w < 520;
    if (!w || w === wide) return;
    wide = w;
    const x0 = small ? 10 : 112, x1 = w - 22, y1 = small ? 78 : 66, y2 = small ? 168 : 134, floor = small ? 196 : 168;
    px = (p) => x0 + (x1 - x0) * p;
    const row = (id, y, name, fill) => `
      <text x="0" y="${small ? y - 44 : y + 6}" font-weight="${small ? 600 : 400}">${name}</text>
      <g id="${id}"><rect y="${y - 9}" height="18" rx="4" fill="${fill}" fill-opacity=".24"/><circle cy="${y}" r="9" fill="${fill}" stroke="#F6F7F4" stroke-width="2.5"/>
      <text class="lo" y="${y - 19}" text-anchor="middle"/><text class="hi" y="${y - 19}" text-anchor="middle"/></g>`;
    plot.innerHTML = `<svg viewBox="0 0 ${w} ${floor + 36}" role="img" aria-labelledby="trial-say">
      ${[0, 25, 50, 75, 100].map((v) => `<path d="M${px(v / 100)} ${small ? 48 : 26}V${floor}" stroke="#14161B" stroke-opacity=".17"/><text x="${px(v / 100)}" y="${floor + 26}" text-anchor="middle" fill="#55585E">${v}%</text>`).join('')}
      ${row('t-old', y1, 'Old policy', '#14161B')}${row('t-new', y2, 'New policy', '#1F3DFF')}</svg>`;
    update();
  }
  const set = (id, k, n) => {
    const g = $(`#${id}`), [lo, hi] = wilson(k, n), bar = g.querySelector('rect'), a = g.querySelector('.lo'), b = g.querySelector('.hi');
    bar.setAttribute('x', px(lo)); bar.setAttribute('width', px(hi) - px(lo));
    g.querySelector('circle').setAttribute('cx', px(k / n));
    a.setAttribute('x', px(lo)); a.textContent = pct(lo); b.setAttribute('x', px(hi)); b.textContent = pct(hi);
    return [pct(lo), pct(hi)];
  };
  function update() {
    const n = Number(input.value);
    out.textContent = n;
    const a = set('t-old', OLD * n, n), b = set('t-new', NEW * n, n), p = pvalue(OLD * n, n, NEW * n, n);
    const range = `The old policy’s true score could be anywhere from ${a[0]} to ${a[1]}, and the new one’s from ${b[0]} to ${b[1]}.`;
    say.innerHTML = p > 0.1 ? `<b>With ${n} tries each, this could easily be luck.</b> ${range}`
      : p > 0.05 ? `<b>With ${n} tries each, you’re close to an answer.</b> ${range}`
        : p > 0.005 ? `<b>With ${n} tries each, luck is an unlikely explanation.</b> ${range}`
          : `<b>With ${n} tries each, the new policy is better.</b> ${range}`;
  }
  input.addEventListener('input', () => { fillRange(input); update(); });
  build();
  new ResizeObserver(build).observe(plot);
}
