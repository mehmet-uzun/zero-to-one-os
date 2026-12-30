#!/usr/bin/env python3
"""interactivity_injector.py: inject vanilla-JS interactivity into HTML from html_renderer.py.

Stdlib only. Inserts one <script> before </body>. Features (comma list):
  search        filters H2 sections by text; Esc clears; shows a match count
  copycode      copy button on every <pre>
  smoothscroll  smooth scroll for TOC links, updates the URL hash
  scrollspy     IntersectionObserver sets aria-current="location" on the TOC link in view
No frameworks. Idempotent: a second run is a no-op (marker id check). Without JS the page
is still a complete readable document.

Usage:
    python3 interactivity_injector.py --file doc.html [--features search,copycode,smoothscroll,scrollspy]
    python3 interactivity_injector.py --file doc.html --output out.html
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

MARKER = "md-doc-interactivity-v1"
ALL = ("search", "copycode", "smoothscroll", "scrollspy")

JS = """<script id="__MARKER__">
(function () {
  "use strict";
  var ON = __FEATURES__;
  function fallbackCopy(t) {
    var ta = document.createElement("textarea");
    ta.value = t; ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } catch (e) {}
    document.body.removeChild(ta);
  }
  function wireSearch(main) {
    var input = document.getElementById("md-search-input");
    var count = document.getElementById("md-search-count");
    if (!input || !ON.search) return;
    var secs = Array.prototype.slice.call(main.querySelectorAll(":scope > section"));
    var texts = secs.map(function (s) { return s.textContent.toLowerCase(); });
    function apply() {
      var q = input.value.trim().toLowerCase(), shown = 0;
      secs.forEach(function (s, i) {
        var ok = !q || texts[i].indexOf(q) !== -1;
        s.hidden = !ok; if (ok) shown++;
      });
      if (count) count.textContent = q ? shown + " of " + secs.length + " sections" : "";
    }
    input.addEventListener("input", apply);
    input.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { input.value = ""; apply(); }
    });
  }
  function wireCopy() {
    if (!ON.copycode) return;
    Array.prototype.forEach.call(document.querySelectorAll("pre .code-copy"), function (btn) {
      btn.addEventListener("click", function () {
        var code = btn.parentElement.querySelector("code");
        if (!code) return;
        var text = code.textContent;
        function done() {
          btn.classList.add("copied"); btn.textContent = "Copied";
          setTimeout(function () { btn.classList.remove("copied"); btn.textContent = "Copy"; }, 1200);
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(done, function () { fallbackCopy(text); done(); });
        } else { fallbackCopy(text); done(); }
      });
    });
  }
  function wireSmooth() {
    if (!ON.smoothscroll) return;
    Array.prototype.forEach.call(document.querySelectorAll('nav.toc a[href^="#"]'), function (a) {
      a.addEventListener("click", function (e) {
        var t = document.getElementById(a.getAttribute("href").slice(1));
        if (!t) return;
        var sec = t.closest("section"); if (sec) sec.hidden = false;
        e.preventDefault();
        t.scrollIntoView({ behavior: "smooth", block: "start" });
        history.replaceState(null, "", "#" + t.id);
      });
    });
  }
  function wireSpy() {
    if (!ON.scrollspy || !("IntersectionObserver" in window)) return;
    var links = {};
    Array.prototype.forEach.call(document.querySelectorAll('nav.toc a[href^="#"]'), function (a) {
      links[a.getAttribute("href").slice(1)] = a;
    });
    var heads = document.querySelectorAll("main h2[id], main h3[id]");
    if (!heads.length) return;
    var obs = new IntersectionObserver(function (entries) {
      var vis = entries.filter(function (e) { return e.isIntersecting; });
      if (!vis.length) return;
      vis.sort(function (a, b) { return a.boundingClientRect.top - b.boundingClientRect.top; });
      var link = links[vis[0].target.id];
      if (link) {
        Object.keys(links).forEach(function (k) { links[k].removeAttribute("aria-current"); });
        link.setAttribute("aria-current", "location");
      }
    }, { rootMargin: "-20% 0px -70% 0px", threshold: 0 });
    Array.prototype.forEach.call(heads, function (h) { obs.observe(h); });
  }
  function init() {
    var main = document.querySelector("main");
    if (!main) return;
    wireSearch(main); wireCopy(); wireSmooth(); wireSpy();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
</script>
"""


def inject(text: str, features: list[str]) -> tuple[str, bool]:
    if f'id="{MARKER}"' in text:
        return text, False
    flags = "{" + ",".join(f'"{f}": {"true" if f in features else "false"}' for f in ALL) + "}"
    payload = JS.replace("__MARKER__", MARKER).replace("__FEATURES__", flags)
    m = re.search(r"</body\s*>", text, re.I)
    if not m:
        return text + "\n" + payload, True
    return text[:m.start()] + payload + text[m.start():], True


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--file", required=False)
    ap.add_argument("--features", default=",".join(ALL))
    ap.add_argument("--output", help="write here instead of in place; - for stdout")
    a = ap.parse_args(argv)
    feats = [f.strip() for f in a.features.split(",") if f.strip()]
    bad = [f for f in feats if f not in ALL]
    if bad:
        print(f"error: unknown feature(s) {bad}; valid: {list(ALL)}", file=sys.stderr)
        return 2
    if not a.file:
        ap.print_help(); return 0
    src = Path(a.file)
    if not src.exists():
        print(f"error: file not found: {src}", file=sys.stderr)
        return 2
    original = src.read_text(encoding="utf-8")
    new, changed = inject(original, feats)
    if a.output == "-":
        print(new); return 0
    dst = Path(a.output) if a.output else src
    dst.write_text(new, encoding="utf-8")
    print(f"injected {feats} -> {dst}" if changed else f"no-op: already injected in {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
