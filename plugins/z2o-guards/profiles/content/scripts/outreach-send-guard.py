#!/usr/bin/env python3
"""outreach-send-guard: deterministic gate for email and SMS send, reply, forward and draft tools.

PreToolUse (MCP tools whose name contains send, reply, forward, draft or sms):
  - draft calls (create_draft, update_draft, create_reply_draft): any recipient address, domain or
    phone on the local suppression list -> deny. Missing source lineage and SMS hygiene problems go
    back to the agent as additionalContext; no prompt.
  - real sends (send, send_draft, reply, forward, schedule_send, create_message on an SMS server):
      1. suppressed recipient                      -> deny
      2. daily cap for the sending domain reached   -> deny
      3. SMS outside quiet hours, recipient local   -> deny (unknown time zone -> warning only)
      4. otherwise                                  -> ask, with ONE combined summary for the user:
         account, recipients, subject, body preview, attachments, and every warning (no source
         lineage, missing SMS sender ID or STOP line, high 7-day bounce rate, cap nearly used).
  Read-only calls (list_drafts, get_draft, delete_draft) and non-mail channels (Slack, Teams, chat,
  sessions, issues, calendar) are ignored.
PostToolUse (same matcher): counts a completed send against the daily cap and logs it.

CRM contact adds (PreToolUse; tools of a CRM or outbound server, for example Apollo contacts_create,
contacts_bulk_create and emailer_campaigns_add_contact_ids, the sequence add): a person or company
on the suppression list cannot be added. Emails and company domains in the tool input are checked;
contact ids are resolved through crm-contacts.tsv, which PostToolUse fills from the answers of the
CRM's own contact create and search calls. A suppressed match -> deny ("crm_enforce": "ask" in
config.json turns it into an ask); anything else passes silently, with a note when ids or labels
could not be resolved. Adding a person to an active sequence starts sending on the CRM's side, so the
suppression list has to hold there too. These calls are not owned by this hook (owns() stays False):
the CRM's own confirmation and any general gate still apply.

Every decision is appended to the local audit log. This hook owns the confirmation prompt for
email and SMS sends; a general risky-action gate should leave these tool calls to it, so the user
is asked once per send.

Local data (directory: $MASTER_OUTREACH_DIR, default ~/.claude/outreach; shared with the
prospect research and reply triage methods, which write to the same files):
  suppression.txt  one entry per line, tab-separated: ENTRY<TAB>YYYY-MM-DD<TAB>REASON<TAB>NOTE
                   ENTRY is an email (plus tags ignored), @domain or domain (covers subdomains),
                   or a phone number (+E.164 preferred). REASON: optout, bounce, complaint,
                   customer, competitor, active-deal, manual. Lines starting with # are comments.
                   Write it with the `suppress` command below so the format stays valid.
  lineage.tsv      ADDRESS_OR_@DOMAIN<TAB>SOURCE_URL<TAB>YYYY-MM-DD[<TAB>LAWFUL_BASIS]
                   When this file exists (or require_lineage is on), a recipient without a row
                   gets a warning in the confirmation prompt.
  timezones.tsv    PHONE_PREFIX<TAB>IANA_ZONE (for example +1312<TAB>America/Chicago); longest
                   prefix wins over the built-in country table.
  config.json      optional: {"daily_cap": 100, "caps": {"mail.example.com": 200, "sms": 50},
                   "quiet_hours": "09-20", "sms_sender_id": "Acme", "require_lineage": false,
                   "bounce_warn_pct": 3, "bounce_min_sends": 20, "campaigns": [...]}
                   campaigns: opt-in rules for named campaign senders only (other mail is untouched):
                   {"name": "acme-outreach", "senders": ["acme.example" or "assistant@acme.example"],
                    "timezone": "Europe/Istanbul", "send_hours": "09:00-20:30", "weekdays_only": true,
                    "min_interval_seconds": 20, "rolling_24h_cap": 75, "domain_gap_business_days": 5,
                    "max_touches_per_domain": 3, "touch_window_days": 365, "required_cc": ["lead@acme.example"],
                    "enforce": "deny" | "ask", "apply_when_sender_unknown": false}
                   Every rule is off when its value is null or missing; enforce "ask" turns violations
                   into warnings in the confirmation prompt. Recipients are tracked per company domain
                   (per address for free-mail domains); own sender domains and required CCs are not.
                   An active person exempts the whole company key. A schedule key counts only with a
                   value; a readable scheduled time is checked against the hours and weekdays.
                   free_mail: extra free-mail domains (top level, next to campaigns).
  crm-contacts.tsv CONTACT_ID<TAB>EMAIL<TAB>YYYY-MM-DD: CRM contact ids seen in create and search answers
                   (written by the hook; lets a sequence add by id be checked against the list)
  active.tsv       ENTRY<TAB>YYYY-MM-DD<TAB>NOTE: companies or addresses in a real human conversation;
                   the domain gap and touch limit do not apply to them. Write it with `activate`.
  campaign-state.json  campaign sends and touches (written by the hook)
  counts.json      sends per local day and sending key (written by the hook)
  audit.jsonl      one JSON line per decision (written by the hook, rotated at 5 MB)

Environment (overrides config.json)
  MASTER_OUTREACH_GUARD_OFF=1          disable the hook
  MASTER_OUTREACH_DIR=PATH             data directory
  MASTER_OUTREACH_DAILY_CAP=N          default daily cap per sending domain (default 100)
  MASTER_OUTREACH_QUIET_HOURS=HH-HH    SMS send window in recipient local time (default 09-20)
  MASTER_OUTREACH_SENDER_ID=NAME       brand name every SMS body must contain
  MASTER_OUTREACH_REQUIRE_LINEAGE=1    warn on missing lineage even without lineage.tsv

Commands
  (no arguments)                  hook mode: reads hook JSON from stdin, always exits 0 (fail-open)
  check ADDRESS...                suppression and lineage status; exit 1 if any address is suppressed
  suppress ADDRESS [--reason R] [--note TEXT]
                                  append to the suppression list (idempotent)
  activate ADDRESS_OR_DOMAIN [--note TEXT]
                                  mark a real human conversation in active.tsv (idempotent)
  classify-reply [--channel sms|email|auto]
                                  read a reply from stdin, print "optout" or "other"
  status                          data directory, today's counts, caps, quiet hours, bounce rate
  --self-test                     run the built-in tests in a temp directory; exit 0 when all pass

Policy entry points: evaluate(payload) returns the hook output dict or None, so a dispatcher can
import this file and call it in-process; owns(payload) says whether this guard decides the call,
so a general risky-action gate can leave email and SMS sends to it (one prompt per send).

Stdlib only (zoneinfo, Python 3.9+). No network. Time budget well under 500 ms.
"""
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone

MAX_AUDIT_BYTES = 5 * 1024 * 1024
MAX_LIST_LINES = 500000
KEEP_DAYS = 8
DEFAULTS = {
    "daily_cap": 100,
    "caps": {},
    "quiet_hours": "09-20",
    "sms_sender_id": "",
    "require_lineage": False,
    "bounce_warn_pct": 3.0,
    "bounce_min_sends": 20,
    "campaigns": [],
    "free_mail": [],
    "crm_enforce": "deny",
}
REASONS = ("optout", "bounce", "complaint", "customer", "competitor", "active-deal", "manual")

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+|00)?\d[\d\s().-]{6,}\d")
DOMAIN_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*\.[a-z]{2,}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")

# ---------------------------------------------------------------- tool classification

SEND_T = {"send", "sends", "sending", "dispatch"}
REPLY_T = {"reply", "replies", "replyall"}
FORWARD_T = {"forward", "fwd"}
DRAFT_T = {"draft", "drafts"}
READ_T = {"list", "get", "search", "read", "fetch", "find", "query", "count", "show", "status",
          "describe", "lookup", "history", "delete", "trash", "remove", "label", "archive", "mark",
          "check", "preview", "validate"}
EMAIL_T = {"mail", "email", "emails", "gmail", "outlook", "smtp", "imap", "inbox", "mailbox",
           "sendgrid", "mailgun", "postmark", "resend", "ses", "mailchimp", "mandrill", "brevo",
           "sendinblue", "instantly", "lemlist", "smartlead", "mailjet", "sparkpost"}
SMS_T = {"sms", "mms", "twilio", "plivo", "vonage", "nexmo", "sinch", "messagebird", "telnyx",
         "textmagic", "clicksend"}
NON_T = {"slack", "teams", "discord", "telegram", "whatsapp", "signal", "chat", "channel",
         "session", "sessions", "agent", "agents", "github", "gitlab", "jira", "linear", "asana",
         "notion", "confluence", "comment", "comments", "issue", "issues", "pull", "review",
         "webhook", "calendar", "event", "events", "task", "tasks", "tweet", "linkedin", "prompt",
         "keys", "notification", "notifications", "push"}

RECIP_KEYS = {"to", "cc", "bcc", "recipient", "recipients", "torecipients", "ccrecipients",
              "bccrecipients", "toaddress", "toaddresses", "sendto", "forwardto", "tonumber",
              "tonumbers", "phone", "phones", "phonenumber", "phonenumbers", "number", "destination",
              "destinations", "emailaddress", "emailaddresses", "email", "emails", "toemail", "toemails"}
SENDER_KEYS = {"from", "fromemail", "fromaddress", "sender", "account", "accountid", "userid",
               "mailbox", "sendingaccount", "emailaccount", "fromnumber", "fromphone", "senderid"}
SUBJECT_KEYS = ("subject", "title")
BODY_KEYS = ("body", "text", "textbody", "bodytext", "plaintext", "content", "message", "msg",
             "htmlbody", "bodyhtml", "html", "forwardtext", "comment", "sms")
MAILISH_KEYS = {"subject", "cc", "bcc", "htmlbody", "bodyhtml", "replyall", "replytomessageid",
                "replythreadid", "threadid", "draftid", "inreplyto", "forwardtext", "bodytype",
                "messageid", "conversationid"}
SCHEDULE_KEYS = {"sendat", "scheduledat", "scheduledtime", "scheduleat", "sendtime", "deliverat"}
ATTACH_HINT = "attach"

# Country calling code -> zones to check. Several zones = the send must fit the window in all of
# them (conservative). Countries left out on purpose (too many zones for a safe guess, e.g. +7)
# fall back to "unknown" and only produce a warning; add a timezones.tsv row to enforce them.
COUNTRY_ZONES = {
    "+1": ["America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles"],
    "+20": ["Africa/Cairo"], "+27": ["Africa/Johannesburg"], "+30": ["Europe/Athens"],
    "+31": ["Europe/Amsterdam"], "+32": ["Europe/Brussels"], "+33": ["Europe/Paris"],
    "+34": ["Europe/Madrid", "Atlantic/Canary"], "+36": ["Europe/Budapest"], "+39": ["Europe/Rome"],
    "+40": ["Europe/Bucharest"], "+41": ["Europe/Zurich"], "+43": ["Europe/Vienna"],
    "+44": ["Europe/London"], "+45": ["Europe/Copenhagen"], "+46": ["Europe/Stockholm"],
    "+47": ["Europe/Oslo"], "+48": ["Europe/Warsaw"], "+49": ["Europe/Berlin"],
    "+51": ["America/Lima"], "+52": ["America/Cancun", "America/Mexico_City", "America/Tijuana"],
    "+54": ["America/Argentina/Buenos_Aires"], "+55": ["America/Sao_Paulo", "America/Manaus",
    "America/Rio_Branco"], "+56": ["America/Santiago"], "+57": ["America/Bogota"],
    "+60": ["Asia/Kuala_Lumpur"], "+61": ["Australia/Perth", "Australia/Adelaide", "Australia/Sydney"],
    "+62": ["Asia/Jakarta", "Asia/Makassar", "Asia/Jayapura"], "+63": ["Asia/Manila"],
    "+64": ["Pacific/Auckland"], "+65": ["Asia/Singapore"], "+66": ["Asia/Bangkok"],
    "+81": ["Asia/Tokyo"], "+82": ["Asia/Seoul"], "+84": ["Asia/Ho_Chi_Minh"], "+86": ["Asia/Shanghai"],
    "+90": ["Europe/Istanbul"], "+91": ["Asia/Kolkata"], "+234": ["Africa/Lagos"],
    "+254": ["Africa/Nairobi"], "+351": ["Europe/Lisbon", "Atlantic/Azores"], "+353": ["Europe/Dublin"],
    "+358": ["Europe/Helsinki"], "+380": ["Europe/Kyiv"], "+420": ["Europe/Prague"],
    "+852": ["Asia/Hong_Kong"], "+886": ["Asia/Taipei"], "+966": ["Asia/Riyadh"],
    "+971": ["Asia/Dubai"], "+972": ["Asia/Jerusalem"],
}

# Opt-out detection for classify-reply (reply triage writes the result with `suppress`).
SMS_STOP_WORDS = {"stop", "stopall", "stop all", "end", "cancel", "unsubscribe", "quit", "optout",
                  "opt out", "revoke", "iptal", "dur"}
STOP_FILLER = {"please", "pls", "all", "me", "now", "thanks", "thank", "you", "lütfen", "lutfen"}
OPTOUT_RE = re.compile(
    r"\b(unsubscribe|opt[- ]?out|remove me|take me off|stop (?:emailing|contacting|sending|texting)"
    r"|do not (?:contact|email|text)|don'?t (?:contact|email|text)|no more (?:emails|messages|texts)"
    r"|listeden (?:çıkar|cikar)|beni (?:çıkar|cikar)|abonelikten (?:çık|cik)"
    r"|(?:mail|e-posta|mesaj) (?:atmay|göndermey|gondermey))", re.I)


def tokens_of(name):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name or "")
    return [t.lower() for t in re.split(r"[^A-Za-z0-9]+", s) if t]


def nkey(key):
    return re.sub(r"[^a-z0-9]", "", str(key).lower())


def clean(s, n=160):
    s = CONTROL_RE.sub(" ", str(s))
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 3] + "..."


class Ctx:
    __slots__ = ("tool", "server", "action", "verb", "channel", "emails", "phones", "subject",
                 "body", "account", "attachments", "scheduled", "schedule_at", "ref_id", "reply_all")


def _server_name(tool, mcp_server):
    if isinstance(mcp_server, dict) and isinstance(mcp_server.get("name"), str):
        return mcp_server["name"]
    m = re.match(r"mcp__(.+?)__", tool)
    return m.group(1) if m else ""


def _action(tool_tokens, server_tokens=()):
    """Return (action, verb): action is 'send' or 'draft'; None for read-only or unrelated tools.

    server_tokens only matter for SMS providers whose send tool is a bare create_message
    (for example a twilio server exposing create_message)."""
    idx = {t: i for i, t in reversed(list(enumerate(tool_tokens)))}
    first_read = min((idx[t] for t in tool_tokens if t in READ_T), default=None)

    def read_first(group):
        pos = min((idx[t] for t in tool_tokens if t in group), default=None)
        return first_read is not None and pos is not None and first_read < pos

    s = set(tool_tokens)
    if s & SEND_T and not read_first(SEND_T):
        return "send", ("draft-send" if s & DRAFT_T else "send")
    if s & DRAFT_T:
        return (None, None) if s & READ_T else ("draft", "draft")
    if s & REPLY_T and not read_first(REPLY_T):
        return "send", "reply"
    if s & FORWARD_T and not read_first(FORWARD_T):
        return "send", "forward"
    if (s | set(server_tokens)) & SMS_T and "create" in s and s & {"message", "messages", "sms", "mms"} \
            and not s & READ_T:
        return "send", "send"
    return None, None


def _walk_recipients(obj, inside, emails, phones, depth=0):
    if depth > 8:
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            nk = nkey(k)
            if nk in SENDER_KEYS:
                continue
            _walk_recipients(v, inside or nk in RECIP_KEYS, emails, phones, depth + 1)
    elif isinstance(obj, (list, tuple)):
        for item in obj[:500]:
            _walk_recipients(item, inside, emails, phones, depth + 1)
    elif isinstance(obj, str) and inside:
        found = EMAIL_RE.findall(obj)
        if found:
            emails.extend(found)
        elif "@" not in obj:
            for p in PHONE_RE.findall(obj):
                digits = re.sub(r"\D", "", p)
                if 8 <= len(digits) <= 15:
                    phones.append(p)


def _first_text(ti, keys):
    for key in keys:
        for k, v in ti.items():
            if nkey(k) == key and isinstance(v, str) and v.strip():
                return v
    for v in ti.values():
        if isinstance(v, dict):
            got = _first_text(v, keys)
            if got:
                return got
    return ""


def _account(ti):
    for k, v in ti.items():
        if nkey(k) in SENDER_KEYS and isinstance(v, (str, int)):
            return str(v)
    return ""


def classify(tool, ti, mcp_server=None):
    """Return a Ctx for email or SMS send/draft calls, else None."""
    if not isinstance(tool, str) or not tool.startswith("mcp__"):
        return None
    server = _server_name(tool, mcp_server)
    tool_part = tool.rsplit("__", 1)[-1]
    tt = tokens_of(tool_part)
    st = tokens_of(server)
    action, verb = _action(tt, st)
    if action is None:
        return None
    all_t = set(tt) | set(st)
    emails, phones = [], []
    _walk_recipients(ti, False, emails, phones)
    keys = {nkey(k) for k in ti}
    if all_t & SMS_T:
        channel = "sms"
    elif all_t & EMAIL_T:
        channel = "email"
    elif all_t & NON_T:
        return None
    elif emails:
        channel = "email"
    elif phones:
        channel = "sms"
    elif keys & MAILISH_KEYS:
        channel = "email"
    else:
        return None
    c = Ctx()
    c.tool, c.server, c.action, c.verb, c.channel = tool, server, action, verb, channel
    c.emails = list(dict.fromkeys(e.strip().lower() for e in emails))
    c.phones = list(dict.fromkeys(norm_phone(p) for p in phones))
    c.subject = _first_text(ti, SUBJECT_KEYS)
    c.body = _first_text(ti, BODY_KEYS)
    c.account = _account(ti)
    c.attachments = 0
    for k, v in ti.items():
        if ATTACH_HINT in nkey(k):
            c.attachments += len(v) if isinstance(v, list) else (1 if v else 0)
    c.schedule_at = ""
    for kk, v in ti.items():
        if nkey(kk) in SCHEDULE_KEYS and v not in (None, "", False, 0, [], {}):
            c.schedule_at = v if isinstance(v, str) else str(v)
            break
    c.scheduled = bool(c.schedule_at)
    c.ref_id = ""
    for k in ("draftid", "messageid", "threadid", "replythreadid", "replytomessageid"):
        for kk, v in ti.items():
            if nkey(kk) == k and isinstance(v, str) and v:
                c.ref_id = "%s %s" % (kk, clean(v, 60))
                break
        if c.ref_id:
            break
    c.reply_all = bool(ti.get("replyAll") or ti.get("reply_all"))
    return c


# ---------------------------------------------------------------- normalisation and lists

def norm_email(e):
    e = e.strip().lower()
    if "@" not in e:
        return e
    local, dom = e.rsplit("@", 1)
    return local.split("+", 1)[0] + "@" + dom


def norm_phone(p):
    p = p.strip()
    plus = p.startswith("+") or p.startswith("00")
    digits = re.sub(r"\D", "", p)
    if p.startswith("00"):
        digits = digits[2:]
    return ("+" if plus else "") + digits


def phone_match(a, b):
    da, db = a.lstrip("+"), b.lstrip("+")
    if da == db:
        return True
    short, long_ = sorted((da, db), key=len)
    return len(short) >= 9 and long_.endswith(short)


def classify_entry(entry):
    """Return (kind, value) for a list entry: email, domain or phone; None if unusable."""
    e = entry.strip().lower()
    if not e:
        return None
    if e.startswith("@"):
        d = e[1:].lstrip("*.")
        return ("domain", d) if DOMAIN_RE.match(d) else None
    if EMAIL_RE.fullmatch(e):
        return ("email", norm_email(e))
    if re.fullmatch(r"(?:\+|00)?[\d\s().-]{7,}", e):
        p = norm_phone(e)
        return ("phone", p) if 7 <= len(p.lstrip("+")) <= 15 else None
    d = e.lstrip("*.")
    if DOMAIN_RE.match(d):
        return ("domain", d)
    return None


def _split_line(line):
    if "\t" in line:
        return [p.strip() for p in line.split("\t")]
    if re.fullmatch(r"(?:\+|00)?[\d\s().-]+", line):
        return [line]
    return line.split()


def _read_lines(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for i, raw in enumerate(fh):
                if i >= MAX_LIST_LINES:
                    break
                line = raw.strip()
                if line and not line.startswith("#"):
                    yield line
    except OSError:
        return


class AddressBook:
    """Emails, domains and phones with attached metadata (date, reason or url)."""

    def __init__(self):
        self.emails, self.domains, self.phones = {}, {}, []

    def add(self, entry, meta):
        got = classify_entry(entry)
        if not got:
            return False
        kind, value = got
        if kind == "email":
            self.emails.setdefault(value, meta)
        elif kind == "domain":
            self.domains.setdefault(value, meta)
        else:
            self.phones.append((value, meta))
        return True

    def lookup_email(self, email):
        e = norm_email(email)
        if e in self.emails:
            return e, self.emails[e]
        dom = e.rsplit("@", 1)[-1]
        parts = dom.split(".")
        for i in range(len(parts) - 1):
            d = ".".join(parts[i:])
            if d in self.domains:
                return "@" + d, self.domains[d]
        return None

    def lookup_phone(self, phone):
        for value, meta in self.phones:
            if phone_match(value, phone):
                return value, meta
        return None

    def lookup(self, addr):
        return self.lookup_email(addr) if "@" in addr else self.lookup_phone(addr)


def load_suppression(path):
    book = AddressBook()
    for line in _read_lines(path):
        parts = _split_line(line)
        date = parts[1] if len(parts) > 1 and DATE_RE.match(parts[1]) else ""
        reason = parts[2].lower() if len(parts) > 2 else ""
        book.add(parts[0], {"date": date, "reason": reason})
    return book


def load_lineage(path):
    book = AddressBook()
    for line in _read_lines(path):
        parts = _split_line(line)
        if len(parts) < 3:
            continue
        url, date = parts[1], parts[2]
        if not re.match(r"https?://", url, re.I) or not DATE_RE.match(date):
            continue
        book.add(parts[0], {"url": url, "date": date})
    return book


def load_tz_prefixes(path):
    out = []
    for line in _read_lines(path):
        parts = _split_line(line)
        if len(parts) >= 2 and parts[0].startswith("+"):
            out.append((norm_phone(parts[0]), parts[1]))
    return out


# ---------------------------------------------------------------- config, state, audit

def data_dir(override=None):
    if override:
        return override
    env = os.environ.get("MASTER_OUTREACH_DIR")
    if env:
        return os.path.expanduser(env)
    cfg = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(os.path.expanduser(cfg), "outreach")


def _p(d, name):
    return os.path.join(d, name)


def load_config(d):
    cfg = dict(DEFAULTS)
    cfg["caps"] = {}
    try:
        with open(_p(d, "config.json"), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            for k in DEFAULTS:
                if k in data:
                    cfg[k] = data[k]
    except (OSError, ValueError):
        pass
    env = os.environ
    if env.get("MASTER_OUTREACH_DAILY_CAP"):
        cfg["daily_cap"] = env["MASTER_OUTREACH_DAILY_CAP"]
    if env.get("MASTER_OUTREACH_QUIET_HOURS"):
        cfg["quiet_hours"] = env["MASTER_OUTREACH_QUIET_HOURS"]
    if env.get("MASTER_OUTREACH_SENDER_ID"):
        cfg["sms_sender_id"] = env["MASTER_OUTREACH_SENDER_ID"]
    if env.get("MASTER_OUTREACH_REQUIRE_LINEAGE") == "1":
        cfg["require_lineage"] = True
    try:
        cfg["daily_cap"] = max(1, int(cfg["daily_cap"]))
    except (TypeError, ValueError):
        cfg["daily_cap"] = DEFAULTS["daily_cap"]
    if not isinstance(cfg["caps"], dict):
        cfg["caps"] = {}
    if not isinstance(cfg["campaigns"], list):
        cfg["campaigns"] = []
    if not isinstance(cfg["free_mail"], list):
        cfg["free_mail"] = []
    for k in ("bounce_warn_pct", "bounce_min_sends"):
        try:
            cfg[k] = float(cfg[k])
        except (TypeError, ValueError):
            cfg[k] = DEFAULTS[k]
    cfg["window"] = parse_window(cfg["quiet_hours"]) or parse_window(DEFAULTS["quiet_hours"])
    return cfg


def parse_window(spec):
    m = re.fullmatch(r"\s*(\d{1,2})(?::(\d{2}))?\s*-\s*(\d{1,2})(?::(\d{2}))?\s*", str(spec or ""))
    if not m:
        return None
    a = int(m.group(1)) * 60 + int(m.group(2) or 0)
    b = int(m.group(3)) * 60 + int(m.group(4) or 0)
    if not (0 <= a < b <= 24 * 60):
        return None
    return a, b


def load_counts(d):
    try:
        with open(_p(d, "counts.json"), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_counts(d, counts, today):
    data = {k: counts[k] for k in sorted(k for k in counts if k <= today)[-KEEP_DAYS:]}
    try:
        os.makedirs(d, mode=0o700, exist_ok=True)
        tmp = _p(d, "counts.json.tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, sort_keys=True)
        os.replace(tmp, _p(d, "counts.json"))
    except OSError:
        pass


def audit(d, record):
    try:
        os.makedirs(d, mode=0o700, exist_ok=True)
        path = _p(d, "audit.jsonl")
        try:
            if os.path.getsize(path) > MAX_AUDIT_BYTES:
                os.replace(path, path + ".1")
        except OSError:
            pass
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        pass


def local_day(now):
    return now.astimezone().strftime("%Y-%m-%d")


def sender_key(ctx):
    found = EMAIL_RE.findall(ctx.account or "")
    if ctx.channel == "email" and found:
        return found[0].lower().rsplit("@", 1)[-1]
    if ctx.channel == "sms":
        num = PHONE_RE.findall(ctx.account or "")
        return "sms:" + (norm_phone(num[0]) if num else (ctx.server or "default"))
    return "server:" + (ctx.server or "default")


def cap_for(cfg, key, channel):
    caps = cfg["caps"]
    for k in (key, key.split(":", 1)[-1], "sms" if channel == "sms" else None):
        if k and k in caps:
            try:
                return max(1, int(caps[k]))
            except (TypeError, ValueError):
                break
    return cfg["daily_cap"]


def recipients(ctx):
    return ctx.emails + ctx.phones


def bounce_rate(d, counts, now, supp_path):
    """(bounces, sends) over the last 7 local days; bounces come from dated suppression rows."""
    start = (now.astimezone() - timedelta(days=6)).strftime("%Y-%m-%d")
    sends = sum(sum(v.values()) for k, v in counts.items() if k >= start and isinstance(v, dict))
    bounces = 0
    for line in _read_lines(supp_path):
        parts = _split_line(line)
        if len(parts) > 2 and "bounce" in parts[2].lower() and DATE_RE.match(parts[1]) and parts[1] >= start:
            bounces += 1
    return bounces, sends


# ---------------------------------------------------------------- time zones

def zones_for(phone, prefixes):
    if not phone.startswith("+"):
        return None
    best = None
    for pre, zone in prefixes:
        if phone.startswith(pre) and (best is None or len(pre) > len(best[0])):
            best = (pre, zone)
    if best:
        return [best[1]]
    for n in (4, 3, 2):
        z = COUNTRY_ZONES.get(phone[:n])
        if z:
            return z
    return None


def _zoneinfo(name):
    try:
        from zoneinfo import ZoneInfo
    except ImportError:
        return None
    for candidate in (name, {"Europe/Kyiv": "Europe/Kiev"}.get(name)):
        if not candidate:
            continue
        try:
            return ZoneInfo(candidate)
        except Exception:
            continue
    return None


def quiet_check(phone, now, window, prefixes):
    """Return ('ok'|'quiet'|'unknown', detail)."""
    zones = zones_for(phone, prefixes)
    if not zones:
        return "unknown", "no time zone for %s" % phone
    a, b = window
    worst = None
    for z in zones:
        zi = _zoneinfo(z)
        if zi is None:
            return "unknown", "time zone %s not available" % z
        local = now.astimezone(zi)
        minute = local.hour * 60 + local.minute
        if not (a <= minute < b):
            worst = "%s %s" % (local.strftime("%H:%M"), z)
            break
    if worst:
        return "quiet", worst
    return "ok", ""


def fmt_window(window):
    a, b = window
    return "%02d:%02d-%02d:%02d" % (a // 60, a % 60, b // 60, b % 60)


# ---------------------------------------------------------------- campaign rules

FREE_MAIL = {"gmail.com", "googlemail.com", "icloud.com", "me.com", "mac.com", "proton.me", "protonmail.com",
             "pm.me", "aol.com", "mail.com", "zoho.com", "web.de", "t-online.de", "mynet.com", "ttmail.com",
             "superonline.com", "windowslive.com", "msn.com", "mail.ru", "qq.com", "163.com", "naver.com"}
# provider label + any public suffix (hotmail.co.uk, yahoo.com.tr, outlook.de, yandex.com.tr, gmx.at)
FREE_MAIL_LABELS = {"hotmail", "outlook", "live", "yahoo", "ymail", "yandex", "gmx", "aol", "icloud", "gmail"}
TOUCH_KEEP = 20
MAX_DAYS = 3650
MAX_SECONDS = 86400 * 7
MAX_COUNT = 10000


def _dom_match(dom, pat):
    return dom == pat or dom.endswith("." + pat)


def is_free_mail(dom, extra=()):
    dom = str(dom or "").strip().lower().lstrip("@")
    if dom in FREE_MAIL or any(_dom_match(dom, str(x).strip().lower().lstrip("@")) for x in extra if x):
        return True
    parts = dom.split(".")
    return len(parts) in (2, 3) and parts[0] in FREE_MAIL_LABELS and all(len(p) <= 3 for p in parts[1:])


def _int_or_none(v, hi=MAX_COUNT):
    if v is None or isinstance(v, bool):
        return None
    try:
        n = int(v)
    except (TypeError, ValueError, OverflowError):
        return None
    return min(n, hi) if n > 0 else None


def campaign_for(ctx, cfg):
    """The campaign whose senders match the sending account, else None (email only)."""
    if ctx.channel != "email":
        return None
    found = EMAIL_RE.findall(ctx.account or "")
    addr = found[0].lower() if found else ""
    dom = addr.rsplit("@", 1)[-1] if addr else ""
    for c in cfg.get("campaigns") or []:
        if not isinstance(c, dict) or not c.get("name"):
            continue
        if not addr:
            if c.get("apply_when_sender_unknown") is True:
                return c
            continue
        for s in c.get("senders") or []:
            s = str(s).strip().lower().lstrip("@")
            if s and ((("@" in s) and addr == s) or ("@" not in s and _dom_match(dom, s))):
                return c
    return None


def _campaign_local(c, when):
    z = _zoneinfo(str(c.get("timezone"))) if c.get("timezone") else None
    return when.astimezone(z) if z else when.astimezone()


def touch_targets(ctx, c, extra_free=()):
    """[(address, key)] for every recipient outside the campaign's own domains and required CCs.

    The key is the company domain, or the address on a free-mail domain. Addresses are not deduplicated
    by key, so an exemption for one person is seen whatever the recipient order."""
    own = [str(s).strip().lower().lstrip("@").rsplit("@", 1)[-1] for s in c.get("senders") or []]
    ccs = {norm_email(str(x)) for x in c.get("required_cc") or []}
    out = []
    for e in dict.fromkeys(norm_email(x) for x in ctx.emails):
        dom = e.rsplit("@", 1)[-1]
        if e in ccs or any(o and _dom_match(dom, o) for o in own):
            continue
        out.append((e, e if is_free_mail(dom, extra_free) else dom))
    return out


def load_campaign_state(d):
    try:
        with open(_p(d, "campaign-state.json"), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_campaign_state(d, state):
    try:
        os.makedirs(d, mode=0o700, exist_ok=True)
        tmp = _p(d, "campaign-state.json.tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh, sort_keys=True)
        os.replace(tmp, _p(d, "campaign-state.json"))
    except OSError:
        pass


def _stamps(values):
    out = []
    for v in values if isinstance(values, list) else []:
        t = _parse_time(v)
        if t:
            out.append(t)
    return sorted(out)


def _parse_time(v):
    s = str(v or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def business_days_after(a, b):
    """Weekdays in the interval (a, b] of two dates."""
    days = (b - a).days
    if days <= 0:
        return 0
    weeks, rest = divmod(days, 7)
    n = weeks * 5
    wd = a.weekday()
    for i in range(1, rest + 1):
        if (wd + i) % 7 < 5:
            n += 1
    return n


def _limits(c):
    return {
        "gap_s": _int_or_none(c.get("min_interval_seconds"), MAX_SECONDS),
        "cap": _int_or_none(c.get("rolling_24h_cap")),
        "gap_days": _int_or_none(c.get("domain_gap_business_days"), MAX_DAYS),
        "max_t": _int_or_none(c.get("max_touches_per_domain")),
        "window_days": _int_or_none(c.get("touch_window_days"), MAX_DAYS) or 365,
    }


def campaign_check(ctx, c, d, now, extra_free=()):
    """(violations, notes) of one campaign for a real send. Each rule is off when its value is null."""
    name = clean(str(c.get("name")), 60)
    lim = _limits(c)
    violations, notes = [], []
    window = parse_window(c.get("send_hours")) if c.get("send_hours") else None
    at = _parse_time(ctx.schedule_at) if ctx.scheduled else None
    if ctx.scheduled and not at:
        if window or c.get("weekdays_only"):
            notes.append("scheduled send with an unreadable time: check it against the campaign send hours and weekdays")
    else:
        local = _campaign_local(c, at or now)
        when = "scheduled " if at else "now "
        if c.get("weekdays_only") and local.weekday() >= 5:
            violations.append("weekend (%s%s): campaign messages go out on weekdays only" % (when, local.strftime("%A %H:%M")))
        if window:
            minute = local.hour * 60 + local.minute
            if not (window[0] <= minute < window[1]):
                violations.append("outside campaign send hours %s (%s%s %s)"
                                  % (fmt_window(window), when, local.strftime("%H:%M"), c.get("timezone") or "local"))
    present = {norm_email(e) for e in ctx.emails}
    missing = [x for x in (c.get("required_cc") or []) if norm_email(str(x)) not in present]
    if missing and ctx.emails:
        violations.append("required CC missing: %s" % ", ".join(clean(str(x), 60) for x in missing[:3]))

    state = load_campaign_state(d).get(str(c.get("name")), {})
    sends = _stamps(state.get("sends"))
    if lim["gap_s"] and sends and (now - sends[-1]).total_seconds() < lim["gap_s"]:
        violations.append("min interval %ds between campaign sends (last send %ds ago)"
                          % (lim["gap_s"], int((now - sends[-1]).total_seconds())))
    if lim["cap"]:
        recent = [t for t in sends if now - t < timedelta(hours=24)]
        if len(recent) >= lim["cap"]:
            violations.append("rolling 24h cap %d reached (%d campaign sends in the last 24 hours)" % (lim["cap"], len(recent)))

    if not ctx.emails:
        notes.append("campaign recipient rules were not checked (no recipients in the tool input): confirm "
                     "the company gap, touch limit and required CC by hand")
    targets = touch_targets(ctx, c, extra_free)
    if targets and (lim["gap_days"] or lim["max_t"]):
        active = load_suppression(_p(d, "active.tsv"))
        exempt = {key for addr, key in targets if active.lookup(addr)}
        touches = state.get("touches") if isinstance(state.get("touches"), dict) else {}
        today = _campaign_local(c, at or now).date()
        for key in dict.fromkeys(k for _a, k in targets):
            if key in exempt:
                continue
            past = [t for t in _stamps(touches.get(key)) if now - t < timedelta(days=lim["window_days"])]
            if not past:
                continue
            if lim["max_t"] and len(past) >= lim["max_t"]:
                violations.append("%s already has %d campaign touches (limit %d); a new contact reason needs a "
                                  "human decision" % (key, len(past), lim["max_t"]))
                continue
            if lim["gap_days"]:
                elapsed = business_days_after(_campaign_local(c, past[-1]).date(), today)
                if elapsed < lim["gap_days"]:
                    violations.append("%s was last contacted %d business day(s) ago; the company gap is %d "
                                      "(a new person at the same company does not reset it)" % (key, elapsed, lim["gap_days"]))
    if not violations:
        notes.append("campaign %s rules checked" % name)
    return violations, notes


def record_campaign_send(ctx, c, d, now, extra_free=()):
    lim = _limits(c)
    horizon = timedelta(days=max(lim["window_days"], (lim["gap_days"] or 0) * 7 // 5 + 7) + 7)
    keep = max(TOUCH_KEEP, lim["max_t"] or 0)
    state = load_campaign_state(d)
    name = str(c.get("name"))
    cur = state.get(name) if isinstance(state.get(name), dict) else {}
    sends = [t for t in _stamps(cur.get("sends")) if now - t < timedelta(hours=48)] + [now]
    old = cur.get("touches") if isinstance(cur.get("touches"), dict) else {}
    touches = {}
    for key, values in old.items():
        past = [t for t in _stamps(values) if now - t < horizon]
        if past:
            touches[key] = past
    for key in dict.fromkeys(k for _a, k in touch_targets(ctx, c, extra_free)):
        touches[key] = touches.get(key, []) + [now]
    state[name] = {"sends": [t.isoformat(timespec="seconds") for t in sends],
                   "touches": {k: [t.isoformat(timespec="seconds") for t in v[-keep:]] for k, v in touches.items()}}
    save_campaign_state(d, state)


# ---------------------------------------------------------------- decisions

def _deny(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def _record(ctx, payload, decision, reasons):
    return {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "session": str(payload.get("session_id") or "")[:64], "event": payload.get("hook_event_name") or "PreToolUse",
            "tool": ctx.tool, "action": ctx.verb, "channel": ctx.channel, "decision": decision,
            "reasons": reasons, "to": recipients(ctx), "subject": clean(ctx.subject, 120)}


def lineage_gaps(ctx, d, cfg):
    path = _p(d, "lineage.tsv")
    if not (os.path.exists(path) or cfg["require_lineage"]):
        return []
    book = load_lineage(path)
    return [a for a in recipients(ctx) if not book.lookup(a)]


def sms_body_notes(ctx, cfg):
    if ctx.channel != "sms":
        return []
    body = ctx.body or ""
    notes = []
    sid = str(cfg.get("sms_sender_id") or "").strip()
    if sid:
        if sid.lower() not in body.lower():
            notes.append("SMS body does not contain the sender ID '%s'" % clean(sid, 40))
    elif not re.match(r"\s*(?:from\s+)?[A-Za-z0-9][^:\n]{0,40}:", body, re.I):
        notes.append("SMS body does not start with a sender ID (for example 'Acme: ...')")
    if not re.search(r"\bstop\b", body, re.I):
        notes.append("SMS body has no opt-out line (for example 'Reply STOP to opt out')")
    return notes


def summary(ctx, warnings):
    verb = {"send": "send", "reply": "reply", "forward": "forward", "draft-send": "send of a stored draft"}[ctx.verb]
    lines = ["Outreach send guard: confirm this %s %s." % ("SMS" if ctx.channel == "sms" else "email", verb),
             "Tool: %s" % clean(ctx.tool, 120),
             "Account: %s" % (clean(ctx.account, 80) or "connector default (%s)" % clean(ctx.server, 60))]
    rec = recipients(ctx)
    if rec:
        shown = ", ".join(clean(r, 60) for r in rec[:5])
        more = " (+%d more)" % (len(rec) - 5) if len(rec) > 5 else ""
        lines.append("To (%d): %s%s" % (len(rec), shown, more))
    elif ctx.verb == "reply":
        lines.append("To: original sender%s of %s" % (" and all recipients" if ctx.reply_all else "", ctx.ref_id or "the message"))
    else:
        lines.append("To: not in the tool input (%s); check the stored draft" % (ctx.ref_id or "no id"))
    if ctx.subject:
        lines.append("Subject: %s" % clean(ctx.subject, 120))
    if ctx.body:
        lines.append('Body: "%s"' % clean(re.sub(r"<[^>]+>", " ", ctx.body), 160))
    if ctx.attachments:
        lines.append("Attachments: %d" % ctx.attachments)
    if warnings:
        lines.append("Warnings:")
        lines.extend("- " + clean(w, 220) for w in warnings[:8])
    lines.append("Approve only if this exact message, recipient list and account were shown to you in this conversation.")
    return "\n".join(lines)


def decide(ctx, d, now, payload):
    cfg = load_config(d)
    supp_path = _p(d, "suppression.txt")
    supp = load_suppression(supp_path)
    hits = []
    for addr in recipients(ctx):
        got = supp.lookup(addr)
        if got:
            entry, meta = got
            why = ", ".join(x for x in (meta.get("reason"), meta.get("date")) if x)
            hits.append("%s (list entry %s%s)" % (addr, entry, "; " + why if why else ""))
    if hits:
        reason = ("Blocked by outreach-send-guard: %d recipient(s) on the suppression list: %s. "
                  "Remove them from this %s and do not retry with these addresses. Only the user may "
                  "lift a suppression, by editing %s." % (len(hits), "; ".join(hits[:5]),
                                                          "draft" if ctx.action == "draft" else "send", supp_path))
        audit(d, _record(ctx, payload, "deny", ["suppressed"] + hits[:20]))
        return _deny(reason)

    gaps = lineage_gaps(ctx, d, cfg)
    lineage_note = ""
    if gaps:
        more = " (+%d more)" % (len(gaps) - 5) if len(gaps) > 5 else ""
        lineage_note = "no source lineage (URL + date) in lineage.tsv for %s%s" % (", ".join(gaps[:5]), more)
    sms_notes = sms_body_notes(ctx, cfg)

    if ctx.action == "draft":
        notes = ([lineage_note + "; record where each address came from before sending"] if gaps else []) + sms_notes
        audit(d, _record(ctx, payload, "draft-notes" if notes else "draft-ok", notes))
        if not notes:
            return None
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                       "additionalContext": "outreach-send-guard notes for this draft:\n- " + "\n- ".join(notes)}}

    counts = load_counts(d)
    today = local_day(now)
    key = sender_key(ctx)
    cap = cap_for(cfg, key, ctx.channel)
    day = counts.get(today) if isinstance(counts.get(today), dict) else {}
    used = int(day.get(key, 0) or 0)
    n = max(1, len(recipients(ctx)))
    if used + n > cap:
        reason = ("Blocked by outreach-send-guard: daily send cap for %s would be exceeded (%d sent today + %d "
                  "now > cap %d). Stop sending from this account until tomorrow (local date) or ask the user "
                  "to raise the cap in config.json or MASTER_OUTREACH_DAILY_CAP." % (key, used, n, cap))
        audit(d, _record(ctx, payload, "deny", ["daily-cap", key, used, cap]))
        return _deny(reason)

    warnings = []
    camp = campaign_for(ctx, cfg)
    if camp:
        try:
            violations, notes = campaign_check(ctx, camp, d, now, cfg["free_mail"])
        except Exception as exc:  # a broken campaign config must not drop the confirmation prompt
            violations, notes = [], ["campaign rules could not be evaluated (%s): check them by hand" % clean(str(exc), 80)]
        if violations and str(camp.get("enforce") or "deny").lower() != "ask":
            reason = ("Blocked by outreach-send-guard (campaign %s): %s. Do not retry this send as is; the "
                      "campaign rules live in %s and only the user changes them."
                      % (clean(str(camp.get("name")), 60), "; ".join(violations[:5]), _p(d, "config.json")))
            audit(d, _record(ctx, payload, "deny", ["campaign", str(camp.get("name"))] + violations[:10]))
            return _deny(reason)
        warnings.extend("campaign %s: %s" % (clean(str(camp.get("name")), 60), v) for v in violations)
        warnings.extend(notes)
    if not recipients(ctx):
        warnings.append("recipients are not in the tool input, so the suppression list was not checked: "
                        "confirm nobody on the stored draft or thread is suppressed")
    if ctx.channel == "sms" and ctx.phones:
        if ctx.scheduled:
            warnings.append("scheduled SMS: check the send time against the %s recipient-local window"
                            % fmt_window(cfg["window"]))
        else:
            prefixes = load_tz_prefixes(_p(d, "timezones.tsv"))
            quiet, unknown = [], []
            for ph in ctx.phones:
                state, detail = quiet_check(ph, now, cfg["window"], prefixes)
                if state == "quiet":
                    quiet.append("%s (local %s)" % (ph, detail))
                elif state == "unknown":
                    unknown.append(ph)
            if quiet:
                reason = ("Blocked by outreach-send-guard: SMS outside the %s recipient-local send window for %s. "
                          "Schedule it inside the window instead." % (fmt_window(cfg["window"]), "; ".join(quiet[:5])))
                audit(d, _record(ctx, payload, "deny", ["quiet-hours"] + quiet[:20]))
                return _deny(reason)
            if unknown:
                warnings.append("recipient local time unknown for %s: confirm it is within %s for them"
                                % (", ".join(unknown[:5]), fmt_window(cfg["window"])))
    if lineage_note:
        warnings.append(lineage_note)
    warnings.extend(sms_notes)
    b, s = bounce_rate(d, counts, now, supp_path)
    if s >= cfg["bounce_min_sends"] and s > 0:
        rate = 100.0 * b / s
        if rate > max(5.0, cfg["bounce_warn_pct"]):
            warnings.append("7-day bounce rate %.1f%% (%d/%d) is above 5%%: pause and verify the list before sending more" % (rate, b, s))
        elif rate > cfg["bounce_warn_pct"]:
            warnings.append("7-day bounce rate %.1f%% (%d/%d) is above %.0f%%: verify addresses" % (rate, b, s, cfg["bounce_warn_pct"]))
    if used + n >= 0.8 * cap:
        warnings.append("daily cap for %s: %d of %d used after this send" % (key, used + n, cap))
    audit(d, _record(ctx, payload, "ask", warnings))
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                   "permissionDecisionReason": summary(ctx, warnings)}}


def record_sent(ctx, d, now, payload):
    if ctx.action != "send":
        return None
    cfg = load_config(d)
    counts = load_counts(d)
    today = local_day(now)
    key = sender_key(ctx)
    day = counts.get(today) if isinstance(counts.get(today), dict) else {}
    day[key] = int(day.get(key, 0) or 0) + max(1, len(recipients(ctx)))
    counts[today] = day
    save_counts(d, counts, today)
    camp = campaign_for(ctx, cfg)
    if camp:
        try:
            record_campaign_send(ctx, camp, d, now, cfg["free_mail"])
        except Exception:
            pass
    audit(d, _record(ctx, payload, "sent", ["campaign", str(camp.get("name"))] if camp else []))
    cap = cap_for(cfg, key, ctx.channel)
    if day[key] >= 0.8 * cap:
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                       "additionalContext": "outreach-send-guard: %d of %d daily sends used for %s."
                                       % (day[key], cap, key)}}
    return None


# ---------------------------------------------------------------- CRM contact adds

CRM_T = {"apollo", "hubspot", "salesforce", "pipedrive", "attio", "twenty", "crm", "zoho", "folk", "instantly",
         "lemlist", "smartlead", "salesloft"}
# message text inside an add call (per-contact step overrides, custom fields) is not a recipient
CRM_TEXT_KEYS = set(BODY_KEYS) | set(SUBJECT_KEYS) | {"typedcustomfields", "rationale", "conversationref"}
CONTACT_T = {"contact", "contacts", "person", "people", "lead", "leads", "prospect", "prospects"}
ADD_T = {"create", "add", "import", "upsert", "enroll", "insert"}
LOOKUP_T = {"search", "list", "get", "show", "match", "find", "lookup"}
CRM_ID_KEYS = {"contactids", "contactid", "personids", "leadids"}
CRM_DOMAIN_KEYS = {"websiteurl", "domain", "organizationdomain", "primarydomain", "companydomain", "website"}
CRM_LABEL_KEYS = {"labelnames", "listids", "listnames"}
CRM_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,64}$")
MAX_CRM_ROWS = 200000


def crm_kind(tool, mcp_server=None):
    """'add' for a CRM contact add or sequence enrolment, 'lookup' for a contact read, else None."""
    if not isinstance(tool, str) or not tool.startswith("mcp__"):
        return None
    tt = set(tokens_of(tool.rsplit("__", 1)[-1]))
    st = set(tokens_of(_server_name(tool, mcp_server)))
    if not ((tt | st) & CRM_T and tt & CONTACT_T):
        return None
    if tt & ADD_T and not tt & LOOKUP_T:
        return "add"
    if tt & LOOKUP_T and not tt & ADD_T:
        return "lookup"
    return None


def _crm_walk(obj, emails, domains, ids, labels, depth=0, key=""):
    if depth > 8:
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            nk = nkey(k)
            if nk in SENDER_KEYS or nk in CRM_TEXT_KEYS or nk.startswith("sendemailfrom") or nk.startswith("from"):
                continue
            _crm_walk(v, emails, domains, ids, labels, depth + 1, nk)
    elif isinstance(obj, (list, tuple)):
        for item in obj[:1000]:
            _crm_walk(item, emails, domains, ids, labels, depth + 1, key)
    elif isinstance(obj, str):
        if key in CRM_ID_KEYS and CRM_ID_RE.match(obj):
            ids.append(obj)
        elif key in CRM_LABEL_KEYS:
            labels.append(clean(obj, 60))
        elif key in CRM_DOMAIN_KEYS:
            host = re.sub(r"^[a-z]+://", "", obj.strip().lower()).split("/", 1)[0].split(":", 1)[0]
            host = host[4:] if host.startswith("www.") else host
            if DOMAIN_RE.match(host):
                domains.append(host)
        else:
            emails.extend(e.lower() for e in EMAIL_RE.findall(obj))


def load_crm_ids(d):
    ids = {}
    for line in _read_lines(_p(d, "crm-contacts.tsv")):
        parts = line.split("\t")
        if len(parts) >= 2 and EMAIL_RE.fullmatch(parts[1].strip()):
            ids[parts[0].strip()] = parts[1].strip().lower()
    return ids


def _json_values(obj, depth=0):
    """Dicts inside a tool response (JSON text in content blocks or strings is parsed)."""
    if depth > 10:
        return
    if isinstance(obj, str):
        t = obj.strip()
        if t[:1] in "[{":
            try:
                obj = json.loads(t)
            except ValueError:
                return
        else:
            return
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            for x in _json_values(v, depth + 1):
                yield x
    elif isinstance(obj, list):
        for v in obj[:2000]:
            for x in _json_values(v, depth + 1):
                yield x


def record_crm_ids(d, payload, now):
    """PostToolUse of a CRM contact create or read: remember contact id -> email for later sequence adds."""
    known = load_crm_ids(d)
    if len(known) >= MAX_CRM_ROWS:
        return 0
    rows = []
    for obj in _json_values(payload.get("tool_response")):
        cid, mail = obj.get("id"), obj.get("email")
        if isinstance(cid, str) and isinstance(mail, str) and CRM_ID_RE.match(cid) and EMAIL_RE.fullmatch(mail.strip()):
            mail = mail.strip().lower()
            if known.get(cid) != mail:
                known[cid] = mail
                rows.append("%s\t%s\t%s\n" % (cid, mail, local_day(now)))
    if rows:
        os.makedirs(d, exist_ok=True)
        with open(_p(d, "crm-contacts.tsv"), "a", encoding="utf-8") as fh:
            fh.writelines(rows)
    return len(rows)


def decide_crm(payload, d, now):
    tool = payload.get("tool_name")
    ti = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    cfg = load_config(d)
    emails, domains, ids, labels = [], [], [], []
    _crm_walk(ti, emails, domains, ids, labels)
    known = load_crm_ids(d)
    resolved = [(i, known[i]) for i in dict.fromkeys(ids) if i in known]
    unknown = [i for i in dict.fromkeys(ids) if i not in known]
    supp_path = _p(d, "suppression.txt")
    supp = load_suppression(supp_path)
    hits = []
    for who, addr in [(a, a) for a in dict.fromkeys(emails)] + [("contact %s (%s)" % (i, m), m) for i, m in resolved] + \
            [("company %s" % h, "probe@" + h) for h in dict.fromkeys(domains)]:
        got = supp.lookup(addr)
        if got and (not who.startswith("company ") or got[0].startswith("@")):
            entry, meta = got
            why = ", ".join(x for x in (meta.get("reason"), meta.get("date")) if x)
            hits.append("%s (list entry %s%s)" % (who, entry, "; " + why if why else ""))
    rec = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "session": str(payload.get("session_id") or "")[:64], "event": "PreToolUse", "tool": clean(tool, 120),
           "action": "crm-add", "channel": "crm", "to": list(dict.fromkeys(emails))[:20] + [i for i, _ in resolved][:20]}
    if hits:
        ask = str(cfg.get("crm_enforce") or "deny").lower() == "ask"
        reason = ("Blocked by outreach-send-guard: %d person or company on the suppression list would be added to the "
                  "CRM or a sequence: %s. Remove them from this call and do not retry with them; adding someone to an "
                  "active sequence starts sending on the CRM side. Only the user may lift a suppression, by editing %s."
                  % (len(hits), "; ".join(hits[:5]), supp_path))
        audit(d, dict(rec, decision="ask" if ask else "deny", reasons=["suppressed"] + hits[:20]))
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask" if ask else "deny",
                                       "permissionDecisionReason": reason}}
    notes = []
    if unknown:
        notes.append("%d contact id(s) not seen in a create or search answer this hook recorded (%s): suppression "
                     "was not checked for them; check their emails with `outreach-send-guard.py check`"
                     % (len(unknown), ", ".join(unknown[:5])))
    if labels:
        notes.append("contacts chosen by label or list (%s): suppression was not checked for them" % ", ".join(labels[:3]))
    audit(d, dict(rec, decision="crm-add-unchecked" if notes else "crm-add-ok", reasons=notes))
    if not notes:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "additionalContext": "outreach-send-guard notes for this CRM add:\n- " + "\n- ".join(notes)}}


def owns(payload):
    """True when this guard decides the call (an email or SMS send, reply, forward or draft).

    A general risky-action gate or hook dispatcher can import this file and skip its own
    confirmation prompt for these calls, so the user is asked once per send with one
    combined reason. Pure function: reads no files and writes nothing."""
    if os.environ.get("MASTER_OUTREACH_GUARD_OFF") == "1" or not isinstance(payload, dict):
        return False
    ti = payload.get("tool_input")
    return classify(payload.get("tool_name"), ti if isinstance(ti, dict) else {},
                    payload.get("mcp_server")) is not None


def evaluate(payload, base=None, now=None):
    """Hook policy. Returns the JSON-serialisable hook output, or None to stay silent."""
    if os.environ.get("MASTER_OUTREACH_GUARD_OFF") == "1" or not isinstance(payload, dict):
        return None
    event = payload.get("hook_event_name") or "PreToolUse"
    if event not in ("PreToolUse", "PostToolUse"):
        return None
    ti = payload.get("tool_input")
    ctx = classify(payload.get("tool_name"), ti if isinstance(ti, dict) else {}, payload.get("mcp_server"))
    if ctx is None:
        kind = crm_kind(payload.get("tool_name"), payload.get("mcp_server"))
        if kind is None:
            return None
        d = data_dir(base)
        now = now or datetime.now(timezone.utc)
        if event == "PostToolUse":
            record_crm_ids(d, payload, now)
            return None
        return decide_crm(payload, d, now) if kind == "add" else None
    d = data_dir(base)
    now = now or datetime.now(timezone.utc)
    if event == "PostToolUse":
        return record_sent(ctx, d, now, payload)
    return decide(ctx, d, now, payload)


# ---------------------------------------------------------------- reply classification

def is_optout(text, channel="auto"):
    kept = []
    for line in str(text or "").splitlines():
        s = line.strip()
        if s.startswith(">") or re.match(r"^on .+wrote:$", s, re.I) or s.startswith("-----Original"):
            break
        kept.append(s)
    body = " ".join(kept).strip()[:600]
    words = re.sub(r"[^a-zçğıöşü ]", " ", body.lower())
    words = re.sub(r"\s+", " ", words).strip()
    parts = words.split()
    if words in SMS_STOP_WORDS:
        return True
    # "STOP please" style replies: a stop keyword first, then only filler. On SMS any two-word
    # reply that starts with a stop keyword counts; in email "Cancel the meeting" must not.
    if parts and parts[0] in SMS_STOP_WORDS:
        rest = parts[1:]
        if channel == "sms" and len(parts) <= 2:
            return True
        if rest and len(rest) <= 2 and set(rest) <= STOP_FILLER:
            return True
    return bool(OPTOUT_RE.search(body))


# ---------------------------------------------------------------- CLI

def cli_check(args):
    d = data_dir()
    supp = load_suppression(_p(d, "suppression.txt"))
    lin = load_lineage(_p(d, "lineage.tsv"))
    bad = 0
    for a in args:
        addr = a if "@" in a else norm_phone(a)
        got = supp.lookup(addr)
        src = lin.lookup(addr)
        if got:
            bad += 1
            meta = got[1]
            print("%s  SUPPRESSED (%s %s %s)" % (a, got[0], meta.get("reason", ""), meta.get("date", "")))
        else:
            print("%s  clear" % a)
        print("    lineage: %s" % ("%s %s" % (src[1]["url"], src[1]["date"]) if src else "missing"))
    return 1 if bad else 0


def cli_suppress(args, today=None):
    if not args:
        print("usage: suppress ADDRESS [--reason R] [--note TEXT]", file=sys.stderr)
        return 2
    head = []
    rest = list(args)
    while rest and not rest[0].startswith("--"):
        head.append(rest.pop(0))
    entry, reason, note = " ".join(head), "optout", ""  # "+44 7700 900123" may arrive split
    while rest:
        flag = rest.pop(0)
        if flag == "--reason" and rest:
            reason = rest.pop(0).lower()
        elif flag == "--note" and rest:
            note = rest.pop(0)
        else:
            print("unknown option: %s" % flag, file=sys.stderr)
            return 2
    if reason not in REASONS:
        print("reason must be one of: %s" % ", ".join(REASONS), file=sys.stderr)
        return 2
    got = classify_entry(entry)
    if not got:
        print("not an email, @domain or phone number: %s" % entry, file=sys.stderr)
        return 2
    kind, value = got
    d = data_dir()
    path = _p(d, "suppression.txt")
    book = load_suppression(path)
    probe = value if kind != "domain" else "x@" + value
    existing = book.lookup(probe)
    if existing and (kind != "domain" or existing[0] == "@" + value):
        print("already suppressed: %s" % existing[0])
        return 0
    stored = "@" + value if kind == "domain" else value
    today = today or datetime.now().strftime("%Y-%m-%d")
    note = clean(note, 200).replace("\t", " ")
    os.makedirs(d, mode=0o700, exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8") as fh:
        if new:
            fh.write("# entry\tdate\treason\tnote  (managed by outreach-send-guard; one entry per line)\n")
        fh.write("%s\t%s\t%s\t%s\n" % (stored, today, reason, note))
    print("suppressed: %s (%s)" % (stored, reason))
    return 0


def cli_activate(args, today=None):
    if not args:
        print("usage: activate ADDRESS_OR_DOMAIN [--note TEXT]", file=sys.stderr)
        return 2
    rest = list(args)
    entry, note = rest.pop(0), ""
    while rest:
        flag = rest.pop(0)
        if flag == "--note" and rest:
            note = rest.pop(0)
        else:
            print("unknown option: %s" % flag, file=sys.stderr)
            return 2
    got = classify_entry(entry)
    if not got or got[0] == "phone":
        print("not an email or domain: %s" % entry, file=sys.stderr)
        return 2
    kind, value = got
    d = data_dir()
    if kind == "domain" and is_free_mail(value, load_config(d)["free_mail"]):
        print("%s is a free-mail domain: activate the replying address instead" % value, file=sys.stderr)
        return 2
    path = _p(d, "active.tsv")
    book = load_suppression(path)
    probe = value if kind == "email" else "x@" + value
    existing = book.lookup(probe)
    if existing and (kind == "email" or existing[0] == "@" + value):
        print("already active: %s" % existing[0])
        return 0
    stored = "@" + value if kind == "domain" else value
    today = today or datetime.now().strftime("%Y-%m-%d")
    note = clean(note, 200).replace("\t", " ")
    os.makedirs(d, mode=0o700, exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8") as fh:
        if new:
            fh.write("# entry\tdate\tnote  (real human conversations; managed by outreach-send-guard)\n")
        fh.write("%s\t%s\t%s\n" % (stored, today, note))
    print("active: %s" % stored)
    return 0


def cli_classify(args):
    channel = "auto"
    if args[:1] == ["--channel"] and len(args) > 1:
        channel = args[1]
    print("optout" if is_optout(sys.stdin.read(), channel) else "other")
    return 0


def cli_status():
    d = data_dir()
    cfg = load_config(d)
    now = datetime.now(timezone.utc)
    counts = load_counts(d)
    today = local_day(now)
    print("data dir: %s" % d)
    for name in ("suppression.txt", "lineage.tsv", "timezones.tsv", "active.tsv", "config.json", "counts.json",
                 "campaign-state.json", "audit.jsonl"):
        print("  %-16s %s" % (name, "present" if os.path.exists(_p(d, name)) else "absent"))
    print("daily cap: %d (overrides: %s)" % (cfg["daily_cap"], json.dumps(cfg["caps"])))
    print("SMS window: %s recipient-local" % fmt_window(cfg["window"]))
    print("today (%s): %s" % (today, json.dumps(counts.get(today, {}))))
    b, s = bounce_rate(d, counts, now, _p(d, "suppression.txt"))
    print("7-day bounces/sends: %d/%d" % (b, s))
    state = load_campaign_state(d)
    for c in cfg["campaigns"]:
        if isinstance(c, dict) and c.get("name"):
            sends = [t for t in _stamps((state.get(str(c["name"])) or {}).get("sends")) if now - t < timedelta(hours=24)]
            print("campaign %s: senders %s, enforce %s, sends in last 24h %d"
                  % (c["name"], ", ".join(map(str, c.get("senders") or [])) or "none", c.get("enforce") or "deny", len(sends)))
    return 0


def self_test():
    results = []

    def check(name, cond):
        results.append((name, bool(cond)))
        print(("PASS " if cond else "FAIL ") + name)

    for k in list(os.environ):
        if k.startswith("MASTER_OUTREACH_"):
            os.environ.pop(k)

    def dec(out):
        return ((out or {}).get("hookSpecificOutput") or {}).get("permissionDecision")

    def why(out):
        h = (out or {}).get("hookSpecificOutput") or {}
        return h.get("permissionDecisionReason") or h.get("additionalContext") or ""

    gm = "mcp__0a1b2c3d-1111-2222-3333-444455556666__"
    with tempfile.TemporaryDirectory(prefix="osg-selftest-") as base:
        def w(name, text):
            with open(os.path.join(base, name), "w", encoding="utf-8") as fh:
                fh.write(text)

        w("suppression.txt", "# test list\nout@example.com\t2026-09-01\toptout\n@blocked.example\t2026-09-02\tcompetitor\n"
                             "+1 415 555 0100\n")
        noon_et = datetime(2026, 9, 15, 16, 0, tzinfo=timezone.utc)  # 12:00 New York, 09:00 Los Angeles
        night = datetime(2026, 9, 16, 2, 30, tzinfo=timezone.utc)    # 22:30 New York

        def pre(tool, ti, now=noon_et, **kw):
            p = {"session_id": "t", "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti}
            p.update(kw)
            return evaluate(p, base=base, now=now)

        out = pre(gm + "create_draft", {"to": ["ok@example.org"], "subject": "Hi", "body": "Hello"})
        check("draft to clean address is silent", out is None)
        out = pre(gm + "create_draft", {"to": ["OUT+promo@Example.com"], "body": "x"})
        check("draft to suppressed address (plus tag, case) denied", dec(out) == "deny" and "out@example.com" in why(out))
        out = pre(gm + "send_message", {"to": ["a@sub.blocked.example"], "subject": "s", "body": "b"})
        check("send to suppressed subdomain denied", dec(out) == "deny")
        out = pre(gm + "send_message", {"to": ["ok@example.org"], "cc": ["two@example.org"], "subject": "Intro",
                                        "body": "Contact me at sales@acme.example", "attachments": [{"content": "eA=="}]})
        r = why(out)
        check("clean send asks with summary", dec(out) == "ask" and "To (2): ok@example.org, two@example.org" in r
              and "Subject: Intro" in r and "Attachments: 1" in r)
        check("address in body is not a recipient", "sales@acme.example" not in r.split("Body:")[0])
        out = pre(gm + "reply", {"messageId": "m123", "body": "Thanks"})
        check("gmail-style reply without recipients asks", dec(out) == "ask" and "original sender" in why(out))
        out = pre(gm + "send_message", {"draftId": "d9"})
        check("send stored draft asks and names the draft", dec(out) == "ask" and "draftId d9" in why(out))
        out = pre("mcp__mail__outlook_send_mail",
                  {"toRecipients": [{"emailAddress": {"address": "out@example.com", "name": "Out"}}], "body": "x"})
        check("nested outlook recipients checked", dec(out) == "deny")
        check("slack send ignored", pre("mcp__x__slack_send_message", {"channel_id": "C1", "message": "hi"}) is None)
        check("session send ignored", pre("mcp__ccd_session_mgmt__send_message", {"session_id": "s", "message": "m"}) is None)
        check("list_drafts ignored", pre(gm + "list_drafts", {"to": ["out@example.com"]}) is None)
        check("delete_draft ignored", pre(gm + "delete_draft", {"draftId": "d"}) is None)
        check("non-mcp tool ignored", pre("Bash", {"command": "echo"}) is None)

        sms = "mcp__twilio__send_sms"
        out = pre(sms, {"to": "+1 212 555 0123", "body": "Acme: your code is ready. Reply STOP to opt out."}, now=night)
        check("SMS at 22:30 New York denied (quiet hours)", dec(out) == "deny" and "send window" in why(out))
        out = pre(sms, {"to": "+12125550123", "body": "Acme: your code is ready. Reply STOP to opt out."}, now=noon_et)
        check("SMS inside window for all US zones asks", dec(out) == "ask")
        out = pre(sms, {"to": "+79161234567", "body": "Acme: hi. Reply STOP to opt out."})
        check("SMS with unknown zone asks with warning", dec(out) == "ask" and "local time unknown" in why(out))
        out = pre(sms, {"to": "+447700900123", "body": "hi there"}, now=noon_et)
        r = why(out)
        check("SMS without sender ID and STOP line warns", dec(out) == "ask" and "sender ID" in r and "STOP" in r)
        out = pre(sms, {"to": "4155550100", "body": "Acme: x STOP"})
        check("suppressed phone without country code denied", dec(out) == "deny")
        out = pre("mcp__twilio__create_message", {"To": "+12125550123", "From": "+15005550006",
                                                   "Body": "Acme: reminder. Reply STOP to opt out."}, now=night)
        check("SMS provider create_message is a send (quiet hours deny)", dec(out) == "deny")
        check("SMS provider list_messages ignored", pre("mcp__twilio__list_messages", {"To": "+12125550123"}) is None)
        out = pre(gm + "send_message", {"draftId": "d9"})
        check("send without visible recipients warns that suppression was not checked",
              "suppression list was not checked" in why(out))
        check("owns() claims mail and SMS sends only",
              owns({"tool_name": gm + "send_message", "tool_input": {"to": ["a@example.org"]}})
              and owns({"tool_name": "mcp__twilio__create_message", "tool_input": {"To": "+12125550123"}})
              and not owns({"tool_name": "mcp__x__slack_send_message", "tool_input": {"channel_id": "C1"}})
              and not owns({"tool_name": "Bash", "tool_input": {"command": "ls"}}))
        w("timezones.tsv", "+1415\tAmerica/Los_Angeles\n")
        out = pre(sms, {"to": "+14155550199", "body": "Acme: x. Reply STOP to opt out."},
                  now=datetime(2026, 9, 15, 15, 30, tzinfo=timezone.utc))  # 08:30 Los Angeles
        check("timezones.tsv prefix overrides country table", dec(out) == "deny" and "America/Los_Angeles" in why(out))

        w("lineage.tsv", "ok@example.org\thttps://example.org/team\t2026-09-10\tlegitimate interest\n")
        out = pre(gm + "send_message", {"to": ["ok@example.org", "new@example.net"], "subject": "s", "body": "b"})
        check("missing lineage warned in ask", dec(out) == "ask" and "new@example.net" in why(out).split("Warnings:")[-1])
        out = pre(gm + "create_draft", {"to": ["new@example.net"], "body": "b"})
        check("missing lineage on draft goes to additionalContext", out and "additionalContext" in out["hookSpecificOutput"]
              and dec(out) is None)

        w("config.json", json.dumps({"daily_cap": 3}))
        post = {"session_id": "t", "hook_event_name": "PostToolUse", "tool_name": gm + "send_message",
                "tool_input": {"to": ["ok@example.org", "b@example.org"], "subject": "s", "body": "b",
                               "from": "me@mail.acme.example"}}
        evaluate(post, base=base, now=noon_et)
        counts = load_counts(base)
        check("PostToolUse counts recipients per sending domain",
              counts.get(local_day(noon_et), {}).get("mail.acme.example") == 2)
        out = pre(gm + "send_message", {"to": ["c@example.org", "d@example.org"], "subject": "s", "body": "b",
                                        "from": "me@mail.acme.example"})
        check("send over daily cap denied", dec(out) == "deny" and "daily send cap" in why(out))
        out = pre(gm + "send_message", {"to": ["c@example.org"], "subject": "s", "body": "b", "from": "me@mail.acme.example"})
        check("send reaching cap asks with cap warning", dec(out) == "ask" and "3 of 3 used" in why(out))

        w("config.json", json.dumps({"daily_cap": 500, "bounce_min_sends": 2}))
        day = local_day(noon_et)
        w("suppression.txt", "x1@example.com\t%s\tbounce\nx2@example.com\t%s\tbounce\n" % (day, day))
        out = pre(gm + "send_message", {"to": ["ok@example.org"], "subject": "s", "body": "b"})
        check("high 7-day bounce rate warned", dec(out) == "ask" and "bounce rate" in why(out))

        audit_path = os.path.join(base, "audit.jsonl")
        with open(audit_path, encoding="utf-8") as fh:
            rows = [json.loads(x) for x in fh if x.strip()]
        check("every decision is in the audit log", len(rows) >= 15 and {"deny", "ask", "sent"} <= {r["decision"] for r in rows})

        os.environ["MASTER_OUTREACH_GUARD_OFF"] = "1"
        check("guard off switch", pre(gm + "send_message", {"to": ["x1@example.com"]}) is None)
        os.environ.pop("MASTER_OUTREACH_GUARD_OFF")

        check("classify STOP", is_optout("STOP") and is_optout("  Stop. ") and is_optout("unsubscribe me please"))
        check("classify Turkish opt-out", is_optout("Lütfen beni listeden çıkarın"))
        check("classify normal reply", not is_optout("Sounds good, can we talk Tuesday?")
              and not is_optout("Thanks!\n> To unsubscribe click here"))
        check("classify keyword plus filler", is_optout("Stop please") and is_optout("STOP ALL")
              and is_optout("Cancel", "email") and is_optout("opt out please", "sms"))
        check("email reply starting with a stop word is not an opt-out",
              not is_optout("Cancel the meeting on Friday", "email") and not is_optout("End of day works for me"))

        os.environ["MASTER_OUTREACH_DIR"] = base
        try:
            import io
            import contextlib
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc1 = cli_suppress(["New@Example.net", "--reason", "optout"], today="2026-09-20")
                rc2 = cli_suppress(["new@example.net"], today="2026-09-20")
                rc3 = cli_suppress(["@rival.example", "--reason", "competitor"], today="2026-09-20")
            check("suppress CLI appends once", rc1 == rc2 == rc3 == 0 and "already suppressed" in buf.getvalue())
            out = pre(gm + "create_draft", {"to": ["sales@rival.example"], "body": "b"})
            check("CLI-added domain blocks draft", dec(out) == "deny")
        finally:
            os.environ.pop("MASTER_OUTREACH_DIR", None)

        ap = "mcp__0a1b2c3d-1111-2222-3333-444455556666__apollo_"
        w("suppression.txt", "out@example.com\t2026-09-01\toptout\n@blocked.example\t2026-09-02\tcompetitor\n")
        out = pre(ap + "contacts_create", {"email": "Out+tag@Example.com", "first_name": "O"})
        check("crm: suppressed contact cannot be created", dec(out) == "deny")
        out = pre(ap + "contacts_bulk_create", {"contacts": [{"email": "fine@ok.example"}, {"email": "x@sub.blocked.example"}]})
        check("crm: bulk create with a suppressed domain denied", dec(out) == "deny")
        check("crm: clean contact passes silently", pre(ap + "contacts_create", {"email": "fine@ok.example"}) is None)
        check("crm: contact search is not an add", pre(ap + "contacts_search", {"q_keywords": "out@example.com"}) is None)
        evaluate({"hook_event_name": "PostToolUse", "tool_name": ap + "contacts_search", "tool_input": {},
                  "tool_response": [{"type": "text", "text": json.dumps({"contacts": [
                      {"id": "66e34b81740c50074e3d1bd6", "email": "out@example.com"}]})}]}, base=base, now=noon_et)
        seq = {"id": "66e9e215ece19801b219997f", "send_email_from_email_account_id": "6633baaece5fbd01c791d7ca"}
        out = pre(ap + "emailer_campaigns_add_contact_ids", dict(seq, contact_ids=["66e34b81740c50074e3d1bd6"]))
        check("crm: sequence add of a suppressed contact id denied", dec(out) == "deny")
        out = pre(ap + "emailer_campaigns_add_contact_ids", dict(seq, contact_ids=["bbbbbbbbbbbbbbbbbbbbbbbb"]))
        check("crm: unknown contact id passes with a note", dec(out) is None and "not checked" in why(out))
        check("crm: not owned by the send gate", not owns({"tool_name": ap + "contacts_create",
                                                           "tool_input": {"email": "a@b.example"}}))

        import subprocess
        script = os.path.abspath(__file__)
        env = dict(os.environ, MASTER_OUTREACH_DIR=base)
        proc = subprocess.run([sys.executable, script], input=b"not json", stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=10, env=env)
        check("malformed stdin exits 0 silently", proc.returncode == 0 and not proc.stdout and not proc.stderr)

    failed = [n for n, ok in results if not ok]
    print("%d/%d passed" % (len(results) - len(failed), len(results)))
    return 0 if not failed else 1


def main():
    argv = sys.argv[1:]
    if argv:
        cmd, rest = argv[0], argv[1:]
        if cmd == "check":
            return cli_check(rest)
        if cmd == "suppress":
            return cli_suppress(rest)
        if cmd == "activate":
            return cli_activate(rest)
        if cmd == "classify-reply":
            return cli_classify(rest)
        if cmd == "status":
            return cli_status()
        if cmd == "--self-test":
            return self_test()
        print(__doc__, file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else None
        out = evaluate(payload)
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:  # fail-open: never break the session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
