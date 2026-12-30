#!/usr/bin/env python3
"""Smoke tests for the growth-strategy calculators. Run: python3 test_growth_scripts.py"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def run(script, payload=None, *args):
    cmd = [sys.executable, os.path.join(HERE, script)]
    path = None
    if payload is not None:
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w") as fh:
            json.dump(payload, fh)
        cmd.append(path)
    cmd.extend(args)
    try:
        return subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30)
    finally:
        if path:
            os.unlink(path)


def last_json(out):
    return json.loads(out.split("--- JSON Output ---")[1])


def test_referral_sample_and_override():
    r = run("referral_roi_calculator.py")
    assert r.returncode == 0, r.stderr
    base = last_json(r.stdout)["results"]
    assert base["monthly_new_customers"] > 0
    r2 = run("referral_roi_calculator.py", {"ltv": 1200, "cac": 300, "referrer_reward": 400, "referred_reward": 0})
    assert r2.returncode == 0, r2.stderr
    # reward above half of paid CAC: break-even rate is undefined
    assert last_json(r2.stdout)["results"]["break_even_referral_rate"] is None


def test_tool_roi_break_even():
    r = run("tool_roi_estimator.py")
    assert r.returncode == 0, r.stderr
    res = last_json(r.stdout)["results"]
    assert res["break_even_month"] is not None
    weak = run("tool_roi_estimator.py", {"build_cost": 500000, "traffic_month_1": 50})
    assert last_json(weak.stdout)["results"]["break_even_month"] is None


def test_webinar_scorer():
    r = run("webinar_funnel_scorer.py", None, "--sample")
    assert r.returncode == 0, r.stderr
    assert "BOTTLENECK" in r.stdout
    bad = run("webinar_funnel_scorer.py", {"registrations": 100})
    assert bad.returncode == 2


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
