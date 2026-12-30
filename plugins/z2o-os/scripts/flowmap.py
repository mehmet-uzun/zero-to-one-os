#!/usr/bin/env python3
"""Akış haritası (flowmap): ürün ve büyüme aşamaları, arketipler, slot bağları, alias ve alarm eşlemesi.

Kaynak router/flowmap.json; appbuilder tool-map şemasının core'a genelleştirilmiş hali. Sözlük (sozluk alanı) tek
kaynaktır. Slot kimlikleri router/index.json anahtar biçimindedir (router.py anahtar(): z2o-os:<ad>,
z2o-commands:<ad>, eklenti öneki). Yalnız stdlib, Python 3.9.

Katmanlar (appbuilder toolmap çözüm sırası): overlay > profil > varsayılan. Overlay
<MASTER_LOCAL_DIR ya da ~/.claude/master-local>/flowmap.local.json, profil katmanı profile.py "flowmap" anahtarı.
İkisi de aynı biçimde: {"asamalar"|"buyume": {<aşama>: {"mod": prepend|replace|append, "slotlar": [...]}},
"alias": {...}, "arketip_tetikleri"|"asama_tetikleri"|"buyume_tetikleri"|"bindirme_tetikleri": {<etiket>: {tr, en}}}.
Okunamayan ya da geçersiz katman atlanır, uyarı load() sonucunun "_uyarilar" alanına düşer.

API: load(path=None, env=None, profil=None), classify(text, fm=None), slots(fm, stage, archetype, growth, overlays,
detay), alias(name, fm=None), check(fm, ids=None, kumeler=None); appbuilder toolmap.py için katmanla, secim,
overlay_oku.

CLI:
  check [--json] [--path P] [--index P]     şema, sözlük, indeks kimlikleri; 0 hata = exit 0, hata = exit 1
  classify "<metin>" [--json] [--path P]
  slots [--stage X] [--archetype Y] [--growth Z] [--overlay B ...] [--json] [--path P]
  alias AD [--path P]
  alarm "<alarm satırı>" [--json] [--path P]  {alarm, asama, birincil, plan_komutu, skor}; eşleşme yoksa exit 1
Kullanım hatası exit 2.
"""
import copy, importlib.util, json, os, re, shlex, sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
VARSAYILAN = KOK / "router" / "flowmap.json"
INDEKS = KOK / "router" / "index.json"
OVERLAY_ADI = "flowmap.local.json"
MODLAR = ("prepend", "replace", "append")
HATLAR = ("appbuilder", "gamedev", "founder", "genel")
KADEMELER = ("fast", "balanced", "deep")
SOZLUK_ALANLARI = ("asamalar", "buyume_asamalari", "arketipler", "bindirmeler")
SLOT_ALANLARI = ("rol", "birincil", "alternatifler", "connector", "model_kademe")
KATMAN_ALANLARI = ("schema_version", "asamalar", "buyume", "alias", "arketip_tetikleri", "asama_tetikleri",
                   "buyume_tetikleri", "bindirme_tetikleri")
AD_RE = re.compile(r"^[a-z][a-z0-9-]*$")
SADE = str.maketrans({"ı": "i", "İ": "i", "I": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g", "ü": "u", "Ü": "u",
                      "ö": "o", "Ö": "o", "ç": "c", "Ç": "c", "â": "a", "î": "i", "û": "u", "\u0307": None})
_ONBELLEK = {}


# ---- kimlik ve indeks -----------------------------------------------------------------------------------------
def anahtar(b):
    """router.py anahtar() ile aynı: tam ad; native girdi tam adını taşır; repo girdisi plugin önekini alır."""
    if b.get("tam"):
        return b["tam"]
    if b.get("kaynak") == "native":
        return b["ad"]
    on = "z2o-commands" if b.get("tur") == "command" else (b.get("plugin") or "z2o-os")
    return "%s:%s" % (on, b["ad"])


def indeks_oku(yol=INDEKS):
    """(kimlikler, kümeler) kümeleri."""
    belgeler = json.loads(Path(yol).read_text(encoding="utf-8"))["belgeler"]
    return {anahtar(b) for b in belgeler}, {b.get("kume") for b in belgeler if b.get("kume")}


def indeks_kimlikleri(yol=INDEKS):
    return indeks_oku(yol)[0]


# ---- katmanlar (appbuilder toolmap ile ortak) ------------------------------------------------------------------
def katmanla(ust, alt, mod="prepend"):
    """Üst katmanı alta ekler: prepend üst+alt, replace yalnız üst, append alt+üst."""
    if mod == "replace":
        return list(ust)
    return list(alt) + list(ust) if mod == "append" else list(ust) + list(alt)


def secim(adaylar):
    """İlk erişilebilir ve destek rolünde olmayan adayın sırası; yoksa None."""
    for i, c in enumerate(adaylar):
        if c.get("erisim") == "ok" and c.get("rol") != "destek":
            return i
    return None


def overlay_oku(yol):
    """(veri ya da None, hata ya da None). Olmayan dosya overlay yok demektir (None, None)."""
    if not yol:
        return None, None
    p = Path(yol)
    if not p.exists():
        return None, None
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f), None
    except (OSError, ValueError) as e:
        return None, "%s: ayristirilamadi (%s)" % (p, e.__class__.__name__)


def yerel_dizin(env=None):
    e = os.environ if env is None else env
    if e.get("MASTER_LOCAL_DIR"):
        return Path(e["MASTER_LOCAL_DIR"])
    return Path(e.get("HOME") or os.path.expanduser("~")) / ".claude" / "master-local"


def _profil_katmani(env):
    """profile.py çözülmüş profilinin "flowmap" alanı; yüklenemezse ya da yoksa None (fail-open)."""
    try:
        spec = importlib.util.spec_from_file_location("am_profile_flowmap", str(Path(__file__).resolve().parent / "profile.py"))
        P = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(P)
        v = P.load(dict(os.environ if env is None else env)).get("flowmap")
        return v if isinstance(v, dict) else None
    except Exception:
        return None


def _tetik_listesi(v):
    return isinstance(v, dict) and all(isinstance(v.get(d, []), list) and all(isinstance(x, str) for x in v.get(d, []))
                                       for d in ("tr", "en"))


def _katman_uygula(fm, katman, kaynak, uyarilar):
    if not isinstance(katman, dict):
        uyarilar.append("%s: ust duzey nesne olmali" % kaynak)
        return
    for k in katman:
        if k not in KATMAN_ALANLARI and not k.startswith("_"):
            uyarilar.append("%s: bilinmeyen ust anahtar '%s'" % (kaynak, k))
    for bolum in ("asamalar", "buyume"):
        for st, e in (katman.get(bolum) or {}).items():
            w = "%s %s %s" % (kaynak, bolum, st)
            if st not in fm.get(bolum, {}):
                uyarilar.append("%s: bilinmeyen asama, atlandi" % w)
                continue
            sl = e.get("slotlar") if isinstance(e, dict) else None
            mod = e.get("mod", "prepend") if isinstance(e, dict) else None
            if mod not in MODLAR or not isinstance(sl, list) or not all(isinstance(s, dict) and isinstance(s.get("birincil"), str) for s in sl):
                uyarilar.append("%s: mod %s ve slotlar [{birincil, ...}] olmali, atlandi" % (w, "/".join(MODLAR)))
                continue
            fm[bolum][st]["slotlar"] = katmanla(sl, fm[bolum][st].get("slotlar") or [], mod)
    al = katman.get("alias")
    if al is not None:
        if isinstance(al, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in al.items()):
            fm.setdefault("alias", {}).update(al)
        else:
            uyarilar.append("%s alias: {ad: kimlik} olmali, atlandi" % kaynak)
    for anah, hedef in (("arketip_tetikleri", "arketipler"), ("asama_tetikleri", "asama_tetikleri"),
                        ("buyume_tetikleri", "buyume_tetikleri"), ("bindirme_tetikleri", "bindirme_tetikleri")):
        for et, v in (katman.get(anah) or {}).items():
            w = "%s %s %s" % (kaynak, anah, et)
            yer = fm.get(hedef, {}).get(et)
            if yer is None or not _tetik_listesi(v):
                uyarilar.append("%s: bilinmeyen etiket ya da {tr: [], en: []} degil, atlandi" % w)
                continue
            if hedef == "arketipler":
                yer = yer.setdefault("tetikler", {})
            for d in ("tr", "en"):
                yer[d] = list(v.get(d, [])) + list(yer.get(d, []))


def load(path=None, env=None, profil=None):
    """Varsayılan harita + profil katmanı + overlay; "_uyarilar" atlanan katman girdilerini taşır.
    profil verilmezse profile.py'den okunur."""
    e = os.environ if env is None else env
    with open(path or VARSAYILAN, encoding="utf-8") as f:
        fm = copy.deepcopy(json.load(f))
    uyarilar = []
    pk = _profil_katmani(e) if profil is None else profil
    if pk:
        _katman_uygula(fm, pk, "profil flowmap", uyarilar)
    oy = yerel_dizin(e) / OVERLAY_ADI
    ov, hata = overlay_oku(oy)
    if hata:
        uyarilar.append("overlay okunamadi: %s" % hata)
    elif ov is not None:
        _katman_uygula(fm, ov, str(oy), uyarilar)
    fm["_uyarilar"] = uyarilar
    fm["_overlay"] = str(oy) if ov is not None or hata else None
    return fm


def _varsayilan():
    if "fm" not in _ONBELLEK:
        _ONBELLEK["fm"] = load()
    return _ONBELLEK["fm"]


# ---- sınıflandırma --------------------------------------------------------------------------------------------
def sadele(metin):
    return (metin or "").translate(SADE).lower()


def _agirliklar(metin, etiketler):
    """{etiket: ağırlık}. Uzun tetik önce yer kapar; kapanmış aralığın içindeki kısa eşleşme sayılmaz (ajans ve ajan,
    a/b testi ve a/b test). Ağırlık tetiğin sözcük sayısıdır; aynı tetiğin tekrarı bir kez sayılır (brief'teki "npm test"
    satırları aşamayı test yapmaz). 3 karakter ve altı tetik tam sözcük ister; uzunlar sözcük başında önek olarak eşleşir
    (Türkçe ekler)."""
    adaylar = []
    for et, tetikler in etiketler:
        for t in sorted({sadele(x).strip() for x in tetikler if x and x.strip()}):
            son = r"(?![a-z0-9])" if len(t) <= 3 else ""
            for m in re.finditer(r"(?<![a-z0-9])" + re.escape(t) + son, metin):
                adaylar.append((-len(t), m.start(), m.end(), et, len(t.split()), t))
    adaylar.sort()
    alinan, sayilan, sonuc = [], set(), {}
    for _, bas, son, et, w, t in adaylar:
        if any(bas >= a and son <= b for a, b in alinan):
            continue
        alinan.append((bas, son))
        if (et, t) not in sayilan:
            sayilan.add((et, t))
            sonuc[et] = sonuc.get(et, 0) + w
    return sonuc


def _kazanan(agirlik, sira):
    en = None
    for et in sira:
        if agirlik.get(et, 0) > (agirlik.get(en, 0) if en else 0):
            en = et
    return en


def classify(text, fm=None):
    """{"stage", "growth", "archetype", "overlays", "score"}: tetik sözcükleriyle, deterministik. score 0-1."""
    fm = fm or _varsayilan()
    soz = fm["sozluk"]
    metin = sadele(text)
    st = _agirliklar(metin, [(a, (fm.get("asama_tetikleri", {}).get(a) or {}).get("tr", []) +
                              (fm.get("asama_tetikleri", {}).get(a) or {}).get("en", [])) for a in soz["asamalar"]])
    gr = _agirliklar(metin, [(a, (fm.get("buyume_tetikleri", {}).get(a) or {}).get("tr", []) +
                              (fm.get("buyume_tetikleri", {}).get(a) or {}).get("en", [])) for a in soz["buyume_asamalari"]])
    ar = _agirliklar(metin, [(a, ((fm.get("arketipler", {}).get(a) or {}).get("tetikler") or {}).get("tr", []) +
                              ((fm.get("arketipler", {}).get(a) or {}).get("tetikler") or {}).get("en", []))
                             for a in soz["arketipler"]])
    bi = _agirliklar(metin, [(a, (fm.get("bindirme_tetikleri", {}).get(a) or {}).get("tr", []) +
                              (fm.get("bindirme_tetikleri", {}).get(a) or {}).get("en", [])) for a in soz["bindirmeler"]])
    stage, growth, arch = _kazanan(st, soz["asamalar"]), _kazanan(gr, soz["buyume_asamalari"]), _kazanan(ar, soz["arketipler"])
    overlays = [b for b in soz["bindirmeler"] if bi.get(b)]
    w = st.get(stage, 0) + gr.get(growth, 0) + ar.get(arch, 0) + sum(bi[b] for b in overlays)
    return {"stage": stage, "growth": growth, "archetype": arch, "overlays": overlays,
            "score": round(w / (w + 1.0), 3) if w else 0.0}


# ---- slotlar ve alias -----------------------------------------------------------------------------------------
def slots(fm, stage=None, archetype=None, growth=None, overlays=(), detay=False):
    """Slot bağlarının sıralı kimlik listesi: bindirme, aşama (önce arketip slotu, sonra genel), büyüme aşaması.
    detay=True slot nesnelerini döndürür. Tekrarlar ilk konumda kalır."""
    sirali = []
    for b in overlays or ():
        sirali.extend((fm.get("bindirme_slotlari") or {}).get(b) or [])
    for bolum, ad in (("asamalar", stage), ("buyume", growth)):
        e = (fm.get(bolum) or {}).get(ad) if ad else None
        if not e:
            continue
        if archetype:
            sirali.extend((e.get("arketip_slotlari") or {}).get(archetype) or [])
        sirali.extend(e.get("slotlar") or [])
    if detay:
        return [copy.deepcopy(s) for s in sirali]
    out = []
    for s in sirali:
        for k in [s.get("birincil")] + list(s.get("alternatifler") or []):
            if k and k not in out:
                out.append(k)
    return out


def alias(name, fm=None):
    """Kanonik kimlik: yerel ikiz adı z2o-os karşılığına iner; tablo dışı ad olduğu gibi döner."""
    fm = fm or _varsayilan()
    ad = (name or "").strip().lstrip("/")
    return (fm.get("alias") or {}).get(ad, ad)


# ---- alarm: operate aşamasına yeniden giriş ----------------------------------------------------------------------
ROUTER = KOK / "scripts" / "router.py"
_DUSUS = ["dusus", "dustu", "gerile", "azal", "drop", "decline", "fell", "lost"]
# alarm_asama kimliği -> terim grupları; her gruptan en az bir terim eşleşmeli. Tabloda olmayan kimlik (ya da girdinin
# kendi "tetikler" alanı yoksa) kimliğin tire ile ayrılmış parçalarına düşer: her parça bir grup.
ALARM_TETIKLERI = {
    "site-health-regresyon": [["site-health", "site health", "site sagligi", "header", "tls", "http-durum", "sitemap",
                               "rest-users", "yazar-sizintisi"],
                              ["regresyon", "regression", "kor nokta", "blind spot", "kesinti", "outage"]],
    "uretim-kesintisi": [["kesinti", "outage", "erisilemiyor", "unreachable", "incident", "olay mudahalesi", "5xx"]],
    "bagimlilik-cve": [["cve", "ghsa", "guvenlik acigi", "vulnerability", "security advisory"]],
    "setup-audit-fail": [["setup-audit", "setup audit", "system-audit", "kurulum denetimi"], ["fail", "basarisiz"]],
    "eval-regresyonu": [["eval", "held-out", "benchmark"], ["regresyon", "regression"] + _DUSUS],
    # Kaynak + konu + düşüş: konu grubu ASO'nun sıralama terimlerini kapsar, kaynak grubu puanı öne geçirir. Yalnız "seo"
    # geçen gelir ya da dönüşüm alarmı konu taşımaz, metrik-dususu'na kalır.
    "organik-trafik-dususu": [["organik trafi", "organic traffic", "google", "seo", "search console", "indeksli sayfa",
                               "indekslenen sayfa", "indexed page", "deindex"],
                              ["trafi", "traffic", "sira", "siralama", "rank", "anahtar kelime", "keyword", "indeks", "index",
                               "deindex", "tiklama", "click", "gosterim", "impression", "gorunurluk", "visibility", "performans",
                               "performance"], _DUSUS],
    "metrik-dususu": [["metrik", "metric", "kpi", "donusum", "conversion", "gelir", "revenue", "retention", "elde tutma",
                       "aktif kullanici"], _DUSUS],
    "aso-sira-dususu": [["aso", "app store", "google play", "play store", "sira", "siralama", "rank", "anahtar kelime", "keyword"], _DUSUS],
    "reklam-verim-dususu": [["reklam", "roas", "cpa", "cpc", "kampanya", "campaign", "paid media", "ad spend"],
                            ["verim", "performance"] + _DUSUS],
}
# Bu terimlerden biri geçen satır o girdiye gitmez: mağaza, sosyal medya ve ücretli reklam trafiği organik web trafiği değildir.
ALARM_DISLAR = {
    "organik-trafik-dususu": ["aso", "app store", "google play", "play store", "uygulama magaza", "instagram", "facebook", "tiktok",
                              "linkedin", "youtube", "twitter", "pinterest", "sosyal medya", "social media", "google ads",
                              "google reklam"],
}
_ALARM_ONEK = re.compile(r"^\s*(?:[-*]\s+)?(?:\[[ xX]\]\s*)?")
_ALARM_SATIRI = re.compile(r"^(\S+) \| ([^|]*?) \| (.*)$")


def _terim_var(metin, terim):
    t = sadele(terim).strip()
    if not t:
        return False
    son = r"(?![a-z0-9])" if len(t) <= 3 else ""
    return re.search(r"(?<![a-z0-9])" + re.escape(t) + son, metin) is not None


def _alarm_gruplari(girdi):
    t = girdi.get("tetikler")
    if isinstance(t, list) and t and all(isinstance(g, list) and g and all(isinstance(x, str) for x in g) for g in t):
        return t
    return ALARM_TETIKLERI.get(girdi["alarm"]) or [[p] for p in girdi["alarm"].split("-") if p]


def alarm(text, fm=None):
    """Alarm satırı (alerts dosyası, site-health bloğu ya da serbest metin) -> alarm_asama girdisi ve plan komutu.
    Her terim grubundan en az bir eşleşme gerekir; skor eşleşen terim sayısı, eşitlikte alarm_asama sırası kazanır.
    Eşleşme yoksa alarm, asama, birincil ve plan_komutu None."""
    fm = fm or _varsayilan()
    temiz = _ALARM_ONEK.sub("", text or "", count=1).strip()
    m = _ALARM_SATIRI.match(temiz)
    if m:
        temiz = "%s: %s" % (m.group(2).strip(), m.group(3).strip())
    metin = sadele(temiz).replace("google play store", "google play")
    en, en_skor = None, 0
    for x in fm.get("alarm_asama") or []:
        if not isinstance(x, dict) or not isinstance(x.get("alarm"), str):
            continue
        if any(_terim_var(metin, t) for t in ALARM_DISLAR.get(x["alarm"], ())):
            continue
        skor = 0
        for grup in _alarm_gruplari(x):
            n = sum(1 for terim in grup if _terim_var(metin, terim))
            if not n:
                skor = 0
                break
            skor += n
        if skor > en_skor:
            en, en_skor = x, skor
    if not en:
        return {"alarm": None, "asama": None, "birincil": None, "plan_komutu": None, "skor": 0}
    hedef = ("alarm %s: %s" % (en["alarm"], temiz))[:200]
    komut = "python3 %s --plan %s --asamalar %s" % (shlex.quote(str(ROUTER)), shlex.quote(hedef), shlex.quote(str(en.get("asama"))))
    return {"alarm": en["alarm"], "asama": en.get("asama"), "birincil": en.get("birincil"), "plan_komutu": komut,
            "skor": en_skor}


# ---- doğrulama ------------------------------------------------------------------------------------------------
def check(fm, ids=None, kumeler=None):
    """Hata listesi: şema, sözlük, sözlük dışı aşama ve arketip, boş zorunlu aşama, indekste olmayan kimlik."""
    if ids is None:
        ids, kumeler = indeks_oku(INDEKS)
    h = []
    if not isinstance(fm, dict):
        return ["flowmap: ust duzey nesne degil"]
    if fm.get("schema_version") != 1:
        h.append("flowmap: schema_version 1 olmali")
    soz = fm.get("sozluk")
    if not isinstance(soz, dict):
        return h + ["sozluk: nesne degil"]
    for k in SOZLUK_ALANLARI:
        v = soz.get(k)
        if not isinstance(v, list) or not v or len(set(v)) != len(v) or not all(isinstance(x, str) and AD_RE.match(x) for x in v):
            h.append("sozluk %s: tekrarsiz [a-z0-9-] ad listesi olmali" % k)
    for k in soz:
        if k not in SOZLUK_ALANLARI:
            h.append("sozluk: bilinmeyen alan '%s'" % k)
    asamalar, buyume = list(soz.get("asamalar") or []), list(soz.get("buyume_asamalari") or [])
    arketipler, bindirmeler = list(soz.get("arketipler") or []), list(soz.get("bindirmeler") or [])
    tum = set(asamalar) | set(buyume)

    def kimlik(x, yer):
        if not isinstance(x, str) or x not in ids:
            h.append("%s: indekste yok: %s" % (yer, x))

    def slot_listesi(sl, yer):
        if not isinstance(sl, list):
            h.append("%s: liste olmali" % yer)
            return
        for i, s in enumerate(sl):
            w = "%s[%d]" % (yer, i)
            if not isinstance(s, dict):
                h.append("%s: nesne olmali" % w)
                continue
            for k in s:
                if k not in SLOT_ALANLARI and not k.startswith("_"):
                    h.append("%s: bilinmeyen alan '%s'" % (w, k))
            if not isinstance(s.get("rol"), str) or not s["rol"].strip():
                h.append("%s: rol bos" % w)
            kimlik(s.get("birincil"), w + " birincil")
            alt = s.get("alternatifler", [])
            if not isinstance(alt, list):
                h.append("%s: alternatifler liste olmali" % w)
            else:
                for a in alt:
                    kimlik(a, w + " alternatif")
            if "model_kademe" in s and s["model_kademe"] not in KADEMELER:
                h.append("%s: model_kademe %s disinda: %s" % (w, "/".join(KADEMELER), s["model_kademe"]))
            c = s.get("connector")
            if c is not None and not (isinstance(c, dict) and isinstance(c.get("id"), str) and c["id"].strip()
                                      and all(c.get(b) in (None, True, False) for b in ("yazma", "ucretli"))
                                      and set(c) <= {"id", "yazma", "ucretli"}):
                h.append("%s: connector {id, yazma: bool|null, ucretli: bool|null} olmali" % w)

    for bolum, liste, ad in (("asamalar", asamalar, "asama"), ("buyume", buyume, "buyume asamasi")):
        b = fm.get(bolum)
        if not isinstance(b, dict):
            h.append("%s: nesne degil" % bolum)
            b = {}
        for k in b:
            if k not in liste:
                h.append("%s %s: sozluk disi" % (ad, k))
        for k in liste:
            e = b.get(k)
            if not isinstance(e, dict) or not e.get("slotlar"):
                h.append("%s %s: slotlar bos (zorunlu)" % (ad, k))
                continue
            if not isinstance(e.get("amac"), str) or not e["amac"].strip():
                h.append("%s %s: amac bos" % (ad, k))
            slot_listesi(e["slotlar"], "%s %s slotlar" % (ad, k))
            ars = e.get("arketip_slotlari", {})
            if not isinstance(ars, dict):
                h.append("%s %s: arketip_slotlari nesne olmali" % (ad, k))
                continue
            for a, sl in ars.items():
                if a not in arketipler:
                    h.append("%s %s arketip_slotlari: sozluk disi arketip %s" % (ad, k, a))
                slot_listesi(sl, "%s %s arketip_slotlari %s" % (ad, k, a))
    for b, sl in (fm.get("bindirme_slotlari") or {}).items():
        if b not in bindirmeler:
            h.append("bindirme_slotlari: sozluk disi bindirme %s" % b)
        slot_listesi(sl, "bindirme_slotlari %s" % b)

    ar = fm.get("arketipler")
    if not isinstance(ar, dict):
        h.append("arketipler: nesne degil")
        ar = {}
    for a in ar:
        if a not in arketipler:
            h.append("arketip %s: sozluk disi" % a)
    for a in arketipler:
        e = ar.get(a)
        if not isinstance(e, dict):
            h.append("arketip %s: tanimsiz" % a)
            continue
        t = e.get("tetikler")
        if not _tetik_listesi(t) or not t.get("tr") or not t.get("en"):
            h.append("arketip %s: tetikler {tr: [..], en: [..]} dolu olmali" % a)
        for r in e.get("referans_mimari") or []:
            if isinstance(r, str) and r.startswith("ref:"):
                if not r[4:].strip():
                    h.append("arketip %s: bos ref" % a)
            else:
                kimlik(r, "arketip %s referans_mimari" % a)
        if e.get("hat") not in HATLAR:
            h.append("arketip %s: hat %s disinda" % (a, "/".join(HATLAR)))

    for anah, liste in (("asama_tetikleri", asamalar), ("buyume_tetikleri", buyume), ("bindirme_tetikleri", bindirmeler)):
        v = fm.get(anah)
        if not isinstance(v, dict):
            h.append("%s: nesne degil" % anah)
            continue
        for et, t in v.items():
            if et not in liste:
                h.append("%s: sozluk disi etiket %s" % (anah, et))
            if not _tetik_listesi(t):
                h.append("%s %s: {tr: [..], en: [..]} olmali" % (anah, et))

    al = fm.get("alias")
    if not isinstance(al, dict):
        h.append("alias: nesne degil")
        al = {}
    for k, v in al.items():
        if not AD_RE.match(str(k)):
            h.append("alias %s: yerel ad on eksiz [a-z0-9-] olmali" % k)
        kimlik(v, "alias %s" % k)

    for i, x in enumerate(fm.get("alarm_asama") or []):
        w = "alarm_asama[%d]" % i
        if not isinstance(x, dict) or not isinstance(x.get("alarm"), str) or not x["alarm"].strip():
            h.append("%s: {alarm, asama, birincil} olmali" % w)
            continue
        if x.get("asama") not in tum:
            h.append("%s %s: sozluk disi asama %s" % (w, x["alarm"], x.get("asama")))
        kimlik(x.get("birincil"), "%s %s birincil" % (w, x["alarm"]))

    kv = fm.get("kume_varsayilan_asama")
    if not isinstance(kv, dict):
        h.append("kume_varsayilan_asama: nesne degil")
        kv = {}
    for k, v in kv.items():
        if kumeler is not None and k not in kumeler:
            h.append("kume_varsayilan_asama: indekste olmayan kume %s" % k)
        if not isinstance(v, list) or not v:
            h.append("kume_varsayilan_asama %s: dolu liste olmali" % k)
            continue
        for a in v:
            if a not in tum:
                h.append("kume_varsayilan_asama %s: sozluk disi asama %s" % (k, a))
    return h


# ---- CLI ------------------------------------------------------------------------------------------------------
USAGE = ("usage: flowmap.py check [--json] [--path P] [--index P]\n"
         "       flowmap.py classify \"<metin>\" [--json] [--path P]\n"
         "       flowmap.py slots [--stage X] [--archetype Y] [--growth Z] [--overlay B ...] [--json] [--path P]\n"
         "       flowmap.py alias AD [--path P]\n"
         "       flowmap.py alarm \"<alarm satırı>\" [--json] [--path P]")
DEGERLI = ("--path", "--index", "--stage", "--archetype", "--growth", "--overlay")


def _ayristir(argv):
    pos, opts = [], {"--overlay": []}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in DEGERLI:
            if i + 1 >= len(argv):
                raise ValueError(a)
            if a == "--overlay":
                opts[a].append(argv[i + 1])
            else:
                opts[a] = argv[i + 1]
            i += 2
        elif a == "--json":
            opts[a] = True
            i += 1
        elif a.startswith("--"):
            raise ValueError(a)
        else:
            pos.append(a)
            i += 1
    return pos, opts


def _check_cli(opts):
    yol = Path(opts.get("--path") or VARSAYILAN)
    rapor = {"path": str(yol), "status": "error", "errors": [], "overlay": None, "overlay_errors": []}
    try:
        ids, kumeler = indeks_oku(opts.get("--index") or INDEKS)
    except (OSError, ValueError, KeyError) as e:
        rapor["errors"].append("indeks okunamadi: %s" % e.__class__.__name__)
        ids = kumeler = None
    try:
        with open(yol, encoding="utf-8") as f:
            temel = json.load(f)
    except (OSError, ValueError) as e:
        rapor["errors"].append("%s: okunamadi (%s)" % (yol, e.__class__.__name__))
        temel = None
    if temel is not None and ids is not None:
        rapor["errors"].extend(check(temel, ids, kumeler))
        birlesik = load(yol)
        rapor["overlay"] = birlesik.pop("_overlay")
        uy = birlesik.pop("_uyarilar")
        rapor["overlay_errors"] = uy + [e for e in check(birlesik, ids, kumeler) if e not in rapor["errors"]]
    ok = not rapor["errors"] and not rapor["overlay_errors"]
    rapor["status"] = "ok" if ok else "error"
    if opts.get("--json"):
        print(json.dumps(rapor, ensure_ascii=False, indent=2))
    else:
        print("flowmap: %s" % yol)
        print("overlay: %s" % (rapor["overlay"] or "yok"))
        for e in rapor["errors"] + rapor["overlay_errors"]:
            print("HATA %s" % e)
        print("OK" if ok else "FAIL")
    return 0 if ok else 1


def main(argv=None):
    try:
        pos, opts = _ayristir(list(sys.argv[1:] if argv is None else argv))
    except ValueError:
        print(USAGE, file=sys.stderr)
        return 2
    if not pos:
        print(USAGE, file=sys.stderr)
        return 2
    cmd, rest = pos[0], pos[1:]
    if cmd == "check" and not rest:
        return _check_cli(opts)
    if cmd == "alarm":
        if len(rest) != 1:
            print(USAGE, file=sys.stderr)
            return 2
        fm = load(opts.get("--path"))
        for u in fm.get("_uyarilar") or []:
            print("flowmap: %s" % u, file=sys.stderr)
        r = alarm(rest[0], fm)
        if opts.get("--json"):
            print(json.dumps(r, ensure_ascii=False))
        elif r["alarm"]:
            print("alarm=%s asama=%s birincil=%s\n%s" % (r["alarm"], r["asama"], r["birincil"], r["plan_komutu"]))
        else:
            print("alarm eslesmedi")
        return 0 if r["alarm"] else 1
    if cmd in ("classify", "slots", "alias"):
        if (cmd == "slots" and rest) or (cmd != "slots" and len(rest) != 1):
            print(USAGE, file=sys.stderr)
            return 2
        fm = load(opts.get("--path"))
        for u in fm.get("_uyarilar") or []:
            print("flowmap: %s" % u, file=sys.stderr)
        if cmd == "classify":
            r = classify(rest[0], fm)
            print(json.dumps(r, ensure_ascii=False) if opts.get("--json") else
                  "stage=%s growth=%s archetype=%s overlays=%s score=%s" % (
                      r["stage"], r["growth"], r["archetype"], ",".join(r["overlays"]) or "-", r["score"]))
        elif cmd == "slots":
            r = slots(fm, opts.get("--stage"), opts.get("--archetype"), opts.get("--growth"), opts["--overlay"],
                      detay=bool(opts.get("--json")))
            print(json.dumps(r, ensure_ascii=False, indent=2) if opts.get("--json") else "\n".join(r))
        else:
            print(alias(rest[0], fm))
        return 0
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
