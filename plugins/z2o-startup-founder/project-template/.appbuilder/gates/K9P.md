# K9P AYLIK PORTFÖY: ölçek, bakım, pivot ya da öldür kapısı

<!-- Generated from .appbuilder/gates/K9P.yaml by tools/convert_ops.py; edit the YAML, not this file. -->

| alan | değer |
|---|---|
| kapı | K9P (AYLIK PORTFÖY) |
| faz | F9 |
| playbook bölümü | 15.7 |
| mod | A, B |
| karar veren | insan |
| onay paketi | `gates/K9P-{date}.md` |
| sıklık | aylik |
| portföy kararları | olcek, kurtar, bakim, pivot, oldur |
| ön koşul ölçütleri (Ek H) | K5.event |

## Amaç

Ayda bir, K8 ölçütlerinin aylık skor serisine ve yeniden skorlanmış teşhis puan kartına bakarak portföy kararını (ölçek, bakım, pivot, öldür) önceden yazılmış kriterlerle vermek; öldür ya da pivot kararında 15.8 sunset protokolünü onay paketleriyle başlatmak. K9P bir faz kapısı değil, F9 içinde aylık koşan karar kapısıdır (eski F10). Ayrıntı: Bölüm 15.7-15.8, 7.7.

## Ölçütler

| id | ölçüt | dal | mod | koşul | ön koşul | kaynak | sorgu | min_orneklem | pencere | tip | karar veren | kontrol | eşik |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K9P.seri | K8 ölçütlerinin aylık skor serisi güncel; pencere bekleyen ölçütler bu ay yeniden denendi | C, B, T | A, B | - | kayit:K8.* | F9/portfoy-karari-{month}.md seri tablosu, state.json criteria geçmişi | dala uyan her K8 ölçütü için bu ayın PASS, CONCERNS, NOT_ASSESSED ya da FAIL değeri ve kanıt yolu; ay içinde K9 kaydı sayısı | dala uyan K8 ölçütlerinin tamamı; ay içinde ≥ 3 K9 kaydı (sentez) | takvim ayı | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (RT 10) |
| K9P.puan_karti | Teşhis puan kartı (7.2) bu ay yeniden skorlandı; ağırlıklı skor trendi yazılı | C, B, T | A, B | - | K1B.kaynak | F9/puan-karti-{month}.md | 11 boyut kaynaklı ve tarihli; metrik: puan_karti_skoru ve önceki aylarla fark | 11 boyut | takvim ayı | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (7.2, aud §10) |
| K9P.oldur_kriteri | Önceden yazılmış öldür ve pivot kriterleri bu ay kontrol edildi, sonucu yazılı | C, B, T | A, B | - | - | F1/karar.md ya da F1/firsat-degerlendirme.md kill bölümü, F9/portfoy-karari-{month}.md | her kriter için ölçülen değer, eşik, sonuç (tetiklendi ya da tetiklenmedi) | tüm kriterler | kriterin kendi penceresi | ayri_baglam (appb-gate-reviewer) | ajan | - | sentez (aud §8 eşikleri öneri, insan onayı) |
| K9P.karar | Portföy kararı (olcek, kurtar, bakim, pivot, oldur) 15.7 matrisi (7.7'nin aylık uygulaması) ve ölçek kuralıyla tutarlı | C, B, T | A, B | - | K9P.seri, K9P.puan_karti, K9P.oldur_kriteri | F9/portfoy-karari-{month}.md, appb-gate-reviewer raporu | ölçek önerisi yalnız iki ardışık ay dala uyan tüm K8 karar ölçütleri PASS ise; kurtar, bakım, pivot ve öldür 15.7 satırına referanslı | 1 karar | takvim ayı | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (outline (c), aud §8) |
| K9P.sunset | Karar öldür ya da pivot ise 15.8 sunset planı ve her geri dönüşsüz adım için G1 ya da G2 onay paketi listesi var | C, B, T | A, B | F9/portfoy-karari-{month}.md#karar=oldur veya F9/portfoy-karari-{month}.md#karar=pivot | K9P.karar | F9/sunset-plani.md | adım listesi (duyuru, satış durdurma, iade, veri dışa aktarma ve silme, mağaza ve dizinden kaldırma, alan adı ve hesaplar; B'de sözleşme ve EU Data Act) ve her geri dönüşsüz adımda paket yolu ve UYARI (geri dönüşsüz) satırı | tüm adımlar | karar tarihi | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (15.8) |
| K9P.ajan_metrik | Agent ekibi metrikleri raporu bu ay yazıldı | C, B, T | A, B | - | - | reports/{month}-agent-metrikleri.md | Bölüm 4.7 metriklerinin tamamı satır olarak var; kapı başına insan süresi ve sessiz fallback dahil | 1 rapor | takvim ayı | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (4.7) |
| K9P.C.ltv_cac | Gerçek LTV/CAC > 3 | C | A, B | - | K8.C.d60 | RevenueCat kohort geliri, reklam ve edinim maliyeti | metrik: ltv_cac | 12 ay olgun kohort | 12 ay | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (v1 §8.7, §12.4; dış kanıt yok, v1 "standart") |

## Değerlendirme kuralları

| id | PASS | CONCERNS | FAIL | NOT_ASSESSED |
|---|---|---|---|---|
| K9P.seri | Tüm satırlar dolu, pencere bekleyenler denendi | K9 kaydı 2 (bir hafta atlandı) | Satır eksik ya da K9 kaydı ≤ 1 | on_kosul: ilgili K8 ölçütü hiç değerlendirilmedi (kayıt yok) |
| K9P.puan_karti | 11 boyut tamam, trend yazılı | NOT_ASSESSED boyut 1-2 | NOT_ASSESSED ≥ 3 ya da kaynaksız puan | Mod A'da ilk ay: taban çizgisi yazılır, trend NOT_ASSESSED (pencere) |
| K9P.oldur_kriteri | Tüm kriterler ölçüldü | Bir kriter ölçülemedi, gerekçeli | Ölçülmedi | Kullanılmaz |
| K9P.karar | appb-gate-reviewer PASS | appb-gate-reviewer WARN (ör. bakım kararı, gelir medyan civarında ama trend tek ay) | appb-gate-reviewer FAIL: karar kurala aykırı (ör. tek ay PASS ile ölçek) | on_kosul |
| K9P.sunset | Plan ve paket listesi tam | Bir adımın hukuki dayanağı araştırma bekliyor (18.6, envanter boşluğu 9); adım karar kuralı yapılmadı | Plan yok ya da geri dönüşsüz adımda paket yok | uygulanmaz (karar ölçek ya da bakım) |
| K9P.ajan_metrik | Rapor tam | Okuma token'ı elle yazılamadı (otomatik dışa aktarım yolu doğrulanmadı) | Rapor yok | Kullanılmaz |
| K9P.C.ltv_cac | > 3 | 2-3 | < 2 | pencere: 12 ay kohort yok |

## Kapı sonucu

K9P'de kapı sonucu ile portföy kararı ayrı tutulur. Kapı sonucu (`geç`, `netleştir`, `durdur`) paketin karar vermeye yeterli olup olmadığını söyler; portföy kararı (`olcek`, `kurtar`, `bakim`, `pivot`, `oldur`) K9P.karar ölçütünün içeriğidir. Eşleme: `geç` + `olcek` ya da `bakim` → F9 döngüsü sürer (ölçekte F8 bütçe tavanları yeniden yazılır, `ad_spend` onay paketiyle); `geç` + `kurtar` → Mod B yeniden girişi, faz 7.8 kuralıyla seçilir (Ek H.3 ön koşulları); `geç` + `pivot` → yeni hipotez Mod A ile Bölüm 6, eski app 15.8 ya da bakım; `durdur` + `oldur` → `state.status = sunset`, 15.8 yürütme alt workflow'ları (her adım G1 ya da G2, `UYARI (geri dönüşsüz)`). Ölçek kuralı (outline (c)): iki ardışık ay dala uyan tüm K8 karar ölçütleri PASS. Bakım kuralı: C'de gelir launch'tan 12 ay sonra medyan civarında (yaklaşık 72 USD/ay, RevenueCat, v1 §2.2) ve trend düz.

- `gec`: F9-portfoy-yurutme (karara göre dal)
- `netlestir`: eksik seri ya da kanıt; sonraki haftanın K9'una eklenir
- `durdur`: state.status = sunset; F9-sunset-hazirlik (S9 sonunda stopped)

## Bağımlılıklar

- Ön koşul: ay içinde K9 döngüsü koştu (kayıt bağımlılığı, PASS şartı yok).
- Ölçüt düzeyinde: K9P.seri → `kayit:K8.*` (dala uyan her K8 ölçütünün en az bir değerlendirme kaydı olması yeterli, PASS şartı yok); K9P.puan_karti → K1B.kaynak (yalnız Mod B, taban çizgisi); K9P.C.ltv_cac → K8.C.d60. Kapı içi: karar → seri, puan_karti, oldur_kriteri; sunset → karar.
- Bu kapıya bağlı: yok (döngünün son kapısı).
