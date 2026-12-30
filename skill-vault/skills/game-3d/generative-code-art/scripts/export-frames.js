#!/usr/bin/env node
/**
 * Headless frame export for p5.js sketches (Puppeteer).
 *
 * The sketch folder is served on 127.0.0.1 (random port) so local fonts and
 * images load without file:// CORS problems and without relaxing browser
 * security. Frames are read straight from the canvas (exact pixel size, no
 * CSS scaling) unless --method screenshot is given.
 *
 * Deterministic mode (recommended): the sketch calls noLoop() in setup() and
 * sets window._p5Ready = true. Frame 1 is the frame setup() already drew;
 * every further frame is produced by exactly one redraw(). Without the flag
 * the script falls back to timed capture (frames may drop or repeat).
 * Instance-mode sketches: expose the instance as window._p5Instance.
 *
 * Usage:
 *   node export-frames.js sketch.html [options]
 * Options:
 *   --output <dir>     output directory (default ./frames)
 *   --width <px>       viewport width (default 1920)
 *   --height <px>      viewport height (default 1080)
 *   --frames <n>       frames to capture (default 1)
 *   --fps <n>          pacing for timed fallback mode (default 30)
 *   --wait <ms>        wait before first capture in timed mode (default 2000)
 *   --selector <css>   canvas selector (default canvas)
 *   --query <string>   query string for the page, e.g. capture=1&seed=42
 *   --method <m>       dataurl (default) or screenshot
 *   --gl swiftshader   software WebGL if a WEBGL canvas renders blank
 * Examples:
 *   node export-frames.js piece.html --frames 1 --width 3840 --height 2160 --query capture=1
 *   node export-frames.js piece.html --frames 300 --output frames/
 * Requires: Node 18+, `npm install puppeteer` in the working folder (or globally resolvable).
 */

'use strict';

const fs = require('fs');
const http = require('http');
const path = require('path');

const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.svg': 'image/svg+xml', '.webp': 'image/webp',
  '.ttf': 'font/ttf', '.otf': 'font/otf', '.woff': 'font/woff', '.woff2': 'font/woff2',
  '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.ogg': 'audio/ogg', '.csv': 'text/csv',
  '.txt': 'text/plain', '.glsl': 'text/plain', '.frag': 'text/plain', '.vert': 'text/plain',
};

/** Static server for one folder, bound to 127.0.0.1. Resolves to {server, port}. */
function startServer(root) {
  const base = path.resolve(root);
  const server = http.createServer((req, res) => {
    let rel;
    try {
      rel = decodeURIComponent(new URL(req.url, 'http://127.0.0.1').pathname);
    } catch {
      res.writeHead(400).end();
      return;
    }
    const file = path.resolve(base, '.' + rel);
    if (file !== base && !file.startsWith(base + path.sep)) {
      res.writeHead(403).end();
      return;
    }
    fs.stat(file, (err, st) => {
      if (err || !st.isFile()) {
        res.writeHead(404).end();
        return;
      }
      res.writeHead(200, { 'Content-Type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream' });
      fs.createReadStream(file).pipe(res);
    });
  });
  return new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => resolve({ server, port: server.address().port }));
  });
}

function parseArgs(argv) {
  const opts = {
    input: null, output: './frames', width: 1920, height: 1080, frames: 1, fps: 30, wait: 2000,
    selector: 'canvas', query: '', method: 'dataurl', gl: '',
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const key = a.slice(2);
      const val = argv[i + 1];
      if (!(key in opts) || val === undefined) throw new Error(`unknown or incomplete option ${a}`);
      opts[key] = typeof opts[key] === 'number' ? Number(val) : val;
      if (typeof opts[key] === 'number' && !(opts[key] >= 0)) throw new Error(`bad number for ${a}: ${val}`);
      i++;
    } else if (!opts.input) {
      opts.input = a;
    } else {
      throw new Error(`unexpected argument ${a}`);
    }
  }
  if (!opts.input) throw new Error('Usage: node export-frames.js <sketch.html> [options]');
  if (!['dataurl', 'screenshot'].includes(opts.method)) throw new Error('--method must be dataurl or screenshot');
  return opts;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const input = path.resolve(opts.input);
  if (!fs.existsSync(input)) throw new Error(`File not found: ${input}`);
  let puppeteer;
  try {
    puppeteer = require('puppeteer');
  } catch {
    throw new Error('puppeteer is not installed: run `npm install puppeteer` (downloads a headless browser)');
  }
  fs.mkdirSync(opts.output, { recursive: true });

  const { server, port } = await startServer(path.dirname(input));
  const query = opts.query ? (opts.query.startsWith('?') ? opts.query : '?' + opts.query) : '';
  const url = `http://127.0.0.1:${port}/${encodeURIComponent(path.basename(input))}${query}`;
  const args = opts.gl === 'swiftshader' ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : [];
  const browser = await puppeteer.launch({ headless: true, args });
  try {
    const page = await browser.newPage();
    page.on('pageerror', (e) => console.error('page error:', e.message));
    await page.setViewport({ width: opts.width, height: opts.height, deviceScaleFactor: 1 });
    await page.goto(url, { waitUntil: 'networkidle0', timeout: 60000 });
    await page.waitForSelector(opts.selector, { timeout: 15000 });

    let deterministic = false;
    try {
      await page.waitForFunction('window._p5Ready === true', { timeout: 10000 });
      deterministic = true;
    } catch {
      console.log('Mode: timed fallback (no window._p5Ready); add noLoop() + window._p5Ready = true for exact frames');
      await sleep(opts.wait);
    }
    if (deterministic) {
      console.log('Mode: deterministic (noLoop + redraw)');
      // let setup()'s first draw and any font/image decode settle
      await page.evaluate(() => document.fonts ? document.fonts.ready : null);
      await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
    }

    console.log(`Capturing ${opts.frames} frame(s) from ${opts.input} -> ${opts.output}/`);
    const t0 = Date.now();
    for (let i = 0; i < opts.frames; i++) {
      const file = path.join(opts.output, `frame-${String(i).padStart(4, '0')}.png`);
      const advance = deterministic && i > 0;
      if (opts.method === 'dataurl') {
        const data = await page.evaluate((sel, adv) => {
          if (adv) {
            if (window._p5Instance) window._p5Instance.redraw();
            else window.redraw();
          }
          const c = document.querySelector(sel);
          return c ? c.toDataURL('image/png') : null;
        }, opts.selector, advance);
        if (!data) throw new Error(`canvas not found: ${opts.selector}`);
        fs.writeFileSync(file, Buffer.from(data.split(',')[1], 'base64'));
      } else {
        if (advance) {
          await page.evaluate(() => (window._p5Instance ? window._p5Instance.redraw() : window.redraw()));
          await page.evaluate(() => new Promise((r) => requestAnimationFrame(r)));
        }
        const el = await page.$(opts.selector);
        if (!el) throw new Error(`canvas not found: ${opts.selector}`);
        await el.screenshot({ path: file, type: 'png' });
      }
      if (!deterministic && i < opts.frames - 1) await sleep(1000 / opts.fps);
      if (i % 30 === 0 || i === opts.frames - 1) {
        process.stdout.write(`\r  frame ${i + 1}/${opts.frames} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
      }
    }
    process.stdout.write('\n  done\n');
  } finally {
    await browser.close();
    server.close();
  }
}

if (require.main === module) {
  main().catch((err) => {
    console.error('Error:', err.message);
    process.exit(1);
  });
}

module.exports = { startServer, parseArgs };
