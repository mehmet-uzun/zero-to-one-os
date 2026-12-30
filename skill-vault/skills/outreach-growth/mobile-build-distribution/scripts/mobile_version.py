#!/usr/bin/env python3
"""mobile_version.py: read and bump mobile app version and build numbers in one place.

Finds every literal version and build number a mobile project carries and keeps them in step:
  Flutter         pubspec.yaml                 version: 1.2.3+45
  Expo            app.json / app.config.json   expo.version, expo.ios.buildNumber, expo.android.versionCode
  Android         [android/]app/build.gradle(.kts)   versionName, versionCode (literal values only)
  iOS             *.xcodeproj/project.pbxproj  MARKETING_VERSION, CURRENT_PROJECT_VERSION
                  Info.plist (XML)             CFBundleShortVersionString, CFBundleVersion (literal values only)
Values computed elsewhere ($(MARKETING_VERSION) in Info.plist, flutterVersionCode in Gradle, app.config.js)
are reported as "computed" and never edited: the source of truth is the file they are read from.
Expo app.json / app.config.json is rewritten as 2-space JSON when it changes; review the diff.

Usage
  python3 mobile_version.py show [--root DIR] [--json]
  python3 mobile_version.py bump [--build | --set-build N] [--version X.Y.Z] [--root DIR] [--write]
      Default is a dry run that prints the plan. --build sets every build number to max(found) + 1.
      --write applies the plan. Exit 0 ok, 1 nothing to change or invalid value, 2 usage error.
  python3 mobile_version.py --self-test

Rules enforced: build numbers are positive integers and never go down; Android versionCode stays at or
below 2100000000; an iOS version is one to three dot-separated integers. Stdlib only, no network, writes
only with --write and only the files listed in the plan.
"""
import json
import os
import re
import sys
import tempfile

MAX_VERSION_CODE = 2100000000
SKIP_DIRS = {"node_modules", "Pods", ".git", "build", "DerivedData", ".gradle", ".dart_tool", "dist", ".expo",
             "vendor", ".symlinks", "ephemeral"}
IOS_VERSION_RE = re.compile(r"^\d+(\.\d+){0,2}$")


class Field:
    """One version-bearing value in one file."""

    def __init__(self, path, kind, name, value, computed=False):
        self.path, self.kind, self.name, self.value, self.computed = path, kind, name, value, computed

    def as_dict(self, root):
        return {"file": os.path.relpath(self.path, root), "kind": self.kind, "field": self.name,
                "value": self.value, "computed": self.computed}


def walk(root, names=None, suffix=None, max_depth=6):
    root_depth = root.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        if dirpath.count(os.sep) - root_depth >= max_depth:
            dirnames[:] = []
        for fn in filenames:
            if (names and fn in names) or (suffix and fn.endswith(suffix)):
                yield os.path.join(dirpath, fn)


def read(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def detect(root):
    fields = []
    pub = os.path.join(root, "pubspec.yaml")
    if os.path.isfile(pub):
        m = re.search(r"(?m)^version:\s*([0-9][\w.\-]*)(?:\+(\d+))?\s*$", read(pub))
        if m:
            fields.append(Field(pub, "flutter", "version", m.group(1)))
            if m.group(2):
                fields.append(Field(pub, "flutter", "build", m.group(2)))
    for name in ("app.json", "app.config.json"):
        p = os.path.join(root, name)
        if os.path.isfile(p):
            try:
                data = json.loads(read(p))
            except ValueError:
                continue
            expo = data.get("expo", data) if isinstance(data, dict) else {}
            if isinstance(expo, dict):
                if "version" in expo:
                    fields.append(Field(p, "expo", "expo.version", str(expo["version"])))
                if isinstance(expo.get("ios"), dict) and "buildNumber" in expo["ios"]:
                    fields.append(Field(p, "expo", "expo.ios.buildNumber", str(expo["ios"]["buildNumber"])))
                if isinstance(expo.get("android"), dict) and "versionCode" in expo["android"]:
                    fields.append(Field(p, "expo", "expo.android.versionCode", str(expo["android"]["versionCode"])))
    for p in (os.path.join(root, "app.config.js"), os.path.join(root, "app.config.ts")):
        if os.path.isfile(p):
            fields.append(Field(p, "expo", "dynamic config", "edit by hand", computed=True))
    for rel in ("android/app/build.gradle", "android/app/build.gradle.kts", "app/build.gradle", "app/build.gradle.kts"):
        p = os.path.join(root, rel)
        if not os.path.isfile(p):
            continue
        try:
            text = read(p)
        except (OSError, UnicodeDecodeError):
            continue
        m = re.search(r"\bversionCode\s*(?:=\s*)?(\S+)", text)
        if m:
            literal = re.fullmatch(r"\d+", m.group(1))
            fields.append(Field(p, "android", "versionCode", m.group(1), computed=not literal))
        m = re.search(r"\bversionName\s*(?:=\s*)?(\"[^\"]*\"|'[^']*'|\S+)", text)
        if m:
            literal = m.group(1)[:1] in "\"'"
            fields.append(Field(p, "android", "versionName", m.group(1).strip("\"'"), computed=not literal))
    for p in walk(root, names={"project.pbxproj"}):
        try:
            text = read(p)
        except (OSError, UnicodeDecodeError):
            continue
        for key, name in (("MARKETING_VERSION", "MARKETING_VERSION"), ("CURRENT_PROJECT_VERSION", "CURRENT_PROJECT_VERSION")):
            vals = sorted(set(v.strip().strip('"') for v in re.findall(r"\b%s\s*=\s*([^;]+);" % key, text)))
            for v in vals:
                fields.append(Field(p, "ios", name, v, computed=v.startswith("$")))
    for p in walk(root, names={"Info.plist"}):
        if "/Pods/" in p or ".app/" in p or ".appex/" in p:
            continue
        try:
            text = read(p) if _is_xml(p) else ""
        except (OSError, UnicodeDecodeError):
            continue
        for key in ("CFBundleShortVersionString", "CFBundleVersion"):
            m = re.search(r"<key>%s</key>\s*<string>([^<]*)</string>" % key, text)
            if m:
                fields.append(Field(p, "ios", key, m.group(1), computed=m.group(1).startswith("$")))
    return fields


def _is_xml(path):
    try:
        with open(path, "rb") as fh:
            return not fh.read(8).startswith(b"bplist")
    except OSError:
        return False


BUILD_FIELDS = {"build", "expo.ios.buildNumber", "expo.android.versionCode", "versionCode", "CURRENT_PROJECT_VERSION",
                "CFBundleVersion"}
VERSION_FIELDS = {"version", "expo.version", "versionName", "MARKETING_VERSION", "CFBundleShortVersionString"}


def plan(fields, build=None, version=None):
    """Return ([(field, new_value)], [errors])."""
    changes, errors = [], []
    for f in fields:
        if f.computed:
            continue
        if build is not None and f.name in BUILD_FIELDS:
            if not re.fullmatch(r"\d+", f.value):
                errors.append("%s %s is not an integer (%s); fix it by hand" % (f.path, f.name, f.value))
                continue
            if build < int(f.value):
                errors.append("%s %s would go down (%s -> %d)" % (f.path, f.name, f.value, build))
                continue
            if f.kind == "android" or f.name == "expo.android.versionCode":
                if build > MAX_VERSION_CODE:
                    errors.append("versionCode %d exceeds %d" % (build, MAX_VERSION_CODE))
                    continue
            if str(build) != f.value:
                changes.append((f, str(build)))
        if version is not None and f.name in VERSION_FIELDS:
            if f.kind == "ios" and not IOS_VERSION_RE.match(version):
                errors.append("iOS version must be 1-3 dot-separated integers, got %s" % version)
                continue
            if version != f.value:
                changes.append((f, version))
    return changes, errors


def apply(changes):
    by_file = {}
    for f, new in changes:
        by_file.setdefault(f.path, []).append((f, new))
    for path, items in by_file.items():
        text = read(path)
        for f, new in items:
            text = replace_one(text, f, new)
        tmp = path + ".tmp-mv"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)


def replace_one(text, f, new):
    if f.kind == "flutter":
        def sub(m):
            ver, bld = m.group(1), m.group(2)
            if f.name == "version":
                ver = new
            else:
                bld = new
            return "version: %s%s" % (ver, ("+" + bld) if bld else "")
        return re.sub(r"(?m)^version:\s*([0-9][\w.\-]*)(?:\+(\d+))?", sub, text, count=1)
    if f.kind == "expo":
        data = json.loads(text)
        expo = data.get("expo", data)
        if f.name == "expo.version":
            expo["version"] = new
        elif f.name == "expo.ios.buildNumber":
            expo["ios"]["buildNumber"] = new
        else:
            expo["android"]["versionCode"] = int(new)
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if f.kind == "android":
        if f.name == "versionCode":
            return re.sub(r"(\bversionCode\s*(?:=\s*)?)\d+", lambda m: m.group(1) + new, text, count=1)
        return re.sub(r"(\bversionName\s*(?:=\s*)?)([\"'])[^\"']*([\"'])",
                      lambda m: m.group(1) + m.group(2) + new + m.group(3), text, count=1)
    if f.name in ("MARKETING_VERSION", "CURRENT_PROJECT_VERSION"):
        pat = r"(\b%s\s*=\s*)\"?%s\"?;" % (f.name, re.escape(f.value))
        return re.sub(pat, lambda m: m.group(1) + new + ";", text)
    return re.sub(r"(<key>%s</key>\s*<string>)%s(</string>)" % (f.name, re.escape(f.value)),
                  lambda m: m.group(1) + new + m.group(2), text, count=1)


def _opt(args, name):
    if name in args:
        i = args.index(name)
        if i + 1 >= len(args):
            raise SystemExit("missing value for %s" % name)
        val = args[i + 1]
        del args[i:i + 2]
        return val
    return None


def main(argv):
    args = list(argv)
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args else 2
    if args[0] == "--self-test":
        return self_test()
    cmd = args.pop(0)
    root = os.path.abspath(_opt(args, "--root") or os.getcwd())
    fields = detect(root)
    if cmd == "show":
        if "--json" in args:
            print(json.dumps([f.as_dict(root) for f in fields], indent=2))
        else:
            if not fields:
                print("no version fields found under %s" % root)
            for f in fields:
                print("%-8s %-40s %-28s %s%s" % (f.kind, os.path.relpath(f.path, root), f.name, f.value,
                                                 "  (computed, not edited)" if f.computed else ""))
            eas = os.path.join(root, "eas.json")
            if os.path.isfile(eas) and '"remote"' in read(eas):
                print("note: eas.json uses appVersionSource remote; EAS owns the build numbers")
        return 0
    if cmd == "bump":
        set_build = _opt(args, "--set-build")
        version = _opt(args, "--version")
        write = "--write" in args
        build = None
        if set_build is not None:
            if not re.fullmatch(r"\d+", set_build):
                print("--set-build needs a positive integer", file=sys.stderr)
                return 2
            build = int(set_build)
        elif "--build" in args:
            nums = [int(f.value) for f in fields if f.name in BUILD_FIELDS and not f.computed and f.value.isdigit()]
            build = (max(nums) + 1) if nums else 1
        if build is None and version is None:
            print("nothing to do: pass --build, --set-build N or --version X.Y.Z", file=sys.stderr)
            return 2
        changes, errors = plan(fields, build, version)
        for e in errors:
            print("error: %s" % e, file=sys.stderr)
        for f, new in changes:
            print("%s  %s: %s -> %s" % (os.path.relpath(f.path, root), f.name, f.value, new))
        for f in fields:
            if f.computed:
                print("skip (computed): %s %s = %s" % (os.path.relpath(f.path, root), f.name, f.value))
        if errors or not changes:
            if not changes and not errors:
                print("no change needed")
            return 1
        if write:
            apply(changes)
            print("written: %d change(s)" % len(changes))
        else:
            print("dry run: re-run with --write to apply")
        return 0
    print("unknown command %s" % cmd, file=sys.stderr)
    return 2


def self_test():
    failures = []

    def check(name, cond):
        print("%s %s" % ("PASS" if cond else "FAIL", name))
        if not cond:
            failures.append(name)

    with tempfile.TemporaryDirectory(prefix="mobile-version-") as tmp:
        def write(rel, text):
            p = os.path.join(tmp, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(text)
            return p

        pub = write("flutter/pubspec.yaml", "name: acme\nversion: 1.4.0+41\n")
        write("flutter/android/app/build.gradle", "android {\n  defaultConfig {\n    versionCode flutterVersionCode.toInteger()\n"
              "    versionName flutterVersionName\n  }\n}\n")
        f = detect(os.path.join(tmp, "flutter"))
        check("flutter fields", [(x.name, x.value) for x in f if not x.computed] == [("version", "1.4.0"), ("build", "41")])
        check("flutter gradle reported as computed", any(x.computed and x.name == "versionCode" for x in f))
        changes, errors = plan(f, build=42, version="1.4.1")
        apply(changes)
        check("flutter bump written", "version: 1.4.1+42" in read(pub) and not errors)

        app = write("expo/app.json", json.dumps({"expo": {"version": "2.0.0", "ios": {"buildNumber": "7"},
                                                            "android": {"versionCode": 9}}}, indent=2))
        f = detect(os.path.join(tmp, "expo"))
        changes, errors = plan(f, build=10)
        check("expo build would go down for none, up for both", not errors and len(changes) == 2)
        apply(changes)
        data = json.loads(read(app))["expo"]
        check("expo types kept", data["ios"]["buildNumber"] == "10" and data["android"]["versionCode"] == 10)

        kts = write("native/app/build.gradle.kts", "android {\n  defaultConfig {\n    versionCode = 120\n"
                    "    versionName = \"3.2.0\"\n  }\n}\n")
        pbx = write("native/ios/Acme.xcodeproj/project.pbxproj",
                    "\t\t\t\tCURRENT_PROJECT_VERSION = 118;\n\t\t\t\tMARKETING_VERSION = 3.2.0;\n"
                    "\t\t\t\tCURRENT_PROJECT_VERSION = 118;\n\t\t\t\tMARKETING_VERSION = 3.2.0;\n")
        plist = write("native/ios/Acme/Info.plist",
                      "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<plist version=\"1.0\"><dict>\n"
                      "<key>CFBundleShortVersionString</key>\n<string>$(MARKETING_VERSION)</string>\n"
                      "<key>CFBundleVersion</key>\n<string>$(CURRENT_PROJECT_VERSION)</string>\n</dict></plist>\n")
        root = os.path.join(tmp, "native")
        f = detect(root)
        nums = [int(x.value) for x in f if x.name in BUILD_FIELDS and not x.computed]
        check("native max build", max(nums) == 120)
        check("plist references are computed", all(x.computed for x in f if x.path == plist))
        changes, errors = plan(f, build=121, version="3.3.0")
        apply(changes)
        check("gradle kts bumped", "versionCode = 121" in read(kts) and "versionName = \"3.3.0\"" in read(kts))
        check("pbxproj all configs bumped", read(pbx).count("CURRENT_PROJECT_VERSION = 121;") == 2
              and read(pbx).count("MARKETING_VERSION = 3.3.0;") == 2)
        check("plist untouched", "$(CURRENT_PROJECT_VERSION)" in read(plist))
        _, errors = plan(detect(root), build=5)
        check("going down is refused", bool(errors))
        _, errors = plan(detect(root), version="3.3.0.1")
        check("4-part iOS version refused", any("iOS version" in e for e in errors))
        _, errors = plan(detect(root), build=MAX_VERSION_CODE + 1)
        check("versionCode ceiling enforced", any("exceeds" in e for e in errors))
        os.makedirs(os.path.join(tmp, "native/ios/Widget"), exist_ok=True)
        with open(os.path.join(tmp, "native/ios/Widget/Info.plist"), "wb") as fh:
            fh.write(b"bplist00\xd1\x01\x02\xff\xfe")
        check("binary plist skipped without error", isinstance(detect(root), list))
        rc = main(["bump", "--build", "--root", root])
        check("dry run exits 0 and writes nothing", rc == 0 and "versionCode = 121" in read(kts))
    print("%d failure(s)" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
