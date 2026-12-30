#!/usr/bin/env python3
"""Antigravity sizinti kapisi: repoya gizli anahtar, token veya yasak terim girmesini engeller.

zero-to-one-os/tools/leak-guard.py deseninin Antigravity izole calisma alanina uyarlanmis halidir.

Iki kontrol katmani:
1. Yasak terimler: guard/denylist.sha256 icindeki hash'lerle karsilastirilir (acik liste repoda durmaz).
   Ilk satir "# hmac-sha256" ise anahtar Z2O_LEAK_GUARD_KEY / Z2O_LEAK_GUARD_KEY ortam degiskeninden
   veya ~/.config/zero-to-one-os/leak-guard.key dosyasindan (0600) okunur.
   1/2/3 kelime gruplari, tire/alt-cizgi/camelCase parcalari, e-posta alan adlari, base64 bloklari
   ve zip tabanli ofis dosyalari (docx, xlsx, pptx, zip) taranir.
2. Sir desenleri: Google, OpenAI, Anthropic, GitHub, Slack, AWS, Stripe, Langfuse anahtarlari ve
   ozel anahtar (PRIVATE KEY) bloklari.
   Varsayilan yerel modda calisma alani mutlak yollari izinli sayilir; --strict-portable bayragi
   verildiginde ev dizini yollari da taranir.

Kullanim:
  python3 tools/leak_guard.py --staged
  python3 tools/leak_guard.py --all
  python3 tools/leak_guard.py --all --strict-portable
  python3 tools/leak_guard.py --paths <yol>...
  python3 tools/leak_guard.py --range <rev>...
  python3 tools/leak_guard.py --pre-push
  python3 tools/leak_guard.py --msg <dosya>
  python3 tools/leak_guard.py --history
  python3 tools/leak_guard.py --init-key
  python3 tools/leak_guard.py --hash-denylist
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import io
import os
import re
import secrets
import subprocess
import sys
import zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
HASH_DOSYA = KOK / "guard" / "denylist.sha256"
HASH_REL = "guard/denylist.sha256"
TELIF_DOSYALARI = {"LICENSE", "NOTICE"}
TELIF_IZIN_HASH = {"c4be62a26327a4f7a7eb4475c8beec7eb55ceeac7f9fedd9679b993aa5a3652e"}
CFG = Path(os.path.expanduser("~/.config/zero-to-one-os"))
YEREL_LISTE = CFG / "denylist.txt"
ANAHTAR_DOSYA = CFG / "leak-guard.key"
HMAC_BASLIK = "# hmac-sha256"
# Compatible with pre-hashed guard/denylist.sha256 entries
TUZ = "agentic-master-leak-guard-v1"
SADELESTIR = str.maketrans("çğıöşüâîû", "cgiosuaiu")

SIR = [
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("openai-key", re.compile(r"(?<![A-Za-z0-9_-])sk-(proj-)?[A-Za-z0-9_-]{32,}")),
    ("anthropic-key", re.compile(r"(?<![A-Za-z0-9_-])sk-ant-[A-Za-z0-9_-]{32,}")),
    ("stripe-live-key", re.compile(r"sk_live_[0-9A-Za-z]{20,}")),
    ("github-token", re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}")),
    ("slack-token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{20,}")),
    ("aws-key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("ozel-anahtar", re.compile(r"-----BEGIN (RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----\r?\n[A-Za-z0-9+/=]{24,}")),
    ("langfuse-key", re.compile(r"(?<![A-Za-z0-9_-])(sk|pk)-lf-[A-Za-z0-9-]{16,}")),
]

GENEL_EV = {
    "/home/runner", "/github/home", "/home/user", "/home/ubuntu", "/home/vscode",
    "/home/codespace", "/home/node", "/home/app", "/home/jovyan", "/home/circleci", "/home/jenkins",
}
ATLA_UZANTI = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".gz", ".woff", ".woff2", ".ttf", ".marshal"}
ZIP_IMZA = b"PK\x03\x04"
ZIP_UYE_SINIR = 5 * 1024 * 1024
B64 = re.compile(r"[A-Za-z0-9+/]{40,}={0,2}")
SIFIR = "0" * 40


def ev_desen(ev: str) -> list[tuple[str, re.Pattern]]:
    ev = ev.rstrip("/")
    if ev.count("/") < 2 or ev in GENEL_EV:
        return []
    return [
        ("ev-dizini", re.compile(re.escape(ev) + r"(?![A-Za-z0-9_-])")),
        ("proje-anahtari", re.compile(re.escape(ev.replace("/", "-")) + r"(?![A-Za-z0-9_])")),
    ]


def anahtar() -> bytes | None:
    a = (os.environ.get("Z2O_LEAK_GUARD_KEY") or os.environ.get("Z2O_LEAK_GUARD_KEY") or "").strip()
    if not a:
        try:
            a = ANAHTAR_DOSYA.read_text(encoding="utf-8").strip()
        except OSError:
            a = ""
    return a.encode() if a else None


def h(terim: str, key: bytes | None = None) -> str:
    if key:
        return hmac.new(key, terim.encode(), hashlib.sha256).hexdigest()
    return hashlib.sha256((TUZ + terim).encode()).hexdigest()


def normalize(t: str) -> str:
    return t.lower().translate(SADELESTIR)


def gruplar(metin: str):
    kelimeler = re.findall(r"[a-z0-9][a-z0-9._-]*[a-z0-9]|[a-z0-9]", normalize(metin))
    parcali = re.findall(r"[a-z0-9]+", normalize(re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", metin)))
    for dizi in (kelimeler, parcali):
        for n in (1, 2, 3):
            for i in range(len(dizi) - n + 1):
                yield " ".join(dizi[i : i + n])
    for alan in re.findall(r"@([a-z0-9.-]+\.[a-z]{2,})", normalize(metin)):
        yield alan


def base64_metinler(metin: str):
    for m in B64.finditer(metin):
        s = m.group(0)
        try:
            veri = base64.b64decode(s + "=" * (-len(s) % 4), validate=True)
        except (binascii.Error, ValueError):
            continue
        t = veri.decode("utf-8", "ignore")
        if t and sum(c.isprintable() or c in "\n\t" for c in t) >= 0.9 * len(t):
            yield t


def metinler(etiket: str, veri: bytes) -> list[tuple[str, str]]:
    if veri[:4] != ZIP_IMZA:
        return [(etiket, veri.decode("utf-8", "ignore"))]
    out: list[tuple[str, str]] = []
    try:
        with zipfile.ZipFile(io.BytesIO(veri)) as z:
            for info in z.infolist():
                out.append((f"{etiket}!ad", info.filename))
                if info.is_dir() or info.file_size > ZIP_UYE_SINIR or Path(info.filename).suffix.lower() in ATLA_UZANTI:
                    continue
                try:
                    out.append((f"{etiket}!{info.filename}", z.read(info).decode("utf-8", "ignore")))
                except Exception:
                    continue
    except (zipfile.BadZipFile, OSError, ValueError):
        out.append((etiket, veri.decode("utf-8", "ignore")))
    return out


def is_doc_placeholder(ad: str, val: str) -> bool:
    if ad == "aws-key" and val == ("AKIA" + "IOSFODNN7EXAMPLE"):
        return True
    if ad == "google-api-key" and (re.match(r"^AIzaX{6,}", val) or val.startswith("AIza" + "SyA1B2C3D4")):
        return True
    return False


def is_telif_etiketi(etiket: str) -> bool:
    base = etiket.split(" [ad]", 1)[0]
    base = re.sub(r"@[0-9a-f]{7,40}$", "", base)
    return base in TELIF_DOSYALARI


class Tarama:
    def __init__(self, yasak: set[str], key: bytes | None, strict_portable: bool = False):
        self.yasak = yasak
        self.key = key
        self.bulgu = 0
        self.desenler = list(SIR)
        if strict_portable:
            self.desenler.extend(ev_desen(str(Path.home())))

    def yaz(self, satir: str) -> None:
        print(satir)
        self.bulgu += 1

    def metin(self, etiket: str, metin: str, sir: bool = True) -> None:
        if sir:
            for ad, rx in self.desenler:
                for m in rx.finditer(metin):
                    if is_doc_placeholder(ad, m.group(0)):
                        continue
                    self.yaz(f"SIR {ad}: {etiket}:{metin.count(chr(10), 0, m.start()) + 1}")
        if not self.yasak:
            return
        gorulen: set[str] = set()
        parcalar = [metin] + list(base64_metinler(metin))
        for i, p in enumerate(parcalar):
            for g in gruplar(p):
                if g not in gorulen:
                    hx = h(g, self.key)
                    if hx in self.yasak:
                        if hx in TELIF_IZIN_HASH and is_telif_etiketi(etiket):
                            continue
                        gorulen.add(g)
                        self.yaz(f"YASAK TERIM: {etiket}{' (base64)' if i else ''} (terim hash'i {hx[:10]})")

    def veri(self, etiket: str, veri: bytes, ad: str | None = None) -> None:
        self.metin(etiket + " [ad]", etiket if ad is None else ad, sir=False)
        for e, t in metinler(etiket, veri):
            self.metin(e, t)


def git(*a: str, girdi: bytes | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", "core.fsmonitor=", *a], cwd=KOK, capture_output=True, input=girdi)


def dosyalar(mod: str, yollar: list[str] | None = None) -> list[Path]:
    if mod == "--paths":
        cikti: list[Path] = []
        for y in yollar or []:
            p = Path(y).resolve()
            cikti += [f for f in p.rglob("*") if f.is_file()] if p.is_dir() else [p]
        return [f for f in cikti if f.suffix.lower() not in ATLA_UZANTI]
    if mod == "--staged":
        cikti_s = git("diff", "--cached", "--name-only", "--diff-filter=ACMR").stdout.decode()
    else:
        cikti_s = git("ls-files").stdout.decode()
    return [KOK / y for y in cikti_s.splitlines() if y and Path(y).suffix.lower() not in ATLA_UZANTI and y != HASH_REL]


def gecmis(t: Tarama, revs: list[str]) -> None:
    log = git("log", "--format=%H%x00%B%x01", *revs)
    if log.returncode:
        sys.exit("git log hata verdi: %s" % log.stderr.decode().strip())
    for parca in log.stdout.decode("utf-8", "ignore").split("\x01"):
        sha, _, mesaj = parca.strip("\n").partition("\x00")
        if sha:
            t.metin("commit %s mesaji" % sha[:10], mesaj)
    yollar: dict[str, str] = {}
    for satir in git("rev-list", "--objects", *revs).stdout.decode("utf-8", "ignore").splitlines():
        sha, _, yol = satir.partition(" ")
        if yol and yol != HASH_REL and Path(yol).suffix.lower() not in ATLA_UZANTI:
            yollar.setdefault(sha, yol)
    if not yollar:
        return
    cikti = git("cat-file", "--batch", girdi="".join(s + "\n" for s in yollar).encode()).stdout
    i = 0
    while i < len(cikti):
        j = cikti.index(b"\n", i)
        bas = cikti[i:j].split()
        if len(bas) < 3:
            i = j + 1
            continue
        boy = int(bas[2])
        icerik = cikti[j + 1 : j + 1 + boy]
        i = j + 1 + boy + 1
        if bas[1] == b"blob":
            t.veri("%s@%s" % (yollar.get(bas[0].decode(), "?"), bas[0].decode()[:10]), icerik)


def pre_push_revs(stdin: str) -> list[list[str]]:
    out: list[list[str]] = []
    for satir in stdin.splitlines():
        p = satir.split()
        if len(p) != 4 or p[1] == SIFIR:
            continue
        if p[3] != SIFIR and git("cat-file", "-e", p[3] + "^{commit}").returncode == 0:
            out.append([f"{p[3]}..{p[1]}"])
        else:
            out.append([p[1], "--not", "--remotes"])
    return out


def yasak_liste() -> tuple[set[str], bytes | None, int]:
    if not HASH_DOSYA.exists():
        return set(), None, 0
    satirlar = HASH_DOSYA.read_text(encoding="utf-8").splitlines()
    yasak = {s.strip() for s in satirlar if s.strip() and not s.startswith("#")}
    if not (satirlar and satirlar[0].strip() == HMAC_BASLIK):
        return yasak, None, 0
    key = anahtar()
    if key:
        return yasak, key, 0
    print(
        f"UYARI: denylist HMAC'li ama anahtar yok (Z2O_LEAK_GUARD_KEY ya da {ANAHTAR_DOSYA}); yalniz sir desenleri taraniyor",
        file=sys.stderr,
    )
    req = os.environ.get("AGY_LEAK_GUARD_REQUIRE_KEY") == "1" or os.environ.get("Z2O_LEAK_GUARD_REQUIRE_KEY") == "1"
    return set(), None, 2 if req else 0


def hash_denylist() -> None:
    if not YEREL_LISTE.exists():
        sys.exit(f"yerel liste yok: {YEREL_LISTE}")
    terimler = sorted({normalize(s.strip()) for s in YEREL_LISTE.read_text(encoding="utf-8").splitlines() if s.strip() and not s.startswith("#")})
    key = anahtar()
    HASH_DOSYA.parent.mkdir(exist_ok=True)
    bas = [HMAC_BASLIK] if key else []
    HASH_DOSYA.write_text("\n".join(bas + sorted(h(t, key) for t in terimler)) + "\n", encoding="utf-8")
    print(f"{len(terimler)} terim {'HMAC ile' if key else 'sabit tuzla'} hash'lendi -> {HASH_REL}")


def init_key() -> int:
    if ANAHTAR_DOSYA.exists():
        print(f"anahtar zaten var: {ANAHTAR_DOSYA}")
        return 0
    CFG.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(str(ANAHTAR_DOSYA), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(secrets.token_hex(32) + "\n")
    print(f"anahtar yazildi: {ANAHTAR_DOSYA} (0600)")
    return 0


def tara(mod: str, argv: list[str] | None = None, strict_portable: bool = False, secrets_only: bool = False) -> int:
    if secrets_only:
        yasak, key, kod = set(), None, 0
    else:
        yasak, key, kod = yasak_liste()
        if kod:
            return kod
        if not yasak and not HASH_DOSYA.exists():
            print("UYARI: guard/denylist.sha256 yok; yalniz sir desenleri taraniyor", file=sys.stderr)
    t = Tarama(yasak, key, strict_portable=strict_portable)
    if mod in ("--range", "--history", "--pre-push"):
        if mod == "--range":
            if not argv:
                sys.exit("--range bir rev-list araligi ister (or. origin/main..HEAD)")
            gruplar_ = [argv]
        elif mod == "--history":
            gruplar_ = [["--all"]]
        else:
            gruplar_ = pre_push_revs(sys.stdin.read())
        for revs in gruplar_:
            gecmis(t, revs)
    elif mod == "--msg":
        if not argv:
            sys.exit("--msg bir commit mesaji dosyasi ister")
        metin = Path(argv[0]).read_text(encoding="utf-8", errors="ignore")
        t.metin("commit mesaji", "\n".join(s for s in metin.splitlines() if not s.startswith("#")))
    else:
        for p in dosyalar(mod, argv):
            try:
                veri = p.read_bytes()
            except OSError:
                continue
            try:
                rel, ad = p.relative_to(KOK), None
            except ValueError:
                rel, ad = p, p.name
            t.veri(str(rel), veri, ad)
    print(f"leak_guard: {t.bulgu} bulgu", file=sys.stderr)
    return 1 if t.bulgu else 0


if __name__ == "__main__":
    raw_args = sys.argv[1:]
    strict = False
    secrets_only = False
    if "--strict-portable" in raw_args:
        strict = True
        raw_args = [a for a in raw_args if a != "--strict-portable"]
    if "--secrets-only" in raw_args:
        secrets_only = True
        raw_args = [a for a in raw_args if a != "--secrets-only"]
    arg = raw_args[0] if raw_args else "--all"
    if arg == "--hash-denylist":
        hash_denylist()
        sys.exit(0)
    if arg == "--init-key":
        sys.exit(init_key())
    sys.exit(tara(arg, raw_args[1:], strict_portable=strict, secrets_only=secrets_only))
