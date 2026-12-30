---
name: debt-map
description: "Teknik borç haritası: debt-collector agent'ı ayrı bağlamda kod tabanını TODO/FIXME/HACK, karmaşıklık ve değişim sıklığı, kod sağlığı için tarar; etki/çaba puanlı öncelik listesi ve ödeme planı döner. Tech debt map and prioritization."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

Teknik borç taraması. Kapsam: $ARGUMENTS (boşsa bulunulan dizindeki tüm proje).

Bu görev ana oturumdan ayrı bir bağlamda çalışır; konuşma geçmişini görmezsin. Alt ajan başka ajan başlatamaz; üç taramayı sırayla kendin yap.

## 1. Kapsamı tanımla

Kapsam verildiyse onu kullan. Aksi halde tüm projeyi tara; `node_modules`, `.git`, `vendor`, `dist`, `build` ve benzeri üretilmiş dizinleri ve debt-collector'ın kendi raporu `DEBT-INVENTORY.md` dosyasını hariç tut (önceki rapor yalnız karşılaştırma içindir, satırları borç sayılmaz; `git blame` tek kaynak dosyada çalışır, ona pathspec eklenmez).

## 2. Taramalar (sırayla)

Araçlar: dosya arama ve içerik için Grep, Glob, Read; Bash'te yalnız salt-okuma git alt komutları ve `sort`, `uniq`, `head`, `wc` gibi süzgeç boruları (tek komut).

**Tarama 1, borç işaretleri:**
- `TODO`, `FIXME`, `HACK`, `XXX`, `TEMP`, `WORKAROUND` yorumlarını ara (Grep)
- Her biri için: dosya, satır, içerik, yaş (`git blame -L <satır>,<satır> -- <dosya>`)
- Kategorize et: teknik borç, eksik özellik, bilinen hata, temizlik

**Tarama 2, karmaşıklık noktaları:**
- En büyük dosyalar: `git grep -c '' -- '<glob>' | sort -t: -k2 -rn | head -20`
- En derin iç içe geçme: Grep ile derin girintili satırlar (ör. `^\s{16,}\S`)
- En çok fonksiyon/metoda sahip dosyalar: dile uygun tanım kalıbıyla Grep (count)
- En sık değişen dosyalar: `git log --format='' --name-only | sort | uniq -c | sort -rn | head -20`
- Çapraz referans: HEM karmaşık HEM sık değişen dosyalar en yüksek önceliktir

**Tarama 3, kod sağlığı sinyalleri:**
- Kullanımdan kaldırılmış API kullanımı (`@deprecated`, deprecation uyarıları)
- Kullanılmayan dışa aktarımlar ya da ölü kod
- Bağımlılık sağlığı (`package.json`, `requirements.txt`, `pyproject.toml`, `CMakeLists.txt` içindeki eski sürümler)
- Tekrarlanan kod kalıpları (benzer fonksiyon imzaları, kopyala-yapıştır izleri)

## 3. Her borç kalemini puanla

**Etki (ne kadar zarar veriyor):**
- 3 = Kullanıcıyı etkiliyor, hataya yol açıyor, özelliği engelliyor
- 2 = Geliştirmeyi yavaşlatıyor, değişikliği riskli yapıyor
- 1 = Kod kokusu, okunabilirlik, stil

**Çaba (düzeltmek ne kadar zor):**
- 3 = Büyük yeniden yapılandırma, çok dosya, kırıcı değişiklik
- 2 = Orta iş, tek alanla sınırlı
- 1 = Hızlı düzeltme, bir saatin altında

**Öncelik = Etki / Çaba**: yüksek etki + düşük çaba önce.

## 4. Borç haritasını döndür

```markdown
# Teknik Borç Haritası: [Proje]

**Tarih:** [GGAAYY]
**Taranan dosya:** [sayı]
**Bulunan borç kalemi:** [sayı]

## Özet
- **Kritik (şimdi düzelt):** [sayı]
- **Yüksek (bu sprint):** [sayı]
- **Orta (planla):** [sayı]
- **Düşük (uygun olduğunda):** [sayı]

## Sıcak Noktalar

| Dosya | Borç Kalemi | Karmaşıklık | Değişim Sıklığı | Öncelik |
|-------|-------------|-------------|-----------------|---------|
| [dosya] | [sayı] | [yüksek/orta/düşük] | [commit/ay] | Kritik |

## Borç Envanteri

### Kritik Öncelik
1. **[dosya:satır]**: [açıklama]
   - Etki: [3] / Çaba: [1]
   - Öneri: [belirli eylem]

### Yüksek Öncelik
[kalemler]

### Orta Öncelik
[kalemler]

### Düşük Öncelik
[kalemler]

## Ödeme Planı

### Bu Hafta
- [ ] [dosya referanslı belirli düzeltme]

### Bu Ay
- [ ] [daha büyük yeniden yapılandırma]
- [ ] [bağımlılık güncellemeleri]

### Bekleyen İşler
- [ ] [sonra planlanacak kalemler]

## İzlenecek Metrikler
- Toplam borç işareti sayısı (şu an: [X])
- Ortalama dosya karmaşıklığı
- Eski bağımlılık sayısı (şu an: [X])
```

Sonunda özeti ve önce düzeltilecek ilk 3 kalemi ver. Bulguları proje hafızana (agent memory) trend için kaydet; ilerlemeyi izlemek için ayda bir çalıştırılır.
