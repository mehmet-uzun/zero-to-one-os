#!/usr/bin/env python3
"""Yönlendirme benimsenme raporu (v1, salt-okuma): önerilen yöntem o turda gerçekten açıldı mı.

Girdiler (hepsi yerel, hiçbir şey gönderilmez, hiçbir dosya yazılmaz):
  --amcore     z2o-os router satırları (varsayılan <AM_JEV_ROUTER_DIR ya da ~/.claude/master-local/jev-router>/amcore.jsonl)
  --decisions  Jev kararları (aynı dizinde decisions.jsonl)
  --route-events am-route/1 karar satırları (varsayılan <AM_ROUTER_EVENTS_DIR ya da ~/.claude/master-local/router>/route-events.jsonl):
               pencere içindeki satırların motor ve status kırılımı (istemciye göre de); transcript'te router çıktısı ve amcore satırı yoksa aynı
               prompt_hash'li en yakın satırın birincil ve alternatifleri yerel önerisi sayılır. Kol kırılımı (inject, kontrol,
               shadow, off) ve kol başına benimsenme (shadow dışı satır: tur, öneri verilen tur, önerilerden biri açılan tur);
               eşleştirilmiş sıra kıyası: turda kullanılan bileşenin aynı kararın (jev_siralama dolu satırı) yerel_siralama ve
               jev_siralama içindeki sırası (0 ilk; listede yoksa "yok"); hangi sıralama onu daha önde tuttu
  --transcripts oturum transcript'leri (varsayılan ~/.claude/projects; yalnız <proje>/<oturum>.jsonl ana oturumları)

Tur: gerçek bir kullanıcı istemi (en az 12 karakter, slash komutu ya da araç sonucu değil) ile bir sonraki istem arası.
Turda kullanılan bileşen: Skill aracı, library/ ya da skills/ altındaki SKILL.md okuması (agents/*.md ve workflows/*.js
okuması da), Agent/Task subagent_type (model ayrıca sayılır), Workflow adı ya da scriptPath, mcp__<sunucu> (masaüstü
oturum araçları ccd_* hariç). Bileşen sayımı tur başına tekildir.
Önerilerin motoru: turun aynı prompt_hash'li, shadow dışı en yakın route-events satırının motor alanı. Turun önerileri
(transcript'teki router çıktısı; yoksa yerelde amcore.jsonl satırı, sonra o route-events satırının birincil ve alternatifleri)
yalnız o motora yazılır, öbür motor o tur için kayıt yok sayar. route-events eşleşmesi olmayan turda öneriler yerel motora,
Jev ise geriye dönük decisions.jsonl'dan (aynı oturum ve prompt_hash; "skip:" durumu atlandı sayılır; eski shadow dönemi).
Jev modu: flags.json jev-router.mode ve Jev turlarının kol dağılımı.

Etiket (motor başına, kaydı olan tur): acildi (önerilerden biri turda açıldı), baska_bilesen (öneri açılmadı, başka
bileşen kullanıldı), bilesensiz (öneri vardı, hiçbir bileşen yok), atlandi (motor bu tur için öneri vermedi: yedek,
tekrar, kapı ya da skip). Bayraklar: ad_istemde (önerilen bir yöntemin adı istem metninde geçiyor), zamanlanmis_gorev
(<scheduled-task> istemi ya da turnOrigin scheduled). Atfedilebilir benimsenme bu iki bayraklı turları pay ve paydadan
çıkarır. Yerel ad ile z2o-os ikizi tek kimliktir (ALIAS).

İstem metni yalnız bellekte okunur (hash ve ad eşleşmesi için); çıktıya istem metni, oturum kimliği ya da içerik girmez.
Yalıtılmış dizinler profile.py isolation_state ile okunur; yapılandırma yoksa ya da bozuksa hiçbir transcript okunmaz.

Özet modu (--ozet, ops-report Yönlendirme bölümü ve setup-audit-collect ops alanı; tek JSON belgesi, am-route-ozet/1):
  tur, atfedilebilir ve öneri başına benimsenme (tüm yönlendirilmiş turlar: her tur yalnız kendi motorunda sayılır, yerel +
  jev; motor sayıları yerel_motoru ve jev_motoru alt nesnelerinde), route-events satır, status, p95 gecikme (Jev çağrısı yapılan satırlar,
  latency_ms dolu), USD toplamı, Jev hata ve zaman aşımı oranı, eşleştirilmiş sıra kıyası, kol farkı (inject eksi kontrol,
  öneri verilen turda açılma; n ve Wald %95 güven aralığı; yalnız yön göstergesi), plan satırı açılma oranı ve haftalık yargıç
  örneklemi. Plan satırı: --toolchain-root köklerinde (yoksa profil paths.hq_root, code_root, content_root) en çok 5 düzey
  derinlikte toolchain.json (am-toolchain/1, ts pencere içinde, yalıtık dizin atlanır); satırın birincili pencere içinde,
  toolchain ts'sinden sonra bir turda kullanıldıysa açıldı sayılır. Dosya yoksa "olculmedi". Yargıç örneklemi (--ornek N,
  varsayılan 30, 0 kapalı): transcript turuyla eşleşen kararlardan karar kimliğinin sha256'sına göre deterministik ilk N;
  her kayıt karar kimliği, prompt_hash, kol, motor, status, önerilen kimlikler ve transcript konumu taşır: konum.ref opak
  referanstır (transcripts köküne göre "<proje>/<oturum>.jsonl" yolunun sha256'sının ilk 16 hanesi), konum.tur_ts tur zamanı.
  Çıktıda ham yol, oturum kimliği ve proje dizin adı yoktur; istem metni yoktur. Yargıç yolu --konum-coz REF ile çözer
  (transcripts kökünde hash eşleştirme, yalnız stdout'a yazılır), metni oradan okur ve çıktıya yazmaz.

Kullanım:
  route_report.py [--amcore P] [--decisions P] [--route-events P] [--transcripts D] [--days 30] [--until ISO] [--json]
                  [--ozet [--toolchain-root D]... [--ornek N]]
  route_report.py [--transcripts D] --konum-coz REF   (yargıç: opak referansın transcript yolu; yoksa exit 1)
Çıktı: stdout'a markdown özet ya da --json ile tek JSON belgesi. Python 3.9, yalnız standart kütüphane.
"""
import argparse, collections, hashlib, importlib.util, json, math, os, re, sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SURUM = 1
ALIAS = {"system-audit": "setup-audit", "aso-report": "aso-rank-report", "content-pipeline": "multichannel-campaign-pack"}
ETIKETLER = ("acildi", "atlandi", "baska_bilesen", "bilesensiz")
HOST_MCP = ("ccd_",)  # masaüstü oturum araçları (plan, bölüm, kapanış): iş yöntemi değil, bileşen sayılmaz
ATLA_ONEK = ("<task-notification", "<local-command", "<bash-input", "<bash-stdout", "<bash-stderr",
             "<system-reminder", "Caveat:", "[Request interrupted")
ONERI = re.compile(r"^- (/?[A-Za-z0-9_.:@-]+) \[(skill|agent|workflow|command)[^\]]*\]")
ONERI_YENI = re.compile(r"^(?:Birincil|Alternatif): (/?[A-Za-z0-9_.:@-]+) \|")  # 311026 biçimi; tür satırda yok ("?")
OKUMA = (re.compile(r"/(?:library/[^/]+|skills)/([^/]+)/SKILL\.md$"), re.compile(r"/agents/([^/]+)\.md$"),
         re.compile(r"/workflows/([^/]+)\.js$"))


def kimlik(ad):
    k = str(ad or "").strip().lstrip("/").split(":")[-1]
    return ALIAS.get(k, k)


def zaman(v):
    if not isinstance(v, str):
        return None
    try:
        t = datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def phash(metin):
    return hashlib.sha256(metin.encode("utf-8", "replace")).hexdigest()[:16]


def jsonl(yol):
    out = []
    try:
        with open(yol, encoding="utf-8", errors="replace") as f:
            for s in f:
                try:
                    d = json.loads(s)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    out.append(d)
    except OSError:
        return None
    return out


def profil():
    try:
        spec = importlib.util.spec_from_file_location("am_profile", os.path.join(HERE, "profile.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:  # noqa: BLE001
        return None


def istem(r):
    """("uygun"|"slash"|"kisa", metin) ya da None."""
    if r.get("type") != "user" or r.get("isMeta") or r.get("isCompactSummary") or r.get("isSidechain"):
        return None
    c = (r.get("message") or {}).get("content")
    if isinstance(c, list):
        if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
            return None
        parcalar = [x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text"]
        if not parcalar:
            return None
        c = "\n".join(parcalar)
    if not isinstance(c, str):
        return None
    s = c.strip()
    if s.startswith(ATLA_ONEK):
        return None
    if s.startswith("/") or re.match(r"<command-(?:name|message)>", s):
        return ("slash", c)
    return ("kisa", c) if len(s) < 12 else ("uygun", c)


def router_cikti(metin):
    """Transcript'teki router bloğu: {"tur": oneri|yedek|tekrar|bilinmeyen, "oneriler": [(ad, tur)]} ya da None."""
    i = metin.find("Master yönlendirici")
    if i < 0:
        i = metin.find("Bu oturumda daha önce önerilen yöntemler")
    if i < 0:
        return None
    t = metin[i:]
    if "doğrudan eşleşen yöntem yok" in t:
        return {"tur": "yedek", "oneriler": []}
    oneriler = []
    for satir in t.split("\n"):
        m = ONERI.match(satir.strip())
        if m:
            oneriler.append((m.group(1).lstrip("/"), m.group(2)))
            continue
        m = ONERI_YENI.match(satir.strip())
        if m:
            oneriler.append((m.group(1).lstrip("/"), "?"))
    if oneriler:
        return {"tur": "oneri", "oneriler": oneriler}
    if "daha önce önerilen yöntemler" in t:
        return {"tur": "tekrar", "oneriler": []}
    return {"tur": "bilinmeyen", "oneriler": []}


def bilesenler(r):
    """Asistan kaydındaki araç çağrıları -> [(tur, kimlik, model)]."""
    out = []
    if r.get("type") != "assistant" or r.get("isSidechain"):
        return out
    for c in (r.get("message") or {}).get("content") or []:
        if not isinstance(c, dict) or c.get("type") != "tool_use":
            continue
        n, inp = c.get("name") or "", c.get("input") or {}
        if n == "Skill" and inp.get("skill"):
            out.append(("skill", kimlik(inp["skill"]), None))
        elif n in ("Agent", "Task"):
            out.append(("agent", kimlik(inp.get("subagent_type") or "general-purpose"), inp.get("model") or None))
        elif n == "Workflow":
            if inp.get("name"):
                out.append(("workflow", kimlik(inp["name"]), None))
            elif isinstance(inp.get("scriptPath"), str) and inp["scriptPath"].endswith(".js"):
                out.append(("workflow", kimlik(os.path.basename(inp["scriptPath"])[:-3]), None))
        elif n == "Read":
            fp = str(inp.get("file_path") or "")
            for rx in OKUMA:
                m = rx.search(fp)
                if m:
                    out.append(("read", kimlik(m.group(1)), None))
                    break
        elif n.startswith("mcp__"):
            sunucu = n.split("__")[1] if n.count("__") >= 2 else n[5:]
            if not sunucu.startswith(HOST_MCP):
                out.append(("mcp", sunucu, None))
    return out


def turlar(kayitlar):
    """Ana oturum kayıtları -> turlar [{tur, metin, ts, origin, router: [..], bilesen: [..]}]."""
    out, cur, bekleyen, asistan = [], None, [], True
    for r in kayitlar:
        a = r.get("attachment") or {}
        if r.get("type") == "attachment" and a.get("type") == "hook_additional_context" and a.get("hookEvent") == "UserPromptSubmit":
            ro = router_cikti("\n".join(x for x in (a.get("content") or []) if isinstance(x, str)))
            if ro is not None:
                (cur["router"] if cur is not None and not asistan else bekleyen).append(ro)
            continue
        ik = istem(r)
        if ik:
            cur = {"tur": ik[0], "metin": ik[1], "ts": zaman(r.get("timestamp")), "origin": r.get("turnOrigin"),
                   "router": bekleyen, "bilesen": []}
            bekleyen, asistan = [], False
            out.append(cur)
            continue
        if r.get("type") == "assistant" and not r.get("isSidechain"):
            asistan = True
            if cur is not None:
                cur["bilesen"].extend(bilesenler(r))
    for i in range(len(out) - 1):  # kuyruğa alınmış istem: fazla router çıktısı router'sız sonraki isteme kayar
        if len(out[i]["router"]) > 1 and not out[i + 1]["router"]:
            out[i + 1]["router"], out[i]["router"] = out[i]["router"][1:], out[i]["router"][:1]
    return out


def dizinle(satirlar):
    d = collections.defaultdict(list)
    for s in satirlar or []:
        d[(str(s.get("session_id") or ""), s.get("prompt_hash"))].append(s)
    return d


def en_yakin(adaylar, ts):
    if not adaylar:
        return None
    if ts is None:
        return adaylar[0]
    return min(adaylar, key=lambda s: abs(((zaman(s.get("ts")) or ts) - ts).total_seconds()))


def ad_gecer(adlar, metin):
    low = metin.lower()
    for ad in adlar:
        for a in {ad, kimlik(ad)} | {k for k, v in ALIAS.items() if v == kimlik(ad)}:
            if a and re.search(r"(?<![a-z0-9-])" + re.escape(a.lower()) + r"(?![a-z0-9-])", low):
                return True
    return False


class Motor:
    def __init__(self):
        self.etiket = collections.Counter({e: 0 for e in ETIKETLER})
        self.kayit_yok = 0
        self.oneri_say = 0
        self.oneri_acilan = 0
        self.sira = collections.Counter()
        self.bayrak = collections.Counter({k: 0 for k in ("ad_istemde", "zamanlanmis_gorev", "acildi_ad_istemde", "acildi_zamanlanmis_gorev")})
        self.atf = [0, 0]
        self.onerilen = collections.Counter()
        self.acilan = collections.Counter()
        self.kaynak = collections.Counter()
        self.mod = collections.Counter()

    def tur(self, oneriler, kullanilan, metin, zamanlanmis):
        """oneriler None: kayıt yok; []: atlandi. Etiketi döndürür."""
        if oneriler is None:
            self.kayit_yok += 1
            return None
        if not oneriler:
            self.etiket["atlandi"] += 1
            return "atlandi"
        acik = False
        for sira, ad in enumerate(oneriler):
            self.oneri_say += 1
            self.onerilen[ad] += 1
            if ad in kullanilan:
                self.oneri_acilan += 1
                self.acilan[ad] += 1
                if not acik:
                    self.sira[str(sira)] += 1
                acik = True
        etiket = "acildi" if acik else ("baska_bilesen" if kullanilan else "bilesensiz")
        self.etiket[etiket] += 1
        adda = ad_gecer(oneriler, metin)
        self.bayrak["ad_istemde"] += adda
        self.bayrak["zamanlanmis_gorev"] += zamanlanmis
        if acik:
            self.bayrak["acildi_ad_istemde"] += adda
            self.bayrak["acildi_zamanlanmis_gorev"] += zamanlanmis
        if not adda and not zamanlanmis:
            self.atf[1] += 1
            self.atf[0] += acik
        return etiket

    def ozet(self, ek=None):
        payda = self.etiket["acildi"] + self.etiket["baska_bilesen"] + self.etiket["bilesensiz"]
        o = {"etiketler": dict(self.etiket), "kayit_yok": self.kayit_yok,
             "tur_benimsenme": oran(self.etiket["acildi"], payda), "oneri_basina": oran(self.oneri_acilan, self.oneri_say),
             "atfedilebilir": oran(self.atf[0], self.atf[1]), "bayraklar": dict(self.bayrak),
             "sira": dict(sorted(self.sira.items(), key=lambda x: int(x[0]))),
             "en_cok_onerilen": [{"ad": a, "oneri": n, "acilan": self.acilan[a]} for a, n in sorted(self.onerilen.items(), key=lambda x: (-x[1], x[0]))[:15]]}
        o.update(ek or {})
        return o


def oran(pay, payda):
    return {"pay": pay, "payda": payda, "oran": round(100.0 * pay / payda, 1) if payda else None}


def ana_oturumlar(kok, esik):
    out = []
    try:
        projeler = sorted(os.listdir(kok))
    except OSError:
        return out
    for p in projeler:
        d = os.path.join(kok, p)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            yol = os.path.join(d, f)
            if f.endswith(".jsonl") and os.path.isfile(yol):
                try:
                    if os.path.getmtime(yol) >= esik:
                        out.append(yol)
                except OSError:
                    continue
    return out


def rapor(a, env=None, ek=None):
    """ek (sözlük) verilirse özet modu için doldurulur: "kullanim" [(tur epoch, kullanılan kimlikler)], "ornek_aday"
    [(karar satırı, transcript yolu, tur zamanı)]."""
    env = os.environ if env is None else env
    simdi = datetime.now(timezone.utc)
    bitis = zaman(a.until) if a.until else simdi
    if bitis is None:
        raise SystemExit("--until okunamadı: %s" % a.until)
    bas = bitis - timedelta(days=a.days)
    amc, dec = jsonl(a.amcore), jsonl(a.decisions)
    amc_d, dec_d = dizinle(amc), dizinle(dec)
    olay = jsonl(a.route_events) if getattr(a, "route_events", None) else None
    olay_d = olay_dizini(olay)
    P = profil()
    st = P.isolation_state(env) if P else None
    izol = "ok" if st and st.get("configured") and not st.get("error") else ("bozuk" if st and st.get("error") else "yapilandirilmamis")
    istemler = collections.Counter({k: 0 for k in ("toplam", "uygun", "slash", "kisa")})
    yerel, jev, tum = Motor(), Motor(), Motor()  # tum: tur başına tek motorun etiketi (yerel + jev, çift sayım yok)
    bil = {"acildi": collections.Counter(), "baska_bilesen": collections.Counter()}
    modeller = collections.Counter()
    oturum, izole = 0, 0
    ilk = son = None
    kol_b = collections.defaultdict(lambda: {"tur": 0, "oneri": 0, "acildi": 0})
    sk = {"cift": 0, "yerel_ust": 0, "jev_ust": 0, "esit": 0, "yerel_sira": collections.Counter(), "jev_sira": collections.Counter()}
    for yol in (ana_oturumlar(a.transcripts, bas.timestamp()) if izol == "ok" else []):
        kayitlar = []
        with open(yol, encoding="utf-8", errors="replace") as f:
            for s in f:
                if '"user"' not in s and '"assistant"' not in s and "hook_additional_context" not in s:
                    continue
                try:
                    kayitlar.append(json.loads(s))
                except ValueError:
                    continue
        cwd = next((r.get("cwd") for r in kayitlar if r.get("cwd")), None)
        if not cwd or P.is_isolated(cwd, st):
            izole += 1
            continue
        sid = next((str(r.get("sessionId")) for r in kayitlar if r.get("sessionId")), os.path.basename(yol)[:-6])
        oturum += 1
        for t in turlar(kayitlar):
            if t["ts"] is None or not (bas <= t["ts"] <= bitis):
                continue
            istemler["toplam"] += 1
            istemler[t["tur"]] += 1
            if t["tur"] != "uygun":
                continue
            ilk = t["ts"] if ilk is None or t["ts"] < ilk else ilk
            son = t["ts"] if son is None or t["ts"] > son else son
            ph = phash(t["metin"])
            zam = t["metin"].lstrip().startswith("<scheduled-task") or t["origin"] == "scheduled"
            kullanilan = {k for _, k, _ in t["bilesen"]}
            ana = olay_en_yakin([s for s in olay_d.get(ph) or [] if s.get("kol") != "shadow"], t["ts"])
            hedef, diger = (jev, yerel) if ana is not None and ana.get("motor") == "jev" else (yerel, jev)
            ro = t["router"][0] if t["router"] else None
            if ro is not None:
                oneriler = [kimlik(ad) for ad, tur in ro["oneriler"] if tur != "command"]
                if ro["tur"] == "oneri" and not oneriler:
                    oneriler = None  # yalnız komut önerisi: yöntem önerisi sayılmaz
                else:
                    hedef.kaynak["transcript"] += 1
            else:
                s = None if hedef is jev else en_yakin(amc_d.get((sid, ph)), t["ts"])
                oneriler = None if s is None else [kimlik(x) for x in s.get("onerilen") or []]
                if s is not None:
                    yerel.kaynak["amcore"] += 1
                elif ana is not None:
                    oneriler = [kimlik(x.get("id")) for x in [ana.get("primary")] + list(ana.get("alternatives") or []) if isinstance(x, dict)]
                    hedef.kaynak["route_events"] += 1
            if hedef is jev:
                jev.mod[str(ana.get("kol") or "?")] += 1
            kol_ve_sira(olay_d.get(ph), t["ts"], kullanilan, kol_b, sk)
            if ek is not None:
                ek.setdefault("kullanim", []).append((t["ts"].timestamp(), kullanilan))
                aday = olay_en_yakin([s for s in olay_d.get(ph) or [] if s.get("kol") != "shadow"], t["ts"]) \
                    or olay_en_yakin(olay_d.get(ph), t["ts"])
                if aday is not None and aday.get("decision_id"):
                    ek.setdefault("ornek_aday", []).append((aday, yol, t["ts"]))
            etiket = hedef.tur(dedup(oneriler), kullanilan, t["metin"], zam)
            tum.tur(dedup(oneriler), kullanilan, t["metin"], zam)
            if etiket in bil:
                for tur, k in {(tur, k) for tur, k, _ in t["bilesen"]}:
                    bil[etiket][tur + ":" + k] += 1
            if etiket is not None:
                for k, model in {(k, model) for tur, k, model in t["bilesen"] if tur == "agent"}:
                    modeller[k + ":" + (model or "varsayilan")] += 1
            j = en_yakin(dec_d.get((sid, ph)), t["ts"]) if ana is None else None
            if j is None:
                diger.tur(None, kullanilan, t["metin"], zam)
            else:
                jev.mod[str(j.get("mode") or "?")] += 1
                durum = str(j.get("durum") or "")
                kaz = j.get("kazanan") or j.get("jev_secimi")
                jev.tur([kimlik(kaz)] if durum == "oneri" and kaz else [], kullanilan, t["metin"], zam)
    return {
        "surum": SURUM, "kosu": simdi.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pencere": {"gun": a.days, "baslangic": bas.strftime("%Y-%m-%dT%H:%M:%SZ"), "bitis": bitis.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "ilk_tur": ilk.strftime("%Y-%m-%dT%H:%M:%SZ") if ilk else None, "son_tur": son.strftime("%Y-%m-%dT%H:%M:%SZ") if son else None},
        "kaynaklar": {"amcore": a.amcore, "amcore_satir": len(amc) if amc is not None else None,
                      "decisions": a.decisions, "decisions_satir": len(dec) if dec is not None else None,
                      "transcripts": a.transcripts, "oturum": oturum, "izole_atlanan_oturum": izole, "izolasyon": izol,
                      "jev_bayrak_modu": jev_bayrak_modu(env),
                      "route_events": getattr(a, "route_events", None), "route_events_satir": len(olay) if olay is not None else None},
        "route_events": olay_ozeti(olay, bas, bitis),
        "kol_benimsenme": {k: dict(v) for k, v in sorted(kol_b.items())},
        "sira_kiyasi": {**{k: v for k, v in sk.items() if not isinstance(v, collections.Counter)},
                        "yerel_sira": sira_sozlugu(sk["yerel_sira"]), "jev_sira": sira_sozlugu(sk["jev_sira"])},
        "istemler": dict(istemler),
        "motorlar": {"yerel": yerel.ozet({"kaynak": dict(yerel.kaynak)}), "jev": jev.ozet({"mod": dict(jev.mod), "kaynak": dict(jev.kaynak)})},
        "tum_turlar": tum.ozet(),
        "bilesenler": {k: dict(v) for k, v in bil.items()},
        "ajan_modelleri": dict(modeller),
    }


def jev_bayrak_modu(env):
    """flags.json jev-router.mode (router.py ile aynı yol kuralı); okunamazsa None."""
    yol = env.get("AM_FLAGS_FILE") or os.path.join(env.get("HOME") or os.path.expanduser("~"), ".claude", "master-local", "flags.json")
    try:
        with open(yol, encoding="utf-8") as f:
            b = (json.load(f) or {}).get("jev-router")
    except (OSError, ValueError, AttributeError):
        return None
    return b.get("mode") if isinstance(b, dict) and isinstance(b.get("mode"), str) else None


def olay_ozeti(satirlar, bas, bitis):
    """route-events.jsonl (am-route/1) satırlarının pencere içi motor ve status kırılımı; dosya yoksa None.
    Sözleşme L ajan satırları (kaynak "ajan") karar değildir: ayrı sayılır (öneri yapılan, yapılmayan, önerilen model,
    subagent_type) ve motor, status ya da kol kırılımına girmez. istemci: aynı satırların istemciye (claude, codex; alan yoksa ya
    da null ise bilinmiyor) göre motor, status ve Jev zaman aşımı kırılımı; jev_cagri latency_ms dolu satırdır."""
    if satirlar is None:
        return None
    motor, status, ms = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter)
    kol, km = collections.Counter(), collections.defaultdict(collections.Counter)
    am, at, ak = collections.Counter(), collections.Counter(), collections.Counter()
    ist = {}
    n = an = aoneri = auyg = 0
    js, ju, jst = collections.Counter(), collections.defaultdict(collections.Counter), collections.Counter()
    au, ku, yc = {"n": 0, "esit": 0}, {"n": 0, "esit": 0}, {"n": 0, "ayni": 0, "jev_none": 0}
    for s in satirlar:
        if s.get("schema") != "am-route/1" or not isinstance(s.get("ts"), (int, float)) or isinstance(s.get("ts"), bool):
            continue
        if not (bas.timestamp() <= s["ts"] <= bitis.timestamp()):
            continue
        if s.get("kaynak") == "ajan":
            an += 1
            if s.get("model_onerilen"):
                aoneri += 1
                am[str(s["model_onerilen"])] += 1
            at[str(s.get("subagent_type") or "?")] += 1
            auyg += s.get("uygulandi") is True
            ak[str(s.get("kural") or "?")] += 1
            continue
        n += 1
        m, st = str(s.get("motor") or "?"), str(s.get("status") or "?")
        motor[m] += 1
        status[st] += 1
        ms[m][st] += 1
        i = ist.setdefault(str(s.get("istemci") or "bilinmiyor"), {"satir": 0, "motor": collections.Counter(), "status": collections.Counter(),
                                                                   "jev_cagri": 0, "zaman_asimi": 0})
        i["satir"] += 1
        i["motor"][m] += 1
        i["status"][st] += 1
        if sayi(s.get("latency_ms")):
            i["jev_cagri"] += 1
            i["zaman_asimi"] += st == "timeout"
        k = str(s.get("kol") or "?")
        kol[k] += 1
        km[k][m] += 1
        ja = s.get("jev_akis")
        if isinstance(ja, dict):
            jev_akis_say(s, ja, k, js, ju, jst, au, ku, yc)
    return {"satir": n, "motor": dict(sorted(motor.items())), "status": dict(sorted(status.items())),
            "motor_status": {k: dict(sorted(v.items())) for k, v in sorted(ms.items())},
            "istemci": {k: {**v, "motor": dict(sorted(v["motor"].items())), "status": dict(sorted(v["status"].items()))}
                        for k, v in sorted(ist.items())},
            "kol": dict(sorted(kol.items())), "kol_motor": {k: dict(sorted(v.items())) for k, v in sorted(km.items())},
            "ajan": {"satir": an, "oneri": aoneri, "oneri_yok": an - aoneri, "model_onerilen": dict(sorted(am.items())),
                     "subagent_type": dict(sorted(at.items())), "uygulandi": auyg, "kural": dict(sorted(ak.items()))},
            "jev_akis": {"satir": dict(sorted(js.items())), "uygulanan": {k: dict(sorted(v.items())) for k, v in sorted(ju.items())},
                         "asama_uyumu": au, "jev_stage": dict(sorted(jst.items())), "kume_uyumu": ku, "yerel_connector": yc}}


def jev_akis_say(s, ja, kol, js, ju, jst, au, ku, yc):
    """Bir karar satırının jev_akis katkısı. Uyum yalnız Jev'in uygulamadığı alanda ölçülür (yerel değer kazanmışsa)."""
    js[kol] += 1
    uyg = [str(x) for x in ja.get("uygulanan") or [] if isinstance(x, str)]
    for a in uyg:
        ju[kol][a] += 1
    st = ja.get("stage") if isinstance(ja.get("stage"), str) else None
    if st:
        jst[st] += 1
    yerel = [x for x in (s.get("stage"), s.get("growth")) if isinstance(x, str)]
    if st and yerel and not {"stage", "growth"} & set(uyg):
        au["n"] += 1
        au["esit"] += st in yerel
    jk = [x for x in ja.get("clusters") or [] if isinstance(x, str)]
    yk = [x for x in s.get("clusters") or [] if isinstance(x, str)]
    if jk and yk and "clusters" not in uyg:
        ku["n"] += 1
        ku["esit"] += jk[0] in yk
    con = s.get("connector") if isinstance(s.get("connector"), dict) else None
    if con and "connector" not in uyg:
        yc["n"] += 1
        yc["ayni"] += ja.get("connector") == con.get("id")
        np_ = ja.get("connector_none_p")
        yc["jev_none"] += isinstance(np_, (int, float)) and not isinstance(np_, bool) and np_ >= 0.5


def istemci_satirlari(ist):
    """İstemci başına bir satır. Benimsenme yalnız Claude transcript'lerinden ölçülür; Codex kaydı okunmaz."""
    say = lambda c: ", ".join("%s %d" % kv for kv in c.items()) or "-"
    return ["- İstemci %s: satır %d; motor: %s; status: %s; Jev zaman aşımı %s%s" % (
        k, v["satir"], say(v["motor"]), say(v["status"]), yuzde(oran(v["zaman_asimi"], v["jev_cagri"])),
        "; benimsenme ölçülmedi" if k == "codex" else "") for k, v in (ist or {}).items()]


def jev_akis_satiri(ja):
    sat = ", ".join("%s %d" % kv for kv in (ja.get("satir") or {}).items())
    if not sat:
        return "- Jev akış: satır -"
    u = ", ".join("%s (%s)" % (k, ", ".join("%s %d" % kv for kv in v.items())) for k, v in (ja.get("uygulanan") or {}).items())
    au, ku, yc = ja["asama_uyumu"], ja["kume_uyumu"], ja["yerel_connector"]
    return ("- Jev akış: satır %s; uygulanan: %s; aşama uyumu %d/%d; küme uyumu %d/%d; yerel connector %d (Jev aynı %d, Jev none %d); "
            "Jev aşama: %s" % (sat, u or "-", au["esit"], au["n"], ku["esit"], ku["n"], yc["n"], yc["ayni"], yc["jev_none"],
                                ", ".join("%s %d" % kv for kv in (ja.get("jev_stage") or {}).items()) or "-"))


def sira_sozlugu(c):
    return dict(sorted(c.items(), key=lambda x: (x[0] == "yok", int(x[0]) if x[0].isdigit() else 0)))


def kol_ve_sira(adaylar, ts, kullanilan, kol_b, sk):
    """Tura en yakın route-events satırları: shadow dışı satırla kol başına benimsenme; jev_siralama dolu satırla
    kullanılan her bileşenin yerel_siralama ve jev_siralama sırası (ikisinde de yoksa sayılmaz)."""
    ana = olay_en_yakin([s for s in adaylar or [] if s.get("kol") != "shadow"], ts)
    if ana is not None:
        b = kol_b[str(ana.get("kol") or "?")]
        b["tur"] += 1
        oneriler = {kimlik(x.get("id")) for x in [ana.get("primary")] + list(ana.get("alternatives") or []) if isinstance(x, dict)}
        b["oneri"] += bool(oneriler)
        b["acildi"] += bool(oneriler & kullanilan)
    jev = olay_en_yakin([s for s in adaylar or [] if s.get("jev_siralama")], ts)
    if jev is None:
        return
    yerel_l = [kimlik(x) for x in jev.get("yerel_siralama") or []]
    jev_l = [kimlik(x) for x in jev.get("jev_siralama") or []]
    for k in sorted(kullanilan):
        y = yerel_l.index(k) if k in yerel_l else None
        j = jev_l.index(k) if k in jev_l else None
        if y is None and j is None:
            continue
        sk["cift"] += 1
        sk["yerel_sira"][str(y) if y is not None else "yok"] += 1
        sk["jev_sira"][str(j) if j is not None else "yok"] += 1
        if y == j:
            sk["esit"] += 1
        elif j is None or (y is not None and y < j):
            sk["yerel_ust"] += 1
        else:
            sk["jev_ust"] += 1


def olay_dizini(satirlar):
    d = collections.defaultdict(list)
    for s in satirlar or []:
        if s.get("schema") == "am-route/1" and s.get("prompt_hash") and isinstance(s.get("ts"), (int, float)):
            d[s["prompt_hash"]].append(s)
    return d


def olay_en_yakin(adaylar, ts, pencere=600):
    """Aynı prompt_hash'li, tura en yakın (en çok pencere sn) route-events satırı; oturum kimliği nesnede yok."""
    if not adaylar or ts is None:
        return None
    s = min(adaylar, key=lambda x: abs(x["ts"] - ts.timestamp()))
    return s if abs(s["ts"] - ts.timestamp()) <= pencere else None


def dedup(oneriler):
    if oneriler is None:
        return None
    out = []
    for x in oneriler:
        if x and x not in out:
            out.append(x)
    return out


# ---- özet modu (--ozet; ops-report Yönlendirme bölümü, setup-audit-collect ops alanı) ----------------------------
OZET_SEMA = "am-route-ozet/1"
TC_ATLA = {".git", "node_modules", ".venv", "venv", "__pycache__", ".cache", ".Trash", "Library", "dist", "build"}
KOL_NOTU = ("yalnız yön göstergesi: kol başına yaklaşık 186 tur gerekir; karar eşleştirilmiş sıra kıyası, faz sonu held-out ve "
            "haftalık yargıçla verilir")


def sayi(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def p95(degerler):
    """En yakın sıra yöntemi; boş listede None."""
    if not degerler:
        return None
    d = sorted(degerler)
    return d[max(0, int(math.ceil(0.95 * len(d))) - 1)]


def olay_ek(satirlar, bas, bitis):
    """Pencere içi karar satırlarının (ajan satırı hariç) gecikme, USD ve Jev hata özeti. Jev satırı: latency_ms dolu
    (Jev alt süreci çağrıldı); hata oranı error ve timeout status'unun bu satırlara oranı."""
    lat, usd, nusd, jev = [], 0.0, 0, collections.Counter()
    for s in satirlar or []:
        if s.get("schema") != "am-route/1" or not sayi(s.get("ts")) or s.get("kaynak") == "ajan":
            continue
        if not (bas.timestamp() <= s["ts"] <= bitis.timestamp()):
            continue
        if sayi(s.get("usd")):
            usd += s["usd"]
            nusd += 1
        if sayi(s.get("latency_ms")):
            lat.append(s["latency_ms"])
            jev["satir"] += 1
            jev["hata"] += s.get("status") == "error"
            jev["zaman_asimi"] += s.get("status") == "timeout"
    n = jev["satir"]
    return {"latency": {"n": len(lat), "p95_ms": p95(lat)}, "usd": {"toplam": round(usd, 6), "satir": nusd},
            "jev": {"satir": n, "hata": jev["hata"], "zaman_asimi": jev["zaman_asimi"],
                    "oran": round(100.0 * (jev["hata"] + jev["zaman_asimi"]) / n, 1) if n else None}}


def kol_farki(kol_b):
    """inject eksi kontrol: öneri verilen turda önerilerden birinin açılma oranı, yüzde puan; Wald %95 aralığı."""
    def kol(k):
        v = kol_b.get(k) or {}
        n, ac = int(v.get("oneri") or 0), int(v.get("acildi") or 0)
        return {"n": n, "acildi": ac, "oran": round(100.0 * ac / n, 1) if n else None}
    i, k = kol("inject"), kol("kontrol")
    o = {"inject": i, "kontrol": k, "fark": None, "ci95": None, "not": KOL_NOTU}
    if i["n"] and k["n"]:
        p1, p2 = i["acildi"] / float(i["n"]), k["acildi"] / float(k["n"])
        d, se = p1 - p2, math.sqrt(p1 * (1 - p1) / i["n"] + p2 * (1 - p2) / k["n"])
        o.update(fark=round(100 * d, 1), ci95=[round(100 * (d - 1.96 * se), 1), round(100 * (d + 1.96 * se), 1)])
    return o


def toolchain_dosyalari(kokler, P, st, derinlik=5, sinir=500):
    """Köklerde en çok derinlik düzeyde toolchain.json yolları ve atlanan yalıtık dosya sayısı."""
    out, izole, gorulen = [], 0, set()
    for kok in kokler:
        kok = os.path.abspath(os.path.expanduser(str(kok)))
        if not os.path.isdir(kok):
            continue
        taban = kok.rstrip(os.sep).count(os.sep)
        for d, alt, dosyalar in os.walk(kok):
            alt[:] = sorted(x for x in alt if x not in TC_ATLA and not x.startswith("."))
            if d.count(os.sep) - taban >= derinlik:
                alt[:] = []
            if "toolchain.json" in dosyalar:
                y = os.path.join(d, "toolchain.json")
                if y in gorulen:
                    continue
                gorulen.add(y)
                if P.is_isolated(y, st):
                    izole += 1
                elif len(out) < sinir:
                    out.append(y)
    return out, izole


def plan_satiri(kokler, P, st, izol, bas, bitis, kullanim):
    """Plan birincil satırı açılma oranı: pencere içi toolchain.json satırlarının birincili, toolchain zamanından sonra bir
    turda kullanıldı mı. Kök, dosya ya da izolasyon yoksa durum olculmedi."""
    if izol != "ok":
        return {"durum": "olculmedi", "neden": "izolasyon yapılandırması yok ya da bozuk: transcript okunmadı"}
    if not kokler:
        return {"durum": "olculmedi", "neden": "artefakt kökü yok (--toolchain-root ya da profil paths)"}
    yollar, izole = toolchain_dosyalari(kokler, P, st)
    dosya = satir = acilan = evet = hayir = 0
    for y in yollar:
        try:
            with open(y, encoding="utf-8") as f:
                tc = json.load(f)
        except (OSError, ValueError):
            continue
        if not isinstance(tc, dict) or tc.get("schema") != "am-toolchain/1" or not sayi(tc.get("ts")):
            continue
        if not (bas.timestamp() <= tc["ts"] <= bitis.timestamp()):
            continue
        dosya += 1
        for r in tc.get("satirlar") or []:
            if not isinstance(r, dict):
                continue
            b = r.get("birincil")
            bid = kimlik(b.get("id") if isinstance(b, dict) else b)
            if not bid:
                continue
            satir += 1
            evet += r.get("karar") == "EVET"
            hayir += r.get("karar") == "HAYIR"
            acilan += any(ts >= tc["ts"] and bid in k for ts, k in kullanim)
    if not dosya:
        return {"durum": "olculmedi", "neden": "pencere içinde toolchain.json yok", "izole_atlanan": izole}
    return {"durum": "olculdu", "dosya": dosya, "satir": satir, "acilan": acilan,
            "oran": round(100.0 * acilan / satir, 1) if satir else None, "evet": evet, "hayir": hayir, "izole_atlanan": izole}


def konum_ref(yol):
    """Opak transcript referansı: "<proje>/<oturum>.jsonl" (kökten bağımsız son iki parça) sha256'sının ilk 16 hanesi."""
    rel = "/".join(os.path.normpath(str(yol)).split(os.sep)[-2:])
    return hashlib.sha256(rel.encode("utf-8")).hexdigest()[:16]


def konum_coz(kok, ref):
    """Referansı transcripts kökündeki ana oturumlarda hash eşleştirerek yola çevirir; yoksa None."""
    for yol in ana_oturumlar(kok, 0):
        if konum_ref(yol) == ref:
            return yol
    return None


def yargic_ornegi(adaylar, n, tohum):
    """Transcript turuyla eşleşen kararlardan deterministik örneklem (karar kimliği sha256 sırası); istem metni yok."""
    tekil = {}
    for s, yol, ts in adaylar or []:
        tekil.setdefault(str(s["decision_id"]), (s, yol, ts))
    sirali = sorted(tekil.items(), key=lambda kv: hashlib.sha256((tohum + kv[0]).encode()).hexdigest())[:n]
    kayit = []
    for did, (s, yol, ts) in sirali:
        pr = s.get("primary")
        kayit.append({"decision_id": did, "prompt_hash": s.get("prompt_hash"), "ts": s.get("ts"), "kol": s.get("kol"),
                      "motor": s.get("motor"), "status": s.get("status"),
                      "primary": pr.get("id") if isinstance(pr, dict) else None,
                      "alternatives": [x.get("id") for x in s.get("alternatives") or [] if isinstance(x, dict) and x.get("id")],
                      "konum": {"ref": konum_ref(yol), "tur_ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ")}})
    return {"hedef": n, "aday": len(tekil), "kararlar": kayit,
            "not": "" if len(kayit) >= 20 else "örneklem 20'den az: %d karar" % len(kayit)}


def ozet(a, env=None):
    env = os.environ if env is None else env
    ek = {}
    d = rapor(a, env, ek)
    bitis = zaman(d["pencere"]["bitis"])
    bas = zaman(d["pencere"]["baslangic"])
    P = profil()
    st = P.isolation_state(env) if P else None
    kokler = list(getattr(a, "toolchain_root", None) or [])
    if not kokler and P:
        try:
            pa = (P.load(env=env) or {}).get("paths") or {}
        except Exception:  # noqa: BLE001
            pa = {}
        kokler = [pa[k] for k in ("hq_root", "code_root", "content_root") if pa.get(k)]
    olay = jsonl(a.route_events) if getattr(a, "route_events", None) else None
    ro = d.get("route_events")
    y, j, b = d["motorlar"]["yerel"], d["motorlar"]["jev"], d["tum_turlar"]
    alt = lambda m: {"tur_benimsenme": m["tur_benimsenme"], "atfedilebilir": m["atfedilebilir"], "oneri_basina": m["oneri_basina"]}
    n = int(getattr(a, "ornek", 30) or 0)
    o = {"schema": OZET_SEMA, "surum": SURUM, "kosu": d["kosu"], "pencere": d["pencere"],
         "tur_benimsenme": b["tur_benimsenme"], "atfedilebilir": b["atfedilebilir"], "oneri_basina": b["oneri_basina"],
         "yerel_motoru": alt(y), "jev_motoru": alt(j),
         "satir": ro["satir"] if ro else None, "status": ro["status"] if ro else None, "motor": ro["motor"] if ro else None,
         "kol": ro["kol"] if ro else None, "sira_kiyasi": d["sira_kiyasi"], "kol_farki": kol_farki(d["kol_benimsenme"]),
         "plan_satiri": plan_satiri(kokler, P, st, d["kaynaklar"]["izolasyon"], bas, bitis, ek.get("kullanim") or []) if P else
         {"durum": "olculmedi", "neden": "profile.py yüklenemedi"},
         "yargic_ornegi": yargic_ornegi(ek.get("ornek_aday"), n, d["pencere"]["bitis"]) if n > 0 else None,
         "kaynaklar": {k: d["kaynaklar"][k] for k in ("oturum", "izole_atlanan_oturum", "izolasyon", "route_events_satir")}}
    o.update(olay_ek(olay, bas, bitis) if olay is not None else
             {"latency": {"n": 0, "p95_ms": None}, "usd": {"toplam": 0.0, "satir": 0}, "jev": {"satir": 0, "hata": 0, "zaman_asimi": 0, "oran": None}})
    return o


def yuzde(o):
    return "%d/%d (%s)" % (o["pay"], o["payda"], "-" if o["oran"] is None else ("%%%.1f" % o["oran"]).replace(".", ","))


def markdown(d):
    p, k, y = d["pencere"], d["kaynaklar"], d["motorlar"]["yerel"]
    L = ["# Yönlendirme benimsenme raporu (v%d)" % d["surum"], "",
         "- Koşu: %s" % d["kosu"],
         "- Pencere: %s .. %s (%d gün; ilk tur %s, son tur %s)" % (p["baslangic"], p["bitis"], p["gun"], p["ilk_tur"] or "-", p["son_tur"] or "-"),
         "- Kaynak: %d oturum, %s izole oturum atlandı, izolasyon %s; amcore %s satır, decisions %s satır" % (
             k["oturum"], k["izole_atlanan_oturum"], k["izolasyon"], k["amcore_satir"], k["decisions_satir"]),
         "- İstemler: %(toplam)d (uygun %(uygun)d, slash %(slash)d, kısa %(kisa)d)" % d["istemler"], "",
         "## Yerel motor (z2o-os router)", "",
         "- Tur benimsenmesi: " + yuzde(y["tur_benimsenme"]),
         "- Öneri başına benimsenme: " + yuzde(y["oneri_basina"]),
         "- Atfedilebilir benimsenme: " + yuzde(y["atfedilebilir"]) + " (ad_istemde ve zamanlanmis_gorev hariç)",
         "- Etiketler: " + ", ".join("%s %d" % (e, y["etiketler"][e]) for e in ETIKETLER) + "; kayıt yok %d" % y["kayit_yok"],
         "- Bayraklar: " + ", ".join("%s %d" % kv for kv in y["bayraklar"].items()),
         "- Sıra dağılımı (0 = ilk öneri): " + (", ".join("%s: %d" % kv for kv in y["sira"].items()) or "-"),
         "- Öneri kaynağı: " + (", ".join("%s %d" % kv for kv in sorted(y["kaynak"].items())) or "-"), "",
         "## Motor kırılımı", "", "| Motor | Tur benimsenmesi | Öneri başına | Atfedilebilir | acildi | baska_bilesen | bilesensiz | atlandi | kayıt yok |",
         "|---|---|---|---|---|---|---|---|---|"]
    for ad, m in d["motorlar"].items():
        e = m["etiketler"]
        L.append("| %s | %s | %s | %s | %d | %d | %d | %d | %d |" % (ad, yuzde(m["tur_benimsenme"]), yuzde(m["oneri_basina"]),
                 yuzde(m["atfedilebilir"]), e["acildi"], e["baska_bilesen"], e["bilesensiz"], e["atlandi"], m["kayit_yok"]))
    ro = d.get("route_events")
    L += ["", "## route-events (am-route/1)", ""]
    if ro is None:
        L.append("- dosya yok")
    else:
        L.append("- Satır: %d; motor: %s; status: %s" % (ro["satir"], ", ".join("%s %d" % kv for kv in ro["motor"].items()) or "-",
                                                      ", ".join("%s %d" % kv for kv in ro["status"].items()) or "-"))
        for m, c in ro["motor_status"].items():
            L.append("- %s: %s" % (m, ", ".join("%s %d" % kv for kv in c.items())))
        L += istemci_satirlari(ro.get("istemci"))
        L.append("- Kol: %s" % (", ".join("%s %d (%s)" % (k, n, ", ".join("%s %d" % kv for kv in ro["kol_motor"].get(k, {}).items()))
                                          for k, n in ro.get("kol", {}).items()) or "-"))
        aj = ro.get("ajan") or {}
        L.append("- Ajan satırı: %d (model önerisi %d, öneri yok %d, uygulanan %d); önerilen: %s; kural: %s" % (
            aj.get("satir", 0), aj.get("oneri", 0), aj.get("oneri_yok", 0), aj.get("uygulandi", 0),
            ", ".join("%s %d" % kv for kv in (aj.get("model_onerilen") or {}).items()) or "-",
            ", ".join("%s %d" % kv for kv in (aj.get("kural") or {}).items()) or "-"))
        L.append(jev_akis_satiri(ro.get("jev_akis") or {}))
    kb = d.get("kol_benimsenme") or {}
    L.append("- Kol başına benimsenme (öneri açılan / öneri verilen / tur): " + (
        ", ".join("%s %d/%d/%d" % (k, v["acildi"], v["oneri"], v["tur"]) for k, v in kb.items()) or "-"))
    sk = d.get("sira_kiyasi") or {}
    L.append("- Sıra kıyası (kullanılan bileşen, aynı karar): %d çift; jev önde %d, yerel önde %d, eşit %d; yerel sıra %s; jev sıra %s" % (
        sk.get("cift", 0), sk.get("jev_ust", 0), sk.get("yerel_ust", 0), sk.get("esit", 0),
        ", ".join("%s: %d" % kv for kv in (sk.get("yerel_sira") or {}).items()) or "-",
        ", ".join("%s: %d" % kv for kv in (sk.get("jev_sira") or {}).items()) or "-"))
    jm = d["motorlar"]["jev"].get("mod") or {}
    L += ["", "Jev modu: bayrak %s; tur: %s" % (k.get("jev_bayrak_modu") or "-", ", ".join("%s %d" % kv for kv in sorted(jm.items())) or "-"), "",
          "## En çok önerilen (yerel; öneri / açılan)", ""]
    L += ["- %s: %d / %d" % (r["ad"], r["oneri"], r["acilan"]) for r in y["en_cok_onerilen"]] or ["- yok"]
    L += ["", "## Turda kullanılan bileşenler", ""]
    for et, c in d["bilesenler"].items():
        L.append("- %s: %s" % (et, ", ".join("%s %d" % kv for kv in sorted(c.items(), key=lambda x: (-x[1], x[0]))[:15]) or "-"))
    L.append("- ajan modelleri: " + (", ".join("%s %d" % kv for kv in sorted(d["ajan_modelleri"].items())) or "-"))
    return "\n".join(L) + "\n"


def main(argv=None):
    dz = os.environ.get("AM_JEV_ROUTER_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "master-local", "jev-router")
    ap = argparse.ArgumentParser(description="Yönlendirme benimsenme raporu (salt-okuma).")
    ap.add_argument("--amcore", default=os.path.join(dz, "amcore.jsonl"))
    ap.add_argument("--decisions", default=os.path.join(dz, "decisions.jsonl"))
    ap.add_argument("--route-events", dest="route_events", default=os.path.join(
        os.environ.get("AM_ROUTER_EVENTS_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "master-local", "router"), "route-events.jsonl"))
    ap.add_argument("--transcripts", default=os.path.join(os.path.expanduser("~"), ".claude", "projects"))
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--until", help="pencere sonu, ISO 8601 (varsayılan şimdi)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--ozet", action="store_true", help="am-route-ozet/1 JSON (ops-report Yönlendirme bölümü)")
    ap.add_argument("--toolchain-root", dest="toolchain_root", action="append", help="özet: toolchain.json kökü (tekrarlanabilir)")
    ap.add_argument("--ornek", type=int, default=30, help="özet: yargıç örneklemi (0 kapalı, en çok 100)")
    ap.add_argument("--konum-coz", dest="konum_coz", metavar="REF", help="yargıç: konum.ref'in transcript yolunu yazar")
    a = ap.parse_args(argv)
    if a.konum_coz is not None:
        if not re.fullmatch(r"[0-9a-f]{16}", a.konum_coz):
            ap.error("--konum-coz 16 haneli küçük harf hex olmalı")
        yol = konum_coz(a.transcripts, a.konum_coz)
        if not yol:
            sys.stderr.write("route_report: konum bulunamadı\n")
            return 1
        sys.stdout.write(yol + "\n")
        return 0
    if a.days <= 0 or a.days > 365:
        ap.error("--days 1..365 olmalı")
    if a.ornek < 0 or a.ornek > 100:
        ap.error("--ornek 0..100 olmalı")
    if a.ozet:
        sys.stdout.write(json.dumps(ozet(a), ensure_ascii=False, indent=1, sort_keys=True) + "\n")
        return 0
    d = rapor(a)
    sys.stdout.write(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n" if a.json else markdown(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
