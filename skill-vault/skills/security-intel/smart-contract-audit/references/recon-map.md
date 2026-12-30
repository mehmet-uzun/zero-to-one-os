# Pre-audit reconnaissance map

Produce a short document before any bug hunting.

1. Overview: what the protocol does in 5 lines; contract list with LOC and role of each.
2. Actors and privileges: owner, admin, guardian, keeper, minter, oracle updater, upgrade admin; who can pause, upgrade, set parameters, move funds. Timelocks and multisigs.
3. Asset flow: for each token and native asset: entry points (deposit, mint, swap, bridge in), custody location, exit points (withdraw, redeem, liquidate, bridge out), fee paths.
4. Trust boundaries: every external call, callback, delegatecall, low-level call, oracle read, off-chain signer, cross-chain message verifier.
5. Integrations and assumptions: token behaviors assumed (decimals, fee on transfer, rebasing, hooks, blocklists, return values), AMM or lending protocol dependencies, price feed heartbeat and decimals.
6. State and invariants: write each as a testable statement (total shares times price equals assets, sum of balances equals total supply, collateral ratio holds after every liquidation).
7. Risk ranking: rank files by value moved, complexity, git churn (`git log --stat` frequency), number of integrations; mark top targets for the hunt.
8. Documentation quality: spec versus code mismatches are leads, not findings.
