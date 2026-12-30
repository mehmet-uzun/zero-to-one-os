() => {
  // a11y.js: in-browser fallback probe for when the vendored axe-core cannot run (blocked
  // evaluation, old browser, partial page). It covers a handful of rules only: image-alt, label,
  // button-name, color-contrast (with translucent layers composited), heading-order,
  // html-has-lang and document-title. Output follows the axe result shape so scripts/axe_run.py
  // prints and saves both the same way. It reads the DOM and computed styles; it never loads,
  // sends or stores anything.
  // Called where no document exists (node tests), it returns its pure helpers instead.
  const VERSION = '1';
  const NAMED = {black: [0, 0, 0, 1], white: [255, 255, 255, 1], transparent: [0, 0, 0, 0]};

  const parseColor = s => {
    if (s === null || s === undefined) return null;
    s = String(s).trim().toLowerCase();
    if (Object.prototype.hasOwnProperty.call(NAMED, s)) return NAMED[s].slice();
    let m = s.match(/^#([0-9a-f]{3,8})$/);
    if (m) {
      let h = m[1];
      if (h.length === 3 || h.length === 4) h = h.split('').map(c => c + c).join('');
      if (h.length !== 6 && h.length !== 8) return null;
      const rgb = [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16));
      return rgb.concat(h.length === 8 ? parseInt(h.slice(6, 8), 16) / 255 : 1);
    }
    m = s.match(/^rgba?\(\s*([^)]*)\)$/);
    if (!m) return null;
    const parts = m[1].split(/[\s,/]+/).filter(Boolean);
    if (parts.length < 3 || parts.length > 4) return null;
    const num = (p, scale) => (p.endsWith('%') ? parseFloat(p) * scale / 100 : parseFloat(p));
    const out = parts.slice(0, 3).map(p => num(p, 255));
    out.push(parts.length === 4 ? (parts[3].endsWith('%') ? parseFloat(parts[3]) / 100 : parseFloat(parts[3])) : 1);
    return out.some(v => Number.isNaN(v)) ? null : out;
  };

  const over = (top, bottom) => [0, 1, 2].map(i => top[i] * top[3] + bottom[i] * (1 - top[3])).concat(1);

  // layers: background colours from the element outwards (top first); white canvas underneath
  const flatten = layers => {
    const cs = layers.map(parseColor);
    if (cs.some(c => c === null)) return null;
    let acc = [255, 255, 255, 1];
    for (let i = cs.length - 1; i >= 0; i--) acc = over(cs[i], acc);
    return acc;
  };

  const lum = c => {
    const [r, g, b] = c.slice(0, 3).map(v => {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };

  const ratio = (fg, bg) => {
    const b = flatten(Array.isArray(bg) ? bg : [bg]);
    let f = parseColor(fg);
    if (!b || !f) return null;
    if (f[3] < 1) f = over(f, b);
    const [x, y] = [lum(f), lum(b)].sort((p, q) => q - p);
    return Math.round(((x + 0.05) / (y + 0.05)) * 100) / 100;
  };

  const threshold = (size, weight) => (size >= 24 || (weight >= 700 && size >= 18.66) ? 3 : 4.5);

  const judge = rec => {
    const violations = [];
    const incomplete = [];
    const add = (list, id, impact, help, tags, nodes) => {
      if (nodes.length) list.push({id, impact, help, tags, nodes});
    };
    const node = (r, summary) => ({target: [r.target], html: r.html || '', failureSummary: summary});
    add(violations, 'html-has-lang', 'serious', '<html> element must have a lang attribute', ['wcag2a', 'wcag311'],
      (rec.lang || '').trim() ? [] : [{target: ['html'], html: '<html>', failureSummary: 'lang is missing or empty'}]);
    add(violations, 'document-title', 'serious', 'Documents must have a non-empty <title> element', ['wcag2a', 'wcag242'],
      (rec.title || '').trim() ? [] : [{target: ['title'], html: '<title>', failureSummary: 'title is missing or empty'}]);
    add(violations, 'image-alt', 'critical', 'Images must have alternative text', ['wcag2a', 'wcag111'],
      (rec.images || []).filter(r => r.alt === null && r.role !== 'presentation' && r.role !== 'none')
        .map(r => node(r, 'no alt attribute; describe the image or use alt="" if decorative')));
    add(violations, 'label', 'critical', 'Form elements must have labels', ['wcag2a', 'wcag412'],
      (rec.fields || []).filter(r => !r.labelled).map(r => node(r, 'no label, aria-label, aria-labelledby, title or placeholder')));
    add(violations, 'button-name', 'critical', 'Buttons must have discernible text', ['wcag2a', 'wcag412'],
      (rec.buttons || []).filter(r => !(r.name || '').trim()).map(r => node(r, 'accessible name is empty')));
    const lowContrast = [];
    const unknown = [];
    (rec.texts || []).forEach(r => {
      const c = ratio(r.color, r.bg);
      const need = threshold(r.fontSize, r.fontWeight);
      if (c === null) unknown.push(node(r, 'colour not parsed (' + r.color + ' on ' + (r.bg || []).join(' > ') + '); measure from pixels'));
      else if (c < need) lowContrast.push(node(r, 'contrast ' + c + ':1, needs ' + need + ':1 (' + r.color + ' on ' + (r.bg || []).join(' > ') + ')'));
    });
    add(violations, 'color-contrast', 'serious', 'Elements must meet minimum color contrast ratio thresholds', ['wcag2aa', 'wcag143'], lowContrast);
    add(incomplete, 'color-contrast', 'serious', 'Contrast could not be computed', ['wcag2aa', 'wcag143'], unknown);
    const skips = [];
    let prev = 0;
    (rec.headings || []).forEach(r => {
      if (prev && r.level > prev + 1) skips.push(node(r, 'h' + prev + ' -> h' + r.level));
      prev = r.level;
    });
    add(violations, 'heading-order', 'moderate', 'Heading levels should only increase by one', ['best-practice'], skips);
    return {testEngine: {name: 'a11y.js', version: VERSION}, url: rec.url || '', violations, incomplete};
  };

  const collect = doc => {
    const win = doc.defaultView;
    const esc = s => (win.CSS && win.CSS.escape ? win.CSS.escape(s) : s);
    const sel = el => {
      let s = el.tagName.toLowerCase();
      if (el.id) return s + '#' + esc(el.id);
      const cls = (el.getAttribute('class') || '').trim().split(/\s+/).filter(Boolean).slice(0, 2);
      if (cls.length) s += '.' + cls.map(esc).join('.');
      const p = el.parentElement;
      if (p) {
        const same = Array.from(p.children).filter(c => c.tagName === el.tagName);
        if (same.length > 1) s += ':nth-of-type(' + (same.indexOf(el) + 1) + ')';
      }
      return s;
    };
    const html = el => el.outerHTML.slice(0, 120);
    const shown = el => (el.checkVisibility ? el.checkVisibility({visibilityProperty: true}) : el.getClientRects().length > 0);
    const hidden = el => !!el.closest('[aria-hidden="true"],[hidden]') || !shown(el);
    const byIds = ids => (ids || '').split(/\s+/).filter(Boolean).map(id => doc.getElementById(id)).filter(Boolean)
      .map(n => n.textContent).join(' ').trim();
    const textOf = n => {
      if (n.nodeType === 3) return n.textContent;
      if (n.nodeType !== 1 || n.getAttribute('aria-hidden') === 'true' || n.hidden) return '';
      const tag = n.tagName.toLowerCase();
      if (tag === 'img') return n.getAttribute('alt') || '';
      if (tag === 'svg') {
        const t = n.querySelector('title');
        return t ? t.textContent : '';
      }
      return Array.from(n.childNodes).map(textOf).join(' ');
    };
    const nameOf = el => {
      const named = byIds(el.getAttribute('aria-labelledby')) || (el.getAttribute('aria-label') || '').trim();
      if (named) return named;
      if (el.tagName === 'INPUT') {
        const type = (el.getAttribute('type') || '').toLowerCase();
        if (el.value) return el.value;
        if (type === 'submit') return 'Submit';
        if (type === 'reset') return 'Reset';
        if (type === 'image') return el.getAttribute('alt') || '';
      }
      return textOf(el).replace(/\s+/g, ' ').trim() || (el.getAttribute('title') || '').trim();
    };
    const fieldLabelled = el => {
      if (byIds(el.getAttribute('aria-labelledby')) || (el.getAttribute('aria-label') || '').trim()) return true;
      if (el.id) {
        const lab = doc.querySelector('label[for="' + esc(el.id) + '"]');
        if (lab && lab.textContent.trim()) return true;
      }
      const wrap = el.closest('label');
      if (wrap && wrap.textContent.trim()) return true;
      return !!((el.getAttribute('title') || '').trim() || (el.getAttribute('placeholder') || '').trim());
    };
    const bgLayers = el => {
      const layers = [];
      for (let e = el; e; e = e.parentElement) {
        const s = win.getComputedStyle(e);
        if (s.backgroundImage && s.backgroundImage !== 'none') return null;
        const c = s.backgroundColor;
        if (!c || c === 'transparent' || c === 'rgba(0, 0, 0, 0)') continue;
        layers.push(c);
        const parsed = parseColor(c);
        if (!parsed || parsed[3] >= 1) break;
      }
      return layers;
    };
    const rec = {url: doc.location ? doc.location.href : '', lang: doc.documentElement.getAttribute('lang') || '',
      title: doc.title || '', images: [], fields: [], buttons: [], texts: [], headings: []};
    doc.querySelectorAll('img').forEach(el => {
      if (!hidden(el)) rec.images.push({target: sel(el), html: html(el), alt: el.getAttribute('alt'), role: el.getAttribute('role') || ''});
    });
    doc.querySelectorAll('input, select, textarea').forEach(el => {
      const type = (el.getAttribute('type') || '').toLowerCase();
      if (['hidden', 'submit', 'reset', 'button', 'image'].indexOf(type) >= 0 || hidden(el)) return;
      rec.fields.push({target: sel(el), html: html(el), labelled: fieldLabelled(el)});
    });
    doc.querySelectorAll('button, [role="button"], input[type="button"], input[type="submit"], input[type="reset"], input[type="image"]').forEach(el => {
      if (!hidden(el)) rec.buttons.push({target: sel(el), html: html(el), name: nameOf(el)});
    });
    const seen = new Set();
    const walker = doc.createTreeWalker(doc.body, 4);
    for (let n = walker.nextNode(); n && rec.texts.length < 400; n = walker.nextNode()) {
      const el = n.parentElement;
      if (!el || !n.textContent.trim() || seen.has(el) || hidden(el)) continue;
      if (el.closest('[disabled],[aria-disabled="true"],script,style,noscript,template')) continue;
      seen.add(el);
      const s = win.getComputedStyle(el);
      const layers = bgLayers(el);
      rec.texts.push({target: sel(el), html: html(el), text: n.textContent.trim().slice(0, 40), color: s.color,
        bg: layers === null ? ['background-image'] : (layers.length ? layers : ['rgb(255, 255, 255)']), fontSize: parseFloat(s.fontSize), fontWeight: parseInt(s.fontWeight, 10) || 400});
    }
    doc.querySelectorAll('h1, h2, h3, h4, h5, h6, [role="heading"]').forEach(el => {
      if (hidden(el)) return;
      const level = el.getAttribute('role') === 'heading' ? parseInt(el.getAttribute('aria-level') || '2', 10) : parseInt(el.tagName.slice(1), 10);
      rec.headings.push({target: sel(el), html: html(el), level});
    });
    return rec;
  };

  const helpers = {parseColor, flatten, ratio, threshold, judge, collect};
  if (typeof document === 'undefined') return helpers;
  return judge(collect(document));
}
