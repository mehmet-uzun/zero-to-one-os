## 21. Entegrasyon ve slot'lar

Her katalog adımı bir slot'a bağlanır; slot, "bu işi hangi yöntem yapar" sorusunu çalışma anında çözen adlandırılmış bir yetenek arayüzüdür. Bu bölüm o bağlantının insan okunur haritasıdır. Bağlayıcı kaynaklar `.appbuilder/tool-map.yaml` (slot tanımları, varsayılan bağlar, fallback) ve `.appbuilder/workflow-catalog.yaml`'dır (adımın `slot` ve `destek_slotlar` alanları). Repodaki tool-map yalnız evrensel bağları taşır: z2o-os kayıtlı skill, agent ve workflow'ları, z2o-os kütüphane yöntemleri, bu plugin'in faz yöntemleri ve script'leri. Kullanıcının kendi kurduğu skill, workflow, slash komutu ve MCP'ler repo dışı overlay'de bağlanır (21.1).

### 21.1 Faz adımı → slot haritası

**Çözümleme kuralları:**

| Kural | Uygulama |
|---|---|
| Sıra | `python3 "{plugin_root}/scripts/toolmap.py" resolve <slot> --json`: (1) overlay (`appbuilder.tool_map_overlay`, slot başına `replace`, `prepend` ya da `append`, varsayılan `prepend`), (2) profil bağları (`writing.humanizer`, `publishing.scheduler`, `brands[].voice`), (3) `tool-map.yaml` varsayılanı, (4) fallback talimatı. Ana oturum ilk erişilebilir adayı kullanır |
| Erişim | Ana oturum kendi skill, agent ve MCP listesine bakarak `skill`, `agent` ve `workflow` adaylarını eler; `library` adayının yolu z2o-os kökünden çözülür, dosya yoksa aday `erisim: missing` ile düşer |
| Fallback görünür | Fallback kullanıldığında progress.md'ye `fallback: <slot>` satırı yazılır ve kullanıcıya tek satır bildirilir; sessiz fallback metriği 0 kalır (Bölüm 4.7) |
| Yürütücü | `skill`, `agent`, `workflow` ve `script` bağlarını ana oturum açar ve sonucu `<F>/_slot/<adım>-<slot>.md` olarak yazar; `library` ve `phase` bağlarını adımın ajanı yolla okur. Lead ve reviewer agent'larında Skill, Agent ve Workflow aracı yoktur |
| z2o-os kapalı | Fallback çalışır; giriş skill'i "z2o-os açık değil, yöntem kalitesi düşer" uyarısını bir kez verir |
| Ortam | Cowork hedef ortam değildir; `--env cowork` ile `workflow` adayları `erisim: elendi` olur ve uyarı verilir |
| Olgunluk | `taslak` fazların slot'ları da çözülür ve yürür; olgunluk yalnız uyarı ve progress satırı üretir, fallback sayılmaz. `dogrulanmis` fazın adımı `phase:` bağıyla `taslak` bir yönteme gidiyorsa progress.md'ye `taslak yöntem: <ad>` satırı yazılır |
| Kişisel bağlar | Overlay JSON'dur (`{master_local_dir}/appbuilder/tool-map.local.json`), herhangi bir tür ve ad taşıyabilir; `toolmap.py check` ayrıştırılamayan dosyayı, bilinmeyen slot'u ve bilinmeyen `tur`'u exit 1 ile reddeder; `resolve` okunamayan overlay'i sessizce atlamaz, progress.md'ye "overlay okunamadı" düşer |
| Slot ekleme | Yeni slot önce `tool-map.yaml`'a (amaç, profil, ajan, varsayılan, fallback), sonra katalog adımına girer; `catalog.py validate` C06 ve `toolmap.py check` geçmeden birleştirilmez |

Overlay örneği (repo dışı; adlar temsili):

```json
{"slots": {
  "content_pipeline": {"mod": "replace", "baglar": [{"tur": "workflow", "ad": "<kişisel içerik hattı workflow'u>"}]},
  "brand_voice_check": {"mod": "prepend", "baglar": [{"tur": "agent", "ad": "<kişisel marka denetçisi>"}]},
  "aso_audit": {"mod": "prepend", "baglar": [{"tur": "workflow", "ad": "<kişisel aylık ASO raporu>"}]}
}}
```

Bağlama türleri: `skill` (z2o-os kayıtlı skill), `agent`, `workflow` (z2o-os workflow), `library` (z2o-os kütüphane yöntemi `<küme>/<ad>`), `phase` (bu plugin'in yöntemi), `script` (bu plugin'in script'i), `profile` (profil anahtarının gösterdiği yöntem). Şablonlar yetenek değildir; adımın `sablon` alanında durur.

**Slot listesi** (`tool-map.yaml`'dan ve katalogdan üretildi; birincil ve destek adımlar katalogdaki `slot` ve `destek_slotlar` alanlarından türetilir; adım başına iş, kademe ve profil Ek E.4'tedir):

| Slot | Amaç | Birincil adımlar | Destek adımlar | Profil | Ajan | Varsayılan bağ | Not |
|---|---|---|---|---|---|---|---|
| `scope_exit` | Exit check before any data is read: isolated scopes, excluded scopes, mobile game redirect. | F0.1 |  | O | main | `script:state.py exit-check` | plugin içi, fallback yok |
| `classification` | Classify the app: branch (C, B, T), payer, surface; the director proposes, the user chooses. | F0.5 |  | O | appb-product-director | `phase:f0-intake` | plugin içi, fallback yok |
| `target_proof` | G0 target proof for Mode B: read-only store lookup and repository check before any write. | F0.4 |  | A | main | `script:state.py target-proof` | kapı G0; plugin içi, fallback yok |
| `consistency_check` | Classification consistency check (TK-Y forbidden and TK-U warning rows). | F0.6 |  | O | main | `script:tk_check.py` | plugin içi, fallback yok |
| `state_update` | Record a state.json transition through the state script; never edit state.json by hand. | F0.3, F0.8, F0.9, F1A.8 |  | O | main | `script:state.py` | plugin içi, fallback yok |
| `gate_package` | Phase gate: derive criteria, run deterministic checks, draft the gate package for the human decision. | F0.7, F1A.0, F1A.5, F2.7, F2.8, F3.8, F4H.12, F5.17, F6.11, F8.13, F9.6, F9.10 | F1B.7, F6.6, F7.8 | O | @phase_director | `script:gate.py`, `skill:z2o-os:acceptance-gates`, `phase:gate-review` | plugin içi, fallback yok |
| `reentry_planning` | Mode B re-entry: pick the re-entry phase and queue from the F1-B diagnosis (rule 7.8). | F1B.D1, F1B.D2, F1B.D3, F1B.D4 |  | O | main | `phase:f1b-diagnosis`, `script:state.py set-reentry` | plugin içi, fallback yok |
| `human_step_record` | A person performs the step; the main session verifies read-only and records it. | F3.9, F3.10, F6.12, F7.10, F7.12, F8.Y1, F8.Y3, F8.Y4, F9.Y1, F9.Y2, F9.Y3, F9.Y4, F9.Y5, F9.Y6, F9.Y7 |  | Y | main | `script:state.py record-human-step`, `phase:human-step`, `phase:store-submission-pack` | plugin içi, fallback yok |
| `independent_review` | Separate-context review of gate criteria and artifacts; returns PASS, CONCERNS or FAIL with reasons. | F2.3 | F1A.5, F1B.3, F1B.7, F4H.12, F5.17, F6.11, F7.8, F8.13, F9.2, F9.6 | O | appb-gate-reviewer | `agent:z2o-startup-founder:appb-gate-reviewer`, `agent:z2o-os:independent-verifier` | salt-okuma |
| `stress_test` | Stress-test the idea or plan: assumptions, kill criteria, pre-mortem. | F1A.3, F1B.7, F2.0, F9.9 |  | O | @phase_director | `library:planlama-fikir/idea-stress-test`, `agent:z2o-os:plan-red-team` |  |
| `budget_check` | Bucket and global cap status before any paid call. |  | F0.7, F4Y.1 | O | main | `script:budget.py status`, `library:maliyet-gozlem/spend-budget-tracker` |  |
| `approval_package` | Approval package before a side-effecting action: what, where, diff or content, cost, rollback. |  | F9.11 | O | @phase_director | `skill:z2o-os:irreversible-action-approval` |  |
| `lesson_capture` | Queue one lesson candidate from the run; never write rules (G3). | F9.12 |  | O | main | `skill:z2o-os:lesson-capture` |  |
| `report_writing` | Long phase or launch report from the artifacts already in the app folder. | F7.8 | F9.9, F9.12 | O | appb-growth-director | `workflow:z2o-os:long-report-pipeline` |  |
| `intake_brief` | Product intake brief: problem, user, payer, scope, constraints. | F0.2, F1A.1 |  | O | appb-product-director | `phase:f0-intake`, `library:urun-yonetimi/continuous-discovery` |  |
| `web_research` | Public web research with a source line for every claim. |  | F1A.1, F3.2, F9.5 | A | appb-research-lead | `skill:z2o-os:web-search`, `workflow:z2o-os:deep-research` |  |
| `competitive_research` | Competitor discovery and profiles: price, audience, features, positioning, recent news. | F1A.2, F1B.6 | F1B.3, F2.2 | A | appb-research-lead | `workflow:z2o-os:competitive-intel`, `library:strateji-yonetim/competitive-intelligence` |  |
| `product_discovery` | Discovery: opportunity tree, assumptions, interview plan and synthesis. | F1A.4, F4H.11 | F1A.1 | O | appb-strategy-lead | `library:urun-yonetimi/continuous-discovery`, `library:urun-yonetimi/user-research` |  |
| `positioning` | Positioning and value proposition: alternatives, unique value, target segment, proof. | F2.1, F2.2, F2.4, F8.9 | F3.6, F8.1 | O | appb-strategy-lead | `library:icerik-yazim/brand-product-context`, `library:strateji-yonetim/market-opportunity-research` |  |
| `pricing` | Price model: tiers, value metric, trial, regional prices. | F2.5 | F0.5 | O | appb-strategy-lead | `library:reklam-buyume/pricing-and-offers` |  |
| `unit_economics` | Unit economics with store fees, taxes and channel costs. |  | F1B.2, F2.5, F5.2, F8.1, F8.13, F9.8, F9.9 | O | appb-strategy-lead | `library:finans/saas-unit-economics`, `library:finans/sales-channel-economics` |  |
| `gtm_launch_plan` | Go-to-market and launch plan: channels, sequence, store calendar. | F2.6, F7.1, F7.4, F7.5, F8.7 |  | O | appb-strategy-lead | `library:reklam-buyume/growth-strategy`, `library:aso-mobil/aso-launch-maintenance` |  |
| `narrative_messaging` | Message house and core narrative for the app. | F3.6 | F6.4, F6.5, F7.4, F8.7, F9.11 | O | appb-brand-lead | `library:icerik-yazim/conversion-copywriting` |  |
| `experiment_design` | Experiment card: hypothesis, metric, sample size, duration, stop rule. | F2.9, F9.4, F9.7 |  | O | appb-strategy-lead | `library:reklam-buyume/experiment-program`, `library:veri-analiz/experiment-study-design` |  |
| `metric_loop` | Metric-driven improvement loop on one measurable target. |  | F9.4 | V | appb-growth-lead | `library:orkestrasyon/metric-experiment-loop` |  |
| `requirements_spec` | Testable requirements and acceptance criteria (PRD); Mode B mines the spec from the existing product. | F4H.1, F4H.10 | F1B.4, F4H.6, F5.0, F5.4 | O | appb-design-lead | `skill:z2o-os:requirements-spec`, `skill:z2o-os:brainstorm-to-design`, `library:urun-yonetimi/reverse-prd` |  |
| `name_check` | Name gate: store, domain, trademark and social handle availability (pre-screen, not legal advice). | F3.2 |  | A | appb-research-lead | `phase:name-gate`, `skill:z2o-os:web-search` |  |
| `rebrand` | Rebrand impact: every artifact, listing and asset that carries the old name. | F3.7 |  | O | appb-brand-lead | `phase:rebrand` |  |
| `brand_identity` | Visual identity brief: logo, app icon, color, type. | F3.1, F3.5 |  | O | appb-brand-lead | `library:gorsel-uretim/logo-icon-identity` |  |
| `brand_voice_card` | Brand voice card for the app (needs the user's approval). | F3.4, F3.11 | F0.2, F6.8, F6.10, F8.10 | O | appb-brand-lead | `profile:brands[].voice`, `library:icerik-yazim/writing-voice-profile` |  |
| `brand_voice_check` | Separate-context voice check of content against the voice card. |  | F3.4, F6.8, F8.10 | O | appb-gate-reviewer | `agent:z2o-os:voice-guardian`, `workflow:z2o-os:brand-voice-audit` | salt-okuma |
| `humanize` | Remove AI-writing patterns from drafts without changing facts. |  | F6.8, F7.2 | O | appb-brand-lead | `profile:writing.humanizer` |  |
| `content_pipeline` | Content from brief to approval package: research, draft, voice check, claims check. | F3.12, F4H.9b, F6.8, F7.2, F8.10 |  | O | appb-brand-lead | `workflow:z2o-os:multichannel-campaign-pack`, `library:icerik-yazim/long-form-writing`, `library:icerik-yazim/content-publish-reviewer` |  |
| `social_content` | Social posts and content calendar within platform policies. | F7.3 | F6.8, F7.2 | O | appb-brand-lead | `library:sosyal-medya/social-post-writing`, `library:sosyal-medya/social-strategy-calendar`, `library:sosyal-medya/social-platform-policy-gate` |  |
| `community_creators` | Owned community and creator program. | F7.6 | F7.4, F8.7 | O | appb-growth-lead | `library:sosyal-medya/creator-community-marketing`, `library:sosyal-medya/social-listening-engagement` |  |
| `localization` | Localization of store and product text per language. | F6.10 | F4H.9b | O | appb-brand-lead | `library:icerik-yazim/translation-localization` |  |
| `image_generation` | Generated images: store screenshots, icons, social and ad visuals (paid). | F4Y.1, F6.3 | F3.5, F7.2, F8.10 | O | appb-brand-lead | `library:gorsel-uretim/image-generate-edit`, `library:gorsel-uretim/product-image-set` | ücretli (`tooling`) |
| `video_production` | Multi-scene video from a brief (paid when rendering uses a paid service). |  | F4Y.1, F6.3, F7.2, F8.10 | O | appb-brand-lead | `workflow:z2o-os:video-production-pipeline` | ücretli (`tooling`) |
| `publish_handoff` | Hand an approved package to the scheduler as a draft; a person publishes (G1). | F3.13, F4C.1, F7.9, F8.Y2 |  | Y | main | `profile:publishing.scheduler` | kapı G1 |
| `channel_analytics` | Channel performance summary from exports. | F7.11, F8.11 |  | V | appb-growth-lead | `library:sosyal-medya/social-post-analytics`, `library:reklam-buyume/marketing-measurement` |  |
| `aso_metadata` | Store metadata pack: name, subtitle, keywords, descriptions within store limits. | F6.1b | F0.4, F1B.6, F1B.2, F3.2, F3.7, F3.12, F6.10 | O | appb-growth-lead | `library:aso-mobil/aso-metadata-pack`, `library:aso-mobil/aso-keyword-researcher` |  |
| `aso_audit` | Store listing audit: metadata, visuals, ratings, keyword ranks, competitors. | F1B.3, F6.1a, F6.2, F6.13 | F1B.6, F3.7, F6.1b, F6.10, F7.7a, F7.7b, F9.2 | A | appb-growth-lead | `library:aso-mobil/aso-listing-audit`, `workflow:z2o-os:aso-rank-report` |  |
| `store_reviews` | Store review themes and reply drafts from exports or read-only APIs. | F7.7a, F7.7b, F9.2 | F8.6 | V | appb-growth-lead | `phase:review-collector`, `library:aso-mobil/app-ratings-reviews` |  |
| `store_compliance` | Store policy compliance gate (U1-U15) with evidence per row. | F6.6 | F6.2 | O | appb-compliance-specialist | `phase:store-compliance`, `library:hukuk-uyum/...` (adı `tool-map.yaml`'da) |  |
| `seo_geo` | Web and AI search visibility: technical SEO, citability, schema, AI crawler readiness. | F6.4, F9.5 | F5.5, F6.9, F8.9 | A | appb-growth-lead | `workflow:z2o-os:seo-site-audit`, `library:seo-geo/technical-seo`, `library:seo-geo/geo-citability`, `library:seo-geo/schema-markup`, `library:seo-geo/ai-crawler-readiness` |  |
| `site_audit_fix` | Website audit and fix branch; deploy needs human approval (G2). | F6.14 |  | K | appb-build-lead | `workflow:z2o-os:site-audit-fix` | kapı G2 |
| `paid_ads` | Paid acquisition plan and pacing; a person opens and changes spend (always ask). | F8.1, F8.2, F8.12 |  | O | appb-growth-lead | `library:reklam-buyume/paid-media-ops` | ücretli (`ad_spend`); kapı AA |
| `ad_creative` | Ad creative briefs and copy variants. | F8.3 | F6.8, F8.10 | O | appb-brand-lead | `library:reklam-buyume/ad-creative-studio` |  |
| `paid_media_audit` | Read-only ad account audit from exports. |  | F1B.5, F1B.2, F8.11, F8.12 | V | appb-growth-lead | `workflow:z2o-os:paid-media-audit` |  |
| `referral_program` | Referral program: incentives, mechanics, abuse controls. | F8.4 |  | O | appb-strategy-lead | `library:reklam-buyume/growth-strategy` |  |
| `lifecycle_messaging` | Lifecycle messaging: onboarding, trial, win-back triggers and copy. | F6.7, F8.5 | F4H.9, F9.11 | O | appb-growth-lead | `library:e-posta-satis/lifecycle-messaging` |  |
| `push_orchestration` | Push and in-app message orchestration: segments, frequency caps, trigger map. |  | F6.7, F8.5 | O | appb-growth-lead | `phase:push-orchestration` |  |
| `support_ops` | Support operations: reply templates, routing, help content. | F8.6 | F6.7 | O | appb-growth-lead | `library:e-posta-satis/support-operations`, `library:e-posta-satis/customer-success` |  |
| `b2b_outbound` | B2B outbound sequence drafts; a person sends (G1). | F1A.6 | F8.8 | O | appb-strategy-lead | `library:e-posta-satis/cold-outreach`, `library:e-posta-satis/prospect-researcher` | kapı G1 |
| `b2b_sales` | B2B sales motion: pipeline stages, deal desk, enablement. | F8.8 |  | O | appb-strategy-lead | `library:e-posta-satis/deal-desk`, `library:e-posta-satis/revenue-operations`, `library:e-posta-satis/sales-enablement` |  |
| `agent_distribution` | Agent-native distribution: MCP registries, connector directories, agent-facing docs. | F1A.7 | F6.5, F8.9 | O | appb-growth-lead | `phase:agent-distribution`, `library:seo-geo/ai-crawler-readiness` |  |
| `conversion_cro` | Onboarding, paywall and signup conversion. | F4H.3 | F4H.9, F8.5 | O | appb-design-lead | `library:reklam-buyume/conversion-optimization` |  |
| `retention_mechanics` | Retention mechanics: trigger event, habit loop, reactivation. | F4H.9 |  | O | appb-product-director | `phase:retention-mechanics` |  |
| `ux_design` | Flows, screens and microcopy for the app. | F4H.2, F4H.7 | F4H.3 | O | appb-design-lead | `library:frontend-ui/mobile-app-ui`, `library:frontend-ui/ios-design-review`, `library:icerik-yazim/ux-microcopy-plain-language` |  |
| `design_variants` | Parallel design variants for one screen before coding. | F4H.4 |  | K | appb-design-lead | `workflow:z2o-os:design-variants` |  |
| `design_system` | Design tokens and component rules. |  | F4H.7 | O | appb-design-lead | `library:frontend-ui/ui-design-system` |  |
| `usability_review` | Read-only usability and accessibility review. | F4H.6, F4H.8 |  | O | appb-design-lead | `library:frontend-ui/usability-heuristic-evaluator`, `library:frontend-ui/...` (adı `tool-map.yaml`'da), `workflow:z2o-os:ui-quality-loop` | salt-okuma |
| `architecture` | Architecture decisions and stack evaluation (ADR). | F5.0, F5.1 |  | K | appb-tech-director | `library:mimari/system-design`, `library:mimari/technology-evaluator`, `library:mimari/architecture-decision-records`, `library:mimari/architecture-critic` |  |
| `implementation_plan` | Executable task plan from the approved spec. | F4Y.2, F5.4 |  | K | appb-build-lead | `skill:z2o-os:implementation-plan` |  |
| `implementation` | Implementation in the code repository, test first; no push or deploy. | F5.7 | F4Y.2 | K | appb-build-lead | `skill:z2o-os:plan-execution`, `skill:z2o-os:test-driven-development`, `workflow:z2o-os:e2e-coverage-generation` |  |
| `llm_integration` | LLM feature integration: API, cost routing, retrieval. | F5.2 | F8.8 | K | appb-build-lead | `library:llm-uygulama/llm-api-integration`, `library:llm-uygulama/llm-cost-routing`, `library:llm-uygulama/rag-pipeline` |  |
| `ci_cd` | CI pipelines and secrets handling. | F5.6 | F1B.1, F6.15 | K | appb-build-lead | `library:devops-altyapi/ci-pipelines`, `library:guvenlik/secrets-management`, `library:devops-altyapi/module-boundary-guardrails` |  |
| `iap_billing` | In-app purchase and subscription billing: products, server notifications, receipts. | F5.8 |  | K | appb-build-lead | `phase:iap-billing`, `library:backend-api/payments-integration` |  |
| `analytics_instrumentation` | Event schema and analytics SDK instrumentation with test scenarios. | F5.3, F5.9, F6.9 | F8.2 | K | appb-build-lead | `library:reklam-buyume/marketing-measurement`, `library:devops-altyapi/telemetry-instrumentation` |  |
| `mobile_attribution` | Mobile attribution: MMP, SKAdNetwork or AdAttributionKit, consent flow. |  | F5.3, F8.1 | K | appb-build-lead | `phase:mobile-attribution` |  |
| `mobile_release` | Mobile build, signing and beta distribution; a person uploads. | F3.3, F5.10, F5.13 | F4H.10 | K | appb-build-lead | `library:frontend-ui/mobile-build-distribution`, `phase:native-build` |  |
| `mobile_observability` | Crash and performance monitoring for the mobile app. | F5.16 |  | K | appb-build-lead | `phase:mobile-observability`, `library:devops-altyapi/...` (adı `tool-map.yaml`'da) |  |
| `security_review` | Read-only security review: threat model, supply chain, LLM risks. | F1B.4, F5.11 | F6.6 | K | appb-tech-director | `workflow:z2o-os:security-scan`, `library:guvenlik/threat-model`, `library:guvenlik/supply-chain-audit`, `library:guvenlik/llm-app-security` | salt-okuma |
| `code_review` | Separate-context code review of a change. | F5.12 |  | K | appb-gate-reviewer | `workflow:z2o-os:multi-axis-review`, `library:kod-inceleme/change-review` | salt-okuma |
| `verification` | Fresh proof before claiming done: command output, live check. | F5.D1, F5.14 |  | K | appb-build-lead | `skill:z2o-os:verify-before-done`, `agent:...` (adı `tool-map.yaml`'da) |  |
| `mcp_build` | MCP server build for an agent-native product. | F5.5, F6.5 | F1B.1, F5.10, F6.15, F8.9 | K | appb-build-lead | `library:mcp-entegrasyon/mcp-server-builder` |  |
| `mcp_eval` | MCP server quality evaluation with real tasks. |  | F5.10, F6.5, F8.9 | K | appb-build-lead | `workflow:z2o-os:mcp-server-eval` |  |
| `data_connection` | Data source plan: manual exports by default; a connection only after G0 and G4. | F1B.1, F6.15 | F6.9, F9.1 | V | appb-growth-lead | `phase:data-connect`, `library:mcp-entegrasyon/mcp-connection-auth` | kapı G0, G4 |
| `data_profiling` | Profile and check data exports before analysis. | F1B.0, F9.1 | F5.15, F8.11 | V | appb-growth-lead | `script:metrics.py manifest-check`, `library:veri-analiz/data-profiling-quality`, `library:veri-analiz/data-wrangling` |  |
| `data_report` | Data question to a reproducible report. |  | F1B.5, F9.9 | V | appb-growth-lead | `workflow:z2o-os:data-question-to-report` |  |
| `product_analytics` | Product metrics: activation, retention, conversion, cohorts. | F1B.5, F4H.5, F5.15 | F1B.2, F4H.9, F5.3, F6.9, F7.8, F9.3, F9.8 | V | appb-growth-lead | `library:urun-yonetimi/product-metrics`, `library:veri-analiz/kpi-diagnosis-reporting` |  |
| `kpi_report` | Weekly KPI report from the metric dictionary. | F9.3 |  | V | appb-growth-lead | `phase:kpi-report`, `script:metrics.py compute` |  |
| `audit_360` | 360-degree audit of an existing app: store, funnel, revenue, retention, creative, brand, tech. | F1B.2, F9.8 |  | V | appb-product-director | `phase:audit-360` |  |
| `privacy_compliance` | Privacy compliance: data inventory, lawful basis, store privacy labels. |  | F1B.4, F2.4, F6.6, F9.11 | O | appb-compliance-specialist | `library:hukuk-uyum/privacy-compliance` |  |
| `claims_check` | Read-only marketing claims check: claim, evidence, risk. |  | F2.4, F4H.9b, F6.6, F8.10 | O | appb-compliance-specialist | `library:hukuk-uyum/...` (adı `tool-map.yaml`'da) | salt-okuma |
| `legal_review` | Contract and terms review (not legal advice). |  | F6.6, F8.8, F9.11 | O | appb-compliance-specialist | `library:hukuk-uyum/contract-review`, `library:hukuk-uyum/compliance-program` |  |
| `consumer_subscription_law` | Subscription consumer law per market: renewal notice, cancellation, withdrawal. |  | F9.11 | A | appb-compliance-specialist | `phase:subscription-law` |  |
| `sunset_plan` | Sunset plan for an app (approval package required). | F9.11 |  | O | appb-growth-director | `phase:sunset` | kapı OP |

Profil kodları Ek E.3'tedir. Ajan sütununda `main` ana oturumdur (script ve kayıt işleri), `@phase_director` katalogda fazın `director` alanıdır.

### 21.2 App klasörü kuralları ve G kapıları

`{artifact_root}/<slug>/` app klasörüdür; init kurar. Aşağıdaki kurallar bu klasörde değişmeden uygulanır; G kapılarının tanımı ve faz eşlemesi Bölüm 4.4'te, eylem başına mod profil `appbuilder.gates` ve `approval_gates`'tedir (sıkı olan kazanır: `ask < human < deny`).

| Kural | `{artifact_root}/<slug>` içindeki uygulaması | Kaynak |
|---|---|---|
| Onay paketi | Yayın, gönderim, deploy, push, ödeme, paylaşım, silme, kalıcı kural, zamanlama ve plugin kurulumu öncesi: ne, nereye, diff, geri alma komutu; sonra açık onay. K kapı paketi `gates/K<n>-{date}.md` (`templates/kapi-paketi.md`), G paketi `templates/onay-paketi.md`; onay `state.py record-approval` ile alıntısıyla kaydedilir | Profil `approval_gates`, `appbuilder.gates` |
| `UYARI (geri dönüşsüz)` | Sunset, iOS puan sıfırlama, trademark ödemesi gibi adımlardan hemen önce tek satır | Profil `approval_gates.notices.irreversible` |
| `UYARI (dış veri)` | Müşteri ya da kullanıcı verisi üçüncü taraf servise giderken (entegrasyon platformu, bulut sayfa okuma aracı, ücretli araştırma sağlayıcısı) | Profil `approval_gates.notices.external_data` |
| `UYARI (bütçe)` | `budget.py` uyarı eşiğinde (`budget.warn_pct`); durdur eşiğinde (`budget.stop_pct`) yeni ücretli çağrı durur ve sorulur | Profil `budget` |
| Silme | Geri alınabilir silme (`trash`); kalıcı silme komutu kullanılmaz | Kullanıcı kuralları |
| Tarih ve ad | Dosya adında `{date}` (profil `appbuilder.file_date_format`, varsayılan ISO); uzun tire yok | Profil |
| Hedef kanıtı | Yazmadan önce salt-okuma sorguyla (G0): hangi app, hangi hesap, hangi repo | Doğrulama kuralı |
| "Bitti" kanıtı | Test çıktısı, `curl -D-`, ekran görüntüsü; doğrulanmayan "doğrulanmadı" diye işaretlenir; yerelde çalışmak deploy kanıtı değildir | Doğrulama kuralı |
| Taint | Dış içerik okunan oturumda bellek, kural, skill ve settings yazımı onay ister | Kurulum kuralı |
| Öğrenme | Düzeltme kullanıcının bellek düzenine; kalıcı kural adayı `slot:lesson_capture` ile yalnız aday olarak yazılır, terfi insan onayıyla (G3) | Profil |
| Yalıtılmış kapsam | Bu klasörde yalıtılmış kapsam işi yapılmaz (21.9) | Profil `isolated_dirs`, `appbuilder.excluded_scopes` |

**App klasörü README'si (öneri, sentez):** (1) bu tablonun kuralları, (2) `state.json` tek doğruluk kaynağıdır ve kapı kararını yalnız insan verir, (3) `criteria[]` yalnız `gate.py derive` ile türetilir, agent yalnız `passes` ve `evidence` yazar, (4) her oturum sonunda `progress.md`'nin üst paragrafına tek paragraf, (5) yarıda kalan oturum `devam` ile ilk eksik adımdan sürer (ayrı oturum durum dosyası yoktur), (6) app başına marka kural paketi `state.brand.entity`'den okunur (21.6). Dosyayı init yazar; değiştirmek kalıcı yapılandırma değildir, app klasörünün işidir.

### 21.3 İçerik ve yayın hattı

Tüm yayınlar tek hattan geçer: `slot:content_pipeline` üretir, onay paketi durdurur, `slot:publish_handoff` yalnız onaylı paketten devreder. Kullanıcının kendi içerik hattı overlay ile bu slot'lara bağlanır; app hattı onu yeniden yazmaz, çağırır.

| Adım | Yer | Ne olur | Kapı |
|---|---|---|---|
| 1 | `slot:content_pipeline` | Araştırma (`slot:web_research`) → brif → dil başına taslak → marka sesi (`slot:brand_voice_card`) → humanizer (`slot:humanize`, profil `writing.humanizer`) → `slot:brand_voice_check` ≥ 8 (en çok 2 düzeltme turu) → iddia kontrolü (`slot:claims_check`) → taslak görsel (`slot:image_generation`, bütçe izin verirse) | `tooling` için `budget.py` |
| 2 | Onay paketi | `templates/onay-paketi.md` ile paket ve yayınlanacak dosyalar yazılır; akış burada durur | G1 |
| 3 | Onay | Paketi yalnız onaylayan onaylar ya da açıkça "onayla <id>" der; onay alıntısı `state.py record-approval` ile kaydedilir; agent paketi kendiliğinden onaylı saymaz | G1 |
| 4 | Final üretim | Final görsel ve video (`slot:image_generation`, `slot:video_production`) yalnız onaylı paketten | `tooling` |
| 5 | `slot:publish_handoff` | Profil `publishing.scheduler` ile yalnız onaylı paketten taslak; yayını insan yapar ya da açık onaydan sonra ana oturum (`appbuilder.gates.publish`) | G1 |
| 6 | Yayın kaydı | `F7/yayin-kaydi-{packet}.md`: kanal, zaman, gönderi kimliği, URL; agent salt-okuma doğrular (`state.py record-verification`) | |

App hattına özgü kurallar:

| Kural | Uygulama |
|---|---|
| Paket kimliği | `<id>` `<slug>-<kanal>-{date}` önekiyle başlar; F7 lansman raporu paket kimliklerini listeler (sentez) |
| Reddit ve Show HN | Agent taslak hazırlar, gönderiyi insan yapar; Reddit'e otomatik post yok (13.2) |
| TikTok yayını | Video üretim aracından doğrudan yayın da G1 kapsamındadır; varsayılan yayın yolu `slot:publish_handoff` |
| Mağaza metadata ve binary | Aynı onay paketi biçimi; gönderimi insan yapar (ASC, Play Console, dizin portalları) |
| Marka kuralı | Paket `brand.entity` kural paketiyle üretilir (21.6) |
| Yalıtılmış kapsam | Yalıtılmış kapsamın içeriği bu hattan geçmez; o kapsam kendi alanında, kendi kurallarıyla çalışır (21.9) |

### 21.4 ASO hattı

| Slot ya da yöntem | Kapsam | App hattındaki rolü |
|---|---|---|
| `slot:aso_metadata` | Keyword, rakip, metadata skoru, yerelleştirme; varsayılan bağ `library:aso-mobil/aso-metadata-pack`, `library:aso-mobil/aso-keyword-researcher` | F6.1b ASO paketi (birincil); F0.4, F1B.2, F1B.6, F3.2, F3.7, F3.12, F6.10 destek |
| `slot:aso_audit` | Listeleme denetimi, iTunes Search API ile sıra, puan, rakip; varsayılan bağ `library:aso-mobil/aso-listing-audit`, `workflow:z2o-os:aso-rank-report` | F1B.3, F6.1a, F6.2, F6.13 birincil; F9 aylık ASO destek. Play kaynağı manuel export (Google Play operasyon boşluğu, kısmi) |
| `slot:store_reviews` | App Store ve Play yorumları, red yanıtı; `phase:review-collector` (`taslak`) | F7.7a, F7.7b, F9.2; yorum madenciliği ve Play tarafı |
| z2o-os `aso-mobil/*` kütüphanesi | Keyword araştırması, listing denetimi, metadata paketi, mağaza deneyi, yorum triyajı, lansman takvimi | F6 ve F7 destek |

**Mağaza metin kuralları:** ASC metadata sınırları Name 30, Subtitle 30, Keywords 100, Promotional text 170, Description 4000; keyword alanında Name ve Subtitle tekrarı yok; dil başına ayrı araştırma; sağlık, kesinlik ve garanti iması yok; ASC gönderimi G1; mağaza API anahtarları (.p8) agent tarafından okunmaz. Apple'ın limitleri birincil kaynakla doğrulandı ([Apple Product Page](https://developer.apple.com/app-store/product-page/); doğrulandı).

ASO çıktısının tek doğruluk kaynağı `{artifact_root}/<slug>/F6/aso-paketi.md`'dir; dil listesi, karakter sınırları ve yasak iddialar bu dosyanın başında tutulur (öneri, sentez).

**Ücretli veri kademesi:** 0-1.000 indirme: iTunes Search API (`slot:aso_audit`) + ücretsiz araçlar; 1.000+ indirme: AppTweak Essential ya da MobileAction, `tooling` kovasından ve `budget.py` ile (aso Etki 10). AppTweak'te gösterilen aylık fiyatlar yıllık faturalama karşılığıdır ([AppTweak](https://www.apptweak.com/en/pricing); düzeltildi).

### 21.5 Yardımcı servisler

Plugin servis adresi taşımaz. Kullanıcı yerel ya da barındırılan yardımcı servis kullanıyorsa bağı overlay ya da profil üzerinden verir; servisler aynı anda yalnız gerektiğinde açılır, `.env` dosyaları okunmaz. Self-host servisin kendisi `tooling` kovasına sayılmaz; içinden yapılan ücretli çağrılar (ör. ücretli SEO verisi) sayılır.

| Servis türü | Slot | Açan faz | Ne için |
|---|---|---|---|
| LLM iz aracı (ör. Langfuse) | `slot:llm_integration`, `slot:product_analytics` | F5, F9 (T ve AI özellikli ürünler) | LLM izleri ve maliyeti; T dalında tool çağrısı ve hata izi |
| Web araması | `slot:web_research` | F1-A, F2, F3, F9 | Web araması (`slot:web_research`, `slot:competitive_research`) |
| Sayfa okuma aracı | `slot:web_research`, `slot:competitive_research` | F1-A, F1-B, F6 | Rakip sayfası, fiyat ve politika sayfası okuma |
| Zamanlayıcı | `slot:publish_handoff` (profil `publishing.scheduler`) | F7, F8 | Onaylı paket yayını (G1) |
| İş akışı otomasyonu (ör. n8n) | (slot yok; overlay) | v2.0'da yok; sonraki sürümde F9 toplama job'ı | API toplama job'ı adayı (21.7); workflow aktifleştirme G4 |
| SEO veri aracı | `slot:seo_geo` | F6, F9 (B/T web) | Hacim, sıralama, backlink, AI görünürlüğü; ücretli veri önce maliyet tahmini ve `budget.py` |

### 21.6 Marka sesleri ve kural paketleri

`brand.entity` F0'da yazılır (S10); değeri profil `brands[].id` değerlerinden biri ya da sabit `new`'dur (`state.py validate` kontrol eder). Her değer bir kural paketi çağırır. `slot:brand_voice_check` eşiği tüm paketlerde 8/10'dur.

| `brand.entity` | Ses kaynağı | Rakam kaynağı | Ayrım kuralı | Yasak |
|---|---|---|---|---|
| Profilde tanımlı marka (`brands[].id`) | Profil `brands[].voice` ses kartı (`slot:brand_voice_card`); humanizer `slot:humanize` (profil `writing.humanizer`) | Ürünün kendi doğrulanmış verisi; markanın karar kaydı varsa yalnız oradaki rakam | Çekirdek ses + ürün katmanı + kitle katmanı (B2C, B2B, yatırımcı) | Sağlık, kesinlik, garanti iması (ürün anayasası); karar kaydında olmayan rakam |
| Başka markalarla ilişkilendirilmemesi gereken marka (profil `brands[]` ayrım kuralı) | Kendi ses kartı; diğer markaların kartları kullanılmaz | Şirketin kendi onaylı verisi | Bağımsız; ayrım kuralı profilde; yalıtılmış kapsamla ilişkilendirilmez | Yalıtılmış kapsam konusu bu hatta işlenmez (21.9) |
| `new` | `slot:brand_voice_card` ile ses kartı taslağı; insan onayı (K3 ölçütü); sonra profil `brands[]` satırı kullanıcı tarafından eklenir | Ürünün kendi doğrulanmış verisi | Başka markanın ses kartı kullanılmaz | Onaysız ses kartıyla yayın |

### 21.7 Zamanlanmış işler

Karar (v2 tasarım turu): API toplama v2.0'da Pazartesi elle tetiklenen workflow'dur; n8n job'ı sonraki sürüm adayıdır (G4). Gözetimsiz koşu kuralları: web yok (yalnız salt-okuma site kontrolleri ve ASO için iTunes Search API GET), dışarı yazma yok, ücretli model çağrısı yok, yapılandırma değişmez, alarm kullanıcının alarm dosyasına eklenir. Gözetimsiz koşuda profil `approval_gates.unattended: deny` ile tüm kapı modları `deny` olur.

**(a) Gözetimsiz koşuya uygun işler** (her yeni zamanlanmış görev G4):

| İş | Sıklık | Girdi | Çıktı | Durum |
|---|---|---|---|---|
| `slot:aso_audit` | Ayın 1'i | iTunes Search API | Aylık ASO raporu (app başına) | Aday; kullanıcının mevcut aylık raporu overlay ile bağlanabilir |
| Pazartesi tablosu iskeleti | Haftalık | `{artifact_root}/<slug>/F1/raw/` ve `F9/` altındaki yerel dosyalar | `F9/pazartesi-{date}.md` taslağı (boş satırlar işaretli) | Aday |
| Kapı ve onay paketi yaşlanma kontrolü | Haftalık | `gates/`, açık onay paketleri (`approvals[]`) | Alarm satırı | Aday |

**(b) Gözetimsiz koşu dışı işler:**

| İş | v2.0 yolu | Sonraki sürüm | Not |
|---|---|---|---|
| ASC, Play, RevenueCat, PostHog toplama | `data_mode: manuel`: insan export'ları Pazartesi `F1/raw/` ya da `F9/raw/` altına koyar; Pazartesi elle tetiklenen workflow tabloyu doldurur | n8n self-host job'ı (G4) ya da `data_mode: baglanti` | Play yorumları yalnız son 7 gün döner; ASC `ONGOING` isteği çekilmezse durur (`stoppedDueToInactivity`; [Apple](https://developer.apple.com/documentation/appstoreconnectapi/downloading-analytics-reports.md); doğrulandı); bu yüzden toplama en az haftalıktır |
| AI share of voice | Aylık, elle tetiklenen oturum (20 prompt, 4 asistan; brd §7, sentez) | n8n job'ı adayı | LLM ve arama ister, gözetimsiz koşuda yapılamaz |
| Reklam platformu export'ları | Haftalık, insan export'u | `z2o-os:paid-media-audit` salt-okuma | `ad_spend` mutabakatı F9'da |

Kaynaklar arası %10 tutarlılık kuralı toplama yolundan bağımsız olarak K9'da uygulanır (Bölüm 15.5).

### 21.8 Boşlukların kapanışı

v2 tasarımında yetenek envanterinin boşlukları ve faz bölümlerinde "yok" yazılan yetenekler skillset adayıydı. Plugin'de hepsi yapıdadır: aday adları plugin bileşenlerine dönüştü. Kapatan `phase:` yöntemi `taslak` ise boşluk taslak olarak kapanır ve kendi fazının kabul koşusuyla `dogrulanmis` olur.

| # | Boşluk | Kapatan bileşen | Olgunluk | v2 aday adı |
|---|---|---|---|---|
| 1 | Kapılı yaşam döngüsü orkestratörü | `app-builder` giriş skill'i + faz yöntemleri + `catalog.py` + `gate.py` | `dogrulanmis` (F0-F2) | `app-builder-init`, `app-lifecycle-orchestrator` |
| 2 | App durum dosyası | `state.json` şeması + `state.py` + `appbuilder_init.py`; ölçüt türetme `gate.py derive` | `dogrulanmis` | `derive_criteria.py`, `app-state` |
| 3 | 360 derece app denetimi | `phase:audit-360` (`audit_360` slot'u), `templates/puan-karti-360.md` | `dogrulanmis` | `app-audit-360` |
| 4 | IAP ve paywall uygulama | `phase:iap-billing` + `conversion_cro` slot'u + `templates/paywall-spec.md` | `taslak` | `app-iap-billing` |
| 5 | Mobil ölçüm ve atıf | `phase:mobile-attribution` + `analytics_instrumentation` slot'u + `templates/event-semasi.md` | `taslak` | `app-mobile-attribution` |
| 6 | Birleşik KPI raporu ve veri bağlayıcı | `phase:kpi-report` + `metrics.py` + `phase:data-connect` (manuel yol `dogrulanmis`) | `taslak` (KPI), `dogrulanmis` (veri, manuel) | `app-kpi-report`, `app-data-connect` |
| 7 | Google Play operasyonu | `aso_audit`, `store_reviews`, `store_compliance` slot'larında Play dalları; Play veri kaynağı manuel export (kısmi) | `taslak` | `play-ops` |
| 8 | Mağaza uyumu | `phase:store-compliance` + `templates/uyum-kontrol-listesi.md` | `taslak` | `store-compliance-gate` |
| 9 | Abonelik tüketici hukuku | `phase:subscription-law` (birincil kaynak zorunlu, sonuç "doğrulanmadı" etiketiyle) | `taslak` | `subscription-consumer-law` |
| 10 | Push ve in-app orkestrasyonu | `phase:push-orchestration` | `taslak` | `push-orchestration` |
| 11 | Agent-native dağıtım | `phase:agent-distribution` (F1A.7 `dogrulanmis` F1-A içinden çağrılır) | `taslak` | `agent-native-distribution` |
| 12 | Mobil gözlemlenebilirlik | `phase:mobile-observability` | `taslak` | `app-mobile-observability` |
| 13 | Android native, cross-platform | `phase:native-build` (yöntem rehberi; derleme hattı kurulumu kapsam dışı) | `taslak` | `app-native-build` |
| 14 | Yeni marka kurulum hattı | `phase:name-gate` + `phase:rebrand` + `f3-brand` zinciri | `taslak` | `app-name-gate`, `app-rebrand` |
| 15 | Yorum toplama | `phase:review-collector` (manuel export ve salt-okuma API; düzenli çekim zamanlanmış iş değil) | `taslak` | `review-collector` |
| 16 | PR yürütme | Kapsanmadı: `gtm_launch_plan` plan üretir, gönderim insan | v1.1 adayı | `pr-execution` |
| 17 | Mağaza kesintili birim ekonomi | `unit_economics` slot fallback'i ve `templates/fiyat-modeli.md` (mağaza kesintisi, vergi, bölge fiyatı satırları) | `dogrulanmis` (F2) | `store-unit-economics` |
| ek | Retention mekaniği | `phase:retention-mechanics` | `taslak` | `retention-mechanics-design` |
| ek | Ürün içi içerik yayını | `slot:publish_handoff` (F4C.1; yayın insan eliyle) | `taslak` | `cms-content-publish` |
| ek | Mağaza gönderim paketi | `phase:store-submission-pack` + `templates/magaza-gonderim-paketi.md` (G1, insan gönderir) | `taslak` | (yok) |
| ek | Sunset | `phase:sunset` + `approval_package` + `human_step_record` | `taslak` | (yok) |
| ek | Metrikle deney döngüsü | `slot:metric_loop` (varsayılan `library:orkestrasyon/metric-experiment-loop`) | `taslak` (F9) | `metric-experiment-loop` (v2'de yeri doğrulanmamıştı) |

### 21.9 Kapsam dışı ve yönlendirme

| Durum | Yönlendirme | Kural |
|---|---|---|
| Ürün bir mobil oyun | Profil `appbuilder.game_redirect` (varsayılan `z2o-game-3d` plugin'i); `null` ise yönlendirmesiz çıkış | F0'da S1 sorusu; veriye dokunmadan çıkış |
| Yalıtılmış kapsam işi | Profil `isolated_dirs` ve `appbuilder.excluded_scopes`; kapsam kendi alanında ayrı oturumda yürür; bu oturumda hiçbir veri okunmaz, içerik taşınmaz, dizin değiştirilerek geçilmez | F0'da S1b sorusu; verilen yol ya da ad bu listelerle eşleşirse soru sorulmadan deterministik çıkış (`state.py exit-check`, exit 6) |
| Yalıtılmış kapsamda araç kısıtı | Yalıtılmış kapsamda dışa veri gönderen workflow, connector ve bulut araçlar kullanılmaz | Bu playbook'un hiçbir adımı yalıtılmış kapsama uygulanmaz |
| Yalıtılmış kapsamın özel bilgisi | Yalnız kendi alanında; bu hatta işlenmez | NDA ve IP kapsamını kullanıcı kontrol eder |

