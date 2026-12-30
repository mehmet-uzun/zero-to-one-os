# F0 classification reference

Decision rules for the `f0-intake` method. Question wording for the user may be in the output language; the options and the state fields are fixed. Source: playbook `03-siniflandirma.md` 3.1 to 3.6 and `05-f0-giris.md` 5.1, 5.2.

## Fixed order

S1b -> S1 -> S0 -> S10 -> (Mode B: data_mode and G0) -> S4 -> S2 -> S3 -> S5 -> S6 -> S7 -> S8 -> S9 -> TK.

The exit questions (S1b, S1) come before any file, repo, account or data source is touched. Every answer goes to `state.json` at once and its reason to the answers table of `F0/00-sinif.md`.

## Question table

| No | Question | Options | Field | Effect |
|---|---|---|---|---|
| S1b | Is this work for a scope the profile isolates (profile `isolated_dirs`, `appbuilder.excluded_scopes`)? | yes / no | none | yes: exit, nothing is written. A name or path match from `state.py exit-check` exits without asking |
| S1 | Is the product a mobile game? | yes / no (streaks, badges, characters inside a non-game app do not make it a game) | none | yes: exit, propose `appbuilder.game_redirect` |
| S0 | Is a product live, and can you export its store and revenue data? | a) nothing live / b) live, exports possible / c) live, no access | `mode` | a: A. b: B. c: A, the live product is a competitor in F1-A; F0 runs again if access comes later |
| S10 | Which brand owns the product? | a profile `brands[].id` or `new` | `brand.entity`, `brand.rule_pack` | rule pack: the brand's voice card path from the profile; `new` or no card: `F0/urun-kisa-tanim.md` rule pack section |
| data_mode | (Mode B) How will data arrive? | `manuel` (default) / `baglanti` | `data_mode` | `baglanti` runs its own sub-workflow behind G0 and G4 (`data-connect`); F1-B still starts on the manual path |
| G0 | (Mode B) Which app, which store account, which repo? | read-only proof | `target.*`, `F0/g0-hedef-kaniti.md` | public store lookup and local `git` facts through `state.py target-proof`; account names are the human's statement |
| S4 | Where is the value delivered? | a) our own app or web surface / b) inside another host (assistant, IDE, browser, launcher) / c) inside a business host and the user is an organization | `product.type` (candidate), `product.surfaces`, `product.tool_hosts` | a: S2 decides. b: `type: T`, `surfaces: [tool]`, hosts listed. c: `type: B`, `surfaces += tool`, host added |
| S2 | Who is the primary user? | a) an individual for themselves / b) an employee or team inside an organization / c) a developer or power user on our own surface | `product.type` (only when S4 = a), `product.persona` | a: C. b: B. c: candidate T or B; the director proposes after S5 and S6, the user chooses (type stays empty until then; TK forbids an empty type) |
| S3 | Who pays? | `self` / `org` / `both` | `product.payer`, `product.hybrid` | `both` sets `hybrid: true` (H overlay on any type); T with `self` is not hybrid |
| S5 | Price point or annual contract value band? | B and T: a) under 1-2k USD/yr, b) 2-25k, c) 25k+; C: monthly under 50 USD, 50-249, 250+ | `product.acv_band`, `product.motion` | B, T: a `self-serve`, b `plg+sales`, c `sales-led`. C: `self-serve` fixed. AI product under 50 USD a month: write the churn warning reason in the S5 row (TK-U3 reads it). Motion is a candidate until K2 |
| S6 | How many of the five "no mobile" questions are yes? (a) desktop or in-workflow use, (b) value inside another host, (c) no daily habit or push need, (d) payment on the web and digital, (e) primary user is an agent | yes / no each; rationale text when mobile is wanted anyway | `product.surfaces`, `product.surface_rationale` | C: 0-1 yes `[ios]` (Android later), 2+ yes `[web]` plus a companion review. B: `[web]`, mobile only with a rationale. T: `[tool]` plus `web` for docs and payment, mobile only with a rationale |
| S7 | Payment channel (multi-select) | `iap-sub`, `hybrid-credit`, `web-sub`, `seat+usage`, `usage`, `outcome-addon` | `product.monetization` | C mobile digital: `iap-sub` (+ `hybrid-credit`). C web only: `web-sub`. B selling to organizations: `seat+usage`. T: `usage` or `seat+usage`, payment outside directories. `outcome-addon` only when the outcome is measurable and attributable |
| S8 | Usage rhythm | a) daily or weekly habit / b) tied to a work flow / c) event based, rare | `product.retention` | `habit`, `workflow`, `event` |
| S9 | Markets and languages | country or region codes (multi) + language list; propose `appbuilder.markets_default` | `markets`, `locales` | selects regulation, localization and benchmark region later |

Branch defaults (for the director's proposal, not for filling answers):

| | C consumer subscription | B B2B or SaaS | T tool or agent-native |
|---|---|---|---|
| surfaces | `[ios]` | `[web]` | `[tool]` + `web`, hosts set |
| monetization | `iap-sub` (+ `hybrid-credit`) | `seat+usage` | `usage` |
| motion | `self-serve` (fixed) | from S5 | from S5, mostly `self-serve` |

Hybrid (`payer: both`): the type profile stays; payment and funnel split into an individual self-serve funnel and an organization funnel with B rules. In-directory digital sales are not designed for tool surfaces; payment is an external web checkout.

## Founder bridge

When the idea already went through founder-validation, `founder/<slug>/` holds the user's own stated facts. Read the files as data; a row applies only when the file exists and the line or key has a value ("not given" is no value). The answer is written with its source (`kaynak: founder/<slug>/<file>`) in the reason column of the answers table and listed once in the K0 package; the question in the last column is not asked again. Questions that no row names (S1b, S1, S0, S10, S4, S2, S3, S6, S7, S8, languages) are asked as usual: founder files never fill a closed classification answer.

| Founder file | Read | Fills | Not asked again |
|---|---|---|---|
| `idea.md` | `- What it is:` `- Who it is for:` `- What it sells:` | the one-paragraph brief in `F0/urun-kisa-tanim.md`; the moment is asked only when missing | brief |
| `idea.md` | `- Market country:` | `markets` (languages are still asked) | S9 |
| `idea.md` | `- Price:` | price input of the S5 band; the director proposes the band from it | S5 |
| `numbers.json` | `unit.gross_price` `currency` | the same price input when `idea.md` has none | S5 |
| `board.md` | `## The call` `## Conditions (ids from conditions.json)` | K0 package note; kill-criteria candidates for F1-A | none |
| `verdict.json` | `verdict` | K0 package note; evidence input for F1-A | none |

## Consistency check (TK)

`tk_check.py` implements the table; the method only acts on its result. Forbidden rows (TK-Y) make K0 `netlestir` and name the question to ask again. Warning rows (TK-U) enter the K0 package with a reason question; the human decides.

| Row kind | Examples | Action |
|---|---|---|
| Forbidden | empty type; T with a mobile surface and no rationale; B paid by an organization through `iap-sub`; `hybrid` not matching `payer: both`; `iap-sub` without a mobile surface; C with `sales-led`; B mobile without rationale; Mode B without `data_mode` or G0 proof; T without `tool` or hosts; empty `brand.entity` | re-ask the named question |
| Warning | C on web only; T paid by self with a non self-serve motion; AI product under 50 USD a month; C habit without mobile; `outcome-addon`; B self-serve with a 25k+ band; a chat-assistant directory host | reason line in the K0 package |

## Calibration examples (fictional)

| Example | Path | Expected | Expected TK |
|---|---|---|---|
| acme-sleep, live sleep app | S0 b, data_mode `manuel`, S4 a, S2 a, S3 self, S5 C band, S6 0-1 yes, S7 `iap-sub`, S8 a | `mode: B`, `type: C`, `surfaces: [ios]`, `monetization: [iap-sub]`, `retention: habit`, `motion: self-serve`, `hybrid: false` | none; TK-U3 when AI and under 50 USD a month |
| An MCP tool | S0 a, S4 b, S2 developer persona, S3 self, S5 a, S6 b and e yes, S7 `usage` | `mode: A`, `type: T`, `payer: self`, `surfaces: [tool, web]`, hosts set, `motion: self-serve` | none; the directory-host warning when a chat-assistant directory is a host |
| A B2B web app | S0 a, S4 a, S2 b, S3 org, S5 b, S6 a and d yes, S7 `seat+usage`, S8 b | `type: B`, `surfaces: [web]`, `motion: plg+sales`, `retention: workflow` | none |
| Prosumer productivity app | S4 a, S2 a, S3 both, S6 0-1 yes, S7 `iap-sub` + `seat+usage` | `type: C`, `hybrid: true`, `surfaces: [ios, web]` | none; weekly table in two blocks |
| Wrong input | S4 b (T), mobile chosen in S6 without a rationale | `type: T`, `surfaces: [ios]` | two forbidden rows; ask S4 and S6 again |

The "2+ yes" threshold of S6 is a synthesis; calibrate it with the first real runs. A change to the K0 criteria file changes its hash and the criteria are derived again.
