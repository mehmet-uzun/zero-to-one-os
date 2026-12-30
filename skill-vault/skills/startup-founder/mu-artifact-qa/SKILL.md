---
name: mu-artifact-qa
description: "Müşteriye veya ekibe teslim edilecek belge, sunum, tablo, site ya da arşivde içerik ve gerçek son çıktıyı kontrol et. Teslim doğrulamasında kullan; yalnız dosya oluşturma veya basit düzenlemede otomatik açma."
metadata:
  source: "codex:local"
  runtime: "antigravity"
---

# Teslim kontrolü

Hedef, kullanıcının alacağı son dosyanın veya sayfanın amaçlanan içerik ve işlevi taşıdığını göstermek. Kontrol edilecek nesne üretici script'in değil gerçek teslimin kendisidir.

Teslim kapsamını ve alıcıyı belirle. Mevcut biçim araçlarını ve ilgili native skill'i kullan; belge, PDF, tablo, sunum, tasarım veya tarayıcı motoru yazma. Ortamda sunulan yeteneği keşfet, eksik yeteneği varmış gibi kullanma.

Önce maddi doğruluk: özel ad, sayı, birim, tarih, link, şirket ve kaynak durumu. Sonra alıcının gördüğü çıktı: okunabilirlik, kırpılma, görsel hiyerarşi, bozuk kontrol veya link. Uygun biçime ait [kontrol derinliği](references/format-checks.md) notunu yalnız gerekirse oku.

Kontrolü dosyanın son sürümünde yap. Kritik kusuru düzeltip etkilenen kontrolü tekrar çalıştır; değişmeyen bütün kontrolleri gerekçesiz tekrarlama. Kaynak ile çıktı çelişirse içeriği uydurarak doldurma. Görülemeyen kontrolü başarılı sayma.

Doğrudan yeniden kullanılacak pakette gereksiz özel yol, geçici dosya, sır veya şirkete ait yanlış ek bulunmadığını kapsamla orantılı kontrol et. Bir örnek veya konsepti canlı özellik ya da ticari sonuç gibi göstermediğinden emin ol.

Teslimde kullanılabilir dosya/URL, yapılan anlamlı kontroller ve kalan gerçek sınırlama bulunur. 'Hazır' ifadesinin neyi kapsadığını koru. Gönderim veya yayını yapman istenmişse mevcut yetkiyi uygula ve son durumu doğrula; QA isteği tek başına gönderim yetkisi değildir.
