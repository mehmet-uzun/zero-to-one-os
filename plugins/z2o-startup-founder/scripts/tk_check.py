#!/usr/bin/env python3
"""z2o-startup-founder classification consistency check TK (playbook 3.6; ARCHITECTURE 5.5, K0.tk).

Runs deterministically on state.json at the end of F0 (after the last classification question, before the K0 packet).
Input is only product.*, mode, data_mode, markets and brand.entity, plus two declarations in F0/00-sinif.md:
  G0 proof (TK-Y8)   a Markdown heading that contains "G0 kanıtı" (or "G0 kaniti", "G0 proof") with a non-empty
                     line under it
  AI feature (TK-U3) a line "AI özellikli: evet" (also "ai_ozellikli", "ai_feature", "AI-featured"; values evet, yes,
                     true), in the S5 rationale
A TK-Y (forbidden) row makes K0 `netlestir` and the named question is asked again; a TK-U (warning) row goes into the
K0 packet with a rationale field; the human decides. The script adds no interpretation.

CLI: tk_check.py PATH [--json]     PATH: state.json or the app folder
Exit codes: 0 no forbidden row, 1 at least one forbidden row, 2 usage (missing or unreadable state).
"""
import argparse, json, re, sys
from pathlib import Path

MOBILE = ("ios", "android")
Y_RULES = [
    ("TK-Y1", "S2 (öneriyle)", "type boş"),
    ("TK-Y2", "S6", "type=T, mobil yüzey var ve surface_rationale boş"),
    ("TK-Y3", "S7", "type=B, payer=org ve monetization iap-sub içeriyor"),
    ("TK-Y4", "S3", "hybrid ile payer=both uyuşmuyor"),
    ("TK-Y5", "S6 ya da S7", "monetization iap-sub içeriyor ama mobil yüzey yok"),
    ("TK-Y6", "S5 ya da S2", "motion=sales-led ve type=C"),
    ("TK-Y7", "S6", "type=B, mobil yüzey var ve surface_rationale boş"),
    ("TK-Y8", "G0", "mode=B ve (data_mode boş ya da G0 kanıtı F0/00-sinif.md'de yok)"),
    ("TK-Y9", "S4", "type=T ve (surfaces tool içermiyor ya da tool_hosts boş)"),
    ("TK-Y10", "S10", "brand.entity boş"),
]
U_RULES = [
    ("TK-U1", "type=C ve surfaces=[web]",
     "Abonelik hunisi varsayımları (paywall, trial, ASO) yeniden kontrol edildi mi? web-sub seçildi mi?"),
    ("TK-U2", "type=T, payer=self ve motion self-serve değil",
     "Kendi cebinden ödeyen kullanıcıya satış hattı neden gerekli?"),
    ("TK-U3", "acv_band aylik-lt50 ve ürün AI özellikli (F0/00-sinif.md beyanı)",
     "Trial gibi churn riski (3.4); yıllık plan, ekip katmanı ya da upmarket F2'de değerlendirilecek mi?"),
    ("TK-U4", "type=C, retention=habit ve mobil yüzey yok",
     "Alışkanlık push'a dayanıyorsa web yüzeyi yeterli mi (3.3 PWA sınırları)?"),
    ("TK-U5", "monetization outcome-addon içeriyor",
     "Sonuç ölçülebilir, atfedilebilir ve sözleşmede tanımlı mı (Bölüm 16)?"),
    ("TK-U6", "type=B, motion=self-serve ve acv_band yillik-25k-plus",
     "Yüksek ACV'de satış temassız kapanabilir mi?"),
    ("TK-U7", "tool_hosts chatgpt içeriyor",
     "ChatGPT dizininde dijital satış ve upgrade tanıtımı yok; ödeme harici web checkout olarak tasarlandı mı (3.5)?"),
]
_G0_HEAD = re.compile(r"^#{1,6}\s.*\bG0\s+(kan[ıi]t[ıi]|proof)\b", re.I)
_AI = re.compile(r"^\W*(ai[\s_-]*(özellikli|ozellikli|feature|featured))\W*[:|]\W*(evet|yes|true)\b", re.I | re.M)


def _empty(v):
    return v is None or v == "" or v == [] or v == {}


def g0_declared(text):
    lines = (text or "").splitlines()
    for i, ln in enumerate(lines):
        if _G0_HEAD.match(ln.strip()):
            for nxt in lines[i + 1:]:
                if nxt.strip().startswith("#"):
                    break
                if nxt.strip():
                    return True
    return False


def ai_declared(text):
    return bool(_AI.search(text or ""))


def check(st, sinif_text=None):
    p = st.get("product") if isinstance(st.get("product"), dict) else {}
    typ, payer, hybrid = p.get("type"), p.get("payer"), p.get("hybrid")
    surfaces = p.get("surfaces") or []
    mon = p.get("monetization") or []
    hosts = p.get("tool_hosts") or []
    motion, acv, ret = p.get("motion"), p.get("acv_band"), p.get("retention")
    mobile = any(s in MOBILE for s in surfaces)
    rationale = not _empty(p.get("surface_rationale"))
    brand = st.get("brand") if isinstance(st.get("brand"), dict) else {}
    hit_y = {
        "TK-Y1": _empty(typ),
        "TK-Y2": typ == "T" and mobile and not rationale,
        "TK-Y3": typ == "B" and payer == "org" and "iap-sub" in mon,
        "TK-Y4": (hybrid is True and payer != "both") or (payer == "both" and hybrid is not True),
        "TK-Y5": "iap-sub" in mon and not mobile,
        "TK-Y6": motion == "sales-led" and typ == "C",
        "TK-Y7": typ == "B" and mobile and not rationale,
        "TK-Y8": st.get("mode") == "B" and (_empty(st.get("data_mode")) or not g0_declared(sinif_text)),
        "TK-Y9": typ == "T" and ("tool" not in surfaces or _empty(hosts)),
        "TK-Y10": _empty(brand.get("entity")),
    }
    hit_u = {
        "TK-U1": typ == "C" and surfaces == ["web"],
        "TK-U2": typ == "T" and payer == "self" and motion != "self-serve",
        "TK-U3": acv == "aylik-lt50" and ai_declared(sinif_text),
        "TK-U4": typ == "C" and ret == "habit" and not mobile,
        "TK-U5": "outcome-addon" in mon,
        "TK-U6": typ == "B" and motion == "self-serve" and acv == "yillik-25k-plus",
        "TK-U7": "chatgpt" in hosts,
    }
    yasak = [{"id": i, "soru": q, "kosul": c} for i, q, c in Y_RULES if hit_y[i]]
    uyari = [{"id": i, "kosul": c, "gerekce_sorusu": q} for i, c, q in U_RULES if hit_u[i]]
    return {"yasak": yasak, "uyari": uyari, "gecerli": not yasak,
            "oneri": "netlestir" if yasak else ("gerekceli uyari" if uyari else "gec")}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="tk_check.py", description="TK classification consistency check (3.6)")
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 0 if e.code == 0 else 2
    p = Path(a.path)
    sp = p / "state.json" if p.is_dir() else p
    try:
        st = json.loads(sp.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.stderr.write("tk_check.py: state okunamadı: %s\n" % e)
        return 2
    if not isinstance(st, dict):
        sys.stderr.write("tk_check.py: state bir nesne değil\n")
        return 2
    sinif = sp.parent / "F0" / "00-sinif.md"
    text = sinif.read_text(encoding="utf-8") if sinif.is_file() else None
    res = check(st, text)
    res["kaynak"] = {"state": sp.name, "sinif": "F0/00-sinif.md" if text is not None else None}
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for r in res["yasak"]:
            print("%s FAIL %s (yeniden sor: %s)" % (r["id"], r["kosul"], r["soru"]))
        for r in res["uyari"]:
            print("%s UYARI %s: %s" % (r["id"], r["kosul"], r["gerekce_sorusu"]))
        if not res["yasak"] and not res["uyari"]:
            print("TK: yasak 0, uyarı 0")
    return 1 if res["yasak"] else 0


if __name__ == "__main__":
    sys.exit(main())
