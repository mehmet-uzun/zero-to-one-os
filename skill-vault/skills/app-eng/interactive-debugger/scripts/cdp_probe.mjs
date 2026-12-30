#!/usr/bin/env node
// Scripted breakpoints and profiles for a Node.js inspector target, without a TTY.
//
// Start the target with the inspector bound to localhost, for example:
//   node --inspect-brk=127.0.0.1:9229 app.js          (paused until a client runs it)
//   kill -USR1 <pid>                                   (enable inspector on a running process)
//
// Breakpoint mode (one JSON line per hit on stdout, then the target keeps running):
//   node cdp_probe.mjs --port 9229 --break 'app\.js$:42' [--break 'REGEX:LINE:COND'] \
//        [--eval 'expr'] [--max-hits 5] [--timeout 30] [--pause-on-exceptions uncaught]
// Profile modes:
//   node cdp_probe.mjs --port 9229 --cpu-profile out.cpuprofile [--duration 5]
//   node cdp_probe.mjs --port 9229 --heap-snapshot out.heapsnapshot
// Target selection: --ws ws://127.0.0.1:9229/<id> overrides --port; with several
// targets on one port, pass --match <substring of url or title>.
//
// Requires Node 22+ (built-in WebSocket and fetch). No npm packages.
// Exit codes: 0 done, 1 runtime error, 2 usage or target selection error, 3 timeout.
import { writeFileSync } from 'node:fs';

function parseArgs(argv) {
  const o = { host: '127.0.0.1', port: 9229, breaks: [], evals: [], maxHits: 5, timeout: 30,
    depth: 8, maxlen: 200, pauseOnExceptions: 'none', duration: 5 };
  const need = (i) => { if (i + 1 >= argv.length) usage(`missing value for ${argv[i]}`); return argv[i + 1]; };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--host') o.host = need(i++);
    else if (a === '--port') o.port = Number(need(i++));
    else if (a === '--ws') o.ws = need(i++);
    else if (a === '--match') o.match = need(i++);
    else if (a === '--break') o.breaks.push(need(i++));
    else if (a === '--eval') o.evals.push(need(i++));
    else if (a === '--max-hits') o.maxHits = Number(need(i++));
    else if (a === '--timeout') o.timeout = Number(need(i++));
    else if (a === '--depth') o.depth = Number(need(i++));
    else if (a === '--maxlen') o.maxlen = Number(need(i++));
    else if (a === '--pause-on-exceptions') o.pauseOnExceptions = need(i++);
    else if (a === '--cpu-profile') o.cpuProfile = need(i++);
    else if (a === '--duration') o.duration = Number(need(i++));
    else if (a === '--heap-snapshot') o.heapSnapshot = need(i++);
    else if (a === '-h' || a === '--help') usage();
    else usage(`unknown argument ${a}`);
  }
  const loopback = (h) => ['127.0.0.1', 'localhost', '::1', '[::1]'].includes(h);
  if (!loopback(o.host)) usage('--host must be a loopback address (inspector ports allow code execution)');
  if (o.ws) {
    let wsHost = '';
    try { wsHost = new URL(o.ws).hostname; } catch { /* handled below */ }
    if (!loopback(wsHost)) usage('--ws must point at 127.0.0.1, localhost or ::1');
  }
  if (!['none', 'uncaught', 'all'].includes(o.pauseOnExceptions)) usage('--pause-on-exceptions: none|uncaught|all');
  if (!o.cpuProfile && !o.heapSnapshot && o.breaks.length === 0 && o.pauseOnExceptions === 'none') {
    usage('give --break, --pause-on-exceptions, --cpu-profile or --heap-snapshot');
  }
  return o;
}

function usage(msg) {
  if (msg) console.error(`cdp_probe: ${msg}`);
  console.error('usage: cdp_probe.mjs [--port N|--ws URL] [--match S] --break REGEX:LINE[:COND] ' +
    '[--eval EXPR] [--max-hits N] [--timeout S] [--pause-on-exceptions none|uncaught|all] ' +
    '| --cpu-profile FILE [--duration S] | --heap-snapshot FILE');
  process.exit(2);
}

const emit = (event) => process.stdout.write(JSON.stringify(event) + '\n');

async function resolveTarget(o) {
  if (o.ws) return o.ws;
  let list;
  try {
    const res = await fetch(`http://${o.host}:${o.port}/json/list`);
    list = await res.json();
  } catch (err) {
    console.error(`cdp_probe: no inspector at ${o.host}:${o.port} (${err.cause?.code ?? err.message})`);
    process.exit(2);
  }
  const matches = list.filter((t) => !o.match || String(t.url).includes(o.match) || String(t.title).includes(o.match));
  if (matches.length !== 1) {
    console.error(`cdp_probe: expected exactly one target, found ${matches.length}; use --match or --ws`);
    for (const t of list) console.error(`  ${t.webSocketDebuggerUrl}  ${t.title}  ${t.url}`);
    process.exit(2);
  }
  return matches[0].webSocketDebuggerUrl;
}

function connect(url) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(url);
    const pending = new Map();
    const handlers = new Map();
    let nextId = 1;
    const client = {
      send(method, params = {}) {
        const id = nextId++;
        ws.send(JSON.stringify({ id, method, params }));
        return new Promise((ok, fail) => pending.set(id, { ok, fail, method }));
      },
      on(method, fn) { handlers.set(method, fn); },
      close() { try { ws.close(); } catch { /* already closed */ } },
      closed: new Promise((done) => ws.addEventListener('close', () => done())),
    };
    ws.addEventListener('open', () => resolve(client));
    ws.addEventListener('error', (e) => reject(new Error(e.message || 'websocket error')));
    ws.addEventListener('message', (e) => {
      const msg = JSON.parse(typeof e.data === 'string' ? e.data : Buffer.from(e.data).toString());
      if (msg.id && pending.has(msg.id)) {
        const p = pending.get(msg.id);
        pending.delete(msg.id);
        if (msg.error) p.fail(new Error(`${p.method}: ${msg.error.message}`));
        else p.ok(msg.result);
      } else if (msg.method && handlers.has(msg.method)) {
        Promise.resolve(handlers.get(msg.method)(msg.params)).catch((err) => emit({ event: 'error', message: String(err) }));
      }
    });
  });
}

function preview(p) {
  const body = p.properties.map((x) => (p.subtype === 'array' ? x.value : `${x.name}: ${x.value}`)).join(', ');
  const more = p.overflow ? ', ...' : '';
  return p.subtype === 'array' ? `[${body}${more}]` : `${p.description === 'Object' ? '' : p.description + ' '}{${body}${more}}`;
}

function show(remote, maxlen) {
  if (!remote) return 'undefined';
  let text;
  if ('value' in remote) text = typeof remote.value === 'object' || typeof remote.value === 'string' ? JSON.stringify(remote.value) : String(remote.value);
  else if (remote.unserializableValue) text = remote.unserializableValue;
  else if (remote.preview) text = preview(remote.preview);
  else text = remote.description ?? remote.type;
  return text.length > maxlen ? text.slice(0, Math.max(maxlen - 3, 1)) + '...' : text;
}

async function runBreakpoints(c, o) {
  let hits = 0;
  let finished = false;
  const bpIds = [];
  const resolved = new Set();
  let finish;
  const done = new Promise((r) => { finish = r; });

  const scripts = new Map(); // scriptId -> url (CallFrame.url is empty on current V8)
  const urlOf = (f) => scripts.get(f.location.scriptId) || f.url || '';
  c.on('Debugger.scriptParsed', ({ scriptId, url }) => scripts.set(scriptId, url));
  c.on('Debugger.breakpointResolved', ({ breakpointId }) => resolved.add(breakpointId));
  // The script ran to completion; Node then waits for the debugger to disconnect.
  c.on('Runtime.executionContextDestroyed', () => finish('target-finished'));
  c.on('Debugger.paused', async ({ callFrames, reason, hitBreakpoints = [], data }) => {
    const isException = reason === 'exception' || reason === 'promiseRejection';
    if (finished || (hitBreakpoints.length === 0 && !isException)) {
      await c.send('Debugger.resume'); // break-on-start of --inspect-brk, or a stray pause
      return;
    }
    const top = callFrames[0];
    const locals = {};
    for (const scope of top.scopeChain) {
      if (!['local', 'closure', 'block', 'catch'].includes(scope.type)) continue;
      const { result } = await c.send('Runtime.getProperties', { objectId: scope.object.objectId, ownProperties: true, generatePreview: true });
      for (const p of result) if (!(p.name in locals)) locals[p.name] = show(p.value, o.maxlen);
    }
    const evals = {};
    for (const expression of o.evals) {
      const args = { callFrameId: top.callFrameId, expression, silent: true, returnByValue: true };
      // returnByValue fails for cyclic or huge objects; fall back to a preview.
      const r = await c.send('Debugger.evaluateOnCallFrame', args)
        .catch(() => c.send('Debugger.evaluateOnCallFrame', { ...args, returnByValue: false, generatePreview: true }));
      evals[expression] = r.exceptionDetails
        ? `<error: ${show(r.result, o.maxlen).split('\n')[0]}>`
        : show(r.result, o.maxlen);
    }
    hits += 1;
    emit({
      event: isException ? 'exception' : 'break', hit: hits, reason,
      exception: isException ? show(data, o.maxlen) : undefined,
      url: urlOf(top), line: top.location.lineNumber + 1, column: top.location.columnNumber + 1,
      function: top.functionName || '(anonymous)',
      stack: callFrames.filter((f) => !urlOf(f).startsWith('node:internal')).slice(0, o.depth)
        .map((f) => ({ url: urlOf(f), line: f.location.lineNumber + 1, function: f.functionName || '(anonymous)' })),
      locals, eval: evals,
    });
    if (hits >= o.maxHits) {
      finished = true;
      for (const id of bpIds) await c.send('Debugger.removeBreakpoint', { breakpointId: id });
      await c.send('Debugger.setPauseOnExceptions', { state: 'none' });
    }
    await c.send('Debugger.resume');
    if (finished) finish('max-hits');
  });

  await c.send('Runtime.enable');
  await c.send('Debugger.enable');
  for (const spec of o.breaks) {
    const m = /^(.+?):(\d+)(?::(.+))?$/.exec(spec);
    if (!m) usage(`bad --break ${spec} (want REGEX:LINE[:COND])`);
    const r = await c.send('Debugger.setBreakpointByUrl', {
      urlRegex: m[1], lineNumber: Number(m[2]) - 1, columnNumber: 0, condition: m[3] ?? '',
    });
    bpIds.push(r.breakpointId);
    if (r.locations.length) resolved.add(r.breakpointId);
  }
  await c.send('Debugger.setPauseOnExceptions', { state: o.pauseOnExceptions });
  await c.send('Runtime.runIfWaitingForDebugger');

  const timer = setTimeout(() => finish('timeout'), o.timeout * 1000);
  const why = await Promise.race([done, c.closed.then(() => 'target-closed')]);
  clearTimeout(timer);
  if (why === 'timeout') {
    // Leave the target running, never paused, before detaching.
    for (const id of bpIds) await c.send('Debugger.removeBreakpoint', { breakpointId: id }).catch(() => {});
    await c.send('Debugger.resume').catch(() => {});
  }
  const unresolved = bpIds.filter((id) => !resolved.has(id));
  emit({ event: 'end', reason: why, hits, unresolvedBreakpoints: unresolved });
  return why === 'timeout' ? 3 : 0;
}

async function runCpuProfile(c, o) {
  await c.send('Profiler.enable');
  await c.send('Profiler.start');
  await c.send('Runtime.runIfWaitingForDebugger');
  await new Promise((r) => setTimeout(r, o.duration * 1000));
  const { profile } = await c.send('Profiler.stop');
  writeFileSync(o.cpuProfile, JSON.stringify(profile));
  emit({ event: 'cpu-profile', file: o.cpuProfile, nodes: profile.nodes.length, seconds: o.duration });
  return 0;
}

async function runHeapSnapshot(c, o) {
  const chunks = [];
  c.on('HeapProfiler.addHeapSnapshotChunk', ({ chunk }) => chunks.push(chunk));
  await c.send('HeapProfiler.enable');
  await c.send('HeapProfiler.takeHeapSnapshot', { reportProgress: false });
  writeFileSync(o.heapSnapshot, chunks.join(''));
  emit({ event: 'heap-snapshot', file: o.heapSnapshot, bytes: chunks.reduce((n, s) => n + s.length, 0) });
  return 0;
}

const o = parseArgs(process.argv.slice(2));
if (typeof WebSocket === 'undefined') {
  console.error('cdp_probe: needs Node 22+ (global WebSocket)');
  process.exit(2);
}
let code = 1;
try {
  const c = await connect(await resolveTarget(o));
  if (o.cpuProfile) code = await runCpuProfile(c, o);
  else if (o.heapSnapshot) code = await runHeapSnapshot(c, o);
  else code = await runBreakpoints(c, o);
  c.close();
} catch (err) {
  console.error(`cdp_probe: ${err.message}`);
}
process.exit(code);
