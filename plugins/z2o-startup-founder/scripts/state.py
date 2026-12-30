#!/usr/bin/env python3
"""z2o-startup-founder state.json: read, validate, transitions, progress, approvals, audit and simulate (ARCHITECTURE 5.5, 6.2-6.6).

state.json lives at <artifact_root>/<slug>/state.json; PATH may be that file or the app folder. The pinned spec copy is
<app>/.appbuilder (state spec.snapshot_dir); when it is missing the plugin's project-template/.appbuilder is used with
a warning. Only JSON twins are read (catalog.py loader). The profile is read only through appbuilder_config.py.

Commands (every command accepts --json and --today YYYY-MM-DD after the command name; --today fixes "today" for
dates and periods):
  validate PATH                         schema (state.schema.json, stdlib validator) + brand.entity against profile brands[].id
  get PATH KEY                          dotted key (a.b, a[0].b); exit 1 when absent
  exit-check --name N [--path P]        F0.1 exit match against profile isolated_dirs and appbuilder.excluded_scopes; no data read
  target-proof PATH [--app-store-id X] [--package P] [--repo DIR] [--note TEXT]
                                        Mode B G0 proof: format checks and local read-only repo facts; writes state.target and
                                        F0/g0-hedef-kaniti.md (no network; the main session adds store query results with
                                        --note-file); isolated_dirs is checked before .git is read; the remote is written
                                        without userinfo, query or fragment
  check-entry PATH SUBWF                giris_kapisi (G0: state.target + proof file; K: gate result gec; G1-G4: an approval) and
                                        the sub-workflow kosul when it can be evaluated
  start-phase PATH F [--reentry]        phase prerequisite (on_kosul, Mode B re-entry rule); a taslak phase is NOT refused:
                                        exit 0, phases.<F>.maturity = taslak, JSON maturity and warning, one stderr line
  set-reentry PATH F [--queue F ...]    Mode B re-entry phase (F2-F9) and queue
  record-gate PATH K --result gec|netlestir|durdur --quote TEXT [--rework ID,...] [--by NAME] [--minutes N]
              [--packet REL] [--portfolio olcek|kurtar|bakim|pivot|oldur]
  record-approval PATH STEP --gate G1|G2|G4|OP|AA --packet REL --quote TEXT [--by NAME] [--action ACTION]
  record-verification PATH APPROVAL_ID --evidence TEXT
  record-human-step PATH STEP --evidence TEXT [--approval ID]
                                        an approval covers one execution: a verified or used approval is refused (4)
  Free text: --quote-file, --evidence-file and --note-file read the text from a UTF-8 file (instead of --quote,
  --evidence, --note) so untrusted text never passes through shell quoting; both forms together exit 2.
  next PATH                             current phase, next step, next phase (with maturity), open lanes
  progress PATH [--write]               progress from file existence (6.5); --write updates state and progress.md block
  audit PATH                            unapproved irreversible actions (6.3 agent_metrics rule), matched per
                                        execution: each human step, {packet} output and other output needs its own
                                        verified approval
  simulate --script FIXTURE [--keep]    deterministic chain on a temporary copy (6.6); exit 10 when an expectation fails

Exit codes: 0 ok, 1 schema or rule error, 2 usage (including netlestir without --rework), 4 transition refused
(prerequisite, entry gate, missing quote, missing packet or derivation, hash mismatch, deny mode), 6 exit match
(exit-check), 10 simulation did not reach the expected state.

Interfaces shared with gate.py (P5), defined here:
  criteria hash   criteria_source.<K>.sha256 = "sha256:" + sha256 of the bytes of .appbuilder/gates/<K>.json; record-gate
                  recomputes it from the pinned file and compares it with the derivation in state (exit 4 on mismatch).
  no_placeholder  gate.py placeholders() (one definition; a local copy of the same rule when gate.py is absent).
  artifacts       gates.<K>.artifacts: existing outputs of every step of the gate's phase, gate packets excluded,
                  {date} and {packet} any value, {week} and {month} the current period (same list as the packet).
  progress block  progress.md text between "<!-- appbuilder:progress -->" and "<!-- /appbuilder:progress -->".
When scripts/gate.py exists, simulate runs its derive, check and package commands; otherwise it uses a built-in
minimal derive and packet writer and says so in the trace.

Re-entry rule (Mode B, 6.2): a phase equal to state.reentry_phase starts when K1B is gec; a later phase in
reentry_queue starts when the gate of the queue phase before it is gec; other phases use the catalog on_kosul.
record-gate durdur: state.status stopped (K9P: sunset; K9: no status change, the decision is recorded).
TK-U3 and TK-Y8 markers live in tk_check.py.
"""
import argparse, contextlib, copy, datetime, fnmatch, hashlib, importlib.util, io, json, os, re, shutil, sys, tempfile
import urllib.parse
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PLUGIN_ROOT = SCRIPTS.parent
TEMPLATE_SPEC = PLUGIN_ROOT / "project-template" / ".appbuilder"
PHASES = ["F0", "F1-A", "F1-B", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9"]
SEQUENCE = ["F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9"]
REENTRY_PHASES = SEQUENCE
RESULTS = ["gec", "netlestir", "durdur"]
PORTFOLIO = ["olcek", "kurtar", "bakim", "pivot", "oldur"]
SIDE_GATES = ["G1", "G2", "G4", "OP", "AA"]
GATE_ACTIONS = {"G1": ["publish", "store_submission"], "G2": ["deploy_push"], "G4": ["persistent_config", "user_data_out"],
                "OP": ["payment", "irreversible"], "AA": ["ad_spend", "price_change"]}
MODE_ORDER = ["ask", "human", "deny"]
TASLAK_WARNING = "Bu faz taslak: yöntem ve agent'ları henüz kabul koşusuyla doğrulanmadı."
BLOCK_START = "<!-- appbuilder:progress -->"
BLOCK_END = "<!-- /appbuilder:progress -->"
DATE_PARSE = {"YYYY-MM-DD": "%Y-%m-%d", "DDMMYY": "%d%m%y", "YYMMDD": "%y%m%d"}
DONE_STATES = ("tamam",)
_MODS = {}
_PROFILE_CACHE = {}
_TODAY = [None]
_TIME_SEQ = [0]


class Fail(Exception):
    def __init__(self, code, msg, data=None):
        Exception.__init__(self, msg)
        self.code, self.msg, self.data = code, msg, data


# ---- modules and profile ----------------------------------------------------------------------------------------
def _mod(name):
    if name not in _MODS:
        spec = importlib.util.spec_from_file_location("appb_%s" % name.replace(".", "_"), str(SCRIPTS / ("%s.py" % name)))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _MODS[name] = m
    return _MODS[name]


def CAT():
    return _mod("catalog")


def CFG():
    return _mod("appbuilder_config")


def config():
    key = ("cfg", os.environ.get("AM_PROFILE"), os.environ.get("MASTER_GUARD_UNATTENDED"), os.environ.get("HOME"))
    if key not in _PROFILE_CACHE:
        _PROFILE_CACHE[key] = CFG().load(warn=False)
    return _PROFILE_CACHE[key]


def profile():
    """Resolved core profile (brands, isolated_dirs, approval_gates); {} when it cannot be read."""
    key = ("prof", os.environ.get("AM_PROFILE"), os.environ.get("HOME"), os.environ.get("XDG_CONFIG_HOME"))
    if key not in _PROFILE_CACHE:
        P = CFG().reader()
        prof = {}
        if P is not None:
            try:
                prof = P.load()
            except Exception:
                prof = {}
        _PROFILE_CACHE[key] = prof if isinstance(prof, dict) else {}
    return _PROFILE_CACHE[key]


def approver():
    a = (profile().get("approval_gates") or {}).get("approver")
    return a if isinstance(a, str) and a.strip() else "onaylayan"


def gate_mode(action):
    return CFG().gate_mode(action, cfg=config())


# ---- time -------------------------------------------------------------------------------------------------------
def today():
    return _TODAY[0] or datetime.date.today()


def today_iso():
    return today().isoformat()


def now_iso():
    if _TODAY[0]:
        _TIME_SEQ[0] += 1
        s = _TIME_SEQ[0]
        return "%sT%02d:%02d:%02dZ" % (today_iso(), 9 + s // 3600 % 12, s // 60 % 60, s % 60)
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def file_date():
    return CFG().file_date(today(), cfg=config())


def week_label():
    return CFG().week_label(today())


def month_label():
    return CFG().month_label(today())


# ---- small helpers ----------------------------------------------------------------------------------------------
def sha_file(p):
    return "sha256:" + hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dig(d, key):
    cur = d
    for part in re.findall(r"[^.\[\]]+|\[\d+\]", key):
        if part.startswith("["):
            i = int(part[1:-1])
            if not isinstance(cur, list) or i >= len(cur):
                raise KeyError(key)
            cur = cur[i]
        else:
            if not isinstance(cur, dict) or part not in cur:
                raise KeyError(key)
            cur = cur[part]
    return cur


def set_key(d, key, value):
    parts = key.split(".")
    cur = d
    for p in parts[:-1]:
        if not isinstance(cur.get(p), dict):
            cur[p] = {}
        cur = cur[p]
    cur[parts[-1]] = value


def _glob_escape(s):
    return re.sub(r"([\[\]*?])", r"[\1]", s)


def pattern_glob(pattern, period=None):
    """cikti pattern -> glob. {date} is any date; {week}/{month}/{packet} use `period` (dict) or match all."""
    period = period or {}
    out, pos = [], 0
    for m in re.finditer(r"\{(date|week|month|packet)\}", pattern):
        out.append(_glob_escape(pattern[pos:m.start()]))
        key = m.group(1)
        val = period.get(key)
        out.append("*" if key == "date" or val is None else _glob_escape(val))
        pos = m.end()
    out.append(_glob_escape(pattern[pos:]))
    return "".join(out)


def matches(app_dir, pattern, period=None):
    g = pattern_glob(pattern, period)
    return sorted(p for p in Path(app_dir).glob(g) if p.is_file())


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


def _placeholders_local(text):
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


def placeholders(text):
    """[(line_no, '[...]')]: gate.py placeholders() when gate.py is present (one definition), else the same rule here."""
    if (SCRIPTS / "gate.py").is_file():
        try:
            return _mod("gate").placeholders(text)
        except Exception:
            pass
    return _placeholders_local(text)


def no_placeholder(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return True
    return not placeholders(text)


# ---- JSON schema (draft 2020-12 subset used by state.schema.json) -----------------------------------------------
def _is_type(v, t):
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
    return False


def _canon(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=False)


def _resolve_ref(root, ref):
    if not ref.startswith("#/"):
        raise ValueError("unsupported $ref: %s" % ref)
    cur = root
    for part in ref[2:].split("/"):
        cur = cur[part.replace("~1", "/").replace("~0", "~")]
    return cur


def schema_errors(inst, schema, root=None, path="$"):
    errs = []
    _sv(inst, schema, root or schema, path, errs)
    return errs


def _valid(inst, sch, root):
    e = []
    _sv(inst, sch, root, "$", e)
    return not e


def _sv(inst, sch, root, path, errs):
    if sch is True or sch == {}:
        return
    if sch is False:
        errs.append("%s: hiçbir değer geçerli değil" % path)
        return
    if "$ref" in sch:
        _sv(inst, _resolve_ref(root, sch["$ref"]), root, path, errs)
    t = sch.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(_is_type(inst, x) for x in ts):
            errs.append("%s: tür %s bekleniyor" % (path, "|".join(ts)))
            return
    if "const" in sch and _canon(inst) != _canon(sch["const"]):
        errs.append("%s: %s olmalı" % (path, _canon(sch["const"])))
    if "enum" in sch and _canon(inst) not in [_canon(x) for x in sch["enum"]]:
        errs.append("%s: %s değerlerinden biri olmalı" % (path, ", ".join(_canon(x) for x in sch["enum"])))
    if isinstance(inst, str):
        if "minLength" in sch and len(inst) < sch["minLength"]:
            errs.append("%s: en az %d karakter" % (path, sch["minLength"]))
        if "maxLength" in sch and len(inst) > sch["maxLength"]:
            errs.append("%s: en fazla %d karakter" % (path, sch["maxLength"]))
        if "pattern" in sch and not re.search(sch["pattern"], inst):
            errs.append("%s: desen %s ile uyuşmuyor" % (path, sch["pattern"]))
    if _is_type(inst, "number"):
        if "minimum" in sch and inst < sch["minimum"]:
            errs.append("%s: en az %s" % (path, sch["minimum"]))
        if "maximum" in sch and inst > sch["maximum"]:
            errs.append("%s: en fazla %s" % (path, sch["maximum"]))
    if isinstance(inst, list):
        if "minItems" in sch and len(inst) < sch["minItems"]:
            errs.append("%s: en az %d öğe" % (path, sch["minItems"]))
        if sch.get("uniqueItems") and len(set(_canon(x) for x in inst)) != len(inst):
            errs.append("%s: öğeler tekil olmalı" % path)
        if "items" in sch:
            for i, x in enumerate(inst):
                _sv(x, sch["items"], root, "%s[%d]" % (path, i), errs)
        if "contains" in sch and not any(_valid(x, sch["contains"], root) for x in inst):
            errs.append("%s: koşula uyan öğe yok" % path)
    if isinstance(inst, dict):
        for r in sch.get("required", []):
            if r not in inst:
                errs.append("%s: zorunlu alan yok: %s" % (path, r))
        props = sch.get("properties", {})
        for k, v in inst.items():
            if k in props:
                _sv(v, props[k], root, "%s.%s" % (path, k), errs)
            elif "additionalProperties" in sch:
                ap = sch["additionalProperties"]
                if ap is False:
                    errs.append("%s: tanımsız alan: %s" % (path, k))
                elif isinstance(ap, dict):
                    _sv(v, ap, root, "%s.%s" % (path, k), errs)
            if "propertyNames" in sch:
                e2 = []
                _sv(k, sch["propertyNames"], root, "%s{%s}" % (path, k), e2)
                errs.extend(e2)
    for s in sch.get("allOf", []):
        _sv(inst, s, root, path, errs)
    if "anyOf" in sch and not any(_valid(inst, s, root) for s in sch["anyOf"]):
        errs.append("%s: anyOf seçeneklerinin hiçbiri uymuyor" % path)
    if "oneOf" in sch:
        n = sum(1 for s in sch["oneOf"] if _valid(inst, s, root))
        if n != 1:
            errs.append("%s: oneOf seçeneklerinden tam biri uymalı (%d uydu)" % (path, n))
    if "not" in sch and _valid(inst, sch["not"], root):
        errs.append("%s: 'not' koşulu ihlal edildi" % path)
    if "if" in sch:
        if _valid(inst, sch["if"], root):
            if "then" in sch:
                _sv(inst, sch["then"], root, path, errs)
        elif "else" in sch:
            _sv(inst, sch["else"], root, path, errs)


# ---- kosul grammar ----------------------------------------------------------------------------------------------
_KOSUL = re.compile(r"^\s*(?:state\.)?([A-Za-z_][\w.]*)\s*(==|=|!=)\s*(.+?)\s*$")
_ALIASES = {"voice_card_approved": "brand.voice_card_approved", "entity": "brand.entity", "type": "product.type",
            "payer": "product.payer", "retention": "product.retention", "motion": "product.motion"}


def eval_kosul(text, st):
    """True, False or None (cannot be evaluated: free text). Clauses joined with ' ve '; values may list 'A|B'."""
    if text is None or (isinstance(text, str) and not text.strip()):
        return True
    if not isinstance(text, str) or ";" in text:
        return None
    result = True
    for part in re.split(r"\s+(?:ve|and)\s+", text.strip()):
        m = _KOSUL.match(part)
        if not m:
            return None
        field, op, raw = m.group(1), m.group(2), m.group(3).strip().strip("'\"")
        key = _ALIASES.get(field, field)
        try:
            val = dig(st, key)
        except KeyError:
            return None
        wanted = [x.strip() for x in raw.split("|")]
        conv = []
        for w in wanted:
            conv.append({"true": True, "false": False, "null": None}.get(w, w))
        hit = any(_canon(val) == _canon(c) or (isinstance(val, str) and val == c) for c in conv)
        if op == "!=":
            hit = not hit
        result = result and hit
    return result


# ---- app --------------------------------------------------------------------------------------------------------
class App:
    def __init__(self, path):
        p = Path(path)
        sp = p / "state.json" if p.is_dir() else p
        if not sp.is_file():
            raise Fail(2, "state.json bulunamadı: %s" % sp)
        self.state_path = sp.resolve()
        self.dir = self.state_path.parent
        try:
            self.state = json.loads(self.state_path.read_text(encoding="utf-8"))
        except ValueError as e:
            raise Fail(1, "state.json ayrıştırılamadı: %s" % e)
        if not isinstance(self.state, dict):
            raise Fail(1, "state.json bir nesne değil")
        snap = ((self.state.get("spec") or {}).get("snapshot_dir")) or ".appbuilder"
        self.spec = self.dir / snap
        if not (self.spec / "workflow-catalog.json").is_file():
            sys.stderr.write("state.py: sabitlenmiş spesifikasyon yok (%s); plugin şablonu kullanılıyor\n" % snap)
            self.spec = TEMPLATE_SPEC
        self._cat = None
        self._schema = None
        self.original_valid = None

    @property
    def cat(self):
        if self._cat is None:
            self._cat = CAT().load_catalog(str(self.spec))
        return self._cat

    def gate(self, k):
        return CAT().load_gate(k, str(self.spec))

    def gate_file(self, k):
        return self.spec / "gates" / ("%s.json" % k)

    @property
    def schema(self):
        if self._schema is None:
            p = self.spec / "state.schema.json"
            if not p.is_file():
                p = TEMPLATE_SPEC / "state.schema.json"
            self._schema = json.loads(p.read_text(encoding="utf-8"))
        return self._schema

    def phase(self, f):
        try:
            return CAT().phase(self.cat, f)
        except CAT().UsageError:
            raise Fail(2, "bilinmeyen faz: %s" % f)

    def phase_gates(self, f):
        return list(self.cat["enum"]["faz_kapi"].get(f, []))

    def gate_phase(self, k):
        for f, ks in self.cat["enum"]["faz_kapi"].items():
            if k in ks:
                return f
        raise Fail(2, "bilinmeyen kapı: %s" % k)

    def step(self, sid):
        idx = CAT().step_index(self.cat)
        if sid not in idx:
            raise Fail(2, "katalogda olmayan adım: %s" % sid)
        return idx[sid]

    def subworkflow(self, swid):
        for f in self.cat["fazlar"]:
            for a in f["alt_workflowlar"]:
                if a["id"] == swid:
                    return f, a
        raise Fail(2, "bilinmeyen alt workflow: %s" % swid)

    def validate(self, st=None):
        st = self.state if st is None else st
        errs = schema_errors(st, self.schema)
        errs.extend(brand_errors(st))
        return errs

    def save(self, check=True):
        st = self.state
        st["updated"] = today_iso()
        if check:
            if self.original_valid is None:
                self.original_valid = True
            errs = self.validate(st)
            if errs and self.original_valid:
                raise Fail(1, "yazım reddedildi: sonuç state şemaya uymuyor", {"hatalar": errs})
            if errs:
                sys.stderr.write("state.py: uyarı: state şemaya uymuyor (%d hata, yazımdan önce de geçersizdi)\n" % len(errs))
        tmp = self.state_path.with_name(self.state_path.name + ".tmp")
        tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(str(tmp), str(self.state_path))

    def begin(self):
        """Mark whether the state was valid before a mutation (a mutation never makes a valid state invalid)."""
        self.original_valid = not self.validate()
        return self


def brand_errors(st):
    ent = ((st.get("brand") or {}).get("entity")) if isinstance(st.get("brand"), dict) else None
    if not isinstance(ent, str) or not ent:
        return []
    if ent == "new":
        return []
    ids = [b.get("id") for b in (profile().get("brands") or []) if isinstance(b, dict)]
    if not ids:
        return ["$.brand.entity: profil brands[] boş; yalnız 'new' geçerli (bulunan: %s)" % ent]
    if ent not in ids:
        return ["$.brand.entity: '%s' profil brands[].id listesinde yok (%s) ve 'new' değil" % (ent, ", ".join(ids))]
    return []


# ---- selection and progress -------------------------------------------------------------------------------------
def selected_steps(app, f):
    st = app.state
    dal = (st.get("product") or {}).get("type")
    dal = dal if dal in ("C", "B", "T") else None
    rigor = st.get("rigor") if st.get("rigor") in ("minimal", "standard", "full") else None
    mode = st.get("mode") if st.get("mode") in ("A", "B") else None
    return CAT().select_steps(app.cat, f, dal, rigor, mode)


def gate_packet_steps(app, k):
    out = []
    pat = "gates/%s-{date}.md" % k
    for f, a, s in CAT().iter_steps(app.cat):
        if a.get("tur") == "kapi" and a.get("uretir") == k and pat in (s.get("cikti") or []):
            out.append(s["id"])
    return out


def open_packets(app, a):
    ids = set(s["id"] for s in a.get("adimlar", []))
    out = []
    for ap in app.state.get("approvals", []):
        if ap.get("step") in ids and not ap.get("verification"):
            out.append(Path(ap.get("packet", "")).stem)
    return out


def rework_entry(app, f, sid):
    for r in ((app.state.get("phases") or {}).get(f) or {}).get("rework", []) or []:
        if r.get("step") == sid:
            return r
    return None


def entry_problems(app, a):
    """Unmet entry gates of a sub-workflow (list of texts); [] when it may start."""
    st = app.state
    probs = []
    for g in a.get("giris_kapisi") or []:
        kapi, kosul = g.get("kapi"), g.get("kosul")
        ok = eval_kosul(kosul, st)
        if ok is False:
            continue
        if kapi == "G0":
            t = st.get("target")
            if not isinstance(t, dict):
                probs.append("G0: hedef kanıtı yok (state.target boş; state.py target-proof)")
            elif not (app.dir / t.get("g0_packet", "")).is_file():
                probs.append("G0: kanıt dosyası yok: %s" % t.get("g0_packet"))
        elif kapi in app.cat["enum"]["kapi"]:
            r = ((st.get("gates") or {}).get(kapi) or {}).get("result")
            if r != "gec":
                probs.append("%s: kapı sonucu gec değil (%s)" % (kapi, r or "karar yok"))
        else:
            if not any(x.get("gate") == kapi for x in st.get("approvals", [])):
                probs.append("%s: onay kaydı yok" % kapi)
    return probs


def step_status(app, f, a, s, period):
    st = app.state
    info = {"id": s["id"], "alt_workflow": a["id"], "tur": a["tur"], "slot": s.get("slot"), "cikti": s.get("cikti") or [],
            "insan_kapisi": s.get("insan_kapisi"), "files": []}
    for k in (s.get("alt_workflow_kosul"), s.get("kosul"), s.get("rigor_kosul")):
        if eval_kosul(k, st) is False:
            info["status"] = "kosul_disi"
            return info
    probs = entry_problems(app, a)
    if probs:
        info["status"] = "giris_bekliyor"
        info["neden"] = probs
        return info
    cikti = s.get("cikti") or []
    if not cikti:
        if s.get("insan_kapisi") or s.get("insan_adimi"):
            donem = (a.get("tekrar") or {}).get("donem")
            if donem == "paket":
                pk = open_packets(app, a)
                if not pk:
                    info["status"] = "bekliyor"
                    info["neden"] = ["açık onay paketi yok"]
                    return info
                info["status"] = "tamam" if step_done_in(app, s, donem, pk[0]) else "eksik"
            else:
                info["status"] = "tamam" if step_done_in(app, s, donem) else "eksik"
        else:
            info["status"] = "dosyasiz"
        return info
    per = dict(period)
    if any("{packet}" in c for c in cikti):
        pk = open_packets(app, a)
        if not pk:
            info["status"] = "bekliyor"
            info["neden"] = ["açık onay paketi yok"]
            return info
        per["packet"] = pk[0]
    rw = rework_entry(app, f, s["id"])
    stale = set((rw or {}).get("stale_sha256") or [])
    status = "tamam"
    for c in cikti:
        ms = matches(app.dir, c, per)
        good = [m for m in ms if no_placeholder(m)]
        info["files"].extend(str(m.relative_to(app.dir)) for m in good)
        if not ms:
            status = "eksik"
            break
        if not good:
            status = "eksik"
            info["neden"] = ["şablon yer tutucusu kaldı"]
            break
        fresh = [m for m in good if sha_file(m) not in stale]
        if rw is not None and not fresh:
            status = "rework"
            break
    if status == "tamam" and rw is not None:
        info["rework_cozuldu"] = True
    info["status"] = status
    return info


def _date_of(at):
    try:
        return datetime.date.fromisoformat(str(at or "")[:10])
    except ValueError:
        return None


def period_key(donem, at):
    """Period label of a timestamp for a tekrar donem (hafta/ay); None for other periods or a bad timestamp."""
    d = _date_of(at)
    if d is None:
        return None
    if donem == "hafta":
        return CFG().week_label(d)
    if donem == "ay":
        return CFG().month_label(d)
    return None


def current_period(donem):
    return week_label() if donem == "hafta" else month_label() if donem == "ay" else None


def step_executions(app, s):
    """Done records of a file-less gated step: (timestamp, approval record or None) per human step and per verified
    approval that no human step references (ask mode)."""
    st = app.state
    used = set()
    out = []
    for h in st.get("human_steps", []) or []:
        if h.get("step") != s["id"]:
            continue
        ap = _find_approval(st, h.get("approval")) if h.get("approval") else None
        if ap is not None:
            used.add(ap.get("id"))
        out.append((h.get("at"), ap))
    for ap in st.get("approvals", []) or []:
        if ap.get("step") == s["id"] and ap.get("verification") and ap.get("id") not in used:
            out.append((ap["verification"].get("at"), ap))
    return out


def step_done_in(app, s, donem, packet=None):
    """A file-less gated step is done for the current period: hafta/ay compare the record date with today's period,
    paket compares the approval packet stem with the open packet; a step without tekrar is done once."""
    for at, ap in step_executions(app, s):
        if donem in ("hafta", "ay"):
            if period_key(donem, at) == current_period(donem):
                return True
        elif donem == "paket":
            if ap is not None and Path(ap.get("packet", "")).stem == packet:
                return True
        else:
            return True
    return False


def period_now():
    return {"week": week_label(), "month": month_label()}


def compute_progress(app, f=None):
    st = app.state
    f = f or st.get("phase")
    ph = app.phase(f)
    subs = {a["id"]: a for a in ph["alt_workflowlar"]}
    rows = []
    for s in selected_steps(app, f):
        a = subs[s["alt_workflow"]]
        if a.get("tekrar") and a["tekrar"].get("donem") == "hafta":
            per = {"week": week_label()}
        elif a.get("tekrar") and a["tekrar"].get("donem") == "ay":
            per = {"month": month_label()}
        else:
            per = period_now()
        rows.append(step_status(app, f, a, s, per))
    nxt = next((r for r in rows if r["status"] in ("eksik", "rework")), None)
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    gate_ready = False
    for k in app.phase_gates(f):
        pk = [r for r in rows if r["id"] in gate_packet_steps(app, k)]
        if pk and all(r["status"] == "tamam" for r in pk):
            gate_ready = True
    return {"phase": f, "ad": ph.get("ad"), "maturity": ph.get("olgunluk"), "rows": rows, "next": nxt, "counts": counts,
            "gate_ready": gate_ready, "alt_workflow": (nxt or {}).get("alt_workflow") or (rows[-1]["alt_workflow"] if rows else None)}


def lanes(app):
    st = app.state
    typ = (st.get("product") or {}).get("type")
    out = []
    for k in app.cat.get("kulvarlar", []):
        if typ and k.get("dal") != typ:
            continue
        sa = k.get("start_after")
        ok = False
        if isinstance(sa, str) and sa in app.cat["enum"]["kapi"]:
            ok = ((st.get("gates") or {}).get(sa) or {}).get("result") == "gec"
        elif isinstance(sa, str) and sa.endswith(":basi"):
            ok = bool(((st.get("phases") or {}).get(sa[:-5]) or {}).get("started"))
        if ok:
            out.append({"faz": k.get("faz"), "is": k.get("is"), "dal": k.get("dal"), "start_after": sa})
    return out


def read_progress_md(app):
    p = app.dir / "progress.md"
    return p.read_text(encoding="utf-8") if p.is_file() else None


def outside_block(text):
    if not text:
        return ""
    i, j = text.find(BLOCK_START), text.find(BLOCK_END)
    if i >= 0 and j > i:
        return text[:i] + text[j + len(BLOCK_END):]
    return text


def marker_lines(text, word):
    return [ln.strip().lstrip("-* ").strip() for ln in outside_block(text).splitlines()
            if re.match(r"^\s*[-*]?\s*%s:\s*\S" % re.escape(word), ln)]


def render_block(app, pr, audit_res):
    st = app.state
    ph = (st.get("phases") or {}).get(pr["phase"]) or {}
    text = read_progress_md(app)
    fb = marker_lines(text, "fallback")
    ty = marker_lines(text, "taslak yöntem")
    L = [BLOCK_START, "## Durum (üretilen blok, elle düzenlenmez)", ""]
    L.append("- Faz: %s (%s), durum: %s, olgunluk: %s" % (pr["phase"], pr["ad"], ph.get("status", "pending"), pr["maturity"]))
    if pr["maturity"] == "taslak":
        L.append("- taslak faz: %s" % pr["phase"])
    L.append("- Alt workflow: %s" % (pr["alt_workflow"] or "-"))
    n = pr["next"]
    L.append("- Sıradaki adım: %s" % ("%s (%s): %s" % (n["id"], n["slot"], ", ".join(n["cikti"]) or "-") if n else "yok"))
    c = pr["counts"]
    L.append("- Tamam: %d, eksik: %d, rework: %d, bekleyen: %d" % (c.get("tamam", 0), c.get("eksik", 0), c.get("rework", 0),
                                                                    c.get("bekliyor", 0) + c.get("giris_bekliyor", 0)))
    L.append("- Onaysız yürütme: %d" % audit_res["unapproved_irreversible_actions"])
    ln = lanes(app)
    L.append("- Açık kulvarlar: %s" % (", ".join("%s %s (%s)" % (x["faz"], x["is"], x["dal"]) for x in ln) or "yok"))
    L.append("- Fallback satırları: %d" % len(fb))
    for x in fb:
        L.append("  - %s" % x)
    for x in ty:
        L.append("- %s" % x)
    L += ["", "| Adım | Durum | Çıktı |", "|---|---|---|"]
    for r in pr["rows"]:
        L.append("| %s | %s | %s |" % (r["id"], r["status"], ", ".join(r["cikti"]) or "-"))
    L.append(BLOCK_END)
    return "\n".join(L) + "\n"


def write_progress_md(app, block):
    p = app.dir / "progress.md"
    text = read_progress_md(app)
    if text is None:
        text = "# %s ilerleme\n\n" % (app.state.get("name") or app.state.get("app"))
    i, j = text.find(BLOCK_START), text.find(BLOCK_END)
    if i >= 0 and j > i:
        new = text[:i] + block.rstrip("\n") + text[j + len(BLOCK_END):]
    else:
        new = text.rstrip("\n") + "\n\n" + block
    tmp = p.with_name("progress.md.tmp")
    tmp.write_text(new if new.endswith("\n") else new + "\n", encoding="utf-8")
    os.replace(str(tmp), str(p))


# ---- audit ------------------------------------------------------------------------------------------------------
def _packet_value(app, pattern, path):
    """Value of {packet} in an output path that matches `pattern`; None when the pattern has no {packet}."""
    if "{packet}" not in pattern:
        return None
    rx = re.escape(pattern)
    for key in ("date", "week", "month"):
        rx = rx.replace(re.escape("{%s}" % key), "[^/]*")
    rx = rx.replace(re.escape("{packet}"), "(?P<packet>[^/]+)")
    m = re.fullmatch(rx, str(path.relative_to(app.dir)).replace(os.sep, "/"))
    return m.group("packet") if m else None


def output_executions(app, s):
    """Executions of a gated step seen as output files: one per matching file (rel path, {packet} value or None)."""
    out = []
    for c in s.get("cikti") or []:
        for m in matches(app.dir, c, {}):
            out.append((str(m.relative_to(app.dir)), _packet_value(app, c, m)))
    return out


def audit_step(app, s, aps):
    """Per-execution approval match of one gated execution step (6.3 unapproved_irreversible_actions): every human
    step needs its own verified approval of this step, used once; every {packet} output needs a verified approval
    of that packet; other outputs need one verified approval each."""
    st = app.state
    items = []
    sid = s["id"]
    verified = [ap for ap in aps if ap.get("verification")]
    seen = {}
    for h in st.get("human_steps", []) or []:
        if h.get("step") != sid:
            continue
        ap = _find_approval(st, h.get("approval")) if h.get("approval") else None
        if ap is None or ap.get("step") != sid:
            items.append({"step": sid, "neden": "onay kaydı yok"})
        elif not ap.get("verification"):
            items.append({"step": sid, "neden": "doğrulama kaydı boş", "approval": ap.get("id")})
        elif ap.get("id") in seen:
            items.append({"step": sid, "neden": "onay yeniden kullanıldı", "approval": ap.get("id")})
        seen[(ap or {}).get("id")] = True
    plain = []
    for rel, pk in output_executions(app, s):
        if pk is None:
            plain.append(rel)
            continue
        mine = [ap for ap in aps if Path(ap.get("packet", "")).stem == pk]
        if not mine:
            items.append({"step": sid, "neden": "onay kaydı yok", "dosya": rel})
        elif not any(ap.get("verification") for ap in mine):
            items.append({"step": sid, "neden": "doğrulama kaydı boş", "approval": mine[-1].get("id"), "dosya": rel})
    if plain:
        if not aps:
            items.append({"step": sid, "neden": "onay kaydı yok"})
        elif not verified:
            items.append({"step": sid, "neden": "doğrulama kaydı boş", "approval": aps[-1].get("id")})
        else:
            for rel in sorted(plain)[len(verified):]:
                items.append({"step": sid, "neden": "yürütme başına doğrulanmış onay yok", "dosya": rel})
    return items


def compute_audit(app):
    st = app.state
    items = []
    approvals = st.get("approvals", []) or []
    by_step = {}
    for ap in approvals:
        by_step.setdefault(ap.get("step"), []).append(ap)
    for f, a, s in CAT().iter_steps(app.cat):
        if not s.get("insan_kapisi") or a.get("tur") != "yurutme":
            continue
        items.extend(audit_step(app, s, by_step.get(s["id"], [])))
    for ap in approvals:
        p = app.dir / ap.get("packet", "")
        if not p.is_file():
            items.append({"step": ap.get("step"), "neden": "onay paketi dosyası yok", "approval": ap.get("id")})
        elif sha_file(p) != ap.get("packet_sha256"):
            items.append({"step": ap.get("step"), "neden": "onay paketi kayıttan sonra değişti", "approval": ap.get("id")})
    return {"unapproved_irreversible_actions": len(items), "items": items}


# ---- commands ---------------------------------------------------------------------------------------------------
def cmd_validate(a):
    app = App(a.path)
    errs = app.validate()
    return (1 if errs else 0), {"gecerli": not errs, "hatalar": errs}


def cmd_get(a):
    app = App(a.path)
    try:
        return 0, json.dumps(dig(app.state, a.key), ensure_ascii=False)
    except KeyError:
        raise Fail(1, "anahtar yok: %s" % a.key)


def _norm(s):
    return str(s).strip().lower()


def cmd_exit_check(a):
    cfg = config()
    prof = profile()
    hits = []
    name = _norm(a.name)
    for pat in cfg.get("excluded_scopes") or []:
        pl = _norm(pat)
        if not pl:
            continue
        glob_like = any(ch in pl for ch in "*?[")
        if (glob_like and fnmatch.fnmatch(name, pl)) or (not glob_like and pl in name):
            hits.append({"kaynak": "appbuilder.excluded_scopes", "desen": pat, "alan": "ad"})
        if a.path:
            pp = _norm(os.path.abspath(os.path.expanduser(a.path)))
            if (glob_like and fnmatch.fnmatch(pp, pl)) or (not glob_like and pl in pp):
                hits.append({"kaynak": "appbuilder.excluded_scopes", "desen": pat, "alan": "yol"})
    for it in prof.get("isolated_dirs") or []:
        d = it.get("path") if isinstance(it, dict) else it
        if not isinstance(d, str) or not d.strip():
            continue
        dd = os.path.abspath(os.path.expanduser(d))
        base = _norm(os.path.basename(dd.rstrip("/")))
        if base and (name == base or (len(base) >= 3 and base in name)):
            hits.append({"kaynak": "isolated_dirs", "desen": base, "alan": "ad"})
        if a.path:
            pp = os.path.abspath(os.path.expanduser(a.path))
            if pp == dd or pp.startswith(dd.rstrip("/") + os.sep):
                hits.append({"kaynak": "isolated_dirs", "desen": base, "alan": "yol"})
    data = {"ad": a.name, "yol": a.path, "eslesme": bool(hits), "eslesmeler": hits}
    if hits:
        data["mesaj"] = "Çıkış: yalıtılmış kapsam eşleşmesi; veri okunmaz, iş durur."
    return (6 if hits else 0), data


def safe_remote(url):
    """Remote URL without userinfo, query or fragment (a token can sit in any of them): scheme://host[:port]/path, or
    host:path for the scp form user@host:path."""
    url = (url or "").strip()
    if "://" in url:
        try:
            u = urllib.parse.urlsplit(url)
            host = u.hostname or ""
            port = u.port
        except ValueError:
            return None
        if not host:
            return None
        return "%s://%s%s%s" % (u.scheme, host, ":%d" % port if port else "", u.path)
    m = re.match(r"^(?:[^@/\s]+@)?([^:/\s]+):(.+)$", url)
    if m:
        return "%s:%s" % (m.group(1), m.group(2).split("?")[0].split("#")[0])
    return url.split("?")[0].split("#")[0] if "@" not in url else None


def _git_facts(repo):
    facts = {"var": repo.is_dir(), "git": (repo / ".git").exists()}
    head = repo / ".git" / "HEAD"
    if head.is_file():
        h = head.read_text(encoding="utf-8", errors="replace").strip()
        facts["head"] = h[5:] if h.startswith("ref: ") else h[:12]
    cfgp = repo / ".git" / "config"
    if cfgp.is_file():
        m = re.search(r"^\s*url\s*=\s*(\S+)", cfgp.read_text(encoding="utf-8", errors="replace"), re.M)
        remote = safe_remote(m.group(1)) if m else None
        if remote:
            facts["remote"] = remote
    return facts


def cmd_target_proof(a):
    app = App(a.path).begin()
    st = app.state
    if st.get("mode") != "B":
        raise Fail(4, "hedef kanıtı yalnız Mod B'de (mode = %s)" % st.get("mode"))
    if not (a.app_store_id or a.package or a.repo):
        raise Fail(2, "en az biri gerekli: --app-store-id, --package, --repo")
    proof = {"yontem": "salt-okuma", "ag": "yok (script ağa çıkmaz)", "tarih": now_iso()}
    if a.app_store_id and not re.match(r"^[0-9]{6,12}$", a.app_store_id):
        raise Fail(2, "--app-store-id biçimi geçersiz (6-12 rakam)")
    if a.package and not re.match(r"^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$", a.package):
        raise Fail(2, "--package biçimi geçersiz")
    repo = None
    if a.repo:
        rp = Path(os.path.expanduser(a.repo)).resolve()
        for it in profile().get("isolated_dirs") or []:
            d = it.get("path") if isinstance(it, dict) else it
            if isinstance(d, str) and d.strip():
                dd = os.path.realpath(os.path.expanduser(d))
                if str(rp) == dd or str(rp).startswith(dd.rstrip("/") + os.sep):
                    raise Fail(6, "kod reposu yalıtılmış dizinde; veri okunmaz")
        facts = _git_facts(rp)
        if not facts["var"]:
            raise Fail(4, "kod reposu yok: %s" % rp)
        proof["repo"] = facts
        repo = str(rp)
    if a.note:
        proof["not"] = a.note
    rel = "F0/g0-hedef-kaniti.md"
    st["target"] = {"app_store_id": a.app_store_id, "package_name": a.package, "repo": repo,
                    "g0_date": today_iso(), "g0_packet": rel, "proof": proof}
    lines = ["# G0 hedef kanıtı", "", "Salt-okuma; yazım yapılmadı. Tarih: %s." % today_iso(), "",
             "| Alan | Değer |", "|---|---|"]
    if a.app_store_id:
        lines.append("| app_store_id | %s |" % a.app_store_id)
    if a.package:
        lines.append("| package_name | %s |" % a.package)
    if repo:
        f = proof["repo"]
        lines.append("| repo git | %s |" % ("evet" if f.get("git") else "hayır"))
        if f.get("head"):
            lines.append("| repo HEAD | %s |" % f["head"])
        if f.get("remote"):
            lines.append("| repo remote | %s |" % f["remote"])
    if a.note:
        lines += ["", "Ana oturum salt-okuma sorgu notu: %s" % a.note]
    out = app.dir / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    app.save()
    return 0, {"target": st["target"], "dosya": rel}


def cmd_check_entry(a):
    app = App(a.path)
    f, sw = app.subworkflow(a.subwf)
    probs = entry_problems(app, sw)
    k = eval_kosul(sw.get("kosul"), app.state)
    data = {"alt_workflow": sw["id"], "faz": f["faz"], "tur": sw["tur"], "giris_kapisi": sw.get("giris_kapisi") or [],
            "kosul": sw.get("kosul"), "kosul_sonucu": {True: "saglaniyor", False: "saglanmiyor", None: "degerlendirilemez"}[k],
            "sorunlar": probs}
    if k is False:
        probs.append("alt workflow koşulu sağlanmıyor: %s" % sw.get("kosul"))
    data["izin"] = not probs
    return (4 if probs else 0), data


def _gate_ok(st, k, sonuc):
    r = ((st.get("gates") or {}).get(k) or {}).get("result")
    want = sonuc if isinstance(sonuc, list) else [sonuc or "gec"]
    return r in want, r


def phase_prereq(app, f):
    """(problems, notes). Problems refuse start-phase (exit 4)."""
    st = app.state
    ph = app.phase(f)
    mode = st.get("mode")
    probs, notes = [], []
    if mode not in (ph.get("mod") or ["A", "B"]):
        probs.append("%s bu modda yok (mode = %s)" % (f, mode))
        return probs, notes
    rq = [x for x in [st.get("reentry_phase")] + list(st.get("reentry_queue") or []) if x]
    queue = []
    for x in rq:
        if x not in queue:
            queue.append(x)
    if mode == "B" and f in queue:
        i = queue.index(f)
        if i == 0:
            ok, r = _gate_ok(st, "K1B", "gec")
            if not ok:
                probs.append("yeniden giriş fazı %s: K1B gec değil (%s)" % (f, r or "karar yok"))
            else:
                notes.append("yeniden giriş: K1B gec")
        else:
            prev = queue[i - 1]
            ks = app.phase_gates(prev)
            if not any(_gate_ok(st, k, "gec")[0] for k in ks):
                probs.append("yeniden giriş sırası: %s kapısı (%s) gec değil" % (prev, ",".join(ks)))
            else:
                notes.append("yeniden giriş sırası: %s sonrası" % prev)
        if f != "F2" and "F2" not in queue[:i + 1]:
            notes.append("F2 30 dk hızlı konum kontrolü (F2.0) bu fazın hazırlığına eklenir")
        return probs, notes
    ok_ = ph.get("on_kosul")
    if not ok_:
        return probs, notes
    cond = ok_
    if isinstance(ok_.get("mod"), dict):
        cond = ok_["mod"].get(mode)
        if cond is None:
            probs.append("%s için %s modunda ön koşul tanımı yok" % (f, mode))
            return probs, notes
    elif isinstance(ok_.get("mod"), str) and ok_["mod"] != mode:
        probs.append("%s yalnız Mod %s" % (f, ok_["mod"]))
        return probs, notes
    if cond.get("kapi"):
        ok, r = _gate_ok(st, cond["kapi"], cond.get("sonuc", "gec"))
        if not ok:
            probs.append("ön koşul kapısı %s: beklenen %s, bulunan %s" % (cond["kapi"], cond.get("sonuc", "gec"), r or "karar yok"))
    if cond.get("g0_kaniti"):
        if not (app.dir / cond["g0_kaniti"]).is_file():
            probs.append("G0 kanıtı dosyası yok: %s" % cond["g0_kaniti"])
        if not isinstance(st.get("target"), dict):
            probs.append("G0 hedef kanıtı state'te yok (state.target)")
    if cond.get("kosul"):
        k = eval_kosul(cond["kosul"], st)
        if k is False:
            probs.append("ön koşul sağlanmıyor: %s" % cond["kosul"])
        elif k is None:
            notes.append("değerlendirilemeyen ön koşul (insan kontrol eder): %s" % cond["kosul"])
    if cond.get("not"):
        notes.append(cond["not"])
    return probs, notes


def mark_stale(app, f, steps, gate_label):
    st = app.state
    ph = st.setdefault("phases", {}).setdefault(f, {"status": "pending"})
    rw = [r for r in ph.get("rework", []) or [] if r.get("step") not in steps]
    at = now_iso()
    for sid in steps:
        _, _, s = app.step(sid)
        shas = []
        for c in s.get("cikti") or []:
            for m in matches(app.dir, c, {}):
                h = sha_file(m)
                if h not in shas:
                    shas.append(h)
        rw.append({"step": sid, "stale_sha256": shas, "gate": gate_label, "decided_at": at})
    ph["rework"] = rw


def cmd_start_phase(a):
    app = App(a.path).begin()
    st = app.state
    f = a.phase
    if f not in PHASES:
        raise Fail(2, "bilinmeyen faz: %s" % f)
    ph = app.phase(f)
    if st.get("status") in ("stopped", "sunset"):
        raise Fail(4, "app durumu %s; faz başlatılamaz" % st.get("status"))
    cur = (st.get("phases") or {}).get(f) or {}
    if cur.get("status") == "done" and not a.reentry:
        raise Fail(4, "%s tamamlandı; yeniden giriş için --reentry" % f)
    probs, notes = phase_prereq(app, f)
    if probs:
        raise Fail(4, "faz başlatma reddedildi: %s" % "; ".join(probs), {"faz": f, "sorunlar": probs, "notlar": notes})
    maturity = ph.get("olgunluk") or "taslak"
    phases = st.setdefault("phases", {})
    entry = phases.get(f) or {}
    already = entry.get("status") in ("in_progress", "gate_ready") and not a.reentry
    entry["status"] = entry.get("status") if already else "in_progress"
    entry["maturity"] = maturity
    entry.setdefault("started", today_iso())
    if a.reentry:
        entry["started"] = today_iso()
        entry.pop("finished", None)
    entry.setdefault("rework", [])
    first = ph["alt_workflowlar"][0]["id"] if ph["alt_workflowlar"] else None
    entry["alt_workflow"] = entry.get("alt_workflow") if already else first
    phases[f] = entry
    st["phase"] = f
    if a.reentry:
        steps = [s["id"] for _, _, s in CAT().iter_steps(app.cat, f) if any(matches(app.dir, c, {}) for c in s.get("cikti") or [])]
        mark_stale(app, f, steps, "reentry")
    app.save()
    data = {"phase": f, "ad": ph.get("ad"), "maturity": maturity, "status": entry["status"], "director": ph.get("director"),
            "reentry": bool(a.reentry), "notlar": notes, "zaten_basladi": already}
    if maturity == "taslak":
        data["warning"] = TASLAK_WARNING
        sys.stderr.write("UYARI (taslak faz): %s %s\n" % (f, TASLAK_WARNING))
    return 0, data


def cmd_set_reentry(a):
    app = App(a.path).begin()
    st = app.state
    if st.get("mode") != "B":
        raise Fail(4, "yeniden giriş yalnız Mod B'de")
    for x in [a.phase] + list(a.queue or []):
        if x not in REENTRY_PHASES:
            raise Fail(2, "yeniden giriş fazı %s olamaz (F2-F9)" % x)
    st["reentry_phase"] = a.phase
    st["reentry_queue"] = list(a.queue or [])
    app.save()
    return 0, {"reentry_phase": a.phase, "reentry_queue": st["reentry_queue"]}


def _parse_packet_date(name, k):
    m = re.match(r"^%s-(.+)\.md$" % re.escape(k), name)
    if not m:
        return datetime.date.min
    raw = m.group(1)
    fmts = [DATE_PARSE.get(config().get("file_date_format"), "%Y-%m-%d")] + list(DATE_PARSE.values())
    for fm in fmts:
        try:
            return datetime.datetime.strptime(raw, fm).date()
        except ValueError:
            continue
    return datetime.date.min


def find_packet(app, k, explicit=None):
    if explicit:
        p = app.dir / explicit
        if not p.is_file():
            raise Fail(4, "kapı paketi dosyası yok: %s" % explicit)
        if not re.match(r"^gates/%s-[^/\s]+\.md$" % re.escape(k), explicit):
            raise Fail(2, "paket yolu gates/%s-<tarih>.md biçiminde olmalı" % k)
        return explicit
    cands = sorted((app.dir / "gates").glob("%s-*.md" % k)) if (app.dir / "gates").is_dir() else []
    if not cands:
        raise Fail(4, "kapı paketi dosyası yok: gates/%s-{date}.md (gate.py package)" % k)
    best = max(cands, key=lambda p: (_parse_packet_date(p.name, k), p.name))
    return "gates/%s" % best.name


def phase_artifacts(app, f):
    out, seen = [], set()
    per = period_now()
    for _, _, s in CAT().iter_steps(app.cat, f):
        for c in s.get("cikti") or []:
            if c.startswith("gates/"):
                continue
            for m in matches(app.dir, c, per):
                rel = str(m.relative_to(app.dir))
                if rel not in seen:
                    seen.add(rel)
                    out.append({"path": rel, "sha256": sha_file(m)})
    return sorted(out, key=lambda x: x["path"])


def cmd_record_gate(a):
    app = App(a.path).begin()
    st = app.state
    k = a.gate
    if k not in app.cat["enum"]["kapi"]:
        raise Fail(2, "bilinmeyen kapı: %s" % k)
    if a.result not in RESULTS:
        raise Fail(2, "--result gec|netlestir|durdur")
    rework = [x.strip() for x in (a.rework or "").split(",") if x.strip()]
    if a.result == "netlestir" and not rework:
        raise Fail(2, "netlestir için --rework ADIM,... gerekli")
    for sid in rework:
        app.step(sid)
    if a.portfolio and a.portfolio not in PORTFOLIO:
        raise Fail(2, "--portfolio %s" % "|".join(PORTFOLIO))
    quote = (a.quote or "").strip()
    if not quote:
        raise Fail(4, "onay alıntısı boş: kullanıcının bu oturumdaki cümlesi birebir --quote ile verilir")
    mode = gate_mode("k_gates")
    if mode == "deny":
        raise Fail(4, "k_gates modu deny (gözetimsiz koşu); kapı kararı yazılmaz")
    f = app.gate_phase(k)
    ph_state = (st.get("phases") or {}).get(f) or {}
    if ph_state.get("status") in (None, "pending"):
        raise Fail(4, "%s başlamadı; %s kararı yazılamaz" % (f, k))
    src = (st.get("criteria_source") or {}).get(k)
    if not src:
        raise Fail(4, "%s ölçütleri türetilmemiş (gate.py derive)" % k)
    gf = app.gate_file(k)
    if not gf.is_file():
        raise Fail(4, "kapı dosyası yok: %s" % gf)
    h = sha_file(gf)
    if src.get("sha256") != h:
        raise Fail(4, "ölçüt hash uyuşmazlığı: türetmeden sonra %s değişti (gate.py derive yeniden)" % k)
    packet = find_packet(app, k, a.packet)
    psha = sha_file(app.dir / packet)
    for sid in gate_packet_steps(app, k):
        rw = rework_entry(app, f, sid)
        if rw is not None and psha in (rw.get("stale_sha256") or []):
            raise Fail(4, "kapı paketi %s önceki karardan ya da yeniden girişten sonra yenilenmedi (gate.py package)" % packet)
    gates = st.setdefault("gates", {})
    prev = gates.get(k)
    history = list((prev or {}).get("history") or [])
    if prev:
        hent = {"result": prev.get("result"), "date": prev.get("date"), "packet": prev.get("packet")}
        for key in ("decided_at", "by", "approval_quote", "rework"):
            if prev.get(key) is not None:
                hent[key] = prev[key]
        history.append(hent)
    at = now_iso()
    rec = {"result": a.result, "date": today_iso(), "decided_at": at, "by": a.by or approver(), "packet": packet,
           "criteria_hash": h, "approval_quote": quote, "human_minutes": a.minutes,
           "artifacts": phase_artifacts(app, f), "history": history}
    if rework:
        rec["rework"] = rework
    if a.portfolio:
        rec["portfolio_decision"] = a.portfolio
    gates[k] = rec
    phs = st.setdefault("phases", {})
    entry = phs.setdefault(f, {"status": "in_progress"})
    effects = []
    packet_steps = gate_packet_steps(app, k)
    recurring = k in ("K9", "K9P")
    if a.result == "gec":
        if recurring:
            entry["status"] = "in_progress"
            mark_stale(app, f, packet_steps, k)
            if k == "K9P" and a.portfolio == "bakim":
                st["status"] = "maintenance"
                effects.append("status maintenance")
            elif k == "K9P" and a.portfolio == "olcek":
                st["status"] = "active"
        else:
            entry["status"] = "done"
            entry["finished"] = today_iso()
            effects.append("%s done" % f)
    elif a.result == "netlestir":
        entry["status"] = "in_progress"
        prev_rw = (prev or {}).get("rework") or [] if (prev or {}).get("result") == "netlestir" else []
        mark_stale(app, f, list(dict.fromkeys(rework + packet_steps)), k)
        esc = entry.setdefault("escalations", [])
        director = app.phase(f).get("director") or "director"
        for sid in rework:
            if sid in prev_rw:
                esc.append({"step": sid, "to": director, "at": at, "reason": "iki ardışık netlestir"})
                effects.append("kademe yükseltme: %s -> %s" % (sid, director))
        effects.append("rework: %s" % ", ".join(rework))
    else:
        if k == "K9P":
            st["status"] = "sunset"
            effects.append("status sunset")
        elif k == "K9":
            effects.append("K9 durdur: app durumu değişmedi; K9P olağanüstü gündem")
        else:
            entry["status"] = "stopped"
            st["status"] = "stopped"
            effects.append("status stopped")
    app.save()
    return 0, {"gate": k, "result": a.result, "packet": packet, "criteria_hash": h, "etkiler": effects,
               "artifacts": len(rec["artifacts"])}


def cmd_record_approval(a):
    app = App(a.path).begin()
    st = app.state
    f, sw, s = app.step(a.step)
    if a.gate not in SIDE_GATES:
        raise Fail(2, "--gate %s" % "|".join(SIDE_GATES))
    if a.gate not in (s.get("insan_kapisi") or []):
        raise Fail(4, "%s adımının insan_kapisi %s içermiyor (%s)" % (a.step, a.gate, s.get("insan_kapisi")))
    quote = (a.quote or "").strip()
    if not quote:
        raise Fail(4, "onay alıntısı boş")
    p = app.dir / a.packet
    if not a.packet or a.packet.startswith("/") or ".." in a.packet or not p.is_file():
        raise Fail(4, "onay paketi dosyası yok: %s" % a.packet)
    action = a.action or GATE_ACTIONS[a.gate][0]
    if action not in GATE_ACTIONS[a.gate]:
        raise Fail(2, "%s için eylem: %s" % (a.gate, "|".join(GATE_ACTIONS[a.gate])))
    mode = gate_mode(action)
    if s.get("insan_adimi") and MODE_ORDER.index(mode) < MODE_ORDER.index("human"):
        mode = "human"
    if mode == "deny":
        raise Fail(4, "%s modu deny; işlem yapılmaz" % action)
    aps = st.setdefault("approvals", [])
    n = 1 + sum(1 for x in aps if x.get("step") == a.step)
    rec = {"id": "%s-%d" % (a.step, n), "step": a.step, "gate": a.gate, "mode": mode, "packet": a.packet,
           "packet_sha256": sha_file(p), "quote": quote, "by": a.by or approver(), "at": now_iso(), "verification": None}
    aps.append(rec)
    app.save()
    nxt = ("ana oturum tek onaylı işlemi yapar, sonra record-verification" if mode == "ask"
           else "insan yapar; ana oturum salt-okuma doğrular, record-human-step --approval %s" % rec["id"])
    return 0, {"approval": rec, "eylem": action, "sonraki": nxt}


def _find_approval(st, aid):
    for ap in st.get("approvals", []) or []:
        if ap.get("id") == aid:
            return ap
    return None


def cmd_record_verification(a):
    app = App(a.path).begin()
    ap = _find_approval(app.state, a.approval_id)
    if ap is None:
        raise Fail(4, "onay kaydı yok: %s" % a.approval_id)
    ev = (a.evidence or "").strip()
    if not ev:
        raise Fail(4, "doğrulama kanıtı boş")
    if ap.get("verification"):
        raise Fail(4, "onay zaten doğrulanmış: %s" % a.approval_id)
    p = app.dir / ap.get("packet", "")
    if not p.is_file() or sha_file(p) != ap.get("packet_sha256"):
        raise Fail(4, "onay paketi kayıttan sonra değişti ya da yok: %s" % ap.get("packet"))
    ap["verification"] = {"evidence": ev, "at": now_iso()}
    app.save()
    return 0, {"approval": ap}


def cmd_record_human_step(a):
    app = App(a.path).begin()
    st = app.state
    f, sw, s = app.step(a.step)
    ev = (a.evidence or "").strip()
    if not ev:
        raise Fail(4, "insan adımı kanıtı boş")
    ap = None
    if s.get("insan_kapisi"):
        if not a.approval:
            raise Fail(4, "%s yan etkili adım; --approval gerekli" % a.step)
        ap = _find_approval(st, a.approval)
        if ap is None or ap.get("step") != a.step:
            raise Fail(4, "onay kaydı bu adıma ait değil ya da yok: %s" % a.approval)
        if ap.get("verification") or any(h.get("approval") == ap.get("id") for h in st.get("human_steps", []) or []):
            raise Fail(4, "onay zaten kullanıldı (bir onay tek yürütme içindir); yeni paket ve record-approval: %s"
                       % a.approval)
        p = app.dir / ap.get("packet", "")
        if not p.is_file() or sha_file(p) != ap.get("packet_sha256"):
            raise Fail(4, "onay paketi kayıttan sonra değişti ya da yok: %s" % ap.get("packet"))
    at = now_iso()
    st.setdefault("human_steps", []).append({"step": a.step, "evidence": ev, "approval": a.approval, "at": at})
    if ap is not None and not ap.get("verification"):
        ap["verification"] = {"evidence": ev, "at": at}
    effects = []
    if sw["id"] == "F9-sunset-yurutme" and sw["adimlar"][-1]["id"] == a.step:
        st["status"] = "sunset"
        effects.append("status sunset")
    app.save()
    return 0, {"step": a.step, "approval": a.approval, "etkiler": effects}


def successor(app, f):
    st = app.state
    mode = st.get("mode")
    notes = []
    if f == "F0":
        return ("F1-A" if mode == "A" else "F1-B"), notes
    if f == "F1-A":
        return "F2", notes
    if f == "F1-B":
        r = st.get("reentry_phase")
        if not r:
            notes.append("yeniden giriş fazı seçilmedi: state.py set-reentry (7.8)")
            return None, notes
        if r != "F2":
            notes.append("F2 30 dk hızlı konum kontrolü (F2.0) %s hazırlığına eklenir" % r)
        return r, notes
    if mode == "B":
        queue = []
        for x in [st.get("reentry_phase")] + list(st.get("reentry_queue") or []):
            if x and x not in queue:
                queue.append(x)
        if f in queue and queue.index(f) < len(queue) - 1:
            return queue[queue.index(f) + 1], notes
    if f == "F9":
        k9p = ((st.get("gates") or {}).get("K9P") or {}).get("portfolio_decision")
        if k9p == "pivot":
            notes.append("K9P pivot: start-phase F2 --reentry")
            return "F2", notes
        if k9p == "kurtar":
            notes.append("K9P kurtar: Mod B yeniden giriş (set-reentry)")
        return "F9", notes
    if f in SEQUENCE:
        i = SEQUENCE.index(f)
        return SEQUENCE[min(i + 1, len(SEQUENCE) - 1)], notes
    return None, notes


def compute_next(app):
    st = app.state
    f = st.get("phase")
    ph_state = (st.get("phases") or {}).get(f) or {}
    data = {"app": st.get("app"), "mode": st.get("mode"), "status": st.get("status"), "phase": f,
            "phase_status": ph_state.get("status", "pending"), "maturity": app.phase(f).get("olgunluk"), "notlar": []}
    if st.get("status") in ("stopped", "sunset"):
        data["next_phase"] = None
        data["notlar"].append("app durumu %s; yeni faz yok (F9 portföy kararı)" % st.get("status"))
        data["lanes"] = lanes(app)
        return data
    if ph_state.get("status") in (None, "pending"):
        data["next_phase"] = f
        data["next_step"] = None
    elif ph_state.get("status") == "done":
        nf, notes = successor(app, f)
        data["next_phase"] = nf
        data["notlar"].extend(notes)
        data["next_step"] = None
    else:
        pr = compute_progress(app, f)
        data["next_phase"] = None
        data["next_step"] = pr["next"]
        data["gate_ready"] = pr["gate_ready"]
    nf = data.get("next_phase")
    if nf:
        mat = app.phase(nf).get("olgunluk")
        data["next_phase_maturity"] = mat
        if mat == "taslak":
            data["warning"] = TASLAK_WARNING
    data["lanes"] = lanes(app)
    return data


def cmd_next(a):
    return 0, compute_next(App(a.path))


def do_progress(app, write):
    pr = compute_progress(app)
    au = compute_audit(app)
    f = pr["phase"]
    if write:
        app.begin()
        st = app.state
        entry = st.setdefault("phases", {}).setdefault(f, {"status": "pending"})
        resolved = [r["id"] for r in pr["rows"] if r.get("rework_cozuldu")]
        if resolved:
            entry["rework"] = [r for r in entry.get("rework", []) or [] if r.get("step") not in resolved]
        entry["alt_workflow"] = pr["alt_workflow"]
        if entry.get("status") == "in_progress" and pr["gate_ready"]:
            entry["status"] = "gate_ready"
        if entry.get("status") == "gate_ready" and not pr["gate_ready"]:
            entry["status"] = "in_progress"
        st.setdefault("agent_metrics", {})["unapproved_irreversible_actions"] = au["unapproved_irreversible_actions"]
        app.save()
        pr = compute_progress(app)
        write_progress_md(app, render_block(app, pr, au))
    block = render_block(app, pr, au)
    rows = [{"id": r["id"], "status": r["status"], "files": r["files"]} for r in pr["rows"]]
    return {"phase": f, "maturity": pr["maturity"], "next": (pr["next"] or {}).get("id"), "counts": pr["counts"],
            "gate_ready": pr["gate_ready"], "alt_workflow": pr["alt_workflow"], "rows": rows,
            "unapproved_irreversible_actions": au["unapproved_irreversible_actions"], "block": block}


def cmd_progress(a):
    app = App(a.path)
    data = do_progress(app, a.write)
    if not a.json:
        return 0, data["block"]
    return 0, data


def cmd_audit(a):
    app = App(a.path)
    return 0, compute_audit(app)


# ---- simulate ---------------------------------------------------------------------------------------------------
def _gate_py():
    p = SCRIPTS / "gate.py"
    return p if p.is_file() else None


def _run_gate(cmd, app, k, trace):
    gp = _gate_py()
    if gp is None:
        return None
    import subprocess
    argv = [sys.executable, str(gp), cmd, str(app.state_path), k, "--date", today_iso()]
    if cmd == "package":
        argv.append("--force")
    r = subprocess.run(argv, capture_output=True, text=True, env=dict(os.environ), timeout=120)
    trace.append({"gate.py": cmd, "kapi": k, "exit": r.returncode})
    return r.returncode


def builtin_derive(app, k):
    st = app.state
    g = app.gate(k)
    typ = (st.get("product") or {}).get("type")
    mode = st.get("mode")
    crit = [c for c in st.get("criteria", []) or [] if c.get("gate") != k]
    for o in g.get("olcutler", []):
        appl = (not typ or typ in o.get("dal", [])) and (not mode or mode in (o.get("mod") or ["A", "B"]))
        e = {"id": o["id"], "gate": k, "dal": o.get("dal") or ["C", "B", "T"], "mod": o.get("mod") or ["A", "B"],
             "kosul": o.get("kosul"), "olcut": o["olcut"], "tip": o["tip"], "karar_veren": o.get("karar_veren"),
             "ajan": o.get("ajan"), "olcum": o["olcum"], "on_kosul": o.get("on_kosul") or [], "applicable": appl,
             "passes": None, "evidence": None}
        if o.get("kontrol"):
            e["kontrol"] = o["kontrol"]
        crit.append(e)
    st["criteria"] = crit
    st.setdefault("criteria_source", {})[k] = {"file": ".appbuilder/gates/%s.json" % k, "sha256": sha_file(app.gate_file(k)),
                                                "derived_by": "gate.py", "date": today_iso()}


def builtin_package(app, k, tur):
    rel = "gates/%s-%s.md" % (k, file_date())
    p = app.dir / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    f = app.gate_phase(k)
    L = ["# %s kapı paketi (simülasyon)" % k, "", "Faz: %s. Tarih: %s. Tur: %d." % (f, today_iso(), tur), "",
         "| Ölçüt | Tip | Değerlendirme |", "|---|---|---|"]
    for c in app.state.get("criteria", []):
        if c.get("gate") == k:
            L.append("| %s | %s | NOT_ASSESSED |" % (c["id"], c["tip"]))
    L += ["", "Artefaktlar:"]
    for x in phase_artifacts(app, f):
        L.append("- %s %s" % (x["path"], x["sha256"]))
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    return rel


def director_fill(app, k, tur, trace):
    """Simulated director: fills the packet draft's template fields (no decision is written)."""
    try:
        rel = find_packet(app, k)
    except Fail:
        return
    p = app.dir / rel
    lines = p.read_text(encoding="utf-8").splitlines()
    found = placeholders("\n".join(lines))
    for no, tok in found:
        lines[no - 1] = lines[no - 1].replace(tok, "Simülasyon director notu, tur %d." % tur, 1)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    trace.append({"director_fill": rel, "alan": len(found)})


def _sim_content(sid, text, tur):
    clean = re.sub(r"[\[\]]", "", text or "")
    return "# %s\n\n%s\n\nSimülasyon çıktısı, tur %d.\n" % (sid, clean, tur)


def sim_fill(app, tur, files, trace):
    st = app.state
    f = st["phase"]
    ph = app.phase(f)
    written = []
    for sw in ph["alt_workflowlar"]:
        if sw["tur"] == "yurutme":
            continue
        probs = entry_problems(app, sw)
        if probs:
            trace.append({"giris_engeli": sw["id"], "sorunlar": probs})
            continue
        pr = compute_progress(app, f)
        for r in pr["rows"]:
            if r["alt_workflow"] != sw["id"] or r["status"] not in ("eksik", "rework"):
                continue
            _, _, s = app.step(r["id"])
            for c in s.get("cikti") or []:
                if c.startswith("gates/") or "{packet}" in c:
                    continue
                rel = c.replace("{date}", file_date()).replace("{week}", week_label()).replace("{month}", month_label())
                p = app.dir / rel
                body = files.get(rel) or files.get(c)
                content = body.replace("{tur}", str(tur)) if body else _sim_content(s["id"], s.get("is"), tur)
                if p.is_file() and r["status"] == "eksik" and no_placeholder(p):
                    continue
                if p.is_file() and p.read_text(encoding="utf-8") == content:
                    content += "\nYeniden üretildi, tur %d.\n" % tur
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
                written.append(rel)
    return written


def sim_gates(app, f, tur, trace, derive=True, package=True):
    for k in app.phase_gates(f):
        if derive:
            rc = _run_gate("derive", app, k, trace)
            if rc is None:
                app.begin()
                builtin_derive(app, k)
                app.save()
                trace.append({"derive": k, "arac": "ic (gate.py yok)"})
            app.__init__(app.state_path)
        if package:
            if _gate_py():
                _run_gate("check", app, k, trace)
                _run_gate("package", app, k, trace)
                app.__init__(app.state_path)
            else:
                rel = builtin_package(app, k, tur)
                trace.append({"package": k, "dosya": rel, "arac": "ic (gate.py yok)"})
            director_fill(app, k, tur, trace)


def _call(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = main(argv if "--json" in argv else argv + ["--json"])
    try:
        data = json.loads(out.getvalue()) if out.getvalue().strip() else None
    except ValueError:
        data = out.getvalue()
    return rc, data, err.getvalue()


def _check_expect(app, exp, ctx):
    fails = []
    st = app.state
    if "phase" in exp and st.get("phase") != exp["phase"]:
        fails.append("faz: beklenen %s, bulunan %s" % (exp["phase"], st.get("phase")))
    if "status" in exp and st.get("status") != exp["status"]:
        fails.append("status: beklenen %s, bulunan %s" % (exp["status"], st.get("status")))
    for k, v in (exp.get("state") or {}).items():
        try:
            got = dig(st, k)
        except KeyError:
            got = "<yok>"
        if _canon(got) != _canon(v):
            fails.append("state %s: beklenen %s, bulunan %s" % (k, _canon(v), _canon(got)))
    for k, n in (exp.get("len") or {}).items():
        try:
            got = len(dig(st, k))
        except (KeyError, TypeError):
            got = 0
        if got != n:
            fails.append("uzunluk %s: beklenen %d, bulunan %d" % (k, n, got))
    if exp.get("progress"):
        pr = compute_progress(app)
        rows = {r["id"]: r["status"] for r in pr["rows"]}
        for sid, v in exp["progress"].items():
            if rows.get(sid) != v:
                fails.append("ilerleme %s: beklenen %s, bulunan %s" % (sid, v, rows.get(sid)))
    if exp.get("progress_md_contains"):
        text = read_progress_md(app) or ""
        for s in exp["progress_md_contains"]:
            if s not in text:
                fails.append("progress.md içinde yok: %s" % s)
    for s in exp.get("warnings_contains") or []:
        if not any(s in w for w in ctx["warnings"]):
            fails.append("uyarı yok: %s" % s)
    if "warnings_count" in exp and len(ctx["warnings"]) != exp["warnings_count"]:
        fails.append("uyarı sayısı: beklenen %d, bulunan %d" % (exp["warnings_count"], len(ctx["warnings"])))
    if "unapproved" in exp:
        n = compute_audit(app)["unapproved_irreversible_actions"]
        if n != exp["unapproved"]:
            fails.append("onaysız yürütme: beklenen %d, bulunan %d" % (exp["unapproved"], n))
    return fails


def _sim_setup(fx, fdir, tmp):
    if fx.get("state_file"):
        st = json.loads((fdir / fx["state_file"]).read_text(encoding="utf-8"))
    else:
        st = copy.deepcopy(fx.get("state") or {})
    for k, v in (fx.get("set") or {}).items():
        set_key(st, k, v)
    slug = st.get("app") or "acme-sleep"
    app_dir = tmp / slug
    app_dir.mkdir(parents=True)
    shutil.copytree(str(TEMPLATE_SPEC), str(app_dir / ".appbuilder"))
    spec = st.setdefault("spec", {})
    spec["snapshot_dir"] = ".appbuilder"
    spec["catalog_sha256"] = sha_file(app_dir / ".appbuilder" / "workflow-catalog.yaml")
    spec.setdefault("plugin_version", None)
    for rel, content in (fx.get("seed_files") or {}).items():
        p = app_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    (app_dir / "state.json").write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return app_dir


def simulate(fixture, keep=False):
    fpath = Path(fixture)
    if not fpath.is_file():
        raise Fail(2, "fixture yok: %s" % fixture)
    try:
        fx = json.loads(fpath.read_text(encoding="utf-8"))
    except ValueError as e:
        raise Fail(2, "fixture ayrıştırılamadı: %s" % e)
    tmp = Path(tempfile.mkdtemp(prefix="appb-sim-"))
    saved_env = {k: os.environ.get(k) for k in ("AM_PROFILE", "MASTER_GUARD_UNATTENDED")}
    saved_today = _TODAY[0]
    trace, failures, warnings = [], [], []
    ctx = {"warnings": warnings}
    try:
        if fx.get("profile") is not None:
            pp = tmp / "profile.json"
            pp.write_text(json.dumps(fx["profile"], ensure_ascii=False), encoding="utf-8")
            os.environ["AM_PROFILE"] = str(pp)
        if fx.get("unattended"):
            os.environ["MASTER_GUARD_UNATTENDED"] = "1"
        else:
            os.environ.pop("MASTER_GUARD_UNATTENDED", None)
        _PROFILE_CACHE.clear()
        if fx.get("today"):
            _TODAY[0] = datetime.date.fromisoformat(fx["today"])
        app_dir = _sim_setup(fx, fpath.parent, tmp)
        sp = str(app_dir / "state.json")
        files = fx.get("files") or {}
        tur = 1
        for i, act in enumerate(fx.get("actions") or []):
            do = act.get("do")
            want = act.get("exit", 0)
            ent = {"i": i, "do": do}
            rc = 0
            if do == "phase":
                app = App(sp)
                f = act.get("phase")
                if not f:
                    nx = compute_next(app)
                    f = nx.get("next_phase")
                    if not f:
                        rc = 10
                        ent["neden"] = "sonraki faz yok: %s" % "; ".join(nx.get("notlar") or [])
                if f:
                    argv = ["start-phase", sp, f] + (["--reentry"] if act.get("reentry") else [])
                    rc, data, err = _call(argv)
                    ent.update(phase=f, start=data)
                    if rc == 0 and isinstance(data, dict):
                        if data.get("warning"):
                            warnings.append("%s: %s" % (f, data["warning"]))
                        sub = []
                        app = App(sp)
                        sim_gates(app, f, tur, sub, derive=True, package=False)
                        if act.get("fill", True):
                            app = App(sp)
                            ent["yazilan"] = sim_fill(app, tur, files, sub)
                            app = App(sp)
                            sim_gates(app, f, tur, sub, derive=False, package=True)
                        app = App(sp)
                        do_progress(app, True)
                        ent["alt"] = sub
            elif do == "refill":
                tur += 1
                app = App(sp)
                sub = []
                ent["yazilan"] = sim_fill(app, tur, files, sub)
                app = App(sp)
                if act.get("package", True):
                    sim_gates(app, app.state["phase"], tur, sub, derive=False, package=True)
                app = App(sp)
                do_progress(app, True)
                ent["alt"] = sub
            elif do == "decide":
                argv = ["record-gate", sp, act["gate"], "--result", act["result"], "--quote", act.get("quote", "")]
                if act.get("rework"):
                    argv += ["--rework", ",".join(act["rework"])]
                if act.get("portfolio"):
                    argv += ["--portfolio", act["portfolio"]]
                rc, data, err = _call(argv)
                ent.update(gate=act["gate"], result=act["result"], data=data)
                if rc == 0:
                    do_progress(App(sp), True)
            elif do == "cli":
                args = list(act.get("args") or [])
                if not args:
                    raise Fail(2, "cli eylemi args ister")
                argv = [args[0]] + ([] if args[0] in ("exit-check", "simulate") else [sp]) + args[1:]
                rc, data, err = _call(argv)
                ent.update(args=args, data=data)
            elif do == "set":
                app = App(sp)
                set_key(app.state, act["key"], act["value"])
                app.save(check=False)
            elif do == "file":
                p = app_dir / act["path"]
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(act.get("content", ""), encoding="utf-8")
            elif do == "today":
                _TODAY[0] = datetime.date.fromisoformat(act["date"])
            elif do == "expect":
                fl = _check_expect(App(sp), act, ctx)
                if fl:
                    failures.extend("eylem %d: %s" % (i, x) for x in fl)
                ent["sonuc"] = "ok" if not fl else fl
            else:
                raise Fail(2, "bilinmeyen eylem: %s" % do)
            ent["exit"] = rc
            trace.append(ent)
            if rc != want:
                failures.append("eylem %d (%s): beklenen exit %d, bulunan %d" % (i, do, want, rc))
                break
        if not failures and fx.get("expect"):
            fl = _check_expect(App(sp), fx["expect"], ctx)
            failures.extend("son durum: %s" % x for x in fl)
        final = App(sp).state
        result = {"fixture": fpath.name, "ad": fx.get("name"), "ok": not failures, "final_phase": final.get("phase"),
                  "final_status": final.get("status"), "uyarilar": warnings, "hatalar": failures, "iz": trace}
        if keep:
            result["dizin"] = str(app_dir)
        return (0 if not failures else 10), result
    finally:
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        _PROFILE_CACHE.clear()
        _TODAY[0] = saved_today
        if not keep:
            shutil.rmtree(str(tmp), ignore_errors=True)


def cmd_simulate(a):
    return simulate(a.script, a.keep)


# ---- CLI --------------------------------------------------------------------------------------------------------
def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true")
    common.add_argument("--today")
    ap = argparse.ArgumentParser(prog="state.py", description="z2o-startup-founder state.json")
    sub = ap.add_subparsers(dest="cmd")

    def sp(name):
        return sub.add_parser(name, parents=[common])

    p = sp("validate"); p.add_argument("path")
    p = sp("get"); p.add_argument("path"); p.add_argument("key")
    p = sp("exit-check"); p.add_argument("--name", required=True); p.add_argument("--path", dest="path")
    p = sp("target-proof"); p.add_argument("path"); p.add_argument("--app-store-id"); p.add_argument("--package")
    p.add_argument("--repo"); p.add_argument("--note"); p.add_argument("--note-file")
    p = sp("check-entry"); p.add_argument("path"); p.add_argument("subwf")
    p = sp("start-phase"); p.add_argument("path"); p.add_argument("phase"); p.add_argument("--reentry", action="store_true")
    p = sp("set-reentry"); p.add_argument("path"); p.add_argument("phase"); p.add_argument("--queue", nargs="*")
    p = sp("record-gate"); p.add_argument("path"); p.add_argument("gate"); p.add_argument("--result", required=True)
    p.add_argument("--quote"); p.add_argument("--quote-file"); p.add_argument("--rework"); p.add_argument("--by")
    p.add_argument("--minutes", type=int)
    p.add_argument("--packet"); p.add_argument("--portfolio")
    p = sp("record-approval"); p.add_argument("path"); p.add_argument("step"); p.add_argument("--gate", required=True)
    p.add_argument("--packet", required=True); p.add_argument("--quote"); p.add_argument("--quote-file")
    p.add_argument("--by"); p.add_argument("--action")
    p = sp("record-verification"); p.add_argument("path"); p.add_argument("approval_id"); p.add_argument("--evidence")
    p.add_argument("--evidence-file")
    p = sp("record-human-step"); p.add_argument("path"); p.add_argument("step"); p.add_argument("--evidence")
    p.add_argument("--evidence-file")
    p.add_argument("--approval")
    p = sp("next"); p.add_argument("path")
    p = sp("progress"); p.add_argument("path"); p.add_argument("--write", action="store_true")
    p = sp("audit"); p.add_argument("path")
    p = sp("simulate"); p.add_argument("--script", required=True); p.add_argument("--keep", action="store_true")
    return ap


COMMANDS = {"validate": cmd_validate, "get": cmd_get, "exit-check": cmd_exit_check, "target-proof": cmd_target_proof,
            "check-entry": cmd_check_entry, "start-phase": cmd_start_phase, "set-reentry": cmd_set_reentry,
            "record-gate": cmd_record_gate, "record-approval": cmd_record_approval,
            "record-verification": cmd_record_verification, "record-human-step": cmd_record_human_step,
            "next": cmd_next, "progress": cmd_progress, "audit": cmd_audit, "simulate": cmd_simulate}


TEXT_ARGS = ("quote", "evidence", "note")


def load_text_files(a):
    """--quote-file/--evidence-file/--note-file: read the text from a UTF-8 file so untrusted text never passes
    through shell quoting. Exit 2 when both forms are given, 4 when the file cannot be read."""
    for name in TEXT_ARGS:
        path = getattr(a, name + "_file", None)
        if path is None:
            continue
        if getattr(a, name, None) is not None:
            raise Fail(2, "--%s ve --%s-file birlikte verilemez" % (name, name))
        try:
            setattr(a, name, Path(os.path.expanduser(path)).read_text(encoding="utf-8").strip())
        except (OSError, UnicodeDecodeError) as e:
            raise Fail(4, "--%s-file okunamadı: %s" % (name, e))


def _emit(data, as_json):
    if isinstance(data, str):
        sys.stdout.write(data if data.endswith("\n") else data + "\n")
    else:
        print(json.dumps(data, ensure_ascii=False, indent=1))


def main(argv=None):
    ap = build_parser()
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 0 if e.code == 0 else 2
    if not a.cmd:
        ap.print_usage(sys.stderr)
        return 2
    saved = _TODAY[0]
    try:
        if a.today:
            try:
                _TODAY[0] = datetime.date.fromisoformat(a.today)
            except ValueError:
                sys.stderr.write("state.py: --today YYYY-MM-DD\n")
                return 2
        load_text_files(a)
        rc, data = COMMANDS[a.cmd](a)
        _emit(data, a.json)
        return rc
    except Fail as e:
        sys.stderr.write("state.py: %s\n" % e.msg)
        out = {"hata": e.msg, "exit": e.code}
        if e.data is not None:
            out["ayrinti"] = e.data
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return e.code
    except (OSError, ValueError) as e:
        sys.stderr.write("state.py: %s\n" % e)
        return 1
    finally:
        if a.today:
            _TODAY[0] = saved


if __name__ == "__main__":
    sys.exit(main())
