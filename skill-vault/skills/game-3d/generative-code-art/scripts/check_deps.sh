#!/usr/bin/env bash
# Report which optional tools for generative-code-art are available. Read-only; installs nothing.
# Usage: bash scripts/check_deps.sh

set -uo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
ok()   { printf '[ok]   %s\n' "$1"; }
miss() { printf '[miss] %s\n       %s\n' "$1" "$2"; }

echo "== Sketch path (A): browser + p5.js from CDN; below is only for headless export =="
if command -v node >/dev/null 2>&1; then ok "node $(node -v)"; else miss "node" "needed for headless export: https://nodejs.org or a package manager"; fi
if command -v node >/dev/null 2>&1 && node -e "require.resolve('puppeteer')" >/dev/null 2>&1; then
  ok "puppeteer (resolvable from $(pwd))"
else
  miss "puppeteer" "npm install puppeteer   (in the folder you run export-frames.js from)"
fi
if command -v ffmpeg >/dev/null 2>&1; then ok "ffmpeg $(ffmpeg -version 2>/dev/null | head -1 | awk '{print $3}')"; else miss "ffmpeg" "brew install ffmpeg | apt install ffmpeg  (MP4/GIF encoding)"; fi

echo "== Poster (B) and pixel (C) paths =="
if command -v python3 >/dev/null 2>&1; then
  ok "python3 $(python3 --version 2>&1 | awk '{print $2}')"
  if python3 -c "import PIL" >/dev/null 2>&1; then ok "Pillow $(python3 -c 'import PIL; print(PIL.__version__)')"; else miss "Pillow" "python3 -m pip install Pillow"; fi
else
  miss "python3" "install Python 3.9+"
fi
if command -v ffprobe >/dev/null 2>&1; then ok "ffprobe (video verification)"; else miss "ffprobe" "ships with ffmpeg"; fi
n=$(ls "$HERE"/fonts/*.ttf 2>/dev/null | wc -l | tr -d ' ')
if [[ "$n" -gt 0 ]]; then ok "$n bundled OFL fonts in fonts/"; else miss "fonts" "fonts/ folder is empty"; fi
