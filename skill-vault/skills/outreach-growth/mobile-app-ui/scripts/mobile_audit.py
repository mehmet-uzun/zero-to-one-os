#!/usr/bin/env python3
"""Static mobile UI audit for React Native, Flutter, SwiftUI and Jetpack Compose code.

Line-based heuristics, standard library only. Every finding carries a confidence label:

  tool-verified      the offending pattern is present at the reported line and the
                     problem follows directly from the code (still read the line)
  needs-device-test  the code suggests a problem whose user impact must be confirmed
                     on a real device (size, smoothness, scaling)
  assumption         inferred from the absence of a pattern; may be handled elsewhere

Usage:
  python3 mobile_audit.py <file-or-dir> [--json] [--max N] [--fail-on error|warn|none]

Exit code: 0 when no finding at or above --fail-on (default: error), 1 otherwise, 2 on usage error.
"""

import argparse
import json
import os
import re
import sys

SKIP_DIRS = {
    "node_modules", ".git", "dist", "build", ".next", ".expo", ".dart_tool", "Pods",
    "DerivedData", ".gradle", ".idea", "coverage", ".turbo", ".cache", "vendor",
}
EXTENSIONS = {".tsx", ".ts", ".jsx", ".js", ".dart", ".swift", ".kt"}
SEVERITY_ORDER = {"info": 0, "warn": 1, "error": 2}

SECRET_WORDS = r"(token|jwt|refresh|session|password|passwd|secret|api[_-]?key)"


def detect_framework(path, text):
    ext = os.path.splitext(path)[1]
    if ext == ".dart" and "package:flutter" in text:
        return "flutter"
    if ext == ".swift" and re.search(r"^\s*import\s+SwiftUI", text, re.M):
        return "swiftui"
    if ext == ".kt" and "androidx.compose" in text:
        return "compose"
    if ext in {".tsx", ".ts", ".jsx", ".js"} and re.search(
        r"from\s+['\"](react-native|expo-[\w-]+|expo-router|@react-navigation/[\w-]+)['\"]", text
    ):
        return "react-native"
    return None


def block_end(lines, start, max_lines=400):
    """Index of the line where the brace block opened at or after `start` closes."""
    depth = 0
    opened = False
    for i in range(start, min(len(lines), start + max_lines)):
        for ch in lines[i]:
            if ch == "{":
                depth += 1
                opened = True
            elif ch == "}":
                depth -= 1
                if opened and depth == 0:
                    return i
    return None


class Auditor:
    def __init__(self):
        self.findings = []
        self.files_checked = 0
        self.frameworks = {}

    def add(self, rule, severity, confidence, path, line_no, message, fix):
        self.findings.append({
            "rule": rule, "severity": severity, "confidence": confidence,
            "file": path, "line": line_no, "message": message, "fix": fix,
        })

    # ------------------------------------------------------------------ React Native
    def audit_rn(self, path, lines, text):
        is_test = bool(re.search(r"(\.test\.|\.spec\.|__tests__)", path))
        for i, line in enumerate(lines):
            n = i + 1
            if "<ScrollView" in line:
                end = next((j for j in range(i, min(len(lines), i + 40)) if "</ScrollView>" in lines[j]), None)
                window = "\n".join(lines[i:(end or i + 40) + 1])
                if re.search(r"\.map\(", window):
                    self.add("RN-LIST-SCROLLVIEW-MAP", "error", "tool-verified", path, n,
                             "ScrollView renders a mapped array; every item mounts at once.",
                             "Use FlashList, LegendList or FlatList with keyExtractor and a memoized item.")
            if re.search(r"key=\{\s*(index|idx|i)\s*\}", line) or re.search(
                    r"keyExtractor=\{\s*\(\s*\w+\s*,\s*(index|idx|i)\s*\)\s*=>\s*(String\(\s*)?(index|idx|i)\b", line):
                self.add("RN-KEY-INDEX", "error", "tool-verified", path, n,
                         "List key is the array index; reorder, insert and delete recycle the wrong rows.",
                         "Use a stable id from the data.")
            if re.search(r"AsyncStorage\.(setItem|multiSet)\(", line) and re.search(SECRET_WORDS, line, re.I):
                self.add("RN-TOKEN-ASYNCSTORAGE", "error", "tool-verified", path, n,
                         "Secret-looking value written to AsyncStorage (unencrypted).",
                         "Use expo-secure-store / Keychain / Keystore-backed storage.")
            if re.search(r"useNativeDriver\s*:\s*false", line):
                self.add("RN-NATIVE-DRIVER-FALSE", "warn", "needs-device-test", path, n,
                         "Animation runs on the JS thread and can drop frames under load.",
                         "Animate transform/opacity with the native driver or Reanimated.")
            if re.search(r"allowFontScaling\s*(=\s*\{\s*false\s*\}|:\s*false)", line) or re.search(
                    r"maxFontSizeMultiplier\s*(=\s*\{\s*1(\.0)?\s*\}|:\s*1(\.0)?\b)", line):
                self.add("RN-FONT-SCALING-OFF", "warn", "tool-verified", path, n,
                         "Text scaling is disabled; users with large text settings cannot read it.",
                         "Keep scaling on; cap with a multiplier >= 1.5 only where layout truly cannot grow.")
            if "useAnimatedStyle(" in line:
                window = "\n".join(lines[i:i + 10])
                if re.search(r"\b(width|height|top|left|right|bottom|margin\w*|padding\w*)\s*:", window):
                    self.add("RN-ANIMATE-LAYOUT", "warn", "needs-device-test", path, n,
                             "Animated style changes layout properties; triggers layout every frame.",
                             "Animate transform and opacity; measure on a low-end Android device.")
            m = re.search(r"\{\s*([\w.]+)\s*&&\s*[<(]", line)
            if m:
                expr = m.group(1)
                if expr.endswith(".length"):
                    self.add("RN-FALSY-AND", "error", "tool-verified", path, n,
                             f"`{expr} && ...` renders 0 outside <Text> and crashes in React Native.",
                             "Use a ternary (`cond ? <X/> : null`) or `> 0`.")
                elif re.search(r"(count|total|num|amount|qty|size|index|name|title|text|label)$", expr, re.I):
                    self.add("RN-FALSY-AND", "warn", "assumption", path, n,
                             f"`{expr} && ...` may render 0 or '' outside <Text> (crash).",
                             "Use a ternary or an explicit boolean (`!!x`).")
            if re.search(r"renderItem=\{\s*\(", line):
                self.add("RN-INLINE-RENDERITEM", "info", "assumption", path, n,
                         "Inline renderItem creates a new function every render.",
                         "Hoist or useCallback it (skip if an automatic memo compiler is enabled).")
            if re.search(r"<(Pressable|TouchableOpacity|TouchableHighlight|TouchableWithoutFeedback)\b", line):
                end = next((j for j in range(i, min(len(lines), i + 12))
                            if re.search(r"</(Pressable|Touchable\w+)>", lines[j])), None)
                window = "\n".join(lines[i:(end if end is not None else i + 1) + 1])
                if not re.search(r"accessibilityLabel|aria-label|accessibilityRole|accessible=", window) \
                        and "<Text" not in window:
                    self.add("RN-A11Y-LABEL", "warn", "assumption", path, n,
                             "Touchable without visible text or accessibilityLabel (icon-only control).",
                             "Add accessibilityLabel and accessibilityRole=\"button\".")
            if "useEffect(" in line:
                end = block_end(lines, i, 80)
                if end is not None:
                    body = "\n".join(lines[i:end + 1])
                    if re.search(r"addEventListener|addListener|subscribe\(|setInterval\(|watchPosition", body) \
                            and not re.search(r"return\s*(\(\s*\)\s*=>|function|\w+\s*;?\s*$)", body, re.M):
                        self.add("RN-EFFECT-NO-CLEANUP", "warn", "assumption", path, n,
                                 "Effect subscribes but returns no cleanup; leaks after unmount.",
                                 "Return a cleanup that removes the listener or clears the timer.")
            if re.search(r"from\s+['\"]@react-navigation/stack['\"]", line):
                self.add("RN-JS-STACK", "info", "assumption", path, n,
                         "JS-based stack navigator.",
                         "Prefer the native stack (@react-navigation/native-stack or the router's default stack).")

        tabs = len(re.findall(r"<(Tab|Tabs)\.Screen\b", text))
        if tabs > 5:
            self.add("RN-TABS-COUNT", "warn", "tool-verified", path, 1,
                     f"{tabs} tab screens; more than 5 top-level tabs are hard to scan and hit.",
                     "Keep 3-5 tabs; move the rest to a stack or a 'More' screen.")
        if re.search(r"useLocalSearchParams\(|useGlobalSearchParams\(|route\.params", text) and \
                not re.search(r"safeParse\(|\.parse\(|z\.object|v\.object|yup\.", text):
            self.add("RN-PARAMS-UNVALIDATED", "warn", "assumption", path, 1,
                     "Route or deep-link params used without schema validation.",
                     "Validate params with a schema and redirect to a not-found screen on failure.")
        if not is_test:
            logs = len(re.findall(r"console\.(log|debug|info)\(", text))
            if logs > 3:
                self.add("RN-CONSOLE", "info", "tool-verified", path, 1,
                         f"{logs} console calls; they cost JS-thread time in release builds.",
                         "Strip them in release builds or route through a logger with levels.")
        base = os.path.basename(path)
        looks_like_screen = re.search(r"Screen\.(t|j)sx?$", base) or re.search(r"[\\/]app[\\/]", path)
        if looks_like_screen and not re.search(
                r"SafeAreaView|useSafeAreaInsets|SafeAreaProvider|contentInsetAdjustmentBehavior|edges=", text):
            self.add("RN-SAFE-AREA", "info", "assumption", path, 1,
                     "Screen with no visible safe-area handling (may be handled by the navigator).",
                     "Use contentInsetAdjustmentBehavior=\"automatic\" on the root ScrollView or safe-area insets.")
        for m in re.finditer(r"(\w+)\s*:\s*\{([^{}]*)\}", text):
            name, body = m.group(1), m.group(2)
            if not re.search(r"(btn|button|icon|close|touch|tap|action|fab|chip)", name, re.I):
                continue
            sizes = [int(v) for v in re.findall(r"\b(?:width|height|minWidth|minHeight)\s*:\s*(\d+)", body)]
            if sizes and max(sizes) < 44 and "hitSlop" not in text:
                n = text.count("\n", 0, m.start()) + 1
                self.add("RN-SMALL-HIT", "warn", "needs-device-test", path, n,
                         f"Style '{name}' is {max(sizes)}pt; hit area may be below 44pt (iOS) / 48dp (Android).",
                         "Pad the hit area or add hitSlop; keep the glyph small if needed.")

    # ------------------------------------------------------------------ Flutter
    def audit_flutter(self, path, lines, text):
        for i, line in enumerate(lines):
            n = i + 1
            if re.search(r"\bListView\s*\(", line):
                window = "\n".join(lines[i:i + 8])
                if "children:" in window and re.search(r"\.map\(|for\s*\(", window):
                    self.add("FL-LISTVIEW-CHILDREN", "warn", "tool-verified", path, n,
                             "ListView(children:) built from a collection builds every item eagerly.",
                             "Use ListView.builder / ListView.separated.")
            if re.search(r"\bawait\b", line):
                for j in range(i + 1, min(len(lines), i + 10)):
                    nxt = lines[j]
                    if "mounted" in nxt:
                        break
                    if re.search(r"\b(Navigator\.of\(context|ScaffoldMessenger\.of\(context|context\.(go|push|pop)|showDialog\(|setState\()", nxt):
                        self.add("FL-CONTEXT-AFTER-AWAIT", "warn", "assumption", path, j + 1,
                                 "BuildContext or setState used after an await without a mounted check.",
                                 "Add `if (!mounted) return;` (or context.mounted) right after the await.")
                        break
            if re.search(r"Widget\s+build\s*\(\s*BuildContext", line):
                end = block_end(lines, i, 600)
                if end is not None and end - i > 80:
                    self.add("FL-BUILD-TOO-LONG", "info", "tool-verified", path, n,
                             f"build() is {end - i} lines.",
                             "Extract sub-trees into widget classes (not helper methods) and mark them const.")
            if re.search(r"textScaleFactor\s*:\s*1(\.0)?\b|TextScaler\.noScaling|textScaler\s*:\s*(const\s+)?TextScaler\.linear\(\s*1(\.0)?\s*\)", line):
                self.add("FL-TEXT-SCALE-OFF", "warn", "tool-verified", path, n,
                         "Text scaling forced to 1.0; ignores the user's font size setting.",
                         "Respect MediaQuery.textScalerOf(context); clamp only with a maximum >= 1.5 where needed.")
            if re.search(r"(setString|setStringList)\(", line) and re.search(SECRET_WORDS, line, re.I):
                self.add("FL-TOKEN-PREFS", "error", "tool-verified", path, n,
                         "Secret-looking value written to SharedPreferences (unencrypted).",
                         "Use flutter_secure_storage (Keychain / Keystore).")
            if "MaterialTapTargetSize.shrinkWrap" in line:
                self.add("FL-SHRINK-TAP-TARGET", "warn", "tool-verified", path, n,
                         "Tap target shrunk below the 48dp minimum.",
                         "Use MaterialTapTargetSize.padded or enlarge the hit area.")
        if re.search(r"AnimationController\(|TextEditingController\(|ScrollController\(|StreamSubscription", text) \
                and not re.search(r"\.dispose\(\)|\.cancel\(\)", text):
            self.add("FL-NO-DISPOSE", "warn", "assumption", path, 1,
                     "Controllers or subscriptions created but no dispose()/cancel() found.",
                     "Dispose controllers and cancel subscriptions in dispose().")

    # ------------------------------------------------------------------ SwiftUI
    def audit_swiftui(self, path, lines, text):
        for i, line in enumerate(lines):
            n = i + 1
            if re.search(r"\.font\(\s*\.system\(\s*size:", line) or (
                    re.search(r"\.font\(\s*\.custom\(", line) and "relativeTo" not in line):
                self.add("SW-FIXED-FONT", "warn", "tool-verified", path, n,
                         "Fixed font size does not follow Dynamic Type.",
                         "Use text styles (.body, .headline) or .custom(name, size:, relativeTo:).")
            m = re.search(r"\.frame\(\s*width:\s*(\d+)\s*,\s*height:\s*(\d+)", line)
            if m and max(int(m.group(1)), int(m.group(2))) < 44:
                window = "\n".join(lines[max(0, i - 4):i + 3])
                if re.search(r"Button|onTapGesture", window) and "contentShape" not in window:
                    self.add("SW-SMALL-HIT", "warn", "needs-device-test", path, n,
                             f"Tappable element framed at {m.group(1)}x{m.group(2)}pt.",
                             "Expand the hit region to 44x44pt with padding and .contentShape(Rectangle()).")
            if re.search(r"\bObservableObject\b|@Published\b|@StateObject\b|@EnvironmentObject\b", line):
                self.add("SW-OBSERVABLE-OBJECT", "info", "tool-verified", path, n,
                         "Combine-based observation in this file.",
                         "On iOS 17+ targets prefer @Observable with @State / @Environment.")
            if re.search(r"ForEach\(\s*[\w.]+\.indices", line):
                self.add("SW-FOREACH-INDICES", "warn", "tool-verified", path, n,
                         "ForEach over indices; identity breaks when the array changes.",
                         "Iterate Identifiable elements or pass a stable id key path.")
            if re.search(r"Color\(\s*(red:|hex:|#colorLiteral)", line):
                self.add("SW-HARDCODED-COLOR", "info", "assumption", path, n,
                         "Hard-coded color; will not adapt to dark mode or increased contrast.",
                         "Use semantic system colors or a named asset-catalog color.")
        glass = len(re.findall(r"\.glassEffect\(", text))
        if glass >= 2 and "GlassEffectContainer" not in text:
            self.add("SW-GLASS-NO-CONTAINER", "info", "assumption", path, 1,
                     f"{glass} glass effects without GlassEffectContainer.",
                     "Wrap sibling glass views in GlassEffectContainer for rendering and morphing.")
        if glass and not re.search(r"available\(\s*iOS\s*2[6-9]", text):
            self.add("SW-GLASS-NO-GATE", "warn", "assumption", path, 1,
                     "Liquid Glass API used without an OS availability check in this file.",
                     "Gate with `if #available(iOS 26, *)` unless the deployment target is already 26+.")

    # ------------------------------------------------------------------ Compose
    def audit_compose(self, path, lines, text):
        for i, line in enumerate(lines):
            n = i + 1
            if re.search(r"\bitems\(\s*(items\s*=\s*)?\w+[^)]*\)\s*\{", line) and "key" not in line \
                    and ("LazyColumn" in text or "LazyRow" in text):
                self.add("CO-LAZY-NO-KEY", "warn", "assumption", path, n,
                         "Lazy list items without a stable key.",
                         "Pass key = { it.id } so state and animations follow the item.")
            m = re.search(r"\.size\(\s*(\d+)\.dp\s*\)", line)
            if m and int(m.group(1)) < 48:
                window = "\n".join(lines[i:i + 3])
                if ".clickable" in window and "minimumInteractiveComponentSize" not in window:
                    self.add("CO-SMALL-HIT", "warn", "needs-device-test", path, n,
                             f"Clickable element sized {m.group(1)}dp.",
                             "Add Modifier.minimumInteractiveComponentSize() or pad to 48dp.")
            if "rememberSystemUiController" in line:
                self.add("CO-SYSTEM-UI-CONTROLLER", "warn", "tool-verified", path, n,
                         "Deprecated system UI controller.",
                         "Call enableEdgeToEdge() in the activity and handle insets with WindowInsets.")
            if re.search(r"\.collectAsState\(\s*\)", line):
                self.add("CO-COLLECT-AS-STATE", "info", "tool-verified", path, n,
                         "Flow collected without lifecycle awareness.",
                         "Use collectAsStateWithLifecycle() on Android.")
            if re.search(r"fontSize\s*=\s*\d+(\.\d+)?\.dp", line):
                self.add("CO-TEXT-IN-DP", "warn", "tool-verified", path, n,
                         "Text size in dp ignores the user's font scale.",
                         "Use sp (or the Material typography scale).")

    # ------------------------------------------------------------------ driver
    def audit_file(self, path):
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            return
        fw = detect_framework(path, text)
        if not fw:
            return
        self.files_checked += 1
        self.frameworks[fw] = self.frameworks.get(fw, 0) + 1
        lines = text.splitlines()
        {"react-native": self.audit_rn, "flutter": self.audit_flutter,
         "swiftui": self.audit_swiftui, "compose": self.audit_compose}[fw](path, lines, text)

    def audit_path(self, root):
        if os.path.isfile(root):
            self.audit_file(root)
            return
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in filenames:
                if os.path.splitext(name)[1] in EXTENSIONS:
                    self.audit_file(os.path.join(dirpath, name))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Static mobile UI audit with confidence labels.")
    parser.add_argument("path")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--max", type=int, default=40, help="max findings printed in text mode")
    parser.add_argument("--fail-on", choices=["error", "warn", "none"], default="error")
    args = parser.parse_args(argv)

    if not os.path.exists(args.path):
        print(f"path not found: {args.path}", file=sys.stderr)
        return 2

    auditor = Auditor()
    auditor.audit_path(args.path)
    findings = sorted(auditor.findings, key=lambda f: (-SEVERITY_ORDER[f["severity"]], f["file"], f["line"]))
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in ("error", "warn", "info")}
    by_conf = {c: sum(1 for f in findings if f["confidence"] == c)
               for c in ("tool-verified", "needs-device-test", "assumption")}
    report = {"files_checked": auditor.files_checked, "frameworks": auditor.frameworks,
              "counts": counts, "by_confidence": by_conf, "findings": findings}

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"[mobile-audit] {auditor.files_checked} mobile files {auditor.frameworks}")
        print(f"errors={counts['error']} warnings={counts['warn']} info={counts['info']} | {by_conf}")
        for f in findings[:args.max]:
            print(f"- {f['severity'].upper():5} {f['confidence']:17} {f['file']}:{f['line']} "
                  f"{f['rule']}: {f['message']} Fix: {f['fix']}")
        if len(findings) > args.max:
            print(f"... {len(findings) - args.max} more (use --json for all)")

    if args.fail_on == "none":
        return 0
    threshold = SEVERITY_ORDER[args.fail_on]
    return 1 if any(SEVERITY_ORDER[f["severity"]] >= threshold for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
