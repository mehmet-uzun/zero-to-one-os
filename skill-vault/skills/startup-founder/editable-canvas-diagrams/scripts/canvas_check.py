#!/usr/bin/env python3
"""Validate and summarize editable whiteboard files (stdlib only).

Formats, chosen by extension:
  .excalidraw / .excalidraw.json  Excalidraw scene JSON
  .drawio / .drawio.xml           draw.io / diagrams.net XML (plain or compressed pages)
  .canvas                         JSON Canvas 1.0

Usage:
    python3 canvas_check.py diagram.excalidraw            # validate; exit 1 on errors
    python3 canvas_check.py --summary board.canvas        # labels, groups and connections as text
    python3 canvas_check.py --strict --json a.drawio b.canvas

The summary is meant for reading a large file without loading its raw JSON or XML
into a conversation. Exit code: 1 when an error is found (or a warning with
--strict), 2 on usage error.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Report:
    path: str
    fmt: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    summary: list[str] = field(default_factory=list)

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


def detect(path: Path) -> str | None:
    name = path.name.lower()
    if name.endswith(".excalidraw") or name.endswith(".excalidraw.json"):
        return "excalidraw"
    if name.endswith(".drawio") or name.endswith(".drawio.xml") or name.endswith(".dio"):
        return "drawio"
    if name.endswith(".canvas"):
        return "canvas"
    return None


def short(text: str, limit: int = 60) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


# ------------------------------------------------------------------ colors
def _rgb(color: str) -> tuple[float, float, float] | None:
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", color or "")
    if not m:
        return None
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def contrast(a: str, b: str) -> float | None:
    ra, rb = _rgb(a), _rgb(b)
    if ra is None or rb is None:
        return None

    def lum(rgb):
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    la, lb = sorted((lum(ra), lum(rb)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


EMOJI_RX = re.compile("[\U0001F300-\U0001FAFF☀-➿]")


# ------------------------------------------------------------------ excalidraw
SHAPES = {"rectangle", "ellipse", "diamond"}
BINDABLE = SHAPES | {"text", "image", "frame", "magicframe", "embeddable", "iframe"}


def check_excalidraw(data: object, rep: Report) -> None:
    if not isinstance(data, dict):
        rep.error("top level must be a JSON object")
        return
    if data.get("type") != "excalidraw":
        rep.error('top-level "type" must be "excalidraw"')
    if not isinstance(data.get("version"), int):
        rep.warn('top-level "version" should be an integer (2)')
    if "appState" not in data:
        rep.warn('no "appState"; add {"viewBackgroundColor": "#ffffff"}')
    elements = data.get("elements")
    if not isinstance(elements, list):
        rep.error('"elements" must be a list')
        return
    live = [e for e in elements if isinstance(e, dict) and not e.get("isDeleted")]
    ids: dict[str, int] = {}
    by_id: dict[str, dict] = {}
    for i, el in enumerate(live):
        eid = el.get("id")
        if not isinstance(eid, str) or not eid:
            rep.error(f"element #{i} has no string id")
            continue
        if eid in ids:
            rep.error(f"duplicate id '{eid}'")
        ids[eid] = i
        by_id[eid] = el
        if not el.get("type"):
            rep.error(f"element '{eid}' has no type")
        for k in ("x", "y"):
            if not isinstance(el.get(k), (int, float)):
                rep.error(f"element '{eid}' needs numeric {k}")
        if "label" in el:
            rep.error(f"element '{eid}' uses a 'label' property, which Excalidraw ignores; use a bound text element")

    app = data.get("appState") if isinstance(data.get("appState"), dict) else {}
    bg = app.get("viewBackgroundColor", "#ffffff") if isinstance(app, dict) else "#ffffff"
    if live and live[0].get("type") == "rectangle" and (live[0].get("width", 0) or 0) >= 2000 \
            and (live[0].get("height", 0) or 0) >= 2000 and _rgb(live[0].get("backgroundColor", "")):
        bg = live[0]["backgroundColor"]

    for eid, el in by_id.items():
        etype = el.get("type")
        idx = ids[eid]
        if etype == "text":
            text = el.get("text")
            if not isinstance(text, str) or not text.strip():
                rep.error(f"text '{eid}' is empty")
                text = ""
            if el.get("originalText") not in (None, text):
                rep.warn(f"text '{eid}': originalText differs from text")
            if "originalText" not in el:
                rep.warn(f"text '{eid}': set originalText to the same string")
            size = el.get("fontSize")
            if isinstance(size, (int, float)) and size < 14:
                rep.warn(f"text '{eid}': fontSize {size} is below 14")
            if EMOJI_RX.search(text):
                rep.warn(f"text '{eid}': emoji do not render in the hand-drawn font")
            ratio = contrast(el.get("strokeColor", "#1e1e1e"), bg)
            if ratio is not None and ratio < 4.5:
                rep.warn(f"text '{eid}': contrast {ratio:.1f}:1 against background {bg} is below 4.5:1")
            cid = el.get("containerId")
            if cid:
                cont = by_id.get(cid)
                if cont is None:
                    rep.error(f"text '{eid}': containerId '{cid}' does not exist")
                else:
                    listed = {b.get("id") for b in cont.get("boundElements") or [] if isinstance(b, dict)}
                    if eid not in listed:
                        rep.error(f"text '{eid}': container '{cid}' does not list it in boundElements")
                    if idx != ids[cid] + 1:
                        rep.warn(f"text '{eid}': place it immediately after its container '{cid}'")
        for b in el.get("boundElements") or []:
            if not isinstance(b, dict):
                rep.error(f"element '{eid}': boundElements entries must be objects")
                continue
            target = by_id.get(b.get("id"))
            if target is None:
                rep.error(f"element '{eid}': boundElements references missing '{b.get('id')}'")
            elif b.get("type") == "text" and target.get("containerId") != eid:
                rep.error(f"element '{eid}': bound text '{b.get('id')}' does not point back with containerId")
        if etype in SHAPES:
            bound_text = [b for b in el.get("boundElements") or [] if isinstance(b, dict) and b.get("type") == "text"]
            if bound_text and ((el.get("width") or 0) < 120 or (el.get("height") or 0) < 60):
                rep.warn(f"shape '{eid}': labelled shapes should be at least 120x60")
            if not isinstance(el.get("width"), (int, float)) or not isinstance(el.get("height"), (int, float)):
                rep.error(f"shape '{eid}' needs numeric width and height")
        if etype in ("arrow", "line"):
            pts = el.get("points")
            if not isinstance(pts, list) or len(pts) < 2:
                rep.error(f"{etype} '{eid}' needs at least two points")
            elif pts[0] != [0, 0] and pts[0] != [0.0, 0.0]:
                rep.warn(f"{etype} '{eid}': first point should be [0, 0]")
            for side in ("startBinding", "endBinding"):
                bnd = el.get(side)
                if not bnd:
                    continue
                tid = bnd.get("elementId") if isinstance(bnd, dict) else None
                tgt = by_id.get(tid)
                if tgt is None:
                    rep.error(f"arrow '{eid}': {side} points to missing '{tid}'")
                    continue
                if tgt.get("type") == "text":
                    rep.error(f"arrow '{eid}': {side} binds to text '{tid}'; bind to its container shape")
                elif tgt.get("type") not in BINDABLE:
                    rep.warn(f"arrow '{eid}': {side} binds to a '{tgt.get('type')}' element")
                listed = {b.get("id") for b in tgt.get("boundElements") or [] if isinstance(b, dict)}
                if eid not in listed:
                    rep.warn(f"arrow '{eid}': add it to boundElements of '{tid}' so it follows the shape")

    # summary
    def label_of(eid: str) -> str:
        el = by_id.get(eid, {})
        for b in el.get("boundElements") or []:
            if isinstance(b, dict) and b.get("type") == "text" and b.get("id") in by_id:
                return short(by_id[b["id"]].get("text", ""))
        if el.get("type") == "text":
            return short(el.get("text", ""))
        if el.get("type") == "frame":
            return short(el.get("name") or "(frame)")
        return f"({el.get('type', '?')} {eid})"

    shapes = [e for e in live if e.get("type") in SHAPES | {"frame", "image"}]
    arrows = [e for e in live if e.get("type") in ("arrow", "line")]
    loose = [e for e in live if e.get("type") == "text" and not e.get("containerId")]
    rep.summary.append(f"{len(live)} elements: {len(shapes)} shapes, {len(arrows)} connectors, {len(loose)} standalone texts")
    for e in loose:
        rep.summary.append(f"  text: {short(e.get('text', ''))}")
    for e in shapes:
        rep.summary.append(f"  node: {label_of(e['id'])}")
    for e in arrows:
        s = (e.get("startBinding") or {}).get("elementId")
        t = (e.get("endBinding") or {}).get("elementId")
        lab = ""
        for b in e.get("boundElements") or []:
            if isinstance(b, dict) and b.get("type") == "text" and b.get("id") in by_id:
                lab = f" [{short(by_id[b['id']].get('text', ''), 30)}]"
        rep.summary.append(f"  edge: {label_of(s) if s else '(free)'} -> {label_of(t) if t else '(free)'}{lab}")


# ------------------------------------------------------------------ drawio
def decode_diagram(diagram: ET.Element) -> ET.Element | None:
    model = diagram.find("mxGraphModel")
    if model is not None:
        return model
    raw = (diagram.text or "").strip()
    if not raw:
        return None
    data = zlib.decompress(base64.b64decode(raw), -15)
    xml = urllib.parse.unquote(data.decode("utf-8"))
    return ET.fromstring(xml)


def strip_html(value: str) -> str:
    return short(re.sub(r"<[^>]+>", " ", value or "").replace("&nbsp;", " "))


def check_drawio(text: str, rep: Report) -> None:
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        rep.error(f"XML does not parse: {exc}")
        return
    if root.tag == "mxGraphModel":
        pages = [("page", root)]
    elif root.tag == "mxfile":
        pages = []
        for i, d in enumerate(root.findall("diagram")):
            name = d.get("name") or f"page-{i + 1}"
            try:
                model = decode_diagram(d)
            except Exception as exc:  # noqa: BLE001 - report any decode failure
                rep.error(f"{name}: compressed page could not be decoded ({exc.__class__.__name__})")
                continue
            if model is None:
                rep.error(f"{name}: empty diagram")
                continue
            pages.append((name, model))
    else:
        rep.error(f"root element must be <mxfile> or <mxGraphModel>, got <{root.tag}>")
        return
    if not pages:
        rep.error("no pages found")
    for name, model in pages:
        bgv = model.get("background")
        if bgv and bgv.lower() not in ("none", "transparent"):
            rep.warn(f"{name}: background '{bgv}' set; leave it unset so the diagram adapts to light and dark themes")
        rootcell = model.find("root")
        if rootcell is None:
            rep.error(f"{name}: no <root>")
            continue
        cells = rootcell.findall("mxCell")
        ids: dict[str, ET.Element] = {}
        order: dict[str, int] = {}
        for i, c in enumerate(cells):
            cid = c.get("id")
            if not cid:
                rep.error(f"{name}: cell #{i} has no id")
                continue
            if cid in ids:
                rep.error(f"{name}: duplicate cell id '{cid}'")
            ids[cid] = c
            order[cid] = i
        if "0" not in ids or "1" not in ids or ids.get("1", ET.Element("x")).get("parent") != "0":
            rep.warn(f"{name}: expected root cells id=0 and id=1 (parent 0)")
        vertices = [c for c in cells if c.get("vertex") == "1"]
        edges = [c for c in cells if c.get("edge") == "1"]
        for c in cells:
            cid = c.get("id")
            parent = c.get("parent")
            if cid not in ("0",) and parent is not None and parent not in ids:
                rep.error(f"{name}: cell '{cid}' has missing parent '{parent}'")
        edge_ids = {e.get("id") for e in edges}
        for v in vertices:
            geo = v.find("mxGeometry")
            is_edge_label = v.get("parent") in edge_ids or "edgeLabel" in (v.get("style") or "") \
                or (geo is not None and geo.get("relative") == "1")
            if is_edge_label:
                continue
            if geo is None or geo.get("width") is None or geo.get("height") is None:
                rep.error(f"{name}: vertex '{v.get('id')}' needs <mxGeometry> with width and height")
        for e in edges:
            geo = e.find("mxGeometry")
            pts = {p.get("as") for p in geo.findall("mxPoint")} if geo is not None else set()
            for end in ("source", "target"):
                ref = e.get(end)
                if ref is not None and ref not in ids:
                    rep.error(f"{name}: edge '{e.get('id')}' {end} '{ref}' does not exist")
                if ref is None and f"{end}Point" not in pts:
                    rep.error(f"{name}: edge '{e.get('id')}' has no {end} and no {end}Point")
                if ref is not None and "text;" in (ids.get(ref, ET.Element("x")).get("style") or "") and f"{end}Point" not in pts:
                    rep.warn(f"{name}: edge '{e.get('id')}' attaches to text cell '{ref}'; give it an explicit {end}Point")
        boxes = [v for v in vertices if "text;" not in (v.get("style") or "") and "edgeLabel" not in (v.get("style") or "")
                 and v.get("parent") not in edge_ids and v.get("id") in order]
        late = [e for e in edges if any(order[e.get("id")] > order[v.get("id")] for v in boxes)]
        if late:
            rep.warn(f"{name}: {len(late)} edge(s) come after boxes in the XML; move edges right after the title so they render behind")
        for v in vertices:
            parent = ids.get(v.get("parent") or "")
            if parent is None or parent.get("vertex") != "1":
                continue
            pg, cg = parent.find("mxGeometry"), v.find("mxGeometry")
            if pg is None or cg is None:
                continue
            try:
                px_w, px_h = float(pg.get("width")), float(pg.get("height"))
                cx, cy = float(cg.get("x", 0)), float(cg.get("y", 0))
                cw, ch = float(cg.get("width")), float(cg.get("height"))
            except (TypeError, ValueError):
                continue
            header = re.search(r"startSize=(\d+)", parent.get("style") or "")
            top = max(30.0, float(header.group(1)) + 10) if header else 30.0
            if cx < 30 or cy < top or cx + cw > px_w - 30 or cy + ch > px_h - 30:
                rep.warn(f"{name}: '{v.get('id')}' sits closer than 30px to the border of container '{parent.get('id')}'")
        rep.summary.append(f"[{name}] {len(vertices)} shapes, {len(edges)} connectors")
        containers = {c.get("id") for c in vertices if any(v.get("parent") == c.get("id") for v in vertices)}
        for v in vertices:
            if v.get("parent") in edge_ids:
                continue
            tag = " (container)" if v.get("id") in containers else ""
            inside = ""
            par = ids.get(v.get("parent") or "")
            if par is not None and par.get("vertex") == "1":
                inside = f" in {strip_html(par.get('value') or par.get('id'))}"
            rep.summary.append(f"  node: {strip_html(v.get('value') or '') or '(' + str(v.get('id')) + ')'}{tag}{inside}")
        for e in edges:
            s = ids.get(e.get("source") or "")
            t = ids.get(e.get("target") or "")
            sl = strip_html(s.get("value") or s.get("id")) if s is not None else "(point)"
            tl = strip_html(t.get("value") or t.get("id")) if t is not None else "(point)"
            lab = strip_html(e.get("value") or "")
            if not lab:
                child = next((v for v in vertices if v.get("parent") == e.get("id") and v.get("value")), None)
                lab = strip_html(child.get("value")) if child is not None else ""
            rep.summary.append(f"  edge: {sl} -> {tl}" + (f" [{lab}]" if lab else ""))


# ------------------------------------------------------------------ json canvas
NODE_TYPES = {"text": ["text"], "file": ["file"], "link": ["url"], "group": []}
SIDES = {"top", "right", "bottom", "left"}
ENDS = {"none", "arrow"}
BG_STYLES = {"cover", "ratio", "repeat"}


def valid_color(c: object) -> bool:
    return isinstance(c, str) and (c in {"1", "2", "3", "4", "5", "6"} or re.fullmatch(r"#[0-9a-fA-F]{6}", c) is not None)


def check_canvas(data: object, rep: Report) -> None:
    if not isinstance(data, dict):
        rep.error("top level must be a JSON object")
        return
    nodes = data.get("nodes", [])
    edges = data.get("edges", [])
    if not isinstance(nodes, list) or not isinstance(edges, list):
        rep.error('"nodes" and "edges" must be lists')
        return
    seen: set[str] = set()
    by_id: dict[str, dict] = {}
    index: dict[str, int] = {}
    for i, n in enumerate(nodes):
        if not isinstance(n, dict):
            rep.error(f"node #{i} is not an object")
            continue
        nid = n.get("id")
        if not isinstance(nid, str) or not nid:
            rep.error(f"node #{i} has no string id")
            continue
        if nid in seen:
            rep.error(f"duplicate id '{nid}'")
        seen.add(nid)
        by_id[nid] = n
        index[nid] = i
        ntype = n.get("type")
        if ntype not in NODE_TYPES:
            rep.error(f"node '{nid}': type must be text, file, link or group (got {ntype!r})")
            continue
        for k in ("x", "y", "width", "height"):
            v = n.get(k)
            if not isinstance(v, int) or isinstance(v, bool):
                rep.error(f"node '{nid}': {k} must be an integer")
        for k in NODE_TYPES[ntype]:
            if not isinstance(n.get(k), str) or not n.get(k):
                rep.error(f"node '{nid}': {ntype} node needs '{k}'")
        if "color" in n and not valid_color(n["color"]):
            rep.error(f"node '{nid}': color must be \"1\"-\"6\" or #RRGGBB")
        if ntype == "group" and "backgroundStyle" in n and n["backgroundStyle"] not in BG_STYLES:
            rep.error(f"node '{nid}': backgroundStyle must be cover, ratio or repeat")
        if ntype == "file" and "subpath" in n and not str(n["subpath"]).startswith("#"):
            rep.error(f"node '{nid}': subpath must start with '#'")
    for i, e in enumerate(edges):
        if not isinstance(e, dict):
            rep.error(f"edge #{i} is not an object")
            continue
        eid = e.get("id")
        if not isinstance(eid, str) or not eid:
            rep.error(f"edge #{i} has no string id")
        elif eid in seen:
            rep.error(f"duplicate id '{eid}'")
        else:
            seen.add(eid)
        for k in ("fromNode", "toNode"):
            if e.get(k) not in by_id:
                rep.error(f"edge '{eid}': {k} '{e.get(k)}' does not exist")
        for k in ("fromSide", "toSide"):
            if k in e and e[k] not in SIDES:
                rep.error(f"edge '{eid}': {k} must be top, right, bottom or left")
        for k in ("fromEnd", "toEnd"):
            if k in e and e[k] not in ENDS:
                rep.error(f"edge '{eid}': {k} must be none or arrow")
        if "color" in e and not valid_color(e["color"]):
            rep.error(f"edge '{eid}': color must be \"1\"-\"6\" or #RRGGBB")

    def inside(n: dict, g: dict) -> bool:
        try:
            return (n["x"] >= g["x"] and n["y"] >= g["y"] and n["x"] + n["width"] <= g["x"] + g["width"]
                    and n["y"] + n["height"] <= g["y"] + g["height"])
        except (KeyError, TypeError):
            return False

    groups = [n for n in by_id.values() if n.get("type") == "group"]
    members: dict[str, list[str]] = {g["id"]: [] for g in groups}
    for n in by_id.values():
        if n is None or n.get("type") == "group":
            continue
        for g in groups:
            if inside(n, g):
                members[g["id"]].append(n["id"])
                if index[n["id"]] < index[g["id"]]:
                    rep.warn(f"node '{n['id']}' comes before its group '{g['id']}'; put the group first so it renders behind")

    def label(nid: str) -> str:
        n = by_id.get(nid) or {}
        t = n.get("type")
        if t == "text":
            first = next((ln for ln in str(n.get("text", "")).splitlines() if ln.strip()), "")
            return short(first.lstrip("#").strip() or "(empty text)")
        if t == "file":
            return short(f"file {n.get('file')}{n.get('subpath', '')}")
        if t == "link":
            return short(f"link {n.get('url')}")
        if t == "group":
            return short(f"group {n.get('label') or nid}")
        return nid

    rep.summary.append(f"{len(by_id)} nodes ({len(groups)} groups), {len(edges)} edges")
    for g in groups:
        inner = ", ".join(label(m) for m in members[g["id"]]) or "empty"
        rep.summary.append(f"  {label(g['id'])}: {inner}")
    grouped = {m for ms in members.values() for m in ms}
    for nid, n in by_id.items():
        if n.get("type") != "group" and nid not in grouped:
            rep.summary.append(f"  node: {label(nid)}")
    for e in edges:
        if isinstance(e, dict):
            lab = f" [{short(e['label'], 30)}]" if e.get("label") else ""
            rep.summary.append(f"  edge: {label(e.get('fromNode'))} -> {label(e.get('toNode'))}{lab}")


# ------------------------------------------------------------------ main
def check_file(path: Path) -> Report:
    fmt = detect(path)
    rep = Report(str(path), fmt or "unknown")
    if fmt is None:
        rep.error("unknown extension; expected .excalidraw, .drawio or .canvas")
        return rep
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        rep.error(f"cannot read file: {exc}")
        return rep
    if fmt == "drawio":
        check_drawio(text, rep)
        return rep
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        rep.error(f"invalid JSON: {exc}")
        return rep
    (check_excalidraw if fmt == "excalidraw" else check_canvas)(data, rep)
    return rep


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+")
    parser.add_argument("--summary", action="store_true", help="print a text digest of each file")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    reports = []
    for f in args.files:
        p = Path(f)
        if not p.is_file():
            print(f"canvas-check: no such file: {f}", file=sys.stderr)
            return 2
        reports.append(check_file(p))
    failed = any(r.errors or (args.strict and r.warnings) for r in reports)
    if args.json:
        print(json.dumps([asdict(r) for r in reports], indent=2, ensure_ascii=False))
        return 1 if failed else 0
    for r in reports:
        status = "FAIL" if r.errors or (args.strict and r.warnings) else "OK"
        print(f"{status} {r.path} ({r.fmt}): {len(r.errors)} error(s), {len(r.warnings)} warning(s)")
        for e in r.errors:
            print(f"  error: {e}")
        for w in r.warnings:
            print(f"  warn: {w}")
        if args.summary:
            for line in r.summary:
                print(f"  {line}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
