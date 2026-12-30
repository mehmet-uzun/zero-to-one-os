#!/usr/bin/env python3
"""Self-test for statusline-cost-meter.py and install-statusline.py.

Runs both scripts against throwaway files in a temporary folder; never touches
real settings, ledgers or caches. Prints PASS/FAIL per case and exits 1 on any
failure. Usage: python3 selftest.py
"""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
METER = os.path.join(HERE, "statusline-cost-meter.py")
INSTALL = os.path.join(HERE, "install-statusline.py")
NOW = "2026-10-15T12:00:00"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(ok)
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok else "  -> " + detail))


def run_meter(stdin, *args, env=None):
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    e.update(env or {})
    t0 = time.perf_counter()
    p = subprocess.run([sys.executable, METER, "--plain", "--now", NOW] + list(args),
                       input=stdin, capture_output=True, text=True, env=e, timeout=10)
    return p.stdout.strip(), p.returncode, (time.perf_counter() - t0) * 1000


def status(**over):
    d = {"session_id": "live-1", "cost": {"total_cost_usd": 0.5},
         "context_window": {"used_percentage": 42, "context_window_size": 200000}}
    d.update(over)
    return json.dumps(d)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        spend = os.path.join(tmp, "spend")
        cache = os.path.join(tmp, "cache")
        base = ["--dir", spend, "--cache-dir", cache]

        out, rc, _ = run_meter("not json", *base)
        check("bad stdin prints a fallback and exits 0", rc == 0 and out.startswith("ctx --"), out)

        out, _, _ = run_meter(status(), *base)
        check("no config hides the budget segment", "budget" not in out and "ctx 42%" in out and "$0.5000" in out, out)

        write(os.path.join(spend, "config.json"), '{"monthly_cap_usd": "oops"}')
        out, _, _ = run_meter(status(), *base)
        check("invalid config is flagged", "budget: config?" in out, out)

        write(os.path.join(spend, "config.json"), json.dumps({"monthly_cap_usd": 100, "include_llm_sessions": True}))
        out, _, _ = run_meter(status(), *base)
        check("missing ledger shows n/a, not 0%", "budget n/a" in out, out)

        rows = [
            {"kind": "api", "id": "a1", "ts": "2026-10-02T09:00:00Z", "provider": "acme", "amount_usd": 40},
            {"kind": "api", "id": "a2", "ts": "2026-10-03T09:00:00Z", "provider": "acme", "amount_usd": 10},
            {"kind": "status", "ref": "a2", "ts": "2026-10-03T10:00:00Z", "status": "void"},
            {"kind": "api", "id": "old", "ts": "2026-09-20T09:00:00Z", "provider": "acme", "amount_usd": 99},
            {"session_id": "s1", "timestamp": "2026-10-04T09:00:00Z", "estimated_cost_usd": 3},
            {"session_id": "s1", "timestamp": "2026-10-04T10:00:00Z", "estimated_cost_usd": 5},
            {"session_id": "live-1", "timestamp": "2026-10-15T11:00:00Z", "estimated_cost_usd": 0.2},
        ]
        ledger = os.path.join(spend, "ledger.jsonl")
        write(ledger, "".join(json.dumps(r) + "\n" for r in rows))
        out, _, _ = run_meter(status(), *base)
        # 40 (a1) + 5 (s1 latest, not 3+5) + max(0.2, live 0.5) = 45.5 of 100
        check("cumulative sessions, void rows, month filter, live session", "budget 45% of $100" in out, out)

        out, _, _ = run_meter(status(cost={}), *base)
        check("without live cost the ledger value is used (45.2)", "budget 45% of $100" in out, out)

        with open(ledger, "a", encoding="utf-8") as f:
            f.write(json.dumps({"kind": "api", "id": "a3", "ts": "2026-10-15T11:30:00Z", "provider": "acme", "amount_usd": 40}) + "\n")
            f.write(json.dumps({"kind": "api", "id": "a4", "ts": "2026-10-15T11:40:00Z", "provider": "acme"}) + "\n")
        out, _, _ = run_meter(status(), *base)
        check("incremental append, unknown amount gives a lower bound", "budget >=85% of $100" in out, out)

        with open(ledger, "a", encoding="utf-8") as f:
            f.write(json.dumps({"kind": "api", "id": "a5", "ts": "2026-10-15T11:50:00Z", "provider": "acme", "amount_usd": 20}) + "\n")
        out, _, _ = run_meter(status(), *base)
        check("hard stop is marked", "STOP" in out and ">=105%" in out, out)

        write(os.path.join(spend, "config.json"), json.dumps({"monthly_cap_usd": 100, "include_llm_sessions": False}))
        out, _, _ = run_meter(status(), *base)
        check("include_llm_sessions false counts api rows only (100)", "budget >=100% of $100" in out, out)

        out, _, _ = run_meter(status(), *base + ["--cap", "400"])
        check("--cap overrides the configured cap", "of $400" in out, out)

        out, _, _ = run_meter(status(), *base + ["--hide", "budget,cost"])
        check("--hide drops the named segments", "budget" not in out and "$" not in out and "ctx 42%" in out, out)

        # plan limits: rate_limits is absent on API keys and before the first response
        reset5 = int(time.mktime((2026, 10, 15, 14, 30, 0, 0, 0, -1)))
        rl = {"five_hour": {"used_percentage": 37.4, "resets_at": reset5}, "seven_day": {"used_percentage": 85}}
        out, _, _ = run_meter(status(rate_limits=rl), *base)
        check("rate_limits shows 5h and 7d with the reset time", "5h 37% (resets 14:30)" in out and "7d 85%" in out, out)
        out, _, _ = run_meter(status(), *base)
        check("no rate_limits hides the limit segments", "5h" not in out and "7d" not in out, out)
        out, _, _ = run_meter(status(rate_limits=rl), *base + ["--hide", "limits"])
        check("--hide limits drops them", "5h" not in out, out)
        out, _, _ = run_meter(status(rate_limits={"five_hour": {"used_percentage": "x"}}), *base)
        check("malformed rate_limits is ignored", "5h" not in out and "ctx 42%" in out, out)

        # cache countdown from the transcript tail
        tr = os.path.join(tmp, "t.jsonl")

        def transcript(stamp, read, write=0):
            row = {"type": "assistant", "timestamp": stamp,
                   "message": {"usage": {"input_tokens": 10, "cache_read_input_tokens": read,
                                         "cache_creation_input_tokens": write}}}
            side = {"type": "assistant", "isSidechain": True, "timestamp": "2026-10-15T11:59:59Z",
                    "message": {"usage": {"cache_read_input_tokens": 1}}}
            write_text = json.dumps(row) + "\n" + json.dumps(side) + "\n"
            with open(tr, "w", encoding="utf-8") as f:
                f.write(write_text)

        def utc(h, m, sec):
            return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.mktime((2026, 10, 15, h, m, sec, 0, 0, -1))))

        transcript(utc(11, 58, 0), 50000)  # 2 minutes before NOW
        out, _, _ = run_meter(status(transcript_path=tr), *base + ["--cache", "--cache-ttl", "5m"])
        check("--cache counts down from the last main-chain request (3:00 left)", "cache 3:00" in out, out)
        transcript(utc(11, 50, 0), 150000)
        out, _, _ = run_meter(status(transcript_path=tr), *base + ["--cache", "--cache-ttl", "5m"])
        check("expired large cache suggests /compact", "cache expired: /compact" in out, out)
        out, _, _ = run_meter(status(transcript_path=tr), *base + ["--cache", "--cache-ttl", "1h"])
        check("--cache-ttl 1h keeps the same request warm (50:00 left)", "cache 50:00" in out, out)
        out, _, _ = run_meter(status(transcript_path=os.path.join(tmp, "missing.jsonl")), *base + ["--cache"])
        check("missing transcript shows cache --", "cache --" in out, out)
        out, _, _ = run_meter(status(transcript_path=tr), *base)
        check("cache segment is opt-in", "cache" not in out, out)

        # context forecast from the growth of recent samples
        fdir = os.path.join(tmp, "fc")
        fargs = ["--dir", spend, "--cache-dir", fdir, "--forecast"]
        for pct in (30, 40, 50):
            out, _, _ = run_meter(status(session_id="fc-1", context_window={"used_percentage": pct}), *fargs)
        check("--forecast needs rising samples, then shows turns to 90% (4)", "~4 turns to 90%" in out, out)
        out, _, _ = run_meter(status(session_id="fc-1", context_window={"used_percentage": 10}), *fargs)
        check("a shrinking context resets the forecast", "turns" not in out, out)

        bridge_tmp = os.path.join(tmp, "bridge")
        os.makedirs(bridge_tmp)
        run_meter(status(), *base + ["--bridge"], env={"TMPDIR": bridge_tmp, "TMP": bridge_tmp, "TEMP": bridge_tmp})
        bf = os.path.join(bridge_tmp, "harness-cost-live-1.json")
        ok = os.path.isfile(bf) and json.load(open(bf, encoding="utf-8")).get("cost_usd") == 0.5
        check("--bridge writes harness-cost-<session_id>.json", ok, str(os.listdir(bridge_tmp)))

        out, _, _ = run_meter(status(session_id="../evil"), *base + ["--bridge"],
                              env={"TMPDIR": bridge_tmp, "TMP": bridge_tmp, "TEMP": bridge_tmp})
        check("--bridge refuses unsafe session ids", not any("evil" in n for n in os.listdir(bridge_tmp)), str(os.listdir(bridge_tmp)))

        repo = os.path.join(tmp, "repo")
        write(os.path.join(repo, ".git", "HEAD"), "ref: refs/heads/feature/acme\n")
        os.makedirs(os.path.join(repo, "sub", "dir"))
        out, _, _ = run_meter(status(workspace={"current_dir": os.path.join(repo, "sub", "dir")}), *base)
        check("branch from a parent .git/HEAD", out.endswith("git:feature/acme"), out)

        wt = os.path.join(tmp, "wt")
        write(os.path.join(repo, ".git", "worktrees", "wt", "HEAD"), "0123456789abcdef0123456789abcdef01234567\n")
        write(os.path.join(wt, ".git"), "gitdir: %s\n" % os.path.join(repo, ".git", "worktrees", "wt"))
        out, _, _ = run_meter(status(workspace={"current_dir": wt}), *base)
        check("linked worktree, detached HEAD shows short sha", out.endswith("git:0123456"), out)

        out, _, _ = run_meter(status(context_window={"used_percentage": None}), *base)
        check("null used_percentage shows ctx --", out.startswith("ctx --"), out)

        big = os.path.join(tmp, "big")
        write(os.path.join(big, "config.json"), json.dumps({"monthly_cap_usd": 250, "include_llm_sessions": True}))
        with open(os.path.join(big, "ledger.jsonl"), "w", encoding="utf-8") as f:
            for i in range(20000):
                f.write(json.dumps({"session_id": "s%d" % (i % 800), "timestamp": "2026-10-%02dT10:00:00Z" % (1 + i % 14),
                                    "model": "example", "input_tokens": 1000, "output_tokens": 200,
                                    "estimated_cost_usd": 0.01 * (i % 50)}) + "\n")
        bargs = ["--dir", big, "--cache-dir", os.path.join(tmp, "bigcache")]
        _, _, cold = run_meter(status(), *bargs)
        _, _, warm = run_meter(status(), *bargs)
        print("      timing: cold %.0f ms, warm %.0f ms (20k ledger rows; includes interpreter start)" % (cold, warm))
        check("warm render stays under 200 ms", warm < 200, "%.0f ms" % warm)

        settings = os.path.join(tmp, "home", "settings.json")
        write(settings, json.dumps({"model": "keep-me", "statusLine": {"type": "command", "command": "echo other"}}))
        dest = os.path.join(tmp, "home", "statusline")
        p = subprocess.run([sys.executable, INSTALL, "--settings", settings, "--dest", dest, "--dry-run"],
                           capture_output=True, text=True)
        check("installer keeps a different statusLine without --force (exit 3)", p.returncode == 3, p.stdout + p.stderr)
        p = subprocess.run([sys.executable, INSTALL, "--settings", settings, "--dest", dest, "--force", "--refresh", "30",
                            "--", "--bridge"], capture_output=True, text=True)
        s = json.load(open(settings, encoding="utf-8"))
        ok = (p.returncode == 0 and s.get("model") == "keep-me" and "statusline-cost-meter.py" in s["statusLine"]["command"]
              and s["statusLine"].get("refreshInterval") == 30 and os.path.isfile(os.path.join(dest, "statusline-cost-meter.py"))
              and any(n.startswith("settings.json.bak-statusline-") for n in os.listdir(os.path.dirname(settings))))
        check("installer merges the key, keeps other keys, copies the script, keeps a backup", ok, p.stdout + p.stderr)
        p = subprocess.run([sys.executable, INSTALL, "--settings", settings, "--uninstall"], capture_output=True, text=True)
        s = json.load(open(settings, encoding="utf-8"))
        check("installer --uninstall removes only statusLine", p.returncode == 0 and "statusLine" not in s and s.get("model") == "keep-me",
              p.stdout + p.stderr)

    failed = RESULTS.count(False)
    print("\n%d passed, %d failed" % (RESULTS.count(True), failed))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
