// Records HappyClip Studio through CDP screencast: real transitions, 2x pixels.
// Output: rec/<take>/<n>.jpg + rec/<take>/frames.json (timestamps) + rec/markers.json.
//
// 1. Start the app's frontend (apps/desktop: vite on :1420) and launch the debug build with
//    WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9333, working folder = the
//    HappyClip repo, onboarding not finished (so the app opens on Welcome).
// 2. npm i playwright-core && node record.mjs
// 3. python assemble.py rec <out>  -> one 30 fps clip per take + timeline.json (scene marks),
//    copied to media/happyclip/ as take-*.mp4. build_showcase.py makes the walkthrough from those.
import { chromium } from 'playwright-core';
import fs from 'node:fs';

const OUT = 'rec';
fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT);

const b = await chromium.connectOverCDP('http://127.0.0.1:9333');
const page = b.contexts()[0].pages()[0];
const cdp = await page.context().newCDPSession(page);
await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 2, mobile: false });

const markers = [];
let take = null, frames = [], n = 0, t0 = 0;
cdp.on('Page.screencastFrame', async ({ data, metadata, sessionId }) => {
  cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
  if (!take) return;
  const file = `${OUT}/${take}/${String(n++).padStart(5, '0')}.jpg`;
  fs.writeFileSync(file, Buffer.from(data, 'base64'));
  frames.push({ file, t: metadata.timestamp });
});

const CURSOR = () => {
  if (document.getElementById('__cur')) return;
  const c = document.createElement('div');
  c.id = '__cur';
  c.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24"><path d="M4 2.5v17.2l4.6-4.4 2.9 6.6 2.9-1.3-2.9-6.5h6.4z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  Object.assign(c.style, { position: 'fixed', left: '0', top: '0', zIndex: 2147483647, pointerEvents: 'none',
    transform: 'translate(-100px,-100px)', transition: 'scale 120ms ease', filter: 'drop-shadow(0 1px 2px rgba(0,0,0,.5))' });
  document.documentElement.appendChild(c);
  addEventListener('mousemove', (e) => { c.style.transform = `translate(${e.clientX - 3}px,${e.clientY - 2}px)`; }, true);
  addEventListener('mousedown', () => { c.style.scale = '0.82'; }, true);
  addEventListener('mouseup', () => { c.style.scale = '1'; }, true);
};
const cursor = () => page.evaluate(CURSOR);

let mx = 900, my = 650;
async function moveTo(locator) {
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
const mark = (label) => markers.push({ take, label, t: Date.now() / 1000 });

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
const side = (name) => page.getByText(name, { exact: true }).first();

// Take 1: Welcome -> Connect
await page.reload(); await page.waitForTimeout(3000); await cursor();
await page.mouse.move(mx, my);
await start('t1');
mark('welcome');
await page.waitForTimeout(2600);
await click(page.getByRole('button', { name: /Get started/i }));
mark('connect');
await page.waitForTimeout(1600);
await moveTo(page.getByText('Claude Code', { exact: true }).first());
await page.waitForTimeout(1800);
await stop();

// Take 2: Episode board -> episode page
await page.reload(); await page.waitForTimeout(2500);
await page.getByRole('button', { name: /existing project/i }).click();
await page.waitForTimeout(2500); await cursor(); await page.mouse.move(700, 700);
await start('t2');
mark('board');
await page.waitForTimeout(1800);
await click(page.getByText('production brief', { exact: true }).first());
mark('episode');
await page.waitForTimeout(1400);
await moveTo(page.getByText('Rama, Indonesian', { exact: true }).first());
await page.waitForTimeout(900);
await moveTo(page.getByRole('button', { name: /Make the voice over/i }).first());
await page.waitForTimeout(1500);
await stop();

// Take 3: New Episodes -> Styles -> Hot-Clip
await start('t3');
await click(side('New Episodes'));
mark('new');
await page.waitForTimeout(2600);
await click(side('Styles'));
mark('styles');
await page.waitForTimeout(1200);
await moveTo(page.getByText(/Happyclip Toon/).first());
await page.waitForTimeout(1600);
await click(side('Hot-Clip'));
mark('hotclip');
await page.waitForTimeout(3000);
await stop();

await cdp.send('Emulation.clearDeviceMetricsOverride');
fs.writeFileSync(`${OUT}/markers.json`, JSON.stringify(markers, null, 1));
console.log(JSON.stringify(markers));
process.exit(0);
