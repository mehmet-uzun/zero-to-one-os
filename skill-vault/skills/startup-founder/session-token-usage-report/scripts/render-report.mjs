#!/usr/bin/env node
/**
 * render-report.mjs
 *
 * Builds the self-contained HTML report from the analyzer's JSON and the two
 * small HTML fragments the agent writes (findings, recommendations). The agent
 * never has to open or edit the large HTML file: data goes in here, verbatim.
 *
 * Usage:
 *   node render-report.mjs --data <report.json> --out <report.html>
 *                          [--findings <fragment.html>] [--recs <fragment.html>]
 *                          [--template <template.html>] [--max-items 100]
 *
 * Local files only. Exit codes: 0 written, 2 usage or input error.
 */

import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const argv = process.argv.slice(2)

function opt(name, dflt = null) {
  const i = argv.indexOf(name)
  if (i === -1) return dflt
  const v = argv[i + 1]
  if (v === undefined || v.startsWith('--')) fail(`${name} needs a value`)
  return v
}
function fail(msg) {
  process.stderr.write(`render-report: ${msg}\n`)
  process.exit(2)
}

const DATA = opt('--data')
const OUT = opt('--out')
const FINDINGS = opt('--findings')
const RECS = opt('--recs')
const TEMPLATE = opt('--template', path.join(HERE, '..', 'assets', 'template.html'))
const MAX_ITEMS = parseInt(opt('--max-items', '100'), 10)
if (!DATA || !OUT) fail('usage: --data <report.json> --out <report.html> [--findings f.html] [--recs r.html]')
if (!Number.isFinite(MAX_ITEMS) || MAX_ITEMS < 1) fail('--max-items expects a positive integer')

function readText(p, what) {
  try {
    return fs.readFileSync(p, 'utf8')
  } catch (e) {
    fail(`cannot read ${what} ${p}: ${e.code || e.message}`)
  }
}

let data
try {
  data = JSON.parse(readText(DATA, 'data file'))
} catch {
  fail(`${DATA} is not valid JSON`)
}
if (!data || typeof data !== 'object' || !data.overall) fail(`${DATA} does not look like analyze-sessions output (no "overall")`)

// Keep the embedded blob bounded. The analyzer already caps both lists at 100.
for (const k of ['top_prompts', 'cache_breaks']) {
  if (Array.isArray(data[k]) && data[k].length > MAX_ITEMS) data[k] = data[k].slice(0, MAX_ITEMS)
}

// Fragments carry text copied from transcripts (prompt excerpts, project
// names). They are data. Refuse anything that could execute in the page.
const FORBIDDEN = [
  [/<\s*script/i, '<script>'],
  [/<\s*iframe/i, '<iframe>'],
  [/<\s*(object|embed|link|meta|base|form)\b/i, 'active element'],
  [/\son[a-z]+\s*=/i, 'inline event handler'],
  [/javascript\s*:/i, 'javascript: URL'],
  [/<!--\s*\/?AGENT/i, 'AGENT marker'],
]
function fragment(p, label) {
  if (!p) return null
  const t = readText(p, `${label} fragment`).trim()
  if (!t) fail(`${label} fragment ${p} is empty`)
  for (const [re, what] of FORBIDDEN) {
    if (re.test(t)) fail(`${label} fragment contains ${what}; escape transcript text (&lt; &gt; &amp;) and use only the documented markup`)
  }
  return t
}

function replaceBlock(html, marker, body, label) {
  const open = `<!-- AGENT: ${marker} -->`
  const start = html.indexOf(open)
  if (start === -1) fail(`template has no ${open} block`)
  const end = html.indexOf('<!-- /AGENT -->', start)
  if (end === -1) fail(`template ${label} block is not closed`)
  return html.slice(0, start + open.length) + '\n        ' + body + '\n        ' + html.slice(end)
}

// JSON inside <script>: `</script>` in a string literal still closes the tag.
function jsonForScript(v) {
  return JSON.stringify(v)
    .replace(/</g, '\\u003c')
    .replace(/>/g, '\\u003e')
    .replace(/&/g, '\\u0026')
    .replace(/\u2028/g, '\\u2028')
    .replace(/\u2029/g, '\\u2029')
}

let html = readText(TEMPLATE, 'template')
const dataTag = '<script id="report-data" type="application/json">{}</script>'
if (!html.includes(dataTag)) fail('template has no empty #report-data script tag')
html = html.replace(dataTag, () => `<script id="report-data" type="application/json">${jsonForScript(data)}</script>`)

const f = fragment(FINDINGS, 'findings')
const r = fragment(RECS, 'recommendations')
if (f) html = replaceBlock(html, 'anomalies', f, 'findings')
if (r) html = replaceBlock(html, 'optimizations', r, 'recommendations')

// 0600, never through a symlink (the report names projects and quotes prompts).
const write = () => fs.writeFileSync(OUT, html, { mode: 0o600, flag: 'wx' })
try {
  write()
} catch (e) {
  if (e.code !== 'EEXIST') fail(`cannot write ${OUT}: ${e.code || e.message}`)
  if (fs.lstatSync(OUT).isSymbolicLink()) fail(`${OUT} is a symlink; refusing to write through it`)
  fs.unlinkSync(OUT)
  write()
}

const kb = (Buffer.byteLength(html) / 1024).toFixed(0)
const projects = Object.keys(data.by_project || {})
process.stdout.write(
  `wrote ${OUT} (${kb} KB)\n` +
    `findings: ${f ? 'filled' : 'placeholder (pass --findings)'}; recommendations: ${r ? 'filled' : 'placeholder (pass --recs)'}\n` +
    `project names in this report (${projects.length}): ${projects.join(', ') || '(none)'}\n`,
)
