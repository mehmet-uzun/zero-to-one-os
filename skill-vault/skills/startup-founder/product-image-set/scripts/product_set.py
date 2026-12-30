#!/usr/bin/env python3
"""product_set.py - manifest, checks and offline preview gallery for a product image set.

Subcommands:
  init     create image-manifest.json in a run directory (reference hashes, rights, slot plan)
  add      record one generated slot output (file hash, size, prompt file and hash, backend, cost)
  check    validate rights, references, outputs, the fidelity lock in every prompt and
           claim-risk tokens that are not backed by facts.json
  gallery  write ecommerce-gallery.html (local files and system fonts only)

Every stored path is relative to the run directory; files outside it are rejected.
Manifest writes are atomic (temp file + rename). Unknown values are stored as null.
Only the standard library is required; Pillow (optional) adds pixel dimensions.

Exit codes: 0 = pass, 1 = fail, 2 = usage error.

Examples:
  python3 product_set.py init --run-dir runs/acme --product "Acme bottle" \\
      --reference runs/acme/ref/bottle.jpg --rights owner --facts runs/acme/facts.json
  python3 product_set.py add --run-dir runs/acme --slot main --file runs/acme/acme-bottle-main.png \\
      --prompt-file runs/acme/prompts/main.txt --summary "Packshot on off-white" --backend local --cost 0
  python3 product_set.py check --run-dir runs/acme
  python3 product_set.py gallery --run-dir runs/acme
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

MANIFEST = "image-manifest.json"
GALLERY = "ecommerce-gallery.html"
WORKFLOW = "product-image-set"

FIDELITY_LOCK = (
    "Preserve the exact product identity from the reference image: shape, silhouette, color, "
    "material, logo/label placement, visible construction details, and proportions. Do not "
    "redesign the product. Do not add, remove, or relocate product features."
)

SLOT_DEFAULTS = {
    "main": ("marketplace packshot", "1:1"),
    "feature": ("single feature highlight", "4:5"),
    "lifestyle": ("usage context", "4:5"),
}
RIGHTS_OK = ("owner", "licensed", "permission")
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}

# Claim-risk tokens: anything here must be backed by a verified fact.
CLAIM_PATTERNS = [
    re.compile(r"\b\d+(?:[.,]\d+)?\s?(?:mah|wh|kwh|w|v|mm|cm|m|km|kg|g|mg|ml|l|oz|lb|lbs|gb|tb|"
               r"hours?|hrs?|h|min|minutes|days?|years?|inch|inches|in|psi|db|rpm|°c|°f)\b", re.I),
    re.compile(r"\b\d+(?:[.,]\d+)?\s?%"),
    re.compile(r"\bip[x\d]\d\b", re.I),
    re.compile(r"\b(?:certified|certification|approved|compliant|accredited|patented|patent|"
               r"award[- ]?winning|award|best[- ]?selling|#1|number one|guaranteed|warranty|"
               r"clinically|clinical|dermatologist|hypoallergenic|medical[- ]grade|"
               r"organic|bpa[- ]free|non[- ]toxic|eco[- ]friendly|biodegradable|recyclable|vegan|"
               r"waterproof|water[- ]resistant|shockproof|fireproof|unbreakable|antibacterial|"
               r"proven|tested|lab[- ]tested)\b", re.I),
]
NEGATIVE_LINE = re.compile(r"^\s*(constraints|avoid|negative)\s*:", re.I)


class Fail(Exception):
    pass


# ---------- helpers ----------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    normalized = " ".join(text.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def image_size(path: Path) -> Tuple[Optional[int], Optional[int]]:
    try:
        from PIL import Image  # optional
    except ImportError:
        return None, None
    try:
        with Image.open(path) as im:
            return im.width, im.height
    except Exception:
        return None, None


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "product"


def rel_to_run(run_dir: Path, path_arg: str) -> str:
    """Return the path relative to run_dir; reject anything outside it."""
    p = Path(path_arg)
    if not p.is_absolute():
        p = Path.cwd() / p
    p = p.resolve()
    try:
        rel = p.relative_to(run_dir.resolve())
    except ValueError:
        raise Fail(f"path is outside the run directory: {path_arg}")
    return rel.as_posix()


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def load_manifest(run_dir: Path) -> Dict:
    path = run_dir / MANIFEST
    if not path.is_file():
        raise Fail(f"no {MANIFEST} in {run_dir}; run init first")
    return json.loads(path.read_text(encoding="utf-8"))


def save_manifest(run_dir: Path, data: Dict) -> None:
    atomic_write(run_dir / MANIFEST, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def contains_lock(text: str) -> bool:
    norm = lambda s: " ".join(s.split()).lower()  # noqa: E731
    return norm(FIDELITY_LOCK) in norm(text)


def load_facts(path: Optional[Path]) -> List[str]:
    if path is None or not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not all(isinstance(x, str) for x in data):
        raise Fail(f"facts file must be a JSON list of strings: {path}")
    return data


def claim_risks(prompt: str, facts: List[str]) -> List[str]:
    """Claim-like tokens in non-negative lines that no verified fact mentions."""
    facts_lower = " ".join(facts).lower()
    found: List[str] = []
    for line in prompt.splitlines():
        if NEGATIVE_LINE.match(line):
            continue
        if line.strip().startswith("Preserve the exact product identity"):
            continue
        for pat in CLAIM_PATTERNS:
            for m in pat.finditer(line):
                token = m.group(0).strip()
                if token.lower() not in facts_lower and token not in found:
                    found.append(token)
    return found


# ---------- commands ----------

def cmd_init(args) -> int:
    run_dir = Path(args.run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    if (run_dir / MANIFEST).exists():
        raise Fail(f"{MANIFEST} already exists in {run_dir}; use add, or start a new run directory")
    refs = []
    for ref in args.reference:
        rel = rel_to_run(run_dir, ref)
        path = run_dir / rel
        if not path.is_file():
            raise Fail(f"reference image not found: {ref}")
        if path.suffix.lower() not in IMAGE_EXT:
            raise Fail(f"reference must be PNG, JPEG or WebP: {ref}")
        w, h = image_size(path)
        refs.append({"path": rel, "sha256": sha256_file(path), "width": w, "height": h})
    slots = []
    for slot_id in [s.strip() for s in args.slots.split(",") if s.strip()]:
        if slot_id not in SLOT_DEFAULTS:
            raise Fail(f"unknown slot '{slot_id}'; use main, feature, lifestyle")
        role, aspect = SLOT_DEFAULTS[slot_id]
        slots.append({
            "id": slot_id, "role": role, "aspect": args.aspect or aspect, "status": "planned",
            "output": None, "sha256": None, "width": None, "height": None,
            "prompt_file": None, "prompt_sha256": None, "prompt_summary": None,
            "backend": None, "model": None, "cost": None, "currency": None, "history": [],
        })
    facts_rel = rel_to_run(run_dir, args.facts) if args.facts else None
    data = {
        "workflow": WORKFLOW,
        "schema_version": 1,
        "mode": "reference-product",
        "product": {"name": args.product, "slug": slugify(args.product)},
        "rights": {"basis": args.rights, "confirmed": args.rights in RIGHTS_OK},
        "references": refs,
        "facts_file": facts_rel,
        "fidelity_lock": FIDELITY_LOCK,
        "prompt_version": args.prompt_version,
        "slots": slots,
        "notes": [
            "Preserve product identity, color, material, construction and proportions.",
            "Marketplace rules, text overlays and claim/legal review remain human review steps.",
        ],
    }
    save_manifest(run_dir, data)
    print(f"OK wrote {run_dir / MANIFEST} ({len(refs)} reference(s), {len(slots)} slot(s))")
    if not data["rights"]["confirmed"]:
        print("WARN rights unconfirmed: check will fail until rights are confirmed")
    return 0


def cmd_add(args) -> int:
    run_dir = Path(args.run_dir)
    data = load_manifest(run_dir)
    slot = next((s for s in data["slots"] if s["id"] == args.slot), None)
    if slot is None:
        raise Fail(f"slot '{args.slot}' is not in the manifest")
    out_rel = rel_to_run(run_dir, args.file)
    out_path = run_dir / out_rel
    if not out_path.is_file():
        raise Fail(f"output file not found: {args.file}")
    prompt_rel = rel_to_run(run_dir, args.prompt_file)
    prompt_path = run_dir / prompt_rel
    if not prompt_path.is_file():
        raise Fail(f"prompt file not found: {args.prompt_file}")
    if slot.get("output"):
        previous = {k: slot.get(k) for k in ("output", "sha256", "prompt_file", "prompt_sha256",
                                              "backend", "model", "cost", "currency")}
        slot.setdefault("history", []).append(previous)
    w, h = image_size(out_path)
    slot.update({
        "status": "generated",
        "output": out_rel,
        "sha256": sha256_file(out_path),
        "width": w,
        "height": h,
        "prompt_file": prompt_rel,
        "prompt_sha256": sha256_text(prompt_path.read_text(encoding="utf-8")),
        "prompt_summary": args.summary,
        "backend": args.backend,
        "model": args.model,
        "cost": args.cost,
        "currency": args.currency if args.cost is not None else None,
    })
    save_manifest(run_dir, data)
    print(f"OK recorded slot {args.slot}: {out_rel}")
    return 0


def run_checks(run_dir: Path, data: Dict, allow_missing: bool) -> Tuple[List[str], List[str]]:
    fails: List[str] = []
    warns: List[str] = []
    if data.get("workflow") != WORKFLOW:
        fails.append(f"manifest workflow is not {WORKFLOW}")
    if not data.get("rights", {}).get("confirmed"):
        fails.append("rights not confirmed (owner, licensed or permission required)")
    refs = data.get("references") or []
    if not refs:
        fails.append("no reference image recorded")
    ref_hashes = set()
    for ref in refs:
        path = run_dir / ref["path"]
        if not path.is_file():
            fails.append(f"reference missing: {ref['path']}")
            continue
        digest = sha256_file(path)
        ref_hashes.add(digest)
        if digest != ref.get("sha256"):
            fails.append(f"reference changed since init: {ref['path']}")
    facts_path = run_dir / data["facts_file"] if data.get("facts_file") else None
    if facts_path is not None and not facts_path.is_file():
        fails.append(f"facts file missing: {data['facts_file']}")
        facts_path = None
    facts = load_facts(facts_path)
    for slot in data.get("slots", []):
        sid = slot["id"]
        if not slot.get("output"):
            (warns if allow_missing else fails).append(f"slot {sid}: no output recorded")
            continue
        out = run_dir / slot["output"]
        if not out.is_file():
            fails.append(f"slot {sid}: output missing: {slot['output']}")
        else:
            digest = sha256_file(out)
            if digest != slot.get("sha256"):
                fails.append(f"slot {sid}: output changed since add: {slot['output']}")
            if digest in ref_hashes:
                warns.append(f"slot {sid}: output is byte-identical to the reference")
        if not slot.get("prompt_file"):
            fails.append(f"slot {sid}: no prompt file recorded")
            continue
        pf = run_dir / slot["prompt_file"]
        if not pf.is_file():
            fails.append(f"slot {sid}: prompt file missing: {slot['prompt_file']}")
            continue
        text = pf.read_text(encoding="utf-8")
        if not contains_lock(text):
            fails.append(f"slot {sid}: fidelity lock missing from {slot['prompt_file']}")
        if sha256_text(text) != slot.get("prompt_sha256"):
            warns.append(f"slot {sid}: prompt file edited after the output was recorded")
        for token in claim_risks(text, facts):
            warns.append(f"slot {sid}: claim-risk '{token}' not backed by facts file")
    return fails, warns


def cmd_check(args) -> int:
    run_dir = Path(args.run_dir)
    data = load_manifest(run_dir)
    fails, warns = run_checks(run_dir, data, args.allow_missing)
    if args.strict and warns:
        fails.append("strict mode: warnings present")
    for w in warns:
        print(f"WARN {w}")
    for f in fails:
        print(f"FAIL {f}")
    status = "FAIL" if fails else "PASS"
    print(f"{status} {len(fails)} fail, {len(warns)} warn")
    return 1 if fails else 0


GALLERY_CSS = """
:root{--bg:#f6f8fb;--ink:#17191c;--muted:#5d6672;--line:#d7dee8;--panel:#fff;--accent:#0f766e}
@media (prefers-color-scheme:dark){:root{--bg:#121417;--ink:#eef1f4;--muted:#a3acb7;--line:#2c323a;--panel:#1a1e23;--accent:#5eead4}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;padding:24px}
main{max-width:1180px;margin:0 auto}h1{font-size:28px;margin:0 0 4px}
.eyebrow{font:12px ui-monospace,Menlo,Consolas,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;margin-top:20px}
figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:8px;overflow:hidden}
figure img{display:block;width:100%;height:280px;object-fit:contain;background:#fff}
.empty{height:280px;display:grid;place-items:center;color:var(--muted)}
figcaption{padding:12px 14px;font-size:14px;line-height:1.45}figcaption b{display:block;font-size:16px}
.muted{color:var(--muted)}ul{color:var(--muted);line-height:1.6}code{font-family:ui-monospace,Menlo,monospace}
"""


def cmd_gallery(args) -> int:
    run_dir = Path(args.run_dir)
    data = load_manifest(run_dir)
    e = lambda s: html.escape("" if s is None else str(s), quote=True)  # noqa: E731
    cards = []
    for ref in data.get("references", []):
        cards.append(
            f'<figure><img src="{e(ref["path"])}" alt="Product reference photo">'
            f'<figcaption><b>Reference</b><span class="muted">identity source</span></figcaption></figure>')
    for slot in data.get("slots", []):
        if slot.get("output"):
            media = f'<img src="{e(slot["output"])}" alt="{e(slot["id"])} image">'
        else:
            media = '<div class="empty">not generated</div>'
        cards.append(
            f"<figure>{media}<figcaption><b>{e(slot['id'])}</b>{e(slot['role'])} · {e(slot['aspect'])}"
            f"<br><span class=\"muted\">{e(slot.get('prompt_summary') or '')}</span></figcaption></figure>")
    notes = "".join(f"<li>{e(n)}</li>" for n in data.get("notes", []))
    page = (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        f"<title>{e(data['product']['name'])} image set</title><style>{GALLERY_CSS}</style></head><body><main>"
        f"<p class=\"eyebrow\">Reference product set</p><h1>{e(data['product']['name'])}</h1>"
        f"<div class=\"grid\">{''.join(cards)}</div>"
        f"<h2>Fidelity notes</h2><ul><li>{e(data['fidelity_lock'])}</li>{notes}</ul>"
        f"<p class=\"muted\">Manifest: <a href=\"{MANIFEST}\"><code>{MANIFEST}</code></a></p>"
        "</main></body></html>\n")
    atomic_write(run_dir / GALLERY, page)
    print(f"OK wrote {run_dir / GALLERY}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="create the manifest")
    s.add_argument("--run-dir", required=True)
    s.add_argument("--product", required=True, help="product name or short label")
    s.add_argument("--reference", action="append", required=True, help="reference photo inside the run dir")
    s.add_argument("--rights", required=True, choices=list(RIGHTS_OK) + ["unconfirmed"])
    s.add_argument("--facts", help="JSON list of verified product facts, inside the run dir")
    s.add_argument("--slots", default="main,feature,lifestyle")
    s.add_argument("--aspect", help="one aspect for every slot, e.g. 1:1")
    s.add_argument("--prompt-version", default="v1")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("add", help="record one slot output")
    s.add_argument("--run-dir", required=True)
    s.add_argument("--slot", required=True)
    s.add_argument("--file", required=True)
    s.add_argument("--prompt-file", required=True)
    s.add_argument("--summary", help="short redacted prompt summary")
    s.add_argument("--backend")
    s.add_argument("--model")
    s.add_argument("--cost", type=float)
    s.add_argument("--currency", default="USD")
    s.set_defaults(func=cmd_add)

    s = sub.add_parser("check", help="validate the run")
    s.add_argument("--run-dir", required=True)
    s.add_argument("--allow-missing", action="store_true", help="planned slots without output only warn")
    s.add_argument("--strict", action="store_true", help="warnings also fail")
    s.set_defaults(func=cmd_check)

    s = sub.add_parser("gallery", help="write the offline preview gallery")
    s.add_argument("--run-dir", required=True)
    s.set_defaults(func=cmd_gallery)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except Fail as exc:
        print(f"FAIL {exc}")
        return 1
    except json.JSONDecodeError as exc:
        print(f"FAIL invalid JSON: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
