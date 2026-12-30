#!/usr/bin/env python3
"""Search provider preflight and an optional self-hosted meta-search query.

    python3 providers.py check [--json] [--timeout 5]
    python3 providers.py search "query" [--categories general,news] [--time-range week]
                                        [--language en] [--engines a,b] [--page 1]
                                        [--limit 10] [--json]

check   Reports which search paths are usable and in which order: the built-in tools
        (always listed), a self-hosted SearXNG instance (reachability and JSON support,
        5 s timeout, one retry with twice the timeout when unreachable), the keyless
        ddgs CLI, and whether common paid search API keys are present. Environment
        values are NEVER printed, only set/unset.
search  Queries the SearXNG JSON endpoint. Returns title, url, snippet, engine and
        published date per result, plus the instance's answers, suggestions and
        unresponsive engines.

Settings (environment variable > profile key > default; the profile is read with the
z2o-os profile reader, ../../../scripts/profile.py):
    SEARXNG_URL       search.searxng_url       none: no self-hosted path
    SEARXNG_LANGUAGE  search.language          none: no language parameter (engine default)
    SEARCH_PREFER     search.prefer            builtin (builtin | searxng)
                      search.fallback_builtin  true; always false inside an isolated directory
                      search.region            reported only (hint for ddgs -r)
Inside an isolated directory (isolated_dirs[] with no_external_data, or any broken isolation
source: fail-closed) no query leaves the machine: search exits 3 without a request.

Standard library only, Python 3.8+. Exit codes: 0 ok (search: results found), 1 provider
unavailable or request failed, 2 bad invocation, 3 isolated directory (nothing sent),
4 no results (rebuild the query: synonyms, another language, fewer terms).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "web-search-skill/1.0 (+stdlib urllib)"
MAX_BYTES = 5 * 1024 * 1024
PAID_KEY_VARS = (
    "EXA_API_KEY",
    "TAVILY_API_KEY",
    "BRAVE_API_KEY",
    "SERPAPI_API_KEY",
    "PERPLEXITY_API_KEY",
    "FIRECRAWL_API_KEY",
    "JINA_API_KEY",
)
TIME_RANGES = ("day", "week", "month", "year")
PREFER = ("builtin", "searxng")
PROFILE_PY = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts", "profile.py"))
REASONS = {
    0: "unreachable: service down, wrong URL, timeout, or a sandbox network allowlist without this port",
    403: "JSON format disabled: add json to search.formats in the instance settings",
    429: "rate limited by the instance limiter",
}


def _profile_module():
    """The z2o-os profile reader, loaded by path (never `import profile`: stdlib name). None when absent or broken."""
    try:
        spec = importlib.util.spec_from_file_location("am_profile", PROFILE_PY)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def settings(cwd: str | None = None) -> dict:
    """Resolved search settings; isolation is fail-closed (an unreadable state counts as isolated)."""
    mod = _profile_module()
    s: dict = {"profile": "unavailable", "url_source": None}
    search: dict = {}
    prof = None
    if mod is not None:
        try:
            prof = mod.load()
            search = prof.get("search") or {}
            meta = prof.get("_meta") or {}
            s["profile"] = "ok" if meta.get("valid") else ("missing" if not meta.get("exists") else "invalid")
            st = mod.isolation_state()
            s["isolated"] = bool(mod.is_isolated(cwd or os.getcwd(), state=st))
            s["isolation_error"] = st.get("error")
        except Exception as exc:  # reader failed: fail-closed
            s["isolated"], s["isolation_error"] = True, "profile reader failed: %s" % type(exc).__name__
    else:
        s["isolated"], s["isolation_error"] = True, "profile reader not found: " + PROFILE_PY
    env_url = os.environ.get("SEARXNG_URL", "").strip()
    raw = env_url or (search.get("searxng_url") or "").strip()
    if env_url:
        s["url_source"] = "env"
    elif raw:
        s["url_source"] = "profile"
    s["configured"] = bool(raw)
    raw = raw.rstrip("/")
    s["url"] = raw if raw.startswith(("http://", "https://")) else None
    try:  # the selfhost.services[] entry behind the URL: name, on_demand, start, stop, health_url (shared resolution)
        s["selfhost"] = mod.selfhost_service(prof, s["url"]) if prof is not None and s["url"] else None
    except Exception:
        s["selfhost"] = None
    s["language"] = (os.environ.get("SEARXNG_LANGUAGE", "").strip() or search.get("language") or None)
    s["region"] = search.get("region") or None
    prefer = (os.environ.get("SEARCH_PREFER", "").strip().lower() or search.get("prefer") or "builtin")
    s["prefer"] = prefer if prefer in PREFER else "builtin"
    s["fallback_builtin"] = bool(search.get("fallback_builtin", True)) and not s["isolated"]
    return s


def _get_json(url: str, timeout: float) -> tuple[int, object | None]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                return resp.status, None
            return resp.status, json.loads(body.decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except (urllib.error.URLError, OSError, ValueError):
        return 0, None


def _reason(status: int) -> str:
    return REASONS.get(status, "unexpected HTTP status %s" % status)


def _order(s: dict, searxng_ok: bool) -> list:
    if s["isolated"]:
        return []
    if s["prefer"] == "searxng":
        return (["searxng"] if searxng_ok else []) + (["builtin"] if s["fallback_builtin"] else [])
    return ["builtin"] + (["searxng"] if searxng_ok else [])


def check(as_json: bool, timeout: float = 5) -> int:
    s = settings()
    report: dict = {"builtin": "WebSearch + WebFetch (use first when available)"}
    if s["isolated"]:
        report["searxng"] = {"configured": s["configured"], "reachable": False,
                             "note": "skipped: isolated directory, no query leaves the machine"}
    elif s["configured"] and s["url"] is None:
        report["searxng"] = {"configured": True, "reachable": False, "note": ("SEARXNG_URL" if s["url_source"] == "env" else "search.searxng_url")
                             + " must start with http:// or https://"}
    elif s["url"] is None:
        report["searxng"] = {"configured": False, "reachable": False}
    else:
        probe = s["url"] + "/search?" + urllib.parse.urlencode({"q": "test", "format": "json"})
        status, data = _get_json(probe, timeout)
        retried = False
        if status == 0:  # a cold container or a slow first engine round: one retry, longer timeout
            retried = True
            status, data = _get_json(probe, timeout * 2)
        ok = status == 200 and isinstance(data, dict)
        report["searxng"] = {
            "configured": True,
            "reachable": ok,
            "http_status": status,
            "note": "" if ok else _reason(status) if status != 200 else "response is not JSON",
            "retried": retried,
            "source": s["url_source"],
            "selfhost": s["selfhost"],
        }
    report["ddgs_cli"] = {"installed": shutil.which("ddgs") is not None}
    report["paid_keys"] = {name: ("set" if os.environ.get(name) else "unset") for name in PAID_KEY_VARS}
    report["rule"] = "paid or metered providers only with a key already set AND explicit user approval"
    report["settings"] = {"prefer": s["prefer"], "language": s["language"], "region": s["region"],
                          "fallback_builtin": s["fallback_builtin"], "isolated": s["isolated"], "profile": s["profile"]}
    report["order"] = _order(s, bool(report["searxng"].get("reachable")))
    if s["isolated"]:
        report["rule_isolated"] = "isolated directory: no web search, not even the built-in tool"
        if s.get("isolation_error"):
            report["isolation_error"] = s["isolation_error"]

    if as_json:
        print(json.dumps(report, indent=2))
    else:
        print("builtin    : " + report["builtin"])
        sx = report["searxng"]
        state = "reachable" if sx.get("reachable") else ("configured, not usable" if sx.get("configured") else "not configured")
        print("searxng    : " + state + ((" (" + sx["note"] + ")") if sx.get("note") else ""))
        sv = sx.get("selfhost")
        if sv and sv.get("start"):
            print("selfhost   : %s on demand: start `%s`, health %s, stop `%s`" % (sv["name"], sv["start"], sv["health_url"], sv["stop"]))
        print("ddgs cli   : " + ("installed" if report["ddgs_cli"]["installed"] else "missing"))
        print("paid keys  : " + ", ".join(k + "=" + v for k, v in report["paid_keys"].items()))
        st = report["settings"]
        print("settings   : prefer=%s language=%s region=%s fallback_builtin=%s"
              % (st["prefer"], st["language"] or "-", st["region"] or "-", str(st["fallback_builtin"]).lower()))
        print("order      : " + (" > ".join(report["order"]) if report["order"] else "none (isolated directory)"))
        print("rule       : " + report["rule"])
    return 0


def _engine_name(e) -> str:
    if isinstance(e, (list, tuple)):
        return str(e[0]) if e else ""
    return str(e)


def _answer_text(a) -> str:
    if isinstance(a, dict):
        return str(a.get("answer") or a.get("content") or json.dumps(a, ensure_ascii=False))
    return str(a)


def search(args: argparse.Namespace) -> int:
    s = settings()
    if s["isolated"]:
        why = s.get("isolation_error") or "the working directory is an isolated directory"
        print("error: no search from here (%s); do not fall back to the built-in search tool either" % why, file=sys.stderr)
        return 3
    base = s["url"]
    if base is None:
        print("error: SEARXNG_URL / search.searxng_url is not set (or not http/https); use the built-in search tool", file=sys.stderr)
        return 1
    params = {"q": args.query, "format": "json"}
    if args.page and args.page != 1:
        params["pageno"] = str(args.page)
    language = args.language or s["language"]
    if args.categories:
        params["categories"] = args.categories
    if args.time_range:
        params["time_range"] = args.time_range
    if language:
        params["language"] = language
    if args.engines:
        params["engines"] = args.engines
    status, data = _get_json(base + "/search?" + urllib.parse.urlencode(params), args.timeout)
    if status != 200 or not isinstance(data, dict) or not isinstance(data.get("results", []), list):
        reason = _reason(status) if status != 200 else "response is not JSON"
        fallback = "fall back to the built-in search tool and say so in one line" if s["fallback_builtin"] else "built-in fallback is off"
        print("error: SearXNG request failed, HTTP %03d (%s); %s" % (status, reason, fallback), file=sys.stderr)
        if args.json:
            print(json.dumps({"query": args.query, "error": {"http_status": status, "reason": reason},
                              "fallback_builtin": s["fallback_builtin"]}, indent=2))
        return 1
    results = []
    for r in data.get("results", [])[: args.limit]:
        if not isinstance(r, dict):
            continue
        results.append({
            "title": " ".join(str(r.get("title") or "").split()),
            "url": r.get("url") or "",
            "snippet": " ".join(str(r.get("content") or "").split())[:300],
            "engine": r.get("engine") or ",".join(r.get("engines") or []),
            "published": r.get("publishedDate") or r.get("published_date") or None,
        })
    answers = [_answer_text(a) for a in data.get("answers") or []]
    suggestions = [str(x) for x in data.get("suggestions") or []]
    unresponsive = [_engine_name(e) for e in data.get("unresponsive_engines") or []]
    if args.json:
        print(json.dumps({"query": args.query, "params": params, "results": results, "answers": answers,
                          "suggestions": suggestions, "unresponsive_engines": unresponsive}, indent=2, ensure_ascii=False))
    else:
        for i, r in enumerate(results, 1):
            when = f" ({r['published']})" if r["published"] else ""
            print(f"{i}. {r['title']}{when}\n   {r['url']}\n   {r['snippet']}")
        if answers:
            print("answers: " + " | ".join(answers))
        if suggestions:
            print("suggestions: " + ", ".join(suggestions))
        if unresponsive:
            print("unresponsive engines: " + ", ".join(unresponsive))
        if not results:
            print("no results")
    return 0 if results else 4


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="report available search providers and their order")
    c.add_argument("--json", action="store_true")
    c.add_argument("--timeout", type=float, default=5)
    s = sub.add_parser("search", help="query a self-hosted SearXNG instance")
    s.add_argument("query")
    s.add_argument("--categories", help="comma list, e.g. general,news,science,it")
    s.add_argument("--time-range", choices=TIME_RANGES)
    s.add_argument("--language", help="e.g. en, de, all; default SEARXNG_LANGUAGE or search.language")
    s.add_argument("--engines", help="comma list of engine names enabled on the instance")
    s.add_argument("--page", type=int, default=1)
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--timeout", type=int, default=10)
    s.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "check":
        return check(args.json, args.timeout)
    if not args.query.strip():
        print("error: empty query", file=sys.stderr)
        return 2
    if args.limit < 1 or args.page < 1:
        print("error: --limit and --page must be positive", file=sys.stderr)
        return 2
    return search(args)


if __name__ == "__main__":
    sys.exit(main())
