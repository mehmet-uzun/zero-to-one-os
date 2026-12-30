#!/usr/bin/env python3
"""Approved PNG baselines for visual regression: freeze, approve, check, status.

Layout of a baseline folder (BASE):
  BASE/shots/<page>-<width>-<scheme>[-<state>].png   approved screenshots
  BASE/baseline.json                                  manifest: sha256, size, approver, date,
                                                      reason, ignore regions, mask selectors
A current capture folder (CUR) holds PNGs in CUR/shots/ (or directly in CUR).

Commands:
  freeze   print a JS snippet (for `playwright-cli eval`) or CSS that settles animations and
           transitions, hides carets and hides --mask-selector elements before capture
  approve  copy current PNGs into BASE; without --yes it only prints the plan (exit 3).
           --yes needs --approved-by, --reason and either --frozen or --allow-animated
  check    compare CUR against BASE with png_diff.py: pass / warn / fail per file with
           percent and bbox; no baseline or no capture is INCONCLUSIVE, a baseline whose
           sha256 differs from the manifest is "baseline-modified" (fail). Never writes BASE.
  status   integrity of BASE: every manifest entry has its file with the recorded sha256

Exit codes: 0 pass or warn (approve: written), 1 fail (status: integrity problem),
2 usage or input error, 3 inconclusive (approve: approval needed, nothing written).

Standard library only; png_diff.py must sit next to this file.
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = "baseline.json"
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.png$")
# Selectors travel inside a double-quoted JS string that is itself pasted between single
# quotes in a shell, so anything a shell, JS or CSS could read as syntax is refused, as is
# anything json.dumps would escape (non-printable or non-ASCII).
SELECTOR_BAD = re.compile(r"[^\x20-\x7e]|[{}`\\;<>'\"$]")


def _load_png_diff():
    spec = importlib.util.spec_from_file_location("png_diff", os.path.join(HERE, "png_diff.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pd = _load_png_diff()


class InputError(Exception):
    pass


# --------------------------------------------------------------------------- freeze

FREEZE_CSS = ("*,*::before,*::after{animation-duration:0s!important;animation-delay:0s!important;"
              "animation-iteration-count:1!important;transition-duration:0s!important;"
              "transition-delay:0s!important;scroll-behavior:auto!important;caret-color:transparent!important}")


def check_selector(sel):
    if not sel or not sel.strip() or SELECTOR_BAD.search(sel):
        raise ValueError("unsafe or empty selector %r: printable ASCII only, without braces, backticks, quotes,"
                         " $, backslashes, ;, < or > (write attribute values unquoted: [data-x=y])" % sel)
    return sel.strip()


def freeze_script(selectors, fmt="js"):
    """One line of JS without backticks, single quotes, $ or backslashes, so it can be passed
    verbatim as playwright-cli eval '<snippet>'. The CSS goes in as a json.dumps string."""
    sels = [check_selector(s) for s in selectors]
    css = FREEZE_CSS
    if sels:
        css += ",".join(sels) + "{visibility:hidden!important}"
    if fmt == "css":
        return css
    js = ('(() => { const s = document.createElement("style"); s.setAttribute("data-ui-freeze", "");'
          " s.textContent = " + json.dumps(css) + "; document.head.appendChild(s);"
          " (document.getAnimations ? document.getAnimations() : []).forEach(a => { try { a.finish(); }"
          ' catch (e) { a.cancel(); } }); return "frozen"; })()')
    if any(ch in js for ch in "`'$\\"):
        raise ValueError("freeze snippet would not survive single-quoted shell use")
    return js


# --------------------------------------------------------------------------- helpers

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def shots_dir(root):
    sub = os.path.join(root, "shots")
    return sub if os.path.isdir(sub) else root


def list_pngs(folder):
    if not os.path.isdir(folder):
        return []
    return sorted(n for n in os.listdir(folder) if n.lower().endswith(".png") and not n.startswith("."))


def safe_name(name):
    if not NAME_RE.match(name):
        raise InputError("unsafe file name %r (letters, digits, dot, dash, underscore; ends in .png)" % name)
    return name


def read_manifest(base):
    path = os.path.join(base, MANIFEST)
    if not os.path.exists(path):
        return {"version": 1, "entries": {}, "history": []}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data.get("entries"), dict):
        raise InputError("%s has no entries object" % path)
    data.setdefault("history", [])
    return data


def write_manifest(base, data):
    path = os.path.join(base, MANIFEST)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, path)


def decode(path, use_pillow):
    try:
        return pd.decode_png(path, use_pillow)
    except Exception as exc:  # zlib, struct and PIL errors all mean "not a usable PNG"
        raise InputError("%s: %s" % (os.path.basename(path), exc))


def compare_files(a_path, b_path, tolerance, ignore, use_pillow):
    wa, ha, pa = decode(a_path, use_pillow)
    wb, hb, pb = decode(b_path, use_pillow)
    if (wa, ha) != (wb, hb):
        return {"size_mismatch": "size-mismatch: %dx%d vs %dx%d" % (wa, ha, wb, hb)}, None
    r = pd.compare(wa, ha, pa, pb, tolerance, [tuple(x) for x in ignore])
    mask = r.pop("mask")
    r["percent"] = round(r["percent"], 4)
    return r, (wa, ha, pa, pb, mask)


# --------------------------------------------------------------------------- approve

def build_plan(base, cur, only, tolerance, use_pillow):
    manifest = read_manifest(base)
    src_dir = shots_dir(cur)
    names = [safe_name(n) for n in (only or list_pngs(src_dir))]
    if not names:
        raise InputError("no PNG files in %s" % src_dir)
    plan = []
    for name in names:
        src = os.path.join(src_dir, name)
        if not os.path.isfile(src):
            raise InputError("%s not found in %s" % (name, src_dir))
        w, h, _px = decode(src, use_pillow)
        item = {"file": name, "width": w, "height": h, "sha256": sha256(src)}
        entry = manifest["entries"].get(name)
        dst = os.path.join(base, "shots", name)
        if not entry or not os.path.isfile(dst):
            item["change"] = "new"
        elif entry.get("sha256") == item["sha256"]:
            item["change"] = "unchanged"
        else:
            r, _ = compare_files(dst, src, tolerance, entry.get("ignore", []), use_pillow)
            item["change"] = "changed"
            if "size_mismatch" in r:
                item["reason"] = r["size_mismatch"]
            else:
                item.update(percent=r["percent"], bbox=r["bbox"], diff_pixels=r["diff_pixels"])
        plan.append(item)
    return manifest, plan


def cmd_approve(a):
    if not (a.frozen or a.allow_animated) and a.yes:
        raise InputError("pass --frozen (captured after the freeze snippet) or --allow-animated")
    if a.yes and not (a.approved_by and a.reason):
        raise InputError("--yes needs --approved-by and --reason")
    selectors = [check_selector(s) for s in a.mask_selector]
    manifest, plan = build_plan(a.baseline, a.current, a.only, a.tolerance, not a.no_pillow)
    todo = [p for p in plan if p["change"] != "unchanged" or (a.only and p["file"] in a.only)]
    if not a.yes:
        out = {"status": "approval-needed", "baseline": a.baseline, "plan": plan,
               "would_write": [p["file"] for p in todo]}
        emit(out, a.json, lambda: ["APPROVAL NEEDED (nothing written); rerun with --yes --approved-by NAME --reason TEXT"]
             + ["  %-9s %s%s" % (p["change"], p["file"], plan_note(p)) for p in plan])
        return 3
    date = a.date or datetime.date.today().isoformat()
    os.makedirs(os.path.join(a.baseline, "shots"), exist_ok=True)
    src_dir = shots_dir(a.current)
    for p in todo:
        dst = os.path.join(a.baseline, "shots", p["file"])
        shutil.copyfile(os.path.join(src_dir, p["file"]), dst)
        if sha256(dst) != p["sha256"]:
            raise InputError("%s changed while copying; recapture" % p["file"])
        manifest["entries"][p["file"]] = {
            "sha256": p["sha256"], "width": p["width"], "height": p["height"],
            "approved_by": a.approved_by, "approved_at": date, "reason": a.reason,
            "ignore": [list(r) for r in a.ignore], "mask_selectors": selectors,
            "frozen": bool(a.frozen), "threshold": a.threshold, "tolerance": a.tolerance,
        }
    if todo:
        manifest["history"].append({"date": date, "approved_by": a.approved_by, "reason": a.reason,
                                    "files": [p["file"] for p in todo]})
        write_manifest(a.baseline, manifest)
    out = {"status": "approved", "baseline": a.baseline, "written": [p["file"] for p in todo], "plan": plan}
    emit(out, a.json, lambda: ["APPROVED %d file(s) into %s" % (len(todo), a.baseline)]
         + ["  %-9s %s%s" % (p["change"], p["file"], plan_note(p)) for p in plan])
    return 0


def plan_note(p):
    if "bbox" in p:
        return "  (%.4f%%, bbox %s)" % (p["percent"], fmt_bbox(p["bbox"]))
    if "reason" in p:
        return "  (%s)" % p["reason"]
    return ""


# --------------------------------------------------------------------------- check

def cmd_check(a):
    manifest = read_manifest(a.baseline)
    base_dir = os.path.join(a.baseline, "shots")
    cur_dir = shots_dir(a.current)
    current = [safe_name(n) for n in list_pngs(cur_dir)]
    names = sorted(set(current) | set(manifest["entries"]))
    if a.sheets:
        os.makedirs(a.sheets, exist_ok=True)
    files = []
    for name in names:
        entry = manifest["entries"].get(name)
        row = {"file": name, "status": None, "reason": "", "percent": None, "diff_pixels": None, "bbox": None}
        cur = os.path.join(cur_dir, name)
        base = os.path.join(base_dir, name)
        if entry is None:
            row["status"] = "inconclusive"
            row["reason"] = ("baseline file present but not approved (not in manifest)" if os.path.isfile(base)
                             else "no baseline")
        elif not os.path.isfile(cur):
            row["status"] = "missing-current"
            row["reason"] = "approved baseline has no current capture"
        elif not os.path.isfile(base):
            row["status"] = "baseline-modified"
            row["reason"] = "approved baseline file is missing"
        elif sha256(base) != entry.get("sha256"):
            row["status"] = "baseline-modified"
            row["reason"] = "baseline sha256 differs from the manifest (changed without approval)"
        else:
            threshold = a.threshold if a.threshold is not None else entry.get("threshold", 0.1)
            tolerance = a.tolerance if a.tolerance is not None else entry.get("tolerance", 0.1)
            ignore = list(entry.get("ignore", [])) + [list(r) for r in a.ignore]
            r, imgs = compare_files(base, cur, tolerance, ignore, not a.no_pillow)
            row.update(threshold=threshold, tolerance=tolerance)
            if "size_mismatch" in r:
                row["status"] = "fail"
                row["reason"] = r["size_mismatch"]
            else:
                row.update(r)
                row["status"] = pd.classify(r["percent"], threshold)
                if a.sheets and row["status"] in ("warn", "fail"):
                    w, h, pa, pb, mask = imgs
                    sheet = os.path.join(a.sheets, name[:-4] + "-sheet.png")
                    sw, sh, sp = pd.side_by_side([(w, h, pa), (w, h, pb), (w, h, pd.diff_image(w, h, pa, mask))])
                    pd.write_png(sheet, sw, sh, sp)
                    row["sheet"] = sheet
        files.append(row)
    statuses = [f["status"] for f in files]
    if any(s in ("fail", "baseline-modified") for s in statuses):
        overall = "fail"
    elif any(s in ("inconclusive", "missing-current") for s in statuses) or not files:
        overall = "inconclusive"
    elif "warn" in statuses:
        overall = "warn"
    else:
        overall = "pass"
    counts = {s: statuses.count(s) for s in ("pass", "warn", "fail", "inconclusive", "missing-current", "baseline-modified")}
    counts["no_baseline"] = sum(1 for f in files if f["status"] == "inconclusive")
    out = {"status": overall, "baseline": a.baseline, "current": a.current, "counts": counts, "files": files}
    emit(out, a.json, lambda: [overall.upper() + "  " + ", ".join("%s %d" % kv for kv in counts.items() if kv[1])]
         + ["  %-17s %s%s" % (f["status"].upper(), f["file"], check_note(f)) for f in files])
    return {"pass": 0, "warn": 0, "fail": 1, "inconclusive": 3}[overall]


def fmt_bbox(b):
    return ",".join(str(v) for v in b) if b else "-"


def check_note(f):
    if f["percent"] is not None:
        return "  %.4f%% bbox %s%s" % (f["percent"], fmt_bbox(f["bbox"]), ("  sheet " + f["sheet"]) if f.get("sheet") else "")
    return "  " + f["reason"] if f["reason"] else ""


# --------------------------------------------------------------------------- status

def cmd_status(a):
    manifest = read_manifest(a.baseline)
    base_dir = os.path.join(a.baseline, "shots")
    files = []
    for name, entry in sorted(manifest["entries"].items()):
        path = os.path.join(base_dir, name)
        if not os.path.isfile(path):
            state = "missing-file"
        elif sha256(path) != entry.get("sha256"):
            state = "hash-mismatch"
        else:
            state = "ok"
        files.append({"file": name, "state": state, "approved_by": entry.get("approved_by"),
                      "approved_at": entry.get("approved_at")})
    unlisted = [n for n in list_pngs(base_dir) if n not in manifest["entries"]]
    bad = [f for f in files if f["state"] != "ok"]
    out = {"status": "fail" if bad else "ok", "baseline": a.baseline, "files": files, "unapproved_files": unlisted}
    emit(out, a.json, lambda: ["%s  %d approved, %d problem(s), %d unapproved file(s)" % (out["status"].upper(), len(files), len(bad), len(unlisted))]
         + ["  %-13s %s (%s, %s)" % (f["state"], f["file"], f["approved_by"], f["approved_at"]) for f in files]
         + ["  unapproved   %s" % n for n in unlisted])
    return 1 if bad else 0


# --------------------------------------------------------------------------- cli

def emit(obj, as_json, text_lines):
    if as_json:
        print(json.dumps(obj, indent=1, ensure_ascii=False))
    else:
        print("\n".join(text_lines()))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Approved PNG baselines: freeze, approve, check, status.")
    sub = ap.add_subparsers(dest="cmd")
    sub.required = True

    f = sub.add_parser("freeze", help="print the pre-capture freeze snippet")
    f.add_argument("--mask-selector", action="append", default=[], help="CSS selector to hide; repeatable")
    f.add_argument("--format", choices=("js", "css"), default="js")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--baseline", required=True, help="baseline folder (holds shots/ and baseline.json)")
    common.add_argument("--json", action="store_true")
    common.add_argument("--no-pillow", action="store_true", help="always use the stdlib PNG decoder")

    p = sub.add_parser("approve", parents=[common], help="copy approved captures into the baseline")
    p.add_argument("--current", required=True)
    p.add_argument("--only", action="append", default=[], help="file name to approve; repeatable")
    p.add_argument("--approved-by")
    p.add_argument("--reason")
    p.add_argument("--yes", action="store_true", help="write; without it only the plan is printed")
    p.add_argument("--frozen", action="store_true", help="captures were taken after the freeze snippet")
    p.add_argument("--allow-animated", action="store_true", help="approve captures taken without freezing")
    p.add_argument("--ignore", type=pd.parse_region, action="append", default=[], help="X,Y,W,H masked region")
    p.add_argument("--mask-selector", action="append", default=[], help="selector hidden at capture (recorded)")
    p.add_argument("--threshold", type=float, default=0.1)
    p.add_argument("--tolerance", type=float, default=0.1)
    p.add_argument("--date", help="YYYY-MM-DD (default: today)")

    c = sub.add_parser("check", parents=[common], help="compare current captures with the baseline")
    c.add_argument("--current", required=True)
    c.add_argument("--threshold", type=float, help="override the per-file threshold")
    c.add_argument("--tolerance", type=float, help="override the per-file tolerance")
    c.add_argument("--ignore", type=pd.parse_region, action="append", default=[], help="extra X,Y,W,H mask")
    c.add_argument("--sheets", help="folder for baseline|current|diff sheets of warn and fail files")

    sub.add_parser("status", parents=[common], help="integrity of the baseline folder")

    a = ap.parse_args(argv)
    try:
        if a.cmd == "freeze":
            print(freeze_script(a.mask_selector, a.format))
            return 0
        if a.cmd == "approve":
            return cmd_approve(a)
        if a.cmd == "check":
            return cmd_check(a)
        return cmd_status(a)
    except (InputError, ValueError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
