# Population and quantitative genetics formulas

Compute with `scripts/popgen_calculator.py` where it applies; use Python for the rest. Show intermediate values.

## Selection (change in allele frequency)

p = frequency of A, q = frequency of a, s = selection coefficient.

- Recessive deleterious (AA 1, Aa 1, aa 1-s): `delta_q = -s q^2 p / (1 - s q^2)`.
- Dominant deleterious (AA 1, Aa 1-s, aa 1-s): `delta_q = -s q p / (1 - s q (2 - q))`.
- Heterozygote advantage (AA 1-s1, Aa 1, aa 1-s2): equilibrium `q_hat = s1 / (s1 + s2)`.
- Selection against recessives is slow at low q because most copies hide in heterozygotes; time to go from q0 to qt is about `(1/qt - 1/q0) / s` generations.

## Mutation-selection balance

Recessive: `q_hat = sqrt(mu / s)` (lethal, s = 1: `sqrt(mu)`). Dominant: `q_hat = mu / s`. Example: mu = 1e-5, recessive lethal gives q about 0.003 and carrier frequency about 0.006.

## Drift

- Variance of change per generation: `Var(delta_p) = p q / (2 Ne)`.
- Fixation probability of a new neutral allele `1 / (2 Ne)`; expected time to fixation (given fixation) about `4 Ne` generations.
- Heterozygosity: `H_t = H_0 (1 - 1/(2 Ne))^t`; fraction lost about `1 - exp(-t / (2 Ne))`.
- Effective size: unequal sexes `Ne = 4 Nf Nm / (Nf + Nm)`; fluctuating size is the harmonic mean over generations; a bottleneck is dominated by the smallest generation.
- Drift dominates when `|s| < 1 / (2 Ne)`; s = 0.01 is effectively neutral for Ne under 50.

## Linkage disequilibrium

- `D = f(AB) - f(A) f(B)`; `r^2 = D^2 / (pA pa pB pb)` (range 0 to 1).
- Decay: `D_t = D_0 (1 - r)^t` (r is the recombination fraction); half-life `-ln2 / ln(1 - r)`, about `0.693 / r`.
- Drift-recombination equilibrium: `E[r^2] = 1 / (1 + 4 Ne r)`.
- Tight linkage (r under 0.01) persists for hundreds of generations; unlinked loci (r = 0.5) halve each generation. GWAS tag SNPs work through LD blocks; blocks are shorter in populations with larger historical Ne.
- SNPs inside one LD block are correlated and can drag non-causal tags along; SNPs across blocks are largely independent; fine-mapping is needed within a block; recombination hotspots can cause false localization.

## Hardy-Weinberg

Expected AA = p^2, Aa = 2pq, aa = q^2. Chi-square degrees of freedom are genotype classes minus 1 minus the number of estimated allele frequencies, which is 1 for two alleles. Excess homozygotes: inbreeding or population structure (Wahlund effect). Excess heterozygotes: overdominance or negative assortative mating. Other causes of departure: selection, migration, drift, genotyping error.

## F-statistics

- Fis: heterozygote deficit within demes; Fst: differentiation between demes, `Fst = Var(p) / (p_bar q_bar)`; Fit: total, `(1 - Fit) = (1 - Fis)(1 - Fst)`.
- Reading Fst: under 0.05 little, 0.05 to 0.15 moderate, 0.15 to 0.25 great, above 0.25 very great.
- Inbreeding coefficients by pedigree (full-sib 0.25, first cousin 0.0625, half-sib 0.125 in one generation of that mating) come from `--type inbreeding`.
- Single-locus Fst is noisy; genome-wide averages are more reliable.

## Heritability

- Broad-sense `H^2 = V_G / V_P` where V_G is all genetic variance (additive, dominance, epistasis); narrow-sense `h^2 = V_A / V_P`; `V_P = V_G + V_E` when no covariance is assumed.
- With dominance, assign genotypic values (AA = a, Aa = d, aa = -a), compute the mean, then V_G from frequency-weighted squared deviations. Phenotype frequency = sum of genotype frequency x penetrance.
- A polygenic score's R^2 is not necessarily bounded by SNP heritability: with large GWAS it can exceed it by tagging rare causal variants through LD. For "necessarily true" statements test the extremes (V_D = 0 and V_D = V_G).

## Path analysis

Trace every path from cause to effect (direct and indirect), multiply coefficients along each path, add paths. Double-headed arrows (unanalyzed correlations) count as path segments. Indirect effects can mask or inflate the direct effect. Assign signs from the experimental context (knockout versus control data), not from general intuition; expect some negative paths.

## Mendelian crosses (follow in order)

1. List genes, chromosomal location (autosomal versus X-linked) and allele relationships (dominant, codominant, incomplete); note epistasis, suppressors and modifiers.
2. Write parental genotypes explicitly (males are hemizygous for X-linked genes); deduce them from phenotypes when not given.
3. One Punnett square per gene; combine independent genes by multiplication; for linked genes adjust gamete ratios by recombination frequency; for X-linked genes compute male and female ratios separately.
4. Check that fractions sum to 1.
5. Apply phenotype-modifying rules after the genotype ratios: recessive epistasis turns 9:3:3:1 into 9:3:4; a recessive suppressor restores wild type only in individuals that carry the primary mutation (a dihybrid: 1/4 of the F2 are suppressor homozygotes, and the suppressor acts only in primary-mutant homozygotes).
6. For "most likely to reject" chi-square questions compute chi-square from the expected ratio at df = classes - 1 and compare with the critical value.

## Genetic concept distinctions that decide answers

- Penetrance (fraction of genotype carriers showing any phenotype) versus expressivity (degree of the phenotype among those showing it).
- Complementation (two mutations in different genes restore wild type in trans, tested in the heterozygote) versus recombination (exchange between mutations, tested in progeny).
- Copy-neutral LOH comes from mitotic recombination and is segmental; uniparental disomy is whole-chromosome.
- After gene duplication: neofunctionalization (a new function makes both copies essential) is the usual explanation for retention; subfunctionalization (ancestral functions partitioned, both copies needed) explains divergence; dosage balance retains complex subunits.
- Non-disjunction: meiosis I failure gives XX and nullo-X gametes; meiosis II failure gives sister chromatids in one gamete.
- Ultra-rare allele detection (0.01%) requires error-corrected sequencing (UMIs, duplex consensus); more read depth does not help below the platform error rate (about 0.1%).

## Hfr conjugation mapping

Transfer is linear from the origin of transfer; early-entering markers lie close to the origin. Time of entry gives order and approximate distance. Trap: the highest recombination frequency between two selected markers occurs for the markers farthest apart on the transferred segment, not for the first markers to enter. Use several Hfr strains with different origins to build the circular map.

## Key thresholds

MAF common above 5%, rare below 1%, ultra-rare below 0.01%; pLI above 0.9 and LOEUF below 0.35 mark constrained genes; CADD PHRED 10, 20, 30 mark the top 10%, 1%, 0.1%; genome-wide significance p below 5e-8; OR above 1 is a risk allele, below 1 protective.
