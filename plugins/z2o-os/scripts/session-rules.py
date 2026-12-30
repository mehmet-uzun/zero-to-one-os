#!/usr/bin/env python3
"""SessionStart hook'u: plugins/z2o-os/rules/*.md kurallarını oturum bağlamına ekler.

Plugin'ler CLAUDE.md taşıyamadığı için her işte geçerli kurallar bu yolla yüklenir.
Kurallar ve küme haritası (router/kume-haritasi.txt) birlikte en fazla 9.800 karakter (alan sınırı 10.000); aşılırsa metin
son tam satırda kesilir ve stderr'e tek uyarı yazılır (satır ortasında kesilmez). Hata durumunda sessiz çıkar (fail-open).
Profil: yalnız source "startup" iken profil yoksa ya da geçersizse systemMessage'da tek satır (kurulum ipucu); bağlam metni
profil durumundan bağımsızdır. Profil özet satırı ayrı hook komutundan gelir (profile.py --session-line, bu bütçenin dışında).
Native indeks: `local_index.py --native --eskiyse` ayrık bir süreçte (posix_spawn, setsid, çıktısız) beklemeden başlatılır; tazelik
kontrolü (local_index.native_eski, sync-doctor C7 ile aynı kaynaklar) ve yeniden üretim o süreçte yapılır, hook süresine girmez.
Dosya yoksa yalnız native havuz açıkken (profile.router_native) ve Claude ev dizini varken üretilir. 10 dakika içinde tekrar
başlatılmaz ($MASTER_LOCAL_DIR/.native-tazele damgası). Hata sessiz.
Jev: yalnız source "startup" iken, z2o-router kurulu (<CLAUDE_CONFIG_DIR ya da ~/.claude>/plugins/installed_plugins.json),
bayrak (AM_FLAGS_FILE ya da ~/.claude/master-local/flags.json "jev-router"; yoksa ya da bozuksa JEV_VARSAYILAN) on true ve
mode shadow|inject, JEV_ROUTER kill-switch'i kapatmıyor ve cwd yalıtılmış değilse (ya da izole_ok true ise) systemMessage'a tek
JEV_UYARI satırı eklenir. Yalıtım yapılandırması bozuksa basılmaz (Jev de çağrılmaz).
Ortam: MASTER_RULES_OFF=1 kapatır; MASTER_NATIVE_TAZELE=0 yalnız native tazelemeyi kapatır.
"""
import json, os, sys, time
from pathlib import Path

KOK = Path(os.environ.get("CLAUDE_PLUGIN_ROOT") or Path(__file__).resolve().parent.parent)
SINIR = 9800
# Sözleşme G varsayılanları; tek kaynak commands toggle.py (tests/test_toggle.py eşitliği denetler).
JEV_VARSAYILAN = {"on": True, "mode": "inject", "kontrol_orani": 0.2, "istem": True, "plan": True, "ajan_modeli": "oneri",
                  "gunluk_tavan_usd": 1.0, "model": "jev-1.13.0", "izole_ok": False, "esik_birincil": 0.5, "esik_gerekli": 0.2}
JEV_UYARI = ("UYARI (dış veri): yeni hedef istemleri ve aday adları → TypeSafe Jev API (jev-router %s; kapatmak: "
             "/z2o-commands:toggle jev-router off)")
_PROFIL = []


def girdi():
    """SessionStart girdisi: (source, cwd). source okunamazsa startup; cwd yoksa None."""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return "startup", None
        d = json.loads(sys.stdin.read() or "{}")
        if not isinstance(d, dict):
            return "startup", None
        return str(d.get("source") or "startup"), (str(d["cwd"]) if d.get("cwd") else None)
    except Exception:
        return "startup", None


def profil_modulu():
    """profile.py (importlib ile; stdlib profile modülüyle çakışmaz). Yüklenemezse None."""
    if not _PROFIL:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("am_profile", str(Path(__file__).resolve().parent / "profile.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _PROFIL.append(m)
        except Exception:
            _PROFIL.append(None)
    return _PROFIL[0]


def jev_uyarisi(cwd):
    """Jev açıkken tek UYARI (dış veri) satırı; koşullar modül belgesinde. Her hatada None."""
    try:
        ch = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
        try:
            kurulu = json.loads((ch / "plugins" / "installed_plugins.json").read_text(encoding="utf-8")).get("plugins") or {}
        except (OSError, ValueError):
            return None
        if not any(str(k).split("@", 1)[0] == "z2o-router" and v for k, v in kurulu.items()):
            return None
        try:
            with open(os.environ.get("AM_FLAGS_FILE") or Path.home() / ".claude" / "master-local" / "flags.json", encoding="utf-8") as f:
                s = json.load(f).get("jev-router")
        except Exception:
            s = None
        b = {**JEV_VARSAYILAN, **(s if isinstance(s, dict) else {})}
        kill = (os.environ.get("JEV_ROUTER") or "").strip().lower()
        if b.get("on") is not True or b.get("mode") not in ("shadow", "inject") or (kill and kill not in ("shadow", "inject")):
            return None
        P = profil_modulu()
        if P is None:
            return None
        st = P.isolation_state()
        if st.get("error") or (P.is_isolated(cwd or os.getcwd(), st) and b.get("izole_ok") is not True):
            return None
        return JEV_UYARI % b["mode"]
    except Exception:
        return None


def native_tazele():
    """Native indeks tazelemesini ayrık süreçte başlatır; hook'u bekletmez, hiçbir hata yükseltmez."""
    try:
        if os.environ.get("MASTER_NATIVE_TAZELE") == "0":
            return
        ml = Path(os.environ.get("MASTER_LOCAL_DIR") or Path.home() / ".claude" / "master-local")
        ch = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
        if not ch.is_dir():
            return
        damga = ml / ".native-tazele"
        try:
            if time.time() - damga.stat().st_mtime < 600:
                return
        except OSError:
            pass
        ml.mkdir(parents=True, exist_ok=True)
        damga.touch()
        bos = os.devnull
        os.posix_spawn(sys.executable, [sys.executable, str(Path(__file__).resolve().parent / "local_index.py"), "--native",
                                        "--eskiyse", "--claude-home", str(ch)],
                       dict(os.environ, MASTER_LOCAL_DIR=str(ml)), setsid=True,
                       file_actions=[(os.POSIX_SPAWN_OPEN, 0, bos, os.O_RDONLY, 0), (os.POSIX_SPAWN_OPEN, 1, bos, os.O_WRONLY, 0),
                                     (os.POSIX_SPAWN_OPEN, 2, bos, os.O_WRONLY, 0)])
    except Exception:
        pass


def profil_mesaji():
    """Profil yoksa ya da geçersizse tek satır; profil geçerliyse ya da okuyucu yüklenemezse None (fail-open)."""
    try:
        m = profil_modulu()
        durum = m.status()
        if durum == "missing":
            return "zero-to-one-os: no profile, run /z2o-commands:setup"
        if durum == "invalid":
            return "zero-to-one-os: profile invalid (%s), run /z2o-commands:setup" % m.profile_path()
    except Exception:
        pass
    return None


def kes(metin, sinir=SINIR):
    """sinir karakteri aşan metni son tam satırda keser; (metin, düşen karakter sayısı)."""
    if len(metin) <= sinir:
        return metin, 0
    i = metin.rfind("\n", 0, sinir + 1)
    yeni = metin[:i] if i > 0 else metin[:sinir]
    return yeni, len(metin) - len(yeni)


def main():
    if os.environ.get("MASTER_RULES_OFF") == "1":
        return 0
    try:
        src, cwd = girdi()
        parcalar = []
        for f in sorted((KOK / "rules").glob("*.md")):
            parcalar.append(f.read_text(encoding="utf-8").strip())
        if not parcalar:
            return 0
        metin = "Master kurallar (z2o-os):\n\n" + "\n\n".join(parcalar)
        harita = KOK / "router" / "kume-haritasi.txt"
        if harita.exists():
            # Kodsuz yönlendirme katmanının girişi: model kataloğun varlığını ve kümeleri oturum başında bilir.
            metin += ("\n\nYöntem haritası (z2o-os; kütüphane yöntemleri kayıtlı skill değildir, yönlendirici her istekte ilgili olanları "
                      "skor sırasıyla önerir; sayıyı skor belirler). Öneri yoksa ya da uymuyorsa ve iş önemsiz değilse z2o-os:which-skill ile "
                      "katalogdan uygun yöntem ya da yöntemleri seç ve dosyalarını oku. Kümeler (yöntem sayısı): kapsam\n"
                      + harita.read_text(encoding="utf-8").strip())
        metin, dusen = kes(metin)
        if dusen:
            print("z2o-os session-rules: bağlam %d karakteri aşıyor, son tam satırda kesildi (%d karakter düştü)" % (SINIR, dusen),
                  file=sys.stderr)
        cikti = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": metin}}
        mesaj = "\n".join(x for x in (profil_mesaji(), jev_uyarisi(cwd)) if x) if src == "startup" else None
        if mesaj:
            cikti["systemMessage"] = mesaj
        print(json.dumps(cikti, ensure_ascii=False))
        sys.stdout.flush()
        native_tazele()
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
