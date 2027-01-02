// node screenshots.js <base url> <cookie header> <out dir> <path>...
// Uses the Playwright that the CI runner or dev machine already has (require('playwright')).
const { chromium } = require('playwright');
const [base, cookie, out, ...pages] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const host = new URL(base).hostname;
  await context.addCookies(cookie.split('; ').map(c => {
    const i = c.indexOf('=');
    return { name: c.slice(0, i), value: c.slice(i + 1), domain: host, path: '/' };
  }));
  const page = await context.newPage();
  for (const p of pages) {
    await page.goto(base + p, { waitUntil: 'networkidle' });
    await page.screenshot({ path: `${out}/${p.replace(/^\//, '').replace(/\//g, '-')}.png`, fullPage: true });
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
