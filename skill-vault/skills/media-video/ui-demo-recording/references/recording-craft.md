# Recording craft

Playwright (Node) snippets for a readable, natural-paced browser demo. Use them when the chosen browser workflow exposes Playwright. All helpers log on failure; none swallow errors.

## 1. Discover

You cannot script what you have not seen. For every page in the flow, dump the interactive elements before writing selectors.

```javascript
const fields = await page.evaluate(() => {
  const els = [];
  document.querySelectorAll('input, select, textarea, button, [contenteditable]').forEach(el => {
    if (el.offsetParent !== null) els.push({
      tag: el.tagName, type: el.type || '', name: el.name || '',
      placeholder: el.placeholder || '',
      text: el.textContent?.trim().substring(0, 40) || '',
      contentEditable: el.contentEditable === 'true',
      role: el.getAttribute('role') || '',
    });
  });
  return els;
});
console.log(JSON.stringify(fields, null, 2));
```

Check: field types (`select` vs custom dropdown vs combobox); select option values and text (placeholders often have `value="0"` or `""`, skip those); rich text support (mentions, tags); required fields (try an empty submit); fields that appear after others; exact button labels; table column headers for numeric inputs. Output a short field map per page and write selectors from it.

## 2. Rehearse without recording

```javascript
async function ensureVisible(page, locator, label) {
  const el = typeof locator === 'string' ? page.locator(locator).first() : locator;
  if (await el.isVisible().catch(() => false)) { console.log(`REHEARSAL OK: "${label}"`); return true; }
  console.error(`REHEARSAL FAIL: "${label}" not found`);
  const found = await page.evaluate(() =>
    Array.from(document.querySelectorAll('button, input, select, textarea, a'))
      .filter(e => e.offsetParent !== null)
      .map(e => `${e.tagName}[${e.type || ''}] "${e.textContent?.trim().substring(0, 30)}"`).join('\n  '));
  console.error('  Visible elements:\n  ' + found);
  return false;
}
```

Run all steps with a `--rehearse` flag; exit non-zero if any selector fails; fix and rerun until all pass. Only then record.

## 3. Record

Story order (default): entry, context (orient the viewer), main action, variation (settings, theme, locale), result.

Pacing: after sign-in 4 s, after navigation 3 s, after a click 2 s, between steps 1.5 to 2 s, after the final action 3 s, typing 25 to 40 ms per character. Do not edit pacing into a speed-up unless disclosed.

Cursor and subtitle overlays are destroyed on navigation: reinject after every `goto`.

```javascript
async function injectCursor(page) {
  await page.evaluate(() => {
    if (document.getElementById('demo-cursor')) return;
    const c = document.createElement('div');
    c.id = 'demo-cursor';
    c.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none"><path d="M5 3L19 12L12 13L9 20L5 3Z" fill="white" stroke="black" stroke-width="1.5" stroke-linejoin="round"/></svg>';
    c.style.cssText = 'position:fixed;z-index:999999;pointer-events:none;width:24px;height:24px;left:0;top:0;transition:left .1s,top .1s';
    document.body.appendChild(c);
    document.addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; });
  });
}

async function moveAndClick(page, locator, label, { postClickDelay = 800 } = {}) {
  const el = typeof locator === 'string' ? page.locator(locator).first() : locator;
  if (!(await el.isVisible().catch(() => false))) { console.error(`WARNING: "${label}" not visible`); return false; }
  await el.scrollIntoViewIfNeeded();
  const box = await el.boundingBox();
  if (box) { await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 10 }); await page.waitForTimeout(400); }
  await el.click();
  await page.waitForTimeout(postClickDelay);
  return true;
}

async function typeSlowly(page, locator, text, label, charDelay = 35) {
  const el = typeof locator === 'string' ? page.locator(locator).first() : locator;
  if (!(await moveAndClick(page, el, label))) return false;
  await el.fill('');
  await el.pressSequentially(text, { delay: charDelay });
  await page.waitForTimeout(500);
  return true;
}
```

Never teleport the cursor: move, pause, then click. Use smooth scrolling (`window.scrollTo({ top, behavior: 'smooth' })`, then wait about 1.5 s). On dashboards, pan the cursor over key elements (skip those below the fold).

Subtitle bar: a fixed bottom `div` (`rgba(0,0,0,.75)`, white 16 px text, `pointer-events:none`, id `demo-subtitle`), updated with `Step N - Action`, under 60 characters; clear it during long pauses. Reinject after each navigation, like the cursor.

Finish: `await context.close()`, then copy the video to a stable file name (the recorder's name is random). Popups produce separate videos; capture them explicitly.

## Narration budget

If narration is added afterwards, keep to roughly 2.5 words per second of scene: 3 s about 7 words, 5 s about 12, 8 s about 20. One idea per scene, lead with the verb, use concrete numbers. Offline TTS or the user's own voice is preferred; online TTS is optional and must be disclosed.

## Checklist

- Discovery and rehearsal passed; headless; viewport 1280x720 (or the project's size) equal to the video size.
- Overlays reinjected after every navigation; labels on every click helper; no silent catches.
- Flow matches the requested order; key pauses are readable by a human.
