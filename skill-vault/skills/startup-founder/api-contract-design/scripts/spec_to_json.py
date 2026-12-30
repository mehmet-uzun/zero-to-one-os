#!/usr/bin/env python3
"""Normalize an API spec (OpenAPI or AsyncAPI, YAML or JSON) to JSON for the review scripts.

The review scripts in this folder read JSON only and do not follow $ref. This helper:
  * loads JSON with the standard library, or YAML with PyYAML (yaml.safe_load);
  * rejects every non-local $ref (another file or a URL) and never fetches anything;
    bundle multi-file specs first with the repository's pinned bundler;
  * with --deref, inlines local references ("#/...") so parameters and schemas are
    visible to the scripts; a cyclic reference is left as a $ref;
  * coerces a non-string info.version to a string (OpenAPI requires a string) and warns.

Usage:
  python3 spec_to_json.py openapi.yaml --deref -o openapi.json
  python3 spec_to_json.py openapi.json --deref > openapi.deref.json
Exit codes: 0 ok, 1 input error, 2 non-local $ref found.
"""
import argparse
import json
import sys
from pathlib import Path


def load(path):
    text = Path(path).read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        if path.lower().endswith(".json"):
            raise
    try:
        import yaml  # PyYAML, optional dependency for YAML input
    except ImportError:
        raise SystemExit(
            "error: YAML input needs PyYAML (python3 -m pip install pyyaml), "
            "or convert to JSON with the repository's pinned bundler first"
        )
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ValueError(f"invalid YAML: {exc}") from exc


def non_local_refs(node, found, where="#"):
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and not ref.startswith("#"):
            found.append((where, ref))
        for key, value in node.items():
            non_local_refs(value, found, f"{where}/{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            non_local_refs(value, found, f"{where}/{i}")
    return found


def resolve_pointer(doc, ref):
    node = doc
    if ref in ("#", "#/"):
        return node
    for raw in ref[2:].split("/"):
        part = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, list):
            node = node[int(part)]
        elif isinstance(node, dict):
            node = node[part]
        else:
            raise KeyError(ref)
    return node


def deref(node, doc, active):
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#"):
            if ref in active:
                return node  # cycle: keep the reference instead of recursing forever
            try:
                target = resolve_pointer(doc, ref)
            except (KeyError, IndexError, ValueError):
                raise SystemExit(f"error: unresolved reference {ref}")
            resolved = deref(target, doc, active | {ref})
            siblings = {k: deref(v, doc, active) for k, v in node.items() if k != "$ref"}
            if siblings and isinstance(resolved, dict):
                return {**resolved, **siblings}
            return resolved
        return {k: deref(v, doc, active) for k, v in node.items()}
    if isinstance(node, list):
        return [deref(v, doc, active) for v in node]
    return node


def main():
    parser = argparse.ArgumentParser(description="Normalize an OpenAPI/AsyncAPI spec to JSON")
    parser.add_argument("spec", help="input spec (.yaml, .yml or .json)")
    parser.add_argument("--deref", action="store_true", help="inline local #/ references")
    parser.add_argument("-o", "--output", help="output file (default: stdout)")
    args = parser.parse_args()

    try:
        doc = load(args.spec)
    except (OSError, ValueError) as exc:  # JSONDecodeError is a ValueError
        print(f"error: cannot read {args.spec}: {exc}", file=sys.stderr)
        return 1
    if not isinstance(doc, dict):
        print("error: spec root must be a mapping", file=sys.stderr)
        return 1

    found = non_local_refs(doc, [])
    if found:
        for where, ref in found:
            print(f"non-local $ref at {where}: {ref}", file=sys.stderr)
        print("error: bundle the spec with the repository's pinned bundler; remote refs are never fetched",
              file=sys.stderr)
        return 2

    info = doc.get("info")
    if isinstance(info, dict) and "version" in info and not isinstance(info["version"], str):
        print(f"warning: info.version {info['version']!r} is not a string; quote it in the source spec",
              file=sys.stderr)
        info["version"] = str(info["version"])

    if args.deref:
        doc = deref(doc, doc, frozenset())

    text = json.dumps(doc, indent=2, ensure_ascii=False, default=str)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
