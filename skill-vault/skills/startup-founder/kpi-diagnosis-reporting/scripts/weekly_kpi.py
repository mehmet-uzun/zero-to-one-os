#!/usr/bin/env python3
"""One weekly growth KPI record (schema kpi-week/1) from export files or connector output JSON.

Standard library only, Python 3.9. Nothing is fetched: every input is a file the user exported or a connector call saved.
A source that is not given, cannot be read, has an unknown shape or has no row in the ISO week is labelled
"olculmedi" (not measured) with a reason, never as zero. Output holds aggregates only: no e-mail, name, company or URL.

Sources and accepted shapes:
  --ga4             GA4 Data API runReport JSON (dimensionHeaders, metricHeaders, rows; date dimension YYYYMMDD) or a
                    CSV export with a date column; metrics sessions, activeUsers|totalUsers, newUsers, keyEvents|conversions.
  --search-console  Search Console export CSV (Date, Clicks, Impressions, CTR, Position) or searchanalytics query JSON
                    (rows[].keys[0] = date, clicks, impressions, position). ctr = clicks / impressions, position is
                    impressions-weighted.
  --abonelik        Subscription revenue: overview metrics JSON ({"metrics": [{"id", "value", "period"}]}: a snapshot,
                    not split by week, periods noted) or a transactions CSV (date, revenue|amount|price, optional event).
  --yayin           Publishing analytics: [{"label", "data": [{"total", "date"}]}] (scheduler analytics output) or a CSV
                    (date, metric, value). Each label is summed over the week.
  --outreach        The campaign ledger <campaign_dir>/ledger.jsonl (cold-outreach campaign_ledger.py events: the single
                    source once replies are recorded there): sent events dated in the week are touches, reply events
                    dated in the week are bucketed by class (interested, objection, later, wrong_person, needs_human:
                    reply; opt_out: opt-out; bounce: bounced; auto_reply: none), a meeting is a reply whose status starts
                    with meeting; a draft or approval in the week with no send yet is pending. Or a tracking CSV
                    (sent_date|planned_date|date, status) with the canonical tracking_status values: replied*, meeting*,
                    objection:*, later:* reply; meeting* meeting; opted_out opt-out; bounced, soft_bounce:* bounced;
                    sent, auto_reply:* touched only; anything else pending. Undated rows or events never count toward
                    a week (noted; only undated rows: not measured, "tarihsiz").

Usage:
  python3 weekly_kpi.py --hafta 2026-W44 --ga4 ga4.json --search-console gsc.csv --abonelik overview.json \\
      --yayin analytics.json --outreach tracking.csv [--marka <brands[].id>] [--out reports/kpi/2026-W44.json]
  python3 weekly_kpi.py --schema
Without --hafta the last complete ISO week is used. Exit 0 with a record (even when nothing was measured), 2 on usage error.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import tempfile

KAYNAKLAR = ("ga4", "search_console", "abonelik", "yayin", "outreach")

SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "$id": "kpi-week/1",
    "title": "kpi-week/1 weekly growth KPI record",
    "type": "object",
    "additionalProperties": False,
    "required": ["schema", "hafta", "baslangic", "bitis", "marka", "kaynaklar", "olculen", "olculmeyen"],
    "definitions": {
        "kaynak": {
            "type": "object",
            "additionalProperties": False,
            "required": ["durum", "girdi", "metrikler", "neden", "notlar"],
            "properties": {
                "durum": {"enum": ["olculdu", "olculmedi"]},
                "girdi": {"type": ["string", "null"], "description": "Input file name only (no directory)."},
                "metrikler": {"type": ["object", "null"], "additionalProperties": {"type": ["number", "null"]}},
                "neden": {"type": ["string", "null"], "description": "Why the source was not measured; null when measured."},
                "notlar": {"type": "array", "items": {"type": "string"}},
            },
        }
    },
    "properties": {
        "schema": {"const": "kpi-week/1"},
        "hafta": {"type": "string", "pattern": "^[0-9]{4}-W[0-9]{2}$"},
        "baslangic": {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"},
        "bitis": {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"},
        "marka": {"type": ["string", "null"]},
        "kaynaklar": {
            "type": "object",
            "additionalProperties": False,
            "required": list(KAYNAKLAR),
            "properties": {k: {"$ref": "#/definitions/kaynak"} for k in KAYNAKLAR},
        },
        "olculen": {"type": "array", "items": {"enum": list(KAYNAKLAR)}},
        "olculmeyen": {"type": "array", "items": {"enum": list(KAYNAKLAR)}},
    },
}


class Olculmedi(Exception):
    """The source is not measured; the message is the reason label."""


# ---- helpers ------------------------------------------------------------------------------------------------------
def hafta_araligi(h):
    m = re.fullmatch(r"(\d{4})-W(\d{2})", h or "")
    if not m:
        raise ValueError("hafta YYYY-Www olmali: %r" % h)
    try:
        bas = dt.date.fromisocalendar(int(m.group(1)), int(m.group(2)), 1)
    except ValueError:
        raise ValueError("gecersiz ISO hafta: %r" % h)
    return bas, bas + dt.timedelta(days=6)


def son_tam_hafta(bugun=None):
    y, w, _ = ((bugun or dt.date.today()) - dt.timedelta(days=7)).isocalendar()
    return "%04d-W%02d" % (y, w)


def tarih(v):
    s = str(v or "").strip()[:10]
    for f in ("%Y-%m-%d", "%Y%m%d", "%d.%m.%Y", "%m/%d/%Y"):
        try:
            return dt.datetime.strptime(s if f != "%Y%m%d" else s[:8], f).date()
        except ValueError:
            continue
    return None


def sayi(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v
    s = str(v or "").strip().replace(",", "")
    yuzde = s.endswith("%")
    try:
        x = float(s.rstrip("%"))
    except ValueError:
        return None
    x = x / 100 if yuzde else x
    return int(x) if x.is_integer() and not yuzde else x


def yuvarla(x, n=4):
    return int(x) if isinstance(x, float) and x.is_integer() else (round(x, n) if isinstance(x, float) else x)


def oku(yol):
    try:
        with open(yol, encoding="utf-8-sig") as fh:
            metin = fh.read()
    except (OSError, UnicodeDecodeError):
        raise Olculmedi("dosya okunamadi")
    if not metin.strip():
        raise Olculmedi("dosya bos")
    try:
        return json.loads(metin)
    except ValueError:
        pass
    jsonl = jsonl_oku(metin)
    if jsonl is not None:
        return jsonl
    satirlar = list(csv.DictReader(metin.splitlines()))
    if not satirlar or len(satirlar[0]) < 2:
        raise Olculmedi("bicim taninmadi")
    return [{str(k or "").strip().lower(): v for k, v in r.items()} for r in satirlar]


def jsonl_oku(metin):
    """JSON Lines whose first line is an object -> list of objects; an unreadable line becomes {"_bozuk": True}."""
    satirlar = [x for x in metin.splitlines() if x.strip()]
    try:
        ilk_satir = json.loads(satirlar[0])
    except ValueError:
        return None
    if not isinstance(ilk_satir, dict):
        return None
    out = []
    for x in satirlar:
        try:
            v = json.loads(x)
        except ValueError:
            v = None
        out.append(v if isinstance(v, dict) else {"_bozuk": True})
    return out


def hafta_icinde(kayitlar, bas, bit):
    """[(date|None, payload)] -> payloads in the week. All undated: the file is already one period (kept). Dated rows
    but none in the week: not measured."""
    tarihli = [(d, p) for d, p in kayitlar if d is not None]
    if not tarihli:
        return [p for _, p in kayitlar], False
    secili = [p for d, p in tarihli if bas <= d <= bit]
    if not secili:
        raise Olculmedi("haftada veri yok")
    return secili, True


def ilk(r, *adlar):
    for a in adlar:
        if a in r and str(r[a]).strip() != "":
            return r[a]
    return None


def topla(satirlar, alanlar):
    out = {}
    for hedef, adaylar in alanlar:
        degerler = [sayi(ilk(r, *adaylar)) for r in satirlar]
        degerler = [x for x in degerler if x is not None]
        if degerler:
            out[hedef] = yuvarla(sum(degerler))
    if not out:
        raise Olculmedi("bicim taninmadi")
    return out


# ---- sources ------------------------------------------------------------------------------------------------------
GA4_ALANLARI = [("oturum", ("sessions",)), ("aktif_kullanici", ("activeusers", "totalusers", "users")),
                ("yeni_kullanici", ("newusers",)), ("anahtar_olay", ("keyevents", "conversions"))]


def ga4(veri, bas, bit):
    notlar = []
    if isinstance(veri, dict) and isinstance(veri.get("rows"), list) and isinstance(veri.get("metricHeaders"), list):
        boyut = [str(h.get("name") or "").lower() for h in veri.get("dimensionHeaders") or []]
        metrik = [str(h.get("name") or "").lower() for h in veri["metricHeaders"]]
        kayit = []
        for r in veri["rows"]:
            dv = [x.get("value") for x in r.get("dimensionValues") or []]
            mv = [x.get("value") for x in r.get("metricValues") or []]
            d = tarih(dv[boyut.index("date")]) if "date" in boyut and len(dv) > boyut.index("date") else None
            kayit.append((d, dict(zip(metrik, mv))))
    elif isinstance(veri, list) and veri and isinstance(veri[0], dict):
        kayit = [(tarih(ilk(r, "date", "tarih")), {k.replace(" ", ""): v for k, v in r.items()}) for r in veri]
    else:
        raise Olculmedi("bicim taninmadi")
    satirlar, gunluk = hafta_icinde(kayit, bas, bit)
    m = topla(satirlar, GA4_ALANLARI)
    if gunluk and "aktif_kullanici" in m:
        notlar.append("aktif_kullanici gunluk degerlerin toplami (tekil kullanici degil)")
    return m, notlar


def search_console(veri, bas, bit):
    if isinstance(veri, dict) and isinstance(veri.get("rows"), list):
        kayit = [(tarih((r.get("keys") or [None])[0]), {"clicks": r.get("clicks"), "impressions": r.get("impressions"),
                                                         "position": r.get("position")}) for r in veri["rows"] if isinstance(r, dict)]
    elif isinstance(veri, list) and veri and isinstance(veri[0], dict):
        kayit = [(tarih(ilk(r, "date", "tarih")), r) for r in veri]
    else:
        raise Olculmedi("bicim taninmadi")
    satirlar, _ = hafta_icinde(kayit, bas, bit)
    tik, gos, agirlik = 0, 0, 0.0
    gecerli = False
    for r in satirlar:
        c, i, p = sayi(ilk(r, "clicks", "tiklama")), sayi(ilk(r, "impressions", "gosterim")), sayi(ilk(r, "position", "sira"))
        if c is None or i is None:
            continue
        gecerli = True
        tik, gos = tik + c, gos + i
        if p is not None:
            agirlik += p * i
    if not gecerli:
        raise Olculmedi("bicim taninmadi")
    return {"tiklama": yuvarla(tik), "gosterim": yuvarla(gos), "ctr": round(tik / gos, 6) if gos else None,
            "ortalama_sira": round(agirlik / gos, 4) if gos else None}, []


ABONELIK_KIMLIK = {"mrr": "mrr", "active_subscriptions": "aktif_abonelik", "active_trials": "aktif_deneme", "revenue": "gelir",
                   "new_customers": "yeni_musteri", "active_users": "aktif_kullanici"}


def abonelik(veri, bas, bit):
    if isinstance(veri, dict) and isinstance(veri.get("metrics"), list):
        m, donem = {}, []
        for x in veri["metrics"]:
            if not isinstance(x, dict) or x.get("id") not in ABONELIK_KIMLIK or sayi(x.get("value")) is None:
                continue
            ad = ABONELIK_KIMLIK[x["id"]]
            m[ad] = yuvarla(sayi(x["value"]))
            if x.get("period") and x.get("period") != "P0D":
                donem.append("%s %s" % (ad, x["period"]))
        if not m:
            raise Olculmedi("bicim taninmadi")
        return m, ["anlik goruntu, haftaya bolunmedi" + (" (" + ", ".join(donem) + ")" if donem else "")]
    if isinstance(veri, list) and veri and isinstance(veri[0], dict):
        satirlar, _ = hafta_icinde([(tarih(ilk(r, "date", "tarih", "purchased_at")), r) for r in veri], bas, bit)
        gelir = [sayi(ilk(r, "revenue", "amount", "price", "gelir")) for r in satirlar]
        gelir = [x for x in gelir if x is not None]
        if not gelir:
            raise Olculmedi("bicim taninmadi")
        yeni = sum(1 for r in satirlar if str(ilk(r, "event", "type") or "").lower() in ("initial_purchase", "new", "yeni"))
        return {"gelir": round(sum(gelir), 2), "islem": len(gelir), "yeni_musteri": yeni}, []
    raise Olculmedi("bicim taninmadi")


def _etiket(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s).strip().lower()).strip("_")


def yayin(veri, bas, bit):
    toplam, tarihli, hafta_ici = {}, False, False
    if isinstance(veri, list) and veri and all(isinstance(x, dict) and isinstance(x.get("data"), list) for x in veri):
        for x in veri:
            ad = _etiket(x.get("label") or "")
            if not ad:
                continue
            toplam.setdefault(ad, 0)
            for n in x["data"]:
                d = tarih(n.get("date")) if isinstance(n, dict) else None
                v = sayi(n.get("total")) if isinstance(n, dict) else None
                tarihli = tarihli or d is not None
                if v is not None and (d is None or bas <= d <= bit):
                    hafta_ici = hafta_ici or d is not None
                    toplam[ad] += v
    elif isinstance(veri, list) and veri and isinstance(veri[0], dict) and {"metric", "value"} <= set(veri[0]):
        for r in veri:
            d, v, ad = tarih(ilk(r, "date", "tarih")), sayi(r.get("value")), _etiket(r.get("metric") or "")
            if not ad or v is None:
                continue
            toplam.setdefault(ad, 0)
            tarihli = tarihli or d is not None
            if d is None or bas <= d <= bit:
                hafta_ici = hafta_ici or d is not None
                toplam[ad] += v
    else:
        raise Olculmedi("bicim taninmadi")
    if not toplam:
        raise Olculmedi("bicim taninmadi")
    if tarihli and not hafta_ici:
        raise Olculmedi("haftada veri yok")
    return {k: yuvarla(v) for k, v in sorted(toplam.items())}, []


# reply classes of the campaign ledger (cold-outreach campaign_ledger.py CLASSES)
DEFTER_YANIT = {"interested", "objection", "later", "wrong_person", "needs_human"}


def _kova(d):
    """Canonical tracking_status (reply-playbook) or legacy status -> bucket."""
    if d in ("meeting", "toplanti") or d.startswith("meeting_"):
        return "toplanti"
    if d in ("replied", "yanit") or d.startswith(("replied_", "objection:", "later:")) or d in ("objection", "later"):
        return "yanit"
    if d in ("opted_out", "opt_out", "optout"):
        return "cikis"
    if d in ("bounced", "bounce") or d.startswith("soft_bounce"):
        return "geri_donen"
    if d in ("sent", "gonderildi", "delivered", "opened") or d.startswith("auto_reply"):
        return "temas"
    return "bekleyen"


def _metrik(satir, temas, yanit, toplanti, geri_donen, cikis, bekleyen):
    return {"satir": satir, "temas": temas, "yanit": yanit, "toplanti": toplanti, "geri_donen": geri_donen, "cikis": cikis,
            "bekleyen": bekleyen, "yanit_orani": round(yanit / temas, 4) if temas else None}


def _haftaya_bol(kayitlar, bas, bit):
    """[(date|None, payload)] -> (payloads in the week, undated count). Undated rows never count toward a week."""
    tarihsiz = sum(1 for d, _ in kayitlar if d is None)
    tarihli = [(d, p) for d, p in kayitlar if d is not None]
    if not tarihli:
        raise Olculmedi("tarihsiz")
    secili = [p for d, p in tarihli if bas <= d <= bit]
    if not secili:
        raise Olculmedi("haftada veri yok")
    return secili, tarihsiz


def _outreach_defter(veri, bas, bit):
    bozuk = sum(1 for e in veri if e.get("_bozuk"))
    olaylar = [e for e in veri if not e.get("_bozuk") and e.get("event")]
    gonderilen = {(str(e.get("company") or "").lower(), e.get("step")) for e in olaylar if e.get("event") == "sent"}
    hafta, tarihsiz = _haftaya_bol([(tarih(e.get("at")), e) for e in olaylar if e.get("event") in
                                    ("draft", "approved", "sent", "reply")], bas, bit)
    temas = sum(1 for e in hafta if e["event"] == "sent")
    cevap = [e for e in hafta if e["event"] == "reply"]
    yanit = sum(1 for e in cevap if e.get("class") in DEFTER_YANIT)
    toplanti = sum(1 for e in cevap if str(e.get("status") or "").lower().startswith("meeting"))
    geri = sum(1 for e in cevap if e.get("class") == "bounce")
    cikis = sum(1 for e in cevap if e.get("class") == "opt_out")
    bekleyen = len({(str(e.get("company") or "").lower(), e.get("step")) for e in hafta if e["event"] in ("draft", "approved")}
                   - gonderilen)
    notlar = ["kaynak: kampanya defteri (sent ve reply olaylari); yanit_orani haftalik akis: bu haftanin yaniti / temasi"]
    if tarihsiz:
        notlar.append("olculmedi: tarihsiz %d olay haftaya katilmadi" % tarihsiz)
    if bozuk:
        notlar.append("okunamayan %d defter satiri atlandi" % bozuk)
    return _metrik(len(hafta), temas, yanit, toplanti, geri, cikis, bekleyen), notlar


def outreach(veri, bas, bit):
    if isinstance(veri, list) and veri and isinstance(veri[0], dict) and ("event" in veri[0] or veri[0].get("_bozuk")):
        return _outreach_defter(veri, bas, bit)
    if not (isinstance(veri, list) and veri and isinstance(veri[0], dict) and "status" in veri[0]):
        raise Olculmedi("bicim taninmadi")
    satirlar, tarihsiz = _haftaya_bol([(tarih(ilk(r, "sent_date", "planned_date", "date", "last_touch")), r) for r in veri],
                                      bas, bit)
    kova = [_kova(str(r.get("status") or "").strip().lower()) for r in satirlar]
    n = {k: kova.count(k) for k in ("temas", "yanit", "toplanti", "geri_donen", "cikis", "bekleyen")}
    yanit = n["yanit"] + n["toplanti"]
    notlar = ["olculmedi: tarihsiz %d satir haftaya katilmadi" % tarihsiz] if tarihsiz else []
    return _metrik(len(kova), len(kova) - n["bekleyen"], yanit, n["toplanti"], n["geri_donen"], n["cikis"], n["bekleyen"]), notlar


OKUYUCU = {"ga4": ga4, "search_console": search_console, "abonelik": abonelik, "yayin": yayin, "outreach": outreach}


def kaynak(ad, yol, bas, bit):
    if not yol:
        return {"durum": "olculmedi", "girdi": None, "metrikler": None, "neden": "girdi verilmedi", "notlar": []}
    girdi = os.path.basename(yol)
    try:
        m, notlar = OKUYUCU[ad](oku(yol), bas, bit)
    except Olculmedi as e:
        return {"durum": "olculmedi", "girdi": girdi, "metrikler": None, "neden": str(e), "notlar": []}
    return {"durum": "olculdu", "girdi": girdi, "metrikler": m, "neden": None, "notlar": notlar}


def hafta_kaydi(hafta, girdiler, marka=None):
    bas, bit = hafta_araligi(hafta)
    ks = {ad: kaynak(ad, girdiler.get(ad), bas, bit) for ad in KAYNAKLAR}
    return {"schema": "kpi-week/1", "hafta": hafta, "baslangic": bas.isoformat(), "bitis": bit.isoformat(), "marka": marka,
            "kaynaklar": ks, "olculen": [a for a in KAYNAKLAR if ks[a]["durum"] == "olculdu"],
            "olculmeyen": [a for a in KAYNAKLAR if ks[a]["durum"] != "olculdu"]}


def yaz(yol, veri):
    d = os.path.dirname(os.path.abspath(yol))
    os.makedirs(d, exist_ok=True)
    fd, gecici = tempfile.mkstemp(prefix=".kpi-week-", suffix=".json", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(veri, ensure_ascii=False, indent=1) + "\n")
        os.replace(gecici, yol)
    except Exception:
        try:
            os.unlink(gecici)
        except OSError:
            pass
        raise


def main(argv=None):
    ap = argparse.ArgumentParser(prog="weekly_kpi.py", description="kpi-week/1 weekly growth KPI record", allow_abbrev=False)
    ap.add_argument("--schema", action="store_true", help="print the kpi-week/1 JSON schema")
    ap.add_argument("--hafta", help="ISO week YYYY-Www (default: last complete week)")
    ap.add_argument("--ga4")
    ap.add_argument("--search-console", dest="search_console")
    ap.add_argument("--abonelik")
    ap.add_argument("--yayin")
    ap.add_argument("--outreach")
    ap.add_argument("--marka", help="brands[].id of the profile")
    ap.add_argument("--out", help="also write the record to this file (atomic)")
    a = ap.parse_args(argv)
    if a.schema:
        print(json.dumps(SCHEMA, ensure_ascii=False, indent=1))
        return 0
    try:
        kayit = hafta_kaydi(a.hafta or son_tam_hafta(), {k: getattr(a, k) for k in KAYNAKLAR}, a.marka)
    except ValueError as e:
        print("weekly_kpi: %s" % e, file=sys.stderr)
        return 2
    if a.out:
        try:
            yaz(a.out, kayit)
        except OSError as e:
            print("weekly_kpi: %s yazilamadi (%s)" % (a.out, e.__class__.__name__), file=sys.stderr)
            return 1
    print(json.dumps(kayit, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
