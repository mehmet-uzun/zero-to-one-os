# App Business Playbook: evrensel baskı

Bu dizin playbook v2'nin bölüm ve ek başına bölünmüş, genelleştirilmiş baskısıdır (`tools/playbook_split.py` üretir). Faz yöntemleri agent'a yalnız gereken dosyayı ve alt başlığı okutur; dosyalar Read ile açılır, yollar `{plugin_root}/docs/playbook/<dosya>` biçimindedir. Faz bölümlerindeki Operasyon kartları kanonik katalogdan üretilmiş alıntıdır; bağlayıcı metin `.appbuilder/workflow-catalog.yaml` ve `.appbuilder/gates/<K>.yaml`'dır.

## Dosya haritası

| Dosya | Kaynak | Başlık | İnceleme kümesi |
|---|---|---|---|
| [00-kullanim.md](00-kullanim.md) | Bölüm 0 | Bu playbook nasıl kullanılır | `taslak` |
| [01-tez.md](01-tez.md) | Bölüm 1 | Özet ve ana tez | `taslak` |
| [02-pazar-gercekleri.md](02-pazar-gercekleri.md) | Bölüm 2 | Pazar gerçekleri (özet) | `taslak` |
| [03-siniflandirma.md](03-siniflandirma.md) | Bölüm 3 | Ürün niteliği ve sınıflandırma | `dogrulanmis` |
| [04-isletim-modeli.md](04-isletim-modeli.md) | Bölüm 4 | Agentic işletim modeli | `dogrulanmis` |
| [05-f0-giris.md](05-f0-giris.md) | Bölüm 5 | F0 Giriş ve sınıflandırma | `dogrulanmis` |
| [06-f1a-kesif.md](06-f1a-kesif.md) | Bölüm 6 | F1-A Keşif ve doğrulama (Mod A) | `dogrulanmis` |
| [07-f1b-teshis.md](07-f1b-teshis.md) | Bölüm 7 | F1-B Mevcut app teşhisi (Mod B) | `dogrulanmis` |
| [08-f2-strateji.md](08-f2-strateji.md) | Bölüm 8 | F2 Strateji, konumlandırma ve monetizasyon hipotezi | `dogrulanmis` |
| [09-f3-marka.md](09-f3-marka.md) | Bölüm 9 | F3 Marka ve iletişim platformu | `taslak` |
| [10-f4-urun-ux.md](10-f4-urun-ux.md) | Bölüm 10 | F4 Ürün, UX ve tasarım | `taslak` |
| [11-f5-mimari.md](11-f5-mimari.md) | Bölüm 11 | F5 Mimari ve geliştirme | `taslak` |
| [12-f6-lansman-hazirligi.md](12-f6-lansman-hazirligi.md) | Bölüm 12 | F6 Lansman hazırlığı: görünürlük, listeleme ve uyum | `taslak` |
| [13-f7-lansman.md](13-f7-lansman.md) | Bölüm 13 | F7 Lansman ve ilk dağıtım | `taslak` |
| [14-f8-buyume.md](14-f8-buyume.md) | Bölüm 14 | F8 Büyüme motoru | `taslak` |
| [15-f9-olcum-portfoy.md](15-f9-olcum-portfoy.md) | Bölüm 15 | F9 Ölçüm, öğrenme ve portföy kararı | `taslak` |
| [16-monetizasyon.md](16-monetizasyon.md) | Bölüm 16 | Monetizasyon ve fiyatlandırma | `dogrulanmis` |
| [17-veri-katmani.md](17-veri-katmani.md) | Bölüm 17 | Veri bağlantı katmanı (mimari ve seçenekler; kurulum gerçek kurguda) | `dogrulanmis` |
| [18-guvenlik-regulasyon.md](18-guvenlik-regulasyon.md) | Bölüm 18 | Güvenlik, regülasyon ve platform politikası | `taslak` |
| [19-yol-haritalari.md](19-yol-haritalari.md) | Bölüm 19 | Yol haritaları | `taslak` |
| [20-artefakt-sablonlari.md](20-artefakt-sablonlari.md) | Bölüm 20 | Artefakt şablonları | `taslak` |
| [21-entegrasyon-ve-slotlar.md](21-entegrasyon-ve-slotlar.md) | Bölüm 21 | Mevcut yapıyla entegrasyon ve yetenek eşlemesi | `taslak` |
| [22-kaynaklar.md](22-kaynaklar.md) | Bölüm 22 | Kaynaklar ve doğrulama notları | `taslak` |
| [ek-a-katalog-semasi.md](ek-a-katalog-semasi.md) | Ek A | `workflow-catalog.yaml` şeması ve validator kuralları | `taslak` |
| [ek-b-state-semasi.md](ek-b-state-semasi.md) | Ek B | `state.json` şeması | `taslak` |
| [ek-c-kapi-tanimlari.md](ek-c-kapi-tanimlari.md) | Ek C | Kapı tanımları | `dogrulanmis` |
| [ek-d-metrik-sozlugu.md](ek-d-metrik-sozlugu.md) | Ek D | Metrik sözlüğü | `taslak` |
| [ek-e-model-kademesi.md](ek-e-model-kademesi.md) | Ek E | Model kademesi ve skill atama kartları | `taslak` |
| [ek-f-sozluk.md](ek-f-sozluk.md) | Ek F | Sözlük | `taslak` |
| [ek-g-benchmark.md](ek-g-benchmark.md) | Ek G | Benchmark ve pazar verisi | `taslak` |
| [ek-h-kapi-bagimliliklari.md](ek-h-kapi-bagimliliklari.md) | Ek H | Kapılar arası bağımlılık tablosu | `dogrulanmis` |

## Okuma sırası

1. `00-kullanim.md`: katmanlar, giriş modları, kapı sözlüğü, kanıt etiketleri.
2. `03-siniflandirma.md` ve `04-isletim-modeli.md`: sınıflandırma, faz-kapı-artefakt zinciri, insan kapıları.
3. Çalışılan fazın dosyası (`05-*` ile `15-*` arası); faz yöntemi hangi alt başlıkların okunacağını dal ve moda göre verir.
4. Çapraz bölümler gerektiğinde: `16-monetizasyon.md`, `17-veri-katmani.md`, `18-guvenlik-regulasyon.md`.
5. Ekler başvuru içindir: kapılar `ek-c-*`, kapı bağımlılıkları `ek-h-*`, metrikler `ek-d-*`.

## Kanıt etiketleri

Etiket iddianın arkasına parantez içinde yazılır; ayrıntı `00-kullanim.md` 0.5.

| Etiket | Anlam | Karar kuralı yapılabilir mi |
|---|---|---|
| doğrulandı | Birincil kaynakta bu sürümde açılıp okundu | Evet |
| düzeltildi | Kaynakta farklı çıktı; metinde düzeltilmiş hali yazılı | Evet, yalnız düzeltilmiş haliyle |
| doğrulanmadı | Birincil kaynakta görülemedi ya da yalnız ikincil kaynak var | Hayır; yalnız bağlam bilgisi |
| folklor | Yaygın tekrar edilen ama resmi dayanağı olmayan kural | Hayır |
| sentez | Birden çok kaynaktan ya da akıl yürütmeden türetilmiş kural veya eşik | Evet, öneri olarak; ilk kendi verisinde kalibre edilir |

## Sürüm özeti

**Bu sürümde ne değişti**

| Alan | v1 | v2.0 |
|---|---|---|
| Kapsam | Yalnız consumer abonelik app | Üç birincil tip (C consumer abonelik, B B2B/SaaS, T tool/agent-native) + H hibrit bindirmesi (`payer: both`); mobil oyun ve yalıtılmış kapsam kapsam dışı (bkz. 0.3) |
| Giriş | Yalnız yeni app (0→1) | İki giriş modu: Mod A yeni app/tool, Mod B mevcut app teşhisi ve iyileştirme; ikisi aynı F0-F9 omurgasına girer (bkz. 0.2) |
| Katman | Tek strateji metni | Strateji katmanı (insan okur) + Operasyon katmanı (agent yürütür); her faz bölümü bir Operasyon kartıyla biter (bkz. 0.1) |
| Faz ve kapı | 90 gün yol haritası, 4 geçiş kapısı | 11 faz (F0, F1-A, F1-B, F2-F9) ve 12 kapı (K0-K9, K1A, K1B, K9P); kapı sonucu `geç / netleştir / durdur`, karar her zaman insanda (bkz. 0.4) |
| İşletim | Yok | Otomasyon v2.0'da yalnız `guided`: agent fazı hazırlar ve yürütür, her K kapısında insan onaylar; G0-G4 ayrıca geçerli; mağaza gönderimini insan yapar |
| Veri | Araç kurulum tablosu | Mod B varsayılanı `data_mode: manuel` (export dosyaları); ASC .p8 anahtarı agent tarafından okunmaz; API toplama Pazartesi elle tetiklenen workflow (bkz. 0.6, Bölüm 17) |
| Bütçe | Tek tavan varsayımı | App başına üç kova: `tooling`, `legal_registration`, `ad_spend`; `budget.py` yalnız `tooling`'i global aylık tavana sayar (bkz. 0.4) |
| Kanıt | "Doğrulanmalı" işareti | Beş etiket (doğrulandı, düzeltildi, doğrulanmadı, folklor, sentez); araştırma doğrulama notlarındaki düzeltmeler işlendi (ör. MCP benimseme rakamı, AppFunctions durumu, ChatGPT plugin dizini) (bkz. 0.5, Bölüm 22) |
