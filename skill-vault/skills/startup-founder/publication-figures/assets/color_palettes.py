"""Curated sRGB palettes for scientific figures, under neutral names.

Values were checked 2026-10-01. Palette selection alone never establishes
accessibility: audit the rendered foreground/background contrast with
scripts/palette_audit.py and add redundant encodings (markers, line styles,
hatching, direct labels).

Provenance of the values (see references/color-and-contrast.md):
- cvd8 family: the eight-color colorblind-safe set reproduced in
  Nature Methods 8, 441 (2011), "Points of view: Color blindness".
- qual_* / text_* / cell_* families: SRON technical note
  SRON/EPS/TN/09-002 "Colour Schemes", issue 3.2 (2021-08-18), in the fixed
  order that note recommends.
"""

from __future__ import annotations

from typing import Final

# Eight-color colorblind-safe set.
CVD8: Final = {
    "orange": "#E69F00",
    "sky_blue": "#56B4E9",
    "bluish_green": "#009E73",
    "yellow": "#F0E442",
    "blue": "#0072B2",
    "vermillion": "#D55E00",
    "reddish_purple": "#CC79A7",
    "black": "#000000",
}
CVD8_LIST: Final = [
    "#E69F00",
    "#56B4E9",
    "#009E73",
    "#F0E442",
    "#0072B2",
    "#D55E00",
    "#CC79A7",
    "#000000",
]

# The five cvd8 colors that reach 3:1 against white in sRGB. Still use
# markers or line styles: 3:1 against the background says nothing about
# the colors' separation from each other.
CVD5_ON_WHITE: Final = [
    "#0072B2",
    "#D55E00",
    "#009E73",
    "#CC79A7",
    "#000000",
]

# Same eight colors, black first (the order used in the original article).
CVD8_BLACK_FIRST: Final = [
    "#000000",
    "#E69F00",
    "#56B4E9",
    "#009E73",
    "#F0E442",
    "#0072B2",
    "#D55E00",
    "#CC79A7",
]

# Qualitative schemes in the fixed sequence recommended by the source note.
QUAL_BRIGHT: Final = [
    "#4477AA",
    "#EE6677",
    "#228833",
    "#CCBB44",
    "#66CCEE",
    "#AA3377",
    "#BBBBBB",
]
QUAL_HIGH_CONTRAST: Final = ["#004488", "#DDAA33", "#BB5566"]
QUAL_VIBRANT: Final = [
    "#EE7733",
    "#0077BB",
    "#33BBEE",
    "#EE3377",
    "#CC3311",
    "#009988",
    "#BBBBBB",
]
QUAL_MUTED: Final = [
    "#CC6677",
    "#332288",
    "#DDCC77",
    "#117733",
    "#88CCEE",
    "#882255",
    "#44AA99",
    "#999933",
    "#AA4499",
]
QUAL_MEDIUM_CONTRAST: Final = [
    "#6699CC",
    "#004488",
    "#EECC66",
    "#994455",
    "#997700",
    "#EE99AA",
]
TEXT_BG_PALE: Final = [
    "#BBCCEE",
    "#CCEEFF",
    "#CCDDAA",
    "#EEEEBB",
    "#FFCCCC",
    "#DDDDDD",
]
TEXT_FG_DARK: Final = [
    "#222255",
    "#225555",
    "#225522",
    "#666633",
    "#663333",
    "#555555",
]
CELL_FILL_LIGHT: Final = [
    "#77AADD",
    "#EE8866",
    "#EEDD88",
    "#FFAABB",
    "#99DDFF",
    "#44BB99",
    "#BBCC33",
    "#AAAA00",
    "#DDDDDD",
]

PALETTES: Final = {
    "cvd8": CVD8_LIST,
    "cvd5_on_white": CVD5_ON_WHITE,
    "cvd8_black_first": CVD8_BLACK_FIRST,
    "qual_bright": QUAL_BRIGHT,
    "qual_high_contrast": QUAL_HIGH_CONTRAST,
    "qual_vibrant": QUAL_VIBRANT,
    "qual_muted": QUAL_MUTED,
    "qual_medium_contrast": QUAL_MEDIUM_CONTRAST,
    "text_bg_pale": TEXT_BG_PALE,
    "text_fg_dark": TEXT_FG_DARK,
    "cell_fill_light": CELL_FILL_LIGHT,
}

_SRON_NOTE = "SRON/EPS/TN/09-002 'Colour Schemes', issue 3.2 (2021-08-18)"

PALETTE_METADATA: Final = {
    "cvd8": {
        "kind": "qualitative",
        "source": "Nature Methods 8, 441 (2011), 'Points of view: Color blindness'",
        "caveat": "Yellow, orange and sky blue need outlines on white.",
    },
    "cvd5_on_white": {
        "kind": "qualitative-subset",
        "source": "derived from cvd8 by WCAG sRGB contrast calculation",
        "caveat": "At most five categories; use redundant encodings.",
    },
    "cvd8_black_first": {
        "kind": "qualitative",
        "source": "same values as cvd8, black first",
        "caveat": "Yellow, orange and sky blue need outlines on white.",
    },
    "qual_bright": {"kind": "qualitative", "source": _SRON_NOTE, "maximum_categories": 7},
    "qual_high_contrast": {
        "kind": "qualitative",
        "source": _SRON_NOTE,
        "maximum_categories": 3,
        "caveat": "Designed to retain separation in grayscale.",
    },
    "qual_vibrant": {"kind": "qualitative", "source": _SRON_NOTE, "maximum_categories": 7},
    "qual_muted": {"kind": "qualitative", "source": _SRON_NOTE, "maximum_categories": 9},
    "qual_medium_contrast": {
        "kind": "qualitative-pairs",
        "source": _SRON_NOTE,
        "maximum_categories": 6,
    },
    "text_bg_pale": {
        "kind": "text-background",
        "source": _SRON_NOTE,
        "caveat": "Not intended for plot lines or categorical maps.",
    },
    "text_fg_dark": {
        "kind": "text-foreground",
        "source": _SRON_NOTE,
        "caveat": "Not intended as a multi-category plot palette.",
    },
    "cell_fill_light": {
        "kind": "labeled-cell-fill",
        "source": _SRON_NOTE,
        "maximum_categories": 9,
    },
}

SEQUENTIAL_COLORMAPS: Final = [
    "viridis",
    "plasma",
    "inferno",
    "magma",
    "cividis",
]

# Candidates, not blanket accessibility certifications. Center and
# normalization must match the scientific meaning, and rendered contrast
# still needs review.
DIVERGING_COLORMAP_CANDIDATES: Final = ["RdBu_r", "PuOr", "BrBG"]
DIVERGING_COLORMAPS_AVOID: Final = ["RdYlGn"]

FLUOROPHORES_TRADITIONAL: Final = {
    "DAPI": "#0000FF",
    "GFP": "#00FF00",
    "RFP": "#FF0000",
    "Cy5": "#FF00FF",
    "YFP": "#FFFF00",
}
FLUOROPHORES_ACCESSIBLE: Final = {
    "Channel1": "#0072B2",
    "Channel2": "#E69F00",
    "Channel3": "#D55E00",
    "Channel4": "#CC79A7",
    "Channel5": "#F0E442",
}
DNA_BASES: Final = {
    "A": "#00CC00",
    "C": "#0000CC",
    "G": "#FFB300",
    "T": "#CC0000",
}
DNA_BASES_ACCESSIBLE: Final = {
    "A": "#009E73",
    "C": "#0072B2",
    "G": "#E69F00",
    "T": "#D55E00",
}


def get_palette(palette_name: str = "cvd5_on_white") -> list[str]:
    """Return a copy of a named palette."""
    try:
        return list(PALETTES[palette_name])
    except KeyError as exc:
        available = ", ".join(sorted(PALETTES))
        raise ValueError(
            f"palette {palette_name!r} not found; available: {available}"
        ) from exc


def apply_palette(palette_name: str = "cvd5_on_white") -> list[str]:
    """Apply a named palette to Matplotlib, importing it only when requested."""
    try:
        import matplotlib as mpl
    except ImportError as exc:
        raise RuntimeError(
            "Matplotlib is required to apply a palette; install matplotlib"
        ) from exc
    colors = get_palette(palette_name)
    mpl.rcParams["axes.prop_cycle"] = mpl.cycler(color=colors)
    return colors


if __name__ == "__main__":
    for palette_name in sorted(PALETTES):
        print(f"{palette_name}: {', '.join(PALETTES[palette_name])}")
