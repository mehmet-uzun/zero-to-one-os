#!/usr/bin/env python3
"""test-weakening-guard: PostToolUse hook that flags edits which weaken a test instead of fixing code.

Runs after Edit, Write and MultiEdit. If the edited path looks like a test file (test, tests, spec,
__tests__, e2e directories; .test., .spec., _test., _spec., test_ names; *Test.java and similar), the
change is compared against the previous content and these patterns are reported:
  skip      newly added skip / only / todo / xfail / ignore / disabled markers (JS, Python, Go, Rust,
            JVM, .NET, Ruby, PHP, Swift, Elixir, Dart)
  assert    fewer assertions than before, assertions commented out, tautologies (expect(true), assert True),
            an assertion rewritten to a weaker matcher or to a different expected value
  timeout   a raised or newly added timeout
  retry     newly added retries or reruns
  sleep     newly added sleep or fixed delay

Previous content: Edit and MultiEdit use old_string against new_string; Write uses tool_response.originalFile
when present, else `git show HEAD:<path>` (read-only), else none (new file, only skip markers are checked).

Exemption (documents a legitimate change): a comment on the same line or the line above with
  keep reason="<why>"      or      pending <ID>   (ID like RULE-012, ABC-7 or #123)
Fragment-level findings (assertion count drop) are exempt when any added line carries a marker.
The agent can write the marker, so it is a prompt for justification, not a lock: the report asks the
agent to tell the user the reason.

Mode: MASTER_TEST_GUARD=off|warn|block (default warn). warn adds additionalContext; block also returns
decision "block" with the reason (the edit already happened; Claude must address the feedback).
MASTER_TEST_GUARD_IGNORE=comma separated globs to skip. Never writes files, no network.

Modes of use
  (no arguments)         hook mode, reads PostToolUse JSON from stdin. Always exits 0 (fail-open).
  check NEW [--old OLD]  analyse a file (optionally against an old version); exit 1 if findings.
  --self-test            run built-in unit tests.
"""
import fnmatch
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter

MAX_BYTES = 2_000_000
BUDGET_S = 0.4
MAX_FINDINGS = 10

TEST_DIRS = {"test", "tests", "spec", "specs", "__tests__", "e2e", "__test__"}
TEST_NAME = re.compile(
    r"(\.(test|spec)\.[^/]+$)|(_(test|spec)\.[^/]+$)|(^test_[^/]*$)|(Tests?\.(java|kt|cs|swift|scala|php)$)|(Spec\.(rb|scala|kt|js|ts)$)|(_test\.exs?$)",
    re.I,
)
CODE_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".py", ".go", ".rs", ".java", ".kt", ".cs",
            ".rb", ".php", ".swift", ".ex", ".exs", ".dart", ".scala", ".c", ".cc", ".cpp", ".sh", ".bats"}
SKIP_DIRS = {"node_modules", "vendor", ".venv", "venv", "dist", "build", "__pycache__", ".git", "target"}

SKIP_RE = re.compile(
    r"\b(?:it|test|describe|context|suite|scenario)\.(?:skip|only|todo|failing|fixme)\b"
    r"|\b(?:xit|xdescribe|xtest|fit|fdescribe|ftest)\s*\("
    r"|\btest\.(?:fixme|fail)\s*\("
    r"|@pytest\.mark\.(?:skip|skipif|xfail)\b|\bpytest\.(?:skip|xfail)\s*\(|@unittest\.(?:skip|skipIf|skipUnless|expectedFailure)\b"
    r"|\bself\.skipTest\s*\("
    r"|\bt\.Skip(?:Now|f)?\s*\("
    r"|#\[ignore\b"
    r"|@(?:Disabled|Ignore|DisabledIf\w*|DisabledOn\w*)\b"
    r"|\[(?:Ignore|Fact\(\s*Skip|Theory\(\s*Skip)\b|\bSkip\s*=\s*\""
    r"|^\s*(?:xit|skip|pending|xcontext|xspecify)\b(?:\s|\(|$)"
    r"|\bmarkTest(?:Skipped|Incomplete)\s*\(|\bXCTSkip\w*\s*\("
    r"|@tag\s+:skip\b|\bskip\s*:\s*(?:true|\")"
    r"|\bpending\s*\(\s*[\"']"
)
ASSERT_RE = re.compile(
    r"\bexpect\s*\(|\bassert\w*\s*[\(\.\s]|\bassert_\w+|\bshould(?:\.|\()|\.should\b|\bt\.(?:Error|Errorf|Fatal|Fatalf|Fail|FailNow)\s*\("
    r"|\brequire\.\w+\s*\(|\bassert!|\bassert_eq!|\bassert_ne!|\bXCTAssert\w*\s*\(|\bAssert\.\w+\s*\(|\bself\.assert\w+\s*\("
    r"|\bpytest\.raises\b|\bcheck\s*\(\s*\w|\bverify\s*\(|\brefute\w*\s*[\(\s]|\bmust\.\w+\("
)
COMMENT_START = re.compile(r"^\s*(?://|#|--|/\*|\*|;)")
TAUTOLOGY_RE = re.compile(
    r"\bexpect\s*\(\s*(?:true|1|\"[^\"]*\"|'[^']*')\s*\)\s*\.(?:toBe|toEqual|toStrictEqual)\s*\(\s*(?:true|1)\s*\)"
    r"|\bassert\s+(?:True|1)\s*(?:#.*)?$|\bassert\s*\(\s*(?:true|True|1)\s*\)|\bassert(?:True|Equal)\s*\(\s*(?:True|true|1)\s*(?:,\s*(?:True|true|1)\s*)?\)"
    r"|\bassert!\s*\(\s*true\s*\)|\bexpect\s*\(\s*\)\s*\.\s*(?:pass|toBeTruthy)\b",
    re.I,
)
STRONG_MATCH = re.compile(r"\.(?:toBe|toEqual|toStrictEqual|toMatchObject|toHaveLength|toHaveBeenCalledWith|toBeCloseTo)\s*\(|\bassert(?:Equal|Equals|Same|Is|DeepEqual|Equal_)\w*\s*\(|\bassert_eq!|\bassertEquals\s*\(|\bassert\s+\S+\s*==")
WEAK_MATCH = re.compile(r"\.(?:toBeTruthy|toBeDefined|toBeFalsy|toBeUndefined|toBeInstanceOf|toBeGreaterThan(?:OrEqual)?|toBeLessThan(?:OrEqual)?|toMatchSnapshot|toContain|not\.toBeNull|not\.toBeUndefined|not\.toThrow)\s*\(|\bassert(?:True|False|IsNotNone|NotNull|NotNone)\s*\(|\bassert\s+(?:\w+|not\s+\w+)\s*$|\bassert\s+\w+\s+is\s+not\s+None\b|\bassert\s+len\(")
TIMEOUT_RE = re.compile(
    r"(?i)(?:\btimeout(?:_?ms|_?s|_?sec\w*)?\b|\btestTimeout\b|setTimeout|setDefaultTimeout|\bdeadline\b|--timeout|mark\.timeout|@Timeout|\bwait_?for\w*)\s*[\(:=,]?\s*[\"']?(\d+(?:_\d+)*)"
)
JEST_ARG_TIMEOUT = re.compile(r",\s*(\d{4,}(?:_\d+)*)\s*\)\s*;?\s*(?://.*)?$")
RETRY_RE = re.compile(r"(?i)\bretryTimes\s*\(|\bretries\s*[:=]\s*[1-9]|\bretry\s*[:=]\s*(?:[1-9]|true)|--reruns\b|@flaky\b|\bflaky\s*\(|@pytest\.mark\.flaky|\bretry\s*\(|@Retry\b|\bRepeatedTest\b|@RetryingTest|\.retries\s*\(|jest\.retry")
SLEEP_RE = re.compile(r"\b(?:time\.sleep|sleep|Thread\.sleep|usleep|waitForTimeout|delay|wait_for_timeout|await\s+new\s+Promise\s*\(\s*\w+\s*=>\s*setTimeout|time\.Sleep|TimeUnit\.\w+\.sleep)\s*\(")
MARKER_RE = re.compile(r"""keep\s+reason\s*=\s*["'][^"']{3,}["']|\bpending\s+(?:#\d+|[A-Z][A-Z0-9]*-[A-Z0-9]+)""", re.I)
MARKER_STRICT = re.compile(r"""(?i:keep\s+reason\s*=\s*["'][^"']{3,}["'])|\bpending\s+(?:#\d+|[A-Z][A-Z0-9]*-[A-Z0-9]+)""")


def is_test_path(path):
    p = path.replace("\\", "/")
    parts = p.split("/")
    if any(x in SKIP_DIRS for x in parts):
        return False
    ext = os.path.splitext(p)[1].lower()
    if ext not in CODE_EXT:
        return False
    base = parts[-1]
    if TEST_NAME.search(base):
        return True
    return any(x in TEST_DIRS for x in parts[:-1])


def _int(s):
    try:
        return int(s.replace("_", ""))
    except ValueError:
        return 0


def _max_timeout(lines):
    best = None
    for ln in lines:
        if COMMENT_START.match(ln):
            continue
        for m in TIMEOUT_RE.finditer(ln):
            v = _int(m.group(1))
            best = v if best is None else max(best, v)
        m = JEST_ARG_TIMEOUT.search(ln)
        if m:
            v = _int(m.group(1))
            best = v if best is None else max(best, v)
    return best


def _count(rx, lines, skip_comments=True):
    n = 0
    for ln in lines:
        if skip_comments and COMMENT_START.match(ln):
            continue
        if rx.search(ln):
            n += 1
    return n


def _exempt(new_lines, idx):
    if MARKER_STRICT.search(new_lines[idx]):
        return True
    return idx > 0 and bool(MARKER_STRICT.search(new_lines[idx - 1]))


def analyse(old_text, new_text):
    """Return a list of (kind, line_no or 0, description)."""
    new_lines = new_text.splitlines()
    old_lines = old_text.splitlines() if old_text is not None else []
    old_norm = Counter(l.strip() for l in old_lines)
    seen = Counter()
    added = []  # (idx, line) lines present in new but not in old (multiset)
    for i, l in enumerate(new_lines):
        s = l.strip()
        if not s:
            continue
        seen[s] += 1
        if seen[s] > old_norm.get(s, 0):
            added.append((i, l))
    new_norm = Counter(l.strip() for l in new_lines)
    removed = []
    seen = Counter()
    for l in old_lines:
        s = l.strip()
        if not s:
            continue
        seen[s] += 1
        if seen[s] > new_norm.get(s, 0):
            removed.append(l)
    findings = []
    added_text = [l for _, l in added]
    fragment_marker = any(MARKER_STRICT.search(l) for l in added_text)

    # skip / only / todo markers
    for i, l in added:
        if COMMENT_START.match(l) and not re.search(r"(?:^\s*(?://|#)\s*)(?:@Disabled|@pytest\.mark\.skip)", l):
            continue
        if SKIP_RE.search(l) and not _exempt(new_lines, i):
            findings.append(("skip", i + 1, "disabled or focused test marker added: " + l.strip()[:100]))

    # commented-out assertions, tautologies
    for i, l in added:
        if COMMENT_START.match(l) and ASSERT_RE.search(l) and not _exempt(new_lines, i):
            findings.append(("assert", i + 1, "assertion commented out: " + l.strip()[:100]))
        elif TAUTOLOGY_RE.search(l) and not _exempt(new_lines, i):
            findings.append(("assert", i + 1, "tautological assertion added: " + l.strip()[:100]))

    # assertion count drop (fragment level)
    if old_text is not None and not fragment_marker:
        before = _count(ASSERT_RE, old_lines)
        after = _count(ASSERT_RE, new_lines)
        if after < before:
            findings.append(("assert", 0, "assertion count dropped from %d to %d" % (before, after)))

    # assertion weakened or expected value rewritten (paired removed / added assertion lines)
    rem_asserts = [l for l in removed if ASSERT_RE.search(l) and not COMMENT_START.match(l)]
    add_asserts = [(i, l) for i, l in added if ASSERT_RE.search(l) and not COMMENT_START.match(l)]
    for (i, al) in add_asserts:
        if _exempt(new_lines, i) or fragment_marker:
            continue
        for rl in rem_asserts:
            if STRONG_MATCH.search(rl) and WEAK_MATCH.search(al) and not STRONG_MATCH.search(al):
                findings.append(("assert", i + 1, "assertion weakened (%s -> %s)" % (rl.strip()[:50], al.strip()[:50])))
                rem_asserts.remove(rl)
                break
        else:
            for rl in rem_asserts:
                a = re.sub(r"\(.*", "", al.strip())
                b = re.sub(r"\(.*", "", rl.strip())
                if a == b and STRONG_MATCH.search(al):
                    findings.append(("assert", i + 1, "expected value changed (%s -> %s); confirm the new value comes from the spec, not from the current output" % (rl.strip()[:50], al.strip()[:50])))
                    rem_asserts.remove(rl)
                    break

    # timeout raised or added
    old_t = _max_timeout(removed)
    new_t = _max_timeout(added_text)
    if new_t is not None and (old_t is None or new_t > old_t) and old_text is not None:
        idx = next((i for i, l in added if _max_timeout([l]) is not None), None)
        if idx is None or not _exempt(new_lines, idx):
            what = "raised from %s to %s" % (old_t, new_t) if old_t is not None else "added (%s)" % new_t
            findings.append(("timeout", (idx + 1) if idx is not None else 0, "timeout " + what))

    # retries, sleeps
    for kind, rx, label in (("retry", RETRY_RE, "retry or rerun added"), ("sleep", SLEEP_RE, "fixed sleep or delay added")):
        a = [(i, l) for i, l in added if rx.search(l) and not COMMENT_START.match(l)]
        r = _count(rx, removed)
        if len(a) > r:
            i, l = a[0]
            if not _exempt(new_lines, i):
                findings.append((kind, i + 1, label + ": " + l.strip()[:100]))
    return findings[:MAX_FINDINGS]


def _git_old(path, cwd):
    try:
        top = subprocess.run(["git", "-C", os.path.dirname(path) or ".", "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=0.15).stdout.strip()
        if not top:
            return None
        rel = os.path.relpath(path, top)
        r = subprocess.run(["git", "-C", top, "show", "HEAD:" + rel], capture_output=True, text=True, timeout=0.15)
        return r.stdout if r.returncode == 0 else None
    except Exception:
        return None


def collect_pair(data):
    tool = data.get("tool_name")
    ti = data.get("tool_input") or {}
    path = ti.get("file_path") or ""
    if tool == "Edit":
        return path, ti.get("old_string") or "", ti.get("new_string") or ""
    if tool == "MultiEdit":
        eds = ti.get("edits") or []
        return path, "\n".join(e.get("old_string") or "" for e in eds), "\n".join(e.get("new_string") or "" for e in eds)
    if tool == "Write":
        new = ti.get("content") or ""
        tr = data.get("tool_response") or {}
        old = tr.get("originalFile") if isinstance(tr, dict) else None
        if not isinstance(old, str):
            old = _git_old(path, data.get("cwd") or "")
        return path, old, new
    return path, None, None


def build_message(path, findings):
    lines = ["Test weakening check for %s:" % os.path.basename(path)]
    for kind, ln, desc in findings:
        lines.append("- [%s]%s %s" % (kind, (" L%d" % ln) if ln else "", desc))
    lines.append("A disabled or loosened test hides risk instead of removing it. Fix the code under test, not the test. "
                 "If the change is intentional (for example a not-yet-implemented behaviour or a restored lane budget), "
                 "tell the user the reason and annotate the line with `keep reason=\"...\"` or `pending <ID>`.")
    return "\n".join(lines)


def hook_main():
    t0 = time.monotonic()
    mode = os.environ.get("MASTER_TEST_GUARD", "warn").strip().lower()
    if mode == "off":
        return
    try:
        raw = sys.stdin.read(4_000_000)
        data = json.loads(raw)
    except Exception:
        return
    if data.get("hook_event_name") not in (None, "PostToolUse") or data.get("tool_name") not in ("Edit", "Write", "MultiEdit"):
        return
    path, old, new = collect_pair(data)
    if not path or not is_test_path(path) or new is None:
        return
    ign = [g.strip() for g in os.environ.get("MASTER_TEST_GUARD_IGNORE", "").split(",") if g.strip()]
    if any(fnmatch.fnmatch(path, g) for g in ign):
        return
    if len(new) > MAX_BYTES or (old and len(old) > MAX_BYTES):
        return
    if time.monotonic() - t0 > BUDGET_S:
        return
    findings = analyse(old, new)
    if not findings:
        return
    msg = build_message(path, findings)
    out = {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}
    if mode == "block":
        out["decision"] = "block"
        out["reason"] = msg
    sys.stdout.write(json.dumps(out))


def check_main(argv):
    new_p = argv[0]
    old_p = argv[argv.index("--old") + 1] if "--old" in argv else None
    new = open(new_p, encoding="utf-8", errors="replace").read()
    old = open(old_p, encoding="utf-8", errors="replace").read() if old_p else _git_old(os.path.abspath(new_p), "")
    f = analyse(old, new)
    for kind, ln, desc in f:
        print("%s:%s [%s] %s" % (new_p, ln or "-", kind, desc))
    return 1 if f else 0


def self_test():
    import unittest

    class T(unittest.TestCase):
        def kinds(self, o, n):
            return {k for k, _, _ in analyse(o, n)}

        def test_paths(self):
            self.assertTrue(is_test_path("/r/src/__tests__/a.ts"))
            self.assertTrue(is_test_path("/r/a.test.js"))
            self.assertTrue(is_test_path("/r/test_a.py"))
            self.assertFalse(is_test_path("/r/src/a.py"))
            self.assertFalse(is_test_path("/r/node_modules/x/a.test.js"))

        def test_skip(self):
            self.assertIn("skip", self.kinds("it('a', () => {})", "it.skip('a', () => {})"))
            self.assertIn("skip", self.kinds("def test_a():\n    assert 1==1", "@pytest.mark.skip\ndef test_a():\n    assert 1==1"))
            self.assertNotIn("skip", self.kinds("x", "it.skip('a')  // keep reason=\"flaky on win, tracked\""))
            self.assertNotIn("skip", self.kinds("x", "// pending RULE-012\nit.todo('a')"))

        def test_unchanged_skip_ok(self):
            self.assertEqual(analyse("it.skip('a')\nx", "it.skip('a')\ny"), [])

        def test_assert_drop(self):
            self.assertIn("assert", self.kinds("expect(a).toBe(1)\nexpect(b).toBe(2)", "expect(a).toBe(1)"))
            self.assertIn("assert", self.kinds("expect(a).toBe(1)", "// expect(a).toBe(1)"))
            self.assertIn("assert", self.kinds("expect(a).toBe(1)", "expect(a).toBeTruthy()"))
            self.assertIn("assert", self.kinds("expect(a).toBe(1)", "expect(true).toBe(true)"))

        def test_expected_changed(self):
            self.assertIn("assert", self.kinds("expect(f()).toBe(1)", "expect(f()).toBe(2)"))

        def test_timeout_retry_sleep(self):
            self.assertIn("timeout", self.kinds("jest.setTimeout(5000)", "jest.setTimeout(30000)"))
            self.assertNotIn("timeout", self.kinds("jest.setTimeout(30000)", "jest.setTimeout(5000)"))
            self.assertIn("retry", self.kinds("a", "jest.retryTimes(3)"))
            self.assertIn("sleep", self.kinds("a", "time.sleep(2)"))

        def test_clean_edit(self):
            self.assertEqual(analyse("expect(a).toBe(1)", "expect(a).toBe(1)\nexpect(b).toBe(2)"), [])

    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(T))
    return 0 if r.wasSuccessful() else 1


def main():
    a = sys.argv[1:]
    if a and a[0] == "--self-test":
        sys.exit(self_test())
    if a and a[0] == "check" and len(a) > 1:
        sys.exit(check_main(a[1:]))
    try:
        hook_main()
    except Exception:
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
