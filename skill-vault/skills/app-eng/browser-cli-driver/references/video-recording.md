# Video recording

Record a browser session as WebM (VP8/VP9) for demos, documentation or proof of work. For debugging, a trace is usually better ([tracing.md](tracing.md)).

## Basic recording

```bash
playwright-cli open

# --cursor renders an animated cursor that travels to each action point and paces actions by 800 ms
playwright-cli video-start demo.webm --cursor --fps=60

playwright-cli video-chapter "Getting Started" --description="Opening the homepage" --duration=2000
playwright-cli goto https://example.com
playwright-cli snapshot
playwright-cli click e1

playwright-cli video-chapter "Filling Form" --description="Entering test data" --duration=2000
playwright-cli fill e2 "test input"

playwright-cli video-stop
```

## Cursor, target highlight and click point

Each action can draw the **cursor**, a **highlight** around the target element and a **point** marker at the click point; `video-show-actions` adds a **title** callout naming the action. `video-start --cursor` turns on only the cursor; the rest are opt-in and styled with plain CSS.

```bash
playwright-cli video-start demo.webm --cursor

playwright-cli video-show-actions --duration=800 --position=top-right \
  --point-style="width: 20px; height: 20px; border-radius: 50%; background: rgba(255,0,0,.7)" \
  --highlight-style="outline: 2px solid #333; background: rgba(0,128,255,.15)" \
  --title-style="font-size: 16px"

playwright-cli video-hide-actions
```

Programmatic form (better for scripted demos):

```js
await page.screencast.showActions({
  cursor: 'pointer',          // 'pointer' animates from the previous point, 'none' hides it
  duration: 800,              // decorations stay this long; actions are paced by it (default 500 ms)
  position: 'top-right',      // top-left, top, top-right, bottom-left, bottom, bottom-right
  style: {
    point: 'width: 20px; height: 20px; border-radius: 50%; background: rgba(255, 0, 0, .7)',
    highlight: 'outline: 2px solid #333; background: rgba(0, 128, 255, .15)',   // prefer outline over border
    title: 'font-size: 16px',  // 'display: none' keeps the cursor but drops the callout
  },
});
```

- All decorations fade out over `duration`; override `animation` in a style to change that.
- The cursor stays at the last action point between actions and across navigations, moving along a slightly curved path.
- `page.screencast.hideActions()` stops annotating and hides the cursor.

## Practices

### Descriptive file names

```bash
playwright-cli video-start recordings/login-flow-run-42.webm
```

### Scripted demo ("hero") recordings

For a recording meant for people, write the scenario as a script and run it with `run-code`, so you control pauses and annotations:

1. Perform the scenario with CLI commands first and note every locator and action (you need the locators to get bounding boxes for highlights).
2. Write the script to a file; use `pressSequentially` with a delay for natural typing and add short pauses.
3. Run it: `playwright-cli run-code --filename=demo-script.js`.

Overlays use `pointer-events: none`, so they never block clicks or typing.

```js
async page => {
  await page.screencast.start({ path: 'video.webm', size: { width: 1280, height: 800 }, fps: 60 });
  await page.screencast.showActions({
    duration: 800,
    style: {
      point: 'width: 20px; height: 20px; border-radius: 50%; background: rgba(255, 0, 0, .7)',
      title: 'display: none',
    },
  });
  await page.goto('https://demo.playwright.dev/todomvc');

  // chapter card: blurs the page, shows a dialog, removes itself after duration
  await page.screencast.showChapter('Adding Todo Items', {
    description: 'We will add several items to the todo list.',
    duration: 2000,
  });

  const input = page.getByRole('textbox', { name: 'What needs to be done?' });
  await input.pressSequentially('Walk the dog', { delay: 60 });
  await input.press('Enter');
  await page.waitForTimeout(1000);   // pacing for viewers; never use this in a test

  await page.screencast.showChapter('Verifying Results', {
    description: 'Checking the item appeared in the list.',
    duration: 2000,
  });

  // sticky annotation that stays while you act
  const annotation = await page.screencast.showOverlay(`
    <div style="position: absolute; top: 8px; right: 8px; padding: 6px 12px;
      background: rgba(0,0,0,0.7); border-radius: 8px; font-size: 13px; color: white;">
      Item added
    </div>
  `);
  await input.pressSequentially('Buy groceries', { delay: 60 });
  await input.press('Enter');
  await page.waitForTimeout(1500);
  await annotation.dispose();

  // callout next to a located element
  const bounds = await page.getByText('Walk the dog').boundingBox();
  await page.screencast.showOverlay(`
    <div style="position: absolute; top: ${bounds.y}px; left: ${bounds.x}px;
      width: ${bounds.width}px; height: ${bounds.height}px; border: 1px solid red;"></div>
    <div style="position: absolute; top: ${bounds.y + bounds.height + 5}px;
      left: ${bounds.x + bounds.width / 2}px; transform: translateX(-50%); padding: 6px;
      background: #808080; border-radius: 10px; font-size: 14px; color: white;">
      The new item is right above this text
    </div>
  `, { duration: 2000 });

  await page.screencast.stop();
}
```

### Overlay API

| Method | Use |
|---|---|
| `page.screencast.showChapter(title, { description?, duration?, styleSheet? })` | Full-screen chapter card with blurred backdrop, for section transitions |
| `page.screencast.showOverlay(html, { duration? })` | Custom HTML overlay: callouts, labels, highlights |
| `disposable.dispose()` | Remove a sticky overlay added without duration |
| `page.screencast.hideOverlays()` / `showOverlays()` | Temporarily hide or show all overlays |
| `page.screencast.showActions({ cursor, duration, position, style })` | Cursor, click point, target highlight, action title |
| `page.screencast.hideActions()` | Stop annotating actions, hide the cursor |

Keep recordings short and at a modest size such as 1280x800; drop chapters that add nothing. To attach a recording to a pull request when the user asks, see [pr-attachments.md](pr-attachments.md).

## Limits

- Recording adds slight overhead.
- Large recordings take significant disk space.
