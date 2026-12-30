#!/usr/bin/env node
/**
 * provider-usage.mjs - optional, read-only bridge to a provider's own usage or
 * credits CLI, for "Measured" figures. It never writes the ledger, config or
 * the provider's settings; you record a figure yourself with `spend.mjs add
 * --basis measured` after the user agrees.
 *
 *   node provider-usage.mjs list                     # configured sources (names and argv)
 *   node provider-usage.mjs run <name> [--include-identities]
 *
 * Sources are an allowlist in <spend-dir>/config.json:
 *   "measured_sources": { "acme": { "argv": ["acme-cli", "usage", "--format", "json"], "timeout_s": 60 } }
 * Only names in that map can run. argv is executed without a shell. Arguments
 * that look like a write or an auth action are refused even if configured.
 *
 * Output (stdout, JSON): { source, fetched_at, exit_code, payload } with secrets
 * always redacted and identities (emails, account ids, names) redacted unless
 * --include-identities. Each stream is capped at 1 MiB; a timeout kills the
 * whole process group. Exit: the CLI's exit code, 124 on timeout, 2 on usage
 * or config error.
 */

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { spawn } from 'node:child_process'

const MAX_CAPTURE = 1024 * 1024
const SECRET = '<redacted:secret>'
const IDENTITY = '<redacted:identity>'
const EMAIL = '<redacted:email>'
const EMAIL_RE = /\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b/gi
const BEARER_RE = /\bbearer\s+[A-Z0-9._~+/=-]+/gi
const JWT_RE = /\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b/g
const LABELED_SECRET_RE = /\b(authorization|api[_-]?key|access[_-]?token|refresh[_-]?token|id[_-]?token|session(?:id)?|secret|password|passwd|cookie|set-cookie)(\s*[:=]\s*)([^\s,;]+)/gi
const WORD_SECRET_RE = /\b(token|secret|password|passwd|cookie)\s+([A-Z0-9._~+/=-]{6,})\b/gi
const SECRET_KEY_RE = /(authorization|api[_-]?key|access[_-]?token|refresh[_-]?token|id[_-]?token|session(?:id)?|secret|password|passwd|cookie)/i
const IDENTITY_KEYS = new Set(['accountemail', 'accountorganization', 'accountid', 'accountname', 'email', 'organization', 'userid', 'username', 'login', 'owner'])
// Defense in depth: even a configured source may not carry these verbs.
const DENY_ARGS = new Set(['login', 'logout', 'auth', 'set', 'unset', 'enable', 'disable', 'delete', 'remove', 'rm',
  'write', 'reset', 'update', 'upgrade', 'install', 'uninstall', 'add', 'create', 'purchase', 'buy', 'pay', 'topup',
  'top-up', 'refill', 'subscribe', 'cancel', 'rotate', 'revoke', 'import', 'push', 'deploy'])

function out(obj) { process.stdout.write(JSON.stringify(obj, null, 2) + '\n') }
function fail(kind, message, code = 2) { out({ error: { kind, message: redactText(message, false) } }); process.exit(code) }

function redactText(v, ids) {
  let s = String(v)
  s = s.replace(JWT_RE, SECRET)
  s = s.replace(BEARER_RE, 'Bearer ' + SECRET)
  s = s.replace(LABELED_SECRET_RE, (_, k, sep) => k + sep + SECRET)
  s = s.replace(WORD_SECRET_RE, (_, k) => k + ' ' + SECRET)
  if (!ids) s = s.replace(EMAIL_RE, EMAIL)
  return s
}
const normKey = k => String(k).toLowerCase().replace(/[^a-z0-9]/g, '')
function redact(v, ids, key = null) {
  if (key && SECRET_KEY_RE.test(key)) return SECRET
  if (key && !ids && IDENTITY_KEYS.has(normKey(key)) && v !== null && v !== undefined) return normKey(key).includes('email') ? EMAIL : IDENTITY
  if (Array.isArray(v)) return v.map(x => redact(x, ids))
  if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, redact(x, ids, k)]))
  if (typeof v === 'string') return redactText(v, ids)
  return v
}

function loadSources() {
  const dir = path.resolve(process.env.SPEND_DIR || path.join(os.homedir(), '.claude', 'spend'))
  const file = path.join(dir, 'config.json')
  let cfg
  try { cfg = JSON.parse(fs.readFileSync(file, 'utf8')) } catch (e) {
    fail('config', e.code === 'ENOENT' ? `no config at ${file}` : `${file} is not readable JSON`)
  }
  const src = cfg && cfg.measured_sources
  if (!src || typeof src !== 'object') fail('config', `no "measured_sources" in ${file}; add one only with the user's explicit agreement`)
  return src
}

function validate(name, s) {
  if (!s || !Array.isArray(s.argv) || !s.argv.length || !s.argv.every(a => typeof a === 'string' && a.length && a.length < 256))
    fail('config', `source "${name}": argv must be a non-empty array of strings`)
  for (const a of s.argv.slice(1)) {
    if (DENY_ARGS.has(a.toLowerCase())) fail('refused', `source "${name}": argument "${a}" looks like a write or auth action; this bridge is read-only`)
  }
  const t = Number(s.timeout_s ?? 60)
  if (!Number.isFinite(t) || t < 1 || t > 600) fail('config', `source "${name}": timeout_s must be between 1 and 600`)
  return t * 1000
}

function run(argv, timeoutMs) {
  return new Promise(resolve => {
    let child
    try {
      child = spawn(argv[0], argv.slice(1), { stdio: ['ignore', 'pipe', 'pipe'], detached: true, shell: false })
    } catch (e) { resolve({ code: 127, stdout: '', stderr: String(e.message), timedOut: false }); return }
    const bufs = { stdout: [], stderr: [] }
    const sizes = { stdout: 0, stderr: 0 }
    for (const k of ['stdout', 'stderr']) {
      child[k].on('data', chunk => { // keep draining, keep only the first 1 MiB
        const room = MAX_CAPTURE - sizes[k]
        if (room > 0) { bufs[k].push(chunk.subarray(0, room)); sizes[k] += Math.min(room, chunk.length) }
      })
    }
    let timedOut = false
    const killGroup = sig => { try { process.kill(-child.pid, sig) } catch { /* gone */ } }
    const timer = setTimeout(() => {
      timedOut = true
      killGroup('SIGTERM')
      setTimeout(() => killGroup('SIGKILL'), 2000).unref()
    }, timeoutMs)
    child.on('error', e => { clearTimeout(timer); resolve({ code: 127, stdout: '', stderr: String(e.message), timedOut: false }) })
    child.on('close', code => {
      clearTimeout(timer)
      resolve({ code: timedOut ? 124 : code ?? 1, stdout: Buffer.concat(bufs.stdout).toString('utf8'), stderr: Buffer.concat(bufs.stderr).toString('utf8'), timedOut })
    })
  })
}

async function main() {
  const [cmd, name, ...rest] = process.argv.slice(2)
  const ids = rest.includes('--include-identities')
  if (cmd === 'list') {
    const src = loadSources()
    out({ sources: Object.fromEntries(Object.entries(src).map(([k, v]) => [k, { argv: Array.isArray(v && v.argv) ? v.argv.map(a => redactText(a, false)) : null }])) })
    return 0
  }
  if (cmd !== 'run' || !name) fail('usage', 'usage: provider-usage.mjs list | run <name> [--include-identities]')
  const src = loadSources()
  if (!Object.prototype.hasOwnProperty.call(src, name)) fail('usage', `"${name}" is not in measured_sources`)
  const timeoutMs = validate(name, src[name])
  const r = await run(src[name].argv, timeoutMs)
  const stderr = redactText(r.stderr, ids).trim()
  if (stderr) process.stderr.write(stderr.slice(0, 2000) + '\n')
  if (r.timedOut) fail('timeout', `source "${name}" exceeded ${timeoutMs / 1000}s and its process group was stopped`, 124)
  let payload
  try { payload = JSON.parse(r.stdout) } catch {
    fail('invalid_json', `source "${name}" did not print JSON (exit ${r.code}); first bytes: ${JSON.stringify(redactText(r.stdout.slice(0, 300), false))}`, r.code || 1)
  }
  out({ source: name, fetched_at: new Date().toISOString(), exit_code: r.code, payload: redact(payload, ids) })
  return r.code
}

main().then(code => { process.exitCode = code }, e => fail('internal', e && e.message ? e.message : String(e)))
