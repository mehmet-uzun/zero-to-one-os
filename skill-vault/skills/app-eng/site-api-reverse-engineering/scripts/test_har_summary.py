#!/usr/bin/env python3
"""Tests for har_summary.py. Synthetic HAR built in-test (no real captures).

Run: python3 -m unittest test_har_summary -v  (from this scripts directory)
"""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import har_summary as hs  # noqa: E402


def entry(method, url, status=200, mime="application/json", headers=None, query=None, rtype="xhr"):
    return {
        "_resourceType": rtype,
        "request": {
            "method": method, "url": url,
            "headers": [{"name": k, "value": v} for k, v in (headers or {}).items()],
            "queryString": [{"name": k, "value": v} for k, v in (query or {}).items()],
        },
        "response": {"status": status, "content": {"mimeType": mime}},
    }


def har(entries):
    return {"log": {"version": "1.2", "entries": entries}}


def write(tmp, name, obj):
    p = Path(tmp) / name
    p.write_text(json.dumps(obj))
    return str(p)


class SummaryTest(unittest.TestCase):
    def test_templates_and_groups(self):
        entries = [
            entry("GET", "https://api.site.com/users/12345/posts"),
            entry("GET", "https://api.site.com/users/67890/posts"),
            entry("GET", "https://api.site.com/search", query={"q": "x"}),
        ]
        r = hs.summarize(har(entries))
        tmpl = {e["path_template"] for e in r["endpoints"]}
        self.assertIn("/users/{numeric}/posts", tmpl)
        posts = next(e for e in r["endpoints"] if e["path_template"] == "/users/{numeric}/posts")
        self.assertEqual(posts["count"], 2)
        search = next(e for e in r["endpoints"] if e["path_template"] == "/search")
        self.assertEqual(search["query_params"], ["q"])

    def test_uuid_and_hex_templates(self):
        u = "https://a.com/v1/550e8400-e29b-41d4-a716-446655440000/edit"
        h = "https://a.com/v1/" + "a" * 40 + "/edit"
        r = hs.summarize(har([entry("GET", u), entry("GET", h)]))
        tmpl = {e["path_template"] for e in r["endpoints"]}
        self.assertIn("/v1/{uuid}/edit", tmpl)
        self.assertIn("/v1/{hex}/edit", tmpl)

    def test_auth_presence_redacted(self):
        e = entry("GET", "https://a.com/me",
                  headers={"Authorization": "Bearer SECRET_TOKEN_VALUE", "Cookie": "sid=abc"})
        r = hs.summarize(har([e]))
        ep = r["endpoints"][0]
        self.assertIn("authorization", ep["auth_present"])
        self.assertIn("cookie", ep["auth_present"])
        # The secret value must never appear anywhere in the report.
        self.assertNotIn("SECRET_TOKEN_VALUE", json.dumps(r))
        self.assertNotIn("sid=abc", json.dumps(r))

    def test_statuses_collected(self):
        entries = [entry("GET", "https://a.com/x", status=200),
                   entry("GET", "https://a.com/x", status=404)]
        r = hs.summarize(har(entries))
        self.assertEqual(r["endpoints"][0]["statuses"], [200, 404])

    def test_static_assets_excluded(self):
        entries = [entry("GET", "https://a.com/app.js", mime="application/javascript", rtype="script"),
                   entry("GET", "https://a.com/data", mime="application/json")]
        r = hs.summarize(har(entries))
        self.assertEqual(r["endpoint_count"], 1)
        self.assertEqual(r["endpoints"][0]["path_template"], "/data")

    def test_host_filter(self):
        entries = [entry("GET", "https://api.site.com/a"),
                   entry("GET", "https://cdn.other.com/b")]
        r = hs.summarize(har(entries), host="api.site.com")
        self.assertEqual(r["endpoint_count"], 1)

    def test_json_cli_exit_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write(tmp, "c.har", har([entry("GET", "https://a.com/x")]))
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = hs.main([p, "--json"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(buf.getvalue())["endpoint_count"], 1)

    def test_missing_file_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            with redirect_stderr(io.StringIO()):
                self.assertEqual(hs.main([str(Path(tmp) / "nope.har")]), 2)

    def test_bad_json_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.har"
            p.write_text("not json {")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(hs.main([str(p)]), 2)

    def test_oversize_file_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write(tmp, "c.har", har([entry("GET", "https://a.com/x")]))
            with redirect_stderr(io.StringIO()):
                self.assertEqual(hs.main([p, "--max-file", "5"]), 2)


if __name__ == "__main__":
    unittest.main()
