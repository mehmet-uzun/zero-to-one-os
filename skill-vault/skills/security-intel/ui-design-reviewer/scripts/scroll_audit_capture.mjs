#!/usr/bin/env node
// scroll_audit_capture.mjs: sample a scroll-driven page step by step for scroll_audit_analyze.py.
//
// Walks the page through planned scroll positions (six per section from entry to exit, plus the
// slide-in and slide-out of pinned stages), waits until the frame settles, and writes one JSON
// file with, per step: on-screen text line boxes with their foreground colour and the composited
// background under each line (sampled from a frame shot with the glyphs made transparent), the
// effective opacity of every on-screen text element, what covers a line (if anything), video
// readyState, currentTime and coverage, a visual-state signature and a 32x18 luminance thumbnail.
// It judges nothing: scroll_audit_analyze.py turns the samples into findings.
//
// Optional dependency: playwright-core (never installed by this script). Browser: an installed
// Chrome, because a Playwright-managed Chromium ships without the H.264 decoder and every <video>
// would silently stay on its poster. It starts no server and listens on no port (pipe transport).
// It only scrolls: no clicks, no form input, no navigation away from the target.
//
// Exit codes: 0 ok, 1 runtime failure (navigation, browser), 2 bad input, 3 missing dependency.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL, fileURLToPath } from 'node:url';

const USAGE = `Usage: node scroll_audit_capture.mjs --url <http(s) URL or HTML file> --out <dir> [options]

  --width <px>           viewport width (default 1440)
  --height <px>          viewport height (default 900)
  --dpr <n>              device pixel ratio 1-3 (default 1)
  --mobile               phone emulation (touch, mobile viewport); use with --width 390 --height 844
  --reduced-motion       emulate prefers-reduced-motion: reduce
  --per-section <n>      samples per section from entry to exit, 2-24 (default 6)
  --sections <css>       section selector (default "[data-scroll-section], section")
  --uniform-steps <n>    positions down the page when no section matches, 4-120 (default 24)
  --cues <css>           elements that are authored scroll cues (optional; any text whose opacity
                         changes while on screen is treated as a cue anyway)
  --ready <css>          wait for this selector after load (optional)
  --settle-ms <ms>       wait after each scroll before polling for a still frame (default 250)
  --timeout-ms <ms>      longest wait for a still frame per step (default 3000)
  --nav-timeout-ms <ms>  navigation timeout (default 30000)
  --max-text <n>         text elements tracked, 50-2000 (default 600)
  --label <name>         run label (default <width>x<height>[-mobile][-reduced])
  --no-shots             do not save step PNGs (signature and thumbnail are still recorded)
  --help                 this text

Environment:
  SCROLL_AUDIT_CHROME      path of the Chrome or Chromium executable to use
  SCROLL_AUDIT_PLAYWRIGHT  path of a playwright-core package folder (otherwise resolved from the
                           current project, then from this script's folder)

Writes <out>/samples.json (and <out>/step-NN.png). Prints a one-line JSON summary on stdout.
Then: python3 scroll_audit_analyze.py <out>/samples.json --format md
`;

class UsageError extends Error {}

const NUM = {
  width: [1440, 200, 4000], height: [900, 200, 4000], dpr: [1, 1, 3], 'per-section': [6, 2, 24],
  'uniform-steps': [24, 4, 120], 'settle-ms': [250, 0, 10000], 'timeout-ms': [3000, 100, 60000],
  'nav-timeout-ms': [30000, 1000, 180000], 'max-text': [600, 50, 2000],
};
const STR = new Set(['url', 'out', 'sections', 'cues', 'ready', 'label']);
const FLAG = new Set(['mobile', 'reduced-motion', 'no-shots', 'help']);

export function parseArgs(argv) {
  const o = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '-h') { o.help = true; continue; }
    if (!a.startsWith('--')) throw new UsageError(`unexpected argument "${a}"`);
    const eq = a.indexOf('=');
    const key = a.slice(2, eq === -1 ? undefined : eq);
    if (FLAG.has(key)) { o[key] = true; continue; }
    if (!(key in NUM) && !STR.has(key)) throw new UsageError(`unknown option --${key}`);
    const v = eq === -1 ? argv[++i] : a.slice(eq + 1);
    if (v === undefined || v === '' || (eq === -1 && v.startsWith('--'))) throw new UsageError(`--${key} needs a value`);
    if (key in NUM) {
      const [, min, max] = NUM[key];
      const n = Number(v);
      if (!Number.isFinite(n) || n < min || n > max) throw new UsageError(`--${key} must be a number from ${min} to ${max}`);
      o[key] = Math.round(n);
    } else o[key] = v;
  }
  if (o.help) return o;
  for (const [k, [def]] of Object.entries(NUM)) if (o[k] === undefined) o[k] = def;
  if (!o.url) throw new UsageError('--url is required');
  if (!o.out) throw new UsageError('--out is required');
  o.target = resolveTarget(o.url);
  o.sections = o.sections || '[data-scroll-section], section';
  o.label = o.label || `${o.width}x${o.height}${o.mobile ? '-mobile' : ''}${o['reduced-motion'] ? '-reduced' : ''}`;
  if (!/^[A-Za-z0-9._-]{1,60}$/.test(o.label)) throw new UsageError('--label may use letters, digits, dot, dash and underscore (max 60)');
  return o;
}

export function resolveTarget(url) {
  if (/^https?:\/\//i.test(url)) {
    let u;
    try { u = new URL(url); } catch { throw new UsageError(`not a valid URL: ${url}`); }
    return { href: u.href, recorded: `${u.origin}${u.pathname}` };
  }
  if (/^[a-z][a-z0-9+.-]*:/i.test(url) && !/^file:/i.test(url)) throw new UsageError('only http(s) URLs or local HTML files are accepted');
  const p = /^file:/i.test(url) ? fileURLToPath(url) : path.resolve(url);
  if (!fs.existsSync(p) || !fs.statSync(p).isFile()) throw new UsageError(`no such file: ${url}`);
  return { href: pathToFileURL(p).href, recorded: `file://${path.basename(p)}` };
}

// Six (or n) positions per section from the moment its top enters at the bottom of the viewport to
// the moment its bottom leaves at the top. A pinned section (one that holds a sticky stage) is
// sampled across its pinned travel, plus the slide-in and slide-out where its stage covers 60, 75
// and 90 percent of the viewport: that is where a clip mapped to pinned progress sits frozen.
export function planPositions(sections, vh, maxScroll, perSection, uniformSteps) {
  const fr = (n) => Array.from({ length: n }, (_, i) => (n === 1 ? 0.5 : 0.02 + (i / (n - 1)) * 0.96));
  const out = [0, maxScroll];
  if (!sections.length) for (const f of fr(uniformSteps)) out.push(f * maxScroll);
  for (const s of sections) {
    if (s.pinned && s.height > vh) {
      for (const f of fr(perSection)) out.push(s.top + (s.height - vh) * f);
      for (const v of [0.6, 0.75, 0.9]) { out.push(s.top - vh * (1 - v)); out.push(s.top + s.height - vh * v); }
    } else {
      for (const f of fr(perSection)) out.push(s.top - vh + (s.height + vh) * f);
    }
  }
  return [...new Set(out.map((y) => Math.round(Math.max(0, Math.min(maxScroll, y)))))].sort((a, b) => a - b);
}

function loadPlaywright() {
  const attempts = [];
  const env = process.env.SCROLL_AUDIT_PLAYWRIGHT;
  if (env) attempts.push(() => createRequire(import.meta.url)(path.resolve(env)));
  for (const base of [path.join(process.cwd(), 'package.json'), fileURLToPath(import.meta.url)]) {
    for (const name of ['playwright-core', 'playwright']) attempts.push(() => createRequire(base)(name));
  }
  for (const attempt of attempts) {
    try {
      const mod = attempt();
      if (mod && mod.chromium) return mod.chromium;
    } catch { /* try the next location */ }
  }
  return null;
}

function findChrome() {
  const env = process.env.SCROLL_AUDIT_CHROME;
  if (env) return fs.existsSync(env) ? { path: env, kind: 'env' } : { error: `SCROLL_AUDIT_CHROME does not exist: ${env}` };
  const local = process.env.LOCALAPPDATA;
  const list = [
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/snap/bin/chromium',
    'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    local && `${local}/Google/Chrome/Application/chrome.exe`,
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  ].filter(Boolean);
  const hit = list.find((p) => fs.existsSync(p));
  return hit ? { path: hit, kind: 'installed' } : { path: null, kind: 'managed' };
}

// ---------- in-page functions (serialized into the page by Playwright) ----------

function pageTag({ sectionSel, cueSel, maxText }) {
  const clean = (s, n) => String(s || '').replace(/\s+/g, ' ').trim().slice(0, n);
  const weight = (w) => (w === 'bold' ? 700 : w === 'normal' ? 400 : parseInt(w, 10) || 400);
  let secs = [];
  try { secs = [...document.querySelectorAll(sectionSel)]; } catch { return { error: `invalid --sections selector: ${sectionSel}` }; }
  secs = secs.filter((el) => !secs.some((o) => o !== el && o.contains(el)));
  const sections = secs.map((el, i) => {
    el.setAttribute('data-scroll-audit-id', `s${i}`);
    const r = el.getBoundingClientRect();
    const h = el.querySelector('h1,h2,h3');
    const label = clean(el.id || el.getAttribute('aria-label') || (h && h.textContent) || `${el.tagName.toLowerCase()} ${i + 1}`, 40);
    const pinned = getComputedStyle(el).position === 'sticky' || [...el.querySelectorAll('*')].slice(0, 400).some((d) => getComputedStyle(d).position === 'sticky');
    return { id: `s${i}`, label, top: Math.round(r.top + scrollY), height: Math.round(r.height), pinned };
  });
  let cues = new Set();
  if (cueSel) {
    try { cues = new Set(document.querySelectorAll(cueSel)); } catch { return { error: `invalid --cues selector: ${cueSel}` }; }
  }
  const skip = 'script,style,noscript,template,option,title';
  const texts = {};
  let n = 0;
  for (const el of document.querySelectorAll('body *')) {
    if (n >= maxText) break;
    if (el.closest(skip) || el.closest('svg')) continue;
    const own = [...el.childNodes].filter((c) => c.nodeType === 3).map((c) => c.textContent).join(' ');
    if (clean(own, 200).length < 2) continue;
    const id = `t${n++}`;
    el.setAttribute('data-scroll-audit-id', id);
    const s = getComputedStyle(el);
    texts[id] = {
      tag: el.tagName.toLowerCase(), text: clean(own, 60), fontSize: parseFloat(s.fontSize) || 16, fontWeight: weight(s.fontWeight),
      cue: cues.has(el) || [...cues].some((c) => c.contains(el)), hidden: Boolean(el.closest('[aria-hidden="true"],[inert],[hidden]')),
    };
  }
  const videos = {};
  [...document.querySelectorAll('video')].forEach((v, i) => {
    v.setAttribute('data-scroll-audit-id', `v${i}`);
    const src = (v.currentSrc || v.getAttribute('src') || (v.querySelector('source') || {}).src || '').split('?')[0].split('/').pop();
    videos[`v${i}`] = { src: clean(src, 80), autoplay: v.autoplay, loop: v.loop, muted: v.muted, controls: v.controls, poster: Boolean(v.poster), preload: v.preload || '' };
  });
  return { scrollHeight: document.documentElement.scrollHeight, viewportHeight: innerHeight, viewportWidth: innerWidth, sections, texts, videos };
}

function pageSig() {
  const vw = innerWidth, vh = innerHeight;
  let h = 5381, count = 0;
  const add = (s) => { for (let i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0; };
  const all = document.querySelectorAll('body *');
  for (let i = 0; i < all.length && i < 3000; i++) {
    const el = all[i];
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0 || r.bottom < 0 || r.top > vh || r.right < 0 || r.left > vw) continue;
    // A box that spans the whole viewport height is a frame: its own movement is invisible, only its
    // children and background show it (the thumbnail catches a moving background).
    if (r.top <= 1 && r.bottom >= vh - 1) continue;
    const s = getComputedStyle(el);
    let part = `${i}|${Math.round(r.left / 2)}|${Math.round(r.top / 2)}|${Math.round(r.width / 2)}|${Math.round(r.height / 2)}|${Math.round(parseFloat(s.opacity) * 50)}|${s.transform}|${s.clipPath}|${s.visibility}`;
    // A playing clip advances on its own; only a paused, scroll-driven clip is state.
    if (el.tagName === 'VIDEO') part += el.paused ? `|${el.currentTime.toFixed(2)}|${el.seeking}` : '|playing';
    add(part);
    count++;
  }
  return `${h.toString(16)}:${count}`;
}

function pageState() {
  const vw = innerWidth, vh = innerHeight;
  // Computed colours can be oklch(), color() or lab(); paint one pixel to get sRGB bytes.
  const pix = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgba = (c) => {
    const str = String(c || '');
    const m = /^rgba?\(/.test(str) ? str.match(/[\d.]+/g) : null;
    if (m && m.length >= 3) return [+m[0], +m[1], +m[2], m.length > 3 ? +m[3] : 1];
    if (!str) return null;
    pix.clearRect(0, 0, 1, 1);
    pix.fillStyle = '#000';
    pix.fillStyle = str;
    pix.fillRect(0, 0, 1, 1);
    const d = pix.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], Math.round((d[3] / 255) * 1000) / 1000];
  };
  const isChrome = (e) => {
    for (let x = e; x && x.nodeType === 1; x = x.parentElement) {
      const p = getComputedStyle(x).position;
      if (p === 'fixed' || p === 'sticky') return true;
    }
    return false;
  };
  // Only a box that paints something counts as covering text: a transparent stretched-link layer does not.
  const paints = (e) => {
    const s = getComputedStyle(e);
    if (effOpacity(e) < 0.1) return false;
    if (/^(IMG|VIDEO|CANVAS|SVG|PICTURE|IFRAME)$/i.test(e.tagName)) return true;
    if (s.backgroundImage && s.backgroundImage !== 'none') return true;
    const bg = rgba(s.backgroundColor);
    if (bg && bg[3] > 0.1) return true;
    return [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
  };
  const effOpacity = (el) => {
    if (getComputedStyle(el).visibility !== 'visible') return 0;
    let o = 1;
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity);
    return Math.round(o * 1000) / 1000;
  };
  const lineBoxes = (el) => {
    const rects = [];
    for (const node of el.childNodes) {
      if (node.nodeType !== 3 || !node.textContent.trim()) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      for (const r of range.getClientRects()) if (r.width > 1 && r.height > 1) rects.push(r);
    }
    const lines = [];
    for (const r of rects) {
      const hit = lines.find((l) => Math.abs(l.top - r.top) < 3 && Math.abs(l.bottom - r.bottom) < 3);
      if (hit) { hit.left = Math.min(hit.left, r.left); hit.right = Math.max(hit.right, r.right); }
      else lines.push({ left: r.left, right: r.right, top: r.top, bottom: r.bottom });
    }
    return lines
      .map((l) => [Math.max(0, l.left), Math.max(0, l.top), Math.min(vw, l.right), Math.min(vh, l.bottom)])
      .filter(([x0, y0, x1, y1]) => x1 - x0 >= 2 && y1 - y0 >= 4)
      .slice(0, 8)
      .map(([x0, y0, x1, y1]) => [Math.round(x0), Math.round(y0), Math.round(x1 - x0), Math.round(y1 - y0)]);
  };
  const describe = (e) => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : ''}`.slice(0, 60);
  const texts = [];
  for (const el of document.querySelectorAll('[data-scroll-audit-id^="t"]')) {
    const r = el.getBoundingClientRect();
    if (r.bottom < 0 || r.top > vh || r.right < 0 || r.left > vw || r.width <= 0 || r.height <= 0) continue;
    const lines = lineBoxes(el);
    if (!lines.length) continue;
    const s = getComputedStyle(el);
    const fg = rgba(s.color);
    const fillRaw = s.webkitTextFillColor;
    const fill = fillRaw && fillRaw !== s.color ? rgba(fillRaw) : null;
    let cover = null, under = null;
    if (s.pointerEvents !== 'none') {
      const [x, y, w, h] = lines[0];
      const hit = document.elementFromPoint(x + w / 2, y + h / 2);
      if (hit && hit !== el && !el.contains(hit) && !hit.contains(el) && paints(hit)) {
        // Content scrolling under a fixed bar is normal; record it so contrast is not graded there.
        if (isChrome(hit) && !isChrome(el)) under = describe(hit);
        else cover = describe(hit);
      }
    }
    const row = { id: el.getAttribute('data-scroll-audit-id'), o: effOpacity(el), fg, fill, lines: lines.map((box) => ({ box })), cover };
    if (under) row.under = under;
    if (s.visibility !== 'visible') row.hid = true;
    if (s.pointerEvents === 'none') row.pe = true;
    texts.push(row);
  }
  const videos = [];
  for (const v of document.querySelectorAll('[data-scroll-audit-id^="v"]')) {
    const r = v.getBoundingClientRect();
    const iw = Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0));
    const ih = Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0));
    if (iw * ih <= 0) continue;
    videos.push({
      id: v.getAttribute('data-scroll-audit-id'), t: Math.round((v.currentTime || 0) * 1000) / 1000,
      dur: Number.isFinite(v.duration) ? Math.round(v.duration * 100) / 100 : null, paused: v.paused, seeking: v.seeking,
      ready: v.readyState, vw: v.videoWidth, cover: Math.round((iw * ih) / (vw * vh) * 1000) / 1000,
      vis: r.width * r.height > 0 ? Math.round((iw * ih) / (r.width * r.height) * 1000) / 1000 : 0, o: effOpacity(v),
    });
  }
  let section = null;
  for (const sec of document.querySelectorAll('[data-scroll-audit-id^="s"]')) {
    const r = sec.getBoundingClientRect();
    if (r.top <= vh / 2 && r.bottom >= vh / 2) section = sec.getAttribute('data-scroll-audit-id');
  }
  return { actualY: Math.round(scrollY), section, texts, videos };
}

async function pageSample({ shot, bare, regions, dpr }) {
  const load = async (b64) => { const img = new Image(); img.src = `data:image/png;base64,${b64}`; await img.decode(); return img; };
  const c = document.createElement('canvas');
  const g = c.getContext('2d', { willReadFrequently: true });
  const lum = (r, gr, b) => 0.2126 * r + 0.7152 * gr + 0.0722 * b;
  const out = { thumb: null, regions: [] };
  if (shot) {
    const img = await load(shot);
    c.width = 32; c.height = 18;
    g.drawImage(img, 0, 0, img.width, img.height, 0, 0, 32, 18);
    const d = g.getImageData(0, 0, 32, 18).data;
    out.thumb = [];
    for (let k = 0; k < d.length; k += 4) out.thumb.push(Math.round(lum(d[k], d[k + 1], d[k + 2])));
  }
  if (bare && regions.length) {
    const img = await load(bare);
    for (const [x, y, w, h] of regions) {
      const sx = x * dpr, sy = y * dpr;
      const sw = Math.min(w * dpr, img.width - sx), sh = Math.min(h * dpr, img.height - sy);
      if (sw < 1 || sh < 1) { out.regions.push(null); continue; }
      const cw = Math.max(2, Math.min(64, Math.round(w))), ch = Math.max(2, Math.min(16, Math.round(h)));
      c.width = cw; c.height = ch;
      g.drawImage(img, sx, sy, sw, sh, 0, 0, cw, ch);
      const d = g.getImageData(0, 0, cw, ch).data;
      const px = [];
      let sr = 0, sg = 0, sb = 0;
      for (let k = 0; k < d.length; k += 4) { px.push([d[k], d[k + 1], d[k + 2]]); sr += d[k]; sg += d[k + 1]; sb += d[k + 2]; }
      px.sort((a, b) => lum(...a) - lum(...b));
      const n = px.length;
      out.regions.push({ lo: px[Math.floor((n - 1) * 0.05)], hi: px[Math.ceil((n - 1) * 0.95)], mean: [Math.round(sr / n), Math.round(sg / n), Math.round(sb / n)] });
    }
  }
  return out;
}

const HIDE_GLYPHS = '[data-scroll-audit-id^="t"],[data-scroll-audit-id^="t"] *{color:transparent!important;' +
  '-webkit-text-fill-color:transparent!important;text-shadow:none!important;text-decoration-color:transparent!important;caret-color:transparent!important}';

// ---------- run ----------

async function main() {
  let o;
  try { o = parseArgs(process.argv.slice(2)); } catch (e) {
    if (e instanceof UsageError) { process.stderr.write(`error: ${e.message}\n\n${USAGE}`); return 2; }
    throw e;
  }
  if (o.help) { process.stdout.write(USAGE); return 0; }
  const chromium = loadPlaywright();
  if (!chromium) {
    process.stderr.write(JSON.stringify({ ok: false, error: 'playwright-core not found', hint: 'install it in the project only with the user\'s approval (npm i -D playwright-core), or set SCROLL_AUDIT_PLAYWRIGHT to an existing playwright-core folder' }) + '\n');
    return 3;
  }
  const chrome = findChrome();
  if (chrome.error) { process.stderr.write(JSON.stringify({ ok: false, error: chrome.error }) + '\n'); return 3; }
  if (!chrome.path) process.stderr.write('warning: no installed Chrome found; using a Playwright-managed Chromium if present. It lacks H.264, so video findings are unreliable. Set SCROLL_AUDIT_CHROME.\n');
  const out = path.resolve(o.out);
  fs.mkdirSync(out, { recursive: true });

  let browser;
  try {
    browser = await chromium.launch({ headless: true, ...(chrome.path ? { executablePath: chrome.path } : {}) });
  } catch (e) {
    process.stderr.write(JSON.stringify({ ok: false, error: `browser did not start: ${String(e.message || e).split('\n')[0]}` }) + '\n');
    return 3;
  }
  try {
    const context = await browser.newContext({
      viewport: { width: o.width, height: o.height }, deviceScaleFactor: o.dpr,
      isMobile: Boolean(o.mobile), hasTouch: Boolean(o.mobile), reducedMotion: o['reduced-motion'] ? 'reduce' : 'no-preference',
    });
    const page = await context.newPage();
    const consoleErrors = [], failed = [];
    page.on('console', (m) => { if (m.type() === 'error' && consoleErrors.length < 50) consoleErrors.push(m.text().slice(0, 300)); });
    page.on('pageerror', (e) => { if (consoleErrors.length < 50) consoleErrors.push(`uncaught: ${String(e.message || e).slice(0, 300)}`); });
    page.on('requestfailed', (r) => { if (failed.length < 50) failed.push(`${(r.failure() || {}).errorText || 'failed'} ${r.url().split('?')[0].slice(0, 200)}`); });
    try {
      await page.goto(o.target.href, { waitUntil: 'domcontentloaded', timeout: o['nav-timeout-ms'] });
      if (o.ready) await page.waitForSelector(o.ready, { timeout: o['nav-timeout-ms'] });
    } catch (e) {
      process.stderr.write(JSON.stringify({ ok: false, error: `navigation failed: ${String(e.message || e).split('\n')[0]}` }) + '\n');
      return 1;
    }
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(500);
    const doc = await page.evaluate(pageTag, { sectionSel: o.sections, cueSel: o.cues || '', maxText: o['max-text'] });
    if (doc.error) { process.stderr.write(`error: ${doc.error}\n`); return 2; }
    const vh = doc.viewportHeight;
    const maxScroll = Math.max(0, doc.scrollHeight - vh);
    const positions = planPositions(doc.sections, vh, maxScroll, o['per-section'], o['uniform-steps']);
    const steps = [];
    for (let i = 0; i < positions.length; i++) {
      const y = positions[i];
      await page.evaluate((top) => window.scrollTo({ top, behavior: 'instant' }), y);
      await page.waitForTimeout(o['settle-ms']);
      const t0 = Date.now();
      let last = await page.evaluate(pageSig), settled = false;
      while (Date.now() - t0 < o['timeout-ms']) {
        await page.waitForTimeout(100);
        const now = await page.evaluate(pageSig);
        if (now === last) { settled = true; break; }
        last = now;
      }
      const state = await page.evaluate(pageState);
      const sig = await page.evaluate(pageSig);
      const shotBuf = await page.screenshot({ type: 'png' });
      const name = `step-${String(i).padStart(2, '0')}.png`;
      if (!o['no-shots']) fs.writeFileSync(path.join(out, name), shotBuf);
      const regions = [], owners = [];
      state.texts.forEach((t, ti) => {
        if (t.o < 0.15 || t.cover || t.under) return; // faint resting text is graded by the analyzer (--faint-min)
        t.lines.forEach((l, li) => { regions.push(l.box); owners.push([ti, li]); });
      });
      let bare = null;
      if (regions.length) {
        const style = await page.addStyleTag({ content: HIDE_GLYPHS });
        bare = (await page.screenshot({ type: 'png' })).toString('base64');
        await style.evaluate((el) => el.remove());
      }
      const sample = await page.evaluate(pageSample, { shot: shotBuf.toString('base64'), bare, regions: regions.slice(0, 400), dpr: o.dpr });
      owners.slice(0, 400).forEach(([ti, li], k) => { if (sample.regions[k]) Object.assign(state.texts[ti].lines[li], sample.regions[k]); });
      steps.push({
        i, y, actualY: state.actualY, pct: maxScroll ? Math.round((state.actualY / maxScroll) * 100) : 0, section: state.section,
        settled, shot: o['no-shots'] ? null : name, sig, thumb: sample.thumb, texts: state.texts, videos: state.videos,
      });
      process.stderr.write(`  ${name} y=${y} settled=${settled} texts=${state.texts.length} videos=${state.videos.length}\n`);
    }
    const data = {
      tool: 'scroll_audit_capture', schema: 1,
      meta: {
        url: o.target.recorded, label: o.label, date: new Date().toISOString(),
        viewport: { width: o.width, height: o.height, dpr: o.dpr }, mobile: Boolean(o.mobile), reducedMotion: Boolean(o['reduced-motion']),
        browser: { kind: chrome.path ? chrome.kind : 'managed', version: browser.version() }, perSection: o['per-section'], settleMs: o['settle-ms'],
      },
      doc: { scrollHeight: doc.scrollHeight, viewportHeight: vh, maxScroll, sections: doc.sections, texts: doc.texts, videos: doc.videos },
      steps, console: consoleErrors, failedRequests: failed,
    };
    fs.writeFileSync(path.join(out, 'samples.json'), JSON.stringify(data));
    process.stdout.write(JSON.stringify({ ok: true, samples: path.join(out, 'samples.json'), steps: steps.length, label: o.label }) + '\n');
    return 0;
  } finally {
    await browser.close();
  }
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  main().then((code) => { process.exitCode = code; }, (e) => {
    process.stderr.write(JSON.stringify({ ok: false, error: String(e && e.message || e).split('\n')[0] }) + '\n');
    process.exitCode = 1;
  });
}
