// The variation wall. Captions come from variants.json, written by studio/variants.py as it renders.
export async function mount({ here }) {
  const root = document.querySelector('#sheet');
  const frames = await (await fetch(`${here}assets/img/sheet/variants.json`)).json();
  const kinds = [['all', 'Show all'], ['light', 'Light'], ['surface', 'Surface'], ['object', 'Mug'], ['position', 'Position'], ['clutter', 'Clutter'], ['camera', 'Camera'], ['everything', 'Everything at once']];
  const rest = matchMedia('(hover: hover)').matches ? 'Point at a frame to see what changed.' : 'Tap a frame to see what changed.';
  root.innerHTML = `<div class="wrap"><div class="sheet__pick" role="group" aria-label="Show one kind of change">${kinds.map(([k, n], i) => `<button type="button" data-k="${k}" aria-pressed="${!i}">${n}</button>`).join('')}</div></div>`
    + `<div class="sheet__wall">${frames.map((f) => `<button type="button" data-row="${f.row}" class="${f.n ? '' : 'is-first'}" aria-label="${f.label}"><img src="${here}assets/img/sheet/v${String(f.n).padStart(2, '0')}.webp" width="640" height="480" alt="" loading="lazy" decoding="async"></button>`).join('')}</div>`
    + `<p class="wrap sheet__say" aria-live="polite">${rest}</p>`;
  const wall = root.querySelector('.sheet__wall'), say = root.querySelector('.sheet__say'), tiles = [...wall.children];

  // enlarge towards the middle at the edges, so nothing leaves the screen
  const edges = () => {
    const cols = getComputedStyle(wall).gridTemplateColumns.split(' ').length, rows = Math.ceil(tiles.length / cols);
    tiles.forEach((t, i) => { const c = i % cols, r = Math.floor(i / cols); t.classList.toggle('is-l', c === 0); t.classList.toggle('is-r', c === cols - 1); t.classList.toggle('is-t', r === 0); t.classList.toggle('is-b', r === rows - 1); });
  };
  new ResizeObserver(edges).observe(wall);

  const tell = (t) => { tiles.forEach((x) => x.classList.toggle('is-on', x === t)); say.textContent = t ? t.getAttribute('aria-label') : rest; };
  tiles.forEach((t) => { t.addEventListener('pointerenter', (e) => { if (e.pointerType !== 'touch') tell(t); }); t.addEventListener('focus', () => tell(t)); t.addEventListener('click', () => tell(t)); });
  wall.addEventListener('pointerleave', (e) => { if (e.pointerType !== 'touch') tell(null); });
  root.querySelector('.sheet__pick').addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    root.querySelectorAll('.sheet__pick button').forEach((x) => x.setAttribute('aria-pressed', x === b));
    tiles.forEach((t) => t.classList.toggle('is-dim', b.dataset.k !== 'all' && t.dataset.row !== b.dataset.k && t.dataset.row !== 'recorded'));
  });
}
