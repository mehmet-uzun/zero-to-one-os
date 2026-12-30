#!/usr/bin/env python3
"""Hash-bound, single-use approval log for irreversible actions.

The approval belongs to one exact payload (draft text, command, SQL, target
list) at one moment. If the payload changes after the user said yes, the old
approval no longer releases anything. An approved action can be claimed for
execution exactly once, and an outcome that is not known is never retried
automatically.

This is a discipline tool, not a security boundary: it cannot verify who typed
the reply. It records the user's verbatim reply, refuses weak or conditional
replies, and makes payload drift and double execution visible.

Subcommands
-----------
    hash FILE|-                     sha256 of the exact payload bytes
    request --kind K --target T --summary S [--payload FILE] [--count N]
            [--recovery TEXT] [--confirm-phrase TEXT] [--card-out PATH]
            [--embed-payload]       open an approval request, print its id
    approve ID --quote "verbatim reply" [--payload FILE]
    claim ID [--payload FILE]       take the single execution right
    finish ID --outcome done|failed|unknown [--evidence TEXT]
    cancel ID [--reason TEXT]       withdraw before execution
    show ID | list [--open]         read state
    selftest                        run the built-in checks in a temp log

Exit codes
----------
    0  ok
    1  usage error or unreadable input
    2  refused (weak or conditional reply, payload changed, wrong state,
       already claimed)

ApprovalLog: $APPROVAL_LOG, else $XDG_STATE_HOME/irreversible-action-approval/
approvals.jsonl, else ~/.local/state/irreversible-action-approval/
approvals.jsonl. Override per call with --log. Append-only JSONL. Python 3.8+
standard library only; no network.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import sys
import tempfile
import time

try:
    import fcntl  # POSIX only; Windows runs without the lock
except ImportError:  # pragma: no cover
    fcntl = None

KINDS = ["delete", "bulk-edit", "send", "publish", "deploy", "spend", "access", "other"]

# Replies that sound agreeable but are not consent for an irreversible action.
WEAK = {
    "ok", "okay", "k", "sure", "fine", "alright", "sounds good", "go ahead",
    "go", "cool", "yep", "yeah", "whatever", "tamam", "olur", "peki", "uygun",
    "iyi", "tamamdir", "hadi",
}
# Explicit consent words. Matched as whole words after normalization.
STRONG_WORDS = {"yes", "approve", "approved", "confirm", "confirmed", "evet", "onaylıyorum", "onayliyorum"}
STRONG_PHRASES = ("do it", "onay veriyorum")
# Any of these in the reply means it is not an unconditional yes.
HOLD_WORDS = {
    "no", "not", "dont", "don't", "wait", "stop", "hold", "but", "except",
    "only", "unless", "first", "later", "hayır", "hayir", "bekle", "dur",
    "yapma", "değil", "degil", "ama", "sadece", "hariç", "haric", "önce",
}


# --------------------------------------------------------------------- log


def default_log():
    explicit = os.environ.get("APPROVAL_LOG")
    if explicit:
        return explicit
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
    return os.path.join(base, "irreversible-action-approval", "approvals.jsonl")


class ApprovalLog:
    def __init__(self, path):
        self.path = os.path.abspath(path)

    def _ensure(self):
        directory = os.path.dirname(self.path)
        os.makedirs(directory, mode=0o700, exist_ok=True)
        if not os.path.exists(self.path):
            fd = os.open(self.path, os.O_CREAT | os.O_WRONLY, 0o600)
            os.close(fd)

    def read(self):
        if not os.path.exists(self.path):
            return []
        rows = []
        with open(self.path, "r", encoding="utf-8") as handle:
            for number, line in enumerate(handle, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    sys.stderr.write("warning: unreadable log line %d skipped\n" % number)
        return rows

    def transact(self, fn):
        """Read, decide and append under one exclusive lock."""
        self._ensure()
        with open(self.path, "a+", encoding="utf-8") as handle:
            if fcntl is not None:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                handle.seek(0)
                rows = []
                for line in handle:
                    line = line.strip()
                    if line:
                        try:
                            rows.append(json.loads(line))
                        except ValueError:
                            continue
                new_rows, code, message = fn(rows)
                handle.seek(0, os.SEEK_END)
                for row in new_rows:
                    handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            finally:
                if fcntl is not None:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        return code, message


def state_of(rows, action_id):
    """Replay the rows of one id. Returns a dict or None."""
    state = None
    for row in rows:
        if row.get("id") != action_id:
            continue
        event = row.get("event")
        if event == "request":
            state = dict(row)
            state["state"] = "requested"
        elif state is None:
            continue
        elif event == "approve":
            state["state"] = "approved"
            state["quote"] = row.get("quote")
            state["approved_ts"] = row.get("ts")
        elif event == "claim":
            state["state"] = "claimed"
            state["claim_token"] = row.get("claim_token")
        elif event == "finish":
            state["state"] = {"done": "done", "failed": "failed", "unknown": "unknown"}[row.get("outcome")]
            state["evidence"] = row.get("evidence")
        elif event == "cancel":
            state["state"] = "cancelled"
            state["reason"] = row.get("reason")
    return state


# ----------------------------------------------------------------- helpers


def read_payload(path):
    if path == "-":
        return sys.stdin.buffer.read()
    with open(path, "rb") as handle:
        return handle.read()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def normalize(text):
    text = text.lower().replace("’", "'")
    text = re.sub(r"[^\w\s']", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def consent_problem(quote, confirm_phrase=None):
    """Return why the reply is not explicit consent, or None when it is."""
    plain = normalize(quote)
    if not plain:
        return "empty reply"
    words = set(plain.split())
    holds = sorted(words & HOLD_WORDS)
    if holds:
        return "reply contains a hold or condition word (%s); treat a changed scope as a new card" % ", ".join(holds)
    if confirm_phrase:
        if normalize(confirm_phrase) not in plain:
            return "the typed confirmation phrase %r is missing from the reply" % confirm_phrase
        return None
    if plain in WEAK:
        return "%r is agreement, not explicit consent; ask for 'yes'" % quote.strip()
    if words & STRONG_WORDS or any(p in plain for p in STRONG_PHRASES):
        return None
    return "no explicit 'yes' in the reply; ask again with the card"


def now():
    return int(time.time())


def card_markdown(req, payload_text=None):
    lines = [
        "# Approval needed: %s" % req["kind"],
        "",
        "- Id: `%s`" % req["id"],
        "- Target: %s" % req["target"],
        "- What: %s" % req["summary"],
    ]
    if req.get("count") is not None:
        lines.append("- Count: %s" % req["count"])
    lines.append("- Recovery: %s" % (req.get("recovery") or "NOT recoverable, permanent"))
    if req.get("payload_sha256"):
        lines.append("- Payload sha256: `%s`" % req["payload_sha256"][:16])
    if req.get("confirm_phrase"):
        lines.append("- To approve, reply with the exact phrase: `%s`" % req["confirm_phrase"])
    else:
        lines.append("- To approve, reply with an explicit `yes`. Anything else is not consent.")
    if payload_text is not None:
        lines += ["", "## Exact payload", "", "```text", payload_text.rstrip("\n"), "```"]
    lines += ["", "Nothing has been executed. This card was written because no one was available to answer."]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- commands


def cmd_hash(args):
    print(sha256(read_payload(args.file)))
    return 0


def cmd_request(args):
    payload = read_payload(args.payload) if args.payload else None
    req = {
        "v": 1,
        "event": "request",
        "id": secrets.token_hex(4),
        "ts": now(),
        "kind": args.kind,
        "target": args.target,
        "summary": args.summary,
        "count": args.count,
        "recovery": args.recovery,
        "confirm_phrase": args.confirm_phrase,
        "payload_sha256": sha256(payload) if payload is not None else None,
    }

    def apply(rows):
        return [req], 0, None

    ApprovalLog(args.log).transact(apply)
    print("REQUESTED %s" % req["id"])
    if req["payload_sha256"]:
        print("payload sha256 %s" % req["payload_sha256"][:16])
    if args.card_out:
        text = None
        if args.embed_payload and payload is not None:
            text = payload.decode("utf-8", errors="replace")
        directory = os.path.dirname(os.path.abspath(args.card_out))
        os.makedirs(directory, exist_ok=True)
        with open(args.card_out, "w", encoding="utf-8") as handle:
            handle.write(card_markdown(req, text))
        print("card written to %s" % args.card_out)
    return 0


def cmd_approve(args):
    payload_hash = sha256(read_payload(args.payload)) if args.payload else None

    def apply(rows):
        st = state_of(rows, args.id)
        if st is None:
            return [], 2, "REFUSED: no request with id %s" % args.id
        if st["state"] != "requested":
            return [], 2, "REFUSED: %s is %s, not awaiting approval" % (args.id, st["state"])
        problem = consent_problem(args.quote, st.get("confirm_phrase"))
        if problem:
            return [], 2, "REFUSED: %s" % problem
        if payload_hash and st.get("payload_sha256") and payload_hash != st["payload_sha256"]:
            return [], 2, "REFUSED: payload changed after the card was shown; open a new request"
        row = {"v": 1, "event": "approve", "id": args.id, "ts": now(), "quote": args.quote,
               "payload_sha256": st.get("payload_sha256")}
        return [row], 0, "APPROVED %s" % args.id

    code, message = ApprovalLog(args.log).transact(apply)
    print(message) if code == 0 else sys.stderr.write(message + "\n")
    return code


def cmd_claim(args):
    payload_hash = sha256(read_payload(args.payload)) if args.payload else None

    def apply(rows):
        st = state_of(rows, args.id)
        if st is None:
            return [], 2, "REFUSED: no request with id %s" % args.id
        if st["state"] != "approved":
            return [], 2, "REFUSED: %s is %s; only an approved, unclaimed action can run" % (args.id, st["state"])
        if st.get("payload_sha256"):
            if not payload_hash:
                return [], 2, "REFUSED: this approval is bound to a payload; pass --payload with the exact file"
            if payload_hash != st["payload_sha256"]:
                return [], 2, "REFUSED: payload differs from the approved one; a new approval is required"
        token = secrets.token_hex(8)
        row = {"v": 1, "event": "claim", "id": args.id, "ts": now(), "claim_token": token}
        return [row], 0, "CLAIMED %s: execute exactly once now, then run finish" % args.id

    code, message = ApprovalLog(args.log).transact(apply)
    print(message) if code == 0 else sys.stderr.write(message + "\n")
    return code


def cmd_finish(args):
    def apply(rows):
        st = state_of(rows, args.id)
        if st is None:
            return [], 2, "REFUSED: no request with id %s" % args.id
        if st["state"] not in ("claimed", "unknown"):
            return [], 2, "REFUSED: %s is %s; finish needs a claimed action" % (args.id, st["state"])
        if st["state"] == "unknown" and args.outcome == "unknown":
            return [], 2, "REFUSED: already unknown; reconcile with done or failed plus --evidence"
        if st["state"] == "unknown" and not args.evidence:
            return [], 2, "REFUSED: closing an unknown outcome needs --evidence of what actually happened"
        row = {"v": 1, "event": "finish", "id": args.id, "ts": now(), "outcome": args.outcome,
               "evidence": args.evidence}
        note = ""
        if args.outcome == "unknown":
            note = ("; do NOT retry automatically. Check the target system, then run "
                    "finish %s --outcome done|failed --evidence '...'" % args.id)
        if args.outcome == "failed":
            note = "; a retry is a new action and needs a new approval"
        return [row], 0, "FINISHED %s as %s%s" % (args.id, args.outcome, note)

    code, message = ApprovalLog(args.log).transact(apply)
    print(message) if code == 0 else sys.stderr.write(message + "\n")
    return code


def cmd_cancel(args):
    def apply(rows):
        st = state_of(rows, args.id)
        if st is None:
            return [], 2, "REFUSED: no request with id %s" % args.id
        if st["state"] not in ("requested", "approved"):
            return [], 2, "REFUSED: %s is %s; only an action that has not started can be cancelled" % (args.id, st["state"])
        row = {"v": 1, "event": "cancel", "id": args.id, "ts": now(), "reason": args.reason}
        return [row], 0, "CANCELLED %s" % args.id

    code, message = ApprovalLog(args.log).transact(apply)
    print(message) if code == 0 else sys.stderr.write(message + "\n")
    return code


def describe(st):
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(st.get("ts", 0)))
    return "%s  %-9s %-9s %s  %s -> %s" % (
        st["id"], st["state"], st["kind"], when, st["summary"][:50], st["target"][:40])


def cmd_show(args):
    st = state_of(ApprovalLog(args.log).read(), args.id)
    if st is None:
        sys.stderr.write("no request with id %s\n" % args.id)
        return 1
    print(json.dumps(st, indent=2, ensure_ascii=False, sort_keys=True))
    return 0


def cmd_list(args):
    rows = ApprovalLog(args.log).read()
    ids = []
    for row in rows:
        if row.get("event") == "request" and row.get("id") not in ids:
            ids.append(row["id"])
    shown = 0
    for action_id in ids:
        st = state_of(rows, action_id)
        if args.open and st["state"] in ("done", "failed", "cancelled"):
            continue
        print(describe(st))
        shown += 1
    if not shown:
        print("(no matching approvals in %s)" % ApprovalLog(args.log).path)
    return 0


# ---------------------------------------------------------------- selftest


def run_selftest():
    work = tempfile.mkdtemp(prefix="approval-log-selftest-")
    log = os.path.join(work, "approvals.jsonl")
    payload = os.path.join(work, "draft.txt")
    with open(payload, "w", encoding="utf-8") as handle:
        handle.write("Hello Acme team, the release ships on Friday.\n")
    failures = []

    def run(argv, expect, label):
        out = sys.stdout
        sys.stdout = open(os.devnull, "w")
        err = sys.stderr
        sys.stderr = sys.stdout
        try:
            code = main(["--log", log] + argv)
        finally:
            sys.stdout.close()
            sys.stdout, sys.stderr = out, err
        status = "ok" if code == expect else "FAIL (got %d)" % code
        if code != expect:
            failures.append(label)
        print("  %-52s exit %d  %s" % (label, expect, status))

    def last_id():
        return [r for r in ApprovalLog(log).read() if r.get("event") == "request"][-1]["id"]

    run(["request", "--kind", "send", "--target", "team list", "--summary", "release note",
         "--payload", payload], 0, "request with payload")
    rid = last_id()
    run(["approve", rid, "--quote", "ok"], 2, "weak reply 'ok' is refused")
    run(["approve", rid, "--quote", "yes but not to the partners"], 2, "conditional yes is refused")
    run(["approve", rid, "--quote", "Yes, send it."], 0, "explicit yes is accepted")
    with open(payload, "a", encoding="utf-8") as handle:
        handle.write("PS: edited after approval\n")
    run(["claim", rid, "--payload", payload], 2, "changed payload cannot be claimed")
    run(["cancel", rid, "--reason", "draft edited"], 0, "cancel before execution")

    run(["request", "--kind", "delete", "--target", "orders table", "--summary", "purge test rows",
         "--count", "412", "--confirm-phrase", "delete 412 rows"], 0, "request with typed phrase")
    rid = last_id()
    run(["approve", rid, "--quote", "yes"], 2, "plain yes without the typed phrase is refused")
    run(["approve", rid, "--quote", "delete 412 rows"], 0, "typed phrase is accepted")
    run(["claim", rid], 0, "first claim wins")
    run(["claim", rid], 2, "second claim is refused")
    run(["finish", rid, "--outcome", "unknown"], 0, "unknown outcome recorded")
    run(["finish", rid, "--outcome", "done"], 2, "closing unknown without evidence is refused")
    run(["finish", rid, "--outcome", "done", "--evidence", "count(*) = 0"], 0, "reconciled with evidence")

    if os.path.realpath(work).startswith(os.path.realpath(tempfile.gettempdir())):
        for name in ("approvals.jsonl", "draft.txt"):
            try:
                os.remove(os.path.join(work, name))
            except OSError:
                pass
        try:
            os.rmdir(work)
        except OSError:
            pass
    if failures:
        print("selftest FAILED: %s" % ", ".join(failures))
        return 1
    print("selftest passed")
    return 0


# -------------------------------------------------------------------- main


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Hash-bound, single-use approval log for irreversible actions.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--log", default=None, help="log path (default: %s)" % default_log())
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("hash", help="sha256 of a payload")
    p.add_argument("file")
    p.set_defaults(func=cmd_hash)

    p = sub.add_parser("request", help="open an approval request")
    p.add_argument("--kind", required=True, choices=KINDS)
    p.add_argument("--target", required=True, help="exact target: path, table, recipient, environment")
    p.add_argument("--summary", required=True, help="what will happen, one line")
    p.add_argument("--payload", help="exact payload file to bind ('-' for stdin)")
    p.add_argument("--count", type=int, help="number of affected items")
    p.add_argument("--recovery", help="how to undo, or leave empty for permanent")
    p.add_argument("--confirm-phrase", help="exact phrase the user must type to approve")
    p.add_argument("--card-out", help="also write a Markdown card here (unattended runs)")
    p.add_argument("--embed-payload", action="store_true", help="include the payload text in the card")
    p.set_defaults(func=cmd_request)

    p = sub.add_parser("approve", help="record the user's verbatim reply")
    p.add_argument("id")
    p.add_argument("--quote", required=True, help="the user's reply, verbatim")
    p.add_argument("--payload", help="re-check that the payload is unchanged")
    p.set_defaults(func=cmd_approve)

    p = sub.add_parser("claim", help="take the single execution right")
    p.add_argument("id")
    p.add_argument("--payload", help="the exact payload about to be used")
    p.set_defaults(func=cmd_claim)

    p = sub.add_parser("finish", help="record the outcome")
    p.add_argument("id")
    p.add_argument("--outcome", required=True, choices=["done", "failed", "unknown"])
    p.add_argument("--evidence", help="what proves the outcome (ids, counts, read-back)")
    p.set_defaults(func=cmd_finish)

    p = sub.add_parser("cancel", help="withdraw before execution")
    p.add_argument("id")
    p.add_argument("--reason")
    p.set_defaults(func=cmd_cancel)

    p = sub.add_parser("show", help="print one approval")
    p.add_argument("id")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("list", help="list approvals")
    p.add_argument("--open", action="store_true", help="hide done, failed and cancelled")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("selftest", help="run built-in checks in a temp log")
    p.set_defaults(func=lambda a: run_selftest())

    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 1
    if args.log is None:
        args.log = default_log()
    try:
        return args.func(args)
    except OSError as err:
        sys.stderr.write("error: %s\n" % err)
        sys.stderr.write("hint: pass --log ./.approvals/approvals.jsonl if the default state dir is not writable\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
