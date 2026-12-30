"""Antigravity run_workflow template: 0-to-1 Founder validation & effort pack.

Args:
    idea (str): Product or startup idea description.
    market (str, optional): Target geography or segment (default "TR & Global").
    max_seconds (int, optional): Wall-clock budget in seconds (default 300).
"""

import json

idea = str(args.get("idea") or "").strip()
if not idea:
    raise ValueError("Urun fikri gerekli: Args={'idea': '...'}")

market = str(args.get("market") or "TR & Global").strip()
max_seconds = int(args.get("max_seconds") or 300)

TRACKS = [
    (
        "ICP ve Problem Dogrulama",
        "Define primary ICP, sharpest pain point, willingness-to-pay signals, and 5 falsifiable discovery questions.",
    ),
    (
        "Rekabet ve Fiyatlandirma",
        "Map top direct/indirect alternatives, positioning wedge, and 3 candidate pricing tiers with key assumptions.",
    ),
    (
        "MVP Kapsam ve Efor (WBS)",
        "Define a lean 2-4 week MVP scope, explicit non-goals, key technical risks, and optimistic/expected/pessimistic effort bands.",
    ),
]

TRACK_SCHEMA = {
    "type": "object",
    "properties": {
        "track": {"type": "string"},
        "key_points": {"type": "array", "items": {"type": "string"}},
        "risks": {"type": "array", "items": {"type": "string"}},
        "open_questions": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["track", "key_points", "risks", "open_questions"],
}


async def run_validation(scope):
    phase("Paralel 0-to-1 Dogrulama")
    outputs = await parallel(
        TRACKS,
        lambda t: agent(
            (
                f"Idea: {idea}\nMarket: {market}\nTask: {t[1]}\n"
                "Respond in concise Turkish. Do not write production code or claim unverified market statistics."
            ),
            schema=TRACK_SCHEMA,
            role=t[0],
            model="flash",
        ),
    )

    phase("Karar Ozeti ve Sonraki Kapi")
    decision_brief = await agent(
        (
            "Combine these 3 validation tracks into a concise Turkish Go / Conditional-Go / No-Go brief "
            "with the top 3 assumptions to test first before writing spec.md (use short hyphens '-', never long dashes):\n"
            + json.dumps(outputs, ensure_ascii=False, indent=2)
        ),
        schema={"type": "string"},
        role="Kurucu Karar Ozeti",
        model="inherit",
    )
    log("Toplam token:", tokens_used(scope)["total_tokens"])
    return {"idea": idea, "market": market, "tracks": outputs, "decision_brief": decision_brief}


result = await with_budget(run_validation, max_tokens=280_000, max_agents=5, max_seconds=max_seconds)
print(json.dumps(result, ensure_ascii=False, indent=2))
