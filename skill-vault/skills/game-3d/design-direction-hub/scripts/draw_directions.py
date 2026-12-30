#!/usr/bin/env python3
"""Deal art directions from the hub's direction library (python3 standard library only).

A model asked to invent a look returns the category default. This script deals instead: it filters the
library by what the brief and its real assets allow, then picks at random with a seeded generator, so the
same input always gives the same deal and a different seed gives a different one.

Page directions (default):
  draw_directions.py --sector <sector> --brief "one line" [--sections a,b] [--tone T] [--have x,y]
                     [--keep palette,type] [--avoid id,id] [--options 3] [--seed N]
      deals 2-5 distinct directions (default 3) to choose from; writes nothing
  draw_directions.py <same arguments> --direction <id>
      deals the full sheet for the chosen direction: hero, type system, palette, motion, sections

App screens (dashboards, admin, settings, inboxes):
  draw_directions.py --app --kind <kind> --brief "one line" [--theme light|dark] [--screens a,b]
                     [--options 3] [--style <id>] [--seed N]

Other:
  --list sectors|tones|roles|have|directions|kinds|styles|screens
  --json                print JSON instead of the markdown brief
  --out DIR             also write draw-<mode>.json and draw-<mode>.md into DIR
  --history FILE        JSON list of earlier deals; recent ids are dealt last (read only)
  --record              with --history and a full sheet: prepend this deal to FILE (24 entries kept)
  --library DIR         library folder (default: ../assets next to this script)

Without --seed the seed is derived from the normalized input, so a rerun reproduces the deal.
Exit codes: 0 ok, 2 bad input (message on stderr).
"""
import argparse
import hashlib
import json
import math
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_LIBRARY = HERE.parent / "assets"
SCRIPT_NAME = "draw_directions.py"

SECTORS = ["saas", "dev-tool", "ai-product", "consumer-app", "finance", "agency", "studio-portfolio",
           "personal-portfolio", "ecommerce", "physical-product", "fashion", "hospitality", "restaurant",
           "real-estate", "architecture", "event", "health", "education", "nonprofit", "culture", "music", "other"]
TONES = ["quiet", "bold", "warm", "technical", "playful", "luxury", "editorial"]
HAVE = ["photography", "product-photo", "product-ui", "illustration", "video"]
KEEP = ["palette", "type"]
THEMES = ["light", "dark"]
DEFAULT_SECTIONS = {
    "saas": ["showcase", "features", "how-it-works", "testimonial", "pricing", "faq", "cta", "footer"],
    "dev-tool": ["showcase", "features", "how-it-works", "pricing", "faq", "cta", "footer"],
    "ai-product": ["showcase", "features", "how-it-works", "testimonial", "pricing", "cta", "footer"],
    "consumer-app": ["showcase", "features", "testimonial", "cta", "footer"],
    "finance": ["showcase", "features", "stats", "testimonial", "faq", "cta", "footer"],
    "agency": ["intro", "work", "services", "about", "cta", "footer"],
    "studio-portfolio": ["work", "intro", "services", "about", "cta", "footer"],
    "personal-portfolio": ["work", "about", "cta", "footer"],
    "ecommerce": ["gallery", "features", "intro", "testimonial", "cta", "footer"],
    "physical-product": ["showcase", "features", "gallery", "intro", "pricing", "cta", "footer"],
    "fashion": ["gallery", "intro", "work", "cta", "footer"],
    "hospitality": ["intro", "gallery", "features", "list", "contact", "footer"],
    "restaurant": ["intro", "list", "gallery", "contact", "footer"],
    "real-estate": ["intro", "gallery", "features", "stats", "contact", "footer"],
    "architecture": ["work", "intro", "about", "contact", "footer"],
    "event": ["intro", "list", "features", "pricing", "faq", "cta", "footer"],
    "health": ["intro", "features", "how-it-works", "testimonial", "faq", "cta", "footer"],
    "education": ["intro", "features", "how-it-works", "testimonial", "pricing", "faq", "cta", "footer"],
    "nonprofit": ["intro", "stats", "features", "about", "cta", "footer"],
    "culture": ["intro", "gallery", "list", "about", "cta", "footer"],
    "music": ["list", "gallery", "about", "cta", "footer"],
    "other": ["intro", "features", "showcase", "cta", "footer"],
}
# requested role names -> the role vocabulary of sections.json (as in the upstream draw)
ROLE_ALIAS = {
    "features": "features", "feature": "features", "benefits": "features", "services": "features",
    "showcase": "showcase", "product": "showcase", "demo": "showcase",
    "how-it-works": "how-it-works", "how": "how-it-works", "process": "how-it-works", "steps": "how-it-works",
    "testimonial": "testimonial", "testimonials": "testimonial", "quotes": "testimonial",
    "proof": "proof", "logos": "proof", "press": "proof", "stats": "stats", "numbers": "stats",
    "pricing": "pricing", "plans": "pricing", "tickets": "pricing", "price": "pricing",
    "faq": "faq", "cta": "cta", "footer": "footer", "intro": "intro", "manifesto": "intro",
    "about": "about", "team": "about", "work": "work", "projects": "work", "index": "work",
    "case-studies": "work", "gallery": "gallery", "images": "gallery",
    "list": "list", "menu": "list", "schedule": "list", "lineup": "list", "line-up": "list",
    "speakers": "list", "agenda": "list", "programme": "list", "program": "list", "timetable": "list",
    "rooms": "list", "contact": "contact", "booking": "contact", "newsletter": "contact", "signup": "contact",
    "hero": "hero",
}
LIST_TARGETS = ["sectors", "tones", "roles", "have", "directions", "kinds", "styles", "screens"]
HISTORY_KEEP = 24


class UsageError(Exception):
    """Bad input: reported on stderr with exit code 2."""


# ---------- seeded generator (the 32-bit generator of the upstream draw) ----------

def _i32(x):
    x &= 0xFFFFFFFF
    return x - 0x100000000 if x & 0x80000000 else x


def _u32(x):
    return x & 0xFFFFFFFF


def _imul(a, b):
    return _i32(_u32(a) * _u32(b))


class Rng:
    def __init__(self, seed):
        self.state = _i32(int(seed))

    def next(self):
        s = _i32(self.state + 0x6D2B79F5)
        self.state = s
        t = _imul(s ^ (_u32(s) >> 15), 1 | s)
        t = _i32(_i32(t + _imul(t ^ (_u32(t) >> 7), 61 | t)) ^ t)
        return _u32(t ^ (_u32(t) >> 14)) / 4294967296

    def pick(self, items):
        return items[int(math.floor(self.next() * len(items)))]


def seed_from_input(data):
    blob = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return int(hashlib.sha256(blob).hexdigest()[:12], 16) % (2 ** 31 - 2) + 1


# ---------- library and history ----------

def load_library(root):
    root = Path(root)
    names = ["directions", "palettes", "type", "heroes", "sections", "motions", "app"]
    lib = {}
    for name in names:
        f = root / f"{name}.json"
        try:
            lib[name] = json.loads(f.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise UsageError(f"library file missing: {f} (pass --library <folder with the asset JSON files>)")
        except (OSError, ValueError) as e:
            raise UsageError(f"library file unreadable: {f}: {e}")
    return lib


def read_history(path):
    if not path:
        return []
    p = Path(path)
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise UsageError(f"history file is not valid JSON: {p}: {e}")
    if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
        raise UsageError(f"history file must hold a JSON list of objects: {p}")
    return data


def write_history(path, entry):
    p = Path(path)
    hist = read_history(p)
    hist.insert(0, entry)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(hist[:HISTORY_KEEP], indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def recent(hist, key, n):
    return [h[key] for h in hist[:max(0, n)] if h.get(key)]


def fresh(pool, recent_ids):
    """Prefer items not used recently, without ever emptying the pool."""
    f = [x for x in pool if x.get("id") not in recent_ids]
    return f or pool


# ---------- page dealing ----------

def imagery_mode(inp):
    if "product-photo" in inp["have"] or "photography" in inp["have"]:
        return "own"
    if inp["sector"] in ("saas", "dev-tool", "ai-product", "consumer-app", "finance"):
        return "interface"
    if inp["sector"] in ("physical-product", "ecommerce"):
        return "no-product-photo"
    return "atmosphere"


def _has(inp, need):
    return need in inp["have"] or need == "photography"  # the photo slots can always be filled honestly


def picture_led(x):
    tags = x.get("tags") or []
    return "photo-led" in tags or "object-led" in tags


def works_without_pictures(x):
    tags = x.get("tags") or []
    return not picture_led(x) or any(t in ("ui-led", "type-led", "colour-field") for t in tags)


def software_only(x):
    dirs = x.get("directions") or []
    return (bool(dirs) and dirs[0] == "product-performs") or "ui-led" in (x.get("tags") or []) or \
        bool(re.search(r"data-ui|interface fragment", x.get("blueprint") or "", re.I))


def direction_pool(lib, inp):
    allowed = [d for d in lib["directions"] if d["id"] not in inp["avoid"]]
    pool = [d for d in allowed if inp["sector"] in d.get("sectors", []) or "*" in d.get("sectors", [])]
    feasible = [d for d in pool if all(_has(inp, n) for n in (d.get("needs") or []))]
    if feasible:
        pool = feasible
    mode = imagery_mode(inp)
    if mode in ("interface", "no-product-photo"):
        plain = [d for d in pool if not d.get("needsPictures")]
        if len(plain) >= 3:
            pool = plain
    if inp["tone"]:
        toned = [d for d in pool if inp["tone"] in (d.get("tones") or [])]
        if len(toned) >= 2:
            pool = toned
    if not pool:
        pool = allowed
    return pool


def deal_options(lib, inp, n, rng, hist):
    pool = direction_pool(lib, inp)
    out = []
    rest = fresh(pool, recent(hist, "direction", min(5, len(pool) - n)))
    while len(out) < n and len(pool) > len(out):
        if not rest:
            rest = [d for d in pool if d not in out]
        d = rng.pick(rest)
        out.append(d)
        rest = [x for x in rest if x is not d]
    fits = {d["id"]: "brief" for d in out}
    # Deviation from the upstream draw: when the filters leave fewer than n, widen (sector first, then any)
    # so the builder always has n distinct directions to compare; widened ones are marked.
    if len(out) < n:
        allowed = [d for d in lib["directions"] if d["id"] not in inp["avoid"]]
        sector = [d for d in allowed if inp["sector"] in d.get("sectors", []) or "*" in d.get("sectors", [])]
        for wider in (sector, allowed):
            cand = [d for d in wider if d not in out]
            while len(out) < n and cand:
                d = rng.pick(cand)
                out.append(d)
                fits[d["id"]] = "widened"
                cand = [x for x in cand if x is not d]
    return pool, out, fits


def deal_hero(lib, d, inp, rng, hist, exclude=()):
    pool = [h for h in lib["heroes"] if h["id"] in (d.get("heroes") or []) or d["id"] in (h.get("directions") or [])]
    if not pool:
        pool = list(lib["heroes"])
    if imagery_mode(inp) != "interface" and "product-ui" not in inp["have"]:
        plain = [h for h in pool if not software_only(h)]
        if plain:
            pool = plain
    ok = [h for h in pool if h["id"] not in exclude and
          all(x == "photography" or x in inp["have"] for x in (h.get("needs") or []))]
    rest = [h for h in pool if h["id"] not in exclude]
    return rng.pick(fresh(ok or rest or pool, recent(hist, "hero", 3)))


def deal_type(lib, d, rng, hist, exclude=()):
    pool = [t for t in lib["type"] if t["id"] in (d.get("type") or []) or t.get("class") in (d.get("typeClasses") or [])]
    if not pool:
        pool = list(lib["type"])
    p = [t for t in pool if t["id"] not in exclude]
    return rng.pick(fresh(p or pool, recent(hist, "type", min(6, len(pool) - 1))))


def deal_palette(lib, d, rng, hist, exclude=()):
    tags = d.get("paletteTags") or []
    pool = [p for p in lib["palettes"] if p["id"] in (d.get("palettes") or []) or any(t in tags for t in (p.get("tags") or []))]
    if not pool:
        pool = list(lib["palettes"])
    p = [x for x in pool if x["id"] not in exclude]
    return rng.pick(fresh(p or pool, recent(hist, "palette", min(6, len(pool) - 1))))


def section_pool(lib, d, role, inp):
    pool = [s for s in lib["sections"] if s.get("role") == role]
    if not pool:
        return []
    mode = imagery_mode(inp)
    feasible = [s for s in pool if all(n == "photography" or n in inp["have"] or (n == "product-ui" and mode == "interface")
                                       for n in (s.get("needs") or []))]
    if feasible:
        pool = feasible
    if mode != "interface" and "product-ui" not in inp["have"]:
        plain = [s for s in pool if not software_only(s)]
        if plain:
            pool = plain
    if mode in ("interface", "no-product-photo"):
        if mode == "interface":
            honest = [s for s in pool if works_without_pictures(s)]
        else:
            honest = [s for s in pool if "object-led" not in (s.get("tags") or []) or works_without_pictures(s)]
        if len(honest) >= 2:
            pool = honest
    by_dir = [s for s in pool if d["id"] in (s.get("directions") or [])]
    if by_dir:
        return by_dir
    stags = d.get("sectionTags") or []
    by_tag = [s for s in pool if any(t in stags for t in (s.get("tags") or []))]
    return by_tag or pool


def deal_section(lib, d, role, used, prev_shape, inp, rng):
    pool = section_pool(lib, d, role, inp)
    if not pool:
        return None
    if imagery_mode(inp) == "interface":
        ui = [s for s in pool if "ui-led" in (s.get("tags") or [])]
        if len(ui) >= 2 and rng.next() < 0.6:
            pool = ui
    unused = [s for s in pool if s["id"] not in used]
    if unused:
        pool = unused
    varied = [s for s in pool if s.get("shape") != prev_shape]
    if varied:
        pool = varied
    return rng.pick(pool)


def palette_css(p):
    lines = []
    for key in ("bg", "surface", "ink", "muted", "accent", "accentInk"):
        if p.get(key):
            lines.append(f"  --{re.sub('([A-Z])', lambda m: '-' + m.group(1).lower(), key)}: {p[key]};")
    for i, f in enumerate(p.get("fields") or [], 1):
        lines.append(f"  --field-{i}: {f.get('bg')};" + (f"  --field-{i}-ink: {f['ink']};" if f.get("ink") else ""))
    return lines


def deal_sheet(lib, inp, rng, hist):
    d = next(x for x in lib["directions"] if x["id"] == inp["direction"])
    hero = deal_hero(lib, d, inp, rng, hist)
    typ = None if "type" in inp["keep"] else deal_type(lib, d, rng, hist)
    pal = None if "palette" in inp["keep"] else deal_palette(lib, d, rng, hist)
    motion_id = hero.get("motion") or d.get("motion")
    motion = next((m for m in lib["motions"] if m["id"] == motion_id), None) or \
        next((m for m in lib["motions"] if m["id"] == d.get("motion")), None)
    sections = []
    for role in inp["sections"]:
        sec = deal_section(lib, d, role, [s["id"] for s in sections if s.get("id")],
                           sections[-1].get("shape") if sections else None, inp, rng)
        if sec:
            sections.append({k: sec.get(k) for k in ("role", "id", "name", "shape", "tags", "needs", "blueprint", "mobile")})
        else:
            sections.append({"role": role, "id": None, "name": role, "shape": None, "tags": [], "needs": [],
                             "blueprint": None, "mobile": None})
    css = [":root {"]
    if pal:
        css += palette_css(pal)
    if typ and typ.get("scale"):
        css += [f"  --{k}: {v};" for k, v in typ["scale"].items()]
    css.append("}")
    keep_d = ("id", "name", "sectors", "tones", "needs", "needsPictures", "idea", "composition", "typography",
              "colour", "imagery", "richness", "pitfalls", "allow", "photoTreatment")
    return {
        "direction": {k: d.get(k) for k in keep_d if k in d},
        "hero": hero,
        "type": typ,
        "palette": pal,
        "motion": motion,
        "sections": sections,
        "tokens": {"css": "\n".join(css),
                   "fonts": None if not typ else {"display": typ["display"].get("family"),
                                                  "text": typ["text"].get("family"),
                                                  "verify": "family, weights, licence and source before use"}},
    }


# ---------- app dealing ----------

def app_screens(lib):
    seen = []
    for p in lib["app"]["patterns"]:
        if p.get("screen") and p["screen"] not in seen:
            seen.append(p["screen"])
    return seen


def style_pool(lib, inp):
    pref = lib["app"]["kinds"].get(inp["kind"], {}).get("styles") or []
    pool = [s for s in lib["app"]["styles"] if s["id"] not in inp["avoid"]]
    if inp["theme"]:
        t = [s for s in pool if s.get("theme") == inp["theme"]]
        if t:
            pool = t
    fit = [s for s in pool if s["id"] in pref or inp["kind"] in (s.get("suits") or [])]
    if len(fit) >= 2:
        pool = fit
    return pool


def deal_app_options(lib, inp, n, rng, hist):
    pool = style_pool(lib, inp)
    recent_styles = [h.get("style") for h in hist if h.get("kind") == "app"][:3]
    rest = [s for s in pool if s["id"] not in recent_styles]
    if len(rest) < n:
        rest = list(pool)
    out = []
    while len(out) < n and rest:
        s = rng.pick(rest)
        out.append(s)
        rest = [x for x in rest if x is not s]
    return pool, out


def deal_shell(lib, style, rng):
    shells = lib["app"]["shells"]
    own = next((s for s in shells if s["id"] == style.get("shell")), None)
    alts = [s for s in shells if s["id"] in (style.get("shellAlternatives") or [])]
    if own and (not alts or rng.next() < 0.66):
        return own
    if alts:
        return rng.pick(alts)
    return rng.pick(shells)


def deal_app_sheet(lib, inp, rng):
    style = next(s for s in lib["app"]["styles"] if s["id"] == inp["style"])
    shell = deal_shell(lib, style, rng)
    screens = []
    for name in inp["screens"]:
        pool = [p for p in lib["app"]["patterns"] if p.get("screen") == name]
        pool = [p for p in pool if not p.get("kinds") or inp["kind"] in p["kinds"]]
        screens.append({"name": name, "pattern": rng.pick(pool) if pool else None})
    brief = inp["brief"].lower()
    sigs = [p for p in lib["app"]["patterns"] if p.get("signature") and any(
        re.search(r"(^|[^a-z])" + re.escape(c.lower()), brief) for c in (p.get("cues") or []))]
    t = style.get("tokens") or {}
    css = [":root {"]
    for k, v in t.items():
        name = re.sub("([A-Z])", lambda m: "-" + m.group(1).lower(), k)
        if k in ("font", "density"):
            continue
        if isinstance(v, str):
            css.append(f"  --{name}: {v};")
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            css.append(f"  --{name}: {v}px;")
        elif k == "chart":
            css += [f"  --chart-{i}: {c};" for i, c in enumerate(v, 1)]
        elif k == "pills":
            css += [f"  --pill-{n}-bg: {bg}; --pill-{n}-ink: {ink};" for n, (bg, ink) in v.items()]
        elif k == "radius":
            css += [f"  --radius-{n}: {r}px;" for n, r in v.items()]
    for n, v in ((t.get("font") or {}).get("sizes") or {}).items():
        css.append(f"  --fs-{n}: {v}px;")
    css.append("}")
    if "palette" in inp["keep"]:
        css = []
    return {"style": style, "shell": shell, "screens": screens, "signatures": sigs,
            "tokens": {"css": "\n".join(css), "font": None if "type" in inp["keep"] else t.get("font")}}


# ---------- argument handling ----------

class _Parser(argparse.ArgumentParser):
    """Raises UsageError instead of exiting, so bad input always ends with exit code 2 and one message."""

    def error(self, message):
        raise UsageError(message)


def build_parser(cls=argparse.ArgumentParser):
    p = cls(
        prog=SCRIPT_NAME, description="Deal three distinct art directions (or app styles) from the hub library, "
        "seeded and reproducible; then deal the full sheet for the chosen one.",
        epilog="Exit codes: 0 ok, 2 bad input. Examples: --sector restaurant --brief \"38-seat fish restaurant in "
        "Acme harbour\"; --sector saas --brief \"...\" --direction quiet-instrument --json; --app --kind analytics "
        "--brief \"...\" --options 3")
    p.add_argument("--sector", help="page sector: " + ", ".join(SECTORS))
    p.add_argument("--brief", default="", help="one line about the subject")
    p.add_argument("--sections", help="section roles in the order of the page argument (hero is implied)")
    p.add_argument("--tone", help="optional: " + ", ".join(TONES))
    p.add_argument("--have", help="assets that really exist: " + ", ".join(HAVE))
    p.add_argument("--keep", help="parts the brand already fixes: palette,type")
    p.add_argument("--avoid", help="direction or style ids not to deal")
    p.add_argument("--options", help="how many options to deal, 2-5 (default 3)")
    p.add_argument("--direction", help="chosen direction id: deal its full sheet")
    p.add_argument("--app", action="store_true", help="deal an app-screen style instead of a page direction")
    p.add_argument("--kind", help="app kind (with --app); see --list kinds")
    p.add_argument("--theme", help="app theme: light or dark (with --app)")
    p.add_argument("--screens", help="app screens (with --app); see --list screens")
    p.add_argument("--style", help="chosen app style id: deal its full app sheet")
    p.add_argument("--seed", help="integer seed; default is derived from the input")
    p.add_argument("--history", help="JSON history file of earlier deals (read; written only with --record)")
    p.add_argument("--record", action="store_true", help="prepend a full-sheet deal to the --history file")
    p.add_argument("--library", help="folder with the library JSON files (default: ../assets)")
    p.add_argument("--list", dest="list_target", help="print a vocabulary: " + ", ".join(LIST_TARGETS))
    p.add_argument("--json", action="store_true", help="print JSON instead of the markdown brief")
    p.add_argument("--out", help="also write draw-<mode>.json and draw-<mode>.md into this folder")
    return p


def parse_args(argv):
    return build_parser(_Parser).parse_args(argv)


def argv_from(**kw):
    """Build an argv list from keyword arguments (for tests and callers)."""
    out = []
    for k, v in kw.items():
        flag = "--" + ("list" if k == "list_target" else k.replace("_", "-"))
        if v is True:
            out.append(flag)
        elif v is None or v is False or v == "":
            continue
        else:
            out += [flag, str(v)]
    return out


def _csv(value):
    return [x.strip() for x in str(value).split(",") if x.strip()] if value else []


def _int(value, name, lo, hi):
    try:
        n = int(str(value))
    except ValueError:
        raise UsageError(f"--{name} must be an integer, got {value!r}")
    if not lo <= n <= hi:
        raise UsageError(f"--{name} must be between {lo} and {hi}, got {n}")
    return n


def _check(values, allowed, name):
    bad = [v for v in values if v not in allowed]
    if bad:
        raise UsageError(f"unknown --{name} value(s): {', '.join(bad)}. One of: {', '.join(allowed)}")


def list_vocabulary(lib, target):
    if target == "sectors":
        return SECTORS
    if target == "tones":
        return TONES
    if target == "have":
        return HAVE
    if target == "roles":
        return sorted(set(v for v in ROLE_ALIAS.values() if v != "hero"))
    if target == "directions":
        return [f"{d['id']}: {d['name']} ({', '.join(d.get('sectors', []))})" for d in lib["directions"]]
    if target == "kinds":
        return [f"{k}: {v.get('note', '')}" for k, v in lib["app"]["kinds"].items()]
    if target == "styles":
        return [f"{s['id']}: {s['name']} ({s.get('theme')}; {', '.join(s.get('suits') or [])})" for s in lib["app"]["styles"]]
    if target == "screens":
        return app_screens(lib)
    raise UsageError(f"unknown --list target {target!r}. One of: {', '.join(LIST_TARGETS)}")


def normalize_page(args, lib):
    if not args.sector:
        raise UsageError("--sector is required (or use --app --kind). One of: " + ", ".join(SECTORS))
    if args.sector not in SECTORS:
        raise UsageError(f"unknown --sector {args.sector!r}. One of: {', '.join(SECTORS)}; use 'other' only when nothing fits")
    if args.tone and args.tone not in TONES:
        raise UsageError(f"unknown --tone {args.tone!r}. One of: {', '.join(TONES)}")
    have, keep, avoid = _csv(args.have), _csv(args.keep), _csv(args.avoid)
    _check(have, HAVE, "have")
    _check(keep, KEEP, "keep")
    raw = _csv(args.sections)
    bad = [r for r in raw if r not in ROLE_ALIAS]
    if bad:
        raise UsageError(f"unknown section role(s): {', '.join(bad)}. Roles and aliases: {', '.join(sorted(ROLE_ALIAS))}")
    roles = [ROLE_ALIAS[r] for r in raw] if raw else list(DEFAULT_SECTIONS[args.sector])
    roles = [ROLE_ALIAS.get(r, r) for r in roles if ROLE_ALIAS.get(r, r) != "hero"]
    ids = [d["id"] for d in lib["directions"]]
    if args.direction and args.direction not in ids:
        raise UsageError(f"no direction with id {args.direction!r}. List them with --list directions")
    return {"brief": args.brief or "", "sector": args.sector, "tone": args.tone, "have": have, "keep": keep,
            "avoid": avoid, "sections": roles, "direction": args.direction}


def normalize_app(args, lib):
    kinds = list(lib["app"]["kinds"])
    if not args.kind:
        raise UsageError("--kind is required with --app. One of: " + ", ".join(kinds))
    if args.kind not in kinds:
        raise UsageError(f"unknown --kind {args.kind!r}. One of: {', '.join(kinds)}")
    if args.theme and args.theme not in THEMES:
        raise UsageError(f"unknown --theme {args.theme!r}. One of: light, dark")
    keep, avoid = _csv(args.keep), _csv(args.avoid)
    _check(keep, KEEP, "keep")
    screens = _csv(args.screens) or list(lib["app"]["kinds"][args.kind].get("screens") or ["overview"])
    _check(screens, app_screens(lib), "screens")
    if args.style and args.style not in [s["id"] for s in lib["app"]["styles"]]:
        raise UsageError(f"no app style with id {args.style!r}. List them with --list styles")
    return {"kind": args.kind, "brief": args.brief or "", "theme": args.theme, "screens": screens, "keep": keep,
            "avoid": avoid, "style": args.style}


def rerun_command(inp, seed, app, chosen_flag):
    parts = ["python3", SCRIPT_NAME]
    if app:
        parts += ["--app", "--kind", inp["kind"]]
        if inp["theme"]:
            parts += ["--theme", inp["theme"]]
        parts += ["--screens", ",".join(inp["screens"])]
    else:
        parts += ["--sector", inp["sector"], "--sections", ",".join(inp["sections"])]
        if inp["tone"]:
            parts += ["--tone", inp["tone"]]
        if inp["have"]:
            parts += ["--have", ",".join(inp["have"])]
    if inp["brief"]:
        parts += ["--brief", inp["brief"]]
    if inp["keep"]:
        parts += ["--keep", ",".join(inp["keep"])]
    if inp["avoid"]:
        parts += ["--avoid", ",".join(inp["avoid"])]
    parts += ["--seed", str(seed), chosen_flag, "<id>"]
    return " ".join(shlex.quote(p) if p != "<id>" else p for p in parts)


def run(args):
    lib = load_library(args.library or DEFAULT_LIBRARY)
    if args.list_target:
        return {"mode": "list", "target": args.list_target, "items": list_vocabulary(lib, args.list_target)}
    if args.record and not args.history:
        raise UsageError("--record needs --history <file>")
    n = 3 if args.options is None else _int(args.options, "options", 2, 5)
    hist = read_history(args.history)
    app = bool(args.app)
    inp = normalize_app(args, lib) if app else normalize_page(args, lib)
    if args.seed is not None:
        seed, source = _int(args.seed, "seed", 1, 2 ** 31 - 2), "flag"
    else:
        seed, source = seed_from_input({"app": app, **inp, "options": n}), "input-hash"
    rng = Rng(seed)
    res = {"tool": "draw_directions", "schema": 1, "seed": seed, "seed_source": source, "input": inp}
    if app:
        if inp["style"]:
            res.update({"mode": "app-sheet", **deal_app_sheet(lib, inp, rng)})
            if args.record:
                write_history(args.history, {"kind": "app", "style": res["style"]["id"], "shell": res["shell"]["id"], "seed": seed})
        else:
            pool, out = deal_app_options(lib, inp, n, rng, hist)
            res.update({"mode": "app-options", "pool": {"size": len(pool), "ids": [s["id"] for s in pool]},
                        "options": [{"id": s["id"], "name": s["name"], "theme": s.get("theme"), "suits": s.get("suits"),
                                     "idea": s.get("idea"), "signature": s.get("signature")} for s in out],
                        "next": rerun_command(inp, seed, True, "--style")})
        return res
    res["imagery"] = imagery_mode(inp)
    if inp["direction"]:
        res.update({"mode": "sheet", **deal_sheet(lib, inp, rng, hist)})
        if args.record:
            write_history(args.history, {"direction": inp["direction"], "type": (res["type"] or {}).get("id"),
                                         "palette": (res["palette"] or {}).get("id"), "hero": res["hero"]["id"],
                                         "sector": inp["sector"], "seed": seed})
        return res
    pool, out, fits = deal_options(lib, inp, n, rng, hist)
    res.update({"mode": "options", "pool": {"size": len(pool), "ids": [d["id"] for d in pool]},
                "options": [{"id": d["id"], "name": d["name"], "fit": fits[d["id"]], "sectors": d.get("sectors"),
                             "tones": d.get("tones"), "needs": d.get("needs"), "needsPictures": bool(d.get("needsPictures")),
                             "idea": d.get("idea"), "composition": d.get("composition")} for d in out],
                "next": rerun_command(inp, seed, False, "--direction")})
    return res


# ---------- markdown brief ----------

IMAGERY_NOTE = {
    "own": "the project's own photographs fill the picture slots",
    "interface": "software without screenshots: its pictures are fragments of its own interface built in code",
    "no-product-photo": "no product photographs: draw the object, set it among credited pictures of its world",
    "atmosphere": "no own photographs yet: credited open-archive pictures of the subject's world, then drawings",
}


def first(text, n=2):
    if not text:
        return ""
    parts = re.split(r"(?<=\.)\s", text.strip())
    return " ".join(parts[:n])


def render_md(res):
    o = []
    mode = res["mode"]
    if mode == "list":
        return "\n".join(res["items"])
    inp = res["input"]
    if mode == "options":
        o.append(f"# {len(res['options'])} directions dealt")
        o.append(f"seed {res['seed']} ({res['seed_source']}) | sector {inp['sector']}" + (f" | tone {inp['tone']}" if inp["tone"] else "")
                 + f" | imagery: {IMAGERY_NOTE[res['imagery']]}")
        if inp["brief"]:
            o.append(f"Brief: {inp['brief']}")
        o.append("")
        for i, d in enumerate(res["options"], 1):
            o.append(f"{i}. `{d['id']}`: {d['name']}" + (" (widened: outside the brief filters)" if d["fit"] == "widened" else ""))
            o.append(f"   Idea: {first(d['idea'])}")
            o.append(f"   Composition: {first(d['composition'])}")
            if d["needsPictures"]:
                o.append("   Needs many pictures: own, credited open-archive, or drawn; never fake product shots.")
        o.append("")
        o.append("Choose one. Hold each against the subject inventory and pick the one whose way of composing carries "
                 "something only this subject has, not the most familiar one. Write the justification line: "
                 "`Chosen <id>: on this page <subject material> becomes <device>; it beats <other ids> because <reason>.` "
                 "Put the nearest competitor in that sentence; if it still works, choose again.")
        o.append("")
        o.append("Then deal the full sheet:")
        o.append(f"    {res['next']}")
        return "\n".join(o)
    if mode == "sheet":
        d, h, t, p, m = res["direction"], res["hero"], res["type"], res["palette"], res["motion"]
        o.append(f"# Direction sheet: {d['name']} (`{d['id']}`)")
        o.append(f"seed {res['seed']} ({res['seed_source']}) | sector {inp['sector']} | imagery: {IMAGERY_NOTE[res['imagery']]}")
        if inp["brief"]:
            o.append(f"Brief: {inp['brief']}")
        o.append("")
        o.append("| Slot | Dealt |")
        o.append("|---|---|")
        o.append(f"| Hero | {h['name']} (`{h['id']}`) |")
        o.append(f"| Type | {t['name'] + ' (`' + t['id'] + '`)' if t else 'kept from the brand'} |")
        o.append(f"| Colour | {p['name'] + ' (`' + p['id'] + '`)' if p else 'kept from the brand'} |")
        o.append(f"| Motion | {m['name'] if m else 'none named'} |")
        o.append("| Sections | " + " > ".join(s["role"] + (f" ({s['name']})" if s.get("id") else " (no blueprint)") for s in res["sections"]) + " |")
        o.append("")
        o.append(f"Idea: {first(d.get('idea'), 3)}")
        o.append(f"Composition: {first(d.get('composition'), 3)}")
        o.append(f"Hero: {first(h.get('blueprint'), 2)}")
        if t:
            o.append(f"Type: display {t['display']['family']} ({t['display'].get('settings', '')}); text {t['text']['family']}. "
                     "Verify family, weights, licence and source before use.")
        if p:
            o.append(f"Colour: {first(p.get('note'), 2)}")
        o.append("")
        o.append("```css")
        o.append(res["tokens"]["css"])
        o.append("```")
        if d.get("pitfalls"):
            o.append(f"How it goes wrong: {first(d['pitfalls'], 2)}")
        o.append("")
        o.append("Full blueprints, mobile notes and settings are in the JSON (`--json`). Next: turn this sheet into "
                 "tokens with ui-design-system (references/direction-to-tokens.md); the brief and any existing "
                 "DESIGN.md win over every dealt value.")
        return "\n".join(o)
    if mode == "app-options":
        o.append(f"# {len(res['options'])} app styles dealt")
        o.append(f"seed {res['seed']} ({res['seed_source']}) | kind {inp['kind']}" + (f" | theme {inp['theme']}" if inp["theme"] else ""))
        if inp["brief"]:
            o.append(f"Brief: {inp['brief']}")
        o.append("")
        for i, s in enumerate(res["options"], 1):
            o.append(f"{i}. `{s['id']}`: {s['name']} ({s['theme']})")
            o.append(f"   Idea: {first(s['idea'])}")
            o.append(f"   The move: {first(s['signature'], 1)}")
        o.append("")
        o.append("Choose one. Pick by how the product is used (long sessions or a quick look, money or media, a team or "
                 "one person), not by familiarity, and write one justification line. Then deal the app sheet:")
        o.append(f"    {res['next']}")
        return "\n".join(o)
    if mode == "app-sheet":
        s, sh = res["style"], res["shell"]
        o.append(f"# App sheet: {s['name']} (`{s['id']}`, {s.get('theme')})")
        o.append(f"seed {res['seed']} ({res['seed_source']}) | kind {inp['kind']}")
        o.append("")
        o.append(f"Style: {first(s.get('idea'), 2)}")
        o.append(f"The move: {first(s.get('signature'), 2)}")
        o.append(f"Shell: {sh['name']} (`{sh['id']}`): {first(sh.get('blueprint'), 2)}")
        for sc in res["screens"]:
            pat = sc["pattern"]
            o.append(f"Screen {sc['name']}: " + (f"{pat['name']} (`{pat['id']}`): {first(pat.get('blueprint'), 1)}" if pat
                                                  else "no pattern for this kind; compose it from the style and shell"))
        for g in res["signatures"]:
            o.append(f"Signature element the brief names: {g['name']} (`{g['id']}`)")
        if res["tokens"]["css"]:
            o.append("")
            o.append("```css")
            o.append(res["tokens"]["css"])
            o.append("```")
        font = res["tokens"].get("font") or {}
        if font.get("family"):
            o.append(f"Type: {font['family']}, weights {', '.join(str(w) for w in font.get('weights') or [])}. Verify before use.")
        o.append("")
        o.append("Full values are in the JSON (`--json`). Next: map these tokens into DESIGN.md with ui-design-system "
                 "(references/direction-to-tokens.md, app styles).")
        return "\n".join(o)
    return json.dumps(res, indent=1, ensure_ascii=False)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if any(a in ("-h", "--help") for a in argv):
        build_parser().print_help()
        return 0
    try:
        args = parse_args(argv)
        res = run(args)
        md = render_md(res)
        if args.out and res["mode"] != "list":
            out = Path(args.out)
            out.mkdir(parents=True, exist_ok=True)
            (out / f"draw-{res['mode']}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            (out / f"draw-{res['mode']}.md").write_text(md + "\n", encoding="utf-8")
    except UsageError as e:
        print(f"{SCRIPT_NAME}: error: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"{SCRIPT_NAME}: error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(res, indent=1, ensure_ascii=False) if args.json else md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
