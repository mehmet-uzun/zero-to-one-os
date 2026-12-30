#!/usr/bin/env python3
"""sop_generator.py: generate a 5W2H Standard Operating Procedure skeleton from JSON metadata.

5W2H = Who, What, When, Where, Why, How, How much. Every section is emitted; values the
metadata does not provide become `_(fill in: ...)_` placeholders so nothing is silently skipped.
The How section uses "#### Step N: title" headings with Owner / Duration / Success / Failure /
Rollback / Escalation bullets, so `runbook_validator.py` can check the filled-in SOP.

Profiles (--profile) add a section:
  ops        general internal operations (no extra section)
  support    customer impact and escalation matrix
  finance    controls, segregation of duties, evidence
  hr         sensitive personal data handling
  it         change management
  regulated  document control: version, approval sign-off, change history

Optional regulatory overlays (metadata "regulatory_overlay"): SOC2, HIPAA, ISO13485, GDPR, SOX.
Overlay text is a reminder of what the regime usually asks for, not legal or compliance advice;
confirm with the compliance owner.

Input JSON (required: sop_name, process_owner, triggering_event, audience_role, frequency, steps_outline):
{
  "sop_name": "Vendor offboarding",
  "process_owner": "owner@acme.example (Vendor management lead)",
  "triggering_event": "Vendor contract not renewed, or vendor terminated for cause",
  "audience_role": "Vendor management operator",
  "frequency": "On demand, about 3 times per quarter",
  "review_cadence": "Every 6 months and after any incident",
  "last_verified": "2026-09-30",
  "regulatory_overlay": ["SOC2"],
  "inputs": ["Vendor legal name"], "outputs": ["All system access revoked (evidenced)"],
  "steps_outline": ["Notify vendor in writing", "Revoke production access"],
  "failure_modes": ["Vendor still has an active API key after revocation"],
  "estimated_minutes": 240, "estimated_cost_usd": 800
}

Usage:
  python3 sop_generator.py --input sop.json --profile ops > sop.md
  python3 sop_generator.py --input sop.json --profile regulated --out docs/sops/vendor-offboarding.md
  python3 sop_generator.py --sample

Exit codes: 0 ok, 1 metadata validation errors, 2 usage error. Standard library only (Python 3.8+).
"""
import argparse
import json
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

VALID_PROFILES = ("ops", "support", "finance", "hr", "it", "regulated")
VALID_OVERLAYS = ("SOC2", "HIPAA", "ISO13485", "GDPR", "SOX")
FILL = "_(fill in: %s)_"

OVERLAY_TEXT = {
    "SOC2": "SOC 2: changes to this procedure go through change management; keep evidence of each execution for the audit period.",
    "HIPAA": "HIPAA: the procedure touches protected health information; log every access and apply the minimum-necessary rule.",
    "ISO13485": "ISO 13485: controlled document; keep revision, approval and review records (use the regulated profile).",
    "GDPR": "GDPR: the procedure touches personal data; document the lawful basis and honor data-subject requests during execution.",
    "SOX": "SOX: the procedure supports a financial control; evidence each execution and enforce segregation of duties.",
}


@dataclass
class SOPMetadata:
    sop_name: str = ""
    process_owner: str = ""
    triggering_event: str = ""
    audience_role: str = ""
    frequency: str = ""
    review_cadence: str = ""
    last_verified: str = ""
    canonical_location: str = ""
    regulatory_overlay: list = field(default_factory=list)
    inputs: list = field(default_factory=list)
    outputs: list = field(default_factory=list)
    steps_outline: list = field(default_factory=list)
    failure_modes: list = field(default_factory=list)
    monitored_files: list = field(default_factory=list)
    estimated_minutes: float = 0
    estimated_cost_usd: float = 0

    def validate(self):
        errs = []
        for name in ("sop_name", "process_owner", "triggering_event", "audience_role", "frequency"):
            if not str(getattr(self, name)).strip():
                errs.append("missing required field '%s'" % name)
        if not self.steps_outline:
            errs.append("missing 'steps_outline' (at least one step)")
        for name in ("regulatory_overlay", "inputs", "outputs", "steps_outline", "failure_modes", "monitored_files"):
            if not isinstance(getattr(self, name), list):
                errs.append("'%s' must be a list" % name)
        for ov in self.regulatory_overlay if isinstance(self.regulatory_overlay, list) else []:
            if ov not in VALID_OVERLAYS:
                errs.append("unknown regulatory_overlay '%s'; allowed: %s" % (ov, ", ".join(VALID_OVERLAYS)))
        vague = {"the team", "team", "ops", "everyone", "tbd", "n/a"}
        if self.process_owner.strip().lower() in vague:
            errs.append("process_owner '%s' is not a named person or role with contact" % self.process_owner)
        return errs


def from_dict(data):
    known = {f.name for f in fields(SOPMetadata)}
    unknown = sorted(set(data) - known)
    meta = SOPMetadata(**{k: v for k, v in data.items() if k in known})
    errs = ["unknown field '%s'" % k for k in unknown]
    return meta, errs + meta.validate()


def sample():
    return {
        "sop_name": "Vendor offboarding",
        "process_owner": "owner@acme.example (Vendor management lead)",
        "triggering_event": "Vendor contract not renewed, or vendor terminated for cause",
        "audience_role": "Vendor management operator",
        "frequency": "On demand, about 3 executions per quarter",
        "review_cadence": "Every 6 months and after any failed execution",
        "last_verified": "2026-09-30",
        "regulatory_overlay": ["SOC2"],
        "inputs": ["Vendor legal name", "Contract end date", "Systems the vendor can access",
                   "Data classes the vendor processed"],
        "outputs": ["All production access revoked (evidenced in the access log)",
                    "Vendor data deleted or returned (certificate on file)",
                    "Final invoice reconciled", "Vendor record archived with offboarding evidence"],
        "steps_outline": ["Notify the vendor in writing (30 days notice)",
                          "Inventory the data classes and system access the vendor holds",
                          "Revoke production access (identity provider, VPN, SaaS seats, API keys)",
                          "Confirm data deletion certificate or data return",
                          "Reconcile and pay the final invoice",
                          "Archive the vendor record with the evidence"],
        "failure_modes": ["An API key or service account survives the access revocation",
                          "The vendor does not return the deletion certificate within 30 days"],
        "estimated_minutes": 240,
        "estimated_cost_usd": 800,
    }


def bullets(items, hint):
    return ["- %s" % x for x in items] if items else ["- " + FILL % hint]


def section_doc_control(m, profile):
    out = ["## Document control", "",
           "| Field | Value |", "|---|---|",
           "| Owner | %s |" % (m.process_owner or FILL % "named owner"),
           "| Last verified | %s |" % (m.last_verified or FILL % "YYYY-MM-DD"),
           "| Review cadence | %s |" % (m.review_cadence or FILL % "for example every 6 months and after each incident"),
           "| Canonical location | %s |" % (m.canonical_location or FILL % "link to this page in the docs or wiki"),
           "| Monitored files | %s |" % (", ".join("`%s`" % x for x in m.monitored_files) if m.monitored_files
                                          else FILL % "configs or systems whose change makes this SOP stale")]
    if profile == "regulated":
        out += ["| Version | 1.0 |", "| Effective date | %s |" % (FILL % "YYYY-MM-DD"),
                "| Approval sign-off | %s |" % (FILL % "named quality or compliance approver")]
    return out


def section_who(m, profile):
    out = ["### Who", "", "- **Accountable (process owner):** %s" % m.process_owner,
           "- **Responsible (executes):** %s" % m.audience_role]
    extra = {
        "regulated": ["- **Consulted (approver):** quality or compliance representative",
                      "- **Informed (auditor):** internal audit"],
        "finance": ["- **Consulted (approver):** controller",
                    "- **Segregation of duties:** initiator, approver and payer are three different people"],
        "hr": ["- **Consulted (approver):** HR partner",
               "- **Informed (privacy):** data protection officer when personal data is touched"],
        "it": ["- **Consulted (approver):** change approval board for system-changing steps"],
        "support": ["- **Consulted (approver):** support team lead",
                    "- **Informed (escalation):** engineering on-call when customer impact exceeds 30 minutes"],
    }
    return out + extra.get(profile, [])


def section_what(m):
    return (["### What", "", "**Process:** %s" % m.sop_name, "", "**Inputs required before starting:**", ""]
            + bullets(m.inputs, "inputs") + ["", "**Outputs produced (with evidence):**", ""]
            + bullets(m.outputs, "outputs"))


def section_when(m):
    return ["### When", "", "- **Trigger:** %s" % m.triggering_event, "- **Frequency:** %s" % m.frequency,
            "- **Time constraints:** " + FILL % "business hours only, on-call, maintenance window",
            "- **Preconditions:** " + FILL % "what must be true before step 1"]


def section_where(m, profile):
    out = ["### Where", "", "- **System of record:** " + FILL % "the system where the process state lives",
           "- **Supporting tools:** " + FILL % "identity console, ticketing system, accounting system"]
    if profile in ("it", "regulated"):
        out.append("- **Change ticket queue:** " + FILL % "where change records are filed")
    return out


def section_why(m):
    out = ["### Why", "", "**Purpose:** " + FILL % "one paragraph tied to a business outcome, not a task", "",
           "**Regulatory basis:**", ""]
    if m.regulatory_overlay:
        out += ["- %s" % OVERLAY_TEXT[o] for o in m.regulatory_overlay]
        out += ["", "_Overlay notes are reminders, not legal or compliance advice; confirm with the compliance owner._"]
    else:
        out.append("- None declared. Confirm by listing the data classes the process touches; health data, "
                   "financial controls or regulated devices mean the answer is not 'none'.")
    return out


def section_how(m):
    out = ["### How", "",
           "Every step names an owner, an expected duration, observable success and failure signals, "
           "a rollback (or 'cannot be rolled back, escalate to <name>') and an escalation contact.", ""]
    for i, step in enumerate(m.steps_outline, start=1):
        out += ["#### Step %d: %s" % (i, step), "",
                "- **Owner:** " + FILL % "named person, role with contact, or named rotation",
                "- **Duration:** " + FILL % "number and unit",
                "- **Success:** " + FILL % "observable check, for example 'identity console shows the account disabled'",
                "- **Failure:** " + FILL % "observable sign the step did not work",
                "- **Rollback:** " + FILL % "undo procedure, or 'cannot be rolled back, escalate to <name>'",
                "- **Escalation:** " + FILL % "named person or rotation", ""]
    return out


def section_failure_modes(m):
    out = ["### When it goes wrong", "",
           "The most common ways this procedure gets stuck, each with its own recovery:", ""]
    if m.failure_modes:
        for fm in m.failure_modes:
            out += ["- **%s:** " % fm + FILL % "detection signal and recovery steps"]
    else:
        out += ["- " + FILL % "failure mode 1: detection signal and recovery steps",
                "- " + FILL % "failure mode 2: detection signal and recovery steps"]
    return out


def section_how_much(m):
    mins = ("%g minutes" % m.estimated_minutes) if m.estimated_minutes else FILL % "minutes per execution"
    cost = ("%g USD" % m.estimated_cost_usd) if m.estimated_cost_usd else FILL % "labor, licenses and fees per execution"
    return ["### How much", "", "- **Time per execution:** %s" % mins, "- **Cost per execution:** %s" % cost,
            "- **Annual run rate:** " + FILL % "frequency x cost per execution"]


def section_profile(profile):
    extra = {
        "finance": ["## Controls (finance profile)", "",
                    "- **Control objective:** " + FILL % "the financial assertion this procedure protects",
                    "- **Segregation of duties:** initiator, approver and payer are different people.",
                    "- **Evidence retained:** " + FILL % "invoice, approval record, payment confirmation",
                    "- **Testing frequency:** " + FILL % "per the control calendar"],
        "hr": ["## Sensitive data handling (HR profile)", "",
               "- **Data classes touched:** " + FILL % "name, address, national ID, compensation, medical",
               "- **Lawful basis:** " + FILL % "contract, legal obligation, legitimate interest, consent",
               "- **Retention period:** " + FILL % "per local employment law and privacy regulation",
               "- **Access:** need-to-know only."],
        "it": ["## Change management (IT profile)", "",
               "- **Change type:** " + FILL % "standard, normal or emergency",
               "- **Change ticket:** " + FILL % "link",
               "- **Rollback plan:** " + FILL % "named rollback procedure",
               "- **Test evidence:** " + FILL % "staging run, date and result",
               "- **Communication plan:** " + FILL % "who is told before and after"],
        "support": ["## Customer impact and escalation (support profile)", "",
                    "- **Impact category:** " + FILL % "none, single customer, multiple customers, full outage",
                    "- **External communication needed:** " + FILL % "yes or no; link the communication runbook", "",
                    "| Trigger | Escalate to | Within |", "|---|---|---|",
                    "| Customer impact over 30 minutes | Engineering on-call | 5 minutes |",
                    "| Multiple customers affected | Support lead and engineering manager | 10 minutes |",
                    "| External communication needed | Communications lead | 30 minutes |"],
        "regulated": ["## Change history (regulated profile)", "",
                      "| Version | Date | Author | Change summary | Approver |", "|---|---|---|---|---|",
                      "| 1.0 | " + FILL % "date" + " | " + FILL % "author" + " | Initial issue | " + FILL % "approver" + " |"],
    }
    return extra.get(profile, [])


def generate_markdown(m, profile):
    overlay = ", ".join(m.regulatory_overlay) if m.regulatory_overlay else "none"
    out = ["# SOP: %s" % m.sop_name, "", "_Profile: `%s`. Regulatory overlay: %s._" % (profile, overlay), ""]
    out += section_doc_control(m, profile)
    out += ["", "## Procedure (5W2H)", ""]
    for part in (section_who(m, profile), section_what(m), section_when(m), section_where(m, profile),
                 section_why(m), section_how(m), section_failure_modes(m), section_how_much(m)):
        out += part + [""]
    extra = section_profile(profile)
    if extra:
        out += extra + [""]
    return "\n".join(out).rstrip() + "\n"


def generate_json(m, profile):
    return {"sop_name": m.sop_name, "profile": profile, "metadata": asdict(m),
            "steps": [{"step": i + 1, "title": s} for i, s in enumerate(m.steps_outline)]}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate a 5W2H SOP skeleton from JSON metadata.")
    ap.add_argument("--input", "-i", help="SOP metadata JSON")
    ap.add_argument("--profile", choices=VALID_PROFILES, default="ops")
    ap.add_argument("--output", "-o", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--out", help="write to this file instead of stdout (refuses to overwrite without --force)")
    ap.add_argument("--force", action="store_true", help="allow --out to overwrite an existing file")
    ap.add_argument("--sample", action="store_true", help="use the built-in vendor offboarding sample")
    args = ap.parse_args(argv)

    if args.sample:
        data = sample()
    elif args.input:
        path = Path(args.input)
        if not path.is_file():
            print("ERROR: input file not found: %s" % args.input, file=sys.stderr)
            return 2
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            print("ERROR: invalid JSON: %s" % exc, file=sys.stderr)
            return 2
        if not isinstance(data, dict):
            print("ERROR: top level must be a JSON object", file=sys.stderr)
            return 2
    else:
        print("ERROR: provide --input <metadata.json> or --sample", file=sys.stderr)
        return 2

    meta, errs = from_dict(data)
    if errs:
        print("VALIDATION ERRORS:", file=sys.stderr)
        for e in errs:
            print("  - %s" % e, file=sys.stderr)
        return 1
    text = (json.dumps(generate_json(meta, args.profile), indent=2) + "\n" if args.output == "json"
            else generate_markdown(meta, args.profile))
    if args.out:
        dest = Path(args.out)
        if dest.exists() and not args.force:
            print("ERROR: %s exists; pass --force to overwrite" % dest, file=sys.stderr)
            return 2
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
        print("wrote %s" % dest)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
