// Pictures taken from the running site: the stand-ins for browsers without WebGL, the link
// preview, and the icons. Needs Playwright and a local server.
//
//   python3 -m http.server 8765        (in the site folder)
//   node stills.cjs http://localhost:8765/ out_dir [poster og fit icons]
const { chromium } = require('playwright');
const [,, url, out, ...only] = process.argv;

(async () => {
  const browser = await chromium.launch();
  const settle = (p, s) => p.evaluate(async (s) => {
    await document.fonts.ready;
    document.querySelector('input[name="hero-mode"][value="recover"]').click();
    const { sim } = document.querySelector('.hero');
    sim.setPaused(true); sim.skip(s);
  }, s);

  const poster = async () => {
    const p = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    await p.goto(url);
    await p.addStyleTag({ content: 'html,body,.hero__stage{background:transparent!important}.top,.skip,.strip,main>*:not(.hero),.foot{display:none!important}.hero{min-height:1000px;height:1000px}.hero__text{visibility:hidden}.hero__canvas{-webkit-mask-image:none!important;mask-image:none!important}' });
    await p.waitForSelector('.hero--live'); await p.waitForTimeout(600); await settle(p, 4.6);
    await p.locator('.hero__stage').screenshot({ path: `${out}/poster.png`, omitBackground: true });
  };
  const og = async () => {
    const p = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 2 });
    await p.goto(url);
    await p.addStyleTag({ content: '.skip,.strip,.nav,.menu,.top__cta,.hero__text .lead,.actions,main>*:not(.hero),.foot{display:none!important}.hero{min-height:630px;height:630px}.top{background:none!important;height:112px!important;padding-inline:56px!important}.logo{transform:scale(1.35);transform-origin:0 50%}.hero__stage{padding:96px 56px 0!important}.hero h1{font-size:98px!important}' });
    await p.waitForSelector('.hero--live'); await p.waitForTimeout(600); await settle(p, 4.72);
    await p.screenshot({ path: `${out}/og.png` });
  };
  const fit = async () => {
    const p = await browser.newPage({ viewport: { width: 1000, height: 900 }, deviceScaleFactor: 1.8 });
    await p.goto(url); await p.locator('#viewer').scrollIntoViewIfNeeded(); await p.waitForSelector('#trace-rows .trace');
    await p.evaluate(() => { const s = document.querySelector('#viewer-scrub'); s.value = 6.5; s.dispatchEvent(new Event('input')); });
    await p.addStyleTag({ content: '.viewer__tag,.viewer__pick,.top{display:none!important}' });
    await p.waitForTimeout(300);
    await p.locator('.viewer__stage').screenshot({ path: `${out}/fit.png` });
  };
  const icons = async () => {
    const mark = '<svg viewBox="0 0 64 64" width="100%"><path fill="#14161B" d="M26 3h12v8.5L56.5 21a5 5 0 0 1 2.5 4.3V46a2 2 0 0 1-2 2h-7a2 2 0 0 1-2-2V28.5L32 20 16 28.5V46a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V25.3A5 5 0 0 1 7.5 21L26 11.5z"/><rect x="19.4" y="33.5" width="25.2" height="25.2" rx="2.5" fill="#FF4A1C" transform="rotate(14 32 46)"/></svg>';
    for (const [name, size, pad] of [['touch-icon', 180, 30], ['icon-48', 48, 1]]) {
      const p = await browser.newPage({ viewport: { width: size, height: size } });
      await p.setContent(`<body style="margin:0;background:${pad > 9 ? '#E6E7E4' : 'transparent'};padding:${pad}px;box-sizing:border-box">${mark}`);
      await p.screenshot({ path: `${out}/${name}.png`, omitBackground: true });
    }
  };
  const jobs = { icons, fit, poster, og };
  await Promise.all((only.length ? only : Object.keys(jobs)).map((n) => jobs[n]()));
  await browser.close();
})();
