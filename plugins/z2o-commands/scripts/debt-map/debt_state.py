#!/usr/bin/env python3
"""debt-map state: where the dated debt snapshots of one repository live, outside the repository.

Directory: <paths.state_dir>/debt/<repo-slug>-<8 hex of sha256(real path)>/ (state_dir from the profile reader
../_am_profile.py; default ~/.local/state/zero-to-one-os, or $XDG_STATE_HOME/zero-to-one-os). File names are ISO:
debt_YYYY-MM-DD.json and priorities_YYYY-MM-DD.json. A repository under an isolated directory gets no snapshot
directory (dir null, reason isolated): its inventory stays in the conversation.

  debt_state.py <repo> [--today YYYY-MM-DD] [--create] [--json]
--create makes the directory (mode 0700); nothing else is ever written. Exit codes: 0 ok, 2 usage, 3 isolated.
"""
import argparse, datetime, hashlib, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def profile_module():
    p = os.path.join(HERE, "..", "_am_profile.py")
    if not os.path.isfile(p):
        return None
    spec = importlib.util.spec_from_file_location("am_profile", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    ap = argparse.ArgumentParser(description="Snapshot directory for /debt-map.")
    ap.add_argument("repo")
    ap.add_argument("--today")
    ap.add_argument("--create", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.repo):
        print("debt_state: not a directory: %s" % a.repo, file=sys.stderr)
        return 2
    try:
        today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
    except ValueError:
        print("debt_state: --today must be YYYY-MM-DD", file=sys.stderr)
        return 2
    real = os.path.realpath(a.repo)
    am = profile_module()
    state_dir = None
    res = {"repo": real, "today": today.isoformat()}
    if am is not None:
        st = am.isolation_state()
        if st["error"] or am.is_isolated(real, st):
            res.update(dir=None, reason=st["error"] or "isolated", previous=[])
            return out(res, a.json, 3)
        state_dir = am.load()["paths"].get("state_dir")
    state_dir = state_dir or os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"),
                                          "zero-to-one-os")
    slug = re.sub(r"[^a-z0-9]+", "-", os.path.basename(real).lower()).strip("-") or "repo"
    d = os.path.join(state_dir, "debt", "%s-%s" % (slug, hashlib.sha256(real.encode()).hexdigest()[:8]))
    if a.create:
        os.makedirs(d, mode=0o700, exist_ok=True)
    stamp = today.isoformat()
    prev = sorted(n for n in (os.listdir(d) if os.path.isdir(d) else [])
                  if re.fullmatch(r"debt_\d{4}-\d{2}-\d{2}\.json", n) and n != "debt_%s.json" % stamp)
    res.update(dir=d, inventory=os.path.join(d, "debt_%s.json" % stamp),
               priorities=os.path.join(d, "priorities_%s.json" % stamp), previous=[os.path.join(d, n) for n in prev])
    return out(res, a.json, 0)


def out(res, as_json, code):
    if as_json:
        print(json.dumps(res, indent=1))
    else:
        for k in ("dir", "inventory", "priorities", "reason"):
            if k in res:
                print("%s: %s" % (k, res[k]))
        print("previous: %d" % len(res.get("previous", [])))
    return code


if __name__ == "__main__":
    sys.exit(main())
