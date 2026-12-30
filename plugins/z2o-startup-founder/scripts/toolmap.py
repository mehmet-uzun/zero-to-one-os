#!/usr/bin/env python3
"""z2o-startup-founder capability slots: resolve a slot to an ordered candidate list, list slots, check the map and overlay.

A step binds to a slot; the slot answers "which method does this job" at run time (ARCHITECTURE 3). The universal
bindings live in project-template/.appbuilder/tool-map.yaml; scripts read only its JSON twin tool-map.json (stdlib
has no YAML parser). Personal bindings live in the overlay appbuilder.tool_map_overlay (JSON only, default
{master_local_dir}/appbuilder/tool-map.local.json), read through appbuilder_config.py.

Resolution order (3.3): overlay (mod prepend | replace | append, default prepend), profile bindings (writing.humanizer,
publishing.scheduler, brands[].voice), the tool-map defaults, then the fallback instruction. Every candidate carries
{tur, ad, kaynak, yurutucu, yol, erisim, kontrol}. The executor is derived from tur and never stored:
skill, agent, workflow, script, mcp -> main (the main session opens them); library, phase, file -> agent (the lead gets
the absolute SKILL.md path). library paths come from the z2o-os root (appbuilder_config.am_core_root). erisim is ok,
missing or elendi (workflow in --env cowork; a binding whose kosul does not match --mod). The script cannot see the
session's skill, agent and MCP list: kontrol "ana_oturum" means the main session filters that candidate itself;
kontrol "dosya" means the script checked the file.

CLI:
  resolve SLOT [--env cli|cowork] [--mod A|B] [--brand ID] [--json] [--app DIR] [--map PATH] [--overlay PATH]
  list [--json | --md] [--app DIR] [--map PATH]
  check [--overlay PATH] [--map PATH] [--json]
Map file: --map, else <app>/.appbuilder/tool-map.json (--app), else the plugin's project-template copy.
check validates the map (and, when AM_ROOT points at an zero-to-one-os checkout, that every z2o-os name exists there)
and the overlay (unparsable file, unknown slot, unknown tur: exit 1 with the file path). resolve never skips an
unparsable overlay silently: it warns on stderr and returns the warning in "uyarilar" (progress.md: overlay okunamadi).
Exit codes: 0 ok, 1 unknown slot, invalid map or invalid or unparsable overlay (check), 2 usage.

Shared logic lives in z2o-os scripts/flowmap.py (katmanla: overlay layer order, secim: the selected candidate,
overlay_oku: overlay file reading). It is found under the z2o-os root (appbuilder_config.am_core_root: AM_CORE_ROOT,
the installed plugin cache or the repo layout); when it is missing or does not load, the local copies below run.
"""
import hashlib, importlib.util, json, os, re, sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_MAP = PLUGIN_ROOT / "project-template" / ".appbuilder" / "tool-map.json"

TURLER = ("skill", "agent", "workflow", "library", "phase", "script", "profile")
OVERLAY_EK = ("mcp", "file")
YURUTUCU = {"skill": "main", "agent": "main", "workflow": "main", "script": "main", "mcp": "main",
            "library": "agent", "phase": "agent", "file": "agent"}
MODLAR = ("prepend", "replace", "append")
PROFILLER = ("O", "A", "V", "K", "Y")
KAPILAR = ("G0", "G1", "G2", "G3", "G4", "OP", "AA")
KOVALAR = ("tooling", "legal_registration", "ad_spend")
KOSULLAR = ("mod_A", "mod_B")
PROFILE_KEYS = ("writing.humanizer", "publishing.scheduler", "brands[].voice")
PHASES = (
    "f0-intake", "f1a-discovery", "f1b-diagnosis", "f2-strategy", "gate-review", "human-step", "audit-360",
    "data-connect", "f3-brand", "f4-product-ux", "f5-build", "f6-launch-prep", "f7-launch", "f8-growth", "f9-measure",
    "name-gate", "rebrand", "retention-mechanics", "iap-billing", "mobile-attribution", "native-build",
    "mobile-observability", "store-compliance", "store-submission-pack", "push-orchestration", "review-collector",
    "agent-distribution", "kpi-report", "subscription-law", "sunset",
)
SCRIPTS = ("appbuilder_config.py", "appbuilder_init.py", "state.py", "catalog.py", "gate.py", "tk_check.py",
           "toolmap.py", "budget.py", "metrics.py")
SLOT_RE = re.compile(r"^[a-z][a-z0-9_]*$")
LIB_RE = re.compile(r"^[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9-]*$")
SCOPED_RE = re.compile(r"^(z2o-os|z2o-startup-founder):[a-z0-9][a-z0-9-]*$")
EXPLICIT_RE = re.compile(r"^(skill|agent|workflow|library|phase|script|mcp|file):(.+)$")
_PH = re.compile(r"\{([a-z_]+)\}")
BINDING_KEYS = ("tur", "ad", "rol", "kosul", "not")
_CFG = []
_FM = {}


# ---- shared modules -------------------------------------------------------------------------------------------
def config_module():
    """scripts/appbuilder_config.py loaded by path (never imported by name)."""
    if not _CFG:
        spec = importlib.util.spec_from_file_location("appbuilder_config", str(Path(__file__).resolve().parent / "appbuilder_config.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _CFG.append(m)
    return _CFG[0]


def cekirdek_flowmap(env=None, core=None):
    """z2o-os scripts/flowmap.py module under the z2o-os root, or None (then the local logic runs)."""
    if core is None:
        core = config_module().am_core_root_info(os.environ if env is None else env)["root"]
    if not core:
        return None
    p = Path(core) / "scripts" / "flowmap.py"
    k = str(p)
    if k not in _FM:
        m = None
        if p.is_file():
            try:
                spec = importlib.util.spec_from_file_location("am_core_flowmap", k)
                m = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(m)
                if not all(callable(getattr(m, f, None)) for f in ("katmanla", "secim", "overlay_oku")):
                    m = None
            except Exception:
                m = None
        _FM[k] = m
    return _FM[k]


def _katmanla(ust, alt, mod, fm=None):
    """Layer order: prepend ust+alt, replace ust only, append alt+ust."""
    if fm is not None:
        return fm.katmanla(ust, alt, mod)
    if mod == "replace":
        return list(ust)
    return list(alt) + list(ust) if mod == "append" else list(ust) + list(alt)


def _secim(cands, fm=None):
    """Index of the first reachable candidate whose rol is not destek, or None."""
    if fm is not None:
        return fm.secim(cands)
    for i, c in enumerate(cands):
        if c["erisim"] == "ok" and c.get("rol") != "destek":
            return i
    return None


def _warn(msg):
    print("toolmap: %s" % msg, file=sys.stderr)


def _home(env):
    return env.get("HOME") or os.path.expanduser("~")


def _expand(s, env, paths=None):
    """{paths.*} placeholders and ~ in a personal path."""
    if paths:
        s = _PH.sub(lambda m: paths[m.group(1)] if isinstance(paths.get(m.group(1)), str) else m.group(0), s)
    if s == "~" or s.startswith("~/"):
        return _home(env).rstrip("/") + s[1:]
    return s


# ---- map ------------------------------------------------------------------------------------------------------
def map_path(app=None, explicit=None):
    if explicit:
        return Path(explicit)
    if app:
        p = Path(app) / ".appbuilder" / "tool-map.json"
        if p.is_file():
            return p
    return TEMPLATE_MAP


def load_map(path):
    """(data, errors). errors holds parse problems and a stale twin (sha256 of the sibling YAML differs)."""
    path = Path(path)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return None, ["%s: okunamadi (%s)" % (path, e.__class__.__name__)]
    errs = []
    yml = path.with_suffix(".yaml")
    if yml.is_file():
        sha = hashlib.sha256(yml.read_bytes()).hexdigest()
        if data.get("_source_sha256") != sha:
            errs.append("%s: JSON ikizi bayat (_source_sha256 %s.yaml ile eslesmiyor); ikizi yeniden uret" % (path, yml.stem))
    return data, errs


def _binding_errors(b, where, allowed_turler, errs):
    if not isinstance(b, dict):
        errs.append("%s: bag nesne olmali" % where)
        return
    for k in b:
        if k not in BINDING_KEYS and not k.startswith("_"):
            errs.append("%s: bilinmeyen alan '%s'" % (where, k))
    tur, ad = b.get("tur"), b.get("ad")
    if tur not in allowed_turler:
        errs.append("%s: bilinmeyen tur '%s' (izinli: %s)" % (where, tur, ", ".join(allowed_turler)))
        return
    if not isinstance(ad, str) or not ad.strip():
        errs.append("%s: ad bos" % where)
        return
    if b.get("rol") not in (None, "destek"):
        errs.append("%s: rol yalniz 'destek' olabilir" % where)
    if b.get("kosul") not in (None,) + KOSULLAR:
        errs.append("%s: kosul %s disinda" % (where, "/".join(KOSULLAR)))
    if "not" in b and not isinstance(b["not"], str):
        errs.append("%s: not metin olmali" % where)
    if tur == "library" and not LIB_RE.match(ad):
        errs.append("%s: library adi '<kume>/<ad>' olmali: %s" % (where, ad))
    if tur == "phase" and ad not in PHASES:
        errs.append("%s: bilinmeyen faz yontemi '%s'" % (where, ad))
    if tur == "script" and ad.split()[0] not in SCRIPTS:
        errs.append("%s: bilinmeyen script '%s'" % (where, ad.split()[0]))
    if tur == "profile" and ad not in PROFILE_KEYS:
        errs.append("%s: bilinmeyen profil anahtari '%s' (izinli: %s)" % (where, ad, ", ".join(PROFILE_KEYS)))


def validate_map(data, plugin_root=PLUGIN_ROOT, am_root=None):
    """Errors in the tool-map; am_root (zero-to-one-os checkout) also checks that every z2o-os name exists there."""
    errs = []
    if not isinstance(data, dict):
        return ["tool-map: ust duzey nesne degil"]
    if data.get("schema_version") != 1:
        errs.append("tool-map: schema_version 1 olmali")
    if list(data.get("baglama_turleri") or []) != list(TURLER):
        errs.append("tool-map: baglama_turleri %s olmali" % list(TURLER))
    if list(data.get("overlay_ek_turler") or []) != list(OVERLAY_EK):
        errs.append("tool-map: overlay_ek_turler %s olmali" % list(OVERLAY_EK))
    slots = data.get("slots")
    if not isinstance(slots, dict) or not slots:
        return errs + ["tool-map: slots bos"]
    agents_dir = Path(plugin_root) / "agents"
    for sid, s in slots.items():
        w = "slot %s" % sid
        if not SLOT_RE.match(sid):
            errs.append("%s: kimlik [a-z0-9_] olmali" % w)
        if not isinstance(s, dict):
            errs.append("%s: nesne degil" % w)
            continue
        if not isinstance(s.get("amac"), str) or not s["amac"].strip():
            errs.append("%s: amac bos" % w)
        if s.get("profil") not in PROFILLER:
            errs.append("%s: profil %s disinda" % (w, "/".join(PROFILLER)))
        ajan = s.get("ajan")
        if ajan not in ("main", "@phase_director"):
            if not isinstance(ajan, str) or not ajan.startswith("appb-"):
                errs.append("%s: ajan main, @phase_director ya da appb-* olmali" % w)
            elif not (agents_dir / (ajan + ".md")).is_file():
                errs.append("%s: ajan dosyasi yok: agents/%s.md" % (w, ajan))
        for k in ("ucretli", "salt_okuma", "plugin_ici"):
            if not isinstance(s.get(k), bool):
                errs.append("%s: %s bool olmali" % (w, k))
        if s.get("kova") not in (None,) + KOVALAR:
            errs.append("%s: kova %s disinda" % (w, "/".join(KOVALAR)))
        if s.get("ucretli") and s.get("kova") is None:
            errs.append("%s: ucretli slot kova ister" % w)
        kapi = s.get("kapi")
        if kapi is not None and (not isinstance(kapi, list) or not kapi or any(k not in KAPILAR for k in kapi)):
            errs.append("%s: kapi null ya da %s listesi olmali" % (w, "/".join(KAPILAR)))
        for rel in s.get("ilgili_slotlar", []):
            if rel not in slots:
                errs.append("%s: ilgili slot yok: %s" % (w, rel))
        ad_ = s.get("adimlar", {})
        if not isinstance(ad_, dict) or not all(isinstance(ad_.get(k, []), list) for k in ("birincil", "destek")):
            errs.append("%s: adimlar {birincil: [], destek: []} olmali" % w)
        vs = s.get("varsayilan")
        if not isinstance(vs, list) or not vs:
            errs.append("%s: varsayilan bos" % w)
            vs = []
        for i, b in enumerate(vs):
            _binding_errors(b, "%s varsayilan[%d]" % (w, i), TURLER, errs)
            if isinstance(b, dict) and b.get("tur") in ("skill", "workflow", "agent") and not SCOPED_RE.match(str(b.get("ad"))):
                errs.append("%s varsayilan[%d]: repo yalniz z2o-os: ya da z2o-startup-founder: adi tasir: %s" % (w, i, b.get("ad")))
            if isinstance(b, dict) and b.get("tur") == "agent" and str(b.get("ad", "")).startswith("z2o-startup-founder:"):
                if not (agents_dir / (b["ad"].split(":", 1)[1] + ".md")).is_file():
                    errs.append("%s varsayilan[%d]: plugin agent'i yok: %s" % (w, i, b["ad"]))
        fb = s.get("fallback")
        if s.get("plugin_ici"):
            if fb is not None:
                errs.append("%s: plugin ici slot fallback tasimaz" % w)
        elif not isinstance(fb, str) or not fb.strip():
            errs.append("%s: fallback bos" % w)
    if am_root:
        errs.extend(am_core_name_errors(data, am_root))
    return errs


def am_core_names(data):
    """Sorted (tur, name) pairs of every z2o-os binding in the map defaults."""
    out = set()
    for s in (data.get("slots") or {}).values():
        for b in s.get("varsayilan", []):
            t, ad = b.get("tur"), str(b.get("ad", ""))
            if t == "library":
                out.add((t, ad))
            elif t in ("skill", "agent", "workflow") and ad.startswith("z2o-os:"):
                out.add((t, ad.split(":", 1)[1]))
    return sorted(out)


def _am_core_file(core, tur, name):
    core = Path(core)
    return {"library": core / "library" / name / "SKILL.md", "skill": core / "skills" / name / "SKILL.md",
            "agent": core / "agents" / (name + ".md"), "workflow": core / "workflows" / (name + ".js")}[tur]


def am_core_name_errors(data, am_root):
    core = Path(am_root) / "plugins" / "core"
    return ["z2o-os adi zero-to-one-os'da yok: %s:%s (%s)" % (t, n, _am_core_file(core, t, n))
            for t, n in am_core_names(data) if not _am_core_file(core, t, n).is_file()]


# ---- overlay --------------------------------------------------------------------------------------------------
def load_overlay(path):
    """(data or None, error or None). A missing file is no overlay (None, None)."""
    fm = cekirdek_flowmap()
    if fm is not None:
        return fm.overlay_oku(path)
    return _overlay_oku_yerel(path)


def _overlay_oku_yerel(path):
    if not path:
        return None, None
    p = Path(path)
    if not p.exists():
        return None, None
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f), None
    except (OSError, ValueError) as e:
        return None, "%s: ayristirilamadi (%s)" % (p, e.__class__.__name__)


def validate_overlay(data, slots, path="overlay"):
    """Errors in an overlay: object with a slots object; known slot ids; mod; bindings with a known tur."""
    errs = []
    if not isinstance(data, dict):
        return ["%s: ust duzey nesne olmali" % path]
    for k in data:
        if k not in ("schema_version", "slots") and not k.startswith("_"):
            errs.append("%s: bilinmeyen ust anahtar '%s'" % (path, k))
    if data.get("schema_version", 1) != 1:
        errs.append("%s: schema_version 1 olmali" % path)
    ov = data.get("slots")
    if not isinstance(ov, dict):
        return errs + ["%s: slots nesnesi yok" % path]
    for sid, e in ov.items():
        w = "%s slot %s" % (path, sid)
        if sid not in slots:
            errs.append("%s: bilinmeyen slot kimligi" % w)
            continue
        if not isinstance(e, dict):
            errs.append("%s: nesne olmali" % w)
            continue
        for k in e:
            if k not in ("mod", "baglar") and not k.startswith("_"):
                errs.append("%s: bilinmeyen alan '%s'" % (w, k))
        if e.get("mod", "prepend") not in MODLAR:
            errs.append("%s: mod %s disinda" % (w, "/".join(MODLAR)))
        bs = e.get("baglar")
        if not isinstance(bs, list) or not bs:
            errs.append("%s: baglar bos" % w)
            continue
        for i, b in enumerate(bs):
            _binding_errors(b, "%s baglar[%d]" % (w, i), TURLER + OVERLAY_EK, errs)
    return errs


# ---- resolve --------------------------------------------------------------------------------------------------
class Ctx(object):
    def __init__(self, env, env_name, mod, brand, plugin_root=PLUGIN_ROOT):
        self.env = env
        self.env_name = env_name
        self.mod = mod
        self.brand = brand
        self.plugin_root = Path(plugin_root)
        self.cfgm = config_module()
        self._core = []
        self._prof = []

    def core(self):
        if not self._core:
            self._core.append(self.cfgm.am_core_root_info(self.env)["root"])
        return self._core[0]

    def profile(self):
        """Resolved profile (profile.py defaults + file + env); {} when it cannot load."""
        if not self._prof:
            P = self.cfgm.reader()
            prof = {}
            if P is not None:
                try:
                    prof = P.load(self.env)
                except Exception:
                    prof = {}
            self._prof.append(prof)
        return self._prof[0]

    def paths(self):
        p = self.profile().get("paths")
        return p if isinstance(p, dict) else {}


def _scoped_access(tur, ad, ctx):
    """(erisim, kontrol, yol) for skill, agent and workflow names."""
    if ad.startswith("z2o-startup-founder:") and tur == "agent":
        f = ctx.plugin_root / "agents" / (ad.split(":", 1)[1] + ".md")
        return ("ok" if f.is_file() else "missing"), "dosya", str(f)
    if ad.startswith("z2o-os:"):
        core = ctx.core()
        if not core:
            return "missing", "dosya", None
        f = _am_core_file(core, tur, ad.split(":", 1)[1])
        return ("ok" if f.is_file() else "missing"), "dosya", str(f)
    return "ok", "ana_oturum", None


def candidate(b, kaynak, ctx):
    """One binding -> candidate dict (profile bindings may yield several)."""
    tur, ad = b["tur"], b["ad"]
    extra = {k: b[k] for k in ("rol", "kosul", "not") if k in b}
    if tur == "profile":
        return profile_candidates(b, ctx)
    c = {"tur": tur, "ad": ad, "kaynak": kaynak, "yurutucu": YURUTUCU[tur], "yol": None, "erisim": "ok", "kontrol": "dosya"}
    if tur in ("skill", "agent", "workflow"):
        c["erisim"], c["kontrol"], c["yol"] = _scoped_access(tur, ad, ctx)
    elif tur == "library":
        core = ctx.core()
        if core:
            p = Path(core) / "library" / ad / "SKILL.md"
            c["yol"] = str(p)
            c["erisim"] = "ok" if p.is_file() else "missing"
        else:
            c["erisim"] = "missing"
            c["yol"] = None
    elif tur == "phase":
        p = ctx.plugin_root / "phases" / ad / "SKILL.md"
        c["yol"] = str(p)
        c["erisim"] = "ok" if p.is_file() else "missing"
    elif tur == "script":
        parts = ad.split()
        p = ctx.plugin_root / "scripts" / parts[0]
        c["yol"] = 'python3 "%s"%s' % (p, (" " + " ".join(parts[1:])) if parts[1:] else "")
        c["erisim"] = "ok" if p.is_file() else "missing"
    elif tur == "file":
        p = Path(_expand(ad, ctx.env, ctx.paths()))
        c["yol"] = str(p)
        c["erisim"] = "ok" if p.is_file() else "missing"
    elif tur == "mcp":
        c["kontrol"] = "ana_oturum"
    c.update(extra)
    return [c]


def _infer(value, ctx):
    """Binding type of a profile value: explicit 'tur:ad', a path, an z2o-os or z2o-startup-founder name, else a skill."""
    m = EXPLICIT_RE.match(value)
    if m:
        return m.group(1), m.group(2)
    if value.startswith(("/", "~", "{")) or value.endswith(".md"):
        return "file", value
    if value.startswith("z2o-os:") and ctx.core():
        n = value.split(":", 1)[1]
        for t in ("workflow", "agent", "skill"):
            if _am_core_file(ctx.core(), t, n).is_file():
                return t, value
    if value.startswith("z2o-startup-founder:") and (ctx.plugin_root / "agents" / (value.split(":", 1)[1] + ".md")).is_file():
        return "agent", value
    return "skill", value


def profile_candidates(b, ctx):
    key = b["ad"]
    extra = {k: b[k] for k in ("rol", "kosul", "not") if k in b}
    prof = ctx.profile()
    values = []
    if key == "brands[].voice":
        for br in prof.get("brands") or []:
            if not isinstance(br, dict) or (ctx.brand and br.get("id") != ctx.brand):
                continue
            if isinstance(br.get("voice"), str) and br["voice"]:
                values.append((br["voice"], br.get("id")))
        values = [("file:" + v, bid) for v, bid in values]
    else:
        cur = prof
        for part in key.split("."):
            cur = cur.get(part) if isinstance(cur, dict) else None
        if isinstance(cur, str) and cur.strip():
            values.append((cur.strip(), None))
    if not values:
        c = {"tur": "profile", "ad": key, "kaynak": "profile", "yurutucu": None, "yol": None, "erisim": "missing",
             "kontrol": "dosya", "profil_anahtari": key, "not": "profil degeri yok"}
        if ctx.brand and key == "brands[].voice":
            c["marka"] = ctx.brand
        return [c]
    out = []
    for v, bid in values:
        tur, ad = _infer(v, ctx)
        c = candidate({"tur": tur, "ad": ad}, "profile", ctx)[0]
        c["profil_anahtari"] = key
        if bid:
            c["marka"] = bid
        c.update(extra)
        out.append(c)
    return out


def _gate(c, ctx):
    """Environment and mode filters: elendi overrides ok and missing."""
    if c["tur"] == "workflow" and ctx.env_name == "cowork":
        c["erisim"] = "elendi"
        c["elenme"] = "cowork ortaminda workflow yok"
    k = c.get("kosul")
    if k and ctx.mod and k != "mod_" + ctx.mod:
        c["erisim"] = "elendi"
        c["elenme"] = "kosul %s, mod %s" % (k, ctx.mod)
    return c


def resolve(slot_id, tm, overlay, ctx):
    """Ordered candidate list for a slot plus the selection; KeyError for an unknown slot."""
    slots = tm["slots"]
    if slot_id not in slots:
        raise KeyError(slot_id)
    s = slots[slot_id]
    warns = []
    ov_entry = None
    if overlay is not None:
        e = (overlay.get("slots") or {}).get(slot_id) if isinstance(overlay, dict) else None
        if e is not None:
            errs = validate_overlay({"slots": {slot_id: e}}, slots)
            if errs:
                warns.extend("overlay girdisi atlandi: %s" % x for x in errs)
            else:
                ov_entry = e
    core = ctx.core()
    fm = cekirdek_flowmap(core=core) if core else None
    mod = (ov_entry or {}).get("mod", "prepend")
    ov_cands = []
    if ov_entry:
        for b in ov_entry["baglar"]:
            for c in candidate(b, "overlay", ctx):
                ov_cands.append(c)
    prof_cands, def_cands = [], []
    if mod != "replace":
        for b in s["varsayilan"]:
            cs = candidate(b, "varsayilan", ctx)
            (prof_cands if b["tur"] == "profile" else def_cands).extend(cs)
    cands = [_gate(c, ctx) for c in _katmanla(ov_cands, prof_cands + def_cands, mod, fm)]
    if s.get("fallback"):
        cands.append({"tur": "fallback", "ad": slot_id, "kaynak": "fallback",
                      "yurutucu": "main" if s.get("ajan") == "main" else "agent", "yol": None, "erisim": "ok",
                      "kontrol": "dosya", "metin": s["fallback"]})
    secilen = _secim(cands, fm)
    fb_used = secilen is not None and cands[secilen]["tur"] == "fallback"
    agent_paths = [c["yol"] for c in cands if c["erisim"] == "ok" and c.get("yurutucu") == "agent" and c.get("yol")]
    res = {"slot": slot_id, "amac": s.get("amac"), "ajan": s.get("ajan"), "profil": s.get("profil"),
           "salt_okuma": s.get("salt_okuma"), "ucretli": s.get("ucretli"), "kova": s.get("kova"), "kapi": s.get("kapi"),
           "env": ctx.env_name, "mod": ctx.mod, "overlay_mod": mod if ov_entry else None, "adaylar": cands,
           "secilen": secilen, "fallback_kullanildi": fb_used, "agent_yollari": agent_paths, "uyarilar": warns,
           "progress_satirlari": []}
    if fb_used:
        res["progress_satirlari"].append("fallback: %s" % slot_id)
    if secilen is None:
        res["uyarilar"].append("erisilebilir aday yok ve fallback yok: %s" % slot_id)
    return res


# ---- docs/slots.md ----------------------------------------------------------------------------------------------
def _cell(x):
    return str(x).replace("|", "/")


def _bind_md(b):
    s = "`%s:%s`" % (b["tur"], b["ad"])
    tags = [t for t in (b.get("rol"), b.get("kosul")) if t]
    return s + (" (%s)" % ", ".join(tags) if tags else "")


def slots_markdown(tm):
    slots = tm["slots"]
    out = [
        "# Slot listesi",
        "",
        "Bu dosya `project-template/.appbuilder/tool-map.json` dosyasindan uretilir: "
        "`python3 scripts/toolmap.py list --md > docs/slots.md`. Elle duzenleme; once `tool-map.yaml`, sonra JSON ikizi, sonra bu dosya.",
        "",
        "Toplam %d slot. Yurutucu `tur`'dan turetilir: `skill`, `agent`, `workflow`, `script` (ve overlay'de `mcp`) ana oturumda acilir; "
        "`library`, `phase` (ve overlay'de `file`) lead'e mutlak `SKILL.md` yolu olarak verilir. "
        "Cozumleme sirasi: overlay, profil, varsayilan, fallback (`toolmap.py resolve <slot> --json`)." % len(slots),
        "",
        "| Slot | Amac | Profil | Ajan | Birincil adimlar | Destek adimlar | Varsayilan baglar | Kapi, ucret | Fallback |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for sid, s in slots.items():
        prof = s["profil"] + (" (salt-okuma)" if s.get("salt_okuma") else "")
        flags = []
        if s.get("kapi"):
            flags.append(", ".join(s["kapi"]))
        if s.get("ucretli"):
            flags.append("ucretli: %s" % s.get("kova"))
        fb = "yok (plugin ici)" if s.get("plugin_ici") else s.get("fallback", "")
        out.append("| `%s` | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            sid, _cell(s["amac"]), prof, s["ajan"], " ".join(s["adimlar"]["birincil"]), " ".join(s["adimlar"]["destek"]),
            "<br>".join(_bind_md(b) for b in s["varsayilan"]), _cell("; ".join(flags)), _cell(fb)))
    out += [
        "",
        "## Overlay bicimi",
        "",
        "Kisisel baglar repo disinda, yalniz JSON: `{master_local_dir}/appbuilder/tool-map.local.json` "
        "(profil `appbuilder.tool_map_overlay`). Slot basina `mod`: `prepend` (varsayilan), `replace`, `append`. "
        "Izinli `tur`: %s ve yalniz overlay'de %s. Alt cizgiyle baslayan anahtarlar aciklamadir ve okunmaz. "
        "Dogrulama: `python3 scripts/toolmap.py check --overlay <yol>`." % (", ".join(TURLER), ", ".join(OVERLAY_EK)),
        "",
        "```json",
        '{"slots": {"web_research": {"mod": "prepend", "baglar": [{"tur": "skill", "ad": "<kisisel arama skill\'i>"}]}}}',
        "```",
    ]
    return "\n".join(out) + "\n"


# ---- CLI ------------------------------------------------------------------------------------------------------
USAGE = ("usage: toolmap.py resolve SLOT [--env cli|cowork] [--mod A|B] [--brand ID] [--json] [--app DIR] [--map PATH] [--overlay PATH]\n"
         "       toolmap.py list [--json | --md] [--app DIR] [--map PATH]\n"
         "       toolmap.py check [--overlay PATH] [--map PATH] [--json]")
VALUE_FLAGS = ("--env", "--mod", "--brand", "--app", "--map", "--overlay")
BOOL_FLAGS = ("--json", "--md")


def _parse(argv):
    pos, opts = [], {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in VALUE_FLAGS:
            if i + 1 >= len(argv):
                raise ValueError(a)
            opts[a] = argv[i + 1]
            i += 2
        elif a in BOOL_FLAGS:
            opts[a] = True
            i += 1
        elif a.startswith("--"):
            raise ValueError(a)
        else:
            pos.append(a)
            i += 1
    return pos, opts


def _overlay_path(opts, env):
    if "--overlay" in opts:
        return opts["--overlay"]
    cfg = config_module().load(env, warn=False)
    return cfg.get("tool_map_overlay")


def _print_resolve(r):
    print("slot %s  ajan=%s  profil=%s  env=%s" % (r["slot"], r["ajan"], r["profil"], r["env"]))
    for i, c in enumerate(r["adaylar"]):
        mark = "*" if i == r["secilen"] else " "
        print("%s %d. %-8s %-40s kaynak=%-10s yurutucu=%-5s erisim=%-7s %s" % (
            mark, i + 1, c["tur"], c["ad"], c["kaynak"], c.get("yurutucu"), c["erisim"], c.get("yol") or ""))
    for w in r["uyarilar"]:
        print("uyari: %s" % w)
    for p in r["progress_satirlari"]:
        print("progress: %s" % p)


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    try:
        pos, opts = _parse(a)
    except ValueError:
        print(USAGE, file=sys.stderr)
        return 2
    if not pos:
        print(USAGE, file=sys.stderr)
        return 2
    env = dict(os.environ)
    cmd, rest = pos[0], pos[1:]
    mp = map_path(opts.get("--app"), opts.get("--map"))
    if cmd == "resolve" and len(rest) == 1:
        if opts.get("--env", "cli") not in ("cli", "cowork") or opts.get("--mod") not in (None, "A", "B"):
            print(USAGE, file=sys.stderr)
            return 2
        tm, errs = load_map(mp)
        if tm is None:
            for e in errs:
                _warn(e)
            return 1
        for e in errs:
            _warn(e)
        warns = list(errs)
        op = _overlay_path(opts, env)
        overlay, oerr = load_overlay(op)
        if oerr:
            msg = "overlay okunamadi: %s" % oerr
            _warn(msg)
            warns.append(msg)
        ctx = Ctx(env, opts.get("--env", "cli"), opts.get("--mod"), opts.get("--brand"))
        try:
            r = resolve(rest[0], tm, overlay, ctx)
        except KeyError:
            print("bilinmeyen slot: %s" % rest[0], file=sys.stderr)
            return 1
        r["uyarilar"] = warns + r["uyarilar"]
        if oerr:
            r["progress_satirlari"].append("overlay okunamadi: %s" % op)
        r["overlay"] = str(op) if op else None
        r["map"] = str(mp)
        for w in r["uyarilar"]:
            if w not in warns:
                _warn(w)
        if opts.get("--json"):
            print(json.dumps(r, ensure_ascii=False, indent=2))
        else:
            _print_resolve(r)
        return 0
    if cmd == "list" and not rest:
        tm, errs = load_map(mp)
        if tm is None:
            for e in errs:
                _warn(e)
            return 1
        for e in errs:
            _warn(e)
        if opts.get("--md"):
            sys.stdout.write(slots_markdown(tm))
        elif opts.get("--json"):
            print(json.dumps([{"slot": k, "ajan": v["ajan"], "profil": v["profil"], "ucretli": v["ucretli"], "kapi": v["kapi"],
                               "varsayilan": ["%s:%s" % (b["tur"], b["ad"]) for b in v["varsayilan"]]}
                              for k, v in tm["slots"].items()], ensure_ascii=False, indent=2))
        else:
            for k, v in tm["slots"].items():
                first = v["varsayilan"][0]
                print("%-28s %-28s %s  %s:%s" % (k, v["ajan"], v["profil"], first["tur"], first["ad"]))
        return 0
    if cmd == "check" and not rest:
        report = {"map": str(mp), "slots": 0, "map_errors": [], "overlay": None, "overlay_errors": [], "am_root": None}
        tm, errs = load_map(mp)
        report["map_errors"].extend(errs)
        if tm is not None:
            am_root = env.get("AM_ROOT") or None
            report["am_root"] = am_root
            report["map_errors"].extend(validate_map(tm, PLUGIN_ROOT, am_root))
            report["slots"] = len(tm.get("slots") or {})
        op = _overlay_path(opts, env)
        report["overlay"] = str(op) if op else None
        if op and Path(op).exists():
            ov, oerr = load_overlay(op)
            if oerr:
                report["overlay_errors"].append(oerr)
            elif tm is not None:
                report["overlay_errors"].extend(validate_overlay(ov, tm.get("slots") or {}, str(op)))
            report["overlay_status"] = "invalid" if report["overlay_errors"] else "ok"
        else:
            report["overlay_status"] = "yok"
            if "--overlay" in opts:
                report["overlay_errors"].append("%s: dosya yok" % op)
                report["overlay_status"] = "invalid"
        ok = not report["map_errors"] and not report["overlay_errors"]
        report["status"] = "ok" if ok else "error"
        if opts.get("--json"):
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print("tool-map: %s (%d slot)%s" % (mp, report["slots"], "; z2o-os adlari: %s" % report["am_root"] if report["am_root"] else ""))
            print("overlay: %s (%s)" % (report["overlay"], report["overlay_status"]))
            for e in report["map_errors"] + report["overlay_errors"]:
                print("HATA %s" % e)
            print("OK" if ok else "FAIL")
        return 0 if ok else 1
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
