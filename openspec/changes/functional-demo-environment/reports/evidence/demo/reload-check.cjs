// Detects an involuntary page reload on the demo (change functional-demo-environment).
// Usage:  DEMO_PASSWORD=... node reload-check.cjs <path to playwright-core/index.js> <base url> <seconds> [email]
// Without an email the login page is only watched. With one, it signs in with that SYNTHETIC account, keeps a marker in the page
// memory (the session lives only there) and navigates by clicking internal links. It never signs out and never writes elsewhere.
// Result: prints the event log; exit code 0 = the document loaded once and the marker survived, 1 = a reload or a lost session.
const { chromium } = require(process.argv[2]);
const [, , , base, seconds, email] = process.argv;
const t0 = Date.now();
const log = [];
const L = (k, v) => log.push(`${((Date.now() - t0) / 1000).toFixed(1).padStart(6)}s ${k} ${v}`);
const rel = (u) => u.replace(base, '');
(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await (await browser.newContext({ baseURL: base })).newPage(); // fresh profile: no state shared with anyone
  let loads = 0;
  page.on('load', () => { loads += 1; L('LOAD', rel(page.url())); });
  page.on('websocket', (ws) => { L('WS-OPEN', ''); ws.on('close', () => L('WS-CLOSE', '')); });
  page.on('console', (m) => { if (/\[vite\] (server connection lost|connected)/.test(m.text())) L('CONSOLE', m.text().slice(0, 80)); });
  await page.goto('/login');
  let lost = false;
  if (email) {
    await page.fill('input[type=email]', email);
    await page.fill('input[type=password]', process.env.DEMO_PASSWORD || '');
    await page.click('button[type=submit]');
    await page.waitForURL((u) => !u.pathname.startsWith('/login'), { timeout: 15000 });
    await page.evaluate(() => { window.__marker = 'alive'; });
    L('LOGGED-IN', rel(page.url()));
  }
  const end = Date.now() + Number(seconds) * 1000;
  let i = 0;
  while (Date.now() < end) {
    if (email) {
      const links = await page.$$eval('a[href^="/"]:not([target])', (as) => [...new Set(as.map((a) => a.getAttribute('href')))].filter((h) => !/privacy/.test(h)));
      if (links.length) { const h = links[i++ % links.length]; await page.click(`a[href="${h}"]`, { timeout: 5000 }).catch(() => L('CLICKFAIL', h)); L('CLICK', h); }
      const marker = await page.evaluate(() => window.__marker).catch(() => 'ERR');
      if (marker !== 'alive' || page.url().includes('/login')) { lost = true; L('SESSION-LOST', `marker=${marker} url=${rel(page.url())}`); break; }
    }
    await page.waitForTimeout(3000);
  }
  const verdict = lost || loads > 1 ? 'FAIL' : 'PASS';
  L('RESULT', `${verdict}: document loads=${loads} (1 expected), session lost=${lost}, watched ${seconds}s`);
  console.log(log.join('\n'));
  await browser.close();
  process.exit(verdict === 'PASS' ? 0 : 1);
})().catch((e) => { console.log(log.join('\n')); console.log('SCRIPT-ERROR', String(e).slice(0, 300)); process.exit(2); });
