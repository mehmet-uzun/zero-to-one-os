#!/usr/bin/env python3
"""Static audit of a routing surface: colliding names, overlapping triggers, index gaps, bloat.

Scans SKILL.md, agent and command files, normalizes names, and reports:
  - duplicate or near-duplicate names (namespace and short cluster prefixes stripped)
  - description overlap (Jaccard) between item pairs
  - trigger phrases (keywords) claimed by more than one item
  - items on disk that the routing index does not list (invisible) and index entries whose file is gone
  - descriptions over the listing budget (registered items) or the library limit
  - routing files (CLAUDE.md, AGENTS.md, rule tables) over a size threshold
For each colliding pair it suggests which item to keep and why. It never modifies anything.

Usage:
  python3 skill_collide.py --root <dir> [--root <dir> ...] [--index router/index.json]
        [--routing-file AGENTS.md] [--name-sim 0.85] [--desc-jaccard 0.5] [--json]
        [--bundled NAME ...]   names of the host's built-in commands and skills (for example from its help listing); items with the same
                               normalized name are reported as shadowing a built-in.
Exit code: 0 no findings, 1 findings, 2 usage or read error. Shared keyword phrases are informational unless --fail-on-keywords. Standard library only.
"""
import argparse, difflib, json, os, re, sys
from pathlib import Path

DEFAULT_PREFIXES = ["mkt", "eng", "engx", "biz", "fin", "prod", "pm", "agency", "clevel", "raqm", "mu", "ops", "ai", "sec"]
STOP = set("""a an and are as at be by can do for from how i in is it of on or the this to we with you your use when not
into that these those their then than also any all each per via over under after before only just more most""".split())
REGISTERED_DESC_MAX = 200
LIBRARY_DESC_MAX = 300
ROUTING_FILE_MAX = 12 * 1024
SKIP_DIRS = {".git", "node_modules", ".sources", ".cache", "__pycache__", ".venv", "tests", "assets"}


def frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    out = {}
    if not m:
        return out
    body = m.group(1)
    for key in ("name", "description", "keywords"):
        k = re.search(rf"^{key}\s*:\s*(.*?)(?=^[A-Za-z][\w-]*\s*:|\Z)", body, re.S | re.M)
        if k:
            val = k.group(1).strip()
            if key == "keywords":
                out[key] = [x.strip(" -'\"[]") for x in re.split(r"[,\n]", val) if x.strip(" -'\"[]")]
            else:
                out[key] = re.sub(r"\s+", " ", val).strip("'\"|> ")
    return out


def normalize_name(name, prefixes):
    n = name.lower().strip()
    n = n.split(":")[-1]  # plugin:skill and skill:skill both reduce to the skill part
    n = re.sub(r"[_\s]+", "-", n)
    for p in prefixes:
        if n.startswith(p + "-") and len(n) > len(p) + 3:
            n = n[len(p) + 1:]
            break
    return n


def tokens(text):
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 2 and t not in STOP}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def collect(roots):
    items = []
    for root in roots:
        root = Path(root)
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            p = Path(dirpath)
            for f in files:
                path = p / f
                if f == "SKILL.md":
                    kind = "skill"
                elif f.endswith(".md") and p.name == "agents":
                    kind = "agent"
                elif f.endswith(".md") and p.name == "commands":
                    kind = "command"
                else:
                    continue
                if kind != "skill" and (p.parent / "SKILL.md").exists():
                    continue  # helper agent or command bundled inside a skill, not a registered one
                try:
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                fm = frontmatter(text)
                if kind == "skill":
                    name = fm.get("name") or p.name
                else:
                    name = fm.get("name") or path.stem
                desc = fm.get("description", "")
                meta = {}
                meta_path = p / "_meta.json" if kind == "skill" else None
                if meta_path and meta_path.exists():
                    try:
                        meta = json.loads(meta_path.read_text(encoding="utf-8"))
                    except ValueError:
                        meta = {}
                trigger = meta.get("tetik") or desc
                keywords = [k.lower() for k in (meta.get("anahtar") or fm.get("keywords") or [])]
                in_library = "library" in path.parts
                items.append({
                    "name": name, "kind": kind, "path": str(path), "desc": desc, "trigger": trigger,
                    "keywords": keywords, "level": "LIBRARY" if in_library else "DAILY",
                    "has_verification": bool(re.search(r"^#+\s*verification", text, re.I | re.M)),
                    "has_not_use": bool(re.search(r"when not to use|do not use|not for", text, re.I)),
                    "size": len(text),
                })
    return items


def suggest_keep(a, b):
    """Heuristic only; returns (item, reason). Core-registered > library; has verification; narrower trigger."""
    def score(x):
        s = 0
        reasons = []
        if x["level"] == "DAILY":
            s += 4
            reasons.append("registered")
        if x["has_verification"]:
            s += 2
            reasons.append("has a verification section")
        if x["has_not_use"]:
            s += 1
            reasons.append("states when not to use")
        n = len(tokens(x["trigger"]))
        if 0 < n <= 40:
            s += 1
            reasons.append("narrower trigger")
        return s, reasons
    sa, ra = score(a)
    sb, rb = score(b)
    if sa == sb:
        return None, "tie: decide by hand (merge unique ideas into one, remove the other)"
    keep, reasons = (a, ra) if sa > sb else (b, rb)
    return keep, ", ".join(reasons) or "higher score"


def audit(items, prefixes, name_sim, desc_jaccard):
    findings = {"duplicate_names": [], "similar_names": [], "overlapping_triggers": [], "shared_keywords": []}
    norm = [(normalize_name(i["name"], prefixes), i) for i in items]
    for x in range(len(norm)):
        for y in range(x + 1, len(norm)):
            na, a = norm[x]
            nb, b = norm[y]
            if a["path"] == b["path"]:
                continue
            same = na == nb
            ratio = 1.0 if same else difflib.SequenceMatcher(None, na, nb).ratio()
            dj = jaccard(tokens(a["trigger"]), tokens(b["trigger"]))
            keep, why = suggest_keep(a, b)
            pair = {"a": a["name"], "a_path": a["path"], "a_level": a["level"], "b": b["name"], "b_path": b["path"],
                    "b_level": b["level"], "name_similarity": round(ratio, 2), "description_jaccard": round(dj, 2),
                    "keep": keep["name"] if keep else None, "why": why}
            if same:
                findings["duplicate_names"].append(pair)
            elif ratio >= name_sim:
                findings["similar_names"].append(pair)
            if not same and dj >= desc_jaccard:
                findings["overlapping_triggers"].append(pair)
    owners = {}
    for i in items:
        for k in set(i["keywords"]):
            owners.setdefault(k, []).append(i)
    for k, lst in sorted(owners.items()):
        paths = {i["path"] for i in lst}
        if len(paths) > 1:
            findings["shared_keywords"].append({"phrase": k, "items": sorted(f'{i["name"]} ({i["level"]})' for i in lst)})
    return findings


def bundled_collisions(items, bundled, prefixes):
    """Items whose normalized name equals a host built-in command or skill name (they compete for the same trigger)."""
    wanted = {normalize_name(b.lstrip("/"), prefixes): b.lstrip("/") for b in bundled}
    return [{"name": i["name"], "level": i["level"], "bundled": wanted[normalize_name(i["name"], prefixes)], "path": i["path"]}
            for i in items if normalize_name(i["name"], prefixes) in wanted]


def load_index(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, f"cannot read index {path}: {e}"
    return data.get("belgeler", data if isinstance(data, list) else []), None


def index_gaps(items, index_docs, index_root):
    on_disk = {(normalize_name(i["name"], []), i["kind"]) for i in items}
    names_disk = {n for n, _ in on_disk}
    names_index = {normalize_name(d.get("ad", ""), []) for d in index_docs}
    invisible = sorted({i["name"] for i in items if normalize_name(i["name"], []) not in names_index})
    ghosts = []
    for d in index_docs:
        yol = d.get("yol")
        if not yol:
            continue
        if not (Path(index_root) / yol).exists() and normalize_name(d.get("ad", ""), []) not in names_disk:
            ghosts.append({"name": d.get("ad"), "path": yol})
    return invisible, ghosts


def budget_issues(items):
    out = []
    for i in items:
        limit = LIBRARY_DESC_MAX if i["level"] == "LIBRARY" else REGISTERED_DESC_MAX
        if len(i["desc"]) > limit:
            out.append({"name": i["name"], "level": i["level"], "length": len(i["desc"]), "limit": limit, "path": i["path"]})
        if not i["desc"]:
            out.append({"name": i["name"], "level": i["level"], "length": 0, "limit": limit, "path": i["path"], "problem": "no description"})
    return out


def routing_file_issues(paths):
    out = []
    for p in paths:
        try:
            size = Path(p).stat().st_size
        except OSError:
            out.append({"path": p, "problem": "unreadable"})
            continue
        if size > ROUTING_FILE_MAX:
            out.append({"path": p, "bytes": size, "limit": ROUTING_FILE_MAX,
                        "advice": "candidate for functional-area compression; see references/compress-routing-file.md"})
    return out


def render(report):
    lines = [f"# Routing audit: {report['items']} items scanned", ""]
    def section(title, rows, fmt):
        lines.append(f"## {title} ({len(rows)})")
        for r in rows:
            lines.append("- " + fmt(r))
        lines.append("")
    pair = lambda r: (f"{r['a']} [{r['a_level']}] vs {r['b']} [{r['b_level']}]: name {r['name_similarity']}, "
                      f"desc {r['description_jaccard']}; keep {r['keep'] or 'undecided'} ({r['why']})")
    section("Duplicate names", report["duplicate_names"], pair)
    section("Similar names", report["similar_names"], pair)
    section("Overlapping triggers", report["overlapping_triggers"], pair)
    section("Keywords claimed by several items (informational)", report["shared_keywords"], lambda r: f"\"{r['phrase']}\": {', '.join(r['items'])}")
    if report.get("index_checked"):
        section("On disk, missing from the index (invisible to the router)", report["invisible"], lambda r: r)
        section("In the index, file missing", report["ghosts"], lambda r: f"{r['name']} -> {r['path']}")
    section("Same name as a host built-in", report["bundled_collisions"], lambda r: f"{r['name']} [{r['level']}] vs built-in /{r['bundled']}: {r['path']}")
    section("Descriptions over budget", report["over_budget"], lambda r: f"{r['name']} [{r['level']}]: {r['length']} > {r['limit']}")
    section("Routing files over size", report["routing_files"], lambda r: f"{r['path']}: {r.get('bytes', '?')} bytes")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", action="append", required=True, help="directory to scan (repeatable)")
    ap.add_argument("--index", help="router index.json to compare against")
    ap.add_argument("--index-root", help="directory the index paths are relative to (default: the index's parent's parent)")
    ap.add_argument("--routing-file", action="append", default=[], help="CLAUDE.md, AGENTS.md or rule table to size-check")
    ap.add_argument("--bundled", action="append", default=[], help="name of a host built-in command or skill (repeatable)")
    ap.add_argument("--prefix", action="append", default=None, help="short cluster prefix to strip (default list built in)")
    ap.add_argument("--name-sim", type=float, default=0.85)
    ap.add_argument("--desc-jaccard", type=float, default=0.5)
    ap.add_argument("--fail-on-keywords", action="store_true", help="count shared keyword phrases as findings (default: informational)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    for r in args.root:
        if not Path(r).is_dir():
            print(f"error: not a directory: {r}", file=sys.stderr)
            return 2
    prefixes = args.prefix if args.prefix is not None else DEFAULT_PREFIXES
    items = collect(args.root)
    report = {"items": len(items), "index_checked": False}
    report.update(audit(items, prefixes, args.name_sim, args.desc_jaccard))
    report["invisible"], report["ghosts"] = [], []
    if args.index:
        docs, err = load_index(args.index)
        if err:
            print("error: " + err, file=sys.stderr)
            return 2
        root = args.index_root or str(Path(args.index).resolve().parent.parent)
        report["invisible"], report["ghosts"] = index_gaps(items, docs, root)
        report["index_checked"] = True
    report["bundled_collisions"] = bundled_collisions(items, args.bundled, prefixes)
    report["over_budget"] = budget_issues(items)
    report["routing_files"] = routing_file_issues(args.routing_file)
    keys = ["duplicate_names", "similar_names", "overlapping_triggers", "invisible", "ghosts", "over_budget", "routing_files", "bundled_collisions"]
    if args.fail_on_keywords:
        keys.append("shared_keywords")
    count = sum(len(report[k]) for k in keys)
    report["finding_count"] = count
    print(json.dumps(report, ensure_ascii=False, indent=1) if args.json else render(report))
    return 1 if count else 0


if __name__ == "__main__":
    sys.exit(main())
