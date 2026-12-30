#!/usr/bin/env python3
"""z2o-router: jev-skill-router (vendor/) için açılıp kapanan UserPromptSubmit sarmalayıcısı.

Akış (her adımda hata olursa sessizce exit 0, fail-open):
  1. Bayrak kapalı (flags.json "jev-router".on false), JEV_ROUTER boş, "shadow" ya da "inject" dışında (off, OFF, 0, false ...), yalıtılmış alan (cwd, izole dizin birleşimindeki bir
     dizinin altında: isolated-dirs.txt, AM_ISOLATED_DIRS ya da profil isolated_dirs[]; okuyucu _am_profile.py) ve "jev-router".izole_ok true değil, alt ajan girdisi ya da harness bildirimi
     (task-notification, system-reminder ...): hiçbir şey yazmadan çık. Yalıtım "bu dizinden dış servise veri gitmez" demektir; Jev API dış
     servis olduğu için yalıtılmış dizinde varsayılan kapalıdır, izole_ok true (toggle.py set jev-router izole_ok on) açıkça açar.
  2. Yalıtım listesi hiç yapılandırılmamışsa ya da bozuksa (fail-closed) ağ çağrısı yapılmaz ve hiçbir satır yazılmaz; hangi dizinin
     yalıtık olduğu bilinemediği için yerel günlüğe de iz düşmez.
     Ucuz atlama nedenleri (boş, slash komutu, 12 karakterden kısa, 4000 karakterden uzun, bilinmeyen mod):
     ağsız tek günlük satırı, çık.
  3. mode "shadow": ayrık çocuk süreç başlatılır (upstream deseni), hook hemen döner, stdout boş kalır.
     mode "inject": 3 sn bütçeyle satır içinde çalışır; öneri varsa upstream'in <skill_relevance> bloğu bağlama eklenir.
     Duvar saati: inject 4 sn (hooks.json timeout 5), shadow çocuğu 35 sn; aşılırsa "timeout" satırı yazılır ve çıkılır.
  4. İşleyici: API anahtarı (TYPESAFE_API_KEY ve upstream sırası, CLAUDE_JEV_API_KEY, sonra macOS Keychain
     "typesafe-api-key"); yoksa durum "no_key". Günlük istek tavanı (flags.json "jev-router".gunluk_tavan, varsayılan 300
     API isteği/gün) doluysa durum "cap". Sonra upstream roster + router.suggest çağrılır; her API isteğinden önce sayaçtan
     kilit altında bir istek ayrılır (eşzamanlı istemler ve istem başına birden çok istek tavanı aşmaz), ayrılamazsa "cap".

Günlük: $AM_JEV_ROUTER_DIR ya da ~/.claude/master-local/jev-router/decisions.jsonl (0600). Prompt metni ve anahtar yazılmaz.
Bayrak: $AM_FLAGS_FILE ya da ~/.claude/master-local/flags.json; dosya yoksa ya da bozuksa varsayılan VARSAYILAN
(sözleşme G; plugins/commands/scripts/toggle/toggle.py OZELLIKLER ile aynı; bu betik "off" modunu skip olarak günlüğe yazar).
İsteğe bağlı bayrak anahtarları: gunluk_tavan (int), kapsam ("skills" varsayılan | "hepsi": z2o-os kütüphane yöntemleri de aday),
izole_ok (bool, varsayılan false: yalıtılmış dizinde de çalış).
Test ve hata ayıklama: AM_JEV_ROUTER_STUB=<json> (sıralı sahte API yanıtları, ağ yok), AM_JEV_ROUTER_NO_KEYCHAIN=1.
"""
import json, os, sys, time

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDOR = os.path.join(KOK, "vendor")
OZELLIK = "jev-router"
# Sözleşme G varsayılanları; tek kaynak commands toggle.py (tests/test_toggle.py eşitliği denetler).
VARSAYILAN = {"on": True, "mode": "inject", "kontrol_orani": 0.2, "istem": True, "plan": True, "ajan_modeli": "oneri",
              "gunluk_tavan_usd": 1.0, "model": "jev-1.13.0", "izole_ok": False, "esik_birincil": 0.5, "esik_gerekli": 0.2}
MODLAR = ("shadow", "inject")
GUNLUK_TAVAN = 300
INJECT_BUTCE_S = 3.0
SHADOW_BUTCE_S = 30.0
# Duvar saati (t0'dan): urllib timeout'u soket işlemi başına ve DNS'i kapsamaz, bütçe ise yalnız istekler arasında denetlenir.
# inject: hooks.json timeout'u 5 sn, süreç açılışı ve çıkış için pay bırakılır. shadow: ayrık çocuk süresiz yaşamasın.
INJECT_DUVAR_S = 4.0
SHADOW_DUVAR_S = SHADOW_BUTCE_S + 5
_ASILI = []  # süresi dolup beklenmeyen iş parçacıkları; main() bunlar varsa os._exit ile çıkar
EN_KISA, EN_UZUN = 12, 4000
HARNESS_ETIKETLERI = ("<bash-input", "<bash-stdout", "<bash-stderr", "<command-name", "<command-message",
                      "<local-command-stdout", "<local-command-caveat", "<system-reminder", "<task-notification",
                      "<agent-message", "<scheduled-task", "<heartbeat", "<send_user_message_question_reply",
                      "<task>\nRun a stop-gate review")
KEYCHAIN_SERVIS = "typesafe-api-key"


# ---- ucuz yardımcılar (kapalı yol yalnız bunları kullanır) ----------------------------------------
def bayrak():
    yol = os.environ.get("AM_FLAGS_FILE") or os.path.join(os.path.expanduser("~"), ".claude", "master-local", "flags.json")
    try:
        with open(yol, encoding="utf-8") as f:
            d = json.load(f)
        s = d.get(OZELLIK) if isinstance(d, dict) else None
    except Exception:
        s = None
    return {**VARSAYILAN, **(s if isinstance(s, dict) else {})}


_PROFIL = []


def profil_okuyucu():
    """Aynı dizindeki _am_profile.py (plugins/z2o-os/scripts/profile.py'nin bayt kopyası, tools/vendor-profile.py üretir): izole
    dizinlerin tek okuyucusu. stdlib profile modülüyle çakışmasın diye importlib ile yüklenir; yüklenemezse None (fail-closed)."""
    if not _PROFIL:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("am_profile", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_am_profile.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _PROFIL.append(m)
        except Exception:
            _PROFIL.append(None)
    return _PROFIL[0]


def yalitim_girdileri(env=None):
    """Yalıtılmış dizinler (tek okuyucu: _am_profile.isolation_state): AM_ISOLATED_DIRS ve AM_ISOLATED_ROOTS, <MASTER_LOCAL_DIR
    ya da ~/.claude/master-local>/isolated-dirs.txt ve isolated-roots.txt, profil isolated_dirs[].path. Adlar repoda değil
    yerel özel katmanda durur. Döner: (mutlak yollar, realpath ve lower uygulanmamış; yapılandırılmış mı). Yapılandırma bozuksa
    ya da okuyucu yüklenemezse ([], False): çağıranlar bunu "yapılandırılmamış" sayar ve dışarı hiçbir şey göndermez."""
    P = profil_okuyucu()
    if P is None:
        return [], False
    st = P.isolation_state(os.environ if env is None else env)
    if st["error"]:
        return [], False
    return list(st["dirs"]), st["configured"]


def yalitim_listesi(env=None):
    """Döner: yalitim_girdileri'nin küçük harfli gerçek yol listesi; hiç yapılandırma yoksa (ya da bozuksa) None."""
    girdiler, yapilandi = yalitim_girdileri(env)
    liste = [os.path.realpath(e).lower() for e in girdiler]
    return liste if (liste or yapilandi) else None


def kapatildi(env=None):
    """JEV_ROUTER kill-switch'i (upstream route.py gibi): boşsa bayrak geçerli; "shadow" ya da "inject" dışındaki her değer
    (off, OFF, 0, false, no ...) hiçbir şey göndermeden kapatır. Yazım hatası en pahalı yola düşmez."""
    v = ((os.environ if env is None else env).get("JEV_ROUTER") or "").strip().lower()
    return bool(v) and v not in MODLAR


def izole_izinli(b):
    """Yalıtım "bu dizinden dış servise veri gitmez" demektir; Jev API dış servistir. Yalnız bayrak "jev-router".izole_ok
    JSON true ise yalıtılmış dizinde de çalışır (toggle.py set jev-router izole_ok on). Liste hiç yapılandırılmamışsa bayrak
    işe yaramaz: hangi dizinin yalıtık olduğu bilinmez (fail-closed)."""
    return isinstance(b, dict) and b.get("izole_ok") is True


def yalitik(cwd, liste):
    """cwd yalıtılmış bir dizinin altındaysa True (okuyucunun under_any kuralı). Hata olursa True (hiçbir şey dışarı gitmez)."""
    try:
        P = profil_okuyucu()
        return True if P is None else P.under_any(cwd or os.getcwd(), liste)
    except Exception:
        return True


def dizin(env=None):
    return (os.environ if env is None else env).get("AM_JEV_ROUTER_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "master-local", "jev-router")


def prompt_hash(prompt):
    import hashlib
    return hashlib.sha256((prompt or "").encode("utf-8", "replace")).hexdigest()[:16]


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def alt_ajan(payload):
    return bool(payload.get("agent_id") or payload.get("agent_type") or payload.get("subagent"))


def harness(prompt):
    return prompt.lstrip().startswith(HARNESS_ETIKETLERI)


def satir_yaz(kayit):
    """decisions.jsonl'e tek satır; upstream decision_log.append (0600, O_NOFOLLOW). Hata sessiz."""
    if not kayit:
        return False
    try:
        _vendor()
        from pathlib import Path
        from scripts import decision_log
        return decision_log.append(Path(dizin()) / "decisions.jsonl", kayit)
    except Exception:
        return False


def temel_kayit(payload, t0, mode, durum, neden=""):
    prompt = str(payload.get("prompt") or "")
    cwd = str(payload.get("cwd") or "")
    return {"ts": iso(t0), "ts_kayit": iso(time.time()), "session_id": str(payload.get("session_id") or ""),
            "proje": os.path.basename(cwd.rstrip("/")), "prompt_hash": prompt_hash(prompt), "prompt_chars": len(prompt),
            "mode": mode, "durum": durum, "neden": neden, "jev_secimi": None, "kazanan": None, "adaylar": [], "uyum": {},
            "kapi": None, "gecikme_ms": 0, "elapsed_ms": int((time.time() - t0) * 1000), "istek_sayisi": 0,
            "tahmini_token": 0, "token_kaynak": None}


def atla_nedeni(prompt, mode):
    p = prompt.strip()
    if not p:
        return "bos"
    if p.startswith("/"):
        return "slash"
    if len(p) < EN_KISA:
        return "kisa"
    if len(prompt) > EN_UZUN:
        return "uzun"
    if mode not in MODLAR:
        return "bilinmeyen_mod:" + str(mode)[:24]
    return None


# ---- ağır yol (yalnız açıkken) -------------------------------------------------------------------
def _vendor():
    if VENDOR not in sys.path:
        sys.path.insert(0, VENDOR)


def keychain_anahtari():
    if os.environ.get("AM_JEV_ROUTER_NO_KEYCHAIN") == "1" or sys.platform != "darwin":
        return ""
    import subprocess
    kullanici = os.environ.get("USER") or ""
    if not kullanici:
        try:
            import getpass
            kullanici = getpass.getuser()
        except Exception:
            return ""
    try:
        r = subprocess.run(["security", "find-generic-password", "-a", kullanici, "-s", KEYCHAIN_SERVIS, "-w"],
                           capture_output=True, text=True, timeout=2)
    except Exception:
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def anahtar_bul(env=None):
    """Upstream sırası (TYPESAFE_API_KEY, plugin seçeneği, anahtar dosyası), CLAUDE_JEV_API_KEY, sonra Keychain."""
    env = os.environ if env is None else env
    _vendor()
    from scripts.jev_client import resolve_api_key
    k = resolve_api_key(env) or (env.get("CLAUDE_JEV_API_KEY") or "").strip()
    return k or keychain_anahtari()


class TavanDolu(Exception):
    """Günlük istek tavanı doldu: istek yapılmadı."""


class SayanIstemci:
    """Her API isteğini sayar, gelen usage'ı toplar ve gövde uzunluğundan token tahmini yapar (istisnada da).
    rezerve verilmişse her istekten önce günlük sayaçtan bir istek ayırır; ayıramazsa TavanDolu (istek yapılmaz)."""

    def __init__(self, ic, rezerve=None):
        self.ic, self.istek, self.girdi, self.cikti, self.tahmin, self.api_usage = ic, 0, 0, 0, 0, False
        self.rezerve = rezerve

    def ask(self, state, questions, *, model, timeout):
        if self.rezerve is not None and not self.rezerve():
            raise TavanDolu()
        self.istek += 1
        self.tahmin += len(json.dumps({"state": state, "questions": questions}, ensure_ascii=False)) // 4
        yanit = self.ic.ask(state, questions, model=model, timeout=timeout)
        u = (yanit or {}).get("usage") or {}
        if u.get("input_tokens") or u.get("output_tokens"):
            self.api_usage = True
            self.girdi += int(u.get("input_tokens") or 0)
            self.cikti += int(u.get("output_tokens") or 0)
        return yanit


class SahteIstemci:
    """AM_JEV_ROUTER_STUB: sıralı sahte yanıtlar (son yanıt tekrarlanır). Ağ yok; yalnız test ve deneme için.
    Yanıtta "gecikme_s" varsa o kadar bekler (yavaş sunucu taklidi)."""

    def __init__(self, yol):
        with open(yol, encoding="utf-8") as f:
            d = json.load(f)
        self.yanitlar = d if isinstance(d, list) else [d]
        self.i = 0

    def ask(self, state, questions, *, model, timeout):
        y = self.yanitlar[min(self.i, len(self.yanitlar) - 1)]
        self.i += 1
        if isinstance(y, dict) and y.get("gecikme_s"):
            time.sleep(float(y["gecikme_s"]))
        if isinstance(y, dict) and y.get("hata"):
            raise RuntimeError(str(y["hata"]))
        return y


def sayac_ekle(dz, gun, ekle, tavan, rezerve=False):
    """sayac.json {"gun", "istek"}: ekle=0 ise yalnız okur. Döner: (bugünkü istek, tavan aşıldı mı). Kilitli.
    rezerve=True: aynı kilit altında oku-karşılaştır-artır; tavan doluysa yazmadan (n, True), ayrıldıysa (n, False) döner."""
    import fcntl
    os.makedirs(dz, mode=0o700, exist_ok=True)
    yol = os.path.join(dz, "sayac.json")
    fd = os.open(yol, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            veri = json.loads(os.read(fd, 4096).decode("utf-8") or "{}")
        except ValueError:
            veri = {}
        n = int(veri.get("istek", 0)) if veri.get("gun") == gun else 0
        if rezerve and n >= tavan:
            return n, True
        if ekle:
            n += ekle
            os.lseek(fd, 0, 0)
            os.ftruncate(fd, 0)
            os.write(fd, json.dumps({"gun": gun, "istek": n}).encode("utf-8"))
        return n, (False if rezerve else n >= tavan)
    finally:
        os.close(fd)


def am_core_kok(env):
    if env.get("AM_CORE_ROOT"):
        return env["AM_CORE_ROOT"]
    try:
        conf = env.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
        with open(os.path.join(conf, "plugins", "installed_plugins.json"), encoding="utf-8") as f:
            kurulu = json.load(f).get("plugins", {})
        for pid, girdiler in kurulu.items():
            if pid.split("@", 1)[0] == "z2o-os" and girdiler and girdiler[0].get("installPath"):
                return girdiler[0]["installPath"]
    except Exception:
        pass
    kardes = os.path.join(os.path.dirname(KOK), "core")  # repo checkout düzeni
    return kardes if os.path.isdir(kardes) else ""


def kutuphane_roster(env):
    """z2o-os kütüphane yöntemleri (kayıtlı olmayanlar) upstream Skill nesnesi olarak; source "library"."""
    _vendor()
    from scripts import roster as roster_mod
    kok = am_core_kok(env)
    if not kok:
        return []
    try:
        with open(os.path.join(kok, "router", "index.json"), encoding="utf-8") as f:
            belgeler = json.load(f).get("belgeler", [])
    except Exception:
        return []
    cikti = []
    for b in belgeler:
        ad = str(b.get("ad") or "")
        if (b.get("kayitli") or b.get("tur") == "command" or not b.get("oneri", True)
                or b.get("durum", "indeksli") not in ("aktif", "indeksli") or not roster_mod._SKILL_NAME_RE.match(ad)):
            continue
        yol = os.path.join(kok, b.get("yol", ""))
        try:
            with open(yol, encoding="utf-8", errors="replace") as f:
                _, govde = roster_mod.parse_frontmatter(f.read())
        except OSError:
            continue
        aciklama = " ".join(str(b.get("tetik") or "").split()) or f"Method {ad}."
        cikti.append(roster_mod.Skill(name=ad, source="library", path=yol, description=aciklama, body=govde.strip()))
    return cikti


def roster_kur(payload, env, kapsam):
    _vendor()
    from pathlib import Path
    from scripts import roster as roster_mod
    conf = env.get("CLAUDE_CONFIG_DIR") or (os.path.join(env["HOME"], ".claude") if env.get("HOME") else "")
    cwd = str(payload.get("cwd") or "")
    beceriler = roster_mod.build_roster(
        user_skills_dir=Path(conf) / "skills" if conf else None,
        plugins_manifest=Path(conf) / "plugins" / "installed_plugins.json" if conf else None,
        settings_path=Path(conf) / "settings.json" if conf else None,
        cwd=Path(cwd) if cwd else None)
    if kapsam == "hepsi":
        adlar = {s.name for s in beceriler}
        beceriler = sorted(beceriler + [s for s in kutuphane_roster(env) if s.name not in adlar], key=lambda s: s.name)
    return beceriler


def isle(payload, t0, mode, b, env=None, istemci=None, izle=None):
    """Bir istemi işler. Döner: (kayıt, bağlam metni ya da None). Kayıt yazmaz; çağıran yazar.
    izle (dict): sinirli_isle için ara durum (kayit, gecerli, sayan)."""
    env = os.environ if env is None else env
    izle = {} if izle is None else izle
    dz = dizin(env)
    gun = time.strftime("%Y-%m-%d", time.localtime(t0))
    try:
        tavan = int(b.get("gunluk_tavan", GUNLUK_TAVAN))
    except (TypeError, ValueError):
        tavan = GUNLUK_TAVAN
    kapsam = b.get("kapsam") if b.get("kapsam") in ("skills", "hepsi") else "skills"
    kayit = temel_kayit(payload, t0, mode, "oneri_yok")
    kayit["kapsam"] = kapsam
    liste = yalitim_listesi(env)
    # ikinci savunma (shadow çocuğu dahil): kayıt da yok
    if liste is None or (yalitik(payload.get("cwd"), liste) and not izole_izinli(b)) or kapatildi(env):
        return None, None
    izle.update(kayit=kayit, gecerli=True)
    stub = env.get("AM_JEV_ROUTER_STUB")
    anahtar = "stub" if stub else anahtar_bul(env)
    if not anahtar:
        kayit.update(durum="no_key", neden="anahtar yok", elapsed_ms=int((time.time() - t0) * 1000))
        return kayit, None
    bugun, dolu = sayac_ekle(dz, gun, 0, tavan)
    if dolu:
        kayit.update(durum="cap", neden=f"gunluk tavan {bugun}/{tavan}", elapsed_ms=int((time.time() - t0) * 1000))
        return kayit, None

    _vendor()
    from scripts import roster as roster_mod
    from scripts import router as router_mod
    from scripts.jev_client import JevClient
    beceriler = roster_kur(payload, env, kapsam)
    kayit.update(model=router_mod.MODEL, router_version=router_mod.ROUTER_VERSION, question_hash=router_mod.QUESTION_HASH,
                 roster_hash=roster_mod.roster_hash(beceriler), n_skills=len(beceriler), n_by_source=roster_mod.n_by_source(beceriler))
    if not beceriler:
        kayit.update(durum="bos_roster", neden="roster boş", elapsed_ms=int((time.time() - t0) * 1000))
        return kayit, None
    ic = istemci or (SahteIstemci(stub) if stub else JevClient(anahtar, base_url=env.get("TYPESAFE_BASE_URL")))
    sayan = SayanIstemci(ic, rezerve=lambda: not sayac_ekle(dz, gun, 1, tavan, rezerve=True)[1])
    izle["sayan"] = sayan
    butce = INJECT_BUTCE_S if mode == "inject" else SHADOW_BUTCE_S
    a0 = time.monotonic()
    try:
        sonuc = router_mod.suggest(sayan, str(payload.get("prompt") or ""), beceriler, budget=butce)
        neden, durum = sonuc.reason, ("oneri" if sonuc.name else "oneri_yok")
    except TavanDolu:  # istek öncesi rezervasyon tutmadı: istek yapılmadı
        sonuc = router_mod.Suggestion()
        neden, durum = f"gunluk tavan {tavan}/{tavan}", "cap"
    except Exception as e:  # fail-open: her hata tek satır
        sonuc = router_mod.Suggestion()
        neden, durum = f"error: {type(e).__name__}: {str(e)[:120]}", "error"
    gecikme = int((time.monotonic() - a0) * 1000)
    adlar = {s.name: s for s in beceriler}
    if sonuc.name is not None and sonuc.name not in adlar:  # yanıt gövdesinden gelen ad yalnız yerel roster'daysa konuşur
        neden, durum, sonuc.name = f"suggestion not in roster: {sonuc.name[:60]!r}", "oneri_yok", None
    if mode == "inject" and sonuc.name is not None and gecikme > INJECT_BUTCE_S * 1000:
        neden, durum, sonuc.name = f"over budget: {gecikme}ms", "over_budget", None
    kayit.update(durum=durum, neden=neden, jev_secimi=sonuc.name, kazanan=sonuc.winner, adaylar=list(sonuc.shortlist),
                 uyum={k: round(v, 4) for k, v in sonuc.fits.items()}, kapi=round(sonuc.gate, 4),
                 kapi_degerleri={k: round(v, 4) for k, v in sonuc.gate_values.items()}, parca=sonuc.chunks,
                 gecikme_ms=gecikme, istek_sayisi=sayan.istek,
                 tahmini_token=(sayan.girdi + sayan.cikti) if sayan.api_usage else sayan.tahmin,
                 token_kaynak=("api" if sayan.api_usage else ("tahmin" if sayan.istek else None)),
                 elapsed_ms=int((time.time() - t0) * 1000))
    if mode != "inject" or sonuc.name is None:
        return kayit, None
    baglam = router_mod.suggestion_block(sonuc.name)
    s = adlar[sonuc.name]
    if s.source == "library":
        baglam += f"\n(z2o-os library method: open it with Read: {s.path})"
    return kayit, baglam


def sinirli_isle(payload, t0, mode, b, sinir):
    """isle'yi ayrı iş parçacığında çalıştırır ve t0 + sinir anında bırakır: DNS, damlayan yanıt ya da Keychain takılsa da
    duvar saati aşılmaz. Süre dolarsa "timeout" kaydı döner; sayaç istekten önce ayrıldığı için yapılan istekler sayılmıştır.
    isle yalıtım ve kill-switch kontrollerini geçmediyse kayıt da dönmez."""
    import threading
    kutu = {}

    def calis():
        try:
            kutu["sonuc"] = isle(payload, t0, mode, b, izle=kutu)
        except Exception as e:
            kutu["hata"] = e

    is_ = threading.Thread(target=calis, daemon=True)
    is_.start()
    is_.join(max(0.0, t0 + sinir - time.time()))
    if not is_.is_alive():
        if "hata" in kutu:
            raise kutu["hata"]
        return kutu.get("sonuc", (None, None))
    _ASILI.append(is_)
    if not kutu.get("gecerli"):
        return None, None
    kayit = dict(kutu["kayit"])
    sayan = kutu.get("sayan")
    istek = sayan.istek if sayan else 0
    kayit.update(durum="timeout", neden=f"duvar saati {sinir:g} sn asildi", istek_sayisi=istek,
                 tahmini_token=sayan.tahmin if sayan else 0, token_kaynak="tahmin" if istek else None,
                 elapsed_ms=int((time.time() - t0) * 1000))
    return kayit, None


def cocuk():
    """Shadow'un ayrık yarısı: stdin {"payload", "t0"}; yalnız günlük yazar, stdout'a bir şey basmaz."""
    try:
        veri = json.loads(sys.stdin.read())
        payload, t0 = veri["payload"], float(veri["t0"])
        kayit, _ = sinirli_isle(payload, t0, "shadow", bayrak(), SHADOW_DUVAR_S)
        satir_yaz(kayit)
    except Exception:
        pass
    return 0


def golge_baslat(payload, t0):
    import subprocess
    p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--cocuk"], stdin=subprocess.PIPE,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env=dict(os.environ))
    try:
        p.stdin.write(json.dumps({"payload": payload, "t0": t0}, ensure_ascii=False).encode("utf-8"))
    finally:
        p.stdin.close()


def hook(raw, t0, baslat=golge_baslat):
    """Döner: stdout metni ("" ya da additionalContext zarfı)."""
    try:
        payload = json.loads(raw)
    except ValueError:
        return ""
    if not isinstance(payload, dict):
        return ""
    if payload.get("hook_event_name") not in (None, "", "UserPromptSubmit"):
        return ""
    b = bayrak()
    if b.get("on") is not True or kapatildi():
        return ""
    liste = yalitim_listesi()
    if liste is None or (yalitik(payload.get("cwd"), liste) and not izole_izinli(b)):
        return ""
    prompt = str(payload.get("prompt") or "")
    if alt_ajan(payload) or harness(prompt):
        return ""
    mode = b.get("mode")
    neden = atla_nedeni(prompt, mode)
    if neden:
        satir_yaz(temel_kayit(payload, t0, mode if mode in MODLAR else "off", "skip:" + neden, neden))
        return ""
    if mode == "shadow":
        baslat(payload, t0)
        return ""
    kayit, baglam = sinirli_isle(payload, t0, "inject", b, INJECT_DUVAR_S)
    satir_yaz(kayit)
    if not baglam:
        return ""
    return json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": baglam}}, ensure_ascii=False)


def main():
    t0 = time.time()
    try:
        if "--cocuk" in sys.argv[1:]:
            cocuk()
        else:
            cikti = hook(sys.stdin.read(), t0)
            if cikti:
                sys.stdout.write(cikti)
    except Exception:
        pass
    if _ASILI:  # süresi dolan istek iş parçacığı beklenmez; yorumlayıcı kapanışı da onu beklemesin
        try:
            sys.stdout.flush()
        except Exception:
            pass
        os._exit(0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
