#!/usr/bin/env python3
"""z2o-router raporu. Güncel kaynaklar (Jev 311026'dan beri core router.py içinde motor):
  route-events.jsonl  karar satırları (<AM_ROUTER_EVENTS_DIR ya da --dir'in kardeşi router/>/route-events.jsonl); tek okuyucu
                      core route_report.py'dir: motor ve kol kırılımı, kol başına benimsenme, kol farkı (inject eksi kontrol),
                      eşleştirilmiş sıra kıyası, Jev ve yerel motor benimsenmesi oradan alınır, burada yeniden ayrıştırılmaz.
                      route_report.py önce repo göreli (plugins/z2o-os/scripts), sonra kurulu z2o-os installPath'inde aranır.
  engine.jsonl        Jev motoru günlüğü (--dir): status, neden, komut (route ya da plan), API istek, USD, gecikme.
decisions.jsonl (eski shadow hook'u, 311026'da durdu) varsa aşağıdaki eski analiz ayrı bölümde, son satır zamanıyla verilir.
Yalnız decisions.jsonl varsa rapor bunu açıkça yazar (güncel veri ölçülmedi); üçü de yoksa "günlük yok" ile 1 döner.

Eski analiz. Upstream evals/shadow_join.py deseni: karar satırları oturum ve zaman penceresiyle transcript'teki gerçek kullanımla
birleştirilir. Her şey yerel dosyalardan okunur, hiçbir yere gönderilmez. Prompt metni hiçbir satırda yoktur
(yalnız hash); örneklem satırları proje klasör adını ve önerileri gösterir, oturum kimliğini göstermez.
Yalıtılmış dizinler (jev_hook.yalitim_listesi: ~/.claude/master-local/isolated-dirs.txt ve AM_ISOLATED_DIRS): bu dizinlerin
transcript klasörleri okunmaz (önek, Claude Code klasör adlandırmasıyla); kısaltılmış adlar için okunan transcript'teki
cwd de denetlenir ve yalıtıksa oturum dışlanır. O oturumların satırları da rapora girmez; bayrak "jev-router".izole_ok true ise
Jev yalıtılmış dizinde de çalıştığı için bu dışlama yapılmaz (rapor yine yalnız yerel). Liste hiç yapılandırılmamışsa (fail-closed) hiçbir
transcript okunmaz: kullanım ve isabet sütunları boş kalır, rapor uyarı taşır. Durumu "skip:" ile başlayan satırlar
(ağ çağrısı yapılmamış atlamalar) istem sayısına girmez, ayrıca "atlanan" altında sayılır.

"Kullanılan yöntem": pencere içindeki Skill çağrısı (input.skill), z2o-os kütüphanesinden ya da bir skills/ dizininden
SKILL.md okuması (Read), Agent/Task subagent_type, Workflow adı; isteğe bağlı yazılan slash komutu. Adlar karşılaştırmada
eklentisiz son parçaya indirgenir ("z2o-os:verify-before-done" -> "verify-before-done").

Kullanım:
  report.py [--dir D] [--route-events P] [--transcripts T] [--out O] [--window 30] [--days N] [--sample 20] [--seed 0]
            [--include-subagents] [--count-slash-commands] [--quiet]
Çıktı: O/report.json, O/report.md, O/report.html (tek dosya, inline SVG, script yok). Özet stdout'a JSON.
"""
import argparse, html, importlib.util, json, os, random, re, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

VARSAYILAN_DIZIN = Path(os.environ.get("AM_JEV_ROUTER_DIR") or Path.home() / ".claude" / "master-local" / "jev-router")
VARSAYILAN_TRANSCRIPT = Path.home() / ".claude" / "projects"
ESLESME_S = 120  # Jev ve z2o-os satırı aynı istem sayılırken en fazla zaman farkı
SLASH = re.compile(r"<command-name>/?([^<\s]+)</command-name>")
SKILL_YOLU = re.compile(r"/(?:library/[^/]+|skills)/([A-Za-z0-9][A-Za-z0-9_.-]{0,63})/SKILL\.md$")
KARAR_OLCUTU = [
    "Üç sayıya bak: önerildi ve kullanıldı, önerildi ama kullanılmadı, kullanıldı ama önerilmedi (evals/README.md çerçevesi).",
    "inject lehine tek gerçek kanıt: başka hiçbir yöntemin kullanılmadığı istemlerdeki kullanılmamış ama MANTIKLI Jev önerileri; "
    "o istemlerde tek satırlık ipucu işe yarayabilirdi. Bunu sayı söyleyemez, örneklemi tek tek okumak gerekir.",
    "Günlük yoksa ölçülmedi demektir, sıfır öneri değil. Farklı model, router_version ya da question_hash satırlarını ayrı oku.",
    "Önerilen eşik (bu repo, ayarlanabilir): en az 14 gün ve 300 Jev önerisi; Jev isabeti z2o-os isabetinden düşük değil; "
    "20'lik örneklemin en az yarısı mantıklı; p95 gecikme 3000 ms altında; aylık tahmini maliyet bütçe tavanına sığıyor.",
]
INJECT_OLCUTU = [
    "Kol farkı (inject eksi kontrol, öneri verilen turda açılma) yalnız yön göstergesidir: kol başına yaklaşık 186 tur gerekir.",
    "Karar eşleştirilmiş sıra kıyasıyla verilir: kullanılan bileşen Jev sıralamasında yerelden daha önde mi.",
    "Jev motoru benimsenmesi yerel motordan düşük olmamalı; Jev hata ve zaman aşımı oranı düşük, p95 gecikme 3000 ms altında, "
    "aylık maliyet bütçe tavanına sığıyor olmalı.",
    "Günlük yoksa ölçülmedi demektir, sıfır değil. Farklı model satırlarını ayrı oku.",
]


def olay_yolu(dz):
    return Path(os.environ.get("AM_ROUTER_EVENTS_DIR") or Path(dz).parent / "router") / "route-events.jsonl"


def core_rapor():
    """(core route_report modülü, yolu) ya da (None, None): repo göreli, sonra installed_plugins.json z2o-os installPath."""
    adaylar = [Path(__file__).resolve().parents[2] / "core" / "scripts" / "route_report.py"]
    ch = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    try:
        kurulu = json.loads((ch / "plugins" / "installed_plugins.json").read_text(encoding="utf-8")).get("plugins") or {}
    except Exception:  # noqa: BLE001
        kurulu = {}
    for k, v in (kurulu.items() if isinstance(kurulu, dict) else []):
        if str(k).split("@", 1)[0] == "z2o-os" and isinstance(v, list):
            adaylar += [Path(g["installPath"]) / "scripts" / "route_report.py" for g in v
                        if isinstance(g, dict) and isinstance(g.get("installPath"), str)]
    for y in adaylar:
        if y.is_file():
            spec = importlib.util.spec_from_file_location("am_core_route_report", y)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            return m, str(y)
    return None, None


def guncel(dz, olay, transcripts, gun):
    """route-events özeti core route_report.rapor ile; dosya yoksa None, betik bulunamazsa ya da hata olursa olculmedi."""
    if not Path(olay).is_file():
        return None
    rr, yol = core_rapor()
    if rr is None:
        return {"durum": "olculmedi", "neden": "z2o-os route_report.py bulunamadı"}
    ns = argparse.Namespace(amcore=str(Path(dz) / "amcore.jsonl"), decisions=str(Path(dz) / "decisions.jsonl"), route_events=str(olay),
                            transcripts=str(transcripts), days=min(int(gun or 365), 365), until=None)
    try:
        d = rr.rapor(ns)
    except Exception as e:  # noqa: BLE001
        return {"durum": "olculmedi", "neden": "%s: %s" % (type(e).__name__, str(e)[:160])}
    k = d["kaynaklar"]
    return {"durum": "olculdu", "betik": yol, "pencere": d["pencere"], "istemler": d["istemler"], "izolasyon": k["izolasyon"],
            "oturum": k["oturum"], "izole_atlanan_oturum": k["izole_atlanan_oturum"], "jev_bayrak_modu": k.get("jev_bayrak_modu"),
            "route_events": d["route_events"], "kol_benimsenme": d["kol_benimsenme"], "kol_farki": rr.kol_farki(d["kol_benimsenme"]),
            "sira_kiyasi": d["sira_kiyasi"], "motorlar": d["motorlar"]}


def sayi(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def motor_ozeti(satirlar, sinir=None):
    """engine.jsonl satırlarının (pencere içi) status, komut, neden, model, API istek, USD ve gecikme özeti."""
    say = {"status": {}, "komut": {}, "neden": {}, "model": {}}
    n, istek, usd, ms = 0, 0, 0.0, []
    for s in satirlar:
        t = ts_oku(s.get("ts"))
        if t is None or (sinir is not None and t < sinir):
            continue
        n += 1
        for alan, v in (("status", s.get("status") or "?"), ("komut", s.get("komut") or "route"), ("neden", s.get("neden")),
                        ("model", s.get("model"))):
            if v:
                say[alan][str(v)] = say[alan].get(str(v), 0) + 1
        istek += int(s["istek_sayisi"]) if sayi(s.get("istek_sayisi")) else 0
        usd += s["usd"] if sayi(s.get("usd")) else 0.0
        if sayi(s.get("latency_ms")):
            ms.append(s["latency_ms"])
    return {"satir": n, **{k: dict(sorted(v.items())) for k, v in say.items()}, "istek": istek, "usd": round(usd, 6),
            "gecikme_p50": yuzdelik(ms, 0.5), "gecikme_p95": yuzdelik(ms, 0.95)}


def eski_bos():
    return {"uretim": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "toplam": None, "gunluk": {},
            "yalniz_amcore_satir": 0, "hakimler": {}, "yalitik_atlanan_satir": 0, "atlanan": {}, "uyari": None,
            "ornek_jev_kullanilmayan": [], "ornek_jev_kullanilmayan_bos_istem": [], "ornek_amcore_kullanilmayan": [],
            "karar_olcutleri": KARAR_OLCUTU}


def ts_oku(v):
    if not isinstance(v, str):
        return None
    try:
        t = datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def jsonl(yol):
    satirlar = []
    try:
        with open(yol, encoding="utf-8") as f:
            for s in f:
                try:
                    d = json.loads(s)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    satirlar.append(d)
    except OSError:
        pass
    return satirlar


def ad_normal(ad):
    ad = str(ad or "").strip().lstrip("/")
    return ad.rsplit(":", 1)[-1].lower() if ad else ""


def _jev_hook():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import jev_hook
    return jev_hook


def yalitik_klasorler():
    """Claude Code proje klasör adı, oturumun yolundaki ASCII harf ve rakam dışı her karakterin '-' yapılmış hâlidir; o önekler.
    Dönüşüm ham yola (ve gerçek yoluna) lower'dan önce uygulanır: 'İ'.lower() iki kod noktası verir, adla eşleşmez."""
    hook = _jev_hook()
    if hook.yalitim_listesi() is None:
        return None
    girdiler, _ = hook.yalitim_girdileri()
    return sorted({re.sub(r"[^A-Za-z0-9]", "-", y).lower() for e in girdiler for y in (e, os.path.realpath(e))})


def cwd_yalitik(olaylar, liste):
    """Transcript olaylarındaki cwd yalıtık bir dizindeyse True (kısaltılıp hash eklenmiş klasör adları önekle tutmaz)."""
    hook = _jev_hook()
    return any(isinstance(o.get("cwd"), str) and o["cwd"] and hook.yalitik(o["cwd"], liste) for o in olaylar)


def klasor_yalitik(ad, onekler):
    ad = ad.lower()
    return any(ad == o or ad.startswith(o + "-") for o in onekler or [])


def transcript_bul(kok, oturum, alt_ajan, onekler=()):
    """Döner: (yollar ya da None, yalıtık mı)."""
    if not oturum or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", oturum):
        return None, False
    adaylar = sorted(kok.glob(f"*/{oturum}.jsonl"))
    if any(klasor_yalitik(p.parent.name, onekler) for p in adaylar):
        return None, True
    if not adaylar:
        return None, False
    if alt_ajan:
        adaylar += sorted(kok.glob(f"*/{oturum}/subagents/*.jsonl"))
    return adaylar, False


def kullanimlar(olaylar, slash=False):
    """[(zaman, normal ad, tür)]"""
    cikti = []
    for o in olaylar:
        t = ts_oku(o.get("timestamp"))
        if t is None:
            continue
        mesaj = o.get("message") if isinstance(o.get("message"), dict) else {}
        icerik = mesaj.get("content")
        parcalar = icerik if isinstance(icerik, list) else ([{"type": "text", "text": icerik}] if isinstance(icerik, str) else [])
        for p in parcalar:
            if not isinstance(p, dict):
                continue
            if p.get("type") == "tool_use":
                girdi = p.get("input") if isinstance(p.get("input"), dict) else {}
                arac = p.get("name")
                if arac == "Skill" and girdi.get("skill"):
                    cikti.append((t, ad_normal(girdi["skill"]), "skill"))
                elif arac == "Read":
                    m = SKILL_YOLU.search(str(girdi.get("file_path") or ""))
                    if m:
                        cikti.append((t, m.group(1).lower(), "read"))
                elif arac in ("Agent", "Task") and girdi.get("subagent_type"):
                    cikti.append((t, ad_normal(girdi["subagent_type"]), "agent"))
                elif arac == "Workflow":
                    ad = girdi.get("name") or Path(str(girdi.get("scriptPath") or "")).stem
                    if ad:
                        cikti.append((t, ad_normal(ad), "workflow"))
            elif slash and p.get("type") == "text" and o.get("type") == "user":
                cikti.extend((t, ad_normal(a), "slash") for a in SLASH.findall(str(p.get("text") or "")))
    return cikti


def yuzdelik(degerler, q):
    d = sorted(x for x in degerler if isinstance(x, (int, float)))
    if not d:
        return None
    i = (len(d) - 1) * q
    a, b = int(i), min(int(i) + 1, len(d) - 1)
    return round(d[a] + (d[b] - d[a]) * (i - a), 1)


def oran(pay, payda):
    return round(pay / payda, 3) if payda else None


def bos_sayac():
    return {"istem": 0, "jev_cagrili": 0, "jev_oneri": 0, "amcore_satir": 0, "amcore_oneri": 0, "transcript_var": 0,
            "kullanim_olan": 0, "jev_isabet": 0, "jev_degerlendirilen": 0, "amcore_isabet": 0, "amcore_degerlendirilen": 0,
            "uyusma": 0, "ikisi_oneri": 0, "ikisi_sessiz": 0, "jev_kacirdi": 0, "amcore_kacirdi": 0,
            "jev_kullanilmadi_bos_istem": 0, "istek": 0, "tahmini_token": 0, "_jev_ms": [], "_amcore_ms": [], "durum": {}}


def bitir(s):
    s = dict(s)
    s["jev_isabet_orani"] = oran(s["jev_isabet"], s["jev_degerlendirilen"])
    s["amcore_isabet_orani"] = oran(s["amcore_isabet"], s["amcore_degerlendirilen"])
    s["uyusma_orani"] = oran(s["uyusma"], s["ikisi_oneri"])
    s["jev_gecikme_p50"], s["jev_gecikme_p95"] = yuzdelik(s["_jev_ms"], 0.5), yuzdelik(s["_jev_ms"], 0.95)
    s["amcore_gecikme_p50"], s["amcore_gecikme_p95"] = yuzdelik(s["_amcore_ms"], 0.5), yuzdelik(s["_amcore_ms"], 0.95)
    del s["_jev_ms"], s["_amcore_ms"]
    return s


def amcore_eslestir(jev, amcore):
    """Her Jev satırına aynı oturum + prompt_hash, en yakın zamanlı (en fazla ESLESME_S) z2o-os satırı."""
    dizin = {}
    for a in amcore:
        dizin.setdefault((str(a.get("session_id") or ""), a.get("prompt_hash")), []).append(a)
    kullanildi = set()
    for j in jev:
        adaylar = dizin.get((j["session_id"], j.get("prompt_hash")), [])
        en, fark = None, None
        for a in adaylar:
            if id(a) in kullanildi or a.get("_t") is None:
                continue
            d = abs((a["_t"] - j["_t"]).total_seconds())
            if d <= ESLESME_S and (fark is None or d < fark):
                en, fark = a, d
        if en is not None:
            kullanildi.add(id(en))
        j["_amcore"] = en
    return sum(1 for a in amcore if id(a) not in kullanildi)


def analiz(dz, transcripts, pencere_dk=30, gun=None, ornek=20, tohum=0, alt_ajan=False, slash=False, simdi=None):
    jev = jsonl(Path(dz) / "decisions.jsonl")
    onekler = yalitik_klasorler()
    liste = _jev_hook().yalitim_listesi() if onekler is not None else None
    if onekler is not None and _jev_hook().izole_izinli(_jev_hook().bayrak()):
        onekler, liste = [], []  # izole_ok true: Jev yalıtılmış dizinde de çalışır, o oturumlar da okunur (yalnız yerel dosyalar)
    amcore = jsonl(Path(dz) / "amcore.jsonl")
    for r in jev + amcore:
        r["_t"] = ts_oku(r.get("ts"))
        r["session_id"] = str(r.get("session_id") or "")
    jev = [r for r in jev if r["_t"] is not None]
    if gun:
        sinir = (simdi or datetime.now(timezone.utc)) - timedelta(days=gun)
        jev = [r for r in jev if r["_t"] >= sinir]
        amcore = [a for a in amcore if a["_t"] is not None and a["_t"] >= sinir]
    jev.sort(key=lambda r: r["_t"])
    yalniz_amcore = amcore_eslestir(jev, amcore)
    pencere = timedelta(minutes=pencere_dk)
    onbellek = {}
    toplam, gunluk = bos_sayac(), {}
    jev_bos, amc_bos, hakimler = [], [], {}
    yalitik_satir, atlanan = 0, {}
    for r in jev:
        durum = str(r.get("durum") or "")
        if durum.startswith("skip:"):
            atlanan[durum] = atlanan.get(durum, 0) + 1
            continue
        oturum = r["session_id"]
        if onekler is None:  # fail-closed: yalıtık klasörler bilinmiyor, hiçbir transcript okunmaz
            onbellek.setdefault(oturum, None)
        if oturum not in onbellek:
            yollar, yal = transcript_bul(Path(transcripts), oturum, alt_ajan, onekler)
            olaylar = None if (yal or yollar is None) else [o for y in yollar for o in jsonl(y)]
            yal = yal or (olaylar is not None and cwd_yalitik(olaylar, liste))
            onbellek[oturum] = "yalitik" if yal else (None if olaylar is None else kullanimlar(olaylar, slash))
        kul = onbellek[oturum]
        if kul == "yalitik":
            yalitik_satir += 1
            continue
        a = r["_amcore"]
        jev_ad = ad_normal(r.get("jev_secimi")) if r.get("jev_secimi") else ""
        amc = [ad_normal(x) for x in (a.get("onerilen") or [])] if a else []
        gun_ad = r["_t"].astimezone().strftime("%Y-%m-%d")
        hk = "/".join(str(r.get(k)) for k in ("router_version", "model", "question_hash"))
        hakimler[hk] = hakimler.get(hk, 0) + 1
        bas = r["_t"]
        kullanilan = sorted({ad for t, ad, _ in kul if bas <= t <= bas + pencere}) if kul is not None else None
        for s in (toplam, gunluk.setdefault(gun_ad, bos_sayac())):
            s["istem"] += 1
            s["durum"][r.get("durum")] = s["durum"].get(r.get("durum"), 0) + 1
            if r.get("istek_sayisi"):
                s["jev_cagrili"] += 1
                s["_jev_ms"].append(r.get("gecikme_ms"))
            s["istek"] += int(r.get("istek_sayisi") or 0)
            s["tahmini_token"] += int(r.get("tahmini_token") or 0)
            s["jev_oneri"] += bool(jev_ad)
            if a:
                s["amcore_satir"] += 1
                s["_amcore_ms"].append(a.get("elapsed_ms"))
                s["amcore_oneri"] += bool(amc)
            if jev_ad and amc:
                s["ikisi_oneri"] += 1
                s["uyusma"] += jev_ad in amc
            if not jev_ad and not amc:
                s["ikisi_sessiz"] += 1
            if kullanilan is None:
                continue
            s["transcript_var"] += 1
            s["kullanim_olan"] += bool(kullanilan)
            if jev_ad:
                s["jev_degerlendirilen"] += 1
                s["jev_isabet"] += jev_ad in kullanilan
                if jev_ad not in kullanilan and not kullanilan:
                    s["jev_kullanilmadi_bos_istem"] += 1
            if amc:
                s["amcore_degerlendirilen"] += 1
                s["amcore_isabet"] += bool(set(amc) & set(kullanilan))
            if kullanilan and jev_ad not in kullanilan:
                s["jev_kacirdi"] += 1
            if kullanilan and not (set(amc) & set(kullanilan)):
                s["amcore_kacirdi"] += 1
        if kullanilan is None:
            continue
        ozet = {"ts": r.get("ts"), "proje": r.get("proje"), "mode": r.get("mode"), "jev_secimi": r.get("jev_secimi"),
                "jev_adaylar": r.get("adaylar"), "jev_en_iyi_uyum": max((r.get("uyum") or {}).values(), default=None),
                "amcore_onerilen": (a.get("onerilen") or [])[:6] if a else None, "kullanilan": kullanilan,
                "prompt_chars": r.get("prompt_chars")}
        if jev_ad and jev_ad not in kullanilan:
            jev_bos.append(ozet)
        if amc and not (set(amc) & set(kullanilan)):
            amc_bos.append(ozet)

    def orneklem(liste):
        sirali = sorted(liste, key=lambda x: (str(x["ts"]), str(x["proje"])))
        return random.Random(tohum).sample(sirali, min(ornek, len(sirali)))

    bos_istem = [x for x in jev_bos if not x["kullanilan"]]
    return {
        "uretim": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ayarlar": {"pencere_dk": pencere_dk, "gun": gun, "ornek": ornek, "tohum": tohum, "alt_ajan": alt_ajan, "slash": slash},
        "toplam": bitir(toplam), "gunluk": {g: bitir(s) for g, s in sorted(gunluk.items())},
        "yalniz_amcore_satir": yalniz_amcore, "hakimler": hakimler, "yalitik_atlanan_satir": yalitik_satir, "atlanan": atlanan,
        "uyari": None if onekler is not None else ("yalıtım listesi (isolated-dirs.txt) yapılandırılmamış: transcript okunmadı, "
                                                   "kullanım ve isabet ölçülmedi; hook ağ çağrısı yapmaz"),
        "ornek_jev_kullanilmayan": orneklem(jev_bos),
        "ornek_jev_kullanilmayan_bos_istem": orneklem(bos_istem),
        "ornek_amcore_kullanilmayan": orneklem(amc_bos),
        "karar_olcutleri": KARAR_OLCUTU,
    }


# ---- çıktı ---------------------------------------------------------------------------------------
SUTUNLAR = [("istem", "İstem"), ("jev_oneri", "Jev önerisi"), ("amcore_oneri", "z2o-os önerisi"),
            ("kullanim_olan", "Yöntem kullanılan"), ("jev_isabet", "Jev isabet"), ("jev_isabet_orani", "Jev oran"),
            ("amcore_isabet", "z2o-os isabet"), ("amcore_isabet_orani", "z2o-os oran"), ("uyusma", "Uyuşma"),
            ("ikisi_oneri", "İkisi de önerdi"), ("jev_gecikme_p50", "Jev p50 ms"), ("jev_gecikme_p95", "Jev p95 ms"),
            ("amcore_gecikme_p50", "z2o-os p50 ms"), ("amcore_gecikme_p95", "z2o-os p95 ms"), ("istek", "API istek"),
            ("tahmini_token", "Tahmini token")]


def hucre(v, yuzde=False):
    if v is None:
        return "-"
    if yuzde:
        return f"{v * 100:.1f}%"
    return str(v)


def oran_metni(o):
    return "%d/%d (%s)" % (o["pay"], o["payda"], "-" if o.get("oran") is None else ("%.1f%%" % o["oran"]))


def say_metni(d):
    return ", ".join("%s %s" % kv for kv in (d or {}).items()) or "-"


def kaynak_satiri(r):
    k = r["kaynak"]
    parca = lambda ad, n: "%s %s" % (ad, "yok" if n is None else "%d satır" % n)
    return ("Kaynak: " + "; ".join([parca("route-events.jsonl", k["route_events_satir"]), parca("engine.jsonl", k["engine_satir"]),
                                    parca("decisions.jsonl", k["decisions_satir"]) +
                                    (" (son satır %s)" % k["decisions_son_ts"] if k.get("decisions_son_ts") else "")]))


def guncel_bolumleri(r):
    """[(başlık, [satır])]: güncel route-events ve engine.jsonl bölümleri (md ve html ortak)."""
    out = []
    g = r.get("guncel")
    if g is None:
        out.append(("Güncel: route-events", ["route-events.jsonl yok: Jev ve yerel motor benimsenmesi ölçülmedi"]))
    elif g.get("durum") != "olculdu":
        out.append(("Güncel: route-events", ["ölçülmedi: " + str(g.get("neden"))]))
    else:
        p, ro, sk, kf = g["pencere"], g["route_events"] or {}, g["sira_kiyasi"], g["kol_farki"]
        jm = g["motorlar"]["jev"].get("mod") or {}
        L = ["Pencere: %s .. %s; oturum %d, izole atlanan %d, izolasyon %s" % (p["baslangic"], p["bitis"], g["oturum"],
                                                                                 g["izole_atlanan_oturum"], g["izolasyon"]),
             "İstemler: " + say_metni(g["istemler"]),
             "Jev modu: bayrak %s; Jev turu kol: %s" % (g.get("jev_bayrak_modu") or "-", say_metni(jm))]
        for ad, m in (("Jev motoru", g["motorlar"]["jev"]), ("Yerel motor", g["motorlar"]["yerel"])):
            L.append("%s: tur benimsenmesi %s; öneri başına %s; atfedilebilir %s; etiketler %s; kayıt yok %d; kaynak %s" % (
                ad, oran_metni(m["tur_benimsenme"]), oran_metni(m["oneri_basina"]), oran_metni(m["atfedilebilir"]),
                say_metni(m["etiketler"]), m["kayit_yok"], say_metni(m.get("kaynak"))))
        L.append("route-events satır %s; motor %s; status %s; kol %s" % (ro.get("satir", 0), say_metni(ro.get("motor")),
                                                                         say_metni(ro.get("status")), say_metni(ro.get("kol"))))
        L.append("Kol başına benimsenme (öneri açılan / öneri verilen / tur): " + (", ".join(
            "%s %d/%d/%d" % (k, v["acildi"], v["oneri"], v["tur"]) for k, v in g["kol_benimsenme"].items()) or "-"))
        L.append("Kol farkı (inject eksi kontrol): %s puan, %%95 aralık %s; inject %d/%d, kontrol %d/%d (%s)" % (
            "-" if kf["fark"] is None else kf["fark"], "-" if kf["ci95"] is None else "%s..%s" % tuple(kf["ci95"]),
            kf["inject"]["acildi"], kf["inject"]["n"], kf["kontrol"]["acildi"], kf["kontrol"]["n"], kf["not"]))
        L.append("Sıra kıyası: %d çift; jev önde %d, yerel önde %d, eşit %d" % (sk.get("cift", 0), sk.get("jev_ust", 0),
                                                                           sk.get("yerel_ust", 0), sk.get("esit", 0)))
        out.append(("Güncel: route-events (core route_report)", L))
    m = r.get("motor")
    if m is None:
        out.append(("Jev motoru günlüğü (engine.jsonl)", ["engine.jsonl yok: motor çağrısı, maliyet ve gecikme ölçülmedi"]))
    else:
        out.append(("Jev motoru günlüğü (engine.jsonl)", [
            "Satır %d; komut %s; status %s" % (m["satir"], say_metni(m["komut"]), say_metni(m["status"])),
            "Neden: " + say_metni(m["neden"]), "Model: " + say_metni(m["model"]),
            "API istek %d; USD %s; gecikme p50/p95 %s/%s ms" % (m["istek"], m["usd"], hucre(m["gecikme_p50"]), hucre(m["gecikme_p95"]))]))
    out.append(("Ölçütler (inject dönemi)", ["%d. %s" % (i, x) for i, x in enumerate(r["olcutler"], 1)]))
    return out


def markdown(r):
    s = ["# Jev router raporu", "", f"Üretim: {r['uretim']}", "", "- " + kaynak_satiri(r)]
    if r.get("kaynak_uyari"):
        s.append(f"- Uyarı: {r['kaynak_uyari']}")
    for baslik, satirlar in guncel_bolumleri(r):
        s += ["", f"## {baslik}", ""] + [x if x[:1].isdigit() else "- " + x for x in satirlar]
    if r["toplam"] is not None:
        s += [""] + eski_md(r)
    return "\n".join(s) + "\n"


def eski_md(r):
    t = r["toplam"]
    s = [f"## Eski shadow dönemi (decisions.jsonl, son satır {r['kaynak'].get('decisions_son_ts') or '-'})", "",
         f"Pencere {r['ayarlar']['pencere_dk']} dk · alt ajanlar {'dahil' if r['ayarlar']['alt_ajan'] else 'hariç'}", "",
         "### Özet", "",
         f"- İstem: {t['istem']} (transcript ile eşleşen {t['transcript_var']}), Jev çağrılı {t['jev_cagrili']}",
         f"- Jev önerisi {t['jev_oneri']}, isabet {t['jev_isabet']}/{t['jev_degerlendirilen']} ({hucre(t['jev_isabet_orani'], True)})",
         f"- z2o-os önerisi {t['amcore_oneri']}, isabet {t['amcore_isabet']}/{t['amcore_degerlendirilen']} ({hucre(t['amcore_isabet_orani'], True)})",
         f"- Uyuşma (Jev seçimi z2o-os listesinde): {t['uyusma']}/{t['ikisi_oneri']} ({hucre(t['uyusma_orani'], True)})",
         f"- Kullanıldı ama Jev önermedi: {t['jev_kacirdi']}; z2o-os önermedi: {t['amcore_kacirdi']}",
         f"- Jev önerisi kullanılmadı ve istemde hiç yöntem kullanılmadı (inject adayı, örneklemle okunmalı): {t['jev_kullanilmadi_bos_istem']}",
         f"- Gecikme Jev p50/p95: {hucre(t['jev_gecikme_p50'])}/{hucre(t['jev_gecikme_p95'])} ms; z2o-os: "
         f"{hucre(t['amcore_gecikme_p50'])}/{hucre(t['amcore_gecikme_p95'])} ms",
         f"- API istek {t['istek']}, tahmini token {t['tahmini_token']}; durumlar {json.dumps(t['durum'], ensure_ascii=False)}",
         f"- Jev satırı olmayan z2o-os satırı: {r['yalniz_amcore_satir']}; yalıtılmış dizin nedeniyle atlanan: {r['yalitik_atlanan_satir']}",
         f"- Ağsız atlama satırı (istem sayısına girmez): {json.dumps(r['atlanan'], ensure_ascii=False)}",
         f"- Uyarı: {r['uyari']}" if r["uyari"] else "- Yalıtım listesi: yapılandırılmış", "",
         "### Günlük ve toplam", "", "| Gün | " + " | ".join(b for _, b in SUTUNLAR) + " |",
         "|---|" + "---|" * len(SUTUNLAR)]
    for g, v in list(r["gunluk"].items()) + [("Toplam", t)]:
        s.append(f"| {g} | " + " | ".join(hucre(v.get(k), k.endswith("orani")) for k, _ in SUTUNLAR) + " |")
    for baslik, anahtar in (("Kullanılmayan Jev önerileri (örneklem)", "ornek_jev_kullanilmayan"),
                            ("Kullanılmayan Jev önerileri, yöntemsiz istemler (örneklem)", "ornek_jev_kullanilmayan_bos_istem"),
                            ("Kullanılmayan z2o-os önerileri (örneklem)", "ornek_amcore_kullanilmayan")):
        s += ["", f"### {baslik}", "", "| Zaman | Proje | Jev | Jev adaylar | z2o-os | Kullanılan |", "|---|---|---|---|---|---|"]
        for o in r[anahtar]:
            s.append(f"| {o['ts']} | {o['proje']} | {o['jev_secimi'] or '-'} | {', '.join(o['jev_adaylar'] or []) or '-'} | "
                     f"{', '.join(o['amcore_onerilen'] or []) or '-'} | {', '.join(o['kullanilan']) or '-'} |")
        if not r[anahtar]:
            s.append("| - | - | - | - | - | - |")
    s += ["", "### Hakimler (router_version/model/question_hash)", ""] + [f"- {k}: {v}" for k, v in r["hakimler"].items()]
    s += ["", "### inject'e geçiş ölçütleri (shadow dönemi)", ""] + [f"{i}. {m}" for i, m in enumerate(r["karar_olcutleri"], 1)]
    return s


def svg_cubuk(gunler, seriler, baslik, yuzde=True):
    """Gruplu çubuk: gün başına seri değerleri; tek eksen; <title> ile üzerine gelince değer."""
    G, Y, sol, alt, ust = max(len(gunler), 1), 220, 48, 40, 16
    gen = max(360, sol + G * 64 + 16)
    en_buyuk = max([v for _, _, vals, _ in seriler for v in vals if v is not None] + [0.0001])
    tavan = 1.0 if yuzde else en_buyuk * 1.1
    yuk = Y - alt - ust
    p = [f'<svg viewBox="0 0 {gen} {Y}" role="img" aria-label="{html.escape(baslik)}" class="grafik">']
    for i in range(5):
        y = ust + yuk * (1 - i / 4)
        etiket = f"{int(tavan * i / 4 * 100)}%" if yuzde else f"{tavan * i / 4:.0f}"
        p.append(f'<line x1="{sol}" x2="{gen - 8}" y1="{y:.1f}" y2="{y:.1f}" class="izgara"/>'
                 f'<text x="{sol - 6}" y="{y + 4:.1f}" text-anchor="end" class="eksen">{etiket}</text>')
    bw = (64 - 12) / max(len(seriler), 1) - 2
    for gi, g in enumerate(gunler):
        x0 = sol + gi * 64 + 6
        for si, (ad, renk, vals, _) in enumerate(seriler):
            v = vals[gi]
            if v is None:
                continue
            h = yuk * min(v / tavan, 1)
            x = x0 + si * (bw + 2)
            deger = f"{v * 100:.1f}%" if yuzde else f"{v:g}"
            p.append(f'<rect x="{x:.1f}" y="{ust + yuk - h:.1f}" width="{bw:.1f}" height="{max(h, 0.5):.1f}" rx="2" '
                     f'fill="var({renk})"><title>{html.escape(g)} · {html.escape(ad)}: {deger}</title></rect>')
        p.append(f'<text x="{x0 + 26}" y="{Y - alt + 16}" text-anchor="middle" class="eksen">{html.escape(g[5:])}</text>')
    p.append("</svg>")
    lejant = "".join(f'<span class="lejant"><i style="background:var({renk})"></i>{html.escape(ad)}</span>' for ad, renk, _, _ in seriler)
    return f'<figure><figcaption>{html.escape(baslik)}</figcaption><div class="lejantlar">{lejant}</div>{"".join(p)}</figure>'


def html_sayfa(r):
    guncel_html = "".join(f"<h2>{html.escape(b)}</h2><ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in L) + "</ul>"
                          for b, L in guncel_bolumleri(r))
    ust = (f"<p class=\"not\">{html.escape(kaynak_satiri(r))}"
           f"{(' Uyarı: ' + html.escape(r['kaynak_uyari'])) if r.get('kaynak_uyari') else ''}</p>")
    return HTML_KABUK.format(uretim=html.escape(r["uretim"]), ust=ust, govde=guncel_html + (eski_html(r) if r["toplam"] is not None else ""))


def eski_html(r):
    t, gunler = r["toplam"], list(r["gunluk"])
    gv = list(r["gunluk"].values())
    isabet = svg_cubuk(gunler, [("Jev isabet oranı", "--seri-1", [v["jev_isabet_orani"] for v in gv], 0),
                                ("z2o-os isabet oranı", "--seri-2", [v["amcore_isabet_orani"] for v in gv], 0)],
                       "Günlük isabet oranı (öneri kullanıldı / değerlendirilen öneri)")
    gecikme = svg_cubuk(gunler, [("Jev p95 ms", "--seri-1", [v["jev_gecikme_p95"] for v in gv], 0),
                                 ("z2o-os p95 ms", "--seri-2", [v["amcore_gecikme_p95"] for v in gv], 0)],
                        "Günlük p95 gecikme (ms)", yuzde=False)
    kartlar = [("İstem", t["istem"]), ("Jev isabet", hucre(t["jev_isabet_orani"], True)), ("z2o-os isabet", hucre(t["amcore_isabet_orani"], True)),
               ("Uyuşma", hucre(t["uyusma_orani"], True)), ("Jev p95", f"{hucre(t['jev_gecikme_p95'])} ms"), ("API istek", t["istek"])]
    satirlar = "".join("<tr><th>" + html.escape(g) + "</th>" + "".join(f"<td>{html.escape(hucre(v.get(k), k.endswith('orani')))}</td>" for k, _ in SUTUNLAR) + "</tr>"
                       for g, v in list(r["gunluk"].items()) + [("Toplam", t)])
    orn = ""
    for baslik, anahtar in (("Kullanılmayan Jev önerileri", "ornek_jev_kullanilmayan"),
                            ("Kullanılmayan Jev önerileri, yöntemsiz istemler", "ornek_jev_kullanilmayan_bos_istem"),
                            ("Kullanılmayan z2o-os önerileri", "ornek_amcore_kullanilmayan")):
        govde = "".join(f"<tr><td>{html.escape(str(o['ts']))}</td><td>{html.escape(str(o['proje']))}</td><td>{html.escape(str(o['jev_secimi'] or '-'))}</td>"
                        f"<td>{html.escape(', '.join(o['jev_adaylar'] or []))}</td><td>{html.escape(', '.join(o['amcore_onerilen'] or []))}</td>"
                        f"<td>{html.escape(', '.join(o['kullanilan']))}</td></tr>" for o in r[anahtar]) or '<tr><td colspan="6">yok</td></tr>'
        orn += (f"<h2>{html.escape(baslik)} (örneklem, tohum {r['ayarlar']['tohum']})</h2><div class='kaydir'><table><thead><tr><th>Zaman</th><th>Proje</th>"
                f"<th>Jev</th><th>Jev adaylar</th><th>z2o-os</th><th>Kullanılan</th></tr></thead><tbody>{govde}</tbody></table></div>")
    olcut = "".join(f"<li>{html.escape(m)}</li>" for m in r["karar_olcutleri"])
    kart = "".join(f'<div class="kart"><span>{html.escape(k)}</span><b>{html.escape(str(v))}</b></div>' for k, v in kartlar)
    basliklar = "".join(f"<th>{html.escape(b)}</th>" for _, b in SUTUNLAR)
    son = html.escape(str(r["kaynak"].get("decisions_son_ts") or "-"))
    uyari = (" · Uyarı: " + html.escape(r["uyari"])) if r["uyari"] else ""
    return (f'<h2>Eski shadow dönemi (decisions.jsonl, son satır {son})</h2>'
            f'<p class="not">pencere {r["ayarlar"]["pencere_dk"]} dk{uyari}</p><div class="kartlar">{kart}</div>'
            f'{isabet}{gecikme}<h2>Günlük ve toplam</h2><div class="kaydir"><table><thead><tr><th>Gün</th>{basliklar}</tr></thead>'
            f'<tbody>{satirlar}</tbody></table></div>{orn}<h2>inject\'e geçiş ölçütleri (shadow dönemi)</h2><ol>{olcut}</ol>')


HTML_KABUK = """<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Jev Router Raporu</title><style>
:root{{color-scheme:light;--yuzey:#fcfcfb;--metin:#0b0b0b;--metin-2:#52514e;--cizgi:#e4e3df;--seri-1:#2a78d6;--seri-2:#eb6834}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{color-scheme:dark;--yuzey:#1a1a19;--metin:#ffffff;--metin-2:#c3c2b7;--cizgi:#3a3a37;--seri-1:#3987e5;--seri-2:#d95926}}}}
:root[data-theme="dark"]{{color-scheme:dark;--yuzey:#1a1a19;--metin:#ffffff;--metin-2:#c3c2b7;--cizgi:#3a3a37;--seri-1:#3987e5;--seri-2:#d95926}}
body{{background:var(--yuzey);color:var(--metin);font:14px/1.5 system-ui,sans-serif;margin:0 auto;max-width:1100px;padding:16px}}
h1{{font-size:22px}} h2{{font-size:16px;margin-top:28px}} .kartlar{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px}}
.kart{{border:1px solid var(--cizgi);border-radius:8px;padding:10px}} .kart b{{display:block;font-size:22px}} .kart span{{color:var(--metin-2)}}
figure{{margin:20px 0}} figcaption{{font-weight:600}} .grafik{{width:100%;max-width:900px;height:auto}} .izgara{{stroke:var(--cizgi)}}
.eksen{{fill:var(--metin-2);font-size:11px}} .lejantlar{{margin:6px 0}} .lejant{{margin-right:16px;color:var(--metin-2)}}
.lejant i{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px}} .kaydir{{overflow-x:auto}}
table{{border-collapse:collapse;font-size:12px;min-width:100%}} td,th{{border-bottom:1px solid var(--cizgi);padding:4px 6px;text-align:left;white-space:nowrap}}
p.not{{color:var(--metin-2)}} li{{overflow-wrap:anywhere}}</style></head><body>
<h1>Jev router raporu</h1><p class="not">Üretim {uretim} · yerel dosyalardan; prompt metni yok.</p>{ust}
{govde}</body></html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="z2o-router karşılaştırma raporu")
    ap.add_argument("--dir", type=Path, default=VARSAYILAN_DIZIN)
    ap.add_argument("--route-events", dest="route_events", type=Path, default=None,
                    help="varsayılan <AM_ROUTER_EVENTS_DIR ya da <dir>/../router>/route-events.jsonl")
    ap.add_argument("--transcripts", type=Path, default=VARSAYILAN_TRANSCRIPT)
    ap.add_argument("--out", type=Path, default=None, help="varsayılan <dir>/rapor-GGAAYY")
    ap.add_argument("--window", type=int, default=30)
    ap.add_argument("--days", type=int, default=None)
    ap.add_argument("--sample", type=int, default=20)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--include-subagents", action="store_true")
    ap.add_argument("--count-slash-commands", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    dec, olay, eng = a.dir / "decisions.jsonl", a.route_events or olay_yolu(a.dir), a.dir / "engine.jsonl"
    if not (dec.is_file() or olay.is_file() or eng.is_file()):
        print(f"günlük yok: {olay}, {eng}, {dec} (ölçülmedi, sıfır değil)", file=sys.stderr)
        return 1
    if dec.is_file():
        r = analiz(a.dir, a.transcripts, a.window, a.days, a.sample, a.seed, a.include_subagents, a.count_slash_commands)
    else:
        r = eski_bos()
    r["ayarlar"] = {"pencere_dk": a.window, "gun": a.days, "ornek": a.sample, "tohum": a.seed, "alt_ajan": a.include_subagents,
                    "slash": a.count_slash_commands}
    dec_s, eng_s = (jsonl(dec) if dec.is_file() else None), (jsonl(eng) if eng.is_file() else None)
    olay_s = jsonl(olay) if olay.is_file() else None
    dec_son = max((str(x["ts"]) for x in dec_s or [] if isinstance(x.get("ts"), str)), default=None)
    r["kaynak"] = {"route_events": str(olay), "route_events_satir": None if olay_s is None else len(olay_s),
                   "engine": str(eng), "engine_satir": None if eng_s is None else len(eng_s),
                   "decisions": str(dec), "decisions_satir": None if dec_s is None else len(dec_s), "decisions_son_ts": dec_son}
    r["guncel"] = guncel(a.dir, olay, a.transcripts, a.days)
    r["motor"] = None if eng_s is None else motor_ozeti(eng_s, datetime.now(timezone.utc) - timedelta(days=a.days) if a.days else None)
    r["olcutler"] = INJECT_OLCUTU
    r["kaynak_uyari"] = None
    if dec_s is not None and olay_s is None and eng_s is None:
        r["kaynak_uyari"] = (f"yalnız eski decisions.jsonl var (shadow dönemi, son satır {dec_son or '-'}): route-events.jsonl ve "
                             f"engine.jsonl yok, güncel Jev verisi ölçülmedi")
    elif olay_s is None:
        r["kaynak_uyari"] = "route-events.jsonl yok: benimsenme ve kol kıyası ölçülmedi"
    if r["kaynak_uyari"]:
        print("uyarı: " + r["kaynak_uyari"], file=sys.stderr)
    out = a.out or (a.dir / ("rapor-" + datetime.now().strftime("%d%m%y")))
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "report.md").write_text(markdown(r), encoding="utf-8")
    (out / "report.html").write_text(html_sayfa(r), encoding="utf-8")
    if not a.quiet:
        g = r["guncel"] if r["guncel"] and r["guncel"].get("durum") == "olculdu" else None
        print(json.dumps({"out": str(out), "kaynak": r["kaynak"], "kaynak_uyari": r["kaynak_uyari"],
                          "jev_motoru": g and g["motorlar"]["jev"]["tur_benimsenme"], "kol_farki": g and g["kol_farki"],
                          "motor": r["motor"], "eski_toplam": r["toplam"]}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
