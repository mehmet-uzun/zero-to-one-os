#!/usr/bin/env python3
"""Desktop screenshot helper: full screen, region, one window, an app's windows, active window.

macOS uses screencapture plus small Swift helpers for window ids; Linux uses scrot,
gnome-screenshot or ImageMagick import; Windows uses take_screenshot.ps1.
It never activates or raises an app: windows must already be on screen.
Prints one saved path per capture.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PERM_SWIFT = HERE / "macos_permissions.swift"
WINDOW_SWIFT = HERE / "macos_window_info.swift"
DISPLAY_SWIFT = HERE / "macos_display_info.swift"


def parse_region(value: str) -> tuple[int, int, int, int]:
    try:
        x, y, w, h = (int(p) for p in value.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("region must be four integers: x,y,w,h") from None
    if w <= 0 or h <= 0:
        raise argparse.ArgumentTypeError("region width and height must be positive")
    return x, y, w, h


def stamp() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def default_dir(system: str) -> Path:
    home = Path.home()
    if system == "Darwin":
        out = subprocess.run(["defaults", "read", "com.apple.screencapture", "location"],
                             capture_output=True, text=True, check=False).stdout.strip()
        return Path(out).expanduser() if out else home / "Desktop"
    for sub in ("Pictures/Screenshots", "Pictures"):
        if (home / sub).exists():
            return home / sub
    return home


def resolve_output(path: str | None, mode: str, fmt: str, system: str) -> Path:
    name = f"screenshot-{stamp()}.{fmt}"
    if path:
        p = Path(path).expanduser()
        if p.is_dir() or path.endswith(("/", "\\")):
            p.mkdir(parents=True, exist_ok=True)
            p = p / name
        elif p.suffix == "":
            p = p.with_suffix(f".{fmt}")
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    if mode == "temp":
        return Path(tempfile.gettempdir()) / f"shot-{stamp()}.{fmt}"
    d = default_dir(system)
    d.mkdir(parents=True, exist_ok=True)
    return d / name


def multi(base: Path, suffixes: list[str]) -> list[Path]:
    if len(suffixes) <= 1:
        return [base]
    return [base.with_name(f"{base.stem}-{s}{base.suffix}") for s in suffixes]


def run(cmd: list[str]) -> None:
    try:
        subprocess.run(cmd, check=True)
    except FileNotFoundError:
        raise SystemExit(f"required command not found: {cmd[0]}") from None
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"command failed ({exc.returncode}): {' '.join(cmd)}") from None


def swift_json(script: Path, extra: list[str] | None = None) -> dict:
    cache = Path(tempfile.gettempdir()) / "swift-module-cache"
    cache.mkdir(parents=True, exist_ok=True)
    cmd = ["swift", "-module-cache-path", str(cache), str(script), *(extra or [])]
    try:
        proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    except FileNotFoundError:
        raise SystemExit("swift not found; install the Xcode command line tools") from None
    except subprocess.CalledProcessError as exc:
        raise SystemExit((exc.stderr or exc.stdout or "swift helper failed").strip()) from None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"swift helper returned invalid JSON: {proc.stdout.strip()}") from None


def mac_permission() -> None:
    if swift_json(PERM_SWIFT).get("screenCapture"):
        return
    subprocess.run(["bash", str(HERE / "ensure_macos_permissions.sh")], check=False)
    if not swift_json(PERM_SWIFT).get("screenCapture"):
        raise SystemExit("Screen Recording permission is required; enable it in System Settings and retry")


def mac_windows(args: argparse.Namespace, listing: bool) -> dict:
    flags: list[str] = []
    if args.active_window:
        flags.append("--frontmost")
    if args.app:
        flags += ["--app", args.app]
    if args.window_name:
        flags += ["--window-name", args.window_name]
    if listing:
        flags.append("--list")
    return swift_json(WINDOW_SWIFT, flags)


def mac_capture(fmt: str, out: Path, *, window: int | None = None, display: int | None = None,
                region: tuple[int, int, int, int] | None = None, interactive: bool = False) -> None:
    cmd = ["screencapture", "-x", f"-t{fmt}"]
    if interactive:
        cmd.append("-i")
    if display is not None:
        cmd.append(f"-D{display}")
    if window is not None:
        cmd.append(f"-l{window}")
    elif region:
        cmd.append("-R{},{},{},{}".format(*region))
    cmd.append(str(out))
    run(cmd)


def linux_capture(args: argparse.Namespace, out: Path) -> None:
    scrot, gnome, imp = shutil.which("scrot"), shutil.which("gnome-screenshot"), shutil.which("import")
    if args.region:
        x, y, w, h = args.region
        if scrot:
            return run(["scrot", "-a", f"{x},{y},{w},{h}", str(out)])
        if imp:
            return run(["import", "-window", "root", "-crop", f"{w}x{h}+{x}+{y}", str(out)])
        raise SystemExit("region capture needs scrot or ImageMagick import")
    if args.window_id is not None:
        if imp:
            return run(["import", "-window", str(args.window_id), str(out)])
        raise SystemExit("window-id capture needs ImageMagick import")
    if args.active_window:
        if scrot:
            return run(["scrot", "-u", str(out)])
        if gnome:
            return run(["gnome-screenshot", "-w", "-f", str(out)])
        raise SystemExit("active-window capture needs scrot or gnome-screenshot")
    if scrot:
        return run(["scrot", str(out)])
    if gnome:
        return run(["gnome-screenshot", "-f", str(out)])
    if imp:
        return run(["import", "-window", "root", str(out)])
    raise SystemExit("no supported tool found (scrot, gnome-screenshot, import)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--path", help="output file or directory; overrides --mode")
    ap.add_argument("--mode", choices=("default", "temp"), default="default",
                    help="default: OS screenshot folder; temp: temp dir (for your own inspection)")
    ap.add_argument("--format", default="png")
    ap.add_argument("--app", help="macOS: capture all on-screen windows whose owner matches this name")
    ap.add_argument("--window-name", help="macOS: window title substring")
    ap.add_argument("--list-windows", action="store_true", help="macOS: list matching window ids, no capture")
    ap.add_argument("--region", type=parse_region, help="x,y,w,h in pixels")
    ap.add_argument("--window-id", type=int)
    ap.add_argument("--active-window", action="store_true")
    ap.add_argument("--interactive", action="store_true", help="user picks the area (macOS)")
    a = ap.parse_args()

    targets = [bool(a.region), a.window_id is not None, a.active_window,
               bool(a.app or a.window_name), a.interactive]
    if sum(targets) > 1:
        raise SystemExit("choose one target: --region, --window-id, --active-window, --app/--window-name or --interactive")

    system = platform.system()
    if system == "Windows":
        raise SystemExit("on Windows run take_screenshot.ps1 with PowerShell")
    if system != "Darwin" and (a.app or a.window_name or a.list_windows):
        raise SystemExit("--app, --window-name and --list-windows are macOS only")

    windows: list[int] = []
    displays: list[int] = []
    if system == "Darwin":
        mac_permission()
        if a.list_windows:
            for w in mac_windows(a, True).get("windows") or []:
                b = w.get("bounds") or {}
                print(f"{w['id']}\t{w['owner']}\t{w.get('name', '')}\t{b.get('width')}x{b.get('height')}+{b.get('x')}+{b.get('y')}")
            return
        if a.window_id is not None:
            windows = [a.window_id]
        elif a.app or a.window_name or a.active_window:
            data = mac_windows(a, not a.active_window)
            if a.active_window:
                sel = (data.get("selected") or {}).get("id")
                windows = [int(sel)] if sel is not None else []
            else:
                windows = [int(w["id"]) for w in (data.get("windows") or [])]
            if not windows:
                raise SystemExit("no matching on-screen window; try --list-windows (the window must be visible)")
        elif not a.region and not a.interactive:
            displays = [int(i) for i in swift_json(DISPLAY_SWIFT).get("displays") or [1]]

    out = resolve_output(a.path, a.mode, a.format, system)

    if system == "Darwin":
        if windows:
            paths = multi(out, [f"w{i}" for i in windows])
            for wid, p in zip(windows, paths):
                mac_capture(a.format, p, window=wid)
        elif len(displays) > 1:
            paths = multi(out, [f"d{i}" for i in displays])
            for did, p in zip(displays, paths):
                mac_capture(a.format, p, display=did)
        else:
            paths = [out]
            mac_capture(a.format, out, region=a.region, interactive=a.interactive)
    elif system == "Linux":
        linux_capture(a, out)
        paths = [out]
    else:
        raise SystemExit(f"unsupported platform: {system}")
    for p in paths:
        print(p)


if __name__ == "__main__":
    main()
