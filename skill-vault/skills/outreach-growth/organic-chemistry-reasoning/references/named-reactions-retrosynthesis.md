# Named reaction patterns and retrosynthesis

Use after the electron-flow analysis in SKILL.md, never instead of it. Identify the reaction type from reagents and conditions, then apply its product topology.

## Reagent pattern decision table

| Reagent or condition pattern | Reaction type | Product logic |
|---|---|---|
| RMgBr or RLi + ArX + Pd or Ni catalyst | Kumada coupling | R replaces X on Ar; excess RMgBr replaces every X |
| Ph3P=CHR + aldehyde or ketone | Wittig | C=C replaces C=O; unstabilized ylide gives Z-alkene, stabilized ylide (ester, CN) gives E-alkene |
| Sulfoxide + strong electrophile (Tf2O, Ac2O) | Pummerer rearrangement | Sulfur oxidation state drops; alpha carbon gains a bond to the nucleophile or leaving group; sulfur connectivity is retained |
| Allyl vinyl ether, heated (or 1,5-dien-3-ol + base) | [3,3]-sigmatropic (Claisen, oxy-Cope) | Redraw the six-membered chair transition state; new sigma bond forms between atoms 1 and 6, old 3,4 bond breaks; suprafacial on both components |
| Diene + dienophile, heat | Diels-Alder | [4+2]; endo rule; cis substituents on the dienophile stay cis |
| ArX + excess organometallic, no catalyst | Nucleophilic aromatic substitution or benzyne | Each X replaced; count equivalents to get the degree of substitution |
| Alkyl halide + good nucleophile, polar aprotic solvent | SN2 | Inversion; primary > secondary; tertiary does not react |
| Tertiary or stabilized halide, polar protic solvent, weak nucleophile | SN1 / E1 | Carbocation; racemization; rearrangement possible |
| Alkene + BH3 then H2O2/NaOH | Hydroboration-oxidation | Anti-Markovnikov, syn addition |
| Alkene + mCPBA | Epoxidation | Syn; stereochemistry of the alkene is preserved |
| Alkene + OsO4 (cat.) / NMO | Dihydroxylation | Syn diol |
| Alkene + Br2 | Bromonium addition | Anti addition |
| Ketone or aldehyde + NaBH4 | Reduction | Alcohol; esters and amides untouched |
| Ester, acid or amide + LiAlH4 | Strong reduction | Primary alcohol (amine from amide) |

For reagent selectivity and key distinctions between look-alike reagents, run `scripts/chemistry_facts.py --type common_reagents` before stating them.

## Product prediction, stepwise

1. Mark every nucleophilic and electrophilic center in all reactants.
2. Match reagent and condition pattern to the table above.
3. List which bonds break and which form, explicitly.
4. Regiochemistry: Markovnikov (cation stability) versus anti-Markovnikov (radical or BH3); for polyhalogenated arenes each leaving group is an independent site.
5. Stereochemistry: Wittig E/Z from ylide type; SN2 inversion; chair transition state for [3,3]; anti-periplanar for E2.
6. Name the final structure systematically (IUPAC) and re-check the formula.

## Retrosynthesis

Work backward by identifying how each key bond was formed, then choose the reaction that forms it.

1. **Robinson annulation** (product is a 2-cyclohexenone, fused or substituted)
   - Disconnect the C-C bond alpha to the enone carbonyl: a 1,3-dicarbonyl (or ketone enolate) plus methyl vinyl ketone or an equivalent Michael acceptor.
   - Forward mechanism: Michael addition, then intramolecular aldol condensation.
2. **Intramolecular aldol** (fused ring formed by base on an open-chain substrate)
   - Product is a cyclic enone, so the precursor is a 1,4-, 1,5- or 1,n-dicarbonyl.
   - Carbon counting rule: product ring size = number of carbons between the two carbonyl carbons + 1 (recount on the open-chain precursor; do not guess the chain length).
3. **General heuristic.** Identify the new bond, then pick the reaction:
   - New C-C bond: aldol, Claisen, Michael, Wittig, Grignard, Diels-Alder.
   - New C-O bond: epoxidation, hydration, oxidation.
   - New C-N bond: reductive amination, Gabriel synthesis, amide coupling.
4. After proposing a route, forward-check each step with the electron-flow process and confirm that the final structure passes `scripts/smiles_verifier.py` or `scripts/molecular_formula.py`.
