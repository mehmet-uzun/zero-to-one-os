# Yapılandırma başvurusu

z2o-startup-founder kişisel değerleri zero-to-one-os profilinden okur (`$AM_PROFILE` > `$XDG_CONFIG_HOME/zero-to-one-os/profile.json` > `~/.config/zero-to-one-os/profile.json`). Plugin script'leri profili yalnız `scripts/appbuilder_config.py` üzerinden okur; o da `scripts/_am_profile.py`'yi (zero-to-one-os `profile.py` bayt kopyası) yolla yükler.

## Öncelik ve okuma

1. Ortam değişkeni: `AM_APPBUILDER_<ANAHTAR>`, iç içe anahtarlar çift alt çizgiyle (`AM_APPBUILDER_ARTIFACT_ROOT`, `AM_APPBUILDER_GATES__PUBLISH`). Dizi ve `null` JSON metniyle verilir (`AM_APPBUILDER_MARKETS_DEFAULT='["TR"]'`, `AM_APPBUILDER_GAME_REDIRECT=null`).
2. Profil: üst anahtar `appbuilder` (aşağıdaki tablo).
3. `appbuilder_config.py` varsayılan tablosu (`APPBUILDER`). Aynı tablo entegrasyonda `profile.py` `PROPERTIES` bloğu olur.

Kurallar:

- Blok `profile.py` şemasına girene kadar `profile.py --get appbuilder.x` `unknown key` ile exit 2 verir. `appbuilder_config.py` ham bloğu kendisi okur, varsayılanlarla derin birleştirir; şemada olsun olmasın sonuç aynıdır.
- Tip ya da enum dışı değer düşer, varsayılan (ya da sıradaki kaynak) geçerli olur, stderr'e uyarı yazılır. Bilinmeyen alt anahtar da uyarıyla düşer.
- `_am_profile.py` yüklenemezse profil boş sayılır ve tüm varsayılanlar geçerlidir.
- Metin değerlerinde `{master_local_dir}`, `{hq_root}` ve her `paths.*` yer tutucusu profilin çözülmüş `paths` değerleriyle çözülür; değeri `null` olan yer tutucu sonucu `null` yapar; `~` `$HOME`'a genişler.
- Okuma hiçbir dosya yazmaz.

## `appbuilder` anahtarları

| Anahtar | Tür | Varsayılan | Ne |
|---|---|---|---|
| `appbuilder.artifact_root` | yol ya da `null` | `null` | App klasörlerinin kökü: `<artifact_root>/<slug>/state.json`. `null`: init exit 5 `needs-input`; ev dizini ya da plugin dizini asla varsayılmaz |
| `appbuilder.default_rigor` | `minimal`, `standard`, `full` | `minimal` | Yeni app rigor'u |
| `appbuilder.automation` | `guided` | `guided` | v1'de tek değer: agent hazırlar, her K kapısını insan karar verir |
| `appbuilder.data_mode_default` | `manuel`, `baglanti` | `manuel` | Yeni app veri modu (`data_mode`, state.json sözlüğü) |
| `appbuilder.store_submission` | `human` | `human` | Mağaza metadata ve binary gönderimini her zaman insan yapar |
| `appbuilder.file_date_format` | `YYYY-MM-DD`, `DDMMYY`, `YYMMDD` | `YYYY-MM-DD` | Artefakt dosya adındaki `{date}`; kullanıcının mevcut dosyaları başka biçim kullanıyorsa değiştirilir. `{week}` (YYYY-Www) ve `{month}` (YYYY-MM) her zaman ISO |
| `appbuilder.markets_default` | metin dizisi | `[]` | F0'da önerilen pazarlar (ISO 3166) |
| `appbuilder.gates.publish` | `ask`, `human`, `deny` | `ask` | Hazırlanan içeriği yayınlama ya da gönderme (G1) |
| `appbuilder.gates.store_submission` | `human`, `deny` | `human` | Mağaza metadata, binary, IAP, listeleme (G1) |
| `appbuilder.gates.deploy_push` | `human`, `deny` | `human` | Deploy, push, mağaza build yüklemesi (G2) |
| `appbuilder.gates.ad_spend` | `human`, `deny` | `human` | Reklam bütçesi açma ya da değiştirme (AA) |
| `appbuilder.gates.price_change` | `human`, `deny` | `human` | Mağaza ya da ödeme fiyatı değişikliği (AA) |
| `appbuilder.gates.user_data_out` | `ask`, `human`, `deny` | `ask` | Kullanıcı ya da müşteri verisinin üçüncü tarafa çıkışı (bildirim satırı her zaman) |
| `appbuilder.gates.persistent_config` | `ask`, `human`, `deny` | `ask` | Hook, plugin, zamanlanmış iş, veri bağlantısı (G4) |
| `appbuilder.gates.payment` | `human`, `deny` | `human` | Her ödeme: marka tescili, alan adı, araçlar (OP) |
| `appbuilder.gates.irreversible` | `human`, `deny` | `human` | Silme, sunset adımları, hesap kapatma (OP) |
| `appbuilder.gates.k_gates` | `human` | `human` | Faz kapısı kararları (tek değer) |
| `appbuilder.budget.buckets` | `tooling`, `legal_registration`, `ad_spend` dizisi | üçü | Sabit kova kimlikleri; tavanlar app başına `state.json`'da |
| `appbuilder.budget.global_cap_bucket` | kova ya da `null` | `tooling` | Global aylık tavana (`budget.cap_usd`) sayılan kova; `null`: hiçbiri |
| `appbuilder.budget.record_command` | metin ya da `null` | `null` | Ücretli çağrıyı global deftere kaydeden komut; `null`: profil `budget.commands.record`, o da yoksa yalnız `state.budget.events[]` |
| `appbuilder.excluded_scopes` | metin dizisi | `[]` | F0'ı veri okumadan çıkışla bitiren ad ve yol parçaları ya da glob'lar; profil `isolated_dirs` ayrıca kontrol edilir |
| `appbuilder.game_redirect` | metin ya da `null` | `z2o-game-3d` | Mobil oyunları devralan plugin; `null`: yönlendirmesiz çıkış |
| `appbuilder.tool_map_overlay` | yol ya da `null` | `{master_local_dir}/appbuilder/tool-map.local.json` | Kişisel slot bağları (yalnız JSON); overlay slot başına kazanır. Dosya yoksa overlay yok |

`appbuilder.gates` ve `appbuilder.budget` nesne olarak da okunabilir (`get gates`).

Profilde değil, başka yerde duranlar: çıktı dili `locale.lang`; onaylayan kişi `approval_gates.approver`; aylık global tavan `budget.cap_usd`; marka kimlikleri ve ses kartları `brands[]`; app kimliği `apps[].id` (state `app` slug'ı ile aynı); yalıtılmış dizinler `isolated_dirs`; app başına kova tavanları `state.json budget`; kişisel skill, workflow ve MCP bağları overlay dosyası.

## Kapı modu birleşimi

`appbuilder_config.py gate-mode ACTION` sonucu sıra `ask < human < deny` içinde en sıkı değerdir:

| Eylem | Çekirdek karşılığı |
|---|---|
| `publish`, `store_submission` | `approval_gates.G1_publish` |
| `deploy_push` | `approval_gates.G2_deploy` |
| `persistent_config` | `approval_gates.G4_persistent_config` |
| `ad_spend`, `price_change`, `user_data_out`, `payment`, `irreversible`, `k_gates` | yok (yalnız `appbuilder.gates`) |

Çekirdek değerleri `ask` ya da `deny`'dır; `human` yalnız appbuilder'da vardır. Gözetimsiz koşuda (`MASTER_GUARD_UNATTENDED=1`, çekirdek korkuluk deseni, ya da `--unattended`) sonuç her eylemde `deny`. Mod anlamları: `ask` agent paket hazırlar, açık evetten sonra ana oturum yapar; `human` agent paket hazırlar, işlemi insan yapar, ana oturum salt-okuma doğrular; `deny` yapılmaz.

## z2o-os kökü

`library:` bağlarının mutlak yolu `<z2o-os kökü>/library/<küme>/<ad>/SKILL.md`. Kök sırası (`appbuilder_config.py z2o-os-root`), aday yalnız `library/` taşıyorsa sayılır:

1. `AM_CORE_ROOT` ortam değişkeni.
2. Kurulu önbellek `<plugin_root>/../../z2o-os/<sürüm>/`: önce plugin'le aynı sürüm adı, sonra `library/` taşıyan en yeni (mtime) sürüm dizini.
3. Repo düzeni `<plugin_root>/../core/`.

Bulunamazsa exit 4; `library:` bağları fallback'e düşer ve giriş skill'i bir kez uyarır.

## CLI

| Komut | Çıktı | Exit |
|---|---|---|
| `get KEY [--raw]` | Değer (JSON; `--raw` ile metin düz, `null` boş satır). `KEY` `appbuilder.` önekli ya da öneksiz | 0, 2 bilinmeyen anahtar |
| `show [--json]` | `values`, her yaprak anahtarın `sources` değeri (`env`, `profile`, `default`), uyarılar, profil durumu, çekirdek kapı değerleri | 0 |
| `require KEY[,KEY]` | `{"status": "ok" \| "needs-input", "missing": [...]}` | 0, 5 needs-input, 2 bilinmeyen anahtar |
| `gate-mode ACTION [--unattended] [--json]` | `ask`, `human` ya da `deny` (`--json` ile ayrıntı) | 0, 2 bilinmeyen eylem |
| `plugin-root` | Plugin kökünün mutlak yolu | 0 |
| `z2o-os-root [--json]` | z2o-os kökü ve kaynağı | 0, 4 bulunamadı |
| `doctor [--json]` | Python sürümü, profil yolu ve geçerliliği, `appbuilder` kaynağı, `artifact_root` (tanımlı, var, yazılabilir), z2o-os kökü, overlay ayrıştırma durumu, `status` (`ok`, `warn`, `needs-input`, `error`) | 0 |

Python API (diğer script'ler `importlib` ile yolla yükler): `load()`, `get(key)`, `require(keys)`, `gate_mode(action)`, `plugin_root()`, `am_core_root()`, `file_date(d)`, `week_label(d)`, `month_label(d)`, `doctor()`.

## Örnek profil bloğu

```json
{
  "appbuilder": {
    "artifact_root": "{hq_root}/apps",
    "file_date_format": "DDMMYY",
    "markets_default": ["TR", "US"],
    "gates": {"publish": "human"}
  }
}
```

Örnek yalnız gösterimdir; çoğu kullanıcı yalnız `appbuilder.artifact_root` ve isterse `appbuilder.file_date_format` yazar.
