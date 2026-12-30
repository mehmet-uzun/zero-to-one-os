// Builds <outDir>/SYSTEM.md and <outDir>/atlas.html from data.mjs in the same folder.
// Usage:  node <atlasDir>/build.mjs          validate, then build (outDir = parent of atlasDir, or META.outDir)
//         node <atlasDir>/build.mjs --check  validate only
// Exit codes: 0 ok (warnings may be printed), 1 validation or syntax error.
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { META, DECISIONS, GROUPS, NODES, FLOWS, CH, HOW_HTML } from './data.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const outDir = META.outDir ? join(here, META.outDir) : join(here, '..');
const CHECK_ONLY = process.argv.includes('--check');
const KINDS = ['box', 'tall', 'store', 'cards', 'slab', 'screen', 'gate', 'job'];

// ---------- shared helpers ----------
const Q = (c) => (typeof c === 'string' ? { q: c } : c);
const md = (s) =>
  String(s ?? '')
    .replace(/<code>(.*?)<\/code>/g, '`$1`')
    .replace(/<mark>(.*?)<\/mark>/g, '**$1**')
    .replace(/<em>(.*?)<\/em>/g, '_$1_')
    .replace(/<b>(.*?)<\/b>/g, '**$1**')
    .replace(/<\/p>\s*<p>/g, '\n\n')
    .replace(/<[^>]+>/g, '')
    .replace(/&nbsp;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .trim();
const escHtml = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
// JSON that is safe inside an inline <script>: no closing tags, no line separators.
const js = (v) => JSON.stringify(v ?? null).replace(/<\//g, '<\\/').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
const cnt = { open: 0, routed: 0, res: 0 };
NODES.forEach((n) => (n.cond || []).map(Q).forEach((c) => (c.r ? cnt.res++ : c.to ? cnt.routed++ : cnt.open++)));

// ---------- validation ----------
function validate() {
  const errors = [];
  const warnings = [];
  const ids = new Set();
  const groupIds = new Set(GROUPS.map((g) => g.id));
  for (const n of NODES) {
    if (ids.has(n.id)) errors.push(`duplicate structure id "${n.id}"`);
    ids.add(n.id);
    if (!groupIds.has(n.group)) errors.push(`${n.id}: group "${n.group}" is not in GROUPS`);
    for (const f of ['code', 'name', 'short', 'one', 'what', 'how']) if (!n[f]) warnings.push(`${n.id}: missing "${f}"`);
    if (n.short && n.short.length > 14) warnings.push(`${n.id}: short label "${n.short}" is longer than 14 characters`);
    if (n.kind && !KINDS.includes(n.kind)) warnings.push(`${n.id}: unknown kind "${n.kind}" (renders as box)`);
    for (const f of ['gx', 'gy', 'w', 'd', 'h']) if (typeof n[f] !== 'number') errors.push(`${n.id}: "${f}" must be a number`);
    (n.cond || []).map(Q).forEach((c, i) => {
      if (!c || !c.q) errors.push(`${n.id}: question ${i + 1} has no "q" text (Q-${n.code}${i + 1})`);
    });
  }
  const check = (where, from, to, allowed) => {
    for (const id of [from, to]) {
      if (!ids.has(id)) errors.push(`${where}: unknown structure "${id}"`);
      else if (allowed && !allowed.has(id)) errors.push(`${where}: "${id}" is not revealed yet in this chapter`);
    }
  };
  FLOWS.forEach((f) => (f.hops || []).forEach((h, i) => check(`flow ${f.id} hop ${i + 1}`, h[0], h[1])));
  if (!CH.length) errors.push('CH needs at least one chapter');
  const revealed = new Set();
  CH.forEach((c, i) => {
    const last = i === CH.length - 1;
    (c.reveal || []).forEach((id) => {
      if (!ids.has(id)) errors.push(`chapter ${i + 1}: reveals unknown structure "${id}"`);
      revealed.add(id);
    });
    if (!last && (c.reveal || []).length > 3) warnings.push(`chapter ${i + 1} "${c.title}" reveals ${c.reveal.length} structures; keep it to 3 or fewer`);
    if (!last && c.flow) c.flow.forEach((h, j) => check(`chapter ${i + 1} flow hop ${j + 1}`, h[0], h[1], revealed));
    if (last && ((c.reveal || []).length || c.flow)) errors.push('the last chapter must have reveal: [] and flow: null (it shows everything with a flow picker)');
  });
  NODES.filter((n) => !revealed.has(n.id)).forEach((n) => warnings.push(`${n.id}: only visible in the final chapter`));
  if (CH.length > 12) warnings.push(`${CH.length} chapters; about ten reads best`);
  return { errors, warnings };
}

// ---------- SYSTEM.md ----------
function buildSystemMd() {
  const out = [];
  out.push(`# ${META.title}: System Definition`, '');
  if (META.intro) out.push(META.intro, '');
  out.push(`_Question status: **${cnt.open} open · ${cnt.routed} routed · ${cnt.res} resolved**._`, '');
  if (META.onePara) out.push('## One paragraph', '', META.onePara, '');
  out.push('## Decisions locked', '', '| Axis | Decision | ADR |', '|---|---|---|');
  DECISIONS.forEach((d) => out.push(`| ${d.axis} | ${d.decision} | ${d.adr || ''} |`));
  out.push('');
  if ((META.costModel || []).length) {
    out.push('## Cost model', '');
    META.costModel.forEach((l) => out.push(l));
    out.push('');
  }
  if (META.deepDive) out.push('## Deep dives', '', META.deepDive, '');
  out.push('## Reading order (the atlas chapters)', '');
  CH.forEach((c, i) => out.push(`${i + 1}. **${c.title}**: ${md(c.lede)}${(c.reveal || []).length ? ` _(adds ${c.reveal.join(', ')})_` : ''}`));
  out.push('');
  out.push('## Structures', '');
  const index = [];
  for (const g of GROUPS) {
    out.push(`### ${g.title}`, '');
    for (const n of NODES.filter((n) => n.group === g.id)) {
      out.push(`#### ${n.code} · ${n.name}${n.ghost ? ' _(designed for, not built)_' : ''}`, '');
      out.push(`**In one line.** ${md(n.one)}`, '');
      out.push(`**What it does.** ${md(n.what)}`, '');
      out.push(`**How it's built.** ${md(n.how)}`, '');
      if (n.steps) {
        out.push('**Steps in execution.**', '');
        n.steps.forEach((s, i) => out.push(`${i + 1}. **${s[0]}**: ${s[1]}`));
        out.push('');
      }
      const cs = (n.cond || []).map(Q);
      if (cs.length) {
        out.push('**Questions.**', '');
        cs.forEach((c, i) => {
          const id = `Q-${n.code}${i + 1}`;
          out.push(c.r ? `- ~~**${id}** ${md(c.q)}~~ resolved: ${md(c.r)}` : c.to ? `- **${id}** ${md(c.q)} → routed to _${md(c.to)}_` : `- **${id}** ${md(c.q)}`);
          index.push([id, n.code, c]);
        });
        out.push('');
      }
    }
  }
  out.push('## Flows (representative packets)', '', 'Payload shapes are what the design implies, not measured traffic.', '');
  for (const f of FLOWS) {
    out.push(`### ${f.name}`, '', '| # | From → To | Packet | Representative payload |', '|---|---|---|---|');
    (f.hops || []).forEach((h, i) => out.push(`| ${i + 1} | ${h[0]} → ${h[1]} | ${h[2]} | \`${JSON.stringify(h[3]).replace(/\|/g, '\\|')}\` |`));
    out.push('');
  }
  out.push('## Questions: index', '', 'Reference by ID. Resolved entries carry the answer and its date; routed entries name the next step.', '');
  index.forEach(([id, code, c]) =>
    out.push(c.r ? `- ~~**${id}**~~ (${code}) resolved: ${md(c.r)}` : c.to ? `- **${id}** (${code}) ${md(c.q)} → ${md(c.to)}` : `- **${id}** (${code}) ${md(c.q)}`)
  );
  out.push('');
  if (META.platformGives || META.weOwn) out.push('## What the platform gives and what we own', '', `**Platform gives:** ${META.platformGives || ''}`, '', `**We own:** ${META.weOwn || ''}`, '');
  if (META.filesystem) out.push('## Planned filesystem', '', '```', META.filesystem.trimEnd(), '```', '');
  out.push(
    '## How this file is maintained',
    '',
    `Generated from \`${META.sourcePath || 'atlas/data.mjs'}\` by \`${META.buildCmd || 'node atlas/build.mjs'}\`, which also builds the interactive atlas (\`atlas.html\`${META.artifactUrl ? `, shared at ${META.artifactUrl}` : ''}). Edit the data file, rebuild, update the shared copy in place; never edit this file by hand.`,
    ''
  );
  return out.join('\n');
}

// ---------- atlas.html ----------
function buildAtlasHtml() {
  const tpl = readFileSync(join(here, 'template.html'), 'utf8');
  const decisionsHtml = DECISIONS.map(
    (d) =>
      `<li><b>${escHtml(d.axis)}.</b> ${md(d.decision)
        .replace(/\*\*(.*?)\*\*/g, '<b>$1</b>')
        .replace(/`(.*?)`/g, '<code>$1</code>')
        .replace(/\[(.*?)\]\((.*?)\)/g, '$1')}</li>`
  ).join('');
  const font = META.webFont && META.webFont.href
    ? `<link rel="stylesheet" href="${escHtml(META.webFont.href)}">\n<style>:root{--mono:'${String(META.webFont.family || '').replace(/['\\<>]/g, '')}',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}</style>`
    : '';
  const data = [
    `const GROUPS = ${js(GROUPS)};`,
    `const NODES = ${js(NODES)};`,
    `const FLOWS = ${js(FLOWS)};`,
    `const CH = ${js(CH)};`,
    `const HOW_HTML = ${js(HOW_HTML)};`,
    `const DECISIONS_HTML = ${js(decisionsHtml)};`,
    `const PLATES = ${js(META.plates || [])};`,
    `const STATS = ${js(META.stats || [])};`,
    `const TITLE = ${js(META.title || 'System')};`,
  ].join('\n');
  return tpl
    .replace('__TITLE__', () => escHtml((META.title || 'System') + ' Atlas'))
    .replace('<!--__FONT__-->', () => font)
    .replace('/*__DATA__*/', () => data);
}

function syntaxCheck(html) {
  const m = html.match(/<script>([\s\S]*)<\/script>/);
  if (!m) return 'no inline <script> found in the built page';
  try {
    new Function(m[1]); // parse only, nothing runs
    return null;
  } catch (e) {
    return `built script does not parse: ${e.message}`;
  }
}

const { errors, warnings } = validate();
warnings.forEach((w) => console.warn(`warning: ${w}`));
if (errors.length) {
  errors.forEach((e) => console.error(`error: ${e}`));
  process.exit(1);
}
if (CHECK_ONLY) {
  console.log(`data ok · ${NODES.length} structures · ${CH.length} chapters · ${FLOWS.length} flows · ${warnings.length} warnings`);
  process.exit(0);
}
const html = buildAtlasHtml();
const bad = syntaxCheck(html);
if (bad) {
  console.error(`error: ${bad}`);
  process.exit(1);
}
writeFileSync(join(outDir, 'SYSTEM.md'), buildSystemMd());
writeFileSync(join(outDir, 'atlas.html'), html);
console.log(`built SYSTEM.md + atlas.html · ${cnt.open} open · ${cnt.routed} routed · ${cnt.res} resolved · ${NODES.length} structures · ${DECISIONS.length} decisions`);
