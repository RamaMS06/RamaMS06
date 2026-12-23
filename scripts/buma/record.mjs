// Records the two BUMA design-system sites through CDP screencast: real transitions, 2x pixels.
// Both repos are internal, so they run locally (login off) and only the recording is published.
//
//   BUMA-UI Docs  Frontend.Web.Documentation.V2   VITE_AUTH_ENABLED=false vite --port 5180
//   Widgetbook    Frontend.Mobile.Widgetbook/apps/web, .env.local:
//                   VITE_AUTH_ENABLED=false
//                   VITE_PREVIEW_URL=https://buma-ui-widgetbook.web.app/preview/   (deployed Flutter web)
//                 vite --port 5181
//
// npm i playwright-core && node record.mjs <docs|widgetbook>
//   -> rec-<site>/<take>/<n>.jpg + frames.json + markers.json
// python ../happyclip/assemble.py rec-<site> <out>  -> one 30 fps clip per take + timeline.json,
// copied to media/<site>/ as take-*.mp4. build_showcase.py makes the scene from those.
import { chromium } from 'playwright-core';
import fs from 'node:fs';

const SITE = process.argv[2];
const BASE = { docs: 'http://127.0.0.1:5180', widgetbook: 'http://127.0.0.1:5181' }[SITE];
if (!BASE) throw new Error('usage: node record.mjs <docs|widgetbook>');
const OUT = `rec-${SITE}`;
fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT);

const CHROME = process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const browser = await chromium.launch({ executablePath: CHROME, headless: true });
const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 });
const page = await context.newPage();
const cdp = await context.newCDPSession(page);

const markers = [];
let take = null, frames = [], n = 0;
cdp.on('Page.screencastFrame', async ({ data, metadata, sessionId }) => {
  cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
  if (!take) return;
  const file = `${OUT}/${take}/${String(n++).padStart(5, '0')}.jpg`;
  fs.writeFileSync(file, Buffer.from(data, 'base64'));
  frames.push({ file, t: metadata.timestamp });
});

// A visible cursor, since headless pages draw none.
await context.addInitScript(() => {
  addEventListener('DOMContentLoaded', () => {
    const c = document.createElement('div');
    c.id = '__cur';
    c.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24"><path d="M4 2.5v17.2l4.6-4.4 2.9 6.6 2.9-1.3-2.9-6.5h6.4z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>';
    Object.assign(c.style, { position: 'fixed', left: '0', top: '0', zIndex: 2147483647, pointerEvents: 'none',
      transform: `translate(${window.__mx ?? 900}px,${window.__my ?? 650}px)`, transition: 'scale 120ms ease',
      filter: 'drop-shadow(0 1px 2px rgba(0,0,0,.5))' });
    document.documentElement.appendChild(c);
    addEventListener('mousemove', (e) => { c.style.transform = `translate(${e.clientX - 3}px,${e.clientY - 2}px)`; }, true);
    addEventListener('mousedown', () => { c.style.scale = '0.82'; }, true);
    addEventListener('mouseup', () => { c.style.scale = '1'; }, true);
  });
});

let mx = 900, my = 650;
async function moveTo(locator) {
  await locator.scrollIntoViewIfNeeded();
  const box = await locator.boundingBox();
  const x = box.x + box.width / 2, y = box.y + box.height / 2;
  await page.mouse.move(x, y, { steps: 28 });
  mx = x; my = y;
  await page.waitForTimeout(350);
}
async function click(locator) {
  await moveTo(locator);
  await page.mouse.down(); await page.waitForTimeout(90); await page.mouse.up();
}
async function scroll(dy, steps = 18) {
  for (let i = 0; i < steps; i++) { await page.mouse.wheel(0, dy / steps); await page.waitForTimeout(16); }
}
async function type(text) {
  for (const ch of text) { await page.keyboard.type(ch); await page.waitForTimeout(90); }
}
const mark = (label) => markers.push({ take, label, t: Date.now() / 1000 });

async function open(path) {
  await page.goto(BASE + path);
  await page.waitForLoadState('networkidle').catch(() => {});
  await page.waitForTimeout(1200);
  await page.mouse.move(mx, my);
}
async function start(name) {
  take = name; frames = []; n = 0;
  fs.mkdirSync(`${OUT}/${name}`);
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: 2560, maxHeight: 1600, everyNthFrame: 1 });
  await page.waitForTimeout(300);
}
async function stop() {
  await page.waitForTimeout(200);
  await cdp.send('Page.stopScreencast');
  fs.writeFileSync(`${OUT}/${take}/frames.json`, JSON.stringify({ frames, end: Date.now() / 1000 }));
  console.log(take, frames.length, 'frames');
  take = null;
}

if (SITE === 'docs') {
  const nav = (name) => page.locator('a.navbar__nav-link', { hasText: new RegExp(`^${name}$`) }).first();
  const sideItem = (name) => page.locator('.sidebar__nav-text', { hasText: new RegExp(`^${name}$`) }).first();

  // Take 1: home -> components -> Button guidelines -> Web tab
  await open('/');
  await start('t1');
  mark('home');
  await page.waitForTimeout(2400);
  await click(nav('Components'));
  mark('components');
  await page.waitForTimeout(1200);
  await scroll(320);
  await page.waitForTimeout(900);
  await click(sideItem('Button'));
  mark('button');
  await page.waitForTimeout(1300);
  await scroll(420);
  await page.waitForTimeout(1300);
  await scroll(-420);
  await page.waitForTimeout(400);
  await click(page.locator('.tabs-custom-nav--item', { hasText: 'Web' }).first());
  mark('platforms');
  await page.waitForTimeout(2400);
  await stop();

  // Take 2: tokens -> Bahasa Indonesia -> search
  await open('/components/button');
  await start('t2');
  await click(nav('Tokens'));
  mark('tokens');
  await page.waitForTimeout(1600);
  await click(sideItem('Color'));
  await page.waitForTimeout(2000);
  await click(page.locator('.locale-switcher').first());
  mark('i18n');
  await page.waitForTimeout(2400);
  await click(page.locator('.locale-switcher').first());   // back to English
  await page.waitForTimeout(500);
  await page.keyboard.press('Control+k');
  mark('search');
  await page.waitForTimeout(500);
  await type('button');
  await page.waitForTimeout(2600);
  await stop();
}

if (SITE === 'widgetbook') {
  // Warm the deployed Flutter preview so the takes show it, not its loader.
  await open('/components/atoms/uibutton/');
  await page.waitForTimeout(15000);
  await open('/components/organisms/uichartdonut/');
  await page.waitForTimeout(8000);

  // Take 1: components -> UIButton live preview -> landscape -> code
  await open('/components');
  await start('t1');
  mark('components');
  await page.waitForTimeout(1600);
  await scroll(360);
  await page.waitForTimeout(800);
  await scroll(-360);
  await page.waitForTimeout(300);
  await click(page.getByRole('link', { name: /^UIButton\b/ }).first());
  mark('preview');
  await page.waitForTimeout(4200);
  await click(page.getByRole('button', { name: /Landscape/ }).first());
  await page.waitForTimeout(1800);
  await click(page.getByRole('button', { name: /Portrait/ }).first());
  await page.waitForTimeout(1000);
  await click(page.getByText('Code', { exact: true }).first());
  mark('code');
  await page.waitForTimeout(2600);
  await stop();

  // Take 2: colour palette -> wireframe to code -> search -> donut
  // (light only: the deployed Flutter preview does not follow the site's dark theme)
  await open('/foundations/color');
  await start('t2');
  mark('color');
  await page.waitForTimeout(800);
  await scroll(520);
  await page.waitForTimeout(700);
  await moveTo(page.getByText('Primary 300', { exact: true }).first());
  await page.waitForTimeout(500);
  await click(page.getByText('Primary 300', { exact: true }).first());
  await page.waitForTimeout(1600);
  await click(page.locator('header').getByText('Wireframe', { exact: true }).first());
  mark('wireframe');
  await page.waitForTimeout(3000);
  await page.keyboard.press('Control+k');
  mark('search');
  await page.waitForTimeout(400);
  await type('chart');
  await page.waitForTimeout(1000);
  await page.keyboard.press('Enter');
  await page.waitForTimeout(4500);
  await stop();
}

fs.writeFileSync(`${OUT}/markers.json`, JSON.stringify(markers, null, 1));
console.log(JSON.stringify(markers.map((m) => `${m.take}:${m.label}`)));
await browser.close();
process.exit(0);
