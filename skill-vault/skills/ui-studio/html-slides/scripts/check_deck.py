#!/usr/bin/env python3
"""Check a single-file HTML deck built on assets/deck-template.html.

Static checks (always): slide count, theme rhythm (no 3+ identical themes in a row, dark closing
for 8+ slide decks), leftover placeholder text (TODO, lorem, XXX), type declared in vw/vh/% inside
the stage, negated CSS functions such as -clamp(, navigation runtime present.
Browser checks (--browser, needs a Chromium-family browser): for every slide, content overflowing the
1920x1080 canvas and body text smaller than --min-font px (default 21; mono chrome is exempt).
Exit codes: 0 clean, 1 file missing, 2 invalid input, 3 browser failure, 4 checks failed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

BROWSERS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"]

PROBE = r"""
<script>
window.addEventListener('load', function () {
  var stage = document.getElementById('stage'), res = [], minFont = __MINFONT__;
  var slides = Array.prototype.slice.call(stage.querySelectorAll('.slide'));
  slides.forEach(function (sl, idx) {
    slides.forEach(function (o) { o.classList.remove('active'); });
    sl.classList.add('active');
    var sr = sl.getBoundingClientRect(), k = sr.width / 1920 || 1, issues = [];
    Array.prototype.slice.call(sl.querySelectorAll('*')).forEach(function (el) {
      if (el.closest('.notes')) { return; }
      var r = el.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) { return; }
      if (r.bottom > sr.bottom + 2 * k || r.right > sr.right + 2 * k) {
        issues.push('overflow: <' + el.tagName.toLowerCase() + '> ' + (el.textContent || '').trim().slice(0, 30));
      }
      var own = Array.prototype.some.call(el.childNodes, function (n) { return n.nodeType === 3 && n.textContent.trim(); });
      if (own && !el.closest('.masthead,.footer,.kicker,cite,code,pre')) {
        var fs = parseFloat(getComputedStyle(el).fontSize);
        if (fs < minFont) { issues.push('small text ' + fs + 'px: ' + el.textContent.trim().slice(0, 30)); }
      }
    });
    res.push({slide: idx + 1, issues: issues.slice(0, 8)});
  });
  var pre = document.createElement('pre'); pre.id = 'deck-check'; pre.textContent = JSON.stringify(res);
  document.body.appendChild(pre);
});
</script>
"""


def find_browser():
    env = os.environ.get("PDF_BROWSER")
    for cand in ([env] if env else []) + BROWSERS:
        if cand and (os.path.isfile(cand) or shutil.which(cand)):
            return cand
    return None


def static_checks(doc: str) -> tuple[list[str], int]:
    problems = []
    slides = re.findall(r'<section\b[^>]*class="([^"]*\bslide\b[^"]*)"', doc)
    n = len(slides)
    if n < 2:
        problems.append(f"only {n} slide(s) found")
    themes = ["dark" if "dark" in c.split() else "light" for c in slides]
    for i in range(len(themes) - 2):
        if themes[i] == themes[i + 1] == themes[i + 2]:
            problems.append(f"theme rhythm: slides {i + 1}-{i + 3} share the same theme")
            break
    if n >= 8 and themes and themes[-1] != "dark":
        problems.append("8+ slide deck should end on a dark closing slide")
    body = re.sub(r"<aside class=\"notes\">.*?</aside>", "", doc, flags=re.S)
    for pat in (r"\bTODO\b", r"lorem ipsum", r"\bXXX\b", r"\bTBD\b"):
        if re.search(pat, body, re.I):
            problems.append(f"placeholder text left: {pat}")
    stage_part = body.split('id="stage"', 1)[-1]
    if re.search(r"font-size\s*:\s*[\d.]+\s*(vw|vh|vmin|vmax|%|em|rem)\b", stage_part.split("<script")[0]):
        problems.append("type sized in relative units inside the stage; use px (the scaler owns responsiveness)")
    if re.search(r"[:\s(,]-(clamp|min|max|calc)\(", doc):
        problems.append("negated CSS function such as -clamp(; write calc(-1 * clamp(...))")
    if "ArrowRight" not in doc or "hashchange" not in doc:
        problems.append("navigation runtime missing (keyboard or hash routing)")
    if re.search(r"scrollIntoView\(", doc):
        problems.append("scrollIntoView() found; it breaks the fixed stage")
    return problems, n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("deck", help="Deck .html")
    ap.add_argument("--browser", action="store_true", help="Also run the overflow and font-size probe")
    ap.add_argument("--min-font", type=int, default=21, help="Minimum body text size in px (default 21)")
    ap.add_argument("--timeout", type=int, default=30)
    args = ap.parse_args()
    if not os.path.isfile(args.deck):
        print(f"Error: file not found: {args.deck}", file=sys.stderr)
        return 1
    with open(args.deck, encoding="utf-8") as fh:
        doc = fh.read()
    problems, n = static_checks(doc)
    report = {"slides": n, "static_problems": problems}
    if args.browser:
        browser = find_browser()
        if not browser:
            print("Error: no Chromium-family browser found (set PDF_BROWSER)", file=sys.stderr)
            return 3
        probe = PROBE.replace("__MINFONT__", str(args.min_font))
        base = os.path.dirname(os.path.abspath(args.deck))
        tmp_html = os.path.join(base, f".check-{os.getpid()}.html")
        try:
            with open(tmp_html, "w", encoding="utf-8") as fh:
                fh.write(doc.replace("</body>", probe + "</body>", 1))
            with tempfile.TemporaryDirectory() as prof:
                cmd = [browser, "--headless=new", "--disable-gpu", f"--user-data-dir={prof}",
                       "--window-size=1920,1080", "--virtual-time-budget=4000", "--dump-dom", "file://" + tmp_html]
                if os.environ.get("PDF_NO_SANDBOX") == "1":  # root containers only, trusted decks only
                    cmd.insert(3, "--no-sandbox")
                try:
                    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=args.timeout)
                    dom = proc.stdout
                except subprocess.TimeoutExpired as exc:
                    dom = (exc.stdout or b"").decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        finally:
            if os.path.exists(tmp_html):
                os.remove(tmp_html)
        m = re.search(r'<pre id="deck-check">(.*?)</pre>', dom, re.S)
        if not m:
            print("Error: browser probe produced no result", file=sys.stderr)
            return 3
        import html as _h
        results = json.loads(_h.unescape(m.group(1)))
        report["slide_issues"] = [r for r in results if r["issues"]]
        if report["slide_issues"]:
            problems = problems + [f"slide {r['slide']}: {i}" for r in report["slide_issues"] for i in r["issues"]]
    report["ok"] = not problems
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not problems else 4


if __name__ == "__main__":
    sys.exit(main())
