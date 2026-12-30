#!/usr/bin/env python3
"""Turn scroll audit samples into findings. Standard library only (Pillow only for --sheet).

Input: one or more samples.json files written by scroll_audit_capture.mjs (a folder holding a
samples.json also works), typically a desktop run, a phone run and a reduced-motion run.

Findings (kind, default severity):
  contrast-fail          HIGH below 3:1, MEDIUM below the WCAG AA need (4.5:1, or 3:1 for text of
                         24 px and larger, or 18.66 px and larger at weight 700), measured per line
                         on the composited frame: the text colour blended at its effective opacity
                         over the 5th and 95th percentile background pixels under the line
  contrast-unmeasurable  LOW  text drawn with a transparent fill (gradient or clipped text)
  dead-scroll            MEDIUM (HIGH from one viewport, LOW under reduced motion): consecutive
                         samples with the same visual-state signature and a still thumbnail
  cue-never-peaks        MEDIUM peak opacity below --cue-peak, LOW below full opacity, for text
                         whose opacity changes while on screen (or matched --cues at capture)
  never-revealed         HIGH text on screen in two or more samples that never becomes visible
  text-covered           MEDIUM (HIGH for h1-h3): another element sits on top of a visible line
  video-undecoded        HIGH (LOW under reduced motion): a visible video never decoded a frame
  video-stuck            MEDIUM an autoplay video that never advanced while visible
  video-frozen           MEDIUM a driven video held on one frame while the page scrolled past it
  capture-invalid        HIGH the page height allows scrolling but the scroll position never moved
  capture-unsettled      LOW samples that never reached a still frame (findings there are weaker)

Usage:
  python3 scroll_audit_analyze.py RUN [RUN ...] [--format json|md] [--json-out F] [--md-out F]
      [--sheet F] [--min-opacity 0.85] [--faint-min 0.15] [--cue-peak 0.8] [--dead-steps 2] [--dead-min-vh 0.25]
      [--still 1.5] [--video-cover 0.3] [--frozen-min-vh 0.15] [--frozen-mid-vh 0.5]
      [--fail-on high|medium|low|none]

Exit codes: 0 no finding at or above --fail-on (default high), 1 otherwise, 2 bad input.
"""
import argparse
import json
import os
import sys

SEVERITIES = ["HIGH", "MEDIUM", "LOW"]
RANK = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}
EPS_T = 0.012
NOT_MEASURED = [
    "Contrast of gradient or clipped text (listed as contrast-unmeasurable).",
    "Canvas and WebGL content beyond the 32x18 thumbnail fingerprint.",
    "Overlays with pointer-events: none that cover text (elementFromPoint skips them).",
    "Text passing under fixed or sticky chrome (recorded as under, not graded for contrast).",
    "Behaviour on a real phone: video decoding, autoplay policy, low-power mode, touch scrolling.",
]


class InputError(Exception):
    pass


# --------------------------------------------------------------------------- colour

def _channel(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    r, g, b = rgb[:3]
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def ratio(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def composite(fg, alpha, bg):
    """fg blended over bg at alpha (0..1)."""
    alpha = max(0.0, min(1.0, alpha))
    return [fg[i] * alpha + bg[i] * (1.0 - alpha) for i in range(3)]


def required_ratio(font_size, font_weight):
    large = font_size >= 24 or (font_size >= 18.66 and font_weight >= 700)
    return 3.0 if large else 4.5


def line_contrast(fg, opacity, line):
    """Worst and mean contrast of one line against its composited background, or None."""
    if not fg or line.get("lo") is None or line.get("hi") is None:
        return None
    alpha = (fg[3] if len(fg) > 3 else 1.0) * opacity
    worst = None
    for key in ("lo", "hi"):
        bg = line[key]
        r = ratio(composite(fg, alpha, bg), bg)
        worst = r if worst is None else min(worst, r)
    mean_bg = line.get("mean") or line["lo"]
    return worst, ratio(composite(fg, alpha, mean_bg), mean_bg)


# --------------------------------------------------------------------------- input

def load_run(path):
    if os.path.isdir(path):
        path = os.path.join(path, "samples.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as exc:
        raise InputError("cannot read %s: %s" % (path, exc))
    except ValueError as exc:
        raise InputError("%s is not JSON: %s" % (path, exc))
    if not isinstance(data, dict) or data.get("tool") != "scroll_audit_capture":
        raise InputError("%s is not a scroll_audit_capture samples file" % path)
    for key in ("meta", "doc", "steps"):
        if key not in data:
            raise InputError("%s has no '%s'" % (path, key))
    if not isinstance(data["steps"], list):
        raise InputError("%s: 'steps' must be a list" % path)
    for k in ("viewportHeight", "maxScroll"):
        if not isinstance(data["doc"].get(k), (int, float)):
            raise InputError("%s: doc.%s must be a number" % (path, k))
    data["_dir"] = os.path.dirname(os.path.abspath(path))
    return data


# --------------------------------------------------------------------------- findings

def finding(run, kind, severity, message, fix, **extra):
    f = {"run": run, "kind": kind, "severity": severity, "message": message, "fix": fix}
    f.update(extra)
    return f


def thumb_diff(a, b):
    if not a or not b or len(a) != len(b):
        return None
    return sum(abs(x - y) for x, y in zip(a, b)) / float(len(a))


def text_info(doc, tid):
    return doc.get("texts", {}).get(tid, {"tag": "", "text": "", "fontSize": 16, "fontWeight": 400})


def where(step):
    return {"step": step.get("i"), "y": step.get("actualY", step.get("y")), "pct": step.get("pct"),
            "section": step.get("section")}


def analyze_contrast(run, data, opts):
    doc, out, worst_by = data["doc"], [], {}
    unmeasurable = {}
    graded = 0
    seen = {}
    for step in data["steps"]:
        for t in step.get("texts", []):
            seen.setdefault(t.get("id"), []).append(t.get("o", 0))
    # A text that holds one faint opacity on every sample is its resting state, not a fade in progress.
    static_faint = {tid for tid, ops in seen.items()
                    if len(ops) >= 2 and max(ops) - min(ops) <= 0.05 and min(ops) >= opts.faint_min}
    for step in data["steps"]:
        for t in step.get("texts", []):
            low = t.get("o", 0) < opts.min_opacity and t.get("id") not in static_faint
            if low or t.get("cover") or t.get("under"):
                continue
            fg = t.get("fill") or t.get("fg")
            if not fg:
                continue
            if len(fg) > 3 and fg[3] == 0:
                unmeasurable.setdefault(t["id"], step)
                continue
            for li, line in enumerate(t.get("lines", [])):
                res = line_contrast(fg, t["o"], line)
                if res is None:
                    continue
                graded += 1
                worst, mean = res
                prev = worst_by.get(t["id"])
                if prev is None or worst < prev["worst"]:
                    worst_by[t["id"]] = {"worst": worst, "mean": mean, "step": step, "line": li, "box": line.get("box")}
    for tid, w in sorted(worst_by.items(), key=lambda kv: kv[1]["worst"]):
        info = text_info(doc, tid)
        need = required_ratio(info.get("fontSize", 16), info.get("fontWeight", 400))
        if w["worst"] >= need:
            continue
        sev = "HIGH" if w["worst"] < 3.0 else "MEDIUM"
        out.append(finding(
            run, "contrast-fail", sev,
            "%.2f:1 at its worst frame (mean %.2f:1), needs %.1f:1 for %g px text" % (w["worst"], w["mean"], need, info.get("fontSize", 16)),
            "add a scrim or tone step under the line at that scroll position, move the line off the bright or dark patch, or change the ink",
            element={"id": tid, "tag": info.get("tag"), "text": info.get("text")}, where=where(w["step"]),
            measured={"worst": round(w["worst"], 2), "mean": round(w["mean"], 2), "required": need, "line": w["line"], "box": w["box"]}))
    for tid, step in unmeasurable.items():
        info = text_info(doc, tid)
        out.append(finding(run, "contrast-unmeasurable", "LOW", "text has a transparent fill (gradient or clipped text); contrast not measured",
                           "check it by eye on the frame, or use solid ink (gradient text is also a generated-look tell)",
                           element={"id": tid, "tag": info.get("tag"), "text": info.get("text")}, where=where(step)))
    return out, graded


def analyze_dead(run, data, opts):
    steps, vh = data["steps"], float(data["doc"]["viewportHeight"])
    reduced = bool(data["meta"].get("reducedMotion"))
    out, runs, cur = [], [], None

    def unchanged(a, b):
        if not a.get("sig") or not b.get("sig"):
            return False
        if a["sig"] != b["sig"]:
            return False
        d = thumb_diff(a.get("thumb"), b.get("thumb"))
        return d is None or d <= opts.still

    for a, b in zip(steps, steps[1:]):
        ya, yb = a.get("actualY", a.get("y", 0)), b.get("actualY", b.get("y", 0))
        if yb == ya:
            continue
        if unchanged(a, b):
            if cur is None:
                cur = [a, b]
            else:
                cur.append(b)
        else:
            if cur:
                runs.append(cur)
            cur = None
    if cur:
        runs.append(cur)
    for r in runs:
        span = r[-1].get("actualY", r[-1].get("y", 0)) - r[0].get("actualY", r[0].get("y", 0))
        if len(r) < opts.dead_steps or span < opts.dead_min_vh * vh:
            continue
        sev = "LOW" if reduced else ("HIGH" if span >= vh else "MEDIUM")
        note = " (reduced motion: may be an authored hold; check the story still reads)" if reduced else ""
        out.append(finding(
            run, "dead-scroll", sev,
            "nothing visible changed across %d samples over %d px (%.2f viewports)%s" % (len(r), span, span / vh, note),
            "give that stretch of scroll something to do (advance the scene, reveal, move the stage) or shorten the section",
            where={"steps": [s.get("i") for s in r], "from_pct": r[0].get("pct"), "to_pct": r[-1].get("pct"),
                   "section": r[0].get("section")}, measured={"span_px": span, "span_vh": round(span / vh, 2)}))
    return out


def per_text(data):
    seen = {}
    for step in data["steps"]:
        for t in step.get("texts", []):
            seen.setdefault(t["id"], []).append((step, t))
    return seen


def analyze_cues(run, data, opts):
    doc, out = data["doc"], []
    for tid, rows in per_text(data).items():
        info = text_info(doc, tid)
        ops = [t.get("o", 0) for _, t in rows]
        peak, low = max(ops), min(ops)
        all_hid = all(t.get("hid") for _, t in rows)
        if len(rows) >= 2 and not info.get("hidden") and not all_hid and len(info.get("text", "")) >= 3 and peak <= 0.02:
            inert = all(t.get("pe") for _, t in rows)
            note = "; pointer-events is none throughout, so it may be a closed menu or tooltip" if inert else ""
            out.append(finding(
                run, "never-revealed", "MEDIUM" if inert else "HIGH",
                "text is on screen in %d samples and never becomes visible (peak opacity %.2f)%s" % (len(rows), peak, note),
                "the reveal never fired at these positions: fix its trigger window, and show the text without motion under reduced motion",
                element={"id": tid, "tag": info.get("tag"), "text": info.get("text")},
                where={"steps": [s.get("i") for s, _ in rows], "section": rows[0][0].get("section")},
                measured={"peak": peak}))
            continue
        is_cue = info.get("cue") or (peak - low) > 0.05
        if not is_cue or len(rows) < 2 or peak <= 0.02:
            continue
        if peak < opts.cue_peak:
            sev = "MEDIUM"
        elif peak < 0.98:
            sev = "LOW"
        else:
            continue
        best = max(rows, key=lambda r: r[1].get("o", 0))[0]
        out.append(finding(
            run, "cue-never-peaks", sev,
            "scroll cue reaches only %.2f opacity at its best sample" % peak,
            "widen or move the cue's opacity window so it holds at full strength for part of the scroll",
            element={"id": tid, "tag": info.get("tag"), "text": info.get("text")}, where=where(best),
            measured={"peak": round(peak, 3), "low": round(low, 3), "samples": len(rows)}))
    return out


def analyze_covered(run, data):
    doc, out = data["doc"], []
    for tid, rows in per_text(data).items():
        hits = [(s, t) for s, t in rows if t.get("cover") and t.get("o", 0) >= 0.5]
        if not hits:
            continue
        info = text_info(doc, tid)
        sev = "HIGH" if info.get("tag") in ("h1", "h2", "h3") else "MEDIUM"
        out.append(finding(
            run, "text-covered", sev,
            "covered by %s in %d of %d samples where it is visible" % (hits[0][1]["cover"], len(hits), len(rows)),
            "keep the covering layer clear of the text at every scroll position (z-order, offset or timing)",
            element={"id": tid, "tag": info.get("tag"), "text": info.get("text")}, where=where(hits[0][0]),
            measured={"steps": [s.get("i") for s, _ in hits], "by": hits[0][1]["cover"]}))
    return out


def analyze_videos(run, data, opts):
    doc, vh = data["doc"], float(data["doc"]["viewportHeight"])
    reduced = bool(data["meta"].get("reducedMotion"))
    out, rows_by = [], {}
    for step in data["steps"]:
        for v in step.get("videos", []):
            rows_by.setdefault(v["id"], []).append((step, v))
    for vid, rows in rows_by.items():
        reg = doc.get("videos", {}).get(vid, {})
        label = {"id": vid, "src": reg.get("src", "")}
        visible = [(s, v) for s, v in rows if v.get("vis", 0) >= 0.5 and v.get("cover", 0) >= 0.05 and v.get("o", 1) > 0.02]
        if not visible:
            continue
        if all((v.get("ready", 0) < 2 or not v.get("vw")) for _, v in visible):
            sev = "LOW" if reduced else "HIGH"
            note = " (reduced motion: fine only if the poster is the intended still)" if reduced else ""
            out.append(finding(
                run, "video-undecoded", sev,
                "visible in %d samples and never decoded a frame (readyState %s)%s" % (len(visible), max(v.get("ready", 0) for _, v in visible), note),
                "check the codec (H.264 needs Chrome, not a bare Chromium), the source URL and preload; the poster is all a visitor sees",
                element=label, where=where(visible[0][0]), measured={"samples": len(visible)}))
            continue
        if reduced:
            continue
        times = [v.get("t", 0) for _, v in rows]
        moved = any(abs(b - a) >= EPS_T for a, b in zip(times, times[1:]))
        if reg.get("controls"):
            continue  # the visitor starts it; a paused frame is expected
        if not moved and reg.get("autoplay"):
            out.append(finding(
                run, "video-stuck", "MEDIUM",
                "autoplay video stayed at %.2f s across %d visible samples" % (times[0], len(visible)),
                "autoplay was blocked or the clip is paused: make it muted and playsinline, or treat it as a still",
                element=label, where=where(visible[0][0]), measured={"t": times[0]}))
            continue
        if reg.get("autoplay"):
            continue  # a playing clip advances on its own clock, not the scroll
        frozen, run_ = [], None

        def flush():
            if not run_:
                return
            t, dur = run_["t"], run_["dur"]
            kind = "entry" if t < 0.05 else ("exit" if dur and t > dur - 0.08 else "mid")
            need = (opts.frozen_mid_vh if kind == "mid" else opts.frozen_min_vh) * vh
            if run_["to"] - run_["from"] >= need:
                frozen.append(dict(run_, kind=kind))

        for (sa, va), (sb, vb) in zip(rows, rows[1:]):
            seen = va.get("cover", 0) >= opts.video_cover and vb.get("cover", 0) >= opts.video_cover
            ya, yb = sa.get("actualY", sa.get("y", 0)), sb.get("actualY", sb.get("y", 0))
            stuck = abs(vb.get("t", 0) - va.get("t", 0)) < EPS_T and yb != ya
            if seen and stuck and vb.get("ready", 0) >= 2:
                if run_ is None:
                    run_ = {"from": ya, "to": yb, "t": vb.get("t", 0), "dur": vb.get("dur"), "steps": [sa.get("i"), sb.get("i")]}
                else:
                    run_["to"] = yb
                    run_["steps"].append(sb.get("i"))
            else:
                flush()
                run_ = None
        flush()
        for f in frozen:
            span = f["to"] - f["from"]
            what = {"entry": "held on its first frame", "exit": "held on its last frame",
                    "mid": "held mid-clip at %.2f s" % f["t"]}[f["kind"]]
            out.append(finding(
                run, "video-frozen", "MEDIUM",
                "%s for %d px (%.2f viewports) while the page scrolled" % (what, span, span / vh),
                "map the clip across the stage's whole visible life (slide-in and slide-out included), or hide the stage while it cannot move",
                element=label, where={"steps": f["steps"]}, measured={"span_px": span, "t": f["t"], "kind": f["kind"]}))
    return out


def analyze_capture(run, data):
    out, steps, doc = [], data["steps"], data["doc"]
    vh = float(doc["viewportHeight"])
    ys = {s.get("actualY", s.get("y")) for s in steps}
    if doc["maxScroll"] > 0.2 * vh and len(steps) > 1 and len(ys) <= 1:
        out.append(finding(run, "capture-invalid", "HIGH",
                           "the page is %d px taller than the viewport but the scroll position never moved" % doc["maxScroll"],
                           "the page drives its own scroll container or a virtual scroller: recapture with a selector-based scroll or by hand; nothing else in this run is evidence",
                           where={"steps": [s.get("i") for s in steps]}))
    unsettled = [s.get("i") for s in steps if s.get("settled") is False]
    if unsettled:
        out.append(finding(run, "capture-unsettled", "LOW",
                           "%d of %d samples never reached a still frame (running animation or loop)" % (len(unsettled), len(steps)),
                           "read findings at these samples against the frames; raise --timeout-ms or pause decorative loops for the capture",
                           where={"steps": unsettled}))
    return out


def analyze(data, opts):
    meta = data["meta"]
    run = meta.get("label") or "run"
    findings = analyze_capture(run, data)
    invalid = any(f["kind"] == "capture-invalid" for f in findings)
    graded = 0
    if not invalid:
        contrast, graded = analyze_contrast(run, data, opts)
        findings += contrast + analyze_dead(run, data, opts) + analyze_cues(run, data, opts)
        findings += analyze_covered(run, data) + analyze_videos(run, data, opts)
    labels = {sec.get("id"): sec.get("label") for sec in data["doc"].get("sections") or [] if isinstance(sec, dict)}
    for f in findings:
        w = f.get("where")
        if isinstance(w, dict) and labels.get(w.get("section")):
            w["section_label"] = labels[w["section"]]
    summary = {
        "label": run, "url": meta.get("url"), "viewport": meta.get("viewport"), "mobile": bool(meta.get("mobile")),
        "reducedMotion": bool(meta.get("reducedMotion")), "browser": (meta.get("browser") or {}).get("kind"),
        "steps": len(data["steps"]), "unsettled": sum(1 for s in data["steps"] if s.get("settled") is False),
        "linesGraded": graded, "consoleErrors": len(data.get("console") or []), "failedRequests": len(data.get("failedRequests") or []),
    }
    if summary["browser"] == "managed":
        summary["warning"] = "captured with a Playwright-managed Chromium: H.264 video may not decode, so video findings are unreliable"
    return summary, findings


# --------------------------------------------------------------------------- output

def to_markdown(report):
    lines = ["## Scroll audit", "", "| Run | Viewport | Reduced motion | Samples | Unsettled | Lines graded | Console errors | Failed requests |",
             "|---|---|---|---|---|---|---|---|"]
    for r in report["runs"]:
        vp = r.get("viewport") or {}
        lines.append("| %s | %sx%s%s | %s | %d | %d | %d | %d | %d |" % (
            r["label"], vp.get("width", "?"), vp.get("height", "?"), " mobile" if r.get("mobile") else "",
            "yes" if r.get("reducedMotion") else "no", r["steps"], r["unsettled"], r["linesGraded"], r["consoleErrors"], r["failedRequests"]))
    for r in report["runs"]:
        if r.get("warning"):
            lines.append("")
            lines.append("Warning (%s): %s." % (r["label"], r["warning"]))
    lines += ["", "### Findings", ""]
    if not report["findings"]:
        lines.append("No findings.")
    else:
        lines += ["| # | Severity | Kind | Run | Where | Element | Observation | Fix |", "|---|---|---|---|---|---|---|---|"]
        for n, f in enumerate(report["findings"], 1):
            w = f.get("where") or {}
            if "pct" in w:
                loc = "%s%% (step %s, %s)" % (w.get("pct"), w.get("step"), w.get("section_label") or w.get("section") or "-")
            elif "from_pct" in w:
                loc = "%s%% to %s%% (%s)" % (w.get("from_pct"), w.get("to_pct"), w.get("section_label") or w.get("section") or "-")
            else:
                loc = "steps %s" % ",".join(str(x) for x in (w.get("steps") or []))
            el = f.get("element") or {}
            name = el.get("text") or el.get("src") or el.get("id") or "-"
            elem = ("`%s` %s" % (el.get("tag"), name)) if el.get("tag") else name
            lines.append("| %d | %s | %s | %s | %s | %s | %s | %s |" % (
                n, f["severity"], f["kind"], f["run"], loc, elem.replace("|", "/"), f["message"].replace("|", "/"), f["fix"].replace("|", "/")))
    lines += ["", "### Not measured", ""] + ["- " + x for x in report["notMeasured"]]
    if report.get("sheet"):
        lines += ["", "Contact sheet: %s" % report["sheet"]]
    return "\n".join(lines) + "\n"


def contact_sheet(runs, findings, path, use_pillow=True):
    """Tile every saved step PNG; steps named in findings get a red border. Needs Pillow."""
    if not use_pillow:
        return {"skipped": "Pillow disabled"}
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return {"skipped": "Pillow not installed"}
    flagged = set()
    for f in findings:
        w = f.get("where") or {}
        for s in (w.get("steps") or []) + ([w["step"]] if w.get("step") is not None else []):
            flagged.add((f["run"], s))
    tiles = []
    for data in runs:
        label = data["meta"].get("label") or "run"
        for s in data["steps"]:
            if not s.get("shot"):
                continue
            p = os.path.join(data["_dir"], s["shot"])
            if os.path.isfile(p):
                tiles.append((label, s, p))
    if not tiles:
        return {"skipped": "no step PNGs saved (captured with --no-shots?)"}
    tw, cols = 288, 5
    thumbs = []
    for label, s, p in tiles:
        im = Image.open(p).convert("RGB")
        th = max(1, int(im.height * tw / float(im.width)))
        thumbs.append((label, s, im.resize((tw, th))))
    th = max(t[2].height for t in thumbs)
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + 8) + 8, rows * (th + 26) + 8), (245, 245, 245))
    draw = ImageDraw.Draw(sheet)
    for n, (label, s, im) in enumerate(thumbs):
        x, y = 8 + (n % cols) * (tw + 8), 8 + (n // cols) * (th + 26)
        sheet.paste(im, (x, y + 18))
        draw.text((x, y + 3), "%s #%s %s%%" % (label, s.get("i"), s.get("pct")), fill=(20, 20, 20))
        if (label, s.get("i")) in flagged:
            draw.rectangle([x - 3, y + 15, x + tw + 2, y + 18 + im.height + 2], outline=(220, 30, 30), width=3)
    sheet.save(path)
    return {"path": path, "tiles": len(thumbs)}


def build_parser():
    p = argparse.ArgumentParser(description="Turn scroll audit samples into findings (see module docstring).")
    p.add_argument("runs", nargs="+", help="samples.json files or folders that hold one")
    p.add_argument("--format", choices=["json", "md"], default="json", help="stdout format (default json)")
    p.add_argument("--json-out", help="also write the JSON report here")
    p.add_argument("--md-out", help="also write the markdown report here")
    p.add_argument("--sheet", help="write a contact sheet PNG here (needs Pillow and saved step PNGs)")
    p.add_argument("--min-opacity", type=float, default=0.85, help="grade contrast only at or above this effective opacity")
    p.add_argument("--faint-min", type=float, default=0.15,
                   help="text that holds one opacity at or above this on every sample is graded at that opacity")
    p.add_argument("--cue-peak", type=float, default=0.8, help="a cue peaking below this is MEDIUM")
    p.add_argument("--dead-steps", type=int, default=2, help="samples in a run before it counts as dead scroll")
    p.add_argument("--dead-min-vh", type=float, default=0.25, help="dead scroll must span at least this many viewports")
    p.add_argument("--still", type=float, default=1.5, help="mean thumbnail difference (0-255) still counted as no change")
    p.add_argument("--video-cover", type=float, default=0.3, help="viewport share a video must cover to judge it frozen")
    p.add_argument("--frozen-min-vh", type=float, default=0.15, help="frozen first or last frame must last this many viewports")
    p.add_argument("--frozen-mid-vh", type=float, default=0.5, help="frozen mid-clip frame must last this many viewports")
    p.add_argument("--fail-on", choices=["high", "medium", "low", "none"], default="high")
    p.add_argument("--no-pillow", action="store_true", help=argparse.SUPPRESS)
    return p


def validate(opts):
    checks = [("min-opacity", opts.min_opacity, 0, 1), ("faint-min", opts.faint_min, 0, 1), ("cue-peak", opts.cue_peak, 0, 1), ("dead-steps", opts.dead_steps, 2, 100),
              ("dead-min-vh", opts.dead_min_vh, 0, 20), ("still", opts.still, 0, 255), ("video-cover", opts.video_cover, 0, 1),
              ("frozen-min-vh", opts.frozen_min_vh, 0, 20), ("frozen-mid-vh", opts.frozen_mid_vh, 0, 20)]
    for name, val, lo, hi in checks:
        if not (lo <= val <= hi):
            raise InputError("--%s must be between %s and %s" % (name, lo, hi))


def main(argv=None):
    parser = build_parser()
    try:
        opts = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    try:
        validate(opts)
        runs = [load_run(p) for p in opts.runs]
    except InputError as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2
    summaries, findings = [], []
    for data in runs:
        s, f = analyze(data, opts)
        summaries.append(s)
        findings += f
    findings.sort(key=lambda f: (-RANK[f["severity"]], f["kind"], f["run"]))
    report = {"tool": "scroll_audit_analyze", "runs": summaries, "findings": findings,
              "counts": {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES},
              "notMeasured": NOT_MEASURED, "sheet": None}
    if opts.sheet:
        res = contact_sheet(runs, findings, opts.sheet, use_pillow=not opts.no_pillow)
        report["sheet"] = res.get("path")
        if "skipped" in res:
            report["sheetSkipped"] = res["skipped"]
    md = to_markdown(report)
    text = json.dumps(report, indent=2, ensure_ascii=False)
    if opts.json_out:
        with open(opts.json_out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    if opts.md_out:
        with open(opts.md_out, "w", encoding="utf-8") as fh:
            fh.write(md)
    sys.stdout.write(md if opts.format == "md" else text + "\n")
    if opts.fail_on == "none":
        return 0
    floor = RANK[opts.fail_on.upper()]
    return 1 if any(RANK[f["severity"]] >= floor for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
