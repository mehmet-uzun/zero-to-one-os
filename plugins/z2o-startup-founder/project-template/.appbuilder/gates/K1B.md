# K1B TEŞHİS: mevcut app teşhis kapısı (Mod B)

<!-- Generated from .appbuilder/gates/K1B.yaml by tools/convert_ops.py; edit the YAML, not this file. -->

| alan | değer |
|---|---|
| kapı | K1B (TEŞHİS) |
| faz | F1-B |
| playbook bölümü | 7 |
| mod | B |
| karar veren | insan |
| onay paketi | `gates/K1B-{date}.md` |
| sıklık | - |
| portföy kararları | - |
| ön koşul ölçütleri (Ek H) | - |

## Amaç

Yayındaki ürünün 11 boyutlu puan kartını kaynaklı ve tarihli üretmek, karar matrisi sonucunu (kurtar, yeniden kur, öldür ya da pivot, bakım) ve yeniden giriş fazını 7.8 kuralıyla seçmek. Kaynaklar arası tutarsızlık ön koşul değildir; veri altyapısı boyutunun puanıdır (RT 5). Faz salt-okumadır. Ayrıntı: Bölüm 7.

## Ölçütler

| id | ölçüt | dal | mod | koşul | ön koşul | kaynak | sorgu | min_orneklem | pencere | tip | karar veren | kontrol | eşik |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K1B.veri_paketi | Dalın zorunlu veri paketi F1/raw/ altında ya da salt-okuma bağlantıyla mevcut, aralık ≥ 90 gün | C, B, T | B | mode = B | K0.hedef, K0.veri_modu | F1/raw/MANIFEST.md | zorunlu dosya listesi (7.1 dal tablosu) tam; aralık sütunu ≥ 90 gün; sha256 MANIFEST ile eşleşiyor | dal zorunlu dosyalarının tamamı | ≥ 90 gün | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (7.1) |
| K1B.kaynak | 11 boyutun her biri kaynaklı ve tarihli puanlandı | C, B, T | B | mode = B | K1B.veri_paketi | F1/teshis-puan-karti.md | 11 satırda kaynak dosya, pencere, okuma tarihi, etiket dolu; NOT_ASSESSED boyut sayısı | 11 boyut | teknik 28 gün; funnel ve gelir ≥ 90 gün; retention ≥ 3 aylık kohort | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (aud §1) |
| K1B.veri | Kaynak uyumsuzluğu varsa veri boyutu 0 ve yeniden giriş haritasında | C, B, T | B | mode = B | K1B.kaynak | F1/teshis-puan-karti.md, F1/karar.md | metrik: kaynak_farki; zorunlu çiftlerde fark > %10 ise boyut 11 = 0 ve karar.md aday tablosunda | dal zorunlu çiftlerinin tamamı | aynı pencere, PT ve UTC gün sınırı hizalı | ayri_baglam (appb-gate-reviewer) | ajan | - | sentez (aud §1, eşik öneri) |
| K1B.karar | Karar matrisi sonucu yazılı: kurtar, yeniden_kur, oldur_pivot ya da bakim | C, B, T | B | mode = B | K1B.kaynak | F1/karar.md, appb-gate-reviewer raporu | karar alanı dört değerden biri; 7.7 sırasıyla ilk eşleşen satıra referans; dayanaklar puan kartı satırlarına bağlı | 1 karar | teşhis tarihi | ayri_baglam (appb-gate-reviewer) | ajan | - | sentez (aud §8, kullanıcı kalibrasyonu) |
| K1B.reentry | Yeniden giriş fazı 7.8 kuralıyla seçildi; Ek H ön işleri listelendi | C, B, T | B | mode = B | K1B.karar | F1/karar.md, state.json | adaylar (puan ≤ 1), ağırlık, eşitlik, bloklayıcı istisna, F2 hızlı kontrol adımları yazılı; state.reentry_phase script yeniden hesabıyla aynı; Ek H ön işleri listeli | 1 | teşhis tarihi | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (7.8, RT 13) |

## Değerlendirme kuralları

| id | PASS | CONCERNS | FAIL | NOT_ASSESSED |
|---|---|---|---|---|
| K1B.veri_paketi | Paket tam, aralık ≥ 90 gün, hash eşleşiyor | Paket tam; "varsa ekle" dosyalarından biri yok ya da aralık 90-179 gün (retention eğrisi için 180 önerilir) | Zorunlu dosya eksik ya da aralık < 90 gün | Kullanılmaz (eksik dosya FAIL'dir, tahminle doldurulmaz) |
| K1B.kaynak | 11 boyut kaynaklı; NOT_ASSESSED 0 | NOT_ASSESSED 1-2 boyut, gerekçeli (boyut 11 en çok 1) | NOT_ASSESSED ≥ 3 ya da kaynaksız puan satırı | on_kosul |
| K1B.veri | Fark ≤ %10 ya da fark > %10 iken boyut 11 = 0 ve aday tablosunda | Fark %5-10 ve boyut 11 = 1 yazılı | Fark > %10 ama boyut 11 > 0 ya da aday tablosunda yok | on_kosul |
| K1B.karar | appb-gate-reviewer PASS: karar ilk eşleşen satırla tutarlı | appb-gate-reviewer WARN (dayanak satırlarından biri CONCERNS) | appb-gate-reviewer FAIL: karar eşleşen satırla çelişiyor | on_kosul |
| K1B.reentry | Yeniden hesap aynı, ön işler listeli | Eşitlikte aynı faza iki boyut yazıldı ve kapsam notu var | Hesap farklı ya da Ek H ön işleri eksik | on_kosul |

## Kapı sonucu

Genel eşleme Ek C.3. K1B'ye özgü: karar `oldur_pivot` ise öneri `durdur` ya da pivot (pivot yeni hipotezle Mod A Bölüm 6'dan girer; eski app 15.8 sunset ya da bakım). Sonrası: `geç` → `state.reentry_phase` (seçilen faz F2 değilse önce 30 dakikalık F2 hızlı kontrolü, K2.B_mod.hizli). Bkz. Bölüm 7.8.

- `gec`: state.reentry_phase (F2 değilse önce 30 dk hızlı konum kontrolü)
- `netlestir`: eksik ölçütün adımına dön (çoğunlukla F1B.0: veri paketi)
- `durdur`: state.status = stopped; F9/portfoy-karari-{month}.md; oldur ise 15.8 sunset

## Bağımlılıklar

- Ön koşul kapı: K0 `geç`. Ölçüt düzeyinde: K1B.veri_paketi → K0.hedef, K0.veri_modu.
- Kapı içi zincir: veri_paketi → kaynak → veri, karar → reentry.
- Bu kapıya bağlı: K2.B_mod.hizli → K1B.karar; K3.B_mod.rebrand → K1B.veri_paketi; K9P.puan_karti → K1B.kaynak (Mod B taban çizgisi).
