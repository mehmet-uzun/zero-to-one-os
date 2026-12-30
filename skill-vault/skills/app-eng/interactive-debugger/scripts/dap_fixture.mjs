#!/usr/bin/env node
// Fake DAP adapter (stdio) with canned answers, for smoke-testing dap_probe.mjs without a real debugger.
// A source path containing "unverified" gets unverified breakpoints.
import { stdin, stdout } from 'node:process';

let seq = 1, buf = Buffer.alloc(0);
const send = (m) => { const b = Buffer.from(JSON.stringify(m)); stdout.write(Buffer.concat([Buffer.from(`Content-Length: ${b.length}\r\n\r\n`), b])); };
const reply = (r, body = {}, success = true) => send({ type: 'response', seq: seq++, request_seq: r.seq, success, command: r.command, body });
const event = (name, body = {}) => send({ type: 'event', seq: seq++, event: name, body });

function handle(r) {
  const a = r.arguments || {};
  switch (r.command) {
    case 'initialize': reply(r, { supportsConfigurationDoneRequest: true }); event('initialized'); break;
    case 'launch': case 'attach': case 'configurationDone': reply(r); break;
    case 'setBreakpoints':
      reply(r, { breakpoints: (a.breakpoints || []).map((b, i) => ({ id: i + 1, verified: !String(a.source?.path).includes('unverified'), line: b.line })) }); break;
    case 'continue': reply(r, { allThreadsContinued: true }); event('stopped', { reason: 'breakpoint', threadId: 1 }); break;
    case 'next': case 'stepIn': case 'stepOut': reply(r); event('stopped', { reason: 'step', threadId: 1 }); break;
    case 'pause': reply(r); event('stopped', { reason: 'pause', threadId: 1 }); break;
    case 'threads': reply(r, { threads: [{ id: 1, name: 'main' }] }); break;
    case 'stackTrace': reply(r, { stackFrames: [{ id: 42, name: 'main', source: { path: '/tmp/program.py' }, line: 12, column: 3 }] }); break;
    case 'scopes': reply(r, { scopes: [{ name: 'Locals', variablesReference: 7 }] }); break;
    case 'variables': reply(r, { variables: Array.from({ length: 250 }, (_, i) => ({ name: `v${i + 1}`, value: String(i + 1) })) }); break;
    case 'evaluate': reply(r, { result: '42' }); break;
    case 'terminate': reply(r); event('terminated'); break;
    default: reply(r, {}, false);
  }
}
stdin.on('data', (c) => {
  buf = Buffer.concat([buf, c]);
  for (;;) {
    const end = buf.indexOf('\r\n\r\n');
    if (end < 0) return;
    const m = /Content-Length:\s*(\d+)/i.exec(buf.subarray(0, end).toString());
    if (!m) { buf = buf.subarray(end + 4); continue; }
    const start = end + 4, len = Number(m[1]);
    if (buf.length < start + len) return;
    const body = buf.subarray(start, start + len);
    buf = buf.subarray(start + len);
    try { handle(JSON.parse(body.toString('utf8'))); } catch { /* controlled input */ }
  }
});
