#!/usr/bin/env python3
"""robots.txt matcher after RFC 9309 (stdlib only).

Identical copy in technical-seo/scripts and site-crawl/scripts; tests/test_robots_rules.py keeps them equal.
"""

from __future__ import annotations

import re
import string
from urllib.parse import quote, urlparse

_PCT = re.compile(r"%([0-9A-Fa-f]{2})")
_UNRESERVED = set(string.ascii_letters + string.digits + "-._~")


def _norm_path(text: str, *, literal: bool) -> str:
    """One percent-encoding form for rules and URLs, so they compare byte for byte (RFC 9309, 2.2.2)."""
    text = _PCT.sub(lambda m: chr(int(m.group(1), 16)) if chr(int(m.group(1), 16)) in _UNRESERVED
                    else m.group(0).upper(), text)
    text = quote(text, safe="%/?:@!$&'()*+,;=~[]")
    return text.replace("*", "%2A").replace("$", "%24") if literal else text


def _rule_matches(pattern: str, path: str) -> bool:
    """Prefix match with * and a trailing $. Greedy left-to-right search, no regex, so no backtracking."""
    anchored = pattern.endswith("$")
    parts = [p.replace("$", "%24") for p in (pattern[:-1] if anchored else pattern).split("*")]
    if not path.startswith(parts[0]):
        return False
    if len(parts) == 1:
        return not anchored or path == parts[0]
    pos = len(parts[0])
    for part in parts[1:-1] if anchored else parts[1:]:
        found = path.find(part, pos)
        if found < 0:
            return False
        pos = found + len(part)
    return not anchored or (path.endswith(parts[-1]) and len(path) - len(parts[-1]) >= pos)


class RobotsRules:
    """robots.txt matcher after RFC 9309: * and $, longest rule wins, allow wins ties, same-agent groups
    merge, and a named group replaces the * group. urllib.robotparser applies the first rule, without wildcards."""

    def __init__(self, text: str = ""):
        self.groups: dict = {}
        agents, in_rules = [], False
        for line in text.splitlines():
            key, sep, value = line.split("#", 1)[0].partition(":")
            key, value = key.strip().lower(), value.strip()
            if not sep:
                continue
            if key == "user-agent":
                if in_rules:
                    agents, in_rules = [], False
                token = "*" if value.startswith("*") else self._token(value)
                if token:
                    agents.append(token)
                    self.groups.setdefault(token, [])
            elif key in ("allow", "disallow"):
                in_rules = True
                if value:  # an empty value restricts nothing
                    for agent in agents:
                        self.groups[agent].append((key == "allow", _norm_path(value, literal=False)))

    @staticmethod
    def _token(agent: str) -> str:
        return re.match(r"[A-Za-z_-]*", agent).group(0).lower()

    def can_fetch(self, agent: str, url: str) -> bool:
        p = urlparse(url)
        path = _norm_path((p.path or "/") + (f";{p.params}" if p.params else "") + (f"?{p.query}" if p.query else ""),
                          literal=True)
        if path == "/robots.txt":
            return True
        rules = self.groups.get(self._token(agent), self.groups.get("*", []))
        hits = [(len(pattern), allow) for allow, pattern in rules if _rule_matches(pattern, path)]
        return max(hits)[1] if hits else True
