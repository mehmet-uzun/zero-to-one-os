#!/usr/bin/env bash
# e2e-spec-lint-hook: PostToolUse hook (matcher Write|Edit|MultiEdit) that lints Playwright
# spec files right after they are written.
#
# Scope: files named *.spec.*, *.test.* or *.setup.* (ts, tsx, js, jsx, mjs, cjs, mts, cts) that
# reference @playwright/test (or @playwright/experimental-ct-*, or a marker added through
# E2E_SPEC_LINT_MARKERS). Unit test files without a Playwright import are ignored.
#
# Critical (reported with decision "block", line numbers and a fix hint; the edit itself stays):
#   page.waitForTimeout(), sleeping with setTimeout/sleep/delay, expect(await locator.x()) where a
#   web-first matcher exists, test.only / describe.only, page.pause().
#   Only lines written by this tool call count as critical: the whole content for Write, the
#   new_string(s) for Edit and MultiEdit. Older occurrences elsewhere in the file are listed as
#   context and never block.
# Warnings (hookSpecificOutput.additionalContext):
#   hard-coded localhost / 127.0.0.1 / 0.0.0.0 / [::1] URLs, page.$ / page.$$ / $eval,
#   networkidle waits, force: true.
# Comment lines are skipped. A deliberate case takes a trailing comment "e2e-lint: ok <reason>"
# (a reason is required; not accepted for .only and page.pause()).
#
# Environment:
#   E2E_SPEC_LINT_OFF=1         disable the hook
#   E2E_SPEC_LINT_WARN_ONLY=1   never block; report critical findings as context
#   E2E_SPEC_LINT_MARKERS=re    extra extended regex for files that count as Playwright specs,
#                               e.g. a fixtures module that re-exports test: "from '\./fixtures'"
#
# Fail-open: missing jq or awk, bad input, unreadable or oversized files exit 0 silently.
# No network, writes nothing. Requires bash (3.2+), jq, awk, grep.
# Manual check: bash e2e-spec-lint-hook.sh --self-test

lint_awk='
function emit(rule, suppressible) {
  if (suppressible && $0 ~ /e2e-lint: ok[ \t]+[^ \t]/) { suppressed++; return }
  printf "%s\t%d\t%s\n", rule, NR, $0
}
{
  t = $0
  sub(/^[ \t]+/, "", t)
  if (inblock) { if (index(t, "*/") > 0) inblock = 0; next }
  if (substr(t, 1, 2) == "//") next
  if (substr(t, 1, 2) == "/*") { if (index(substr(t, 3), "*/") == 0) inblock = 1; next }
  if (substr(t, 1, 1) == "*") next
  if ($0 ~ /waitForTimeout[ \t]*\(/) emit("wait-for-timeout", 1)
  if ($0 ~ /await[ \t]+new[ \t]+Promise.*setTimeout/ || $0 ~ /await[ \t]+(setTimeout|sleep|delay|wait)[ \t]*\([ \t]*[0-9]/) emit("sleep-wait", 1)
  if ($0 ~ /expect(\.soft)?[ \t]*\([ \t]*await[ \t].*\.(textContent|innerText|innerHTML|inputValue|isVisible|isHidden|isChecked|isEnabled|isDisabled|isEditable|getAttribute|count|title|allTextContents|allInnerTexts)[ \t]*\(/) emit("non-web-first-assertion", 1)
  if ($0 ~ /(^|[^A-Za-z0-9_$.])(test|it|describe)(\.describe)?(\.(serial|parallel))?\.only[ \t]*\(/) emit("focused-test", 0)
  if ($0 ~ /(^|[^A-Za-z0-9_$.])(page|popup|[a-z][A-Za-z0-9_]*Page)\.pause[ \t]*\([ \t]*\)/) emit("page-pause", 0)
  if ($0 ~ /https?:\/\/(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])([^A-Za-z0-9.-]|$)/) emit("hard-coded-url", 1)
  if ($0 ~ /(^|[^A-Za-z0-9_$.])(page|frame|[a-z][A-Za-z0-9_]*(Page|Frame))\.\$\$?(eval)?[ \t]*\(/) emit("legacy-element-handle", 1)
  if ($0 ~ /networkidle/) emit("networkidle", 1)
  if ($0 ~ /force[ \t]*:[ \t]*true/) emit("force-action", 1)
}
END { if (suppressed) printf "suppressed\t%d\t-\n", suppressed }
'

group_awk='
BEGIN { FS = "\t" }
{
  key = $1 SUBSEP $2
  if (!(key in n)) order[++k] = key
  n[key]++
  if (n[key] <= 5) lines[key] = lines[key] (n[key] > 1 ? ", " : "") $3
}
END {
  for (i = 1; i <= k; i++) {
    split(order[i], p, SUBSEP)
    more = n[order[i]] > 5 ? " (+" (n[order[i]] - 5) " more)" : ""
    printf "%s\t%s\t%s%s\n", p[1], p[2], lines[order[i]], more
  }
}
'

rule_label() {
  case "$1" in
    wait-for-timeout) printf '%s' "page.waitForTimeout()" ;;
    sleep-wait) printf '%s' "setTimeout/sleep wait" ;;
    non-web-first-assertion) printf '%s' "expect(await locator...()) one-shot assertion" ;;
    focused-test) printf '%s' ".only" ;;
    page-pause) printf '%s' "page.pause()" ;;
    hard-coded-url) printf '%s' "hard-coded local URL" ;;
    legacy-element-handle) printf '%s' "page.\$ / page.\$\$ / \$eval" ;;
    networkidle) printf '%s' "networkidle wait" ;;
    force-action) printf '%s' "force: true" ;;
    *) printf '%s' "$1" ;;
  esac
}

rule_hint() {
  case "$1" in
    wait-for-timeout|sleep-wait) printf '%s' "a fixed wall-clock wait makes the spec slow and flaky; Playwright auto-waits, so wait for the state the next step needs: await expect(locator).toBeVisible(), page.waitForResponse(...), page.waitForURL(...)." ;;
    non-web-first-assertion) printf '%s' "reads the value once and never retries; use the web-first matcher (toHaveText, toBeVisible, toBeChecked, toBeEnabled, toHaveValue, toHaveAttribute, toHaveCount, toHaveTitle)." ;;
    focused-test) printf '%s' "restricts the run to this block and silently skips every other test; remove it (forbidOnly in the CI config also catches it)." ;;
    page-pause) printf '%s' "opens the inspector and hangs headless and CI runs; remove it." ;;
    hard-coded-url) printf '%s' "ties the spec to one host and port; use a relative path with baseURL from playwright.config, e.g. page.goto('/login')." ;;
    legacy-element-handle) printf '%s' "ElementHandle APIs do not auto-wait or retry; use page.locator(), getByRole() or getByTestId()." ;;
    networkidle) printf '%s' "network idle is not proof the UI is ready and is discouraged; assert the element, URL or response the next step needs." ;;
    force-action) printf '%s' "skips actionability checks and can hide a real overlay, disabled or hidden-element bug; fix the cause or document why it is needed." ;;
    *) printf '%s' "" ;;
  esac
}

trim() {
  local s="$1"
  s="${s#"${s%%[![:space:]]*}"}"
  s="${s%"${s##*[![:space:]]}"}"
  printf '%s' "$s"
}

main() {
  [ "${E2E_SPEC_LINT_OFF:-0}" = "1" ] && return 0
  command -v jq >/dev/null 2>&1 || return 0
  command -v awk >/dev/null 2>&1 || return 0
  local input
  input=$(cat) || return 0
  [ -n "$input" ] || return 0

  local sep meta event tool file cwd
  sep=$'\037'
  meta=$(printf '%s' "$input" | jq -r '[(.hook_event_name // ""), (.tool_name // ""), (.tool_input.file_path // .tool_response.filePath // ""), (.cwd // "")] | map(tostring) | join("\u001f")' 2>/dev/null) || return 0
  IFS="$sep" read -r event tool file cwd <<EOF
$meta
EOF
  [ -z "$event" ] || [ "$event" = "PostToolUse" ] || return 0
  [ -n "$file" ] || return 0
  case "$file" in
    /*) ;;
    *) [ -n "$cwd" ] && file="$cwd/$file" ;;
  esac
  case "$file" in
    *.spec.ts|*.spec.tsx|*.spec.js|*.spec.jsx|*.spec.mjs|*.spec.cjs|*.spec.mts|*.spec.cts) ;;
    *.test.ts|*.test.tsx|*.test.js|*.test.jsx|*.test.mjs|*.test.cjs|*.test.mts|*.test.cts) ;;
    *.setup.ts|*.setup.tsx|*.setup.js|*.setup.jsx|*.setup.mjs|*.setup.cjs|*.setup.mts|*.setup.cts) ;;
    *) return 0 ;;
  esac
  [ -f "$file" ] && [ -r "$file" ] || return 0
  local size
  size=$(wc -c <"$file" 2>/dev/null | tr -d ' ') || return 0
  [ -n "$size" ] && [ "$size" -le 2000000 ] 2>/dev/null || return 0

  local markers='@playwright/test|@playwright/experimental-ct-'
  [ -n "${E2E_SPEC_LINT_MARKERS:-}" ] && markers="$markers|$E2E_SPEC_LINT_MARKERS"
  grep -Eq -- "$markers" "$file" 2>/dev/null || return 0

  local findings
  findings=$(awk "$lint_awk" "$file" 2>/dev/null) || return 0
  [ -n "$findings" ] || return 0

  # Text written by this tool call: whole content for Write, new_string(s) for Edit/MultiEdit.
  local all_touched=1 newtext=""
  if [ "$tool" != "Write" ]; then
    newtext=$(printf '%s' "$input" | jq -r '[.tool_input.new_string?, (.tool_input.edits[]?.new_string?)] | map(select(type == "string")) | join("\n")' 2>/dev/null) || newtext=""
    [ -n "$newtext" ] && all_touched=0
  fi

  local classified="" nsup=0 rule line text sev t nl tab
  nl=$'\n'
  tab=$'\t'
  while IFS="$tab" read -r rule line text; do
    [ -n "$rule" ] || continue
    if [ "$rule" = "suppressed" ]; then nsup="$line"; continue; fi
    case "$rule" in
      wait-for-timeout|sleep-wait|non-web-first-assertion|focused-test|page-pause) sev=crit ;;
      *) sev=warn ;;
    esac
    if [ "$sev" = crit ] && [ "$all_touched" = 0 ]; then
      t=$(trim "$text")
      if [ "${#t}" -ge 8 ] && ! printf '%s\n' "$newtext" | grep -qF -- "$t"; then
        sev=pre
      fi
    fi
    classified="$classified$sev$tab$rule$tab$line$nl"
  done <<EOF
$findings
EOF
  [ -n "$classified" ] || return 0

  local grouped
  grouped=$(printf '%s' "$classified" | awk "$group_awk")

  local warn_only=0
  [ "${E2E_SPEC_LINT_WARN_ONLY:-0}" = "1" ] && warn_only=1

  local crit_txt="" warn_txt="" pre_txt="" g_sev g_rule g_lines label
  while IFS="$tab" read -r g_sev g_rule g_lines; do
    [ -n "$g_sev" ] || continue
    label=$(rule_label "$g_rule")
    case "$g_sev" in
      crit) crit_txt="$crit_txt- $label at line(s) $g_lines: $(rule_hint "$g_rule")
" ;;
      warn) warn_txt="$warn_txt- $label at line(s) $g_lines: $(rule_hint "$g_rule")
" ;;
      pre) pre_txt="$pre_txt- $label at line(s) $g_lines
" ;;
    esac
  done <<EOF
$grouped
EOF

  local shown="$file"
  if [ -n "$cwd" ]; then
    case "$file" in "$cwd"/*) shown="${file#"$cwd"/}" ;; esac
  fi

  local msg="e2e-spec-lint: Playwright anti-patterns in $shown."
  if [ -n "$crit_txt" ]; then
    msg="$msg
Critical, written by this edit:
$crit_txt"
  fi
  if [ -n "$warn_txt" ]; then
    msg="$msg
Warnings:
$warn_txt"
  fi
  if [ -n "$pre_txt" ]; then
    msg="$msg
Critical patterns already in the file, outside this edit (not blocking):
$pre_txt"
  fi
  if [ "$nsup" != 0 ]; then
    msg="$msg
$nsup line(s) carry an 'e2e-lint: ok <reason>' exception."
  fi
  if [ -n "$crit_txt$warn_txt" ]; then
    msg="$msg
A deliberate exception takes a trailing comment 'e2e-lint: ok <reason>' on that line (not accepted for .only and page.pause())."
  fi

  if [ -n "$crit_txt" ] && [ "$warn_only" = 0 ]; then
    jq -cn --arg r "$msg" '{decision: "block", reason: $r}'
  elif [ -n "$crit_txt$warn_txt$pre_txt" ]; then
    jq -cn --arg c "$msg" '{hookSpecificOutput: {hookEventName: "PostToolUse", additionalContext: $c}}'
  fi
  return 0
}

if [ "${1:-}" != "--self-test" ]; then
  main 2>/dev/null
  exit 0
fi

# ---------------------------------------------------------------- self-test
self_test() {
  command -v jq >/dev/null 2>&1 || { echo "self-test needs jq"; return 2; }
  local script dir pass=0 fail=0
  script="${BASH_SOURCE[0]}"
  dir=$(mktemp -d "${TMPDIR:-/tmp}/e2e-spec-lint.XXXXXX") || return 2
  case "$dir" in */e2e-spec-lint.*) ;; *) echo "unexpected temp dir"; return 2 ;; esac
  ST_DIR="$dir"
  # Remove only the fixtures this test created, then the empty directories.
  trap 'rm -- "$ST_DIR"/e2e/* "$ST_DIR"/src/* 2>/dev/null; rmdir "$ST_DIR/e2e" "$ST_DIR/src" "$ST_DIR" 2>/dev/null' EXIT

  mkdir -p "$dir/e2e" "$dir/src"
  cat >"$dir/e2e/clean.spec.ts" <<'TS'
import { test, expect } from '@playwright/test';

test('signs in', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Email').fill('qa@example.com');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();
  // a comment that mentions waitForTimeout(500) and test.only( is ignored
  /* block comment: page.pause() and networkidle
     still inside the comment: waitForTimeout(1) */
  const response = await page.request.get('/api/health');
  expect(await response.json()).toEqual({ ok: true });
});
TS
  cat >"$dir/e2e/critical.spec.ts" <<'TS'
import { test, expect } from '@playwright/test';

test.only('slow checkout', async ({ page }) => {
  await page.goto('/cart');
  await page.waitForTimeout(2000);
  await new Promise((r) => setTimeout(r, 500));
  expect(await page.getByTestId('total').textContent()).toBe('10');
  await page.pause();
});
test.describe.only('group', () => {});
TS
  cat >"$dir/e2e/warn.spec.ts" <<'TS'
import { test, expect } from '@playwright/test';

test('legacy', async ({ page }) => {
  await page.goto('http://localhost:3000/login');
  await page.waitForLoadState('networkidle');
  const el = await page.$('#submit');
  await page.getByRole('button').click({ force: true });
  await expect(page).toHaveURL(/dashboard/);
});
TS
  cat >"$dir/e2e/suppressed.spec.ts" <<'TS'
import { test } from '@playwright/test';

test('debounce', async ({ page }) => {
  await page.waitForTimeout(300); // e2e-lint: ok debounce window under test
  await page.waitForTimeout(300); // e2e-lint: ok
});
TS
  cat >"$dir/e2e/legacy.spec.ts" <<'TS'
import { test, expect } from '@playwright/test';

test('old flow', async ({ page }) => {
  await page.goto('/old');
  await page.waitForTimeout(1000);
  await expect(page.getByText('Old')).toBeVisible();
});
TS
  cat >"$dir/src/math.test.ts" <<'TS'
import { describe, it, expect } from 'vitest';

describe('sum', () => {
  it.only('waits', async () => {
    await new Promise((r) => setTimeout(r, 10));
    expect(1 + 1).toBe(2);
  });
});
TS
  cat >"$dir/e2e/fixtures-user.spec.ts" <<'TS'
import { test, expect } from './fixtures';

test('uses fixture', async ({ page }) => {
  await page.waitForTimeout(100);
});
TS
  printf '# Notes\nawait page.waitForTimeout(1)\n' >"$dir/e2e/README.md"

  write_input() { # file
    jq -cn --arg f "$1" --rawfile c "$1" --arg cwd "$dir" \
      '{hook_event_name: "PostToolUse", tool_name: "Write", cwd: $cwd, tool_input: {file_path: $f, content: $c}, tool_response: {filePath: $f, type: "create"}}'
  }
  edit_input() { # file old new
    jq -cn --arg f "$1" --arg o "$2" --arg n "$3" --arg cwd "$dir" \
      '{hook_event_name: "PostToolUse", tool_name: "Edit", cwd: $cwd, tool_input: {file_path: $f, old_string: $o, new_string: $n}, tool_response: {filePath: $f}}'
  }
  check() { # name expect(block|context|none) needle input [env...]
    local name="$1" want="$2" needle="$3" in="$4" out code kind
    shift 4
    out=$(printf '%s' "$in" | env "$@" "$BASH" "$script" 2>/dev/null)
    code=$?
    if [ -z "$out" ]; then kind=none
    elif printf '%s' "$out" | jq -e '.decision == "block"' >/dev/null 2>&1; then kind=block
    elif printf '%s' "$out" | jq -e '.hookSpecificOutput.additionalContext' >/dev/null 2>&1; then kind=context
    else kind="invalid-json"; fi
    if [ "$code" = 0 ] && [ "$kind" = "$want" ] && { [ -z "$needle" ] || printf '%s' "$out" | grep -qF -- "$needle"; }; then
      pass=$((pass + 1)); echo "PASS $name"
    else
      fail=$((fail + 1)); echo "FAIL $name (exit $code, got $kind, wanted $want '$needle')"; printf '%s\n' "$out" | head -c 600; echo
    fi
  }

  check "clean spec passes silently" none "" "$(write_input "$dir/e2e/clean.spec.ts")"
  check "waitForTimeout blocks" block "page.waitForTimeout() at line(s) 5" "$(write_input "$dir/e2e/critical.spec.ts")"
  check "setTimeout sleep blocks" block "setTimeout/sleep wait at line(s) 6" "$(write_input "$dir/e2e/critical.spec.ts")"
  check "one-shot assertion blocks" block "one-shot assertion at line(s) 7" "$(write_input "$dir/e2e/critical.spec.ts")"
  check "test.only and describe.only block" block ".only at line(s) 3, 10" "$(write_input "$dir/e2e/critical.spec.ts")"
  check "page.pause blocks" block "page.pause() at line(s) 8" "$(write_input "$dir/e2e/critical.spec.ts")"
  check "warnings go to context" context "networkidle wait at line(s) 5" "$(write_input "$dir/e2e/warn.spec.ts")"
  check "hard-coded URL warning" context "hard-coded local URL at line(s) 4" "$(write_input "$dir/e2e/warn.spec.ts")"
  check "page.\$ warning" context "\$eval at line(s) 6" "$(write_input "$dir/e2e/warn.spec.ts")"
  check "force warning" context "force: true at line(s) 7" "$(write_input "$dir/e2e/warn.spec.ts")"
  check "exception with reason suppresses, bare marker does not" block "page.waitForTimeout() at line(s) 5" "$(write_input "$dir/e2e/suppressed.spec.ts")"
  check "suppressed count reported" block "1 line(s) carry" "$(write_input "$dir/e2e/suppressed.spec.ts")"
  check "unit test file ignored" none "" "$(write_input "$dir/src/math.test.ts")"
  check "re-exported fixture ignored by default" none "" "$(write_input "$dir/e2e/fixtures-user.spec.ts")"
  check "extra marker opts the fixture spec in" block "page.waitForTimeout()" "$(write_input "$dir/e2e/fixtures-user.spec.ts")" "E2E_SPEC_LINT_MARKERS=from '\\./fixtures'"
  check "non-spec path ignored" none "" "$(write_input "$dir/e2e/README.md")"
  check "edit outside old wait does not block" context "outside this edit" \
    "$(edit_input "$dir/e2e/legacy.spec.ts" "await page.goto('/old');" "await page.goto('/old');")"
  check "edit that adds the wait blocks" block "Critical, written by this edit" \
    "$(edit_input "$dir/e2e/legacy.spec.ts" "x" "  await page.waitForTimeout(1000);")"
  check "warn-only mode never blocks" context "Critical, written by this edit" "$(write_input "$dir/e2e/critical.spec.ts")" E2E_SPEC_LINT_WARN_ONLY=1
  check "off switch" none "" "$(write_input "$dir/e2e/critical.spec.ts")" E2E_SPEC_LINT_OFF=1
  check "invalid JSON fails open" none "" "not json"
  check "missing file fails open" none "" "$(jq -cn '{hook_event_name: "PostToolUse", tool_name: "Write", tool_input: {file_path: "/nonexistent/x.spec.ts"}}')"
  check "PreToolUse event ignored" none "" "$(write_input "$dir/e2e/critical.spec.ts" | jq -c '.hook_event_name = "PreToolUse"')"
  check "no jq on PATH fails open" none "" "$(write_input "$dir/e2e/critical.spec.ts")" PATH=/nonexistent

  echo "$pass passed, $fail failed"
  [ "$fail" = 0 ]
}

self_test
exit $?
