#!/usr/bin/env node
// Debug Adapter Protocol (DAP) REPL for agents without a TTY.
// Reads one command per line on stdin, writes bounded, line-prefixed text on stdout.
// Works with any DAP adapter (debugpy, dlv, lldb-dap, js-debug, ...). Node 22+, no npm packages.
//
//   node dap_probe.mjs                       # then send commands on stdin
//   launch <adapter> [adapter-args...] -- <program> [program-args...]
//   attach 127.0.0.1:<port>                  # localhost only
//   break FILE:LINE | rmbreak FILE:LINE
//   continue | next | stepin | stepout | pause
//   stack [N] | scopes | vars REF | eval EXPR | threads | terminate | quit
//
// The adapter is started with an argument list (never through a shell).
// Output: TSV tables capped at 100 rows and 32 KB with an explicit TRUNCATED line;
// every execution command ends with "STOP: ..." or "EXIT: terminated";
// errors are one line "ERR: <class>" with class in
// invalid-args | no-session | adapter-failed | unverified-breakpoint | timeout | terminated | adapter-error.
// Env: DAP_TIMEOUT_MS (default 15000), DAP_DEBUG=1 (protocol trace on stderr).
import { spawn } from 'node:child_process';
import { createConnection } from 'node:net';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';

export const MAX_ROWS = 100;
export const MAX_OUTPUT_BYTES = 32 * 1024;
const TIMEOUT_MS = Number(process.env.DAP_TIMEOUT_MS || 15000);
const TRACE = Boolean(process.env.DAP_DEBUG);
const LOCAL_HOSTS = new Set(['127.0.0.1', 'localhost', '::1']);

export function isLocalHost(host) { return LOCAL_HOSTS.has(host); }

// Incremental parser for "Content-Length: N\r\n\r\n<json>" frames (length counts UTF-8 bytes).
export class FrameParser {
  constructor() { this.buf = Buffer.alloc(0); }
  push(chunk) {
    this.buf = Buffer.concat([this.buf, Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk)]);
    const out = [];
    for (;;) {
      const end = this.buf.indexOf('\r\n\r\n');
      if (end < 0) break;
      const m = /(?:^|\r\n)Content-Length:\s*(\d+)/i.exec(this.buf.subarray(0, end).toString('ascii'));
      if (!m) { this.buf = this.buf.subarray(end + 4); continue; }
      const start = end + 4, len = Number(m[1]);
      if (this.buf.length < start + len) break;
      const body = this.buf.subarray(start, start + len);
      this.buf = this.buf.subarray(start + len);
      try { out.push(JSON.parse(body.toString('utf8'))); } catch { /* skip malformed frame */ }
    }
    return out;
  }
}

export function boundedTable(header, rows) {
  const lines = rows.map((r) => r.join('\t'));
  let text = header.join('\t') + '\n', kept = 0;
  for (const l of lines.slice(0, MAX_ROWS)) {
    if (Buffer.byteLength(text + l + '\n') > MAX_OUTPUT_BYTES) break;
    text += l + '\n'; kept++;
  }
  const dropped = lines.length - kept;
  if (dropped > 0) {
    const bytes = Buffer.byteLength(lines.slice(kept).join('\n'));
    text += `TRUNCATED: rows dropped=${dropped} bytes dropped=${bytes}\n`;
  }
  return text;
}

const out = (s) => process.stdout.write(s + '\n');
const err = (kind, detail = '') => out(`ERR: ${kind}${detail ? ' ' + detail : ''}`);
const trace = (dir, m) => { if (TRACE) process.stderr.write(`DAP ${dir} ${JSON.stringify(m).slice(0, 300)}\n`); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let io = null, child = null, parser = null, seq = 1;
let initialized = false, terminated = false, stop = null, top = null;
const pending = new Map(), waiters = new Map(), breakpoints = new Map();

const waitEvent = (name) => new Promise((res) => { (waiters.get(name) || waiters.set(name, []).get(name)).push(res); });
const fire = (name, v) => { const l = waiters.get(name) || []; waiters.delete(name); l.forEach((r) => r(v)); };

function send(msg) {
  trace('>', msg);
  const body = Buffer.from(JSON.stringify(msg));
  io.write(Buffer.concat([Buffer.from(`Content-Length: ${body.length}\r\n\r\n`), body]));
}
function request(command, args = {}) {
  if (!io || terminated) return Promise.reject(new Error('no-session'));
  const id = seq++;
  send({ type: 'request', seq: id, command, arguments: args });
  return new Promise((resolve, reject) => {
    const t = setTimeout(() => { pending.delete(id); reject(new Error('timeout')); }, TIMEOUT_MS);
    pending.set(id, {
      resolve: (v) => { clearTimeout(t); resolve(v); },
      reject: (e) => { clearTimeout(t); reject(e); },
    });
  });
}
function onMessage(m) {
  trace('<', m);
  if (m.type === 'response') {
    const w = pending.get(m.request_seq);
    if (!w) return;
    pending.delete(m.request_seq);
    if (m.success === false) w.reject(new Error('adapter-error')); else w.resolve(m);
  } else if (m.type === 'event') {
    if (m.event === 'initialized') { initialized = true; fire('initialized'); }
    else if (m.event === 'stopped') { stop = m.body || {}; fire('stopped', stop); }
    else if (m.event === 'terminated' || m.event === 'exited') { terminated = true; fire('terminated'); }
  }
}
function attachStreams(writer, reader) {
  io = writer; parser = new FrameParser();
  reader.on('data', (c) => { for (const m of parser.push(c)) onMessage(m); });
  const dead = () => { if (!terminated) { terminated = true; err('adapter-failed'); fire('terminated'); } };
  reader.on('error', dead); reader.on('close', dead);
}
function adapterId(cmd) {
  const b = String(cmd).toLowerCase();
  if (b.includes('debugpy')) return 'debugpy';
  if (b.includes('lldb')) return 'lldb-dap';
  if (b.includes('dlv') || b.includes('delve')) return 'dlv';
  if (b.includes('js-debug')) return 'js-debug';
  return 'dap-probe';
}
const errKind = (e) => (['timeout', 'adapter-error', 'no-session', 'invalid-args'].includes(e.message) ? e.message : 'adapter-failed');

// Wait for a stopped event; a non-required wait is a short grace window (optional stop-on-entry).
async function waitStop(grace) {
  if (stop || terminated) return Boolean(stop);
  await Promise.race([waitEvent('stopped'), waitEvent('terminated'), sleep(grace ?? TIMEOUT_MS)]);
  return Boolean(stop);
}
async function waitInit() {
  if (initialized) return;
  await Promise.race([waitEvent('initialized'), sleep(TIMEOUT_MS)]);
  if (!initialized) throw new Error('timeout');
}
async function snapshot() {
  if (terminated) { out('EXIT: terminated'); return; }
  try {
    const r = await request('stackTrace', { threadId: stop?.threadId || 1, levels: 1 });
    top = r.body?.stackFrames?.[0];
    const where = top ? `${top.name} at ${top.source?.path || '?'}:${top.line || 0}:${top.column || 0}` : '? at ?:0:0';
    out(`STOP: stopped reason=${stop?.reason || 'unknown'} threadId=${stop?.threadId ?? ''} ${where}`);
  } catch (e) { err(errKind(e)); }
}

async function doLaunch(parts) {
  if (io) return err('adapter-error', 'session already exists');
  const sep = parts.indexOf('--');
  if (sep < 1 || sep === parts.length - 1) return err('invalid-args', 'usage: launch <adapter> [args] -- <program> [args]');
  const [cmd, ...cmdArgs] = parts.slice(0, sep);
  const [program, ...progArgs] = parts.slice(sep + 1);
  try {
    child = spawn(cmd, cmdArgs, { stdio: ['pipe', 'pipe', 'inherit'], shell: false });
    child.on('error', () => { if (!terminated) { terminated = true; err('adapter-failed'); fire('terminated'); } });
    attachStreams(child.stdin, child.stdout);
    await request('initialize', { clientID: 'dap-probe', adapterID: adapterId(cmd), linesStartAt1: true, columnsStartAt1: true, pathFormat: 'path' });
    // Send launch before awaiting 'initialized': some adapters (debugpy) flush that event lazily.
    // console=internalConsole is required by debugpy and ignored by others.
    // Some adapters (lldb-dap) report launch success unreliably; events are the real signal.
    await request('launch', { program, args: progArgs, console: 'internalConsole', justMyCode: false, stopOnEntry: true }).catch(() => null);
    await waitInit();
    await request('configurationDone').catch(() => null);
    await waitStop(2000);
    out('READY: launch');
  } catch (e) { err(errKind(e)); }
}
async function doAttach(spec) {
  if (io) return err('adapter-error', 'session already exists');
  const i = (spec || '').lastIndexOf(':');
  const host = spec.slice(0, i), port = Number(spec.slice(i + 1));
  if (i < 1 || !Number.isInteger(port) || port < 1 || port > 65535) return err('invalid-args', 'usage: attach 127.0.0.1:<port>');
  if (!isLocalHost(host)) return err('invalid-args', 'attach is limited to 127.0.0.1, localhost or ::1');
  try {
    const sock = createConnection(port, host);
    await new Promise((res, rej) => { sock.once('connect', res); sock.once('error', rej); });
    attachStreams(sock, sock);
    await request('initialize', { clientID: 'dap-probe', adapterID: 'debugpy', linesStartAt1: true, columnsStartAt1: true, pathFormat: 'path' });
    await request('attach', { justMyCode: false });
    await waitInit();
    await request('configurationDone');
    out('READY: attach');
  } catch (e) { err(errKind(e)); }
}

async function command(input) {
  const parts = input.trim().split(/\s+/).filter(Boolean);
  const cmd = parts.shift();
  if (!cmd) return;
  if (cmd === 'quit') { try { child?.kill(); io?.destroy?.(); } catch { /* ignore */ } process.exit(0); }
  if (cmd === 'launch') return doLaunch(parts);
  if (cmd === 'attach') return doAttach(parts[0]);
  if (!io) return err('no-session');
  try {
    if (cmd === 'break' || cmd === 'rmbreak') {
      const spec = parts[0] || '', k = spec.lastIndexOf(':');
      const file = spec.slice(0, k), line = Number(spec.slice(k + 1));
      if (k < 1 || !Number.isInteger(line) || line < 1) return err('invalid-args', 'usage: break FILE:LINE');
      const cur = (breakpoints.get(file) || []).filter((b) => b.line !== line);
      const next = cmd === 'break' ? [...cur, { line }] : cur;
      const r = await request('setBreakpoints', { source: { path: file }, breakpoints: next });
      breakpoints.set(file, next);
      if (r.body?.breakpoints?.some((b) => b.verified === false)) err('unverified-breakpoint', `${file}:${line}`);
      else out(`BREAK: ${file}:${line}`);
    } else if (['continue', 'next', 'step', 'stepin', 'stepout', 'pause'].includes(cmd)) {
      const dap = { step: 'next', stepin: 'stepIn', stepout: 'stepOut' }[cmd] || cmd;
      const threadId = stop?.threadId || 1;
      stop = null;
      await request(dap, { threadId });
      await waitStop();
      await snapshot();
    } else if (cmd === 'stack') {
      const n = Number(parts[0]) || MAX_ROWS;
      const r = await request('stackTrace', { threadId: stop?.threadId || 1, levels: n });
      out(boundedTable(['FRAME', 'NAME', 'FILE', 'LINE', 'COLUMN'],
        (r.body?.stackFrames || []).map((f) => [f.id, f.name, f.source?.path || '', f.line || '', f.column || ''])).trimEnd());
    } else if (cmd === 'scopes') {
      if (!top) await snapshot();
      const r = await request('scopes', { frameId: top?.id ?? 0 });
      out(boundedTable(['NAME', 'VARIABLES_REFERENCE'], (r.body?.scopes || []).map((s) => [s.name, s.variablesReference])).trimEnd());
    } else if (cmd === 'vars') {
      const ref = Number(parts[0]);
      if (!Number.isInteger(ref)) return err('invalid-args', 'usage: vars REF (REF comes from scopes)');
      const r = await request('variables', { variablesReference: ref });
      out(boundedTable(['NAME', 'VALUE'], (r.body?.variables || []).map((v) => [v.name, String(v.value ?? '').replace(/[\t\n]+/g, ' ').slice(0, 300)])).trimEnd());
    } else if (cmd === 'eval') {
      if (!parts.length) return err('invalid-args', 'usage: eval EXPR');
      const r = await request('evaluate', { expression: parts.join(' '), frameId: top?.id, context: 'repl' });
      out(`EVAL\t${String(r.body?.result ?? '').replace(/[\t\n]+/g, ' ').slice(0, 1000)}`);
    } else if (cmd === 'threads') {
      const r = await request('threads');
      out(boundedTable(['ID', 'NAME'], (r.body?.threads || []).map((t) => [t.id, t.name])).trimEnd());
    } else if (cmd === 'terminate') {
      await request('terminate', { restart: false }).catch(() => null);
      terminated = true; out('EXIT: terminated');
    } else err('invalid-args', `unknown command ${cmd}`);
  } catch (e) { err(errKind(e)); }
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  if (process.argv.includes('--help') || process.argv.includes('-h')) {
    out('DAP REPL. Commands on stdin: launch <adapter> [args] -- <program> [args] | attach 127.0.0.1:PORT | break FILE:LINE | rmbreak FILE:LINE | continue | next | stepin | stepout | pause | stack [N] | scopes | vars REF | eval EXPR | threads | terminate | quit');
    process.exit(0);
  }
  // Commands run strictly one after another so a continue never overtakes the launch handshake.
  let chain = Promise.resolve();
  const rl = createInterface({ input: process.stdin, crlfDelay: Infinity });
  rl.on('line', (l) => { chain = chain.then(() => command(l)).catch(() => {}); });
  rl.on('close', () => { chain = chain.then(() => { try { child?.kill(); } catch { /* ignore */ } process.exit(0); }); });
}
