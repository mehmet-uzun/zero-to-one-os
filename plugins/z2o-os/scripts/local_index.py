#!/usr/bin/env python3
"""Yerel yönlendirme indeksleri: index.local.json (elle overlay) ve index.native.json (kurulu native skill'ler).

Plugin ile dağıtılır; repo klonu olmayan kullanıcıda da çalışır. tools/build-index.py ortak ayrıştırıcıları buradan alır.

Kullanım:
  local_index.py [--local DIR] [--out DOSYA] [--json]
      DIR/<ad>/SKILL.md ve DIR/<küme>/<ad>/SKILL.md yöntemlerini DIR/index.local.json dosyasına yazar.
      DIR: --local, MASTER_LOCAL_DIR ya da ~/.claude/master-local; dizin yoksa hiçbir şey yazmaz.
      Çıktının yanına index.repo.tf.marshal (router'ın repo index.json ve index.local.json birleşimi tokenizasyonu; anahtar:
      Python sürümü, iki indeksin sha256'sı, router.py sha256 ve birleşik ad sırası). --native ve --native --eskiyse (güncel
      native indekste de) aynı önbelleği tazeler; router yalnız okur.
  local_index.py --native [--claude-home DIR] [--proje DIR]... [--mcp-sablon DIR] [--cowork-rpm DIR] [--etiketler DOSYA]
                 [--out DOSYA] [--json]
      Native havuz: kullanıcı skill'leri (~/.claude/skills/<ad>/SKILL.md), skills-dir plugin alt skill'leri
      (<ad>/.claude-plugin/plugin.json + <ad>/skills/<alt>/SKILL.md), skills/synced, plugins/synced, etkin cache
      plugin'leri (installed_plugins.json; zero-to-one-os pazarındakiler hariç, onlar repo indeksinde), workflows/*.js
      (meta.description) ve proje kapsamı (project-scoped kurulumlar, proje .claude/settings*.json enabledPlugins,
      proje .claude/skills). Varsayılan çıktı: $MASTER_LOCAL_DIR/index.native.json; yanına index.native.tf.marshal (router
      tokenizasyon önbelleği; anahtar: Python sürümü, index.native.json ve router.py sha256).
      Kategori klasörleri (kendi SKILL.md'si olmayan klasördeki iç içe SKILL.md'ler) alınmaz. Cowork rpm dizini
      (--cowork-rpm, yoksa profil router.cowork_rpm; varsayılan kapalı) plugin_<id>/skills/<ad>/SKILL.md'leri koken
      "cowork-rpm" ile ekler; aynı tam adda synced ya da cache kopyası kalır.
  local_index.py --native --durum [--claude-home DIR] [--proje DIR]... [--out DOSYA]
      Salt-okuma tazelik kontrolü (native_eski): bayatsa nedenleri satır satır yazar, çıkış 1; güncelse çıktısız, çıkış 0.
  Bilinmeyen bayrak hata verir (çıkış 2); --help hiçbir dosya yazmaz.

Native girdi: ad (tam ad), fm_ad, kaynak "native", koken, tur (skill|workflow), ns, kume "native:<ns>", tetik (ilk 600
karakter), ornek ("When to use" ya da benzeri bölümün maddeleri ve frontmatter examples), anahtar (frontmatter keywords),
etiket (tags), oneri, onay, kapsam (user|project), proje_yolu, yol. oneri false: disable-model-invocation true,
skillOverrides kapalı ya da permissions deny Skill(x); ask'ta Skill(x) onay true. enabledPlugins false olan plugin düşer.
skillOverrides değer şeması doğrulanmadı: bilinmeyen değerde girdi tutulur, özete uyarı yazılır.
Proje ayarındaki enabledPlugins false, kullanıcı kapsamlı girdiyi silmez; girdiye kapali_projeler olarak yazılır.
Agent türü: ~/.claude/agents/*.md, proje .claude/agents/*.md ve plugin agents/*.md (tur agent, plugin'de ad "<ns>:<ad>").
Connector türü (tur connector, ns mcp): ~/.claude.json mcpServers (kullanıcı) ve projects.<yol>.mcpServers (proje), proje .mcp.json,
plugin .mcp.json ya da plugin.json mcpServers (zero-to-one-os pazarındaki plugin'lerden yalnız MCP alınır) ve repo MCP şablonları
(plugins/mcp/servers/*.json + .md; dizin --mcp-sablon ya da MASTER_MCP_SABLON, boş değer kapatır; kurulu false). Girdi yalnız ad,
aciklama (tek satır: şablon .md'sinin ilk paragrafının ilk cümlesi, yoksa sunucu adı), yazma, ucretli, arac_oneki ve kurulu taşır;
komut, argüman, env, URL ve header değerleri indekse asla yazılmaz. yazma/ucretli: şablon .md'sinde açık satır ("Yazma: hayır",
"Write: no", "Ücretli: evet", "Paid: yes") ya da _meta/<şablon>.json "yazma"/"ucretli" (bool ya da sunucu adına göre bool);
argümanda --read-only yazma false; başka durumda null.
claude.ai connector'ları (koken claudeai, ns claudeai): ~/.claude.json claudeAiMcpEverConnected düz adları ("claude.ai Gmail"); ad
bu düz ad, fm_ad uygulama adının kısaltması, arac_oneki null (UUID yazılmaz), toolsearch anahtar kelimesi ve esanlam terimleri
CLAUDEAI_ESANLAM'dan (bilinmeyen uygulamada küçük harfli uygulama adı). Liste geçmişte bağlananları da içerebilir; kurulu true.
Her girdiye etiketler alanı (core/router/etiketler.json, kimlik = ad; yoksa []) eklenir.
<master-local>/tetik-ek.json varsa oradaki ek arama terimleri iki indekste de anahtar alanına eklenir (başka dildeki istemler için). İndeksin başında kaynak_izi.mcp:
mcpServers adlarının, --read-only işaretinin ve claude.ai connector adlarının sha256'sı (sır değeri girmez); native_eski()
~/.claude.json'ı yalnız bu iz değişince bayat sayar. Tazelik (sync-doctor C7 ile ortak kaynak listesi): native_kaynaklari(), native_eski().
v1 dışında: plugin komutları, yerleşik skill'ler, managed settings, proje workflow'ları.
Yalnız standart kütüphane, Python 3.9.
"""
import fnmatch, hashlib, json, os, re, sys
from pathlib import Path

HARIC_PAZAR = "zero-to-one-os"
TETIK_EK = "tetik-ek.json"
ETIKET_DOSYASI = Path(__file__).resolve().parent.parent / "router" / "etiketler.json"
SABLON_VARSAYILAN = Path(__file__).resolve().parent.parent.parent / "mcp" / "servers"
IZ_DESEN = re.compile(rb'"kaynak_izi"\s*:\s*\{\s*"mcp"\s*:\s*"([0-9a-f]{64})"')
EVET = {"evet", "yes", "true", "var", "açık"}
HAYIR = {"hayır", "hayir", "no", "false", "yok", "kapalı"}
DISLANAN_TUR = {"hook", "rule", "mcp", "output-style"}
KULLANIM = re.compile(r"^(#{2,4})\s*(?:when to use(?: this(?: skill)?)?|use (?:this skill )?when|when to apply|"
                      r"when this skill (?:activates|applies)|trigger phrases|triggers|ne zaman kullan\w*)\s*:?\s*$", re.I | re.M)
KAPALI_DEGER = {"off", "false", "disabled", "disable", "hidden", "never", "deny"}
ACIK_DEGER = {"on", "true", "enabled", "enable", "auto", "default", "allow"}


def fm(metin):
    m = re.match(r"^---\s*\n(.*?)\n---", metin, re.S)
    alan = {}
    if not m:
        return alan
    govde = m.group(1)
    for anahtar in ("name", "description", "type", "cluster", "keywords", "tags", "examples", "disable-model-invocation", "index"):
        k = re.search(rf"^{anahtar}\s*:\s*(.*?)(?=^\S[\w-]*\s*:|\Z)", govde, re.S | re.M)
        if k:
            deger = k.group(1).strip()
            if anahtar in ("keywords", "tags", "examples"):
                deger = [x.strip(" -'\"[]") for x in re.split(r"[,\n]", deger) if x.strip(" -'\"[]")]
            else:
                deger = re.sub(r"\s+", " ", deger).strip("'\"|> ")
            alan[anahtar] = deger
    return alan


def yan_meta(dosya):
    """_meta.json: skill klasöründe ya da plugins/<paket>/_meta/<ad>.json."""
    aday = [dosya.parent / "_meta.json"]
    paket = next((p for p in dosya.parents if p.parent.name == "plugins"), None)
    if paket:
        aday.append(paket / "_meta" / f"{dosya.stem}.json")
    for a in aday:
        if a.exists():
            try:
                return json.loads(a.read_text(encoding="utf-8"))
            except ValueError:
                return {}
    return {}


def liste(deger):
    if isinstance(deger, str):
        return [x.strip() for x in re.split(r"[,\n]", deger) if x.strip()]
    return [str(x) for x in (deger or [])]


def kisalt(metin, n):
    """n karakteri aşan metni kelime sınırında keser, sona "…" ekler (toplam en çok n); tek uzun kelimede sert kesim."""
    if len(metin) <= n:
        return metin
    govde = metin[:n - 1]
    if not metin[n - 1].isspace():
        i = govde.rfind(" ")
        if i > 0:
            govde = govde[:i]
    return govde.rstrip(" ,;:.-") + "…"


def etiketler_oku(yol=None):
    """etiketler.json: {kimlik: {"etiketler": [...], "kaynak": ...}}; okunamazsa {}."""
    try:
        veri = json.loads(Path(yol or ETIKET_DOSYASI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return veri if isinstance(veri, dict) else {}


def etiket_birlestir(belgeler, harita, kimlik):
    """Her belgeye etiketler alanı: harita[kimlik(b)]["etiketler"], yoksa []."""
    for b in belgeler:
        g = harita.get(kimlik(b))
        b["etiketler"] = list(g.get("etiketler") or []) if isinstance(g, dict) else []
    return belgeler


def router_modulu():
    """Aynı dizindeki router.py (kimlik ve tokenizasyon tek kaynaktan); bir kez yüklenir."""
    if "_router" not in ROUTER_ONBELLEK:
        import importlib.util
        spec = importlib.util.spec_from_file_location("router_li", str(Path(__file__).resolve().parent / "router.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        ROUTER_ONBELLEK["_router"] = m
    return ROUTER_ONBELLEK["_router"]


ROUTER_ONBELLEK = {}


def tetik_ek_birlestir(belgeler, dizin):
    """<master-local>/tetik-ek.json ({ad: "terim, terim" ya da [terim]}): kullanıcının dilindeki ek arama terimleri anahtar
    alanına eklenir, tetik değişmez. Dosya yok, bozuk ya da değer başka türdeyse girdi olduğu gibi kalır."""
    ek = json_oku(Path(dizin) / TETIK_EK)
    for b in belgeler if isinstance(ek, dict) else ():
        if isinstance(ek.get(b["ad"]), (str, list)):
            b["anahtar"] = [*liste(b.get("anahtar")), *liste(ek[b["ad"]])]
    return belgeler


def belge(dosya, tur_varsayilan, kume_varsayilan="", yerel=False, plugin=None, kok=None, cekirdek=None):
    """Repo ya da yerel overlay girdisi. Repo girdisinde yol çekirdeğe (yoksa repo köküne) göre görelidir."""
    meta = fm(dosya.read_text(encoding="utf-8", errors="replace"))
    ym = yan_meta(dosya)
    if ym:
        meta = {**meta, "name": ym.get("ad") or meta.get("name"), "description": ym.get("tetik") or meta.get("description"),
                "type": ym.get("tur") or meta.get("type"), "cluster": ym.get("kume") or meta.get("cluster"),
                "keywords": ym.get("anahtar") or meta.get("keywords", [])}
        meta["_amac"] = ym.get("amac", "")
        meta["_ornek"] = ym.get("ornekler") or meta.get("examples", [])
        meta["_etiket"] = ym.get("etiketler") or meta.get("tags", [])
        meta["_durum"] = ym.get("durum")
        meta["_indeks"] = ym.get("indeks", True)
        meta["_istem_kapsami"] = ym.get("istem_kapsami")
    if not meta.get("name") or not meta.get("description"):
        return None
    tur = meta.get("type") or tur_varsayilan
    if tur in DISLANAN_TUR or meta.get("_indeks") is False or str(meta.get("index", "")).lower() == "false":
        return None
    if yerel:
        yol = str(dosya.resolve())
    else:
        try:
            yol = str(dosya.relative_to(cekirdek))
        except ValueError:
            yol = str(dosya.relative_to(kok))
    kayitli = not yerel and not str(dosya).startswith(str(cekirdek / "library"))
    durum = meta.get("_durum") if meta.get("_durum") in ("aktif", "indeksli", "kapali") else ("aktif" if kayitli else "indeksli")
    if plugin and durum == "kapali":
        return None
    return {
        "ad": meta["name"],
        "tur": tur,
        "tetik": meta["description"][:600],
        "amac": meta.get("_amac", ""),
        "anahtar": meta.get("keywords", []),
        "ornek": liste(meta.get("_ornek"))[:8],
        "etiket": liste(meta.get("_etiket"))[:8],
        "kume": meta.get("cluster", kume_varsayilan),
        "yol": yol,
        "kayitli": kayitli,
        "durum": durum,
        "oneri": str(meta.get("disable-model-invocation", "")).lower() != "true",
        **({"yerel": True} if yerel else {}),
        **({"plugin": plugin} if plugin else {}),
        **({"istem_kapsami": meta["_istem_kapsami"]} if meta.get("_istem_kapsami") else {}),
    }


def yerel_dizin(arg=None):
    return Path(arg or os.environ.get("MASTER_LOCAL_DIR") or Path.home() / ".claude" / "master-local")


def yerel_belgeler(dizin):
    belgeler = []
    for f in sorted(list(dizin.glob("*/SKILL.md")) + list(dizin.glob("*/*/SKILL.md"))):
        b = belge(f, "skill", f.parent.parent.name if f.parent.parent != dizin else "yerel", yerel=True)
        if b:
            belgeler.append(b)
    return tetik_ek_birlestir(belgeler, dizin)


def yerel_overlay(dizin=None, hedef=None):
    """Yerel overlay dizinini tarar, DIR/index.local.json yazar. Dizin yoksa 0 döner."""
    dizin = yerel_dizin(dizin)
    if not dizin.is_dir():
        return 0
    belgeler = yerel_belgeler(dizin)
    Path(hedef or dizin / "index.local.json").write_text(json.dumps({"surum": 1, "belgeler": belgeler}, ensure_ascii=False, indent=1))
    return len(belgeler)


# --- native ---------------------------------------------------------------------------------------------------------

def json_oku(yol, varsayilan=None):
    try:
        return json.loads(Path(yol).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {} if varsayilan is None else varsayilan


def kullanim_maddeleri(metin, adet=8):
    """'When to use' ya da benzeri bölümün maddeleri; madde yoksa bölümün ilk paragrafı."""
    m = KULLANIM.search(metin)
    if not m:
        return []
    son = re.search(rf"^#{{1,{len(m.group(1))}}}\s", metin[m.end():], re.M)
    govde = metin[m.end():m.end() + son.start()] if son else metin[m.end():]
    temiz = lambda s: re.sub(r"\s+", " ", re.sub(r"[*_`]+", "", s)).strip(" :;-")[:200]
    maddeler = [temiz(x) for x in re.findall(r"^\s*(?:[-*+]|\d+[.)])\s+(.+)$", govde, re.M)]
    maddeler = [x for x in maddeler if x]
    if not maddeler:
        paragraf = next((p for p in re.split(r"\n\s*\n", govde) if p.strip() and not p.lstrip().startswith("```")), "")
        maddeler = [temiz(paragraf)] if temiz(paragraf) else []
    return maddeler[:adet]


def mtime(yol):
    try:
        return os.stat(yol).st_mtime
    except OSError:
        return None


def claude_json_yolu(ev):
    """Kullanıcı yapılandırması: ev .claude ise kardeş ~/.claude.json, değilse (CLAUDE_CONFIG_DIR) ev/.claude.json."""
    ev = Path(ev)
    return ev.parent / ".claude.json" if ev.name == ".claude" else ev / ".claude.json"


def mcp_sunuculari(cj):
    """[(kapsam, proje_yolu, sunucular)]; ~/.claude.json kullanıcı ve proje mcpServers. Değerler yalnız bellekte okunur."""
    veri = cj if isinstance(cj, dict) else json_oku(cj)
    cikti = []
    if isinstance(veri.get("mcpServers"), dict):
        cikti.append(("user", None, veri["mcpServers"]))
    for yol, p in sorted((veri.get("projects") or {}).items()):
        if isinstance(p, dict) and isinstance(p.get("mcpServers"), dict) and p["mcpServers"]:
            cikti.append(("project", yol, p["mcpServers"]))
    return cikti


def salt_okuma_arg(cfg):
    return isinstance(cfg, dict) and any(str(a) in ("--read-only", "--readonly") for a in (cfg.get("args") or []))


CLAUDEAI_ON = "claude.ai "
# uygulama (küçük harf) -> (ToolSearch anahtar kelimesi, eş anlamlılar, yazma, ücretli); terimler router.kesme_terim_var ile kelime
# başında, ekler serbest; kesme işaretli terim yalnız kesmeyle eşleşir. Çıplak "drive", "asana", "apollo", "teams", "mail" bilerek yok;
# başka anlamı yaygın genel kelimeler de çıplak yok ("e-posta" dizisi, içerik "takvim"i, iş "outlook"u, UI "calendar" bileşeni):
# yalnız kişinin kutusunu ya da takvimini anan biçimleri (iyelik, yönelme, eylem) eşleşir.
# Yayın connector'ı: indekste kalır, router adıyla önermez; gönderi z2o-outreach-growth onay kapısından geçer.
CLAUDEAI_ONERILMEZ = {"postiz"}

CLAUDEAI_ESANLAM = {
    "gmail": ("gmail", ["gmail", "e-postalar", "e-postam", "e-postayı", "e-postaya", "e-posta kutu", "e-posta gönder", "e-posta at",
                         "epostalar", "epostam", "epostayı", "epostaya", "eposta kutu", "eposta gönder", "eposta at", "mail'", "mailim",
                         "mailler", "mailbox", "mail kutu", "mail at", "mail gönder", "mail yaz", "mail oku", "inbox", "gelen kutusu"],
              True, None),
    "google calendar": ("calendar", ["google calendar", "google takvim", "gcal", "my calendar", "calendar'", "calendar event",
                                     "calendar invite", "takvimim", "takvime", "takvimde", "takvimden", "takvim davet",
                                     "takvim etkinli"], True, None),
    "google drive": ("drive", ["google drive", "gdrive", "drive'da", "drive'dan", "drive'a", "drive'daki", "drive'ımda"], True, None),
    "google docs": ("docs", ["google docs", "google doc", "gdoc"], True, None),
    "google sheets": ("sheets", ["google sheets", "google sheet", "gsheet"], True, None),
    "google slides": ("slides", ["google slides", "gslides"], True, None),
    "microsoft 365": ("outlook", ["microsoft 365", "office 365", "m365", "outlook'", "outlook mail", "outlook inbox",
                                  "outlook calendar", "outlook takvim", "in outlook", "outlook.com", "sharepoint", "onedrive", "microsoft teams",
                                  "ms teams", "teams'te", "teams'e", "teams kanal", "teams mesaj", "teams chat", "teams channel"], True, None),
    "asana": ("asana", ["asana'da", "asana'ya", "asana'dan", "asana'daki", "asana task", "asana görev", "asana proje",
                        "asana project", "asana board", "in asana"], True, None),
    "elevenlabs": ("elevenlabs", ["elevenlabs", "eleven labs"], True, True),
    "similarweb": ("similarweb", ["similarweb", "similar web"], None, True),
    "slack": ("slack", ["slack"], True, None),
    "apollo": ("apollo", ["apollo.io", "apollo'da", "apollo'dan", "apollo lead", "apollo contact", "apollo sequence"], True, True),
    "figma": ("figma", ["figma"], True, None),
    "higgsfield": ("higgsfield", ["higgsfield"], True, True),
    "hugging face": ("hugging face", ["hugging face", "huggingface", "hf hub"], None, None),
    "huggingface": ("hugging face", ["hugging face", "huggingface", "hf hub"], None, None),
}


def claudeai_adlari(cj):
    """~/.claude.json claudeAiMcpEverConnected: claude.ai connector'larının düz adları ("claude.ai Gmail"), sıralı ve tekil."""
    veri = cj if isinstance(cj, dict) else json_oku(cj)
    ham = veri.get("claudeAiMcpEverConnected")
    adlar = {re.sub(r"\s+", " ", x).strip() for x in ham if isinstance(x, str)} if isinstance(ham, list) else set()
    return sorted(a for a in adlar if a.startswith(CLAUDEAI_ON) and a[len(CLAUDEAI_ON):].strip() and len(a) <= 80)


def mcp_izi(cj):
    """mcpServers adları, --read-only işareti ve claude.ai connector adlarının sha256'sı; sır değeri ize girmez."""
    veri = json_oku(cj)
    iz = [[k, p or "", sorted((ad, salt_okuma_arg(c)) for ad, c in s.items())] for k, p, s in mcp_sunuculari(veri)]
    if claudeai_adlari(veri):
        iz.append(["claudeai", claudeai_adlari(veri)])
    return hashlib.sha256(json.dumps(iz, ensure_ascii=False).encode("utf-8")).hexdigest()


def native_kaynaklari(ch, projeler=(), cowork=None):
    """index.native.json'ı etkileyen dosya ve dizinler (sync-doctor C7 listesi + agents ve workflows, --proje dizinlerinin
    .claude ayarları, skills, agents ve .mcp.json'ı, verilirse Cowork rpm dizini); ~/.claude.json ayrı (iz)."""
    ch = Path(ch)
    kaynaklar = [ch / "settings.json", ch / "settings.local.json", ch / "plugins" / "installed_plugins.json", ch / "skills",
                 ch / "skills" / "synced", ch / "plugins" / "synced", ch / "agents", ch / "workflows"]
    skill_dizinleri = [ch / "skills", ch / "skills" / "synced", ch / "plugins" / "synced"]
    ek_dizinler = [(ch / "agents", ".md"), (ch / "workflows", ".js")]
    for p in projeler:
        pc = Path(p).expanduser() / ".claude"
        kaynaklar += [pc / "settings.json", pc / "settings.local.json", pc / "skills", pc / "agents", pc.parent / ".mcp.json"]
        skill_dizinleri.append(pc / "skills")
        ek_dizinler.append((pc / "agents", ".md"))
    if cowork:
        rpm = Path(cowork).expanduser()
        kaynaklar += [rpm, rpm / "manifest.json"]
        for e in alt_girdiler(rpm):
            if e.is_dir() and e.name.startswith("plugin_"):
                kaynaklar += [Path(e.path), Path(e.path) / "skills"]
                skill_dizinleri.append(Path(e.path) / "skills")
    for d in skill_dizinleri:
        for e in alt_girdiler(d):  # os.scandir: glob'dan ~5 kat hızlı (SessionStart bütçesi)
            if e.is_dir():
                kaynaklar += [Path(e.path), Path(e.path) / "SKILL.md"]
    for d, uzanti in ek_dizinler:
        kaynaklar += [Path(e.path) for e in alt_girdiler(d) if e.name.endswith(uzanti) and not e.name.startswith(".")]
    return kaynaklar


def alt_girdiler(d):
    try:
        with os.scandir(d) as it:
            return list(it)
    except OSError:
        return []


def native_eski(ch, hedef, cj=None, projeler=(), cowork=None):
    """Bayatlık nedenleri: ["yok"], daha yeni kaynak yolları ya da "claude.json:mcpServers"; güncelse []."""
    nt = mtime(hedef)
    if nt is None:
        return ["yok"]
    neden = [str(k) for k in [*native_kaynaklari(ch, projeler, cowork), Path(hedef).parent / TETIK_EK] if (mtime(k) or 0) > nt]
    cj = Path(cj) if cj else claude_json_yolu(ch)
    if (mtime(cj) or 0) > nt:
        try:
            with open(hedef, "rb") as f:
                m = IZ_DESEN.search(f.read(512))
        except OSError:
            m = None
        if not m or m.group(1).decode() != mcp_izi(cj):
            neden.append("claude.json:mcpServers")
    return neden


def norm_ad(s):
    return re.sub(r"[^A-Za-z0-9_-]", "_", str(s))


def bayrak(metin, adlar):
    """Şablon .md'sinde açık satır: "- Yazma: hayır", "Paid: yes"; bulunamazsa None."""
    m = re.search(r"^\s*[-*]?\s*(?:%s)\s*:\s*\**\s*([^\s*.,;]+)" % "|".join(adlar), metin, re.I | re.M)
    if not m:
        return None
    d = m.group(1).lower()
    return True if d in EVET else (False if d in HAYIR else None)


def ilk_cumle(md):
    """.md'nin başlık olmayan ilk paragrafının ilk cümlesi, tek satır, en çok 200 karakter."""
    for p in re.split(r"\n\s*\n", md):
        p = p.strip()
        if not p or p.startswith(("#", "```", "|", "-", "*", ">")):
            continue
        p = re.sub(r"\s+", " ", re.sub(r"[`*_]+", "", p))
        m = re.match(r"(.+?[.!?])(?:\s|$)", p)
        return kisalt(m.group(1) if m else p, 200)
    return ""


def sablonlar(dizin):
    """{sunucu adı: {aciklama, yazma, ucretli, yol}} repo MCP şablonlarından (.json sunucu adları, .md ve _meta bayrakları)."""
    cikti = {}
    if not dizin or not Path(dizin).is_dir():
        return cikti
    for j in sorted(Path(dizin).glob("*.json")):
        sunucular = json_oku(j).get("mcpServers")
        if not isinstance(sunucular, dict):
            continue
        md_yol = j.with_suffix(".md")
        md = md_yol.read_text(encoding="utf-8", errors="replace") if md_yol.is_file() else ""
        meta = json_oku(Path(dizin).parent / "_meta" / j.name)
        for ad, cfg in sunucular.items():
            b = {"aciklama": ilk_cumle(md), "yol": str(md_yol if md else j),
                 "yazma": bayrak(md, ["yazma", "write", "writes"]), "ucretli": bayrak(md, ["ücretli", "ucretli", "paid"])}
            for alan in ("yazma", "ucretli"):
                v = meta.get(alan)
                v = v.get(ad) if isinstance(v, dict) else v
                if isinstance(v, bool):
                    b[alan] = v
            if salt_okuma_arg(cfg):
                b["yazma"] = False
            cikti[ad] = b
    return cikti


class Izinler:
    """settings.json permissions ve skillOverrides; birden çok ayar dosyası birleşir (sonraki ekler)."""

    def __init__(self, ayarlar):
        self.deny, self.ask, self.ezme = [], [], {}
        for a in ayarlar:
            p = a.get("permissions") or {}
            self.deny += [x for x in p.get("deny", []) if isinstance(x, str)]
            self.ask += [x for x in p.get("ask", []) if isinstance(x, str)]
            if isinstance(a.get("skillOverrides"), dict):
                self.ezme.update(a["skillOverrides"])

    @staticmethod
    def eslesir(kurallar, adlar):
        for k in kurallar:
            m = re.match(r"^Skill(?:\((.*)\))?$", k.strip())
            if not m:
                continue
            desen = (m.group(1) or "*").strip()
            if desen.endswith(":*") and "*" not in desen[:-2]:
                desen = desen[:-2] + "*"
            if any(fnmatch.fnmatchcase(a, desen) for a in adlar if a):
                return True
        return False

    def ezme_durumu(self, adlar, uyari):
        """False: kapalı, None: karar yok."""
        for a in adlar:
            if not a or a not in self.ezme:
                continue
            d = self.ezme[a]
            if isinstance(d, dict) and isinstance(d.get("enabled"), bool):
                d = d["enabled"]
            elif isinstance(d, dict) and isinstance(d.get("disabled"), bool):
                d = not d["disabled"]
            deger = ("on" if d else "off") if isinstance(d, bool) else str(d).strip().lower()
            if deger in KAPALI_DEGER:
                return False
            if deger not in ACIK_DEGER:
                uyari.append(f"skillOverrides bilinmeyen değer: {a}={json.dumps(self.ezme[a], ensure_ascii=False)} (girdi tutuldu)")
            return None
        return None


class Tarayici:
    def __init__(self, ev, projeler=(), sablon=None, cj=None, cowork=None):
        self.ev = Path(ev).expanduser()
        self.cowork = Path(cowork).expanduser() if cowork else None
        self.cj = Path(cj) if cj else claude_json_yolu(self.ev)
        self.sablon = sablonlar(sablon)
        self.ayar = json_oku(self.ev / "settings.json")
        self.ayar_yerel = json_oku(self.ev / "settings.local.json")
        self.etkin = {**(self.ayar.get("enabledPlugins") or {}), **(self.ayar_yerel.get("enabledPlugins") or {})}
        self.kurulu = (json_oku(self.ev / "plugins" / "installed_plugins.json").get("plugins") or {})
        bulunan = [str(Path(p).expanduser()) for p in projeler]
        for girdiler in self.kurulu.values():
            for g in girdiler if isinstance(girdiler, list) else []:
                if g.get("scope") in ("project", "local") and g.get("projectPath"):
                    bulunan.append(str(Path(g["projectPath"]).expanduser()))
        self.projeler = sorted(set(bulunan))
        self.proje_ayar = {p: [json_oku(Path(p) / ".claude" / "settings.json"), json_oku(Path(p) / ".claude" / "settings.local.json")]
                           for p in self.projeler}
        self.belgeler, self.cift, self.uyari, self._goruldu = [], [], [], {}

    def proje_etkin(self, proje):
        e = {}
        for a in self.proje_ayar.get(proje, []):
            e.update(a.get("enabledPlugins") or {})
        return e

    def ekle(self, dosya, tam, fm_ad, meta, koken, ns, kapsam, proje, izin, tur="skill", tetik=None, ornek=None, ek=None):
        # agent ayrı ad alanı: aynı adlı skill ve agent (ör. kullanıcı skill'i ve agent'ı "coach") birbirini düşürmez
        anahtar = (tam, kapsam, proje or "") + (("agent",) if tur == "agent" else ())
        if anahtar in self._goruldu:
            self.cift.append({"ad": tam, "kapsam": kapsam, "proje_yolu": proje, "tutulan": self._goruldu[anahtar], "dusen": koken})
            return
        tetik = tetik if tetik is not None else meta.get("description", "")
        if not tetik:
            return
        adlar = [tam, fm_ad, tam.split(":")[-1]]
        oneri = str(meta.get("disable-model-invocation", "")).lower() != "true"
        if izin.ezme_durumu(adlar, self.uyari) is False or izin.eslesir(izin.deny, adlar):
            oneri = False
        girdi = {"ad": tam, "fm_ad": fm_ad or tam.split(":")[-1], "kaynak": "native", "koken": koken, "tur": tur, "ns": ns,
                 "kume": f"native:{ns}", "tetik": tetik[:600], "ornek": (ornek or [])[:8], "anahtar": meta.get("keywords", [])[:12],
                 "etiket": meta.get("tags", [])[:8], "oneri": oneri, "onay": izin.eslesir(izin.ask, adlar),
                 "kapsam": kapsam, "proje_yolu": proje, "yol": str(dosya), "durum": "aktif"}
        if ek:
            girdi.update(ek)
        self._goruldu[anahtar] = koken
        self.belgeler.append(girdi)

    def skill_dosyasi(self, dosya, tam, koken, ns, kapsam, proje, izin, ek=None):
        metin = dosya.read_text(encoding="utf-8", errors="replace")
        meta = fm(metin)
        if (meta.get("type") or "skill") in DISLANAN_TUR or str(meta.get("index", "")).lower() == "false":
            return
        ornek = kullanim_maddeleri(metin) + [x for x in meta.get("examples", []) if x]
        self.ekle(dosya, tam, meta.get("name", ""), meta, koken, ns, kapsam, proje, izin, ornek=ornek[:8], ek=ek)

    def plugin_skilleri(self, kok, ns, koken, kapsam, proje, izin, ek=None):
        for f in sorted(Path(kok).glob("skills/*/SKILL.md")):
            self.skill_dosyasi(f, f"{ns}:{f.parent.name}", koken, ns, kapsam, proje, izin, ek)
        self.agent_dizini(Path(kok) / "agents", ns, koken, kapsam, proje, izin, on=f"{ns}:", ek=ek)
        self.plugin_mcp(kok, ns, kapsam, proje, izin)

    def agent_dizini(self, dizin, ns, koken, kapsam, proje, izin, on="", ek=None):
        for f in sorted(Path(dizin).glob("*.md")) if Path(dizin).is_dir() else []:
            meta = fm(f.read_text(encoding="utf-8", errors="replace"))
            if not meta.get("description") or str(meta.get("index", "")).lower() == "false":
                continue
            ad = meta.get("name") or f.stem
            self.ekle(f, on + ad, ad, meta, koken, ns, kapsam, proje, izin, tur="agent", ek=ek)

    def connector(self, ad, sunucu, cfg, koken, ns, kapsam, proje, izin, yol, arac_oneki, kurulu=True):
        """Connector girdisi: yalnız ad, açıklama, bayraklar; cfg yalnız --read-only işareti için okunur."""
        anahtar = (ad, kapsam, proje or "")
        if anahtar in self._goruldu:
            self.cift.append({"ad": ad, "kapsam": kapsam, "proje_yolu": proje, "tutulan": self._goruldu[anahtar], "dusen": koken})
            return
        s = self.sablon.get(sunucu, {})
        aciklama = s.get("aciklama") or f"MCP sunucusu {sunucu}"
        yazma = False if salt_okuma_arg(cfg) else s.get("yazma")
        kok = arac_oneki.rstrip("_")
        kapsar = lambda k: k.strip() in (kok, kok + "__*") or ("*" in k and fnmatch.fnmatchcase(kok + "__x", k.strip()))
        self._goruldu[anahtar] = koken
        self.belgeler.append({"ad": ad, "fm_ad": sunucu, "kaynak": "native", "koken": koken, "tur": "connector", "ns": ns,
                              "kume": f"native:{ns}", "tetik": aciklama, "aciklama": aciklama, "yazma": yazma,
                              "ucretli": s.get("ucretli"), "arac_oneki": arac_oneki, "kurulu": kurulu, "ornek": [], "anahtar": [],
                              "etiket": [], "oneri": not any(kapsar(k) for k in izin.deny),
                              "onay": any(kapsar(k) or k.strip().startswith(kok + "__") for k in izin.ask), "kapsam": kapsam,
                              "proje_yolu": proje, "yol": str(yol), "durum": "aktif"})

    def plugin_mcp(self, kok, ns, kapsam, proje, izin):
        """Plugin MCP sunucuları: plugin.json mcpServers (sözlük ya da dosya yolu), yoksa .mcp.json."""
        kok = Path(kok)
        bildirim = json_oku(kok / ".claude-plugin" / "plugin.json").get("mcpServers")
        if isinstance(bildirim, dict):
            sunucular, yol = bildirim, kok / ".claude-plugin" / "plugin.json"
        else:
            yol = kok / bildirim if isinstance(bildirim, str) else kok / ".mcp.json"
            v = json_oku(yol)
            sunucular = v.get("mcpServers", v) if isinstance(v, dict) else {}
        for ad, cfg in sorted((sunucular or {}).items()):
            if isinstance(cfg, dict):
                self.connector(f"mcp:{ns}:{ad}", ad, cfg, "mcp-plugin", ns, kapsam, proje, izin, yol,
                               f"mcp__plugin_{norm_ad(ns)}_{norm_ad(ad)}__")

    def connectorlar(self, izin, izin_proje):
        kurulu = set()
        for kapsam, proje, sunucular in mcp_sunuculari(self.cj):
            for ad, cfg in sorted(sunucular.items()):
                kurulu.add(ad)
                self.connector(f"mcp:{ad}", ad, cfg, "mcp-kullanici" if kapsam == "user" else "mcp-proje", "mcp", kapsam, proje,
                               izin if kapsam == "user" else izin_proje(proje), self.cj, f"mcp__{norm_ad(ad)}__")
        for p in self.projeler:
            v = json_oku(Path(p) / ".mcp.json")
            for ad, cfg in sorted((v.get("mcpServers") or {}).items()) if isinstance(v, dict) else []:
                kurulu.add(ad)
                self.connector(f"mcp:{ad}", ad, cfg, "mcp-proje", "mcp", "project", p, izin_proje(p), Path(p) / ".mcp.json",
                               f"mcp__{norm_ad(ad)}__")
        for ad, s in sorted(self.sablon.items()):
            if ad not in kurulu:
                self.connector(f"mcp:{ad}", ad, {}, "mcp-sablon", "mcp", "user", None, izin, s["yol"], f"mcp__{norm_ad(ad)}__",
                               kurulu=False)
        for ad in claudeai_adlari(self.cj):
            self.claudeai_connector(ad)

    def claudeai_connector(self, ad):
        """claude.ai connector'ı: araç öneki hesaba göre değişen UUID olduğu için yazılmaz; yerine ToolSearch anahtar kelimesi."""
        if (ad, "user", "") in self._goruldu:
            return
        uyg = ad[len(CLAUDEAI_ON):].strip()
        k = uyg.lower()
        arama, esanlam, yazma, ucretli = CLAUDEAI_ESANLAM.get(k, (k, [k], None, None))
        oneri = k not in CLAUDEAI_ONERILMEZ
        esanlam = esanlam if oneri else []
        aciklama = kisalt(f"claude.ai connector'ı {uyg}; araçlar ToolSearch ile yüklenir (anahtar kelime: {arama})", 200)
        self._goruldu[(ad, "user", "")] = "claudeai"
        self.belgeler.append({"ad": ad, "fm_ad": re.sub(r"[^a-z0-9]+", "-", k).strip("-") or k, "kaynak": "native", "koken": "claudeai",
                              "tur": "connector", "ns": "claudeai", "kume": "native:claudeai", "tetik": aciklama, "aciklama": aciklama,
                              "yazma": yazma, "ucretli": ucretli, "arac_oneki": None, "toolsearch": arama, "esanlam": list(esanlam),
                              "kurulu": True, "ornek": [], "anahtar": [], "etiket": [], "oneri": oneri, "onay": False, "kapsam": "user",
                              "proje_yolu": None, "yol": str(self.cj), "durum": "aktif"})

    def skill_dizini(self, dizin, ns, kapsam, proje, izin, etkin):
        """Kullanıcı ya da proje skills dizini: <ad>/SKILL.md; skills-dir plugin'in alt skill'leri; synced atlanır."""
        if not dizin.is_dir():
            return
        for d in sorted(x for x in dizin.iterdir() if x.is_dir() and x.name != "synced" and not x.name.startswith(".")):
            pj = d / ".claude-plugin" / "plugin.json"
            pad = (json_oku(pj).get("name") or d.name) if pj.is_file() else None
            if pad and etkin.get(f"{pad}@skills-dir") is False:
                continue
            if (d / "SKILL.md").is_file():
                self.skill_dosyasi(d / "SKILL.md", d.name, "kullanici" if kapsam == "user" else "proje-skill", ns, kapsam, proje, izin)
            elif not pad:
                continue  # kategori klasörü: iç içe SKILL.md'ler native değil
            if pad:
                self.plugin_skilleri(d, pad, "skills-dir", kapsam, proje, izin)

    def synced_skill(self, izin):
        for kova in sorted((self.ev / "skills" / "synced").glob("*/")):
            if kova.name.startswith("."):
                continue
            adlar = {s.get("name") for s in json_oku(kova / "manifest.json").get("skills", []) if isinstance(s, dict)}
            for f in sorted(kova.glob("*/SKILL.md")):
                if adlar and f.parent.name not in adlar:
                    continue
                self.skill_dosyasi(f, f"anthropic-skills:{f.parent.name}", "synced-skill", "anthropic-skills", "user", None, izin)

    def synced_plugin(self, izin):
        for kova in sorted((self.ev / "plugins" / "synced").glob("*/")):
            if kova.name.startswith("."):
                continue
            for pj in sorted(kova.glob("*/.claude-plugin/plugin.json")):
                pdir = pj.parent.parent
                ad = json_oku(pj).get("name") or pdir.name
                m = json_oku(kova / f"{pdir.name}.meta.json")
                tercih = str(m.get("installation_preference", "available")).lower()
                if self.etkin.get(f"{ad}@{m.get('marketplace_name', '')}") is False or tercih in ("disabled", "off", "hidden", "unavailable"):
                    continue
                if tercih not in ("available", "installed", "enabled", "default"):
                    self.uyari.append(f"synced plugin bilinmeyen installation_preference: {ad}={tercih} (girdi tutuldu)")
                self.plugin_skilleri(pdir, ad, "synced-plugin", "user", None, izin)

    def cowork_rpm(self, izin):
        """Cowork rpm plugin skill'leri: plugin_<id>/skills/<ad>/SKILL.md; synced ya da cache'te aynı ad varsa o kalır."""
        if not self.cowork:
            return
        if not self.cowork.is_dir():
            self.uyari.append(f"cowork_rpm dizini yok: {self.cowork} (profil router.cowork_rpm ya da --cowork-rpm güncel değil)")
            return
        manifest = {m.get("id"): m for m in json_oku(self.cowork / "manifest.json").get("plugins") or [] if isinstance(m, dict)}
        for pdir in sorted(d for d in self.cowork.glob("plugin_*/") if d.is_dir()):
            m = manifest.get(pdir.name, {})
            ad = json_oku(pdir / ".claude-plugin" / "plugin.json").get("name") or m.get("name")
            tercih = str(m.get("installationPreference", "available")).lower()
            if not ad or tercih in ("disabled", "off", "hidden", "unavailable") or \
                    self.etkin.get(f"{ad}@{m.get('marketplaceName', '')}") is False:
                continue
            for f in sorted(pdir.glob("skills/*/SKILL.md")):
                tam = f"{ad}:{f.parent.name}"
                if (tam, "user", "") not in self._goruldu:
                    self.skill_dosyasi(f, tam, "cowork-rpm", ad, "user", None, izin)

    def cache_plugin(self, izin, izin_proje):
        for anahtar, girdiler in sorted(self.kurulu.items()):
            if not isinstance(girdiler, list):
                continue
            if anahtar.split("@")[-1] == HARIC_PAZAR:
                # repo indeksinde olan skill ve agent'lar alınmaz; MCP sunucuları repo indeksinde yok, connector olarak alınır
                g = next((x for x in girdiler if x.get("scope", "user") == "user" and x.get("installPath")), None)
                if g and Path(str(g["installPath"])).expanduser().is_dir() and self.etkin.get(anahtar, True) is not False:
                    pdir = Path(str(g["installPath"])).expanduser()
                    self.plugin_mcp(pdir, json_oku(pdir / ".claude-plugin" / "plugin.json").get("name") or anahtar.split("@")[0],
                                    "user", None, izin)
                continue
            yollar = {}
            for g in girdiler:
                yol = Path(str(g.get("installPath", ""))).expanduser()
                if g.get("installPath") and yol.is_dir():
                    yollar.setdefault(g.get("scope", "user"), []).append((yol, g.get("projectPath")))
            if not yollar:
                continue
            ilk = (yollar.get("user") or next(iter(yollar.values())))[0][0]
            ns = json_oku(ilk / ".claude-plugin" / "plugin.json").get("name") or anahtar.split("@")[0]
            kullanici_acik = self.etkin.get(anahtar, True) is not False
            if "user" in yollar and kullanici_acik:
                kapali = [p for p in self.projeler if self.proje_etkin(p).get(anahtar) is False]
                self.plugin_skilleri(yollar["user"][0][0], ns, "cache", "user", None, izin, {"kapali_projeler": kapali} if kapali else None)
            projeler = {}
            for kapsam in ("project", "local"):
                for yol, proje in yollar.get(kapsam, []):
                    if proje:
                        projeler.setdefault(str(Path(proje).expanduser()), yol)
            if "user" in yollar and not kullanici_acik:
                for p in self.projeler:  # kullanıcıda kapalı, projede açık
                    if self.proje_etkin(p).get(anahtar) is True:
                        projeler.setdefault(p, yollar["user"][0][0])
            for proje, yol in sorted(projeler.items()):
                if self.proje_etkin(proje).get(anahtar, self.etkin.get(anahtar, True)) is False:
                    continue
                self.plugin_skilleri(yol, ns, "cache", "project", proje, izin_proje(proje))

    def workflowlar(self, izin):
        for f in sorted((self.ev / "workflows").glob("*.js")):
            t = f.read_text(encoding="utf-8", errors="replace")
            meta = re.search(r"\bmeta\s*=\s*\{(.*?)\n\s*\}", t, re.S)
            alan = {}
            for k in ("name", "description", "whenToUse"):
                m = re.search(rf"\b{k}\s*:\s*(['\"`])((?:(?!\1)[^\\]|\\.)*)\1", meta.group(1) if meta else t, re.S)
                if m:
                    alan[k] = re.sub(r"\\(.)", lambda x: {"n": " ", "t": " "}.get(x.group(1), x.group(1)), m.group(2))
            if not alan.get("name") or not alan.get("description"):
                continue
            ornek = [re.sub(r"\s+", " ", x).strip()[:200] for x in re.split(r"(?<=[.!?])\s+", alan.get("whenToUse", "")) if x.strip()]
            self.ekle(f, alan["name"], alan["name"], {}, "workflow", "user", "user", None, izin, tur="workflow",
                      tetik=re.sub(r"\s+", " ", alan["description"]).strip(), ornek=ornek)

    def tara(self):
        izin = Izinler([self.ayar, self.ayar_yerel])
        izin_proje = lambda p: Izinler([self.ayar, self.ayar_yerel] + self.proje_ayar.get(p, []))
        self.skill_dizini(self.ev / "skills", "user", "user", None, izin, self.etkin)
        self.synced_skill(izin)
        self.synced_plugin(izin)
        self.cache_plugin(izin, izin_proje)
        self.cowork_rpm(izin)
        self.workflowlar(izin)
        self.agent_dizini(self.ev / "agents", "user", "agent-kullanici", "user", None, izin)
        for p in self.projeler:
            self.skill_dizini(Path(p) / ".claude" / "skills", "project", "project", p, izin_proje(p), {**self.etkin, **self.proje_etkin(p)})
            self.agent_dizini(Path(p) / ".claude" / "agents", "project", "agent-proje", "project", p, izin_proje(p))
        self.connectorlar(izin, izin_proje)
        return self.belgeler


def say(belgeler, alan):
    d = {}
    for b in belgeler:
        d[b.get(alan) or "-"] = d.get(b.get(alan) or "-", 0) + 1
    return dict(sorted(d.items(), key=lambda x: (-x[1], x[0])))


def ozet_native(t, hedef):
    b = t.belgeler
    fm_tam = {}
    for x in b:
        fm_tam.setdefault(x["fm_ad"], set()).add(x["ad"])
    return {"belge": len(b), "koken": say(b, "koken"), "ns": say(b, "ns"), "tur": say(b, "tur"), "kapsam": say(b, "kapsam"),
            "oneri_false": sum(not x["oneri"] for x in b), "onay": sum(x["onay"] for x in b),
            "fm_ad_cakisma": sorted(a for a, v in fm_tam.items() if len(v) > 1), "cift_anahtar": t.cift,
            "proje": len(t.projeler), "uyari": t.uyari, "out": str(hedef)}


def router_modulu():
    import importlib.util
    spec = importlib.util.spec_from_file_location("router_tf", str(Path(__file__).resolve().parent / "router.py"))
    router = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(router)
    return router


def repo_tf_yaz(dizin):
    """<dizin>/index.repo.tf.marshal: router'ın repo index.json ve <dizin>/index.local.json birleşiminin tokenizasyonu
    (router.repo_belgeleri, router.belge_tf; anahtar router.repo_tf_anahtari). Önbellek güncelse dokunmaz. Yol ya da None
    (dizin yok)."""
    import marshal
    dizin = Path(dizin)
    if not dizin.is_dir():
        return None
    router = router_modulu()
    belgeler, repo_veri, yerel_veri = router.repo_belgeleri(dizin)
    anahtar = router.repo_tf_anahtari(repo_veri, yerel_veri, [b.get("ad") for b in belgeler])
    yol = dizin / router.REPO_TF
    if router.repo_tf_oku(anahtar, dizin) is not None:
        return yol
    gecici = yol.with_name(yol.name + ".tmp")
    gecici.write_bytes(marshal.dumps(dict(anahtar, tf=[router.belge_tf(b) for b in belgeler])))
    os.replace(gecici, yol)
    return yol


def tf_onbellek_yaz(hedef):
    """index.native.json yanına (<ad>.tf.marshal) native girdilerin router tokenizasyonunu yazar: router.belge_tf, aynı dizindeki
    router.py'den içe aktarılır (kopya yok). Anahtar router.onbellek_anahtari: Python sürümü, json ve router.py sha256.
    Router dosyayı yalnız okur; anahtar eşleşmezse girdileri kendisi tokenize eder."""
    import marshal
    router = router_modulu()
    veri = Path(hedef).read_bytes()
    tf = []
    for b in json.loads(veri.decode("utf-8")).get("belgeler", []):
        try:
            tf.append(router.belge_tf(b) if isinstance(b, dict) and b.get("ad") else None)
        except Exception:
            tf.append(None)  # router bu girdiyi kendisi tokenize eder
    yol = Path(hedef).with_suffix(".tf.marshal")
    gecici = yol.with_name(yol.name + ".tmp")
    gecici.write_bytes(marshal.dumps(dict(router.onbellek_anahtari(veri), tf=tf)))
    os.replace(gecici, yol)
    return yol


def ayristirici():
    import argparse  # yalnız CLI'da; session-rules bu modülü tazelik kontrolü için içe aktarır
    p = argparse.ArgumentParser(prog="local_index.py", allow_abbrev=False,
                                description="Yerel yönlendirme indeksleri: index.local.json ve (--native) index.native.json.")
    p.add_argument("--local", metavar="DIR", help="yerel overlay dizini (varsayılan MASTER_LOCAL_DIR ya da ~/.claude/master-local)")
    p.add_argument("--out", metavar="DOSYA", help="çıktı dosyası")
    p.add_argument("--json", action="store_true", help="özeti JSON yaz")
    p.add_argument("--native", action="store_true", help="kurulu native skill ve workflow'ları tara")
    p.add_argument("--claude-home", metavar="DIR", help="--native: Claude ev dizini (varsayılan ~/.claude)")
    p.add_argument("--proje", metavar="DIR", action="append", default=[], help="--native: ek proje dizini (tekrarlanabilir)")
    p.add_argument("--mcp-sablon", metavar="DIR", help="--native: MCP şablon dizini (varsayılan MASTER_MCP_SABLON ya da "
                                                         "plugins/mcp/servers; boş değer kapatır)")
    p.add_argument("--cowork-rpm", metavar="DIR", help="--native: Cowork rpm dizini (varsayılan profil router.cowork_rpm; "
                                                         "boş: kapalı)")
    p.add_argument("--etiketler", metavar="DOSYA", help="--native: etiket haritası (varsayılan core/router/etiketler.json)")
    p.add_argument("--eskiyse", action="store_true", help="--native: yalnız indeks kaynaklarından eskiyse üret (yoksa yalnız "
                                                           "native havuz açıkken); güncelse hiçbir şey yazmaz")
    p.add_argument("--durum", action="store_true", help="--native: salt-okuma tazelik kontrolü; bayatsa nedenleri satır satır "
                                                         "yazar ve 1 döner, güncelse çıktısız 0; hiçbir dosya yazmaz")
    return p


def native_acik(ml):
    """profile.router_native (profil kanonik, router.json geri uyum); okunamazsa False."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("am_profile_li", str(Path(__file__).resolve().parent / "profile.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return bool(m.router_native(router_json=str(Path(ml) / "router.json")))
    except Exception:
        return False


def cowork_dizini(arg):
    """--cowork-rpm (boş: kapalı) > profil router.cowork_rpm > None; profil okunamazsa None."""
    if arg is not None:
        return arg or None
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("am_profile_li", str(Path(__file__).resolve().parent / "profile.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return (m.load().get("router") or {}).get("cowork_rpm") or None
    except Exception:
        return None


def sablon_dizini(arg):
    if arg is not None:
        return arg or None
    if "MASTER_MCP_SABLON" in os.environ:
        return os.environ["MASTER_MCP_SABLON"] or None
    return str(SABLON_VARSAYILAN) if SABLON_VARSAYILAN.is_dir() else None


def repo_tf_sessiz(dizin):
    """repo_tf_yaz; hata indeks üretimini düşürmez (router önbelleksiz yolla aynı sonucu verir)."""
    try:
        return repo_tf_yaz(dizin)
    except Exception:
        return None


def atomik_yaz(hedef, metin):
    hedef = Path(hedef)
    gecici = hedef.with_name(hedef.name + ".tmp")
    gecici.write_text(metin, encoding="utf-8")
    os.replace(gecici, hedef)


def main(argv=None):
    ap = ayristirici()
    arg = ap.parse_args(argv)  # bilinmeyen bayrak: çıkış 2; --help: çıkış 0, hiçbir dosya yazılmaz
    out = arg.out
    if arg.durum and not arg.native:
        ap.error("--durum yalnız --native ile")
    cowork = cowork_dizini(arg.cowork_rpm) if arg.native else None
    if arg.native and (arg.durum or arg.eskiyse):
        hedef = Path(out) if out else yerel_dizin(arg.local) / "index.native.json"
        neden = native_eski(Path(arg.claude_home or Path.home() / ".claude"), hedef, projeler=arg.proje, cowork=cowork)
        if arg.durum:
            for n in neden:
                print(n)
            return 1 if neden else 0
        if not neden or (neden == ["yok"] and not native_acik(hedef.parent)):
            repo_tf_sessiz(yerel_dizin(arg.local))
            if arg.json:
                print(json.dumps({"belge": 0, "atlandi": "guncel" if not neden else "native kapali"}, ensure_ascii=False))
            return 0
    if arg.native:
        t = Tarayici(arg.claude_home or Path.home() / ".claude", arg.proje, sablon=sablon_dizini(arg.mcp_sablon), cowork=cowork)
        t.tara()
        etiket_birlestir(t.belgeler, etiketler_oku(arg.etiketler), lambda b: b["ad"])
        tetik_ek_birlestir(t.belgeler, yerel_dizin(arg.local))
        hedef = Path(out) if out else yerel_dizin(arg.local) / "index.native.json"
        hedef.parent.mkdir(parents=True, exist_ok=True)
        # kaynak_izi ilk anahtar: native_eski() dosyanın ilk baytlarından okur
        atomik_yaz(hedef, json.dumps({"kaynak_izi": {"mcp": mcp_izi(t.cj)}, "surum": 1, "uretim": "native", "belgeler": t.belgeler},
                                     ensure_ascii=False, indent=1))
        ozet = ozet_native(t, hedef)
        ozet["tf_onbellek"] = str(tf_onbellek_yaz(hedef))
        ozet["repo_tf"] = str(repo_tf_sessiz(yerel_dizin(arg.local)))
    else:
        dizin = yerel_dizin(arg.local)
        if not dizin.is_dir():
            ozet = {"belge": 0, "atlandi": str(dizin)}
        else:
            belgeler = yerel_belgeler(dizin)
            hedef = Path(out) if out else dizin / "index.local.json"
            hedef.write_text(json.dumps({"surum": 1, "belgeler": belgeler}, ensure_ascii=False, indent=1))
            adlar = [x["ad"] for x in belgeler]
            ozet = {"belge": len(belgeler), "cift_ad": sorted({a for a in adlar if adlar.count(a) > 1}), "out": str(hedef),
                    "repo_tf": str(repo_tf_sessiz(dizin))}
    if arg.json:
        print(json.dumps(ozet, ensure_ascii=False))
    else:
        print(f"{ozet['belge']} girdi" + (f" -> {ozet['out']}" if ozet.get("out") else ""))
    return 1 if ozet.get("cift_ad") else 0


if __name__ == "__main__":
    sys.exit(main())
