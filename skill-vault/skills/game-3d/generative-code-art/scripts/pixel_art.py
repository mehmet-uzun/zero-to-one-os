"""Photo or render -> retro pixel art PNG (Floyd-Steinberg, era or adaptive palette).

Pipeline (order matters):
  1. boost contrast, color and sharpness (stronger for small palettes)
  2. posterize to simplify tonal regions
  3. downscale by `block` with NEAREST (hard pixels)
  4. quantize with Floyd-Steinberg against a named palette or an adaptive N-color one
  5. upscale with NEAREST to an exact multiple of `block`

Quantizing after the downscale keeps the dithering aligned with the final pixel
grid; quantizing first would spend error diffusion on detail that disappears.
The output is (w // block * block) x (h // block * block) so every block is
uniform; up to block-1 edge pixels of the source are dropped.

CLI:
    python3 pixel_art.py in.jpg out.png --preset nes
    python3 pixel_art.py in.jpg out.png --preset snes --palette PICO_8 --block 6
    python3 pixel_art.py --list
Import:
    from pixel_art import pixel_art
    pixel_art("in.png", "out.png", preset="gameboy")
"""

from __future__ import annotations

import argparse
import sys

from PIL import Image, ImageEnhance, ImageOps

try:
    from .palettes import PALETTES, build_palette_image
except ImportError:
    from palettes import PALETTES, build_palette_image

NEAREST = getattr(Image, "Resampling", Image).NEAREST
FLOYD = getattr(Image, "Dither", Image).FLOYDSTEINBERG

PRESETS = {
    # adaptive palettes
    "arcade": {"contrast": 1.8, "color": 1.5, "sharpness": 1.2, "posterize_bits": 5, "block": 8, "palette": 16},
    "snes": {"contrast": 1.6, "color": 1.4, "sharpness": 1.2, "posterize_bits": 6, "block": 4, "palette": 32},
    # era hardware palettes
    "nes": {"contrast": 1.5, "color": 1.4, "sharpness": 1.2, "posterize_bits": 6, "block": 8, "palette": "NES"},
    "gameboy": {"contrast": 1.5, "color": 1.0, "sharpness": 1.2, "posterize_bits": 6, "block": 8, "palette": "GAMEBOY_ORIGINAL"},
    "gameboy_pocket": {"contrast": 1.5, "color": 1.0, "sharpness": 1.2, "posterize_bits": 6, "block": 8, "palette": "GAMEBOY_POCKET"},
    "pico8": {"contrast": 1.6, "color": 1.3, "sharpness": 1.2, "posterize_bits": 6, "block": 6, "palette": "PICO_8"},
    "c64": {"contrast": 1.6, "color": 1.3, "sharpness": 1.2, "posterize_bits": 6, "block": 8, "palette": "C64"},
    "apple2": {"contrast": 1.8, "color": 1.4, "sharpness": 1.2, "posterize_bits": 5, "block": 10, "palette": "APPLE_II_HI"},
    "teletext": {"contrast": 1.8, "color": 1.5, "sharpness": 1.2, "posterize_bits": 5, "block": 10, "palette": "TELETEXT"},
    "desktop_paint": {"contrast": 1.6, "color": 1.4, "sharpness": 1.2, "posterize_bits": 6, "block": 8, "palette": "MICROSOFT_WINDOWS_PAINT"},
    "mono_green": {"contrast": 1.8, "color": 0.0, "sharpness": 1.2, "posterize_bits": 5, "block": 6, "palette": "MONO_GREEN"},
    "mono_amber": {"contrast": 1.8, "color": 0.0, "sharpness": 1.2, "posterize_bits": 5, "block": 6, "palette": "MONO_AMBER"},
    # artistic palettes
    "neon": {"contrast": 1.8, "color": 1.6, "sharpness": 1.2, "posterize_bits": 5, "block": 6, "palette": "NEON_CYBER"},
    "pastel": {"contrast": 1.2, "color": 1.3, "sharpness": 1.1, "posterize_bits": 6, "block": 6, "palette": "PASTEL_DREAM"},
}


def _validate(cfg):
    block = cfg["block"]
    if not isinstance(block, int) or block < 1:
        raise ValueError(f"block must be a positive int, got {block!r}")
    bits = cfg["posterize_bits"]
    if not isinstance(bits, int) or not 1 <= bits <= 8:
        raise ValueError(f"posterize_bits must be an int 1-8, got {bits!r}")
    pal = cfg["palette"]
    if isinstance(pal, str):
        if pal not in PALETTES:
            raise ValueError(f"Unknown palette {pal!r} (case-sensitive). Choose from: {sorted(PALETTES)}")
    elif not isinstance(pal, int) or not 2 <= pal <= 256:
        raise ValueError(f"adaptive palette must be an int 2-256, got {pal!r}")


def pixel_art(input_path, output_path, preset="arcade", **overrides):
    """Convert an image to pixel art and save it as PNG.

    overrides: palette (int = adaptive N colors, str = named palette), block,
    contrast, color, sharpness, posterize_bits.
    Returns the resulting RGB PIL image.
    """
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset {preset!r}. Choose from: {sorted(PRESETS)}")
    cfg = {**PRESETS[preset], **{k: v for k, v in overrides.items() if v is not None}}
    _validate(cfg)

    img = Image.open(input_path).convert("RGB")
    img = ImageEnhance.Contrast(img).enhance(cfg["contrast"])
    img = ImageEnhance.Color(img).enhance(cfg["color"])
    img = ImageEnhance.Sharpness(img).enhance(cfg["sharpness"])
    img = ImageOps.posterize(img, cfg["posterize_bits"])

    w, h = img.size
    block = cfg["block"]
    sw, sh = max(1, w // block), max(1, h // block)
    small = img.resize((sw, sh), NEAREST)

    pal = cfg["palette"]
    if isinstance(pal, str):
        quantized = small.quantize(palette=build_palette_image(pal), dither=FLOYD)
    else:
        quantized = small.quantize(colors=pal, dither=FLOYD)

    result = quantized.convert("RGB").resize((sw * block, sh * block), NEAREST)
    result.save(output_path, "PNG")
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description="Convert an image to retro pixel art (PNG).")
    p.add_argument("input", nargs="?")
    p.add_argument("output", nargs="?")
    p.add_argument("--preset", default="arcade", choices=sorted(PRESETS))
    p.add_argument("--palette", default=None, help="int (adaptive colors) or a palette name (see --list)")
    p.add_argument("--block", type=int, default=None, help="pixel block size in source pixels")
    p.add_argument("--list", action="store_true", help="list presets and palettes, then exit")
    args = p.parse_args(argv)

    if args.list:
        for name, cfg in sorted(PRESETS.items()):
            print(f"preset  {name:15s} palette={cfg['palette']!s:24s} block={cfg['block']}")
        for name in sorted(PALETTES):
            print(f"palette {name:24s} {len(set(PALETTES[name]))} colors")
        return 0
    if not args.input or not args.output:
        p.error("input and output are required (or use --list)")

    overrides = {"block": args.block}
    if args.palette is not None:
        overrides["palette"] = int(args.palette) if args.palette.isdigit() else args.palette
    try:
        img = pixel_art(args.input, args.output, preset=args.preset, **overrides)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {args.output} ({img.width}x{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
