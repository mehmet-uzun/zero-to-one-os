"""Antigravity run_workflow template: Draft-only multichannel campaign pack.

STRICT DRAFT LOCK: Produces drafts only. Never sends emails, posts to social media,
or calls external publishing APIs.

Args:
    product (str): Product name and value proposition.
    audience (str): Target buyer persona / ICP.
    language (str, optional): Output language (default "tr").
"""

import json

product = str(args.get("product") or "").strip()
audience = str(args.get("audience") or "").strip()
language = str(args.get("language") or "tr").strip()
if not product or not audience:
    raise ValueError("product ve audience zorunludur: Args={'product': '...', 'audience': '...'}")

CHANNELS = [
    ("B2B Soguk E-posta Taslagi", "Write 2 short signal-based cold email drafts (subject + body under 110 words) with clear soft CTA."),
    ("LinkedIn Paylasim Taslagi", "Write 1 value-first LinkedIn post draft (hook + concrete insight + discussion question, no hype clichés)."),
    ("Landing Hero ve CTA Taslagi", "Write hero headline, subheadline, 3 benefit bullets, and primary/secondary CTA copy."),
]

DRAFT_SCHEMA = {
    "type": "object",
    "properties": {
        "channel": {"type": "string"},
        "status": {"type": "string", "enum": ["TASLAK"]},
        "draft_text": {"type": "string"},
        "compliance_notes": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["channel", "status", "draft_text", "compliance_notes"],
}

AUDIT_SCHEMA = {
    "type": "object",
    "properties": {
        "approved_as_draft": {"type": "boolean"},
        "ai_cliches_found": {"type": "array", "items": {"type": "string"}},
        "policy_warnings": {"type": "array", "items": {"type": "string"}},
        "revision_notes": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["approved_as_draft", "ai_cliches_found", "policy_warnings", "revision_notes"],
}


async def run_pack(scope):
    phase("Paralel Kanal Taslak Uretimi (TASLAK KILIDI)")
    drafts = await parallel(
        CHANNELS,
        lambda ch: agent(
            (
                f"Product: {product}\nAudience: {audience}\nLanguage: {language}\n"
                f"Channel task: {ch[1]}\n"
                "STRICT LOCK: Output status='TASLAK'. Never send, schedule, or publish anything. "
                "Do not invent unverified metrics or customer quotes. Avoid long dashes."
            ),
            schema=DRAFT_SCHEMA,
            role=ch[0],
            model="flash",
        ),
    )

    phase("Marka, AI Kalip ve Politika On Denetimi")
    audit = await agent(
        (
            "Review these drafts for generic AI writing clichés, unverified claims, spam triggers, "
            "and platform policy risks. Return structured feedback only:\n"
            + json.dumps(drafts, ensure_ascii=False, indent=2)
        ),
        schema=AUDIT_SCHEMA,
        role="Icerik On Denetimi",
        model="flash",
    )
    log("Toplam token:", tokens_used(scope)["total_tokens"])
    return {"mode": "DRAFT_ONLY", "drafts": drafts, "pre_publish_audit": audit}


pack = await with_budget(run_pack, max_tokens=240_000, max_agents=5, max_seconds=240)
print(json.dumps(pack, ensure_ascii=False, indent=2))
