#!/usr/bin/env python3
"""Sequential keep-or-discard experiment ledger (stdlib only).

Subcommands: init, baseline, run, status.
State lives in .experiments/<name>/ (config.json, results.tsv, run.log) and is
kept out of git through .git/info/exclude. The evaluator command and any locked
files are hashed at init; a run refuses to start if they changed.

Run it from the root of the experiment branch or worktree.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(".experiments")
HEADER = "n\tcommit\tmetric\tstatus\tseconds\tdescription\n"


def git(*args, check=True):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout.strip()


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(name):
    p = ROOT / name / "config.json"
    if not p.exists():
        sys.exit(f"no experiment '{name}' here: run init first")
    return json.loads(p.read_text())


def rows(name):
    p = ROOT / name / "results.tsv"
    if not p.exists():
        return []
    out = []
    for line in p.read_text().splitlines()[1:]:
        f = line.split("\t")
        if len(f) >= 6:
            out.append({"n": int(f[0]), "commit": f[1], "metric": None if f[2] == "NA" else float(f[2]),
                        "status": f[3], "seconds": f[4], "description": f[5]})
    return out


def best(cfg, rs):
    vals = [r["metric"] for r in rs if r["status"] in ("baseline", "keep") and r["metric"] is not None]
    if not vals:
        return None
    return min(vals) if cfg["direction"] == "lower" else max(vals)


def log(name, n, commit, metric, status, secs, desc):
    m = "NA" if metric is None else f"{metric:.6f}"
    with open(ROOT / name / "results.tsv", "a") as f:
        f.write(f"{n}\t{commit}\t{m}\t{status}\t{secs:.1f}\t{desc.replace(chr(9), ' ')}\n")


def check_locked(cfg):
    for path, h in cfg["locked"].items():
        if not Path(path).exists() or sha256(path) != h:
            sys.exit(f"LOCKED FILE CHANGED: {path}. The evaluator is ground truth; restore it "
                     f"(git checkout -- {path}) or start a new experiment.")


def evaluate(cfg, name):
    log_file = ROOT / name / "run.log"
    t0 = time.time()
    try:
        with open(log_file, "w") as lf:
            r = subprocess.run(cfg["eval"], shell=True, stdout=lf, stderr=subprocess.STDOUT,
                               timeout=cfg["timeout_seconds"])
        code = r.returncode
    except subprocess.TimeoutExpired:
        return None, "timeout", time.time() - t0
    secs = time.time() - t0
    if code != 0:
        return None, f"exit_{code}", secs
    metric = None
    pat = re.compile(rf"^\s*{re.escape(cfg['metric'])}\s*[:=]\s*(-?[\d.]+(?:[eE][-+]?\d+)?)\s*$")
    for line in log_file.read_text().splitlines():
        m = pat.match(line)
        if m:
            metric = float(m.group(1))
    if metric is None:
        return None, "metric_not_found", secs
    return metric, "ok", secs


def cmd_init(a):
    if (ROOT / a.name / "config.json").exists():
        sys.exit("experiment already exists")
    if git("status", "--porcelain"):
        sys.exit("working tree is not clean: commit or stash first")
    if not a.no_branch:
        git("checkout", "-b", f"exp/{a.name}")
    (ROOT / a.name).mkdir(parents=True)
    locked = {}
    for p in a.lock or []:
        if not Path(p).exists():
            sys.exit(f"--lock file not found: {p}")
        locked[p] = sha256(p)
    cfg = {"name": a.name, "targets": a.target, "eval": a.eval, "metric": a.metric,
           "direction": a.direction, "timeout_seconds": a.timeout, "max_iterations": a.max_iterations,
           "max_crashes": a.max_crashes, "min_delta": a.min_delta, "locked": locked,
           "eval_sha": hashlib.sha256(a.eval.encode()).hexdigest()}
    (ROOT / a.name / "config.json").write_text(json.dumps(cfg, indent=1))
    (ROOT / a.name / "results.tsv").write_text(HEADER)
    prog = ROOT / a.name / "program.md"
    if not prog.exists():
        prog.write_text(f"# Program: {a.name}\n\n## Goal\n\n## Constraints (what may not change)\n\n"
                        "## Strategy notes (update every 10 runs)\n")
    exclude = Path(git("rev-parse", "--git-path", "info/exclude"))
    exclude.parent.mkdir(parents=True, exist_ok=True)
    cur = exclude.read_text() if exclude.exists() else ""
    if ".experiments/" not in cur:
        exclude.write_text(cur + ("\n" if cur and not cur.endswith("\n") else "") + ".experiments/\n")
    print(f"initialised .experiments/{a.name} (timeout {a.timeout}s, max {a.max_iterations} runs). "
          f"Next: baseline, then edit {', '.join(a.target)} and run.")


def cmd_baseline(a):
    cfg = load(a.name)
    check_locked(cfg)
    if rows(a.name):
        sys.exit("baseline already recorded (or runs exist)")
    metric, why, secs = evaluate(cfg, a.name)
    commit = git("rev-parse", "--short", "HEAD")
    if metric is None:
        log(a.name, 0, commit, None, "crash", secs, f"baseline_{why}")
        sys.exit(f"baseline failed ({why}); see .experiments/{a.name}/run.log. Fix the evaluator before any experiment.")
    log(a.name, 0, commit, metric, "baseline", secs, "unchanged tree")
    print(f"baseline {cfg['metric']} = {metric}")


def numstat(targets):
    out = git("diff", "--numstat", "HEAD", "--", *targets)
    added = deleted = 0
    for line in out.splitlines():
        p = line.split("\t")
        if p[0].isdigit() and p[1].isdigit():
            added += int(p[0]); deleted += int(p[1])
    return added, deleted


def cmd_run(a):
    cfg = load(a.name)
    check_locked(cfg)
    if sha256_str(cfg["eval"]) != cfg["eval_sha"]:
        sys.exit("evaluator command changed")
    rs = rows(a.name)
    if not rs or rs[0]["status"] != "baseline":
        sys.exit("run baseline first")
    done = len(rs) - 1
    if done >= cfg["max_iterations"]:
        sys.exit(f"iteration cap reached ({cfg['max_iterations']}). Report and ask the user before extending.")
    tail = []
    for r in reversed(rs[1:]):
        if r["status"] != "crash":
            break
        tail.append(r)
    if len(tail) >= cfg["max_crashes"]:
        sys.exit(f"{len(tail)} consecutive crashes: stop and report; the setup or the idea family is broken.")
    raw = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout
    changed = [l[3:].strip('"') for l in raw.splitlines()]
    if not changed:
        sys.exit("no change to evaluate: edit a target first")
    stray = [c for c in changed if c not in cfg["targets"]]
    if stray:
        sys.exit(f"changes outside the target list: {stray}. Experiments may only touch {cfg['targets']}.")
    added, deleted = numstat(cfg["targets"])
    metric, why, secs = evaluate(cfg, a.name)
    n = done + 1
    commit = git("rev-parse", "--short", "HEAD")
    if metric is None:
        git("checkout", "HEAD", "--", *cfg["targets"])
        log(a.name, n, commit, None, "crash", secs, f"{why}: {a.description}")
        print(f"CRASH ({why}); change reverted. See .experiments/{a.name}/run.log")
        return
    b = best(cfg, rs)
    d = cfg["min_delta"]
    better = b is None or (metric < b - d if cfg["direction"] == "lower" else metric > b + d)
    equal = b is not None and abs(metric - b) <= d
    simpler = equal and deleted > added
    if better or simpler:
        git("add", "--", *cfg["targets"])
        git("commit", "-q", "-m", f"experiment {n}: {a.description}")
        commit = git("rev-parse", "--short", "HEAD")
        status = "keep"
        note = a.description + (" (equal metric, less code)" if simpler and not better else "")
        log(a.name, n, commit, metric, status, secs, note)
        print(f"KEEP #{n}: {cfg['metric']} {metric} (best was {b})")
    else:
        git("checkout", "HEAD", "--", *cfg["targets"])
        log(a.name, n, commit, metric, "discard", secs, a.description)
        print(f"DISCARD #{n}: {cfg['metric']} {metric} vs best {b}; change reverted")


def sha256_str(s):
    return hashlib.sha256(s.encode()).hexdigest()


def cmd_status(a):
    cfg = load(a.name)
    rs = rows(a.name)
    if not rs:
        print("no results yet"); return
    base = rs[0]["metric"]
    b = best(cfg, rs)
    runs = rs[1:]
    kept = sum(r["status"] == "keep" for r in runs)
    crashed = sum(r["status"] == "crash" for r in runs)
    print(f"{cfg['name']}: {len(runs)}/{cfg['max_iterations']} runs, {kept} kept, "
          f"{len(runs) - kept - crashed} discarded, {crashed} crashed")
    print(f"metric {cfg['metric']} ({cfg['direction']} is better): baseline {base}, best {b}")
    if base and b is not None and base != 0:
        print(f"change vs baseline: {(b - base) / abs(base) * 100:+.2f}%")
    if len(runs) and len(runs) % 10 == 0:
        print("10-run checkpoint: update the strategy notes in program.md")
    for r in rs[-8:]:
        print(f"  #{r['n']:<3} {r['status']:<8} {r['metric']}  {r['description']}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    i = s.add_parser("init")
    i.add_argument("--name", required=True)
    i.add_argument("--target", action="append", required=True, help="file the agent may edit (repeatable)")
    i.add_argument("--eval", required=True, help="evaluator command; must print '<metric>: <number>'")
    i.add_argument("--metric", required=True)
    i.add_argument("--direction", choices=["lower", "higher"], required=True)
    i.add_argument("--timeout", type=int, default=300, help="seconds per evaluation, then kill and count as crash")
    i.add_argument("--max-iterations", type=int, default=30)
    i.add_argument("--max-crashes", type=int, default=5, help="consecutive crashes before refusing to continue")
    i.add_argument("--min-delta", type=float, default=0.0, help="smallest change that counts (noise margin)")
    i.add_argument("--lock", action="append", help="file hashed now and re-checked each run (evaluator script, tests)")
    i.add_argument("--no-branch", action="store_true", help="do not create exp/<name>; use when already in a worktree")
    i.set_defaults(f=cmd_init)
    for nm, f in (("baseline", cmd_baseline), ("status", cmd_status)):
        q = s.add_parser(nm); q.add_argument("--name", required=True); q.set_defaults(f=f)
    r = s.add_parser("run")
    r.add_argument("--name", required=True)
    r.add_argument("--description", required=True, help="one line: what this single change tries")
    r.set_defaults(f=cmd_run)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
