#!/usr/bin/env python3
"""z2o-outreach-growth media probing by magic bytes and container parsing (standard library only, Python 3.9+).

No external probe tool and no child processes. Identifies JPEG, PNG, GIF, WebP, BMP, TIFF, HEIC, MP4, MOV, WebM, PDF,
OLE (DOC/PPT) and ZIP (DOCX/PPTX) from their first bytes, then reads:
  images   width and height from the header (JPEG SOFn, PNG IHDR, GIF screen, WebP VP8/VP8L/VP8X, BMP, TIFF IFD0)
  MP4/MOV  ISO BMFF boxes: ftyp brand, moov position against mdat, mvhd duration, tkhd size and rotation,
           mdhd and stts for an fps estimate, stsd sample entry fourcc, edts/elst presence
  PDF      page objects (estimate)
The mdat payload is never read, so large files are cheap to probe. 'mp4a' is reported as aac without parsing
esds. Symlinks, hard links and non-regular files are refused.

probe(path, hash_media=True) returns a dict with keys:
  path, ext, format, type (image|video|document), mime, bytes, sha256, w, h, rotation, duration_s, fps,
  vfourcc, vcodec, afourcc, acodec, moov_front, edit_list, pages, ext_mismatch, and error on failure.

CLI: sq_media.py <file>...   prints one JSON object per file (no hashing with --no-hash).
"""
import hashlib
import json
import os
import re
import stat
import struct
import sys

HEAD_BYTES = 2 * 1024 * 1024
MOOV_MAX_BYTES = 64 * 1024 * 1024
PDF_MAX_BYTES = 128 * 1024 * 1024

MIME = {"jpeg": "image/jpeg", "png": "image/png", "gif": "image/gif", "webp": "image/webp", "bmp": "image/bmp",
        "tiff": "image/tiff", "heic": "image/heic", "mp4": "video/mp4", "mov": "video/quicktime",
        "webm": "video/webm", "pdf": "application/pdf", "ole": "application/x-ole-storage", "zip": "application/zip"}
TYPE = {"jpeg": "image", "png": "image", "gif": "image", "webp": "image", "bmp": "image", "tiff": "image",
        "heic": "image", "mp4": "video", "mov": "video", "webm": "video", "pdf": "document", "ole": "document",
        "zip": "document"}
EXT = {"jpg": ("jpeg",), "jpeg": ("jpeg",), "jpe": ("jpeg",), "png": ("png",), "gif": ("gif",), "webp": ("webp",),
       "bmp": ("bmp",), "tif": ("tiff",), "tiff": ("tiff",), "heic": ("heic",), "heif": ("heic",),
       "mp4": ("mp4", "mov"), "m4v": ("mp4", "mov"), "mov": ("mov", "mp4"), "qt": ("mov", "mp4"),
       "webm": ("webm",), "pdf": ("pdf",), "doc": ("ole",), "ppt": ("ole",), "docx": ("zip",), "pptx": ("zip",)}
CODEC = {"avc1": "h264", "avc3": "h264", "hvc1": "h265", "hev1": "h265", "vp08": "vp8", "vp09": "vp9",
         "av01": "av1", "mp4v": "mpeg4", "jpeg": "mjpeg", "apcn": "prores", "apch": "prores", "apcs": "prores",
         "apco": "prores", "ap4h": "prores", "mp4a": "aac", "opus": "opus", "ac-3": "ac3", "ec-3": "eac3",
         "alac": "alac", "lpcm": "pcm", "sowt": "pcm", "twos": "pcm", "fLaC": "flac"}
HEIC_BRANDS = (b"heic", b"heix", b"heim", b"heis", b"mif1", b"msf1")
_SOF = set([0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF])
_PDF_PAGE = re.compile(rb"/Type\s*/Page(?![A-Za-z0-9])")


class MediaError(Exception):
    pass


def _blank(path):
    ext = os.path.splitext(str(path))[1].lower().lstrip(".")
    return {"path": str(path), "ext": ext, "format": None, "type": None, "mime": None, "bytes": None,
            "sha256": None, "w": None, "h": None, "rotation": 0, "duration_s": None, "fps": None, "vfourcc": None,
            "vcodec": None, "afourcc": None, "acodec": None, "moov_front": None, "edit_list": None, "pages": None,
            "ext_mismatch": None}


def sniff(head):
    """Container format from the first bytes, or None."""
    if head[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head[:2] == b"BM" and len(head) >= 26:
        return "bmp"
    if head[:4] in (b"II*\x00", b"MM\x00*"):
        return "tiff"
    if head[:5] == b"%PDF-":
        return "pdf"
    if head[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return "ole"
    if head[:4] == b"PK\x03\x04":
        return "zip"
    if head[:4] == b"\x1a\x45\xdf\xa3":
        return "webm" if b"webm" in head[:64] else None
    if head[4:8] == b"ftyp" and len(head) >= 12:
        brand = head[8:12]
        if brand in HEIC_BRANDS:
            return "heic"
        return "mov" if brand == b"qt  " else "mp4"
    return None


# ---------------------------------------------------------------- images

def _need(data, end, what):
    if len(data) < end:
        raise MediaError("truncated %s header" % what)


def _jpeg_size(data):
    pos = 2
    n = len(data)
    while pos < n:
        if data[pos] != 0xFF:
            raise MediaError("bad JPEG marker at %d" % pos)
        while pos < n and data[pos] == 0xFF:
            pos += 1
        if pos >= n:
            break
        marker = data[pos]
        pos += 1
        if marker in (0x01, 0xD8) or 0xD0 <= marker <= 0xD7:
            continue
        if marker in (0xD9, 0xDA):
            raise MediaError("JPEG has no frame header before scan data")
        _need(data, pos + 2, "JPEG segment")
        seglen = struct.unpack(">H", data[pos:pos + 2])[0]
        if seglen < 2:
            raise MediaError("bad JPEG segment length")
        if marker in _SOF:
            _need(data, pos + 7, "JPEG SOF")
            h, w = struct.unpack(">HH", data[pos + 3:pos + 7])
            return w, h
        pos += seglen
    raise MediaError("no JPEG frame header in the first %d bytes" % len(data))


def _image_size(fmt, data):
    if fmt == "jpeg":
        return _jpeg_size(data)
    if fmt == "png":
        _need(data, 24, "PNG")
        if data[12:16] != b"IHDR":
            raise MediaError("PNG without IHDR")
        return struct.unpack(">II", data[16:24])
    if fmt == "gif":
        _need(data, 10, "GIF")
        return struct.unpack("<HH", data[6:10])
    if fmt == "webp":
        _need(data, 30, "WebP")
        chunk = data[12:16]
        if chunk == b"VP8X":
            w = 1 + struct.unpack("<I", data[24:27] + b"\x00")[0]
            h = 1 + struct.unpack("<I", data[27:30] + b"\x00")[0]
            return w, h
        if chunk == b"VP8L":
            if data[20] != 0x2F:
                raise MediaError("bad VP8L signature")
            bits = struct.unpack("<I", data[21:25])[0]
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        if chunk == b"VP8 ":
            if data[23:26] != b"\x9d\x01\x2a":
                raise MediaError("bad VP8 start code")
            w, h = struct.unpack("<HH", data[26:30])
            return w & 0x3FFF, h & 0x3FFF
        raise MediaError("unknown WebP chunk %r" % chunk)
    if fmt == "bmp":
        w, h = struct.unpack("<ii", data[18:26])
        return w, abs(h)
    if fmt == "tiff":
        return _tiff_size(data)
    return None, None


def _tiff_size(data):
    _need(data, 8, "TIFF")
    e = "<" if data[:2] == b"II" else ">"
    off = struct.unpack(e + "I", data[4:8])[0]
    _need(data, off + 2, "TIFF IFD")
    count = struct.unpack(e + "H", data[off:off + 2])[0]
    w = h = None
    for i in range(count):
        p = off + 2 + 12 * i
        _need(data, p + 12, "TIFF entry")
        tag, typ = struct.unpack(e + "HH", data[p:p + 4])
        if typ == 3:
            val = struct.unpack(e + "H", data[p + 8:p + 10])[0]
        else:
            val = struct.unpack(e + "I", data[p + 8:p + 12])[0]
        if tag == 256:
            w = val
        elif tag == 257:
            h = val
    if w is None or h is None:
        raise MediaError("TIFF without width or height")
    return w, h


# ---------------------------------------------------------------- ISO BMFF

def _box_iter(read, start, end):
    """Yield (type, offset, header_size, size) for boxes in [start, end); read(offset, n) -> bytes."""
    pos = start
    while pos + 8 <= end:
        hdr = read(pos, 8)
        if len(hdr) < 8:
            raise MediaError("truncated box header at %d" % pos)
        size, typ = struct.unpack(">I4s", hdr)
        hs = 8
        if size == 1:
            ext = read(pos + 8, 8)
            if len(ext) < 8:
                raise MediaError("truncated large box header at %d" % pos)
            size = struct.unpack(">Q", ext)[0]
            hs = 16
        elif size == 0:
            size = end - pos
        if size < hs:
            raise MediaError("bad box size %d for %r at %d" % (size, typ, pos))
        if pos + size > end:
            raise MediaError("box %r at %d runs past its parent (file truncated?)" % (typ, pos))
        yield typ, pos, hs, size
        pos += size
    if pos != end and end - pos < 8 and start < end:
        if any(read(pos, end - pos)):
            raise MediaError("trailing bytes after the last box")


def _mem_reader(data):
    return lambda off, n: data[off:off + n]


def _children(data, off, hs, size):
    return list(_box_iter(_mem_reader(data), off + hs, off + size))


def _find(data, boxes, typ):
    for t, o, hs, s in boxes:
        if t == typ:
            return t, o, hs, s
    return None


def _u32(data, p):
    if p + 4 > len(data):
        raise MediaError("truncated box content")
    return struct.unpack(">I", data[p:p + 4])[0]


def _u64(data, p):
    if p + 8 > len(data):
        raise MediaError("truncated box content")
    return struct.unpack(">Q", data[p:p + 8])[0]


def _time_box(data, box):
    """(timescale, duration) of mvhd or mdhd."""
    _, o, hs, s = box
    c = o + hs
    if c + 1 > len(data):
        raise MediaError("truncated time box")
    if data[c] == 1:
        return _u32(data, c + 20), _u64(data, c + 24)
    return _u32(data, c + 12), _u32(data, c + 16)


def _signed(x):
    return x - (1 << 32) if x >= (1 << 31) else x


def _parse_trak(data, trak):
    out = {"handler": None, "fourcc": None, "w": None, "h": None, "rotation": 0, "fps": None, "edit_list": False,
           "duration_s": None}
    kids = _children(data, *trak[1:])
    tkhd = _find(data, kids, b"tkhd")
    if tkhd:
        c = tkhd[1] + tkhd[2]
        v1 = data[c] == 1
        mtx = c + (52 if v1 else 40)
        wh = c + (88 if v1 else 76)
        m = [_signed(_u32(data, mtx + 4 * i)) for i in range(9)]
        a, b, cc, d = m[0], m[1], m[3], m[4]
        if a == 0 and d == 0 and b and cc:
            out["rotation"] = 90 if b > 0 else 270
        elif a < 0 and d < 0:
            out["rotation"] = 180
        out["w"], out["h"] = _u32(data, wh) >> 16, _u32(data, wh + 4) >> 16
    if _find(data, kids, b"edts"):
        edts = _find(data, kids, b"edts")
        out["edit_list"] = _find(data, _children(data, *edts[1:]), b"elst") is not None
    mdia = _find(data, kids, b"mdia")
    if not mdia:
        return out
    mk = _children(data, *mdia[1:])
    hdlr = _find(data, mk, b"hdlr")
    if hdlr:
        c = hdlr[1] + hdlr[2]
        out["handler"] = data[c + 8:c + 12]
    timescale = duration = None
    mdhd = _find(data, mk, b"mdhd")
    if mdhd:
        timescale, duration = _time_box(data, mdhd)
        if timescale:
            out["duration_s"] = float(duration) / timescale
    minf = _find(data, mk, b"minf")
    stbl = _find(data, _children(data, *minf[1:]), b"stbl") if minf else None
    if not stbl:
        return out
    sk = _children(data, *stbl[1:])
    stsd = _find(data, sk, b"stsd")
    if stsd:
        c = stsd[1] + stsd[2]
        if _u32(data, c + 4) >= 1:
            e = c + 8
            out["fourcc"] = data[e + 4:e + 8].decode("latin-1")
            if out["handler"] == b"vide" and (out["w"] in (None, 0) or out["h"] in (None, 0)):
                out["w"], out["h"] = struct.unpack(">HH", data[e + 32:e + 36])
    stts = _find(data, sk, b"stts")
    if stts and timescale and duration:
        c = stts[1] + stts[2]
        n = _u32(data, c + 4)
        samples = sum(_u32(data, c + 8 + 8 * i) for i in range(n))
        if samples:
            out["fps"] = round(samples / (float(duration) / timescale), 3)
    return out


def _probe_bmff(f, size, res):
    def read(off, n):
        f.seek(off)
        return f.read(n)
    moov = mdat = None
    for typ, off, hs, s in _box_iter(read, 0, size):
        if typ == b"moov" and moov is None:
            moov = (typ, off, hs, s)
        elif typ == b"mdat" and mdat is None:
            mdat = (typ, off, hs, s)
    if moov is None:
        raise MediaError("no moov box")
    if moov[3] > MOOV_MAX_BYTES:
        raise MediaError("moov box larger than %d bytes" % MOOV_MAX_BYTES)
    res["moov_front"] = mdat is None or moov[1] < mdat[1]
    data = read(moov[1], moov[3])
    if len(data) < moov[3]:
        raise MediaError("truncated moov box")
    kids = list(_box_iter(_mem_reader(data), moov[2], moov[3]))
    mvhd = _find(data, kids, b"mvhd")
    if mvhd:
        ts, du = _time_box(data, mvhd)
        if ts:
            res["duration_s"] = round(float(du) / ts, 3)
    edit = False
    for box in kids:
        if box[0] != b"trak":
            continue
        t = _parse_trak(data, box)
        edit = edit or t["edit_list"]
        if t["handler"] == b"vide" and res["vfourcc"] is None:
            res["vfourcc"] = t["fourcc"]
            res["vcodec"] = CODEC.get(t["fourcc"], (t["fourcc"] or "").lower() or None)
            w, h = t["w"], t["h"]
            if t["rotation"] in (90, 270):
                w, h = h, w
            res["w"], res["h"], res["rotation"], res["fps"] = w, h, t["rotation"], t["fps"]
            if res["duration_s"] is None and t["duration_s"] is not None:
                res["duration_s"] = round(t["duration_s"], 3)
        elif t["handler"] == b"soun" and res["afourcc"] is None:
            res["afourcc"] = t["fourcc"]
            res["acodec"] = CODEC.get(t["fourcc"], (t["fourcc"] or "").lower() or None)
    res["edit_list"] = edit


# ---------------------------------------------------------------- entry point

def _open_safe(path):
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode):
        raise MediaError("symlink not allowed")
    if not stat.S_ISREG(st.st_mode):
        raise MediaError("not a regular file")
    if st.st_nlink > 1:
        raise MediaError("hard-linked file not allowed")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    return os.fdopen(fd, "rb"), st.st_size


def _sha256(f):
    f.seek(0)
    h = hashlib.sha256()
    while True:
        b = f.read(1024 * 1024)
        if not b:
            break
        h.update(b)
    return h.hexdigest()


def probe(path, hash_media=True):
    res = _blank(path)
    try:
        f, size = _open_safe(str(path))
    except (OSError, MediaError) as e:
        res["error"] = str(e) if isinstance(e, MediaError) else "cannot open: %s" % e.__class__.__name__
        return res
    with f:
        res["bytes"] = size
        head = f.read(HEAD_BYTES)
        fmt = sniff(head)
        if fmt is None:
            res["error"] = "unknown format (magic bytes)" if head else "empty file"
            return res
        res["format"], res["type"], res["mime"] = fmt, TYPE.get(fmt), MIME.get(fmt)
        res["ext_mismatch"] = fmt not in EXT.get(res["ext"], ())
        try:
            if fmt in ("mp4", "mov"):
                _probe_bmff(f, size, res)
            elif fmt == "pdf":
                if size <= PDF_MAX_BYTES:
                    f.seek(0)
                    res["pages"] = len(_PDF_PAGE.findall(f.read()))
            elif TYPE.get(fmt) == "image" and fmt != "heic":
                res["w"], res["h"] = _image_size(fmt, head)
        except (MediaError, struct.error, IndexError) as e:
            res["error"] = str(e) if isinstance(e, MediaError) else "malformed %s" % fmt
            return res
        if hash_media:
            res["sha256"] = _sha256(f)
    return res


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    hash_media = "--no-hash" not in args
    paths = [a for a in args if a != "--no-hash"]
    if not paths:
        print(__doc__.strip().split("CLI:")[1].strip(), file=sys.stderr)
        return 2
    bad = 0
    for p in paths:
        r = probe(p, hash_media=hash_media)
        bad += 1 if r.get("error") else 0
        print(json.dumps(r, ensure_ascii=False, sort_keys=True))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
