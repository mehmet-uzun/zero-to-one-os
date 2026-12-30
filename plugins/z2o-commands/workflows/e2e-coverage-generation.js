export const meta = {
  name: 'e2e-coverage-generation',
  description: 'Generate Playwright E2E coverage from scratch for a feature, URL or acceptance criteria: live exploration, test plan, approval, per-scenario test generation, healing, final run. Uçtan uca test kapsamı üret, test planı, kabul kriterleri.',
  whenToUse: 'Two stages: plan (default) writes specs/<slug>.plan.md and stops for approval; build (needs approved: true) writes, runs and heals one test per scenario. Args: {feature (or url or criteria, required), stage: plan|build, plan, approved, only}; call without args for the full list. Not for a single test or review (e2e-test-authoring), fixing failures (e2e-test-healer), exploratory QA (exploratory-qa-auditor) or component tests (component-story-testing).',
  phases: [
    { title: 'Preflight', detail: 'Playwright workspace and config, seed test (created in the plan stage when missing), executor check' },
    { title: 'Plan', detail: 'live exploration from the seed in parallel with a read-only code-surface map, then one merged and prioritized plan file; the plan stage stops here for approval' },
    { title: 'Generate', detail: 'build stage: parse the approved plan, one generator per scenario (sequential by default), each file run alone, spec updates applied once' },
    { title: 'Heal', detail: 'red files repaired one at a time with the e2e-test-healer method' },
    { title: 'Final run', detail: 'whole suite once; scenario, file and status table; unmet acceptance criteria' },
  ],
}

// ---------------------------------------------------------------------------
// Inputs
// ---------------------------------------------------------------------------

const A = typeof args === 'string' ? { feature: args } : (args && typeof args === 'object' && !Array.isArray(args) ? args : {})
const STAGE = String(A.stage || 'plan').toLowerCase() === 'build' ? 'build' : 'plan'
const FEATURE = String(A.feature || A.task || '').trim()
const APP_URL = A.url ? String(A.url).trim() : ''
const CRITERIA = list(A.criteria).map((t, i) => ({ id: 'AC' + (i + 1), text: t }))
const SEED = String(A.seed || 'tests/seed.spec.ts')
const SLUG = slugify(A.slug || FEATURE || APP_URL || 'feature')
const PLAN = String(A.plan || ('specs/' + SLUG + '.plan.md'))
const APPROVED = A.approved === true
const ONLY = list(A.only)
const EXECUTOR = String(A.executor || 'cli').toLowerCase() === 'mcp' ? 'mcp' : 'cli'
const CONC = clamp(parseInt(A.concurrency, 10), 1, 4, 1)
const MAX = clamp(parseInt(A.max_scenarios, 10), 1, 100, 25)
const HEAL = A.heal !== false
const LIB = A.library_root ? String(A.library_root).replace(/\/+$/, '') : ''
const AM_ROOT = 'the z2o-os plugin root (the installPath of the entry whose key starts with "z2o-os@" in ~/.claude/plugins/installed_plugins.json)'
const NEWEST = 'Only when that entry or file is missing, Glob in the current project, then under ~/.claude/plugins, and take the most recently modified match: the plugin cache keeps old versions.'
const RESULTS_FILE = PLAN.replace(/\.plan\.md$/, '').replace(/\.md$/, '') + '.results.json'

const USAGE = 'Args: {feature: what to cover (alias task; a plain string argument is read as the feature; stage plan needs feature, url or criteria), url: page or app address, criteria: [acceptance criteria], stage: plan|build (default plan), plan: plan file path (default specs/<slug>.plan.md; stage build needs plan or feature), approved: true (required for build, after the user reviewed the plan), only: [scenario ids or group numbers], slug (default from feature or url), seed (default tests/seed.spec.ts), executor: cli|mcp (default cli), concurrency: 1-4 (default 1, sequential; raise it only when scenarios share no server-side data, since generators run against the same app), max_scenarios: 1-100 (default 25), heal (default true), library_root: path of the z2o-os library folder (found when omitted)}.'

if (STAGE === 'plan' && !FEATURE && !APP_URL && !CRITERIA.length) {
  return { status: 'error', message: 'Pass args.feature (what to cover), and optionally args.url and args.criteria. ' + USAGE }
}
if (STAGE === 'build' && !APPROVED) {
  return {
    status: 'needs-approval',
    stage: 'build',
    plan: PLAN,
    message: 'The build stage writes test files. Review ' + PLAN + ' with the user, then rerun with {stage: "build", plan: "' + PLAN + '", approved: true}.',
  }
}
if (STAGE === 'build' && !A.plan && !FEATURE) {
  return { status: 'error', message: 'Pass args.plan (the approved plan file) for the build stage. ' + USAGE }
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function list(x) {
  if (Array.isArray(x)) return x.map(String).map(s => s.trim()).filter(Boolean)
  if (x === undefined || x === null || x === '') return []
  return [String(x).trim()].filter(Boolean)
}

function clamp(n, lo, hi, dflt) {
  if (isNaN(n)) return dflt
  return Math.max(lo, Math.min(hi, n))
}

function slugify(s) {
  const map = { 'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u' }
  const out = String(s).toLowerCase().split('').map(c => map[c] || c).join('')
    .normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60).replace(/-+$/g, '')
  return out || 'feature'
}

function fill(text, map) {
  let out = text
  for (const k of Object.keys(map)) out = out.split('%' + k + '%').join(String(map[k]))
  return out
}

function j(x, max) {
  const s = JSON.stringify(x === undefined ? null : x, null, 1)
  const cap = max || 12000
  return s.length > cap ? s.slice(0, cap) + ' ...(truncated)' : s
}

function arr(x) {
  return Array.isArray(x) ? x : []
}

const failed = []

// One retry per agent call; a second failure returns null and is recorded.
async function call(prompt, o) {
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      const r = await agent(attempt === 0 ? prompt : RETRY_NOTE + prompt, o)
      if (r) return r
    } catch (e) {
      log('agent error in ' + o.label + ': ' + String((e && e.message) || e).slice(0, 200))
    }
    if (attempt === 0) log('retrying once: ' + o.label)
  }
  failed.push(o.label)
  return null
}

const RETRY_NOTE = 'Note: an earlier attempt at this same task stopped unexpectedly. If it left a background test run or a playwright-cli session for this task, stop it first, then start clean.\n\n'

function criteriaText() {
  if (!CRITERIA.length) return '(none given)'
  return CRITERIA.map(c => c.id + ': ' + c.text).join('\n')
}

function methodHint(names) {
  const files = names.map(n => (LIB ? LIB + '/' : '') + 'e2e-tarayici-test/' + n + '/SKILL.md')
  const where = LIB
    ? files.join(', ')
    : files.join(', ') + ' (find each with Glob, pattern **/library/e2e-tarayici-test/<name>/SKILL.md, under ' + AM_ROOT + '. ' + NEWEST + ')'
  return 'Method files to read first if you can find them: ' + where + '. If none is found, this prompt is enough.'
}

function scenarioMatches(s) {
  if (!ONLY.length) return true
  return ONLY.some(o => {
    const k = String(o).replace(/\.$/, '')
    return s.id === k || s.id.indexOf(k + '.') === 0
  })
}

// ---------------------------------------------------------------------------
// Schemas
// ---------------------------------------------------------------------------

const STR = { type: 'string' }
const NUM = { type: 'number' }
const BOOL = { type: 'boolean' }
const STRS = { type: 'array', items: STR }
const PRIO = { type: 'string', enum: ['P0', 'P1', 'P2'] }

const PREFLIGHT_SCHEMA = {
  type: 'object',
  required: ['status', 'seed_file', 'seed_created', 'executor', 'setup_steps'],
  properties: {
    status: { type: 'string', enum: ['ready', 'needs-setup'] },
    playwright_version: STR,
    config_path: STR,
    test_dir: STR,
    language: { type: 'string', enum: ['ts', 'js'] },
    fixtures_file: STR,
    seed_file: STR,
    seed_created: BOOL,
    base_url: STR,
    web_server: STR,
    executor: { type: 'string', enum: ['cli', 'mcp', 'none'] },
    executor_command: STR,
    existing_test_files: NUM,
    setup_steps: STRS,
    notes: STRS,
  },
}

const SCENARIO_ITEM = {
  type: 'object',
  required: ['id', 'group', 'name', 'file'],
  properties: {
    id: STR,
    group: STR,
    name: STR,
    file: STR,
    kind: { type: 'string', enum: ['happy', 'edge', 'negative', 'validation', 'persistence', 'navigation', 'other'] },
    priority: PRIO,
    covers: STRS,
    source: { type: 'string', enum: ['live', 'code'] },
  },
}

const PLANNER_SCHEMA = {
  type: 'object',
  required: ['plan_file', 'scenarios'],
  properties: {
    plan_file: STR,
    scenarios: { type: 'array', items: SCENARIO_ITEM },
    user_types: STRS,
    journeys: STRS,
    not_explored: STRS,
    notes: STRS,
  },
}

const SURFACE_SCHEMA = {
  type: 'object',
  required: ['critical_paths'],
  properties: {
    framework: STR,
    routes: { type: 'array', items: { type: 'object', required: ['path'], properties: { path: STR, purpose: STR, source: STR, auth_required: BOOL, priority: PRIO } } },
    api_endpoints: { type: 'array', items: { type: 'object', required: ['path'], properties: { method: STR, path: STR, purpose: STR, source: STR } } },
    state_management: STR,
    auth: STR,
    test_ids_present: BOOL,
    existing_e2e: STRS,
    critical_paths: { type: 'array', items: { type: 'object', required: ['name', 'priority'], properties: { name: STR, steps: STR, priority: PRIO, reason: STR } } },
    fixture_strategy: STRS,
    effort: { type: 'array', items: { type: 'object', properties: { area: STR, tests: NUM, effort: STR } } },
    notes: STRS,
  },
}

const MERGE_SCHEMA = {
  type: 'object',
  required: ['plan_file', 'scenarios', 'criteria'],
  properties: {
    plan_file: STR,
    scenarios: { type: 'array', items: SCENARIO_ITEM },
    criteria: { type: 'array', items: { type: 'object', required: ['id', 'covered_by'], properties: { id: STR, text: STR, covered_by: STRS, ui_verifiable: BOOL } } },
    gaps: STRS,
    notes: STRS,
  },
}

const PARSE_SCHEMA = {
  type: 'object',
  required: ['scenarios'],
  properties: {
    scenarios: {
      type: 'array',
      items: {
        type: 'object',
        required: ['id', 'group', 'name', 'file', 'seed', 'body'],
        properties: {
          id: STR, group: STR, name: STR, file: STR, seed: STR, body: STR,
          priority: PRIO, covers: STRS, source: { type: 'string', enum: ['live', 'code'] },
        },
      },
    },
    criteria: { type: 'array', items: { type: 'object', required: ['id'], properties: { id: STR, text: STR } } },
    notes: STRS,
  },
}

const GEN_SCHEMA = {
  type: 'object',
  required: ['file', 'status'],
  properties: {
    file: STR,
    status: { type: 'string', enum: ['green', 'red', 'not-generated'] },
    run_command: STR,
    error: STR,
    assertions: NUM,
    env_vars_needed: STRS,
    spec_updates: { type: 'array', items: { type: 'object', required: ['scenario', 'new_lines'], properties: { scenario: STR, old_lines: STR, new_lines: STR, reason: STR } } },
    notes: STRS,
  },
}

const RECONCILE_SCHEMA = {
  type: 'object',
  required: ['applied'],
  properties: {
    applied: NUM,
    conflicts: { type: 'array', items: { type: 'object', properties: { scenario: STR, reason: STR } } },
    notes: STRS,
  },
}

const HEAL_SCHEMA = {
  type: 'object',
  required: ['file', 'outcome'],
  properties: {
    file: STR,
    outcome: { type: 'string', enum: ['healed', 'already-green', 'quarantined', 'decision-needed', 'escalated', 're-plan', 'still-red'] },
    category: STR,
    root_cause: STR,
    evidence: STR,
    fix_summary: STR,
    verification: STR,
    spec_updated: BOOL,
    decision: { type: 'object', properties: { scenario: STR, spec_lines: STR, observed: STR } },
    notes: STRS,
  },
}

const FINAL_SCHEMA = {
  type: 'object',
  required: ['command', 'files'],
  properties: {
    command: STR,
    totals: { type: 'object', properties: { total: NUM, passed: NUM, failed: NUM, flaky: NUM, skipped: NUM } },
    files: { type: 'array', items: { type: 'object', required: ['file', 'status'], properties: { file: STR, status: { type: 'string', enum: ['passed', 'failed', 'flaky', 'skipped', 'not-run'] }, error: STR } } },
    preexisting_failures: STRS,
    notes: STRS,
  },
}

// ---------------------------------------------------------------------------
// Prompts
// ---------------------------------------------------------------------------

const CLI_EXEC = `
Executor: playwright-cli. If the command is missing, use "npx playwright cli" when the local Playwright provides it. Do not install anything globally.
- Always start from the seed test, never by opening the app URL directly, so the setup done in the seed and its fixtures runs: start "PLAYWRIGHT_HTML_OPEN=never npx playwright test %SEED% --debug=cli" in the background, wait until its output shows "Debugging Instructions" and a session name like tw-XXXX, then run "playwright-cli attach tw-XXXX" and "playwright-cli resume" so the seed runs fully.
- Work from accessibility snapshots ("playwright-cli snapshot", element refs such as e5) with click, fill, type, press, select, check, hover and eval. Take screenshots only when a snapshot cannot answer the question.
- Every action prints the equivalent Playwright code. That printed code is the raw material for tests.
- When done, close your CLI session ("playwright-cli close") and stop the background test run you started.
`

const MCP_PLANNER_EXEC = `
Executor: the project's Playwright test MCP server (tools such as planner_setup_page, planner_save_plan, browser_snapshot, browser_click, browser_type, browser_navigate, browser_evaluate). Load them with ToolSearch if they are deferred. Call planner_setup_page once before any other tool (it runs the seed), explore with browser_snapshot rather than screenshots, and save the plan with planner_save_plan when it accepts the target path; otherwise write the file yourself. If these tools are not available, say so in notes and use playwright-cli as follows.
`

const MCP_GENERATOR_EXEC = `
Executor: the project's Playwright test MCP server (tools such as generator_setup_page, browser_click, browser_type, browser_press_key, browser_select_option, browser_verify_text_visible, browser_verify_value, generator_read_log, generator_write_test). Load them with ToolSearch if they are deferred. Run generator_setup_page for the scenario, perform each step with the browser tools using the step text as the intent, read the log with generator_read_log, and immediately write the file with generator_write_test using the code from the log. If these tools are not available, say so in notes and use playwright-cli as follows.
`

let EXEC_USED = EXECUTOR   // replaced by the executor the preflight could actually use

function execText(role, seedPath) {
  const cli = fill(CLI_EXEC, { SEED: seedPath })
  if (EXEC_USED !== 'mcp') return cli
  return (role === 'planner' ? MCP_PLANNER_EXEC : MCP_GENERATOR_EXEC) + cli
}

const PREFLIGHT_PROMPT = `
You prepare a Playwright workspace for E2E coverage generation in the current repository. Do not install packages, do not change package.json, do not edit the Playwright config.

Feature: %FEATURE%
App URL (may be empty): %URL%
Seed test path requested: %SEED%
Stage: %STAGE%
Executor requested: %EXECUTOR%

1. Workspace: find the Playwright config (playwright.config.ts, .js or .mjs) and run "npx --no-install playwright --version". If Playwright is not installed or there is no config, set status needs-setup, list the exact setup steps in setup_steps (for example "npm init playwright@latest", letting the user pick the defaults, or the project's own setup script), create nothing, and stop.
2. From the config read testDir, baseURL, webServer (command and url) and whether projects use a setup project or storageState. Detect the language of existing tests (ts or js), whether a fixtures file exports test and expect (for example tests/fixtures.ts), and count existing test files.
3. Seed test: if %SEED% exists, or another seed.spec file exists under testDir, report it. Otherwise, only in stage plan, create a minimal seed inside testDir (keep the requested name, adjust the folder to testDir): import test from the fixtures file if there is one, else from @playwright/test, and write one test named "seed" that navigates to the app (the URL above, or "/" when baseURL is set; if the fixtures page already navigates, leave the body empty with a comment saying so). Nothing else. In stage build never create or edit files.
4. Executor: for cli check "playwright-cli --version", else "npx playwright cli --help". For mcp check whether the project's Playwright test MCP tools are available to you (ToolSearch for planner_setup_page). Report the executor you can actually use ("none" if neither works) and the exact command prefix.
5. App reachability: when a webServer is configured, the test runner starts the app. Otherwise check that the base URL answers, only if it is a local address (curl -sI against localhost or 127.0.0.1 is acceptable for this one check); if it does not answer, add a setup step saying how to start the app.

Return the schema.
`

const PLANNER_PROMPT = `
You are an E2E test planner. Explore the running app live, starting from the seed test, and write a test plan file. The plan file is the only file you write.

Feature or task: %FEATURE%
App URL: %URL%
Acceptance criteria:
%CRITERIA%
Seed test: %SEED%
Plan file to write: %PLAN%
Test directory: %TESTDIR%    Test file suffix: %EXT%
%METHOD%
%EXEC%
Exploration:
- Explore the feature thoroughly: interactive elements, forms, lists, filters, modals, navigation paths.
- Map the primary user journeys end to end and the critical paths; consider the different user types (for example anonymous, signed in, admin) and what each typically does.
- Map edge cases (empty states, validation errors, very long input, boundary values), persistence (reload, local or session storage, URL fragments) and navigation (which controls change the URL, back and forward).
- Do not perform destructive or irreversible actions on a non-local environment (deleting real data, sending messages, payments). Plan such scenarios for local or seeded data and say so.

Scenario design:
- Cover happy paths, edge cases and boundaries, negative cases and validation, persistence and navigation where relevant.
- Every scenario is independent: it assumes a fresh state right after the seed, never depends on another scenario, and can run in any order.
- Steps are user-level actions, specific enough for any tester to follow ("Type 'Buy milk' into the 'What needs to be done?' input"), never API calls. Each observable outcome is an "- expect:" bullet; each becomes an assertion.
- Each scenario has success criteria (its expect bullets) and a "Fails if" line: the observable condition that means the feature is broken.
- If acceptance criteria were given, every criterion is covered by at least one scenario: a scenario that verifies criterion n gets the name prefix "acN-", and a "Covers" line lists every criterion it covers.
- Scenario names are kebab-case and equal the test file name without the suffix.

Write %PLAN% (create the folder if needed) in exactly this structure; in the file wrap each path in backticks:

# <Feature> Test Plan

## Application Overview

<one paragraph: what the feature does and why it matters>

## Test Scenarios

### 1. <Group Name>

**Seed:** <seed path>

#### 1.1. <kebab-case-scenario-name>

**File:** <test dir>/<group-in-kebab-case>/<kebab-case-scenario-name><suffix>
**Covers:** AC1, AC3      (omit this line when no criterion applies)
**Fails if:** <observable failure condition>

**Steps:**
  1. <user step>
    - expect: <observable outcome>
  2. <next step>
    - expect: <observable outcome>

#### 1.2. <next-scenario>
...

### 2. <Next Group>
...

Return the schema: the plan path and one entry per scenario (id like "1.2" without a trailing dot, group name without its ordinal, scenario name, file path, kind, covers).
`

const SURFACE_PROMPT = `
You map the application surface from the code base for E2E test planning. You are read-only: do not create or edit files, do not start the app or a browser. Use Read, Grep, Glob and read-only shell commands (ls, git ls-files).

Feature or task: %FEATURE%
Acceptance criteria:
%CRITERIA%

1. Framework and dependencies (package.json); route definitions (file-based app or pages directory, router config); state management; the API layer (REST, GraphQL, RPC) and the endpoints the feature calls; the auth flow and where tokens or sessions live; test ids in components (data-testid or similar); existing E2E tests and their conventions (folder, fixtures, page objects, auth setup project).
2. Focus on the feature. List other surfaces only when the feature's flows pass through them.
3. Critical paths: flows that, if broken, block users or cost revenue. P0 = blocks everything else (for example auth), the core flow, or money; P1 = important secondary flows; P2 = the rest.
4. Fixture strategy: storageState auth through a setup project, an API request fixture for seeding and cleanup, data factories; say what already exists.
5. Effort: a table of area, number of tests and effort.

Cite the file path for every route and endpoint. Return the schema.
`

const MERGE_PROMPT = `
You merge two independent inputs into the final, prioritized test plan by editing the plan file in place. %PLAN% is the only file you edit.

Plan written from live exploration: %PLAN%
Planner summary:
%PLANNER%
Code-surface map (read-only analysis of the code base):
%SURFACE%
Acceptance criteria:
%CRITERIA%

1. Read %PLAN%. Keep its structure, scenario ids and file paths, except for the renames required in step 3. Do not reorder or renumber scenarios.
2. Add a "**Priority:** P0" (or P1, P2) line to every scenario, right under its File line, using the code map's critical paths: a scenario on a P0 path is P0.
3. Acceptance criteria: every criterion must appear on the Covers line of at least one scenario, and a scenario that verifies criterion n carries the "acN-" name prefix (rename the heading and the File line together). Never invent criteria; mark criteria that cannot be verified through the UI.
4. Gaps: for each P0 or P1 critical path in the code map without a scenario, either add a scenario in the same format, with the next free id in the right group and a line "**Source:** code map, not explored live" (the generator verifies it live), or, when it is out of the feature's scope, list it in a final "## Gaps" section.
5. Append a "## Coverage Notes" section: fixture strategy, auth approach, test data approach, the effort table, and the number of scenarios per priority.

Return the schema with the final list of scenarios (with priority, covers and source) and each criterion with the scenario ids that cover it.
`

const PARSE_PROMPT = `
Read the approved test plan %PLAN% and return every scenario in the schema. Do not edit any file.

- id: the ordinal such as "1.2" (no trailing dot); group: the group heading without its ordinal; name: the scenario heading without its ordinal; file: the File path; seed: the Seed path of its group; priority: from the Priority line (P1 when missing); covers: the AC ids on the Covers line; source: "code" when the scenario has the "code map, not explored live" Source line, otherwise "live"; body: the scenario's full text from its File line to the end of its steps, verbatim.
- criteria: every acceptance criterion id referenced in the plan, with its text when the plan states it.
- If the plan has no scenarios or does not follow the structure, return an empty list and explain in notes.
`

const GEN_PROMPT = `
You are a Playwright test generator. Generate exactly one test file for one scenario by executing every step live in a real browser and taking the code from the execution output. Never guess locators or code.

<generate>
  <test-suite>%SUITE%</test-suite>
  <test-name>%NAME%</test-name>
  <test-file>%FILE%</test-file>
  <seed-file>%SEEDFILE%</seed-file>
  <spec-file>%PLAN%</spec-file>
  <body>
%BODY%
  </body>
</generate>
%METHOD%
%EXEC%
Rules:
1. If %FILE% already exists and does not start with the header "// spec: %PLAN%", do not touch it: return status not-generated with a note.
2. Set up the page through the seed test (never by opening the app URL directly), then walk the steps one by one, using each step's text as the intent of the action. The plan is the plan; the live app is the source of truth.
3. If a step is vague, refers to an element that no longer exists, or contradicts what the app really does, follow what the app really supports and return a spec update (scenario %ID%, the old lines, the new lines, the reason). Do not edit the plan file yourself.
4. For every "- expect:" bullet add an explicit web-first assertion (toBeVisible, toHaveText, toHaveValue or toBeEmpty, toBeChecked, toHaveURL, toMatchAriaSnapshot for partial structure). Get the locator with "playwright-cli --raw generate-locator <ref>" and the expected value with eval or snapshot. When asserting text, do not use a locator built from that same text: prefer getByTestId or getByLabel there, or assert toBeVisible on the text locator. Use regular expressions for unstable values.
5. Write %FILE%: exactly one test; the first two lines are the comments "// spec: %PLAN%" and "// seed: %SEEDFILE%"; import test and expect from the project's fixtures file when there is one (%FIXTURES%), otherwise from @playwright/test; wrap the test in test.describe named "%SUITE%" verbatim; name the test "%NAME%" verbatim; put a comment "// N. <step text>" before the actions of each step (once per step even when it needs several actions); a step handled by the seed keeps its comment plus "(handled by the seed)".
6. Never add waitForTimeout, sleeps, networkidle waits, force: true or test.only. Never hard-code credentials or secrets: read them from environment variables the project already uses and list the names in env_vars_needed.
7. Close your CLI session and stop the background seed run before you finish.
8. Checkpoint: run the file alone once with "PLAYWRIGHT_HTML_OPEN=never npx playwright test %FILE% --retries=0 --reporter=list" and report green or red with the first error line. Fix only obvious slips in your own generated code (a typo, a missing import); deeper failures go to the healing stage.

Return the schema.
`

const RECONCILE_PROMPT = `
Apply these spec updates, collected while generating tests, to the plan file %PLAN%. Each update says which scenario's lines changed to match the live app. Keep scenario ids and file paths stable; change only the steps, expect lines and Fails if line of the named scenarios. If an update would mean the app no longer satisfies a criterion on the scenario's Covers line, do not apply it; report it as a conflict. %PLAN% is the only file you edit.

Updates:
%UPDATES%

Return the schema.
`

const HEAL_PROMPT = `
You heal one red E2E test file produced by the generation stage. Follow the e2e-test-healer method.
%METHOD%
From that file, read the "Agent instructions" section and follow it exactly (scope, command limits, verification and report rules). Its folder also has scripts/pw_flaky_report.py and references/.

Target: %FILE%  (scenario %ID% "%NAME%" in %PLAN%)
Error at generation time: %ERROR%
Mode: fix. Known intent: none. The plan file states the expected behavior; if the app behaves differently and you cannot tell whether the change is intentional, the outcome is decision-needed.

If the method file cannot be found, apply this summary instead: reproduce with --retries=0 (a single run, then --repeat-each=10); classify the failure (selector drift, assertion or flow drift, timing, isolation, environment, setup, application defect); collect evidence by running the test with --debug=cli in the background and attaching with playwright-cli (snapshot, console, requests), or from the trace; rehearse the fix with playwright-cli and paste the printed code; never add sleeps, networkidle, force: true or skipped hooks; verify 10/10 with --repeat-each=10 --retries=0; at most two attempts, then escalated; a second selector repair on the same test means re-plan; quarantine with test.fixme only for an application defect proven by evidence (page error, 5xx, crash), with a comment and a trace reference; edit only test code and the plan scenario. Allowed commands: npx playwright test, npx playwright trace, playwright-cli. Never rm, curl, wget or git writes. Stop every background run and session you start.

Return the schema.
`

const FINAL_PROMPT = `
Run the whole Playwright suite once and report the status of each file. Do not edit any file.

Command: PLAYWRIGHT_HTML_OPEN=never PLAYWRIGHT_JSON_OUTPUT_FILE=%OUT% npx playwright test --reporter=list,json
Keep the project's configured retries; a test that passed only after a retry, or both passed and failed, counts as flaky.

Files generated or healed by this run:
%FILES%

1. Report totals (total, passed, failed, flaky, skipped) and the status of every listed file: passed, failed, flaky, skipped (includes test.fixme) or not-run, with the first error line for failed and flaky files.
2. List failing files that are not in the list above as pre-existing failures.
3. If the e2e-test-healer folder is available, you may run its scripts/pw_flaky_report.py on %OUT% for per-test verdicts.
%METHOD%
Return the schema.
`

// ---------------------------------------------------------------------------
// Stage: Preflight (both stages)
// ---------------------------------------------------------------------------

phase('Preflight')
const pre = await call(fill(PREFLIGHT_PROMPT, {
  FEATURE: FEATURE || '(see plan)',
  URL: APP_URL || '(none)',
  SEED: SEED,
  STAGE: STAGE,
  EXECUTOR: EXECUTOR,
}), { label: 'preflight', phase: 'Preflight', schema: PREFLIGHT_SCHEMA })

if (!pre) {
  return { status: 'error', stage: STAGE, message: 'Preflight failed twice; nothing was written.', failed_agents: failed }
}
if (pre.status === 'needs-setup') {
  return {
    status: 'needs-setup',
    stage: STAGE,
    setup_steps: arr(pre.setup_steps),
    notes: arr(pre.notes),
    message: 'Playwright workspace is not ready. Run the setup steps (the e2e-test-authoring skill covers suite setup), then rerun this workflow.',
  }
}
if (pre.executor === 'none') {
  return {
    status: 'needs-setup',
    stage: STAGE,
    setup_steps: arr(pre.setup_steps).concat(['Make playwright-cli available (the browser-cli-driver skill covers it) or enable the project Playwright test MCP server, then rerun.']),
    notes: arr(pre.notes),
  }
}

if (pre.executor === 'cli' || pre.executor === 'mcp') EXEC_USED = pre.executor
if (EXEC_USED !== EXECUTOR) log('executor ' + EXECUTOR + ' is not available; using ' + EXEC_USED)
const TESTDIR = pre.test_dir || 'tests'
const EXT = pre.language === 'js' ? '.spec.js' : '.spec.ts'
const FIXTURES = pre.fixtures_file || 'none'
const SEED_USED = pre.seed_file || SEED
if (pre.seed_created) log('created a minimal seed test: ' + SEED_USED)
log('workspace ready: Playwright ' + (pre.playwright_version || '?') + ', testDir ' + TESTDIR + ', executor ' + EXEC_USED)

// ---------------------------------------------------------------------------
// Stage: plan
// ---------------------------------------------------------------------------

if (STAGE === 'plan') {
  phase('Plan')
  const both = await parallel([
    () => call(fill(PLANNER_PROMPT, {
      FEATURE: FEATURE || APP_URL,
      URL: APP_URL || '(use the seed and baseURL)',
      CRITERIA: criteriaText(),
      SEED: SEED_USED,
      PLAN: PLAN,
      TESTDIR: TESTDIR,
      EXT: EXT,
      METHOD: methodHint(['browser-cli-driver', 'e2e-test-authoring']),
      EXEC: execText('planner', SEED_USED),
    }), { label: 'planner: live exploration', phase: 'Plan', schema: PLANNER_SCHEMA }),
    () => call(fill(SURFACE_PROMPT, {
      FEATURE: FEATURE || APP_URL,
      CRITERIA: criteriaText(),
    }), { label: 'code-surface map', phase: 'Plan', schema: SURFACE_SCHEMA }),
  ])
  const planner = both[0]
  const surface = both[1]

  if (!planner) {
    return {
      status: 'error',
      stage: 'plan',
      message: 'Live exploration failed twice; check that the app starts through the seed test (' + SEED_USED + ').',
      seed: SEED_USED,
      seed_created: !!pre.seed_created,
      surface: surface,
      failed_agents: failed,
    }
  }
  if (!surface) log('code-surface map failed; merging without it')

  const merged = await call(fill(MERGE_PROMPT, {
    PLAN: planner.plan_file || PLAN,
    PLANNER: j(planner, 15000),
    SURFACE: surface ? j(surface, 20000) : '(not available: the code-surface agent failed; prioritize from the live plan alone and say so in Coverage Notes)',
    CRITERIA: criteriaText(),
  }), { label: 'merge and prioritize plan', phase: 'Plan', schema: MERGE_SCHEMA })

  const finalScenarios = arr((merged && merged.scenarios) || planner.scenarios)
  const planFile = (merged && merged.plan_file) || planner.plan_file || PLAN
  const crit = arr(merged && merged.criteria)
  const unmapped = crit.filter(c => !arr(c.covered_by).length).map(c => c.id)
  const byPrio = { P0: 0, P1: 0, P2: 0 }
  finalScenarios.forEach(s => { if (byPrio[s.priority] !== undefined) byPrio[s.priority]++ })

  const L = []
  L.push('## E2E coverage plan: ' + (FEATURE || APP_URL))
  L.push('')
  L.push('- Plan file: ' + planFile + (merged ? '' : ' (merge step failed: priorities and criteria mapping missing)'))
  L.push('- Seed: ' + SEED_USED + (pre.seed_created ? ' (created by this run)' : ''))
  L.push('- Scenarios: ' + finalScenarios.length + ' (P0 ' + byPrio.P0 + ', P1 ' + byPrio.P1 + ', P2 ' + byPrio.P2 + ')' + (finalScenarios.length > MAX ? '; above max_scenarios ' + MAX + ', so the build stage will need several runs with args.only' : ''))
  if (CRITERIA.length) L.push('- Acceptance criteria without a scenario: ' + (unmapped.length ? unmapped.join(', ') : 'none'))
  L.push('')
  L.push('| Id | Scenario | Priority | Covers | Source | File |')
  L.push('|---|---|---|---|---|---|')
  finalScenarios.forEach(s => L.push('| ' + s.id + ' | ' + s.name + ' | ' + (s.priority || '-') + ' | ' + (arr(s.covers).join(', ') || '-') + ' | ' + (s.source || 'live') + ' | ' + s.file + ' |'))
  if (merged && arr(merged.gaps).length) {
    L.push('')
    L.push('### Gaps')
    merged.gaps.forEach(g => L.push('- ' + g))
  }
  L.push('')
  L.push('### Approval required')
  L.push('No test file was written. Review and edit ' + planFile + ' with the user, then rerun with {stage: "build", plan: "' + planFile + '", approved: true}' + (finalScenarios.length > MAX ? ' and args.only in batches of at most ' + MAX + ' scenarios' : '') + '.')

  return {
    status: 'awaiting-approval',
    stage: 'plan',
    plan: planFile,
    seed: SEED_USED,
    seed_created: !!pre.seed_created,
    scenarios: finalScenarios,
    criteria: crit,
    unmapped_criteria: unmapped,
    gaps: arr(merged && merged.gaps),
    report: L.join('\n'),
    failed_agents: failed,
  }
}

// ---------------------------------------------------------------------------
// Stage: build (approved plan)
// ---------------------------------------------------------------------------

phase('Generate')
const parsed = await call(fill(PARSE_PROMPT, { PLAN: PLAN }), { label: 'parse approved plan', phase: 'Generate', schema: PARSE_SCHEMA })
const all = arr(parsed && parsed.scenarios)
if (!all.length) {
  return { status: 'error', stage: 'build', plan: PLAN, message: 'No scenarios found in ' + PLAN + '. ' + arr(parsed && parsed.notes).join(' '), failed_agents: failed }
}

const selected = all.filter(scenarioMatches)
const todo = selected.slice(0, MAX)
const dropped = selected.slice(MAX)
if (ONLY.length) log('selected ' + selected.length + ' of ' + all.length + ' scenarios by args.only')
if (dropped.length) log('max_scenarios ' + MAX + ': not generated this run: ' + dropped.map(s => s.id).join(', '))
log('generating ' + todo.length + ' scenario(s), concurrency ' + CONC)

async function generate(s) {
  const prompt = fill(GEN_PROMPT, {
    SUITE: s.group,
    NAME: s.name,
    FILE: s.file,
    SEEDFILE: s.seed || SEED_USED,
    PLAN: PLAN,
    BODY: s.body,
    ID: s.id,
    FIXTURES: FIXTURES,
    METHOD: methodHint(['browser-cli-driver', 'e2e-test-authoring']),
    EXEC: execText('generator', s.seed || SEED_USED),
  })
  const r = await call(prompt, { label: 'generate ' + s.id + ' ' + s.name, phase: 'Generate', schema: GEN_SCHEMA })
  if (!r) return { file: s.file, status: 'not-generated', error: 'generator failed twice', spec_updates: [], notes: [] }
  return r
}

const gen = {}
for (let i = 0; i < todo.length; i += CONC) {
  const chunk = todo.slice(i, i + CONC)
  const out = await parallel(chunk.map(s => () => generate(s)))
  chunk.forEach((s, k) => {
    const r = out[k] || { file: s.file, status: 'not-generated', error: 'generator returned nothing' }
    gen[s.id] = r
    log(s.id + ' ' + s.name + ': ' + r.status + (r.error ? ' (' + String(r.error).slice(0, 120) + ')' : ''))
  })
}

const updates = []
todo.forEach(s => arr(gen[s.id] && gen[s.id].spec_updates).forEach(u => updates.push(Object.assign({ scenario: s.id }, u))))
let reconcile = null
if (updates.length) {
  reconcile = await call(fill(RECONCILE_PROMPT, { PLAN: PLAN, UPDATES: j(updates, 20000) }),
    { label: 'apply spec updates', phase: 'Generate', schema: RECONCILE_SCHEMA })
}

// ---------------------------------------------------------------------------
// Heal (sequential: one test, one debug session at a time)
// ---------------------------------------------------------------------------

const heal = {}
const red = todo.filter(s => gen[s.id] && gen[s.id].status === 'red')
if (red.length && HEAL) {
  phase('Heal')
  for (const s of red) {
    const r = await call(fill(HEAL_PROMPT, {
      METHOD: methodHint(['e2e-test-healer']),
      FILE: s.file,
      ID: s.id,
      NAME: s.name,
      PLAN: PLAN,
      ERROR: (gen[s.id] && gen[s.id].error) || '(not captured)',
    }), { label: 'heal ' + s.id + ' ' + s.name, phase: 'Heal', schema: HEAL_SCHEMA })
    heal[s.id] = r || { file: s.file, outcome: 'still-red', notes: ['healer failed twice'] }
    log('heal ' + s.id + ': ' + heal[s.id].outcome)
  }
} else if (red.length) {
  log('heal disabled: ' + red.length + ' red file(s) left as they are')
}

// ---------------------------------------------------------------------------
// Final run
// ---------------------------------------------------------------------------

phase('Final run')
const touched = todo.filter(s => gen[s.id] && gen[s.id].status !== 'not-generated').map(s => s.file)
const final = touched.length ? await call(fill(FINAL_PROMPT, {
  OUT: RESULTS_FILE,
  FILES: touched.map(f => '- ' + f).join('\n'),
  METHOD: methodHint(['e2e-test-healer']),
}), { label: 'final suite run', phase: 'Final run', schema: FINAL_SCHEMA }) : null

// ---------------------------------------------------------------------------
// Report
// ---------------------------------------------------------------------------

const finalByFile = {}
arr(final && final.files).forEach(f => { finalByFile[f.file] = f })

function finalStatus(file) {
  if (finalByFile[file]) return finalByFile[file].status
  const hit = Object.keys(finalByFile).filter(k => k.length && (file.slice(-k.length) === k || k.slice(-file.length) === file))[0]
  return hit ? finalByFile[hit].status : (final ? 'not-run' : 'unknown')
}

const rows = todo.map(s => {
  const g = gen[s.id] || {}
  const h = heal[s.id]
  return {
    id: s.id,
    name: s.name,
    file: s.file,
    priority: s.priority || 'P1',
    covers: arr(s.covers),
    source: s.source || 'live',
    generated: g.status || 'not-generated',
    heal: h ? h.outcome : (g.status === 'red' ? (HEAL ? 'not-run' : 'disabled') : '-'),
    final: g.status === 'not-generated' ? 'not-run' : finalStatus(s.file),
  }
})

const critIds = {}
CRITERIA.forEach(c => { critIds[c.id] = c.text })
arr(parsed && parsed.criteria).forEach(c => { if (!critIds[c.id]) critIds[c.id] = c.text || '' })
const critRows = Object.keys(critIds).map(id => {
  const cover = rows.filter(r => r.covers.indexOf(id) >= 0)
  const green = cover.filter(r => r.final === 'passed')
  return { id: id, text: critIds[id], covered_by: cover.map(r => r.id), green_by: green.map(r => r.id) }
})
const unmet = critRows.filter(c => !c.green_by.length)
const decisions = Object.keys(heal).filter(k => heal[k].outcome === 'decision-needed').map(k => Object.assign({ id: k }, heal[k].decision || {}))
const allGreen = rows.length > 0 && rows.every(r => r.final === 'passed')

const R = []
R.push('## E2E coverage: ' + (FEATURE || PLAN))
R.push('')
R.push('- Plan: ' + PLAN + ' | executor: ' + EXEC_USED + ' | concurrency: ' + CONC)
R.push('- Scenarios: ' + all.length + ' in plan, ' + todo.length + ' this run' + (dropped.length ? ', not generated (max_scenarios): ' + dropped.map(s => s.id).join(', ') : ''))
if (final && final.totals) {
  const t = final.totals
  R.push('- Final run: total ' + (t.total || 0) + ', passed ' + (t.passed || 0) + ', failed ' + (t.failed || 0) + ', flaky ' + (t.flaky || 0) + ', skipped ' + (t.skipped || 0) + ' (' + (final.command || 'npx playwright test') + ')')
} else {
  R.push('- Final run: ' + (touched.length ? 'not available (agent failed)' : 'skipped, no file was generated'))
}
R.push('')
R.push('| Id | Scenario | Priority | Covers | File | Generated | Heal | Final |')
R.push('|---|---|---|---|---|---|---|---|')
rows.forEach(r => R.push('| ' + r.id + ' | ' + r.name + ' | ' + r.priority + ' | ' + (r.covers.join(', ') || '-') + ' | ' + r.file + ' | ' + r.generated + ' | ' + r.heal + ' | ' + r.final + ' |'))
if (critRows.length) {
  R.push('')
  R.push('### Acceptance criteria')
  critRows.forEach(c => R.push('- ' + c.id + (c.text ? ' (' + c.text + ')' : '') + ': ' + (c.green_by.length ? 'met by ' + c.green_by.join(', ') : (c.covered_by.length ? 'UNMET, covering scenarios not green: ' + c.covered_by.join(', ') : 'UNMET, no scenario in this run'))))
}
if (decisions.length) {
  R.push('')
  R.push('### Decision needed (intentional change or regression?)')
  decisions.forEach(d => R.push('- ' + d.id + ': spec says "' + (d.spec_lines || '?') + '", app shows "' + (d.observed || '?') + '"'))
}
const heals = Object.keys(heal).map(k => heal[k]).filter(h => h.outcome !== 'decision-needed')
if (heals.length) {
  R.push('')
  R.push('### Healing')
  heals.forEach(h => R.push('- ' + h.file + ': ' + h.outcome + (h.category ? ' [' + h.category + ']' : '') + (h.root_cause ? ', ' + h.root_cause : '') + (h.verification ? ' (' + h.verification + ')' : '')))
}
if (reconcile && arr(reconcile.conflicts).length) {
  R.push('')
  R.push('### Spec conflicts (not applied)')
  reconcile.conflicts.forEach(c => R.push('- ' + (c.scenario || '?') + ': ' + (c.reason || '')))
}
const envs = Array.from(new Set([].concat.apply([], todo.map(s => arr(gen[s.id] && gen[s.id].env_vars_needed)))))
if (envs.length) {
  R.push('')
  R.push('- Env vars the tests read: ' + envs.join(', ') + ' (names only; set them in CI secrets)')
}
if (final && arr(final.preexisting_failures).length) R.push('- Pre-existing failures (not from this run): ' + final.preexisting_failures.join(', '))
R.push('- Run results: ' + RESULTS_FILE + ' (generated; delete or ignore)')
if (failed.length) R.push('- Agents that failed twice: ' + failed.join(', '))
R.push('')
R.push('### Next steps')
if (decisions.length) R.push('- Answer the decision items, then run the e2e-test-healer recipe on those files with the answer.')
if (unmet.length) R.push('- Unmet criteria: ' + unmet.map(c => c.id).join(', ') + '.')
if (dropped.length) R.push('- Generate the remaining scenarios with {stage: "build", plan: "' + PLAN + '", approved: true, only: [' + dropped.map(s => '"' + s.id + '"').join(', ') + ']}.')
R.push('- Review the new files (e2e-test-authoring review checklist) before committing.')

return {
  status: allGreen && !decisions.length && !dropped.length && !unmet.length ? 'complete' : 'complete-with-issues',
  stage: 'build',
  plan: PLAN,
  scenarios: rows,
  criteria: critRows,
  decisions: decisions,
  not_generated: dropped.map(s => s.id),
  spec_updates_applied: reconcile ? reconcile.applied : 0,
  report: R.join('\n'),
  failed_agents: failed,
}
