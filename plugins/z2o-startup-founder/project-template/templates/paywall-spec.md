<!-- z2o-startup-founder ödeme ve paywall şablonu (F5.8, slot iap_billing, yöntem iap-billing; çıktı F5/odeme-uygulamasi.md).
Önce spesifikasyon bölümleri, sonra uygulama raporu doldurulur. Plan, fiyat ve ürün kimlikleri F2 monetizasyon
hipotezinden gelir ve kodda yapılandırmadan okunur. Entitlement'ı yalnız sunucu açar. Mağaza konsolunda ürün ve fiyat
oluşturma insan adımıdır; fiyat değişikliği her zaman sorulur. Dala uymayan bölüm silinir; köşeli parantezli alanların
hepsi doldurulur. -->
# Ödeme ve paywall: [app adı]

- Tarih: [YYYY-MM-DD] · Faz: F5 · Kapı: K5 · Dal: [C / B / T] · Mod: [A / B] · Durum: [taslak / onay_bekliyor / onayli]
- Kaynak: F2/monetizasyon-hipotezi.md, F4/prd.md (paywall yeri), F5/mimari.md (ödeme ADR'ı), F5/event-semasi.md

## 1. Planlar ve ürün kimlikleri

| Plan | Ürün kimliği (yapılandırma anahtarı) | Tür | Süre | Deneme | Fiyat kaynağı | Entitlement |
|---|---|---|---|---|---|---|
| [plan] | [anahtar] | [abonelik / consumable / lifetime / usage] | [süre] | [gün ya da yok] | [mağaza yerel fiyatı / Stripe fiyat sürümü] | [entitlement adı] |

## 2. Paywall (dal C)

- Model: [hard / soft / zirve anı / dakika başı] · F2 kararıyla tutarlı mı: [evet / hayır ve neden]
- Yer ve tetik: [ekran ve an]
- Başlık ve metin: [metin; sağlık, kesinlik, garanti iması yok]
- Sosyal kanıt: [gerçek veriyle cümle ya da "yok"]
- Fiyat gösterimi: mağazanın yerel fiyat dizgisinden; metinde sabit fiyat yok
- İkincil yol: [kapat, sonra hatırlat ya da yok]
- Geri yükleme ve abonelik yönetimi bağlantısı: [ekran ve yer]

## 3. Sunucu ve entitlement

| Olay | Kaynak (sunucu bildirimi, webhook) | Entitlement etkisi | Test |
|---|---|---|---|
| Satın alma | [kaynak] | [aç] | [test kimliği] |
| Yenileme | [kaynak] | [uzat] | [test kimliği] |
| Ödeme sorunu, ek süre | [kaynak] | [koru ya da kapat] | [test kimliği] |
| Süre bitimi | [kaynak] | [kapat] | [test kimliği] |
| İade ya da iptal edilen işlem | [kaynak] | [kapat] | [test kimliği] |

## 4. Dal B ve T

- Dal B: [Stripe abonelik tabanı, kullanım ya da credit katmanı, deneme, iade, SCA; her abonelikte price_version alanı; mobil eşlikçi kuralı]
- Dal T: [abonelik tabanı ve kullanım aşımı; faturalanan her tool_call için meter event; ödeme kendi web hesabında, OAuth ile bağlı; dizin içinde yükseltme tanıtımı yok]

## 5. Event'ler

| Event | Parametre | Gönderildiği yer | Test sonucu |
|---|---|---|---|
| paywall_view | [parametreler] | [analitik] | [bekliyor / görüldü] |
| trial_started | plan, fiyat | [analitik ve reklam ağı] | [bekliyor / görüldü] |
| purchase | revenue, currency, plan | [analitik ve reklam ağı] | [bekliyor / görüldü] |

## 6. Test matrisi (sandbox)

| Kimlik | Senaryo | Ortam | Komut ya da adım | Sonuç |
|---|---|---|---|---|
| P1 | Satın alma entitlement'ı yalnız sunucu onayıyla açar | [sandbox] | [komut] | [geçti / kaldı] |
| P2 | Temiz kurulumda geri yükleme | [sandbox] | [komut] | [geçti / kaldı] |
| P3 | İade ya da iptal entitlement'ı kapatır | [sandbox] | [komut] | [geçti / kaldı] |
| P4 | Sunucu bildirimi tekrarında idempotent | [sandbox] | [komut] | [geçti / kaldı] |
| P5 | Çevrimdışı açılışta geçerli entitlement korunur | [sandbox] | [komut] | [geçti / kaldı] |

## 7. İnsan görevleri (konsol, G1 ve AA)

| Görev | Konsol | Onay kapısı | Durum |
|---|---|---|---|
| [ürün, abonelik grubu ya da fiyat oluşturma] | [mağaza ya da ödeme konsolu] | [G1 / AA] | [bekliyor / yapıldı] |

## 8. Uygulama raporu

- Değişen dosyalar (kod reposu, dal): [liste]
- Komutlar ve çıkış kodları: [komut -> kod]
- İstemci kodunda sabit fiyat ya da gizli anahtar taraması: [komut ve sonuç]

## Açık noktalar

- [yoksa "yok"]

## Bağlı kapı ölçütleri

- K5.event: Dalın aktivasyon event'i (C first_meaningful_action, B activated, T başarılı tool_call) test panelinde uçtan uca görülüyor
- K5.guvenlik: Güvenlik taraması yeşil: açık high ya da critical yok, secret yok, RLS ya da kural negatif testleri geçti
