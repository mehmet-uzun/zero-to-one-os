#!/usr/bin/env python3
"""z2o-router motoru: router.py'nin alt süreci (Faz 2). Tek yazıcı router.py'dir; bu dosya yalnız Jev'e sorar ve tek JSON satırı döner.

Kullanım: jev_engine.py route  (stdin JSON, stdout tek JSON satırı, çıkış 0; hata da JSON status ile)
          jev_engine.py plan   (plan anı, sözleşme J; aynı biçim)

Girdi: {"prompt", "adaylar": [{"id","tur","ad","aciklama","kume","etiketler"}] (≤25), "kumeler": [{"ad","aciklama"}] (≤46),
        "connectorler": [{"id","aciklama"}], "flow": {"stage","growth","archetype","overlays"}, "zaman_asimi_s": 1.4, "cwd" (isteğe bağlı),
        "decision_id", "route_prompt_hash" (isteğe bağlı; route-events satırının kimliği ve ham istem hash'i, engine.jsonl'a aynen yazılır)}
Çıktı: {"status": ok|timeout|error|no_key|cap|skip|held-out, "primary", "p", "alternatives" (≤2), "clusters", "stage", "archetype", "connector",
        "model_tier", "complexity", "needs_method_p", "irreversible_p", "jev_siralama", "question_hash", "latency_ms", "input_tokens",
        "usd", "istek_sayisi", "model", "neden", "stage_p", "cluster_p", "connector_p", "connector_none_p"}
        stage_p, cluster_p ve connector_p ilk seçeneğin p'si (connector "none" kazandıysa connector ve connector_p null);
        connector_none_p "none" seçeneğinin p'si; olasılıksız Choice yanıtında hepsi null. Router boşluk doldururken bunlarla eşikler.

Akış (tek istek, gövde gönderilmez): tek state üzerinde paralel sorular: needs_method ve irreversible_or_live (Noul), stage (Choice:
  flowmap sözlüğü asamalar + buyume_asamalari), cluster (Choice), model_tier (Choice fast/balanced/deep), complexity (Score 1-5),
  connector (Choice + "none") ve candidate (yerel adaylar, girdi sırasıyla en çok 25, Choice). candidate ilk cevaba bağlı değildir, bu
  yüzden ikinci bir istek atılmaz (iki istek iki bağlantı kurulumu demekti ve 1,3 sn bütçede zaman aşımının kök nedeniydi, 041126
  ölçümü). needs_method_p esik_gerekli altındaysa candidate cevabı okunmaz. none_of_these seçeneği kullanılmaz (TypeSafe Choice
  dokümanı); "yöntem gerekli mi" Noul'u onun yerine geçer.
Duvar saati zaman_asimi_s anahtar okumasından (ortam, anahtar dosyası, Keychain) sonra başlar ve ağ işini kapsar; aşılırsa status
timeout. Anahtar okuma süresi engine.jsonl satırında anahtar_ms (stub ya da süreç içi istemcide okunmaz, null); latency_ms t0'dan
toplamdır. Router'ın 2 sn alt süreç duvarı anahtar okumasını da kapsar.
Bütçe: flags "jev-router".gunluk_tavan_usd (varsayılan 1.0) günlük USD sayacı (usd-sayac.json, kilitli); her istekten önce tahmini
maliyet ayrılır, yanıttan sonra API usage ile düzeltilir. Fiyat girdi 0,042 USD / M token (docs.typesafe.ai/models), çıktı ücretsiz.
Aylık: sayaç ay_usd'yi de tutar; günlük kontrolden sonra profile.budget_month (eski bütçe dosyası + ay_usd) HARD_STOP ise status cap,
ağ yok; bilinmeyen bütçe fail-open (günlük tavan kalır). engine.jsonl satırında butce_pct (bilinmiyorsa null).
İstem metni yalnız API'ye gider; çıktıya, günlüğe (engine.jsonl, 0600) ve hata metnine yazılmaz.
İkinci savunma: JEV_ROUTER kill-switch'i, bayrak on false, yalıtım listesi yok ya da cwd yalıtılmış (izole_ok true değilse): status skip,
ağ yok, günlük yok.
Held-out: istemin normalize sha256'sı cwd'nin ve bu dosyanın repo kökündeki evals/**/held-out*.jsonl istemlerinden
türeyen kümedeyse (dosya sha'sına göre önbellekli) status held-out, ağ yok; karar yerel motora düşer. Kök ya da dosya yoksa küme boş.
Test: AM_JEV_ROUTER_STUB (sıralı sahte yanıtlar), AM_JEV_ROUTER_NO_KEYCHAIN=1.

plan (router.py --plan alt süreci, sözleşme J):
  Girdi: {"hedef", "asamalar": [{"asama", "amac", "adaylar": [{"id","tur","ad","aciklama","kume"}] (≤15)}] (≤20),
          "kumeler": [{"ad","aciklama"}], "connectorler": [{"id","aciklama"}] (≤40), "flow": {"archetype","overlays"},
          "zaman_asimi_s": 15, "cwd", "decision_id" (toolchain_id), "route_prompt_hash" (hedef_hash) (son üçü isteğe bağlı)}
  Çıktı: {"status", "asamalar": [{"asama", "siralama": [{"id","p"}], "kume", "connector", "model_tier", "model_tier_p"}],
          "archetype", "question_hash", "latency_ms", "input_tokens", "usd", "istek_sayisi", "model", "neden"}
  Tek istek, tek state ({"request": hedef, "archetype"}) üzerinde aşama başına paralel Choice'lar: <aşama>__yontem (aşamanın
  adayları), <aşama>__kume (adayların kümeleri, en az 2 ise), <aşama>__connector (connector + "none"), <aşama>__model_tier.
  Duvar saati zaman_asimi_s (en çok 15 sn); bayrak plan false ise status skip; USD tavanı, kill-switch, yalıtım ve gizlilik
  route ile aynı (hedef metni yalnız API'ye gider). Menü dışı adlar düşer.
"""
import hashlib, json, os, re, sys, threading, time, unicodedata
from pathlib import Path

BURASI = os.path.dirname(os.path.abspath(__file__))
OZELLIK = "jev-router"
VARSAYILAN = {"on": True, "mode": "inject", "kontrol_orani": 0.2, "istem": True, "plan": True, "ajan_modeli": "oneri",
              "gunluk_tavan_usd": 1.0, "model": "jev-1.13.0", "izole_ok": False, "esik_birincil": 0.5, "esik_gerekli": 0.2}
FIYAT_GIRDI_USD_M = 0.042
EN_COK_ADAY, EN_COK_KUME, ACIKLAMA_SINIRI = 25, 46, 300
MAX_CHOICES = 255  # TypeSafe Choice sınırı (docs.typesafe.ai/api.md)
EN_UZUN_ISTEM = 4000
MIN_ISTEK_S = 0.2
ZAMAN_ASIMI_S = 1.4
KUME_BEAM = 2
CONNECTOR_YOK = "none"
PLAN_ZAMAN_ASIMI_S = 15.0
PLAN_EN_COK_ASAMA, PLAN_EN_COK_ADAY, PLAN_EN_COK_CONNECTOR, PLAN_CONNECTOR_ACIKLAMA = 20, 15, 40, 120
PLAN_SORULAR = {
    "yontem": ("For the '{asama}' stage of this work ({amac}), which of these methods should be used? "
               "Read what each one does, not just its name."),
    "kume": "For the '{asama}' stage of this work ({amac}), which group of methods fits best?",
    "connector": "For the '{asama}' stage of this work ({amac}), which connected service, if any, is needed?",
    "model_tier": "How capable a model does the '{asama}' stage of this work ({amac}) need?",
}
_MODEL_RE = re.compile(r"^jev-[A-Za-z0-9._-]{1,40}$")

SORULAR = {
    "needs_method": ("Does this request need a specific documented method, workflow, skill or tool procedure to be done well, "
                     "rather than a direct answer from general knowledge?"),
    "irreversible_or_live": ("Would carrying out this request involve an irreversible action or a live system, such as deploying, "
                             "publishing, sending messages, deleting data, payments or production data?"),
    "stage": "Which stage of the work does the user's request belong to?",
    "cluster": "Which group of methods best fits the user's request?",
    "model_tier": "How capable a model does the user's request need?",
    "complexity": "How complex is the user's request?",
    "connector": "Which connected service, if any, does the user's request need to read from or act on?",
    "candidate": "Which of these methods is the right one to use for the user's request? Read what each one does, not just its name.",
}
MODEL_KADEMELERI = {
    "fast": "Simple, well-defined, low-risk work: lookups, small edits, formatting, routine classification.",
    "balanced": "Ordinary multi-step work: typical coding, writing or analysis that needs moderate judgment.",
    "deep": "Hard, ambiguous or high-stakes work: architecture, difficult debugging, security, strategy, irreversible changes.",
}
KARMASIKLIK = [
    "Trivial: one obvious step, no judgment needed.",
    "Simple: a few steps in one place, little risk.",
    "Moderate: several steps or files and some judgment.",
    "Complex: many parts, design decisions or unclear requirements.",
    "Very complex: open-ended, cross-system or high-stakes work that needs a plan.",
]
CONNECTOR_YOK_ACIKLAMA = "No connected service is needed for this request."
ASAMA_YEDEK = ["fikir", "arastirma", "fizibilite", "tasarim", "gelistirme", "test", "yayin", "isletim", "baglam", "olcum", "strateji",
               "outreach", "icerik", "seo-geo", "aso", "reklam", "deney", "rapor", "otomasyon"]

_HOOK = []


def hook_mod():
    """Aynı dizindeki jev_hook.py: anahtar sırası, yalıtım okuyucusu, kill-switch, sahte istemci ve günlük dizini tek yerde."""
    if not _HOOK:
        import importlib.util
        spec = importlib.util.spec_from_file_location("am_jev_hook", os.path.join(BURASI, "jev_hook.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _HOOK.append(m)
    return _HOOK[0]


def ayarlar(env):
    """flags.json "jev-router" bloğu (toggle.py tek kaynak) motor varsayılanlarının üstüne; dosya yoksa ya da bozuksa varsayılan.
    Eski anahtarlar (gunluk_tavan, kapsam) okunur ama motor yalnız USD tavanını uygular."""
    yol = env.get("AM_FLAGS_FILE") or os.path.join(env.get("HOME") or os.path.expanduser("~"), ".claude", "master-local", "flags.json")
    try:
        with open(yol, encoding="utf-8") as f:
            d = json.load(f)
        s = d.get(OZELLIK) if isinstance(d, dict) else None
    except Exception:
        s = None
    b = {**VARSAYILAN, **(s if isinstance(s, dict) else {})}
    if not (isinstance(b.get("model"), str) and _MODEL_RE.match(b["model"])):
        b["model"] = VARSAYILAN["model"]
    for k in ("esik_gerekli", "esik_birincil"):
        b[k] = _oran(b.get(k), VARSAYILAN[k])
    b["esik_sira"] = _oran(b.get("esik_sira"), None)  # router'ın sıralama eşiği; yoksa ya da geçersizse None
    try:
        b["gunluk_tavan_usd"] = float(b.get("gunluk_tavan_usd"))
        if not b["gunluk_tavan_usd"] > 0:
            raise ValueError
    except (TypeError, ValueError):
        b["gunluk_tavan_usd"] = VARSAYILAN["gunluk_tavan_usd"]
    return b


def _oran(v, yedek):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 else yedek


def soru_hash(b):
    """Soru metinleri + seçenek metinleri + eşikler + model: sha256[:12]. Aday, küme ve istem metni girmez."""
    parcalar = [f"{k}={v}" for k, v in sorted(SORULAR.items())]
    parcalar += [f"tier:{k}={v}" for k, v in sorted(MODEL_KADEMELERI.items())]
    parcalar += [f"level:{i}={v}" for i, v in enumerate(KARMASIKLIK)]
    parcalar += [f"connector_none={CONNECTOR_YOK_ACIKLAMA}", f"esik_gerekli={b['esik_gerekli']}", f"esik_birincil={b['esik_birincil']}",
                 f"model={b['model']}", f"beam={KUME_BEAM}", f"aday={EN_COK_ADAY}", "istek=tek"]
    if b.get("esik_sira") is not None:  # yalnız ayarlıysa: anahtarsız kurulumun hash'i ve geçmiş satırları aynı kalır
        parcalar.append(f"esik_sira={b['esik_sira']}")
    return hashlib.sha256("\n".join(parcalar).encode("utf-8")).hexdigest()[:12]


def plan_soru_hash(b):
    """Plan soru şablonları + seçenek metinleri + sınırlar + model: sha256[:12]. Hedef, aday ve aşama metni girmez."""
    parcalar = [f"plan:{k}={v}" for k, v in sorted(PLAN_SORULAR.items())]
    parcalar += [f"tier:{k}={v}" for k, v in sorted(MODEL_KADEMELERI.items())]
    parcalar += [f"connector_none={CONNECTOR_YOK_ACIKLAMA}", f"model={b['model']}", f"asama={PLAN_EN_COK_ASAMA}",
                 f"aday={PLAN_EN_COK_ADAY}", f"connector={PLAN_EN_COK_CONNECTOR}"]
    return hashlib.sha256("\n".join(parcalar).encode("utf-8")).hexdigest()[:12]


def asama_sozlugu(env):
    """flowmap.json sozluk.asamalar + buyume_asamalari, açıklama "amac" alanından. Bulunamazsa yedek liste (açıklama = ad)."""
    try:
        kok = hook_mod().am_core_kok(env)
        with open(os.path.join(kok, "router", "flowmap.json"), encoding="utf-8") as f:
            fm = json.load(f)
        sz = fm.get("sozluk") or {}
        cikti = {}
        for grup, ids in (("asamalar", sz.get("asamalar") or []), ("buyume", sz.get("buyume_asamalari") or [])):
            for a in ids:
                amac = ((fm.get(grup) or {}).get(a) or {}).get("amac") or a
                cikti[str(a)] = _kirp(f"{a}: {amac}")
        if cikti:
            return cikti
    except Exception:
        pass
    return {a: f"Stage: {a}" for a in ASAMA_YEDEK}


def _kirp(s, n=ACIKLAMA_SINIRI):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def bos_cikti(b, qh, status="error", neden=""):
    return {"status": status, "primary": None, "p": None, "alternatives": [], "clusters": [], "stage": None, "archetype": None,
            "connector": None, "model_tier": None, "model_tier_p": None, "complexity": None, "needs_method_p": None,
            "irreversible_p": None, "stage_p": None, "cluster_p": None, "connector_p": None, "connector_none_p": None,
            "jev_siralama": [], "question_hash": qh, "latency_ms": 0, "input_tokens": 0, "usd": 0, "istek_sayisi": 0,
            "model": b["model"], "neden": neden}


def girdiyi_duzenle(veri):
    """Döner: (istem, adaylar, kumeler, connectorler, akis, kirpilan) ya da ValueError."""
    if not isinstance(veri, dict):
        raise ValueError("girdi nesne değil")
    istem = veri.get("prompt")
    if not isinstance(istem, str) or not istem.strip():
        raise ValueError("prompt yok")
    kirpilan = {}
    adaylar, gorulen = [], set()
    for a in veri.get("adaylar") or []:
        if isinstance(a, dict) and isinstance(a.get("id"), str) and a["id"].strip() and a["id"] not in gorulen:
            gorulen.add(a["id"])
            adaylar.append(a)
    kumeler, gorulen = [], set()
    for k in veri.get("kumeler") or []:
        if isinstance(k, dict) and isinstance(k.get("ad"), str) and k["ad"].strip() and k["ad"] not in gorulen:
            gorulen.add(k["ad"])
            kumeler.append(k)
    if len(kumeler) > EN_COK_KUME:
        kirpilan["kumeler"] = len(kumeler) - EN_COK_KUME
        kumeler = kumeler[:EN_COK_KUME]
    conlar, gorulen = [], set()
    for c in veri.get("connectorler") or []:
        if isinstance(c, dict) and isinstance(c.get("id"), str) and c["id"].strip() and c["id"] != CONNECTOR_YOK and c["id"] not in gorulen:
            gorulen.add(c["id"])
            conlar.append(c)
    if len(conlar) > MAX_CHOICES - 1:
        kirpilan["connectorler"] = len(conlar) - (MAX_CHOICES - 1)
        conlar = conlar[: MAX_CHOICES - 1]
    akis = veri.get("flow") if isinstance(veri.get("flow"), dict) else {}
    if len(istem) > EN_UZUN_ISTEM:
        kirpilan["istem_karakter"] = len(istem) - EN_UZUN_ISTEM
        istem = istem[:EN_UZUN_ISTEM]
    return istem, adaylar, kumeler, conlar, akis, kirpilan


def zaman_asimi(veri):
    v = veri.get("zaman_asimi_s") if isinstance(veri, dict) else None
    return min(max(float(v), 0.1), 10.0) if isinstance(v, (int, float)) and not isinstance(v, bool) else ZAMAN_ASIMI_S


def birinci_sorular(asamalar, kumeler, conlar):
    con = {c["id"]: _kirp(c.get("aciklama") or c["id"]) for c in conlar}
    con[CONNECTOR_YOK] = CONNECTOR_YOK_ACIKLAMA
    s = {"needs_method": {"type": "noul", "instructions": SORULAR["needs_method"]},
         "irreversible_or_live": {"type": "noul", "instructions": SORULAR["irreversible_or_live"]},
         "stage": {"type": "choice", "instructions": SORULAR["stage"], "criteria": dict(asamalar)},
         "model_tier": {"type": "choice", "instructions": SORULAR["model_tier"], "criteria": dict(MODEL_KADEMELERI)},
         "complexity": {"type": "score", "instructions": SORULAR["complexity"], "criteria": list(KARMASIKLIK)},
         "connector": {"type": "choice", "instructions": SORULAR["connector"], "criteria": con}}
    if kumeler:
        s["cluster"] = {"type": "choice", "instructions": SORULAR["cluster"],
                        "criteria": {k["ad"]: _kirp(k.get("aciklama") or k["ad"]) for k in kumeler}}
    return s


def aday_listesi(adaylar, secilen_kumeler):
    """Seçilen kümelerin üyeleri (girdi sırasıyla) önde, sonra kalanlar; en çok EN_COK_ADAY. Kırpmada önce "yerel": true adaylar
    (router'ın yerel sıralaması) korunur, kalan yer bu sırayla dolar. Döner: (liste, kırpılan)."""
    sira = [a for a in adaylar if a.get("kume") in secilen_kumeler] + [a for a in adaylar if a.get("kume") not in secilen_kumeler]
    if len(sira) <= EN_COK_ADAY:
        return sira, 0
    tut = {id(a) for a in [a for a in adaylar if a.get("yerel") is True][:EN_COK_ADAY]}
    for a in sira:
        if len(tut) >= EN_COK_ADAY:
            break
        tut.add(id(a))
    return [a for a in sira if id(a) in tut], len(sira) - EN_COK_ADAY


def aday_metni(a):
    ad = str(a.get("ad") or a["id"])
    tur = str(a.get("tur") or "")
    return _kirp(f"{ad}{' (' + tur + ')' if tur else ''}: {a.get('aciklama') or ''}", ACIKLAMA_SINIRI + 60)


def siralama(cevap, menu):
    """Choice yanıtı → [(id, p)], olasılık azalan, eşitlikte ad. Menü dışı adlar düşer (yanıt gövdesi güvenilir değil)."""
    cevap = cevap if isinstance(cevap, dict) else {}
    olas = cevap.get("probabilities") if isinstance(cevap.get("probabilities"), dict) else {}
    cift = []
    for k, v in olas.items():
        if k in menu:
            try:
                cift.append((k, float(v)))
            except (TypeError, ValueError):
                pass
    cift.sort(key=lambda kv: (-kv[1], kv[0]))
    if not cift and cevap.get("choice") in menu:
        cift = [(cevap["choice"], None)]
    return cift


def noul(cevap):
    try:
        v = float((cevap or {}).get("noul"))
    except (TypeError, ValueError, AttributeError):
        return None
    return min(max(v, 0.0), 1.0)


def karmasiklik(cevap):
    """Score yanıtı 0 tabanlı (score = Σ seviye × olasılık); çıktı 1-5."""
    cevap = cevap if isinstance(cevap, dict) else {}
    s = cevap.get("score")
    if not isinstance(s, (int, float)) or isinstance(s, bool):
        olas = cevap.get("probabilities") if isinstance(cevap.get("probabilities"), dict) else {}
        try:
            s = max(((int(k), float(v)) for k, v in olas.items()), key=lambda kv: kv[1])[0]
        except (ValueError, TypeError):
            return None
    return int(min(max(round(float(s)) + 1, 1), len(KARMASIKLIK)))


def _p(v):
    return None if v is None else round(v, 4)


def usd_sayac(dz, gun, ekle, tavan, rezerve=False):
    """usd-sayac.json {"gun", "usd", "ay", "ay_usd"}: jev_hook.sayac_ekle deseni (flock, O_NOFOLLOW, 0600). ekle=0 yalnız okur.
    ay gun'un ilk 7 karakteri; eski {"gun", "usd"} kaydında ay_usd 0 sayılır. rezerve=True: aynı kilit altında oku-karşılaştır-ekle;
    tavan doluysa yazmadan (u, True, ay_u). Döner: (bugünkü usd, dolu mu, bu ayki usd)."""
    import fcntl
    ay = gun[:7]
    os.makedirs(dz, mode=0o700, exist_ok=True)
    fd = os.open(os.path.join(dz, "usd-sayac.json"), os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            veri = json.loads(os.read(fd, 4096).decode("utf-8") or "{}")
        except ValueError:
            veri = {}
        veri = veri if isinstance(veri, dict) else {}
        try:
            u = float(veri.get("usd", 0)) if veri.get("gun") == gun else 0.0
        except (TypeError, ValueError):
            u = 0.0
        try:
            ay_u = float(veri.get("ay_usd", 0)) if veri.get("ay") == ay else 0.0
        except (TypeError, ValueError):
            ay_u = 0.0
        if rezerve and u >= tavan:
            return u, True, ay_u
        if ekle:
            u, ay_u = max(0.0, u + ekle), max(0.0, ay_u + ekle)
            os.lseek(fd, 0, 0)
            os.ftruncate(fd, 0)
            os.write(fd, json.dumps({"gun": gun, "usd": round(u, 10), "ay": ay, "ay_usd": round(ay_u, 10)}).encode("utf-8"))
        return u, (False if rezerve else u >= tavan), ay_u
    finally:
        os.close(fd)


def aylik_butce(env, ay_usd):
    """profile.budget_month (vendored _am_profile.py) eski bütçe dosyası + sayacın ay_usd'si. Okuyucu yüklenemezse ya da
    hata verirse level unknown: fail-open (günlük tavan kalır)."""
    try:
        P = hook_mod().profil_okuyucu()
        return P.budget_month(P.load(env), env, jev_usd=ay_usd)
    except Exception:
        return {"level": "unknown", "pct": None}


class TavanDolu(Exception):
    pass


class Sayac:
    """Her istekten önce tahmini maliyeti ayırır, yanıttan sonra API usage ile düzeltir; token ve istek sayar."""

    def __init__(self, ic, dz, gun, tavan, izle):
        self.ic, self.dz, self.gun, self.tavan, self.izle = ic, dz, gun, tavan, izle

    def ask(self, state, questions, *, model, timeout):
        tahmin = len(json.dumps({"state": state, "questions": questions}, ensure_ascii=False)) // 4
        ayrilan = tahmin * FIYAT_GIRDI_USD_M / 1e6
        if usd_sayac(self.dz, self.gun, ayrilan, self.tavan, rezerve=True)[1]:
            raise TavanDolu()
        self.izle["istek"] += 1
        self.izle["tahmin"].append(tahmin)
        self.izle["tokens"] += tahmin  # yanıt gelmezse (zaman aşımı, hata) tahmin geçerli
        yanit = self.ic.ask(state, questions, model=model, timeout=timeout)
        if isinstance(yanit, dict) and isinstance(yanit.get("model"), str) and yanit["model"]:
            self.izle["yanit_model"] = yanit["model"][:40]
        u = (yanit or {}).get("usage") if isinstance(yanit, dict) else None
        try:
            gercek = int((u or {}).get("input_tokens") or 0)
        except (TypeError, ValueError):
            gercek = 0
        if gercek > 0:
            self.izle["api_usage"] = True
            self.izle["tokens"] += gercek - tahmin
            usd_sayac(self.dz, self.gun, (gercek - tahmin) * FIYAT_GIRDI_USD_M / 1e6, self.tavan)
        return yanit if isinstance(yanit, dict) else {}


def _guvenli_neden(e, istem):
    """Hata metni: yalnız JevError metni (durum kodu ya da istisna türü) ve tür adı; istem parçası geçerse silinir."""
    ad = type(e).__name__
    m = f"error: {ad}: {str(e)[:120]}" if ad == "JevError" else f"error: {ad}"
    return m.replace(istem, "<istem>") if istem else m


def istem_sha(metin):
    return hashlib.sha256(" ".join(unicodedata.normalize("NFC", metin[:EN_UZUN_ISTEM]).split()).casefold().encode("utf-8")).hexdigest()


def repo_koku(yer):
    p = os.path.realpath(yer)
    while not os.path.exists(os.path.join(p, ".git")):
        ust = os.path.dirname(p)
        if ust == p:
            return None
        p = ust
    return p


_HELD_OUT = {}


def held_out_kumesi(kokler):
    """evals/**/held-out*.jsonl istemlerinin (intent, prompt) istem_sha kümesi; dosya sha'sına göre önbellekli. Okunamayan dosya
    yükselir (sureli_kos error yazar, ağ yok)."""
    kume = set()
    for kok in kokler:
        for yol in sorted(Path(kok, "evals").glob("**/held-out*.jsonl")):
            ham = yol.read_bytes()
            sha = hashlib.sha256(ham).hexdigest()
            if sha not in _HELD_OUT:
                s = set()
                for satir in ham.decode("utf-8", "replace").splitlines():
                    try:
                        v = json.loads(satir)
                    except ValueError:
                        continue
                    for k in ("intent", "prompt") if isinstance(v, dict) else ():
                        if isinstance(v.get(k), str) and v[k].strip():
                            s.add(istem_sha(v[k]))
                _HELD_OUT[sha] = frozenset(s)
            kume |= _HELD_OUT[sha]
    return kume


def held_out_mu(istem, yer):
    kokler = sorted({k for k in (repo_koku(yer), repo_koku(BURASI)) if k})
    return bool(kokler) and istem_sha(istem) in held_out_kumesi(kokler)


def anahtar_oku(env, istemci, izle):
    """Ağ saatinden önce API anahtarı; süresi izle["anahtar_ms"]. Süreç içi istemci ya da AM_JEV_ROUTER_STUB varsa okunmaz (None)."""
    if istemci is not None or env.get("AM_JEV_ROUTER_STUB"):
        return None
    t = time.monotonic()
    try:
        return hook_mod().anahtar_bul(env) or ""
    finally:
        izle["anahtar_ms"] = int((time.monotonic() - t) * 1000)


def sayacli_istemci(b, env, istemci, cikti, izle, istem, yer, anahtar=None):
    """İstemci (anahtar ya da AM_JEV_ROUTER_STUB) ve USD tavanı. Held-out istemde held-out, anahtar yoksa no_key, tavan doluysa cap
    yazar ve None döner. anahtar None ise burada okunur (plan anı), "" okunmuş ama yok demektir."""
    if held_out_mu(istem, yer):
        cikti.update(status="held-out", neden="held-out istem")
        return None
    H = hook_mod()
    if istemci is None:
        stub = env.get("AM_JEV_ROUTER_STUB")
        anahtar = "stub" if stub else (H.anahtar_bul(env) if anahtar is None else anahtar)
        if not anahtar:
            cikti.update(status="no_key", neden="anahtar yok")
            return None
        if stub:
            istemci = H.SahteIstemci(stub)
        else:
            H._vendor()
            from scripts.jev_client import JevClient
            istemci = JevClient(anahtar, base_url=env.get("TYPESAFE_BASE_URL"))
    dz, gun, tavan = H.dizin(env), time.strftime("%Y-%m-%d"), b["gunluk_tavan_usd"]
    bugun, dolu, ay_u = usd_sayac(dz, gun, 0, tavan)
    if dolu:
        cikti.update(status="cap", neden=f"gunluk usd tavani {bugun:.6f}/{tavan:g}")
        return None
    bt = aylik_butce(env, ay_u)
    izle["butce_pct"] = bt.get("pct") if bt.get("level") != "unknown" else None
    if bt.get("level") == "HARD_STOP":
        cikti.update(status="cap", neden=f"aylik butce %{bt['pct']:g}")
        return None
    return Sayac(istemci, dz, gun, tavan, izle)


def isle(istem, adaylar, kumeler, conlar, akis, b, env, istemci, cikti, izle, son, yer, anahtar=None):
    """Thread içinde koşar; cikti ve izle'yi yerinde doldurur (zaman aşımında ana iş parçacığı kısmi sonucu okur)."""
    ist = sayacli_istemci(b, env, istemci, cikti, izle, istem, yer, anahtar)
    if ist is None:
        return
    state = {"request": istem}
    model = b["model"]
    asamalar = asama_sozlugu(env)
    q1 = birinci_sorular(asamalar, kumeler, conlar)
    liste, kesilen = aday_listesi(adaylar, set())
    if kesilen:
        izle["kirpilan"]["adaylar"] = kesilen
    menu = {a["id"]: aday_metni(a) for a in liste}
    if menu:
        q1["candidate"] = {"type": "choice", "instructions": SORULAR["candidate"], "criteria": menu}
    y1 = ist.ask(state, q1, model=model, timeout=max(son - time.monotonic(), MIN_ISTEK_S))
    c1 = y1.get("answers") if isinstance(y1.get("answers"), dict) else {}
    nm = noul(c1.get("needs_method"))
    st = siralama(c1.get("stage"), q1["stage"]["criteria"])
    kl = siralama(c1.get("cluster"), q1["cluster"]["criteria"]) if "cluster" in q1 else []
    mt = siralama(c1.get("model_tier"), MODEL_KADEMELERI)
    cn = siralama(c1.get("connector"), q1["connector"]["criteria"])
    cikti.update(needs_method_p=_p(nm), irreversible_p=_p(noul(c1.get("irreversible_or_live"))),
                 stage=st[0][0] if st else None, stage_p=_p(st[0][1]) if st else None,
                 clusters=[k for k, _ in kl[:KUME_BEAM]], cluster_p=_p(kl[0][1]) if kl else None,
                 model_tier=mt[0][0] if mt else None, model_tier_p=_p(mt[0][1]) if mt else None,
                 complexity=karmasiklik(c1.get("complexity")),
                 connector=(cn[0][0] if cn and cn[0][0] != CONNECTOR_YOK else None),
                 connector_p=_p(cn[0][1]) if cn and cn[0][0] != CONNECTOR_YOK else None,
                 connector_none_p=_p(next((v for k, v in cn if k == CONNECTOR_YOK), None)))
    if nm is None or nm < b["esik_gerekli"]:
        cikti.update(status="ok", neden="yontem gerekmiyor" if nm is not None else "needs_method yaniti yok")
        return
    if not menu:
        cikti.update(status="ok", neden="aday yok")
        return
    sira = siralama(c1.get("candidate"), menu)
    sirali = [k for k, _ in sira] + [k for k in menu if k not in {k for k, _ in sira}]
    cikti.update(status="ok", neden="", jev_siralama=sirali, primary=sira[0][0] if sira else None, p=_p(sira[0][1]) if sira else None,
                 alternatives=[{"id": k, "p": _p(v)} for k, v in sira[1:3]])


def yanit_modeli(izle, b):
    """Günlük alanları: yanıtın kendi model alanı ve istenen modelden farklı mı (takma ad ya da sunucu tarafı değişim)."""
    ym = izle.get("yanit_model")
    return {"yanit_model": ym, "model_farki": bool(ym) and ym != b["model"]}


def gunluk_yaz(env, satir):
    try:
        H = hook_mod()
        H._vendor()
        from pathlib import Path
        from scripts import decision_log
        return decision_log.append(Path(H.dizin(env)) / "engine.jsonl", satir)
    except Exception:
        return False


def baglanti(veri):
    """engine.jsonl satırını route-events ya da toolchain satırına bağlayan alanlar; biçim dışı değer (istem metni dahil) null."""
    v = veri if isinstance(veri, dict) else {}
    uy = lambda k, desen: v[k] if isinstance(v.get(k), str) and re.fullmatch(desen, v[k]) else None
    return {"decision_id": uy("decision_id", r"(tc-)?[0-9a-f]{1,32}(-[0-9a-f]{1,16}-[0-9]{1,12})?"),
            "route_prompt_hash": uy("route_prompt_hash", r"[0-9a-f]{16}")}


def konum(veri, cwd):
    return cwd or (veri.get("cwd") if isinstance(veri, dict) and isinstance(veri.get("cwd"), str) else None) or os.getcwd()


def kapi_nedeni(b, env, veri, cwd):
    """Ağdan önceki ortak kapı: kill-switch ya da bayrak kapalı, yalıtım listesi yok, cwd yalıtılmış (izole_ok true değilse),
    cwd bir şirketin restricted_paths glob'u altında (izole_ok açmaz).
    Döner: skip nedeni ya da None."""
    H = hook_mod()
    if H.kapatildi(env) or b.get("on") is not True:
        return "kapali"
    liste = H.yalitim_listesi(env)
    yer = konum(veri, cwd)
    if liste is None:
        return "yalitim listesi yok"
    if H.yalitik(yer, liste) and not H.izole_izinli(b):
        return "izole"
    P = H.profil_okuyucu()
    if P is None or P.restricted_path(yer, env) is not None:
        return "kisitli yol"
    return None


def sureli_kos(fonk, son, is_cikti, istem):
    """fonk'u iş parçacığında son anına kadar koşar; TavanDolu cap, diğer istisnalar error (istem metni silinir).
    Döner: bitti mi (bitmediyse iş parçacığı _ASILI'ya girer, main beklemeden çıkar)."""
    kutu = {}

    def calis():
        try:
            fonk()
        except TavanDolu:
            is_cikti.update(status="cap", neden="gunluk usd tavani doldu")
        except Exception as e:  # fail-open: router yerel çıktıya düşer
            is_cikti.update(status="error", neden=_guvenli_neden(e, istem))
        kutu["bitti"] = True

    is_ = threading.Thread(target=calis, daemon=True)
    is_.start()
    is_.join(max(0.0, son - time.monotonic()))
    if not kutu.get("bitti"):
        _ASILI.append(is_)
        return False
    return True


def yonlendir(veri, env=None, istemci=None, cwd=None, t0=None):
    """route alt komutu. Döner: çıktı nesnesi. istemci verilirse (test) anahtar aranmaz."""
    t0 = time.monotonic() if t0 is None else t0
    env = os.environ if env is None else env
    b = ayarlar(env)
    qh = soru_hash(b)
    cikti = bos_cikti(b, qh)
    H = hook_mod()
    kapi = kapi_nedeni(b, env, veri, cwd)
    if kapi:
        cikti.update(status="skip", neden=kapi)
        return cikti
    try:
        istem, adaylar, kumeler, conlar, akis, kirpilan = girdiyi_duzenle(veri)
    except ValueError as e:
        cikti.update(status="error", neden=f"girdi: {e}", latency_ms=int((time.monotonic() - t0) * 1000))
        return cikti
    cikti["archetype"] = akis.get("archetype") if isinstance(akis.get("archetype"), str) else None
    izle = {"istek": 0, "tahmin": [], "tokens": 0, "api_usage": False, "kirpilan": dict(kirpilan), "butce_pct": None,
            "yanit_model": None, "anahtar_ms": None}
    anahtar = anahtar_oku(env, istemci, izle)
    son = time.monotonic() + zaman_asimi(veri)
    is_cikti = dict(cikti)
    if sureli_kos(lambda: isle(istem, adaylar, kumeler, conlar, akis, b, env, istemci, is_cikti, izle, son, konum(veri, cwd), anahtar),
                  son, is_cikti, istem):
        cikti = is_cikti
    else:
        cikti = dict(is_cikti)
        cikti.update(status="timeout", neden=f"duvar saati {zaman_asimi(veri):g} sn asildi", primary=None, p=None, alternatives=[],
                     jev_siralama=[])
    tokens = izle["tokens"]
    cikti.update(istek_sayisi=izle["istek"], input_tokens=tokens, usd=round(tokens * FIYAT_GIRDI_USD_M / 1e6, 10),
                 latency_ms=int((time.monotonic() - t0) * 1000))
    cikti["neden"] = str(cikti.get("neden") or "").replace(istem, "<istem>")
    gunluk_yaz(env, {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": cikti["status"], "neden": cikti["neden"],
                     "model": cikti["model"], "question_hash": qh, "prompt_hash": H.prompt_hash(istem), "prompt_chars": len(istem),
                     **baglanti(veri), "n_aday": len(adaylar), "n_kume": len(kumeler), "n_connector": len(conlar), "kirpilan": izle["kirpilan"],
                     "istek_sayisi": cikti["istek_sayisi"], "tahmini_token": list(izle["tahmin"]), "input_tokens": tokens,
                     "token_kaynak": "api" if izle["api_usage"] else ("tahmin" if izle["istek"] else None), "usd": cikti["usd"],
                     "butce_pct": izle["butce_pct"], "latency_ms": cikti["latency_ms"], "anahtar_ms": izle["anahtar_ms"],
                     "stage": cikti["stage"], "clusters": cikti["clusters"],
                     "needs_method_p": cikti["needs_method_p"], "irreversible_p": cikti["irreversible_p"], "model_tier": cikti["model_tier"],
                     "complexity": cikti["complexity"], "connector": cikti["connector"], "primary": cikti["primary"], "p": cikti["p"],
                     "jev_siralama": cikti["jev_siralama"], "stage_p": cikti["stage_p"], "cluster_p": cikti["cluster_p"],
                     "connector_p": cikti["connector_p"], "connector_none_p": cikti["connector_none_p"], **yanit_modeli(izle, b)})
    return cikti


# ---- plan anı (sözleşme J) ----------------------------------------------------------------------------------------
def plan_bos_cikti(b, qh, status="error", neden=""):
    return {"status": status, "asamalar": [], "archetype": None, "question_hash": qh, "latency_ms": 0, "input_tokens": 0, "usd": 0,
            "istek_sayisi": 0, "model": b["model"], "neden": neden}


def plan_girdisi(veri):
    """Döner: (hedef, asamalar [{asama, amac, adaylar}], kume açıklamaları {ad: metin}, connectorler, akis, kirpilan) ya da ValueError."""
    if not isinstance(veri, dict):
        raise ValueError("girdi nesne değil")
    hedef = veri.get("hedef")
    if not isinstance(hedef, str) or not hedef.strip():
        raise ValueError("hedef yok")
    kirpilan = {}
    if len(hedef) > EN_UZUN_ISTEM:
        kirpilan["hedef_karakter"] = len(hedef) - EN_UZUN_ISTEM
        hedef = hedef[:EN_UZUN_ISTEM]
    asamalar, gorulen = [], set()
    for a in veri.get("asamalar") or []:
        if not isinstance(a, dict) or not isinstance(a.get("asama"), str) or not re.fullmatch(r"[a-z0-9-]{1,40}", a["asama"]) \
                or a["asama"] in gorulen:
            continue
        gorulen.add(a["asama"])
        adaylar, ids = [], set()
        for x in a.get("adaylar") or []:
            if isinstance(x, dict) and isinstance(x.get("id"), str) and x["id"].strip() and x["id"] not in ids:
                ids.add(x["id"])
                adaylar.append(x)
        if len(adaylar) > PLAN_EN_COK_ADAY:
            kirpilan["adaylar"] = kirpilan.get("adaylar", 0) + len(adaylar) - PLAN_EN_COK_ADAY
            adaylar = adaylar[:PLAN_EN_COK_ADAY]
        if adaylar:
            asamalar.append({"asama": a["asama"], "amac": _kirp(a.get("amac") or a["asama"], 160), "adaylar": adaylar})
    if not asamalar:
        raise ValueError("asama yok")
    if len(asamalar) > PLAN_EN_COK_ASAMA:
        kirpilan["asamalar"] = len(asamalar) - PLAN_EN_COK_ASAMA
        asamalar = asamalar[:PLAN_EN_COK_ASAMA]
    kumeler = {}
    for k in veri.get("kumeler") or []:
        if isinstance(k, dict) and isinstance(k.get("ad"), str) and k["ad"].strip() and k["ad"] not in kumeler:
            kumeler[k["ad"]] = _kirp(k.get("aciklama") or k["ad"])
    conlar, gorulen = [], set()
    for c in veri.get("connectorler") or []:
        if isinstance(c, dict) and isinstance(c.get("id"), str) and c["id"].strip() and c["id"] != CONNECTOR_YOK and c["id"] not in gorulen:
            gorulen.add(c["id"])
            conlar.append(c)
    if len(conlar) > PLAN_EN_COK_CONNECTOR:
        kirpilan["connectorler"] = len(conlar) - PLAN_EN_COK_CONNECTOR
        conlar = conlar[:PLAN_EN_COK_CONNECTOR]
    akis = veri.get("flow") if isinstance(veri.get("flow"), dict) else {}
    return hedef, asamalar, kumeler, conlar, akis, kirpilan


def plan_zaman_asimi(veri):
    v = veri.get("zaman_asimi_s") if isinstance(veri, dict) else None
    return min(max(float(v), 0.1), PLAN_ZAMAN_ASIMI_S) if isinstance(v, (int, float)) and not isinstance(v, bool) else PLAN_ZAMAN_ASIMI_S


def plan_sorulari(asamalar, kumeler, conlar):
    """Aşama başına paralel Choice'lar; anahtar <aşama>__<soru>. Menüler: {menü adı: {seçenek: metin}}."""
    con = {c["id"]: _kirp(c.get("aciklama") or c["id"], PLAN_CONNECTOR_ACIKLAMA) for c in conlar}
    s = {}
    for a in asamalar:
        f = {"asama": a["asama"], "amac": a["amac"]}
        s[f"{a['asama']}__yontem"] = {"type": "choice", "instructions": PLAN_SORULAR["yontem"].format(**f),
                                      "criteria": {x["id"]: aday_metni(x) for x in a["adaylar"]}}
        km = []
        for x in a["adaylar"]:
            k = x.get("kume")
            if isinstance(k, str) and k.strip() and k not in km:
                km.append(k)
        if len(km) >= 2:
            s[f"{a['asama']}__kume"] = {"type": "choice", "instructions": PLAN_SORULAR["kume"].format(**f),
                                        "criteria": {k: kumeler.get(k) or k for k in km}}
        if con:
            s[f"{a['asama']}__connector"] = {"type": "choice", "instructions": PLAN_SORULAR["connector"].format(**f),
                                             "criteria": {**con, CONNECTOR_YOK: CONNECTOR_YOK_ACIKLAMA}}
        s[f"{a['asama']}__model_tier"] = {"type": "choice", "instructions": PLAN_SORULAR["model_tier"].format(**f),
                                          "criteria": dict(MODEL_KADEMELERI)}
    return s


def plan_isle(hedef, asamalar, kumeler, conlar, akis, b, env, istemci, cikti, izle, son, yer):
    ist = sayacli_istemci(b, env, istemci, cikti, izle, hedef, yer)
    if ist is None:
        return
    state = {"request": hedef}
    if isinstance(akis.get("archetype"), str) and akis["archetype"]:
        state["archetype"] = akis["archetype"]
    q = plan_sorulari(asamalar, kumeler, conlar)
    y = ist.ask(state, q, model=b["model"], timeout=max(son - time.monotonic(), MIN_ISTEK_S))
    c = y.get("answers") if isinstance(y.get("answers"), dict) else {}
    sonuc = []
    for a in asamalar:
        st = a["asama"]
        sira = siralama(c.get(f"{st}__yontem"), q[f"{st}__yontem"]["criteria"])
        kl = siralama(c.get(f"{st}__kume"), q[f"{st}__kume"]["criteria"]) if f"{st}__kume" in q else []
        cn = siralama(c.get(f"{st}__connector"), q[f"{st}__connector"]["criteria"]) if f"{st}__connector" in q else []
        mt = siralama(c.get(f"{st}__model_tier"), MODEL_KADEMELERI)
        sonuc.append({"asama": st, "siralama": [{"id": k, "p": _p(v)} for k, v in sira], "kume": kl[0][0] if kl else None,
                      "connector": cn[0][0] if cn and cn[0][0] != CONNECTOR_YOK else None,
                      "model_tier": mt[0][0] if mt else None, "model_tier_p": _p(mt[0][1]) if mt else None})
    cikti.update(status="ok", neden="", asamalar=sonuc)


def planla(veri, env=None, istemci=None, cwd=None, t0=None):
    """plan alt komutu. Döner: çıktı nesnesi. istemci verilirse (test) anahtar aranmaz."""
    t0 = time.monotonic() if t0 is None else t0
    env = os.environ if env is None else env
    b = ayarlar(env)
    qh = plan_soru_hash(b)
    cikti = plan_bos_cikti(b, qh)
    H = hook_mod()
    kapi = kapi_nedeni(b, env, veri, cwd) or (None if b.get("plan") is True else "plan kapali")
    if kapi:
        cikti.update(status="skip", neden=kapi)
        return cikti
    try:
        hedef, asamalar, kumeler, conlar, akis, kirpilan = plan_girdisi(veri)
    except ValueError as e:
        cikti.update(status="error", neden=f"girdi: {e}", latency_ms=int((time.monotonic() - t0) * 1000))
        return cikti
    cikti["archetype"] = akis.get("archetype") if isinstance(akis.get("archetype"), str) else None
    son = t0 + plan_zaman_asimi(veri)
    izle = {"istek": 0, "tahmin": [], "tokens": 0, "api_usage": False, "kirpilan": dict(kirpilan), "butce_pct": None,
            "yanit_model": None}
    is_cikti = dict(cikti)
    if sureli_kos(lambda: plan_isle(hedef, asamalar, kumeler, conlar, akis, b, env, istemci, is_cikti, izle, son, konum(veri, cwd)), son,
                  is_cikti, hedef):
        cikti = is_cikti
    else:
        cikti = dict(is_cikti)
        cikti.update(status="timeout", neden=f"duvar saati {plan_zaman_asimi(veri):g} sn asildi", asamalar=[])
    tokens = izle["tokens"]
    cikti.update(istek_sayisi=izle["istek"], input_tokens=tokens, usd=round(tokens * FIYAT_GIRDI_USD_M / 1e6, 10),
                 latency_ms=int((time.monotonic() - t0) * 1000))
    cikti["neden"] = str(cikti.get("neden") or "").replace(hedef, "<istem>")
    gunluk_yaz(env, {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "komut": "plan", "status": cikti["status"],
                     "neden": cikti["neden"], "model": cikti["model"], "question_hash": qh, "prompt_hash": H.prompt_hash(hedef),
                     "prompt_chars": len(hedef), **baglanti(veri), "n_asama": len(asamalar), "n_aday": sum(len(a["adaylar"]) for a in asamalar),
                     "n_connector": len(conlar), "kirpilan": izle["kirpilan"], "istek_sayisi": cikti["istek_sayisi"],
                     "tahmini_token": list(izle["tahmin"]), "input_tokens": tokens,
                     "token_kaynak": "api" if izle["api_usage"] else ("tahmin" if izle["istek"] else None), "usd": cikti["usd"],
                     "butce_pct": izle["butce_pct"], "latency_ms": cikti["latency_ms"],
                     "asamalar": [{"asama": a["asama"], "birincil": (a["siralama"] or [{}])[0].get("id"),
                                   "p": (a["siralama"] or [{}])[0].get("p"), "model_tier": a["model_tier"]} for a in cikti["asamalar"]],
                     **yanit_modeli(izle, b)})
    return cikti


_ASILI = []


def main(argv=None):
    t0 = time.monotonic()
    argv = sys.argv[1:] if argv is None else argv
    komut = argv[0] if argv else ""
    if komut in ("route", "plan"):
        try:
            ham = sys.stdin.read()
            try:
                veri = json.loads(ham)
            except ValueError:
                veri = None
            if veri is None:
                b = ayarlar(os.environ)
                cikti = (bos_cikti(b, soru_hash(b), "error", "girdi: JSON degil") if komut == "route"
                         else plan_bos_cikti(b, plan_soru_hash(b), "error", "girdi: JSON degil"))
            else:
                cikti = yonlendir(veri, t0=t0) if komut == "route" else planla(veri, t0=t0)
        except Exception as e:
            cikti = {"status": "error", "neden": f"error: {type(e).__name__}"}
    else:
        cikti = {"status": "error", "neden": "bilinmeyen komut (route | plan)"}
    sys.stdout.write(json.dumps(cikti, ensure_ascii=False) + "\n")
    sys.stdout.flush()
    if _ASILI:  # süresi dolan istek iş parçacığı beklenmez
        os._exit(0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
