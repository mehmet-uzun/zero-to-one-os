"""Antigravity run_workflow template: Zero-to-One Survival Board Review Council.

Runs 4 parallel specialist reviewers (Product/ICP, Tech/Effort, Finance/Runway,
Pre-Mortem Red-Team) and synthesizes a SCALE / ITERATE / PIVOT / KILL recommendation.

Args:
    project_summary (str): Current project state, phase, metrics, and artifacts summary.
    kill_criteria (str, optional): Explicit kill criteria recorded at F0/F2.
    max_seconds (int, optional): Wall-clock budget in seconds (default 300).
"""

import json

summary = str(args.get("project_summary") or "").strip()
if not summary:
    raise ValueError("project_summary gerekli: Args={'project_summary': '...'}")

kill_criteria = str(args.get("kill_criteria") or "Belirtilmedi - erken oldurme esigi oner").strip()
max_seconds = int(args.get("max_seconds") or 300)

COUNCIL = [
    (
        "Urun, ICP ve Odeme Kaniti (CPO)",
        "Evaluate problem severity, ICP clarity, retention/activation signals, and willingness-to-pay evidence.",
    ),
    (
        "Teknik Mimari, Borc ve Efor (CTO)",
        "Evaluate architectural bottlenecks, test/security debt, scope creep against non-goals, and realistic 2-4 week effort.",
    ),
    (
        "Birim Ekonomi, Butce ve Runway (CFO)",
        "Evaluate CAC/LTV assumptions, API/infra burn vs 500 USD monthly cap, runway impact, and pricing leverage.",
    ),
    (
        "Pre-Mortem Red-Team (Kill Denetcisi)",
        "Assume this startup fails in 90 days. Identify the top 3 fatal flaws and test whether kill_criteria are triggered.",
    ),
]

MEMBER_SCHEMA = {
    "type": "object",
    "properties": {
        "role": {"type": "string"},
        "verdict": {"type": "string", "enum": ["SCALE", "ITERATE", "PIVOT", "KILL"]},
        "evidence": {"type": "array", "items": {"type": "string"}},
        "risks": {"type": "array", "items": {"type": "string"}},
        "required_actions": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["role", "verdict", "evidence", "risks", "required_actions"],
}


async def run_board(scope):
    phase("Paralel Hayatta Kalma Kurulu Incelemesi")
    opinions = await parallel(
        COUNCIL,
        lambda c: agent(
            (
                f"Project Summary:\n{summary}\n\nKill Criteria:\n{kill_criteria}\n\n"
                f"Your Mandate ({c[0]}): {c[1]}\n"
                "Rules: Respond in concise Turkish. Never invent metrics; mark missing data as [veri eksik]. "
                "Do not execute external writes or approve gates on behalf of the human."
            ),
            schema=MEMBER_SCHEMA,
            role=c[0],
            model="flash",
        ),
    )

    phase("Yonetim Kurulu Karar Paketi Sentezi")
    brief = await agent(
        (
            "Synthesize these 4 council opinions into a concise Turkish executive decision memo ending with "
            "a clear recommended verdict (SCALE / ITERATE / PIVOT / KILL), top 3 binary actions for the next 7 days, "
            "and explicit human decision prompt (use short hyphens '-', never long dashes):\n"
            + json.dumps(opinions, ensure_ascii=False, indent=2)
        ),
        schema={"type": "string"},
        role="Kurul Sentezi (CEO)",
        model="inherit",
    )
    log("Toplam token:", tokens_used(scope)["total_tokens"])
    return {"opinions": opinions, "decision_memo": brief}


result = await with_budget(run_board, max_tokens=300_000, max_agents=6, max_seconds=max_seconds)
print(json.dumps(result, ensure_ascii=False, indent=2))
