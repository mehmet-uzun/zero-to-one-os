#!/usr/bin/env python3
"""export_sizes.py - export platform icon sizes and a legibility sheet from one SVG or PNG master.

Subcommands:
  favicon        favicon.ico (16/32/48), PNG fallbacks, apple-touch-icon (180, opaque),
                 manifest icons 192/512, maskable 512, head-snippet.html, manifest-icons.json
  app-icon       ios/AppIcon-1024.png (opaque), android store 512, adaptive foreground,
                 background and monochrome layers (432 px)
  density        1x/2x/3x asset-catalog imageset with Contents.json and/or Android drawables
  macos-iconset  <name>.iconset with the ten standard sizes (convert with iconutil on macOS)
  custom         <name>-<size>.png for any sizes, optional multi-size .ico
  legibility     legibility-sheet.png: sizes at 1:1 and enlarged, light and dark, silhouette

Input: PNG/JPEG/WebP (square master, >= largest size) or SVG (rasterized per size with the first
available of: cairosvg module, rsvg-convert, resvg, inkscape, magick, sips).
Requires Pillow (python3 -m pip install Pillow).

Exit codes: 0 = ok, 1 = failure, 2 = usage error, 3 = SVG input but no rasterizer available.

Examples:
  python3 export_sizes.py favicon --src symbol.svg --out exports/web
  python3 export_sizes.py app-icon --src symbol.svg --bg "#0F766E" --out exports/app
  python3 export_sizes.py density --src upload.svg --name upload --base 24 --out exports/icons
  python3 export_sizes.py legibility --src mark.svg --out review
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None  # type: ignore[assignment]

RASTER_EXT = {".png", ".jpg", ".jpeg", ".webp"}


class Fail(Exception):
    pass


class NoRasterizer(Fail):
    pass


# ---------- rasterizing ----------

def _run(cmd: List[str]) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)


def find_rasterizer() -> Optional[Tuple[str, Callable[[Path, int, Path], None]]]:
    if importlib.util.find_spec("cairosvg") is not None:
        def cairo(src: Path, size: int, dst: Path) -> None:
            import cairosvg  # type: ignore
            cairosvg.svg2png(url=str(src), write_to=str(dst), output_width=size, output_height=size)
        return "cairosvg", cairo
    if shutil.which("rsvg-convert"):
        return "rsvg-convert", lambda s, n, d: _run(["rsvg-convert", "-w", str(n), "-h", str(n), "-a",
                                                    "-o", str(d), str(s)])
    if shutil.which("resvg"):
        return "resvg", lambda s, n, d: _run(["resvg", "-w", str(n), str(s), str(d)])
    if shutil.which("inkscape"):
        return "inkscape", lambda s, n, d: _run(["inkscape", str(s), "--export-type=png",
                                                f"--export-filename={d}", "-w", str(n)])
    if shutil.which("magick"):
        return "magick", lambda s, n, d: _run(["magick", "-background", "none", "-density", "600", str(s),
                                              "-resize", f"{n}x{n}", str(d)])
    if shutil.which("sips"):
        return "sips", lambda s, n, d: _run(["sips", "-s", "format", "png", "-Z", str(n), str(s),
                                            "--out", str(d)])
    return None


class Source:
    """Renders the master artwork at a requested square size (RGBA, centered, aspect kept)."""

    def __init__(self, path: Path, rasterizer=None):
        if Image is None:
            raise Fail("Pillow is required: python3 -m pip install Pillow")
        if not path.is_file():
            raise Fail(f"source not found: {path}")
        self.path = path
        self.is_svg = path.suffix.lower() == ".svg"
        self.cache: Dict[int, "Image.Image"] = {}
        self.warned = False
        if self.is_svg:
            found = rasterizer or find_rasterizer()
            if found is None:
                raise NoRasterizer("SVG input needs a rasterizer (cairosvg, rsvg-convert, resvg, inkscape, "
                                   "magick or sips); or pass a 1024 px PNG master")
            self.rasterizer_name, self.rasterize = found
            if self.rasterizer_name == "sips":
                print("WARN sips may drop SVG transparency; check exported files")
        elif path.suffix.lower() in RASTER_EXT:
            self.master = Image.open(path).convert("RGBA")
        else:
            raise Fail("source must be SVG, PNG, JPEG or WebP")

    def render(self, size: int) -> "Image.Image":
        if size in self.cache:
            return self.cache[size].copy()
        if self.is_svg:
            with tempfile.TemporaryDirectory() as tmp:
                dst = Path(tmp) / "r.png"
                try:
                    self.rasterize(self.path, size, dst)
                except (subprocess.SubprocessError, OSError) as exc:
                    raise Fail(f"{self.rasterizer_name} failed at {size}px: {exc}")
                if not dst.is_file():
                    raise Fail(f"{self.rasterizer_name} produced no file at {size}px")
                img = Image.open(dst).convert("RGBA")
                img.load()
        else:
            img = self.master
            if max(img.size) < size and not self.warned:
                print(f"WARN master {img.size[0]}x{img.size[1]} is smaller than {size}px; upscaling blurs")
                self.warned = True
        out = fit_square(img, size)
        self.cache[size] = out
        return out.copy()


def fit_square(img: "Image.Image", size: int) -> "Image.Image":
    w, h = img.size
    scale = size / max(w, h)
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    resized = img.resize((nw, nh), Image.LANCZOS) if (nw, nh) != (w, h) else img.copy()
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(resized, ((size - nw) // 2, (size - nh) // 2), resized)
    return canvas


def hex_rgb(value: str) -> Tuple[int, int, int]:
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", value.strip())
    if not m:
        raise Fail(f"invalid color '{value}'; use #RRGGBB")
    v = m.group(1)
    return int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)


def placed(src: Source, size: int, scale: float, bg: Optional[Tuple[int, int, int]]) -> "Image.Image":
    """Artwork scaled to `scale` of the canvas, centered; flattened on bg when given (no alpha)."""
    if not 0 < scale <= 1:
        raise Fail("scale must be in (0, 1]")
    inner = max(1, round(size * scale))
    art = src.render(inner)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0) if bg is None else bg + (255,))
    off = (size - inner) // 2
    canvas.paste(art, (off, off), art)
    return canvas.convert("RGB") if bg is not None else canvas


def save(img: "Image.Image", path: Path, written: List[Tuple[Path, Tuple[int, int]]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    written.append((path, img.size))


def save_ico(src: Source, sizes: List[int], path: Path, written) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    biggest = max(sizes)
    frames = [src.render(s) for s in sorted(sizes)]
    frames[-1].save(path, format="ICO", sizes=[(s, s) for s in sorted(sizes)],
                    append_images=frames[:-1])
    written.append((path, (biggest, biggest)))


# ---------- presets ----------

def do_favicon(src: Source, out: Path, args, written) -> None:
    bg = hex_rgb(args.bg)
    save_ico(src, [16, 32, 48], out / "favicon.ico", written)
    for s in (16, 32):
        save(src.render(s), out / f"favicon-{s}x{s}.png", written)
    save(placed(src, 180, args.touch_scale, bg), out / "apple-touch-icon.png", written)
    for s in (192, 512):
        save(src.render(s), out / f"icon-{s}.png", written)
    save(placed(src, 512, args.maskable_scale, bg), out / "icon-maskable-512.png", written)
    if src.is_svg:
        shutil.copyfile(src.path, out / "favicon.svg")
        written.append((out / "favicon.svg", (0, 0)))
    manifest = {"icons": [
        {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ]}
    (out / "manifest-icons.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    links = ['<link rel="icon" href="/favicon.ico" sizes="32x32">']
    if src.is_svg:
        links.append('<link rel="icon" href="/favicon.svg" type="image/svg+xml">')
    links += ['<link rel="apple-touch-icon" href="/apple-touch-icon.png">',
              '<link rel="manifest" href="/site.webmanifest">']
    (out / "head-snippet.html").write_text("\n".join(links) + "\n", encoding="utf-8")


def do_app_icon(src: Source, out: Path, args, written) -> None:
    bg = hex_rgb(args.bg)
    save(placed(src, 1024, args.scale, bg), out / "ios" / "AppIcon-1024.png", written)
    save(placed(src, 512, args.scale, bg), out / "android" / "play-store-512.png", written)
    fg = placed(src, 432, args.adaptive_scale, None)
    save(fg, out / "android" / "ic_launcher_foreground.png", written)
    save(Image.new("RGB", (432, 432), bg), out / "android" / "ic_launcher_background.png", written)
    alpha = fg.getchannel("A")
    mono = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
    mono.paste(Image.new("RGBA", (432, 432), (0, 0, 0, 255)), (0, 0), alpha)
    save(mono, out / "android" / "ic_launcher_monochrome.png", written)


APPLE_CONTENTS_INFO = {"author": "xcode", "version": 1}
ANDROID_DENSITIES = (("mdpi", 1.0), ("hdpi", 1.5), ("xhdpi", 2.0), ("xxhdpi", 3.0), ("xxxhdpi", 4.0))


def do_density(src: Source, out: Path, args, written) -> None:
    if args.platform in ("apple", "both"):
        folder = out / f"{args.name}.imageset"
        images = []
        for scale in (1, 2, 3):
            suffix = "" if scale == 1 else f"@{scale}x"
            fname = f"{args.name}{suffix}.png"
            save(src.render(args.base * scale), folder / fname, written)
            images.append({"filename": fname, "idiom": "universal", "scale": f"{scale}x"})
        (folder / "Contents.json").write_text(
            json.dumps({"images": images, "info": APPLE_CONTENTS_INFO}, indent=2) + "\n", encoding="utf-8")
    if args.platform in ("android", "both"):
        res_name = re.sub(r"[^a-z0-9_]", "_", args.name.lower())
        for density, factor in ANDROID_DENSITIES:
            save(src.render(round(args.base * factor)), out / f"drawable-{density}" / f"{res_name}.png", written)


MACOS_SIZES = ((16, 1), (16, 2), (32, 1), (32, 2), (128, 1), (128, 2), (256, 1), (256, 2), (512, 1), (512, 2))


def do_macos(src: Source, out: Path, args, written) -> None:
    folder = out / f"{args.name}.iconset"
    bg = hex_rgb(args.bg) if args.bg else None
    for pt, scale in MACOS_SIZES:
        px = pt * scale
        suffix = "" if scale == 1 else "@2x"
        img = placed(src, px, args.scale, bg) if (bg or args.scale < 1) else src.render(px)
        save(img, folder / f"icon_{pt}x{pt}{suffix}.png", written)
    print(f"INFO on macOS: iconutil -c icns {folder}")


def do_custom(src: Source, out: Path, args, written) -> None:
    sizes = parse_sizes(args.sizes)
    for s in sizes:
        save(src.render(s), out / f"{args.name}-{s}.png", written)
    if args.ico:
        save_ico(src, [s for s in sizes if s <= 256], out / f"{args.name}.ico", written)


def do_legibility(src: Source, out: Path, args, written) -> None:
    sizes = parse_sizes(args.sizes)
    cell = 160
    pad = 16
    rows = [((255, 255, 255), "light"), ((17, 17, 17), "dark")]
    width = pad + len(sizes) * (cell + pad) * 2 + cell + pad
    height = pad + len(rows) * (cell + pad)
    sheet = Image.new("RGB", (width, height), (200, 200, 200))
    for r, (bgc, _) in enumerate(rows):
        y = pad + r * (cell + pad)
        x = pad
        for s in sizes:
            art = src.render(s)
            tile = Image.new("RGB", (cell, cell), bgc)
            tile.paste(art, ((cell - s) // 2, (cell - s) // 2), art)
            sheet.paste(tile, (x, y))
            x += cell + pad
            big = art.resize((cell, cell), Image.NEAREST)
            tile = Image.new("RGB", (cell, cell), bgc)
            tile.paste(big, (0, 0), big)
            sheet.paste(tile, (x, y))
            x += cell + pad
        sil = src.render(min(32, max(sizes)))
        alpha = sil.getchannel("A")
        ink = (0, 0, 0) if r == 0 else (255, 255, 255)
        solid = Image.new("RGB", sil.size, ink)
        tile_small = Image.new("RGB", sil.size, bgc)
        tile_small.paste(solid, (0, 0), alpha)
        big = tile_small.resize((cell, cell), Image.NEAREST)
        sheet.paste(big, (x, y))
    save(sheet, out / "legibility-sheet.png", written)
    print("INFO columns: each size at 1:1 then enlarged; last column one-color silhouette at 32 px")


def parse_sizes(value: str) -> List[int]:
    try:
        sizes = sorted({int(v) for v in value.split(",") if v.strip()})
    except ValueError:
        raise Fail(f"invalid sizes '{value}'")
    if not sizes or sizes[0] < 1 or sizes[-1] > 4096:
        raise Fail("sizes must be between 1 and 4096")
    return sizes


PRESETS = {
    "favicon": do_favicon, "app-icon": do_app_icon, "density": do_density,
    "macos-iconset": do_macos, "custom": do_custom, "legibility": do_legibility,
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--src", required=True)
        sp.add_argument("--out", required=True)
        return sp

    s = common(sub.add_parser("favicon"))
    s.add_argument("--bg", default="#FFFFFF", help="background for opaque icons")
    s.add_argument("--touch-scale", type=float, default=0.8)
    s.add_argument("--maskable-scale", type=float, default=0.56)
    s = common(sub.add_parser("app-icon"))
    s.add_argument("--bg", required=True)
    s.add_argument("--scale", type=float, default=0.7, help="1 when the source is already a full icon")
    s.add_argument("--adaptive-scale", type=float, default=0.44)
    s = common(sub.add_parser("density"))
    s.add_argument("--name", required=True)
    s.add_argument("--base", type=int, required=True, help="base size in pt/dp")
    s.add_argument("--platform", choices=("apple", "android", "both"), default="apple")
    s = common(sub.add_parser("macos-iconset"))
    s.add_argument("--name", default="AppIcon")
    s.add_argument("--bg")
    s.add_argument("--scale", type=float, default=1.0)
    s = common(sub.add_parser("custom"))
    s.add_argument("--name", required=True)
    s.add_argument("--sizes", required=True)
    s.add_argument("--ico", action="store_true")
    s = common(sub.add_parser("legibility"))
    s.add_argument("--sizes", default="16,32,64")
    return p


def main(argv=None, rasterizer=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        src = Source(Path(args.src), rasterizer=rasterizer)
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        written: List[Tuple[Path, Tuple[int, int]]] = []
        PRESETS[args.cmd](src, out, args, written)
    except NoRasterizer as exc:
        print(f"FAIL {exc}")
        return 3
    except Fail as exc:
        print(f"FAIL {exc}")
        return 1
    for path, (w, h) in written:
        print(f"OK {path} {w}x{h}" if w else f"OK {path} (copied)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
