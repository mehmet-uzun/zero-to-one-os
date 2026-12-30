#!/usr/bin/env python3
"""Reference implementation: cap an oversized tool result with a preview plus a recovery pointer.

- shapes: "head" (ranked output) or "middle" (head + tail with an elision marker)
- the recovery footer is built first and charged to the cap: the result never exceeds the cap
- spill file name = sha256(tool + NUL + body)[:16]; an existing file is not rewritten
- aggregate(): per-turn budget, largest results are spilled and cut first

Stdlib only.
  truncate_preview.py --selftest
  truncate_preview.py FILE --cap 2000 --shape middle --store DIR [--tool bash] [--reader read_file]
"""
import argparse
import hashlib
import os
import sys
import tempfile


def spill(body, tool, store):
    """Write body to the content-addressed store (once) and return its path."""
    os.makedirs(store, mode=0o700, exist_ok=True)
    name = hashlib.sha256((tool + "\0" + body).encode("utf-8", "replace")).hexdigest()[:16] + ".txt"
    path = os.path.join(store, name)
    if not os.path.exists(path):
        fd, tmp = tempfile.mkstemp(dir=store)
        with os.fdopen(fd, "w", encoding="utf-8", errors="replace") as fh:
            fh.write(body)
        os.replace(tmp, path)
    return path


def preview(body, cap, tool, store, shape="middle", reader="read_file"):
    """Return body if it fits, else head(+tail) preview + footer, always len <= cap."""
    if len(body) <= cap:
        return body
    path = spill(body, tool, store)
    footer = "\n[output truncated: %d chars total; full text: %s; read it with %s if the elided part is needed]" % (
        len(body), path, reader)
    if shape == "head":
        budget = cap - len(footer)
        return footer[:cap] if budget <= 0 else body[:budget] + footer
    marker_len = len("\n... %s chars elided ...\n" % ("9" * len(str(len(body)))))
    budget = cap - len(footer) - marker_len
    if budget <= 0:
        return footer[:cap]
    head_n = budget // 2
    tail_n = budget - head_n
    elided = len(body) - head_n - tail_n
    out = body[:head_n] + "\n... %d chars elided ...\n" % elided + body[len(body) - tail_n:] + footer
    assert len(out) <= cap
    return out


def aggregate(results, total_cap, per_result_cap, store, shape="middle", reader="read_file"):
    """results: list of (tool, body). Returns list of bodies whose total length <= total_cap
    (when achievable). Largest results are previewed first; nothing is cut before spilling."""
    bodies = [b for _, b in results]
    if sum(len(b) for b in bodies) <= total_cap:
        return bodies
    for i in sorted(range(len(bodies)), key=lambda k: -len(bodies[k])):
        bodies[i] = preview(results[i][1], min(per_result_cap, len(bodies[i])), results[i][0], store, shape, reader)
        if sum(len(b) for b in bodies) <= total_cap:
            break
    return bodies


def selftest():
    with tempfile.TemporaryDirectory() as store:
        lines = ["collected 2001 items"] + ["tests/test_%03d.py ." % i for i in range(2000)] + ["FAILED tests/test_042.py - assert 1 == 2", "1 failed, 1999 passed"]
        body = "\n".join(lines)
        for cap in (500, 2000, 8000):
            for shape in ("head", "middle"):
                out = preview(body, cap, "bash", store, shape)
                assert len(out) <= cap, (cap, shape, len(out))
                assert store in out, "pointer missing"
            mid = preview(body, cap, "bash", store, "middle")
            assert "1 failed, 1999 passed" in mid and "collected 2001 items" in mid, "tail or head lost"
            assert "chars elided" in mid
            hd = preview(body, cap, "bash", store, "head")
            assert "1 failed, 1999 passed" not in hd, "head shape should not show the tail"
        assert preview("short", 100, "bash", store) == "short"
        # same body -> one file, not rewritten
        before = sorted(os.listdir(store))
        preview(body, 500, "bash", store)
        preview(body, 500, "bash", store)
        assert sorted(os.listdir(store)) == before
        p = spill(body, "bash", store)
        m1 = os.path.getmtime(p)
        spill(body, "bash", store)
        assert os.path.getmtime(p) == m1
        assert os.path.basename(spill(body, "grep", store)) != os.path.basename(p), "tool name must be part of the hash"
        # tiny cap still respected
        assert len(preview(body, 40, "bash", store)) <= 40
        # aggregate budget enforced, largest first
        res = [("a", "x" * 10000), ("b", "y" * 500), ("c", "z" * 9000)]
        out = aggregate(res, total_cap=6000, per_result_cap=2000, store=store)
        assert sum(len(b) for b in out) <= 6000, sum(len(b) for b in out)
        assert out[1] == "y" * 500, "small result should stay intact"
        assert sum(len(b) for b in aggregate(res, 10**6, 2000, store)) == 19500
    print("truncate_preview selftest: ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?")
    ap.add_argument("--cap", type=int, default=2000)
    ap.add_argument("--shape", choices=("head", "middle"), default="middle")
    ap.add_argument("--store")
    ap.add_argument("--tool", default="bash")
    ap.add_argument("--reader", default="read_file")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return 0
    if not a.file or not a.store:
        ap.error("FILE and --store are required (or --selftest)")
    with open(a.file, encoding="utf-8", errors="replace") as fh:
        sys.stdout.write(preview(fh.read(), a.cap, a.tool, a.store, a.shape, a.reader) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
