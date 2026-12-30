## Ek E. Model kademesi ve slot atama kartları

Rol katmanı yoktur (RT 16): her adım doğrudan bir slot'a atanır ve bir model kademesi taşır. Kademe tanımı Bölüm 4.2'dedir; bu ek, kademenin model ayarına nasıl çevrildiğini, araç izin profillerini ve katalogdaki 153 adımın atamasını verir. E.1, E.3 ve E.4 tabloları plugin kataloğundan (`.appbuilder/workflow-catalog.yaml`) ve `.appbuilder/tool-map.yaml`'dan üretildi; katalog değişince yeniden üretilir, elle düzeltilmez.

### E.1 Kademe ve model eşlemesi

| Kademe | Model sınıfı | Subagent `model` değeri | Ne zaman açılır | Etiket |
|---|---|---|---|---|
| `director` | Güçlü | `opus` | Faz geçişi, yön seçenekleri, karar matrisi, kapı paketi | sentez; desen Game Studios director katmanı ([GitHub](https://github.com/Donchitos/Claude-Code-Game-Studios); doğrulandı) |
| `lead` | Orta | `sonnet` | Üretim: spec, metin, plan, analiz, paket | sentez |
| `specialist` | Küçük ya da orta | `sonnet` (plugin agent'ları); durum okuma ve kayıt işlerini ana oturum yapar | Durum okuma, export ve limit kontrolü, deterministik kontrol, insan adımının kaydı | sentez |

Ortak kademe eşlemesi (tek tablo z2o-os delegation-router `references/tier-selection.md`, model adı profil `routing.model_tiers`): `director` = `deep`, `lead` = `balanced`, `specialist` = `fast` (durum okuma, deterministik kontrol) ya da `balanced` (yorum gerekiyorsa); agent dosyasındaki açık `model:` satırı kazanır.

Subagent tanımında `model` alanı vardır ([Subagents](https://code.claude.com/docs/en/sub-agents); doğrulandı); `opus`, `sonnet`, `haiku`, `inherit` değerleri kullanılabilir. Plugin'de 11 agent vardır, `opus` yalnız üç director'dadır (agent tablosu `docs/agent-roster.md`). Eşleme ilk gerçek app'te kapı başına insan süresi ve token ölçümüyle kalibre edilir (Bölüm 4.7).

Katalogdaki dağılım (yan etkili = `insan_kapisi` dolu adım):

| Faz | Adım | director | lead | specialist | Yan etkili |
|---|---|---|---|---|---|
| F0 | 9 | 3 | 0 | 6 | 0 |
| F1-A | 9 | 3 | 3 | 3 | 1 |
| F1-B | 12 | 2 | 4 | 6 | 1 |
| F2 | 10 | 4 | 4 | 2 | 0 |
| F3 | 13 | 2 | 6 | 5 | 3 |
| F4 | 16 | 4 | 8 | 4 | 2 |
| F5 | 19 | 2 | 12 | 5 | 3 |
| F6 | 16 | 2 | 9 | 5 | 3 |
| F7 | 13 | 4 | 5 | 4 | 3 |
| F8 | 17 | 3 | 9 | 5 | 4 |
| F9 | 19 | 4 | 3 | 12 | 7 |
| Toplam | 153 | 33 | 63 | 57 | 27 |

### E.2 Atama kuralları

| Kural | Uygulama | Katalogdaki durum |
|---|---|---|
| Kapı paketi adımı `director` | `tur: kapi` alt workflow'undaki paket adımı (C09) | 12/12 |
| `director` yalnız yön, karar ve paket | Üretim metni `lead`'de; güçlü model sık açılınca maliyet büyür (gd §3 madde 7; sentez) | 33 adım |
| İnsan adımının kaydı `specialist` | Gönderim, ödeme, deploy insan yapar; ana oturum salt-okuma doğrular ve kaydeder (`slot:human_step_record`) | 13/15 `insan_adimi` adımı; istisnalar karar içeren gönderim ve harcama adımları |
| Paralel fan-out yalnız geniş ve bağımsız işte | `paralel: true` (rakip, isim kapısı, ASO keyword); çoklu agent sohbete göre yaklaşık 15 kat token ([Anthropic Engineering](https://www.anthropic.com/engineering/multi-agent-research-system); doğrulandı) | Adım başına işaretli |
| Anlamsal kontrol ayrı bağlamda | `dogrulama` içinde `tip: ayri_baglam`, `ajan: appb-gate-reviewer` ya da `slot:brand_voice_check`; aynı model farklı prompt'la bağımsız sayılmaz | Bölüm 4.2 |
| Kademe yükseltme | `lead` adımında iki ardışık `netleştir` olursa adım bir sonraki koşuda fazın director'ına çıkar; `state.phases.<F>.escalations[]` kaydı (sentez, kalibre edilecek) | Kural, henüz veri yok |

### E.3 Araç izin profilleri

Profil adımın slot'undan gelir (adım `profil` alanı slot profilini ezer; tek değer, birleşik profil yok). Amaç lethal trifecta'yı (özel veri + güvenilmeyen içerik + dışarı iletişim) aynı agent'ta birleştirmemektir ([Simon Willison](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/); doğrulandı). Yalıtım agent `tools` listesiyle sağlanır, prompt metniyle değil: web aracı taşıyan agent Read, Grep, Glob ve Bash taşımaz; Bash taşıyan agent web aracı taşımaz; plugin agent'larında `hooks`, `mcpServers` ve `permissionMode` yoktur ([Subagents](https://code.claude.com/docs/en/sub-agents); doğrulandı).

v2 profil türetmesi iki adımda çakışma vermişti: F6.1 (Mod B'de export okuyup iTunes Search API'ye de giden keyword haritası) ve F7.7 (yorum export'u + açık web yorumları). Plugin kataloğunda ikisi ikiye bölündü: F6.1a (A, web taraması) ve F6.1b (V, kendi verisi); F7.7a (A, herkese açık yorumlar) ve F7.7b (V, export). Aralarında yalnız dosya aktarımı vardır (Bölüm 4.6 lethal trifecta tablosu).

| Profil | Araçlar | Yasak | Adım sayısı |
|---|---|---|---|
| O (oku-yaz) | Read, Grep, Glob; Write/Edit yalnız `{artifact_root}/<slug>/` altında | Web, Bash, dış gönderim | 84 |
| A (araştırma) | WebSearch, WebFetch, Write (`appb-research-lead`); okuma aracı yok | `F1/raw/`, `F9/raw/`, kullanıcı verisi okuma | 11 |
| V (veri) | O + `F1/raw/`, `F9/raw/` okuma; script'leri ana oturum çalıştırır | Web, dış gönderim | 15 |
| K (kod) | Kod reposunda Read, Edit, Bash (test, build, tarama; `appb-build-lead`) | Push, deploy, mağaza yükleme (G2, insan) | 24 |
| Y (yürütme) | Yalnız sınır kapısı onaylıysa tek yan etkili işlem; çoğunda işlemi insan yapar, ana oturum salt-okuma doğrular ve kaydeder | Onaysız işlem; onaylı paket dışından yayın | 19 |

### E.4 Faz başına atama kartları

Sütunlar: alt workflow, adım kimliği, iş (kısa), kademe, slot, destek slot'ları, izin profili (E.3), insan kapısı. Slot'ların varsayılan bağları ve fallback'leri Bölüm 21.1'dedir; tam adım alanları katalogdadır.

**F0 Giriş ve sınıflandırma** (Bölüm 5, `dogrulanmis`, director `appb-product-director`)

| Alt workflow | Adım | İş (kısa) | Kademe | Slot | Destek slot'ları | Profil | İnsan kapısı |
|---|---|---|---|---|---|---|---|
| F0-cikis | F0.1 | Deterministik yalıtılmış kapsam reddi (yol/ad dizesi), S1b ve S1 çıkış ... | specialist | `scope_exit` |  | O |  |
| F0-intake | F0.2 | Klasör açılışı (yalnız yeni dosya), S0 mod, ürün kısa tanımı, S10 ... | director | `intake_brief` | `brand_voice_card` | O |  |
| F0-intake | F0.3 | data_mode seçimi (yalnız Mod B; varsayılan manuel) | specialist | `state_update` |  | O |  |
| F0-hedef | F0.4 | G0 hedef kanıtı: iTunes lookup, anonim Play listing GET, git rev-parse ... | specialist | `target_proof` | `aso_metadata` | A |  |
| F0-siniflandirma | F0.5 | Sınıflandırma S4, S2, S3, S5-S9 (Bölüm 3.1); öneri sunar, kullanıcı ... | director | `classification` | `pricing` | O |  |
| F0-siniflandirma | F0.6 | TK tutarlılık kontrolü (Bölüm 3.6) ve 00-sinif.md TK bölümü | specialist | `consistency_check` |  | O |  |
| F0-kapi | F0.7 | K0 kapı paketi: kuru çalıştırma dosya listesi, ölçüt türetme ve hash, ... | director | `gate_package` | `budget_check` | O |  |
| F0-iskelet | F0.8 | Yürütme: gates.K0 kararını ve tarihini state.json'a yaz (yalnız ... | specialist | `state_update` |  | O |  |
| F0-iskelet | F0.9 | Sonraki faza yönlendirme: mode A → F1-A (Bölüm 6), mode B → F1-B (Bölüm ... | specialist | `state_update` |  | O |  |

**F1-A Keşif ve doğrulama** (Bölüm 6, `dogrulanmis`, director `appb-product-director`)

| Alt workflow | Adım | İş (kısa) | Kademe | Slot | Destek slot'ları | Profil | İnsan kapısı |
|---|---|---|---|---|---|---|---|
| F1A-hazirlik | F1A.0 | Ölçüt türetme (gates/K1A.md → criteria[] + sha256) ve kill kriterlerini ... | specialist | `gate_package` |  | O |  |
| F1A-hazirlik | F1A.1 | Problem ve his (C) / JTBD, acı ve alıcı rolleri (B) / host, iş akışı ve ... | director | `intake_brief` | `web_research`, `product_discovery` | O |  |
| F1A-hazirlik | F1A.2 | Konsantrasyon testi (v1 §3.4) ve dal sinyalleri; rakip matrisi | lead | `competitive_research` |  | A |  |
| F1A-hazirlik | F1A.3 | Sendability (C) / Day One (B) / tool-first (T) testi | director | `stress_test` |  | O |  |
| F1A-hazirlik | F1A.4 | Dalına uygun doğrulama döngüsü planı (6.5) ve faz eşlemesi | lead | `product_discovery` |  | O |  |
| F1A-kapi | F1A.5 | Fırsat değerlendirme özeti ve K1A kapı paketi; hash eşleşmesi; anlamsal ... | director | `gate_package` | `independent_review` | O |  |
| F1A-kulvar-B | F1A.6 | Yürütme (B): 10 tasarım ortağı aday listesi ve davet taslakları; onay ... | lead | `b2b_outbound` |  | O |  |
| F1A-hesap-T | F1A.7 | Yürütme (T): Hafta 0 hesap doğrulama kontrol listesi; hesap açma ve ... | specialist | `agent_distribution` |  | O | OP |
| F1A-kapanis | F1A.8 | Kapanış: gates.K1A kararını state.json'a yaz (yalnız onaylı), ... | specialist | `state_update` |  | O |  |

**F1-B Mevcut app teşhisi** (Bölüm 7, `dogrulanmis`, director `appb-product-director`)

| Alt workflow | Adım | İş (kısa) | Kademe | Slot | Destek slot'ları | Profil | İnsan kapısı |
|---|---|---|---|---|---|---|---|
| F1B-veri-manuel | F1B.0 | Export talimatı, dosya kontrolü ve MANIFEST | specialist | `data_profiling` |  | V |  |
| F1B-veri-connect | F1B.1 | Salt-okuma bağlantı kurulumu ve doğrulama (F1B-connect) | specialist | `data_connection` | `ci_cd`, `mcp_build` | V | G4 |
| F1B-teshis | F1B.3 | Yorum madenciliği (6 adım) | lead | `aso_audit` | `independent_review`, `competitive_research` | A |  |
| F1B-teshis | F1B.4 | Teknik sağlık, güvenlik ve platform zorunlulukları kontrol listesi (7.3) | lead | `security_review` | `requirements_spec`, `privacy_compliance` | K |  |
| F1B-teshis | F1B.5 | Funnel ve peer kıyası, tek funnel düşüşü adayı (7.5) | lead | `product_analytics` | `paid_media_audit`, `data_report` | V |  |
| F1B-teshis | F1B.6 | Rakip kıyası (7.6) | lead | `competitive_research` | `aso_metadata`, `aso_audit` | A |  |
| F1B-teshis | F1B.2 | 11 boyutlu puan kartı (7.2) | director | `audit_360` | `unit_economics`, `aso_metadata`, `paid_media_audit`, `product_analytics` | V |  |
| F1B-kapi | F1B.7 | Karar matrisi ve yeniden giriş (7.7, 7.8) | director | `stress_test` | `gate_package`, `independent_review` | O |  |
| F1B-devir | F1B.D1 | state.reentry_phase ve reentry_queue yaz (yalnız K1B onayından sonra) | specialist | `reentry_planning` |  | O |  |
| F1B-devir | F1B.D2 | F2 30 dk hızlı konum kontrolünü seçilen fazın hazırlığına ekle (7.8 ... | specialist | `reentry_planning` |  | O |  |
| F1B-devir | F1B.D3 | Ek H ön işlerini seçilen fazın hazırlık alt workflow'una ekle | specialist | `reentry_planning` |  | O |  |
| F1B-devir | F1B.D4 | G1 aday listesini seçilen fazın yürütme alt workflow'una devret | specialist | `reentry_planning` |  | O |  |

**F2 Strateji, konumlandırma ve monetizasyon hipotezi** (Bölüm 8, `dogrulanmis`, director `appb-product-director`)

| Alt workflow | Adım | İş (kısa) | Kademe | Slot | Destek slot'ları | Profil | İnsan kapısı |
|---|---|---|---|---|---|---|---|
| F2-hazirlik | F2.0 | Mod B 30 dakikalık hızlı konum kontrolü (8.6 tablosu) | director | `stress_test` |  | O |  |
| F2-hazirlik | F2.1 | Değer önerisi cümlesi (dal şablonu, 8.1) | lead | `positioning` |  | O |  |
| F2-hazirlik | F2.2 | GTM dosyası: C Hexagon, B ICP + Dunford konumlandırma + GTM hareketi, T ... | director | `positioning` | `competitive_research` | O |  |
| F2-hazirlik | F2.3 | Persona / ICP özgüllüğü ayrı bağlam incelemesi | lead | `independent_review` |  | O |  |
| F2-hazirlik | F2.4 | Ürün anayasası (ses, gizlilik, fiyat, yasak iddialar, AI şeffaflığı, ... | director | `positioning` | `privacy_compliance`, `claims_check` | O |  |
| F2-hazirlik | F2.5 | Monetizasyon hipotezi (8.4 şablonu) ve ilk deney tanımı | lead | `pricing` | `unit_economics` | O |  |
| F2-hazirlik | F2.6 | Beachhead ve kanal hipotezi (8.5) | lead | `gtm_launch_plan` |  | O |  |
| F2-kapi | F2.7 | K2 kapı paketi (ölçüt hash eşleşmesi, kanıt linkleri) | director | `gate_package` |  | O |  |
| F2-yurutme | F2.8 | state.json güncelleme ve dal kulvarlarını açma (B: satış hattı ve ... | specialist | `gate_package` |  | O |  |
| F2-yurutme | F2.9 | Monetizasyon hipotezindeki ilk deneyi deney backlog'una taşıma | specialist | `experiment_design` |  | O |  |

**F3 Marka ve iletişim platformu** (Bölüm 9, `taslak`, director `appb-product-director`)

| Alt workflow | Adım | İş (kısa) | Kademe | Slot | Destek slot'ları | Profil | İnsan kapısı |
|---|---|---|---|---|---|---|---|
| F3-hazirlik | F3.1 | İsim adayları (en az 5) ve konumlandırmayla uyum gerekçesi | lead | `brand_identity` |  | O |  |
| F3-hazirlik | F3.2 | İsim kapısı 5 adım (salt-okuma), aday başına paralel | lead | `name_check` | `web_research`, `aso_metadata` | A |  |
| F3-hazirlik | F3.3 | Kalıcı tanımlayıcılar: bundle ID, package name, dizin slug'ı, paket ... | specialist | `mobile_release` |  | K |  |
| F3-hazirlik | F3.4 | Marka platformu tek sayfa ve ses kartı (brand.entity kural paketi) | director | `brand_voice_card` | `brand_voice_check` | O |  |
| F3-hazirlik | F3.5 | Görsel kimlik: token'lar, logo, ikon, favicon; maskot kararı | lead | `brand_identity` | `image_generation` | O |  |
| F3-hazirlik | F3.6 | İletişim mimarisi: mesaj hiyerarşisi, kitle katmanları, kanal başına ton | lead | `narrative_messaging` | `positioning` | O |  |
| F3-hazirlik | F3.7 | Mod B rebrand etki analizi (9.6 adım 3, 6, 7; erteleme kuralı) | lead | `rebrand` | `aso_metadata`, `aso_audit` | O |  |
| F3-kapi | F3.8 | K3 kapı paketi + legal_registration ve tooling onay paketleri | director | `gate_package` |  | O |  |
| F3-yurutme | F3.9 | Trademark başvurusu ve ödemesi (insan) | specialist | `human_step_record` |  | Y | OP |
| F3-yurutme | F3.10 | Domain satın alma ve handle edinimi (insan) | specialist | `human_step_record` |  | Y | OP |
| F3-yurutme | F3.11 | Onaylı ses kartının kaydı (yeni markada profil brands[] kaydını insan ... | specialist | `brand_voice_card` |  | O |  |
| F3-yurutme | F3.12 | Marka metinleri yayın paketi (duyuru, landing metni) ya da Mod B ... | lead | `content_pipeline` | `aso_metadata` | O |  |
| F3-yayin | F3.13 | Onaylı paketin yayını; mağaza metadata gönderimi insan tarafından | specialist | `publish_handoff` |  | Y | G1 |

**F4 Ürün, UX ve tasarım** (Bölüm 10, `taslak`, director `appb-product-director`)

| Alt workflow | Adım | İş (kısa) | Kademe | Slot | Destek slot'ları | Profil | İnsan kapısı |
|---|---|---|---|---|---|---|---|
| F4-hazirlik | F4H.1 | PRD: gereksinim / tasarım / görev ayrımı, EARS kabul ölçütleri (10.1) | director | `requirements_spec` |  | O |  |
| F4-hazirlik | F4H.2 | Navigasyon / uygulama kabuğu / tool adlandırma (10.2) | lead | `ux_design` |  | O |  |
| F4-hazirlik | F4H.3 | Onboarding akışı ve mikro metin, kelime reframe listesi (10.3) | lead | `conversion_cro` | `ux_design` | O |  |
| F4-hazirlik | F4H.4 | Aha ekranı ve tıklanabilir prototip (10.4) | lead | `design_variants` |  | K |  |
| F4-hazirlik | F4H.5 | Aktivasyon milestone, PQL ve aktif bağlantı tanımı; event adları (10.5) | lead | `product_analytics` |  | V |  |
| F4-hazirlik | F4H.6 | Yazmayı sil: silinen sürtünme adımı (10.6) | lead | `usability_review` | `requirements_spec` | O |  |
| F4-hazirlik | F4H.7 | Tasarım sistemi ve DTCG 2025.10 token dosyası (10.7) | lead | `ux_design` | `design_system` | O |  |
| F4-hazirlik | F4H.8 | Erişilebilirlik test matrisi, WCAG 2.2 AA (10.8) | specialist | `usability_review` |  | O |  |
| F4-hazirlik | F4H.9 | Retention mekaniği ve tetik event'i (10.9) | director | `retention_mechanics` | `lifecycle_messaging`, `conversion_cro`, `product_analytics` | O |  |
| F4-hazirlik | F4H.9b | Ürün içi içerik planı: takvim, üretim hattı, iddia kontrolü, metrik ... | lead | `content_pipeline` | `localization`, `claims_check` | O |  |
| F4-hazirlik | F4H.10 | Redesign planı: parite listesi, opt-in beta, staged rollout, geri dönüş ... | director | `requirements_spec` | `mobile_release` | O |  |
| F4-hazirlik | F4H.11 | Prototip testi: C 5 kişi 60 sn aha; B ilk çıktı ≤ 5 dk; T ilk konuşmada ... | lead | `product_discovery` |  | O |  |
| F4-kapi | F4H.12 | K4 kapı paketi (ölçütler gates/K4.md'den türetilir, hash eşleşmesi) | director | `gate_package` | `independent_review` | O |  |
| F4-yurutme | F4Y.1 | Ücretli tasarım, görsel, ses ve video üretimi (varsa): budget.py ... | specialist | `image_generation` | `budget_check`, `video_production` | O | OP |
| F4-yurutme | F4Y.2 | F5 devri: PRD görevleri → features.json tohumu, tokens.json → kod ... | specialist | `implementation_plan` | `implementation` | K |  |
| F4-icerik-yayin | F4C.1 | Onaylı içerik partisini CMS'te canlıya alma (onay paketi onay paketi ... | specialist | `publish_handoff` |  | Y | G1 |

**F5 Mimari ve geliştirme** (Bölüm 11, `taslak`, director `appb-tech-director`)

| Alt workflow | Adım | İş (kısa) | Kademe | Slot | Destek slot'ları | Profil | İnsan kapısı |
|---|---|---|---|---|---|---|---|
| F5-hazirlik | F5.0 | Repo ve ortam kanıtı (salt-okuma): repo, branch, bundle ID / package ... | specialist | `architecture` | `requirements_spec` | K |  |
| F5-hazirlik | F5.1 | Mimari kararı ve ADR: yüzey, stack, backend, local-first, agentic ... | director | `architecture` |  | K |  |
| F5-hazirlik | F5.2 | AI yönlendirme ve maliyet modeli: değer etiketi, cache, kota; kullanıcı ... | lead | `llm_integration` | `unit_economics` | K |  |
| F5-hazirlik | F5.3 | Event şeması: ortak 5 event + dal seti, her event için test senaryosu ... | lead | `analytics_instrumentation` | `mobile_attribution`, `product_analytics` | K |  |
| F5-hazirlik | F5.4 | EARS ölçütlerinden features.json türetme ve uygulama planı (11.6 kural ... | lead | `implementation_plan` | `requirements_spec` | K |  |
| F5-hazirlik | F5.5 | T dizin başvuru paketi taslağı: listeleme metni, örnek prompt, tool ... | lead | `mcp_build` | `seo_geo` | K |  |
| F5-dizin | F5.D1 | İnsan başvuruyu gönderir (Claude portal, OpenAI Platform, MCP ... | specialist | `verification` |  | K | G1 |
| F5-build | F5.6 | CI, hook ve tarama yapılandırması (secret, bağımlılık, RLS testi her ... | lead | `ci_cd` |  | K | G4 |
| F5-build | F5.7 | Feature döngüsü: oturum başına tek feature, TDD, uçtan uca test, ... | lead | `implementation` |  | K |  |
| F5-build | F5.8 | Ödeme ve faturalama: C IAP + abonelik SDK + sunucu bildirimi; B Stripe ... | lead | `iap_billing` |  | K |  |
| F5-build | F5.9 | Enstrümantasyon: event'lerin kodu ve test senaryoları; T'de Langfuse izi | lead | `analytics_instrumentation` |  | K |  |
| F5-build | F5.10 | Agentic adaptörler: App Intent (C), AppFunction şeması (C Android), MCP ... | lead | `mobile_release` | `mcp_build`, `mcp_eval` | K |  |
| F5-build | F5.11 | Güvenlik denetimi (11.9 kontrol listesi) | lead | `security_review` |  | K |  |
| F5-build | F5.12 | Kod incelemesi (ayrı bağlam) | lead | `code_review` |  | K |  |
| F5-build | F5.13 | Build ve dağıtım paketi: G2 deploy/push paketi (diff, deploy planı, ... | lead | `mobile_release` |  | K |  |
| F5-dagitim | F5.14 | İnsan deploy/push ve beta binary yüklemesini yapar; agent teslim edilen ... | specialist | `verification` |  | K | G1, G2 |
| F5-dagitim | F5.15 | Aktivasyon event'i uçtan uca doğrulama ve dal ölçümleri (C kohort oranı ... | specialist | `product_analytics` | `data_profiling` | V |  |
| F5-dagitim | F5.16 | Mobil gözlemlenebilirlik: crash, ANR, crash-free oran; Mod B'de Play ... | specialist | `mobile_observability` |  | K |  |
| F5-kapi | F5.17 | K5 kapı paketi: türetilmiş ölçütler, kanıt linkleri, hash eşleşmesi | director | `gate_package` | `independent_review` | O |  |

**F6 Lansman hazırlığı: görünürlük, listeleme ve uyum** (Bölüm 12, `taslak`, director `appb-growth-director`)

| Alt workflow | Adım | İş (kısa) | Kademe | Slot | Destek slot'ları | Profil | İnsan kapısı |
|---|---|---|---|---|---|---|---|
| F6-hazirlik | F6.1a | ASO tarama (herkese açık mağaza ve web verisi): keyword adayları, rakip ... | lead | `aso_audit` |  | A |  |
| F6-hazirlik | F6.1b | Keyword haritası, locale başına metadata, CPP/CSL eşlemesi, istem ... | lead | `aso_metadata` | `aso_audit` | V |  |
| F6-hazirlik | F6.2 | Metadata ve listing limit, tekrar, yasak ifade, rakip adı kontrolü ... | specialist | `aso_audit` | `store_compliance` | A |  |
| F6-hazirlik | F6.3 | Mağaza kreatifi: screenshot seti, preview brief'i, creative asset, ... | lead | `image_generation` | `video_production` | O |  |
| F6-hazirlik | F6.4 | Web, SEO, GEO: landing, programatik sayfalar (C), ... | lead | `seo_geo` | `narrative_messaging` | A |  |
| F6-hazirlik | F6.5 | Tool listeleme paketi ve 10 satırlık kontrol listesi; Verified sinyali ... | lead | `mcp_build` | `narrative_messaging`, `agent_distribution`, `mcp_eval` | K |  |
| F6-hazirlik | F6.6 | Uyum checklist'i U1-U15, satır başına kanıt | lead | `store_compliance` | `gate_package`, `security_review`, `privacy_compliance`, `claims_check`, `legal_review` | O |  |
| F6-hazirlik | F6.7 | Lifecycle araç seçimi, teslim edilebilirlik D1-D6, push izin anı, ... | lead | `lifecycle_messaging` | `push_orchestration`, `support_ops` | O |  |
| F6-hazirlik | F6.8 | Kreatif ve içerik bankası: hook bankası (C), kavram matrisi, kanıt ... | lead | `content_pipeline` | `brand_voice_card`, `brand_voice_check`, `humanize`, `social_content`, `ad_creative` | O |  |
| F6-hazirlik | F6.9 | Ölçüm hazırlığı M1-M7: export şablonları, event görünürlüğü, GSC, SOV ... | specialist | `analytics_instrumentation` | `seo_geo`, `data_connection`, `product_analytics` | K |  |
| F6-hazirlik | F6.10 | Yerelleştirme: locale haritası, terim sözlüğü, metadata, uygulama içi ... | lead | `localization` | `brand_voice_card`, `aso_metadata`, `aso_audit` | O |  |
| F6-kapi | F6.11 | K6 kapı paketi ve G1 onay paketi taslağı (approval.md: metin, görsel, ... | director | `gate_package` | `independent_review` | O |  |
| F6-yurutme-gonderim | F6.12 | İnsan gönderir: ASC metadata/CPP/creative asset/IAP+event, Play Console ... | director | `human_step_record` |  | Y | G1 |
| F6-yurutme-gonderim | F6.13 | Gönderim sonrası salt-okuma doğrulama: listing canlı mı, metin onaylı ... | specialist | `aso_audit` |  | A |  |
| F6-yurutme-deploy | F6.14 | Landing/site deploy (G2 onay paketiyle insan) ve canlı doğrulama | specialist | `site_audit_fix` |  | K | G2 |
| F6-yurutme-baglanti | F6.15 | Kalıcı salt-okuma veri bağlantısı, ASC hariç (RevenueCat MCP read-only, ... | specialist | `data_connection` | `ci_cd`, `mcp_build` | V | G4 |

**F7 Lansman ve ilk dağıtım** (Bölüm 13, `taslak`, director `appb-growth-director`)

| Alt workflow | Adım | İş (kısa) | Kademe | Slot | Destek slot'ları | Profil | İnsan kapısı |
|---|---|---|---|---|---|---|---|
| F7-hazirlik | F7.1 | Lansman planı: kanal kural tablosu (13.2), dal başına ilk dağıtım ... | director | `gtm_launch_plan` |  | O |  |
| F7-hazirlik | F7.2 | Organik içerik taslakları: C slideshow + kısa video, B vaka/teknik ... | lead | `content_pipeline` | `humanize`, `social_content`, `image_generation`, `video_production` | O |  |
| F7-hazirlik | F7.3 | İçerik takvimi ve kadans (v1 §9.5); tekrar planı (hook ve ilk slayt ... | lead | `social_content` |  | O |  |
| F7-hazirlik | F7.4 | Lansman kanalı taslakları: PH listing ve ilk yorum, Show HN başlık ve ... | lead | `gtm_launch_plan` | `narrative_messaging`, `community_creators` | O |  |
| F7-hazirlik | F7.5 | İlk dağıtım yürütme planı (dal başına) | director | `gtm_launch_plan` |  | O |  |
| F7-hazirlik | F7.6 | Topluluk kanalı açılış kontrolü (eşik) ve moderasyon kuralları | specialist | `community_creators` |  | O |  |
| F7-hazirlik | F7.7a | Herkese açık yorum taraması: tema etiketi ve kriz tetikleyici kontrolü | lead | `store_reviews` | `aso_audit` | A |  |
| F7-hazirlik | F7.7b | Yorum döngüsü (export): tema etiketi, yanıt taslakları (Play 350 ... | lead | `store_reviews` | `aso_audit` | V |  |
| F7-yurutme-yayin | F7.9 | Onaylı paketin yayını: slot:publish_handoff (onaylı paketten ... | specialist | `publish_handoff` |  | Y | G1 |
| F7-yurutme-yayin | F7.10 | Onaylı yorum yanıtlarını insan girer (ASC, Play Console); agent ... | specialist | `human_step_record` |  | Y | G1 |
| F7-yurutme-yayin | F7.11 | Yayın sonrası salt-okuma izleme: gönderi canlı mı, platform etiketi ... | specialist | `channel_analytics` |  | V |  |
| F7-yurutme-harcama | F7.12 | ad_spend kalemleri: micro creator ödemesi (C), Reddit Ads (gerekirse); ... | director | `human_step_record` |  | Y | AA |
| F7-kapi | F7.8 | Lansman raporu ve K7 kapı paketi | director | `report_writing` | `gate_package`, `independent_review`, `product_analytics` | O |  |

**F8 Büyüme motoru** (Bölüm 14, `taslak`, director `appb-growth-director`)

| Alt workflow | Adım | İş (kısa) | Kademe | Slot | Destek slot'ları | Profil | İnsan kapısı |
|---|---|---|---|---|---|---|---|
| F8-plan | F8.1 | Kanal planı ve birim ekonomi modeli (CPI, RPD, D60, tahmini LTV ... | director | `paid_ads` | `positioning`, `unit_economics`, `mobile_attribution` | O |  |
| F8-plan | F8.2 | Paid edinim kurgusu: C Meta merdiveni + Apple Ads (CPP eşli); B TLA + ... | lead | `paid_ads` | `analytics_instrumentation` | O |  |
| F8-plan | F8.3 | Kreatif kavram matrisi ve haftalık kota | lead | `ad_creative` |  | O |  |
| F8-plan | F8.4 | Referral ve paylaşım ekranı tasarımı (C); workspace daveti (B); ... | lead | `referral_program` |  | O |  |
| F8-plan | F8.5 | Lifecycle akışları: C push + winback + In-App Events; B ... | lead | `lifecycle_messaging` | `push_orchestration`, `conversion_cro` | O |  |
| F8-plan | F8.6 | Destek ve müşteri başarısı planı (yardım merkezi, SLA, etiket ... | lead | `support_ops` | `store_reviews` | O |  |
| F8-plan | F8.7 | PR ve topluluk planı (basın sırası, kanal açılış kapıları) | lead | `gtm_launch_plan` | `narrative_messaging`, `community_creators` | O |  |
| F8-plan | F8.8 | Satış hattı: PQL tanımı, demo, POC/FDE, güvenlik anketi kütüphanesi, ... | director | `b2b_sales` | `b2b_outbound`, `llm_integration`, `legal_review` | O |  |
| F8-plan | F8.9 | Marketplace ve partnerlik planı (eşik, ücret, inceleme süresi, başvuru ... | lead | `positioning` | `seo_geo`, `agent_distribution`, `mcp_build`, `mcp_eval` | O |  |
| F8-uretim | F8.10 | İçerik ve paket üretimi: kreatif varyantlar, lifecycle metinleri, ... | lead | `content_pipeline` | `brand_voice_card`, `brand_voice_check`, `image_generation`, `video_production`, `ad_creative`, `claims_check` | O |  |
| F8-yayin | F8.Y1 | İnsan reklamı yükler ve bütçeyi açar (agent yazmaz); ad_spend olayı ... | specialist | `human_step_record` |  | Y | AA |
| F8-yayin | F8.Y2 | Organik ve PR yayını: slot:publish_handoff (onaylı paketten zamanlayıcı ... | specialist | `publish_handoff` |  | Y | G1 |
| F8-yayin | F8.Y3 | Lifecycle akışını insan canlıya alır (onaylı şablondan) | specialist | `human_step_record` |  | Y | G1 |
| F8-yayin | F8.Y4 | Outbound gönderimi insan yapar | specialist | `human_step_record` |  | Y | G1 |
| F8-dongu | F8.11 | Haftalık performans okuma ve yorgunluk sinyali (export → düşük ... | specialist | `channel_analytics` | `paid_media_audit`, `data_profiling` | V |  |
| F8-dongu | F8.12 | Ölçek, durdurma ve bütçe değişikliği önerisi (72 saat kuralı, merdiven ... | lead | `paid_ads` | `paid_media_audit` | O |  |
| F8-kapi | F8.13 | K8 kapı paketi | director | `gate_package` | `independent_review`, `unit_economics` | O |  |

**F9 Ölçüm, öğrenme ve portföy kararı (haftalık döngü + aylık portföy)** (Bölüm 15, `taslak`, director `appb-growth-director`)

| Alt workflow | Adım | İş (kısa) | Kademe | Slot | Destek slot'ları | Profil | İnsan kapısı |
|---|---|---|---|---|---|---|---|
| F9-veri | F9.1 | Export kontrolü ve MANIFEST (manuel) ya da elle tetiklenen API toplama ... | specialist | `data_profiling` | `data_connection` | V |  |
| F9-analiz | F9.2 | Yorum ve destek etiketlemesi (%30 kuralı adayı) | lead | `store_reviews` | `independent_review`, `aso_audit` | V |  |
| F9-analiz | F9.3 | Pazartesi tablosu (dal şablonu) ve tutarlılık hesabı | specialist | `kpi_report` | `product_analytics` | V |  |
| F9-analiz | F9.4 | Tek funnel düşüşü seçimi ve deney önerisi | lead | `experiment_design` | `metric_loop` | O |  |
| F9-analiz | F9.5 | Marka satırları: GSC branded, mağaza markalı arama; ayın ilk haftası AI ... | specialist | `seo_geo` | `web_research` | A |  |
| F9-kapi | F9.6 | K9 kapı paketi | director | `gate_package` | `independent_review` | O |  |
| F9-deney-yurutme | F9.Y1 | İnsan flag ya da kampanya değişikliğini uygular (rollout, kill, yeni ... | specialist | `human_step_record` |  | Y | AA |
| F9-deney-yurutme | F9.7 | Deney durumu güncellemesi (insan kararından sonra) ve sonraki hafta ... | specialist | `experiment_design` |  | O |  |
| F9-aylik | F9.8 | Mod B teşhis puan kartının aylık yeniden skorlanması | lead | `audit_360` | `unit_economics`, `product_analytics` | V |  |
| F9-aylik | F9.9 | Aylık K8 skor serisi, karar matrisi önerisi, kill switch ve agent ekip ... | director | `stress_test` | `report_writing`, `unit_economics`, `data_report` | O |  |
| F9-kapi-aylik | F9.10 | K9P kapı paketi | director | `gate_package` |  | O |  |
| F9-sunset-hazirlik | F9.11 | Sunset planı ve onay paketleri (S1-S9) | director | `sunset_plan` | `approval_package`, `narrative_messaging`, `lifecycle_messaging`, `privacy_compliance`, `legal_review`, `consumer_subscription_law` | O |  |
| F9-sunset-duyuru | F9.Y2 | İnsan sunset duyurusunu yayınlar (S3) | specialist | `human_step_record` |  | Y | G1 |
| F9-sunset-yurutme | F9.Y3 | S4 satış durdurma | specialist | `human_step_record` |  | Y | G2 |
| F9-sunset-yurutme | F9.Y4 | S5 yenileme kapatma ve iade | specialist | `human_step_record` |  | Y | G2 |
| F9-sunset-yurutme | F9.Y5 | S6 veri silme (KVKK/GDPR) | specialist | `human_step_record` |  | Y | G2 |
| F9-sunset-yurutme | F9.Y6 | S7 mağaza ve dizinlerden kaldırma | specialist | `human_step_record` |  | Y | G2 |
| F9-sunset-yurutme | F9.Y7 | S8 alan adı ve hesapların durumu | specialist | `human_step_record` |  | Y | G2 |
| F9-kapanis | F9.12 | Kapanış raporu, state güncellemesi ve ders adayı | specialist | `lesson_capture` | `report_writing` | O |  |

### E.5 Boşlukların kapanışı

v2 tasarımındaki skillset adayları (`durum: yok` yetenekler) plugin'de bileşen oldu; liste ve olgunlukları Bölüm 21.8'dedir. Birincil adımı olan v2 adayının plugin karşılığı: `app-audit-360` → `slot:audit_360` (F1B.2, F9.8); `app-builder-init`, `tk_check` ve `derive_criteria.py` → F0 iç slot'ları (`scope_exit`, `state_update`, `target_proof`, `classification`, `consistency_check`, `gate_package`) ve `appbuilder_init.py`, `tk_check.py`, `gate.py`; `app-data-connect` → `slot:data_connection`; `retention-mechanics-design` → `slot:retention_mechanics`; `agent-native-distribution` → `slot:agent_distribution`.

### E.6 Erişim ve doğrulanmamış bağlar

v2'deki çalışma alanına bağlı (`alan_bazli`) yetenek listesi plugin'de yoktur. Bir slot'un hangi bağla yürüyeceği çalışma anında `toolmap.py resolve` ile belirlenir: overlay, profil, varsayılan, fallback sırasıyla ilk erişilebilir aday kullanılır (Bölüm 21.1). Kişisel bağların ve OAuth bekleyen connector'ların erişimi kullanıcının ortamına bağlıdır; erişilemeyen bağ sessizce atlanmaz, fallback progress.md'de görünür. Açık doğrulama satırları 22.4'tedir.

