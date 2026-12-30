#!/usr/bin/env python3
"""Watch a JSON endpoint that returns a list of objects; dedupe by an id field.

  watch_http_json.py --name events --url https://api.example.com/events \
      --id-field event_id --items-path data.events --title-field name

The response is a top-level list, or an object with a dotted --items-path to the list.
Repeat --header "Key: Value" for auth headers; take secrets from the environment, for
example --header "Authorization: Bearer $API_TOKEN". Exit 2 on fetch/parse errors.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _watermark import FetchError, Watermark, fetch, format_items_as_markdown  # noqa: E402


def dig(obj, path: str):
    """Dotted lookup: dig({'a': {'b': [1]}}, 'a.b') -> [1]. Digits index into lists."""
    cur = obj
    for part in filter(None, path.split(".")):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None
    return cur


def parse_header(s: str):
    if ":" not in s:
        raise argparse.ArgumentTypeError(f"--header expects 'Key: Value' (got {s!r})")
    k, v = s.split(":", 1)
    return k.strip(), v.strip()


def main() -> int:
    p = argparse.ArgumentParser(description="Poll a JSON endpoint.")
    p.add_argument("--name", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--id-field", default="id")
    p.add_argument("--items-path", default="", help="dotted path to the list, e.g. data.events")
    p.add_argument("--title-field", default="title")
    p.add_argument("--url-field", default="url")
    p.add_argument("--body-field", default="")
    p.add_argument("--max", type=int, default=20)
    p.add_argument("--header", action="append", type=parse_header, default=[], metavar="'Key: Value'")
    p.add_argument("--timeout", type=float, default=20.0)
    a = p.parse_args()
    try:
        raw = fetch(a.url, timeout=a.timeout, headers=dict(a.header))
        data = json.loads(raw.decode("utf-8"))
    except FetchError as e:
        print(f"watch_http_json: {e}", file=sys.stderr)
        return 2
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        print(f"watch_http_json: response is not valid JSON: {e}", file=sys.stderr)
        return 2
    items = dig(data, a.items_path) if a.items_path else data
    if not isinstance(items, list):
        print(f"watch_http_json: items-path {a.items_path!r} did not resolve to a list "
              f"(got {type(items).__name__})", file=sys.stderr)
        return 2
    items = [i for i in items if isinstance(i, dict)]
    try:
        wm = Watermark.load(a.name)
    except ValueError as e:
        print(f"watch_http_json: {e}", file=sys.stderr)
        return 2
    new_items = wm.filter_new(items, id_key=a.id_field)
    wm.save()
    if a.max > 0:
        new_items = new_items[: a.max]
    out = format_items_as_markdown(new_items, title_key=a.title_field, url_key=a.url_field,
                                   body_key=a.body_field or None)
    if out:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
