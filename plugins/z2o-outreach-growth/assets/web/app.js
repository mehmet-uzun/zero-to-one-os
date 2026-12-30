/* z2o-outreach-growth approval pages (index, unit card, enroll). No external resources, no HTML strings: every
 * value is printed with textContent and every element is built with createElement. The server already
 * escapes control and bidi characters. Approval needs a passkey assertion (userVerification required)
 * over the challenge the server returns for the exact bindings shown in the final summary. */
(function () {
  'use strict';

  // ---------------------------------------------------------------- helpers

  function $(id) { return document.getElementById(id); }

  function el(tag, opts, text) {
    var e = document.createElement(tag);
    opts = opts || {};
    if (opts.cls) { e.className = opts.cls; }
    if (opts.attrs) {
      Object.keys(opts.attrs).forEach(function (k) { e.setAttribute(k, opts.attrs[k]); });
    }
    if (text !== undefined && text !== null) { e.textContent = String(text); }
    return e;
  }

  function add(parent, child) { parent.appendChild(child); return child; }

  function clear(node) { while (node.firstChild) { node.removeChild(node.firstChild); } }

  function say(id, text, cls) {
    var n = $(id);
    if (!n) { return; }
    n.textContent = text || '';
    n.className = cls || (id === 'result' ? 'result' : 'muted');
  }

  function b64uEncode(buf) {
    var bytes = new Uint8Array(buf), s = '';
    for (var i = 0; i < bytes.length; i++) { s += String.fromCharCode(bytes[i]); }
    return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }

  function b64uDecode(str) {
    var s = String(str).replace(/-/g, '+').replace(/_/g, '/');
    while (s.length % 4) { s += '='; }
    var bin = atob(s), out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) { out[i] = bin.charCodeAt(i); }
    return out;
  }

  function api(method, path, body) {
    var opts = { method: method, credentials: 'same-origin', cache: 'no-store', headers: {} };
    if (body !== undefined) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    return fetch(path, opts).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) { return { status: r.status, data: d }; });
    });
  }

  function reasonsText(reasons) {
    if (!reasons) { return ''; }
    if (Array.isArray(reasons)) { return reasons.join(', '); }
    return Object.keys(reasons).map(function (k) { return k + ': ' + [].concat(reasons[k]).join(', '); }).join('; ');
  }

  function timeText(t) {
    if (!t || !t.iso) { return '-'; }
    return t.local + ' | ' + t.utc;
  }

  function numbered(parent, lines) {
    var ol = add(parent, el('ol', { cls: 'text' }));
    (lines || []).forEach(function (x) { add(ol, el('li', {}, x.t)); });
    return ol;
  }

  function kv(parent, label, value, cls) {
    var p = add(parent, el('p', cls ? { cls: cls } : {}));
    add(p, el('strong', {}, label + ': '));
    add(p, el('span', {}, value === null || value === undefined || value === '' ? '-' : value));
    return p;
  }

  function section(parent, title) {
    add(parent, el('h2', {}, title));
    return add(parent, el('div', { cls: 'box' }));
  }

  function localInputValue(epoch) {
    var d = new Date(epoch * 1000);
    function two(n) { return (n < 10 ? '0' : '') + n; }
    return d.getFullYear() + '-' + two(d.getMonth() + 1) + '-' + two(d.getDate()) + 'T' + two(d.getHours()) +
      ':' + two(d.getMinutes());
  }

  function isoFromLocalInput(v) {
    var d = new Date(v);
    if (isNaN(d.getTime())) { return null; }
    return d.toISOString().slice(0, 19) + '+00:00';
  }

  function assertionJson(cred) {
    var r = cred.response;
    return {
      id: cred.id, rawId: b64uEncode(cred.rawId), type: cred.type,
      response: {
        clientDataJSON: b64uEncode(r.clientDataJSON), authenticatorData: b64uEncode(r.authenticatorData),
        signature: b64uEncode(r.signature), userHandle: r.userHandle ? b64uEncode(r.userHandle) : null
      }
    };
  }

  function getAssertion(challengeB64, rpId, credIds) {
    return navigator.credentials.get({
      publicKey: {
        challenge: b64uDecode(challengeB64), rpId: rpId, timeout: 120000,
        allowCredentials: credIds.map(function (id) { return { type: 'public-key', id: b64uDecode(id) }; }),
        userVerification: 'required'
      }
    });
  }

  // ---------------------------------------------------------------- index: pending list

  function pageIndex() {
    api('GET', '/api/pending').then(function (res) {
      var d = res.data, list = $('list');
      if (res.status !== 200) { say('status', 'Liste alınamadı (' + res.status + ').'); return; }
      var hb = d.heartbeat_age_s === null || d.heartbeat_age_s === undefined ? 'kalp atışı yok' :
        'son tick ' + Math.round(d.heartbeat_age_s) + ' sn önce';
      say('hb', hb + (d.paused ? ' | KUYRUK DURAKLATILDI' : ''));
      say('status', d.counts.awaiting_approval + ' onay bekliyor, ' + d.counts.in_cooldown + ' soğumada.');
      clear(list);
      d.units.forEach(function (u) {
        var li = add(list, el('li'));
        var a = add(li, el('a', { attrs: { href: '/u/' + encodeURIComponent(u.unit_id) } },
          u.account + ' | ' + u.platform + ' | ' + u.kind + (u.mode ? ' | ' + u.mode : '')));
        a.setAttribute('rel', 'noreferrer');
        var badge = add(li, el('span', { cls: 'badge ' + (u.state === 'cooldown' ? 'cooldown' : 'ok') },
          u.state === 'cooldown' ? 'soğuma' : 'onaylanabilir'));
        add(li, el('div', { cls: 'muted' }, 'Önerilen: ' + timeText(u.suggested_at)));
        if (u.state === 'cooldown') {
          var left = u.cooldown_left_s || 0;
          var tick = function () {
            badge.textContent = left > 0 ? 'soğuma ' + Math.floor(left / 60) + ':' +
              ('0' + (left % 60)).slice(-2) : 'yenileyin';
            left -= 1;
          };
          tick();
          setInterval(tick, 1000);
        }
      });
      if (!d.units.length) { add(list, el('li', { cls: 'muted' }, 'Bekleyen birim yok.')); }
    }).catch(function () { say('status', 'Sunucuya ulaşılamadı.'); });
  }

  // ---------------------------------------------------------------- unit card

  var U = { data: null, controls: {}, acks: {}, needed: [], siblings: {}, siblingSha: {}, seenEnd: false,
    challenge: null };

  function renderCard(d) {
    var card = $('card');
    clear(card);
    $('title').textContent = d.account + ' -> ' + (d.target || '?');
    if (d.blocked) {
      add(card, el('p', { cls: 'bad' }, 'Bu birim engelli (' + d.blocked + '). Onay verilemez.'));
    }
    var head = section(card, 'Hesap ve hedef');
    kv(head, 'Hesap', d.account);
    kv(head, 'Çözülmüş hedef', d.target);
    kv(head, 'Platform / tür / mod', d.platform + ' / ' + d.kind + ' / ' + (d.mode || '-'));
    kv(head, 'Executor', d.executor);
    kv(head, 'Durum', d.state);
    var tm = section(card, 'Zaman');
    kv(tm, 'Önerilen (hesap saat dilimi ' + d.timezone + ')', timeText(d.suggested_at));
    kv(tm, 'not_after', timeText(d.not_after));
    kv(tm, 'timeout_s', d.timeout_s);
    var tx = section(card, 'Metin (birebir, satır numaralı)');
    numbered(tx, d.text);
    kv(tx, 'Sayaç', d.counter.len + ' / ' + (d.counter.max || '-') + ' (' + d.counter.unit + ', alan ' +
      (d.counter.field || '-') + ')');
    var sf = section(card, 'Gönderilen alanlar (sent_fields)');
    Object.keys(d.sent_fields).forEach(function (k) { add(sf, el('p', {}, k)); numbered(sf, d.sent_fields[k]); });
    kv(sf, 'API alanları (fields_sent)', d.fields_sent.join(', '));
    if (d.media.length) {
      var md = section(card, 'Medya önizleme');
      d.media.forEach(function (m) {
        var tag = m.type === 'video' || /^video\//.test(m.mime) ? 'video' : 'img';
        var node = add(md, el(tag));
        if (tag === 'video') { node.controls = true; node.preload = 'metadata'; node.playsInline = true; }
        else { node.alt = m.alt || 'medya ' + m.index; }
        node.src = m.url;
        add(md, el('p', { cls: 'muted' }, m.format + ' ' + (m.w || '?') + 'x' + (m.h || '?') + ' ' +
          (m.bytes || '?') + ' bayt' + (m.duration_s ? ' ' + m.duration_s + ' sn' : '') + ' sha ' +
          String(m.sha256 || '').slice(0, 16)));
      });
    }
    var sp = section(card, 'Spec tablosu');
    var table = add(sp, el('table'));
    var hr = add(table, el('tr'));
    ['alan', 'sınır', 'birim'].forEach(function (h) { add(hr, el('th', {}, h)); });
    d.spec_table.forEach(function (r) {
      var tr = add(table, el('tr'));
      [r.field, r.max === null ? '-' : r.max, r.unit].forEach(function (v) { add(tr, el('td', {}, v)); });
    });
    var ck = section(card, 'Kontroller');
    kv(ck, 'Spec', d.checks.spec);
    kv(ck, 'Politika', d.checks.policy);
    kv(ck, 'İddia QA', d.checks.qa_claims + ' (' + d.checks.qa_note + ')');
    var ig = section(card, 'Ingest');
    kv(ig, 'Ingest zamanı', timeText(d.ingest.ingested_view));
    kv(ig, 'Oturum ipucu (güvenilmez, ajan beyanı)', d.ingest.session_hint, 'untrusted');
    kv(ig, 'content-pipeline G1 rapor sha', d.ingest.g1_report_sha256);
    if (d.handoff) {
      var ho = section(card, d.handoff.title);
      add(ho, el('p', {}, d.handoff.note));
      add(ho, el('p', {}, 'Kopyalanacak caption:'));
      numbered(ho, d.handoff.caption);
      var copy = add(ho, el('button', { attrs: { type: 'button' } }, 'Caption\'ı kopyala'));
      copy.addEventListener('click', function () {
        if (navigator.clipboard) { navigator.clipboard.writeText(d.handoff.caption_copy); }
      });
      kv(ho, 'Hashtag', d.handoff.hashtags.join(' '));
      d.handoff.decisions.forEach(function (x) { add(ho, el('p', {}, '- ' + x)); });
    }
    d.warnings.forEach(function (w) { add(card, el('p', { cls: 'warn' }, w.text)); });
    add(card, el('p', { cls: 'warn' }, d.external_warning));
    U.end = add(card, el('p', { cls: 'muted' }, 'Kartın sonu.'));
  }

  function mkSelect(values, def, labeler) {
    var s = el('select');
    add(s, el('option', { attrs: { value: '' } }, '-- seçin --'));
    values.forEach(function (v) {
      var o = add(s, el('option', { attrs: { value: JSON.stringify(v) } }, labeler ? labeler(v) : String(v)));
      if (def !== null && def !== undefined && v === def) { o.selected = true; }
    });
    return s;
  }

  function mkCheck(parent, label, required) {
    var l = add(parent, el('label'));
    var c = add(l, el('input', { attrs: { type: 'checkbox' } }));
    add(l, el('span', {}, label));
    if (required) { U.needed.push(c); }
    c.addEventListener('change', invalidate);
    return c;
  }

  function renderChoices(d) {
    var box = $('choices');
    clear(box);
    U.controls = {};
    U.acks = {};
    U.needed = [];
    if (!d.approvable) { return; }
    var tm = section(box, 'Yayın zamanı (telefonun saat dilimi)');
    var inp = add(tm, el('input', { attrs: { type: 'datetime-local' } }));
    inp.value = localInputValue(d.suggested_at.epoch);
    U.controls.time = inp;
    var utc = add(tm, el('p', { cls: 'muted' }));
    var showUtc = function () { utc.textContent = 'UTC: ' + (isoFromLocalInput(inp.value) || '?'); invalidate(); };
    inp.addEventListener('change', showUtc);
    showUtc();
    if (d.decisions_required.length) {
      var dc = section(box, 'Kararlar (açıklama ve gizlilik)');
      d.decisions_required.forEach(function (r) {
        var l = add(dc, el('label', {}, r.name + (r.note ? ' (' + r.note + ')' : '')));
        var s = add(l, mkSelect(r.values, r.default, function (v) {
          return v === true ? 'evet' : v === false ? 'hayır' : String(v);
        }));
        s.addEventListener('change', function () { syncBranded(); invalidate(); });
        U.controls['dec:' + r.name] = { el: s, rd: r };
      });
    }
    var tt = d.tiktok_direct;
    if (tt) {
      var tb = section(box, 'TikTok paylaşım seçenekleri');
      kv(tb, 'Gönderen hesap (creator_nickname)', tt.creator_nickname + (tt.creator_info_live ? '' :
        ' (canlı creator_info alınamadı)'));
      tt.interactions.forEach(function (i) {
        var c = mkCheck(tb, i.label + ' açık olsun' + (i.disabled_by_creator ? ' (hesapta kapalı)' : ''), false);
        c.disabled = !!i.disabled_by_creator;
        U.controls['allow:' + i.field] = c;
      });
      var com = mkCheck(tb, 'Ticari içerik (varsayılan kapalı)', false);
      U.controls.commercial = com;
      var sub = add(tb, el('div', { cls: 'hidden' }));
      tt.commercial.options.forEach(function (o) { U.controls['com:' + o.decision] = mkCheck(sub, o.label, false); });
      add(sub, el('p', { cls: 'muted' }, tt.commercial.note));
      com.addEventListener('change', function () { sub.className = com.checked ? '' : 'hidden'; syncBranded(); });
      U.controls.music = mkCheck(tb, tt.confirmations.music_usage, true);
      var bp = add(tb, el('div', { cls: 'hidden' }));
      U.controls.brandedPolicy = mkCheck(bp, tt.confirmations_when_branded.branded_content_policy, false);
      U.controls.brandedBox = bp;
      add(tb, el('p', { cls: 'muted' }, tt.processing_notice));
      var cl = add(tb, el('label', {}, 'Caption (düzenlenebilir; imza düzenlenmiş metne bağlanır)'));
      var ta = add(cl, el('textarea'));
      ta.value = tt.caption.value;
      var cnt = add(tb, el('p', { cls: 'muted' }));
      var count = function () { cnt.textContent = ta.value.length + ' / ' + (tt.caption.max || '-'); invalidate(); };
      ta.addEventListener('input', count);
      count();
      U.controls.caption = ta;
      ['brand_organic', 'brand_content'].forEach(function (k) {
        if (U.controls['com:' + k]) { U.controls['com:' + k].addEventListener('change', syncBranded); }
      });
    }
    d.warnings.forEach(function (w) {
      if (w.ack) { U.acks[w.ack] = mkCheck(box, 'Gördüm: ' + w.text, true); }
    });
  }

  function decisionValue(name) {
    var c = U.controls['dec:' + name];
    if (!c || c.el.value === '') { return undefined; }
    return JSON.parse(c.el.value);
  }

  function branded() {
    var c = U.controls['com:brand_content'];
    return !!(U.controls.commercial && U.controls.commercial.checked && c && c.checked);
  }

  function syncBranded() {
    var d = U.data;
    if (!d || !d.tiktok_direct) { return; }
    var isB = branded();
    U.controls.brandedBox.className = isB ? '' : 'hidden';
    var priv = U.controls['dec:privacy_level'];
    if (priv) {
      Array.prototype.forEach.call(priv.el.options, function (o) {
        if (o.value === JSON.stringify('SELF_ONLY')) { o.disabled = isB; if (isB && o.selected) { priv.el.value = ''; } }
      });
    }
    ['brand_content', 'brand_organic'].forEach(function (k) {
      var dc = U.controls['dec:' + k], cb = U.controls['com:' + k];
      if (dc && cb) { dc.el.value = JSON.stringify(!!(U.controls.commercial.checked && cb.checked)); }
    });
    invalidate();
  }

  function choiceBody() {
    var d = U.data, body = { ingest_sha256: d.ingest_sha256 };
    var iso = isoFromLocalInput(U.controls.time.value);
    if (iso && iso !== d.suggested_at.iso.slice(0, 19) + '+00:00') { body.scheduled_at = iso; }
    var tt = d.tiktok_direct;
    if (d.decisions_required.length || tt) {
      var options = JSON.parse(JSON.stringify(d.options || {}));
      var decisions = JSON.parse(JSON.stringify(d.decisions || {}));
      d.decisions_required.forEach(function (r) {
        var v = decisionValue(r.name);
        if (v === undefined) { delete decisions[r.name]; if (r.api_field) { delete options[r.api_field]; } return; }
        decisions[r.name] = v;
        if (r.api_field && d.fields_sent.some(function (f) { return f === r.api_field || f.split('.').pop() === r.api_field; })) {
          options[r.api_field] = v;
        }
      });
      if (tt) {
        tt.interactions.forEach(function (i) { options[i.field] = !U.controls['allow:' + i.field].checked; });
        body.confirmations = { music_usage: U.controls.music.checked };
        if (branded()) { body.confirmations.branded_content_policy = U.controls.brandedPolicy.checked; }
        if (U.controls.caption.value !== tt.caption.value) { body.edited_text = U.controls.caption.value; }
      }
      body.options = options;
      body.decisions = decisions;
    }
    Object.keys(U.acks).forEach(function (k) { body[k] = U.acks[k].checked; });
    return body;
  }

  function renderBatch(d) {
    var box = $('batch');
    clear(box);
    U.siblings = {};
    var addable = d.batch_siblings.filter(function (s) { return s.addable; });
    if (!d.approvable || !addable.length) { return; }
    var b = section(box, 'Toplu onay (aynı öğe, en fazla ' + d.batch_max + ' birim)');
    add(b, el('p', { cls: 'muted' }, 'Her birim ayrı incelenir: kartı sonuna kadar kaydırın, sonra işaretleyin.'));
    addable.forEach(function (s) {
      var c = mkCheck(b, s.account + ' | ' + s.platform + ' birimini de ekle', false);
      var holder = add(b, el('div'));
      c.addEventListener('change', function () {
        clear(holder);
        delete U.siblings[s.unit_id];
        delete U.siblingSha[s.unit_id];
        if (!c.checked) { invalidate(); return; }
        api('GET', '/api/u/' + encodeURIComponent(s.unit_id)).then(function (res) {
          var sd = res.data;
          if (res.status !== 200 || !sd.approvable || sd.decisions_required.length || sd.tiktok_direct) {
            add(holder, el('p', { cls: 'warn' }, 'Bu birim toplu onaya eklenemez; kendi kartından tekli onaylayın.'));
            c.checked = false;
            return;
          }
          var rv = add(holder, el('div', { cls: 'review' }));
          kv(rv, 'Hesap -> hedef', sd.account + ' -> ' + sd.target);
          kv(rv, 'Zaman', timeText(sd.suggested_at));
          numbered(rv, sd.text);
          sd.warnings.forEach(function (w) { add(rv, el('p', { cls: 'warn' }, w.text)); });
          add(rv, el('p', { cls: 'warn' }, sd.external_warning));
          var ok = mkCheck(holder, 'Bu birimi inceledim', true);
          ok.disabled = true;
          var check = function () { if (rv.scrollTop + rv.clientHeight >= rv.scrollHeight - 4) { ok.disabled = false; } };
          rv.addEventListener('scroll', check);
          setTimeout(check, 50);
          U.siblings[s.unit_id] = ok;
          U.siblingSha[s.unit_id] = sd.ingest_sha256;
          invalidate();
        });
      });
    });
  }

  function ready() {
    return U.seenEnd && U.needed.every(function (c) { return c.checked || !document.body.contains(c); });
  }

  function invalidate() {
    U.challenge = null;
    clear($('summary'));
    var fid = $('faceid');
    if (fid) { fid.parentNode.removeChild(fid); }
    if (U.prep) { U.prep.disabled = !ready(); }
  }

  function renderSummary(ch) {
    var box = $('summary');
    clear(box);
    var s = section(box, 'Son özet (imzalanacak olan budur)');
    Object.keys(ch.summary.counts).forEach(function (k) { add(s, el('p', {}, 'Sayım: ' + k + ': ' + ch.summary.counts[k])); });
    ch.summary.entries.forEach(function (e, i) {
      var b = add(s, el('div', { cls: 'box' }));
      kv(b, '[' + (i + 1) + '] hesap -> hedef', e.account + ' -> ' + e.target);
      (e.exec || []).forEach(function (r) { kv(b, r.label, r.value); });
      kv(b, 'binding', e.binding_sha16 + ' | kısa kod ' + e.short_code);
    });
  }

  function approveFlow(uid) {
    var actions = $('actions');
    U.prep = add(actions, el('button', { attrs: { type: 'button' } }, 'Son özeti hazırla'));
    U.prep.disabled = true;
    U.prep.addEventListener('click', function () {
      var body = choiceBody();
      var ids = Object.keys(U.siblings);
      if (ids.length) {
        var units = [Object.assign({ unit_id: uid, reviewed: true }, body)];
        ids.forEach(function (id) {
          units.push({ unit_id: id, reviewed: U.siblings[id].checked, ingest_sha256: U.siblingSha[id] });
        });
        body = { units: units };
      }
      say('result', '');
      api('POST', '/u/' + encodeURIComponent(uid) + '/challenge', body).then(function (res) {
        if (res.status !== 200) { say('result', 'Reddedildi: ' + reasonsText(res.data.reasons), 'bad'); return; }
        U.challenge = res.data;
        renderSummary(res.data);
        var btn = el('button', { cls: 'primary', attrs: { type: 'button', id: 'faceid' } }, 'Face ID ile onayla');
        actions.appendChild(btn);
        btn.addEventListener('click', function () {
          var ch = U.challenge;
          if (!ch) { return; }
          btn.disabled = true;
          getAssertion(ch.challenge, ch.rp_id, ch.allow_credentials).then(function (cred) {
            return api('POST', '/u/' + encodeURIComponent(uid) + '/approve', { assertion: assertionJson(cred) });
          }).then(function (r2) {
            if (r2.status === 200 && r2.data.ok) {
              say('result', 'Onay kaydedildi: ' + r2.data.approval_ids.join(', '), 'result');
              U.challenge = null;
            } else {
              say('result', 'Onay reddedildi: ' + reasonsText(r2.data.reasons), 'bad');
            }
          }).catch(function () { say('result', 'Passkey işlemi iptal edildi ya da başarısız.', 'bad'); btn.disabled = false; });
        });
      });
    });
    var watch = function () {
      if (U.end && U.end.getBoundingClientRect().top <= window.innerHeight) {
        U.seenEnd = true;
        if (U.prep && !U.challenge) { U.prep.disabled = !ready(); }
      }
    };
    window.addEventListener('scroll', watch, { passive: true });
    document.addEventListener('change', function () { if (U.prep && !U.challenge) { U.prep.disabled = !ready(); } });
    setTimeout(watch, 100);
  }

  function pageUnit() {
    var m = /^\/u\/([a-z0-9][a-z0-9-]{0,95})$/.exec(location.pathname);
    if (!m) { say('status', 'Geçersiz birim.'); return; }
    var uid = m[1];
    api('GET', '/api/u/' + encodeURIComponent(uid)).then(function (res) {
      if (res.status !== 200) { say('status', 'Birim bulunamadı (' + res.status + ').'); return; }
      var data = res.data;
      U.data = data;
      say('status', '');
      renderCard(data);
      renderChoices(data);
      renderBatch(data);
      if (data.approvable) {
        approveFlow(uid);
      } else if (data.state === 'cooldown') {
        say('result', 'Soğuma sürüyor: ' + Math.ceil(data.cooldown_left_s / 60) + ' dk sonra onaylanabilir.', 'muted');
      } else {
        say('result', 'Bu birim şu an onaylanamaz (durum ' + data.state + ').', 'muted');
      }
    }).catch(function () { say('status', 'Sunucuya ulaşılamadı.'); });
  }

  // ---------------------------------------------------------------- enroll

  function words6(spki, wordlist) {
    return crypto.subtle.digest('SHA-256', spki).then(function (h) {
      var bytes = new Uint8Array(h), out = [];
      for (var i = 0; i < 6; i++) {
        var v = 0;
        for (var k = 0; k < 11; k++) {
          var pos = i * 11 + k;
          v = (v << 1) | ((bytes[pos >> 3] >> (7 - (pos & 7))) & 1);
        }
        out.push(wordlist[v]);
      }
      return out;
    });
  }

  function loadWordlist() {
    return fetch('/wordlist.txt', { credentials: 'same-origin', cache: 'no-store' }).then(function (r) { return r.text(); })
      .then(function (t) {
        var w = t.split('\n').filter(function (x) { return x.length; });
        if (w.length !== 2048) { throw new Error('wordlist'); }
        return w;
      });
  }

  function waitTest(rawIdB64, rpId) {
    var tries = 0;
    var poll = function () {
      api('GET', '/api/enroll').then(function (res) {
        var w = res.data.window;
        if (w && w.state === 'test' && w.test_challenge) {
          var btn = add($('actions'), el('button', { cls: 'primary', attrs: { type: 'button' } }, 'Test onayını yap (Face ID)'));
          btn.addEventListener('click', function () {
            btn.disabled = true;
            getAssertion(w.test_challenge, rpId, [rawIdB64]).then(function (cred) {
              return api('POST', '/enroll/assertion', { assertion: assertionJson(cred) });
            }).then(function (r) {
              say('result', r.status === 200 ? 'Test onayı gönderildi. Sonucu terminalde görün.' :
                'Reddedildi: ' + reasonsText(r.data.reasons), r.status === 200 ? 'result' : 'bad');
            }).catch(function () { say('result', 'Passkey işlemi iptal edildi.', 'bad'); btn.disabled = false; });
          });
          return;
        }
        tries += 1;
        if (tries < 90) { setTimeout(poll, 2000); } else { say('result', 'Terminalden yanıt gelmedi; pencere kapandı.', 'bad'); }
      });
    };
    poll();
  }

  function pageEnroll() {
    Promise.all([api('GET', '/api/enroll'), loadWordlist()]).then(function (all) {
      var res = all[0], wordlist = all[1], w = res.data.window;
      if (res.status !== 200 || !w) {
        say('status', 'Açık kayıt penceresi yok. Terminal.app\'te passkey-enroll komutunu çalıştırıp bu sayfayı yenileyin.');
        return;
      }
      say('status', 'Kayıt penceresi açık (' + w.expires_at + ' UTC\'ye kadar).');
      var btn = add($('actions'), el('button', { cls: 'primary', attrs: { type: 'button' } }, 'Passkey oluştur'));
      btn.addEventListener('click', function () {
        btn.disabled = true;
        var user = new Uint8Array(16);
        crypto.getRandomValues(user);
        navigator.credentials.create({
          publicKey: {
            challenge: b64uDecode(w.challenge), rp: { id: w.rp_id, name: 'z2o-outreach-growth' },
            user: { id: user, name: 'z2o-outreach-growth', displayName: 'z2o-outreach-growth onay' },
            pubKeyCredParams: [{ type: 'public-key', alg: -7 }], timeout: 120000, attestation: 'none',
            authenticatorSelection: { residentKey: 'preferred', userVerification: 'required' }
          }
        }).then(function (cred) {
          var r = cred.response, spki = r.getPublicKey();
          var body = {
            credential: {
              id: cred.id, rawId: b64uEncode(cred.rawId), type: cred.type,
              response: {
                clientDataJSON: b64uEncode(r.clientDataJSON), attestationObject: b64uEncode(r.attestationObject),
                publicKey: b64uEncode(spki), publicKeyAlgorithm: r.getPublicKeyAlgorithm()
              }
            }
          };
          return api('POST', '/enroll/create', body).then(function (res2) {
            if (res2.status !== 200) { throw new Error(reasonsText(res2.data.reasons)); }
            return words6(spki, wordlist);
          }).then(function (words) {
            var box = $('words');
            clear(box);
            add(box, el('p', {}, 'Bu 6 kelimeyi terminale yazın:'));
            add(box, el('p', { cls: 'words' }, words.join(' ')));
            waitTest(b64uEncode(cred.rawId), w.rp_id);
          });
        }).catch(function (e) {
          say('result', 'Kayıt yapılamadı: ' + (e && e.message ? e.message : 'iptal'), 'bad');
        });
      });
    }).catch(function () { say('status', 'Sunucuya ulaşılamadı.'); });
  }

  document.addEventListener('DOMContentLoaded', function () {
    var page = document.body.getAttribute('data-page');
    if (page === 'index') { pageIndex(); }
    if (page === 'unit') { pageUnit(); }
    if (page === 'enroll') { pageEnroll(); }
  });
}());
