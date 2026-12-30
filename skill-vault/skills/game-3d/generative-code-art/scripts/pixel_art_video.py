"""Pixel art image -> looping MP4 (and optional GIF) with procedural pixel effects.

Every frame is a pure function of its time t: the base image is copied and each
effect layer draws particles whose positions are computed from t and a seeded
initial state (no per-frame mutation). Same seed and arguments give identical
frames, and with --seamless the frame at t = loop length equals frame 0, so the
video loops without a jump.

Effect loops are adapted from the MIT-licensed pixel-art-studio project (via
hermes-agent, MIT); lightning was rewritten to be stateless and a seamless-loop
clock was added.

CLI:
    python3 pixel_art_video.py pixel.png out.mp4 --scene night --duration 6 --fps 15 --seed 7 --gif
    python3 pixel_art_video.py pixel.png out.mp4 --scene snow --seamless --gif --gif-scale 2
    python3 pixel_art_video.py --list
Import:
    from pixel_art_video import pixel_art_video
    pixel_art_video("pixel.png", "out.mp4", scene="urban", duration=6, seed=7, seamless=True)

Requires Pillow; ffmpeg on PATH for encoding (not for render_frame()).
"""

from __future__ import annotations

import argparse
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

TAU = 2 * math.pi
MAX_FRAMES = 3600


class LoopClock:
    """Maps time to motion. With a period, every motion repeats exactly once per period.

    angle(): an angular speed is snapped to a whole number of turns per period
    (it may snap to 0 for very slow wobbles, which barely move anyway).
    drift(): a linear drift over a wrap length is snapped to at least one full
    wrap per period, so very slow drifts (snow) become faster in short loops.
    """

    def __init__(self, period=None):
        self.period = period

    def angle(self, omega, t):
        if not self.period:
            return omega * t
        turns = round(omega * self.period / TAU)
        return turns * TAU * (t / self.period)

    def drift(self, speed, length, t):
        if not self.period:
            return speed * t
        wraps = max(1, round(speed * self.period / length))
        return wraps * length * (t / self.period)


# ── pixel helpers ──────────────────────────────────────────────────────

def _px(draw, x, y, color, size=2):
    x, y = int(x), int(y)
    w, h = draw.im.size
    if 0 <= x < w and 0 <= y < h:
        draw.rectangle([x, y, x + size - 1, y + size - 1], fill=color)


def _pixel_cross(draw, x, y, color, arm=2):
    x, y = int(x), int(y)
    for i in range(-arm, arm + 1):
        _px(draw, x + i, y, color, 1)
        _px(draw, x, y + i, color, 1)


def _n(base, density):
    return max(1, round(base * density))


# ── effect layers: init(rng, W, H, density) -> state, draw(draw, state, t, W, H, clock) ──

def init_stars(rng, W, H, d):
    return [(rng.randint(0, W), rng.randint(0, H // 2)) for _ in range(_n(15, d))]


def draw_stars(draw, stars, t, W, H, c):
    for i, (sx, sy) in enumerate(stars):
        if math.sin(c.angle(2.0, t) + i * 0.7) > 0.65:
            _pixel_cross(draw, sx, sy, (255, 255, 220), arm=2)


def init_fireflies(rng, W, H, d):
    return [{"x": rng.randint(20, max(20, W - 20)), "y": rng.randint(H // 4, max(H // 4, H - 20)),
             "phase": rng.uniform(0, TAU), "speed": rng.uniform(0.3, 0.8)} for _ in range(_n(10, d))]


def draw_fireflies(draw, flies, t, W, H, c):
    for f in flies:
        if math.sin(c.angle(1.5, t) + f["phase"]) < 0.15:
            continue
        _px(draw, f["x"] + math.sin(c.angle(f["speed"], t) + f["phase"]) * 3,
            f["y"] + math.cos(c.angle(f["speed"] * 0.7, t)) * 2, (200, 255, 100), 2)


def init_leaves(rng, W, H, d):
    return [{"x": rng.randint(0, W), "y": rng.randint(-H, 0), "speed": rng.uniform(0.5, 1.5),
             "wobble": rng.uniform(0.02, 0.05), "phase": rng.uniform(0, TAU),
             "color": rng.choice([(180, 120, 50), (160, 100, 40), (200, 140, 60)])} for _ in range(_n(12, d))]


def draw_leaves(draw, leaves, t, W, H, c):
    for leaf in leaves:
        _px(draw, leaf["x"] + math.sin(c.angle(leaf["wobble"], t) + leaf["phase"]) * 15,
            (leaf["y"] + c.drift(leaf["speed"] * 20, H + 40, t)) % (H + 40) - 20, leaf["color"], 2)


def init_dust_motes(rng, W, H, d):
    return [{"x": rng.randint(30, max(30, W - 30)), "y": rng.randint(30, max(30, H - 30)),
             "phase": rng.uniform(0, TAU), "speed": rng.uniform(0.2, 0.5), "amp": rng.uniform(2, 6)}
            for _ in range(_n(20, d))]


def draw_dust_motes(draw, motes, t, W, H, c):
    for m in motes:
        if math.sin(c.angle(2.0, t) + m["phase"]) > 0.3:
            _px(draw, m["x"] + math.sin(c.angle(0.3, t) + m["phase"]) * m["amp"],
                m["y"] - c.drift(m["speed"] * 15, H, t) % H, (255, 210, 100), 1)


def init_sparkles(rng, W, H, d):
    return [(rng.randint(W // 4, 3 * W // 4), rng.randint(H // 4, 3 * H // 4), rng.uniform(0, TAU),
             rng.choice([(180, 200, 255), (255, 220, 150), (200, 180, 255)])) for _ in range(_n(10, d))]


def draw_sparkles(draw, sparkles, t, W, H, c):
    for sx, sy, phase, color in sparkles:
        if math.sin(c.angle(1.8, t) + phase) > 0.6:
            _pixel_cross(draw, sx, sy, color, arm=2)


def init_rain(rng, W, H, d):
    return [{"x": rng.randint(0, W), "y": rng.randint(0, H), "speed": rng.uniform(4, 8)} for _ in range(_n(30, d))]


def draw_rain(draw, rain, t, W, H, c):
    for r in rain:
        y = (r["y"] + c.drift(r["speed"] * 20, H, t)) % H
        _px(draw, r["x"], y, (120, 150, 200), 1)
        _px(draw, r["x"], y + 4, (100, 130, 180), 1)


def init_lightning(rng, W, H, d):
    return {"period": rng.uniform(3.0, 5.0), "offset": rng.uniform(0.0, 3.0), "seed": rng.randrange(1 << 30)}


def draw_lightning(draw, s, t, W, H, c):
    period = s["period"]
    strikes_per_loop = None
    if c.period:
        strikes_per_loop = max(1, round(c.period / period))
        period = c.period / strikes_per_loop
    u = t + s["offset"]
    if u % period >= 0.12:  # flash lasts ~2 frames at 15 fps
        return
    strike = int(u // period)
    if strikes_per_loop:
        strike %= strikes_per_loop
    r = random.Random(s["seed"] * 1000003 + strike)
    for x in range(0, W, 4):
        for y in range(0, H // 3, 3):
            if r.random() < 0.12:
                _px(draw, x, y, (255, 255, 240), 2)


def init_bubbles(rng, W, H, d):
    return [{"x": rng.randint(20, max(20, W - 20)), "y": rng.randint(H, H * 2), "speed": rng.uniform(0.3, 0.8),
             "size": rng.choice([1, 2, 2])} for _ in range(_n(15, d))]


def draw_bubbles(draw, bubbles, t, W, H, c):
    for b in bubbles:
        x = b["x"] + math.sin(c.angle(0.5, t) + b["x"]) * 3
        y = b["y"] - c.drift(b["speed"] * 20, H + 40, t) % (H + 40)
        if 0 < y < H:
            _px(draw, x, y, (150, 200, 255), b["size"])


def init_embers(rng, W, H, d):
    return [{"x": rng.randint(0, W), "y": rng.randint(0, H), "speed": rng.uniform(0.3, 0.9),
             "phase": rng.uniform(0, TAU),
             "color": rng.choice([(255, 150, 30), (255, 100, 20), (255, 200, 50)])} for _ in range(_n(18, d))]


def draw_embers(draw, embers, t, W, H, c):
    for e in embers:
        x = e["x"] + math.sin(c.angle(0.4, t) + e["phase"]) * 5
        y = e["y"] - c.drift(e["speed"] * 15, H, t) % H
        if math.sin(c.angle(2.5, t) + e["phase"]) > 0.2:
            _px(draw, x, y, e["color"], 2)


def init_snowflakes(rng, W, H, d):
    return [{"x": rng.randint(0, W), "y": rng.randint(-H, 0), "speed": rng.uniform(0.3, 0.6),
             "wobble": rng.uniform(0.04, 0.09), "size": rng.choice([2, 2, 3])} for _ in range(_n(40, d))]


def draw_snowflakes(draw, flakes, t, W, H, c):
    for f in flakes:
        x = f["x"] + math.sin(c.angle(f["wobble"], t) + f["x"]) * 20
        y = (f["y"] + c.drift(f["speed"] * 8, H + 20, t)) % (H + 20) - 10
        if f["size"] >= 3:
            _pixel_cross(draw, x, y, (230, 235, 255), arm=1)
        else:
            _px(draw, x, y, (230, 235, 255), 2)


def init_neon_pulse(rng, W, H, d):
    return [(rng.randint(0, W), rng.randint(0, H), rng.uniform(0, TAU),
             rng.choice([(255, 0, 200), (0, 255, 255), (255, 50, 150)])) for _ in range(_n(8, d))]


def draw_neon_pulse(draw, points, t, W, H, c):
    for x, y, phase, color in points:
        if math.sin(c.angle(2.5, t) + phase) > 0.5:
            _pixel_cross(draw, x, y, color, arm=3)


def init_heat_shimmer(rng, W, H, d):
    return [{"x": rng.randint(0, W), "y": rng.randint(H // 2, H), "phase": rng.uniform(0, TAU)} for _ in range(_n(12, d))]


def draw_heat_shimmer(draw, points, t, W, H, c):
    for p in points:
        x = p["x"] + math.sin(c.angle(0.8, t) + p["phase"]) * 2
        y = p["y"] + math.sin(c.angle(1.2, t) + p["phase"])
        if abs(math.sin(c.angle(1.5, t) + p["phase"])) > 0.6:
            _px(draw, x, y, (255, 200, 100), 1)


SCENES = {
    "night": ["stars", "fireflies", "leaves"],
    "dusk": ["fireflies", "sparkles"],
    "tavern": ["dust_motes", "sparkles"],
    "indoor": ["dust_motes"],
    "urban": ["rain", "neon_pulse"],
    "nature": ["leaves", "fireflies"],
    "magic": ["sparkles", "fireflies"],
    "storm": ["rain", "lightning"],
    "underwater": ["bubbles", "sparkles"],
    "fire": ["embers", "sparkles"],
    "snow": ["snowflakes", "sparkles"],
    "desert": ["heat_shimmer", "dust_motes"],
}

LAYERS = {
    "stars": (init_stars, draw_stars),
    "fireflies": (init_fireflies, draw_fireflies),
    "leaves": (init_leaves, draw_leaves),
    "dust_motes": (init_dust_motes, draw_dust_motes),
    "sparkles": (init_sparkles, draw_sparkles),
    "rain": (init_rain, draw_rain),
    "lightning": (init_lightning, draw_lightning),
    "bubbles": (init_bubbles, draw_bubbles),
    "embers": (init_embers, draw_embers),
    "snowflakes": (init_snowflakes, draw_snowflakes),
    "neon_pulse": (init_neon_pulse, draw_neon_pulse),
    "heat_shimmer": (init_heat_shimmer, draw_heat_shimmer),
}


def build_layers(scene, size, seed=42, density=1.0):
    """Seeded initial state for each layer of a scene."""
    if scene not in SCENES:
        raise ValueError(f"Unknown scene {scene!r}. Choose from: {sorted(SCENES)}")
    W, H = size
    rng = random.Random(seed)
    return [(LAYERS[name][1], LAYERS[name][0](rng, W, H, density)) for name in SCENES[scene]]


def render_frame(base, layers, t, clock):
    """Pure function of t: copy the base and draw every layer."""
    canvas = base.copy()
    draw = ImageDraw.Draw(canvas)
    W, H = canvas.size
    for draw_fn, state in layers:
        draw_fn(draw, state, t, W, H, clock)
    return canvas


def _ffmpeg(args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def pixel_art_video(base_image, output_path, scene="night", duration=6.0, fps=15, seed=42,
                    export_gif=False, seamless=False, density=1.0, gif_scale=1, crf=18):
    """Overlay a scene's effects on base_image and encode MP4 (+ GIF). Returns (mp4, gif_or_None)."""
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH (brew install ffmpeg / apt install ffmpeg)")
    if fps <= 0 or duration <= 0:
        raise ValueError("fps and duration must be positive")
    n_frames = round(fps * duration)
    if not 1 <= n_frames <= MAX_FRAMES:
        raise ValueError(f"fps*duration must give 1..{MAX_FRAMES} frames, got {n_frames}")
    if not isinstance(gif_scale, int) or gif_scale < 1:
        raise ValueError("gif_scale must be a positive int")

    base = Image.open(base_image).convert("RGB")
    layers = build_layers(scene, base.size, seed=seed, density=density)
    clock = LoopClock(n_frames / fps if seamless else None)
    out_dir = os.path.dirname(os.path.abspath(output_path))
    os.makedirs(out_dir, exist_ok=True)

    gif_path = None
    with tempfile.TemporaryDirectory(prefix="pixelart_frames_") as frames_dir:
        for i in range(n_frames):
            render_frame(base, layers, i / fps, clock).save(os.path.join(frames_dir, f"frame_{i:04d}.png"))
        pattern = os.path.join(frames_dir, "frame_%04d.png")
        # yuv420p needs even dimensions: pad instead of scaling so pixels stay crisp.
        _ffmpeg(["-framerate", str(fps), "-i", pattern, "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf), "-movflags", "+faststart",
                 output_path])
        if export_gif:
            gif_path = os.path.splitext(output_path)[0] + ".gif"
            scale = f"scale=iw/{gif_scale}:ih/{gif_scale}:flags=neighbor," if gif_scale > 1 else ""
            _ffmpeg(["-framerate", str(fps), "-i", pattern, "-vf",
                     f"{scale}split[s0][s1];[s0]palettegen=stats_mode=full[p];[s1][p]paletteuse=dither=none",
                     "-loop", "0", gif_path])
    return output_path, gif_path


def main(argv=None):
    p = argparse.ArgumentParser(description="Overlay looping pixel effects onto an image -> MP4 (+GIF).")
    p.add_argument("base_image", nargs="?")
    p.add_argument("output", nargs="?")
    p.add_argument("--scene", default="night", choices=sorted(SCENES))
    p.add_argument("--duration", type=float, default=6.0, help="seconds (default 6)")
    p.add_argument("--fps", type=int, default=15, help="frames per second (default 15, retro feel)")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--density", type=float, default=1.0, help="particle count multiplier (counts tuned for ~640x480)")
    p.add_argument("--seamless", action="store_true", help="snap all motion so the loop point has no jump")
    p.add_argument("--gif", action="store_true", help="also write a GIF next to the MP4")
    p.add_argument("--gif-scale", type=int, default=1, help="integer downscale for the GIF; use a divisor of the block size")
    p.add_argument("--crf", type=int, default=18)
    p.add_argument("--list", action="store_true", help="list scenes and their layers, then exit")
    args = p.parse_args(argv)

    if args.list:
        for name in sorted(SCENES):
            print(f"{name:11s} {' + '.join(SCENES[name])}")
        return 0
    if not args.base_image or not args.output:
        p.error("base_image and output are required (or use --list)")
    try:
        mp4, gif = pixel_art_video(args.base_image, args.output, scene=args.scene, duration=args.duration,
                                   fps=args.fps, seed=args.seed, export_gif=args.gif, seamless=args.seamless,
                                   density=args.density, gif_scale=args.gif_scale, crf=args.crf)
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {mp4}")
    if gif:
        print(f"Wrote {gif}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
