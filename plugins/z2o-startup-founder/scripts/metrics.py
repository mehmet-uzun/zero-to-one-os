#!/usr/bin/env python3
"""z2o-startup-founder metrics: manual export MANIFEST check and the weekly Monday table (ARCHITECTURE 5.5, 5.6, 5.8;
playbook Bölüm 7.1, 15.5, Ek D). Stdlib only, Python 3.9; reads the JSON twin metrics.json, never YAML.

Export folders (data_mode manuel): F1/raw/ (F1-B diagnosis) and F9/raw/<YYYY-Www>/ (weekly). Each holds the
exported files, MANIFEST.md and optionally degerler.csv; a `_norm/` subfolder may hold UTF-8 or unzipped copies
under the same name. File name rule:

  <kaynak>__<rapor>__<baslangic>_<bitis>__<indirme>.<uzanti>

kaynak and rapor are lower case with dashes; the three dates are ISO (YYYY-MM-DD) or six digits read with
appbuilder.file_date_format (DDMMYY or YYMMDD; with the ISO default six digits are read as DDMMYY, then YYMMDD).

manifest-check DIR: MANIFEST.md holds a pipe table with the columns Dosya, Kaynak, Rapor, Aralık, Saat dilimi and
sha256 (Orijinal ad, Satır, İndiren, Not are optional). Problems (exit 1): no MANIFEST or no such table, a listed file
missing, a name outside the rule, start after end or download before end, Kaynak, Rapor or Aralık not matching the
name, empty Saat dilimi, sha256 empty or different from the file (with or without the "sha256:" prefix), an integer
Satır different from the data row count of a csv, tsv or txt file (gz read transparently), a file in DIR that the
MANIFEST does not list (MANIFEST.md, degerler.csv, hidden files and subfolders excepted), and with --min-days N a
range shorter than N days. An unknown kaynak (outside the playbook list) is only a warning.

compute --app PATH --week YYYY-Www: rows from metrics.json `pazartesi` for the app (product.type C, B or T; a hybrid
app gets the B block plus the C block when a surface is ios or android) plus `ortak_haftalik`. Each metric value is
taken in this order, never estimated:
  1. degerler.csv in the week folder (columns metrik, deger, kaynak, not); a value needs a non-empty kaynak; a deger
     that is not a number is shown as "veri yok" with that text as the reason.
  2. A formula of the form `a / b` (text before the first comma) whose a and b are metric ids: computed from their
     values in this table (same week).
  3. An export matched by the metric's kaynak.birincil.manuel (then kaynak.yedek.manuel) pattern in the week folder:
     a column named exactly as the metric id (summed; a rate needs a single row), or the formula `sum(col)` with an
     optional `where key = value`, or `max(col)`.
  4. Otherwise "veri yok" and the reason (no export, column not found, formula is not computed automatically).
The MANIFEST of the week folder is checked first; its problems give exit 1 and the table is still printed.

CLI:
  manifest-check DIR [--min-days N] [--json]
  compute --app PATH --week YYYY-Www [--json]      PATH: the app folder or its state.json
Exit codes: 0 ok, 1 missing or inconsistent export (MANIFEST problems), 2 usage.
"""
import argparse, csv, datetime, fnmatch, gzip, hashlib, importlib.util, io, json, re, sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PLUGIN_ROOT = SCRIPTS.parent
DEFAULT_METRICS = PLUGIN_ROOT / "project-template" / ".appbuilder" / "metrics.json"
KNOWN_SOURCES = ["asc", "play", "rc", "adapty", "superwall", "posthog", "firebase", "amp", "stripe", "gsc", "crm",
                 "destek", "claude-usage", "langfuse", "cws", "vsc", "applead", "meta", "ga4", "diger"]
REQUIRED_COLS = ["dosya", "kaynak", "rapor", "aralık", "saat dilimi", "sha256"]
SKIP_FILES = {"MANIFEST.md", "degerler.csv"}
DATE_RX = r"\d{4}-\d{2}-\d{2}|\d{6}"
NAME_RX = re.compile(r"^([a-z0-9][a-z0-9-]*)__([a-z0-9][a-z0-9-]*)__(%s)_(%s)__(%s)\.([A-Za-z0-9.]+)$" % (DATE_RX, DATE_RX, DATE_RX))
WEEK_RX = re.compile(r"^(\d{4})-W(\d{2})$")
TABLE_EXT = (".csv", ".tsv", ".txt")
_CFG = []


class UsageError(Exception):
    pass


def cfg_module():
    if not _CFG:
        spec = importlib.util.spec_from_file_location("appb_appbuilder_config", str(SCRIPTS / "appbuilder_config.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _CFG.append(m)
    return _CFG[0]


def six_digit_formats():
    try:
        f = cfg_module().load(warn=False).get("file_date_format")
    except Exception:
        f = None
    order = {"DDMMYY": ["%d%m%y", "%y%m%d"], "YYMMDD": ["%y%m%d", "%d%m%y"]}.get(f, ["%d%m%y", "%y%m%d"])
    return order


def parse_date(s, fmts=None):
    try:
        if len(s) == 10:
            return datetime.datetime.strptime(s, "%Y-%m-%d").date()
        for f in fmts or six_digit_formats():
            try:
                return datetime.datetime.strptime(s, f).date()
            except ValueError:
                continue
    except (TypeError, ValueError):
        return None
    return None


def parse_name(name, fmts=None):
    m = NAME_RX.match(name)
    if not m:
        return None
    k, r, a, b, dl, ext = m.groups()
    return {"kaynak": k, "rapor": r, "start": parse_date(a, fmts), "end": parse_date(b, fmts),
            "download": parse_date(dl, fmts), "raw": (a, b, dl), "ext": ext}


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_text_any(p):
    """Text of a csv/tsv/txt file: gzip by magic bytes (a _norm copy keeps the .gz name unzipped), UTF-16 by BOM,
    else UTF-8 (errors replaced)."""
    data = Path(p).read_bytes()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16")
    if data[:3] == b"\xef\xbb\xbf":
        data = data[3:]
    return data.decode("utf-8", errors="replace")


def is_table_file(name):
    n = name[:-3] if name.endswith(".gz") else name
    return n.lower().endswith(TABLE_EXT)


def table_rows(p):
    """(header, rows) of a delimited file; tab when the header line holds a tab."""
    text = read_text_any(p)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return [], []
    delim = "\t" if "\t" in lines[0] else ","
    rd = list(csv.reader(io.StringIO("\n".join(lines)), delimiter=delim))
    return [h.strip() for h in rd[0]], rd[1:]


def md_table(text, must=("dosya", "sha256")):
    lines = text.splitlines()
    for i in range(len(lines) - 1):
        ln, nxt = lines[i].strip(), lines[i + 1].strip()
        if ln.startswith("|") and re.match(r"^\|?\s*:?-{3,}", nxt):
            head = [c.strip().lower() for c in ln.strip("|").split("|")]
            if all(x in head for x in must):
                rows, j = [], i + 2
                while j < len(lines) and lines[j].strip().startswith("|"):
                    rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                    j += 1
                return head, rows
    return None, None


# ---- manifest-check -------------------------------------------------------------------------------------------
def manifest_check(d, min_days=None):
    d = Path(d)
    if not d.is_dir():
        raise UsageError("directory not found: %s" % d)
    fmts = six_digit_formats()
    probs, warns, listed = [], [], []
    man = d / "MANIFEST.md"
    files = sorted(p.name for p in d.iterdir() if p.is_file() and not p.name.startswith(".") and p.name not in SKIP_FILES)
    if not man.is_file():
        probs.append(("MANIFEST.md", "MANIFEST.md yok"))
        return {"dir": str(d), "files": len(files), "rows": 0, "problems": probs, "warnings": warns, "ok": False}
    head, rows = md_table(man.read_text(encoding="utf-8", errors="replace"))
    if head is None:
        probs.append(("MANIFEST.md", "Dosya ve sha256 sütunlu tablo yok"))
        return {"dir": str(d), "files": len(files), "rows": 0, "problems": probs, "warnings": warns, "ok": False}
    missing_cols = [c for c in REQUIRED_COLS if c not in head]
    if missing_cols:
        probs.append(("MANIFEST.md", "eksik sütun: %s" % ", ".join(missing_cols)))
    col = dict((h, i) for i, h in enumerate(head))

    def cell(row, name):
        i = col.get(name)
        return row[i].strip().strip("`").strip() if i is not None and i < len(row) else ""

    for row in rows:
        name = cell(row, "dosya")
        if not name or set(name) <= {"-"}:
            continue
        listed.append(name)
        p = d / name
        if not p.is_file():
            probs.append((name, "listelenen dosya yok"))
            continue
        info = parse_name(name, fmts)
        if info is None:
            probs.append((name, "ad kurala uymuyor: <kaynak>__<rapor>__<baslangic>_<bitis>__<indirme>.<uzanti>"))
        elif None in (info["start"], info["end"], info["download"]):
            probs.append((name, "addaki tarih okunamadı: %s" % ", ".join(info["raw"])))
        else:
            if info["start"] > info["end"]:
                probs.append((name, "başlangıç bitişten sonra"))
            if info["download"] < info["end"]:
                probs.append((name, "indirme tarihi bitişten önce"))
            if info["kaynak"] not in KNOWN_SOURCES:
                warns.append((name, "bilinmeyen kaynak: %s" % info["kaynak"]))
            if "kaynak" in col and cell(row, "kaynak") != info["kaynak"]:
                probs.append((name, "Kaynak sütunu (%s) adla uyuşmuyor (%s)" % (cell(row, "kaynak"), info["kaynak"])))
            if "rapor" in col and cell(row, "rapor") != info["rapor"]:
                probs.append((name, "Rapor sütunu (%s) adla uyuşmuyor (%s)" % (cell(row, "rapor"), info["rapor"])))
            if "aralık" in col:
                ds = [parse_date(x, fmts) for x in re.findall(DATE_RX, cell(row, "aralık"))]
                if ds != [info["start"], info["end"]]:
                    probs.append((name, "Aralık sütunu (%s) adla uyuşmuyor" % cell(row, "aralık")))
            if min_days is not None and (info["end"] - info["start"]).days + 1 < min_days:
                probs.append((name, "aralık %d gün, en az %d" % ((info["end"] - info["start"]).days + 1, min_days)))
        if "saat dilimi" in col and not cell(row, "saat dilimi"):
            probs.append((name, "Saat dilimi boş"))
        sha = cell(row, "sha256").lower()
        if sha.startswith("sha256:"):
            sha = sha[7:]
        if not re.match(r"^[0-9a-f]{64}$", sha):
            probs.append((name, "sha256 boş ya da geçersiz"))
        elif sha != sha256_file(p):
            probs.append((name, "sha256 dosyayla eşleşmiyor"))
        n = cell(row, "satır")
        if re.match(r"^\d+$", n) and is_table_file(name):
            try:
                _, data = table_rows(p)
                if len(data) != int(n):
                    probs.append((name, "Satır %s, dosyada %d veri satırı" % (n, len(data))))
            except (OSError, ValueError, EOFError) as e:
                probs.append((name, "dosya okunamadı: %s" % e.__class__.__name__))
    for f in files:
        if f not in listed:
            probs.append((f, "MANIFEST'te yok"))
    dup = sorted(set(x for x in listed if listed.count(x) > 1))
    for x in dup:
        probs.append((x, "MANIFEST'te birden çok satır"))
    return {"dir": str(d), "files": len(files), "rows": len(listed), "problems": probs, "warnings": warns, "ok": not probs}


# ---- compute --------------------------------------------------------------------------------------------------
def load_metrics(app):
    p = Path(app) / ".appbuilder" / "metrics.json"
    if not p.is_file():
        p = DEFAULT_METRICS
    m = json.loads(p.read_text(encoding="utf-8"))
    m.pop("_source_sha256", None)
    return m


def blocks_for(st, m):
    p = st.get("product") or {}
    t = p.get("type")
    if t not in ("C", "B", "T"):
        raise UsageError("state.product.type must be C, B or T")
    pz = m.get("pazartesi") or {}
    out = []
    if p.get("hybrid"):
        if set(p.get("surfaces") or []) & {"ios", "android"}:
            out.append("C")
        out.append("B")
        if t == "T":
            out.append("T")
    else:
        out.append(t)
    out.append("ortak_haftalik")
    return [(b, pz.get(b) or []) for b in out]


def _num(s):
    s = (s or "").strip()
    if not s:
        return None
    for cand in (s, s.replace(",", "")):
        try:
            return float(cand)
        except ValueError:
            continue
    return None


def _patterns(metric):
    k = metric.get("kaynak") or {}
    out = []
    for part in ("birincil", "yedek"):
        src = k.get(part)
        man = src.get("manuel") if isinstance(src, dict) else None
        if not man:
            continue
        for p in re.split(r"\s*(?:,|\+)\s*", man):
            p = p.strip()
            if p and ("*" in p or p.endswith((".csv", ".gz", ".txt", ".tsv", ".md", ".png"))):
                out.append(p.split("/")[-1])
    return out


def _from_export(metric, wdir):
    """(value, source, reason)."""
    pats = _patterns(metric)
    if not pats:
        return None, None, "formül otomatik hesaplanmıyor; degerler.csv ile elle girilir"
    files = sorted(p for p in wdir.iterdir() if p.is_file()) if wdir.is_dir() else []
    matched = [f for f in files if any(fnmatch.fnmatch(f.name, pt) for pt in pats)]
    if not matched:
        return None, None, "export yok (%s)" % ", ".join(pats)
    formula = (metric.get("formul") or "").strip()
    fm_sum = re.match(r"^sum\(([A-Za-z0-9_]+)\)(?:\s+where\s+([A-Za-z0-9_]+)\s*=\s*([^\s,]+))?", formula)
    fm_max = re.match(r"^max\(([A-Za-z0-9_]+)\)", formula)
    rate = metric.get("birim") == "oran"
    for f in matched:
        if not is_table_file(f.name):
            continue
        norm = wdir / "_norm" / f.name
        src = norm if norm.is_file() else f
        try:
            head, rows = table_rows(src)
        except (OSError, ValueError, EOFError):
            continue
        idx = dict((h, i) for i, h in enumerate(head))

        def colvals(c, where=None):
            if c not in idx:
                return None
            out = []
            for r in rows:
                if where and (where[0] not in idx or idx[where[0]] >= len(r) or r[idx[where[0]]].strip() != where[1]):
                    continue
                if idx[c] < len(r):
                    v = _num(r[idx[c]])
                    if v is not None:
                        out.append(v)
            return out

        mid = metric["id"]
        vals = colvals(mid)
        if vals is not None:
            if rate:
                if len(vals) == 1:
                    return vals[0], f.name, None
                return None, f.name, "oran sütununda %d satır; tek satır gerekir" % len(vals)
            return sum(vals), f.name, None
        if fm_sum:
            where = (fm_sum.group(2), fm_sum.group(3)) if fm_sum.group(2) else None
            vals = colvals(fm_sum.group(1), where)
            if vals is not None:
                return sum(vals), f.name, None
        if fm_max:
            vals = colvals(fm_max.group(1))
            if vals:
                return max(vals), f.name, None
    return None, ", ".join(x.name for x in matched), "export var, %s sütunu ya da formül sütunu bulunamadı" % metric["id"]


def read_values(wdir, known, warns):
    p = wdir / "degerler.csv"
    out = {}
    if not p.is_file():
        return out
    try:
        head, rows = table_rows(p)
    except (OSError, ValueError):
        warns.append(("degerler.csv", "okunamadı"))
        return out
    idx = dict((h.lower(), i) for i, h in enumerate(head))
    if "metrik" not in idx or "deger" not in idx:
        warns.append(("degerler.csv", "metrik ve deger sütunları gerekli"))
        return out

    def g(r, k):
        i = idx.get(k)
        return r[i].strip() if i is not None and i < len(r) else ""

    for r in rows:
        mid = g(r, "metrik")
        if not mid:
            continue
        if mid not in known:
            warns.append(("degerler.csv", "bilinmeyen metrik: %s" % mid))
            continue
        out[mid] = {"deger": g(r, "deger"), "kaynak": g(r, "kaynak"), "not": g(r, "not")}
    return out


def fmt_value(v, birim):
    if v is None:
        return "veri yok"
    if birim == "oran":
        return "%.4f" % v
    if float(v).is_integer():
        return str(int(v))
    return "%.2f" % v


def compute(app, week):
    app = Path(app)
    if app.is_file():
        app = app.parent
    if not WEEK_RX.match(week or ""):
        raise UsageError("--week must be YYYY-Www: %s" % week)
    sp = app / "state.json"
    if not sp.is_file():
        raise UsageError("state.json not found in %s" % app)
    try:
        st = json.loads(sp.read_text(encoding="utf-8"))
    except ValueError as e:
        raise UsageError("state.json is not valid JSON (%s)" % e)
    m = load_metrics(app)
    by_id = dict((x["id"], x) for x in m.get("metrikler") or [])
    wdir = app / "F9" / "raw" / week
    if wdir.is_dir():
        man = manifest_check(wdir)
    else:
        man = {"dir": str(wdir), "files": 0, "rows": 0, "problems": [(week, "hafta klasörü yok: F9/raw/%s/" % week)],
               "warnings": [], "ok": False}
    warns = list(man["warnings"])
    manual = read_values(wdir, set(by_id), warns) if wdir.is_dir() else {}
    memo = {}

    def resolve(mid, stack=()):
        if mid in memo:
            return memo[mid]
        met = by_id.get(mid)
        if met is None:
            memo[mid] = {"value": None, "source": None, "note": "metrik sözlükte yok", "how": "veri_yok"}
            return memo[mid]
        if mid in manual:
            e = manual[mid]
            v = _num(e["deger"])
            if v is None:
                r = {"value": None, "source": e["kaynak"] or "degerler.csv", "note": e["deger"] or e["not"] or "değer yok", "how": "veri_yok"}
            elif not e["kaynak"]:
                r = {"value": None, "source": "degerler.csv", "note": "degerler.csv kaynak boş; değer kullanılmadı", "how": "veri_yok"}
            else:
                r = {"value": v, "source": e["kaynak"], "note": e["not"] or None, "how": "elle"}
            memo[mid] = r
            return r
        head = (met.get("formul") or "").split(",")[0].strip()
        rm = re.match(r"^([a-z0-9_]+)\s*/\s*([a-z0-9_]+)$", head)
        if rm and rm.group(1) in by_id and rm.group(2) in by_id and mid not in stack:
            a = resolve(rm.group(1), stack + (mid,))
            b = resolve(rm.group(2), stack + (mid,))
            if a["value"] is not None and b["value"]:
                r = {"value": a["value"] / b["value"], "source": "%s / %s" % (rm.group(1), rm.group(2)), "note": None, "how": "hesaplandi"}
            else:
                miss = [x for x, y in ((rm.group(1), a), (rm.group(2), b)) if y["value"] is None or (y is b and not y["value"])]
                r = {"value": None, "source": None, "note": "bileşen yok ya da sıfır: %s" % ", ".join(miss), "how": "veri_yok"}
            memo[mid] = r
            return r
        v, src, why = _from_export(met, wdir)
        r = {"value": v, "source": src, "note": why, "how": "hesaplandi" if v is not None else "veri_yok"}
        memo[mid] = r
        return r

    rows = []
    for blok, ids in blocks_for(st, m):
        for mid in ids:
            met = by_id.get(mid, {})
            r = resolve(mid)
            if mid == "kaynak_farki" and r["how"] == "veri_yok" and mid not in manual:
                r = dict(r, note="mutabakat çifti elle hesaplanır (degerler.csv); kaynak MANIFEST")
            rows.append({"blok": blok, "id": mid, "ad": met.get("ad", mid), "birim": met.get("birim"),
                         "deger": r["value"], "kaynak": r["source"], "not": r["note"], "durum": r["how"]})
    return {"app": st.get("app"), "week": week, "dir": str(wdir), "manifest": man, "warnings": warns, "rows": rows,
            "veri_yok": sum(1 for x in rows if x["deger"] is None)}


def _cell(v):
    if v is None or v == "":
        return "-"
    return str(v).replace("|", "\\|").replace("\n", " ")


def render_table(r):
    L = ["## Pazartesi tablosu %s (%s)" % (r["week"], r["app"]), "",
         "| Blok | Metrik | Ad | Değer | Birim | Kaynak | Not |", "|---|---|---|---|---|---|---|"]
    for x in r["rows"]:
        L.append("| %s | `%s` | %s | %s | %s | %s | %s |" % (x["blok"], x["id"], _cell(x["ad"]), fmt_value(x["deger"], x["birim"]),
                                                       _cell(x["birim"]), _cell(x["kaynak"]), _cell(x["not"])))
    man = r["manifest"]
    L += ["", "MANIFEST: %s (%d dosya, %d sorun)" % ("tamam" if man["ok"] else "sorunlu", man["files"], len(man["problems"]))]
    for f, why in man["problems"]:
        L.append("- %s: %s" % (f, why))
    for f, why in r["warnings"]:
        L.append("- uyarı %s: %s" % (f, why))
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="metrics.py", description="z2o-startup-founder export MANIFEST check and weekly table")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("manifest-check")
    p.add_argument("dir")
    p.add_argument("--min-days", type=int)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("compute")
    p.add_argument("--app", required=True)
    p.add_argument("--week", required=True)
    p.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    if not a.cmd:
        ap.print_usage(sys.stderr)
        return 2
    try:
        if a.cmd == "manifest-check":
            r = manifest_check(a.dir, a.min_days)
            if a.json:
                print(json.dumps(r, ensure_ascii=False, indent=2))
            else:
                print("MANIFEST %s: %d dosya, %d satır, %d sorun" % ("tamam" if r["ok"] else "sorunlu", r["files"], r["rows"], len(r["problems"])))
                for f, why in r["problems"]:
                    print("- %s: %s" % (f, why))
                for f, why in r["warnings"]:
                    print("- uyarı %s: %s" % (f, why))
            return 0 if r["ok"] else 1
        r = compute(a.app, a.week)
        if a.json:
            print(json.dumps(r, ensure_ascii=False, indent=2))
        else:
            sys.stdout.write(render_table(r))
        return 0 if r["manifest"]["ok"] else 1
    except UsageError as e:
        print("metrics.py: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
