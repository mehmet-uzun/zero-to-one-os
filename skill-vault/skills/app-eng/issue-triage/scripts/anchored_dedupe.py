#!/usr/bin/env python3
"""Anchored incremental dedupe and rank-insert bookkeeping for large backlogs (offline, stdlib only).

The model clusters one small batch at a time against fixed anchors; this script does the parts that
must not be left to the model: choosing the batch, proving coverage, applying the clusters, and
inserting new items into an existing ranking without reordering it. It never calls the network and
writes only to stdout.

Item JSON (array): {"id": 12, "title": "...", "canonical": true|false|null, "canonical_id": 7,
                    "cluster_id": "scope:7", "cluster_reason": "...", "rank": 3.0, ...}
  canonical true  = anchor (fixed master of a cluster, or a processed singleton)
  canonical false = merged into canonical_id
  canonical null  = pending (not yet clustered)

  anchored_dedupe.py batch      ITEMS [--size 50]
  anchored_dedupe.py check      ITEMS CLUSTERS [--size 50]
  anchored_dedupe.py apply      ITEMS CLUSTERS --scope NAME [--size 50]
  anchored_dedupe.py rank-batch ITEMS [--size 50]
  anchored_dedupe.py rank-merge ITEMS RANKS [--size 50]
  anchored_dedupe.py selftest

CLUSTERS: {"clusters": [{"ids": [7, 12], "reason": "same root cause and entrypoint"}, ...]}
RANKS:    {"rankings": [{"id": 12, "rank": 2.5}, ...]}   (decimals insert between existing anchors)
Exit codes: 0 ok, 1 model output rejected, 2 input error.
"""
import argparse
import json
import sys


class Rejected(Exception):
    pass


def load(path):
    try:
        with (sys.stdin if path == "-" else open(path, encoding="utf-8")) as fh:
            return json.load(fh)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")


def pick_dedupe(items, size):
    anchors = [i for i in items if i.get("canonical") is True]
    targets = [i for i in items if i.get("canonical") is None]
    return anchors, targets[:size]


def pick_rank(items, size):
    canon = [i for i in items if i.get("canonical") is True]
    anchors = sorted((i for i in canon if i.get("rank") is not None), key=lambda i: (float(i["rank"]), int(i["id"])))
    targets = sorted((i for i in canon if i.get("rank") is None), key=lambda i: int(i["id"]))
    return anchors, targets[:size]


def validate_clusters(payload, anchors, targets):
    if not isinstance(payload, dict) or not isinstance(payload.get("clusters"), list):
        raise Rejected("payload must be an object with a clusters array")
    a_ids, t_ids = {int(i["id"]) for i in anchors}, {int(i["id"]) for i in targets}
    seen, covered, out = set(), set(), []
    for n, cl in enumerate(payload["clusters"]):
        if not isinstance(cl, dict) or set(cl) - {"ids", "reason"} or not isinstance(cl.get("ids"), list) or not cl["ids"]:
            raise Rejected(f"cluster {n}: needs a non-empty ids array and optional reason only")
        reason = cl.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise Rejected(f"cluster {n}: a reason is required (root cause and location)")
        ids = []
        for raw in cl["ids"]:
            if isinstance(raw, bool) or not isinstance(raw, int):
                raise Rejected(f"cluster {n}: ids must be integers")
            if raw not in a_ids | t_ids:
                raise Rejected(f"cluster {n}: unexpected id {raw}")
            if raw in seen:
                raise Rejected(f"id {raw} appears more than once")
            seen.add(raw); ids.append(raw)
        if not [i for i in ids if i in t_ids]:
            raise Rejected(f"cluster {n}: must contain at least one target")
        if len([i for i in ids if i in a_ids]) > 1:
            raise Rejected(f"cluster {n}: anchors must not be merged")
        covered |= {i for i in ids if i in t_ids}
        out.append({"ids": ids, "reason": reason.strip()})
    if covered != t_ids:
        raise Rejected(f"target coverage mismatch: missing={sorted(t_ids - covered)} extra={sorted(covered - t_ids)}")
    return out


def apply_clusters(items, clusters, anchors, targets, scope):
    a_ids, t_ids = {int(i["id"]) for i in anchors}, {int(i["id"]) for i in targets}
    update = {}
    for cl in clusters:
        anchor = sorted(i for i in cl["ids"] if i in a_ids)
        tgt = sorted(i for i in cl["ids"] if i in t_ids)
        canon = anchor[0] if anchor else tgt[0]
        for t in tgt:
            update[t] = {"canonical": t == canon, "canonical_id": canon, "cluster_id": f"{scope}:{canon}",
                         "cluster_reason": cl["reason"]}
    return [{**i, **update[int(i["id"])]} if int(i["id"]) in update else i for i in items]


def validate_ranks(payload, targets):
    if not isinstance(payload, dict) or not isinstance(payload.get("rankings"), list):
        raise Rejected("payload must be an object with a rankings array")
    t_ids, seen, out = {int(i["id"]) for i in targets}, set(), {}
    for r in payload["rankings"]:
        if not isinstance(r, dict) or isinstance(r.get("id"), bool) or not isinstance(r.get("id"), int) \
                or isinstance(r.get("rank"), bool) or not isinstance(r.get("rank"), (int, float)):
            raise Rejected("each ranking needs an integer id and a numeric rank")
        if r["id"] not in t_ids:
            raise Rejected(f"ranking for unexpected id {r['id']} (anchors are never re-ranked)")
        if r["id"] in seen:
            raise Rejected(f"id {r['id']} ranked twice")
        seen.add(r["id"]); out[r["id"]] = float(r["rank"])
    if seen != t_ids:
        raise Rejected(f"ranking coverage mismatch: missing={sorted(t_ids - seen)}")
    return out


def merge_ranks(items, anchors, targets, ranks):
    """Anchors keep their relative order; new items go at their decimal position, after an anchor on ties."""
    rows = [(float(a["rank"]), 0, int(a["id"])) for a in anchors] + [(ranks[int(t["id"])], 1, int(t["id"])) for t in targets]
    final = {rid: n for n, (_, _, rid) in enumerate(sorted(rows), start=1)}
    return [{**i, "rank": final[int(i["id"])]} if int(i["id"]) in final else i for i in items]


def selftest():
    items = [{"id": 1, "canonical": True, "rank": 1}, {"id": 2, "canonical": True, "rank": 2},
             {"id": 3, "canonical": None}, {"id": 4, "canonical": None}, {"id": 5, "canonical": None}]
    a, t = pick_dedupe(items, 50)
    assert [i["id"] for i in a] == [1, 2] and [i["id"] for i in t] == [3, 4, 5]
    assert [i["id"] for i in pick_dedupe(items, 2)[1]] == [3, 4]
    good = {"clusters": [{"ids": [1, 3], "reason": "same root cause at the same entrypoint"},
                         {"ids": [4], "reason": "singleton"}, {"ids": [5], "reason": "singleton"}]}
    cl = validate_clusters(good, a, t)
    new = apply_clusters(items, cl, a, t, "r1")
    byid = {i["id"]: i for i in new}
    assert byid[3]["canonical"] is False and byid[3]["canonical_id"] == 1 and byid[4]["canonical"] is True
    assert byid[1]["canonical"] is True and "cluster_id" not in byid[1]
    bad = {
        "missing target": {"clusters": [{"ids": [3], "reason": "x"}, {"ids": [4], "reason": "x"}]},
        "duplicate id": {"clusters": [{"ids": [3, 4], "reason": "x"}, {"ids": [4, 5], "reason": "x"}]},
        "merged anchors": {"clusters": [{"ids": [1, 2, 3], "reason": "x"}, {"ids": [4], "reason": "x"}, {"ids": [5], "reason": "x"}]},
        "unknown id": {"clusters": [{"ids": [3, 99], "reason": "x"}, {"ids": [4], "reason": "x"}, {"ids": [5], "reason": "x"}]},
        "anchor-only cluster": {"clusters": [{"ids": [1], "reason": "x"}, {"ids": [3, 4, 5], "reason": "x"}]},
        "empty reason": {"clusters": [{"ids": [3, 4, 5], "reason": "  "}]},
    }
    for name, payload in bad.items():
        try:
            validate_clusters(payload, a, t)
        except Rejected:
            continue
        raise SystemExit(f"selftest FAIL: {name} accepted")
    ra, rt = pick_rank(new, 50)
    assert [i["id"] for i in ra] == [1, 2] and [i["id"] for i in rt] == [4, 5]
    ranks = validate_ranks({"rankings": [{"id": 4, "rank": 1.5}, {"id": 5, "rank": 9}]}, rt)
    merged = merge_ranks(new, ra, rt, ranks)
    order = [i["id"] for i in sorted((i for i in merged if i.get("rank") is not None), key=lambda i: i["rank"])]
    assert order == [1, 4, 2, 5], order
    for payload in ({"rankings": [{"id": 4, "rank": 1}]}, {"rankings": [{"id": 1, "rank": 1}, {"id": 4, "rank": 1}, {"id": 5, "rank": 1}]},
                    {"rankings": [{"id": 4, "rank": 1}, {"id": 4, "rank": 2}, {"id": 5, "rank": 1}]}):
        try:
            validate_ranks(payload, rt)
        except Rejected:
            continue
        raise SystemExit("selftest FAIL: bad ranking accepted")
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("batch", "rank-batch"):
        p = sub.add_parser(name); p.add_argument("items"); p.add_argument("--size", type=int, default=50)
    for name in ("check", "apply", "rank-merge"):
        p = sub.add_parser(name); p.add_argument("items"); p.add_argument("payload")
        p.add_argument("--size", type=int, default=50)
        if name == "apply":
            p.add_argument("--scope", required=True)
    sub.add_parser("selftest")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest()
    items = load(a.items)
    if not isinstance(items, list) or any(not isinstance(i, dict) or "id" not in i for i in items):
        raise SystemExit("error: ITEMS must be an array of objects with an id")
    try:
        if a.cmd == "batch":
            an, tg = pick_dedupe(items, a.size)
            print(json.dumps({"anchors": an, "targets": tg, "pending_after_batch": sum(1 for i in items if i.get("canonical") is None) - len(tg)}, indent=2))
        elif a.cmd == "rank-batch":
            an, tg = pick_rank(items, a.size)
            print(json.dumps({"anchors": an, "targets": tg}, indent=2))
        elif a.cmd in ("check", "apply"):
            an, tg = pick_dedupe(items, a.size)
            cl = validate_clusters(load(a.payload), an, tg)
            print(json.dumps(apply_clusters(items, cl, an, tg, a.scope), indent=2) if a.cmd == "apply" else "ok")
        else:
            an, tg = pick_rank(items, a.size)
            print(json.dumps(merge_ranks(items, an, tg, validate_ranks(load(a.payload), tg)), indent=2))
    except Rejected as exc:
        print(f"REJECTED: {exc}", file=sys.stderr); sys.exit(1)


if __name__ == "__main__":
    main()
