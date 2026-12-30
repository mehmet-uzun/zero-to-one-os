"""Art poster starter (path B). Copy, rename, then replace the DRAW section with your piece.

    python3 templates/poster.py --out out/plate --seed 7            # run from the skill folder
    python3 my_poster.py --out out/plate --seed 7 --debug           # also writes out/plate-debug.png
    POSTER_KIT_DIR=/path/to/skill/scripts python3 my_poster.py ...  # when copied elsewhere

Writes <out>.png and <out>.pdf, prints the layout check, exits 1 if it fails.
Same --seed, same poster. Keep the manifesto (.md) next to the output.
"""

import argparse
import math
import os
import sys
from pathlib import Path

KIT = Path(os.environ.get("POSTER_KIT_DIR", Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(KIT))
from poster_kit import Poster  # noqa: E402

# ── CONFIG: decided by the manifesto, not by habit ─────────────────────
W, H = 3600, 4800                 # 12 x 16 in at 300 dpi
MARGIN = 300
PALETTE = {"paper": "#eee8dc", "ink": "#24221f", "faint": "#b9b0a1", "accent": "#a5442c"}
FONTS = {
    "label": ("Jura-Light", 50),
    "index": ("DMMono-Regular", 34),
    "title": ("CrimsonPro-Italic", 96),
}
LABEL_ZONE = 260                  # reserved band under the field for text


def draw(p, seed):
    """DRAW: one systematic field + sparse clinical labels. Replace with your piece."""
    rng = p.rng
    x0, y0, x1, y1 = p.left, p.top, p.right, p.bottom - LABEL_ZONE
    strata = 96
    waves = [(rng.uniform(0.6, 3.2), rng.uniform(0, math.tau), rng.uniform(0.2, 1.0)) for _ in range(5)]
    accent_row = rng.randrange(strata // 3, 2 * strata // 3)
    amp = (y1 - y0) * 0.08
    dmax = amp * sum(a for _, _, a in waves) / 3      # largest possible displacement
    step = (y1 - y0 - 2 * dmax) / (strata - 1)
    for i in range(strata):
        base = y0 + dmax + step * i
        pts = []
        for k in range(361):
            u = k / 360
            env = math.sin(math.pi * u) ** 2          # calm at the edges, active in the middle
            d = sum(a * math.sin(f * math.tau * u + ph + i * 0.045) for f, ph, a in waves)
            pts.append((x0 + u * (x1 - x0), base + env * d * amp / 3))
        color = PALETTE["accent"] if i == accent_row else (PALETTE["ink"] if i % 8 == 0 else PALETTE["faint"])
        p.line(pts, fill=color, width=5 if i == accent_row else 2)
    p.mark((x0, y0, x1, y1), name="strata-field")   # labels must keep clear of the whole field

    f_label, f_index, f_title = (p.font(*FONTS[k]) for k in ("label", "index", "title"))
    p.text((p.left, p.bottom), "PLATE IV  ·  STRATA OF AN UNRECORDED HOUR", f_label,
           fill=PALETTE["ink"], anchor="ld", tracking=6, name="caption")
    p.text((p.right, p.bottom), f"seed {seed:04d}", f_index, fill=PALETTE["ink"], anchor="rd", name="seed")
    p.text((p.right, p.bottom - 110), "fig. 1", f_title, fill=PALETTE["ink"], anchor="rd", name="fig")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="poster", help="output path without extension")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--gap", type=int, default=24, help="minimum clearance between collidable elements (px)")
    ap.add_argument("--debug", action="store_true", help="write <out>-debug.png with element boxes")
    args = ap.parse_args(argv)

    p = Poster(W, H, margin=MARGIN, bg=PALETTE["paper"], seed=args.seed)
    draw(p, args.seed)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    code = p.report(gap=args.gap)
    if args.debug:
        p.debug_overlay(f"{args.out}-debug.png")
    p.save_png(f"{args.out}.png")
    p.save_pdf(f"{args.out}.pdf")
    print(f"Wrote {args.out}.png and {args.out}.pdf")
    return code


if __name__ == "__main__":
    sys.exit(main())
