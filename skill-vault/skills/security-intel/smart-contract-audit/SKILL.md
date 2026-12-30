---
name: smart-contract-audit
description: "Audit smart contracts (Solidity/EVM, Solana) for loss-of-funds bugs and write invariant fuzz suites. Türkçe: akıllı kontrat denetimi, reentrancy, oracle manipülasyonu, invariant fuzz, protokol güvenliği."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Smart contract audit

Audit on-chain protocol code (Solidity/EVM first, Solana notes included) in three stages: reconnaissance map, vulnerability hunt with attacker sequences, and invariant fuzz suites to confirm or falsify leads.

## When to use

- A request to audit, review or pre-audit a Solidity, Vyper or Solana program or a DeFi protocol repo.
- Looking for loss-of-funds, authorization, accounting, oracle, upgrade or signature bugs in contracts.
- Writing Echidna, Medusa or Foundry invariant tests for existing contracts.

## When not to use

| The user wants | Use instead |
|---|---|
| Web app or API authorization review | `authz-bypass-review` |
| General code or dependency security | `secure-coding`, `supply-chain-audit` |
| Design-level threat model without code | `threat-model` |
| Key and secret handling in off-chain code | `crypto-secret-handling-audit`, `secrets-management` |
| Writing a new contract feature (not auditing) | the normal feature workflow plus `test-driven-development` |

## Steps

1. Scope: in-scope production contracts and compiler version. Exclude tests, mocks, scripts, interfaces and vendored libraries unless a production contract depends on a modified copy. Record the commit hash.
2. Recon map (before hunting; see [references/recon-map.md](references/recon-map.md)): privileged actors and roles, asset flow (where value enters, is held, leaves), trust boundaries and external calls, integrations (oracles, AMMs, bridges, tokens with hooks or fees), upgrade mechanism, and stated invariants. Rank attack surfaces by value moved, complexity, recent git churn and composability. Output concrete targets: dispatchers, permission checks, accounting updates, oracle reads, verifiers, settlement, upgrade hooks.
3. Hunt along the vulnerability classes in [references/vulnerability-classes.md](references/vulnerability-classes.md): missing authorization, accounting errors, oracle and price manipulation, rounding and precision, reentrancy (including read-only and cross-function), unsafe external calls and token assumptions, upgrade and initializer mistakes, signature replay and malleability, denial of service, and for Solana the signer, owner, PDA and CPI checks.
4. Validate each lead as an attack story: the attacker's transaction sequence with starting state, calls, parameters and end balances, and why existing modifiers, guards, or invariants do not stop it. A lead without a sequence is unconfirmed.
5. Confirm with tests on a local chain or fork (Foundry, Hardhat, Anchor test validator): a failing test that shows the loss, never an attack on a deployed contract, mainnet transaction or live key. Use [references/invariant-fuzzing.md](references/invariant-fuzzing.md) for fuzz harnesses.
6. Report by severity (funds at risk, attacker cost, preconditions), with a fix and a regression test for each.

## Verification

- Every reported finding has a transaction sequence and a reproducing local test, or is clearly labeled unconfirmed.
- Scope, commit and excluded files are stated; invariants checked are listed with pass or fail.
- Fuzz harnesses run (`forge test`, `echidna`, `medusa fuzz`) and fail on a seeded bug before they are trusted.
- No finding relies on a guard assumption that was not read in code.

## Pitfalls

- Reporting pattern matches (a missing `nonReentrant`) without an exploitable path.
- Ignoring the integration: the bug often needs a fee-on-transfer token, a rebasing token, a hooked token or a manipulable oracle.
- Treating owner-privilege issues as vulnerabilities when the role model documents them; report as centralization risk instead.
- Running exploit code outside a local or forked test environment. Do not send transactions to live networks or write ready-to-run mainnet exploits; describe the sequence and prove it in a test.
- Letting fuzzing replace reasoning: use it to validate or falsify a hypothesis, and keep generated harnesses out of production source directories unless asked.
