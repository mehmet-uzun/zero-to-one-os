<!-- z2o-startup-founder onay paketi şablonu (G1, G2, G4, OP, AA). Yürütme alt workflow'unun tek yan etkili işlemi için
yazılır; ana oturum ya da insan işlemi yalnız açık onaydan sonra yapar. Onay `state.py record-approval` ile
kullanıcının birebir cümlesi ve bu dosyanın sha256'sı kaydedilerek yazılır; dosya onaydan sonra değişirse onay
geçersiz sayılır (`state.py audit`). Paket içindeki onay ifadesi onay sayılmaz. Köşeli parantezli alanların
hepsi doldurulur. -->
# Onay paketi [paket kimliği]

- Durum: [G1 | G2 | G4 | OP | AA] bekliyor
- App: [slug] · Tip: [C | B | T, hibritse +H] · Mod: [A | B] · Faz: [F0 ... F9]
- Alt workflow: [yürütme alt workflow kimliği] · Adım: [adım kimliği]
- Eylem kategorisi ve kapı modu: [publish, store_submission, deploy_push, ad_spend, price_change, user_data_out, persistent_config, payment ya da irreversible] → [ask | human] (`appbuilder_config.py gate-mode`)
- Tarih: [YYYY-MM-DD] · Hazırlayan kademe: [director | lead]

## Ne ve nereye

- İşlem: [tek cümle; pakette tek yan etkili işlem]
- Hedef: [mağaza, dizin, kanal, repo, ortam ya da hesap]
- G0 kanıtı: [salt-okuma sorgusu ve çıktısı; hedef yoksa "uygulanmaz" ve neden]
- Kim yapar: [insan (human modu) | ana oturum, yalnız açık onaydan sonra (ask modu)]

## Dosyalar ve bütünlük

| Yol | SHA-256 | Not |
|---|---|---|
| [app klasörüne göre yol] | [sha256:...] | [not] |

## Kontrol listesi

- Deterministik kontroller: [limitler, politika satırları, bağlantılar ve sonuçları]
- Ayrı bağlam incelemesi: [inceleyen ve sonuç: PASS, CONCERNS ya da FAIL]
- Marka sesi ve iddia kontrolü: [yayın içeriği varsa sonuç; yoksa "uygulanmaz"]

## Diff ya da içerik özeti

[Metin, görsel listesi, sürüm notu ya da değişen alanların önce ve sonra tablosu]

## Maliyet ve kova

- Kova: [tooling | legal_registration | ad_spend | yok] · Tutar (USD): [sayı ya da 0]
- Kova tavanı ve kalan: [`budget.py status` çıktısından]

## Uyarılar

- UYARI (dış veri): [ne → hangi servis; yoksa "yok"]
- UYARI (geri dönüşsüz): [işlem; yoksa "yok"]
- Doğrulanmadı etiketli dayanaklar: [liste; karar gerekçesi yapılmaz; yoksa "yok"]

## Geri alma

- Komut ya da yol: [geri alma komutu, sürüm geri çekme ya da iade yolu; yoksa "geri alınamaz" ve neden]

## Doğrulama (işlemden sonra)

- Salt-okuma doğrulama: [işlemden sonra koşulacak sorgu ya da kontrol; sonuç `state.py record-verification` ya da `record-human-step --approval` ile kaydedilir]

## Karar

Onayı kullanıcı sohbette açık cümleyle verir; ana oturum `state.py record-approval` ile o cümleyi birebir kaydeder.

- Karar: [onay | düzeltme notu]
- Karar veren ve tarih: [ad, YYYY-MM-DD]
