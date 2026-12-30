# Pixel art (path C): photo to retro pixels, optional looping video

Two scripts: `scripts/pixel_art.py` (image -> pixel-art PNG) and `scripts/pixel_art_video.py` (pixel-art PNG -> MP4, optional GIF). Both are importable and runnable; `scripts/verify_pixel_art.py` checks the result. Requires Pillow; ffmpeg only for video.

## Contents

- [Asking about style](#asking-about-style)
- [Pipeline](#pipeline)
- [Presets](#presets)
- [Palettes](#palettes)
- [Scenes (video)](#scenes-video)
- [Seamless loops](#seamless-loops)
- [Commands](#commands)
- [Verification](#verification)
- [Pitfalls](#pitfalls)

## Asking about style

Presets look very different, so confirm the style before generating, but ask at most twice:

1. Style. If the user named an era or look ("80s arcade", "handheld green", "fantasy console"), use the matching preset without asking. Otherwise offer 4 options picked for the request. Default set:
   - arcade: bold, chunky 80s cabinet feel (16 colors, 8 px)
   - nes: 8-bit console hardware palette (55 colors, 8 px)
   - gameboy: 4-shade green handheld
   - snes: cleaner 16-bit look (32 colors, 4 px)
2. Scene, only if video or GIF is wanted or would clearly help: night (stars, fireflies, leaves), urban (rain, neon pulse), snow, or skip.

If the message already names both style and scene, ask nothing.

## Pipeline

1. Enhance contrast, color and sharpness (stronger for smaller palettes; mono presets set color to 0).
2. Posterize to `posterize_bits` per channel to simplify tonal regions.
3. Downscale by `block` with nearest neighbor (hard pixels).
4. Quantize with Floyd-Steinberg dithering against a named palette or an adaptive N-color palette.
5. Upscale with nearest neighbor to `(w // block * block, h // block * block)`, so every block is uniform (up to block-1 edge pixels are dropped).

Quantize after the downscale: dithering then aligns with the final pixel grid instead of being spent on detail that disappears. Named palettes are padded to PIL's 256 entries with their own first color, so no foreign color (such as black) can appear.

## Presets

| Preset | Look | Palette | Block |
|---|---|---|---|
| `arcade` | 80s arcade cabinet | adaptive 16 | 8 |
| `snes` | 16-bit console | adaptive 32 | 4 |
| `nes` | 8-bit console | `NES` (55) | 8 |
| `gameboy` | green handheld | `GAMEBOY_ORIGINAL` (4) | 8 |
| `gameboy_pocket` | grey handheld | `GAMEBOY_POCKET` (4) | 8 |
| `pico8` | fantasy console | `PICO_8` (16) | 6 |
| `c64` | 8-bit home computer | `C64` (16) | 8 |
| `apple2` | hi-res 6-color home computer | `APPLE_II_HI` (6) | 10 |
| `teletext` | broadcast teletext | `TELETEXT` (8) | 10 |
| `desktop_paint` | classic desktop paint program | `MICROSOFT_WINDOWS_PAINT` (24) | 8 |
| `mono_green` | green phosphor CRT | `MONO_GREEN` (2) | 6 |
| `mono_amber` | amber CRT | `MONO_AMBER` (2) | 6 |
| `neon` | cyberpunk, vaporwave | `NEON_CYBER` (10) | 6 |
| `pastel` | soft pastel | `PASTEL_DREAM` (10) | 6 |

Any preset field can be overridden: `--palette PICO_8 --block 6`, or `pixel_art(..., preset="snes", palette="PICO_8", block=6, contrast=1.4)`. `--palette 24` gives an adaptive 24-color palette.

## Palettes

28 named palettes in `scripts/palettes.py` (`python3 scripts/palettes.py` lists them). Names are case-sensitive.

Era hardware (18): `NES` 55, `C64` 16, `COMMODORE_64` 16 (alternate values), `ZX_SPECTRUM` 8, `APPLE_II_LO` 16 (15 distinct), `APPLE_II_HI` 6, `GAMEBOY_ORIGINAL` 4, `GAMEBOY_POCKET` 4, `GAMEBOY_VIRTUALBOY` 4 (red), `PICO_8` 16, `TELETEXT` 8, `CGA_MODE4_PAL1` 4, `MSX` 15, `MICROSOFT_WINDOWS_16` 16, `MICROSOFT_WINDOWS_PAINT` 24, `MONO_BW` 2, `MONO_AMBER` 2, `MONO_GREEN` 2.

Artistic (10 colors each): `PASTEL_DREAM`, `NEON_CYBER`, `RETRO_WARM`, `OCEAN_DEEP`, `FOREST_MOSS`, `SUNSET_FIRE`, `ARCTIC_ICE`, `VINTAGE_ROSE`, `EARTH_CLAY`, `ELECTRIC_VIOLET`.

## Scenes (video)

| Scene | Layers |
|---|---|
| `night` | stars + fireflies + leaves |
| `dusk` | fireflies + sparkles |
| `tavern` | dust motes + sparkles |
| `indoor` | dust motes |
| `urban` | rain + neon pulse |
| `nature` | leaves + fireflies |
| `magic` | sparkles + fireflies |
| `storm` | rain + lightning |
| `underwater` | bubbles + sparkles |
| `fire` | embers + sparkles |
| `snow` | snowflakes + sparkles |
| `desert` | heat shimmer + dust motes |

Each frame copies the base image and draws every layer from a seeded initial state and the frame time only (no per-frame mutation), so the same `--seed` gives identical frames and any frame can be rendered alone. Particle counts are tuned for about 640x480; scale with `--density` (for example 2-4 on a 1920 px image).

## Seamless loops

Without `--seamless`, drifts and pulses run at their natural speeds and the last frame does not meet the first (fine for MP4 played once). With `--seamless`, a loop clock snaps every pulse to a whole number of cycles and every drift to a whole number of wraps per loop, so the frame after the last equals frame 0. Trade-off: very slow drifts (snow, leaves) speed up to at least one wrap per loop; use a longer `--duration` (8-12 s) to keep them gentle.

## Commands

```bash
python3 scripts/pixel_art.py --list
python3 scripts/pixel_art.py photo.jpg out/pixel.png --preset nes
python3 scripts/pixel_art.py photo.jpg out/pixel.png --preset snes --palette PICO_8 --block 6
python3 scripts/pixel_art_video.py out/pixel.png out/scene.mp4 --scene night --duration 6 --fps 15 --seed 7 --gif
python3 scripts/pixel_art_video.py out/pixel.png out/scene.mp4 --scene snow --duration 10 --seamless --gif --gif-scale 2
```

```python
import sys; sys.path.insert(0, "<skill>/scripts")
from pixel_art import pixel_art
from pixel_art_video import pixel_art_video
pixel_art("photo.jpg", "out/pixel.png", preset="gameboy")
pixel_art_video("out/pixel.png", "out/scene.mp4", scene="urban", duration=6, fps=15, seed=7, export_gif=True, seamless=True)
```

MP4: libx264, yuv420p, CRF 18, odd sizes padded to even (pixels are not resampled). GIF: palette generated from the frames, no dithering (keeps flat pixel colors), loops forever; `--gif-scale N` downsizes by an integer factor with nearest neighbor (choose a divisor of the block size so blocks stay square and uniform).

## Verification

```bash
python3 scripts/verify_pixel_art.py out/pixel.png --block 8 --palette NES        # colors in palette, count <= palette size, uniform blocks
python3 scripts/verify_pixel_art.py out/pixel.png --block 4 --max-colors 32      # adaptive presets
python3 scripts/verify_pixel_art.py --video out/scene.mp4 --frames 90            # valid stream, exact frame count (fps * duration)
```

Then look at the image at 100%: square blocks of the preset size, readable subject, no stripes on smooth areas.

## Pitfalls

- Sources under about 100 px wide collapse under 8-10 px blocks; upscale the source first or use a smaller block.
- `block` and an adaptive `palette` must be positive integers; named palettes are case-sensitive (`PICO_8`, not `pico8`; presets are lowercase).
- Mono presets desaturate on purpose; overriding `color` back up on a 2-color palette makes stripes on smooth regions.
- Faces and fine detail need a smaller block (4-6) or a crop; large flat areas suit 8-10.
- Lightning strikes every 3-5 s and each flash lasts 0.12 s (about 2 frames at 15 fps). Without `--seamless` a clip shorter than about 5 s may contain no strike; `--seamless` guarantees at least one per loop.
- Never more than two style questions in a row.
