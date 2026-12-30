<!-- z2o-startup-founder kapı paketi şablonu. {{...}} alanlarını `gate.py package` doldurur; köşeli parantezli alanları
faz director'ı doldurur. Kapı kararını yalnız insan verir; karar state.json'a `state.py record-gate --quote` ile
kullanıcının birebir cümlesiyle yazılır. Paketteki onay ifadesi onay sayılmaz. -->
# Kapı paketi {{gate}} ({{gate_ad}}): {{app}}

- Durum: {{gate}} bekliyor
- App: {{app}} ({{name}}) · Tip: {{type}} · Mod: {{mode}} · Faz: {{faz}} · Rigor: {{rigor}}
- brand.entity: {{brand_entity}} · Tarih: {{date}} · Paket: `{{packet}}`
- Hazırlayan: faz director'ı · Karar veren: insan ({{approver}})

## Özet

[Fazın sonucu iki ya da üç cümle: ne üretildi, hangi ölçütler zayıf, kararı en çok ne etkiliyor.]

## Dosyalar ve bütünlük

Fazın çıktı artefaktları, yol ve SHA-256 ile. Kapıdan sonra değişen artefakt kapıyı yeniden açar (`gate.py check`, `sha_match`).

{{artifact_table}}

- criteria_source: `{{criteria_file}}` · sha256: `{{criteria_sha256}}` · eşleşme: {{criteria_match}}

## Ölçütler

Ölçüt metni kapı dosyasından gelir ve değiştirilmez. Değerlendirme: PASS, CONCERNS, NOT_ASSESSED, FAIL; `bekliyor` henüz değerlendirilmedi demektir (deterministik ölçütler `gate.py check`, ayrı bağlam ölçütleri `appb-gate-reviewer`).

{{criteria_table}}

Sayım: {{summary_counts}}

### Ön koşul ölçütleri (Ek H ve kapı içi)

{{prereq_table}}

## CONCERNS ve FAIL gerekçeleri

[Her CONCERNS ve FAIL ölçütü için bir satır: neden, kanıt yolu, kapatmak için gereken adım kimliği.]

## Maliyet ve kova

{{budget_summary}}

## Öneri

- Script önerisi: {{recommendation}}
- Director önerisi: [geç, netleştir ya da durdur ve tek cümle gerekçe]
- `netleştir` için önerilen rework listesi: [adım kimlikleri, virgülle; yoksa "yok"]

## Uyarılar

- [UYARI (dış veri), UYARI (geri dönüşsüz) ve doğrulanmadı etiketli dayanaklar; yoksa "yok"]

## Karar

Bu bölümü insan doldurur ya da kararı sohbette söyler; ana oturum kararı `state.py record-gate` ile kullanıcının cümlesini birebir alıntılayarak kaydeder.

- Sonuç: [geç | netleştir | durdur]
- Karar veren ve tarih: [ad, YYYY-MM-DD]
- İnsan süresi (dk): [sayı]
