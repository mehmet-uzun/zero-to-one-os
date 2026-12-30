#!/usr/bin/env node
/**
 * spend.mjs - local, append-only spend ledger.
 *
 * Subcommands (Turkish aliases in brackets):
 *   report [rapor]        spend summary for a period, every amount labeled
 *   csv                   export rows (formula-safe cells)
 *   add [kaydet]          append a paid API / service charge
 *   void [iptal]          mark a charge void or refunded (appends a status row; never deletes)
 *   check [kontrol]       monthly cap ladder; exit 1 at HARD_STOP, 2 on config or data error
 *   projection [projeksiyon]  month-end forecast and days until 75/90/100 percent
 *   burn [ivme]           latest bucket vs prior mean (acceleration alert)
 *   anomaly [aykiri]      median/MAD outlier sessions or calls
 *   health [saglik]       check + burn + anomaly + projection, exit = max
 *   alert [alarm]         one alert line per level: warning once a month, hard stop once a day
 *   budget [butce]        show, or set the cap and policy (dry run unless --yes)
 *   sync-sessions [senkron]  backfill LLM session snapshots from local transcripts
 *
 * Data dir: --dir, else $SPEND_DIR, else ~/.claude/spend
 *   config.json   cap and policy (written only by `budget set --yes`)
 *   ledger.jsonl  append-only rows (see references/ledger-schema.md)
 *   prices.json   optional, dated, user-maintained token prices
 *
 * --legacy-file <path> (check, add): a legacy budget file {monthly_cap_usd, alert_thresholds, entries[{period,
 *   amount_usd}]} is the single budget source instead of config.json and ledger.jsonl (profile budget.legacy_file).
 *
 * Local files only, no network. Exit codes: 0 ok, 1 alert, 2 config/usage/data error.
 * Amount labels: Measured, Estimated, Extrapolated, Unavailable. Unknown is never $0.
 */

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import crypto from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

// ---------------------------------------------------------------------------
// CLI plumbing
// ---------------------------------------------------------------------------
class CliError extends Error {
  constructor(message, code = 'usage', exit = 2) {
    super(message)
    this.code = code
    this.exit = exit
  }
}
const usage = msg => {
  throw new CliError(msg, 'usage', 2)
}

const ALIASES = {
  rapor: 'report', kaydet: 'add', iptal: 'void', kontrol: 'check', projeksiyon: 'projection',
  ivme: 'burn', aykiri: 'anomaly', saglik: 'health', butce: 'budget', senkron: 'sync-sessions', alarm: 'alert',
}
const COMMANDS = new Set(['report', 'csv', 'add', 'void', 'check', 'projection', 'burn', 'anomaly',
  'health', 'budget', 'sync-sessions', 'alert', 'help'])
const BOOL_FLAGS = new Set(['json', 'yes', 'dry-run', 'help'])

function parseArgs(list) {
  const pos = []
  const o = {}
  for (let i = 0; i < list.length; i++) {
    const a = list[i]
    if (a.startsWith('--')) {
      const body = a.slice(2)
      const eq = body.indexOf('=')
      if (eq !== -1) { o[body.slice(0, eq)] = body.slice(eq + 1); continue }
      if (BOOL_FLAGS.has(body)) { o[body] = true; continue }
      const v = list[i + 1]
      if (v === undefined || v.startsWith('--')) usage(`--${body} needs a value`)
      o[body] = v
      i++
    } else pos.push(a)
  }
  return { pos, o }
}

const RAW = process.argv.slice(2)
const JSON_MODE = RAW.includes('--json')
// Set in init() inside the try block, so a bad flag exits 2 (usage), never 1 (alert).
let POS, OPT, NOW, DIR, CONFIG_FILE, LEDGER_FILE, PRICES_FILE

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------
const DAY = 86400000
const VOID_STATUSES = new Set(['void', 'refunded'])
const LABELS = ['Measured', 'Estimated', 'Extrapolated']
const BASIS_LABEL = {
  measured: 'Measured', manual: 'Measured', provider: 'Measured',
  harness: 'Estimated', table: 'Estimated', estimated: 'Estimated',
  extrapolated: 'Extrapolated',
}
const ADD_BASES = new Set(['measured', 'manual', 'estimated', 'extrapolated'])

function num(v) {
  const n = typeof v === 'string' && v.trim() !== '' ? Number(v) : v
  return typeof n === 'number' && Number.isFinite(n) ? n : null
}
function nonNeg(v) {
  const n = num(v)
  return n !== null && n >= 0 ? n : null
}
const r6 = n => (n === null || n === undefined ? null : Math.round(n * 1e6) / 1e6)
function usd(n) {
  if (n === null || n === undefined) return 'unavailable'
  const a = Math.abs(n)
  return (n < 0 ? '-$' : '$') + (a < 1 ? a.toFixed(4) : a.toFixed(2))
}
function pad2(n) { return String(n).padStart(2, '0') }
function localDay(d) {
  const x = new Date(d)
  return `${x.getFullYear()}-${pad2(x.getMonth() + 1)}-${pad2(x.getDate())}`
}
function monthKey(d) { return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}` }
function startOfDay(d) { const x = new Date(d); x.setHours(0, 0, 0, 0); return x }
function addDays(d, n) { const x = new Date(d); x.setDate(x.getDate() + n); return x }
function monthStart(d) { return new Date(d.getFullYear(), d.getMonth(), 1) }
function nextMonthStart(d) { return new Date(d.getFullYear(), d.getMonth() + 1, 1) }
function clean(s, max = 64) {
  const flat = String(s ?? '').replace(/[\u0000-\u001f\u007f-\u009f]+/g, ' ').trim()
  return flat.length > max ? flat.slice(0, max - 1) + '…' : flat
}
function parseDuration(spec, what) {
  const m = /^(\d+)([hdwm])$/.exec(String(spec))
  if (!m || parseInt(m[1], 10) < 1) usage(`${what} must look like 24h, 7d, 2w or 1m; got "${spec}"`)
  return parseInt(m[1], 10) * { h: 3600000, d: DAY, w: 7 * DAY, m: 30 * DAY }[m[2]]
}
function md(headers, rows) {
  const out = [`| ${headers.join(' | ')} |`, `|${headers.map(() => '---').join('|')}|`]
  for (const r of rows) out.push(`| ${r.map(c => String(c).replace(/\|/g, '/')).join(' | ')} |`)
  return out.join('\n')
}
function emit(obj, text) {
  if (JSON_MODE) process.stdout.write(JSON.stringify(obj, null, 2) + '\n')
  else process.stdout.write(text.replace(/\n*$/, '\n'))
}

function init() {
  ;({ pos: POS, o: OPT } = parseArgs(RAW))
  NOW = new Date(OPT.now || Date.now())
  if (isNaN(NOW)) usage(`--now must be an ISO timestamp; got "${OPT.now}"`)
  DIR = path.resolve(OPT.dir || process.env.SPEND_DIR || path.join(os.homedir(), '.claude', 'spend'))
  CONFIG_FILE = path.join(DIR, 'config.json')
  LEDGER_FILE = path.join(DIR, 'ledger.jsonl')
  PRICES_FILE = path.join(DIR, 'prices.json')
}
const SCOPES = new Set(['counted', 'api', 'sessions', 'all'])
function scopeOpt(dflt) {
  const s = OPT.scope || dflt
  if (!SCOPES.has(s)) usage(`--scope must be one of ${[...SCOPES].join(', ')}`)
  return s
}
// 0, null or absent disables an alert; anything else must be valid.
function alertSetting(v) {
  const n = num(v)
  return n && n > 0 ? n : null
}

// ---------------------------------------------------------------------------
// Files: safe writes
// ---------------------------------------------------------------------------
function refuseSymlink(file) {
  let st
  try { st = fs.lstatSync(file) } catch { return }
  if (st.isSymbolicLink()) throw new CliError(`${file} is a symlink; refusing to write through it`, 'symlink', 2)
}
function ensureDir() { fs.mkdirSync(DIR, { recursive: true, mode: 0o700 }) }
function appendRows(rows) {
  if (!rows.length) return
  ensureDir()
  refuseSymlink(LEDGER_FILE)
  let prefix = ''
  try {
    const st = fs.statSync(LEDGER_FILE)
    if (st.size > 0) {
      const fd0 = fs.openSync(LEDGER_FILE, 'r')
      const b = Buffer.alloc(1)
      fs.readSync(fd0, b, 0, 1, st.size - 1)
      fs.closeSync(fd0)
      if (b[0] !== 0x0a) prefix = '\n' // a torn last line must not swallow ours
    }
  } catch { /* new file */ }
  const fd = fs.openSync(LEDGER_FILE, fs.constants.O_WRONLY | fs.constants.O_APPEND | fs.constants.O_CREAT, 0o600)
  try { fs.writeSync(fd, prefix + rows.map(r => JSON.stringify(r)).join('\n') + '\n') } finally { fs.closeSync(fd) }
}
function writePrivate(file, text) {
  refuseSymlink(file)
  const write = () => fs.writeFileSync(file, text, { mode: 0o600, flag: 'wx' })
  try { write() } catch (e) {
    if (e.code !== 'EEXIST') throw e
    fs.unlinkSync(file)
    write()
  }
}

// ---------------------------------------------------------------------------
// Config
// ---------------------------------------------------------------------------
const DEFAULT_THRESHOLDS = { info: 0.5, warning: 0.75, critical: 0.9, hard_stop: 1.0 }
function validateThresholds(t) {
  const keys = ['info', 'warning', 'critical', 'hard_stop']
  for (const k of keys) {
    const v = num(t[k])
    if (v === null || v <= 0 || v > 2) return `thresholds.${k} must be a number in (0, 2]`
  }
  if (!(t.info < t.warning && t.warning < t.critical && t.critical <= t.hard_stop))
    return 'thresholds must rise: info < warning < critical <= hard_stop'
  return null
}
function loadConfig() {
  let raw
  try { raw = fs.readFileSync(CONFIG_FILE, 'utf8') } catch (e) {
    if (e.code === 'ENOENT') return { ok: false, error: 'no_config', detail: `no config at ${CONFIG_FILE}; run: budget set --cap <usd>` }
    return { ok: false, error: 'invalid_config', detail: `cannot read ${CONFIG_FILE}: ${e.code}` }
  }
  let c
  try { c = JSON.parse(raw) } catch { return { ok: false, error: 'invalid_config', detail: `${CONFIG_FILE} is not valid JSON` } }
  if (!c || typeof c !== 'object' || Array.isArray(c)) return { ok: false, error: 'invalid_config', detail: 'config must be a JSON object' }
  const cap = num(c.monthly_cap_usd)
  if (cap === null || cap <= 0) return { ok: false, error: 'invalid_config', detail: 'monthly_cap_usd must be a positive number', raw: c }
  const thresholds = { ...DEFAULT_THRESHOLDS, ...(c.thresholds || {}) }
  const terr = validateThresholds(thresholds)
  if (terr) return { ok: false, error: 'invalid_config', detail: terr, raw: c }
  return {
    ok: true,
    raw: c,
    cap,
    thresholds,
    include_llm_sessions: c.include_llm_sessions === true,
    burn: { bucket: '1d', lookback: '14d', alert_pct: 100, ...(c.burn || {}) },
    anomaly: { since: '30d', threshold: 3.5, alert_outliers: 1, ...(c.anomaly || {}) },
    projection: { window: '7d', ...(c.projection || {}) },
    price_max_age_days: num(c.price_max_age_days) ?? 90,
  }
}

// ---------------------------------------------------------------------------
// Ledger
// ---------------------------------------------------------------------------
function parseTs(o) {
  for (const k of ['ts', 'timestamp', 'captured_at', 'capturedAt', 'ended_at', 'endedAt']) {
    if (o[k]) {
      const t = Date.parse(o[k])
      if (!isNaN(t)) return t
    }
  }
  return null
}
function tokensOf(src) {
  const t = src && typeof src.tokens === 'object' && src.tokens ? src.tokens : src || {}
  const g = (...ks) => { for (const k of ks) { const n = nonNeg(t[k]); if (n !== null) return n } return 0 }
  const cw1h = g('cache_write_1h', 'cache_creation_1h')
  const cw5m = g('cache_write_5m', 'cache_creation_5m')
  const cwAll = g('cache_write', 'cache_write_tokens', 'cache_creation_input_tokens')
  return {
    input: g('input', 'input_tokens'),
    output: g('output', 'output_tokens'),
    cache_write_5m: cw5m || Math.max(0, cwAll - cw1h),
    cache_write_1h: cw1h,
    cache_read: g('cache_read', 'cache_read_tokens', 'cache_read_input_tokens'),
  }
}
const totalTokens = t => t.input + t.output + t.cache_write_5m + t.cache_write_1h + t.cache_read
function kindOf(o) {
  if (typeof o.kind === 'string') return o.kind
  if (o.session_id || o.sessionId) return 'session' // legacy cumulative snapshot rows
  if (o.provider || o.tool || o.amount_usd !== undefined) return 'api'
  return null
}

function loadLedger() {
  const res = {
    file: LEDGER_FILE, exists: false, lines: 0, malformed: 0, unusable: 0, firstTs: null,
    sessions: new Map(), sessionRows: 0, api: [], apiIds: new Set(), statuses: new Map(), configChanges: 0,
  }
  let text
  try { text = fs.readFileSync(LEDGER_FILE, 'utf8'); res.exists = true } catch (e) {
    if (e.code === 'ENOENT') return res
    throw new CliError(`cannot read ledger ${LEDGER_FILE}: ${e.code}`, 'ledger_unreadable', 2)
  }
  text.split('\n').forEach((line, i) => {
    if (!line.trim()) return
    res.lines++
    let o
    try { o = JSON.parse(line) } catch { res.malformed++; return }
    if (!o || typeof o !== 'object' || Array.isArray(o)) { res.malformed++; return }
    const kind = kindOf(o)
    const ts = parseTs(o)
    if (ts !== null && (res.firstTs === null || ts < res.firstTs)) res.firstTs = ts
    if (kind === 'session') {
      const id = String(o.session_id || o.sessionId || '')
      if (!id || ts === null) { res.unusable++; return }
      res.sessionRows++
      const bm = o.by_model || o.byModel
      const row = {
        kind: 'session', id, ts, line: i + 1,
        model: typeof o.model === 'string' ? o.model : null,
        by_model: bm && typeof bm === 'object' ? Object.fromEntries(Object.entries(bm).map(([m, v]) => [m, tokensOf(v)])) : null,
        tokens: tokensOf(o),
        cost: nonNeg(o.cost_usd ?? o.estimated_cost_usd ?? o.total_cost_usd),
        basis: typeof o.cost_basis === 'string' ? o.cost_basis.toLowerCase() : null,
        source: typeof o.source === 'string' ? o.source : 'hook',
        price_as_of: o.price_as_of || null,
        unpriced_models: Array.isArray(o.unpriced_models) ? o.unpriced_models.map(x => String(x)) : [],
      }
      // Rows are cumulative per session: keep the LATEST, never sum them.
      const prev = res.sessions.get(id)
      if (!prev || ts >= prev.ts) res.sessions.set(id, row)
      return
    }
    if (kind === 'api') {
      if (ts === null) { res.unusable++; return }
      const basis = o.cost_basis ?? o.basis
      const row = {
        kind: 'api', id: String(o.id || `line-${i + 1}`), ts, line: i + 1,
        provider: clean(o.provider || o.service || '(unknown)'), tool: clean(o.tool || o.skill || ''),
        cost: nonNeg(o.amount_usd ?? o.cost_usd), basis: typeof basis === 'string' ? basis.toLowerCase() : null,
        note: typeof o.note === 'string' ? clean(o.note, 200) : '',
        session_id: o.session_id ? String(o.session_id) : null,
      }
      res.api.push(row)
      res.apiIds.add(row.id)
      return
    }
    if (kind === 'status') {
      const ref = String(o.ref || '')
      if (!ref || ts === null) { res.unusable++; return }
      const prev = res.statuses.get(ref)
      if (!prev || ts >= prev.ts) res.statuses.set(ref, { status: String(o.status || '').toLowerCase(), ts, reason: o.reason || '' })
      return
    }
    if (kind === 'config_change') { res.configChanges++; return }
    res.unusable++
  })
  return res
}

// ---------------------------------------------------------------------------
// Prices (optional, dated, never hard-coded here)
// ---------------------------------------------------------------------------
function loadPrices(maxAgeDays = 90) {
  let raw
  try { raw = fs.readFileSync(PRICES_FILE, 'utf8') } catch (e) {
    if (e.code === 'ENOENT') return { exists: false, file: PRICES_FILE }
    return { exists: true, file: PRICES_FILE, error: `cannot read: ${e.code}` }
  }
  let p
  try { p = JSON.parse(raw) } catch { return { exists: true, file: PRICES_FILE, error: 'not valid JSON' } }
  const asOf = Date.parse(p.as_of)
  if (isNaN(asOf)) return { exists: true, file: PRICES_FILE, error: 'as_of must be a YYYY-MM-DD date' }
  const age = Math.floor((NOW - asOf) / DAY)
  return {
    exists: true, file: PRICES_FILE, as_of: p.as_of, age_days: age, stale: age > maxAgeDays,
    models: p.models && typeof p.models === 'object' ? p.models : {},
  }
}
function rateFor(prices, model) {
  if (!prices || !prices.models || !model) return null
  if (prices.models[model]) return prices.models[model]
  let best = null
  for (const k of Object.keys(prices.models)) if (model.startsWith(k) && (!best || k.length > best.length)) best = k
  return best ? prices.models[best] : null
}
function priceTokens(t, rate) {
  let total = 0
  for (const k of ['input', 'output', 'cache_write_5m', 'cache_write_1h', 'cache_read']) {
    if (!t[k]) continue
    const r = nonNeg(rate[k])
    if (r === null) return null // a needed rate is missing: unpriced, never zero
    total += (t[k] * r) / 1e6
  }
  return total
}
function priceByModel(entries, prices) {
  let total = 0
  let priced = 0
  const unpriced = []
  for (const [m, t] of entries) {
    const n = totalTokens(t)
    if (!n) continue
    const r = rateFor(prices, m)
    const c = r ? priceTokens(t, r) : null
    if (c === null) unpriced.push({ name: m, tokens: n })
    else { total += c; priced++ }
  }
  return { usd: priced ? total : null, unpriced }
}
function dominantModel(row) {
  if (row.by_model) {
    let best = null
    for (const [m, t] of Object.entries(row.by_model)) if (!best || totalTokens(t) > best[1]) best = [m, totalTokens(t)]
    if (best) return best[0]
  }
  return row.model || '(unknown model)'
}

// ---------------------------------------------------------------------------
// Amounts with labels
// ---------------------------------------------------------------------------
function labelFor(cost, basis) {
  if (cost === null) return 'Unavailable'
  return BASIS_LABEL[basis || ''] || 'Estimated' // unlabeled amounts are never shown as Measured
}
function sessionAmount(row, prices) {
  const toks = totalTokens(row.tokens)
  if (row.cost !== null && !(row.cost === 0 && toks > 0)) {
    return {
      usd: row.cost, label: labelFor(row.cost, row.basis), basis: row.basis || 'unlabeled',
      unpriced: row.unpriced_models.map(n => ({ name: n, tokens: null })),
    }
  }
  const zeroWithTokens = row.cost === 0 && toks > 0
  if (prices && prices.exists && !prices.error) {
    const entries = row.by_model ? Object.entries(row.by_model) : [[row.model || '(unknown model)', row.tokens]]
    const p = priceByModel(entries, prices)
    if (p.usd !== null) return { usd: p.usd, label: 'Estimated', basis: 'table', unpriced: p.unpriced, zeroWithTokens }
    return { usd: null, label: 'Unavailable', basis: null, unpriced: p.unpriced, zeroWithTokens }
  }
  return { usd: null, label: 'Unavailable', basis: null, unpriced: [{ name: dominantModel(row), tokens: toks }], zeroWithTokens }
}
function apiAmount(row) {
  return { usd: row.cost, label: labelFor(row.cost, row.basis), basis: row.basis || 'unlabeled', unpriced: [] }
}

function newBucket() {
  return { rows: 0, total: 0, by_label: { Measured: 0, Estimated: 0, Extrapolated: 0 }, unavailable: 0, partial: 0, unlabeled: 0, items: [] }
}
function addTo(b, amount, row) {
  b.rows++
  b.items.push({ row, amount })
  if (amount.usd === null) { b.unavailable++; return }
  if (amount.unpriced && amount.unpriced.length) b.partial++ // priced, but some models were not
  b.total += amount.usd
  b.by_label[amount.label] += amount.usd
  if (amount.basis === 'unlabeled') b.unlabeled++
}

function collect(ctx, start, end) {
  const { ledger, prices, cfg } = ctx
  const includeLlm = !!(cfg && cfg.ok && cfg.include_llm_sessions)
  const out = { start, end, include_llm_sessions: includeLlm, sessions: newBucket(), api: newBucket(), voided: 0, zeroWithTokens: 0, empty: 0, unpriced: new Map() }
  const noteUnpriced = (kind, list) => {
    for (const u of list) {
      const k = `${kind}:${u.name}`
      const e = out.unpriced.get(k) || { kind, name: u.name, rows: 0, tokens: null } // null = unknown, never 0
      e.rows++
      if (u.tokens) e.tokens = (e.tokens || 0) + u.tokens
      out.unpriced.set(k, e)
    }
  }
  for (const row of ledger.sessions.values()) {
    if (row.ts < start || row.ts >= end) continue
    const a = sessionAmount(row, prices)
    if (a.zeroWithTokens) out.zeroWithTokens++
    if (totalTokens(row.tokens) === 0 && (row.cost === 0 || row.cost === null)) out.empty++
    noteUnpriced('model', a.unpriced)
    addTo(out.sessions, a, row)
  }
  for (const row of ledger.api) {
    if (row.ts < start || row.ts >= end) continue
    const st = ledger.statuses.get(row.id)
    if (st && VOID_STATUSES.has(st.status)) { out.voided++; continue }
    const a = apiAmount(row)
    if (a.usd === null) noteUnpriced('provider', [{ name: row.tool ? `${row.provider}/${row.tool}` : row.provider, tokens: null }])
    addTo(out.api, a, row)
  }
  const counted = newBucket()
  for (const b of includeLlm ? [out.api, out.sessions] : [out.api]) {
    counted.rows += b.rows
    counted.total += b.total
    counted.unavailable += b.unavailable
    counted.partial += b.partial
    counted.unlabeled += b.unlabeled
    for (const l of LABELS) counted.by_label[l] += b.by_label[l]
    counted.items.push(...b.items)
  }
  out.counted = counted
  out.lower_bound = counted.unavailable > 0 || counted.partial > 0
  return out
}
function labeled(b) {
  const parts = LABELS.filter(l => b.by_label[l] > 0).map(l => `${l} ${usd(b.by_label[l])}`)
  let s = parts.length ? parts.join(' + ') : b.rows - b.unavailable > 0 ? '$0.0000 (Measured/Estimated zero rows)' : 'no priced rows'
  if (b.unavailable) s += `; ${b.unavailable} row(s) Unavailable, not counted`
  if (b.partial) s += `; ${b.partial} row(s) partly unpriced (lower bound)`
  return s
}
function bucketJson(b) {
  return {
    rows: b.rows, total_usd: r6(b.total),
    by_label: Object.fromEntries(LABELS.map(l => [l, r6(b.by_label[l])])),
    unavailable_rows: b.unavailable, partly_unpriced_rows: b.partial, unlabeled_rows: b.unlabeled,
  }
}

function context() {
  const cfg = loadConfig()
  const ledger = loadLedger()
  const prices = loadPrices(cfg.ok ? cfg.price_max_age_days : 90)
  return { cfg, ledger, prices }
}
function dataLine(ctx) {
  const { ledger, prices } = ctx
  const p = !prices.exists ? 'prices: none (sessions without a reported cost stay Unavailable)'
    : prices.error ? `prices: ERROR ${prices.error} (ignored)`
    : `prices: as_of ${prices.as_of} (${prices.age_days} days old${prices.stale ? ', STALE: refresh from the provider pricing page' : ''})`
  const l = ledger.exists ? `ledger: ${ledger.lines} rows (${ledger.malformed} malformed, ${ledger.unusable} unusable)` : 'ledger: NOT FOUND'
  return `${l} | ${p}`
}
function pricesJson(prices) {
  return prices.exists ? { file: prices.file, as_of: prices.as_of || null, age_days: prices.age_days ?? null, stale: !!prices.stale, error: prices.error || null } : null
}

// ---------------------------------------------------------------------------
// Periods
// ---------------------------------------------------------------------------
function periodRange(spec) {
  const today = startOfDay(NOW)
  switch (spec) {
    case 'today': return { start: today, end: addDays(today, 1), label: 'today' }
    case 'yesterday': return { start: addDays(today, -1), end: today, label: 'yesterday' }
    case 'month': return { start: monthStart(NOW), end: nextMonthStart(NOW), label: `month ${monthKey(NOW)}` }
    case 'prev-month': {
      const s = new Date(NOW.getFullYear(), NOW.getMonth() - 1, 1)
      return { start: s, end: monthStart(NOW), label: `month ${monthKey(s)}` }
    }
    case 'all': return { start: new Date(0), end: new Date(8.64e15), label: 'all time' }
  }
  let m = /^(\d+)d$/.exec(spec || '')
  if (m && parseInt(m[1], 10) >= 1) {
    const n = parseInt(m[1], 10)
    return { start: addDays(today, -(n - 1)), end: addDays(today, 1), label: `last ${n} days` }
  }
  m = /^(\d{4})-(\d{2})$/.exec(spec || '')
  if (m) {
    const s = new Date(+m[1], +m[2] - 1, 1)
    return { start: s, end: new Date(+m[1], +m[2], 1), label: `month ${spec}` }
  }
  usage(`unknown period "${spec}" (today, yesterday, 7d, 30d, month, prev-month, YYYY-MM, all)`)
}

// ---------------------------------------------------------------------------
// report
// ---------------------------------------------------------------------------
function cmdReport() {
  const ctx = context()
  const range = periodRange(OPT.period || 'month')
  const c = collect(ctx, range.start.getTime(), range.end.getTime())
  const today = startOfDay(NOW)
  const cToday = collect(ctx, today.getTime(), addDays(today, 1).getTime())
  const cYest = collect(ctx, addDays(today, -1).getTime(), today.getTime())

  const byModel = new Map()
  for (const { row, amount } of c.sessions.items) {
    const k = dominantModel(row)
    const e = byModel.get(k) || { name: k, sessions: 0, b: newBucket() }
    e.sessions++
    addTo(e.b, amount, row)
    byModel.set(k, e)
  }
  const byProv = new Map()
  for (const { row, amount } of c.api.items) {
    const k = row.tool ? `${row.provider}/${row.tool}` : row.provider
    const e = byProv.get(k) || { name: k, calls: 0, b: newBucket() }
    e.calls++
    addTo(e.b, amount, row)
    byProv.set(k, e)
  }
  const days = []
  for (let i = 6; i >= 0; i--) {
    const s = addDays(today, -i)
    const d = collect(ctx, s.getTime(), addDays(s, 1).getTime())
    days.push({ date: localDay(s), b: d.counted })
  }
  const sortB = (a, b) => b.b.total - a.b.total
  const models = [...byModel.values()].sort(sortB)
  const provs = [...byProv.values()].sort(sortB)
  const unpriced = [...c.unpriced.values()].sort((a, b) => b.rows - a.rows)

  const json = {
    ok: true, period: range.label, start: localDay(range.start), end_exclusive: localDay(range.end) ,
    data_dir: DIR, ledger: { file: LEDGER_FILE, exists: ctx.ledger.exists, rows: ctx.ledger.lines, malformed: ctx.ledger.malformed, unusable: ctx.ledger.unusable },
    prices: pricesJson(ctx.prices), config: ctx.cfg.ok ? { cap_usd: ctx.cfg.cap, include_llm_sessions: ctx.cfg.include_llm_sessions } : { error: ctx.cfg.error },
    scopes: { api: bucketJson(c.api), sessions: bucketJson(c.sessions) },
    counted: { ...bucketJson(c.counted), include_llm_sessions: c.include_llm_sessions, lower_bound: c.lower_bound },
    today: bucketJson(cToday.counted), yesterday: bucketJson(cYest.counted),
    by_model: models.map(e => ({ model: e.name, sessions: e.sessions, ...bucketJson(e.b) })),
    by_provider: provs.map(e => ({ provider: e.name, calls: e.calls, ...bucketJson(e.b) })),
    last_7_days: days.map(d => ({ date: d.date, ...bucketJson(d.b) })),
    unavailable: unpriced,
    quality: { voided_rows: c.voided, unlabeled_amounts_shown_as_estimated: c.api.unlabeled + c.sessions.unlabeled, zero_cost_rows_with_tokens: c.zeroWithTokens, empty_session_rows: c.empty },
    generated_at: NOW.toISOString(),
  }
  if (!ctx.ledger.exists) json.note = 'No ledger yet: nothing recorded. This is not $0 spent; the logging hook or `add`/`sync-sessions` has not written anything.'

  const t = []
  t.push(`# Spend report: ${range.label}`)
  t.push(`${dataLine(ctx)}`)
  if (!ctx.ledger.exists) {
    t.push('', `No ledger at ${LEDGER_FILE}. Nothing has been recorded, which is NOT the same as $0 spent.`, 'Populate it with the logging hook, `sync-sessions`, or `add`.')
    emit(json, t.join('\n'))
    return 0
  }
  const capText = ctx.cfg.ok ? `, cap ${usd(ctx.cfg.cap)}/month`
    : ctx.cfg.error === 'no_config' ? ' (no cap configured)' : ` (config INVALID: ${ctx.cfg.detail})`
  t.push(`Cap scope: paid API calls${c.include_llm_sessions ? ' + LLM sessions' : ' only (LLM sessions shown separately; include_llm_sessions=false)'}${capText}`)
  t.push('')
  t.push(md(['Scope', 'Rows', 'Measured', 'Estimated', 'Extrapolated', 'Unavailable rows', 'In cap'], [
    ['Paid API calls', c.api.rows, usd(c.api.by_label.Measured), usd(c.api.by_label.Estimated), usd(c.api.by_label.Extrapolated), c.api.unavailable, 'yes'],
    ['LLM sessions', c.sessions.rows, usd(c.sessions.by_label.Measured), usd(c.sessions.by_label.Estimated), usd(c.sessions.by_label.Extrapolated), c.sessions.unavailable, c.include_llm_sessions ? 'yes' : 'no'],
  ]))
  t.push('')
  t.push(`Counted: ${usd(c.counted.total)} = ${labeled(c.counted)}${c.lower_bound ? ' (LOWER BOUND)' : ''}`)
  t.push(`Today: ${labeled(cToday.counted)} | Yesterday: ${labeled(cYest.counted)}`)
  if (models.length) {
    t.push('', '## LLM sessions by model (session attributed to its dominant model)', '')
    t.push(md(['Model', 'Sessions', 'Amount'], models.slice(0, 10).map(e => [e.name, e.sessions, labeled(e.b)])))
  }
  if (provs.length) {
    t.push('', '## Paid APIs by provider/tool', '')
    t.push(md(['Provider/tool', 'Calls', 'Amount'], provs.slice(0, 15).map(e => [e.name, e.calls, labeled(e.b)])))
  }
  t.push('', '## Last 7 days (counted scope)', '')
  t.push(md(['Date', 'Amount'], days.map(d => [d.date, labeled(d.b)])))
  if (unpriced.length) {
    t.push('', '## Unavailable (listed by name, never counted as $0)', '')
    t.push(md(['Kind', 'Name', 'Rows', 'Tokens'], unpriced.map(u => [u.kind, u.name, u.rows, u.tokens || 'n/a'])))
  }
  const q = json.quality
  t.push('', `Data quality: ${q.voided_rows} voided; ${q.unlabeled_amounts_shown_as_estimated} unlabeled amount(s) shown as Estimated; ${q.zero_cost_rows_with_tokens} zero-cost row(s) with tokens treated as Unavailable; ${q.empty_session_rows} empty session row(s).`)
  emit(json, t.join('\n'))
  return 0
}

// ---------------------------------------------------------------------------
// csv
// ---------------------------------------------------------------------------
function csvCell(v) {
  let s = v === null || v === undefined ? '' : String(v)
  if (/^[=+\-@\t\r]/.test(s)) s = "'" + s // spreadsheet formula neutralization
  if (/[",\n\r]/.test(s)) s = '"' + s.replace(/"/g, '""') + '"'
  return s
}
function cmdCsv() {
  const ctx = context()
  const range = periodRange(OPT.period || 'month')
  const s0 = range.start.getTime()
  const e0 = range.end.getTime()
  const rows = [['kind', 'ts', 'id', 'model_or_provider', 'tool', 'input', 'output', 'cache_write_5m', 'cache_write_1h', 'cache_read', 'amount_usd', 'label', 'basis', 'status', 'note']]
  for (const row of ctx.ledger.sessions.values()) {
    if (row.ts < s0 || row.ts >= e0) continue
    const a = sessionAmount(row, ctx.prices)
    const t = row.tokens
    rows.push(['session', new Date(row.ts).toISOString(), row.id, dominantModel(row), '', t.input, t.output, t.cache_write_5m, t.cache_write_1h, t.cache_read,
      a.usd === null ? 'unavailable' : a.usd.toFixed(6), a.label, a.basis || '', 'snapshot', ''])
  }
  for (const row of ctx.ledger.api) {
    if (row.ts < s0 || row.ts >= e0) continue
    const st = ctx.ledger.statuses.get(row.id)
    const a = apiAmount(row)
    rows.push(['api', new Date(row.ts).toISOString(), row.id, row.provider, row.tool, '', '', '', '', '',
      a.usd === null ? 'unavailable' : a.usd.toFixed(6), a.label, a.basis, st ? st.status : 'charged', row.note])
  }
  rows.push([])
  rows.push(['Note: session rows are the latest cumulative snapshot per session (never summed). "unavailable" means unknown, not zero. Voided/refunded api rows are listed with their status and excluded from totals. Labels: Measured = provider-reported or entered from an invoice; Estimated = harness-reported or priced from a dated local price file; Extrapolated = scaled from a sample.'])
  const text = rows.map(r => r.map(csvCell).join(',')).join('\r\n') + '\r\n'
  if (OPT.out) {
    writePrivate(path.resolve(OPT.out), '﻿' + text)
    process.stdout.write(`wrote ${path.resolve(OPT.out)} (${rows.length - 3} data rows, ${range.label})\n`)
  } else process.stdout.write(text)
  return 0
}

// ---------------------------------------------------------------------------
// add / void
// ---------------------------------------------------------------------------
function cmdAdd() {
  if (OPT.amount === undefined) usage('add needs --amount <usd> (or --amount unavailable)')
  if (!OPT.provider) usage('add needs --provider <name>')
  const unknown = String(OPT.amount).toLowerCase() === 'unavailable'
  const amount = unknown ? null : nonNeg(OPT.amount)
  if (!unknown && amount === null) usage(`--amount must be a non-negative number or "unavailable"; got "${OPT.amount}"`)
  let basis = OPT.basis ? String(OPT.basis).toLowerCase() : null
  if (!unknown) {
    if (!basis) usage('add needs --basis measured|manual|estimated|extrapolated: an unlabeled amount is never recorded')
    if (!ADD_BASES.has(basis)) usage(`--basis must be one of ${[...ADD_BASES].join(', ')}`)
  } else basis = null
  const ts = OPT.ts ? Date.parse(OPT.ts) : NOW.getTime()
  if (isNaN(ts)) usage(`--ts must be an ISO timestamp; got "${OPT.ts}"`)
  if (OPT['legacy-file']) return legacyAdd(path.resolve(OPT['legacy-file']), amount, basis, ts)
  const ledger = loadLedger()
  const id = OPT.id ? clean(OPT.id, 80) : `api-${new Date(ts).toISOString().replace(/[-:.TZ]/g, '').slice(0, 14)}-${crypto.randomBytes(3).toString('hex')}`
  if (ledger.apiIds.has(id)) usage(`id "${id}" already exists; ids are unique and history is never rewritten`)
  const row = {
    kind: 'api', ts: new Date(ts).toISOString(), id, provider: clean(OPT.provider), tool: OPT.tool ? clean(OPT.tool) : '',
    amount_usd: amount, cost_basis: basis, note: OPT.note ? clean(OPT.note, 200) : '', source: 'cli',
  }
  if (OPT.units !== undefined) {
    const u = nonNeg(OPT.units)
    if (u === null) usage('--units must be a non-negative number')
    row.units = u
    if (OPT['unit-name']) row.unit_name = clean(OPT['unit-name'], 32)
  }
  if (OPT['session-id']) row.session_id = clean(OPT['session-id'], 80)
  appendRows([row])
  emit({ ok: true, written: row, label: labelFor(amount, basis), ledger: LEDGER_FILE },
    `recorded ${id}: ${usd(amount)} (${labelFor(amount, basis)}) ${row.provider}${row.tool ? '/' + row.tool : ''} -> ${LEDGER_FILE}`)
  return 0
}

function cmdVoid() {
  const status = String(OPT.status || 'void').toLowerCase()
  if (!VOID_STATUSES.has(status)) usage('--status must be void or refunded')
  if (!OPT.reason) usage('void needs --reason "<why>"; history is kept, so say why')
  const ledger = loadLedger()
  if (!ledger.exists) throw new CliError(`no ledger at ${LEDGER_FILE}`, 'no_ledger', 2)
  const live = r => { const st = ledger.statuses.get(r.id); return !(st && VOID_STATUSES.has(st.status)) }
  let targets
  if (POS[0]) {
    const r = ledger.api.find(x => x.id === POS[0])
    if (!r) usage(`no api row with id "${POS[0]}"`)
    if (!live(r)) { emit({ ok: true, unchanged: POS[0] }, `${POS[0]} is already ${ledger.statuses.get(r.id).status}; nothing written`); return 0 }
    targets = [r]
  } else {
    if (!OPT.provider) usage('void needs an <id>, or --provider (with optional --tool, --period, --basis) for a filtered void')
    const range = periodRange(OPT.period || 'month')
    targets = ledger.api.filter(r => live(r) && r.provider === OPT.provider && (!OPT.tool || r.tool === OPT.tool) &&
      (!OPT.basis || (r.basis || 'unlabeled') === String(OPT.basis).toLowerCase()) && r.ts >= range.start.getTime() && r.ts < range.end.getTime())
    if (!OPT.yes) {
      emit({ ok: true, dry_run: true, matches: targets.map(r => ({ id: r.id, ts: new Date(r.ts).toISOString(), amount_usd: r.cost, basis: r.basis })) },
        `Dry run: ${targets.length} row(s) would be marked ${status}:\n` + targets.map(r => `  ${r.id}  ${new Date(r.ts).toISOString()}  ${usd(r.cost)}  ${r.basis || 'unlabeled'}`).join('\n') +
        '\nNothing written. Show this list to the user, get an explicit yes, then re-run with --yes.')
      return 0
    }
  }
  const rows = targets.map(r => ({ kind: 'status', ts: NOW.toISOString(), ref: r.id, status, reason: clean(OPT.reason, 200) }))
  appendRows(rows)
  emit({ ok: true, marked: rows.map(r => r.ref), status }, `marked ${rows.length} row(s) ${status}; original rows kept`)
  return 0
}

// ---------------------------------------------------------------------------
// check (budget ladder)
// ---------------------------------------------------------------------------
function levelFor(u, t) {
  if (u >= t.hard_stop) return 'HARD_STOP'
  if (u >= t.critical) return 'CRITICAL'
  if (u >= t.warning) return 'WARNING'
  if (u >= t.info) return 'INFO'
  return 'OK'
}
const ACTION = {
  OK: 'Within budget; no action.',
  INFO: 'Info threshold passed; note it, no disruption.',
  WARNING: 'Warning threshold passed; show the user and look for cheaper routes before paid calls.',
  CRITICAL: 'Critical threshold passed; ask before every paid call and prefer free or local alternatives.',
  HARD_STOP: 'Cap reached; stop paid calls. Only the user can raise the cap (budget set, explicit confirmation).',
}
function requireBudget(ctx) {
  if (!ctx.cfg.ok) throw new CliError(ctx.cfg.detail, ctx.cfg.error, 2)
  if (!ctx.ledger.exists) throw new CliError(`no ledger at ${LEDGER_FILE}: spend is unknown, not zero. Run "budget set --yes" to initialize, or let the logging hook create it.`, 'no_ledger', 2)
}
function budgetStatus(ctx, plus = 0) {
  const { cfg } = ctx
  const c = collect(ctx, monthStart(NOW).getTime(), nextMonthStart(NOW).getTime())
  const util = c.counted.total / cfg.cap
  const level = levelFor(util, cfg.thresholds)
  const res = {
    ok: true, month: monthKey(NOW), cap_usd: cfg.cap, counted_usd: r6(c.counted.total), by_label: bucketJson(c.counted).by_label,
    utilization_pct: Math.round(util * 10000) / 100, level, remaining_usd: r6(Math.max(0, cfg.cap * cfg.thresholds.hard_stop - c.counted.total)),
    thresholds: cfg.thresholds, include_llm_sessions: cfg.include_llm_sessions, lower_bound: c.lower_bound,
    unavailable: [...c.unpriced.values()], llm_sessions_outside_cap: cfg.include_llm_sessions ? null : bucketJson(c.sessions),
    ledger_rows: ctx.ledger.lines, malformed_lines: ctx.ledger.malformed, recommended_action: ACTION[level], generated_at: NOW.toISOString(),
  }
  if (plus > 0) {
    const after = c.counted.total + plus
    const au = after / cfg.cap
    res.pending = { plus_usd: r6(plus), counted_after_usd: r6(after), utilization_after_pct: Math.round(au * 10000) / 100, level_after: levelFor(au, cfg.thresholds) }
  }
  res.exit = (res.pending ? res.pending.level_after : level) === 'HARD_STOP' ? 1 : 0
  return res
}
// ---------------------------------------------------------------------------
// Legacy budget file (--legacy-file): the profile's budget.legacy_file as the single budget source.
// Shape: {monthly_cap_usd, alert_thresholds: [warn, stop], entries: [{period YYYY-MM, amount_usd, ...}]},
// the same file the guards-ops budget gate reads. Unknown is never zero: anything malformed is exit 2.
// ---------------------------------------------------------------------------
function legacyBad(file, detail) {
  return new CliError(`legacy budget file ${file}: ${detail}; spend is unknown, not zero`, 'invalid_config', 2)
}
function loadLegacy(file) {
  let raw
  try { raw = fs.readFileSync(file, 'utf8') } catch (e) { throw legacyBad(file, `cannot read (${e.code})`) }
  let data
  try { data = JSON.parse(raw) } catch { throw legacyBad(file, 'not valid JSON') }
  if (!data || typeof data !== 'object' || Array.isArray(data) || !Array.isArray(data.entries)) throw legacyBad(file, 'entries must be a list')
  const cap = num(data.monthly_cap_usd)
  if (cap === null || cap <= 0) throw legacyBad(file, 'monthly_cap_usd must be a positive number')
  const t = { ...DEFAULT_THRESHOLDS }
  const th = Array.isArray(data.alert_thresholds) ? data.alert_thresholds : []
  if (th.length) {
    const w = num(th[0])
    if (w === null) throw legacyBad(file, 'alert_thresholds must be numbers')
    t.warning = w
    if (th.length > 1) {
      const h = num(th[th.length - 1])
      if (h === null) throw legacyBad(file, 'alert_thresholds must be numbers')
      t.hard_stop = h
    }
    t.info = Math.min(t.info, t.warning / 2)
    if (!(t.warning < t.critical && t.critical <= t.hard_stop)) t.critical = (t.warning + t.hard_stop) / 2
  }
  const terr = validateThresholds(t)
  if (terr) throw legacyBad(file, terr)
  data.entries.forEach((e, i) => {
    if (!e || typeof e !== 'object' || Array.isArray(e)) throw legacyBad(file, `entry ${i + 1} is not an object`)
    if (typeof e.period !== 'string' || !/^\d{4}-\d{2}$/.test(e.period)) throw legacyBad(file, `entry ${i + 1} has no YYYY-MM period`)
  })
  return { data, cap, thresholds: t }
}
function legacyStatus(file, plus) {
  const L = loadLegacy(file)
  const month = monthKey(NOW)
  let spent = 0
  L.data.entries.forEach((e, i) => {
    if (e.period !== month) return
    const a = num(e.amount_usd)
    if (a === null) throw legacyBad(file, `entry ${i + 1} of ${month} has no numeric amount_usd`)
    spent += a
  })
  const util = spent / L.cap
  const level = levelFor(util, L.thresholds)
  const res = {
    ok: true, source: 'legacy', file, month, cap_usd: L.cap, counted_usd: r6(spent),
    utilization_pct: Math.round(util * 10000) / 100, level,
    remaining_usd: r6(Math.max(0, L.cap * L.thresholds.hard_stop - spent)), thresholds: L.thresholds,
    recommended_action: ACTION[level], generated_at: NOW.toISOString(),
  }
  if (plus > 0) {
    const au = (spent + plus) / L.cap
    res.pending = { plus_usd: r6(plus), counted_after_usd: r6(spent + plus), utilization_after_pct: Math.round(au * 10000) / 100, level_after: levelFor(au, L.thresholds) }
  }
  res.exit = (res.pending ? res.pending.level_after : level) === 'HARD_STOP' ? 1 : 0
  return res
}
const LEGACY_SOURCE = { estimated: 'estimate', extrapolated: 'estimate', measured: 'manual', manual: 'manual' }
function legacyAdd(file, amount, basis, ts) {
  if (amount === null) throw new CliError('a legacy budget file holds numbers only: record an unavailable amount by hand once it is known', 'unknown_amount', 2)
  const L = loadLegacy(file)
  const d = new Date(ts)
  const form = String(L.data.display_date_format || '').toUpperCase()
  const date = form === 'GGAAYY' || form === 'DDMMYY'
    ? `${pad2(d.getDate())}${pad2(d.getMonth() + 1)}${String(d.getFullYear()).slice(-2)}`
    : localDay(d)
  const entry = {
    period: monthKey(d), date, category: clean(OPT.provider, 40), amount_usd: r6(amount),
    item: clean([OPT.tool, OPT.note].filter(Boolean).join(': ') || OPT.provider, 200), source: LEGACY_SOURCE[basis] || 'manual',
  }
  if (OPT.workspace) entry.workspace = clean(OPT.workspace, 40)
  L.data.entries.push(entry)
  refuseSymlink(file)
  const tmp = `${file}.${process.pid}.tmp`
  fs.writeFileSync(tmp, JSON.stringify(L.data, null, 2) + '\n', { mode: 0o600 })
  fs.renameSync(tmp, file)
  const cats = Array.isArray(L.data.categories) ? L.data.categories.map(c => (c && typeof c === 'object' ? c.id : c)) : null
  emit({ ok: true, source: 'legacy', file, written: entry, label: labelFor(amount, basis), category_known: cats ? cats.includes(entry.category) : null },
    `recorded ${usd(amount)} (${labelFor(amount, basis)}) ${entry.category} -> ${file}`)
  return 0
}

function cmdCheck() {
  let plus = 0
  if (OPT.plus !== undefined) {
    plus = nonNeg(OPT.plus)
    if (plus === null) usage('--plus must be a non-negative USD amount (the pending call estimate)')
  }
  if (OPT['legacy-file']) {
    const ls = legacyStatus(path.resolve(OPT['legacy-file']), plus)
    emit(ls, [`# Budget check: ${ls.month} (legacy file ${ls.file})`, '',
      md(['Metric', 'Value'], [['Cap', `${usd(ls.cap_usd)} / month`], ['Counted', usd(ls.counted_usd)],
        ['Utilization', `${ls.utilization_pct}%`], ['Level', ls.pending ? `${ls.level}, with --plus ${ls.pending.level_after}` : ls.level]]),
      '', ls.recommended_action].join('\n'))
    return ls.exit
  }
  const ctx = context()
  requireBudget(ctx)
  const s = budgetStatus(ctx, plus)
  const lines = [
    `# Budget check: ${s.month}`,
    dataLine(ctx),
    '',
    md(['Metric', 'Value'], [
      ['Cap', `${usd(s.cap_usd)} / month`],
      ['Counted', `${usd(s.counted_usd)} (${LABELS.filter(l => s.by_label[l] > 0).map(l => `${l} ${usd(s.by_label[l])}`).join(' + ') || 'no priced rows'})`],
      ['Utilization', `${s.utilization_pct}%${s.lower_bound ? ' (lower bound: some rows Unavailable)' : ''}`],
      ['Remaining to hard stop', usd(s.remaining_usd)],
      ['Level', s.level],
      ['LLM sessions in cap', s.include_llm_sessions ? 'yes' : 'no'],
    ]),
  ]
  if (s.pending) lines.push('', `With the pending call (+${usd(s.pending.plus_usd)}): ${usd(s.pending.counted_after_usd)} = ${s.pending.utilization_after_pct}% -> ${s.pending.level_after}`)
  if (s.unavailable.length) lines.push('', 'Unavailable (not counted): ' + s.unavailable.map(u => `${u.name} (${u.rows})`).join(', '))
  lines.push('', `Action: ${s.recommended_action}`)
  emit(s, lines.join('\n'))
  return s.exit
}

// ---------------------------------------------------------------------------
// alert: one line in the user's alerts file per level and period
// ---------------------------------------------------------------------------
// WARNING or CRITICAL: once a month; HARD_STOP: once a day while it holds. Each line carries a tag
// ("[spend-alert 2026-10 warning]", "[spend-alert 2026-10-14 stop]") so a rerun finds its own line; a stop line
// in the month also silences the warning. The line is written by z2o-os's alerts.py when it is reachable
// (the file's own stamp form wins), else appended here as "- [ ] <ISO UTC> | <source> | <text>".
const ALERTS_PY = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..', '..', 'scripts', 'alerts.py')
function writeAlertLine(file, source, text) {
  if (fs.existsSync(ALERTS_PY)) {
    const r = spawnSync('python3', [ALERTS_PY, 'append', '--source', source, '--text', text, '--file', file], { encoding: 'utf8' })
    if (r.status === 0) return r.stdout.trim()
  }
  refuseSymlink(file)
  fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 })
  let prefix = ''
  try {
    const st = fs.statSync(file)
    if (st.size > 0) {
      const fd0 = fs.openSync(file, 'r')
      const b = Buffer.alloc(1)
      fs.readSync(fd0, b, 0, 1, st.size - 1)
      fs.closeSync(fd0)
      if (b[0] !== 0x0a) prefix = '\n'
    }
  } catch { /* new file */ }
  const line = `- [ ] ${NOW.toISOString().replace(/\.\d{3}Z$/, 'Z')} | ${source.replace(/\|/g, '/')} | ${text}`
  const fd = fs.openSync(file, fs.constants.O_WRONLY | fs.constants.O_APPEND | fs.constants.O_CREAT, 0o600)
  try { fs.writeSync(fd, prefix + line + '\n') } finally { fs.closeSync(fd) }
  return line
}
function cmdAlert() {
  if (!OPT.file) usage('alert needs --file <alerts file> (the profile key queues.alerts_file)')
  const file = path.resolve(OPT.file)
  const source = clean(OPT.source || 'spend', 40) || 'spend'
  const ctx = context()
  if (!ctx.cfg.ok || !ctx.ledger.exists) {
    const detail = !ctx.cfg.ok ? ctx.cfg.detail : `no ledger at ${LEDGER_FILE}`
    emit({ ok: false, status: 'unknown', error: !ctx.cfg.ok ? ctx.cfg.error : 'no_ledger', message: detail, written: false },
      `Budget status unknown (${detail}); no alert written.`)
    return 2
  }
  const s = budgetStatus(ctx)
  const cls = s.level === 'HARD_STOP' ? 'stop' : (s.level === 'WARNING' || s.level === 'CRITICAL') ? 'warning' : null
  let existing = ''
  try { existing = fs.readFileSync(file, 'utf8') } catch { /* missing file: created on write */ }
  const tag = cls === 'stop' ? `[spend-alert ${localDay(NOW)} stop]` : `[spend-alert ${s.month} warning]`
  const stopThisMonth = new RegExp(`\\[spend-alert ${s.month}-\\d\\d stop\\]`).test(existing)
  const due = cls === 'stop' ? !existing.includes(tag) : cls === 'warning' ? !(existing.includes(tag) || stopThisMonth) : false
  const amounts = `${usd(s.counted_usd)} / ${usd(s.cap_usd)}, ${s.month}${s.lower_bound ? '; lower bound, some rows Unavailable' : ''}`
  const text = cls === 'stop'
    ? `${clean(OPT['stop-label'] || 'STOP', 40)}: monthly third-party cap reached (${s.utilization_pct}%; ${amounts}). Ask the user before any new paid call. ${tag}`
    : `${clean(OPT['warn-label'] || 'WARNING (budget)', 40)}: monthly third-party spend at ${s.utilization_pct}% of the cap (${amounts}). ${tag}`
  let line = null
  if (due && !OPT['dry-run']) line = writeAlertLine(file, source, text)
  const res = { ok: true, status: cls || 'ok', level: s.level, month: s.month, utilization_pct: s.utilization_pct, counted_usd: s.counted_usd,
    cap_usd: s.cap_usd, file, written: Boolean(line), duplicate: Boolean(cls) && !due, line: line || (due ? text : null), dry_run: Boolean(OPT['dry-run']) }
  emit(res, cls === null ? `Budget ${s.level} (${s.utilization_pct}%): no alert needed.`
    : !due ? `Budget ${s.level}: the alert for this ${cls === 'stop' ? 'day' : 'month'} is already in ${file}.`
    : OPT['dry-run'] ? `Would write: ${text}` : `Alert written to ${file}:\n${line}`)
  return s.level === 'HARD_STOP' ? 1 : 0
}

// ---------------------------------------------------------------------------
// projection
// ---------------------------------------------------------------------------
function countedEvents(ctx, start, end, scope = 'counted') {
  const c = collect(ctx, start, end)
  const items = scope === 'api' ? c.api.items : scope === 'sessions' ? c.sessions.items : scope === 'all' ? [...c.api.items, ...c.sessions.items] : c.counted.items
  return items.filter(x => x.amount.usd !== null).map(x => ({ ts: x.row.ts, usd: x.amount.usd, row: x.row, label: x.amount.label }))
}
function projectionStatus(ctx, windowSpec) {
  const winMs = parseDuration(windowSpec, '--window')
  const now = NOW.getTime()
  const trackStart = ctx.ledger.firstTs ?? now
  const effStart = Math.max(now - winMs, trackStart)
  const effDays = Math.max(1, (now - effStart) / DAY)
  const winSpend = countedEvents(ctx, now - winMs, now + 1).reduce((s, e) => s + e.usd, 0)
  const rate = winSpend / effDays
  const mtd = countedEvents(ctx, monthStart(NOW).getTime(), now + 1).reduce((s, e) => s + e.usd, 0)
  const daysLeft = (nextMonthStart(NOW).getTime() - now) / DAY
  const res = {
    ok: true, window: windowSpec, window_days: winMs / DAY, effective_days: Math.round(effDays * 100) / 100,
    history_shorter_than_window: effDays < winMs / DAY - 0.01, window_spend_usd: r6(winSpend), usd_per_day: r6(rate),
    month: monthKey(NOW), month_to_date_usd: r6(mtd), days_left_in_month: Math.round(daysLeft * 100) / 100,
    projected_month_end_usd: r6(mtd + rate * daysLeft),
    horizons: [7, 30, 90, 365].map(d => ({ days: d, projected_usd: r6(rate * d) })),
    budget: null, alert: false, assumption: 'Linear: assumes the measured rate holds. Re-run after workload changes.',
  }
  if (ctx.cfg.ok) {
    const t = ctx.cfg.thresholds
    res.budget = {
      cap_usd: ctx.cfg.cap,
      exhaustion: [['warning', t.warning], ['critical', t.critical], ['hard_stop', t.hard_stop]].map(([name, p]) => {
        const target = ctx.cfg.cap * p
        const remaining = Math.max(0, target - mtd)
        const reached = mtd >= target
        const days = reached ? 0 : rate > 0 ? remaining / rate : null
        return {
          threshold: name, pct: Math.round(p * 100), target_usd: r6(target), remaining_usd: r6(remaining), already_reached: reached,
          days_until: days === null ? null : Math.round(days * 10) / 10,
          eta: days === null ? null : localDay(new Date(now + days * DAY)), within_this_month: days !== null && days <= daysLeft,
        }
      }),
    }
    res.alert = mtd + rate * daysLeft >= ctx.cfg.cap * t.hard_stop
  }
  return res
}
function cmdProjection() {
  const ctx = context()
  if (!ctx.ledger.exists) throw new CliError(`no ledger at ${LEDGER_FILE}: nothing to project from`, 'no_ledger', 2)
  const p = projectionStatus(ctx, OPT.window || (ctx.cfg.ok ? ctx.cfg.projection.window : '7d'))
  const t = [`# Projection (window ${p.window})`, dataLine(ctx), '',
    md(['Metric', 'Value'], [
      ['Window spend', `${usd(p.window_spend_usd)} over ${p.effective_days} day(s)${p.history_shorter_than_window ? ' (ledger history shorter than window)' : ''}`],
      ['Rate', `${usd(p.usd_per_day)} / day`],
      [`Month to date (${p.month})`, usd(p.month_to_date_usd)],
      ['Projected month end', usd(p.projected_month_end_usd)],
    ]), '',
    md(['Horizon', 'Projected'], p.horizons.map(h => [`${h.days}d`, usd(h.projected_usd)]))]
  if (p.budget) {
    t.push('', `Budget ${usd(p.budget.cap_usd)}/month:`, '')
    t.push(md(['Threshold', 'Target', 'Remaining', 'When at current rate'], p.budget.exhaustion.map(e => [
      `${e.pct}%`, usd(e.target_usd), usd(e.remaining_usd),
      e.already_reached ? 'ALREADY REACHED' : e.days_until === null ? 'never (no spend in window)' : `${e.days_until} days (${e.eta})${e.within_this_month ? ', this month' : ''}`])))
    if (p.alert) t.push('', 'ALERT: at the current rate the month ends at or above the hard stop.')
  } else t.push('', 'No budget configured: exhaustion table skipped.')
  t.push('', p.assumption)
  emit(p, t.join('\n'))
  return p.alert ? 1 : 0
}

// ---------------------------------------------------------------------------
// burn
// ---------------------------------------------------------------------------
function burnStatus(ctx, bucketSpec, lookbackSpec, alertPct, scope) {
  const bMs = parseDuration(bucketSpec, '--bucket')
  const lMs = parseDuration(lookbackSpec, '--lookback')
  if (bMs > lMs) usage(`--bucket (${bucketSpec}) cannot exceed --lookback (${lookbackSpec})`)
  if (alertPct !== null && !(alertPct > 0)) usage('--alert-pct must be > 0')
  const now = NOW.getTime()
  const n = Math.ceil(lMs / bMs)
  const buckets = Array.from({ length: n }, (_, i) => ({ index: i, start: now - (i + 1) * bMs, end: now - i * bMs, n: 0, usd: 0 }))
  for (const e of countedEvents(ctx, now - lMs, now + 1, scope)) {
    const idx = Math.floor((now - e.ts) / bMs)
    if (idx >= 0 && idx < n) { buckets[idx].n++; buckets[idx].usd += e.usd }
  }
  const latest = buckets[0]
  const prior = buckets.slice(1).filter(b => b.n > 0)
  const mean = prior.length ? prior.reduce((s, b) => s + b.usd, 0) / prior.length : 0
  const delta = latest.usd - mean
  const deltaPct = mean > 0 ? (delta / mean) * 100 : null
  let alert = false
  let reason = null
  if (alertPct !== null) {
    if (!prior.length) reason = 'skipped: no prior non-empty bucket to compare (cold start)'
    else if (mean === 0) reason = 'skipped: prior buckets are all $0'
    else if (deltaPct > alertPct) { alert = true; reason = `latest bucket ${usd(latest.usd)} is ${deltaPct.toFixed(1)}% above prior mean ${usd(mean)} (threshold +${alertPct}%)` }
    else reason = `latest bucket within +${alertPct}% of prior mean (delta ${deltaPct.toFixed(1)}%)`
  }
  return {
    ok: true, scope, bucket: bucketSpec, lookback: lookbackSpec,
    latest: { start: new Date(latest.start).toISOString(), end: new Date(latest.end).toISOString(), events: latest.n, usd: r6(latest.usd) },
    prior_mean: { buckets: prior.length, usd: r6(mean) }, delta_usd: r6(delta), delta_pct: deltaPct === null ? null : Math.round(deltaPct * 100) / 100,
    series: buckets.map(b => ({ index: b.index, start: new Date(b.start).toISOString(), events: b.n, usd: r6(b.usd) })),
    alert: alertPct === null ? null : { triggered: alert, reason, threshold_pct: alertPct },
  }
}
function cmdBurn() {
  const ctx = context()
  if (!ctx.ledger.exists) throw new CliError(`no ledger at ${LEDGER_FILE}`, 'no_ledger', 2)
  const d = ctx.cfg.ok ? ctx.cfg.burn : { bucket: '1d', lookback: '14d' }
  const alertPct = OPT['alert-pct'] !== undefined ? num(OPT['alert-pct']) : null
  if (OPT['alert-pct'] !== undefined && alertPct === null) usage('--alert-pct must be a number')
  const b = burnStatus(ctx, OPT.bucket || d.bucket, OPT.lookback || d.lookback, alertPct, scopeOpt('counted'))
  const t = [`# Burn (bucket ${b.bucket}, lookback ${b.lookback}, scope ${b.scope})`, dataLine(ctx), '',
    `Latest bucket: ${usd(b.latest.usd)} (${b.latest.events} events) | prior mean: ${usd(b.prior_mean.usd)} over ${b.prior_mean.buckets} non-empty bucket(s) | delta: ${b.delta_pct === null ? 'new (no baseline)' : b.delta_pct + '%'}`, '',
    md(['#', 'Window start', 'Events', 'Spend'], b.series.map(s => [s.index, s.start.slice(0, 16).replace('T', ' '), s.events, usd(s.usd)]))]
  if (b.alert) t.push('', `${b.alert.triggered ? 'ALERT' : 'OK'}: ${b.alert.reason}`)
  emit(b, t.join('\n'))
  return b.alert && b.alert.triggered ? 1 : 0
}

// ---------------------------------------------------------------------------
// anomaly (median / MAD, Iglewicz-Hoaglin modified z)
// ---------------------------------------------------------------------------
function median(sorted) {
  const n = sorted.length
  if (!n) return 0
  return n % 2 ? sorted[(n - 1) / 2] : (sorted[n / 2 - 1] + sorted[n / 2]) / 2
}
function anomalyStatus(ctx, sinceSpec, threshold, alertOutliers, scope) {
  if (!(threshold > 0)) usage('--threshold must be > 0')
  if (alertOutliers !== null && !(Number.isInteger(alertOutliers) && alertOutliers >= 1)) usage('--alert-outliers must be a positive integer')
  const now = NOW.getTime()
  const sMs = sinceSpec === 'all' ? now : parseDuration(sinceSpec, '--since')
  const ev = countedEvents(ctx, now - sMs, now + 1, scope)
  const base = { ok: true, scope, since: sinceSpec, threshold, considered: ev.length, outliers: [], stats: null, sufficient: false, reason: null, alert: null }
  if (ev.length < 3) {
    base.reason = `need at least 3 priced ${scope === 'api' ? 'calls' : 'sessions'}; got ${ev.length}`
  } else {
    const xs = ev.map(e => e.usd).sort((a, b) => a - b)
    const med = median(xs)
    const mad = median(xs.map(x => Math.abs(x - med)).sort((a, b) => a - b))
    base.stats = { median_usd: r6(med), mad_usd: r6(mad), min_usd: r6(xs[0]), max_usd: r6(xs[xs.length - 1]) }
    if (mad === 0) base.reason = 'MAD is 0: at least half the values are identical, so z-scores are undefined'
    else {
      base.sufficient = true
      for (const e of ev) {
        const z = (0.6745 * (e.usd - med)) / mad
        if (Math.abs(z) > threshold) {
          base.outliers.push({
            id: e.row.id, name: e.row.kind === 'session' ? dominantModel(e.row) : `${e.row.provider}${e.row.tool ? '/' + e.row.tool : ''}`,
            ts: new Date(e.ts).toISOString(), usd: r6(e.usd), label: e.label, deviation_usd: r6(e.usd - med), modified_z: Math.round(z * 1000) / 1000,
            direction: e.usd > med ? 'high' : 'low',
          })
        }
      }
      base.outliers.sort((a, b) => Math.abs(b.modified_z) - Math.abs(a.modified_z))
    }
  }
  if (alertOutliers !== null) {
    const hit = base.outliers.length >= alertOutliers
    base.alert = { triggered: hit, threshold_count: alertOutliers, reason: `${base.outliers.length} outlier(s); alert at >= ${alertOutliers}` }
  }
  return base
}
function cmdAnomaly() {
  const ctx = context()
  if (!ctx.ledger.exists) throw new CliError(`no ledger at ${LEDGER_FILE}`, 'no_ledger', 2)
  const d = ctx.cfg.ok ? ctx.cfg.anomaly : { since: '30d', threshold: 3.5 }
  const thr = OPT.threshold !== undefined ? num(OPT.threshold) : num(d.threshold)
  const alertN = OPT['alert-outliers'] !== undefined ? num(OPT['alert-outliers']) : null
  const a = anomalyStatus(ctx, OPT.since || d.since, thr, alertN, scopeOpt('sessions'))
  const t = [`# Anomaly (${a.scope}, since ${a.since}, |modified z| > ${a.threshold})`, dataLine(ctx), '']
  if (a.stats) t.push(`Considered ${a.considered} | median ${usd(a.stats.median_usd)} | MAD ${usd(a.stats.mad_usd)} | min ${usd(a.stats.min_usd)} | max ${usd(a.stats.max_usd)}`)
  if (a.reason) t.push(`Not computed: ${a.reason}.`)
  else if (!a.outliers.length) t.push('No outliers.')
  else {
    t.push('', md(['Id', 'Name', 'When', 'Amount', 'Modified z', 'Direction'], a.outliers.map(o => [o.id.slice(0, 12), o.name, o.ts.slice(0, 16).replace('T', ' '), `${usd(o.usd)} (${o.label})`, o.modified_z, o.direction])))
    t.push('', 'high: long or runaway session, expensive model or loop; investigate with a token usage report. low: crash, dropped or unfinished session.')
  }
  if (a.alert) t.push('', `${a.alert.triggered ? 'ALERT' : 'OK'}: ${a.alert.reason}`)
  emit(a, t.join('\n'))
  return a.alert && a.alert.triggered ? 1 : 0
}

// ---------------------------------------------------------------------------
// health (composite gate)
// ---------------------------------------------------------------------------
function cmdHealth() {
  const ctx = context()
  const skip = new Set(String(OPT.skip || '').split(',').map(s => s.trim()).filter(Boolean))
  const checks = []
  const run = (name, fn) => {
    if (skip.has(name)) return
    try { checks.push({ name, ...fn() }) } catch (e) {
      if (!(e instanceof CliError)) throw e
      checks.push({ name, exit: 2, summary: `error: ${e.message}` })
    }
  }
  run('budget', () => {
    requireBudget(ctx)
    const s = budgetStatus(ctx)
    return { exit: s.exit, summary: `${s.level}: ${s.utilization_pct}% of ${usd(s.cap_usd)}${s.lower_bound ? ' (lower bound)' : ''}` }
  })
  run('burn', () => {
    if (!ctx.ledger.exists) throw new CliError('no ledger', 'no_ledger', 2)
    const d = ctx.cfg.ok ? ctx.cfg.burn : { bucket: '1d', lookback: '14d', alert_pct: 100 }
    const b = burnStatus(ctx, d.bucket, d.lookback, alertSetting(d.alert_pct), 'counted')
    return { exit: b.alert && b.alert.triggered ? 1 : 0, summary: b.alert ? b.alert.reason : 'alert disabled' }
  })
  run('anomaly', () => {
    if (!ctx.ledger.exists) throw new CliError('no ledger', 'no_ledger', 2)
    const d = ctx.cfg.ok ? ctx.cfg.anomaly : { since: '30d', threshold: 3.5, alert_outliers: 1 }
    const a = anomalyStatus(ctx, d.since, num(d.threshold), alertSetting(d.alert_outliers), 'sessions')
    return { exit: a.alert && a.alert.triggered ? 1 : 0, summary: a.reason ? `not computed: ${a.reason}` : `${a.outliers.length} outlier session(s)` }
  })
  run('projection', () => {
    if (!ctx.ledger.exists) throw new CliError('no ledger', 'no_ledger', 2)
    if (!ctx.cfg.ok) return ctx.cfg.error === 'no_config' ? { exit: 0, summary: 'no budget configured; skipped' } : { exit: 2, summary: `config invalid: ${ctx.cfg.detail}` }
    const p = projectionStatus(ctx, ctx.cfg.projection.window)
    return { exit: p.alert ? 1 : 0, summary: `month end ${usd(p.projected_month_end_usd)} vs cap ${usd(p.budget.cap_usd)} at ${usd(p.usd_per_day)}/day` }
  })
  const exit = checks.length ? Math.max(...checks.map(c => c.exit)) : 0
  const res = { ok: exit === 0, exit, checks, skipped: [...skip], generated_at: NOW.toISOString() }
  emit(res, [`# Spend health: ${exit === 0 ? 'HEALTHY' : exit === 1 ? 'ALERT' : 'CONFIG/DATA ERROR'} (exit ${exit})`, dataLine(ctx), '',
    md(['Check', 'Exit', 'Detail'], checks.map(c => [c.name, c.exit, c.summary]))].join('\n'))
  return exit
}

// ---------------------------------------------------------------------------
// budget (show / set)
// ---------------------------------------------------------------------------
function readRawConfig() {
  try { return JSON.parse(fs.readFileSync(CONFIG_FILE, 'utf8')) } catch (e) {
    if (e.code === 'ENOENT') return null
    throw new CliError(`${CONFIG_FILE} exists but cannot be parsed; fix or move it by hand first`, 'invalid_config', 2)
  }
}
function cmdBudget() {
  const sub = POS[0] || 'show'
  if (sub === 'show') {
    const raw = readRawConfig()
    emit({ ok: true, file: CONFIG_FILE, config: raw }, raw ? `${CONFIG_FILE}\n${JSON.stringify(raw, null, 2)}` : `No config at ${CONFIG_FILE}. Set one with: budget set --cap <usd>`)
    return 0
  }
  if (sub !== 'set') usage('budget takes "show" or "set"')
  const current = readRawConfig()
  const next = { ...(current || {}) }
  if (OPT.cap !== undefined) {
    const cap = num(OPT.cap)
    if (cap === null || cap <= 0) usage('--cap must be a positive USD amount')
    next.monthly_cap_usd = cap
  }
  if (OPT['include-llm-sessions'] !== undefined) {
    const v = String(OPT['include-llm-sessions']).toLowerCase()
    if (!['yes', 'no', 'true', 'false'].includes(v)) usage('--include-llm-sessions takes yes or no')
    next.include_llm_sessions = v === 'yes' || v === 'true'
  }
  if (OPT.thresholds !== undefined) {
    const p = String(OPT.thresholds).split(',').map(Number)
    if (p.length !== 4) usage('--thresholds takes four comma-separated fractions: info,warning,critical,hard_stop (e.g. 0.5,0.75,0.9,1)')
    next.thresholds = { info: p[0], warning: p[1], critical: p[2], hard_stop: p[3] }
  }
  if (next.monthly_cap_usd === undefined) usage('no cap yet: pass --cap <usd>')
  next.currency = next.currency || 'USD'
  if (next.include_llm_sessions === undefined) next.include_llm_sessions = false
  next.thresholds = { ...DEFAULT_THRESHOLDS, ...(next.thresholds || {}) }
  const terr = validateThresholds(next.thresholds)
  if (terr) usage(terr)
  next.set_at = NOW.toISOString()
  const raising = current && num(current.monthly_cap_usd) !== null && next.monthly_cap_usd > num(current.monthly_cap_usd)
  const head = [
    `Config file: ${CONFIG_FILE}`,
    `Current: ${current ? JSON.stringify(current, null, 2) : '(none)'}`,
    `Proposed: ${JSON.stringify(next, null, 2)}`,
  ]
  if (raising) head.push('', 'This RAISES the cap. The friction is the point: confirm the user understands why spend hit the cap before raising it.')
  if (!OPT.yes) {
    emit({ ok: true, dry_run: true, current, proposed: next, raising_cap: !!raising },
      head.concat(['', 'Dry run: nothing written. Show the full proposed config to the user, get an explicit yes, then re-run with --yes.']).join('\n'))
    return 0
  }
  ensureDir()
  refuseSymlink(CONFIG_FILE)
  const tmp = path.join(DIR, `.config.json.${process.pid}.tmp`)
  fs.writeFileSync(tmp, JSON.stringify(next, null, 2) + '\n', { mode: 0o600, flag: 'wx' })
  fs.renameSync(tmp, CONFIG_FILE)
  const pick = c => (c ? { monthly_cap_usd: c.monthly_cap_usd, include_llm_sessions: c.include_llm_sessions, thresholds: c.thresholds } : null)
  appendRows([{ kind: 'config_change', ts: NOW.toISOString(), from: pick(current), to: pick(next) }])
  emit({ ok: true, written: CONFIG_FILE, config: next, ledger: LEDGER_FILE }, head.concat(['', `Written. Change logged in ${LEDGER_FILE}.`]).join('\n'))
  return 0
}

// ---------------------------------------------------------------------------
// sync-sessions: backfill session snapshots from local transcripts
// ---------------------------------------------------------------------------
function* walkJsonl(dir) {
  let ents
  try { ents = fs.readdirSync(dir, { withFileTypes: true }) } catch { return }
  for (const e of ents) {
    const p = path.join(dir, e.name)
    if (e.isDirectory()) yield* walkJsonl(p)
    else if (e.isFile() && e.name.endsWith('.jsonl')) yield p
  }
}
function maxUsage(a, b) {
  if (!a) return b
  const out = { ...a }
  for (const k of Object.keys(b)) {
    if (typeof b[k] === 'number') out[k] = Math.max(a[k] || 0, b[k])
    else if (b[k] && typeof b[k] === 'object' && !Array.isArray(b[k])) out[k] = maxUsage(a[k], b[k])
  }
  return out
}
function usageTokens(u) {
  const cc = u.cache_creation && typeof u.cache_creation === 'object' ? u.cache_creation : null
  const c1h = cc ? nonNeg(cc.ephemeral_1h_input_tokens) || 0 : 0
  const c5m = cc ? nonNeg(cc.ephemeral_5m_input_tokens) || 0 : nonNeg(u.cache_creation_input_tokens) || 0
  return {
    input: nonNeg(u.input_tokens) || 0, output: nonNeg(u.output_tokens) || 0,
    cache_write_5m: c5m, cache_write_1h: c1h, cache_read: nonNeg(u.cache_read_input_tokens) || 0,
  }
}
function cmdSync() {
  const root = path.resolve(OPT['projects-dir'] || path.join(os.homedir(), '.claude', 'projects'))
  const sinceMs = parseDuration(OPT.since || '30d', '--since')
  const cutoff = NOW.getTime() - sinceMs
  const files = [...walkJsonl(root)]
    .map(p => ({ p, sub: p.split(path.sep).includes('subagents') || p.split(path.sep).includes('workflows') }))
    .filter(f => { try { return fs.statSync(f.p).mtimeMs >= cutoff } catch { return false } })
    .sort((a, b) => Number(a.sub) - Number(b.sub)) // parents first: replayed uuids belong to the parent
  const seenUuid = new Set()
  const responses = new Map() // requestId -> {sid, usage, model}
  const lastTs = new Map()
  for (const { p } of files) {
    let text
    try { text = fs.readFileSync(p, 'utf8') } catch { continue }
    const fileSid = path.basename(p, '.jsonl')
    for (const line of text.split('\n')) {
      if (!line) continue
      let e
      try { e = JSON.parse(line) } catch { continue }
      if (e.uuid) { if (seenUuid.has(e.uuid)) continue; seenUuid.add(e.uuid) }
      const sid = String(e.sessionId || fileSid)
      const ts = e.timestamp ? Date.parse(e.timestamp) : NaN
      if (!isNaN(ts) && ts > (lastTs.get(sid) || 0)) lastTs.set(sid, ts)
      if (e.type !== 'assistant' || !e.message || !e.message.usage) continue
      const key = e.requestId || e.message.id || `${p}:${e.uuid || line.length}`
      const prev = responses.get(key)
      if (prev && prev.sid !== sid) continue // first owner keeps it
      responses.set(key, { sid, usage: maxUsage(prev && prev.usage, e.message.usage), model: e.message.model || (prev && prev.model) || '(unknown model)' })
    }
  }
  const perSession = new Map()
  for (const r of responses.values()) {
    if (r.model === '<synthetic>') continue
    const s = perSession.get(r.sid) || {}
    const t = usageTokens(r.usage)
    const cur = s[r.model] || { input: 0, output: 0, cache_write_5m: 0, cache_write_1h: 0, cache_read: 0 }
    for (const k of Object.keys(cur)) cur[k] += t[k]
    s[r.model] = cur
    perSession.set(r.sid, s)
  }
  const cfg = loadConfig()
  const prices = loadPrices(cfg.ok ? cfg.price_max_age_days : 90)
  const usable = prices.exists && !prices.error ? prices : null
  const ledger = loadLedger()
  const rows = []
  let hookOwned = 0
  let unchanged = 0
  let unpricedRows = 0
  for (const [sid, byModel] of perSession) {
    const totals = { input: 0, output: 0, cache_write_5m: 0, cache_write_1h: 0, cache_read: 0 }
    for (const t of Object.values(byModel)) for (const k of Object.keys(totals)) totals[k] += t[k]
    if (!totalTokens(totals)) continue
    const existing = ledger.sessions.get(sid)
    if (existing && existing.source !== 'sync') { hookOwned++; continue } // never override the logging hook
    if (existing && JSON.stringify(existing.tokens) === JSON.stringify(totals) && existing.price_as_of === (usable ? usable.as_of : null)) { unchanged++; continue }
    const priced = usable ? priceByModel(Object.entries(byModel), usable) : { usd: null, unpriced: Object.entries(byModel).map(([m, t]) => ({ name: m, tokens: totalTokens(t) })) }
    if (priced.usd === null) unpricedRows++
    let dom = null
    for (const [m, t] of Object.entries(byModel)) if (!dom || totalTokens(t) > dom[1]) dom = [m, totalTokens(t)]
    rows.push({
      kind: 'session', ts: new Date(lastTs.get(sid) || NOW.getTime()).toISOString(), session_id: sid, source: 'sync',
      model: dom ? dom[0] : null, by_model: byModel, tokens: totals,
      cost_usd: priced.usd === null ? null : r6(priced.usd), cost_basis: priced.usd === null ? null : 'table',
      price_as_of: usable ? usable.as_of : null, unpriced_models: priced.unpriced.map(u => u.name),
    })
  }
  const summary = {
    ok: true, dry_run: !!OPT['dry-run'], projects_dir: root, files_scanned: files.length, sessions_seen: perSession.size,
    to_write: rows.length, skipped_hook_owned: hookOwned, unchanged, written_without_price: unpricedRows,
    prices: usable ? usable.as_of : null, ledger: LEDGER_FILE,
  }
  if (!OPT['dry-run']) appendRows(rows)
  emit(summary, [
    `sync-sessions${OPT['dry-run'] ? ' (dry run, nothing written)' : ''}: ${files.length} transcript file(s), ${perSession.size} session(s)`,
    `${OPT['dry-run'] ? 'would write' : 'wrote'} ${rows.length} snapshot(s); skipped ${hookOwned} owned by the logging hook; ${unchanged} unchanged`,
    unpricedRows ? `${unpricedRows} snapshot(s) have no price: they stay Unavailable until prices.json covers their model.` : 'all written snapshots priced from prices.json',
    !usable ? 'No usable prices.json: costs left Unavailable (tokens recorded).' : `prices.json as_of ${usable.as_of}${usable.stale ? ' (STALE)' : ''}`,
  ].join('\n'))
  return 0
}

// ---------------------------------------------------------------------------
// main
// ---------------------------------------------------------------------------
const HELP = `spend.mjs <command> [options]   (data dir: --dir, $SPEND_DIR, or ~/.claude/spend)
  report  [--period month|prev-month|today|yesterday|7d|30d|YYYY-MM|all] [--json]
  csv     [--period ...] [--out file.csv]
  add     --amount <usd|unavailable> --basis measured|manual|estimated|extrapolated --provider <name>
          [--tool <name>] [--note <text>] [--id <id>] [--ts <ISO>] [--units N --unit-name images] [--session-id id]
  void    <id> --reason <text> [--status void|refunded]
  void    --provider <name> [--tool t] [--period p] [--basis b] --reason <text> [--yes]
  check   [--plus <usd>] [--json]          exit 1 at HARD_STOP (or if --plus would reach it), 2 on config/data error
  projection [--window 7d] [--json]       exit 1 if the month is projected to end at or above the hard stop
  burn    [--bucket 1d] [--lookback 14d] [--alert-pct 100] [--scope counted|api|sessions|all]
  anomaly [--since 30d|all] [--threshold 3.5] [--alert-outliers 1] [--scope sessions|api|counted|all]
  health  [--skip budget,burn,anomaly,projection] [--json]   exit = max of the four
  alert   --file <alerts file> [--source spend] [--warn-label T] [--stop-label T] [--dry-run] [--json]
          warning once a month, hard stop once a day; exit 1 at HARD_STOP, 2 when the cap or ledger is unknown
  budget  show | set [--cap <usd>] [--include-llm-sessions yes|no] [--thresholds 0.5,0.75,0.9,1] [--yes]
  sync-sessions [--projects-dir dir] [--since 30d] [--dry-run]
Turkish aliases: rapor, kaydet, iptal, kontrol, projeksiyon, ivme, aykiri, saglik, butce, senkron, alarm.
Global: --dir <path>, --now <ISO> (testing), --json.
  --legacy-file <path> (check, add): the profile's budget.legacy_file {monthly_cap_usd, alert_thresholds,
          entries[{period, amount_usd}]} is the budget source instead of the data dir; unknown is never zero.`

function main() {
  init()
  let cmd = POS.shift() || 'help'
  cmd = ALIASES[cmd] || cmd
  if (!COMMANDS.has(cmd)) usage(`unknown command "${cmd}"\n${HELP}`)
  switch (cmd) {
    case 'help': process.stdout.write(HELP + '\n'); return 0
    case 'report': return cmdReport()
    case 'csv': return cmdCsv()
    case 'add': return cmdAdd()
    case 'void': return cmdVoid()
    case 'check': return cmdCheck()
    case 'projection': return cmdProjection()
    case 'burn': return cmdBurn()
    case 'anomaly': return cmdAnomaly()
    case 'health': return cmdHealth()
    case 'budget': return cmdBudget()
    case 'sync-sessions': return cmdSync()
    case 'alert': return cmdAlert()
  }
  return 2
}

try {
  process.exitCode = main()
} catch (e) {
  const err = e instanceof CliError ? e : new CliError(`unexpected error: ${e && e.message ? e.message : e}`, 'internal', 2)
  if (JSON_MODE) process.stdout.write(JSON.stringify({ ok: false, error: err.code, message: err.message, exit: err.exit }, null, 2) + '\n')
  else process.stderr.write(`spend: ${err.message}\n`)
  process.exitCode = err.exit
}
