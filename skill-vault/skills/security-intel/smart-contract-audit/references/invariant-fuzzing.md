# Invariant and stateful fuzz suites

Goal: validate or falsify a concrete hypothesis from the hunt, not to replace reasoning.

1. Pick invariants around accounting, authorization, token conservation, oracle assumptions, deposit and withdraw symmetry, liquidation solvency and upgrade safety. Example: the sum of user balances never exceeds the contract's token balance.
2. Reuse the project's existing Foundry or Hardhat setup and deployments; do not invent a new deployment path.
3. Structure: a handler contract exposing bounded actions (deposit, withdraw, swap, warp time, update price) with actors from a fixed set; ghost variables tracking expected totals; properties as `invariant_*` (Foundry) or `echidna_*` / `property_*` functions (Echidna and Medusa).
4. Bound inputs with `bound()` or `vm.assume` so runs reach deep states instead of reverting; track revert ratios.
5. Keep the suite isolated (a `test/invariant` or `fuzz` directory, separate config), not inside production source, unless the user asks.
6. Run: `forge test --match-contract Invariant`, `echidna . --contract Harness --config echidna.yaml`, `medusa fuzz`. Increase runs and depth; keep seeds so counterexamples reproduce.
7. Seed a known bug first (mutation) and confirm the property catches it; a harness that cannot fail proves nothing.
8. Convert a counterexample into a minimal Foundry unit test and attach it to the finding.
