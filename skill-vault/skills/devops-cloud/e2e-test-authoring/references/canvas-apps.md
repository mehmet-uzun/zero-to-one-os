# Testing canvas, WebGL and game-like apps

A canvas exposes no accessibility tree, so locators and aria snapshots cannot see its content, and real-time loops make timing nondeterministic. Make the app testable with two small hooks, then drive it with frame-based input and check state, screenshots and new console errors after every burst.

## Test hook contract

The app exposes, at least in development and test builds:

1. **`window.render_game_to_text()`**: returns a concise JSON string of the current state, enough to make decisions without visuals: mode or screen, player position and velocity, active entities, collectibles, timers and cooldowns, score, and a note on the coordinate system (origin, axis directions). Only what is current and relevant; no long histories.
2. **`window.advanceTime(ms)`**: advances the simulation deterministically by `ms`, and the game loop uses it when present.

```js
function renderGameToText() {
  return JSON.stringify({
    coords: 'origin top-left, x right, y down',
    mode: state.mode,
    player: { x: state.player.x, y: state.player.y, vx: state.player.vx, vy: state.player.vy },
    entities: state.entities.map(e => ({ kind: e.kind, x: e.x, y: e.y })),
    score: state.score,
  });
}
window.render_game_to_text = renderGameToText;

window.advanceTime = (ms) => {
  const steps = Math.max(1, Math.round(ms / (1000 / 60)));
  for (let i = 0; i < steps; i++) update(1 / 60);
  render();
};
```

Expose the hooks only in non-production builds if the state must stay private.

## Driving the app

Express input as steps of held buttons and a frame count; between steps, advance time instead of sleeping:

```json
{
  "steps": [
    { "buttons": ["left_mouse_button"], "frames": 2, "mouse_x": 120, "mouse_y": 80 },
    { "buttons": [], "frames": 6 },
    { "buttons": ["right"], "frames": 8 },
    { "buttons": ["space"], "frames": 4 }
  ]
}
```

```ts
// e2e/game.spec.ts
import { test, expect, type Page } from '@playwright/test';

type Step = { buttons: string[]; frames: number; mouse_x?: number; mouse_y?: number };
const KEYS: Record<string, string> = { up: 'ArrowUp', down: 'ArrowDown', left: 'ArrowLeft', right: 'ArrowRight', space: 'Space', enter: 'Enter' };

async function play(page: Page, steps: Step[]) {
  const canvas = page.locator('canvas').first();
  for (const step of steps) {
    for (const b of step.buttons) {
      if (b === 'left_mouse_button') {
        const box = await canvas.boundingBox();
        if (!box) throw new Error('canvas not rendered');
        await page.mouse.move(box.x + (step.mouse_x ?? box.width / 2), box.y + (step.mouse_y ?? box.height / 2));
        await page.mouse.down();
      } else if (KEYS[b]) {
        await page.keyboard.down(KEYS[b]);
      }
    }
    await page.evaluate(n => (window as any).advanceTime(n * (1000 / 60)), step.frames);
    for (const b of step.buttons) {
      if (b === 'left_mouse_button') await page.mouse.up();
      else if (KEYS[b]) await page.keyboard.up(KEYS[b]);
    }
  }
}

const state = async (page: Page) => JSON.parse(await page.evaluate(() => (window as any).render_game_to_text()));

test('jumping clears the first obstacle and scores', async ({ page }, testInfo) => {
  const errors: string[] = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(String(e)));

  await page.goto('/');
  await page.getByRole('button', { name: 'Start' }).click();
  await expect.poll(async () => (await state(page)).mode).toBe('playing');

  await play(page, [{ buttons: ['right'], frames: 30 }, { buttons: ['space'], frames: 4 }, { buttons: [], frames: 40 }]);

  const after = await state(page);
  expect(after.score).toBeGreaterThan(0);
  expect(after.mode).toBe('playing');
  await testInfo.attach('state.json', { body: JSON.stringify(after, null, 2), contentType: 'application/json' });
  await testInfo.attach('frame.png', { body: await page.locator('canvas').first().screenshot(), contentType: 'image/png' });
  expect(errors, 'new console errors').toEqual([]);
});
```

## Loop rules

- After each burst collect three things: a screenshot of the canvas, the text state, and new console errors. Stop at the first new error and fix it before going further.
- Look at the screenshots, not just their existence: everything that should be on screen must be visible. If a headless WebGL capture is blank, rerun headed (or with a software GL backend) before concluding the build is broken.
- Exercise each important interaction as a full chain: cause, intermediate states, outcome (an enemy hit lowers health, health 0 removes it and updates the score; a key unlocks a door and the next level loads).
- Cover win and lose transitions, score, health and resource changes, boundaries (walls, screen edges, collisions), menu, pause and restart flows.
- Reset between scenarios (fresh page or a restart hook) so state does not leak.
- Change one variable at a time (frames, inputs, positions) when tuning.
