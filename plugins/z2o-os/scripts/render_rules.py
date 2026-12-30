#!/usr/bin/env python3
"""Renders the z2o-os rule and CLAUDE.md block templates with the zero-to-one-os profile.

Templates: plugins/z2o-os/templates/rules/<name>.md (path-scoped rules, installed as <claude_home>/rules/am-<name>.md)
and plugins/z2o-os/templates/claude-md/<name>.md (a marked block for <claude_home>/CLAUDE.md). Contract and syntax:
plugins/z2o-os/templates/README.md. Reading never writes a file; only --out writes, and never over an existing file
without --force. Installing a rendered file into ~/.claude is the setup command's job (persistent configuration,
approval first).

Usage:
  render_rules.py [--profile PATH] [--only a,b] [--json]      rendered text and target list on stdout
  render_rules.py ... --out DIR [--force]                       writes DIR/am-<name>.md
  render_rules.py --check PATH...                               installed copies against template and profile
  render_rules.py --suggest-task-map [--json]                   installed tools per area, alphabetical (no source order)
  render_rules.py --list | --self-test
Exit codes: 0 ok, 1 drift (--check), 2 template or profile error, 5 needs-input (every selected template), 6 target exists.
Standard library only, Python 3.9.
"""
import argparse, collections, hashlib, importlib.util, json, math, os, re, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = HERE.parent
TEMPLATES = CORE / "templates"
KINDS = (("rules", "rule"), ("claude-md", "claude-md-block"))
MARK = re.compile(r"am-template: (?P<name>[a-z0-9][a-z0-9-]*)@(?P<ver>\d+)(?: needs=(?P<needs>[a-z0-9_.,\[\]]+))?(?: sha256=(?P<sha>[0-9a-f]{64}))?")
TOKEN = re.compile(r"\{\{(\?)?(\.?[A-Za-z_][\w.\[\]-]*|\.)(?:=([\w-]+))?(?:\|([a-z]+))?\}\}")
EACH = re.compile(r"\{\{#each ([A-Za-z_][\w.\[\]]*)(?: where (!)?([a-z_]+))?\}\}(.*?)\{\{/each\}\}")
DATE_CMD = {"YYYY-MM-DD": "date +%Y-%m-%d", "DDMMYY": "date +%d%m%y", "YYMMDD": "date +%y%m%d", "DD.MM.YYYY": "date +%d.%m.%Y"}
VM_DELETE = {"colima": "`colima delete`", "podman": "`podman machine rm`"}
DELETE_FALLBACK = "`trash` (macOS 15+), `gio trash` or `trash-put`, whichever exists (none: delete by hand)"


class TemplateError(Exception):
    pass


def _load_profile_module():
    spec = importlib.util.spec_from_file_location("am_profile", str(HERE / "profile.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = _load_profile_module()


# ---- templates ---------------------------------------------------------------------------------------------
def templates():
    """[{name, version, kind, path, sha256, text, needs}] sorted by name."""
    out = []
    for sub, kind in KINDS:
        for f in sorted((TEMPLATES / sub).glob("*.md")):
            raw = f.read_bytes()
            text = raw.decode("utf-8")
            m = MARK.search("\n".join(text.splitlines()[:3]))
            if not m or m.group("name") != f.stem:
                raise TemplateError("%s: missing or wrong am-template marker" % f)
            out.append({"name": f.stem, "version": m.group("ver"), "kind": kind, "path": f, "text": text,
                        "sha256": hashlib.sha256(raw).hexdigest(), "needs": [k for k in (m.group("needs") or "").split(",") if k]})
    return sorted(out, key=lambda t: t["name"])


def target(t, prof):
    home = prof["paths"]["claude_home"]
    if t["kind"] == "rule":
        return os.path.join(home, "rules", "am-%s.md" % t["name"])
    return os.path.join(home, "CLAUDE.md")


# ---- values ------------------------------------------------------------------------------------------------
def _computed(prof):
    cmd = prof["delete"]["command"]
    return {
        "_delete": "`%s`" % cmd.replace(" {path}", "").replace("{path}", "").strip() if cmd else DELETE_FALLBACK,
        "_date_cmd": DATE_CMD.get(prof["locale"]["date_format"], DATE_CMD["YYYY-MM-DD"]),
        "_vm_delete": VM_DELETE.get(prof["selfhost"]["runtime"] or ""),
    }


def _empty(v):
    return v is None or v == "" or v == [] or v == {}


def _home_short(s, home):
    if home and (s == home or s.startswith(home.rstrip("/") + "/")):
        return "~" + s[len(home.rstrip("/")):]
    return s


def _fmt(v, home):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, list):
        return ", ".join(_fmt(x, home) for x in v)
    if isinstance(v, dict):
        return ", ".join("%s=%s" % (k, _fmt(v[k], home)) for k in sorted(v))
    if v is None:
        return ""
    return _home_short(str(v), home)


def _filter(name, v, home):
    if name == "dirglob":
        parts = [p for p in _fmt(v, home).replace("\\", "/").split("/") if p and p != "~"]
        return "**/%s/**" % "/".join(parts[-2:]) if parts else ""
    if name == "arrow":
        return " → ".join(_fmt(x, home) for x in (v or []))
    if name == "gate":
        return "; gate: %s" % _fmt(v, home) if not _empty(v) else ""
    raise TemplateError("unknown filter: %s" % name)


class Ctx(object):
    def __init__(self, prof, home):
        self.prof, self.home, self.comp = prof, home, _computed(prof)

    def value(self, key, item=None):
        if key == ".":
            return item
        if key.startswith("."):
            if not isinstance(item, dict):
                raise TemplateError("%s outside an each block" % key)
            v = item
            for part in key[1:].split("."):  # .a.b reads a nested field of the item
                v = v.get(part) if isinstance(v, dict) else None
            return v
        if key in self.comp:
            return self.comp[key]
        try:
            return P._dig(self.prof, key)
        except KeyError:
            raise TemplateError("unknown profile key: %s" % key)


def _subst(line, ctx, item=None):
    """Returns the line with tokens replaced, or None when an optional token is empty (the line, or the item, drops)."""
    drop = [False]

    def rep(m):
        opt, key, eq, flt = m.group(1), m.group(2), m.group(3), m.group(4)
        v = ctx.value(key, item)
        if eq is not None:
            if not opt:
                raise TemplateError("{{%s=%s}} needs the ? form" % (key, eq))
            if _fmt(v, ctx.home) != eq:
                drop[0] = True
            return ""
        if flt:
            s = _filter(flt, v, ctx.home)
        else:
            s = _fmt(v, ctx.home)
        if flt == "gate" and not opt:
            return s  # "; gate: X" or nothing
        if _empty(v) or s == "":
            if opt or item is not None:  # an empty value inside an each block drops that item
                drop[0] = True
                return ""
            raise TemplateError("required value is empty: %s" % key)
        return s

    out = TOKEN.sub(rep, line)
    return None if drop[0] else out


def _render_line(line, ctx):
    """[] (line dropped), or the rendered lines."""
    m = EACH.search(line)
    if not m:
        r = _subst(line, ctx)
        return [] if r is None else [r]
    key, neg, field, seg = m.group(1), m.group(2), m.group(3), m.group(4)
    items = ctx.value(key)
    if not isinstance(items, list):
        raise TemplateError("{{#each %s}} needs a list" % key)
    if field:
        items = [i for i in items if isinstance(i, dict) and bool(i.get(field)) != bool(neg)]
    parts = [r for r in (_subst(seg, ctx, i) for i in items) if r is not None]
    if not parts:
        return []
    if m.start() == 0 and m.end() == len(line):
        return parts
    rest = _subst(line[:m.start()] + "\x00" + line[m.end():], ctx)
    return [] if rest is None else [rest.replace("\x00", ", ".join(parts))]


def render(t, prof, home):
    """{name, kind, status: ok|needs-input, missing, content, target, chars, sha256}."""
    missing = P.require(t["needs"], prof=prof)["missing"] if t["needs"] else []
    res = {"name": t["name"], "kind": t["kind"], "version": t["version"], "template_sha256": t["sha256"],
           "file": "am-%s.md" % t["name"], "target": _home_short(target(t, prof), home)}
    if missing:
        res.update(status="needs-input", missing=missing, content=None, chars=0)
        return res
    ctx = Ctx(prof, home)
    lines = []
    for ln in t["text"].splitlines():
        lines.extend(_render_line(ln, ctx))
    text = "\n".join(lines).rstrip("\n") + "\n"
    text = MARK.sub(lambda m: "am-template: %s@%s sha256=%s" % (m.group("name"), m.group("ver"), t["sha256"]), text, count=1)
    if "{{" in text or "}}" in text:
        raise TemplateError("%s: unresolved placeholder" % t["name"])
    res.update(status="ok", missing=[], content=text, chars=len(text))
    return res


def load_profile(path=None):
    env = dict(os.environ)
    if path:
        if not os.path.isfile(os.path.expanduser(path)):
            raise TemplateError("profile not found: %s" % path)
        env["AM_PROFILE"] = os.path.abspath(os.path.expanduser(path))
    prof = P.load(env)
    if prof["_meta"]["errors"]:
        raise TemplateError("profile invalid: %s" % "; ".join(prof["_meta"]["errors"]))
    return prof, P._home(env)


def select(names):
    allt = templates()
    if not names:
        return allt
    known = {t["name"]: t for t in allt}
    bad = [n for n in names if n not in known]
    if bad:
        raise TemplateError("unknown template: %s (known: %s)" % (", ".join(bad), ", ".join(sorted(known))))
    return [known[n] for n in names]


# ---- frontmatter paths (overlap with files already in the rules directory) ---------------------------------
def rule_paths(text):
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return set()
    return set(re.findall(r'^\s*-\s*["\']?([^"\'\n]+?)["\']?\s*$', m.group(1).split("paths:", 1)[-1], re.M)) if "paths:" in m.group(1) else set()


def overlaps(res, prof):
    """Existing user rule files (not am-*) whose paths share a glob with the rendered rule: copying would load both."""
    if res["kind"] != "rule" or not res["content"]:
        return []
    mine = rule_paths(res["content"])
    d = os.path.join(prof["paths"]["claude_home"], "rules")
    out = []
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return []
    for n in names:
        if not n.endswith(".md") or n.startswith("am-"):
            continue
        try:
            with open(os.path.join(d, n), encoding="utf-8") as f:
                theirs = rule_paths(f.read(4000))
        except (OSError, UnicodeDecodeError):
            continue
        if mine & theirs:
            out.append(n)
    return out


# ---- --check ------------------------------------------------------------------------------------------------
BLOCK = re.compile(r"<!-- zero-to-one-os:(?P<name>[a-z0-9-]+) begin .*?<!-- zero-to-one-os:(?P=name) end -->\n?", re.S)


def _installed_units(path):
    """[(label, text)] of rendered units in a directory (am-*.md) or a file (whole file, or its marked blocks)."""
    p = Path(os.path.expanduser(path))
    files = sorted(p.glob("am-*.md")) if p.is_dir() else [p]
    out = []
    for f in files:
        try:
            text = f.read_text(encoding="utf-8")
        except FileNotFoundError:
            out.append((str(f), None, "missing"))
            continue
        except (OSError, UnicodeDecodeError) as e:
            out.append((str(f), None, str(e)))
            continue
        blocks = [m.group(0) for m in BLOCK.finditer(text)]
        if blocks:
            out.extend((str(f), b if b.endswith("\n") else b + "\n", None) for b in blocks)
        else:
            out.append((str(f), text, None))
    return out


def check(paths, prof, home):
    known = {t["name"]: t for t in templates()}
    rows = []
    for path in paths:
        for label, text, err in _installed_units(path):
            row = {"path": _home_short(label, home), "template": None,
                   "status": "missing" if err == "missing" else "unreadable" if err else "unknown"}
            m = MARK.search(text or "")
            if text and m and m.group("name") in known:
                t = known[m.group("name")]
                row["template"] = t["name"]
                if m.group("sha") != t["sha256"]:
                    row["status"] = "stale"
                else:
                    r = render(t, prof, home)
                    row["status"] = "ok" if r["content"] == text else "modified"
            rows.append(row)
    return rows


# ---- --suggest-task-map -----------------------------------------------------------------------------------
WORD = re.compile(r"[a-z0-9çğıöşü]{4,}")


def _read_index(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f).get("belgeler", [])
    except (OSError, ValueError, AttributeError):
        return None


def _installed_plugins(prof):
    path = os.path.join(prof["paths"]["claude_home"], "plugins", "installed_plugins.json")
    try:
        with open(path, encoding="utf-8") as f:
            keys = (json.load(f).get("plugins") or {}).keys()
    except (OSError, ValueError, AttributeError):
        return None
    return {k.split("@", 1)[0] for k in keys}


def _tool_name(b, origin):
    if origin != "repo":
        return b["ad"]
    if b.get("yol", "").startswith("plugins/commands/"):
        return "/z2o-commands:%s" % b["ad"]
    if b.get("plugin"):
        return "%s:%s" % (b["plugin"], b["ad"])
    if b.get("tur") == "workflow" or b.get("kayitli"):
        return "z2o-os:%s" % b["ad"]
    return b["ad"]


def _plugin_of(b, origin):
    if origin != "repo":
        return None
    if b.get("yol", "").startswith("plugins/commands/"):
        return "z2o-commands"
    return b.get("plugin") or "z2o-os"


def _terms(b):
    s = " ".join(str(b.get(k) or "") for k in ("ad", "tetik", "anahtar")).lower().replace("-", " ")
    return WORD.findall(s)


def suggest(prof):
    """Installed tools grouped by area (repo clusters). Order inside an area is alphabetical by name: no source,
    plugin or layer order. Native and local entries without a repo cluster go to the area whose vocabulary they
    share most (term overlap weighted by area rarity); no overlap: unassigned."""
    repo = _read_index(str(CORE / "router" / "index.json")) or []
    local_dir = prof["paths"]["master_local_dir"]
    extra = []
    for origin, fn in (("local", "index.local.json"), ("native", "index.native.json")):
        rows = _read_index(os.path.join(local_dir, fn)) if local_dir else None
        extra.extend((origin, b) for b in (rows or []) if isinstance(b, dict) and b.get("ad"))
    installed = _installed_plugins(prof)
    desc = {}
    try:
        for ln in (CORE / "router" / "kume-haritasi.txt").read_text(encoding="utf-8").splitlines():
            m = re.match(r"^([a-z0-9-]+) \(\d+\): (.*)$", ln.strip())
            if m:
                desc[m.group(1)] = m.group(2)
    except OSError:
        pass
    areas = collections.defaultdict(list)
    vocab = collections.defaultdict(collections.Counter)
    skipped = 0
    for b in repo:
        plugin = _plugin_of(b, "repo")
        if installed is not None and plugin not in installed:
            skipped += 1
            continue
        k = b.get("kume") or "diger"
        areas[k].append({"name": _tool_name(b, "repo"), "type": b.get("tur"), "origin": "repo", "plugin": plugin})
        vocab[k].update(_terms(b))
    for b in repo:  # the vocabulary covers every repo entry, installed or not
        if installed is not None and _plugin_of(b, "repo") not in installed:
            vocab[b.get("kume") or "diger"].update(_terms(b))
    df = collections.Counter(t for c in vocab.values() for t in c)
    n = max(len(vocab), 1)
    unassigned = []
    for origin, b in extra:
        k = b.get("kume")
        if k not in vocab:
            best, score = None, 0.0
            terms = set(_terms(b))
            for area in sorted(vocab):
                c = vocab[area]
                tot = float(sum(c.values())) or 1.0
                s = sum(c[t] / tot * math.log(1.0 + n / df[t]) for t in terms if c[t])
                if s > score:
                    best, score = area, s
            k = best
        item = {"name": _tool_name(b, origin), "type": b.get("tur") or "skill", "origin": origin, "plugin": None}
        if k is None:
            unassigned.append(item)
        else:
            areas[k].append(item)
    key = lambda i: (i["name"].lstrip("/").casefold(), i["name"])
    out = [{"domain": k, "description": desc.get(k, ""), "candidates": sorted(areas[k], key=key)} for k in sorted(areas)]
    return {"status": "ok", "order": "alphabetical inside each area; no source, plugin or layer order",
            "row_format": "- **<domain>**: <tool> → <tool>; gate: <approval_gates key>",
            "guide": "pick 5-12 areas, at most 4 installed tools each; write them to task_map.rows",
            "plugins_known": installed is not None, "skipped_not_installed": skipped,
            "counts": {"repo": len(repo) - skipped, "local": sum(1 for o, _ in extra if o == "local"),
                       "native": sum(1 for o, _ in extra if o == "native")},
            "areas": out, "unassigned": sorted(unassigned, key=key)}


# ---- self-test ----------------------------------------------------------------------------------------------
def self_test():
    fails = []

    def ok(name, cond):
        if not cond:
            fails.append(name)

    with tempfile.TemporaryDirectory() as t:
        home = os.path.join(t, "home")
        os.makedirs(home)
        env = {"HOME": home, "PATH": os.environ.get("PATH", ""), "AM_PROFILE": os.path.join(t, "none.json")}
        prof = P.load(env)
        rs = [render(x, prof, home) for x in templates()]
        ok("no profile: task-map needs input", [r["status"] for r in rs if r["name"] == "task-map"] == ["needs-input"])
        ok("no profile: no placeholders", all("{{" not in (r["content"] or "") for r in rs))
        ok("no profile: optional lines drop", all("supply" not in (r["content"] or "").lower() for r in rs))
        ok("no profile: nothing written", os.listdir(home) == [])
        pp = env["AM_PROFILE"]
        with open(pp, "w") as f:
            json.dump({"selfhost": {"cli": "devstack", "dir": "~/lab/stack", "services": [
                {"name": "a", "url": "http://127.0.0.1:1", "always_on": True},
                {"name": "b", "url": "http://127.0.0.1:2", "on_demand": True, "cloud_twin": {"name": "b-cloud", "capabilities": ["x"]}}]},
                "task_map": {"rows": [{"domain": "X", "chain": ["p", "q"], "gate": "G2_deploy"}, {"domain": "Y", "chain": ["r"]}]}}, f)
        prof = P.load(env)
        by = {r["name"]: r for r in (render(x, prof, home) for x in templates())}
        sh = by["selfhost"]["content"]
        ok("dirglob", '"**/lab/stack/**"' in sh)
        ok("each where", "Always on: a." in sh and "after the job): b." in sh)
        ok("nested item field", "b → b-cloud." in sh and "b (x)." in sh)
        ok("rows", "- **X**: p → q; gate: G2_deploy\n- **Y**: r\n" in by["task-map"]["content"])
        out = os.path.join(t, "out")
        os.makedirs(out)
        with open(os.path.join(out, "am-selfhost.md"), "w", encoding="utf-8") as f:
            f.write(sh)
        ok("check ok", [r["status"] for r in check([out], prof, home)] == ["ok"])
        with open(os.path.join(out, "am-selfhost.md"), "a", encoding="utf-8") as f:
            f.write("- local edit\n")
        ok("check modified", [r["status"] for r in check([out], prof, home)] == ["modified"])
    print(json.dumps({"self_test": "fail" if fails else "ok", "failed": fails}))
    return 1 if fails else 0


# ---- CLI ----------------------------------------------------------------------------------------------------
def _print_suggest(s):
    for a in s["areas"]:
        print("## %s%s" % (a["domain"], " (%s)" % a["description"] if a["description"] else ""))
        print(", ".join(c["name"] for c in a["candidates"]))
    if s["unassigned"]:
        print("## unassigned")
        print(", ".join(c["name"] for c in s["unassigned"]))
    print("\n%s. Row format: %s" % (s["order"], s["row_format"]))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="render_rules.py", description="Render z2o-os rule templates with the profile.")
    ap.add_argument("--profile", metavar="PATH", help="profile file (default: AM_PROFILE, XDG, ~/.config/zero-to-one-os)")
    ap.add_argument("--only", metavar="A,B", help="template names")
    ap.add_argument("--out", metavar="DIR", help="write DIR/am-<name>.md")
    ap.add_argument("--force", action="store_true", help="--out: overwrite existing files")
    ap.add_argument("--json", action="store_true")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", nargs="+", metavar="PATH", help="installed directory (am-*.md) or file with marked blocks")
    g.add_argument("--suggest-task-map", action="store_true")
    g.add_argument("--list", action="store_true")
    g.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    try:
        if a.list:
            rows = [{"name": t["name"], "kind": t["kind"], "version": t["version"], "needs": t["needs"]} for t in templates()]
            print(json.dumps(rows, ensure_ascii=False, indent=2) if a.json else "\n".join("%s (%s)" % (r["name"], r["kind"]) for r in rows))
            return 0
        prof, home = load_profile(a.profile)
        if a.suggest_task_map:
            s = suggest(prof)
            if a.json:
                print(json.dumps(s, ensure_ascii=False, indent=2))
            else:
                _print_suggest(s)
            return 0
        if a.check:
            rows = check(a.check, prof, home)
            print(json.dumps(rows, ensure_ascii=False, indent=2) if a.json else "\n".join("%s %s %s" % (r["status"], r["template"] or "-", r["path"]) for r in rows))
            # missing: the rules folder or CLAUDE.md was never installed (a skipped step), not a failure
            return 0 if all(r["status"] in ("ok", "missing") for r in rows) else 1
        sel = select([n.strip() for n in (a.only or "").split(",") if n.strip()])
        results = [render(t, prof, home) for t in sel]
    except TemplateError as e:
        print("render_rules: %s" % e, file=sys.stderr)
        return 2
    for r in results:
        r["overlaps"] = overlaps(r, prof)
    if a.out:
        out = Path(os.path.expanduser(a.out))
        todo = [r for r in results if r["status"] == "ok"]
        exists = [r["file"] for r in todo if (out / r["file"]).exists()]
        if exists and not a.force:
            print("render_rules: exists in %s: %s (use --force after reviewing the diff)" % (out, ", ".join(exists)), file=sys.stderr)
            return 6
        out.mkdir(parents=True, exist_ok=True)
        for r in todo:
            if (out / r["file"]).is_symlink():
                print("render_rules: refusing to write through a symlink: %s" % (out / r["file"]), file=sys.stderr)
                return 2
            (out / r["file"]).write_text(r["content"], encoding="utf-8")
            r["written"] = str(out / r["file"])
    if a.json:
        print(json.dumps({"status": "ok", "items": results}, ensure_ascii=False, indent=2))
    else:
        for r in results:
            if r["status"] == "ok":
                print("==> %s (%s, target %s, %d chars)%s" % (r["file"], r["kind"], r["target"], r["chars"],
                                                              "; overlaps: " + ", ".join(r["overlaps"]) if r["overlaps"] else ""))
                if not a.out:
                    print(r["content"])
            else:
                print("==> %s: needs-input %s" % (r["file"], ", ".join(r["missing"])))
    return 5 if results and all(r["status"] == "needs-input" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
