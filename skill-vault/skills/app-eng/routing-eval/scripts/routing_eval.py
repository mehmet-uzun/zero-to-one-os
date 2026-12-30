#!/usr/bin/env python3
"""Offline trigger test for the prompt router: fixtures in, top-1 / top-3 accuracy and a receipt out.

Subcommands:
  run     score fixtures against the router offline (no network, no model)
  gen     generate positive fixtures from `examples` fields in _meta.json or SKILL.md frontmatter
  pack    write per-fixture router context for a model-in-the-loop run (subagents choose a method)
  score   score the answers of such a run (answers.jsonl lines: {"id": ..., "chosen": "<name>" or "none"})

Fixture line (JSONL; lines starting with // or # are comments):
  {"intent": "...", "expected": "<method name>" | "none", "ambiguous_with": ["<name>"], "accept": ["<name>"],
   "split": "held-out" (optional), "id": "optional"}
Kinds are inferred: expected "none" is a no-method fixture; ambiguous_with makes it adversarial; otherwise positive.

The scoring calls the router's own selection pipeline (gate, BM25, second-stage rerank), imported from --router
(default: the router script of the core plugin, found relative to this file), so the eval cannot drift from the hook.
Runs are isolated: no local overlay, no MASTER_ROUTER_* environment, a fresh time budget per prompt. The router's time budgets
(budget_ms, native_budget_ms) are lifted: the eval measures selection, not latency, so machine load cannot drop the native layer
or the second stage and change the result.
--live [DIR] (run): the production receipt. DIR (default MASTER_LOCAL_DIR, else ~/.claude/master-local) is the overlay and
DIR/router.json the config unless --config is given. The receipt gets a "live" block: dir, config, sha256 of index.local.json,
index.native.json, router.json and the ownership file, documents per layer and JEV_ROUTER. It measures the deterministic candidate
pool only (no Jev inject). A live receipt holds personal names, so it is never written under the repository's evals/ (exit 2);
without --out it goes to <tmp>/routing-eval/receipt-live-<date>.json.
Native and ownership output are read as the hook prints them: a selected line's own name decides top-1; its
"(alternative: X)" members count for top-3 (they are on the same line). Names match the router's identity set (full name,
and the bare name for repo entries), so "z2o-os:<name>" and "<name>" both name a repo method. Optional fixture "cwd" is
passed to the router (project-scoped native skills are candidates only under their project).
--accept-map FILE (local sets): every fixture name (expected, accept, ambiguous_with) and every selected entry's full name
(the router identity key) go through the same norm(): prefixes in onek_soy are stripped unless the result is in
onek_soy_haric, then a takma_ad value maps to its canonical key (names in takma_ad_olmaz never alias). With lenient_native
false, entries whose cluster starts with "native:" do not widen the lenient set. Without the flag nothing changes.
Receipt: a held-out result row keeps only id, split and the pass bits, and its failure and regression entries only the id,
so held-out intents and answers stay out of tuning. --baseline matches fixtures by id (by intent when the id is not found).
Fixtures with split "generated" are smoke tests (their text is already in the index) and are excluded from the gate.
Exit code: 0 gate passed, 1 gate failed or regression, 2 usage or read error. Standard library only.
"""
import argparse, hashlib, importlib.util, inspect, json, math, os, re, sys, tempfile, time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve()
CORE = HERE.parents[4] if len(HERE.parents) > 4 else HERE.parent
DEFAULT_ROUTER = CORE / "scripts" / "router.py"
DEFAULT_INDEX = CORE / "router" / "index.json"
REPO_EVALS = CORE.parents[1] / "evals" if len(CORE.parents) > 1 else None
EVAL_BUTCE_MS = 10 ** 9
LIVE_FILES = ("index.local.json", "index.native.json", "router.json")


def sha256(path):
    h = hashlib.sha256()
    h.update(Path(path).read_bytes())
    return h.hexdigest()[:16]


def load_router(path, index, local_dir=None, config=None):
    """Import the router isolated from the user's overlay and environment, pointed at `index`."""
    for k in [k for k in os.environ if k.startswith("MASTER_ROUTER_")]:
        del os.environ[k]
    os.environ["MASTER_LOCAL_DIR"] = str(local_dir) if local_dir else tempfile.mkdtemp(prefix="routing-eval-empty-")
    if config:
        os.environ["MASTER_ROUTER_CONFIG"] = str(config)
    spec = importlib.util.spec_from_file_location("router_under_test", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for need in ("sec", "ayar", "yukle", "ara"):
        if not hasattr(mod, need):
            raise ValueError(f"router {path} has no '{need}': this eval targets the two-stage router API")
    mod.INDEKS = Path(index)
    return mod


def eval_ayari(router):
    """Router config with the time budgets lifted (see the module note)."""
    cfg = router.ayar()
    cfg["budget_ms"] = cfg["native_budget_ms"] = EVAL_BUTCE_MS
    return cfg


def live_dir(arg):
    if arg is not True:
        return Path(arg).expanduser()
    return Path(os.environ.get("MASTER_LOCAL_DIR") or Path.home() / ".claude" / "master-local")


def under(path, root):
    try:
        Path(path).resolve().relative_to(Path(root).resolve())
        return True
    except ValueError:
        return False


def live_block(router, cfg, docs, d, config):
    files = list(LIVE_FILES)
    if isinstance(cfg.get("sahiplik"), str) and cfg["sahiplik"] not in files:
        files.append(cfg["sahiplik"])
    katman = getattr(router, "katman", lambda b: "native" if b.get("kaynak") == "native" else ("yerel" if b.get("yerel") else "repo"))
    counts = {"repo": 0, "yerel": 0, "native": 0}
    for b in docs:
        counts[katman(b)] = counts.get(katman(b), 0) + 1
    return {"dir": str(d), "config": str(config) if config else None,
            "sha256": {f: sha256(d / f) for f in files if (d / f).is_file()}, "docs": counts,
            "jev_router": os.environ.get("JEV_ROUTER") or "unset",
            "note": "deterministic candidate pool; the live Jev inject path is not measured"}


def names_of(router, b):
    """Names a selected doc answers to, by the router's own identity rule (older router: its name only)."""
    f = getattr(router, "kimlikler", None)
    return set(f(b)) if f else {b["ad"]}


def load_accept_map(path):
    """norm(name) and lenient_native from an accept-map JSON (onek_soy, onek_soy_haric, takma_ad, takma_ad_olmaz, lenient_native)."""
    m = json.loads(Path(path).read_text(encoding="utf-8"))
    onek = [str(x) for x in m.get("onek_soy") or []]
    haric = set(m.get("onek_soy_haric") or [])
    olmaz = set(m.get("takma_ad_olmaz") or {})
    takma = {}
    for kanon, adlar in (m.get("takma_ad") or {}).items():
        if kanon in olmaz:
            continue
        for x in adlar or []:
            if x not in olmaz and x != kanon:
                takma[x] = kanon

    def norm(ad):
        ad = str(ad)
        for o in onek:
            if ad.startswith(o) and ad[len(o):] not in haric:
                ad = ad[len(o):]
                break
        return takma.get(ad, ad)
    return norm, m.get("lenient_native", True) is not False


def hook_select(router, cfg, state, prompt, cwd=None, name=None):
    """Return (selected docs, ranked names, alternative docs per selected line) as the UserPromptSubmit hook would:
    skip rules, then the router pipeline (ownership merge and native quota included)."""
    prompt = re.sub(r"<pasted_content[^>]*>.*?</pasted_content[^>]*>", " ", (prompt or "").strip(), flags=re.S).strip()
    if not prompt or prompt.startswith("/") or len(prompt) < 12:
        return [], [], []
    router.T0 = time.monotonic()  # the router's time budget counts from import; reset it for every prompt
    kw = {"cwd": cwd} if "cwd" in inspect.signature(router.sec).parameters else {}
    try:
        chosen, info = router.sec(prompt[:4000], cfg, *state, **kw)
    except Exception:
        chosen, info = [], {}  # the hook fails open: no suggestion
    scores, _q = router.ara(prompt[:4000], *state)
    sel = [b for _s, b, _f in chosen]
    key = getattr(router, "anahtar", lambda b: b["ad"])
    ek = info.get("ek") or {}
    komut = getattr(router, "guclu_komut", None)
    if komut:  # the hook prints the strong command line too; with no method it needs the top raw rank
        try:
            k = komut(prompt[:4000], *state, ilk_sira=not sel)
        except TypeError:
            k = komut(prompt[:4000], *state) if sel else None  # older router: command only next to methods
        if k and all(key(k) != key(b) for b in sel):
            ilk = getattr(router, "komut_ilk", None)  # the hook writes a command that outranks every method first
            if ilk and ilk(prompt[:4000], k, *state):
                sel.insert(0, k)
            else:
                sel.append(k)
    alts = [list((ek.get(key(b)) or {}).get("alternatif") or []) for b in sel]
    return sel, [(name or (lambda b: b["ad"]))(b) for _s, b in scores], alts


def load_fixtures(paths, default_split):
    out = []
    for p in paths:
        for n, line in enumerate(Path(p).read_text(encoding="utf-8").splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("//") or line.startswith("#"):
                continue
            try:
                f = json.loads(line)
            except ValueError as e:
                raise ValueError(f"{p}:{n}: invalid JSON ({e})")
            if "intent" not in f:
                raise ValueError(f"{p}:{n}: missing intent")
            exp = f.get("expected", f.get("expected_skill"))
            if exp in (None, "", "none", "None"):
                kind, exp = "none", None
            else:
                kind = "adversarial" if f.get("ambiguous_with") else "positive"
            out.append({"id": f.get("id") or f"{Path(p).name}:{n}", "intent": f["intent"], "expected": exp, "kind": kind,
                        "ambiguous_with": list(f.get("ambiguous_with") or []), "accept": list(f.get("accept") or []),
                        "split": f.get("split", default_split), **({"cwd": f["cwd"]} if f.get("cwd") else {})})
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - r) / d, 3), round((c + r) / d, 3))


def evaluate(fix, router, cfg, state, docs, norm=None, lenient_native=True):
    """norm (from --accept-map): fixture names and each entry's full name are compared after norm(); None keeps the old rule."""
    if norm:
        key = getattr(router, "anahtar", lambda b: b["ad"])
        dname = lambda d: norm(key(d))
        ident = lambda b: {dname(b)}
        fname = norm
    else:
        dname = lambda d: d["ad"]
        ident = lambda b: names_of(router, b)
        fname = lambda n: n
    cluster_of = {dname(d): d.get("kume", "") for d in docs}
    names_by_cluster = {}
    for d in docs:
        if not lenient_native and str(d.get("kume", "")).startswith("native:"):
            continue  # native clusters do not widen the lenient set
        names_by_cluster.setdefault(d.get("kume", ""), set()).add(dname(d))
    results = []
    for f in fix:
        chosen, names_ranked, alts = hook_select(router, cfg, state, f["intent"], f.get("cwd"), name=dname if norm else None)
        sel = [b["ad"] for b in chosen]
        ids = [ident(b) for b in chosen]
        line_ids = [ids[i].union(*[ident(x) for x in alts[i]]) for i in range(len(ids))]
        r = {k: f[k] for k in ("id", "intent", "kind", "expected", "split")}
        r["selected"] = sel
        if any(alts):
            r["alternatives"] = [[x["ad"] for x in al] for al in alts]
        r["raw_rank"] = None
        if f["kind"] == "none":
            r["unneeded_suggestion"] = bool(sel)
            r["pass_strict_top3"] = r["pass_lenient_top3"] = not sel
            r["pass_strict_top1"] = r["pass_lenient_top1"] = not sel
        else:
            exp = fname(f["expected"])
            strict_set = {exp, *map(fname, f["accept"])}
            cl = cluster_of.get(exp, "")
            lenient_set = set(strict_set) | (names_by_cluster.get(cl, set()) if cl else set())
            confusers = set(map(fname, f["ambiguous_with"])) - strict_set
            if exp in names_ranked:
                r["raw_rank"] = names_ranked.index(exp) + 1
            first_ok = next((i for i, n in enumerate(line_ids) if n & strict_set), None)
            first_conf = next((i for i, n in enumerate(ids) if n & confusers), None)
            captured = first_conf is not None and (first_ok is None or first_conf < first_ok)
            r["captured_by"] = sel[first_conf] if captured else None
            r["pass_strict_top1"] = bool(sel) and bool(ids[0] & strict_set)
            r["pass_strict_top3"] = any(n & strict_set for n in line_ids[:3]) and not captured
            r["pass_lenient_top1"] = bool(sel) and bool(ids[0] & lenient_set)
            r["pass_lenient_top3"] = any(n & lenient_set for n in line_ids[:3]) and not captured
            r["wrong_suggestion"] = bool(sel) and not (ids[0] & lenient_set)
        results.append(r)
    return results


def summarize(results):
    def block(rs):
        exp = [r for r in rs if r["kind"] != "none"]
        none = [r for r in rs if r["kind"] == "none"]
        n = len(exp)
        s3 = sum(r["pass_strict_top3"] for r in exp)
        out = {"n": len(rs), "n_expected": n, "n_no_method": len(none),
               "strict_top1": round(sum(r["pass_strict_top1"] for r in exp) / n, 3) if n else None,
               "strict_top3": round(s3 / n, 3) if n else None,
               "strict_top3_ci95": wilson(s3, n) if n else None,
               "lenient_top1": round(sum(r["pass_lenient_top1"] for r in exp) / n, 3) if n else None,
               "lenient_top3": round(sum(r["pass_lenient_top3"] for r in exp) / n, 3) if n else None,
               "wrong_suggestion_rate": round(sum(r.get("wrong_suggestion", False) for r in exp) / n, 3) if n else None,
               "unneeded_suggestion_rate": round(sum(r["unneeded_suggestion"] for r in none) / len(none), 3) if none else None}
        return out
    summary = {"all": block(results)}
    summary["gated"] = block([r for r in results if r["split"] != "generated"])
    for split in sorted({r["split"] for r in results}):
        summary[split] = block([r for r in results if r["split"] == split])
    return summary


def gate(summary, args):
    key = "strict_top3" if args.gate == "strict" else "lenient_top3"
    reasons = []
    val = summary["gated"][key]
    if val is None:
        reasons.append("no hand-written fixtures with an expected method (generated fixtures are not gated)")
    elif val < args.threshold:
        reasons.append(f"{key} {val} is below the threshold {args.threshold}")
    ho = summary.get("held-out")
    if ho and ho[key] is not None and ho[key] < args.threshold:
        reasons.append(f"held-out {key} {ho[key]} is below the threshold {args.threshold}")
    un = summary["gated"]["unneeded_suggestion_rate"]
    if un is not None and un > args.max_unneeded:
        reasons.append(f"unneeded suggestion rate {un} is above {args.max_unneeded}")
    return reasons


def compare_baseline(results, base_path, key="pass_strict_top3"):
    try:
        base = json.loads(Path(base_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, f"cannot read baseline {base_path}: {e}"
    rows = base.get("results", [])
    by_id = {r["id"]: r for r in rows if r.get("id") is not None}
    by_intent = {r["intent"]: r for r in rows if "intent" in r}  # receipts without ids match by intent

    def prev(r):
        return by_id.get(r["id"]) or by_intent.get(r["intent"])
    regressions = [{"id": r["id"]} if held_out(r) else {"id": r["id"], "intent": r["intent"], "was": prev(r).get("selected"), "now": r["selected"]}
                   for r in results if prev(r) and prev(r).get(key) and not r.get(key)]
    return {"baseline_fixtures_sha": base.get("fixtures_sha256"), "compared": sum(bool(prev(r)) for r in results),
            "regressions": regressions}, None


def held_out(r):
    return r["split"] == "held-out"


HELD_OUT_KEYS = ("id", "split", "pass_strict_top1", "pass_strict_top3", "pass_lenient_top1", "pass_lenient_top3")


def cmd_run(args):
    for p in [args.router, args.index] + args.fixtures + args.held_out:
        if not Path(p).exists():
            print(f"error: not found: {p}", file=sys.stderr)
            return 2
    fix = load_fixtures(args.fixtures, "dev") + load_fixtures(args.held_out, "held-out")
    if not fix:
        print("error: no fixtures", file=sys.stderr)
        return 2
    live = None
    if args.live:
        live = live_dir(args.live)
        if args.local_dir:
            print("error: give --live or --local-dir, not both", file=sys.stderr)
            return 2
        if not any((live / f).is_file() for f in LIVE_FILES[:2]):
            print(f"error: no index.local.json or index.native.json in {live}", file=sys.stderr)
            return 2
        args.local_dir = live
        if not args.config and (live / "router.json").is_file():
            args.config = str(live / "router.json")
        args.out = args.out or str(Path(tempfile.gettempdir()) / "routing-eval" / f"receipt-live-{args.date or datetime.now().astimezone().strftime('%Y-%m-%d')}.json")
        if REPO_EVALS is not None and under(args.out, REPO_EVALS):
            print(f"error: a live receipt holds personal names; write it outside {REPO_EVALS}", file=sys.stderr)
            return 2
    router = load_router(args.router, args.index, args.local_dir, args.config)
    cfg = eval_ayari(router)
    if args.topk:
        cfg["topk"] = max(1, min(args.topk, 5))
    state = router.yukle(cfg)
    norm, lenient_native = load_accept_map(args.accept_map) if args.accept_map else (None, True)
    results = evaluate(fix, router, cfg, state, state[0], norm, lenient_native)
    summary = summarize(results)
    reasons = gate(summary, args)
    receipt = {"date": args.date or datetime.now().astimezone().strftime("%Y-%m-%d"), "index_sha256": sha256(args.index),
               "router_sha256": sha256(args.router), "fixtures_sha256": hashlib.sha256(
                   "".join(Path(p).read_text(encoding="utf-8") for p in args.fixtures + args.held_out).encode()).hexdigest()[:16],
               "router_config": {k: cfg[k] for k in ("topk", "shortlist", "gate", "fits")}, "overlay": bool(args.local_dir), "gate": {"mode": args.gate, "threshold": args.threshold}, "summary": summary,
               "failures": [{"id": r["id"]} if held_out(r) else r for r in results if not r["pass_strict_top3"]],
               "results": [{k: r[k] for k in HELD_OUT_KEYS} if held_out(r) else r for r in results]}
    if args.baseline:
        cmp, err = compare_baseline(results, args.baseline)
        if err:
            print("error: " + err, file=sys.stderr)
            return 2
        receipt["baseline"] = cmp
        if cmp["regressions"]:
            reasons.append(f"{len(cmp['regressions'])} fixture(s) that passed in the baseline now fail")
    layers = {k: cfg[k] for k in ("native", "uzunluk_taban") if cfg.get(k) is True}
    if cfg.get("_kurallar"):
        layers["ownership_rules"] = len(cfg["_kurallar"])
    if layers.get("native") is True:
        layers["native_docs"] = sum(d.get("kaynak") == "native" for d in state[0])
        layers["native_kota"] = cfg.get("native_kota", 2)
    if args.accept_map:
        receipt["accept_map"] = {"path": str(args.accept_map), "sha256": sha256(args.accept_map), "lenient_native": lenient_native}
    if layers:
        receipt["layers"] = layers  # only when a native or ownership layer is on: a repo receipt stays byte-comparable
    if live is not None:
        receipt["live"] = live_block(router, cfg, state[0], live, args.config)
    receipt["gate"]["passed"] = not reasons
    receipt["gate"]["reasons"] = reasons
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(receipt, ensure_ascii=False, indent=1), encoding="utf-8")
        if live is not None:
            print(f"live receipt: {args.out}", file=sys.stderr)
    if args.json:
        print(json.dumps(receipt, ensure_ascii=False, indent=1))
    else:
        print_report(receipt)
    return 0 if not reasons else 1


def print_report(rc):
    print(f"routing-eval {rc['date']}  index {rc['index_sha256']}  router {rc['router_sha256']}  fixtures {rc['fixtures_sha256']}")
    for name, s in rc["summary"].items():
        print(f"[{name}] n={s['n']} expected={s['n_expected']} no-method={s['n_no_method']}  strict top1 {s['strict_top1']} "
              f"top3 {s['strict_top3']} (95% CI {s['strict_top3_ci95']})  lenient top1 {s['lenient_top1']} top3 {s['lenient_top3']}  "
              f"wrong {s['wrong_suggestion_rate']}  unneeded {s['unneeded_suggestion_rate']}")
    if rc["failures"]:
        print("failure inventory:")
        for r in rc["failures"]:
            if "intent" not in r:
                print(f"  - [held-out] {r['id']}")
                continue
            extra = f" captured_by={r['captured_by']}" if r.get("captured_by") else ""
            print(f"  - [{r['kind']}] {r['intent'][:90]!r} expected={r['expected']} got={r['selected'][:3]} raw_rank={r['raw_rank']}{extra}")
    if "baseline" in rc:
        print(f"baseline: compared {rc['baseline']['compared']}, regressions {len(rc['baseline']['regressions'])}")
        for g in rc["baseline"]["regressions"]:
            if "intent" not in g:
                print(f"  - regression: {g['id']} (held-out)")
                continue
            print(f"  - regression: {g['intent'][:90]!r} was {(g['was'] or [])[:3]} now {(g['now'] or [])[:3]}")
    print("GATE " + ("PASS" if rc["gate"]["passed"] else "FAIL: " + "; ".join(rc["gate"]["reasons"])))


def split_list(val):
    if isinstance(val, list):
        return [str(x).strip(" '\"") for x in val if str(x).strip()]
    return [x.strip(" -'\"[]") for x in re.split(r"[,\n]", str(val or "")) if x.strip(" -'\"[]")]


def examples_from(root):
    """Examples declared by components: `ornekler` or `examples` in _meta.json, `examples` in SKILL.md frontmatter."""
    out = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in {".git", "node_modules", "__pycache__", ".sources", ".cache"}]
        name, examples = None, []
        if "_meta.json" in files:
            try:
                m = json.loads((Path(dirpath) / "_meta.json").read_text(encoding="utf-8"))
            except ValueError:
                m = {}
            name, examples = m.get("ad"), split_list(m.get("ornekler") or m.get("examples"))
        if not examples and "SKILL.md" in files:
            t = (Path(dirpath) / "SKILL.md").read_text(encoding="utf-8", errors="replace")
            fm = re.match(r"^---\s*\n(.*?)\n---", t, re.S)
            if fm:
                n = re.search(r"^name\s*:\s*(.+)$", fm.group(1), re.M)
                e = re.search(r"^examples\s*:\s*(.*?)(?=^[A-Za-z][\w-]*\s*:|\Z)", fm.group(1) + "\n", re.S | re.M)
                name = name or (n.group(1).strip(" '\"") if n else None)
                examples = split_list(e.group(1)) if e else []
        for ex in examples:
            if name:
                out.append({"intent": ex, "expected": name, "split": "generated"})
    return out


def cmd_gen(args):
    rows = examples_from(args.root)
    if args.index:
        for d in json.loads(Path(args.index).read_text(encoding="utf-8")).get("belgeler", []):
            rows += [{"intent": ex, "expected": d["ad"], "split": "generated"} for ex in d.get("ornek", [])]
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    print(f"{len(rows)} fixture(s) generated (split 'generated', not gated: the examples are already in the index); "
          "keep the hand-written held-out set separate", file=sys.stderr)
    return 0


def cmd_pack(args):
    router = load_router(args.router, args.index, args.local_dir, args.config)
    cfg = eval_ayari(router)
    if args.topk:
        cfg["topk"] = max(1, min(args.topk, 5))
    state = router.yukle(cfg)
    fix = load_fixtures(args.fixtures + args.held_out, "dev")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    pack = []
    for f in fix:
        chosen, _, alts = hook_select(router, cfg, state, f["intent"], f.get("cwd"))
        ctx = "\n".join(f"- {b['ad']} [{b['tur']}]: {b['tetik'][:220]} -> {b['yol']}"
                        + (" (alternative: " + ", ".join(x["ad"] for x in al) + ")" if al else "") for b, al in zip(chosen, alts))
        pack.append({"id": f["id"], "intent": f["intent"], "router_context": ctx or "(the router suggested nothing)"})
    (out / "pack.json").write_text(json.dumps(pack, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "instructions.txt").write_text(
        "For each item in pack.json, read the user intent and the router's suggestions. Choose the single method you would use,\n"
        "or \"none\" if no method is needed. Judge only from the suggestions shown. Write one JSON line per item to answers.jsonl:\n"
        '{"id": "<id>", "chosen": "<method name or none>"}\n', encoding="utf-8")
    print(f"wrote {out/'pack.json'} ({len(pack)} items) and instructions.txt")
    return 0


def cmd_score(args):
    fix = {f["id"]: f for f in load_fixtures(args.fixtures + args.held_out, "dev")}
    answers = {}
    for line in Path(args.answers).read_text(encoding="utf-8").splitlines():
        if line.strip():
            a = json.loads(line)
            answers[a["id"]] = a.get("chosen")
    right, n, missing, wrong = 0, 0, [], []
    for i, f in fix.items():
        if i not in answers:
            missing.append(i)
            continue
        n += 1
        ok = answers[i] in ("none", None, "") if f["kind"] == "none" else answers[i] in {f["expected"], *f["accept"]}
        right += ok
        if not ok:
            wrong.append({"id": i, "intent": f["intent"][:90], "expected": f["expected"], "chosen": answers[i]})
    acc = round(right / n, 3) if n else None
    print(json.dumps({"answered": n, "missing": len(missing), "accuracy": acc, "ci95": wilson(right, n), "wrong": wrong}, ensure_ascii=False, indent=1))
    if missing:
        print("incomplete: unanswered fixtures do not count as correct", file=sys.stderr)
        return 1
    return 0 if acc is not None and acc >= args.threshold else 1


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    def common(p, fixtures=True):
        p.add_argument("--router", default=str(DEFAULT_ROUTER))
        p.add_argument("--index", default=str(DEFAULT_INDEX))
        p.add_argument("--topk", type=int, default=None, help="override the router's top-k (1-5)")
        p.add_argument("--local-dir", help="include this local overlay directory (default: none, for reproducibility)")
        p.add_argument("--config", help="router config JSON (default: router defaults)")
        if fixtures:
            p.add_argument("--fixtures", action="append", default=[], help="fixture JSONL (repeatable)")
            p.add_argument("--held-out", action="append", default=[], help="held-out fixture JSONL, written before any tuning")
    r = sub.add_parser("run")
    common(r)
    r.add_argument("--gate", choices=["strict", "lenient"], default="strict")
    r.add_argument("--threshold", type=float, default=0.9)
    r.add_argument("--max-unneeded", type=float, default=0.2)
    r.add_argument("--baseline", help="previous receipt JSON; any fixture that passed there and fails now is a regression")
    r.add_argument("--out", help="write the receipt here")
    r.add_argument("--date")
    r.add_argument("--json", action="store_true")
    r.add_argument("--accept-map", help="accept-map JSON (local sets): name normalization and lenient_native; default: none")
    r.add_argument("--live", nargs="?", const=True, metavar="DIR",
                   help="production receipt from a local overlay (default MASTER_LOCAL_DIR or ~/.claude/master-local); never under evals/")
    r.set_defaults(fn=cmd_run)
    g = sub.add_parser("gen")
    g.add_argument("--root", required=True)
    g.add_argument("--index", help="also take the `ornek` lists from this router index")
    g.add_argument("--out")
    g.set_defaults(fn=cmd_gen)
    pk = sub.add_parser("pack")
    common(pk)
    pk.add_argument("--out", required=True)
    pk.set_defaults(fn=cmd_pack)
    sc = sub.add_parser("score")
    sc.add_argument("--fixtures", action="append", default=[])
    sc.add_argument("--held-out", action="append", default=[])
    sc.add_argument("--answers", required=True)
    sc.add_argument("--threshold", type=float, default=0.9)
    sc.set_defaults(fn=cmd_score)
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.cmd in ("run", "pack", "score") and not (args.fixtures or args.held_out):
        print("error: give --fixtures and/or --held-out", file=sys.stderr)
        return 2
    try:
        return args.fn(args)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
