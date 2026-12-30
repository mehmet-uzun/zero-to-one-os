#!/usr/bin/env python3
"""Deterministic helpers for the site-health and site-audit-fix workflows (read-only).

Subcommands (each prints one JSON line {"veri": ..., "ozet": "<fnv1a>"} except verify; the workflow checks the
digest, so an agent that copies the line cannot change it unnoticed):

  history --dir SNAP_DIR --today YYYY-MM-DD [--date-format F] URL [URL ...]
      Last valid measurement per check and the blind-spot series per site, from the snapshot files of earlier days.
      Snapshot names: YYYY-MM-DD.json and six-digit names (DDMMYY or YYMMDD; the form comes from --date-format, then
      from the names in the directory), both read. A name whose date cannot be read is listed in okunamayan.
  verify FILE
      Prints "butunluk ok" when the snapshot's butunluk field matches its content, else "butunluk BOZUK" (exit 1).
  context --kind health|audit [--sites-json JSON] [--out-dir D] [--date S] [--repo R] [--url U] [--key K] [--mode M]
          [--package P]
      Profile values, isolation decisions and target paths the workflow needs (it cannot read files itself). snap_path
      names today's snapshot: today's existing file, else the six-digit form of the folder, else the profile date form
      when it is six-digit, else YYYY-MM-DD.

The snapshot format (field names, check names, protocol tokens such as yok, bos, kullanici:, form:var) is a data
contract shared with earlier snapshots and is never translated. Dates are parsed by profile.py (one date reader).
Standard library only, Python 3.9, no network, writes nothing.
"""
import argparse, datetime, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN_ROOT = os.path.dirname(HERE)
ILK = ('https-yonlendirme', 'tls-bitis', 'wp-author-enum', 'form-saglik')
SON = ('header-hsts', 'header-csp', 'header-xcto', 'header-referrer', 'header-frame', 'header-permissions', 'onbellek', 'script-hostlari')
ISO_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})\.json$")
SIX_NAME = re.compile(r"^(\d{6})\.json$")
DATED_DIR = re.compile(r"^(\d{4}-\d{2}-\d{2}|\d{6})(?:-(\d+))?$")


def profile_module():
    spec = importlib.util.spec_from_file_location("am_profile", os.path.join(HERE, "profile.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def kan(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def fnv(c):
    h = 2166136261
    for b in c.encode('utf-8', 'surrogatepass'):
        h = ((h ^ b) * 16777619) & 0xffffffff
    return format(h, '08x')


def emit(veri):
    print(json.dumps({'veri': veri, 'ozet': fnv(kan(veri))}, separators=(',', ':')))


def url_key(u):
    return str(u or '').strip().lower().rstrip('/')


# ---- history -----------------------------------------------------------------------------------------------
def _iki(x):
    return isinstance(x, int) and not isinstance(x, bool) and 200 <= x < 300


def _gecerli(kn, o, sk):
    if kn in ILK or kn == 'http-durum':
        return True
    return _iki(sk) and (kn not in SON or _iki(o.get('olcum_kodu')))


def snapshot_files(directory, today, date_format=None, prof=None):
    """([(date, name)] newest first, strictly before today; [unreadable names]; error text)."""
    prof = prof or profile_module()
    try:
        names = sorted(os.listdir(directory))
    except FileNotFoundError:
        return [], [], ''
    except Exception as e:
        return [], [], 'dizin okunamadi: ' + str(e)[:120]
    six = [n for n in names if SIX_NAME.match(n)]
    hint = date_format if date_format in ('DDMMYY', 'YYMMDD') else (prof.detect_date_format(six, today) if six else None)
    found, bad = [], []
    for n in names:
        m = ISO_NAME.match(n) or SIX_NAME.match(n)
        if not m:
            continue
        try:
            d = prof.parse_date(m.group(1), hint)
        except ValueError:
            bad.append(n)
            continue
        if d < today:
            try:
                mt = os.stat(os.path.join(directory, n)).st_mtime
            except OSError:
                mt = 0
            found.append((d, mt, n))
    found.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    return [(d, n) for d, _, n in found], bad, ''


def history(directory, today, urls, date_format=None, prof=None):
    U = [url_key(u) for u in urls]
    F, bad, hata = snapshot_files(directory, today, date_format, prof)
    S = {u: {'son_gecerli': {}, 'kor_seri': 0, 'kor_alarm': False} for u in U}
    acik = set(U)
    okunan, okunamayan = [], list(bad)
    for d, f in F:
        try:
            with open(os.path.join(directory, f), encoding='utf-8') as fh:
                veri = json.load(fh)
            bt = veri.pop('butunluk', None)
            if bt is not None and fnv(kan(veri)) != bt:
                raise ValueError('butunluk tutmuyor')
            v = veri.get('bicim', 1)
            v = v if isinstance(v, int) else 1
            ks = veri.get('kor_seri') if v == 2 and isinstance(veri.get('kor_seri'), dict) else {}
            sm = {}
            for s in veri['olcumler']:
                O = [o for o in (s.get('olcumler') or []) if isinstance(o, dict)]
                u0 = url_key(s.get('url'))
                n0 = ks.get(u0)
                k = s.get('kor')
                if not isinstance(k, bool):
                    k = n0 >= 1 if isinstance(n0, int) else (len(O) > 0 and all(o.get('durum') == 'olculemedi' for o in O))
                sm.setdefault(u0, (k, s.get('kor_alarm') is True or (isinstance(n0, int) and n0 >= 2), O, s.get('son_kod')))
        except Exception:
            okunamayan.append(f)
            continue
        okunan.append(f)
        for u in U:
            x = S[u]
            s = sm.get(u)
            if u in acik:
                if s is not None and s[0]:
                    x['kor_seri'] += 1
                    x['kor_alarm'] = x['kor_alarm'] or s[1]
                else:
                    acik.discard(u)
            if s is not None and v >= 2:
                for o in s[2]:
                    kn, h = o.get('kontrol'), o.get('ham')
                    if isinstance(kn, str) and kn not in x['son_gecerli'] and isinstance(h, str) and h != '' \
                            and o.get('durum') in ('ok', 'uyari', 'hata') and _gecerli(kn, o, s[3]):
                        x['son_gecerli'][kn] = {'ham': h, 'tarih': d.isoformat()}
    return {'bugun': today.isoformat(), 'dosya_sayisi': len(F) + len(bad), 'okunan': len(okunan),
            'en_yeni': okunan[0] if okunan else '', 'okunamayan': okunamayan, 'hata': hata, 'siteler': S}


def verify(path):
    try:
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        b = d.pop('butunluk', '')
        return fnv(kan(d)) == b
    except Exception:
        return False


# ---- context -----------------------------------------------------------------------------------------------
TYPES = {'wp': 'wp', 'static': 'static', 'statik': 'static', 'other': 'other', 'diger': 'other', 'diğer': 'other'}


def norm_site(s):
    """Universal site entry from a profile sites[] item or an args.sites item (legacy keys ad, tur, form_sayfasi)."""
    if isinstance(s, str):
        s = {'url': s}
    if not isinstance(s, dict):
        return None
    url = str(s.get('url') or '').strip()
    if not url:
        return None
    if not re.match(r'^https?://', url, re.I):
        url = 'https://' + url
    t = s.get('type', s.get('tur'))
    name = str(s.get('name') or s.get('ad') or re.sub(r'^https?://', '', url, flags=re.I).rstrip('/'))
    opt = lambda *ks: next((str(s[k]) for k in ks if s.get(k)), None)
    return {'name': name, 'url': url, 'type': TYPES.get(str(t).strip().lower()) if t else None,
            'form_page': opt('form_page', 'form_sayfasi'), 'form_health_url': opt('form_health_url', 'form_saglik_url'),
            'repo': opt('repo'), 'key': opt('key', 'anahtar')}


def isolated_site(pm, st, s):
    try:
        hit = pm.url_isolated(s['url'], st) or pm.url_isolated(s['name'], st) or \
            pm.name_hit(s['name'] + ' ' + s['url'], st.get('name_hashes') or [])
        return bool(hit or (s.get('repo') and pm.is_isolated(s['repo'], st)))
    except Exception:
        return True


def next_free(path):
    if not os.path.exists(path):
        return path
    n = 2
    while os.path.exists('%s-%d' % (path, n)):
        n += 1
    return '%s-%d' % (path, n)


def dated_dir_name(pm, parent, today, hint=None):
    """Name for a new dated directory, the user's existing form first: the form of the dated directories in parent; when
    parent has dated names but their form is ambiguous, the locale form (hint); when parent has none, the form of the
    dated names one level up; ISO when nothing decides."""
    try:
        names = [DATED_DIR.match(n).group(1) for n in os.listdir(parent) if DATED_DIR.match(n)]
    except OSError:
        names = []
    if names:
        fmt = pm.detect_date_format(names, today)
        if fmt is None and any(len(n) == 6 for n in names):
            fmt = hint
    else:
        try:
            up = os.listdir(os.path.dirname(parent.rstrip(os.sep)))
        except OSError:
            up = []
        fmt = pm.detect_date_format(up, today) if up else None
    return pm.format_date(today, fmt if fmt in ('DDMMYY', 'YYMMDD') else None)


def snapshot_name(pm, snap_dir, today, locale_fmt):
    """Name of today's snapshot file. A file for today already in the folder (either form) is reused, so a second run
    on the same day never leaves a twin; else the six-digit form the folder's snapshots already use; else the profile
    date form when it is six-digit (DDMMYY, YYMMDD); else YYYY-MM-DD. history reads every form, so the older ISO names
    stay part of the history."""
    try:
        names = os.listdir(snap_dir)
    except OSError:
        names = []
    six = [SIX_NAME.match(n).group(1) for n in names if SIX_NAME.match(n)]
    fmt = pm.detect_date_format(six, today) if six else None
    if fmt is None:  # no six-digit names, or ambiguous ones: the profile form decides
        fmt = locale_fmt if locale_fmt in ('DDMMYY', 'YYMMDD') else None
    for f in (None, 'DDMMYY', 'YYMMDD'):
        n = pm.format_date(today, f) + '.json'
        if n in names:
            try:
                if pm.parse_date(n[:-5], fmt or locale_fmt) == today:
                    return n
            except ValueError:
                pass
    return pm.format_date(today, fmt) + '.json'


def latest_package(pm, root, hint):
    """Newest <root>/<date>[-N]/approval.md by parsed date, then N, then mtime; None when none."""
    best = None
    try:
        names = os.listdir(root)
    except OSError:
        return None
    six = [DATED_DIR.match(n).group(1) for n in names if DATED_DIR.match(n) and len(DATED_DIR.match(n).group(1)) == 6]
    h = hint if hint in ('DDMMYY', 'YYMMDD') else (pm.detect_date_format(six) if six else None)
    for n in names:
        m = DATED_DIR.match(n)
        p = os.path.join(root, n, 'approval.md')
        if not m or not os.path.isfile(p):
            continue
        try:
            d = pm.parse_date(m.group(1), h)
        except ValueError:
            continue
        k = (d, int(m.group(2) or 1), os.stat(p).st_mtime)
        if best is None or k > best[0]:
            best = (k, p)
    return best[1] if best else None


def context(a):
    pm = profile_module()
    prof = pm.load()
    meta = prof['_meta']
    lo = prof['locale']
    st = pm.isolation_state()
    out = {'plugin_root': PLUGIN_ROOT, 'script': os.path.abspath(__file__), 'library_root': os.path.join(PLUGIN_ROOT, 'library'),
           'profile': {'path': meta['path'], 'exists': meta['exists'], 'valid': bool(meta['valid']), 'errors': len(meta['errors'])},
           'locale': {'lang': lo['lang'], 'date_format': lo['date_format'], 'no_em_dash': bool(lo['no_em_dash'])},
           'isolation': {'configured': bool(st['configured']), 'error': st['error'] or ''},
           'notices': {'external_data': prof['approval_gates']['notices'].get('external_data') or ''},
           'approver': prof['approval_gates'].get('approver') or '', 'pending_marker': prof['approval_gates']['pending_marker'],
           'g2': prof['approval_gates']['G2_deploy'], 'missing': []}
    today = datetime.date.today()
    if a.date:
        try:
            d = pm.parse_date(a.date, lo['date_format'])
            today = d.date() if isinstance(d, datetime.datetime) else d
        except ValueError:
            out['missing'].append('date')
    out['today'] = today.isoformat()
    out['today_display'] = pm.format_date(today, lo['date_format'])
    reports = a.out_dir or prof['paths']['reports_dir']
    if a.kind == 'health':
        given = None
        if a.sites_json:
            try:
                given = json.loads(a.sites_json)
            except ValueError:
                out['missing'].append('sites')
        raw = given if isinstance(given, list) else (prof.get('sites') or [])
        out['source'] = 'args' if isinstance(given, list) else ('profile' if raw else 'none')
        sites, skipped = [], []
        for s in raw:
            n = norm_site(s)
            if n is None:
                continue
            if isolated_site(pm, st, n):
                skipped.append(n['name'])
            else:
                sites.append({k: n[k] for k in ('name', 'url', 'type', 'form_page', 'form_health_url')})
        out['sites'], out['skipped'] = sites, skipped
        if not sites and 'sites' not in out['missing']:
            out['missing'].append('sites')
        if not reports:
            out['missing'].append('paths.reports_dir')
            out.update(snap_dir='', snap_path='', report_path='', reports_dir='')
        else:
            out['reports_dir'] = reports
            out['snap_dir'] = os.path.join(reports, 'site-health')
            out['snap_path'] = os.path.join(out['snap_dir'], snapshot_name(pm, out['snap_dir'], today, lo['date_format']))
            out['report_path'] = os.path.join(reports, pm.dated_filename(reports, today, suffix='-site-health.md'))
        out['alerts_file'] = prof['queues']['alerts_file'] or ''
        return out
    # audit
    so = prof['reviewers'].get('second_opinion')
    out['second_opinion'] = so if isinstance(so, dict) else None
    out['firecrawl_url'] = prof['search'].get('firecrawl_url') or ''
    out['firecrawl_local'] = pm.selfhost_service(prof, out['firecrawl_url'])
    out['backups_root'] = prof['paths'].get('backups_root') or ''
    out['reports_dir'] = prof['paths'].get('reports_dir') or ''
    repo, url = a.repo or '', a.url or ''
    out['repo_isolated'] = bool(repo) and bool(pm.is_isolated(repo, st))
    out['url_isolated'] = bool(url) and bool(pm.url_isolated(url, st) or pm.name_hit(url, st.get('name_hashes') or []))
    out['isolated'] = out['repo_isolated'] or out['url_isolated'] or bool(st['error'])
    site = None
    for s in prof.get('sites') or []:
        n = norm_site(s)
        if n and ((repo and n.get('repo') and os.path.realpath(os.path.expanduser(n['repo'])) == os.path.realpath(repo))
                  or (url and url_key(n['url']) == url_key(url))):
            site = n
            break
    out['site'] = site
    key = a.key or (site or {}).get('key') or os.path.basename(repo.rstrip('/')) or 'site'
    out['key'] = key
    mode = a.mode or 'full'
    if mode == 'verify':
        out['package'] = a.package or (latest_package(pm, os.path.join(out['backups_root'], key), lo['date_format'])
                                       if out['backups_root'] else None) or ''
        if not out['package']:
            out['missing'].append('package')
        return out
    if mode == 'full' and not out['backups_root']:
        out['missing'].append('paths.backups_root')
        out['package_dir'] = ''
        return out
    if a.out_dir:
        base = a.out_dir
    elif out['backups_root']:
        parent = os.path.join(out['backups_root'], key)
        base = os.path.join(parent, dated_dir_name(pm, parent, today, lo['date_format']))
    elif out['reports_dir']:
        parent = os.path.join(out['reports_dir'], 'site-audit', key)
        base = os.path.join(parent, dated_dir_name(pm, parent, today, lo['date_format']))
    else:
        out['missing'].append('paths.backups_root')
        out['package_dir'] = ''
        return out
    if repo and pm.under_any(base, [repo]):  # a package inside the work tree would dirty it and stop the fix step
        out['missing'].append('out_dir outside the repository')
        out['package_dir'] = ''
        return out
    out['package_dir'] = next_free(base)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog='site_health_history.py')
    sub = ap.add_subparsers(dest='cmd', required=True)
    h = sub.add_parser('history')
    h.add_argument('--dir', required=True)
    h.add_argument('--today', required=True)
    h.add_argument('--date-format')
    h.add_argument('urls', nargs='*')
    v = sub.add_parser('verify')
    v.add_argument('file')
    c = sub.add_parser('context')
    c.add_argument('--kind', choices=['health', 'audit'], required=True)
    for k in ('--sites-json', '--out-dir', '--date', '--repo', '--url', '--key', '--package'):
        c.add_argument(k)
    c.add_argument('--mode', choices=['full', 'audit', 'verify'])
    a = ap.parse_args(argv)
    if a.cmd == 'verify':
        ok = verify(a.file)
        print('butunluk ok' if ok else 'butunluk BOZUK')
        return 0 if ok else 1
    if a.cmd == 'history':
        try:
            today = datetime.date.fromisoformat(a.today)
        except ValueError:
            print('history: --today must be YYYY-MM-DD', file=sys.stderr)
            return 2
        df = a.date_format
        pm = profile_module()
        if not df:
            try:
                df = pm.load()['locale']['date_format']
            except Exception:
                df = None
        emit(history(a.dir, today, a.urls, df, pm))
        return 0
    try:
        emit(context(a))
    except Exception as e:
        emit({'error': 'context failed: %s' % type(e).__name__, 'missing': ['context']})
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
