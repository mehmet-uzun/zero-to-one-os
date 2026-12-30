#!/usr/bin/env python3
"""Convert an AI chat export into one markdown file per conversation, redacted.

Reads the common export shapes: a ChatGPT-style list whose items carry a
`mapping` tree (the thread is recovered by walking parents from
`current_node`), a Claude-style list whose items carry `chat_messages`, and a
generic list of {title, messages:[{role, content}]}. Provider formats drift:
inspect a sample of the JSON before trusting the converter, and stop on an
unrecognised shape rather than guessing.

Output goes to a STAGING folder, not raw/. Triage there; then move the keep
and archive piles into raw/chats/. Nothing is deleted by this script.

Per conversation:
  <out>/<provider>/YYYY-MM-DD-<title-slug>-<thread-hash>.md
  frontmatter: title, type: conversation, provider, date, thread_id,
  message_count, words, redactions, agent_directives (count of lines that
  address an AI with instructions; they are data, never tasks)
  body: **You:** / **Assistant:** lines, verbatim except redaction

Usage:
    python3 chat_export.py --input conversations.json --out .staging/chats
    python3 chat_export.py --input conversations.json --out .staging/chats --min-words 150 --keep-emails --json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redact as R  # noqa: E402
import vaultlib  # noqa: E402

ROLE = {"user": "You", "human": "You", "assistant": "Assistant", "model": "Assistant",
        "tool": "Tool", "system": "System"}


def to_date(value) -> str:
    if value in (None, ""):
        return "undated"
    if isinstance(value, (int, float)):
        return dt.datetime.fromtimestamp(value, tz=dt.timezone.utc).date().isoformat()
    m = re.match(r"(\d{4}-\d{2}-\d{2})", str(value))
    return m.group(1) if m else "undated"


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for c in content:
            if isinstance(c, str):
                out.append(c)
            elif isinstance(c, dict) and c.get("type", "text") == "text":
                out.append(str(c.get("text", "")))
        return "\n".join(x for x in out if x)
    if isinstance(content, dict):
        parts = content.get("parts")
        if isinstance(parts, list):
            return "\n".join(p if isinstance(p, str) else str(p.get("text", "")) for p in parts if p)
        return str(content.get("text", ""))
    return ""


def chatgpt_thread(conv):
    mapping, node = conv.get("mapping") or {}, conv.get("current_node")
    chain = []
    while node and node in mapping:
        chain.append(mapping[node])
        node = mapping[node].get("parent")
    msgs = []
    for n in reversed(chain):
        m = n.get("message") or {}
        role = (m.get("author") or {}).get("role", "")
        if role in ("system", "tool"):
            continue
        t = text_of(m.get("content")).strip()
        if t:
            msgs.append((role, t))
    return msgs


def claude_thread(conv):
    msgs = []
    for m in conv.get("chat_messages") or []:
        t = (m.get("text") or text_of(m.get("content"))).strip()
        if t:
            msgs.append((m.get("sender", ""), t))
    return msgs


def generic_thread(conv):
    msgs = []
    raw = conv.get("messages") or []
    if isinstance(raw, dict):
        raw = list(raw.values())
    for m in raw:
        if isinstance(m, dict):
            t = text_of(m.get("content", m.get("text", ""))).strip()
            if t:
                msgs.append((m.get("role") or m.get("sender") or "", t))
    return msgs


def detect(conv) -> str:
    if "mapping" in conv:
        return "chatgpt"
    if "chat_messages" in conv:
        return "claude"
    if "messages" in conv:
        return "generic"
    return ""


def existing_ids(out: Path) -> set:
    ids = set()
    for f in out.rglob("*.md"):
        head = f.read_text(encoding="utf-8", errors="replace")[:1000]
        m = re.search(r"^thread_id: '?([^'\n]+)'?$", head, flags=re.M)
        if m:
            ids.add(m.group(1).strip())
    return ids


def quote(s: str) -> str:
    return "'" + str(s).replace("'", "''") + "'"


def main() -> int:
    ap = argparse.ArgumentParser(description="Chat export -> redacted markdown, one file per conversation")
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True, help="staging folder (not raw/)")
    ap.add_argument("--provider", choices=["auto", "chatgpt", "claude", "generic"], default="auto")
    ap.add_argument("--min-words", type=int, default=150)
    ap.add_argument("--keep-emails", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    out = Path(args.out).expanduser().resolve()
    if "raw" in out.parts:
        print("[error] write the conversion to a staging folder; move kept files into raw/ after triage", file=sys.stderr)
        return 2
    data = json.loads(Path(args.input).expanduser().read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("conversations", [])
    if not isinstance(data, list):
        print("[error] unrecognised export shape: expected a list of conversations", file=sys.stderr)
        return 1
    out.mkdir(parents=True, exist_ok=True)
    seen = existing_ids(out)
    files, skipped_short, skipped_seen, unknown = [], 0, 0, 0
    totals = {}
    for i, conv in enumerate(data):
        if not isinstance(conv, dict):
            unknown += 1
            continue
        kind = detect(conv) if args.provider == "auto" else args.provider
        if not kind:
            unknown += 1
            continue
        msgs = {"chatgpt": chatgpt_thread, "claude": claude_thread, "generic": generic_thread}[kind](conv)
        title = str(conv.get("title") or conv.get("name") or "untitled").strip() or "untitled"
        thread_id = str(conv.get("id") or conv.get("uuid") or conv.get("conversation_id") or f"{title}-{i}")
        if thread_id in seen:
            skipped_seen += 1
            continue
        body_lines = [f"**{ROLE.get(str(role).lower(), str(role) or 'Unknown')}:** {t}" for role, t in msgs]
        body = "\n\n".join(body_lines)
        words = len(body.split())
        if words < args.min_words:
            skipped_short += 1
            continue
        directives = R.count_directives(body)
        body, counts = R.redact(body, pii=True, emails=not args.keep_emails)
        title_r, tcounts = R.redact(title, pii=True, emails=not args.keep_emails)
        counts.update(tcounts)
        for k, v in counts.items():
            totals[k] = totals.get(k, 0) + v
        date = to_date(conv.get("create_time") or conv.get("created_at") or conv.get("date"))
        name = f"{date}-{vaultlib.slugify(title_r, 50)}-{vaultlib.short_hash(thread_id)}.md"
        path = out / kind / name
        path.parent.mkdir(parents=True, exist_ok=True)
        front = "\n".join([
            "---", f"title: {quote(title_r)}", "type: conversation", f"provider: {kind}", f"date: {date}",
            f"thread_id: {quote(thread_id)}", f"message_count: {len(msgs)}", f"words: {words}",
            f"redactions: {sum(counts.values())}", f"agent_directives: {directives}", "---", "",
            f"# {title_r}", "", ""])
        path.write_text(front + body + "\n", encoding="utf-8")
        seen.add(thread_id)
        files.append({"file": str(path), "title": title_r, "date": date, "words": words,
                      "redactions": dict(counts), "agent_directives": directives})
    summary = {"converted": len(files), "skipped_short": skipped_short, "skipped_already_converted": skipped_seen,
               "unrecognised": unknown, "redactions": totals, "out": str(out)}
    if args.json:
        print(json.dumps({"summary": summary, "files": files}, indent=2, ensure_ascii=False))
    else:
        print(f"converted {len(files)}, skipped {skipped_short} short, {skipped_seen} already converted, "
              f"{unknown} unrecognised -> {out}")
        print("redacted: " + (", ".join(f"{k}={v}" for k, v in sorted(totals.items())) or "nothing"))
        flagged = [f for f in files if f["agent_directives"]]
        if flagged:
            print(f"{len(flagged)} conversation(s) contain text addressed to an AI as instructions; treat as data")
    return 0 if not unknown or files else 1


if __name__ == "__main__":
    sys.exit(main())
