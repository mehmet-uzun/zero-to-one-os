#!/usr/bin/env node
// selftest.mjs - offline self-test for spend.mjs. Uses a throwaway data dir
// under the OS temp dir and a fixed --now; never touches the real ledger.
//   node selftest.mjs        -> prints PASS/FAIL per case, exit 0 only if all pass
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const SPEND = path.join(path.dirname(fileURLToPath(import.meta.url)), 'spend.mjs')
const DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'spend-selftest-'))
const NOW = '2026-10-20T12:00:00'
let failed = 0
function run(...args) {
  const r = spawnSync(process.execPath, [SPEND, '--dir', DIR, '--now', NOW, ...args], { encoding: 'utf8' })
  let json = null
  try { json = JSON.parse(r.stdout) } catch { /* text mode */ }
  return { code: r.status, out: r.stdout, err: r.stderr, json }
}
function ok(name, cond, detail = '') {
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}${cond ? '' : '  ' + detail}`)
  if (!cond) failed++
}

let r = run('check', '--json')
ok('no config -> exit 2, no_config', r.code === 2 && r.json && r.json.error === 'no_config', r.out)
r = run('report', '--json')
ok('no ledger is not $0', r.code === 0 && /not \$0/.test(r.json.note || ''), r.out)
r = run('budget', 'set', '--cap', '10')
ok('budget set without --yes writes nothing', r.code === 0 && !fs.existsSync(path.join(DIR, 'config.json')))
r = run('butce', 'set', '--cap', '10', '--yes')
ok('budget set --yes writes config and ledger', r.code === 0 && fs.existsSync(path.join(DIR, 'config.json')) && fs.existsSync(path.join(DIR, 'ledger.jsonl')))
r = run('add', '--amount', '1', '--provider', 'acme')
ok('add without --basis refused', r.code === 2)
r = run('kaydet', '--amount', '4', '--basis', 'measured', '--provider', 'acme', '--tool', 'gen', '--id', 'a1', '--ts', '2026-10-19T10:00:00')
ok('add measured', r.code === 0)
run('add', '--amount', 'unavailable', '--provider', '=cmd|calc', '--id', 'a2', '--ts', '2026-10-19T11:00:00')
fs.appendFileSync(path.join(DIR, 'ledger.jsonl'), [
  { timestamp: '2026-10-18T10:00:00Z', session_id: 's1', model: 'm', input_tokens: 1, output_tokens: 1, estimated_cost_usd: 1 },
  { timestamp: '2026-10-18T11:00:00Z', session_id: 's1', model: 'm', input_tokens: 2, output_tokens: 2, estimated_cost_usd: 2 },
  { kind: 'session', ts: '2026-10-18T12:00:00Z', session_id: 's2', model: 'm', tokens: { input: 5, output: 5 }, cost_usd: 0, cost_basis: 'table' },
].map(o => JSON.stringify(o)).join('\n') + '\nnot json\n')

r = run('report', '--json')
ok('api total counts measured only', r.json && r.json.scopes.api.total_usd === 4, JSON.stringify(r.json && r.json.scopes.api))
ok('unknown amount listed, not zero', r.json && r.json.scopes.api.unavailable_rows === 1 && r.json.counted.lower_bound === true)
ok('cumulative session rows: latest wins (2, not 3)', r.json && r.json.scopes.sessions.by_label.Estimated === 2, JSON.stringify(r.json && r.json.scopes.sessions))
ok('zero cost with tokens -> Unavailable', r.json && r.json.quality.zero_cost_rows_with_tokens === 1)
ok('malformed line counted', r.json && r.json.ledger.malformed === 1)
r = run('check', '--json')
ok('check 40% -> OK level, exit 0', r.code === 0 && r.json.level === 'OK' && r.json.utilization_pct === 40, r.out)
r = run('kontrol', '--json', '--plus', '6')
ok('--plus reaching cap -> exit 1', r.code === 1 && r.json.pending.level_after === 'HARD_STOP', r.out)
run('add', '--amount', '7', '--basis', 'manual', '--provider', 'acme', '--id', 'a3', '--ts', '2026-10-20T08:00:00')
r = run('check')
ok('HARD_STOP -> exit 1 in text mode', r.code === 1 && /HARD_STOP/.test(r.out), r.out)
r = run('void', 'a3', '--reason', 'test')
r = run('check', '--json')
ok('void excludes the row, history kept', r.code === 0 && r.json.counted_usd === 4 && fs.readFileSync(path.join(DIR, 'ledger.jsonl'), 'utf8').includes('"id":"a3"'))
r = run('csv')
ok('csv neutralizes formula cells', /'=cmd\|calc/.test(r.out) && /unavailable/.test(r.out), r.out.slice(0, 400))
r = run('burn', '--bucket', '2w', '--lookback', '7d')
ok('bucket > lookback -> exit 2', r.code === 2)
r = run('anomaly', '--json')
ok('anomaly with < 3 sessions not computed', r.code === 0 && r.json.sufficient === false)
r = run('health', '--json')
ok('health exit is max of checks', r.json && r.code === Math.max(...r.json.checks.map(c => c.exit)))
// alert: unknown cap -> exit 2 and no file; warning once a month; hard stop once a day; file created on demand
const DIR2 = fs.mkdtempSync(path.join(os.tmpdir(), 'spend-selftest-alert-'))
const ALERTS = path.join(DIR2, 'ops', 'alerts.md')
function run2(now, ...args) {
  const x = spawnSync(process.execPath, [SPEND, '--dir', path.join(DIR2, 'spend'), '--now', now, ...args], { encoding: 'utf8' })
  let json = null
  try { json = JSON.parse(x.stdout) } catch { /* text mode */ }
  return { code: x.status, out: x.stdout, json }
}
const alertLines = () => (fs.existsSync(ALERTS) ? fs.readFileSync(ALERTS, 'utf8').split('\n').filter(l => /^- \[ \] \S+ \| spend \| /.test(l)) : [])
r = run2(NOW, 'alert', '--file', ALERTS, '--json')
ok('alert without config -> exit 2, nothing written', r.code === 2 && r.json.status === 'unknown' && !fs.existsSync(ALERTS), r.out)
run2(NOW, 'budget', 'set', '--cap', '10', '--thresholds', '0.5,0.8,0.9,1', '--yes')
run2(NOW, 'add', '--amount', '8.5', '--basis', 'manual', '--provider', 'acme', '--id', 'b1', '--ts', '2026-10-19T09:00:00')
r = run2(NOW, 'alarm', '--file', ALERTS, '--json')
ok('alert at 85% creates the file with one warning line', r.code === 0 && r.json.written && alertLines().length === 1 && /warning\]$/.test(alertLines()[0]), r.out)
r = run2('2026-10-25T12:00:00', 'alert', '--file', ALERTS, '--json')
ok('warning only once a month', r.code === 0 && r.json.duplicate && alertLines().length === 1, r.out)
run2(NOW, 'add', '--amount', '2', '--basis', 'manual', '--provider', 'acme', '--id', 'b2', '--ts', '2026-10-20T08:00:00')
r = run2(NOW, 'alert', '--file', ALERTS, '--json')
const r2 = run2('2026-10-20T18:00:00', 'alert', '--file', ALERTS, '--json')
const r3 = run2('2026-10-21T09:00:00', 'alert', '--file', ALERTS, '--json')
ok('hard stop once a day, exit 1', r.code === 1 && r.json.written && r2.json.duplicate && r3.json.written && alertLines().length === 3 &&
  alertLines().filter(l => /stop\]$/.test(l)).length === 2, JSON.stringify([r.json, r2.json, r3.json]))

r = run('fly')
ok('unknown command -> exit 2', r.code === 2)

console.log(failed ? `\n${failed} FAILED (data dir kept: ${DIR})` : `\nall passed (temp dir: ${DIR})`)
process.exit(failed ? 1 : 0)
