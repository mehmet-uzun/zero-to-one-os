#!/usr/bin/env python3
"""outreach_message_builder.py: assemble one message and refuse the template.

Outreach fails for one structural reason: the message could have been sent to
anyone. This tool will not assemble a message without a person-specific line
(something you could only write after reading what this person did), and it
refuses an ask in a first-touch request note, because the note earns the
conversation, not the meeting. Character caps come from the platform profile.

Message types: request_note, dm, paid_message, followup.
A --profile file may also override send_rule and followup_rule (for example the Instagram
DM profile in instagram-playbook/assets/dm_profile.json: two follow-ups, +4 and +10 days).
Nothing is sent; you paste and send, one person at a time.

Exit codes: 0 PASS, 2 WARN, 3 FAIL (missing specific line, over cap, premature
pitch/ask), 4 bad input.
Stdlib only. No network.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import platform_profile  # noqa: E402

DEAD_PHRASES = [
    ("i came across your profile", "Tells them nothing. Say what you were reading when you found them."),
    ("i'd love to pick your brain", "Asks for unpaid time with no bounded question."),
    ("i would love to pick your brain", "Asks for unpaid time with no bounded question."),
    ("hope this finds you well", "Filler. Start with the specific line."),
    ("hope you're doing well", "Filler. Start with the specific line."),
    ("quick question", "It is never quick."),
    ("just following up", "Say what changed since last time, or do not follow up."),
    ("touch base", "Says nothing about what you want."),
    ("synergy", "Nobody has ever replied to this word."),
    ("i'll keep it short", "Keep it short instead of announcing it."),
    ("as a fellow", "Category membership is not a reason to connect."),
    ("i see we're both in", "So are millions of others."),
    ("let's connect", "A request with no reason attached."),
    ("15 minutes of your time", "Fine as a second-touch ask; never in a first-touch note."),
]
PITCH_RE = re.compile(r"\b(our (product|platform|solution|service|tool)|we help companies|book a (call|demo)|schedule a (call|demo)|"
                      r"are you the right person|decision[- ]maker|i'?d like to show you|free trial|pricing|proposal)\b", re.I)
ASK_RE = re.compile(r"\b(call|chat|meeting|demo|coffee|zoom|15 min|30 min|hop on|jump on)\b", re.I)
SAMPLE = {"type": "request_note", "recipient": "Alex",
          "specific_line": "Your teardown of the migration rollout matched what broke for us at step three.",
          "reason": "I am working the same problem from the platform side and would like to follow what you publish.",
          "ask": "", "premium": False}


def assemble(p):
    chunks = []
    name = (p.get("recipient") or "").strip()
    if name:
        chunks.append(f"{name},")
    for k in ("specific_line", "reason", "ask"):
        v = (p.get(k) or "").strip()
        if v:
            chunks.append(v)
    return " ".join(chunks).strip()


def validate(text, p, mtype, premium, prof):
    f, low = [], text.lower()

    def add(sev, check, finding, fix):
        f.append({"severity": sev, "check": check, "finding": finding, "fix": fix})

    sp = (p.get("specific_line") or "").strip()
    if not sp:
        add("blocking", "person-specific-line", "No person-specific line; without it this is a template.",
            "Read one thing they published and quote the part you used or disagreed with. If you will not spend three minutes reading, do not spend theirs.")
    elif len(sp.split()) < 6:
        add("major", "person-specific-line", f"The specific line is {len(sp.split())} words, too short to prove you read anything.",
            "Name the artifact and the part of it that mattered.")
    elif not re.search(r"\b(your|you)\b", sp, re.I):
        add("warning", "person-specific-line", "The specific line does not refer to them.", "Anchor it: 'your post on...', 'the talk you gave on...'.")
    cap = prof["caps"][mtype]["premium" if premium else "free"]
    n = len(text)
    if n > cap:
        add("blocking", "length", f"{n} characters, {n - cap} over the {cap}-character cap for {mtype}.",
            "Cut the reason, keep the specific line. The reason can wait for the reply.")
    elif mtype in ("dm", "paid_message", "followup") and n > prof["dm_comfort"]:
        add("warning", "length", f"{n} characters; past ~{prof['dm_comfort']} the message is a wall on a phone.",
            "One specific line, one reason, one bounded ask.")
    if mtype == "request_note":
        if (p.get("ask") or "").strip():
            add("blocking", "premature-ask", "A request note carries an ask.",
                "Move it. In large third-party samples the note barely moves acceptance but roughly doubles the post-accept reply rate: it earns the conversation, not the meeting.")
        if PITCH_RE.search(low):
            add("blocking", "pitch-on-first-touch", "Pitch language in a first-touch note.", "Delete it.")
        if not (p.get("reason") or "").strip():
            add("warning", "reason", "No reason to connect stated.", "One clause: what you want to follow, learn or compare.")
    elif PITCH_RE.search(low) and not ASK_RE.search(low):
        add("warning", "pitch-without-ask", "Product language with no clear, bounded ask.", "Make the ask explicit and small, or cut the product language.")
    dead = [(ph, why) for ph, why in DEAD_PHRASES if ph in low]
    if dead:
        add("major", "dead-phrases", "Phrases that mark this as bulk: " + "; ".join(f"'{a}' ({b})" for a, b in dead),
            "Cut each one. What remains is specific or nothing; nothing beats bulk.")
    if (p.get("recipient") or "").strip().lower() in ("there", "team", "sir", "madam", "friend", "connection"):
        add("major", "salutation", f"'{p['recipient']}' is a placeholder greeting.", "Use their name as they spell it.")
    return f


def build(p, mtype, premium, prof):
    text = assemble(p)
    fs = validate(text, p, mtype, premium, prof)
    verdict, code = ("FAIL", 3) if any(x["severity"] == "blocking" for x in fs) else ("WARN", 2) if fs else ("PASS", 0)
    return {"verdict": verdict, "exit_code": code, "type": mtype, "premium": premium, "message": text, "chars": len(text),
            "cap": prof["caps"][mtype]["premium" if premium else "free"], "findings": fs,
            "send_rule": prof.get("send_rule", "Paste and send this yourself, to this one person. "
                                  "Automating the send violates platform terms."),
            "followup_rule": prof.get("followup_rule", "One follow-up, at least a week later, only with something "
                                      "new to say.")}


def render_human(r):
    out = [f"Outreach ({r['type']}): {r['verdict']}  [{r['chars']}/{r['cap']} chars]", "=" * 56, "", r["message"] or "(nothing assembled)", ""]
    if r["findings"]:
        out.append("Findings:")
        for f in r["findings"]:
            out.append(f"  [{f['severity'].upper():<8}] {f['check']}: {f['finding']}\n             fix: {f['fix']}")
    else:
        out.append("No findings.")
    out += ["", r["send_rule"], "", r["followup_rule"]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Assemble one outreach message (PASS=0 / WARN=2 / FAIL=3). Nothing is sent.")
    ap.add_argument("--type", choices=["request_note", "dm", "paid_message", "followup"], default="request_note")
    ap.add_argument("--recipient")
    ap.add_argument("--specific-line")
    ap.add_argument("--reason")
    ap.add_argument("--ask", default="")
    ap.add_argument("--premium", action="store_true", help="Use the higher cap tier of the profile.")
    ap.add_argument("--profile", help="JSON file overriding platform_profile.DEFAULT keys.")
    ap.add_argument("--input", help="JSON file with the parts ('-' for stdin).")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--print-schema", action="store_true")
    a = ap.parse_args()
    prof = platform_profile.load(a.profile)
    if a.print_schema:
        print(json.dumps(SAMPLE, indent=2))
        return 0
    if a.sample:
        parts, mtype, prem = SAMPLE, SAMPLE["type"], False
    elif a.input:
        try:
            raw = sys.stdin.read() if a.input == "-" else open(a.input, encoding="utf-8").read()
            parts = json.loads(raw)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"ERROR: bad input: {exc}", file=sys.stderr)
            return 4
        mtype, prem = parts.get("type", a.type), bool(parts.get("premium", a.premium))
        if mtype not in prof["caps"]:
            print(f"ERROR: unknown message type '{mtype}'", file=sys.stderr)
            return 4
    else:
        parts = {"recipient": a.recipient, "specific_line": a.specific_line, "reason": a.reason, "ask": a.ask}
        mtype, prem = a.type, a.premium
        if not any(parts.values()):
            ap.error("provide --specific-line (or --input / --sample / --print-schema)")
    res = build(parts, mtype, prem, prof)
    print(json.dumps(res, indent=2) if a.output == "json" else render_human(res))
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
