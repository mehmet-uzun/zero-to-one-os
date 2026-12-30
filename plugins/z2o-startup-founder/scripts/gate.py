#!/usr/bin/env python3
"""z2o-startup-founder gate script: criteria derivation, deterministic checks, gate package draft, gate md render.

ARCHITECTURE 2.3 (gate schema, kontrol types), 5.5 (CLI), 6.2 (phase loop), 6.3 (criteria[] and criteria_source),
6.5 (artifact sha256). Stdlib only, Python 3.9. YAML is never parsed: the JSON twins in the app's pinned spec copy
(<app>/.appbuilder/gates/<K>.json) are read. PATH is always an app's state.json; the app folder is its parent.

Contract with state.py (P4) and the entry skill:
  derive  writes state.criteria_source.<K> = {file: ".appbuilder/gates/<K>.json", sha256: "sha256:<hex of that file>",
          derived_by: "gate.py", date} and replaces every state.criteria[] entry of gate K with the gate's criteria
          (passes and evidence kept only when the gate file sha256 did not change since the previous derive).
  criteria_hash(state, K) returns state.criteria_source.<K>.sha256: the value state.py record-gate compares with
          gates.<K>.criteria_hash (exit 4 when it differs).
  check   evaluates only criteria that carry a `kontrol` object (tip deterministik); `sorgu` text is never
          interpreted. Other criteria are left to appb-gate-reviewer (ayri_baglam) and the human.
  Exit 4 (hash mismatch) when the gate file changed after derive, when a derived criterion's text, type or
          kontrol no longer equals the gate file, or when K was never derived.

kontrol types (gate yaml `kontrol.tur`), all deterministic:
  state_fields_set {alanlar: [dotted state keys]}       every field present and not null, "" or []
  state_equals     {alan, deger}                         state field equals deger (type-strict)
  file_exists      {yol}                                 app-relative path; {date} and {packet} match any value,
                                                         {week} and {month} the current period
  glob_count_min   {glob, min}                           at least min files match the app-relative glob
  no_placeholder   {yol}                                 file exists and holds no template placeholder (below)
  md_table_rows    {yol, basliklar?: [...], min?: 1,     a markdown table whose header holds every basliklar
                    anahtar?, sonuc?, beklenen?: {}}     cell has at least min data rows; a row holding a template
                                                         placeholder is not counted. With beklenen, every key must
                                                         match (substring, case-insensitive) the anahtar cell of a
                                                         counted row whose sonuc cell equals the value (stripped,
                                                         case-insensitive)
  sha_match        {kapi?: K}                            every gates.<kapi>.artifacts[] file still has its
                                                         recorded sha256 (default kapi: the criterion's gate)
  schema_valid     {yol?: "state.json", sema?: ".appbuilder/state.schema.json"}
  budget_caps_set  {}                                    budget.tooling.monthly_usd, legal_registration.one_time_usd,
                                                         ad_spend.monthly_cap_usd, ad_spend.weekly_limit_usd not
                                                         null (0 is valid) and budget.caps_approved {by, date, packet}

Template placeholder (no_placeholder): a square-bracketed span `[...]` with at least one non-space character that is
not a markdown link or reference (`[x](...)`, `[x][y]`, `[x]: ...`), not a task box (`[ ]`, `[x]`, `[X]`), not a
footnote (`[^1]`) and not inside a fenced code block or inline code. Templates mark every field the author must fill
this way, for example `[one-sentence value proposition]`.

Criterion applicability (written as `applicable` by derive): the app's dal set ({product.type}, plus C and B when
product.hybrid) meets the criterion's `dal`, state.mode is in `mod`, and `kosul` is not false. kosul grammar:
clauses joined by " ve " (all) and " veya " (any, binds looser); a clause is `field = v`, `field != v` or `field ~ v`
(list contains or substring) on a dotted state key, or `<app-relative file>#<key>=<value>` (a `key: value` or
`key = value` line in that file; missing file: false, missing key: unknown). Unknown clauses count as true and the
criterion gets a note, so the reviewer and the human see it.

CLI:
  derive PATH K [--date YYYY-MM-DD] [--json]
  check PATH K [--date YYYY-MM-DD] [--json]
  package PATH K [--date YYYY-MM-DD] [--out REL] [--stdout] [--force] [--json]
  render K [--dir D] [--write]           gate json -> md on stdout (or into <dir>/gates/K.md with --write)
  render --check [--dir D]               every gates/K*.md equals the rendered json
Default --dir: <plugin_root>/project-template/.appbuilder.
Exit codes: 0 no FAIL (render: done), 1 at least one FAIL (package still writes its draft), 2 usage, 4 hash mismatch,
7 render not current.
"""
import argparse, copy, datetime, glob as globmod, hashlib, importlib.util, json, os, re, sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PLUGIN_ROOT = SCRIPTS.parent
DEFAULT_SPEC = PLUGIN_ROOT / "project-template" / ".appbuilder"
PLUGIN_TEMPLATES = PLUGIN_ROOT / "project-template" / "templates"
SNAPSHOT = ".appbuilder"
GATE_IDS = ["K0", "K1A", "K1B", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "K9", "K9P"]
KONTROL_TYPES = ["state_fields_set", "state_equals", "file_exists", "glob_count_min", "no_placeholder",
                 "md_table_rows", "sha_match", "schema_valid", "budget_caps_set"]
ASSESSMENTS = ["PASS", "CONCERNS", "NOT_ASSESSED", "FAIL"]
CRITERION_FIELDS = ["olcut", "tip", "karar_veren", "ajan", "kontrol", "dal", "mod", "kosul", "olcum", "on_kosul"]
_MODS = {}


class UsageError(Exception):
    pass


class HashMismatch(Exception):
    pass


def _mod(name):
    """Sibling script loaded by path (never imported by name)."""
    if name not in _MODS:
        spec = importlib.util.spec_from_file_location("appb_%s" % name, str(SCRIPTS / ("%s.py" % name)))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _MODS[name] = m
    return _MODS[name]


# ---- small helpers ------------------------------------------------------------------------------------------
def sha256_bytes(b):
    return "sha256:" + hashlib.sha256(b).hexdigest()


def sha256_file(p):
    return sha256_bytes(Path(p).read_bytes())


def today(arg=None):
    if arg:
        try:
            return datetime.datetime.strptime(arg, "%Y-%m-%d").date()
        except ValueError:
            raise UsageError("--date must be YYYY-MM-DD: %s" % arg)
    return datetime.date.today()


def read_state(path):
    p = Path(path)
    if not p.is_file():
        raise UsageError("state file not found: %s" % p)
    try:
        st = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise UsageError("state file is not valid JSON: %s (%s)" % (p, e))
    if not isinstance(st, dict):
        raise UsageError("state file top level must be an object: %s" % p)
    return st


def write_state(path, st):
    """Atomic write; same JSON form as the rest of the plugin (indent 2, UTF-8, trailing newline)."""
    p = Path(path)
    tmp = p.with_name(".%s.tmp-%d" % (p.name, os.getpid()))
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(p))


def dig(d, key):
    """(found, value) for a dotted key."""
    cur = d
    for part in key.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False, None
    return True, cur


def is_set(v):
    return not (v is None or v == "" or v == [] or v == {})


def gate_file(app, k):
    return Path(app) / SNAPSHOT / "gates" / ("%s.json" % k)


def load_gate_obj(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data.pop("_source_sha256", None)
    return data


def check_gate_id(k):
    if k not in GATE_IDS:
        raise UsageError("unknown gate: %s (one of %s)" % (k, ", ".join(GATE_IDS)))


def period_values(d):
    y, w, _ = d.isocalendar()
    return {"week": "%04d-W%02d" % (y, w), "month": d.strftime("%Y-%m")}


def expand_glob(rel, d):
    """App-relative output path -> glob: {date} and {packet} any value; {week} and {month} the current period."""
    pv = period_values(d)
    return rel.replace("{date}", "*").replace("{packet}", "*").replace("{week}", pv["week"]).replace("{month}", pv["month"])


def app_glob(app, rel, d):
    pat = expand_glob(rel, d)
    return sorted(Path(p) for p in globmod.glob(str(Path(app) / pat)) if Path(p).is_file())


# ---- placeholders and markdown tables -------------------------------------------------------------------------
_BRACKET = re.compile(r"\[([^\[\]\n]*)\]")


def _strip_code(text):
    out, fence = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```") or line.lstrip().startswith("~~~"):
            fence = not fence
            out.append("")
            continue
        out.append("" if fence else re.sub(r"`[^`]*`", "", line))
    return out


def placeholders(text):
    """[(line_no, '[...]')] template placeholders left in text (definition in the module docstring)."""
    found = []
    for no, line in enumerate(_strip_code(text), 1):
        for m in _BRACKET.finditer(line):
            inner = m.group(1)
            if not inner.strip() or inner in ("x", "X") or inner.startswith("^"):
                continue
            after = line[m.end():m.end() + 1]
            before = line[m.start() - 1:m.start()] if m.start() else ""
            if after in ("(", "[", ":") or before == "]":
                continue
            found.append((no, m.group(0)))
    return found


def _fold(s):
    """Case-insensitive form of a table cell: str.lower turns Turkish "İ" into "i" plus a combining dot."""
    return str(s).strip().lower().replace("i̇", "i")


def md_tables(text):
    """List of (header cells, data rows) for every pipe table outside code blocks."""
    lines = _strip_code(text) if text else []
    tables, i = [], 0
    while i < len(lines):
        ln = lines[i].strip()
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if ln.startswith("|") and re.match(r"^\|?\s*:?-{3,}", nxt):
            head = [c.strip() for c in ln.strip("|").split("|")]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            tables.append((head, rows))
            i = j
        else:
            i += 1
    return tables


# ---- minimal JSON Schema validator (subset used by state.schema.json) -------------------------------------------
def _type_ok(v, t):
    if t == "null":
        return v is None
    if t == "boolean":
        return isinstance(v, bool)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == "string":
        return isinstance(v, str)
    if t == "array":
        return isinstance(v, list)
    if t == "object":
        return isinstance(v, dict)
    return True


def _eq(a, b):
    num = (int, float)
    if isinstance(a, num) and isinstance(b, num) and not isinstance(a, bool) and not isinstance(b, bool):
        return a == b
    return type(a) is type(b) and a == b


def schema_errors(v, s, root=None, path="$"):
    """List of error texts; supports $ref, type, enum, const, required, properties, additionalProperties,
    propertyNames, items, contains, min/maxItems, uniqueItems, pattern, min/maxLength, minimum, maximum,
    oneOf, anyOf, allOf, not, if/then/else."""
    root = s if root is None else root
    errs = []
    if s is True or s == {}:
        return errs
    if s is False:
        return ["%s: not allowed" % path]
    if "$ref" in s:
        ref = s["$ref"]
        if not ref.startswith("#/"):
            return ["%s: unsupported $ref %s" % (path, ref)]
        tgt = root
        for part in ref[2:].split("/"):
            tgt = tgt[part]
        errs += schema_errors(v, tgt, root, path)
    t = s.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(_type_ok(v, x) for x in ts):
            return errs + ["%s: expected %s" % (path, "|".join(ts))]
    if "enum" in s and not any(_eq(v, e) for e in s["enum"]):
        errs.append("%s: %r not in enum" % (path, v))
    if "const" in s and not _eq(v, s["const"]):
        errs.append("%s: must be %r" % (path, s["const"]))
    if isinstance(v, str):
        if "pattern" in s and not re.search(s["pattern"], v):
            errs.append("%s: does not match %s" % (path, s["pattern"]))
        if "minLength" in s and len(v) < s["minLength"]:
            errs.append("%s: shorter than %d" % (path, s["minLength"]))
        if "maxLength" in s and len(v) > s["maxLength"]:
            errs.append("%s: longer than %d" % (path, s["maxLength"]))
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if "minimum" in s and v < s["minimum"]:
            errs.append("%s: below %s" % (path, s["minimum"]))
        if "maximum" in s and v > s["maximum"]:
            errs.append("%s: above %s" % (path, s["maximum"]))
    if isinstance(v, dict):
        for r in s.get("required", []):
            if r not in v:
                errs.append("%s: missing %s" % (path, r))
        props = s.get("properties", {})
        for k, x in v.items():
            if "propertyNames" in s:
                errs += schema_errors(k, s["propertyNames"], root, "%s{%s}" % (path, k))
            if k in props:
                errs += schema_errors(x, props[k], root, "%s.%s" % (path, k))
            elif "additionalProperties" in s:
                ap = s["additionalProperties"]
                if ap is False:
                    errs.append("%s: unknown key %s" % (path, k))
                elif isinstance(ap, dict):
                    errs += schema_errors(x, ap, root, "%s.%s" % (path, k))
    if isinstance(v, list):
        if "minItems" in s and len(v) < s["minItems"]:
            errs.append("%s: fewer than %d items" % (path, s["minItems"]))
        if "maxItems" in s and len(v) > s["maxItems"]:
            errs.append("%s: more than %d items" % (path, s["maxItems"]))
        if s.get("uniqueItems"):
            seen = [json.dumps(x, sort_keys=True) for x in v]
            if len(set(seen)) != len(seen):
                errs.append("%s: items not unique" % path)
        if isinstance(s.get("items"), dict):
            for i, x in enumerate(v):
                errs += schema_errors(x, s["items"], root, "%s[%d]" % (path, i))
        if "contains" in s and not any(not schema_errors(x, s["contains"], root) for x in v):
            errs.append("%s: no item matches contains" % path)
    if "allOf" in s:
        for i, sub in enumerate(s["allOf"]):
            errs += schema_errors(v, sub, root, path)
    if "anyOf" in s and not any(not schema_errors(v, sub, root, path) for sub in s["anyOf"]):
        errs.append("%s: matches no anyOf branch" % path)
    if "oneOf" in s:
        n = sum(1 for sub in s["oneOf"] if not schema_errors(v, sub, root, path))
        if n != 1:
            errs.append("%s: matches %d oneOf branches" % (path, n))
    if "not" in s and not schema_errors(v, s["not"], root, path):
        errs.append("%s: matches a forbidden schema" % path)
    if "if" in s:
        if not schema_errors(v, s["if"], root, path):
            if "then" in s:
                errs += schema_errors(v, s["then"], root, path)
        elif "else" in s:
            errs += schema_errors(v, s["else"], root, path)
    return errs


# ---- applicability (dal, mod, kosul) ----------------------------------------------------------------------------
def app_dals(st):
    p = st.get("product") or {}
    dals = set([p.get("type")]) if p.get("type") else set()
    if p.get("hybrid"):
        dals |= {"C", "B"}
    return dals


def _file_flag(app, clause):
    rel, _, kv = clause.partition("#")
    key, _, val = kv.partition("=")
    p = Path(app) / rel.strip()
    if not p.is_file():
        return False
    rx = re.compile(r"^\s*[-*|]?\s*\**%s\**\s*[:=|]\s*\**([^|*\n]+)" % re.escape(key.strip()), re.I)
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        m = rx.match(line)
        if m:
            return m.group(1).strip().lower() == val.strip().lower()
    return None


def _clause(st, app, c):
    c = c.strip()
    if "#" in c and "=" in c.split("#", 1)[1]:
        return _file_flag(app, c)
    m = re.match(r"^([A-Za-z_][A-Za-z0-9_.]*)\s*(!=|=|~)\s*(.+)$", c)
    if not m:
        return None
    key, op, want = m.group(1), m.group(2), m.group(3).strip()
    found, have = dig(st, key)
    if not found:
        return None
    if isinstance(have, bool):
        have_s = "true" if have else "false"
    else:
        have_s = have
    if op == "~":
        if isinstance(have, list):
            return want in [str(x) for x in have]
        return isinstance(have, str) and want in have
    eq = (str(have_s) == want) if not isinstance(have, list) else (want in [str(x) for x in have])
    return eq if op == "=" else not eq


def eval_kosul(st, app, kosul):
    """True, False or None (unknown). ' veya ' binds looser than ' ve '."""
    if not kosul:
        return True
    any_unknown = False
    for alt in re.split(r"\s+veya\s+", kosul.strip()):
        vals = [_clause(st, app, c) for c in re.split(r"\s+ve\s+", alt)]
        if all(v is True for v in vals):
            return True
        if not any(v is False for v in vals):
            any_unknown = True
    return None if any_unknown else False


def applicability(st, app, crit):
    """(applicable, note)."""
    dals = app_dals(st)
    if dals and not (dals & set(crit.get("dal") or [])):
        return False, "uygulanmaz (dal %s)" % "".join(sorted(dals))
    mode = st.get("mode")
    if mode and crit.get("mod") and mode not in crit["mod"]:
        return False, "uygulanmaz (mode = %s)" % mode
    k = eval_kosul(st, app, crit.get("kosul"))
    if k is False:
        return False, "uygulanmaz (koşul: %s)" % crit["kosul"]
    if k is None:
        return True, "koşul elle doğrulanır: %s" % crit["kosul"]
    return True, None


# ---- derive ---------------------------------------------------------------------------------------------------
def criteria_hash(st, k):
    return ((st.get("criteria_source") or {}).get(k) or {}).get("sha256")


def derive(state_path, k, d=None):
    check_gate_id(k)
    d = d or datetime.date.today()
    app = Path(state_path).resolve().parent
    st = read_state(state_path)
    gf = gate_file(app, k)
    if not gf.is_file():
        raise UsageError("gate file not found: %s" % gf)
    sha = sha256_file(gf)
    gate = load_gate_obj(gf)
    prev_sha = criteria_hash(st, k)
    keep = {}
    if prev_sha == sha:
        keep = {c["id"]: c for c in st.get("criteria", []) if c.get("gate") == k}
    out = []
    for c in gate.get("olcutler", []):
        appl, note = applicability(st, app, c)
        e = {"id": c["id"], "gate": k, "dal": list(c.get("dal") or []), "mod": list(c.get("mod") or []),
             "kosul": c.get("kosul"), "olcut": c["olcut"], "tip": c["tip"], "karar_veren": c.get("karar_veren"),
             "ajan": c.get("ajan"), "kontrol": copy.deepcopy(c.get("kontrol")), "olcum": copy.deepcopy(c["olcum"]),
             "on_kosul": list(c.get("on_kosul") or []), "applicable": appl, "passes": None, "evidence": None}
        old = keep.get(c["id"])
        if old is not None:
            e["passes"], e["evidence"] = old.get("passes"), old.get("evidence")
        elif not appl:
            e["evidence"] = {"assessment": "NOT_ASSESSED", "ref": "gate.py derive", "date": d.isoformat(),
                             "by": "script", "note": note}
        out.append(e)
    others = [c for c in st.get("criteria", []) if c.get("gate") != k]
    st["criteria"] = others + out
    cs = st.get("criteria_source") or {}
    cs[k] = {"file": "%s/gates/%s.json" % (SNAPSHOT, k), "sha256": sha, "derived_by": "gate.py", "date": d.isoformat()}
    st["criteria_source"] = cs
    _touch(st, d)
    write_state(state_path, st)
    return {"gate": k, "sha256": sha, "criteria": len(out), "applicable": sum(1 for c in out if c["applicable"]),
            "kept_evidence": prev_sha == sha and bool(keep), "file": cs[k]["file"]}


def _touch(st, d):
    if isinstance(st.get("updated"), str) and re.match(r"^\d{4}-\d{2}-\d{2}$", st["updated"]):
        st["updated"] = d.isoformat()


def verify_hash(app, st, k):
    """Raise HashMismatch when K was not derived, the gate file changed or a derived criterion was altered."""
    src = (st.get("criteria_source") or {}).get(k)
    if not src:
        raise HashMismatch("%s: criteria not derived (run gate.py derive first)" % k)
    gf = gate_file(app, k)
    if not gf.is_file():
        raise HashMismatch("%s: gate file missing: %s" % (k, gf))
    cur = sha256_file(gf)
    if cur != src.get("sha256"):
        raise HashMismatch("%s: gate file changed after derive (state %s, file %s)" % (k, src.get("sha256"), cur))
    gate = load_gate_obj(gf)
    want = {c["id"]: c for c in gate.get("olcutler", [])}
    have = {c["id"]: c for c in st.get("criteria", []) if c.get("gate") == k}
    if set(want) != set(have):
        raise HashMismatch("%s: derived criteria ids differ from the gate file" % k)
    for cid, c in want.items():
        h = have[cid]
        for f in ("olcut", "tip", "kontrol", "dal", "mod", "kosul"):
            if c.get(f) != h.get(f):
                raise HashMismatch("%s: criterion %s field %s changed after derive" % (k, cid, f))
    return cur


# ---- kontrol evaluation ---------------------------------------------------------------------------------------
def _ok(note, ref):
    return "PASS", note, ref


def _fail(note, ref):
    return "FAIL", note, ref


def run_kontrol(app, st, crit, d):
    """(assessment, note, ref) for one criterion's kontrol."""
    kt = crit.get("kontrol") or {}
    tur = kt.get("tur")
    if tur == "state_fields_set":
        missing = [a for a in kt.get("alanlar", []) if not is_set(dig(st, a)[1])]
        return _fail("boş alan: %s" % ", ".join(missing), "state.json") if missing else _ok("alanlar dolu", "state.json")
    if tur == "state_equals":
        found, have = dig(st, kt.get("alan", ""))
        want = kt.get("deger")
        if found and type(have) is type(want) and have == want:
            return _ok("%s = %s" % (kt["alan"], json.dumps(want)), "state.json")
        return _fail("%s = %s, beklenen %s" % (kt.get("alan"), json.dumps(have) if found else "yok", json.dumps(want)), "state.json")
    if tur == "file_exists":
        files = app_glob(app, kt.get("yol", ""), d)
        return _ok("var", rel(app, files[0])) if files else _fail("dosya yok: %s" % kt.get("yol"), kt.get("yol", "-"))
    if tur == "glob_count_min":
        files = app_glob(app, kt.get("glob", ""), d)
        need = int(kt.get("min", 1))
        note = "%d dosya (en az %d)" % (len(files), need)
        return (_ok if len(files) >= need else _fail)(note, kt.get("glob", "-"))
    if tur == "no_placeholder":
        files = app_glob(app, kt.get("yol", ""), d)
        if not files:
            return _fail("dosya yok: %s" % kt.get("yol"), kt.get("yol", "-"))
        left = []
        for f in files:
            for no, ph in placeholders(f.read_text(encoding="utf-8", errors="replace")):
                left.append("%s:%d %s" % (rel(app, f), no, ph))
        if left:
            return _fail("yer tutucu kaldı (%d): %s" % (len(left), "; ".join(left[:5])), rel(app, files[0]))
        return _ok("yer tutucu yok", rel(app, files[0]))
    if tur == "md_table_rows":
        files = app_glob(app, kt.get("yol", ""), d)
        if not files:
            return _fail("dosya yok: %s" % kt.get("yol"), kt.get("yol", "-"))
        want = [h.strip().lower() for h in kt.get("basliklar") or []]
        need = int(kt.get("min", 1))
        expect = {_fold(k): _fold(v) for k, v in (kt.get("beklenen") or {}).items()}
        key_col = _fold(kt.get("anahtar") or "")
        val_col = _fold(kt.get("sonuc") or "")
        best, best_missing = 0, list(expect)
        for head, rows in md_tables(files[0].read_text(encoding="utf-8", errors="replace")):
            hl = [h.lower() for h in head]
            if not all(w in hl for w in want):
                continue
            real = [r for r in rows if any(c for c in r) and not placeholders("|".join(r))]
            missing = list(expect)
            fl = [_fold(h) for h in head]
            if expect and key_col in fl and val_col in fl:
                ki, vi = fl.index(key_col), fl.index(val_col)
                cells = [(_fold(r[ki]) if ki < len(r) else "", _fold(r[vi]) if vi < len(r) else "") for r in real]
                missing = [k for k, v in expect.items() if not any(k in kc and vc == v for kc, vc in cells)]
            if (len(missing), -len(real)) < (len(best_missing), -best):
                best, best_missing = len(real), missing
        note = "%d satır (en az %d)" % (best, need)
        if best_missing:
            note += "; beklenen sonuç yok: %s" % ", ".join("%s = %s" % (k, expect[k]) for k in best_missing)
        return (_ok if best >= need and not best_missing else _fail)(note, rel(app, files[0]))
    if tur == "sha_match":
        k = kt.get("kapi") or crit.get("gate")
        arts = ((st.get("gates") or {}).get(k) or {}).get("artifacts")
        if not arts:
            return _fail("gates.%s.artifacts kaydı yok" % k, "state.json gates.%s" % k)
        bad = []
        for a in arts:
            p = Path(app) / a["path"]
            if not p.is_file():
                bad.append("%s (yok)" % a["path"])
            elif sha256_file(p) != a["sha256"]:
                bad.append("%s (değişti)" % a["path"])
        if bad:
            return _fail("kapıdan sonra değişen artefakt: %s" % ", ".join(bad), "state.json gates.%s.artifacts" % k)
        return _ok("%d artefakt eşleşiyor" % len(arts), "state.json gates.%s.artifacts" % k)
    if tur == "schema_valid":
        yol = kt.get("yol") or "state.json"
        sema = kt.get("sema") or "%s/state.schema.json" % SNAPSHOT
        try:
            doc = json.loads((Path(app) / yol).read_text(encoding="utf-8"))
            sch = json.loads((Path(app) / sema).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            return _fail("okunamadı: %s" % e.__class__.__name__, yol)
        errs = schema_errors(doc, sch)
        return _fail("%d şema hatası: %s" % (len(errs), "; ".join(errs[:3])), yol) if errs else _ok("şema geçerli", yol)
    if tur == "budget_caps_set":
        b = st.get("budget") or {}
        missing = []
        for grp, key in (("tooling", "monthly_usd"), ("legal_registration", "one_time_usd"),
                         ("ad_spend", "monthly_cap_usd"), ("ad_spend", "weekly_limit_usd")):
            v = (b.get(grp) or {}).get(key)
            if not (isinstance(v, (int, float)) and not isinstance(v, bool)):
                missing.append("%s.%s" % (grp, key))
        ca = b.get("caps_approved")
        if not (isinstance(ca, dict) and all(is_set(ca.get(x)) for x in ("by", "date", "packet"))):
            missing.append("caps_approved")
        return _fail("eksik: %s" % ", ".join(missing), "state.json budget") if missing else _ok("dört tavan ve onay kaydı var", "state.json budget")
    return _fail("bilinmeyen kontrol türü: %s" % tur, "gate yaml")


def rel(app, p):
    try:
        return str(Path(p).resolve().relative_to(Path(app).resolve()))
    except ValueError:
        return str(p)


def _assessment(c):
    ev = c.get("evidence") or {}
    return ev.get("assessment")


def check(state_path, k, d=None):
    check_gate_id(k)
    d = d or datetime.date.today()
    app = Path(state_path).resolve().parent
    st = read_state(state_path)
    verify_hash(app, st, k)
    by_id = {c["id"]: c for c in st.get("criteria", [])}
    rows, fails = [], 0
    for c in [c for c in st.get("criteria", []) if c.get("gate") == k]:
        evaluated = False
        if c.get("kontrol") and c.get("tip") == "deterministik":
            evaluated = True
            appl, note = applicability(st, app, c)
            c["applicable"] = appl
            if not appl:
                res, note2, ref = "NOT_ASSESSED", note, "gate.py check"
            else:
                pend = [p for p in c.get("on_kosul") or [] if p in by_id and _assessment(by_id[p]) is None]
                badp = [p for p in c.get("on_kosul") or [] if p in by_id and _assessment(by_id[p]) not in (None, "PASS", "NOT_ASSESSED")]
                if badp:
                    res, note2, ref = "FAIL", "ön koşul PASS değil: %s" % ", ".join(badp), "gate.py check"
                elif pend:
                    res, note2, ref = "NOT_ASSESSED", "ön koşul bekleniyor: %s" % ", ".join(pend), "gate.py check"
                else:
                    res, note2, ref = run_kontrol(app, st, c, d)
                    if note:
                        note2 = "%s; %s" % (note2, note)
            c["passes"] = True if res == "PASS" else (False if res == "FAIL" else None)
            c["evidence"] = {"assessment": res, "ref": ref, "date": d.isoformat(), "by": "script", "note": note2}
        a = _assessment(c)
        if a == "FAIL":
            fails += 1
        rows.append({"id": c["id"], "tip": c["tip"], "applicable": c.get("applicable", True), "evaluated": evaluated,
                     "assessment": a, "note": (c.get("evidence") or {}).get("note"), "olcut": c["olcut"]})
    _touch(st, d)
    write_state(state_path, st)
    return {"gate": k, "criteria": rows, "fail": fails,
            "evaluated": sum(1 for r in rows if r["evaluated"]),
            "pending": [r["id"] for r in rows if r["assessment"] is None]}


# ---- package --------------------------------------------------------------------------------------------------
def _cell(v):
    if v is None:
        return "-"
    if isinstance(v, bool):
        v = "true" if v else "false"
    if isinstance(v, list):
        v = ", ".join(_cell(x) for x in v) if v else "-"
    if isinstance(v, dict):
        v = ", ".join("%s: %s" % (k, _cell(x)) for k, x in v.items())
    s = str(v).replace("|", "\\|").replace("\n", " ")
    return s if s else "-"


def phase_artifacts(app, st, faz, d):
    """[(relpath, sha256)] for existing outputs of the phase's steps (gate packets excluded)."""
    cat = _mod("catalog")
    try:
        c = cat.load_catalog(Path(app) / SNAPSHOT)
        steps = cat.select_steps(c, faz)
    except Exception:
        return []
    seen, out = set(), []
    for s in steps:
        for pat in s.get("cikti") or []:
            if pat.startswith("gates/"):
                continue
            for f in app_glob(app, pat, d):
                r = rel(app, f)
                if r not in seen:
                    seen.add(r)
                    out.append((r, sha256_file(f)))
    return sorted(out)


def _budget_summary(state_path, d=None):
    try:
        bud = _mod("budget")
        s = bud.status(state_path, d)
    except Exception as e:  # never break the package on a budget problem
        return "- bütçe durumu okunamadı (%s)" % e.__class__.__name__
    lines = ["| Kova | Harcanan (USD) | Tavan (USD) | Yüzde | Durum |", "|---|---|---|---|---|"]
    for b in s["buckets"]:
        lines.append("| %s | %s | %s | %s | %s |" % (b["id"] + (" (" + b["period"] + ")" if b.get("period") else ""),
                                                   _num(b["spent_usd"]), _num(b["cap_usd"]), _pct(b["pct"]), b["state"]))
    return "\n".join(lines)


def _num(v):
    if v is None:
        return "-"
    return ("%.2f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def _pct(v):
    return "-" if v is None else "%d%%" % round(v)


def package(state_path, k, d=None, out=None, to_stdout=False, force=False):
    check_gate_id(k)
    d = d or datetime.date.today()
    app = Path(state_path).resolve().parent
    st = read_state(state_path)
    gf = gate_file(app, k)
    match = True
    try:
        verify_hash(app, st, k)
    except HashMismatch:
        match = False
    gate = load_gate_obj(gf) if gf.is_file() else {"id": k, "ad": "", "faz": "", "baslik": k, "on_kosul_olcut": []}
    cfg = _mod("appbuilder_config")
    try:
        c_cfg = cfg.load(warn=False)
        date_s = cfg.file_date(d, c_cfg)
    except Exception:
        date_s = d.isoformat()
    out_rel = out or "gates/%s-%s.md" % (k, date_s)
    if out_rel.startswith("/") or ".." in Path(out_rel).parts:
        raise UsageError("--out must be app-relative: %s" % out_rel)
    tpl = Path(app) / "templates" / "kapi-paketi.md"
    if not tpl.is_file():
        tpl = PLUGIN_TEMPLATES / "kapi-paketi.md"
    if not tpl.is_file():
        raise UsageError("template not found: templates/kapi-paketi.md")
    crits = [c for c in st.get("criteria", []) if c.get("gate") == k]
    by_id = {c["id"]: c for c in st.get("criteria", [])}
    crit_rows = ["| id | Ölçüt (değiştirilmez) | Değerlendirme | Kanıt | Tip | Not |", "|---|---|---|---|---|---|"]
    counts = dict((a, 0) for a in ASSESSMENTS)
    counts["bekliyor"] = 0
    fails = []
    for c in crits:
        ev = c.get("evidence") or {}
        a = ev.get("assessment")
        if a is None:
            counts["bekliyor"] += 1
        else:
            counts[a] += 1
        if a == "FAIL":
            fails.append(c["id"])
        tip = c["tip"] + (" (%s)" % c["ajan"] if c.get("ajan") else "")
        crit_rows.append("| " + " | ".join(_cell(x) for x in [c["id"], c["olcut"], a or "bekliyor", ev.get("ref"), tip, ev.get("note")]) + " |")
    if not crits:
        crit_rows.append("| - | ölçüt türetilmedi (gate.py derive) | - | - | - | - |")
    pre = list(gate.get("on_kosul_olcut") or [])
    for c in crits:
        for p in c.get("on_kosul") or []:
            if not p.startswith(k + ".") and p not in pre:
                pre.append(p)
    pre_rows = ["| Ön koşul | Durum |", "|---|---|"]
    for p in pre:
        a = _assessment(by_id[p]) if p in by_id else None
        pre_rows.append("| %s | %s |" % (_cell(p), a or ("türetilmedi" if p not in by_id else "bekliyor")))
    if not pre:
        pre_rows.append("| - | - |")
    arts = phase_artifacts(app, st, gate.get("faz"), d)
    art_rows = ["| Yol | SHA-256 |", "|---|---|"] + ["| `%s` | `%s` |" % (p, s) for p, s in arts]
    if not arts:
        art_rows.append("| - | - |")
    src = (st.get("criteria_source") or {}).get(k) or {}
    if not match:
        rec = "netleştir (ölçüt hash'i eşleşmiyor; gate.py derive yeniden koşulmalı)"
    elif fails:
        rec = "netleştir (FAIL: %s)" % ", ".join(fails)
    elif counts["bekliyor"]:
        rec = "karar için bekleyen ölçüt var: %d" % counts["bekliyor"]
    else:
        rec = "FAIL yok; karar insanındır"
    p = st.get("product") or {}
    ag = {}
    try:
        P = cfg.reader()
        ag = (P.load() if P is not None else {}).get("approval_gates") or {}
    except Exception:
        ag = {}
    values = {
        "gate": k, "gate_ad": gate.get("ad", ""), "baslik": gate.get("baslik", k), "faz": gate.get("faz", ""),
        "app": st.get("app", "-"), "name": st.get("name", "-"),
        "type": (p.get("type") or "-") + ("+H" if p.get("hybrid") else ""), "mode": st.get("mode", "-"),
        "phase": st.get("phase", "-"), "rigor": st.get("rigor", "-"),
        "brand_entity": (st.get("brand") or {}).get("entity", "-"), "date": d.isoformat(), "packet": out_rel,
        "criteria_file": src.get("file", "%s/gates/%s.json" % (SNAPSHOT, k)), "criteria_sha256": src.get("sha256", "-"),
        "criteria_match": "evet" if match else "hayır (sonuç netleştir)",
        "criteria_table": "\n".join(crit_rows), "prereq_table": "\n".join(pre_rows), "artifact_table": "\n".join(art_rows),
        "summary_counts": ", ".join("%s %d" % (a, counts[a]) for a in ASSESSMENTS + ["bekliyor"]),
        "recommendation": rec, "budget_summary": _budget_summary(state_path, d),
        "approver": ag.get("approver") or "onaylayan",
    }
    text = re.sub(r"\A<!-- z2o-startup-founder .*?-->\n", "", tpl.read_text(encoding="utf-8"), flags=re.S)
    text = re.sub(r"\{\{([a-z_0-9]+)\}\}", lambda m: str(values.get(m.group(1), m.group(0))), text)
    result = {"gate": k, "packet": out_rel, "fail": len(fails), "criteria_match": match, "artifacts": len(arts),
              "counts": counts, "written": False}
    if to_stdout:
        sys.stdout.write(text)
        return result
    dst = Path(app) / out_rel
    if dst.exists() and not force:
        raise UsageError("packet exists: %s (use --force to replace the draft, or --out)" % out_rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(text, encoding="utf-8")
    result["written"] = True
    result["sha256"] = sha256_file(dst)
    if not match:
        raise HashMismatch("%s: package written as draft, but criteria hash does not match (%s)" % (k, out_rel))
    return result


# ---- render (identical output to tools/convert_ops.py render_gate_md) --------------------------------------------
def render_gate_md(gate):
    """Human-readable gates/<K>.md from the canonical gate object."""
    L = ["# %s" % gate["baslik"], "",
         "<!-- Generated from .appbuilder/gates/%s.yaml by tools/convert_ops.py; edit the YAML, not this file. -->" % gate["id"],
         "",
         "| alan | değer |", "|---|---|",
         "| kapı | %s (%s) |" % (gate["id"], _cell(gate["ad"])),
         "| faz | %s |" % gate["faz"],
         "| playbook bölümü | %s |" % _cell(gate["playbook_bolum"]),
         "| mod | %s |" % _cell(gate["mod"]),
         "| karar veren | %s |" % gate["karar_veren"],
         "| onay paketi | `%s` |" % gate["onay_paketi"],
         "| sıklık | %s |" % _cell(gate["siklik"]),
         "| portföy kararları | %s |" % _cell(gate["portfoy_kararlari"]),
         "| ön koşul ölçütleri (Ek H) | %s |" % _cell(gate["on_kosul_olcut"]),
         "", "## Amaç", "", gate["amac"] or "-", "", "## Ölçütler", "",
         "| id | ölçüt | dal | mod | koşul | ön koşul | kaynak | sorgu | min_orneklem | pencere | tip | karar veren | kontrol | eşik |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in gate["olcutler"]:
        kontrol = c.get("kontrol")
        kt = "-" if not kontrol else kontrol["tur"] + ("" if len(kontrol) == 1 else " (" + _cell({k: v for k, v in kontrol.items() if k != "tur"}) + ")")
        tip = c["tip"] + (" (%s)" % c["ajan"] if c.get("ajan") else "")
        L.append("| " + " | ".join(_cell(x) for x in [
            c["id"], c["olcut"], c["dal"], c["mod"], c["kosul"], c["on_kosul"], c["olcum"]["kaynak"], c["olcum"]["sorgu"],
            c["olcum"]["min_orneklem"], c["olcum"]["pencere"], tip, c["karar_veren"], kt, c["esik"]]) + " |")
    L += ["", "## Değerlendirme kuralları", "", "| id | PASS | CONCERNS | FAIL | NOT_ASSESSED |", "|---|---|---|---|---|"]
    for c in gate["olcutler"]:
        dv = c["degerlendirme"]
        L.append("| " + " | ".join(_cell(x) for x in [c["id"], dv["PASS"], dv["CONCERNS"], dv["FAIL"], dv["NOT_ASSESSED"]]) + " |")
    if gate["yonlendirici"]:
        L += ["", "## Yönlendirici ölçümler (kapı kararına girmez)", "", "| id | ölçüt | kaynak | sorgu | min_orneklem | pencere | kural |",
              "|---|---|---|---|---|---|---|"]
        for y in gate["yonlendirici"]:
            o = y.get("olcum") or {}
            L.append("| " + " | ".join(_cell(x) for x in [y["id"], y["olcut"], o.get("kaynak"), o.get("sorgu"), o.get("min_orneklem"),
                                                          o.get("pencere"), y.get("kural")]) + " |")
    L += ["", "## Kapı sonucu", "", gate["kapi_sonucu"] or "-", ""]
    s = gate["sonrasi"] or {}
    for k in ("gec", "netlestir", "durdur"):
        if k in s:
            L.append("- `%s`: %s" % (k, _cell(s[k])))
    L += ["", "## Bağımlılıklar", ""]
    L += ["- " + x for x in gate["bagimliliklar"]] or ["-"]
    if gate["notlar"]:
        L += ["", "## Notlar", ""] + ["- " + x for x in gate["notlar"]]
    return "\n".join(L) + "\n"


def render_check(spec):
    """[(gate id, problem)] for every gates/K*.json whose md is missing or differs."""
    gd = Path(spec) / "gates"
    if not gd.is_dir():
        raise UsageError("gates directory not found: %s" % gd)
    probs = []
    jsons = sorted(gd.glob("K*.json"))
    if not jsons:
        raise UsageError("no gates/K*.json in %s" % spec)
    for j in jsons:
        md = j.with_suffix(".md")
        want = render_gate_md(load_gate_obj(j))
        if not md.is_file():
            probs.append((j.stem, "md missing"))
        elif md.read_text(encoding="utf-8") != want:
            probs.append((j.stem, "md differs from rendered json"))
    for md in sorted(gd.glob("K*.md")):
        if not md.with_suffix(".json").is_file():
            probs.append((md.stem, "md without json"))
    return probs


# ---- CLI ------------------------------------------------------------------------------------------------------
def _print_rows(r):
    print("| id | tip | değerlendirme | not |")
    print("|---|---|---|---|")
    for x in r["criteria"]:
        print("| %s | %s | %s | %s |" % (x["id"], x["tip"] + (" *" if x["evaluated"] else ""), x["assessment"] or "bekliyor",
                                         _cell(x["note"])))
    print("\n* gate.py bu koşuda değerlendirdi. FAIL: %d, bekleyen: %d" % (r["fail"], len(r["pending"])))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="gate.py", description="z2o-startup-founder gate criteria, checks, package and render")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("derive", "check", "package"):
        p = sub.add_parser(name)
        p.add_argument("path")
        p.add_argument("gate")
        p.add_argument("--date")
        p.add_argument("--json", action="store_true")
        if name == "package":
            p.add_argument("--out")
            p.add_argument("--stdout", action="store_true")
            p.add_argument("--force", action="store_true")
    p = sub.add_parser("render")
    p.add_argument("gate", nargs="?")
    p.add_argument("--dir", default=str(DEFAULT_SPEC))
    p.add_argument("--write", action="store_true")
    p.add_argument("--check", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    if not a.cmd:
        ap.print_usage(sys.stderr)
        return 2
    try:
        if a.cmd == "render":
            if a.check:
                probs = render_check(a.dir)
                for g, why in probs:
                    print("%s: %s" % (g, why), file=sys.stderr)
                if probs:
                    return 7
                print("render: %d gate md files current" % len(list((Path(a.dir) / "gates").glob("K*.json"))))
                return 0
            if not a.gate:
                raise UsageError("render needs a gate id or --check")
            check_gate_id(a.gate)
            j = Path(a.dir) / "gates" / ("%s.json" % a.gate)
            if not j.is_file():
                raise UsageError("gate json not found: %s" % j)
            md = render_gate_md(load_gate_obj(j))
            if a.write:
                j.with_suffix(".md").write_text(md, encoding="utf-8")
                print(str(j.with_suffix(".md")))
            else:
                sys.stdout.write(md)
            return 0
        d = today(a.date)
        if a.cmd == "derive":
            r = derive(a.path, a.gate, d)
            print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else
                  "%s: %d ölçüt türetildi (%d uygulanır), %s" % (r["gate"], r["criteria"], r["applicable"], r["sha256"]))
            return 0
        if a.cmd == "check":
            r = check(a.path, a.gate, d)
            if a.json:
                print(json.dumps(r, ensure_ascii=False, indent=2))
            else:
                _print_rows(r)
            return 1 if r["fail"] else 0
        if a.cmd == "package":
            try:
                r = package(a.path, a.gate, d, a.out, a.stdout, a.force)
            except HashMismatch as e:
                print("gate.py: %s" % e, file=sys.stderr)
                return 4
            if not a.stdout:
                print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else
                      "%s: paket taslağı %s (FAIL %d, artefakt %d)" % (r["gate"], r["packet"], r["fail"], r["artifacts"]))
            return 1 if r["fail"] else 0
    except UsageError as e:
        print("gate.py: %s" % e, file=sys.stderr)
        return 2
    except HashMismatch as e:
        print("gate.py: hash mismatch: %s" % e, file=sys.stderr)
        return 4
    return 2


if __name__ == "__main__":
    sys.exit(main())
