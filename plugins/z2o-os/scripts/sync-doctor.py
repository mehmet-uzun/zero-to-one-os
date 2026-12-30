#!/usr/bin/env python3
"""Eşleniklik bekçisi: kurulu plugin'ler, marketplace klonu, origin, plugin cache'i ve yerel indeksler aynı noktada mı?

Salt-okuma: hiçbir dosya yazmaz; git hep `--no-optional-locks -c core.fsmonitor=` ile çalışır (index yenilenmez).
Ağ varsayılan kapalı (git'e `protocol.allow=never`); `--remote` yalnız 10 sn zaman aşımlı `git ls-remote` açar.

Kontroller (varsayılan):
  C1 installed_plugins.json'daki her plugin'in gitCommitSha'sı = marketplace klonu HEAD
  C2 klon ile origin (yalnız yerel ref; --remote ile ls-remote)
  C5 cache'te kurulu olmayan ya da .orphaned_at taşıyan eski sürüm klasörleri ve boyutları (INFO)
  C7 $MASTER_LOCAL_DIR/index.local.json ve index.native.json kaynaklarından eski mi
--all ile ayrıca:
  C3 geliştirme reposu (AM_REPO_DIR ya da --repo): git status -sb ve origin farkı
  C4 yerel dallar: birleşmiş yalnız merge-base --is-ancestor kanıtıyla; squash izi 'belirsiz'
  C6 Claude ana dizini git deposuysa commit'siz değişiklik

Kullanım: sync-doctor.py [--json] [--all] [--remote] [--marketplace AD] [--repo DİZİN] [--claude-home DİZİN]
Ortam: CLAUDE_CONFIG_DIR, MASTER_LOCAL_DIR, AM_REPO_DIR.
Çıkış: 0 (OK ya da INFO), 1 (WARN), 2 (FAIL). Öneriler yalnız metindir; silme önerisi trash, rm -rf asla.
"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

DURUMLAR = ["OK", "INFO", "WARN", "FAIL"]
CEKIRDEK = "z2o-os"
AG = {"acik": False}


def git(dizin, *args, timeout=20):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1", LC_ALL="C")
    on = ["git", "--no-optional-locks", "-c", "core.fsmonitor=", "-c", "gc.auto=0"]
    if not AG["acik"]:
        on += ["-c", "protocol.allow=never"]
    try:
        p = subprocess.run(on + ["-C", str(dizin)] + list(args), capture_output=True, text=True, timeout=timeout,
                           env=env, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", "zaman aşımı"
    except OSError as e:
        return 127, "", str(e)


def json_oku(yol):
    """(veri, hata): dosya yoksa (None, None), bozuksa (None, mesaj)."""
    try:
        return json.loads(Path(yol).read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return None, None
    except (OSError, ValueError) as e:
        return None, f"{yol}: {e.__class__.__name__}"


def boyut(yol):
    top = 0
    for kok, dizinler, dosyalar in os.walk(yol, followlinks=False):
        for d in dosyalar + [x for x in dizinler if os.path.islink(os.path.join(kok, x))]:
            try:
                top += os.lstat(os.path.join(kok, d)).st_size
            except OSError:
                pass
    return top


def mb(n):
    return f"{n / 1e6:.1f} MB" if n >= 1e5 else f"{n / 1e3:.1f} KB"


def gun_once(t):
    g = (time.time() - t) / 86400
    return f"{g:.0f} gün önce" if g >= 1 else f"{g * 24:.0f} saat önce"


def mtime(yol):
    try:
        return os.stat(yol).st_mtime
    except OSError:
        return None


def silme_komutu(yollar):
    q = " ".join(f'"{y}"' for y in yollar)
    if shutil.which("trash"):
        return f"trash {q}"
    if shutil.which("gio"):
        return f"gio trash {q}"
    if shutil.which("trash-put"):
        return f"trash-put {q}"
    return f"trash aracı yok; elle sil (çöp kutusuna taşı): {q}"


class Rapor:
    def __init__(self):
        self.bulgular = []

    def ekle(self, kontrol, durum, konu, ayrinti="", oneri=""):
        self.bulgular.append({"kontrol": kontrol, "durum": durum, "konu": konu, "ayrinti": ayrinti, "oneri": oneri})

    def cikis(self):
        en = max((DURUMLAR.index(b["durum"]) for b in self.bulgular), default=0)
        return {3: 2, 2: 1}.get(en, 0)


def pazar_bul(ch, istenen):
    """(ad, klon yolu, nasıl bulundu) ya da (None, None, neden)."""
    known, _ = json_oku(ch / "plugins" / "known_marketplaces.json")
    known = known if isinstance(known, dict) else {}

    def konum(ad):
        yol = (known.get(ad) or {}).get("installLocation") if isinstance(known.get(ad), dict) else None
        return Path(yol) if yol else ch / "plugins" / "marketplaces" / ad

    if istenen:
        return istenen, konum(istenen), "--marketplace"
    betik = Path(__file__).resolve()
    try:
        rel = betik.relative_to((ch / "plugins" / "cache").resolve())
        return rel.parts[0], konum(rel.parts[0]), "betik yolu"
    except ValueError:
        pass
    adlar = set(known)
    if (ch / "plugins" / "marketplaces").is_dir():
        adlar |= {d.name for d in (ch / "plugins" / "marketplaces").iterdir() if d.is_dir()}
    adaylar = []
    for ad in sorted(adlar):
        m, _ = json_oku(konum(ad) / ".claude-plugin" / "marketplace.json")
        if isinstance(m, dict) and any(isinstance(p, dict) and p.get("name") == CEKIRDEK for p in m.get("plugins") or []):
            adaylar.append(ad)
    if len(adaylar) > 1:
        repo, _ = json_oku(betik.parents[3] / ".claude-plugin" / "marketplace.json") if len(betik.parents) > 3 else (None, None)
        ad = (repo or {}).get("name") if isinstance(repo, dict) else None
        if ad in adaylar:
            return ad, konum(ad), "otomatik (repo adı)"
        return adaylar[0], konum(adaylar[0]), f"otomatik, ilk aday ({', '.join(adaylar)})"
    if adaylar:
        return adaylar[0], konum(adaylar[0]), "otomatik"
    return None, None, f"{CEKIRDEK} sunan marketplace yok"


def kurulu_girdiler(kurulu, pazar):
    for anahtar, girdiler in sorted(((kurulu or {}).get("plugins") or {}).items()):
        if not anahtar.endswith("@" + pazar):
            continue
        for g in girdiler if isinstance(girdiler, list) else [girdiler]:
            if isinstance(g, dict):
                yield anahtar.rsplit("@", 1)[0], g


def c1(r, ch, pazar, klon, kurulu, kurulu_hata):
    if kurulu_hata:
        r.ekle("C1", "FAIL", "installed_plugins.json okunamadı", kurulu_hata)
        return None
    if kurulu is None:
        r.ekle("C1", "WARN", "installed_plugins.json yok", str(ch / "plugins"))
        return None
    rc, head, _ = git(klon, "rev-parse", "HEAD")
    if rc != 0:
        r.ekle("C1", "FAIL", "marketplace klonu git deposu değil", str(klon),
               f"claude plugin marketplace update {pazar} (olmazsa marketplace'i kaldırıp yeniden ekle)")
        return None
    tamam, sayi = [], 0
    for ad, g in kurulu_girdiler(kurulu, pazar):
        sayi += 1
        sha, yol = g.get("gitCommitSha"), g.get("installPath")
        etiket = ad if g.get("scope", "user") == "user" else f"{ad} ({g.get('scope')}: {g.get('projectPath', '?')})"
        if yol and not Path(yol).is_dir():
            r.ekle("C1", "FAIL", f"{etiket}: kurulum klasörü yok", yol, f"claude plugin install {ad}@{pazar}")
        elif not sha:
            r.ekle("C1", "INFO", f"{etiket}: gitCommitSha yok", f"sürüm {g.get('version', '?')}; karşılaştırılamadı")
        elif sha == head:
            tamam.append(etiket)
        else:
            ileri = git(klon, "merge-base", "--is-ancestor", sha, head)[0] == 0
            neden = "klon ileride, plugin güncellenmemiş" if ileri else "kurulu commit klonun geçmişinde yok (sığ klon olabilir)"
            r.ekle("C1", "WARN", f"{etiket}: kurulu {sha[:12]} ≠ klon {head[:12]}", neden,
                   f"claude plugin marketplace update {pazar}; sonra /reload-plugins")
    if tamam:
        r.ekle("C1", "OK", f"{len(tamam)} plugin kurulu sha = klon HEAD {head[:12]}", ", ".join(tamam))
    if not sayi:
        r.ekle("C1", "INFO", f"{pazar} marketplace'inden kurulu plugin yok", str(ch / "plugins" / "installed_plugins.json"))
    return head


def c2(r, pazar, klon, uzak):
    rc, dal, _ = git(klon, "rev-parse", "--abbrev-ref", "HEAD")
    if rc != 0:
        r.ekle("C2", "FAIL", "klon okunamadı", str(klon))
        return
    rc, ust, _ = git(klon, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if rc != 0:
        r.ekle("C2", "WARN", f"klonda {dal} dalının upstream'i yok", str(klon), f"claude plugin marketplace update {pazar}")
        return
    _, sayim, _ = git(klon, "rev-list", "--left-right", "--count", f"HEAD...{ust}")
    try:
        ileri, geri = (int(x) for x in sayim.split())
    except ValueError:
        ileri, geri = 0, 0
    gd = Path(git(klon, "rev-parse", "--absolute-git-dir")[1] or klon)
    izler = [t for t in (mtime(gd / ad) for ad in ("FETCH_HEAD", "packed-refs", "shallow", "refs/remotes/" + ust)) if t]
    not_ = f"klon refleri {gun_once(max(izler))} güncellendi" if izler else "fetch kaydı yok"
    _, kirli, _ = git(klon, "status", "--porcelain", "--untracked-files=no")
    if kirli:
        r.ekle("C2", "WARN", "klonda commit'siz değişiklik", f"{len(kirli.splitlines())} dosya; klon elle düzenlenmemeli",
               f"git -C \"{klon}\" diff ile incele; marketplace update öncesi değişiklik kaybolabilir")
    if ileri:
        r.ekle("C2", "WARN", f"klon {ust}'den {ileri} commit ileride", "marketplace klonunda yerel commit var; " + not_,
               f"git -C \"{klon}\" log {ust}..HEAD ile incele")
    if geri:
        r.ekle("C2", "WARN", f"klon {ust}'in {geri} commit gerisinde", not_, f"claude plugin marketplace update {pazar}")
    if not ileri and not geri:
        r.ekle("C2", "OK", f"klon {dal} = {ust} (yerel ref)", not_ + ("" if uzak else "; --remote ile origin'i sorgula"))
    if uzak:
        _, yerel_sha, _ = git(klon, "rev-parse", ust)
        uzak_ad, _, uzak_dal = ust.partition("/")
        rc, cikti, hata = git(klon, "ls-remote", "--exit-code", uzak_ad, f"refs/heads/{uzak_dal}", timeout=10)
        uzak_sha = cikti.split()[0] if rc == 0 and cikti else ""
        if not uzak_sha:
            r.ekle("C2", "INFO", "origin ölçülemedi (ls-remote)", (hata or f"rc {rc}")[:160])
        elif uzak_sha != yerel_sha:
            r.ekle("C2", "WARN", f"origin'de yeni commit: {uzak_sha[:12]} (yerel ref {yerel_sha[:12]})", "ls-remote",
                   f"claude plugin marketplace update {pazar}; sonra /reload-plugins")
        else:
            r.ekle("C2", "OK", f"origin {uzak_dal} = yerel ref {yerel_sha[:12]}", "ls-remote")


def c5(r, ch, pazar, kurulu):
    cache = ch / "plugins" / "cache" / pazar
    if not cache.is_dir():
        r.ekle("C5", "OK", "plugin cache'i yok", str(cache))
        return
    kurulu_yollar = set()
    for _, g in kurulu_girdiler(kurulu, pazar):
        if g.get("installPath"):
            kurulu_yollar.add(os.path.realpath(g["installPath"]))
    toplam, bulundu = 0, False
    for pdir in sorted(d for d in cache.iterdir() if d.is_dir()):
        eskiler = []
        for sdir in sorted(d for d in pdir.iterdir() if d.is_dir()):
            isaret = sdir / ".orphaned_at"
            if os.path.realpath(sdir) in kurulu_yollar and not isaret.exists():
                continue
            t = None
            try:
                t = int(isaret.read_text(encoding="utf-8").strip()) / 1000
            except (OSError, ValueError):
                pass
            eskiler.append((sdir, boyut(sdir), isaret.exists(), t))
        if not eskiler:
            continue
        bulundu = True
        b = sum(e[1] for e in eskiler)
        toplam += b
        isaretli = [e for e in eskiler if e[2]]
        zaman = [e[3] for e in isaretli if e[3]]
        ayrinti = ", ".join(e[0].name for e in eskiler) + f"; işaretli {len(isaretli)}"
        if zaman:
            ayrinti += f", en eski işaret {gun_once(min(zaman))}"
        r.ekle("C5", "INFO", f"{pdir.name}: {len(eskiler)} eski sürüm, {mb(b)}", ayrinti, silme_komutu([str(e[0]) for e in eskiler]))
    if not bulundu:
        r.ekle("C5", "OK", "eski sürüm klasörü yok", str(cache))
    elif toplam:
        r.ekle("C5", "INFO", f"eski sürümler toplam {mb(toplam)}", str(cache),
               "Claude Code işaretli sürümleri bir süre sonra kendisi temizler (süre doğrulanmadı); beklemeden yer açmak "
               "için yukarıdaki satırlar; açık bir oturum eski sürümü kullanıyor olabilir, önce oturumları yeniden başlat")


def c7(r, ch, ml, kok):
    uretici = kok / "scripts" / "local_index.py"
    ek = "" if uretici.exists() else " (bu sürümde local_index.py yok; geliştirme reposunda: python3 tools/build-index.py)"
    skiller = sorted(list(ml.glob("*/SKILL.md")) + list(ml.glob("*/*/SKILL.md"))) if ml.is_dir() else []
    yerel = ml / "index.local.json"
    yt = mtime(yerel)
    oneri = f"python3 \"{uretici}\"{ek}"
    if yt is None:
        if skiller:
            r.ekle("C7", "WARN", f"index.local.json yok, {len(skiller)} yerel SKILL.md var", str(ml), oneri)
        else:
            r.ekle("C7", "OK", "yerel overlay yok", str(ml))
    else:
        veri, hata = json_oku(yerel)
        adet = len((veri or {}).get("belgeler") or []) if isinstance(veri, dict) else None
        yeni = [s for s in skiller if (mtime(s) or 0) > yt]
        if hata:
            r.ekle("C7", "WARN", "index.local.json bozuk", hata, oneri)
        elif yeni:
            r.ekle("C7", "WARN", f"index.local.json eski: {len(yeni)} SKILL.md daha yeni",
                   ", ".join(s.parent.name for s in yeni[:5]), oneri)
        elif adet is not None and adet != len(skiller):
            r.ekle("C7", "WARN", f"index.local.json {adet} girdi, diskte {len(skiller)} SKILL.md", "silinen ya da eklenen yöntem", oneri)
        else:
            r.ekle("C7", "OK", f"index.local.json güncel ({len(skiller)} yöntem)", f"üretim {gun_once(yt)}")
    kaynaklar = [ch / "settings.json", ch / "plugins" / "installed_plugins.json", ch / "skills", ch / "skills" / "synced",
                 ch / "plugins" / "synced"]
    for d in (ch / "skills", ch / "skills" / "synced", ch / "plugins" / "synced"):
        if d.is_dir():
            kaynaklar += list(d.glob("*/SKILL.md")) + [x for x in d.iterdir() if x.is_dir()]
    native = ml / "index.native.json"
    nt = mtime(native)
    ayar, _ = json_oku(ml / "router.json")
    acik = isinstance(ayar, dict) and ayar.get("native") is True
    oneri = f"python3 \"{uretici}\" --native{ek}"
    if nt is None:
        if acik:
            r.ekle("C7", "WARN", "router.json native açık ama index.native.json yok", str(ml), oneri)
        else:
            r.ekle("C7", "OK", "native katman kapalı, index.native.json yok", "router.json native: true değil")
        return
    yeni = [k for k in kaynaklar if (mtime(k) or 0) > nt]
    if yeni:
        r.ekle("C7", "WARN", f"index.native.json eski: {len(yeni)} kaynak daha yeni",
               ", ".join(str(k.relative_to(ch)) if str(k).startswith(str(ch)) else str(k) for k in yeni[:5]), oneri)
    else:
        r.ekle("C7", "OK", "index.native.json güncel", f"üretim {gun_once(nt)}" + ("" if acik else "; router.json native kapalı"))


def c3(r, repo, kurulu_sha):
    if repo is None:
        r.ekle("C3", "INFO", "geliştirme reposu verilmedi", "AM_REPO_DIR ya da --repo ile verilir")
        return False
    rc, ozet, _ = git(repo, "status", "-sb", "--porcelain")
    if rc != 0:
        r.ekle("C3", "WARN", "geliştirme reposu git deposu değil", str(repo))
        return False
    satirlar = ozet.splitlines()
    bas, degisen = (satirlar[0] if satirlar else ""), satirlar[1:]
    _, head, _ = git(repo, "rev-parse", "HEAD")
    rc, ust, _ = git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    ileri = geri = 0
    if rc == 0:
        try:
            ileri, geri = (int(x) for x in git(repo, "rev-list", "--left-right", "--count", f"HEAD...{ust}")[1].split())
        except ValueError:
            pass
    ek = "" if not kurulu_sha or kurulu_sha == head else f"; kurulu {kurulu_sha[:12]}, repo HEAD {head[:12]}"
    if degisen:
        r.ekle("C3", "WARN", f"repoda {len(degisen)} commit'siz değişiklik", bas.lstrip("# ") + ek, f"git -C \"{repo}\" status")
    if rc != 0:
        r.ekle("C3", "WARN", "repo dalının upstream'i yok", bas.lstrip("# ") + ek, "push edilecekse upstream ile push et (onay)")
    elif ileri:
        r.ekle("C3", "WARN", f"repo {ust}'den {ileri} commit ileride (push edilmemiş)", bas.lstrip("# ") + ek,
               "push (onay), sonra marketplace update")
    elif geri:
        r.ekle("C3", "INFO", f"repo {ust}'in {geri} commit gerisinde (yerel ref)", bas.lstrip("# ") + ek, f"git -C \"{repo}\" pull --ff-only")
    if not degisen and rc == 0 and not ileri and not geri:
        r.ekle("C3", "OK", f"repo temiz, {ust} ile eşit", bas.lstrip("# ") + ek)
    return True


def taban_dal(repo):
    rc, ref, _ = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if rc == 0 and "/" in ref:
        return ref.split("/", 1)[1]
    for ad in ("main", "master"):
        if git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{ad}")[0] == 0:
            return ad
    return None


def c4(r, repo):
    taban = taban_dal(repo)
    if not taban or git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{taban}")[0] != 0:
        r.ekle("C4", "INFO", "taban dal bulunamadı", str(repo))
        return
    _, liste, _ = git(repo, "for-each-ref", "refs/heads", "--format=%(refname:short)\t%(upstream:short)\t%(upstream:track)")
    sayi = 0
    for satir in liste.splitlines():
        dal, ust, iz = (satir.split("\t") + ["", ""])[:3]
        if dal == taban:
            continue
        sayi += 1
        uzakta = git(repo, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{dal}")[0] == 0
        yer = "yerelde ve origin'de" if uzakta else "yalnız yerelde"
        if git(repo, "merge-base", "--is-ancestor", dal, taban)[0] == 0:
            r.ekle("C4", "INFO", f"{dal}: {taban} içine birleşmiş", f"kanıt: merge-base --is-ancestor; {yer}",
                   f"git branch -d {dal}" + (f"; uzak dal için onayla: git push origin --delete {dal}" if uzakta else ""))
            continue
        try:
            geri, ileri = (int(x) for x in git(repo, "rev-list", "--left-right", "--count", f"{taban}...{dal}")[1].split())
        except ValueError:
            geri = ileri = 0
        _, mb_, _ = git(repo, "merge-base", taban, dal)
        _, dosyalar, _ = git(repo, "diff", "--name-only", mb_, dal) if mb_ else (1, "", "")
        if dosyalar and git(repo, "diff", "--quiet", dal, taban, "--", *dosyalar.splitlines())[0] == 0:
            r.ekle("C4", "INFO", f"{dal}: belirsiz (değişiklikleri {taban}'de var, is-ancestor kanıtı yok)",
                   f"squash ya da cherry-pick olabilir; {ileri} ileride, {geri} geride; {yer}",
                   f"git log {taban}..{dal} ile doğrula; birleştiği kanıtlanırsa git branch -D {dal}")
        elif not ust:
            r.ekle("C4", "WARN", f"{dal}: birleşmemiş, upstream yok", f"{taban}'e göre {ileri} ileride, {geri} geride",
                   f"gerekliyse push et (onay), değilse git log {taban}..{dal} ile incele")
        elif "gone" in iz:
            r.ekle("C4", "WARN", f"{dal}: upstream silinmiş, birleşme kanıtı yok", f"{iz} kanıt değil; {ileri} ileride",
                   f"git log {taban}..{dal} ile incele")
        elif "ahead" in iz:
            r.ekle("C4", "WARN", f"{dal}: push edilmemiş commit var", f"{ust} {iz}", "push (onay)")
        else:
            r.ekle("C4", "INFO", f"{dal}: birleşmemiş, {ust} ile eşit", f"{taban}'e göre {ileri} ileride, {geri} geride")
    if not sayi:
        r.ekle("C4", "OK", f"{taban} dışında yerel dal yok", str(repo))


def c6(r, ch):
    rc, ust, _ = git(ch, "rev-parse", "--show-toplevel")
    if rc != 0 or os.path.realpath(ust) != os.path.realpath(ch):
        r.ekle("C6", "INFO", "Claude ana dizini git deposu değil", str(ch))
        return
    rc, cikti, _ = git(ch, "status", "--porcelain", timeout=60)
    if rc != 0:
        r.ekle("C6", "INFO", "git status ölçülemedi", str(ch))
    elif cikti:
        satir = cikti.splitlines()
        r.ekle("C6", "WARN", f"Claude ana dizininde {len(satir)} commit'siz değişiklik", "; ".join(s.strip() for s in satir[:5]),
               f"git -C \"{ch}\" diff ile incele, onaylanan değişikliği commit et")
    else:
        r.ekle("C6", "OK", "Claude ana dizini temiz", str(ch))


def tablo(r, ust):
    def h(s):
        return str(s).replace("|", "\\|").replace("\n", " ")
    satirlar = [ust, "", "| Kontrol | Durum | Konu | Ayrıntı |", "|---|---|---|---|"]
    satirlar += [f"| {b['kontrol']} | {b['durum']} | {h(b['konu'])} | {h(b['ayrinti'])} |" for b in r.bulgular]
    oneriler = [b for b in r.bulgular if b["oneri"]]
    if oneriler:
        satirlar += ["", "Öneriler (yalnız metin, hiçbiri çalıştırılmadı):"]
        satirlar += [f"{i}. {b['kontrol']} {b['konu']}: {b['oneri']}" for i, b in enumerate(oneriler, 1)]
    say = {d: sum(b["durum"] == d for b in r.bulgular) for d in DURUMLAR}
    satirlar += ["", "Özet: " + ", ".join(f"{d} {n}" for d, n in say.items()) + f"; çıkış {r.cikis()}"]
    return "\n".join(satirlar)


def arg_al(args, ad):
    if ad in args:
        i = args.index(ad)
        if i + 1 < len(args):
            return args[i + 1]
        raise SystemExit(f"{ad} bir değer ister")
    return None


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if "-h" in args or "--help" in args:
        print(__doc__.strip())
        return 0
    AG["acik"] = "--remote" in args
    hepsi = "--all" in args
    ch = Path(arg_al(args, "--claude-home") or os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").expanduser()
    ml = Path(os.environ.get("MASTER_LOCAL_DIR") or ch / "master-local").expanduser()
    repo_arg = arg_al(args, "--repo") or os.environ.get("AM_REPO_DIR")
    repo = Path(repo_arg).expanduser() if repo_arg else None
    kok = Path(__file__).resolve().parent.parent
    r = Rapor()
    pazar, klon, nasil = pazar_bul(ch, arg_al(args, "--marketplace"))
    kurulu, kurulu_hata = json_oku(ch / "plugins" / "installed_plugins.json")
    head = None
    if not pazar:
        r.ekle("C1", "WARN", "marketplace bulunamadı", nasil, "--marketplace <ad> ile ver")
    elif not klon.is_dir():
        r.ekle("C1", "FAIL", f"{pazar} marketplace klonu yok", str(klon), f"claude plugin marketplace add <kaynak> ya da update {pazar}")
    else:
        head = c1(r, ch, pazar, klon, kurulu, kurulu_hata)
        if head:
            c2(r, pazar, klon, AG["acik"])
    if pazar:
        c5(r, ch, pazar, kurulu if isinstance(kurulu, dict) else None)
    c7(r, ch, ml, kok)
    if hepsi:
        sha = next((g.get("gitCommitSha") for ad, g in kurulu_girdiler(kurulu if isinstance(kurulu, dict) else None, pazar or "")
                    if ad == CEKIRDEK), None)
        if c3(r, repo, sha):
            c4(r, repo)
        c6(r, ch)
    kontroller = ["C1", "C2", "C5", "C7"] + (["C3", "C4", "C6"] if hepsi else [])
    sira = {k: i for i, k in enumerate(["C1", "C2", "C3", "C4", "C5", "C6", "C7"])}
    r.bulgular.sort(key=lambda b: sira[b["kontrol"]])
    if "--json" in args:
        print(json.dumps({"surum": 1, "pazar": pazar, "pazar_kaynagi": nasil, "klon": str(klon) if klon else None,
                          "claude_home": str(ch), "master_local": str(ml), "repo": str(repo) if repo else None,
                          "ag": AG["acik"], "kontroller": kontroller, "bulgular": r.bulgular,
                          "ozet": {d: sum(b["durum"] == d for b in r.bulgular) for d in DURUMLAR}, "cikis": r.cikis()},
                         ensure_ascii=False, indent=1))
    else:
        print(tablo(r, f"sync-doctor: marketplace {pazar or '?'} ({nasil}); kontroller {', '.join(kontroller)}; ağ "
                       + ("açık (--remote)" if AG["acik"] else "kapalı")))
    return r.cikis()


if __name__ == "__main__":
    sys.exit(main())
