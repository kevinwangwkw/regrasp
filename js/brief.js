// Turns a few choices into a first-draft test plan. Runs entirely in the page.
import { CONTACT_EMAIL } from './config.js';

const $ = (s) => document.querySelector(s);
const VARY = {
  position: { name: 'Where things are', spots: 99, how: '99 spots, 3 cm apart' },
  object: { name: 'The objects', steps: 8, how: '8 sizes, shapes and finishes' },
  light: { name: 'Light', steps: 5, how: '5 set-ups, from bright noon to one lamp' },
  clutter: { name: 'Clutter', steps: 5, how: '0 to 10 extra objects in the way' },
  camera: { name: 'Camera position', steps: 6, how: 'shifted up to 5 cm and 10°' },
  people: { name: 'People', steps: 4, how: 'someone moves the object mid-task' },
};
const ROOM = {
  'puts dishes away': 'Kitchen', 'folds laundry': 'Laundry', 'tidies a room': 'Living room', 'picks and packs orders': 'Stockroom', 'opens doors and drawers': 'Kitchen and living room',
};
const RECOVER = {
  'puts dishes away': 'plates that slip, mugs with the handle the wrong way round, a rack that’s already full',
  'folds laundry': 'corners that get dropped, sleeves folded under, two items picked up as one',
  'tidies a room': 'toys that roll away, soft things gripped too low, a lid that won’t close',
  'picks and packs orders': 'items that topple, boxes that shift, a bad suction or grip on glossy film',
  'opens doors and drawers': 'a hand that slips off the handle, a door that swings back, a drawer that sticks halfway',
};

export function mount() {
  const form = $('#brief-form'), out = $('#brief-out'), other = $('#b-other'), note = $('#brief-note'), mail = $('#brief-mail');
  if (!CONTACT_EMAIL) note.textContent = 'Nothing you pick here leaves your browser.';
  const quiet = note.textContent;
  let text = '', name = '';
  function build() {
    const f = new FormData(form);
    const robot = f.get('b-robot'), own = other.value.trim().replace(/\s+/g, ' '), task = own || f.get('b-task');
    const vary = f.getAll('b-vary').map((k) => VARY[k]);
    // the same plan as the sample report: ten tries at every spot on the map, 50 for anything else we change
    const spots = vary.reduce((n, v) => n + (v.spots ?? 0), 0), steps = vary.reduce((n, v) => n + (v.steps ?? 0), 0);
    const tries = (spots * 10 + steps * 50).toLocaleString('en-US'), split = [spots && 'ten at each spot', steps && `50 for ${spots ? 'every other' : 'each'} change`].filter(Boolean).join(' and ');
    const title = `${/^[aeiou]/i.test(robot) ? 'An' : 'A'} ${robot} that ${task}`;
    const rows = [
      ['Start with', 'A failure map'],
      ['Room', own ? 'Built to match photos you send' : ROOM[task]],
      ['We’d change', vary.length ? vary.map((v) => `${v.name.toLowerCase()} (${v.how})`).join('; ') : 'Nothing yet. Pick at least one thing that changes.'],
      ['Tries', vary.length ? `About ${tries}: ${split}` : 'None yet'],
      ['Likely recoveries', own ? 'Set by what the first test finds' : RECOVER[task]],
      ['We need', 'Robot description file, camera positions, and an address we can call your policy at'],
    ];
    for (const r of rows) r[1] = r[1][0].toUpperCase() + r[1].slice(1);
    out.replaceChildren();
    const h = document.createElement('h3'); h.textContent = title; out.append(h);
    const dl = document.createElement('dl');
    for (const [k, v] of rows) { const d = document.createElement('div'), a = document.createElement('dt'), b = document.createElement('dd'); a.textContent = k; b.textContent = v; d.append(a, b); dl.append(d); }
    out.append(dl);
    text = `# ${title}\n\n${rows.map(([k, v]) => `**${k}:** ${v}`).join('\n\n')}\n\nDrafted with the Regrasp brief builder.${CONTACT_EMAIL ? ` Send it to ${CONTACT_EMAIL}.` : ''}\n`;
    name = `brief-${task.toLowerCase().replace(/[^a-z0-9]+/g, '-').slice(0, 40).replace(/^-|-$/g, '')}.md`;
    if (!CONTACT_EMAIL) return;
    // the email reads as the visitor's own, with room for what we'd ask next
    const what = title[0].toLowerCase() + title.slice(1);
    const letter = [
      'Hi Regrasp,',
      `We’d like to test ${what}.`,
      [`Room: ${own ? 'we can send photos' : ROOM[task].toLowerCase()}`, ...(vary.length ? [`What changes: ${vary.map((v) => v.name.toLowerCase()).join(', ')}`, `Tries: about ${tries}`] : [])].join('\n'),
      'Company:\nRobot make and model:\nWhen we’d like to start:',
    ].join('\n\n');
    mail.href = `mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent(`Brief: ${what}`)}&body=${encodeURIComponent(`${letter}\n`.replaceAll('\n', '\r\n'))}`;
    mail.hidden = false;
  }
  const tell = (t) => { note.textContent = t; clearTimeout(tell.t); tell.t = setTimeout(() => { note.textContent = quiet; }, 3500); };
  form.addEventListener('input', (e) => { if (e.target.name === 'b-task') other.value = ''; build(); });
  form.addEventListener('submit', (e) => e.preventDefault());
  $('#brief-copy').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(text); tell('Copied. Paste it into an email or a ticket.'); } catch { tell('Your browser blocked copying. Use Download instead.'); }
  });
  $('#brief-save').addEventListener('click', () => {
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: 'text/markdown' })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    tell(`Saved as ${name}.`);
  });
  mail.addEventListener('click', () => { clearTimeout(tell.t); note.textContent = `Opening your email app. If nothing opens, copy the brief and send it to ${CONTACT_EMAIL}.`; });
  build();
}
