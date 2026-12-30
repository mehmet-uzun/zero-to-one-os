# Bottom-up context and accepted risks

Two optional additions to the main method: a context ledger built before threats are guessed, and a record of risks that are accepted on purpose.

## 1. Bottom-up context ledger (before STRIDE)

Use when the system is large, unfamiliar, or the first pass produced generic threats. The aim is to ground the model in what the code actually guarantees, so findings are not hallucinated from the architecture diagram.

1. Pick the critical modules and functions: anything that moves value or data across a trust boundary, makes an authorization decision, parses attacker input, handles keys or sessions, or changes persistent state.
2. Read each one line by line and write down, with a path and symbol as evidence:
   - **Invariants:** what must always hold (balance never negative, tenant id always set, token verified before use).
   - **Assumptions:** what it relies on without checking (caller already authenticated, input already validated, config is trusted).
   - **Trust boundary:** where data enters and who controls it.
   - **Data ownership:** which component is the source of truth for each record.
   - **State transitions:** the allowed order of states and what enforces it.
   - **Reasoning hazards:** places where the code reads as safe but is not (shadowed variable, early return that skips a check, a helper with a surprising side effect, validation that happens after use).
3. Link each low-level observation to a system-level property ("this unchecked assumption is why cross-tenant reads are possible"). Observations that connect to no property are noted, not promoted.
4. Feed the ledger into steps 2 to 5 of the method: boundaries come from the boundary notes, abuse paths start where an assumption can be violated by an attacker-controlled input, and every threat that cites an invariant names its evidence.
5. Keep the ledger in an appendix of the report (or a working file) so later steps and `security-scan` can reuse it. Mark entries you could not verify as open questions.

Keep it proportionate: only the modules that matter for the top assets, not the whole repository.

## 2. Accepted risks and non-issues register

Some behaviour is a deliberate design choice, documented, and tied to an administrator permission. Recording it with its reason stops the same finding from being raised again and keeps the threat list honest. Examples of the kind of item: an administrator-only feature that runs arbitrary expressions, user-authored HTML or script in published content, templating that can loop forever, an export format that can carry spreadsheet formulas, an upload endpoint that stores any file type unmodified.

For each entry write:

| Field | Content |
|---|---|
| ID | `AR-01`, stable like threat IDs |
| Behaviour | What the system does, with an evidence anchor |
| Why accepted | The product reason it is intended (the feature would not work otherwise) |
| Who can trigger it | The role or permission that gates it; attacker without that permission cannot |
| Residual impact | What a holder of that permission can do with it |
| Operator mitigation | Settings that narrow it: restrict the permission to trusted users, disable the file types, run the database role with minimal privileges, sandbox previews |
| Review trigger | What would make it a real threat: a change that lowers the permission bar, exposes it to unauthenticated users, or crosses a tenant boundary |
| Accepted by | A named owner and date. An entry without an owner is an open threat, not an accepted risk |

Rules:

- **Separate capabilities.** A dangerous capability gets its own permission and a warning in the UI and docs, not a bundle with a generic "manage" permission. "Send" or "publish" is independent of "edit"; "run raw queries" is independent of "read".
- **Accepting is about the trusted role only.** If an unprivileged attacker can reach the behaviour, it is a threat (TM-xxx), not an accepted risk.
- **Do not hide real findings.** Put an item here only when the product owner confirms the design intent; otherwise list it as a threat with a note "possible intended behaviour, owner to confirm" and ask in the assumption check-in.
- **Expiry.** Re-read the register at each release and whenever permissions or deployment exposure change.
