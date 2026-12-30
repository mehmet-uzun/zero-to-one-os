#!/usr/bin/env python3
"""coach history: earlier recommendations and whether they were applied (append-only JSONL).

File: --file, else <paths.state_dir>/coach/history.jsonl (profile reader ../_am_profile.py; default
~/.local/state/zero-to-one-os, or $XDG_STATE_HOME/zero-to-one-os). One line per coaching run:
  {"ts": ISO UTC, "period": "week", "recommendations": [{"id", "text"}], "outcomes": {"<id>": "yes|no|unknown"}}
"outcomes" records what the user said about earlier recommendations in this run.

  last [--json]                       recommendations of the newest run, each with its "no" streak; drop true at 3
  append --period P --rec ID=TEXT ... [--outcome ID=yes|no|unknown ...]   (run only after the user approves)
Broken lines are skipped and counted. Exit codes: 0 ok, 2 usage or unreadable file.
"""
import argparse, datetime, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DROP_AT = 3


def default_file():
    p = os.path.join(HERE, "..", "_am_profile.py")
    state = None
    if os.path.isfile(p):
        spec = importlib.util.spec_from_file_location("am_profile", p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        state = mod.load()["paths"].get("state_dir")
    state = state or os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "zero-to-one-os")
    return os.path.join(state, "coach", "history.jsonl")


def read(path):
    rows, bad = [], 0
    try:
        with open(path, encoding="utf-8") as f:
            for ln in f:
                if not ln.strip():
                    continue
                try:
                    r = json.loads(ln)
                except ValueError:
                    bad += 1
                    continue
                if isinstance(r, dict) and isinstance(r.get("recommendations"), list):
                    rows.append(r)
                else:
                    bad += 1
    except FileNotFoundError:
        pass
    return rows, bad


def streak(rows, rid):
    n = 0
    for r in reversed(rows):
        o = (r.get("outcomes") or {}).get(rid)
        if o == "no":
            n += 1
        elif o == "yes":
            break
    return n


def pairs(items, allowed=None):
    out = {}
    for it in items or []:
        k, sep, v = it.partition("=")
        if not sep or not k.strip() or (allowed and v not in allowed):
            raise ValueError(it)
        out[k.strip()] = v.strip()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Coach recommendation history.")
    ap.add_argument("cmd", choices=["last", "append"])
    ap.add_argument("--file")
    ap.add_argument("--period", default="week")
    ap.add_argument("--rec", action="append")
    ap.add_argument("--outcome", action="append")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    path = a.file or default_file()
    rows, bad = read(path)
    if a.cmd == "last":
        last = rows[-1] if rows else None
        recs = [dict(r, no_streak=streak(rows, r.get("id")), drop=streak(rows, r.get("id")) >= DROP_AT)
                for r in (last or {}).get("recommendations", []) if isinstance(r, dict)]
        res = {"file": path, "runs": len(rows), "bad_lines": bad, "last_ts": last and last.get("ts"), "recommendations": recs}
        print(json.dumps(res, ensure_ascii=False, indent=1) if a.json else "\n".join(
            ["%s run(s) in %s" % (len(rows), path)] + ["- %s: %s (no x%d%s)" % (r["id"], r.get("text", ""), r["no_streak"],
                                                         ", drop" if r["drop"] else "") for r in recs]))
        return 0
    try:
        recs = [{"id": k, "text": v} for k, v in pairs(a.rec).items()]
        outs = pairs(a.outcome, ("yes", "no", "unknown"))
    except ValueError as e:
        print("coach_history: expected ID=TEXT for --rec and ID=yes|no|unknown for --outcome: %s" % e, file=sys.stderr)
        return 2
    row = {"ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "period": a.period,
           "recommendations": recs[:3], "outcomes": outs}
    os.makedirs(os.path.dirname(os.path.abspath(path)), mode=0o700, exist_ok=True)
    torn = False
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        with open(path, "rb") as f:
            f.seek(-1, os.SEEK_END)
            torn = f.read(1) != b"\n"
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        f.write(("\n" if torn else "") + json.dumps(row, ensure_ascii=False) + "\n")
    print("appended to %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
