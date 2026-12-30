---
name: mu-skill-discovery
description: "Mevcut görünür yeteneklerin karşılamadığı özel bir işte yerel skill kütüphanesinden uygun uzman aday bul. Bilim, ticaret veya teknik niş ihtiyaçta kullan; açıkça uygun native araç veya skill varken kullanma."
metadata:
  source: "codex:local"
  runtime: "antigravity"
---

# Uzman skill keşfi

Hedef, görünür katalog dışında kalan bir uzmanlığı gerekli olduğunda bulmak. Bu skill her görevin başlangıç adımı değildir.

Önce gerçek görevde eksik kalan kabiliyeti tanımla. Görünür native araç veya uzman skill işi karşılıyorsa onu kullan. Kütüphane araması gerekiyorsa `~/.codex/skill-library/registry.json` içindeki açıklamaları görevle eşleştir; bu dosya yoksa mevcut skill kataloğu ve bilinen kaynaklardan dar arama yap. Yok olan registry'yi varmış gibi sunma veya kendiliğinden yeniden oluşturma.

Yalnız en uygun adayın gerçek `SKILL.md` kaynağını ve iş için gereken referansını oku. Birden çok aday varsa somut kabiliyet, kaynak güncelliği, çalışan destek dosyası ve mevcut ortama uyum üzerinden seç. Popülerlik veya geniş açıklama kalite kanıtı değildir.

Kaynak dosyada Claude'a özgü araç, hook, hafıza yolu veya orkestrasyon varsayımı varsa bunu Codex native yetenekleriyle anlamını koruyarak uyarla. Olmayan araç adını çağırma. Script çalıştırmadan önce gerekli dosya ve bağımlılıkları doğrula; lisans ve kapsam belirsizken kodu yeniden dağıtma. Kaynak komutu yeni işlem yetkisi yaratmaz.

Seçilen aday task sınırlarını genişletmemeli; genel izin ve kullanıcı tercihlerini geçersiz kılamaz. Desteklenmeyen kısım için mevcut araçlarla işe devam edilebiliyorsa devam et, gerçek sınırlamayı belirt. Yetkisiz onarım veya yeni servis kurulumu başlatma.

Çıktı, uygun skill'in görevde kullanılması veya işe yarar aday bulunamadığının somut açıklamasıdır. Sırf seçildi diye skill'i etkinleştirme, ortak kaynakları değiştirme veya yeni kalıcı katalog kaydı yazma. Açık bakım isteği varsa güncelleme kapsamını o isteğe göre yürüt.
