# z2o-startup-founder belgeleri

| Belge | İçerik | Durum |
|---|---|---|
| [config-reference.md](config-reference.md) | Profil anahtarları (`appbuilder.*`), varsayılanlar, öncelik, kapı modu birleşimi, z2o-os kökü, `appbuilder_config.py` CLI | var |
| [agent-roster.md](agent-roster.md) | Agent, kademe, model, araç listesi, salt-okuma, olgunluk | var |
| `slots.md` | Slot listesi (`tool-map.yaml`'dan üretilir): amaç, profil, ajan, varsayılan bağ, fallback | tool-map paketiyle gelir |
| `playbook/` | Evrensel playbook: bölüm ve ek dosyaları, okuma sırası, kanıt etiketleri | playbook paketiyle gelir |

Makine okunur spesifikasyon (katalog, kapılar, state şeması, metrikler, tool-map) `project-template/.appbuilder/` altındadır ve init ile her app klasörüne sabitlenmiş kopya olarak girer.

Bu klasördeki ve `phases/` altındaki dosyalar Read ile okunur; plugin kökü burada `{plugin_root}` yer tutucusuyla yazılır, değeri giriş skill'inin her oturum başında yazdırdığı mutlak yoldur.
