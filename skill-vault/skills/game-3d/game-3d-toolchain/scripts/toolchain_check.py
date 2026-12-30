#!/usr/bin/env python3
"""Read-only readiness check for the Meshy -> Blender -> Unity toolchain.

Usage: python3 toolchain_check.py [--json] [--unity-project PATH] [--blender-port 9876]
                                   [--unity-bin PATH]
Exit 0 when every tool is ready, 1 otherwise. Never reads credential contents,
never starts an application, never calls a paid API.
"""
import argparse, json, os, shutil, socket, subprocess, sys
from pathlib import Path

NEXT = {
    "blender": "Open Blender with the MCP add-on enabled and press Start in its preferences "
               "(or launch it with --online-mode); the bridge listens on 127.0.0.1:{port}.",
    "unity-missing": "Install the Unity CLI (Unity Hub > Install CLI); it lands in ~/.unity/bin/unity.",
    "unity-editor": "Open the project in Unity 6+ with the com.unity.pipeline package "
                    "(unity pipeline install), then wait for state 'ready' in `unity status`.",
    "unity-license": "If the Editor exits at once, activate a license: unity license activate --personal.",
    "meshy": "Sign in once: npm exec --yes --package=meshy-cli@0.4.0 -- meshy auth login --device "
             "(browser approval stays with the user).",
}


def check_blender(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1.5):
            return {"status": "ready", "detail": f"bridge listening on 127.0.0.1:{port}", "next": ""}
    except OSError:
        return {"status": "down", "detail": f"nothing listening on 127.0.0.1:{port}",
                "next": NEXT["blender"].format(port=port)}


def find_unity(explicit):
    if explicit:
        return explicit if Path(explicit).is_file() else None
    found = shutil.which("unity")
    if found:
        return found
    default = Path.home() / ".unity" / "bin" / "unity"
    return str(default) if default.is_file() else None


def check_unity(binary, project):
    if not binary:
        return {"status": "missing", "detail": "unity CLI not found", "next": NEXT["unity-missing"]}
    try:
        out = subprocess.run([binary, "--no-banner", "status", "--json"], capture_output=True,
                             text=True, timeout=30).stdout
        data = json.loads(out)
    except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
        return {"status": "error", "detail": f"unity status failed: {type(exc).__name__}",
                "next": NEXT["unity-editor"]}
    instances = (data.get("data") or {}).get("instances") or []
    if project:
        want = os.path.realpath(project)
        instances = [i for i in instances if os.path.realpath(i.get("projectPath") or i.get("project") or "") == want]
        if not instances:
            return {"status": "no-editor-for-project", "detail": f"no Editor open for {project}",
                    "next": NEXT["unity-editor"]}
    if not instances:
        return {"status": "no-editor", "detail": "no Unity Editor connected",
                "next": NEXT["unity-editor"] + " " + NEXT["unity-license"]}
    ready = [i for i in instances if i.get("state") == "ready"]
    pick = (ready or instances)[0]
    detail = f"{pick.get('projectPath') or pick.get('project')} ({pick.get('editorVersion') or pick.get('version')})"
    if ready:
        return {"status": "ready", "detail": detail, "next": ""}
    return {"status": pick.get("state") or "unknown", "detail": detail,
            "next": "Editor found but not ready: wait for import or compile to finish, fix Safe Mode "
                    "compile errors, then re-run. " + NEXT["unity-editor"]}


def check_meshy():
    if os.environ.get("MESHY_API_KEY"):
        return {"status": "signed-in", "detail": "MESHY_API_KEY is set (value not read)", "next": ""}
    # same lookup order as meshy-cli 0.4.0: explicit file, config dir, default
    if os.environ.get("MESHY_CREDENTIALS_PATH"):
        cred = Path(os.environ["MESHY_CREDENTIALS_PATH"]).expanduser()
    elif os.environ.get("MESHY_CONFIG_DIR"):
        cred = Path(os.environ["MESHY_CONFIG_DIR"]).expanduser() / "credentials.json"
    else:
        cred = Path.home() / ".config" / "meshy" / "credentials.json"
    if cred.is_file():
        return {"status": "signed-in", "detail": "CLI session file present (not verified, contents not read)",
                "next": ""}
    return {"status": "signed-out", "detail": "no Meshy session or key", "next": NEXT["meshy"]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--unity-project")
    ap.add_argument("--unity-bin")
    ap.add_argument("--blender-port", type=int, default=9876)
    args = ap.parse_args(argv)
    result = {
        "blender": check_blender(args.blender_port),
        "unity": check_unity(find_unity(args.unity_bin), args.unity_project),
        "meshy": check_meshy(),
    }
    ok = all(v["status"] in ("ready", "signed-in") for v in result.values())
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for tool, v in result.items():
            print(f"{tool:8} {v['status']:24} {v['detail']}")
            if v["next"]:
                print(f"{'':8} next: {v['next']}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
