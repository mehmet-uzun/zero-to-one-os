# Turkey guidance for financial models

Modelling notes for a company that employs, sells or is incorporated in Turkey. Every value carries an `as_of` date: the date of the rule it reflects. Rates, ceilings and incentives change by law, presidential decision or yearly update, often in January and July. **Confirm every value against the official source (Gelir İdaresi Başkanlığı, SGK, TÜBİTAK, KOSGEB, Resmî Gazete) before it reaches a model someone relies on.** This is modelling guidance, not legal, tax or accounting advice; a certified accountant (SMMM or YMM) or counsel signs off on the treatment.

File last reviewed: 2026-10-21. Each row keeps the date of the rule it describes (`as_of`) and, where it was checked on 2026-10-21, a source tag `[Sn]` that points to [Sources and verification](#sources-and-verification). A row marked "not verified (2026-10-21)" could not be confirmed against a source on that date; the value is kept, treat it as unconfirmed.

## Contents
- [How to model in TRY](#how-to-model-in-try)
- [Employment cost (SGK and related)](#employment-cost-sgk-and-related)
- [KDV (value added tax)](#kdv-value-added-tax)
- [Corporate income tax](#corporate-income-tax)
- [Withholding (stopaj)](#withholding-stopaj)
- [R&D and technology zone incentives](#rd-and-technology-zone-incentives)
- [TÜBİTAK and KOSGEB support](#tübitak-and-kosgeb-support)
- [Review checklist hooks](#review-checklist-hooks)
- [Sources and verification](#sources-and-verification)

## How to model in TRY

- Declare the model currency (`TRY` or `USD`) on the Assumptions tab. In a TRY model, state a monthly inflation path and a USD/TRY path with source and date; flat TRY prices and costs over several years in a high-inflation currency are a modelling error.
- Cost lines priced in foreign currency (cloud, imported parts, foreign salaries) carry their own currency and convert with the dated rate (`fx: {"USD_TRY": .., "as_of": .., "source": ..}`). Stress the rate by +15% in the downside case.
- Price increases: model when and by how much prices follow inflation; a lag between cost inflation and price updates is a real margin squeeze.
- Financial reporting may require inflation-adjusted statements (TMS 29 / TFRS for high-inflation periods) and the tax code has its own adjustment rules (VUK). Tax-side inflation adjustment is suspended for the 2025, 2026 and 2027 accounting periods, including advance-tax periods, even where the statutory conditions are met (VUK provisional art. 37, added by Law 7571, Resmî Gazete 2025-12-25; the President may extend it by up to three more periods). as_of 2026-01-01 [S7]. Financial-reporting (TMS 29) treatment is a separate question: confirm with the accountant; do not build either into a projection without that confirmation.
- Display: `₺12.345,67` for TRY, `$12,345.67` for USD; raw numbers in JSON with a `currency` field.

## Employment cost (SGK and related)

| Item | Value | as_of | Note |
|---|---|---|---|
| Employer pension (malullük, yaşlılık, ölüm) | 12% of gross | 2026-01-01 | Raised from 11% by Law 7566 (RG 2025-12-19); employee share unchanged [S1][S2] |
| Employer general health insurance (GSS) | 7.5% of gross | 2026-01-01 | [S1][S2] |
| Employer short-term insurance (kısa vadeli sigorta) | 2.25% of gross | 2026-01-01 | General rate; confirm for the risk class [S1][S2] |
| Employer unemployment insurance (işsizlik) | 2% of gross | 2026-01-01 | [S1] |
| Employer total before incentives | 23.75% of gross | 2026-01-01 | Was 22.75% in 2025 [S1][S2] |
| General employer incentive (5510 art. 81/ı, Hazine teşviki) | 2 points off the employer share for non-manufacturing workplaces; 5 points for manufacturing (NACE) | 2026-01-01 | Non-manufacturing was 4 points in 2025; cut to 2 by Law 7566. Net employer rate 21.75% non-manufacturing, 18.75% manufacturing; eligibility conditions apply [S1][S2] |
| Employee share | 15% of gross (9% pension, 5% health, 1% unemployment) | 2026-01-01 | Paid from gross, not an employer cost [S1][S2] |
| Premium ceiling (prim tavanı) | 9 x gross minimum wage (297,270.00 TRY a month in 2026) | 2026-01-01 | Raised from 7.5x by Law 7566 art. 24 (5510 art. 82) [S3] |
| Gross minimum wage | 33,030.00 TRY a month (net 28,075.50 TRY) | 2026-01-01 | Was 26,005.50 TRY gross in 2025; no mid-2026 increase found as of 2026-10-21 [S4] |
| Income tax on wages | Progressive brackets 15-40% on cumulative annual base (first bracket up to 190,000 TRY in 2026) | 2026-01-01 | Minimum-wage portion exempt from income and stamp tax [S5] |
| Stamp tax on wages | 0.759% of gross | 2026-01-01 | Minimum-wage portion exempt (250.70 TRY a month in 2026) [S5] |
| Severance (kıdem tazminatı) | 30 days of gross per full year of service, after one year, capped at the severance ceiling | 2026-07-01 | Ceiling 73,729.87 TRY for 2026-07-01 to 2026-12-31 (64,948.77 TRY for 2026-01-01 to 2026-06-30); updated every six months with the civil-servant coefficient. Some secondary sources print 73,729.84; check the Hazine ve Maliye circular [S6] |
| Notice (ihbar) | 2-8 weeks by tenure | 2025-01-01 | Cost only when notice is paid instead of worked. Not verified (2026-10-21) |
Modelling rules:

- Employer cost per role = gross x (1 + employer SGK rate after incentives, capped at the ceiling) + severance provision. A severance provision of gross / 12 per month for staff past the first year is a common approximation; confirm with the accountant.
- Hire on gross salary. If the offer is stated as net (common in Turkey), convert net to gross with the current brackets; the employer cost then follows from gross.
- Budget at least a yearly salary revision tied to inflation; in recent years revisions were often twice a year.
- Per-head benefits (meal card, transport, private health insurance) sit on top of SGK cost.
- Rough cross-check for a loaded cost: employer SGK (23.75% before incentives, 21.75% with the 2-point incentive) plus a gross / 12 severance provision (about 8.3%) adds about 30-32% to gross below the premium ceiling, before benefits (as_of 2026-01-01). Use the itemised rule above in the model; the rough figure is for sanity only.

## KDV (value added tax)

| Item | Value | as_of | Note |
|---|---|---|---|
| General rate | 20% | 2026-10-21 | Presidential decision 7346 (in force 2023-07-10); confirmed in the consolidated GİB decree text (latest amendment Decree 9126); no 2025-2026 change found. [GİB KDV oranları](https://cdn.gib.gov.tr/api/gibportal-file/file/getFileResources?objectKey=arsiv%2Fyardim-kaynaklar%2Fyararli-bilgiler%2Fkdv-oranlari.pdf) |
| Reduced rates | 10% (list II, e.g. B-24 cafe and restaurant service, takeaway included) and 1% (list I, e.g. basic food) | 2026-10-21 | Confirmed in the consolidated GİB decree text. [GİB KDV oranları](https://cdn.gib.gov.tr/api/gibportal-file/file/getFileResources?objectKey=arsiv%2Fyardim-kaynaklar%2Fyararli-bilgiler%2Fkdv-oranlari.pdf) |
| Return and payment (KDV-1) | Monthly, by the 28th of the following month | 2026-05-28 | GİB extends it when the day is a holiday (for example the April 2026 period, normally due 2026-06-01, was extended); KDV-2 withholding return by the 25th [S8] |

Modelling rules:

- B2C prices in Turkey are usually quoted including KDV; B2B prices excluding it. Revenue is the net price: gross / (1 + rate). Collected KDV is a liability, never revenue.
- Input KDV on costs and capex offsets output KDV. Excess input KDV carries forward (devreden KDV) and is generally not refunded in cash; it is a cash trough when early capex or imports are large against small sales. Model the carried-forward balance and when it is used up.
- Refunds exist for specific cases (for example exports and some reduced-rate sales); they arrive after an application and review, often months later. Model refund cash with a lag, never in the month of the sale.
- Some exemptions apply to software sold from technology development zones and to exports; confirm scope and expiry.

## Corporate income tax

| Item | Value | as_of | Note |
|---|---|---|---|
| General rate (kurumlar vergisi) | 25% | 2023-07-15 | Law 7456; financial sector at a higher rate; unchanged as of 2026-10-21 [S9] |
| Export income reduction | 5 points on export earnings (effective 20%) | 2023-07-15 | Law 7456 (KVK 32/7); conditions apply; Law 7582 does not list a change to it, but income taxed at the 12.5% manufacturing rate cannot also take this reduction (inference from [S10], teyit edilemedi 2026-10-21) [S9][S10] |
| Manufacturing income reduction | 1 point until 2026 periods; from 2027 periods a 12.5% rate on earnings solely from manufacturing (industrial registry certificate, actual production) and agricultural production | 2026-06-04 | Law 7582 (RG 2026-06-04), KVK General Communiqué 26 (RG 2026-07-04); the 12.5% rate cannot be combined with the export reduction on the same earnings [S10] |
| Domestic minimum corporate tax | 10% of the pre-deduction base | 2024-08-02 | Law 7524; applies from 2025 periods; exemptions exist; Law 7582 added some deductions from 2026 earnings [S9][S10] |
| Advance tax (geçici vergi) | Quarterly, four periods (fourth-quarter return restored) | 2025-01-01 | Law 7566 restored the fourth period from 2025 periods; the 2025 Q4 return was due 2026-02-17. Cash out during the year, not only at the annual return [S11] |
| Loss carryforward | 5 years, no indexation | 2025-01-01 | KVK art. 9. Not verified (2026-10-21) |

Modelling rules: tax cash goes out in four advance-tax quarters and with the annual return in spring; a profitable year therefore costs cash during the same year. Use loss carryforward explicitly in the tax schedule (see [three-statement.md](three-statement.md)).

## Withholding (stopaj)

| Payment | Rate | as_of | Note |
|---|---|---|---|
| Dividends to individuals and non-residents | 15% | 2024-12-22 | Presidential decision 9286 (RG 2024-12-22), up from 10%; treaty rates may be lower for non-residents [S12] |
| Freelance and professional fees (serbest meslek) | 20% | 2009-01-12 | GVK 94, decision 2009/14592; withheld by the payer and paid over monthly. Not verified (2026-10-21) against a current consolidated table; no later change found |
| Office rent paid to individuals | 20% | 2009-01-12 | GVK 94, decision 2009/14592. Not verified (2026-10-21) against a current consolidated table; no later change found |
| Wages | Income tax brackets | 2026-01-01 | See employment cost [S5] |

Modelling rules: withholding changes who pays the tax office and when, not usually the total cost. In cash flow the payer remits it the month after payment; in a fundraising waterfall, dividend withholding reduces what individual shareholders receive.

## R&D and technology zone incentives

Two regimes are common for software and deep-tech companies: technology development zones (teknokent, Law 4691) and R&D or design centres (Law 5746). Typical benefits, each with conditions, caps and expiry dates (confirm current scope):

- Income tax withholding incentive on qualifying R&D staff wages (rate by degree and field). Since 2025-08-01 the withholding incentive and the stamp tax exemption apply only up to 40 x the monthly gross minimum wage per person (Law 7555, RG 2025-07-24; GVK General Communiqué 331, RG 2025-09-04). as_of 2025-08-01 [S13]. Support staff limits (reported as 10% of R&D and design staff, 20% for small zone firms) teyit edilemedi (2026-10-21) in the cited source
- Half of the employer SGK share for qualifying staff paid by the state for a period. as_of 2025-01-01, not verified (2026-10-21).
- Stamp tax exemption on qualifying payrolls, with the same 40 x cap. as_of 2025-08-01 [S13]
- Corporate income tax exemption on qualifying software, design and R&D income earned in a technology zone until 2028-12-31 (4691 provisional art. 2); as_of 2026-02-10 [S14]. A venture capital investment obligation on part of the exempt income is reported in secondary sources; teyit edilemedi (2026-10-21), confirm with the zone management or an accountant

Modelling rules: put incentives on their own lines, never netted silently into salary. Each line names the regime, the qualifying headcount and its end date, and has a downside case without it.

## TÜBİTAK and KOSGEB support

Programme names, support rates and caps change with each call; read the current call document. Typical families:

- TÜBİTAK: individual entrepreneurship (1512 BiGG), SME R&D start-up (1507), industrial R&D (1501), and thematic calls (for example 1707, 1711). Both 1501 and 1507 accept only SME capital companies in the 2026 calls.
  - 1507: grant of at most 75% of eligible spending per period, project duration at most 18 months, project budget cap set by the TÜBİTAK board each year (1507 implementation rules art. 6-7, amended 2026-03-05). as_of 2026-07-13 [S15][S16]
  - 1501 (2026-2 call): 75% for the company's first 5 supported projects and 60% from the 6th, TÜBİTAK contribution at most 20 million TRY per project, duration up to 24 months. as_of 2026-07-13 [S17]
  - Payment: eligible spending already paid is reviewed per period report, then the grant rate is applied; an advance (transfer) payment exists only under the implementation rules' conditions. as_of 2026-03-05 [S16]
- KOSGEB: entrepreneurship support, R&D and innovation, and investment programmes, often a mix of grant and repayable support. Example: 2026 Girişimci Destek Programı İş Geliştirme support reported at up to 1,500,000 TRY at 80%, repayable. as_of 2026-04-21, from secondary sources only; not verified (2026-10-21) on kosgeb.gov.tr [S18]

Modelling rules:

- Most support reimburses eligible spending after a period report and review. Cash comes months after the spend: model the spend first, the inflow later, and the working capital gap in between. Use an advance payment only when the call document provides one.
- Do not book a grant before approval. In the base case, show approved grants only; applied-for grants go in an upside case.
- Repayable support is debt: inflow now, repayment schedule later. It is not revenue and not equity.
- Note conditions that bind the company: matching contribution, eligible cost lists, project duration, reporting, and any restriction on transferring results or ownership.

## Review checklist hooks

These checklist items in [model-review-checklist.md](model-review-checklist.md) apply when geography is `TR`:

| Item | What to look for |
|---|---|
| C21, C30 | Employer SGK, incentive points and severance provision itemised per role |
| C28 | Inflation and USD/TRY paths stated and stressed |
| C31 | Grants dated after the spend, approved only in base, repayable parts as debt |
| C32 | KDV inside prices removed from revenue; carried-forward KDV and refund lag in cash |

## Sources and verification

Checked on 2026-10-21. Official sources (Resmî Gazete, GİB, SGK, TÜBİTAK) were preferred; where a primary page could not be read, a Big Four or professional-body publication was used and is named as such. This section records sources, not advice: a certified accountant (SMMM or YMM) or counsel confirms the treatment.

| Tag | Source | Date of source |
|---|---|---|
| S1 | alomaliye.com, 2025-2026 SGK prim oranları ve teşvik karşılaştırma tablosu: https://www.alomaliye.com/2025/12/21/2025-2026-isveren-tesvik-ve-sgk-prim-oranlari-karsilastirma-tablosu/ | 2025-12-21 |
| S2 | KPMG Türkiye, SGK prim oranları (pratik bilgiler), citing Law 7566 (RG 2025-12-19): https://kpmgvergi.com/pratik-bilgiler/4/2 | 2026 |
| S3 | TÜRMOB note on Law 7566 art. 24 and the 2026 SGK floor and ceiling: https://www.turmob.org.tr/ekutuphane/Read/d327a355-e86e-4976-a345-dc19ad273a9a ; SGK 2026/2 circular text: https://www.alomaliye.com/2026/01/08/sgk-genelgesi-2026-2/ | 2025-12 / 2026-01-08 |
| S4 | KPMG Türkiye, 2026 yılı asgari ücreti açıklandı: https://kpmgvergi.com/yayinlar/mali-bultenler/sosyal-guvenlik/2026-yili-asgari-ucreti-aciklandi/3342 | 2025-12 |
| S5 | 2026 income tax tariff (RG 2025-12-31, no. 33124 mükerrer): https://www.alomaliye.com/2025/12/31/2026-yili-vergi-dilimleri/ ; 2026 payroll deductions: https://cottgroup.com/en/legislation/item/2026-yili-icin-bordrodaki-yasal-kesintiler | 2025-12-31 |
| S6 | 2026 second-half severance ceiling: https://www.alomaliye.com/2026/07/06/2026-kidem-tazminati-tavani-2-donem-guncel-tutar-ve-merak-edilenler/ ; https://www.hukukihaber.net/2026-ikinci-yari-kidem-tazminati-tavani-ne-kadar-oldu | 2026-07-06 |
| S7 | KPMG Türkiye, enflasyon düzeltmesi 2025-2027 uygulanmayacak (Law 7571, RG 2025-12-25): https://kpmgvergi.com/yayinlar/mali-bultenler/vergi/enflasyon-duzeltmesinin-sartlari-olussa-dahi-2025-2026-ve-2027-yillarinda-uygulanmayacagina-iliskin-yasal-duzenleme-resmi-gazete-de-yayimlandi/3343 ; PwC Türkiye bulletin 2025/40: https://www.pwc.com.tr/tr/hizmetlerimiz/vergi/bultenler/2025/enflasyon-duzeltmesi-uygulamasini-erteleyen-7571-sayili-kanun.html | 2025-12-25 |
| S8 | GİB VUK circular 199 extension as reported: https://www.alomaliye.com/2026/05/20/muhtasar-kdv-konaklama-ve-damga-vergisi-beyannamelerinde-sure-uzatimi/ ; İSMMMO request 2026-05-07: https://www.ismmmo.org.tr/dosya/6090/Kurumsal-Dosya/07052026-2026-yili-donemi-bazi-beyan-ve-bildirim-surelerinin-uzatilmasi-talebi.pdf | 2026-05 |
| S9 | PwC Türkiye, 7456 sayılı Kanunun vergi düzenlemeleri: https://www.pwc.com.tr/tr/Hizmetlerimiz/vergi/vergi-bultenleri/7456-sayili-kanunun-vergi-duzenlemeleri.pdf ; PwC Türkiye, 2025 kurumlar vergisi beyannamesi: https://www.pwc.com.tr/tr/Hizmetlerimiz/vergi/vergi-bultenleri/2026/2025-yili-kurumlar-vergisi-beyannamesinin-duzenlenmesinde-dikkat-edilecek-konular.pdf | 2023-07 / 2026 |
| S10 | KPMG Türkiye, 7582 sayılı Kanun (RG 2026-06-04): https://kpmgvergi.com/yayinlar/mali-bultenler/vergi/7582-sayili-bazi-kanunlarda-degisiklik-yapilmasina-dair-kanun-resmi-gazete-de-yayimlandi/4497 ; PKF summary: https://pkf.com.tr/7582-sayili-bazi-kanunlarda-degisiklik-yapilmasina-dair-kanun-4-haziran-2026 | 2026-06-04 |
| S11 | İSMMMO, 2025 dördüncü geçici vergi (Law 7566, GVK mükerrer 120): https://www.ismmmo.org.tr/dosya/5951/Uye-Dosya/16022026-2025-yili-dorduncu-gecici-vergi-sure-uzatim-talebi.pdf | 2026-02-16 |
| S12 | KPMG Türkiye, 9286 sayılı Cumhurbaşkanı Kararı ile kâr payı stopajı %15: https://kpmgvergi.com/yayinlar/mali-bultenler/vergi/9286-sayili-cumhurbaskani-karari-ile-kar-payi-stopaj-orani-15-e-cikarildi/2893 | 2024-12-22 |
| S13 | KPMG Türkiye, GVK General Communiqué 331 (4691 and 6550 withholding and stamp tax): https://kpmgvergi.com/yayinlar/mali-bultenler/vergi/4691-sayili-kanun-ile-6550-sayili-kanun-kapsaminda-gelir-vergisi-stopaj-tesviki-ve-damga-vergisi-istisnasi-ile-ilgili-aciklamalarin-yer-aldigi-331-seri-no-lu-gelir-vergisi-genel-tebligi-yayimlandi/3200 | 2025-09-04 |
| S14 | Teknokent income exemption until 2028-12-31: https://www.alomaliye.com/2026/02/10/teknokent-kazanclari-ve-vergi-istisnasi-nitelikli-harcamalarin-hesaplanmasi/ ; PwC circular: https://www.pwc.com.tr/tr/ar-ge/mevzuat/teknoloji-gelistirme-bolgeleri-kurumlar-vergisi-sirkuleri.pdf | 2026-02-10 |
| S15 | TÜBİTAK 1507 2026-2 call text: https://tubitak.gov.tr/sites/default/files/2026-07/1507_KOBI_Ar-Ge_Baslangic_Destek_Programlari_2026-2_Proje_Cagri_Metni_13.07.2026_v2.pdf | 2026-07-13 |
| S16 | TÜBİTAK 1507 implementation rules (Başkanlık Oluru 908456): https://tubitak.gov.tr/sites/default/files/2026-03/1507_Uygulama_Esaslari_77YK_yetki_5.3.2026_tarih_ve_908456_sayili_Baskanlik_Oluru_islenmis_hali.pdf | 2026-03-05 |
| S17 | TÜBİTAK 1501 2026-2 call text: https://tubitak.gov.tr/sites/default/files/2026-07/1501_Sanayi_Ar-Ge_Destek_Programi_2026-2_Proje_Cagri_Metni_13.07.2026_v2.pdf | 2026-07-13 |
| S18 | KOSGEB 2026 İş Geliştirme call as reported (secondary): https://www.alomaliye.com/2026/04/21/girisimci-destek-programi-is-gelistirme-cagrisi-2026-yili-2-donem-basvurulari-basladi/ | 2026-04-21 |
