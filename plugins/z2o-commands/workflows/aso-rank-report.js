export const meta = {
  name: 'aso-rank-report',
  description: 'Read-only App Store keyword rank report for one app of the profile: target keywords per locale, rank in the first 200 of Apple\'s public search, top 3 rivals, rating and count, change against the previous snapshot; suggestions only. ASO sıra takibi, anahtar kelime sırası raporu, aylık ASO raporu.',
  whenToUse: 'Monthly or after a metadata change. Args (all optional): {app, languages, today, delay, scripts_dir, library_root}; app comes from profile apps[], details in USAGE of the script. Never touches App Store Connect; refused in an isolated directory. Not for a listing audit (aso-listing-audit), keyword research (aso-keyword-researcher) or new metadata (aso-metadata-pack).',
  phases: [
    { title: 'Context', detail: 'apps[] of the profile, isolation check, previous report and snapshot' },
    { title: 'Prepare', detail: 'locales and keywords from the metadata file (read-only), storefront per locale, track id' },
    { title: 'Rank', detail: 'locale groups of three in parallel: aso_rank.py store-rank and aso_tool.py store-app' },
    { title: 'Report', detail: 'snapshot, rank-diff against the previous snapshot, report with suggestions only' },
  ],
}

function normArgs(a) {
  if (a === undefined || a === null) return {}
  if (typeof a === 'string') return { app: a.trim() }
  if (Array.isArray(a)) return { languages: a }
  return typeof a === 'object' ? a : {}
}
const A = normArgs(args)

// Full argument contract; meta keeps only the names. Returned as usage when input is missing or invalid.
const USAGE = 'Args (all optional): {app: apps[].id of the profile (needed when apps[] holds more than one app; a plain string works too), languages: ["en", "tr"] or a comma-separated string (default: every locale of the app; a bare list works too), today: YYYY-MM-DD (default: today), delay: seconds between live requests (0-30; default 3), scripts_dir: folder of the helper scripts (found when omitted), library_root: path of the z2o-os library folder (found when omitted)}. Alias: diller for languages. Profile: apps[] with name, developer, track_id, metadata_file, locales, keywords_max and reports_dir. An empty apps[], an unknown app, or an app whose track id is not found as one unique exact name match returns needs-input. Output: <reports_dir>/<date>-aso.md (the date form of the files already in the folder wins, in an empty folder the profile locale.date_format) and a JSON rank snapshot next to it. Refused inside an isolated directory, because it queries itunes.apple.com. Metadata changes stay a separate, approved step. For a store test plan use store-listing-experiment.'
const APP = String(A.app || '').trim().toLowerCase()
const LANGS = list(A.languages || A.diller).map(s => s.toLowerCase())
const TODAY_ARG = /^\d{4}-\d{2}-\d{2}$/.test(String(A.today || '')) ? String(A.today) : ''
const DELAY = clampNum(parseFloat(A.delay), 0, 30, 3)
const SCRIPTS = A.scripts_dir ? String(A.scripts_dir).replace(/\/+$/, '') : ''
const LIB = A.library_root ? String(A.library_root).replace(/\/+$/, '') : ''
const AM_ROOT = 'the z2o-os plugin root (the installPath of the entry whose key starts with "z2o-os@" in ~/.claude/plugins/installed_plugins.json)'
const NEWEST = 'Only when that entry or file is missing, Glob in the current project, then under ~/.claude/plugins, and take the most recently modified match: the plugin cache keeps old versions.'
const GROUP = 3
// Storefront per language; apps[].locales[].country overrides.
const COUNTRY = { en: 'us', 'en-us': 'us', 'en-gb': 'gb', tr: 'tr', de: 'de', es: 'es', 'es-mx': 'mx', fr: 'fr', it: 'it', ru: 'ru', pt: 'pt', 'pt-br': 'br', ja: 'jp', ko: 'kr', zh: 'cn', 'zh-hans': 'cn', 'zh-hant': 'tw', nl: 'nl', sv: 'se', pl: 'pl', ar: 'sa', hi: 'in', id: 'id', th: 'th', vi: 'vn', uk: 'ua' }

function list(x) {
  if (Array.isArray(x)) return x.map(String).map(s => s.trim()).filter(Boolean)
  if (x === undefined || x === null || x === '') return []
  return String(x).split(',').map(s => s.trim()).filter(Boolean)
}
function clampNum(n, lo, hi, d) { return isNaN(n) ? d : Math.max(lo, Math.min(hi, n)) }
function arr(x) { return Array.isArray(x) ? x : [] }
function fill(t, m) { return t.replace(/%([A-Z_]+)%/g, (x, k) => (Object.prototype.hasOwnProperty.call(m, k) ? String(m[k]) : x)) }
function j(x, cap) { const s = JSON.stringify(x === undefined ? null : x, null, 1); return s.length > (cap || 8000) ? s.slice(0, cap || 8000) + ' ...(truncated)' : s }
function q(s) { return '"' + String(s).replace(/(["\\$`])/g, '\\$1') + '"' }

const failed = []
async function call(prompt, o) {
  for (let i = 0; i < 2; i++) {
    try {
      const r = await agent(prompt, o)
      if (r) return r
      log('no result: ' + o.label)
      break
    } catch (e) {
      log('agent error in ' + o.label + ': ' + String((e && e.message) || e).slice(0, 200))
    }
  }
  failed.push(o.label)
  return null
}

const CTX_SCHEMA = { type: 'object', required: ['ok'], properties: { ok: { type: 'boolean' }, script: { type: 'string' }, json: { type: 'string' }, reason: { type: 'string' } } }
const CTX_PROMPT = `You prepare the profile context of an aso-rank-report run. Use Bash only for the commands below and read no other file.
1. Locate the helper script marketing_ctx.py. %WHERE% Check it: python3 "<path>" selftest must print "selftest ok". If it is missing or fails, return ok false with the reason.
2. Run pwd. Then run: python3 "<path>" context --cwd "<the pwd output>" --aso %FLAGS%
3. Return ok true, the script path in script, and in json the command's stdout exactly as printed (one JSON line, unchanged). Do not summarise or interpret it.`

async function loadCtx(flags) {
  const where = SCRIPTS ? 'It is ' + SCRIPTS + '/marketing_ctx.py.' : 'Find it with a Glob for **/scripts/marketing_ctx.py under ' + AM_ROOT + '. ' + NEWEST
  const r = await call(fill(CTX_PROMPT, { WHERE: where, FLAGS: flags }), { label: 'context', phase: 'Context', schema: CTX_SCHEMA })
  if (!r || !r.ok || !r.json) return null
  try {
    const c = JSON.parse(r.json)
    return c && c.ok ? c : null
  } catch (e) {
    return null
  }
}

const STR = { type: 'string' }
const NUM = { type: 'number' }
const PREP_SCHEMA = {
  type: 'object',
  required: ['locales', 'track_id'],
  properties: {
    metadata_file: STR,
    locales: { type: 'array', items: { type: 'object', required: ['lang', 'keywords'], properties: { lang: STR, country: STR, app_name: STR, keywords: { type: 'array', items: STR } } } },
    track_id: STR,
    track_id_source: STR,
    candidates: { type: 'array', items: { type: 'object', properties: { track_id: STR, name: STR, developer: STR } } },
    notes: STR,
  },
}
const RANK_SCHEMA = {
  type: 'object',
  required: ['results', 'unmeasured'],
  properties: {
    results: { type: 'array', items: { type: 'object', required: ['lang', 'country', 'terms'], properties: {
      lang: STR, country: STR, rating: NUM, rating_count: NUM, version: STR,
      terms: { type: 'array', items: { type: 'object', required: ['term', 'rank', 'top3', 'source'], properties: { term: STR, rank: NUM, top3: { type: 'array', items: STR }, source: STR } } },
    } } },
    unmeasured: { type: 'array', items: STR },
  },
}
const REPORT_SCHEMA = { type: 'object', required: ['report_path', 'summary'], properties: { report_path: STR, snapshot_path: STR, summary: STR, biggest_changes: { type: 'array', items: STR } } }

// ---------------------------------------------------------------------------

phase('Context')
const CTX = await loadCtx((APP ? '--app ' + q(APP) + ' ' : '') + (TODAY_ARG ? '--today ' + TODAY_ARG : ''))
if (!CTX) return { status: 'error', message: 'The profile context could not be read (marketing_ctx.py missing or failed); nothing was measured.', failed_agents: failed }
if ((CTX.isolation || {}).cwd_isolated) {
  return { status: 'refused', reason: 'The working directory is inside an isolated directory: this run sends search requests to itunes.apple.com.', message: 'Run aso-rank-report from a session outside the isolated directory.' }
}
const APPS = arr(CTX.apps)
if (!APPS.length) {
  return { status: 'needs-input', usage: USAGE, questions: ['apps[] in the profile is empty: add the app (id, name, developer, track_id if known, metadata_file or locales, reports_dir).'], missing: ['apps[].id', 'apps[].name', 'apps[].metadata_file'] }
}
if (APP && arr(CTX.unknown_apps).length) return { status: 'needs-input', usage: USAGE, questions: ['apps[] has no entry "' + APP + '".'], known_apps: arr(CTX.app_ids) }
if (!APP && APPS.length > 1) return { status: 'needs-input', usage: USAGE, questions: ['Which app? Rerun with args.app set to one of: ' + arr(CTX.app_ids).join(', ')], known_apps: arr(CTX.app_ids) }
const APPX = APP ? APPS.filter(x => x.id === APP)[0] : APPS[0]
if (!APPX.metadata_exists && !arr(APPX.locales).length) {
  return { status: 'needs-input', usage: USAGE, questions: ['apps[' + APPX.id + '] needs a readable metadata_file or locales with keywords.'], metadata_file: APPX.metadata_file }
}
const TODAY = TODAY_ARG || CTX.today
const REPORT = APPX.aso_report || {}
const SNAP = APPX.aso_snapshot || {}
const REPORTS_DIR = REPORT.dir || APPX.reports_dir || './aso-reports'
const LO = CTX.locale || {}
const NOTICE = ((CTX.approval || {}).notices || {}).external_data
if (NOTICE) log(NOTICE + ': keyword search requests -> itunes.apple.com (public, keyless); nothing else leaves.')

phase('Prepare')
const PREP = await call(`You prepare an App Store keyword rank report. Read-only: change no file${arr(APPX.reference_dirs).length ? '; ' + APPX.reference_dirs.join(', ') + ' are read-only reference folders, never write there' : ''}.
App: ${APPX.name}${APPX.developer ? ' by ' + APPX.developer : ''}, platform ${APPX.platform}. Known track id: ${APPX.track_id || 'none'}.
1. Locales and keywords: ${arr(APPX.locales).length ? 'use these locales: ' + j(APPX.locales, 2000) + '. ' : ''}${APPX.metadata_file ? 'From ' + APPX.metadata_file + ' read every locale section (or JSON package locale), its app name, and its keyword field (comma separated); add the main terms of the app name and subtitle. Keep each locale\'s list unique, at most ' + APPX.keywords_max + ' terms, in the order the file gives them. A .docx file needs a converter: skip it when none is installed and say so in notes.' : ''}
${LANGS.length ? 'Only these languages: ' + LANGS.join(', ') + '.' : 'All locales.'}
2. country: the storefront the file names for a locale, otherwise leave it empty (the caller maps the language).
3. Track id: the known one, else look for it in the metadata file${arr(APPX.reference_dirs).length ? ' and in file names and text under the reference folders' : ''}; else find aso_tool.py with a Glob for **/aso-metadata-pack/scripts/aso_tool.py under ${AM_ROOT}${LIB ? ' (it is ' + LIB + '/aso-mobil/aso-metadata-pack/scripts/aso_tool.py)' : ''} and run: python3 "<path>" store-search --term ${q(APPX.name)} --country us --limit 10. Accept only an exact name match${APPX.developer ? ' with developer ' + APPX.developer : ''}; return all exact matches in candidates. track_id is empty when there is not exactly one. track_id_source says where it came from.`, { label: 'prepare', phase: 'Prepare', schema: PREP_SCHEMA })

if (!PREP) return { status: 'error', message: 'The prepare agent failed twice; nothing was measured.', failed_agents: failed }
const TRACK = String(APPX.track_id || PREP.track_id || '').trim()
if (!TRACK) {
  return { status: 'needs-input', usage: USAGE, questions: ['The track id of ' + APPX.name + ' could not be found as one exact match' + (arr(PREP.candidates).length ? ' (candidates: ' + PREP.candidates.map(c => c.track_id + ' ' + c.name + ' / ' + (c.developer || '?')).join('; ') + ')' : '') + '. Add apps[' + APPX.id + '].track_id to the profile.'] }
}
const seenLang = {}
const LOCALES = arr(PREP.locales).map(l => {
  const lang = String(l.lang || '').trim()
  const key = lang.toLowerCase()
  const override = arr(APPX.locales).filter(x => String(x.lang).toLowerCase() === key)[0]
  const kws = []
  arr(l.keywords).map(s => String(s).trim()).filter(Boolean).forEach(k => { if (kws.map(x => x.toLowerCase()).indexOf(k.toLowerCase()) < 0) kws.push(k) })
  return { lang: lang, country: String((override && override.country) || l.country || COUNTRY[key] || COUNTRY[key.split('-')[0]] || '').toLowerCase(), app_name: l.app_name || APPX.name, keywords: kws.slice(0, APPX.keywords_max || 12) }
}).filter(l => {
  if (!l.lang || !l.keywords.length || seenLang[l.lang.toLowerCase()]) return false
  if (LANGS.length && LANGS.indexOf(l.lang.toLowerCase()) < 0) return false
  seenLang[l.lang.toLowerCase()] = true
  return true
})
const NOCOUNTRY = LOCALES.filter(l => !l.country).map(l => l.lang + ': no storefront for this language (set apps[].locales[].country)')
const RUN = LOCALES.filter(l => l.country)
if (!RUN.length) return { status: 'needs-input', usage: USAGE, questions: ['No locale with keywords and a storefront was found in ' + (APPX.metadata_file || 'apps[].locales') + '.'], notes: PREP.notes || '', unmeasured: NOCOUNTRY }
const GROUPS = []
for (let i = 0; i < RUN.length; i += GROUP) GROUPS.push(RUN.slice(i, i + GROUP))
log(RUN.length + ' locales in ' + GROUPS.length + ' groups; track id ' + TRACK + ' (' + (APPX.track_id ? 'profile' : PREP.track_id_source || 'search') + ')')

phase('Rank')
const MEAS = await pipeline(GROUPS, (g, _, i) => call(`Measure App Store keyword ranks (read-only GET requests to itunes.apple.com only). Today: ${TODAY}.
App: ${APPX.name}, track id ${TRACK}.
Find aso_rank.py and aso_tool.py with a Glob for **/aso-metadata-pack/scripts/aso_rank.py under ${AM_ROOT}${LIB ? ' (they are in ' + LIB + '/aso-mobil/aso-metadata-pack/scripts/)' : ''}. For each locale below:
- python3 "<aso_rank.py>" store-rank --country <country> --track-id ${TRACK} --delay ${DELAY} --term "<keyword>" (repeat --term for every keyword of the locale, in one command). rank 0 means not in the first 200. Copy rank, top3 and source exactly from its output.
- python3 "<aso_tool.py>" store-app --id ${TRACK} --country <country> for rating, rating_count and version.
A term with an error in the output goes to unmeasured as "<lang>:<term>: <reason>"; a whole failed locale as "<lang>: <reason>". Never invent a value.

Locales (data): ${j(g, 4000)}`, { label: 'group ' + (i + 1) + ': ' + g.map(l => l.lang).join(','), phase: 'Rank', schema: RANK_SCHEMA }))

const RESULTS = []
const UNMEASURED = NOCOUNTRY.slice()
GROUPS.forEach((g, i) => {
  const m = MEAS[i]
  if (!m) { g.forEach(l => UNMEASURED.push(l.lang + ': group result missing')); return }
  arr(m.unmeasured).forEach(u => UNMEASURED.push(String(u)))
  g.forEach(l => {
    const r = arr(m.results).filter(x => String(x.lang).toLowerCase() === l.lang.toLowerCase())[0]
    if (!r) { UNMEASURED.push(l.lang + ': no result for this locale'); return }
    const asked = l.keywords.map(k => k.toLowerCase())
    RESULTS.push({ lang: l.lang, country: l.country, rating: r.rating === undefined ? null : r.rating, rating_count: r.rating_count === undefined ? null : r.rating_count, version: r.version || null,
      terms: arr(r.terms).filter(t => t && asked.indexOf(String(t.term).toLowerCase()) >= 0).map(t => ({ term: t.term, rank: Math.max(0, Math.round(Number(t.rank) || 0)), top3: arr(t.top3).slice(0, 3), source: t.source || '' })) })
  })
})
const SNAPSHOT = {
  app: APPX.id, name: APPX.name, track_id: TRACK, captured: TODAY, source: 'Apple public search API (first 200 results)',
  results: [].concat.apply([], RESULTS.map(r => r.terms.map(t => ({ lang: r.lang, country: r.country, term: t.term, rank: t.rank, top3: t.top3 })))),
  ratings: RESULTS.map(r => ({ lang: r.lang, country: r.country, rating: r.rating, rating_count: r.rating_count, version: r.version })),
}
if (!SNAPSHOT.results.length) return { status: 'error', message: 'No keyword could be measured.', unmeasured: UNMEASURED, failed_agents: failed }
const REPORT_PATH = REPORT.path || (REPORTS_DIR + '/' + TODAY + '-aso.md')
const SNAP_PATH = SNAP.path || REPORT_PATH.replace(/\.md$/, '.json')

phase('Report')
const REP = await call(`Write the App Store keyword rank report. Use the aso-keyword-researcher, aso-listing-audit and store-listing-experiment methods for the suggestions if you find them${LIB ? ' (' + LIB + '/aso-mobil/)' : ''}. Base everything only on the measurements below and the previous data.
Write the report in the language with code ${LO.lang || 'en'}.${LO.no_em_dash ? ' Never use the em dash character.' : ''} Show dates as ${LO.date_format || 'YYYY-MM-DD'}.
Write exactly two files (mkdir -p the folder), nothing else, and send nothing to App Store Connect:
1. ${SNAP_PATH}: the snapshot JSON below, exactly as given.
2. ${REPORT_PATH}: the report.
Previous data: ${SNAP.previous ? 'snapshot ' + SNAP.previous + '. Find aso_rank.py (Glob **/aso-metadata-pack/scripts/aso_rank.py under ' + AM_ROOT + ') and run: python3 "<path>" rank-diff ' + q(SNAP.previous) + ' ' + q(SNAP_PATH) + ' after writing file 1; use its rising, falling, entered and left lists as the change data.' : REPORT.previous ? 'no snapshot; read the previous report ' + REPORT.previous + ' for last ranks and compare by hand.' : 'none, this is the first report.'}
Structure:
1. Title, date, method note: ranks come from Apple's public search API and can differ from the personalised rank in the App Store app.
2. Summary: the five biggest risers and fallers, keywords outside the first 200, rating and rating count change.
3. One table per locale: keyword, rank now, previous rank, change, top 3.
4. Rival notes: apps that lead on several keywords.
5. Suggestions only: replacement candidates for unranked or falling keywords with the reason, subtitle and description ideas. End each with: "Applying it: a metadata update after approval; this report sends nothing."
6. Unmeasured items.

App: ${j({ id: APPX.id, name: APPX.name, track_id: TRACK }, 500)}
Prepare notes: ${PREP.notes || '-'}
Snapshot (data): ${j(SNAPSHOT, 30000)}
Ratings and versions: ${j(SNAPSHOT.ratings, 3000)}
Unmeasured: ${j(UNMEASURED, 3000)}`, { label: 'report', phase: 'Report', schema: REPORT_SCHEMA })

return {
  status: REP && !UNMEASURED.length ? 'done' : 'done-with-gaps',
  app: APPX.id,
  report: REP ? REP.report_path : null,
  planned_report: REPORT_PATH,
  snapshot: SNAP_PATH,
  previous: SNAP.previous || REPORT.previous || null,
  locales: RUN.map(l => l.lang + ':' + l.country),
  measured: SNAPSHOT.results.length,
  not_in_top200: SNAPSHOT.results.filter(r => !r.rank).length,
  changes: REP && REP.biggest_changes ? REP.biggest_changes : [],
  summary: REP ? REP.summary : 'The report agent returned nothing; the snapshot is in this result.',
  snapshot_data: REP ? undefined : SNAPSHOT,
  unmeasured: UNMEASURED,
  failed_agents: failed,
}
