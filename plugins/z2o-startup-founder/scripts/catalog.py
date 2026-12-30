#!/usr/bin/env python3
"""z2o-startup-founder catalog loader and validator (ARCHITECTURE 2.2-2.5, C01-C21).

Reads only the JSON twins in a spec directory (`.appbuilder/`): workflow-catalog.json, gates/K*.json, metrics.json
and, when present, tool-map.json. YAML is never parsed here; C01 proves each twin is current through its
`_source_sha256` (sha256 of the YAML file bytes). Default directory: <plugin_root>/project-template/.appbuilder;
an app's pinned copy is <app>/.appbuilder (pass --dir).

Other scripts load this module by path (importlib) and use:
  load_catalog(d), load_gate(k, d), load_gates(d), load_metrics(d), load_toolmap(d) -> dict | None
  phase(cat, faz), iter_steps(cat, faz=None) -> (phase, alt_workflow, step), step_index(cat) -> {id: (...)}
  select_steps(cat, faz, dal=None, rigor=None, mod=None) -> list of step dicts with context fields
  path_ids(cat, faz, dal, rigor=None, mod=None) -> ordered step ids
  validate(d, strict=False, plugin_root=None) -> (violations [(code, text)], skipped [(code, text)])
  (C17: a metric's `kullanildigi` may name a gate criterion, a gate `yonlendirici` id or a Monday table
  section `pazartesi.<key>` of metrics.json)
  twin_problems(d) -> C01 problem texts

Rigor (catalog `rigor`): each level is "all", a list, a dict by dal (C, B, T) or by cadence (haftalik, aylik); a
token "X|Y" lists alternatives (both are returned; the sub-workflow `kosul` picks one); `kosullu` steps are
returned at every level with their condition in `rigor_kosul`.

CLI:
  load [--dir D] [--json]
  validate [--dir D] [--strict] [--json]   --strict: missing tool-map.json or templates/ are violations, not skips
  paths --faz F --dal X --rigor R [--mod M] [--dir D] [--json]
  steps --faz F [--dal X] [--rigor R] [--mod M] [--dir D] [--json]
  twin-check [--dir D]
Exit codes: 0 valid, 1 violations, 2 usage (unknown phase, dal, rigor or missing directory).
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DIR = PLUGIN_ROOT / "project-template" / ".appbuilder"
TWIN_KEY = "_source_sha256"
SPEC_YAMLS = ["workflow-catalog.yaml", "metrics.yaml", "tool-map.yaml"]
PHASE_REQUIRED = ["faz", "ad", "playbook_bolum", "mod", "amac", "girdi", "start_after", "paths", "rigor",
                  "alt_workflowlar", "butce_kovasi", "veri_kaynagi", "durum_guncelleme"]
STEP_REQUIRED = ["id", "is", "dal", "slot", "model_kademesi", "cikti"]
SIDE_GATES = ["G1", "G2", "G3", "G4", "OP", "AA"]
ENTRY_GATES = ["G0", "G1", "G2", "G3", "G4"]
EK_H = {"K7": "K5.event", "K8": "K5.event", "K9": "K6.ortak.olcum", "K9P": "K5.event"}
DONEM_YER = {"hafta": "{week}", "ay": "{month}", "paket": "{packet}"}
DALS = ["C", "B", "T"]
RIGORS = ["minimal", "standard", "full"]
BAD_TEXT = [(re.compile("\u2014"), "uzun tire"), (re.compile("\u2013"), "en dash"),
            (re.compile(r"/(?:Users|home)/"), "mutlak ev yolu"), (re.compile(r"~/"), "ev dizini yolu"),
            (re.compile(r"GGAAYY"), "GGAAYY yerine {date}")]


class UsageError(Exception):
    pass


# ---- loading ----------------------------------------------------------------------------------------------------
def spec_dir(d=None):
    p = Path(d) if d else DEFAULT_DIR
    if not p.is_dir():
        raise UsageError("spec directory not found: %s" % p)
    return p


def _load_twin(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data.pop(TWIN_KEY, None)
    return data


def load_catalog(d=None):
    return _load_twin(spec_dir(d) / "workflow-catalog.json")


def load_gate(k, d=None):
    return _load_twin(spec_dir(d) / "gates" / ("%s.json" % k))


def load_gates(d=None):
    sd = spec_dir(d)
    return {p.stem: _load_twin(p) for p in sorted((sd / "gates").glob("K*.json"))}


def load_metrics(d=None):
    return _load_twin(spec_dir(d) / "metrics.json")


def load_toolmap(d=None):
    p = spec_dir(d) / "tool-map.json"
    return _load_twin(p) if p.is_file() else None


def phase(cat, faz):
    for f in cat.get("fazlar", []):
        if f.get("faz") == faz:
            return f
    raise UsageError("unknown phase: %s" % faz)


def iter_steps(cat, faz=None):
    for f in cat.get("fazlar", []):
        if faz and f.get("faz") != faz:
            continue
        for a in f.get("alt_workflowlar", []):
            for s in a.get("adimlar", []):
                yield f, a, s


def step_index(cat):
    return {s["id"]: (f, a, s) for f, a, s in iter_steps(cat)}


# ---- rigor and selection ----------------------------------------------------------------------------------------
def _tokens(v):
    out = []
    for t in v or []:
        out.append(t)
    return out


def rigor_tokens(ph, dal=None, rigor=None):
    """None means every step; else the list of tokens (with X|Y alternatives) for the level."""
    if rigor is None:
        return None
    r = ph.get("rigor") or {}
    if rigor not in RIGORS:
        raise UsageError("unknown rigor: %s" % rigor)
    v = r.get(rigor, "all")
    if v == "all":
        return None
    if isinstance(v, list):
        return _tokens(v)
    if isinstance(v, dict):
        if set(v) <= set(DALS):
            if dal:
                x = v.get(dal, [])
                return None if x == "all" else _tokens(x)
            if any(x == "all" for x in v.values()):
                return None
            seen = []
            for x in v.values():
                for t in x:
                    if t not in seen:
                        seen.append(t)
            return seen
        seen = []
        for x in v.values():
            if x == "all":
                return None
            for t in x:
                if t not in seen:
                    seen.append(t)
        return seen
    return None


def _alternatives(tokens):
    alt = {}
    for t in tokens or []:
        if "|" in t:
            for x in t.split("|"):
                alt[x] = t
    return alt


def _dal_ok(a, s, dal):
    return dal is None or (dal in s.get("dal", []) and (not a.get("dal") or dal in a["dal"]))


def _mod_ok(f, a, s, mod):
    if mod is None:
        return True
    for x in (f.get("mod"), a.get("mod"), s.get("mod")):
        if x and mod not in x:
            return False
    return True


def select_steps(cat, faz, dal=None, rigor=None, mod=None):
    if dal is not None and dal not in DALS:
        raise UsageError("unknown dal: %s" % dal)
    if mod is not None and mod not in ("A", "B"):
        raise UsageError("unknown mod: %s" % mod)
    ph = phase(cat, faz)
    toks = rigor_tokens(ph, dal, rigor)
    alts = _alternatives(toks)
    plain = set(t for t in (toks or []) if "|" not in t)
    kosullu = (ph.get("rigor") or {}).get("kosullu") or {}
    out = []
    for f, a, s in iter_steps(cat, faz):
        if not _dal_ok(a, s, dal) or not _mod_ok(f, a, s, mod):
            continue
        sid = s["id"]
        if toks is not None and sid not in plain and sid not in alts and sid not in kosullu:
            continue
        e = dict(s)
        e["faz"] = faz
        e["alt_workflow"] = a["id"]
        e["tur"] = a["tur"]
        e["giris_kapisi"] = a.get("giris_kapisi", [])
        if a.get("kosul"):
            e["alt_workflow_kosul"] = a["kosul"]
        if a.get("tekrar"):
            e["tekrar"] = a["tekrar"]
        if sid in alts:
            e["alternatif"] = alts[sid]
        if sid in kosullu:
            e["rigor_kosul"] = kosullu[sid]
        out.append(e)
    return out


def path_ids(cat, faz, dal, rigor=None, mod=None):
    return [s["id"] for s in select_steps(cat, faz, dal, rigor, mod)]


# ---- validation -------------------------------------------------------------------------------------------------
def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def twin_problems(d=None):
    sd = spec_dir(d)
    probs = []
    yamls = [sd / n for n in SPEC_YAMLS if (sd / n).is_file()] + sorted((sd / "gates").glob("K*.yaml"))
    if not (sd / "workflow-catalog.yaml").is_file():
        probs.append("workflow-catalog.yaml yok")
    for y in yamls:
        t = y.with_suffix(".json")
        rel = str(y.relative_to(sd))
        if not t.is_file():
            probs.append("%s: JSON ikizi yok" % rel)
            continue
        try:
            data = json.loads(t.read_text(encoding="utf-8"))
        except ValueError as e:
            probs.append("%s: ikiz ayrıştırılamadı (%s)" % (rel, e))
            continue
        if not isinstance(data, dict) or data.get(TWIN_KEY) != sha256_file(y):
            probs.append("%s: ikiz güncel değil (_source_sha256 YAML sha256'sına eşit değil)" % rel)
    return probs


def _start_after_ok(v, enum):
    if v is None:
        return True
    if isinstance(v, list):
        return bool(v) and all(_start_after_ok(x, enum) for x in v)
    if not isinstance(v, str):
        return False
    if v in enum.get("kapi", []):
        return True
    m = re.match(r"^(.+):basi$", v)
    if m and m.group(1) in enum.get("faz", []):
        return True
    return bool(re.match(r"^esik:\S.*$", v))


def _walk_strings(v, where=""):
    if isinstance(v, dict):
        for k, x in v.items():
            for r in _walk_strings(x, "%s.%s" % (where, k) if where else str(k)):
                yield r
    elif isinstance(v, list):
        for i, x in enumerate(v):
            for r in _walk_strings(x, "%s[%d]" % (where, i)):
                yield r
    elif isinstance(v, str):
        yield where, v


def _agent_maturity(plugin_root, name):
    p = Path(plugin_root) / "_meta" / ("%s.json" % name)
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("olgunluk")
    except ValueError:
        return None


def validate(d=None, strict=False, plugin_root=None):
    sd = spec_dir(d)
    root = Path(plugin_root) if plugin_root else PLUGIN_ROOT
    V, S = [], []

    def v(code, text):
        V.append((code, text))

    # C01
    for p in twin_problems(sd):
        v("C01", p)
    try:
        cat = load_catalog(sd)
    except (OSError, ValueError) as e:
        v("C01", "workflow-catalog.json okunamadı: %s" % e)
        return V, S
    enum = cat.get("enum", {})
    gates = {}
    for k in enum.get("kapi", []):
        p = sd / "gates" / ("%s.json" % k)
        if not p.is_file():
            v("C13", "%s: gates/%s.json yok" % (k, k))
            continue
        try:
            gates[k] = _load_twin(p)
        except ValueError as e:
            v("C01", "gates/%s.json okunamadı: %s" % (k, e))
    try:
        metrics = load_metrics(sd)
    except (OSError, ValueError) as e:
        metrics = None
        v("C17", "metrics.json okunamadı: %s" % e)
    toolmap = load_toolmap(sd)
    tm_slots = (toolmap or {}).get("slots") if toolmap else None
    if toolmap is None:
        (V if strict else S).append(("C06", "tool-map.json yok; slot ve ajan kontrolleri (C05 profil, C06, C19 ajan) atlandı"))
    tdir = sd.parent / "templates"
    if not tdir.is_dir():
        (V if strict else S).append(("C21", "templates/ yok (%s); şablon varlığı atlandı" % tdir))

    # C02
    ids = [f.get("faz") for f in cat.get("fazlar", [])]
    if ids != enum.get("faz"):
        v("C02", "faz sırası %s, beklenen %s" % (ids, enum.get("faz")))
    step_seen = {}
    aw_seen = set()
    for f in cat.get("fazlar", []):
        faz = f.get("faz", "?")
        # C03
        for k in PHASE_REQUIRED:
            if k not in f:
                v("C03", "%s: zorunlu alan yok: %s" % (faz, k))
        # C19 phase part
        if f.get("olgunluk") not in enum.get("olgunluk", []):
            v("C19", "%s: olgunluk geçersiz: %r" % (faz, f.get("olgunluk")))
        director = f.get("director")
        if director not in enum.get("director", []):
            v("C19", "%s: director bilinmiyor: %r" % (faz, director))
        elif not (root / "agents" / ("%s.md" % director)).is_file():
            v("C19", "%s: director agent dosyası yok: %s" % (faz, director))
        elif f.get("olgunluk") == "dogrulanmis" and _agent_maturity(root, director) != "dogrulanmis":
            v("C19", "%s: dogrulanmis fazın director'ı dogrulanmis değil: %s" % (faz, director))
        alts = f.get("alt_workflowlar", [])
        kapi_aws = [a for a in alts if a.get("tur") == "kapi"]
        # C04
        if not kapi_aws:
            v("C04", "%s: kapı alt workflow'u yok" % faz)
        phase_steps = []
        for a in alts:
            aid = a.get("id")
            if aid in aw_seen:
                v("C04", "%s: alt workflow kimliği tekrar: %s" % (faz, aid))
            aw_seen.add(aid)
            if a.get("tur") not in enum.get("alt_workflow_tur", []):
                v("C04", "%s: tur geçersiz: %r" % (aid, a.get("tur")))
            if a.get("tur") == "kapi" and a.get("uretir") not in enum.get("faz_kapi", {}).get(faz, []):
                v("C04", "%s: uretir %r fazın kapısı değil" % (aid, a.get("uretir")))
            # C18
            for gk in a.get("giris_kapisi", []) or []:
                if not isinstance(gk, dict) or set(gk) != {"kapi", "kosul"}:
                    v("C18", "%s: giris_kapisi girdisi {kapi, kosul} değil: %r" % (aid, gk))
                    continue
                if gk["kapi"] not in ENTRY_GATES and gk["kapi"] not in enum.get("kapi", []):
                    v("C18", "%s: giris_kapisi kapı bilinmiyor: %r" % (aid, gk["kapi"]))
                kos = gk["kosul"]
                if kos is not None and not (re.match(r"^mode = [AB]$", kos) or _start_after_ok(kos, enum)):
                    v("C18", "%s: giris_kapisi kosul dilbilgisi dışı: %r" % (aid, kos))
            # C20
            tek = a.get("tekrar")
            if tek:
                don = tek.get("donem") if isinstance(tek, dict) else None
                if don not in DONEM_YER:
                    v("C20", "%s: tekrar.donem geçersiz: %r" % (aid, don))
                else:
                    for s in a.get("adimlar", []):
                        for c in s.get("cikti", []) or []:
                            if DONEM_YER[don] not in c:
                                v("C20", "%s: %s çıktısı %s taşımıyor: %s" % (aid, s.get("id"), DONEM_YER[don], c))
            steps = a.get("adimlar", [])
            gated_idx = []
            union = []
            for i, s in enumerate(steps):
                sid = s.get("id", "?")
                phase_steps.append(sid)
                # C05
                if sid in step_seen:
                    v("C05", "%s: adım kimliği tekrar (%s)" % (sid, step_seen[sid]))
                step_seen[sid] = faz
                for k in STEP_REQUIRED:
                    if k not in s:
                        v("C05", "%s: zorunlu alan yok: %s" % (sid, k))
                dal = s.get("dal") or []
                if not dal or not set(dal) <= set(enum.get("dal", [])):
                    v("C05", "%s: dal boş ya da enum dışı: %r" % (sid, dal))
                if s.get("model_kademesi") not in enum.get("model_kademesi", []):
                    v("C05", "%s: model_kademesi geçersiz: %r" % (sid, s.get("model_kademesi")))
                if "profil" in s and s["profil"] not in enum.get("profil", []):
                    v("C05", "%s: profil tek değer değil: %r" % (sid, s["profil"]))
                if not isinstance(s.get("cikti", []), list):
                    v("C05", "%s: cikti liste değil" % sid)
                # C06
                slot = s.get("slot")
                if tm_slots is not None:
                    for sl in [slot] + list(s.get("destek_slotlar") or []):
                        if sl not in tm_slots:
                            v("C06", "%s: slot tool-map'te yok: %s" % (sid, sl))
                    if slot in tm_slots and "profil" not in s:
                        sp = tm_slots[slot].get("profil")
                        if sp not in enum.get("profil", []):
                            v("C05", "%s: slot %s profili tek değer değil: %r" % (sid, slot, sp))
                    # C19 slot agent
                    if slot in tm_slots:
                        ajan = tm_slots[slot].get("ajan")
                        real = director if ajan == "@phase_director" else ajan
                        if ajan not in ("main", "@phase_director") and not (root / "agents" / ("%s.md" % ajan)).is_file():
                            v("C19", "%s: slot %s ajanı yok: %r" % (sid, slot, ajan))
                        elif f.get("olgunluk") == "dogrulanmis" and real != "main" and _agent_maturity(root, real) != "dogrulanmis":
                            v("C19", "%s: dogrulanmis fazda slot %s ajanı dogrulanmis değil: %s" % (sid, slot, real))
                # C07
                ik = s.get("insan_kapisi")
                if ik:
                    gated_idx.append(i)
                    if a.get("tur") != "yurutme":
                        v("C07", "%s: insan_kapisi yalnız yurutme alt workflow'unda olabilir (%s)" % (sid, aid))
                    for g in ik:
                        if g not in SIDE_GATES:
                            v("C07", "%s: insan_kapisi yan etkili kapı değil: %s" % (sid, g))
                        if g not in union:
                            union.append(g)
                if s.get("insan_adimi") and not ik:
                    v("C07", "%s: insan_adimi true ama insan_kapisi boş" % sid)
                # C15
                m = s.get("maliyet")
                if m is not None and m.get("kova") not in enum.get("kova", []):
                    v("C15", "%s: maliyet.kova enum dışı: %r" % (sid, m.get("kova")))
                # C21
                sab = s.get("sablon")
                if sab and tdir.is_dir():
                    rel = sab[len("templates/"):] if sab.startswith("templates/") else sab
                    if not (tdir / rel).is_file():
                        v("C21", "%s: şablon yok: %s" % (sid, sab))
                elif sab and not sab.startswith("templates/"):
                    v("C21", "%s: şablon yolu templates/ altında değil: %s" % (sid, sab))
            if gated_idx and gated_idx != list(range(len(gated_idx))):
                v("C07", "%s: insan_kapisi adımları alt workflow başında ardışık değil" % aid)
            # C08
            expect = ([a["uretir"]] if a.get("tur") == "kapi" and a.get("uretir") else []) + union
            if list(a.get("sinir_kapisi") or []) != expect:
                v("C08", "%s: sinir_kapisi %r, adımlardan türetilen %r" % (aid, a.get("sinir_kapisi"), expect))
            # C09
            if a.get("tur") == "kapi" and a.get("uretir"):
                pk = "gates/%s-{date}.md" % a["uretir"]
                if not any(pk in (s.get("cikti") or []) and s.get("model_kademesi") == "director" for s in steps):
                    v("C09", "%s: paket adımı (director, cikti %s) yok" % (aid, pk))
        # C10
        for dl in DALS:
            want = path_ids(cat, faz, dl)
            got = (f.get("paths") or {}).get(dl)
            if not got:
                v("C10", "%s: paths.%s boş" % (faz, dl))
            elif got != want:
                v("C10", "%s: paths.%s %r, türetilen %r" % (faz, dl, got, want))
        # C11
        r = f.get("rigor") or {}
        if r.get("full") != "all":
            v("C11", "%s: rigor.full 'all' değil" % faz)
        known = set(phase_steps)

        def _check_tokens(x, lvl):
            if x == "all":
                return
            if isinstance(x, dict):
                for y in x.values():
                    _check_tokens(y, lvl)
                return
            for t in x or []:
                for part in str(t).split("|"):
                    if part not in known:
                        v("C11", "%s: rigor.%s fazda olmayan kimlik: %s" % (faz, lvl, part))
        for lvl in RIGORS:
            if lvl in r:
                _check_tokens(r[lvl], lvl)
        for k in (r.get("kosullu") or {}):
            if k not in known:
                v("C11", "%s: rigor.kosullu fazda olmayan kimlik: %s" % (faz, k))
        # C12
        for dl in DALS:
            if not _start_after_ok((f.get("start_after") or {}).get(dl), enum):
                v("C12", "%s: start_after.%s dilbilgisi dışı: %r" % (faz, dl, (f.get("start_after") or {}).get(dl)))
        # C15
        bk = f.get("butce_kovasi") or {}
        for kova in enum.get("kova", []):
            if kova not in bk:
                v("C15", "%s: butce_kovasi %s yok" % (faz, kova))
    for k in cat.get("kulvarlar", []):
        if not _start_after_ok(k.get("start_after"), enum):
            v("C12", "kulvar %s/%s: start_after dilbilgisi dışı: %r" % (k.get("faz"), k.get("is"), k.get("start_after")))

    # C13, C14
    crit_ids, all_ids = {}, set()
    kontrol_turleri = set((enum.get("kontrol_tur") or {}).keys())
    for k, g in gates.items():
        for c in g.get("olcutler", []):
            cid = c.get("id", "?")
            if not cid.startswith(k + "."):
                v("C13", "%s: ölçüt kimliği %s. ile başlamıyor: %s" % (k, k, cid))
            if cid in crit_ids:
                v("C13", "%s: ölçüt kimliği tekrar (%s)" % (cid, crit_ids[cid]))
            crit_ids[cid] = k
            ol = c.get("olcum") or {}
            for x in ("kaynak", "sorgu", "pencere"):
                if not isinstance(ol.get(x), str) or not ol.get(x).strip():
                    v("C13", "%s: olcum.%s boş" % (cid, x))
            tip = c.get("tip")
            if tip not in enum.get("olcut_tip", []):
                v("C13", "%s: tip geçersiz: %r" % (cid, tip))
            if c.get("karar_veren") not in enum.get("karar_veren", []):
                v("C13", "%s: karar_veren geçersiz: %r" % (cid, c.get("karar_veren")))
            if tip == "deterministik":
                kt = c.get("kontrol")
                if not isinstance(kt, dict) or kt.get("tur") not in kontrol_turleri:
                    v("C13", "%s: deterministik ölçütte bilinen kontrol.tur yok" % cid)
            if tip == "ayri_baglam" and not c.get("ajan"):
                v("C13", "%s: ayri_baglam ölçütte ajan yok" % cid)
        for y in g.get("yonlendirici", []) or []:
            all_ids.add(y.get("id"))
    all_ids |= set(crit_ids)
    for k, target in EK_H.items():
        if k in gates and target not in (gates[k].get("on_kosul_olcut") or []):
            v("C14", "%s: on_kosul_olcut %s içermiyor" % (k, target))
    for k, g in gates.items():
        for t in g.get("on_kosul_olcut") or []:
            if t not in crit_ids:
                v("C14", "%s: on_kosul_olcut hedefi yok: %s" % (k, t))

    # C16
    docs = [("workflow-catalog", cat), ("metrics", metrics or {})] + [("gates/" + k, g) for k, g in gates.items()]
    for name, obj in docs:
        for where, s in _walk_strings(obj, name):
            for pat, why in BAD_TEXT:
                if pat.search(s):
                    v("C16", "%s: %s: %s" % (where, why, s[:100]))

    # C17
    if metrics is not None:
        mids = set()
        tablo = set("pazartesi.%s" % k for k in (metrics.get("pazartesi") or {}))
        for m in metrics.get("metrikler", []):
            mids.add(m.get("id"))
            for u in m.get("kullanildigi") or []:
                if u not in all_ids and u not in tablo:
                    v("C17", "metrik %s: kullanildigi ölçütü yok: %s" % (m.get("id"), u))
        for k, g in gates.items():
            for c in g.get("olcutler", []):
                for mid in re.findall(r"metrik:\s*([a-z][a-z0-9_]*)", (c.get("olcum") or {}).get("sorgu") or ""):
                    if mid not in mids:
                        v("C17", "%s: andığı metrik tanımlı değil: %s" % (c.get("id"), mid))
    return V, S


# ---- CLI --------------------------------------------------------------------------------------------------------
def _print_steps(steps):
    for s in steps:
        mark = " [%s]" % ",".join(s["insan_kapisi"]) if s.get("insan_kapisi") else ""
        print("%-8s %-22s %-26s %s%s" % (s["id"], s["alt_workflow"], s["slot"], ", ".join(s.get("cikti") or []) or "-", mark))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="catalog.py", description="z2o-startup-founder catalog")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("load", "validate", "paths", "steps", "twin-check"):
        p = sub.add_parser(name)
        p.add_argument("--dir")
        if name in ("load", "validate", "paths", "steps"):
            p.add_argument("--json", action="store_true")
        if name == "validate":
            p.add_argument("--strict", action="store_true")
        if name in ("paths", "steps"):
            p.add_argument("--faz", required=True)
            p.add_argument("--dal", required=(name == "paths"))
            p.add_argument("--rigor", required=(name == "paths"))
            p.add_argument("--mod")
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 0 if e.code == 0 else 2
    if not a.cmd:
        ap.print_usage(sys.stderr)
        return 2
    try:
        if a.cmd == "twin-check":
            probs = twin_problems(a.dir)
            for p in probs:
                print("C01 %s" % p)
            return 1 if probs else 0
        if a.cmd == "validate":
            V, S = validate(a.dir, strict=a.strict)
            if a.json:
                print(json.dumps({"gecerli": not V, "ihlaller": [{"kod": c, "metin": t} for c, t in V],
                                  "atlanan": [{"kod": c, "metin": t} for c, t in S]}, ensure_ascii=False, indent=1))
            else:
                for c, t in S:
                    sys.stderr.write("SKIP %s %s\n" % (c, t))
                for c, t in V:
                    print("%s %s" % (c, t))
                if not V:
                    print("ok: C01-C21 ihlal yok%s" % (" (%d atlandı)" % len(S) if S else ""))
            return 1 if V else 0
        cat = load_catalog(a.dir)
        if a.cmd == "load":
            if a.json:
                print(json.dumps(cat, ensure_ascii=False, indent=1))
            else:
                n = sum(1 for _ in iter_steps(cat))
                print("faz %d, alt workflow %d, adım %d" % (len(cat["fazlar"]), sum(len(f["alt_workflowlar"]) for f in cat["fazlar"]), n))
            return 0
        if a.cmd == "paths":
            ids = path_ids(cat, a.faz, a.dal, a.rigor, a.mod)
            print(json.dumps(ids) if a.json else " ".join(ids))
            return 0
        if a.cmd == "steps":
            steps = select_steps(cat, a.faz, a.dal, a.rigor, a.mod)
            ph = phase(cat, a.faz)
            if a.json:
                print(json.dumps({"faz": a.faz, "ad": ph.get("ad"), "olgunluk": ph.get("olgunluk"), "director": ph.get("director"),
                                  "playbook_bolum": ph.get("playbook_bolum"), "dal": a.dal, "rigor": a.rigor, "mod": a.mod,
                                  "adimlar": steps}, ensure_ascii=False, indent=1))
            else:
                print("%s %s (olgunluk: %s, director: %s)" % (a.faz, ph.get("ad"), ph.get("olgunluk"), ph.get("director")))
                _print_steps(steps)
            return 0
    except UsageError as e:
        sys.stderr.write("catalog.py: %s\n" % e)
        return 2
    except (OSError, ValueError) as e:
        sys.stderr.write("catalog.py: %s\n" % e)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
