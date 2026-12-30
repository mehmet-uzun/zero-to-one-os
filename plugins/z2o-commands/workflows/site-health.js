export const meta = {
  name: 'site-health',
  description: 'Nightly read-only site health scan (GET and HEAD only): HTTP status, security and cache headers, TLS expiry, 404, robots.txt block, noindex, WordPress user leaks, script hosts, form page; fixed rule table, regression against the last valid measurement. TR: gece site sağlık taraması, regresyon alarmı, teslim edilen header, TLS bitişi.',
  whenToUse: 'Nightly (scheduled-run-gate) or by hand after a deploy. Args (all optional): {sites, expect_noindex, out_dir, date, plugin_root}; default is profile sites[], details in USAGE. Writes snapshots; report and alert only on a regression or repeated blind spot. Never POSTs to a form. Not for an audit with fixes (site-audit-fix) or a full SEO audit (seo-site-audit).',
  phases: [
    { title: 'Targets', detail: 'profile context (sites, folders, locale, isolation) from a python helper with a digest; history from the snapshot files (last valid measurement, blind-spot series)' },
    { title: 'Measure', detail: 'one site-verifier per site: one-line access probe (curl -sv -L), raw values on the final URL, TLS, 404, leaks, robots.txt, noindex, script hosts, form' },
    { title: 'Compare', detail: 'access class (outage or measurement block), fixed rule table, regression against the last valid measurement, blind spot, snapshot with digest, report and alert when needed' },
  ],
}

function argumanlar(a) {
  if (a === undefined || a === null) return {}
  if (typeof a === 'string') return { metin: a.trim() }
  if (Array.isArray(a)) return { siteler: a }
  if (typeof a === 'object') return a
  return {}
}
const A = argumanlar(args)

// Full argument contract; meta keeps only the names. Returned as usage when input is missing or invalid.
const USAGE = 'Args (all optional): {sites: [{name, url, type: wp|static|other, form_page, form_health_url}] (default sites[] of the profile; a bare list works too), expect_noindex: [site names or urls] that are meant to stay out of search (staging; noindex and a root-wide robots.txt block are not errors there, but a lost noindex is a warning; remove the entry when the site goes live), out_dir: replaces paths.reports_dir as the output folder, date: YYYY-MM-DD or the profile date form (default: today), plugin_root: path of the z2o-os plugin (found when omitted)}. Aliases: siteler for sites, tarih for date. Sites whose URL or name matches isolated_dirs[].url_patterns are skipped (fail-closed). Missing sites or report folder returns needs-input before any measurement. Snapshots go to {paths.reports_dir}/site-health/<date>.json (date form: the folder, else the profile), the report to {paths.reports_dir} and the alert to queues.alerts_file; the last two are written only on a regression or a blind spot that lasts 2 or more runs. An access probe separates a real outage (an error on the first night) from a measurement block (not measured).'
const ARG_DATE = String(A.date || A.tarih || '').trim()
const GIVEN_SITES = Array.isArray(A.siteler) ? A.siteler : (Array.isArray(A.sites) ? A.sites : null)
const NOINDEX_BEKLENEN = (Array.isArray(A.expect_noindex) ? A.expect_noindex : [A.expect_noindex]).map(x => String(x || '').trim()).filter(Boolean)
const OUT_DIR = A.out_dir ? String(A.out_dir).replace(/\/+$/, '') : ''
const ROOT_HINT = A.plugin_root ? String(A.plugin_root).replace(/\/+$/, '') : ''
const AM_ROOT = 'the z2o-os plugin root (the installPath of the entry whose key starts with "z2o-os@" in ~/.claude/plugins/installed_plugins.json)'
const NEWEST = 'Only when that entry or file is missing, Glob in the current project, then under ~/.claude/plugins, and take the most recently modified match: the plugin cache keeps old versions.'

function sh(x) { return "'" + String(x).replace(/'/g, "'\\''") + "'" }

async function ajan(prompt, opts) {
  try {
    return await agent(prompt, opts)
  } catch (e) {
    if (opts && opts.agentType) {
      log(opts.agentType + ' agent type unavailable, continuing with the default agent: ' + String((e && e.message) || e).slice(0, 160))
      const o = Object.assign({}, opts)
      delete o.agentType
      return await agent(prompt, o)
    }
    throw e
  }
}

// User-visible strings that are stored in the snapshot, the report or the alert. The language follows locale.lang;
// the Turkish table is a translation shipped with the plugin, not a personal value.
const MSG = {
  tr: {
    noResult: 'ölçüm agent\'ı sonuç döndürmedi',
    proxy: (son, x) => 'ölçüm engeli (sandbox proxy, ' + (son || 'son URL yok') + '): ' + x,
    noProbe: 'erişim yoklaması çıktısı yok ya da kod satırı eksik; engel ile kesinti ayrılamadı',
    sandbox: x => 'ölçüm engeli (sandbox): ' + x,
    outage: n => 'gerçek kesinti: site yanıt vermedi (' + n + ')',
    unknown: 'yanıt yok, engel ya da kesinti işareti tanınmadı',
    bot: 'ölçüm engeli (bot koruması): 403 ve Cloudflare challenge işareti',
    noWitness: n => 'ölçüm engeli (ağ tanığı yok): bu koşuda hiçbir site HTTP yanıtı vermedi; ' + n + ' işareti yerel ağ, DNS ya da sandbox kaynaklı olabilir',
    not2xxRoot: k => 'son yanıt 2xx değil (kod ' + k + '); header, gövde ve yol ölçümü geçersiz',
    on3xx: k => 'son yanıtta ölçülmedi (kod ' + k + '); 3xx yanıtında ölçüm geçersiz',
    not2xx: k => 'ölçülen yanıt 2xx değil (kod ' + k + '); hata sayfasının header ve gövdesi geçersiz',
    offUrl: u => 'ölçüm son URL dışında yapıldı: ' + (u || 'boş'),
    missingCheck: 'agent bu kontrolü döndürmedi',
    noReason: 'sebep yazılmadı',
    badForm: h => 'ham biçimi kurala uymuyor: ' + h,
    accessCtl: h => 'erişim denetimi yanıtı (' + h + '); bu kontrol ölçülemedi',
    needsPair: 'robots-kok ya da noindex ölçülemedi',
    derivedSource: 'robots-kok ve noindex sonuçlarından hesaplandı',
    probeSource: 'erişim yoklaması (curl -sv -L, erisim.ham)',
    base: 'taban',
    outageWhy: 'gerçek kesinti (ölçüm engeli değil), ',
    httpWhy: h => 'HTTP ' + h + ' yanıtı (ölçüm engeli değil), ',
    baseErr: 'taban koşusunda hata',
    worse: 'kural sonucu kötüleşti',
    rawWorse: 'ham değer kötüleşti',
    alarmRegr: (n, l) => '- [ ] Regresyon ' + n + ': ' + l,
    alarmBlind: (s, n, x) => '- [ ] Ölçüm kör noktası: ' + s + ', art arda ' + n + ' koşu son URL\'de hiçbir kontrol ölçülemedi. Sebep: ' + x,
    alarmReport: p => '- Rapor: ' + p,
    histNone: 'geçmiş okunamadı',
    histNoAgent: 'agent sonuç döndürmedi',
    alarmNoAgent: 'alarm agent\'ı sonuç döndürmedi',
    unwritten: 'Yazılamayan alarm',
    langName: 'Turkish',
  },
  en: {
    noResult: 'the measurement agent returned no result',
    proxy: (son, x) => 'measurement block (sandbox proxy, ' + (son || 'no final URL') + '): ' + x,
    noProbe: 'no access probe output or the code line is missing; block and outage cannot be told apart',
    sandbox: x => 'measurement block (sandbox): ' + x,
    outage: n => 'real outage: the site did not answer (' + n + ')',
    unknown: 'no response, and no block or outage marker was recognized',
    bot: 'measurement block (bot protection): 403 with a Cloudflare challenge marker',
    noWitness: n => 'measurement block (no network witness): no site gave an HTTP response in this run; the ' + n + ' marker may come from the local network, DNS or the sandbox',
    not2xxRoot: k => 'final response is not 2xx (code ' + k + '); header, body and path measurements are invalid',
    on3xx: k => 'not measured on the final response (code ' + k + '); a measurement on a 3xx response is invalid',
    not2xx: k => 'measured response is not 2xx (code ' + k + '); headers and body of an error page are invalid',
    offUrl: u => 'measured outside the final URL: ' + (u || 'empty'),
    missingCheck: 'the agent did not return this check',
    noReason: 'no reason given',
    badForm: h => 'raw value does not match the rule format: ' + h,
    accessCtl: h => 'access control response (' + h + '); this check was not measured',
    needsPair: 'robots-kok or noindex was not measured',
    derivedSource: 'computed from the robots-kok and noindex results',
    probeSource: 'access probe (curl -sv -L, erisim.ham)',
    base: 'baseline',
    outageWhy: 'real outage (not a measurement block), ',
    httpWhy: h => 'HTTP ' + h + ' response (not a measurement block), ',
    baseErr: 'error on a baseline run',
    worse: 'rule result got worse',
    rawWorse: 'raw value got worse',
    alarmRegr: (n, l) => '- [ ] Regression ' + n + ': ' + l,
    alarmBlind: (s, n, x) => '- [ ] Measurement blind spot: ' + s + ', ' + n + ' runs in a row with no check measured on the final URL. Reason: ' + x,
    alarmReport: p => '- Report: ' + p,
    histNone: 'history could not be read',
    histNoAgent: 'the agent returned no result',
    alarmNoAgent: 'the alarm agent returned no result',
    unwritten: 'Unwritten alert',
    langName: 'English',
  },
}
let T = MSG.en

const HEDEF_SEMASI = {
  type: 'object',
  properties: { icerik: { type: 'string' }, hata: { type: 'string' } },
  required: ['icerik', 'hata'],
}

const TESPIT_SEMASI = {
  type: 'object',
  properties: { wp: { type: 'boolean' }, kanit: { type: 'string' } },
  required: ['wp', 'kanit'],
}

// The status rule comes from a fixed table: the agent never assigns a status, the script computes it from the raw value
// (the same raw value gives the same status every night).
// yer: 'son' = the final URL of the root page after redirects; 'son-yol' = another path, final response after redirects;
// 'ilk' = a check that deliberately measures the first response (the redirect itself, TLS, ?author=1, form health URL);
// 'yoklama' = the agent does not write it, the script computes it from the code and time line of the access probe.
// bicim: a raw value that does not match is counted as not measured (so a date written for TLS cannot become wrong days).
// yokMu: "yok (X-Frame-Options ve frame-ancestors)" or "başlık yok" also count as missing (spellings seen in format 1 and 2
// snapshots); otherwise a missing header is classed ok and the next night's plain "yok" produces a false regression.
// The raw values are protocol tokens of the snapshot format: never translate them.
const YOK = 'yok'
const KOD = /^\d{3}(\s|$)/
function kodSinifi(h) { const k = parseInt(h, 10); return isNaN(k) ? 0 : Math.floor(k / 100) }
function yokMu(h) { return h === YOK || /^(yok|none|eksik|missing|absent)(\s|\(|,|;|$)/.test(h) || /\syok(\s*\(.*\))?$/.test(h) }
function varsaOk(h) { return yokMu(h) ? 'uyari' : 'ok' }
function hostlar(h) { return yokMu(h) ? [] : h.split(',').map(x => x.trim()).filter(Boolean) }
// Indexability. The agent copies the filtered lines joined with |; cevir turns them into the short raw value that is stored
// and compared ('' = unusable, counted as not measured). ' beklenen' marks a site listed in expect_noindex; it is part of the
// raw value, so removing the site from the list (it went live) makes a forgotten noindex a regression on the next run.
// robots.txt: only the groups for googlebot count, or the * groups when there is none; the longest rule wins and allow wins
// a tie. The filter keeps 3 characters of each path, enough to recognize rules that cover the root. A 4xx robots.txt means no
// restrictions, a 5xx stops crawling.
// kok:kapali = the home page is blocked; kok:yalniz-kok = only the home page is allowed ("Disallow: /" with "Allow: /$").
function robotsOzet(h) {
  const m = /(?:^|\|) ?kod=([1-5]\d\d) son=/.exec(h)
  if (!m) return ''
  if (m[1][0] === '5') return m[1] + ' kok:kapali'
  if (m[1][0] !== '2') return m[1] + ' kok:acik'
  const gruplar = []
  let g = null
  h.split('|').forEach(satir => {
    const x = /(user-agent|disallow|allow) ?: ?(.*)$/.exec(satir.trim())
    if (!x) return
    if (x[1] === 'user-agent') {
      if (!g || g.kural.length) { g = { ajan: [], kural: [] }; gruplar.push(g) }
      g.ajan.push(x[2].split('/')[0].trim())
    } else if (g) g.kural.push({ izin: x[1] === 'allow', yol: x[2].trim() })
  })
  const ad = gruplar.some(x => x.ajan.indexOf('googlebot') >= 0) ? 'googlebot' : '*'
  const kurallar = [].concat.apply([], gruplar.filter(x => x.ajan.indexOf(ad) >= 0).map(x => x.kural))
  const engelli = re => {
    const uzun = izin => Math.max.apply(null, [0].concat(kurallar.filter(x => x.izin === izin && re.test(x.yol)).map(x => x.yol.length)))
    return uzun(false) > uzun(true)
  }
  return m[1] + ' kok:' + (engelli(/^(\/\**\$?|\*+)$/) ? 'kapali' : (engelli(/^(\/\**|\*+)$/) ? 'yalniz-kok' : 'acik'))
}
function noindexOzet(h) {
  if (!/(?:^|\|) ?kod=2\d\d son=/.test(h)) return ''
  const satirlar = h.split('|').map(x => x.trim())
  const son = satirlar.reduce((k, x, i) => /^http\/[\d.]+ \d/.test(x) ? i : k, 0)
  const kapatir = x => x.split(/[\s,]+/).some(y => y === 'noindex' || y === 'none')
  const yer = []
  if (satirlar.slice(son).some(x => {
    const m = /^x-robots-tag: ?(.*)$/.exec(x)
    if (!m) return false
    const b = /^([a-z0-9_*-]+) ?: ?(.*)$/.exec(m[1])
    if (!b || /^(unavailable_after|max-)/.test(b[1])) return kapatir(m[1])
    return (b[1] === 'googlebot' || b[1] === '*') && kapatir(b[2])
  })) yer.push('header')
  if (satirlar.some(x => {
    const m = /^<meta.* content=(?:"([^"]*)"|'([^']*)'|([^\s>]*))/.exec(x)
    return !!m && kapatir(m[1] || m[2] || m[3] || '')
  })) yer.push('meta')
  return yer.length ? 'noindex:' + yer.join(',') : YOK
}
const KURAL = {
  'http-durum': { yer: 'yoklama', bicim: /^(\d{3}|yanit yok: [a-z]+)$/, durum: h => /^yanit yok/.test(h) || kodSinifi(h) >= 4 ? 'hata' : (kodSinifi(h) === 2 ? 'ok' : 'uyari') },
  'yanit-suresi': { yer: 'yoklama', bicim: /^\d+(\.\d+)?\s*(s|sn)?$/, durum: h => parseFloat(h) > 3 ? 'uyari' : 'ok' },
  'https-yonlendirme': { yer: 'ilk', bicim: /^\d{3} (yok|https?:\/\/\S+)$/, durum: h => /^(301|308) https:\/\//.test(h) ? 'ok' : 'uyari' },
  'header-hsts': { yer: 'son', durum: varsaOk },
  'header-csp': { yer: 'son', durum: varsaOk },
  'header-xcto': { yer: 'son', durum: varsaOk },
  'header-referrer': { yer: 'son', durum: varsaOk },
  'header-frame': { yer: 'son', durum: varsaOk },
  'header-permissions': { yer: 'son', durum: varsaOk },
  'onbellek': { yer: 'son', durum: () => 'ok' },
  'tls-bitis': { yer: 'ilk', bicim: /^-?\d+(\s*gün)?$/, durum: h => { const g = parseInt(h, 10); return g < 7 ? 'hata' : (g < 21 ? 'uyari' : 'ok') } },
  // engel: an access control answer (401, 403, 429) is not 404 behavior and counts as not measured; when the root is 200
  // and the 404 request falls onto a CDN error page (a stale DNS record), '403 ok' must not enter the history and turn the
  // next night's '200' into a false regression.
  '404-davranisi': { yer: 'son-yol', bicim: KOD, engel: /^(401|403|429)(\s|$)/, durum: h => kodSinifi(h) === 4 ? 'ok' : 'uyari' },
  'script-hostlari': { yer: 'son', durum: () => 'ok', kotu: (once, simdi) => hostlar(simdi).some(x => hostlar(once).indexOf(x) < 0) },
  'robots-kok': { yer: 'son-yol', cevir: robotsOzet, bicim: /^\d{3} kok:(acik|kapali|yalniz-kok)( beklenen)?$/, engel: /^(401|403|429) /, durum: h => kodSinifi(h) === 5 || /kok:(kapali|yalniz-kok)$/.test(h) ? 'hata' : 'ok' },
  'noindex': { yer: 'son', cevir: noindexOzet, bicim: /^(yok|noindex:(header|meta|header,meta))( beklenen)?$/, durum: h => h === 'yok beklenen' ? 'uyari' : (/^noindex:\S+$/.test(h) ? 'hata' : 'ok') },
  // Computed by the script from the two checks above: a crawler that may not fetch the page never reads its noindex, so the
  // URL can still be indexed from links. An error for expect_noindex sites too.
  'noindex-gizli': { yer: 'turetilen', bicim: /^(var|yok)$/, durum: h => h === 'var' ? 'hata' : 'ok' },
  'wp-rest-users': { yer: 'son-yol', bicim: /^\d{3}( bos| kullan[iı]c[iı]: .+)?$/, durum: h => /kullan[iı]c[iı]:/.test(h) ? 'hata' : 'ok' },
  'wp-sitemap-users': { yer: 'son-yol', bicim: KOD, durum: h => kodSinifi(h) === 2 ? 'hata' : 'ok' },
  'wp-author-enum': { yer: 'ilk', durum: h => h.indexOf('/author/') >= 0 ? 'uyari' : 'ok' },
  'form-sayfasi': { yer: 'son-yol', bicim: /^\d{3} form:(var|yok)$/, durum: h => /^2\d\d form:var$/.test(h) ? 'ok' : 'hata' },
  'form-saglik': { yer: 'ilk', bicim: KOD, durum: h => /^(200|302)(\s|$)/.test(h) ? 'ok' : 'hata' },
}
const SIRA = { ok: 0, uyari: 1, hata: 2 }

const OLCUM_SEMASI = {
  type: 'object',
  properties: {
    ad: { type: 'string' },
    url: { type: 'string' },
    erisim_ham: { type: 'string' },
    olcumler: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          kontrol: { type: 'string', enum: Object.keys(KURAL) },
          olculdu: { type: 'boolean' },
          ham: { type: 'string' },
          olcum_url: { type: 'string' },
          olcum_kodu: { type: 'number' },
          sebep: { type: 'string' },
          detay: { type: 'string' },
          kaynak: { type: 'string' },
        },
        required: ['kontrol', 'olculdu', 'ham', 'olcum_url', 'olcum_kodu', 'sebep', 'kaynak'],
      },
    },
  },
  required: ['ad', 'url', 'erisim_ham', 'olcumler'],
}

const GECMIS_SEMASI = {
  type: 'object',
  properties: { icerik: { type: 'string' }, hata: { type: 'string' } },
  required: ['icerik', 'hata'],
}

const KARSILASTIR_SEMASI = {
  type: 'object',
  properties: { snapshot: { type: 'string' }, butunluk_ok: { type: 'boolean' }, rapor: { type: 'string' } },
  required: ['snapshot', 'butunluk_ok', 'rapor'],
}

const ALARM_SEMASI = {
  type: 'object',
  properties: { yazildi: { type: 'boolean' }, hata: { type: 'string' } },
  required: ['yazildi', 'hata'],
}

function normHam(v) {
  const s = String(v === undefined || v === null ? '' : v).trim().replace(/\s+/g, ' ').toLowerCase()
  return s === '' || s === '-' || s === 'none' ? YOK : s
}
function urlNorm(u) { return String(u || '').trim().toLowerCase().replace(/\/+$/, '') }
function gecerliKod(k) { return k >= 200 && !(k >= 300 && k < 400) }
function ikiYuz(k) { return k >= 200 && k < 300 }

// Digest: FNV-1a 32 bit over UTF-8 bytes of sorted-key compact JSON (same as python json.dumps sort_keys).
// Proves that a helper's output and the snapshot passed through an agent unchanged; on a mismatch the data is not used.
function kanonik(v) {
  if (v === null || typeof v !== 'object') return JSON.stringify(v === undefined ? null : v)
  if (Array.isArray(v)) return '[' + v.map(kanonik).join(',') + ']'
  return '{' + Object.keys(v).filter(k => v[k] !== undefined).sort().map(k => JSON.stringify(k) + ':' + kanonik(v[k])).join(',') + '}'
}
function fnv1a(s) {
  let h = 0x811c9dc5
  const bayt = b => { h = Math.imul(h ^ b, 16777619) >>> 0 }
  for (const ch of s) {
    const c = ch.codePointAt(0)
    if (c < 0x80) bayt(c)
    else if (c < 0x800) { bayt(0xc0 | (c >> 6)); bayt(0x80 | (c & 63)) }
    else if (c < 0x10000) { bayt(0xe0 | (c >> 12)); bayt(0x80 | ((c >> 6) & 63)); bayt(0x80 | (c & 63)) }
    else { bayt(0xf0 | (c >> 18)); bayt(0x80 | ((c >> 12) & 63)); bayt(0x80 | ((c >> 6) & 63)); bayt(0x80 | (c & 63)) }
  }
  return ('0000000' + h.toString(16)).slice(-8)
}

// One helper line {"veri": ..., "ozet": ...} copied by an agent: valid only when the digest matches.
function satirCoz(icerik) {
  let d
  try { d = JSON.parse(String(icerik || '').trim()) } catch (x) { return { hata: 'output is not JSON: ' + String((x && x.message) || x).slice(0, 100) } }
  const v = d && typeof d === 'object' ? d.veri : null
  if (!v || typeof v !== 'object') return { hata: 'veri field missing' }
  if (fnv1a(kanonik(v)) !== d.ozet) return { hata: 'digest mismatch: the output was not copied verbatim' }
  return { veri: v }
}

function beklenen(s) {
  const k = ['http-durum', 'yanit-suresi', 'https-yonlendirme', 'header-hsts', 'header-csp', 'header-xcto', 'header-referrer', 'header-frame', 'header-permissions', 'onbellek', 'tls-bitis', '404-davranisi', 'script-hostlari', 'robots-kok', 'noindex', 'noindex-gizli']
  if (s.tur === 'wp') k.push('wp-rest-users', 'wp-sitemap-users', 'wp-author-enum')
  if (s.form_sayfasi) k.push('form-sayfasi')
  if (s.form_saglik_url) k.push('form-saglik')
  return k
}

// The access class is computed from the one-line probe output the agent copies (curl -sv -L ... | grep -aioE ... | sort -u).
// grep -a: a body with a NUL byte must not be treated as binary and swallow the whole output (code line included).
// Measurement block (not measured, not a regression, blind-spot rule): the sandbox proxy's X-Proxy-Error: blocked-* answer
// (code 000 on CONNECT, 403 on plain http), Operation not permitted or allowlist text without a response, or 403 with a
// Cloudflare bot challenge (cf-mitigated: challenge or a challenge marker in the body).
// Real outage (http-durum error, a regression on the first night): without a response DNS, connection refused on a remote
// address, timeout, TLS certificate error or the proxy's upstream 5xx, when the network witness rule passes (below);
// with a response 4xx and 5xx (403 without a challenge marker).
// The proxy prints 'connect to ::1 port N ... Connection refused' on every request; a loopback refusal does not count.
// Network markers are read only when the code is 000: 'timed out' in a page body does not make an answered request an outage.
const ENGEL_PROXY = /x-proxy-error: *blocked-[a-z-]*/
const ENGEL_YEREL = /operation not permitted|not on the allow ?list|connection blocked by network allowlist|could not resolve proxy/
const BOT_ISARETI = /cf-mitigated: *challenge|challenge-platform|cf_chl_opt|just a moment/
function uzakRet(h) {
  const re = /connect to (\S+) port \d+ from \S+ port \d+ failed: connection refused/g
  let m
  while ((m = re.exec(h))) if (!/^(::1|\[::1\]|127\.|localhost)/.test(m[1])) return true
  return false
}
function erisimSinifi(r) {
  if (!r) return { tur: 'yok', sebep: T.noResult, neden: '', kod: 0, son: '', sure: '', ham: '' }
  const ham = String(r.erisim_ham || '')
  const h = ham.toLowerCase()
  const m = /kod=(\d{3}) son=(\S*) sure=(\d+(?:\.\d+)?)/i.exec(ham)
  const e = { tur: '', sebep: '', neden: '', kod: m ? parseInt(m[1], 10) : 0, son: m ? m[2] : '', sure: m ? m[3] : '', ham: ham.slice(0, 600) }
  const sonuc = (tur, sebep, neden) => Object.assign(e, { tur: tur, sebep: sebep, neden: neden || '' })
  const px = ENGEL_PROXY.exec(h)
  if (px) return sonuc('engel', T.proxy(e.son, px[0]))
  if (!m) return sonuc('bilinmiyor', T.noProbe)
  if (e.kod === 0) {
    const yr = ENGEL_YEREL.exec(h)
    if (yr) return sonuc('engel', T.sandbox(yr[0]))
    const neden = /could not resolve host/.test(h) ? 'dns' : (/ssl certificate problem/.test(h) ? 'tls' : (uzakRet(h) ? 'refused' : (/timed out/.test(h) ? 'timeout' : (/connect tunnel failed, response 5\d\d/.test(h) ? 'upstream' : ''))))
    if (neden) return sonuc('kesinti', T.outage(neden), neden)
    return sonuc('bilinmiyor', T.unknown)
  }
  if (e.kod === 403 && BOT_ISARETI.test(h)) return sonuc('bot', T.bot)
  return sonuc('yanit', '')
}

// Measurement block of a check from the access class; empty means the normal rules apply.
// When the final response is not 2xx (4xx, 5xx, an endless redirect) only http-durum and first-response checks count:
// the headers of an error page must not enter the history and hide a real header loss once the site recovers.
function erisimEngeli(ad, k, e) {
  if (e.tur === 'yok' || e.tur === 'engel') return e.sebep
  if (e.tur === 'bot') return ad === 'tls-bitis' ? '' : e.sebep
  if (e.tur === 'bilinmiyor') return k.yer === 'ilk' ? '' : e.sebep
  if (e.tur === 'kesinti') return k.yer === 'ilk' || ad === 'http-durum' ? '' : e.sebep
  if (k.yer === 'ilk' || ad === 'http-durum' || ikiYuz(e.kod)) return ''
  return T.not2xxRoot(e.kod)
}

// A measurement on a 3xx response or outside the final URL is invalid (the script says not measured even when the agent
// ignores the rule). Final-URL checks (headers, cache, body) count only on a 2xx response: a different answer such as a
// HEAD 403 error page next to a GET 200 must not enter the history and produce a false regression when the method changes.
function gecersizlik(o, k, e) {
  if (k.yer === 'ilk') return ''
  const kod = parseInt(o.olcum_kodu, 10) || 0
  if (!gecerliKod(kod)) return T.on3xx(kod)
  if (k.yer === 'son' && !ikiYuz(kod)) return T.not2xx(kod)
  if (k.yer === 'son' && urlNorm(o.olcum_url) !== urlNorm(e.son)) return T.offUrl(o.olcum_url)
  return ''
}

function siniflandir(s, r, e) {
  const gelen = r && Array.isArray(r.olcumler) ? r.olcumler : []
  const olcumler = beklenen(s).filter(ad => KURAL[ad].yer !== 'turetilen').map(ad => {
    const k = KURAL[ad]
    const yoklamadan = k.yer === 'yoklama'
    const o = yoklamadan ? null : gelen.find(y => y.kontrol === ad)
    let sebep = erisimEngeli(ad, k, e)
    let ham = ''
    if (!sebep && yoklamadan) ham = ad === 'http-durum' ? (e.tur === 'kesinti' ? 'yanit yok: ' + e.neden : String(e.kod)) : e.sure
    else if (!sebep) {
      if (!o) sebep = T.missingCheck
      else if (o.olculdu !== true) sebep = String(o.sebep || T.noReason)
      else sebep = gecersizlik(o, k, e)
      if (!sebep) ham = o.ham
    }
    ham = sebep ? '' : normHam(ham)
    const okunan = ham
    if (!sebep && k.cevir) {
      ham = k.cevir(okunan)
      if (!ham) sebep = T.badForm(okunan.slice(0, 80))
      else if (s.noindex_beklenen) ham += ' beklenen'
    }
    if (!sebep && k.bicim && !k.bicim.test(ham)) { sebep = T.badForm(ham.slice(0, 80)); ham = '' }
    if (!sebep && k.engel && k.engel.test(ham)) { sebep = T.accessCtl(ham); ham = '' }
    return {
      kontrol: ad,
      ham: ham,
      durum: sebep ? 'olculemedi' : k.durum(ham),
      sebep: sebep,
      olcum_url: yoklamadan ? e.son : (o ? String(o.olcum_url || '') : ''),
      olcum_kodu: yoklamadan ? e.kod : (o ? parseInt(o.olcum_kodu, 10) || 0 : 0),
      detay: k.cevir ? okunan.slice(0, 600) : (o ? String(o.detay || '') : ''),
      kaynak: yoklamadan ? T.probeSource : (o ? String(o.kaynak || '') : ''),
    }
  })
  const rk = olcumler.find(x => x.kontrol === 'robots-kok')
  const ni = olcumler.find(x => x.kontrol === 'noindex')
  const eksikCift = rk.durum === 'olculemedi' || ni.durum === 'olculemedi'
  const gizli = eksikCift ? '' : (/^2\d\d kok:kapali/.test(rk.ham) && /^noindex:/.test(ni.ham) ? 'var' : YOK)
  olcumler.push({
    kontrol: 'noindex-gizli', ham: gizli, durum: eksikCift ? 'olculemedi' : KURAL['noindex-gizli'].durum(gizli),
    sebep: eksikCift ? T.needsPair : '', olcum_url: ni.olcum_url, olcum_kodu: ni.olcum_kodu, detay: '', kaynak: T.derivedSource,
  })
  return { ad: s.ad, url: s.url, son_url: e.son, son_kod: e.kod, erisim: { tur: e.tur, sebep: e.sebep, ham: e.ham }, olcumler: olcumler }
}

// Blind spot: no check measured on the final URL (a site that cannot be measured at all and measurement blocks included;
// in a real outage http-durum is measured).
function sonUrlKor(site) {
  return site.olcumler.filter(x => KURAL[x.kontrol].yer !== 'ilk').every(x => x.durum === 'olculemedi')
}
function korSebep(site) {
  const x = site.olcumler.find(y => y.kontrol === 'http-durum' && y.sebep) || site.olcumler.find(y => y.sebep)
  return (x ? x.sebep : T.noReason).replace(/\s+/g, ' ').slice(0, 200)
}

// History is computed by the python helper from the snapshot files (no agent copies an earlier snapshot); the digest
// proves the agent copied the line unchanged; one retry, then this run is a baseline.
function gecmisCoz(icerik, urller, bugun) {
  const c = satirCoz(icerik)
  if (!c.veri) return c
  const v = c.veri
  if (!v.siteler || typeof v.siteler !== 'object') return { hata: 'veri field missing' }
  if (v.bugun !== bugun) return { hata: 'bugun ' + v.bugun + ', expected ' + bugun }
  const eksik = urller.filter(u => !v.siteler[u] || typeof v.siteler[u] !== 'object')
  if (eksik.length) return { hata: 'site missing in history: ' + eksik.join(', ') }
  if (v.hata) return { hata: 'python: ' + v.hata, kalici: true }
  return { veri: v }
}

// Regression: only when tonight's measurement is valid and the same check has a last valid measurement, and the rule
// result or the raw value got worse. A check that was not measured is never a regression. The same raw value with a
// different status (a classification shift) is not a regression.
function regresyonBul(site, eski) {
  const cikti = []
  site.olcumler.forEach(x => {
    if (x.durum === 'olculemedi') return
    const k = KURAL[x.kontrol]
    const o = eski[x.kontrol] || null
    const oncekiGecerli = o && typeof o.ham === 'string' && o.ham !== '' && (!k.bicim || k.bicim.test(o.ham)) && !(k.engel && k.engel.test(o.ham))
    const kayit = (ciddiyet, neden) => ({
      site: site.ad, url: site.url, kontrol: x.kontrol,
      once: oncekiGecerli ? o.ham + ' (' + k.durum(o.ham) + ', ' + gosterTarih(o.tarih) + ')' : T.base,
      simdi: x.ham + ' (' + x.durum + ')',
      ciddiyet: ciddiyet, neden: (x.kontrol === 'http-durum' && x.durum === 'hata' ? (/^yanit yok/.test(x.ham) ? T.outageWhy : T.httpWhy(x.ham)) : '') + neden, kaynak: x.kaynak,
    })
    if (!oncekiGecerli) {
      // baseline: no valid raw value for this check in the history (first run, old format, or never measured)
      if (x.durum === 'hata') cikti.push(kayit('hata', T.baseErr))
      return
    }
    if (o.ham === x.ham) return
    if (SIRA[x.durum] > SIRA[k.durum(o.ham)]) cikti.push(kayit(x.durum, T.worse))
    else if (k.kotu && k.kotu(o.ham, x.ham)) cikti.push(kayit('uyari', T.rawWorse))
  })
  return cikti
}

// Display form of an ISO date (YYYY-MM-DD) in locale.date_format; storage and file names stay ISO.
let DATE_FORMAT = 'YYYY-MM-DD'
function gosterTarih(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || ''))
  if (!m) return String(iso || '')
  const yy = m[1].slice(2)
  if (DATE_FORMAT === 'DDMMYY') return m[3] + m[2] + yy
  if (DATE_FORMAT === 'YYMMDD') return yy + m[2] + m[3]
  if (DATE_FORMAT === 'DD.MM.YYYY') return m[3] + '.' + m[2] + '.' + m[1]
  return iso
}

function needsInput(missing, message, extra) {
  log('needs-input: ' + missing.join(', ') + '. ' + message)
  return Object.assign({ status: 'needs-input', durum: 'durdu', missing: missing, message: message, usage: USAGE, neden: message }, extra || {})
}

// ---------------------------------------------------------------------------
// Targets
// ---------------------------------------------------------------------------
phase('Targets')
const LOCATE = ROOT_HINT
  ? 'The helper script is ' + ROOT_HINT + '/scripts/site_health_history.py; use it when it exists, otherwise locate it as below.'
  : ''
const ctxArgs = ['context', '--kind', 'health']
  .concat(GIVEN_SITES ? ['--sites-json', JSON.stringify(GIVEN_SITES)] : [])
  .concat(OUT_DIR ? ['--out-dir', OUT_DIR] : [])
  .concat(ARG_DATE ? ['--date', ARG_DATE] : [])
const CTX_KOMUT = 'python3 SCRIPT ' + ctxArgs.map((x, i) => i < 3 ? x : sh(x)).join(' ')

async function baglamOku() {
  let not = ''
  for (let deneme = 1; deneme <= 2; deneme++) {
    const r = await agent(`Read-only, one task: run the z2o-os site helper and copy its output.
1) Locate the script site_health_history.py of the z2o-os plugin. ${LOCATE}Otherwise it is scripts/site_health_history.py under ${AM_ROOT}, or plugins/core/scripts/site_health_history.py in the current repository. ${NEWEST}
2) Run the COMMAND below with the Bash tool in one call, replacing only the word SCRIPT with the absolute path of the script (quote it with single quotes when it contains a space). Change nothing else. The helper only reads; it writes no file.
3) Put the single stdout line, unchanged, into icerik: no summary, no formatting, no fixes, no added or removed fields; the workflow checks the line with its digest. When the command fails, icerik is an empty string and hata is the first line of the error; otherwise hata is an empty string.`
      + (not ? `
The previous attempt could not be verified (` + not + `). Run the command again and copy the output verbatim.` : '') + `

COMMAND:
` + CTX_KOMUT, { label: 'context ' + deneme, phase: 'Targets', schema: HEDEF_SEMASI })
    if (!r) { not = 'the agent returned no result'; continue }
    const c = satirCoz(r.icerik)
    if (c.veri && !c.veri.error && c.veri.script && Array.isArray(c.veri.sites)) return { veri: c.veri, hata: '' }
    not = (c.veri && c.veri.error) ? String(c.veri.error) : (c.hata || 'context fields missing') + (r.hata ? '; agent: ' + String(r.hata).slice(0, 120) : '')
    log('Context could not be verified (attempt ' + deneme + '): ' + not)
  }
  return { veri: null, hata: not }
}
const ctx = await baglamOku()
if (!ctx.veri) {
  // fail-closed: without a verified context the isolation filter is unknown, so nothing is measured
  return needsInput(['context'], 'The profile context could not be read or verified (' + ctx.hata + '). Check that the z2o-os plugin is installed and that python3 runs, or pass args.plugin_root.')
}
const C = ctx.veri
T = /^tr\b/i.test(String(C.locale && C.locale.lang || '')) ? MSG.tr : MSG.en
DATE_FORMAT = String(C.locale && C.locale.date_format || 'YYYY-MM-DD')
const DIL = 'Write in ' + T.langName + ' (locale ' + String(C.locale && C.locale.lang || 'en') + ')' + (C.locale && C.locale.no_em_dash ? '; never use the em dash character' : '') + '.'
const SCRIPT = String(C.script)
const atlananlar = Array.isArray(C.skipped) ? C.skipped : []
if (atlananlar.length) log('Skipped as isolated (isolated_dirs url_patterns): ' + atlananlar.join(', '))

const eksik = Array.isArray(C.missing) ? C.missing : []
if (eksik.length) {
  const msg = eksik.indexOf('sites') >= 0
    ? 'No site to scan (source: ' + (C.source || 'none') + '). Set sites[] in profile.json or pass args.sites.'
    : (eksik.indexOf('date') >= 0 ? 'args.date could not be read; use YYYY-MM-DD.' : 'Set paths.reports_dir in profile.json or pass args.out_dir (the history needs a fixed folder).')
  return needsInput(eksik, msg, { atlananlar: atlananlar })
}

const TUR = { wp: 'wp', static: 'statik', other: 'diger' }
const hedef = {
  tarih: String(C.today),
  kaynak: String(C.source),
  siteler: C.sites.map(s => Object.assign({ ad: String(s.name), url: String(s.url), tur: TUR[s.type] || '' },
    s.form_page ? { form_sayfasi: String(s.form_page) } : {}, s.form_health_url ? { form_saglik_url: String(s.form_health_url) } : {})),
  atlananlar: atlananlar,
}
NOINDEX_BEKLENEN.forEach(x => {
  const uyan = hedef.siteler.filter(s => s.ad === x || urlNorm(s.url) === urlNorm(x))
  uyan.forEach(s => { s.noindex_beklenen = true })
  if (!uyan.length) log('expect_noindex matches no measured site: ' + x)
})
const SNAP_DIR = String(C.snap_dir)
const RAPOR_YOL = String(C.report_path)
const ALERTS = String(C.alerts_file || '')

// Sites without a type: one read-only probe for a WordPress trace in the root page.
const bilinmeyen = hedef.siteler.filter(s => !s.tur)
if (bilinmeyen.length) {
  const tespit = await pipeline(bilinmeyen, s => ajan(`Read-only, one command. Run with the Bash tool:
curl -sL -m 15 ` + sh(s.url) + ` | grep -aioE 'wp-content|wp-json|wp-includes' | sort -u
wp is true when the output contains wp-content, wp-json or wp-includes, else false. kanit: the output, verbatim. Never send anything but this GET.`,
    { label: 'detect ' + s.ad, phase: 'Targets', agentType: 'z2o-os:site-verifier', schema: TESPIT_SEMASI }))
  bilinmeyen.forEach((s, i) => { s.tur = tespit[i] && tespit[i].wp === true ? 'wp' : 'diger' })
}
log(hedef.siteler.length + ' sites to measure (source: ' + hedef.kaynak + ').')

async function gecmisOku() {
  const urller = hedef.siteler.map(s => urlNorm(s.url)).filter((u, i, l) => l.indexOf(u) === i)
  const komut = 'python3 ' + sh(SCRIPT) + ' history --dir ' + sh(SNAP_DIR) + ' --today ' + sh(hedef.tarih) + ' --date-format ' + sh(DATE_FORMAT) + ' ' + urller.map(sh).join(' ')
  let not = ''
  for (let deneme = 1; deneme <= 2; deneme++) {
    const r = await agent(`Read-only, one task. Run the COMMAND below with the Bash tool in one call without changing a single character (python3 only reads, it writes no file). Put the single stdout line, unchanged, into icerik: no summary, no formatting, no fixes, no added or removed fields; the workflow checks this line with its digest. When the command fails, icerik is an empty string and hata is the first line of the error; otherwise hata is an empty string.`
      + (not ? `
The previous attempt could not be verified (` + not + `). Run the command again and copy the output verbatim.` : '') + `

COMMAND:
` + komut, { label: 'history ' + deneme, phase: 'Targets', schema: GECMIS_SEMASI })
    if (!r) { not = T.histNoAgent; continue }
    const c = gecmisCoz(r.icerik, urller, hedef.tarih)
    if (c.veri) {
      if (c.veri.okunamayan.length) log('Unreadable snapshots or snapshots with a broken digest were skipped: ' + c.veri.okunamayan.join(', '))
      return { veri: c.veri, hata: '' }
    }
    not = c.hata + (r.hata ? '; agent: ' + String(r.hata).slice(0, 120) : '')
    log('History could not be verified (attempt ' + deneme + '): ' + not)
    if (c.kalici) break
  }
  log('No history; this run is a baseline (only error states count as regressions). Tomorrow the history is computed from the files again.')
  return { veri: null, hata: not }
}
const gecmis = await gecmisOku()

function olcumPrompt(s) {
  const wp = s.tur === 'wp'
  const kok = s.url.replace(/\/+$/, '')
  const yol404 = kok + '/site-health-missing-page-' + hedef.tarih.replace(/-/g, '')
  return `Live site health measurement. Site: ${s.ad} (${s.url}), type: ${s.tur}. Date: ${hedef.tarih}.
Rules: GET and HEAD requests only (curl -s -m 15). No POST, PUT, form submit or login. Do not assign a status (ok, uyari, hata): the script computes the status from the raw value with a fixed rule table. Use the check names exactly as written below (the nightly comparison depends on them). For each check:
- olculdu: true when the value was really read. Otherwise false and one line in sebep (sandbox network block, redirect target unreachable, timeout and the like); never invent a value.
- ham: the measured value in the form described for that check, nothing else; no explanation, brackets or arrows (explanations go to detay). Empty string when not measured.
- olcum_url, olcum_kodu: URL and HTTP code of the response the value was read from (empty string and 0 when there was no response).
- detay: optional explanation, not compared. kaynak: the command you ran.

LITERAL PROTOCOL TOKENS: the raw values below are a stored data format shared with earlier nights. Write these tokens exactly as shown and never translate them: yok (absent), bos (empty list), kullanici: (user list prefix), form:var and form:yok (form present, form absent).

ACCESS PROBE (first command): run the one line below without changing it and copy its output line by line, unchanged, into erisim_ham (empty string when there is no output). The line ends with sort, so the exit code is always 0; do not add || true, ; or any other command, keep -v and 2>&1. The script tells a real outage from a measurement block (sandbox, Cloudflare bot challenge) with this output: do not interpret it and do not repeat the request.
curl -sv -L -m 15 -w ' kod=%{http_code} son=%{url_effective} sure=%{time_total}' ` + sh(s.url) + ` 2>&1 | grep -aioE 'kod=[0-9]+ son=[^ ]* sure=[0-9.]+|x-proxy-error: *[a-z-]+|operation not permitted|not on the allow ?list|connection blocked by network allowlist|connect tunnel failed, response [0-9]+|could not resolve (host|proxy)|connect to [^ ]+ port [0-9]+ from [^ ]+ port [0-9]+ failed: connection refused|timed out|ssl certificate problem|cf-mitigated: *[a-z]+|challenge-platform|cf_chl_opt|just a moment' | sort -u
When the probe output contains x-proxy-error: blocked or kod=000 (no response: a sandbox block or a real outage such as DNS, refused connection, timeout), run no other command and write an empty list into olcumler: the script uses no measurement under a block and computes the outage as http-durum from the probe; every further request to a host that does not answer only returns a tool error. When neither is present but the code is not 2xx, or cf-mitigated is present, do not try the header, cache, body and path checks: olculdu=false, sebep "access probe: <the line>"; still try the first-response checks (https-yonlendirme, tls-bitis, wp-author-enum, form-saglik). Do not put http-durum, yanit-suresi and noindex-gizli into olcumler; the script computes them.

REDIRECT RULE: the final URL is the son= value of the probe output. Header, cache and body checks are measured only on the final response AFTER redirects, with the same method as the probe (GET): headers with curl -sL -m 15 -D - -o /dev/null -w ' son=%{url_effective} kod=%{http_code}' '<site URL>', the body with curl -sL -m 15 -w ' kod=%{http_code}' '<final URL>', and always read the output through grep -aioE '<pattern>| kod=[0-9]+' | sort -u (never print the raw body: it can be hundreds of KB and the trailing kod= line is cut at the output limit; for the header-csp meta the pattern is '<meta[^>]*content-security-policy[^>]*>'). Do not use HEAD (-I): some sites answer HEAD with another code and other headers (for example a 403 error page). -D - prints several header blocks (proxy and redirects); use only the LAST block; olcum_url is the son= value at the end of the output, olcum_kodu the kod= value. For a value read from the body (header-csp meta, script-hostlari) olcum_kodu is the kod= value of the body request, not of the probe or the header request: a site can answer consecutive requests differently. Measuring headers or the body on a 3xx response (301, 302, 307, 308) is FORBIDDEN: when the final target cannot be reached, write these checks as olculdu=false with sebep "redirect target unreachable: <target URL>". Only the first-response checks (https-yonlendirme, tls-bitis, wp-author-enum, form-saglik) measure the redirect itself.

Checks:
- "https-yonlendirme": HEAD of the site's http:// version without following redirects (curl -sI -m 15 http://<host>). ham: "<code> <Location value>" (for example "301 https://example.com/"); without Location "<code> yok".
- "header-hsts", "header-xcto", "header-referrer", "header-permissions": the DELIVERED (not source code) Strict-Transport-Security, X-Content-Type-Options, Referrer-Policy, Permissions-Policy value on the final URL response. ham: the header value; when absent "yok".
- "header-csp": the Content-Security-Policy header value; without the header, when the final URL HTML has a meta http-equiv="Content-Security-Policy", "meta: <content value>"; when neither exists "yok".
- "header-frame": with X-Frame-Options "x-frame-options: <value>"; otherwise with frame-ancestors in the CSP "frame-ancestors: <value>"; when neither exists "yok".
- "onbellek": the NAMES of the cache headers present on the final URL response, lower case, alphabetical, comma separated (candidates: age, cache-control, cf-cache-status, expires, x-cache, x-litespeed-cache); when none "yok". Put the values into detay.
- "tls-bitis": curl -svI -m 15 <final URL> 2>&1 | grep -i 'expire date' | sort -u (sort -u keeps the exit code 0 without a match; when the final target is unreachable use the site URL; write which one into olcum_url, olcum_kodu may be 0). ham: remaining days, an integer.
- "404-davranisi": curl -sL -m 15 -o /dev/null -w '%{http_code} %{url_effective}' for ` + yol404 + `. ham: the final code after redirects (for example 404); olcum_url the final address.
- "script-hostlari": final URL body: curl -sL -m 15 -w ' kod=%{http_code}' '<final URL>' | grep -aoE "(src|href)=['\\"][^'\\"]*| kod=[0-9]+" | sort -u gives the hosts of the loaded assets (olcum_kodu is the kod= value in the output); hosts other than the site and final URL domains, lower case, alphabetical, unique, comma separated (scripts a managed host injects show up here). When none "yok".
- "robots-kok": robots.txt at the root of the final URL host. Run the line below with <final URL origin> replaced (scheme and host of the final URL, no path). ham: the whole output, unchanged and in its order (user-agent, allow and disallow lines joined with |, then the kod= line); do not interpret or shorten it. olcum_url and olcum_kodu: the son= and kod= values of this output.
curl -sL -m 15 -w '\\nkod=%{http_code} son=%{url_effective}\\n' '<final URL origin>/robots.txt' | tr -d '\\r' | grep -aoiE '^[^a-z#]*(user-agent[[:space:]]*:[^#]*|(dis)?allow[[:space:]]*:[[:space:]]*[^[:space:]#]{0,3})|^kod=[0-9]+ son=.*' | tr '\\n' '|'
- "noindex": the response headers and the robots meta tags of the final page in one GET. Run the line below unchanged. ham: the whole output, unchanged; do not interpret it. olcum_url and olcum_kodu: the son= and kod= values of this output.
curl -sL -i -m 15 -w '\\nkod=%{http_code} son=%{url_effective}\\n' ` + sh(s.url) + ` | tr -d '\\r' | perl -0777pe 's/<!--.*?(-->|(?=\\nkod=[0-9]+ son=)|\\z)|<(script|style|template|textarea|title)\\b.*?(<\\/\\2\\s*>|(?=\\nkod=[0-9]+ son=)|\\z)/ /gis' | grep -aoiE '^http/[0-9.]+ [0-9]+|^x-robots-tag:.*|<meta[^>]*name=.?(robots|googlebot)[^a-z-][^>]*>|^kod=[0-9]+ son=.*' | tr '\\n' '|'`
    + (wp ? `
- "wp-rest-users": ` + kok + `/wp-json/wp/v2/users, GET following redirects. ham: for an empty list "<code> bos", when user names or slugs are listed "<code> kullanici: <slug list>", otherwise only "<code>".
- "wp-sitemap-users": ` + kok + `/wp-sitemap-users-1.xml, following redirects. ham: the final code. Put the loc list of ` + kok + `/wp-sitemap.xml into detay.
- "wp-author-enum": ` + kok + `/?author=1, HEAD without following redirects. ham: the Location header value; when absent "yok".` : '')
    + (s.form_sayfasi ? `
- "form-sayfasi": ` + s.form_sayfasi + ` GET following redirects. ham: "<code> form:var" when the HTML has a form tag, otherwise "<code> form:yok"; put the action URL into detay. Do NOT submit the form.` : '')
    + (s.form_saglik_url ? `
- "form-saglik": ` + s.form_saglik_url + ` GET without following redirects. ham: the code (200 or 302 expected).` : '')
}

// ---------------------------------------------------------------------------
// Measure
// ---------------------------------------------------------------------------
phase('Measure')
const olcumler = await pipeline(hedef.siteler, s =>
  ajan(olcumPrompt(s), { label: s.ad, phase: 'Measure', agentType: 'z2o-os:site-verifier', schema: OLCUM_SEMASI }))

const olculemeyen = hedef.siteler.filter((s, i) => !olcumler[i]).map(s => s.ad)
if (olculemeyen.length) log('Sites without a measurement result: ' + olculemeyen.join(', '))

// ---------------------------------------------------------------------------
// Compare
// ---------------------------------------------------------------------------
phase('Compare')
const erisimler = hedef.siteler.map((s, i) => erisimSinifi(olcumler[i]))
// Network witness: a DNS, refused, timeout, TLS or upstream marker without a response is a real outage only when at least
// one site gave a real HTTP response in the same run (yanit or bot). Without the proxy the sandbox answers 'Could not
// resolve host' for every host; with the local network down every site is silent too. Both are measurement blocks.
if (!erisimler.some(e => e.tur === 'yanit' || e.tur === 'bot')) {
  let taniksiz = false
  erisimler.forEach(e => {
    if (e.tur !== 'kesinti') return
    e.tur = 'engel'
    e.sebep = T.noWitness(e.neden)
    taniksiz = true
  })
  if (taniksiz) log('No site gave an HTTP response; network-level errors were counted as measurement blocks instead of real outages.')
}
const siteler = hedef.siteler.map((s, i) => siniflandir(s, olcumler[i], erisimler[i]))
const korNokta = []
const regresyonlar = []
siteler.forEach(site => {
  const g = gecmis.veri ? gecmis.veri.siteler[urlNorm(site.url)] : null
  const eski = g && g.son_gecerli && typeof g.son_gecerli === 'object' ? g.son_gecerli : {}
  site.kor = sonUrlKor(site)
  site.kor_seri = site.kor ? (g ? parseInt(g.kor_seri, 10) || 0 : 0) + 1 : 0
  const serideAlarm = site.kor && !!g && g.kor_alarm === true
  const alarmla = site.kor_seri >= 2 && !serideAlarm
  site.kor_alarm = alarmla || serideAlarm
  if (alarmla) korNokta.push({ site: site.ad, url: site.url, seri: site.kor_seri, sebep: korSebep(site) })
  else if (site.kor_seri >= 2) log(site.ad + ': measurement blind spot continues (run ' + site.kor_seri + '); this series already has an alert, not writing it again.')
  regresyonBul(site, eski).forEach(r => regresyonlar.push(r))
})

// The helper names the file (today's file, else the folder's six-digit form, else the profile date form, else ISO);
// the ISO fallback only covers an older helper without snap_path.
const SNAP_YOL = C.snap_path ? String(C.snap_path) : SNAP_DIR + '/' + hedef.tarih + '.json'
const alarmSatirlari = []
if (regresyonlar.length) alarmSatirlari.push(T.alarmRegr(regresyonlar.length, regresyonlar.slice(0, 5).map(r => r.site + ': ' + r.kontrol).join(', ')))
korNokta.forEach(k => alarmSatirlari.push(T.alarmBlind(k.site, k.seri, k.sebep)))
const ALARM = alarmSatirlari.length ? ['## ' + gosterTarih(hedef.tarih) + ' site-health'].concat(alarmSatirlari, [T.alarmReport(RAPOR_YOL)]).join('\n') : ''
const GV = gecmis.veri
const GECMIS_OZET = GV
  ? { dosya_sayisi: GV.dosya_sayisi, okunan: GV.okunan, en_yeni: GV.en_yeni, okunamayan: GV.okunamayan, hata: '' }
  : { dosya_sayisi: 0, okunan: 0, en_yeni: '', okunamayan: [], hata: gecmis.hata || T.histNone }
const SNAP0 = { tarih: hedef.tarih, bicim: 3, gecmis: GECMIS_OZET, olcumler: siteler, olculemeyen: olculemeyen }
const SNAP = Object.assign({}, SNAP0, { butunluk: fnv1a(kanonik(SNAP0)) })
const BUTUNLUK_KOMUTU = 'python3 ' + sh(SCRIPT) + ' verify ' + sh(SNAP_YOL)

const karsilastirma = await agent(`Save tonight's site health results. ${DIL}
The status classes, the regression list and the alert text were computed by the script with a fixed rule table. Do not reinterpret them: do not change a status, do not add or remove a regression. Do NOT write to the alerts file; a separate step writes the alert.

1) Write the snapshot: SNAPSHOT PATH (mkdir -p when the folder is missing). Content: the SNAPSHOT JSON at the bottom, without changing any field or value (the butunluk field is the digest of the content; tomorrow the history checks it and skips the file when a single character changed). After writing, run the INTEGRITY COMMAND unchanged. When its output is not "butunluk ok", rewrite the file from the JSON and run the command once more. Put the path into snapshot, and true into butunluk_ok when the last output is "butunluk ok", else false.
2) When the ALERT TEXT is "(empty)", write no report; return an empty string in rapor.
3) When the ALERT TEXT is not empty, write the report: REPORT PATH; put the path into rapor. Content: the regression table (site, check, before, now, severity, reason, source command; "before" is the value and date of the last valid measurement), the measurement blind spot table (site, runs in a row, reason), and for each row a likely cause and a first step (on a WordPress site suggest z2o-os:site-audit-fix and the wordpress-hardening method; for robots-kok, noindex and noindex-gizli first ask whether the site is meant to be in search: if yes, lift the robots.txt block and the noindex; if not, keep the noindex, lift the block so that crawlers can read it, and list the site in expect_noindex). List checks whose snapshot status is olculemedi only in a "Not counted as regressions" section with their reasons; they are not regressions. Use each site's erisim field: tur engel (sandbox proxy or local network) and bot (Cloudflare bot challenge) are measurement blocks, not regressions; tur kesinti is a real outage and is in the regression table as an http-durum row. When the HISTORY line has an error or unreadable files, add them to the notes.

SNAPSHOT PATH: ` + SNAP_YOL + `
REPORT PATH: ` + RAPOR_YOL + `
HISTORY: ` + JSON.stringify(GECMIS_OZET) + `

INTEGRITY COMMAND:
` + BUTUNLUK_KOMUTU + `

ALERT TEXT:
` + (ALARM || '(empty)') + `

REGRESSIONS:
` + JSON.stringify(regresyonlar, null, 1) + `

MEASUREMENT BLIND SPOTS (to alert):
` + JSON.stringify(korNokta, null, 1) + `

SNAPSHOT JSON:
` + JSON.stringify(SNAP, null, 1), { label: 'compare', phase: 'Compare', schema: KARSILASTIR_SEMASI })

if (!karsilastirma) log('The compare agent returned no result; the snapshot and the report may be missing.')
else if (!karsilastirma.butunluk_ok) log('The snapshot failed its integrity check; tomorrow this file is skipped from the history: ' + SNAP_YOL)

// The alert is a separate one-task agent with Read, Edit and Write: a Bash heredoc append can be refused in an
// unattended run, while Edit is allowed. The block keeps the form the alerts file already uses (## <date> <source>).
let alarm = null
if (ALARM && ALERTS) {
  alarm = await agent(`One task: append the ALERT TEXT below to the END of the file at ALERTS PATH. ${DIL}
Use only the Read, Edit and Write tools; do not write with Bash (no heredoc, cat, echo, printf, tee or python). Reason: in an unattended run a Bash append can be refused, the Edit tool is allowed. This rule overrides any heredoc guidance in the working directory.
1) Read the ALERTS PATH file. Make the last non-empty line old_string (add earlier lines until it is unique in the file); new_string is the same text, then one empty line and the ALERT TEXT, unchanged. Do not touch existing lines. When the file does not exist, create it with the Write tool with only the ALERT TEXT.
2) Read the last lines of the file; when the first line of the ALERT TEXT is not there, count it as not appended.
3) On success yazildi=true and hata an empty string. When Edit or Write is refused or fails, yazildi=false and one line of error in hata; also append to the end of the REPORT PATH file with Edit (Write when it does not exist) a "## ` + T.unwritten + `" heading, one line with the error, and the ALERT TEXT as it is.

ALERTS PATH: ` + ALERTS + `
REPORT PATH: ` + RAPOR_YOL + `

ALERT TEXT:
` + ALARM, { label: 'alarm', phase: 'Compare', schema: ALARM_SEMASI })
  if (!alarm || !alarm.yazildi) log('The alert could not be written to the alerts file' + (alarm && alarm.hata ? ' (' + alarm.hata + ')' : '') + ':\n' + ALARM)
}

const DURUM = karsilastirma ? (regresyonlar.length ? 'regresyon' : (korNokta.length ? 'kor-nokta' : 'temiz')) : 'karsilastirma-yok'
return {
  status: { regresyon: 'regression', 'kor-nokta': 'blind-spot', temiz: 'clean', 'karsilastirma-yok': 'not-saved' }[DURUM],
  durum: DURUM,
  site_sayisi: hedef.siteler.length,
  olculemeyen,
  regresyonlar,
  kor_nokta: korNokta,
  rapor: karsilastirma ? karsilastirma.rapor : '',
  snapshot: karsilastirma ? karsilastirma.snapshot : '',
  alarm: alarm ? alarm.yazildi : false,
  alarm_hatasi: alarm ? (alarm.hata || '') : (ALARM ? (ALERTS ? T.alarmNoAgent : 'queues.alerts_file is not set') : ''),
  alarm_metni: ALARM,
  erisim: siteler.map(s => ({ site: s.ad, tur: s.erisim.tur, sebep: s.erisim.sebep, kor_seri: s.kor_seri })),
  gecmis: GECMIS_OZET,
  snapshot_butunluk: karsilastirma ? karsilastirma.butunluk_ok : false,
  atlananlar: hedef.atlananlar,
}
