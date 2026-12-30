---
name: mu-implementation-review
description: "Kod veya otomasyon değişikliğinin gerçek kabul ölçütünü, kapsamını ve doğrulama kanıtını incele. Riskli uygulama ya da bağımsız review için kullan; sıradan küçük düzenlemeye fazladan süreç ekleme."
metadata:
  source: "codex:local"
  runtime: "antigravity"
---

# Uygulama incelemesi

Hedef, istenen davranışı değiştiren dar bir uygulama veya somut bulgulu bir review. Her görevde yeni framework, yeni rol veya test paketi üretme.

Önce görev ve mevcut repo talimatlarını, ilgili değişiklikleri ve çalışma ağacı durumunu oku. Kullanıcının ve başka ajanların düzenlemelerini koru. İnceleme talebi tek başına kodu değiştirme talebi değildir; düzeltme yetkisi varsa gerekli dar değişikliği yap.

Mevcut repo araçları, native keşif/ajan mekanizması ve testleri kullan. Araç adı tahmin etmeden mevcut katalogdan keşfet. Birbiriyle bağımsız alt işler varsa görev, sınır, dosya sahipliği ve kabul kanıtını açık ver; sırf birden çok ajan var diye aynı işi çoğaltma.

Hata düzeltmesinde davranışı önce anlamlı reproducer veya mevcut testle göster. Refactor'da korunacak davranışı ve mevcut kontrolleri belirle. Reversible, düşük etkili kozmetik değişiklik için uygulamanın aynasını test diye üretme. Doğrulamayı riske göre seç: gerçek regresyon testi, tür/sözdizimi kontrolü veya kritik kullanıcı akışı.

Review bulgusunu somut tetik, yanlış davranış, etki ve doğrulanmış dosya/satırla yaz. Olası stil tercihlerini hata gibi sunma. 'Testler geçiyor' demek için hangi komutun hangi sürümde geçtiğini bil; test edilmemiş yönü açık bırak. Yapılandırma kaydı runtime çalışması değildir.

Haricî mutasyon yapan otomasyonda hata sonrası kör tekrarın aynı işlemi çoğaltıp çoğaltmadığını incele. Yetki ve işlem kimliği korunmadan daha güçlü bir fallback seçme. Yeni değişiklik veya açık hata kalmadığında kontrol döngüsünü bitir.

Teslim: somut davranış değişikliği veya öncelikli bulgular, yapılan doğrulama, kalan önemli risk. Kullanıcı uygulamayı yetkilendirmişse yalnız planla bırakma; gerekli işi tamamla. Yayın/merge gibi ayrı işlemler için oturumdaki geçerli yetki kapsamını koru.
