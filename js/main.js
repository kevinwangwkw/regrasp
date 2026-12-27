// Page wiring: top bar, hero controls, and loading each interactive piece as it comes near.
import { CONTACT_EMAIL } from './config.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const here = new URL('../', import.meta.url).href;

export const fillRange = (el) => el.style.setProperty('--p', `${((el.value - el.min) / (el.max - el.min)) * 100}%`);
$$('input[type="range"]').forEach((el) => { fillRange(el); el.addEventListener('input', () => fillRange(el)); });

// ---- footer
if (CONTACT_EMAIL) $$('[data-mail]').forEach((a) => { a.href = `mailto:${CONTACT_EMAIL}`; a.hidden = false; });
$$('[data-year]').forEach((el) => { el.textContent = new Date().getFullYear(); });

// ---- top bar: hides on the way down, returns on the way up
const bar = $('#top-bar');
if (bar) {
  let last = scrollY;
  const paint = () => {
    const y = scrollY;
    bar.classList.toggle('top--solid', y > 24);
    if (Math.abs(y - last) > 6) { bar.classList.toggle('top--away', y > last && y > 240 && !bar.classList.contains('top--open')); last = y; }
  };
  addEventListener('scroll', paint, { passive: true });
  paint();
  const btn = $('.menu', bar);
  const open = (on) => { // covers the screen on phones and tablets, so the page behind stays put
    bar.classList.toggle('top--open', on); btn.setAttribute('aria-expanded', on); $('.menu__label', btn).textContent = on ? 'Close' : 'Menu';
    document.documentElement.style.overflow = on ? 'hidden' : '';
  };
  btn.addEventListener('click', () => open(btn.getAttribute('aria-expanded') !== 'true'));
  $$('.nav a', bar).forEach((a) => a.addEventListener('click', () => open(false)));
  bar.addEventListener('focusout', (e) => { if (e.relatedTarget && !bar.contains(e.relatedTarget)) open(false); });
  matchMedia('(min-width: 1001px)').addEventListener('change', () => open(false));
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && bar.classList.contains('top--open')) { open(false); btn.focus(); } });
}

// ---- things that settle once they are on screen
const seen = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); seen.unobserve(e.target); } }), { rootMargin: '0px 0px -22% 0px' });
$$('.proofs, [data-step], .in-view').forEach((el) => seen.observe(el.matches('[data-step]') ? ($('h3', el)?.parentElement ?? el) : el));

// ---- the light interactive pieces load straight away, so the page keeps one height and links land
// where they should. The two 3D scenes are heavy: each waits until its section is close.
const mount = (sel, load) => ($(sel) ? load().catch((err) => console.warn(`${sel} unavailable:`, err)) : null);
const near = (sel, load) => {
  const el = $(sel);
  if (!el) return;
  const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { io.disconnect(); mount(sel, load); } }, { rootMargin: '900px 0px' });
  io.observe(el);
};
const hasGL = () => { try { const c = document.createElement('canvas'); return !!c.getContext('webgl2'); } catch { return false; } };

const settled = Promise.all([
  mount('#map', () => import('./map.js').then((m) => m.mount({ reduced }))),
  mount('#sheet', () => import('./sheet.js').then((m) => m.mount({ here }))),
  mount('#trial', () => import('./trial.js').then((m) => m.mount({ fillRange }))),
  mount('#brief', () => import('./brief.js').then((m) => m.mount())),
]);
near('#viewer', () => import('./fit.js').then((m) => m.mount({ reduced, here, gl: hasGL() })));

// Arrived with a #link? The pieces above it have just grown, so go to it again, unless the visitor
// has moved. Links only scroll smoothly after that.
let moved = false;
for (const e of ['wheel', 'touchmove', 'keydown', 'pointerdown']) addEventListener(e, () => { moved = true; }, { once: true, passive: true });
const go = () => { if (!moved && location.hash.length > 1) document.getElementById(location.hash.slice(1))?.scrollIntoView({ behavior: 'instant' }); };
settled.then(() => { go(); return document.fonts?.ready; }).then(() => { go(); document.documentElement.classList.add('settled'); });

const cmp = $('#compare');
if (cmp) {
  const input = $('input', cmp);
  const set = () => cmp.style.setProperty('--at', `${input.value}%`);
  input.addEventListener('input', set);
  set();
}

// ---- hero
const hero = $('.hero');
near('.hero', startHero);

async function startHero() {
  const canvas = $('#hero-canvas'), text = $('#hero-text'), strip = $('#hero-strip'), tip = $('#hero-tip');
  const fallback = () => { hero.classList.add('hero--poster'); strip.hidden = true; };
  if (!hasGL()) return fallback();
  const spread = $('#hero-spread'), cm = $('#hero-cm'), pause = $('#hero-pause'), ok = $('#hero-ok'), total = $('#hero-total');
  const words = { idle: 'works first try', second: 'works on the second try', miss: 'misses' };
  let sim;
  try {
    const { createHero } = await import('./hero.js');
    sim = await createHero({
      canvas, reduced, modelUrl: `${here}assets/models/arm.bin`,
      avoid: () => {
        const c = canvas.getBoundingClientRect(), t = text.getBoundingClientRect();
        const narrow = c.width < 820;
        return [
          { left: narrow ? c.left - 400 : t.left - 300, right: narrow ? c.right + 400 : t.right, top: t.top, bottom: narrow ? t.bottom : c.bottom + 400 },
          { left: c.left - 400, right: c.right + 400, top: c.top - 300, bottom: c.top + 78 },
        ];
      },
      onCount: (n) => { ok.textContent = n.ok; total.textContent = n.total; },
      onHover: (h) => {
        tip.hidden = !h;
        if (!h) return;
        tip.textContent = `${h.cm.toFixed(1)} cm off, ${words[h.state]}`;
        const w = tip.offsetWidth, max = canvas.clientWidth - w - 10;
        tip.style.transform = `translate(${Math.min(max, Math.max(10, h.x - w / 2))}px, ${h.y + 6}px)`;
      },
      onReady: () => hero.classList.add('hero--live'),
    });
  } catch (err) { console.warn('Hero simulation unavailable:', err); return fallback(); }

  hero.sim = sim; // studio/stills.cjs uses this

  const setPaused = (p) => { sim.setPaused(p); pause.classList.toggle('is-paused', p); pause.setAttribute('aria-label', p ? 'Play the simulation' : 'Pause the simulation'); };
  setPaused(reduced);
  pause.addEventListener('click', () => setPaused(!sim.paused));

  // Show what recovery data does once, unless the visitor gets there first.
  let auto = reduced ? 0 : setTimeout(() => { const r = $('input[name="hero-mode"][value="recover"]'); r.checked = true; sim.setMode('recover'); }, 8500);
  const mine = () => { clearTimeout(auto); auto = 0; };
  canvas.addEventListener('pointerdown', mine);
  const label = () => { cm.textContent = `${Number(spread.value)} cm`; };
  spread.addEventListener('input', () => { mine(); label(); sim.setSpread(spread.value / 100, false); });
  spread.addEventListener('change', () => sim.setSpread(spread.value / 100, true));
  $$('input[name="hero-mode"]').forEach((r) => r.addEventListener('change', () => { mine(); sim.setMode(r.value); }));
  document.fonts?.ready.then(() => sim.relayout());
}
