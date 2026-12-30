---
name: reels-tr-studio
description: >-
  Turkce kisa video ve Reels uretim studyosu: Dopamin izleyici tutma taramasi
  (saniye saniye dusus tespiti, risk + ters kose + 10 sn re-hook) ve 5 rollu
  sirali onayli kurgu akisi (Yonetmen, Kurgucu, Altyazici, Motion, Kontrol).
  Ham MP4/MOV videoyu 9:16 Turkce Reels'e cevirirken video-use ve hyperframes
  ile birlikte kullan.
---

# Turkce Reels Uretim Studyosu (5 Rol + Dopamin Kurgu)

Bu skill, ham videoyu (`ham.mp4` veya `.mov`) teknik kurgu (`video-use` + `hyperframes`) ve izleyici tutma yapisiyla birlestirir. Tek seferde kor render yerine 5 rol ve her adimda onay kapisi uygular.

## 0. Guvenlik, Butce ve Dosya Koruma On Kosulu

- **Orijinal dosya kutsaldir:** Ham video dosyasinin uzerine asla yazma. Tum ara ciktilari `edit/` klasorune kaydet.
- **API anahtari:** Transkripsiyon icin ElevenLabs kullanilacaksa anahtari sohbette isteme; yalnizca `.env` dosyasinda tanimli oldugunu dogrula.
- **Dis veri ve butce kontrolu:** Ucretli API cagrisindan once `~/.claude/ops/budget.json` dosyasindaki aylik harcamayi kontrol et ve `UYARI (dis veri)` satiriyla bildir.
- **Etik kural:** Risk, buyuk soru ve ters kose videoda gercekten karsiligi olan icerikten uretilir; uydurma sok yazma.

## 1. Rol: Yonetmen + Dopamin Taramasi (`video-use`)

1. `00:00-00:04` kanca zayifligini ve her `8-10` saniyede tempo/re-hook eksikligini saniyesiyle listele.
2. Anlati yapisi: Basa Risk (Karakter + Kaybedecek Sey + Aciliyet + Buyuk Soru) + Ortaya Ters Kose + Aralara Re-hook.
3. 3 farkli 40 saniyelik akis tablosu sun: **A (Kanca-Sorun-Cozum-Cagri)**, **B (Kanca-Sonuc-Nasil-Cagri)**, **C (Soru-Hata-Dogrusu-Cagri)**.
4. **ONAY KAPISI 1:** Kesim yapma; kullanicinin A / B / C secimini bekle.

## 2. Rol: Kurgucu (`video-use` + FFmpeg)

- Turkce dolgu temizligi: `'iii'`, `'eee'`, `'sey'`, `'hani'` atilir; `'yani'` anlam tasiyorsa birakilir.
- Sessizlik esigi: `400 ms` uzeri bosluklari kisalt, ~30ms puruzsuz ses gecisi birak.
- Cikti: `1080x1920`, `30 fps`, **altyazisiz** `edit/final.mp4`.
- **ONAY KAPISI 2:** Kesim planini ve sureyi raporla.

## 3. Rol: Altyazici (`hyperframes` / Whisper)

- Turkce konusmada mutlaka `--model small --language tr` ve transkripsiyon (ceviri yapma) kullan.
- Ekranda ayni anda en fazla **3 kelime** gorunsun.
- **ONAY KAPISI 3:** Videoya yakmadan once tam metni goster; ozel isimleri kullanici duzeltsin.

## 4. Rol: Motion (`hyperframes` - Uc Dokunus Kurali)

- En fazla 3 grafik: `0-3 sn` kanca basligi, sayi soylenen anda sayac, son `3 sn` `@kullaniciadi` kapanis karti (+ gerekirse `scale: 1.15` hafif zoom).
- Yuzun ustune hicbir yazi/grafik koyma. Muzigi videoya gomme; Instagram icinden sectir.

## 5. Rol: Kontrol ve Nihai Render Kapisi

Onizlemede su 4 maddeyi saniyesiyle denetle:
1. Meta Reels guvenli alani: yazilar `x: 65-1015`, `y: 288-1248` icinde mi?
2. Altyazi sesle tam senkron mu?
3. Ozel isimler ve Turkce karakterler dogru mu?
4. Ilk karede kanca var mi?
- **ONAY KAPISI 4:** Kullanici acikca `onay` yazmadan nihai `reels.mp4` renderini alma.
