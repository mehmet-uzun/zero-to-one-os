---
name: threejs-world-studio
description: >-
  Three.js ile oynanabilir 3D tarayici oyunlari, Banana 3 Studio 5-dunya
  prototipleri (cevre, karakter mekanigi, parcacik anlatisi, foto-to-3D, acik dunya),
  model-viewer incelemesi ve Nano Banana doku/konsept hatti icin kullan.
---

# Three.js & Banana 3 Studio 3D Prototip Hatti

## 1. 5 Asamali Disiplin (Once Oynanis, Sonra Cila)

1. **Hizala (`/grill-me`):** Hangi hissi test ediyoruz? (Gezme / mekanik / veri anlatisi / isik / acik dunya). Kamera, kontrol, mobil destek ve FPS hedefini sabitle.
2. **Gri Kutu Prototip (`/plan` -> `/goal`):** Ilk asamada yalnizca Three.js ile temel geometri, oyuncu kontrolu, kamera takibi ve carpisma kur. Onay olmadan ucretli 3D/varlik API'si (`World Labs`, `FAL`) cagirma!
3. **Konsept & Doku (Nano Banana):** Yerlesik `image-generator` ile konsept referansi veya doku uret; varlik lisansini kontrol et.
4. **Inceleme (`model-viewer` + `/browser`):** 3D modeli olcek/doku hatasina karsi kontrol et; `/browser` ile gercek sayfada FPS, ilk yukleme suresi, konsol hatasi, kamera duvari ve yeniden baslatma testini yap.
5. **Kasa Uzmanlari:** `<repo-root>/skill-vault/skills/game-3d/` icindeki 10 `threejs-game-skills` uzman skillini (`z2o_route.py --query "threejs"`) goreve gore oku.
