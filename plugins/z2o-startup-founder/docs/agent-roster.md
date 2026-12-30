# Agent kadrosu

Bu tablo `agents/appb-*.md` frontmatter'ından ve `_meta/appb-*.json` `olgunluk` alanından üretilir; kaynak tasarım `docs/ARCHITECTURE.md` 5.3 (bu repoda, plugin'e taşınmaz). Elle düzenlenirse yapı testi (`tests/test_am_appbuilder.py`) sapmayı yakalar.

Kurallar:

- Salt-okuma sütunu araç listesinden türetilir: `Write`, `Edit`, `Bash` yoksa `evet`, varsa `hayır`.
- Web aracı (`WebSearch`, `WebFetch`) taşıyan agent `Read`, `Grep`, `Glob`, `Bash` taşımaz; `Bash` taşıyan agent web aracı taşımaz.
- Hiçbir agent `Skill`, `Agent`, `Workflow` aracı ya da belirteçli araç girdisi (`Bash(...)`) taşımaz; bu bağları ve plugin script'lerini ana oturum açar.
- Yalnız director'lar `model: opus`; lead ve specialist `sonnet`.
- Hiçbir agent `state.json`'a yazmaz, kapı sonucu ya da onay kaydı yazmaz, yan etkili işlem yapmaz.
- Kurulumda kapsamlı ad `z2o-startup-founder:<ad>`; `_meta` dosyalarında `"indeks": false`.
- Profil sütunu Ek E.3 izin profilleridir (O oku-yaz, A araştırma, V veri, K kod, Y yürütme). Y profilli işler ana oturumdadır (`main` slot'ları); agent'ı yoktur.

| Ad | Kademe | Model | Araçlar | Salt-okuma | Profil | Slot'lar | Olgunluk |
|---|---|---|---|---|---|---|---|
| `appb-product-director` | director | opus | Read, Grep, Glob, Write, Edit | hayır | O | `classification`, `intake_brief`, `audit_360`, `retention_mechanics`; F0-F4 `@phase_director`: `gate_package`, `stress_test`, `approval_package` | `dogrulanmis` |
| `appb-tech-director` | director | opus | Read, Grep, Glob, Write, Edit | hayır | O, K (salt-okuma) | `architecture`, `security_review`; F5 `@phase_director`: `gate_package`, `stress_test`, `approval_package` | `dogrulanmis` |
| `appb-research-lead` | lead | sonnet | WebSearch, WebFetch, Write | hayır | A | `web_research`, `competitive_research`, `name_check` | `dogrulanmis` |
| `appb-strategy-lead` | lead | sonnet | Read, Grep, Glob, Write, Edit | hayır | O | `product_discovery`, `positioning`, `pricing`, `unit_economics`, `gtm_launch_plan`, `experiment_design`, `referral_program`, `b2b_outbound`, `b2b_sales` | `dogrulanmis` |
| `appb-growth-lead` | lead | sonnet | Read, Grep, Glob, Write, Edit | hayır | O, V | `data_connection`, `data_profiling`, `data_report`, `product_analytics`, `kpi_report`, `metric_loop`, `aso_metadata`, `aso_audit`, `store_reviews`, `seo_geo`, `paid_ads`, `paid_media_audit`, `channel_analytics`, `lifecycle_messaging`, `push_orchestration`, `support_ops`, `community_creators`, `agent_distribution` | `dogrulanmis` |
| `appb-gate-reviewer` | specialist | sonnet | Read, Grep, Glob | evet | O (salt-okuma) | `independent_review`, `code_review`, `brand_voice_check` | `dogrulanmis` |
| `appb-growth-director` | director | opus | Read, Grep, Glob, Write, Edit | hayır | O | `report_writing`, `sunset_plan`; F6-F9 `@phase_director`: `gate_package`, `stress_test`, `approval_package` | `taslak` |
| `appb-brand-lead` | lead | sonnet | Read, Grep, Glob, Write, Edit | hayır | O | `brand_identity`, `brand_voice_card`, `rebrand`, `narrative_messaging`, `content_pipeline`, `social_content`, `humanize`, `localization`, `ad_creative`, `image_generation`, `video_production` | `taslak` |
| `appb-design-lead` | lead | sonnet | Read, Grep, Glob, Write, Edit | hayır | O | `requirements_spec`, `ux_design`, `design_system`, `design_variants`, `conversion_cro`, `usability_review` | `taslak` |
| `appb-build-lead` | lead | sonnet | Read, Grep, Glob, Write, Edit, Bash | hayır | K | `implementation_plan`, `implementation`, `verification`, `analytics_instrumentation`, `mobile_attribution`, `iap_billing`, `llm_integration`, `ci_cd`, `mobile_release`, `mobile_observability`, `mcp_build`, `mcp_eval`, `site_audit_fix` | `taslak` |
| `appb-compliance-specialist` | specialist | sonnet | Read, Grep, Glob, Write, Edit | hayır | O | `store_compliance`, `privacy_compliance`, `claims_check`, `legal_review`, `consumer_subscription_law` | `taslak` |

Sayım: 11 agent; 3 director (`opus`), 6 lead, 2 specialist; 6 `dogrulanmis`, 5 `taslak`.

`dogrulanmis` agent'lar F0, F1-A, F1-B ve F2'nin director'ını (`appb-product-director`) ve bu fazların birincil slot ajanlarını kapsar; `appb-tech-director` F1B.4 `security_review` nedeniyle `dogrulanmis`tır. `taslak` agent'lar kendi fazlarının kabul koşusuyla `dogrulanmis` olur.

Notlar:

- `appb-research-lead` dosya okuyamaz: yöntem ve şablon metni prompt'a metin olarak konur; yalnız yol verilirse `needs-input` döner. Çıktı dosyası zaten varsa içeriği yanıtında döner, ana oturum yazar.
- `appb-growth-lead` ve `appb-compliance-specialist` web aracı taşımaz. Profil A gerektiren adımda (ör. `aso_audit`, `seo_geo`, `store_reviews` F7.7a, `consumer_subscription_law`) `needs-web` döner; web kısmını `appb-research-lead` ya da ana oturum bağı yapar ve sonucu dosya olarak verir.
- `appb-build-lead` Bash taşır ve salt-okuma değildir; ağ erişimi yasağı prompt kuralına dayanır (kalan risk, ARCHITECTURE 9.1). Kullanıcı verisi yolu bu agent'a verilmez.
