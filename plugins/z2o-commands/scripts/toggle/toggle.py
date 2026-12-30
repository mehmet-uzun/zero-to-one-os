#!/usr/bin/env python3
"""Aç/kapat bayrakları: hook tabanlı özellikler flags.json'dan okunur, plugin türü claude CLI ile açılır.

Kullanım: toggle.py status [ad] [--json] | on <ad> | off <ad> | mode <ad> <mod> | <ad> <mod> | set <ad> <anahtar> <değer>
          | guard [strict|normal] [--dry-run]
Örnek: jev-router off|shadow|inject (mode jev-router <mod> kısaltması), set jev-router kontrol_orani 0.2,
set jev-router izole_ok on|off (yalıtılmış dizinde dış servise gidilsin mi), set trail izole_ok on|off,
set jev-router ajan_modeli oneri|uygula|kapali (core agent-scope-gate: alt ajan modeli yalnız günlüğe önerilir, Agent
çağrısına updatedInput.model ile uygulanır ya da hiç işlenmez; varsayılan oneri).
jev-router varsayılanları (sözleşme G) bu dosyadadır; jev_hook.py VARSAYILAN ve core session-rules.py JEV_VARSAYILAN kopyadır
(ayrı plugin'ler birbirini import edemez, tests/test_toggle.py eşitliği denetler). Eski anahtarlar (gunluk_tavan istek
sayısı, kapsam) dosyada okunur ve set ile yazılabilir.
status jev-router ayrıca bir izleme satırı basar: <AM_ROUTER_EVENTS_DIR ya da ~/.claude/master-local/router>/route-events.jsonl
(am-route/1) son 7 gün satır sayısı, kol ve status dağılımı, error+timeout oranı (payda: kol inject ya da shadow), latency_ms
p95 ve toplam usd. Dosyanın yalnız son 8 MB'ı okunur.
--dry-run her yazma komutunda geçerlidir: ortaya çıkacak durumu yazdırır, dosyaya ve plugin ayarına dokunmaz.
Bayrak dosyası: $AM_FLAGS_FILE ya da ~/.claude/master-local/flags.json
Hook'lar dosyayı kendisi okur; anahtar ya da dosya yoksa (ya da dosya bozuksa) aşağıdaki varsayılan geçerlidir.
Dosya var ama ayrıştırılamıyorsa (bozuk JSON, BOM, üst düzeyi nesne değil) yazma komutları dosyayı ezmeden durur.
guard: korkuluk modu profildeki guard.mode anahtarına yazılır (profil yolu _am_profile.profile_path); hook'lar her çağrıda
okur, yeniden başlatma gerekmez. MASTER_GUARD_PROFILE ortam değişkeni profilden önce gelir. Profil bozuksa yazılmaz.
"""
import json, math, os, re, subprocess, sys, tempfile, time

OZELLIKLER = {
    # izole_ok: yalıtılmış dizinde (isolated-dirs.txt, AM_ISOLATED_DIRS) çalışsın mı. Yalıtılmış dizinden üçüncü taraf servise
    # veri gitmez: dış servise giden jev-router varsayılan kapalı, yerel (127.0.0.1) trail varsayılan açık.
    "jev-router": {"tur": "flag",
                   "varsayilan": {"on": True, "mode": "inject", "kontrol_orani": 0.2, "istem": True, "plan": True,
                                  "ajan_modeli": "oneri", "gunluk_tavan_usd": 1.0, "model": "jev-1.13.0", "izole_ok": False,
                                  "esik_birincil": 0.5, "esik_gerekli": 0.2},
                   "modlar": ["off", "shadow", "inject"],
                   "ayarlar": {"kontrol_orani": "oran", "istem": "bool", "plan": "bool", "ajan_modeli": ["oneri", "uygula", "kapali"],
                               "gunluk_tavan_usd": "pozitif_sayi", "model": "model_adi", "izole_ok": "bool",
                               "esik_birincil": "oran", "esik_gerekli": "oran",
                               "esik_sira": "oran",  # yalnız sıralama eşiği; yoksa esik_birincil (varsayılan sözlükte yok)
                               "gunluk_tavan": "pozitif_int", "kapsam": ["skills", "hepsi"]},  # son ikisi eski anahtarlar
                   "yalitim": True, "izleme": True, "ne": "Jev yönlendirici motoru (core router.py, TypeSafe Jev API)"},
    "trail": {"tur": "flag", "varsayilan": {"on": False, "izole_ok": True}, "ayarlar": {"izole_ok": "bool"},
              "ne": "agenttrail Map köprüsü (z2o-os hook'ları)"},
    "z2o-outreach-growth": {"tur": "plugin", "plugin": "z2o-outreach-growth@zero-to-one-os", "ne": "LinkedIn skill paketi"},
    "z2o-game-3d": {"tur": "plugin", "plugin": "z2o-game-3d@zero-to-one-os", "ne": "Oyun geliştirme stüdyosu paketi"},
    "z2o-startup-founder": {"tur": "plugin", "plugin": "z2o-startup-founder@zero-to-one-os", "ne": "App ve tool iş yaşam döngüsü paketi"},
    # z2o-outreach-growth yalıtımı kendisi uygular: ingest, yalıtılmış içerik kökünü reddeder (yapılandırma bozuksa da reddeder).
    "z2o-outreach-growth": {"tur": "plugin", "plugin": "z2o-outreach-growth@zero-to-one-os",
                  "ne": "Yerel sosyal yayın kuyruğu (z2o-guards ile birlikte açılır)"},
    "z2o-guards": {"tur": "plugin", "plugin": "z2o-guards@zero-to-one-os", "ne": "Kod korkulukları (kural gevşetme, test zayıflatma, MCP yapılandırması)"},
    "z2o-guards": {"tur": "plugin", "plugin": "z2o-guards@zero-to-one-os", "ne": "İçerik ve yayın kapıları (reklam hesabı, e-posta ve mesaj gönderimi)"},
    "z2o-guards": {"tur": "plugin", "plugin": "z2o-guards@zero-to-one-os", "ne": "Geliştirme lint'i (Playwright spec, UI, skill dosyası)"},
    "z2o-guards": {"tur": "plugin", "plugin": "z2o-guards@zero-to-one-os",
                      "ne": "Operasyon (denetim defteri, bütçe kapısı, ayar değişikliği kapısı, oturum özeti)"},
    "z2o-mcp": {"tur": "plugin", "plugin": "z2o-mcp@zero-to-one-os", "ne": "İsteğe bağlı MCP sunucuları"},
}


def yol():
    return os.environ.get("AM_FLAGS_FILE") or os.path.expanduser("~/.claude/master-local/flags.json")


def oku():
    """Döner: (bayraklar, bozuk). Dosya yoksa ({}, False); var ama ayrıştırılamıyorsa ya da nesne değilse ({}, True)."""
    try:
        with open(yol(), encoding="utf-8") as f:
            d = json.load(f)
    except FileNotFoundError:
        return {}, False
    except (OSError, ValueError):
        return {}, True
    return (d, False) if isinstance(d, dict) else ({}, True)


def yaz(d):
    p = yol()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


_PROFIL = []


def profil_okuyucu():
    """../_am_profile.py (plugins/z2o-os/scripts/profile.py'nin bayt kopyası): izole dizinlerin tek okuyucusu; importlib ile
    (stdlib profile modülüyle çakışmaz). Yüklenemezse None."""
    if not _PROFIL:
        try:
            import importlib.util
            yol = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_am_profile.py")
            spec = importlib.util.spec_from_file_location("am_profile", yol)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _PROFIL.append(m)
        except Exception:
            _PROFIL.append(None)
    return _PROFIL[0]


def yalitim_uyarisi(ad, s=None):
    """Yalıtım "bu dizinden dış servise veri gitmez" demektir; yalnız dış servise giden özellik ("yalitim": True) uyarı alır."""
    if not OZELLIKLER[ad].get("yalitim"):
        return ""
    if isinstance(s, dict) and s.get("izole_ok") is True:
        return "  NOT: izole_ok açık; yalıtılmış dizinlerde de dış servise (Jev API) istek gider"
    # Hook ile aynı okuyucu (_am_profile.isolation_state): AM_ISOLATED_DIRS, <MASTER_LOCAL_DIR ya da $HOME/.claude/master-local>/
    # isolated-dirs.txt ya da profil isolated_dirs[] yapılandırmadır; bozuk yapılandırma da hook'u kapatır (fail-closed).
    ev = os.environ.get("HOME") or os.path.expanduser("~")
    kok = os.environ.get("MASTER_LOCAL_DIR") or os.path.join(ev, ".claude", "master-local")
    dis = ", ".join(a for a, o in OZELLIKLER.items() if o.get("yalitim"))
    P = profil_okuyucu()
    if P is None:
        return f"  UYARI: profil okuyucusu (_am_profile.py) yüklenemedi; dış servise giden özellikler ({dis}) çalışmaz"
    st = P.isolation_state()
    if st["error"]:
        return f"  UYARI: yalıtım yapılandırması okunamadı ({st['error']}); dış servise giden özellikler ({dis}) çalışmaz"
    if st["configured"]:
        return ""
    return (f"  UYARI: {os.path.join(kok, 'isolated-dirs.txt')} yok ve profilde ({P.profile_path()}) isolated_dirs yok; "
            f"dış servise giden özellikler ({dis}) çalışmaz (ağa çıkmaz, günlük yazmaz)")


def durum(d, ad):
    oz = OZELLIKLER[ad]
    if oz["tur"] == "plugin":
        return {"tur": "plugin", "plugin": oz["plugin"], "not": "durum: claude plugin list"}
    return {**oz["varsayilan"], **(d.get(ad) if isinstance(d.get(ad), dict) else {})}


def olay_yolu():
    return os.path.join(os.environ.get("AM_ROUTER_EVENTS_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "master-local",
                                                                                "router"), "route-events.jsonl")


def olay_satirlari(gun=7, sinir=8 * 1024 * 1024):
    """route-events.jsonl'in son gun günlük am-route/1 satırları; dosya yoksa None. Bozuk satır atlanır."""
    try:
        with open(olay_yolu(), "rb") as f:
            f.seek(0, 2)
            boy = f.tell()
            f.seek(max(0, boy - sinir))
            veri = f.read()
    except OSError:
        return None
    satirlar = veri.split(b"\n")
    if boy > sinir:
        satirlar = satirlar[1:]  # yarım ilk satır
    alt = time.time() - gun * 86400
    out = []
    for h in satirlar:
        try:
            s = json.loads(h)
        except ValueError:
            continue
        if isinstance(s, dict) and s.get("schema") == "am-route/1" and sayi(s.get("ts")) and s["ts"] >= alt:
            out.append(s)
    return out


def sayi(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def dagilim(sayac):
    return ", ".join(f"{k} {n}" for k, n in sorted(sayac.items(), key=lambda x: (-x[1], x[0]))) or "-"


def izleme_satiri(s):
    """jev-router tek satır: etkin mod, kontrol oranı, son 7 gün route-events özeti."""
    kill = (os.environ.get("JEV_ROUTER") or "").strip().lower()
    if s.get("on") is not True:
        mod = "off (on false)"
    elif kill and kill not in ("shadow", "inject"):
        mod = f"off (JEV_ROUTER={kill})"
    else:
        mod = str(s.get("mode"))
    satirlar = olay_satirlari()
    kol, status = {}, {}
    for r in satirlar or []:
        kol[str(r.get("kol") or "?")] = kol.get(str(r.get("kol") or "?"), 0) + 1
        status[str(r.get("status") or "?")] = status.get(str(r.get("status") or "?"), 0) + 1
    jev = [r for r in satirlar or [] if r.get("kol") in ("inject", "shadow")]
    hata_n = sum(1 for r in jev if r.get("status") in ("error", "timeout"))
    oran = f"%{100.0 * hata_n / len(jev):.1f} ({hata_n}/{len(jev)})" if jev else "-"
    gec = sorted(r["latency_ms"] for r in satirlar or [] if sayi(r.get("latency_ms")))
    p95 = f"{int(round(gec[max(0, math.ceil(0.95 * len(gec)) - 1)]))} ms" if gec else "-"
    usd = sum(r["usd"] for r in satirlar or [] if sayi(r.get("usd")))
    yok = " (route-events.jsonl yok)" if satirlar is None else ""
    return (f"  izleme (son 7 gün): mod {mod}, kontrol oranı {s.get('kontrol_orani')}; {len(satirlar or [])} satır{yok}; "
            f"kol {dagilim(kol)}; status {dagilim(status)}; error+timeout {oran}; p95 {p95}; USD (istem anı) {usd:.6f}")


def hata(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def kaydet(d, bozuk, ad, s, dry):
    """Flag türü yazma: --dry-run'da yalnız ortaya çıkacak durumu yazdırır; bozuk dosyayı ezmez."""
    if dry:
        print(f"{ad}: {json.dumps(s, ensure_ascii=False)}  (dry-run, yazılmadı)")
        return 0
    if bozuk:
        hata(f"{yol()} okunamadı (bozuk JSON ya da nesne değil); diğer ayarlar kaybolmasın diye yazılmadı. "
             "Dosyayı düzeltin ya da kenara alın (trash), sonra komutu yeniden çalıştırın.")
    d[ad] = s
    yaz(d)
    print(f"{ad}: {json.dumps(s, ensure_ascii=False)}")
    return 0


def ozellik(ad):
    if ad not in OZELLIKLER:
        hata(f"bilinmeyen özellik: {ad}; geçerli: {', '.join(OZELLIKLER)}")
    return OZELLIKLER[ad]


GUARD_MODLARI = ("normal", "strict")


def mod_okuyucu():
    """../_am_mode.py (hook'ların ortak yardımcısının bayt kopyası) ile etkin mod; yüklenemezse None."""
    try:
        import importlib.util
        yol = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_am_mode.py")
        spec = importlib.util.spec_from_file_location("am_mode", yol)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m.mode()
    except Exception:
        return None


def profil_yolu():
    P = profil_okuyucu()
    if P is not None:
        return P.profile_path()
    return os.environ.get("AM_PROFILE") or os.path.expanduser("~/.config/zero-to-one-os/profile.json")


def guard(a, dry):
    """guard [strict|normal]: mevcut modu yazdırır ya da profilde guard.mode'u değiştirir (diğer anahtarlar korunur)."""
    p = profil_yolu()
    try:
        with open(p, encoding="utf-8") as f:
            prof = json.load(f)
        if not isinstance(prof, dict):
            raise ValueError("nesne değil")
    except FileNotFoundError:
        prof = {}
    except (OSError, ValueError):
        hata(f"{p} okunamadı (bozuk JSON ya da nesne değil); profil ezilmesin diye yazılmadı. Dosyayı düzeltin, sonra "
             "komutu yeniden çalıştırın.")
    g = prof.get("guard") if isinstance(prof.get("guard"), dict) else {}
    simdi = g.get("mode") if g.get("mode") in GUARD_MODLARI else "normal"
    env = os.environ.get("MASTER_GUARD_PROFILE", "").strip().lower()
    if len(a) < 2:
        etkin = mod_okuyucu()
        not_ = f"  (etkin: {etkin}, MASTER_GUARD_PROFILE profilden önce gelir)" if etkin and etkin != simdi else ""
        print(f"guard: {simdi}{not_}  ({p})")
        return 0
    yeni = a[1].lower()
    if yeni not in GUARD_MODLARI:
        hata(f"geçersiz guard modu: {a[1]}; geçerli: {', '.join(GUARD_MODLARI)}")
    if dry:
        print(f"guard: {simdi} -> {yeni}  (dry-run, {p} yazılmadı)")
        return 0
    prof["guard"] = dict(g, mode=yeni)
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(p)), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(prof, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, p)
    uyari = f"  UYARI: MASTER_GUARD_PROFILE={env} ayarlı, bu oturumda o geçerli" if env in GUARD_MODLARI and env != yeni else ""
    print(f"guard: {yeni}  ({p}){uyari}")
    return 0


def main(argv):
    dry = "--dry-run" in argv
    js = "--json" in argv
    a = [x for x in argv if not x.startswith("--")]
    if not a:
        a = ["status"]
    komut = a[0]
    if komut == "guard":
        return guard(a, dry)
    d, bozuk = oku()
    if komut == "status":
        if bozuk:
            print(f"UYARI: {yol()} okunamadı (bozuk JSON ya da nesne değil); varsayılanlar gösteriliyor", file=sys.stderr)
        adlar = [a[1]] if len(a) > 1 else list(OZELLIKLER)
        for ad in adlar:
            ozellik(ad)
        sonuc = {ad: durum(d, ad) for ad in adlar}
        if js:
            print(json.dumps(sonuc, ensure_ascii=False))
        else:
            for ad, s in sonuc.items():
                print(f"{ad}: {json.dumps(s, ensure_ascii=False)}  ({OZELLIKLER[ad]['ne']})")
                if OZELLIKLER[ad].get("izleme"):
                    print(izleme_satiri(s))
                u = yalitim_uyarisi(ad, s)
                if u:
                    print(u)
        return 0
    if komut in ("on", "off"):
        if len(a) < 2:
            hata("kullanım: toggle.py on|off <ad>")
        oz = ozellik(a[1])
        if oz["tur"] == "plugin":
            cmd = ["claude", "plugin", "enable" if komut == "on" else "disable", oz["plugin"]]
            if dry:
                print(" ".join(cmd))
                return 0
            return subprocess.run(cmd).returncode
        s = durum(d, a[1])
        s["on"] = komut == "on"
        return kaydet(d, bozuk, a[1], s, dry)
    if komut in OZELLIKLER and OZELLIKLER[komut].get("modlar") and len(a) == 2:
        a = ["mode", komut, a[1]]  # kısa biçim: toggle.py jev-router off|shadow|inject
        komut = "mode"
    if komut == "mode":
        if len(a) < 3:
            hata("kullanım: toggle.py mode <ad> <mod>")
        oz = ozellik(a[1])
        if a[2] not in oz.get("modlar", []):
            hata(f"geçersiz mod: {a[2]}; geçerli: {', '.join(oz.get('modlar', [])) or 'yok'}")
        s = durum(d, a[1])
        s["mode"] = a[2]
        return kaydet(d, bozuk, a[1], s, dry)
    if komut == "set":
        if len(a) < 4:
            hata("kullanım: toggle.py set <ad> <anahtar> <değer>")
        oz = ozellik(a[1])
        kural = oz.get("ayarlar", {}).get(a[2])
        if kural is None:
            hata(f"ayarlanamaz: {a[1]}.{a[2]}; izinli: {', '.join(oz.get('ayarlar', {})) or 'yok'}")
        if kural == "bool":
            if a[3] not in ("on", "off"):
                hata(f"geçersiz değer: {a[3]}; geçerli: on, off")
            deger = a[3] == "on"
        elif kural in ("oran", "pozitif_sayi"):
            try:
                deger = float(a[3])
            except ValueError:
                deger = float("nan")
            if not math.isfinite(deger) or (kural == "oran" and not 0 <= deger <= 1) or (kural == "pozitif_sayi" and deger <= 0):
                hata(f"{a[2]} " + ("0 ile 1 arasında bir sayı olmalı" if kural == "oran" else "pozitif bir sayı olmalı"))
        elif kural == "model_adi":
            if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", a[3]):
                hata(f"geçersiz model adı: {a[3]} (harf, rakam, nokta, alt çizgi, tire; en çok 64)")
            deger = a[3]
        elif kural == "pozitif_int":
            try:
                deger = int(a[3])
            except ValueError:
                deger = 0
            if deger <= 0:
                hata(f"{a[2]} pozitif tam sayı olmalı")
        elif a[3] in kural:
            deger = a[3]
        else:
            hata(f"geçersiz değer: {a[3]}; geçerli: {', '.join(kural)}")
        s = durum(d, a[1])
        s[a[2]] = deger
        return kaydet(d, bozuk, a[1], s, dry)
    hata("kullanım: toggle.py status [ad] [--json] | on <ad> | off <ad> | mode <ad> <mod> | <ad> <mod> | set <ad> <anahtar> <değer> "
         "| guard [strict|normal] [--dry-run]")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
