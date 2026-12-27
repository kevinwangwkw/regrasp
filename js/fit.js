// Controls and joint traces around the retargeting viewer.
import { createViewer, DURATION, EVENTS, ROBOTS } from './viewer.js';

const $ = (s) => document.querySelector(s);
const deg = (v) => { const r = Math.round(v); return `${r < 0 ? '−' : ''}${Math.abs(r)}°`; };

export async function mount({ reduced, here, gl }) {
  const canvas = $('#viewer-canvas'), note = $('#fit-note'), rows = $('#trace-rows'), events = $('#trace-events');
  const play = $('#viewer-play'), scrub = $('#viewer-scrub');
  const fallback = () => {
    const img = new Image();
    img.src = `${here}assets/img/fit.webp`; img.alt = canvas.getAttribute('aria-label'); img.className = 'viewer__still';
    canvas.replaceWith(img);
    $('#traces').hidden = true; $('.viewer__pick').hidden = true;
    note.textContent = 'This picture is interactive in browsers with WebGL 2.';
  };
  if (!gl) return fallback();

  let live = [], view;
  const paintTime = (t, angles, grip) => {
    rows.style.setProperty('--now', t / DURATION);
    scrub.value = t;
    live.forEach((b, i) => { b.textContent = i < live.length - 1 ? deg(angles[i]) : `${(grip * 100).toFixed(1)} cm`; });
  };
  try { view = await createViewer({ canvas, base: `${here}assets/models/`, reduced, onTime: paintTime }); } catch (err) { console.warn('Viewer unavailable:', err); return fallback(); }

  events.innerHTML = EVENTS.map((e) => `<button type="button" class="${e.kind ? `is-${e.kind}` : ''}" style="--t:${e.t / DURATION}" data-t="${e.t}">${e.name}</button>`).join('');
  events.addEventListener('click', (e) => { const t = e.target.dataset?.t; if (t) view.seek(Math.max(0, t - 0.35)); });

  function draw(name) {
    const spec = ROBOTS[name], tr = view.trace(name);
    const line = (s, floor) => {
      let lo = Math.min(...s), hi = Math.max(...s);
      if (hi - lo < floor) { const m = (hi + lo) / 2; lo = m - floor / 2; hi = m + floor / 2; }
      return s.map((v, i) => `${i ? 'L' : 'M'}${((i / (s.length - 1)) * 100).toFixed(2)} ${(88 - ((v - lo) / (hi - lo)) * 76).toFixed(1)}`).join('');
    };
    const row = (label, d) => `<div class="trace"><span>${label}</span><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="${d}"/></svg><b></b></div>`;
    rows.innerHTML = `<div class="traces__zones"><i style="--a:${2.66 / DURATION};--b:${3.62 / DURATION}"></i><i class="is-hold" style="--a:${4.25 / DURATION};--b:${5.05 / DURATION}"></i></div>`
      + tr.series.map((s, i) => row(spec.joints[i], line(s, 12))).join('') + row('Gripper', line(tr.grip, 0.02))
      + '<div class="traces__zones"><div class="traces__head-line"></div></div>';
    live = [...rows.querySelectorAll('b')];
    note.innerHTML = `Joint angles for the ${name === 'pair' ? 'right arm' : 'arm doing the work'}, solved live in your browser from the recorded hand path. `
      + `Fastest joint: <b>${tr.fastest.toLowerCase()}</b>, at ${Math.round(tr.speed * 100)}% of its speed limit. ${tr.inside ? 'Every joint stays in range.' : 'One joint leaves its range, so this episode would be cut.'}`;
  }
  draw('humanoid');
  view.seek(view.time);
  document.querySelectorAll('input[name="robot"]').forEach((r) => r.addEventListener('change', () => { draw(r.value); view.setRobot(r.value); }));

  const set = (on) => { view.play(on); play.classList.toggle('is-paused', !on); play.setAttribute('aria-label', on ? 'Pause the recording' : 'Play the recording'); };
  set(!reduced);
  play.addEventListener('click', () => set(!view.playing));
  scrub.addEventListener('input', () => { const t = Number(scrub.value); if (view.playing) set(false); view.seek(t); });
}
