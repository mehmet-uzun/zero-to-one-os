<!-- z2o-startup-founder event şeması şablonu (F5.3, F5.9; slot analytics_instrumentation, C dalında mobile_attribution
desteği). Event adları ve parametreleri burada tek tanımdır ve metrik sözlüğüne bağlanır. Aktivasyon event'inin adı
F4/aktivasyon.md'deki adla birebir aynıdır. Her event için bir test senaryosu yazılır; event test panelinde görülmeden
kuruldu sayılmaz. Dala uymayan tablo silinir; köşeli parantezli alanların hepsi doldurulur. -->
# Event şeması: [app adı]

- Tarih: [YYYY-MM-DD] · Faz: F5 · Kapı: K5 · Dal: [C / B / T] · Mod: [A / B] · Durum: [taslak / onay_bekliyor / onayli]

- Aktivasyon event'i (F4/aktivasyon.md, birebir): [event adı]
- Analitik ve test paneli: [araç ve panel; örneğin analitik debug görünümü, canlı event akışı, iz aracı]
- Adlandırma kuralı: küçük harf, alt çizgi, geçmiş zaman ya da durum adı; parametre adları aynı kuralla
- Kişisel veri: event parametrelerinde e-posta, ad, serbest metin yok; kimlikler takma ad

## Dal C: çekirdek beş event (ilk commit)

| Event | Parametre | Reklam ağına gider | Kullanım | Test senaryosu | Görüldüğü panel ve tarih | Durum |
|---|---|---|---|---|---|---|
| app_installed | kaynak, kampanya | evet (install) | Düşük bütçede optimizasyon | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |
| onboarding_complete | cevaplar (persona, hedef) | evet (nitelikli kurulum) | Orta bütçede optimizasyon basamağı | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |
| first_meaningful_action | aksiyon tipi, süre | hayır (iç metrik) | Aktivasyon; referral tetiği | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |
| trial_started | plan, fiyat | evet (StartTrial) | Paywall testi | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |
| purchase | revenue, currency, plan | evet (Purchase + value) | Değer optimizasyonu; LTV | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |

İç event'ler (ürüne göre): [paywall_view, share_screen_sent, streak_freeze_used, push_opened, day_n_return ya da "yok"]

## Dal B: ek event seti

| Event | Parametre | Kullanım | Test senaryosu | Görüldüğü panel ve tarih | Durum |
|---|---|---|---|---|---|
| activated | workspace_id, aktivasyon tanımı sürümü, süre | Aktivasyon oranı, time-to-value | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |
| pql | workspace_id, tetik | Satışa devir ya da lifecycle tetiği | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |
| workspace_invite | workspace_id, davet sayısı | Ekip değeri | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |
| seat_added | workspace_id, koltuk sayısı, plan | Genişleme, NRR | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |
| credit_consumed | workspace_id, birim, miktar, maliyet | Kullanım faturası, AI marjı | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |

- Aktivasyon tanımı (F4): [tanım]
- PQL tanımı (ilk sürüm): [tanım]

## Dal T: ek event seti

| Event | Parametre | Kullanım | Test senaryosu | Görüldüğü panel ve tarih | Durum |
|---|---|---|---|---|---|
| connection_added | host, auth türü | Kurulum ve aktif bağlantı | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |
| tool_call | tool adı, host, süre, başarı, meter birimi | Aktivasyon, kullanıcı başı çağrı, faturalama | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |
| tool_error | tool adı, hata sınıfı, host | Tool hata oranı | [senaryo] | [panel, YYYY-MM-DD] | [bekliyor / görüldü] |

## Ürüne özgü event'ler

| Event | Parametre | Kaynak (PRD ölçütü, retention mekaniği, içerik planı) | Test senaryosu | Durum |
|---|---|---|---|---|
| [event] | [parametreler] | [kaynak] | [senaryo] | [bekliyor / görüldü] |

## Atıf (C dalı, mobile-attribution yöntemi)

- İzin anı ve metni (iOS izleme izni): [an ve metin; dal C değilse "uygulanmaz"]
- Dönüşüm değeri eşlemesi: [kaba ve ince değerlerin event'lere eşlemesi]
- Reklam ağına giden event'ler ve test sonucu: [ağ, event, test görünümü, sonuç]
- MMP kararı: [şimdilik yok ve nedeni / var ve nedeni]

## Metrik sözlüğü bağı

| Metrik (.appbuilder/metrics.yaml) | Kullandığı event'ler |
|---|---|
| [metrik kimliği] | [event adları] |

## Açık noktalar

- [yoksa "yok"]

## Bağlı kapı ölçütleri

- K5.event: Dalın aktivasyon event'i (C first_meaningful_action, B activated, T başarılı tool_call) test panelinde uçtan uca görülüyor
- K5.B.aktivasyon: Aktivasyon ve PQL tanımı yazılı ve 10.5 ile tutarlı
- K5.T.hata: Tool hata oranı ölçülüyor
