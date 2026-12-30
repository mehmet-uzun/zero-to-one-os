# Launch-day ops

A plan that adds up on paper can still fail on the first morning: the supplier ships late, nobody is on the rota for the rush, the payment terminal is not registered. This profile checks that day one, week one and month one can actually be run, and that what running it costs is written back into the unit-economics inputs. It works for any business type: walk-in service, online goods, made-to-order products, B2B services, software with a support desk.

In the founder chain it runs in stage `go`, next to the evidence-led launch campaign. Inputs live in `founder/<slug>/`; the output is `founder/<slug>/ops.md` plus an updated unit-economics input file when real costs differ.

## Inputs

| File | What is read |
|---|---|
| `idea.md` | business type, unit, market country, city if known |
| `offer.md` (if present) | what the customer gets, delivery promise, guarantees |
| `numbers.json` | `inputs.variable`, `inputs.fixed_monthly`, `inputs.startup`, `inputs.capacity_per_day`, `inputs.plan_per_day`, `inputs.ramp_per_day`, `currency`, `tax`, `fx` |

If `numbers.json` is missing, write the ops plan anyway and list every cost found as a new input line; the unit-economics step builds the numbers later.

## Step 1: the daily cycle

Write the day as numbered steps from first to last task, and mark each step the customer sees (`[C]`). Typical shapes:

| Business shape | Daily cycle |
|---|---|
| Walk-in service (shop, cafe, studio) | deliveries in, prep, open, serve `[C]`, clean, cash up, reorder |
| Online goods | orders in `[C]`, pick, pack, ship `[C]`, returns `[C]`, support `[C]` |
| Made to order | order and spec `[C]`, materials check, build, quality check, deliver `[C]`, invoice |
| B2B service | intake `[C]`, scheduling, delivery `[C]`, report `[C]`, invoice, follow-up |
| Software with a support desk | monitoring, support queue `[C]`, releases, billing, incident on-call |

For each step note the owner and the time it takes. A step with a queue (support tickets, orders waiting to ship) goes into the flow and capacity chain of this method: map it, find the constraint and size the people with the scripts in Steps 2 to 9 of the main method.

## Step 2: suppliers

One row per variable-cost input and per piece of equipment or stock in `startup`.

| Input | Supplier options (2 or 3) | Unit price or "quote needed" | Currency | Minimum order | Lead time (days) | Payment terms | Source link | Matches numbers.json? |
|---|---|---|---|---|---|---|---|---|

- Only real, contactable suppliers with a link to their public price list or quote page. Never invent a supplier name or a price; when only a quote will tell, write "quote needed" and add it to the open questions.
- Minimum order times unit price is cash tied up before the first sale: it belongs in `startup` (opening stock), not only in `variable`.
- Lead time sets the reorder point: reorder when stock covers less than lead time plus a safety margin of days.
- Imported inputs and equipment: the cost line is the landed cost (price, freight, insurance, customs duty, any special consumption tax, non-recoverable charges). Hand the calculation to the customs and landed-cost method (`anthropic-skills:gumruk-maliyet` when installed; HS classification, origin and import controls such as TAREKS through the library's trade-compliance method) and enter the result per unit with its own `currency` and `source: "quote"`. Import KDV is usually recoverable and stays out of the cost.

## Step 3: people

- A weekly rota for the planned volume (`plan_per_day`) and a second one for the slow first month (`ramp_per_day[0]`). Roles, hours per role, who covers absence.
- Wage assumption with its source: the user's figure, or the official local minimum wage and a public pay survey, linked and dated.
- Employer costs on top of wages differ by country (TR: SGK employer share and unemployment insurance; US: payroll taxes and workers' compensation; EU and UK: employer social contributions). Give the assumption used, mark it `estimate` and flag it for the accountant.
- Queue-bound roles (support, fulfilment) are sized with `scripts/capacity_modeler.py` at the 80% row, not by feel.

## Step 4: routines (SOPs)

Short numbered routines, one page each, that a person could follow on their first day: opening, the core service or fulfilment, handling a complaint or refund, closing, the weekly reorder. For a full 5W2H SOP use the runbook and postmortem method's SOP template. Each routine names its owner and the one check that proves it was done (till count, shipped list, ticket closed).

## Step 5: tools

The smallest stack that runs the business: payments, point of sale or storefront, scheduling, bookkeeping and e-invoicing, inventory. Per tool: the product, its published monthly price with the date read, the currency, and why it is needed. A tool with no published price is "quote needed". Subscriptions go to `fixed_monthly`; per-transaction fees go to `variable` as a share of the price.

## Step 6: licences, permits and insurance

A checklist of what businesses of this type usually need in the market country and city, each with the official page to confirm it. Rules differ by place and change; this is a checklist to confirm with the authority or a professional, not legal advice. Every row carries a status (`to confirm`, `applied`, `granted`) and the fee and lead time once known; fees go to `startup`, renewals to `fixed_monthly` (annual fee / 12).

**TR items (each: "yetkili kurumla teyit edilmeli").** Confirm each one with the named authority, an accountant (mali müşavir) or a lawyer before relying on it. The rule column was checked against the official text on the `as_of` date; thresholds change by communiqué or Board decision, so re-read the linked page before the opening date.

| Item | Usually confirmed with | Applies when | Rule checked (as_of, source) |
|---|---|---|---|
| Tax registration and start of business (işe başlama) | tax office (vergi dairesi), via an accountant | every business | Start-of-business notice (VUK art. 153, 168): natural persons file within 10 days of starting, themselves or through a lawyer or a licensed accountant; for a company being founded, the trade registry office sends it to the tax office within 10 days, which counts as the company's notice. Other changes and closing: within one month. Tax plate (vergi levhası) is printed from the GİB internet tax office after registration. as_of 2026-10-21, [VUK 213, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=213&MevzuatTur=1&MevzuatTertip=4), [GİB](https://www.gib.gov.tr) |
| Trade registry (ticaret sicili) and chamber membership | trade registry office, chamber of commerce or industry; MERSİS (Ministry of Trade) | companies and most traders | A company's registry filing also counts as its SGK workplace notice (5510 art. 11). as_of 2026-10-21, [5510, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=5510&MevzuatTur=1&MevzuatTertip=5) |
| Workplace opening and operating licence (işyeri açma ve çalışma ruhsatı) | the authorised body (yetkili idare, art. 4(a)): municipality (belediye) inside municipal and adjacent limits, metropolitan municipality for its own powers, provincial special administration outside them, the OSB legal entity inside an organised industrial zone, the Ministry of Industry and Technology inside an industrial zone (endüstri bölgesi), and in a technology development zone the zone's managing company, or the Ministry's provincial directorate for R&D and design firms there | any physical premises | Regulation 2005/9207 under Law 3572. Sanitary premises (sıhhi müessese, every business that is not gayrisıhhi) apply with a declaration form and get the licence the same day; the authority inspects within one month. Insanitary premises (gayrisıhhi): class 1 needs site selection and a review by the inspection board (inceleme kurulu) before the licence; classes 2 and 3 apply with the Örnek 2 form and get the licence within 5 days, then the authority inspects within one month (art. 23). Exception: class 2 premises working with flammable, explosive or hazardous goods, oxygen and LPG filling and storage, fuel, LPG, LNG and CNG stations and waste processing need an authority review before the permit (art. 23, last paragraph). as_of 2026-10-21, [Yönetmelik, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=20059207&MevzuatTur=21&MevzuatTertip=5) |
| Workplace opening fee (işyeri açma izni harcı) | municipality | opening premises inside municipal limits | Municipal fee under Law 2464; the amount is set by the municipality, so "quote needed". as_of 2026-10-21, [2464, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=2464&MevzuatTur=1&MevzuatTertip=5) |
| Fire safety compliance report (itfaiye raporu) | municipal fire department (itfaiye) | public rest and entertainment venues; premises that make, sell or store explosive, flammable or combustible goods; premises with more than 30 workers; shared arcades (iş hanı, çarşı) without direct street access. Other premises must still have fire precautions in place | Licence regulation 2005/9207, general conditions. as_of 2026-10-21, [Yönetmelik, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=20059207&MevzuatTur=21&MevzuatTertip=5) |
| Food business registration or approval | provincial directorate of agriculture and forestry (İl Tarım ve Orman Müdürlüğü; district directorate when delegated) | food or drink preparation, storage or sale | Law 5996 and the registration and approval regulation: most food businesses are "kayıt" (registration certificate); businesses listed in Annex 1 (mainly animal-origin processing) need conditional approval, then approval, before operating. Registration and approval are valid only with a workplace licence. as_of 2026-10-21, [Yönetmelik, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=15594&MevzuatTur=7&MevzuatTertip=5), [Tarım ve Orman Bakanlığı](https://www.tarimorman.gov.tr/Konular/Gida-Ve-Yem-Hizmetleri/Gida-Hizmetleri/Kayit-Onay) |
| Social security workplace registration (SGK işyeri tescili) | SGK | the first employee | Workplace notice (işyeri bildirgesi) at the latest on the day the first insured person starts; each employee is notified before the start date (işe giriş bildirgesi). as_of 2026-10-21, [5510 art. 8 and 11, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=5510&MevzuatTur=1&MevzuatTertip=5) |
| Cash register (ÖKC, new-generation YN ÖKC) | Revenue Administration (GİB) and the accountant | retail sales to the public covered by Law 3100 | Law 3100. A new business in scope starts using a YN ÖKC within 30 days of starting business (60 days in priority development regions) (VUK General Communiqué 426 as amended by 466; check the current consolidated rule on the GİB YN ÖKC page, later communiqués changed parts of it). After activation, an EFT-POS or linked YN ÖKC needs a merchant agreement with at least one bank or payment provider within 30 days so cards are accepted (VUK General Communiqué 557). as_of 2026-10-21, [GİB YN ÖKC mevzuat](https://ynokc.gib.gov.tr/Home/Mevzuat) |
| e-Invoice (e-Fatura) | GİB and the accountant | gross sales of 3 million TL or more in 2022 or a later year; 500 thousand TL or more for sellers on their own or intermediary e-commerce sites (and real estate, motor vehicle traders) | VUK General Communiqué 509, IV.1.4, as amended by 535; switch by the start of the seventh month after the year the threshold is met (usually 1 July). as_of 2026-10-21, [509 consolidated text, GİB 2026](https://cdn.gib.gov.tr/api/gibportal-file/file/getFile?objectKey=MEVZUAT_TEBLIGLER%2FUNIVERSAL%2F2026%2FMEVZUAT_TEBLIGLER_2026_VukTeb509_Guncel.pdf) |
| e-Archive invoice for businesses outside e-Fatura and e-Arşiv | GİB portal, the accountant | every invoice issued by a taxpayer not registered in e-Arşiv | 509 IV.2.4.3 as amended by 589 (RG 31/12/2025, 33124 5th repeat): from 1/1/2026 every invoice, whatever the amount, goes through the GİB e-Belge portal; simple-method (basit usul) and işletme hesabı taxpayers keep the 3,000 TL (tax included) paper limit until 31/12/2026 and move fully on 1/1/2027. as_of 2026-10-21, [Resmî Gazete](https://www.resmigazete.gov.tr/eskiler/2025/12/20251231M5-32.pdf), [TÜRMOB bulletin 02.01.2026](https://www.turmob.org.tr/ekutuphane/Read/9208c1d3-f311-468d-9dd7-0d50a202bd6c) |
| Signage tax and permit (ilan ve reklam vergisi, tabela izni) | municipality | exterior signs | Law 2464 art. 14: an unlit sign showing the owner and the business, up to 1/2 m2, is exempt; the part above 1/2 m2 is taxed. The sign permit itself follows the municipality's rules. as_of 2026-10-21, [2464, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=2464&MevzuatTur=1&MevzuatTertip=5) |
| Personal data controller duties, registry (VERBİS) where thresholds apply | KVKK guidance, a privacy professional | customer or employee data | Exempt from VERBİS: controllers with fewer than 50 employees and an annual balance sheet total under 100 million TL whose main activity is not special-category data (Board decision 2018/87 as amended by 2023/1154). Controllers whose main activity is special-category data: exempt with fewer than 10 employees and under 10 million TL (decision 2025/1572 of 04/09/2025, RG 1/10/2025, 33034). Application rule announced by KVKK on 12/01/2026: controllers keeping balance-sheet books must meet both criteria together; controllers not on balance-sheet books use the employee count only (the decision number 2025/2393 of 25/12/2025 comes from secondary summaries, teyit edilemedi 2026-10-21). Duties to inform, secure and answer requests apply regardless. as_of 2026-10-21, [KVKK announcement 01/10/2025](https://www.kvkk.gov.tr/Icerik/8388/KAMUOYU-DUYURUSU), [KVKK announcement 12/01/2026](https://www.kvkk.gov.tr/Icerik/8577/kisisel-verileri-koruma-kurulunun-04-09-2025-tarihli-ve-2025-1572-sayili-kararinin-uygulama-esaslarina-iliskin-kamuoyu-duyurusu), [KVKK registry exemptions](https://www.kvkk.gov.tr/Icerik/2044/Veri-Sorumlulugu-Siciline-Kayit-Istisnalari) |
| E-commerce registration (ETBİS) and distance-sales information duties | Ministry of Trade guidance | online sales | ETBİS registration applies to sellers on their own e-commerce site, intermediary platforms, and Turkish sellers selling through a foreign platform. as_of 2026-10-21, [Ticaret Bakanlığı ETBİS](https://ticaret.gov.tr/ic-ticaret/elektronik-ticaret/elektronik-ticaret-bilgi-sistemi-etbis), [ETBİS Kayıt](https://etbis.ticaret.gov.tr/tr/Anasayfa/ETicaretAkademisi/etbis-kay%C4%B1t) |
| Product conformity (CE, TSE or sector rules) and import controls | the sector authority; customs method for TAREKS | physical products, imports | not checked in this pass; route to the trade-compliance method |
| Insurance (workplace, liability, stock, earthquake and fire cover) | an insurance broker | premises, stock, staff | compulsory earthquake cover (DASK) applies to residential buildings; business cover is a broker quote, not checked here |

**US, EU and UK items (generic).** Business registration and tax ID (US: the federal EIN is free from the IRS, [irs.gov](https://www.irs.gov/businesses/small-businesses-self-employed/get-an-employer-identification-number), as_of 2026-10-21; a state tax ID is separate and varies by state, [SBA](https://www.sba.gov/business-guide/launch-your-business/get-federal-state-tax-id-numbers), as_of 2026-10-21); sales tax permit (US, by state, from the state revenue department) or VAT registration (EU, UK, above thresholds or for distance sales); local business licence; health or food permit; signage or zoning approval; employer registration and payroll accounts; privacy duties (GDPR in the EU and UK); product safety marking; liability and property insurance. Link the official state, national or city page for each.

## Step 7: risk register

The ten things most likely to go wrong in the first 90 days. Likelihood and impact are 1 (low) to 3 (high); score = likelihood x impact; act first on 6 and 9.

| # | Risk | Likelihood | Impact | Score | Early signal | Plan | Owner |
|---|---|---|---|---|---|---|---|

Cover at least: a key supplier runs out or is late, a key person is sick, payments or the till fail, a bad public review, a slow month (volume at `ramp_per_day[0]` or lower for longer), a permit delay that moves the opening date, a currency move on imported inputs (when costs are mixed currency), stock spoilage or loss, a quality failure, cash running short before payback. A risk with a cost (backup supplier premium, spare terminal) becomes a cost line in the feedback table below.

## Feedback to numbers.json

Ops findings change the unit-economics inputs, not the output. Edit the input file the numbers were built from (a copy is in `numbers.json` `inputs`), then rerun the unit-economics script. Never hand-edit computed fields in `numbers.json`.

| Ops finding | Input field | How to write it |
|---|---|---|
| Supplier unit price differs | `variable[]` line | new `cost`, `source: "quote"`, own `currency` if not the sale currency |
| Card, platform or marketplace fee | `variable[]` line | fee per unit at the planned price, `source: "quote"` or `"comparable"` |
| Packaging, shipping per order | `variable[]` line | per unit sold; split by SKU when the method uses `skus` |
| Imported input or equipment | `variable[]` or `startup[]` line | landed cost from the customs method, `currency: "USD"` when quoted in USD, and an `fx` block with `as_of` and `source` |
| Rota and employer costs | `fixed_monthly[]` line | monthly total per role, `source: "estimate"` until the accountant confirms |
| Tool subscriptions | `fixed_monthly[]` line | published monthly price, `source: "quote"` |
| Permit and registration fees | `startup[]` line; renewals in `fixed_monthly[]` | one-off fee; annual renewal / 12 |
| Insurance | `fixed_monthly[]` line | annual premium / 12 |
| Minimum order, opening stock | `startup[]` line | minimum order x unit price |
| Risk mitigation with a cost | `startup[]` or `fixed_monthly[]` line | spare equipment one-off; backup supplier premium monthly |
| Rota or equipment caps daily output | `capacity_per_day` | units per day the rota and equipment can serve, from Step 1 times |
| Permit lead time moves the opening | `ramp_per_day` | shift or lower the early months; say why in `ops.md` |
| Closed days | `days_per_month` | operating days per month |

Rules:

- Costs are entered net of recoverable KDV or VAT; a line quoted tax-inclusive carries `cost_includes_tax: true`. Under US sales tax nothing is recoverable.
- Every line keeps a `source` (`measured`, `quote`, `comparable`, `estimate`). Supplier, minimum order, lead time and payment terms may ride along on the same line; the script ignores extra keys. `assets/ops-costs.template.json` has the line shape.
- Mixed currencies need an `fx` block (`USD_TRY`, `as_of`, `source`); without it the script refuses.
- Record every change in an `ops.md` "Cost changes" table: field, label, old value, new value, currency, source. Then rerun:
  `python3 <launch-unit-economics>/scripts/unit_economics.py <input file>.json --out-dir founder/<slug> --force` (move the old `numbers.json` and `numbers.md` to `founder/<slug>/_versions/<GGAAYY>-<n>/` first), and rerun the plan compiler so the verdict uses the new numbers.
- Quote the before and after `year1_after_startup`, `cash_needed` and `payback_months` from the two script runs; do not compute them in prose.

## ops.md structure

1. Daily cycle (Step 1), customer-visible steps marked.
2. Suppliers table and reorder points.
3. Rota for planned volume and for month one, wage and employer-cost assumptions.
4. Routines (one page each).
5. Tool stack with prices and dates.
6. Licences, permits and insurance checklist with status, each row "to confirm with the authority".
7. Risk register.
8. Cost changes table and the rerun results (before and after).
9. Open questions: every "quote needed", every permit to confirm, every estimate the accountant must check.

## Honesty rules

- No invented suppliers, prices, wages or permit fees. Unknown is "quote needed" or "to confirm", listed in open questions.
- Permit and tax rows are a checklist to confirm, never a statement of what the law requires.
- Simulated buyer-panel results are not demand evidence; plan the rota on `plan_per_day` and `ramp_per_day`, not on a panel buy rate.

## Kaynaklar ve teyit (2026-10-21)

Checked on 2026-10-21 against official or primary text. Not legal or tax advice: confirm with the authority, a mali müşavir or a lawyer.

| Claim | Source | Source date |
|---|---|---|
| Licence regime, authorised body (art. 4(a)), same-day licence for sıhhi premises, 5-day licence and one-month inspection for gayrisıhhi classes 2 and 3 and the prior-review exception (art. 23), class 1 inspection board, itfaiye report cases | [İşyeri Açma ve Çalışma Ruhsatlarına İlişkin Yönetmelik (2005/9207), mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=20059207&MevzuatTur=21&MevzuatTertip=5) | consolidated text, latest amendment 10/1/2026 |
| Food registration and approval, İl Tarım ve Orman Müdürlüğü, licence prerequisite | [Gıda İşletmelerinin Kayıt ve Onay İşlemlerine Dair Yönetmelik, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=15594&MevzuatTur=7&MevzuatTertip=5); [Tarım ve Orman Bakanlığı](https://www.tarimorman.gov.tr/Konular/Gida-Ve-Yem-Hizmetleri/Gida-Hizmetleri/Kayit-Onay) | read 2026-10-21 |
| SGK workplace and employee notices | [5510, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=5510&MevzuatTur=1&MevzuatTertip=5) | read 2026-10-21 |
| e-Fatura thresholds 3 million TL and 500 thousand TL | [509 consolidated, GİB](https://cdn.gib.gov.tr/api/gibportal-file/file/getFile?objectKey=MEVZUAT_TEBLIGLER%2FUNIVERSAL%2F2026%2FMEVZUAT_TEBLIGLER_2026_VukTeb509_Guncel.pdf) | 2026 consolidated |
| e-Arşiv for non-registered taxpayers, 589 | [Resmî Gazete 33124 (5th repeat)](https://www.resmigazete.gov.tr/eskiler/2025/12/20251231M5-32.pdf); [TÜRMOB](https://www.turmob.org.tr/ekutuphane/Read/9208c1d3-f311-468d-9dd7-0d50a202bd6c) | 31/12/2025; 02/01/2026 |
| ÖKC, Law 3100, YN ÖKC 30 days from start of business (426/466; confirm current text), POS agreement 30 days after activation (557) | [GİB YN ÖKC](https://ynokc.gib.gov.tr/Home/Mevzuat) | read 2026-10-21 |
| Signage tax exemption 1/2 m2 | [2464 art. 14, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=2464&MevzuatTur=1&MevzuatTertip=5) | read 2026-10-21 |
| VERBİS exemptions 50 employees / 100 million TL (2018/87 as amended by 2023/1154) and 10 / 10 million TL (2025/1572); cumulative test for balance-sheet book-keepers | [KVKK announcement](https://www.kvkk.gov.tr/Icerik/8388/KAMUOYU-DUYURUSU); [KVKK announcement](https://www.kvkk.gov.tr/Icerik/8577/kisisel-verileri-koruma-kurulunun-04-09-2025-tarihli-ve-2025-1572-sayili-kararinin-uygulama-esaslarina-iliskin-kamuoyu-duyurusu); [Resmî Gazete 33034](https://www.resmigazete.gov.tr/eskiler/2025/10/20251001.htm) | 01/10/2025; 12/01/2026 |
| ETBİS | [Ticaret Bakanlığı](https://ticaret.gov.tr/ic-ticaret/elektronik-ticaret/elektronik-ticaret-bilgi-sistemi-etbis) | read 2026-10-21 |
| US EIN free, state tax ID separate | [IRS](https://www.irs.gov/businesses/small-businesses-self-employed/get-an-employer-identification-number); [SBA](https://www.sba.gov/business-guide/launch-your-business/get-federal-state-tax-id-numbers) | read 2026-10-21 |
| Start-of-business notice 10 days, other notices one month | [VUK 213 art. 153 and 168, mevzuat.gov.tr](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=213&MevzuatTur=1&MevzuatTertip=4) | read 2026-10-21 |
| Product conformity, TAREKS, insurance | teyit edilemedi (2026-10-21): not checked in this pass | |
