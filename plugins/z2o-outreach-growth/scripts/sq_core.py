"""z2o-outreach-growth core: canonical JSON, hashes, durable chained JSONL, locks, clock, safe fs, public/ writer
and the pure state fold with the explicit transition table.

Stdlib only; parses under Python 3.9. No network. The fold is pure: it never reads or writes files.
The transition table, invariants and write permissions are documented in docs/state-machine.md.
"""
import contextlib
import datetime
import errno
import fcntl
import hashlib
import heapq
import json
import os
import re
import stat
import time
import unicodedata

# ------------------------------------------------------------------ constants

MAX_READ = 64 * 1024  # cap for reads from agent-writable zones (inbox, requests)
GENESIS = "0" * 64  # prev of the first row in a chained JSONL file
ID_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,80}")
DUPLICATE_WINDOW_S = 30 * 86400
TEXT_DUP_MIN_LEN = 40
SLEEP_SKEW_S = 30.0
WINDOW_LEAD_S = 60  # attempting may start scheduled_at - 60 s
WINDOW_SLACK_S = 300  # not_after - scheduled_at >= timeout_s + 300
HORIZON_DAYS = 21
BATCH_MAX = 5
MAX_CANCELS_PER_TICK = 3
F_FULLFSYNC = getattr(fcntl, "F_FULLFSYNC", None)
_O_DIR = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_O_NOFOLLOW = os.O_NOFOLLOW


class CoreError(Exception):
    """Base error of sq_core."""


class IllegalTransition(CoreError):
    """A state change outside the transition table or its guards. Never written."""


class UnsafePath(CoreError):
    """Path escapes its root, is a symlink, a hard link, not a regular file or too large."""


class TornTail(CoreError):
    """The chained file ends with a line without newline; recover_torn_tail first."""

    def __init__(self, info):
        CoreError.__init__(self, "torn tail: %d bytes" % info.get("bytes", 0))
        self.info = info


class LockBusy(CoreError):
    """The lock is held by another open file description."""


class PublicLeak(CoreError):
    """A public/ document holds a forbidden key or value."""


# ------------------------------------------------------------------ canonical JSON and hashes

def nfc(obj):
    """Return a copy with every string (keys too) in Unicode NFC."""
    if isinstance(obj, str):
        return unicodedata.normalize("NFC", obj)
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if not isinstance(k, str):
                raise TypeError("canonical JSON keys must be strings")
            out[unicodedata.normalize("NFC", k)] = nfc(v)
        return out
    if isinstance(obj, (list, tuple)):
        return [nfc(v) for v in obj]
    return obj


def canonical_json(obj):
    """Sorted keys, no spaces, UTF-8, NFC strings, no NaN or infinity. Byte-equal to the
    content_item payload_hash form for NFC input."""
    return json.dumps(nfc(obj), sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_json(obj):
    return sha256_bytes(canonical_json(obj))


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    fd = os.open(path, os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC)
    try:
        while True:
            b = os.read(fd, chunk)
            if not b:
                break
            h.update(b)
    finally:
        os.close(fd)
    return h.hexdigest()


def content_sha256(render, media_shas, kind, options):
    """Duplicate-check key: render (text, title, fields, sent_fields) + ordered media sha + kind + options."""
    return sha256_json({"render": render, "media": list(media_shas or []), "kind": kind, "options": options or {}})


def valid_id(s):
    return isinstance(s, str) and ID_RE.fullmatch(s) is not None


def unit_id(item_id, account_alias):
    if not (valid_id(item_id) and valid_id(account_alias)):
        raise ValueError("invalid id")
    u = "%s--%s" % (item_id, account_alias)
    if not valid_id(u):
        raise ValueError("unit_id too long")
    return u


def idem_key(platform, target_identity, item_id):
    """'<platform>|<target identity>|<item_id>' (binding v2)."""
    for part in (platform, target_identity):
        if not isinstance(part, str) or not part or "|" in part or re.search(r"\s", part):
            raise ValueError("invalid idem_key part")
    if not valid_id(item_id):
        raise ValueError("invalid item_id")
    return "%s|%s|%s" % (platform, target_identity, item_id)


def iso_utc(t):
    return datetime.datetime.fromtimestamp(t, tz=datetime.timezone.utc).isoformat()


def parse_ts(s):
    """ISO 8601 with offset -> epoch seconds. A value without offset is rejected."""
    if not isinstance(s, str) or not s:
        raise ValueError("timestamp must be a string")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.datetime.fromisoformat(s)
    if dt.tzinfo is None:
        raise ValueError("timestamp without offset")
    return dt.timestamp()


def social_dir(environ=None):
    """State root. MASTER_SOCIAL_DIR is honoured only outside launchd (invariant 7)."""
    env = os.environ if environ is None else environ
    home = env.get("HOME") or os.path.expanduser("~")
    default = os.path.join(home, ".claude", "social")
    if env.get("AM_SOCIAL_RUNNER") == "launchd":
        return default
    return env.get("MASTER_SOCIAL_DIR") or default


# ------------------------------------------------------------------ clock

class Clock(object):
    """Injectable clock: wall time, monotonic time, sleep."""

    def time(self):
        return time.time()

    def monotonic(self):
        return time.monotonic()

    def sleep(self, s):
        time.sleep(s)

    def mark(self):
        return (self.time(), self.monotonic())

    def skew(self, mark):
        """Wall time elapsed minus monotonic time elapsed since mark (macOS sleep shows here)."""
        w0, m0 = mark
        return (self.time() - w0) - (self.monotonic() - m0)


class FakeClock(Clock):
    def __init__(self, t=0.0, m=1000.0):
        self.t = float(t)
        self.m = float(m)

    def time(self):
        return self.t

    def monotonic(self):
        return self.m

    def sleep(self, s):
        self.advance(s)

    def advance(self, s):
        self.t += s
        self.m += s

    def suspend(self, s):
        """Simulate machine sleep: wall clock moves, monotonic clock does not."""
        self.t += s


def sleep_skew(clock, mark, threshold=SLEEP_SKEW_S):
    s = clock.skew(mark)
    return s if abs(s) > threshold else 0.0


# ------------------------------------------------------------------ durability

def full_fsync(fd):
    """F_FULLFSYNC on macOS (flushes the drive cache); os.fsync when unavailable or refused."""
    if F_FULLFSYNC is not None:
        try:
            fcntl.fcntl(fd, F_FULLFSYNC)
            return
        except OSError:
            pass
    os.fsync(fd)


def fsync_dir(path):
    fd = os.open(path, os.O_RDONLY | _O_DIR | _O_CLOEXEC)
    try:
        try:
            full_fsync(fd)
        except OSError:
            pass
    finally:
        os.close(fd)


def _write_all(fd, data):
    view = memoryview(data)
    while view:
        n = os.write(fd, view)
        view = view[n:]


# ------------------------------------------------------------------ locks

def _pid_alive(pid):
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class FileLock(object):
    """flock on its own file; holds {pid, start, expected_end, name} while held."""

    def __init__(self, path, expected_s=None, blocking=True, timeout_s=10.0, clock=None, name=None):
        self.path = path
        self.expected_s = expected_s
        self.blocking = blocking
        self.timeout_s = timeout_s
        self.clock = clock or Clock()
        self.name = name or os.path.basename(path)
        self.fd = None
        self.held = False

    def acquire(self):
        d = os.path.dirname(self.path)
        if d:
            os.makedirs(d, 0o700, exist_ok=True)
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT | _O_NOFOLLOW | _O_CLOEXEC, 0o600)
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                raise UnsafePath("lock is not a regular file")
            deadline = time.monotonic() + (self.timeout_s or 0)
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError as e:
                    if e.errno not in (errno.EWOULDBLOCK, errno.EAGAIN):
                        raise
                    if not self.blocking or time.monotonic() >= deadline:
                        raise LockBusy(self.name)
                    time.sleep(0.02)
            now = self.clock.time()
            meta = {"pid": os.getpid(), "start": now, "name": self.name,
                    "expected_end": (now + self.expected_s) if self.expected_s is not None else None}
            os.ftruncate(fd, 0)
            os.pwrite(fd, canonical_json(meta), 0)
        except BaseException:
            os.close(fd)
            raise
        self.fd = fd
        self.held = True
        return self

    def release(self):
        if self.fd is None:
            return
        try:
            os.ftruncate(self.fd, 0)
            fcntl.flock(self.fd, fcntl.LOCK_UN)
        finally:
            os.close(self.fd)
            self.fd = None
            self.held = False

    def __enter__(self):
        if not self.held:
            self.acquire()
        return self

    def __exit__(self, *exc):
        self.release()
        return False


def account_lock(state_dir, account, expected_s, clock=None):
    """Per-account worker lock lock/<account>; non-blocking (a busy account is skipped)."""
    if not valid_id(account):
        raise ValueError("invalid account alias")
    return FileLock(os.path.join(state_dir, "lock", account), expected_s=expected_s, blocking=False,
                    clock=clock, name="account:" + account)


def ledger_lock(state_dir, timeout_s=10.0, clock=None):
    """Short global lock for appends to ledger.jsonl and approvals.jsonl."""
    return FileLock(os.path.join(state_dir, "ledger.lock"), expected_s=timeout_s, blocking=True,
                    timeout_s=timeout_s, clock=clock, name="ledger")


def lock_status(path, clock=None):
    """{held, stuck (held past expected_end), leftover (metadata of a dead holder), pid, pid_alive}."""
    clock = clock or Clock()
    out = {"exists": False, "held": False, "stuck": False, "leftover": False, "pid": None, "pid_alive": False,
           "start": None, "expected_end": None}
    try:
        fd = os.open(path, os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC)
    except FileNotFoundError:
        return out
    try:
        out["exists"] = True
        raw = os.read(fd, 4096)
        try:
            meta = json.loads(raw.decode("utf-8")) if raw else {}
        except ValueError:
            meta = {}
        if not isinstance(meta, dict):
            meta = {}
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(fd, fcntl.LOCK_UN)
            held = False
        except OSError as e:
            if e.errno not in (errno.EWOULDBLOCK, errno.EAGAIN):
                raise
            held = True
    finally:
        os.close(fd)
    out["held"] = held
    out["pid"] = meta.get("pid")
    out["pid_alive"] = _pid_alive(meta.get("pid"))
    out["start"] = meta.get("start")
    out["expected_end"] = meta.get("expected_end")
    end = meta.get("expected_end")
    out["stuck"] = bool(held and isinstance(end, (int, float)) and clock.time() > end)
    out["leftover"] = bool(not held and meta)
    return out


# ------------------------------------------------------------------ chained append-only JSONL

_TORN_ID = re.compile(rb'"approval_id":"([a-z0-9][a-z0-9-]{0,80})"')


def _torn_info(tail, offset):
    m = _TORN_ID.search(tail)
    return {"bytes": len(tail), "offset": offset, "sha256": sha256_bytes(tail),
            "approval_id": m.group(1).decode("ascii") if m else None}


def _rfind_nl(fd, end):
    """Index of the last b'\\n' in [0, end) or -1."""
    pos = end
    while pos > 0:
        start = max(0, pos - 4096)
        chunk = os.pread(fd, pos - start, start)
        i = chunk.rfind(b"\n")
        if i >= 0:
            return start + i
        pos = start
    return -1


def _tail(fd):
    """(last complete line or None, torn info or None)."""
    size = os.fstat(fd).st_size
    if size == 0:
        return None, None
    if os.pread(fd, 1, size - 1) != b"\n":
        start = _rfind_nl(fd, size) + 1
        return None, _torn_info(os.pread(fd, size - start, start), start)
    start = _rfind_nl(fd, size - 1) + 1
    return os.pread(fd, size - 1 - start, start), None


def append_chained(path, row, lock_path=None, timeout_s=10.0, clock=None):
    """Append one row with seq and prev (sha256 of the previous line bytes, newline excluded).
    O_APPEND + flock on the file, F_FULLFSYNC, parent dir fsync on create. Optional outer lock
    (ledger.lock). Raises TornTail when the file ends without newline."""
    if "seq" in row or "prev" in row:
        raise ValueError("seq and prev are assigned by append_chained")
    outer = FileLock(lock_path, expected_s=timeout_s, blocking=True, timeout_s=timeout_s, clock=clock) \
        if lock_path else contextlib.nullcontext()
    with outer:
        created = not os.path.lexists(path)
        fd = os.open(path, os.O_RDWR | os.O_APPEND | os.O_CREAT | _O_NOFOLLOW | _O_CLOEXEC, 0o600)
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
                raise UnsafePath("chained file must be a regular file with one link")
            fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                last, torn = _tail(fd)
                if torn is not None:
                    raise TornTail(torn)
                if last is None:
                    seq, prev = 1, GENESIS
                else:
                    obj = json.loads(last.decode("utf-8"))
                    if not isinstance(obj.get("seq"), int) or isinstance(obj.get("seq"), bool):
                        raise CoreError("last row has no integer seq")
                    seq, prev = obj["seq"] + 1, sha256_bytes(last)
                out = dict(row)
                out["seq"] = seq
                out["prev"] = prev
                _write_all(fd, canonical_json(out) + b"\n")
                full_fsync(fd)
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)
        if created:
            fsync_dir(os.path.dirname(path) or ".")
    return out


def read_chain(path):
    """Read and verify a chained file. Returns {ok, rows, torn, broken, lines}.
    torn: last line without newline (not a row; approval_id is an unconfirmed candidate).
    broken: first complete line with bad json, non-canonical bytes, seq or prev; rows then holds
    only the rows before the suspect pair."""
    res = {"ok": True, "rows": [], "torn": None, "broken": None, "lines": 0}
    try:
        fd = os.open(path, os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC)
    except FileNotFoundError:
        return res
    try:
        chunks = []
        while True:
            b = os.read(fd, 1 << 20)
            if not b:
                break
            chunks.append(b)
    finally:
        os.close(fd)
    data = b"".join(chunks)
    lines = data.split(b"\n")
    tail = lines.pop()
    if tail:
        res["torn"] = _torn_info(tail, len(data) - len(tail))
    res["lines"] = len(lines)
    prev = GENESIS
    rows = []
    for i, line in enumerate(lines):
        reason = None
        try:
            obj = json.loads(line.decode("utf-8"))
        except ValueError:
            obj, reason = None, "json"
        if reason is None and not isinstance(obj, dict):
            reason = "json"
        if reason is None and canonical_json(obj) != line:
            reason = "canonical"
        if reason is None:
            seq = obj.get("seq")
            if not isinstance(seq, int) or isinstance(seq, bool) or seq != i + 1:
                reason = "seq"
            elif obj.get("prev") != prev:
                reason = "prev"
        if reason is not None:
            res["ok"] = False
            res["broken"] = {"line": i + 1, "reason": reason}
            keep = i - 1 if reason in ("seq", "prev") else i
            rows = rows[:max(keep, 0)]
            break
        rows.append(obj)
        prev = sha256_bytes(line)
    res["rows"] = rows
    return res


def recover_torn_tail(path, lock_path=None, timeout_s=10.0):
    """Move a newline-less last line to <path>.torn (append + newline) and truncate it away.
    Returns the torn info (approval_id = unconfirmed candidate) or None when the file is clean."""
    outer = FileLock(lock_path, expected_s=timeout_s, timeout_s=timeout_s) if lock_path else contextlib.nullcontext()
    with outer:
        try:
            fd = os.open(path, os.O_RDWR | _O_NOFOLLOW | _O_CLOEXEC)
        except FileNotFoundError:
            return None
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                _, torn = _tail(fd)
                if torn is None:
                    return None
                start = torn["offset"]
                tail = os.pread(fd, torn["bytes"], start)
                tfd = os.open(path + ".torn", os.O_WRONLY | os.O_APPEND | os.O_CREAT | _O_NOFOLLOW | _O_CLOEXEC,
                              0o600)
                try:
                    _write_all(tfd, tail + b"\n")
                    full_fsync(tfd)
                finally:
                    os.close(tfd)
                os.ftruncate(fd, start)
                full_fsync(fd)
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)
        fsync_dir(os.path.dirname(path) or ".")
        return torn


# ------------------------------------------------------------------ safe filesystem (agent-writable zones)

class SafeRoot(object):
    """All access goes through a dir fd chain: each component lstat'ed, opened O_NOFOLLOW; files must be
    regular with st_nlink == 1; realpath must stay under root; reads capped (64 KB default);
    writes are O_CREAT|O_EXCL or tmp + os.replace."""

    def __init__(self, root):
        if not isinstance(root, str) or not os.path.isabs(root):
            raise UnsafePath("root must be absolute")
        st = os.lstat(root)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
            raise UnsafePath("root must be a real directory")
        self.root = os.path.realpath(root)

    @staticmethod
    def _parts(rel):
        if not isinstance(rel, str) or "\x00" in rel or rel.startswith("/"):
            raise UnsafePath("bad relative path")
        if rel == "":
            return []
        parts = rel.split("/")
        for p in parts:
            if p in ("", ".", ".."):
                raise UnsafePath("bad path component")
        return parts

    def _open_dir(self, parts, create=False, mode=0o700):
        fd = os.open(self.root, os.O_RDONLY | _O_DIR | _O_NOFOLLOW | _O_CLOEXEC)
        try:
            for p in parts:
                try:
                    st = os.stat(p, dir_fd=fd, follow_symlinks=False)
                except FileNotFoundError:
                    if not create:
                        raise
                    os.mkdir(p, mode, dir_fd=fd)
                    st = os.stat(p, dir_fd=fd, follow_symlinks=False)
                if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
                    raise UnsafePath("component is not a real directory")
                nfd = os.open(p, os.O_RDONLY | _O_DIR | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=fd)
                os.close(fd)
                fd = nfd
                if not stat.S_ISDIR(os.fstat(fd).st_mode):
                    raise UnsafePath("component is not a directory")
        except BaseException:
            os.close(fd)
            raise
        return fd

    def _check_real(self, rel):
        rp = os.path.realpath(os.path.join(self.root, rel))
        if not (rp == self.root or rp.startswith(self.root + os.sep)):
            raise UnsafePath("path escapes root")

    @staticmethod
    def _open_file(name, flags, mode, dfd):
        try:
            return os.open(name, flags | _O_NOFOLLOW | _O_CLOEXEC, mode, dir_fd=dfd)
        except OSError as e:
            if e.errno in (errno.ELOOP, errno.EMLINK):
                raise UnsafePath("symlink refused")
            raise

    def read_bytes(self, rel, cap=MAX_READ):
        parts = self._parts(rel)
        if not parts:
            raise UnsafePath("empty path")
        dfd = self._open_dir(parts[:-1])
        try:
            fd = self._open_file(parts[-1], os.O_RDONLY | os.O_NONBLOCK, 0, dfd)
            try:
                st = os.fstat(fd)
                if not stat.S_ISREG(st.st_mode):
                    raise UnsafePath("not a regular file")
                if st.st_nlink != 1:
                    raise UnsafePath("hard link refused")
                if st.st_size > cap:
                    raise UnsafePath("file over cap")
                chunks, total = [], 0
                while total <= cap:
                    b = os.read(fd, cap + 1 - total)
                    if not b:
                        break
                    chunks.append(b)
                    total += len(b)
                if total > cap:
                    raise UnsafePath("file over cap")
            finally:
                os.close(fd)
        finally:
            os.close(dfd)
        self._check_real(rel)
        return b"".join(chunks)

    def read_json(self, rel, cap=MAX_READ):
        return json.loads(self.read_bytes(rel, cap).decode("utf-8"))

    def listdir(self, rel=""):
        dfd = self._open_dir(self._parts(rel))
        try:
            return sorted(os.listdir(dfd))
        finally:
            os.close(dfd)

    def write_new(self, rel, data, mode=0o600, makedirs=False):
        parts = self._parts(rel)
        if not parts:
            raise UnsafePath("empty path")
        dfd = self._open_dir(parts[:-1], create=makedirs)
        try:
            fd = self._open_file(parts[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode, dfd)
            try:
                os.fchmod(fd, mode)
                _write_all(fd, data)
                full_fsync(fd)
            finally:
                os.close(fd)
            try:
                full_fsync(dfd)
            except OSError:
                pass
        finally:
            os.close(dfd)

    def write_atomic(self, rel, data, mode=0o644, makedirs=False):
        parts = self._parts(rel)
        if not parts:
            raise UnsafePath("empty path")
        name = parts[-1]
        dfd = self._open_dir(parts[:-1], create=makedirs)
        try:
            try:
                st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
                if stat.S_ISDIR(st.st_mode):
                    raise UnsafePath("target is a directory")
            except FileNotFoundError:
                pass
            tmp = ".tmp-%d-%s" % (os.getpid(), os.urandom(6).hex())
            fd = self._open_file(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode, dfd)
            try:
                os.fchmod(fd, mode)
                _write_all(fd, data)
                full_fsync(fd)
            finally:
                os.close(fd)
            try:
                os.replace(tmp, name, src_dir_fd=dfd, dst_dir_fd=dfd)
            except BaseException:
                try:
                    os.unlink(tmp, dir_fd=dfd)
                except OSError:
                    pass
                raise
            try:
                full_fsync(dfd)
            except OSError:
                pass
        finally:
            os.close(dfd)

    def unlink(self, rel):
        parts = self._parts(rel)
        if not parts:
            raise UnsafePath("empty path")
        dfd = self._open_dir(parts[:-1])
        try:
            st = os.stat(parts[-1], dir_fd=dfd, follow_symlinks=False)
            if stat.S_ISDIR(st.st_mode):
                raise UnsafePath("target is a directory")
            os.unlink(parts[-1], dir_fd=dfd)
            try:
                full_fsync(dfd)
            except OSError:
                pass
        finally:
            os.close(dfd)


def create_inflight(state_dir, approval_id, data):
    """inflight/<approval_id> with O_EXCL and F_FULLFSYNC; FileExistsError when it already exists."""
    if not valid_id(approval_id):
        raise ValueError("invalid approval_id")
    SafeRoot(state_dir).write_new("inflight/" + approval_id, canonical_json(data) + b"\n", mode=0o600,
                                  makedirs=True)


def list_inflight(state_dir):
    try:
        names = SafeRoot(state_dir).listdir("inflight")
    except FileNotFoundError:
        return []
    return [n for n in names if valid_id(n)]


def clear_inflight(state_dir, approval_id):
    if not valid_id(approval_id):
        raise ValueError("invalid approval_id")
    SafeRoot(state_dir).unlink("inflight/" + approval_id)


# ------------------------------------------------------------------ transition table

PRE_MUTATION = ("approved", "staged", "preflight_wait", "quota_wait", "rate_wait", "pending_cap")
STATES = frozenset([
    "received", "invalid", "valid", "cooldown", "awaiting_approval",
    "approved", "superseded", "cancelled", "stale", "missed",
    "preflight_wait", "quota_wait", "rate_wait", "pending_cap", "staged",
    "attempting", "container_created", "published", "scheduled_remote", "held_remote", "needs_remote_delete",
    "inbox_delivered", "failed", "unconfirmed", "possible_match", "closed_not_published", "needs_manual",
])
TERMINAL = frozenset(["published", "cancelled", "closed_not_published", "failed", "missed", "stale",
                      "superseded", "invalid"])
OPEN_STATES = frozenset(PRE_MUTATION + ("attempting", "container_created", "unconfirmed", "possible_match",
                                        "inbox_delivered", "scheduled_remote", "held_remote",
                                        "needs_remote_delete", "needs_manual"))
# states in which this approval may already have produced (or is producing) a post
CONSUMED_STATES = frozenset(["attempting", "container_created", "unconfirmed", "possible_match", "inbox_delivered",
                             "scheduled_remote", "held_remote", "needs_remote_delete", "published", "needs_manual"])
ATTEMPTABLE = frozenset(PRE_MUTATION + ("container_created",))
CANCELLABLE = frozenset(PRE_MUTATION + ("container_created", "needs_manual"))
TOO_LATE = frozenset(["attempting", "unconfirmed", "possible_match", "inbox_delivered"])
UNCERTAIN = frozenset(["unconfirmed", "possible_match"])

INFO_EVENTS = frozenset(["tick", "probe", "request_applied", "request_too_late", "unledgered_post",
                         "enroll_rejected", "worker_stuck", "ids_noted"])
LEDGER_EVENTS = frozenset([
    "preflight_fail", "quota_wait", "rate_wait", "pending_cap", "staged", "attempting", "published",
    "scheduled_remote", "inbox_delivered", "container_created", "failed", "unconfirmed", "readback_match",
    "possible_match", "post_step_failed", "unscheduled", "held_remote", "missed", "stale", "cancelled",
    "needs_manual", "needs_remote_delete",
]) | INFO_EVENTS
APPROVAL_TYPES = frozenset(["approve", "reject", "revoke", "resume", "resolve_published", "resolve_not_published",
                            "resolve_external", "retry_verified_not_published", "unschedule", "remote_delete"])
MUTATION_EVENTS = frozenset(["attempting", "published", "scheduled_remote", "inbox_delivered", "container_created",
                             "unconfirmed", "readback_match", "possible_match"])
REQUEST_TYPES = frozenset(["cancel", "revoke", "pause"])

TRANSITIONS = {}


def _add(froms, event, to):
    for f in froms:
        TRANSITIONS[(f, event)] = to


# before approval (ingest side)
_add(["received"], "invalid", "invalid")
_add(["received"], "valid", "valid")
_add(["valid"], "cooldown", "cooldown")
_add(["cooldown"], "cooldown_elapsed", "awaiting_approval")
_add(["awaiting_approval"], "approve", "approved")  # only with a valid WebAuthn assertion or sshsig
_add(["awaiting_approval"], "reject", "cancelled")
# approved and the other side-effect-free states
_add(["approved"], "supersede", "superseded")  # only while the approval has no ledger event
_add(PRE_MUTATION, "cancelled", "cancelled")
_add(PRE_MUTATION, "revoke", "cancelled")
_add(PRE_MUTATION, "stale", "stale")
_add(PRE_MUTATION, "missed", "missed")
_add(PRE_MUTATION, "preflight_fail", "preflight_wait")
_add(PRE_MUTATION, "quota_wait", "quota_wait")
_add(PRE_MUTATION, "rate_wait", "rate_wait")
_add(PRE_MUTATION, "pending_cap", "pending_cap")
_add(PRE_MUTATION, "staged", "staged")
_add(PRE_MUTATION, "attempting", "attempting")
_add(PRE_MUTATION, "needs_manual", "needs_manual")
# the mutation
_add(["attempting"], "published", "published")
_add(["attempting"], "scheduled_remote", "scheduled_remote")
_add(["attempting"], "inbox_delivered", "inbox_delivered")
_add(["attempting"], "container_created", "container_created")
_add(["attempting"], "failed", "failed")
_add(["attempting"], "unconfirmed", "unconfirmed")
_add(["attempting"], "rate_wait", "unconfirmed")  # rate or quota after the mutation started is uncertain
_add(["attempting"], "quota_wait", "unconfirmed")
# TikTok init refused with an explicit pending-share code and no publish_id: nothing was created
_add(["attempting"], "pending_cap", "pending_cap")
# Instagram container: publish retries reuse the same creation_id
_add(["container_created"], "attempting", "attempting")
_add(["container_created"], "cancelled", "cancelled")
_add(["container_created"], "revoke", "cancelled")
_add(["container_created"], "missed", "missed")
_add(["container_created"], "stale", "stale")
_add(["container_created"], "failed", "failed")
_add(["container_created"], "unconfirmed", "unconfirmed")
# uncertainty
_add(["unconfirmed"], "readback_match", "published")
_add(["unconfirmed"], "published", "published")  # e.g. TikTok PUBLISH_COMPLETE
_add(["unconfirmed"], "possible_match", "possible_match")
_add(["unconfirmed"], "failed", "failed")  # platform evidence, e.g. TikTok FAILED
_add(["unconfirmed"], "inbox_delivered", "inbox_delivered")  # TikTok status SEND_TO_USER_INBOX after ambiguity
_add(["unconfirmed", "possible_match", "inbox_delivered", "needs_manual"], "resolve_published", "published")
_add(["unconfirmed", "possible_match", "inbox_delivered", "needs_manual"], "resolve_not_published",
     "closed_not_published")
_add(["inbox_delivered"], "published", "published")
_add(["needs_manual"], "cancelled", "cancelled")
_add(["needs_manual"], "revoke", "cancelled")
# remote scheduling
_add(["scheduled_remote"], "published", "published")
_add(["scheduled_remote"], "readback_match", "published")
_add(["scheduled_remote"], "unschedule", "scheduled_remote")  # signed card: authorises the unschedule
_add(["scheduled_remote"], "unscheduled", "held_remote")  # guard: unschedule signed
_add(["scheduled_remote"], "held_remote", "held_remote")  # guard: unschedule signed
_add(["held_remote"], "remote_delete", "held_remote")  # signed card: authorises the irreversible delete
_add(["held_remote"], "needs_remote_delete", "needs_remote_delete")  # guard: remote_delete signed
_add(["needs_remote_delete"], "cancelled", "cancelled")
# after the fact
_add(["published"], "post_step_failed", "published")
_add(["scheduled_remote"], "post_step_failed", "scheduled_remote")  # e.g. YouTube thumbnails.set after upload
# pending_cap after attempting: nothing was created (explicit refusal, no publish_id); a signed retry re-arms
_add(["failed", "closed_not_published", "pending_cap"], "retry_verified_not_published", "approved")

EVENTS = frozenset(e for (_, e) in TRANSITIONS) | LEDGER_EVENTS
ALLOWED_PAIRS = frozenset((f, t) for (f, _), t in TRANSITIONS.items())


def next_state(state, event):
    """Pure table lookup. Informational events keep the state. Anything else raises."""
    if state not in STATES:
        raise IllegalTransition("unknown state %r" % (state,))
    if event in INFO_EVENTS:
        return state
    to = TRANSITIONS.get((state, event))
    if to is None:
        raise IllegalTransition("%s --%s--> not allowed" % (state, event))
    return to


def assert_transition(from_state, to_state):
    if (from_state, to_state) not in ALLOWED_PAIRS:
        raise IllegalTransition("%s -> %s not allowed" % (from_state, to_state))


def _guard(approvals, rec, event):
    """next_state plus the guards that need more than the current state. Raises IllegalTransition."""
    cur = rec["state"]
    new = next_state(cur, event)
    if event == "attempting" and cur != "container_created":
        for other in approvals.values():
            if other is not rec and other["idem_key"] == rec["idem_key"] and other["state"] in CONSUMED_STATES:
                raise IllegalTransition("idem_key %s already has a mutation" % rec["idem_key"])
        if rec["mutations"] >= 1 + rec["retries"]:
            raise IllegalTransition("mutation budget used; signed retry needed")
    if event == "retry_verified_not_published" and rec["mutations"] <= rec["retries"]:
        # a retry only restores a used mutation (e.g. pending_cap after attempting); a pre-mutation
        # pending_cap still has its budget, so a retry there would grant a second publish
        raise IllegalTransition("retry without a used mutation")
    if cur == "scheduled_remote" and event in ("unscheduled", "held_remote") and not rec["unschedule_ok"]:
        raise IllegalTransition("unschedule without a signed card")
    if event == "needs_remote_delete" and not rec["remote_delete_ok"]:
        raise IllegalTransition("remote delete without a signed card")
    return new


# ------------------------------------------------------------------ fold

def structurally_signed(row):
    """Default verifier: the row names a signature method and carries an assertion. The real
    cryptographic check (WebAuthn, sshsig) is injected by the runtime through fold(verify=...)."""
    if row.get("method") not in ("webauthn", "sshsig") or not row.get("assertion"):
        return False
    if row.get("type") == "approve" and not row.get("binding_sha256"):
        return False
    return True


def _account_of(row, b):
    acct = b.get("account") or row.get("account")
    if not acct and isinstance(row.get("unit_id"), str) and "--" in row["unit_id"]:
        acct = row["unit_id"].split("--", 1)[1]
    return acct


def _valid_request(req):
    if not isinstance(req, dict) or req.get("type") not in REQUEST_TYPES:
        return False
    if req["type"] in ("cancel", "revoke") and not valid_id(req.get("unit_id")):
        return False
    return True


def fold(approvals_rows, ledger_rows, requests, bindings=None, units=None, now=None, verify=None, strict=True):
    """Pure fold of approvals.jsonl, ledger.jsonl and requests/*.json into per-unit and per-approval state.

    bindings: {approval_id: binding} (account, content_sha256, text_sha256, text_len, media_shas,
    scheduled_at, not_after, timeout_s, idem_key). units: {unit_id: {valid, approvable_after, account}}
    from the inbox, for pre-approval states. verify(row) -> bool checks signatures (default structural).
    strict: an illegal transition raises IllegalTransition; otherwise it is listed in anomalies and skipped.
    """
    bindings = bindings or {}
    verify = verify or structurally_signed
    res = {"units": {}, "approvals": {}, "by_idem": {}, "anomalies": [], "ignored_rows": [],
           "ignored_requests": [], "cancel_requested": [], "paused_requested": False, "blocked_accounts": [],
           "external_refs": [], "resume_rows": 0, "publishes_without_valid_approval": 0}
    approvals = res["approvals"]
    order = []  # unit creation order
    no_approval = set()
    blocked = set()

    def anomaly(msg, row):
        if strict:
            raise IllegalTransition(msg)
        res["anomalies"].append({"reason": msg, "approval_id": row.get("approval_id"), "seq": row.get("seq")})

    def unit_entry(uid):
        u = res["units"].get(uid)
        if u is None:
            u = {"unit_id": uid, "state": None, "approval_id": None, "account": None, "idem_key": None,
                 "approvals": [], "cancel_requested": False, "prior_cancel": False, "approvable_after": None}
            res["units"][uid] = u
            order.append(uid)
        return u

    def apply(rec, event, row, from_ledger):
        try:
            new = _guard(approvals, rec, event)
        except IllegalTransition as e:
            anomaly(str(e), row)
            return
        cur = rec["state"]
        if event == "attempting" and cur != "container_created":
            rec["mutations"] += 1
        if event == "unschedule":
            rec["unschedule_ok"] = True
        elif event == "remote_delete":
            rec["remote_delete_ok"] = True
        elif event == "retry_verified_not_published":
            rec["retries"] += 1
        elif event == "post_step_failed":
            rec["post_step_failures"] += 1
        elif event == "failed":
            rec["fail_class"] = row.get("class")
            if row.get("class") == "auth" and rec["account"]:
                blocked.add(rec["account"])
        if new in ("published", "scheduled_remote") and (row.get("ref") or row.get("url")):
            rec["ref"] = row.get("ref") or row.get("url")
        if new in UNCERTAIN:
            rec["had_uncertain"] = True
        if new == "cancelled":
            unit_entry(rec["unit_id"])["prior_cancel"] = True
        if from_ledger and event not in INFO_EVENTS:
            rec["events"] += 1
        rec["state"] = new

    def new_record(row, state):
        aid = row["approval_id"]
        b = bindings.get(aid) or {}
        sched = b.get("scheduled_at")
        rec = {"approval_id": aid, "unit_id": row.get("unit_id"), "idem_key": row.get("idem_key") or b.get("idem_key"),
               "account": _account_of(row, b), "state": state, "superseded_by": None,
               "binding_sha256": row.get("binding_sha256"), "batch": bool(row.get("list_sha256")),
               "content_sha256": b.get("content_sha256"), "text_sha256": b.get("text_sha256"),
               "text_len": b.get("text_len") or 0, "media_shas": list(b.get("media_shas") or []),
               "scheduled_at": sched, "not_after": b.get("not_after"), "timeout_s": b.get("timeout_s"),
               "lead_s": int(b.get("lead_s") or 0), "ref": None,
               "approved_at": row.get("approved_at"), "events": 0, "mutations": 0, "retries": 0,
               "had_uncertain": False, "unschedule_ok": False, "remote_delete_ok": False, "fail_class": None,
               "post_step_failures": 0}
        approvals[aid] = rec
        u = unit_entry(rec["unit_id"])
        u["approvals"].append(aid)
        res["by_idem"].setdefault(rec["idem_key"], []).append(aid)
        if state == "cancelled":
            u["prior_cancel"] = True
        return rec

    def on_approval(row):
        aid, typ = row.get("approval_id"), row.get("type")
        if typ not in APPROVAL_TYPES:
            res["ignored_rows"].append({"reason": "unknown_type", "approval_id": aid})
            return
        if not verify(row):
            res["ignored_rows"].append({"reason": "unsigned", "approval_id": aid, "type": typ})
            return
        if typ == "resume":
            res["resume_rows"] += 1
            return
        if typ == "resolve_external":
            res["external_refs"].append(row.get("ref"))
            return
        if not valid_id(aid) or not valid_id(row.get("unit_id")):
            res["ignored_rows"].append({"reason": "bad_id", "approval_id": aid})
            return
        if typ == "approve":
            if aid in approvals:
                anomaly("duplicate approval_id", row)
                return
            idem = row.get("idem_key") or (bindings.get(aid) or {}).get("idem_key")
            prior = [o for o in approvals.values()
                     if (o["unit_id"] == row["unit_id"] or o["idem_key"] == idem) and o["state"] in OPEN_STATES]
            for o in prior:
                if not (o["state"] == "approved" and o["events"] == 0):
                    anomaly("approve while %s is %s" % (o["approval_id"], o["state"]), row)
                    return
            new = next_state("awaiting_approval", "approve")
            for o in prior:
                o["state"] = next_state(o["state"], "supersede")
                o["superseded_by"] = aid
            new_record(row, new)
            return
        if typ == "reject" and aid not in approvals:
            new_record(row, next_state("awaiting_approval", "reject"))
            return
        rec = approvals.get(aid)
        if rec is None:
            anomaly("%s for unknown approval" % typ, row)
            return
        apply(rec, "revoke" if typ == "reject" else typ, row, False)

    def on_ledger(row):
        ev, aid = row.get("event"), row.get("approval_id")
        if ev not in LEDGER_EVENTS:
            res["ignored_rows"].append({"reason": "unknown_event", "approval_id": aid, "seq": row.get("seq")})
            return
        if aid is None:
            if ev not in INFO_EVENTS:
                anomaly("%s without approval_id" % ev, row)
            return
        rec = approvals.get(aid)
        if rec is None:
            if ev in INFO_EVENTS:
                return
            if ev in MUTATION_EVENTS:
                no_approval.add(aid)
            anomaly("%s without a valid approval (%s)" % (ev, aid), row)
            return
        if row.get("unit_id") not in (None, rec["unit_id"]) or row.get("idem_key") not in (None, rec["idem_key"]):
            anomaly("ledger row does not match its approval", row)
            return
        apply(rec, ev, row, True)

    items = []
    for i, row in enumerate(approvals_rows or []):
        items.append((row, 0, i, row.get("approved_at") if isinstance(row, dict) else None))
    for i, row in enumerate(ledger_rows or []):
        items.append((row, 1, i, row.get("ts") if isinstance(row, dict) else None))
    keyed = []
    for row, src, i, ts in items:
        try:
            t = parse_ts(ts)
        except (ValueError, TypeError):
            if strict:
                raise IllegalTransition("row without a valid timestamp")
            res["ignored_rows"].append({"reason": "bad_ts", "source": "approvals" if src == 0 else "ledger"})
            continue
        keyed.append((t, src, i, row))
    # Each file replays in its own append order (ts can be stamped before ledger.lock, so ts order may
    # differ from append order); the two streams are merged on ts, approvals first on ties.
    streams = [[k for k in keyed if k[1] == s] for s in (0, 1)]
    for s in streams:
        s.sort(key=lambda x: x[2])
    merged = heapq.merge(streams[0], streams[1], key=lambda x: (x[0], x[1]))
    for _, src, _, row in merged:
        if src == 0:
            on_approval(row)
        else:
            on_ledger(row)

    for req in requests or []:
        if not _valid_request(req):
            res["ignored_requests"].append(req)
            continue
        if req["type"] == "pause":
            res["paused_requested"] = True
            continue
        if req["unit_id"] not in res["cancel_requested"]:
            res["cancel_requested"].append(req["unit_id"])
        if req["unit_id"] in res["units"]:
            u = res["units"][req["unit_id"]]
            u["cancel_requested"] = True
            u["prior_cancel"] = True

    for uid, info in sorted((units or {}).items()):
        u = unit_entry(uid)
        u["approvable_after"] = info.get("approvable_after")
        u["account"] = u["account"] or info.get("account")
        for k in ("item_id", "platform", "item_payload_hash", "suggested_at"):
            if info.get(k) is not None:
                u[k] = info.get(k)
        if u["approvals"]:
            continue
        st = "received"
        if info.get("valid") is False:
            st = next_state(st, "invalid")
        elif info.get("valid") is True:
            st = next_state(next_state(st, "valid"), "cooldown")
            try:
                ready = now is not None and now >= parse_ts(info.get("approvable_after"))
            except (ValueError, TypeError):
                ready = False
            if ready:
                st = next_state(st, "cooldown_elapsed")
        u["state"] = st
        if uid in res["cancel_requested"]:
            u["cancel_requested"] = u["prior_cancel"] = True

    for uid in order:
        u = res["units"][uid]
        if not u["approvals"]:
            continue
        recs = [approvals[a] for a in u["approvals"]]
        live = [r for r in recs if r["state"] in OPEN_STATES]
        pick = live[-1] if live else ([r for r in recs if r["state"] != "superseded"] or recs)[-1]
        u["state"] = pick["state"]
        u["approval_id"] = pick["approval_id"]
        u["account"] = pick["account"] or u["account"]
        u["idem_key"] = pick["idem_key"]

    res["blocked_accounts"] = sorted(blocked)
    res["publishes_without_valid_approval"] = len(no_approval)
    return res


# ------------------------------------------------------------------ approval and mutation rules

def _ts(v):
    try:
        return parse_ts(v)
    except (ValueError, TypeError):
        return None


def can_approve(state, cand, now, account_cfg=None, approve_cfg=None):
    """Core preconditions for a new approve (spec, policy and schema pins are checked by the caller).
    Returns {ok, reasons, supersedes}. Nothing is written here."""
    cfg = approve_cfg or {}
    acct = account_cfg if account_cfg is not None else {"enabled": True}
    reasons, supersedes = [], []
    approvals = state["approvals"]
    if not valid_id(cand.get("unit_id")):
        reasons.append("bad_id")
    if not acct.get("enabled"):
        reasons.append("account_disabled")
    after = _ts(cand.get("approvable_after"))
    if after is not None and now < after:
        reasons.append("cooldown")
    sched, not_after = _ts(cand.get("scheduled_at")), _ts(cand.get("not_after"))
    timeout = cand.get("timeout_s") or 0
    if sched is None or not_after is None:
        reasons.append("bad_time")
    else:
        if sched <= now:
            reasons.append("past")
        if sched > now + cfg.get("horizon_days", HORIZON_DAYS) * 86400:
            reasons.append("horizon")
        if not_after - sched < timeout + WINDOW_SLACK_S:
            reasons.append("window_short")
    need_cancel_ack = cand.get("unit_id") in state.get("cancel_requested", [])
    u = state["units"].get(cand.get("unit_id"))
    if u and u.get("prior_cancel"):
        need_cancel_ack = True
    need_dup_ack = False
    for rec in approvals.values():
        if rec["idem_key"] != cand.get("idem_key") and rec["unit_id"] != cand.get("unit_id"):
            continue
        st = rec["state"]
        if st == "published":
            reasons.append("idem_published")
        elif st in OPEN_STATES:
            if st == "approved" and rec["events"] == 0:
                supersedes.append(rec["approval_id"])
            else:
                reasons.append("idem_open")
        if st == "cancelled":
            need_cancel_ack = True
        if st == "failed" or st == "closed_not_published" or rec["had_uncertain"]:
            need_dup_ack = True
    if need_cancel_ack and not cand.get("ack_prior_cancel"):
        reasons.append("prior_cancel_ack")
    if need_dup_ack and not cand.get("ack_possible_duplicate"):
        reasons.append("possible_duplicate_ack")
    spacing_s = (acct.get("min_spacing_min") or 0) * 60
    for rec in approvals.values():
        if rec["account"] != cand.get("account") or rec["approval_id"] in supersedes:
            continue
        st = rec["state"]
        if st != "published" and st not in OPEN_STATES:
            continue
        at = _ts(rec["approved_at"])
        if at is not None and now - at < DUPLICATE_WINDOW_S and not cand.get("allow_duplicate"):
            if rec["content_sha256"] and rec["content_sha256"] == cand.get("content_sha256"):
                reasons.append("duplicate_content")
            media = list(cand.get("media_shas") or [])
            if ((cand.get("text_len") or 0) >= TEXT_DUP_MIN_LEN and rec["text_sha256"]
                    and rec["text_sha256"] == cand.get("text_sha256")
                    and (not media or sorted(media) == sorted(rec["media_shas"]))):
                reasons.append("duplicate_text")
        other = _ts(rec["scheduled_at"])
        if st in OPEN_STATES and spacing_s and other is not None and sched is not None \
                and abs(other - sched) < spacing_s:
            reasons.append("spacing")
    out = []
    for r in reasons:
        if r not in out:
            out.append(r)
    return {"ok": not out, "reasons": out, "supersedes": supersedes}


def check_batch(state, cands, batch_max=BATCH_MAX):
    """Batch rules: one item_id, at most batch_max units, every account approved singly before.
    Each unit must also pass can_approve."""
    reasons = []
    if len({c.get("item_id") for c in cands}) > 1:
        reasons.append("batch_mixed_items")
    if len(cands) > batch_max:
        reasons.append("batch_too_large")
    # proven = a single (non-batch) approval of this account that actually reached a mutation or published;
    # a reject card or a cancelled approval proves nothing
    proven = {r["account"] for r in state["approvals"].values()
              if not r["batch"] and (r["mutations"] > 0 or r["state"] == "published")}
    for c in cands:
        if c.get("account") not in proven:
            reasons.append("batch_account_unproven")
            break
    return {"ok": not reasons, "reasons": reasons}


def can_attempt(state, approval_id, now, paused=False):
    """Mutation gate: window scheduled_at - 60 <= now <= not_after - timeout_s, attemptable state,
    no other mutation for the idem_key, budget left. Locks, caps and inflight are the worker's job."""
    rec = state["approvals"].get(approval_id)
    if rec is None:
        return {"ok": False, "reasons": ["unknown_approval"]}
    reasons = []
    if paused:
        reasons.append("paused")
    if rec["state"] not in ATTEMPTABLE:
        reasons.append("state")
    else:
        try:
            _guard(state["approvals"], rec, "attempting")
        except IllegalTransition:
            reasons.append("idem_mutation")
    sched, not_after = _ts(rec["scheduled_at"]), _ts(rec["not_after"])
    if sched is None or not_after is None:
        reasons.append("no_binding")
    else:
        # remote scheduling (FB native, YouTube publishAt) starts lead_s earlier; the binding carries it
        if now < sched - max(WINDOW_LEAD_S, rec.get("lead_s") or 0):
            reasons.append("window_early")
        if now > not_after - (rec["timeout_s"] or 0):
            reasons.append("window_late")
    return {"ok": not reasons, "reasons": reasons}


def plan_requests(state, requests, max_cancels=MAX_CANCELS_PER_TICK):
    """Turn requests/*.json into ledger events (the caller adds ts and appends under ledger.lock).
    A cancel covers every open approval of the unit; mutation started -> request_too_late;
    scheduled_remote -> unschedule card only; more than max_cancels -> deferred with an alarm."""
    out = {"events": [], "paused": False, "deferred": [], "ignored": [], "unschedule_cards": [],
           "alarm_many_cancels": False}
    applied = 0
    for req in requests or []:
        if not _valid_request(req):
            out["ignored"].append(req)
            continue
        if req["type"] == "pause":
            out["paused"] = True
            continue
        if applied >= max_cancels:
            out["deferred"].append(req)
            continue
        applied += 1
        uid = req["unit_id"]
        cancelled = False
        for rec in state["approvals"].values():
            if rec["unit_id"] != uid or rec["state"] not in OPEN_STATES:
                continue
            base = {"approval_id": rec["approval_id"], "unit_id": uid, "idem_key": rec["idem_key"]}
            if rec["state"] in CANCELLABLE:
                out["events"].append(dict(base, event="cancelled", **{"class": "ok"}))
                cancelled = True
            elif rec["state"] == "scheduled_remote":
                out["unschedule_cards"].append(rec["approval_id"])
                out["events"].append(dict(base, event="request_applied", step="unschedule_card"))
            elif rec["state"] in TOO_LATE:
                out["events"].append(dict(base, event="request_too_late"))
        if cancelled:
            out["events"].append({"event": "request_applied", "unit_id": uid})
    out["alarm_many_cancels"] = bool(out["deferred"])
    return out


def append_event(path, state, row, lock_path=None, timeout_s=10.0):
    """Checked ledger append: the row's transition is validated against the folded state first;
    an illegal one raises and nothing is written. Fold under ledger.lock right before calling."""
    ev, aid = row.get("event"), row.get("approval_id")
    if ev not in LEDGER_EVENTS:
        raise IllegalTransition("unknown ledger event %r" % (ev,))
    if ev not in INFO_EVENTS:
        rec = state["approvals"].get(aid)
        if rec is None:
            raise IllegalTransition("%s without a valid approval" % ev)
        if row.get("unit_id") not in (None, rec["unit_id"]) or row.get("idem_key") not in (None, rec["idem_key"]):
            raise IllegalTransition("row does not match its approval")
        _guard(state["approvals"], rec, ev)
    return append_chained(path, row, lock_path=lock_path, timeout_s=timeout_s)


# ------------------------------------------------------------------ public/ writer (zone P)

PUBLIC_FILES = ("status.json", "accounts.public.json", "units.json")
PUBLIC_STATUS_KEYS = frozenset([
    "v", "generated_at", "paused", "heartbeat_age_s", "next_due", "awaiting_approval", "in_cooldown", "approved",
    "attempting", "unconfirmed", "possible_match", "scheduled_remote", "held_remote", "needs_manual",
    "needs_remote_delete", "pending_cap", "quota_wait", "missed_7d", "stale", "blocked_accounts", "token_expiry",
    "quota", "chain_ok", "signatures_ok", "runtime_ok", "trust_ok", "guard_ok", "schema_pins",
    "publishes_without_valid_approval", "unledgered_posts", "excluded_commands_warn", "untrusted",
])
PUBLIC_ACCOUNT_KEYS = frozenset(["alias", "platform", "kinds", "enabled", "executor", "mode"])
PUBLIC_UNIT_KEYS = frozenset(["unit_id", "item_id", "approval_id", "state", "approvable_after", "account",
                              "platform", "scheduled_at", "binding_sha256", "item_payload_hash", "ref"])
_FORBIDDEN_KEY = re.compile(r"token|secret|nonce|assertion|signature|^sig$|password|cookie|credential|key_ref|"
                            r"private|pub_pem|binding|fingerprint|machine_id|state_dir|^target|connected_account|"
                            r"open_id|org_urn|channel_id|tailscale|realpath", re.I)
_ALLOWED_KEYS = frozenset(["signatures_ok", "token_expiry", "binding_sha256"])
_SAFE_STR = re.compile(r"[A-Za-z0-9_.:+\-]{0,128}")
_SECRETISH = re.compile(r"[0-9a-fA-F]{32,}|[A-Za-z0-9+/_=-]{40,}")
# keys whose values are public by construction: content hashes (not secrets) and post references
_HEX64 = re.compile(r"[0-9a-f]{64}")
_REF = re.compile(r"urn:li:[A-Za-z]+:[0-9]{1,30}|https://[A-Za-z0-9.-]{1,100}(/[A-Za-z0-9._~%/?=&:+-]{0,300})?|"
                  r"[A-Za-z0-9_.:-]{1,128}")
_PAYLOAD_HASH = re.compile(r"[0-9a-f]{32}|[0-9a-f]{64}")  # content_item payload_hash is sha256[:32]
_VALUE_RULES = {"binding_sha256": _HEX64, "item_payload_hash": _PAYLOAD_HASH, "ref": _REF}


def _scan_public(v, where, free, key=None):
    rule = _VALUE_RULES.get(key)
    if rule is not None and isinstance(v, str):
        if not rule.fullmatch(v):
            raise PublicLeak("bad %s value at %s" % (key, where))
        return
    if isinstance(v, dict):
        for k, x in v.items():
            if not isinstance(k, str) or (k not in _ALLOWED_KEYS and _FORBIDDEN_KEY.search(k)):
                raise PublicLeak("forbidden key %s.%s" % (where, k))
            _scan_public(x, where + "." + k, free or k == "untrusted", k)
    elif isinstance(v, list):
        for x in v:
            _scan_public(x, where + "[]", free)
    elif isinstance(v, str):
        if _SECRETISH.fullmatch(v):
            raise PublicLeak("secret-like value at %s" % where)
        if free:
            if len(v) > 200:
                raise PublicLeak("untrusted text too long at %s" % where)
        elif not _SAFE_STR.fullmatch(v):
            raise PublicLeak("free text outside 'untrusted' at %s" % where)
    elif v is None or isinstance(v, (bool, int, float)):
        return
    else:
        raise PublicLeak("unsupported value at %s" % where)


def validate_public(name, obj):
    if name == "status.json":
        if not isinstance(obj, dict):
            raise PublicLeak("status.json must be an object")
        extra = set(obj) - PUBLIC_STATUS_KEYS
        if extra:
            raise PublicLeak("unknown status keys %s" % sorted(extra))
    elif name in ("accounts.public.json", "units.json"):
        allowed = PUBLIC_ACCOUNT_KEYS if name == "accounts.public.json" else PUBLIC_UNIT_KEYS
        if not isinstance(obj, list) or not all(isinstance(x, dict) for x in obj):
            raise PublicLeak("%s must be a list of objects" % name)
        for x in obj:
            extra = set(x) - allowed
            if extra:
                raise PublicLeak("unknown keys %s in %s" % (sorted(extra), name))
    else:
        raise ValueError("not a public file: %r" % (name,))
    _scan_public(obj, name, False)


def write_public(public_dir, name, obj):
    """Validate, then write public/<name> atomically (tmp + os.replace, 0644)."""
    if name not in PUBLIC_FILES:
        raise ValueError("not a public file: %r" % (name,))
    validate_public(name, obj)
    os.makedirs(public_dir, 0o755, exist_ok=True)
    SafeRoot(public_dir).write_atomic(name, canonical_json(obj) + b"\n", mode=0o644)


def write_public_all(public_dir, status, accounts, units):
    """All three validated before any is written."""
    docs = (("status.json", status), ("accounts.public.json", accounts), ("units.json", units))
    for name, obj in docs:
        validate_public(name, obj)
    for name, obj in docs:
        write_public(public_dir, name, obj)


def public_units(state):
    out = []
    for uid in sorted(state["units"]):
        u = state["units"][uid]
        rec = (state.get("approvals") or {}).get(u.get("approval_id")) or {}
        row = {"unit_id": uid, "state": u["state"], "account": u["account"], "approval_id": u["approval_id"],
               "approvable_after": u.get("approvable_after"), "item_id": u.get("item_id"),
               "platform": u.get("platform"), "item_payload_hash": u.get("item_payload_hash"),
               "scheduled_at": rec.get("scheduled_at"), "binding_sha256": rec.get("binding_sha256"),
               "ref": rec.get("ref")}
        out.append({k: v for k, v in row.items() if v is not None})
    return out


def public_accounts(accounts):
    """accounts.json 'accounts' map -> public list (no target, key or token fields)."""
    out = []
    for alias in sorted(accounts or {}):
        a = accounts[alias] or {}
        row = {"alias": alias, "platform": a.get("platform"), "kinds": list(a.get("kinds") or []),
               "enabled": bool(a.get("enabled")), "executor": a.get("executor"),
               "mode": a.get("mode") or a.get("schedule_mode")}
        out.append({k: v for k, v in row.items() if v is not None})
    return out


def status_counts(state):
    """Per-state unit counts for status.json (the tick adds health and runtime fields)."""
    keys = ("awaiting_approval", "approved", "attempting", "unconfirmed", "possible_match", "scheduled_remote",
            "held_remote", "needs_manual", "needs_remote_delete", "pending_cap", "quota_wait", "stale")
    out = {k: 0 for k in keys}
    out["in_cooldown"] = 0
    for u in state["units"].values():
        if u["state"] == "cooldown":
            out["in_cooldown"] += 1
        elif u["state"] in out:
            out[u["state"]] += 1
    out["blocked_accounts"] = list(state.get("blocked_accounts", []))
    out["publishes_without_valid_approval"] = state.get("publishes_without_valid_approval", 0)
    return out
