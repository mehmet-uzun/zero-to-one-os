# z2o-outreach-growth Faz 0 ölçümleri (241026)

Build plan adım 1. Salt-okuma, yalnız yerel. Ajan ölçümleri Claude Code Bash aracında, Seatbelt sandbox açıkken yapıldı. Ağ, sudo ya da launchd gerektiren kalemler kullanıcının terminalinde koşulacak komutlarla verildi.

Etiketler: `dogrulandi` (bu oturumda koşuldu, çıktı okundu), `dogrulanmadi` (koşulamadı ya da sonuç eksik), `kullanıcının terminalinde olculecek` (sandbox, ağ, sudo ya da launchd gerektirir).

Ölçüm ortamı: macOS 26.5.2 (Darwin 25.5.0), `/usr/bin/python3` 3.9.6, LibreSSL 3.3.6, composio CLI 0.4.5. Geçici anahtarlar ve dosyalar yalnız `$TMPDIR` altında üretildi; hiçbir değer (env değeri, UUID, anahtar) bu dosyaya yazılmadı.

İkinci koşu (241026): 1-10 arası kalemler ayrı bir ajan oturumunda, yeni geçici anahtarlarla yeniden koşuldu; sonuçlar ilk koşuyla aynı. Yeni gözlemler ilgili satırlara "ikinci koşu" notuyla eklendi.

## Özet tablo

| # | Kalem | Durum | Sonuç | Komut |
|---|---|---|---|---|
| 1a | Ajan Bash env adları | dogrulandi | 114 değişken. İlgili adlar aşağıda. Değerler kaydedilmedi. | `env \| cut -d= -f1 \| sort` |
| 1b | `CLAUDE_CODE_SESSION_ATTENDED` anlamı | dogrulanmadi | Ad mevcut (set). Anlamı için değer karşılaştırması gerekir; değer okunmadı. | Bkz. 11e |
| 1c | stdin TTY mi | dogrulandi | stdin ve stdout TTY değil; `/dev/tty` açılamıyor ("device not configured"). | `[ -t 0 ]; [ -t 1 ]; exec 3</dev/tty` |
| 1d | `ps` sandbox'ta | dogrulandi | `ps` "operation not permitted" (zsh ve python subprocess, `/bin/ps`). `libproc` `proc_pidpath` (ctypes) kendi ve ebeveyn pid için çalışıyor. | `ps -o pid,ppid,comm -p $$`; ctypes `proc_pidpath` |
| 2 | `ssh-keygen -Y sign/verify` | dogrulandi | ed25519 (passphrase yok) ile sign rc 0, verify rc 0 ("Good z2o-outreach-growth-approval signature"). Kurcalanmış mesaj rc 255, yanlış namespace rc 255, `find-principals` doğru principal. stdin'den imza `env -i` ile rc 0, imza stdout'a, durum satırı stderr'e. | Bkz. ayrıntı 2 |
| 2b | OpenSSH sürümü | kullanıcının terminalinde olculecek | `ssh -V` bu oturumda external-content-taint hook'u tarafından engellendi (giden ssh sayıldı); yeniden denenmedi. | `ssh -V` |
| 3a | `/usr/bin/openssl` sürümü | dogrulandi | LibreSSL 3.3.6 | `/usr/bin/openssl version` |
| 3b | ECDSA P-256 DER doğrulama | dogrulandi | `dgst -sha256 -sign` ile DER imza, `-verify` "Verified OK" rc 0; kurcalanmış veri "Error Verifying Data" rc 1. | Bkz. ayrıntı 3 |
| 3c | Ham r\|\|s -> DER (stdlib, 3.9) | dogrulandi | DER -> 64 bayt ham -> DER bayt eşit; dönüştürülmüş DER openssl ile "Verified OK". r'nin yüksek biti 1 olan vaka (0x00 dolgu) kapsandı. Ek: COSE x,y'den sabit önekle SPKI kurma openssl pubkey ile bayt eşit. | `/usr/bin/python3 -I rs2der.py <dir>` |
| 4a | `python3 -I` kardeş import | dogrulandi | `-I` olmadan import çalışıyor; `-I` ile `ModuleNotFoundError` (ImportError alt sınıfı), rc 1. | `/usr/bin/python3 -I main.py` |
| 4b | sys.path düzeltmesi | dogrulandi | `realpath(__file__)` dizinini `sys.path[0]`'a eklemek `-I -E` altında importu çözüyor. | Bkz. ayrıntı 4 |
| 4c | `sys.executable` değeri | dogrulandi (tasarım sapması) | `/usr/bin/python3` altında `sys.executable` ve `sys._base_executable` = `/Applications/Xcode.app/Contents/Developer/usr/bin/python3` (`env -i` ile de aynı). Tasarımdaki `sys.executable == /usr/bin/python3` kontrolü her zaman düşer. | `env -i ... /usr/bin/python3 -I -E -c 'import sys;print(sys.executable)'` |
| 5 | `fcntl.F_FULLFSYNC` | dogrulandi | Mevcut (51); dosya fd'sinde ve dizin fd'sinde çağrı rc 0. `F_BARRIERFSYNC` 3.9'da yok. | Bkz. ayrıntı 5 |
| 6 | `zoneinfo` Europe/Istanbul | dogrulandi | `ZoneInfo("Europe/Istanbul")` +03:00; 2026-10-24T12:00+03 -> 09:00Z. Sistem tz veritabanı (`/usr/share/zoneinfo`), `tzdata` paketi yok. Bilinmeyen bölge `ZoneInfoNotFoundError`. | Bkz. ayrıntı 6 |
| 7 | `ioreg` IOPlatformUUID | dogrulandi | Okunabiliyor (rc 0, 1 satır). Değer yazdırılmadı, geçici çıktı silindi. | `/usr/sbin/ioreg -rd1 -c IOPlatformExpertDevice` (yalnız satır sayısı) |
| 8 | `security` erişimi | dogrulandi (kısmi) | `security list-keychains` rc 0 ama yalnız System.keychain listeleniyor; `default-keychain` "could not be found". Sandbox `~/Library/Keychains` okumasını engellediği için login keychain ajan Bash'inde görünmüyor. `find-generic-password` denenmedi (görev kapsamı dışı). | `/usr/bin/security list-keychains` |
| 9 | Tailscale CLI | dogrulandi (yok) | `tailscale` PATH'te, `/usr/local/bin`, `/opt/homebrew/bin` ve `/Applications/Tailscale.app` altında yok. Telefon onayı kanalı kurulumdan önce çalışamaz. | `command -v tailscale; ls -d /Applications/Tailscale.app` |
| 10a | `composio --version` | dogrulandi | 0.4.5 (`~/.local/bin/composio`). | `composio --version` |
| 10b | `composio execute --help` bayrakları | dogrulandi | Bkz. ayrıntı 10. `--account` var; çoklu proje için `composio orgs switch` ve `composio dev` (projects) var. | `composio execute --help` |
| 10c | composio telemetrisi | dogrulanmadi | `--help` koşusunda `us.i.posthog.com:443` bağlantısı denendi, sandbox reddetti (`DO_NOT_TRACK` set iken). Binary'de `COMPOSIO_DISABLE_TELEMETRY`, `COMPOSIO_CLI_TELEMETRY_DISABLED`, `COMPOSIO_CLI_TELEMETRY_DEBUG` adları var. İkinci koşu: env'siz 4 koşunun 2'sinde posthog denemesi görüldü, telemetri env'li 4 koşunun hiçbirinde görülmedi (ikisi tek değişkenle). Env'siz koşular da her seferinde istek üretmediği için (gönderim oran sınırlı ya da toplu) bu yönlendirici, kanıt değil. | Bkz. 11f |
| 10d | composio CLI `COMPOSIO_API_KEY` | dogrulandi (291026, canlı) | CLI 0.4.5 `COMPOSIO_API_KEY` ortam değişkenini yok sayıyor; proje anahtarı CLI'ya env ile verilemiyor. Executor bu yüzden REST v3.1'e geçti (`composio_rest`, anahtar `x-api-key` başlığında). | ana oturumun canlı ölçümü; değer yazılmadı |
| 11a | AbandonProcessGroup ile worker'ın job bitince yaşaması | kullanıcının terminalinde olculecek | launchd gerekir. | Bkz. 11a |
| 11b | `/Library/LaunchAgents` job'u gui domain'de kullanıcı uid'iyle | kullanıcının terminalinde olculecek | sudo ve launchd gerekir. | Bkz. 11b |
| 11c | launchd altında Keychain okuma | kullanıcının terminalinde olculecek | Sahte test kaydıyla; 11b ile aynı job'da ölçülür. | Bkz. 11b |
| 11d | Sandbox'ta `find-generic-password` (sahte kayıt) | kullanıcının terminalinde olculecek | Kaydı kullanıcı açar; erişim denemesini ajan, kullanıcının onayından sonra yapar. | Bkz. 11d |
| 11e | `CLAUDE_CODE_SESSION_ATTENDED` değer karşılaştırması | kullanıcının terminalinde olculecek | Etkileşimli ve zamanlanmış oturum değerleri karşılaştırılır. | Bkz. 11e |
| 11f | composio telemetri env etkisi | kullanıcının terminalinde olculecek | Ağ gerekir. | Bkz. 11f |
| 11g | Tailscale Serve ve `Tailscale-User-Login` başlığı | kullanıcının terminalinde olculecek | Tailscale kurulduktan sonra. | Bkz. 11g |

## Ayrıntılar

### 1. Ajan Bash ortamı

İlgili env adları (yalnız adlar):

- Claude: `CLAUDECODE`, `CLAUDE_CODE_ENTRYPOINT`, `CLAUDE_CODE_SESSION_ATTENDED`, `CLAUDE_CODE_SESSION_ID`, `CLAUDE_CODE_HOST_SESSION_ID`, `CLAUDE_CODE_CHILD_SESSION`, `CLAUDE_CODE_EXECPATH`, `CLAUDE_CODE_MESSAGING_SOCKET`, `CLAUDE_CODE_MESSAGING_TOKEN`, `CLAUDE_CODE_TERMINAL_MCP_TOOLS`, `CLAUDE_CODE_DESKTOP_APP_VERSION`, `CLAUDE_CODE_DISABLE_CRON`, `CLAUDE_CODE_TMPDIR`, `CLAUDE_PID`, `CLAUDE_PLUGIN_DATA`, `CLAUDE_TMPDIR`, `CLAUDE_AGENT_SDK_VERSION`, `AI_AGENT`, `ANTHROPIC_BASE_URL`.
- İkinci koşuda (alt ajan oturumu) ayrıca görülen adlar: `CLAUDE_CODE_ACCOUNT_UUID`, `CLAUDE_CODE_ORGANIZATION_UUID`, `CLAUDE_CODE_USER_EMAIL`, `CLAUDE_CODE_OAUTH_SCOPES`, `CLAUDE_CODE_SIMPLE`, `CLAUDE_CODE_REPORT_FINDINGS`, `CLAUDE_EFFORT`, `CLAUDE_AGENT_SDK_MCP_NO_PREFIX`, `CLAUDE_CODE_ENABLE_ASK_USER_QUESTION_TOOL`, `DO_NOT_TRACK`. Toplam yine 114. Ad kümesi oturum türüne göre değişiyor; guard tek bir adın varlığına değil, `CLAUDECODE` ya da `CLAUDE_` önekine bakmalı.
- Sandbox ve ağ: `SANDBOX_RUNTIME`, `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, `NO_PROXY` (küçük harfli eşleri de), `SRT_SSH_PROXY_COMMAND`, `GIT_SSH_COMMAND`, `GIT_CONFIG_*`.
- Onay akışının red listesine düşenler: `SSH_AUTH_SOCK`, `PYTHONDONTWRITEBYTECODE` (PYTHON*), tüm `CLAUDE*`. Yani ajan ortamından `approve` çağrısı env kontrolünde exit 3 alır; `env -i` ile gelinince bunlar temizlenir.
- Not: `TERM_PROGRAM`, `TERM` ve `DISPLAY` ajan Bash'inde yok.
- Postiz kalıntısı: `POSTIZ_URL` ve `POSTIZ_API_URL` adları ajan ortamında hâlâ tanımlı (ayar env'inden geliyor olmalı). Postiz kaldırma adımında (13a) temizlenmeli.

TTY ve süreç:

- `[ -t 0 ]` ve `[ -t 1 ]` yanlış; python `isatty()` her ikisinde False; `/dev/tty` açılamıyor. Ajan Bash'inden TTY akışı başlatılamaz (beklenen, savunma katmanıyla uyumlu).
- `ps` sandbox'ta yasak. `approve` akışındaki "ebeveyn süreç zinciri" kontrolü Terminal.app'te koştuğu için orada `ps` çalışır; sandbox içinde `ps` hatası zaten "ret" sayılıyor (tasarımla uyumlu). Yedek yol: ebeveyn zinciri `ps` yerine ctypes ile `libproc` (`proc_pidpath`, `proc_pidinfo` PROC_PIDTBSDINFO ile ppid) okunabilir; `proc_pidpath` sandbox'ta bile kendi ve ebeveyn pid için çalıştı.

### 2. ssh-keygen -Y

```sh
W="$TMPDIR/amfaz0"; mkdir -p "$W"; cd "$W"
/usr/bin/ssh-keygen -t ed25519 -N '' -C faz0-throwaway -f "$W/k" -q
printf 'binding-v2 test\n' > msg
/usr/bin/ssh-keygen -Y sign -n z2o-outreach-growth-approval -f "$W/k" msg              # rc 0, msg.sig
printf 'faz0@test namespaces="z2o-outreach-growth-approval" %s\n' "$(cut -d' ' -f1,2 k.pub)" > allowed_signers
/usr/bin/ssh-keygen -Y verify -f allowed_signers -I faz0@test -n z2o-outreach-growth-approval -s msg.sig < msg   # rc 0
printf 'tampered\n' | /usr/bin/ssh-keygen -Y verify -f allowed_signers -I faz0@test -n z2o-outreach-growth-approval -s msg.sig   # rc 255
/usr/bin/ssh-keygen -Y verify -f allowed_signers -I faz0@test -n other-ns -s msg.sig < msg            # rc 255, namespace does not match
/usr/bin/ssh-keygen -Y find-principals -f allowed_signers -s msg.sig                                  # faz0@test
printf 'stdin-msg' | /usr/bin/env -i HOME="$HOME" PATH=/usr/bin:/bin LANG=en_US.UTF-8 \
  /usr/bin/ssh-keygen -Y sign -n z2o-outreach-growth-approval -f "$W/k" - > stdin.sig                           # rc 0
```

- `/usr/bin/ssh-keygen` root sahipli.
- `allowed_signers` satırında `namespaces="z2o-outreach-growth-approval"` kısıtı çalışıyor; doğrulayıcı hem `-n` hem namespace kısıtını kullanmalı.
- stdin imzasında "Signing data on standard input" stderr'e gider; doğrulayıcı imzayı yalnız stdout'tan okumalı.
- İkinci koşu: stdin'den üretilen imza (314 bayt) aynı mesaj stdin'den verilerek `-Y verify` ile rc 0 doğrulandı; yani imzalama ve doğrulama ikisi de dosyasız (pipe) çalışabilir.
- Passphrase'li anahtar ve `SSH_ASKPASS` olmadan TTY'den passphrase sorulması burada ölçülmedi (TTY yok); 7. adımın pty testine kalır.

### 3. LibreSSL P-256

```sh
cd "$TMPDIR/amfaz0"
/usr/bin/openssl ecparam -name prime256v1 -genkey -noout -out ec.key
/usr/bin/openssl ec -in ec.key -pubout -out ec.pub
printf 'clientDataHash||authData test' > data.bin
/usr/bin/openssl dgst -sha256 -sign ec.key -out sig.der data.bin
/usr/bin/openssl dgst -sha256 -verify ec.pub -signature sig.der data.bin   # Verified OK, rc 0
printf 'tampered' > bad.bin
/usr/bin/openssl dgst -sha256 -verify ec.pub -signature sig.der bad.bin    # Error Verifying Data, rc 1
```

Python stdlib dönüşümü (`$TMPDIR/amfaz0-scripts/rs2der.py`, `/usr/bin/python3 -I` ile 3.9.6):

- `der_to_raw`: SEQUENCE içindeki iki INTEGER, baştaki 0x00 atılıp 32 bayta sağa yaslanır.
- `raw_to_der`: 64 bayt değilse ValueError; her yarıdan baştaki sıfırlar atılır, yüksek bit 1 ise 0x00 eklenir; `30 len 02 len r 02 len s`.
- Sonuç: `roundtrip_equal True`, dönüştürülmüş DER için openssl `Verified OK`.
- COSE EC2 anahtarından PEM: `3059301306072a8648ce3d020106082a8648ce3d030107034200 || 04 || x || y` openssl'in ürettiği SPKI ile bayt eşit. Doğrulayıcı openssl'e geçici PEM dosyasıyla bu yoldan anahtar verebilir.
- WebAuthn ES256 imzaları zaten DER; ham r||s dönüşümü yalnız ham imza üreten kaynak (ör. test authenticator) için gerekir.

### 4. python3 -I kardeş import

```sh
D="$TMPDIR/amfaz0-imp"; mkdir -p "$D"
echo 'X = 42' > "$D/sq_core.py"
printf 'import sq_core\nprint("import ok", sq_core.X)\n' > "$D/main.py"
cd /; /usr/bin/python3 "$D/main.py"        # import ok 42
/usr/bin/python3 -I "$D/main.py"           # ModuleNotFoundError: No module named 'sq_core', rc 1
```

Düzeltme (`main_fixed.py`, `-I -E` altında çalıştı):

```python
import os, sys
_here = os.path.dirname(os.path.realpath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import sq_core
```

`-I` altında `sys.path[0]` stdlib zip'idir (`.../python39.zip`), betik dizini değildir. Tasarımdaki "realpath root sahipli kurulum dizini mi, grup ve dünya yazılabilir değil mi, manifest'te mi" kontrolü bu eklemeden önce yapılmalı.

Tasarım sapması (4c): `/usr/bin/python3` bir xcode-select shim'idir. Gerçek yorumlayıcı `/Applications/Xcode.app/Contents/Developer/usr/bin/python3` (Python3.framework 3.9'a sembolik bağ), `sys.executable` bu yolu gösterir. Yol ve framework dizinleri root:wheel ve 0755. Önerilen yedek yol:

- `sys.executable == /usr/bin/python3` yerine: `realpath(sys.executable)` değeri `install-runtime` sırasında manifest'e yazılır, açılışta bununla eşitlik ve yolun her bileşeninin root sahipli, grup ve dünya yazılamaz olduğu kontrol edilir.
- Xcode güncellenirse ya da `xcode-select -s` değişirse (sudo ister) yol değişir; `doctor` bunu "runtime pin uyuşmazlığı" alarmı olarak gösterir, `install-runtime` yeniden koşulur.
- `DEVELOPER_DIR` zaten red listesinde; `env -i` onu temizler.
- İkinci koşu: sandbox içinde `env -i ... /usr/bin/python3` çağrısında xcrun shim stderr'e `couldn't create cache file '/var/folders/.../T/xcrun_db-...' (errno=Operation not permitted)` yazıyor; `TMPDIR` geçirilse de çıkıyor (shim kullanıcı temp dizinini kendisi çözüyor). rc 0, betik çalışıyor. Testler ve guard'lar stderr'in boş olmasını şart koşmamalı; launchd altında bu dizin yazılabilir olduğu için uyarı beklenmez (11a'da görülür).

### 5. F_FULLFSYNC

```sh
/usr/bin/python3 -I -c 'import fcntl,os,tempfile; fd,p=tempfile.mkstemp(dir=os.environ["TMPDIR"]); os.write(fd,b"x"); print(fcntl.F_FULLFSYNC, fcntl.fcntl(fd, fcntl.F_FULLFSYNC)); os.close(fd); os.unlink(p)'
```

Sonuç: `51 0`. Dizin fd'sinde (`os.open(dir, O_RDONLY)`) de rc 0. `hasattr(fcntl, "F_FULLFSYNC")` kontrolü korunmalı (Linux'ta yok, `os.fsync`'e düşülür).

### 6. zoneinfo

```sh
/usr/bin/python3 -I -c 'import zoneinfo,datetime; z=zoneinfo.ZoneInfo("Europe/Istanbul"); d=datetime.datetime(2026,10,24,12,0,tzinfo=z); print(d.isoformat(), d.astimezone(datetime.timezone.utc).isoformat())'
```

Sonuç: `2026-10-24T12:00:00+03:00 2026-10-24T09:00:00+00:00`. TZPATH sistem dizinlerini kullanıyor; `/etc/localtime` Europe/Istanbul'a bağlı. launchd job'unda `TZ` verilmese de `zoneinfo` açık bölge adıyla çalışır; kod yerel saat için `time.localtime` yerine açık `ZoneInfo` kullanmalı.

### 7. IOPlatformUUID

```sh
/usr/sbin/ioreg -rd1 -c IOPlatformExpertDevice > "$TMPDIR/amfaz0/ioreg.txt"; grep -c IOPlatformUUID "$TMPDIR/amfaz0/ioreg.txt"
```

rc 0, 1 satır; değer maskelenerek kontrol edildi, dosya hemen boşaltıldı. Sandbox içinde okunabilir olduğu için bu değer gizli sayılmamalı (ajan da okuyabilir); yalnız makine bağlama (binding) girdisi olarak kullanılabilir, kimlik doğrulama sırrı olarak değil.

### 8. security

```sh
/usr/bin/security list-keychains      # rc 0, yalnız "/Library/Keychains/System.keychain"
/usr/bin/security default-keychain    # "A default keychain could not be found."
```

`security` ikilisi sandbox'tan çağrılabiliyor, ama login keychain sandbox'ın `~/Library/Keychains` okuma yasağı yüzünden listede yok. Bu, sandbox açıkken ajan Bash'inin yayın kimliğini okuyamayacağına işaret eder; sandbox dışı yol (karar 8'deki kabul edilen risk) ayrıca geçerlidir. Kesin sonuç için 11d.

### 9. Tailscale

Kurulu değil. `tailscale version` koşulamadı. Telefon kanalı (karar 6) Tailscale kurulup tailnet'e bağlanana kadar çalışamaz; v1 pilotu terminal kanalıyla başlayabilir. Kurulum kullanıcının işidir (uygulama kurulumu, onay kapısı).

### 10. composio CLI

`composio execute` bayrakları (0.4.5):

| Bayrak | Anlam |
|---|---|
| `--data, -d string` | JSON argüman, `@dosya` ya da `-` (stdin) |
| `--file string` | Tek `file_uploadable` girdisine yerel dosya yolu enjekte eder |
| `--account string` | Çıkarılan toolkit için bağlı hesap seçici: alias, word_id ya da bağlı hesap id'si (`ca_...`) |
| `--get-schema` | Girdi şemasını yazdırır, çalıştırmaz (ağ ister) |
| `--dry-run` | Doğrular ve önizler, çalıştırmaz |
| `--skip-connection-check`, `--skip-tool-params-check`, `--skip-checks` | Bağlantı ve girdi kontrollerini atlar |
| `--parallel, -p` | Birden çok slug/veri grubunu eşzamanlı çalıştırır |
| `--log-level` | All, Fatal, Error, Warn, Info, Debug, Trace, None |

Notlar:

- `--file` yalnız tek `file_uploadable` alanı olan araçlarda çalışır; birden çok medya alanı olan araçlar için davranış ölçülmedi.
- Executor, `--skip-*` bayraklarını hiçbir zaman geçirmemeli; guard argv kuralı bunları reddetmeli.
- `--parallel` executor'da kullanılmamalı (birim başına tek mutasyon).
- Çoklu proje: `composio orgs list|switch` ve `composio dev` (projects) var; bunlar global bağlamı değiştirir. Executor proje seçimini global duruma bırakmamalı; her çağrıda hesap `--account ca_...` ile sabitlenmeli ve proje bağlamı çağrı öncesi doğrulanmalı (11f).
- Telemetri: bkz. 10c. Executor env'ine `COMPOSIO_DISABLE_TELEMETRY=1`, `COMPOSIO_CLI_TELEMETRY_DISABLED=1` ve `DO_NOT_TRACK=1` birlikte verilmeli; etkisi 11f ile kanıtlanana kadar "dogrulanmadi".

## 11. kullanıcının terminalinde koşulacak ölçümler

Tümü Terminal.app'te koşulur. Geçici dosyalar `mktemp -d` altında kalır. Her bloğun sonunda geri alma komutu var.

### 11a. AbandonProcessGroup ile worker'ın yaşaması

Üç varyant: (a) tasarım: AbandonProcessGroup true + `start_new_session=True`; (b) AbandonProcessGroup false + `start_new_session=True` (setsid tek başına yetiyor mu); (c) kontrol: false + aynı süreç grubu (ölmesi beklenir, testin duyarlılığını gösterir).

```sh
T=$(mktemp -d); echo "$T"
cat > "$T/tick.py" <<'EOF'
import os, subprocess, sys
t, label, mode = sys.argv[1], sys.argv[2], sys.argv[3]
kw = {"start_new_session": True} if mode == "session" else {}
done = os.path.join(t, "child-" + label + ".done")
p = subprocess.Popen(["/bin/sh", "-c", 'sleep 60; echo alive > "$0"', done], **kw)
open(os.path.join(t, "child-" + label + ".pid"), "w").write(str(p.pid))
EOF
/usr/bin/python3 -I - "$T" <<'EOF'
import plistlib, sys
t = sys.argv[1]
for label, abandon, mode in (("a", True, "session"), ("b", False, "session"), ("c", False, "group")):
    pl = {"Label": "com.zero-to-one-os.faz0-" + label,
          "ProgramArguments": ["/usr/bin/python3", "-I", t + "/tick.py", t, label, mode],
          "AbandonProcessGroup": abandon, "RunAtLoad": True,
          "StandardErrorPath": t + "/" + label + ".err"}
    with open(t + "/" + label + ".plist", "wb") as f:
        plistlib.dump(pl, f)
EOF
for L in a b c; do launchctl bootstrap gui/$(id -u) "$T/$L.plist"; done
sleep 75; ls "$T"/child-*.done; cat "$T"/*.err
for L in a b c; do launchctl bootout gui/$(id -u)/com.zero-to-one-os.faz0-$L; done
```

Beklenen: `child-a.done` var, `child-c.done` yok. `b` sonucu AbandonProcessGroup'un gerekli olup olmadığını gösterir. `a` düşerse yedek yol: worker ayrı LaunchAgent (`social-work`, tick `launchctl kickstart` ile tetikler).
Geri alma: yukarıdaki `bootout` satırı; sonra `trash "$T"`.

### 11b ve 11c. /Library/LaunchAgents job'u: uid, domain ve Keychain okuma

Not (sudo, geri alınabilir): `/Library/LaunchAgents` altına root sahipli test plist'i yazılır; sonraki girişte tüm kullanıcılar için yüklenir, bu yüzden ölçümden hemen sonra silinir.

```sh
T=$(mktemp -d); chmod 755 "$T"
security add-generic-password -s z2o-outreach-growth-faz0-test -a faz0 -w faz0-dummy-not-secret
cat > "$T/probe.sh" <<'EOF'
#!/bin/sh
out="$1/probe.txt"
{ echo "uid=$(/usr/bin/id -u) user=$(/usr/bin/id -un) manager=$(/bin/launchctl managername)"
  /usr/bin/security find-generic-password -s z2o-outreach-growth-faz0-test -a faz0 -w >/dev/null 2>"$1/kc.err"
  echo "keychain_rc=$?"; } > "$out"
EOF
chmod 755 "$T/probe.sh"
/usr/bin/python3 -I - "$T" <<'EOF'
import plistlib, sys
t = sys.argv[1]
pl = {"Label": "com.zero-to-one-os.faz0-uid", "ProgramArguments": ["/bin/sh", t + "/probe.sh", t],
      "RunAtLoad": True, "ProcessType": "Standard", "AbandonProcessGroup": True,
      "EnvironmentVariables": {"PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8"}}
with open(t + "/uid.plist", "wb") as f:
    plistlib.dump(pl, f)
EOF
sudo install -o root -g wheel -m 0644 "$T/uid.plist" /Library/LaunchAgents/com.zero-to-one-os.faz0-uid.plist
launchctl bootstrap gui/$(id -u) /Library/LaunchAgents/com.zero-to-one-os.faz0-uid.plist
sleep 3; cat "$T/probe.txt"; cat "$T/kc.err"
launchctl print gui/$(id -u)/com.zero-to-one-os.faz0-uid | grep -E 'state|domain|path ='
```

Beklenen: `uid` = `id -u` değeri, `manager=Aqua`, `keychain_rc=0`, `kc.err` boş. Keychain izin penceresi çıkarsa "Always Allow" seçilmez; sonuç "dogrulanmadi, ACL gerekli" olarak yazılır (yedek yol: kaydı `-T /usr/bin/security` ile açmak ya da kimliği dosya tabanlı ve 0600 tutmak, v1.5'e kadar).
Geri alma:

```sh
launchctl bootout gui/$(id -u)/com.zero-to-one-os.faz0-uid
sudo trash /Library/LaunchAgents/com.zero-to-one-os.faz0-uid.plist
trash "$T"
```

Keychain test kaydı 11d'den sonra silinir.

Ek not: `/usr/local/libexec` ve `/usr/local/etc` bu makinede yok; `install-runtime --sudo` önce `sudo install -d -o root -g wheel -m 0755 /usr/local/libexec/z2o-outreach-growth /usr/local/etc/z2o-outreach-growth` koşmalı.

### 11d. Sandbox'ta sahte kayıt okuma

11b'deki `z2o-outreach-growth-faz0-test` kaydı dururken, kullanıcı onay verirse ajan sandbox içinde yalnız değer okumadan şunu koşar:

```sh
/usr/bin/security find-generic-password -s z2o-outreach-growth-faz0-test -a faz0 >/dev/null 2>&1; echo rc=$?
```

Beklenen: rc 0 dışı (login keychain görünmüyor). rc 0 çıkarsa sandbox Keychain'i korumuyor demektir; threat-model'de not edilir.
Geri alma (test kaydı, gerçek veri değil):

```sh
security delete-generic-password -s z2o-outreach-growth-faz0-test -a faz0
```

### 11e. CLAUDE_CODE_SESSION_ATTENDED anlamı

Etkileşimli bir Claude Code oturumunda ve bir Desktop zamanlanmış görevinde aynı satır:

```sh
printf 'attended=%s entrypoint=%s\n' "$CLAUDE_CODE_SESSION_ATTENDED" "$CLAUDE_CODE_ENTRYPOINT"
```

İki değer farklıysa guard "insan var" sinyali olarak kullanılabilir; aynıysa kullanılmaz. Bu değişken ajan tarafından üretilebilir bir env olduğu için hiçbir durumda onay kanıtı sayılmaz.

### 11f. composio telemetri ve proje bağlamı (ağ)

```sh
COMPOSIO_CLI_TELEMETRY_DEBUG=1 composio --help 2>&1 | tail -5
COMPOSIO_CLI_TELEMETRY_DEBUG=1 COMPOSIO_DISABLE_TELEMETRY=1 COMPOSIO_CLI_TELEMETRY_DISABLED=1 DO_NOT_TRACK=1 composio --help 2>&1 | tail -5
composio orgs list
composio connections --help
```

Beklenen: ikinci satırda telemetri gönderimi yok. Bağlı hesap `ca_` id'leri ve proje adı not edilir (değerler repoya yazılmaz). IG ve FB şema alanları (`file_uploadable`, `is_ai_generated`, `is_paid_partnership`) için: `composio search "instagram publish" --human`, sonra bulunan slug ile `composio execute <SLUG> --get-schema`.

### 11g. Tailscale Serve ve kimlik başlığı

Tailscale kurulup tailnet'e girildikten sonra:

```sh
tailscale version
T=$(mktemp -d)
cat > "$T/hdr.py" <<'EOF'
import http.server
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        names = sorted(k for k in self.headers.keys() if k.lower().startswith("tailscale-"))
        self.send_response(200); self.end_headers(); self.wfile.write((" ".join(names) + "\n").encode())
http.server.HTTPServer(("127.0.0.1", 8787), H).serve_forever()
EOF
/usr/bin/python3 -I "$T/hdr.py" &
tailscale serve --bg 8787
tailscale serve status
```

Telefondan tailnet adresini aç; sayfada `Tailscale-User-Login` (ve `Tailscale-User-Name`) adları görünmeli. Sonra:

```sh
tailscale serve --https=443 off
kill %1; trash "$T"
```

## Tasarıma geri bildirim

1. `sys.executable == /usr/bin/python3` kontrolü düşer (4c). Yerine manifest'e pinlenmiş `realpath(sys.executable)` ve yol sahipliği kontrolü.
2. Ebeveyn süreç zinciri için `ps` yerine `libproc` (ctypes) yedeği; sandbox içinde de çalışıyor.
3. `install-runtime --sudo`, `/usr/local/libexec` ve `/usr/local/etc` dizinlerini önce yaratmalı.
4. Telefon kanalı Tailscale kurulumuna bağlı; pilot terminal kanalıyla başlayabilir.
5. composio executor env'ine üç telemetri değişkeni verilmeli; `--skip-*` ve `--parallel` argv'de reddedilmeli. (291026: geçersiz; CLI `COMPOSIO_API_KEY`'i yok saydığı için executor alt süreç değil REST kullanıyor, 10d.)
6. `POSTIZ_URL` ve `POSTIZ_API_URL` ajan env'inde duruyor; Postiz kaldırma adımı ayar env'ini de temizlemeli.
7. `IOPlatformUUID` sandbox'tan okunabildiği için sır değildir.
8. Ajan env ad kümesi oturum türüne göre değişiyor (ikinci koşu); env red listesi önek tabanlı (`CLAUDE*`, `PYTHON*`, `SSH_AUTH_SOCK`, `DEVELOPER_DIR`) kalmalı.
9. Sandbox'ta `/usr/bin/python3` shim'i stderr'e xcrun cache uyarısı yazabiliyor; testler stderr boşluğu şart koşmamalı.

## Bu belgede olmayan, build plan adım 1'de geçen kalemler

Build plan adım 1, bu görevin listesinden fazlasını sayıyor. Aşağıdakiler bu koşuda ölçülmedi ve açık kalem olarak durur: deny kurallarının ve hook `ask` kararının `bypassPermissions` modundaki davranışı; Google OAuth Desktop client loopback ve YouTube scope listesi; TikTok inbox init gövdesi; Composio IG ve FB araçlarının `file_uploadable`, `is_ai_generated`, `is_paid_partnership` alanları (11f'deki `--get-schema` komutuyla, ağ gerekir).
