# Motion and interaction

## Contents

- [Time: frames, not milliseconds](#time-frames-not-milliseconds)
- [Easing](#easing)
- [Springs](#springs)
- [Sequencing: state machines and timelines](#sequencing-state-machines-and-timelines)
- [Noise-driven motion](#noise-driven-motion)
- [Transitions and scene fades](#transitions-and-scene-fades)
- [Animating static algorithms](#animating-static-algorithms)
- [Mouse, keyboard, touch](#mouse-keyboard-touch)
- [DOM controls](#dom-controls)
- [Audio input](#audio-input)
- [Scroll and visibility](#scroll-and-visibility)

## Time: frames, not milliseconds

Anything that will be exported must take time from the frame index. `millis()` and `deltaTime` depend on how fast the machine renders, so a headless capture would differ from the live view.

```javascript
const FPS = 30, TOTAL = FPS * 10;           // 10 s piece
function draw() {
  const t = (frameCount - 1) / TOTAL;        // 0..1 over the piece
  if (t >= 1) { noLoop(); return; }
  renderFrame(t);                            // pure function of t where possible
}
// looping: t = (frame % TOTAL) / TOTAL; ping-pong: u = t < 0.5 ? t * 2 : 2 - t * 2
```

For live-only interactive pieces, framerate-independent motion is `x += speed * (deltaTime / 16.67)`. Motion tiers that read well: primary 1x, secondary 0.3x, ambient 0.1x.

Rules for exportable animation: each frame repaints every pixel and sets every style it uses (p5 keeps fill, stroke, weight and blend mode between frames, and frame 1 starts from defaults); prefer stateless `renderFrame(t)` so any frame can be re-rendered alone; if state accumulates (trails, simulations), always start from frame 0 with the same seed.

## Easing

```javascript
const easeInQuad = t => t * t, easeOutQuad = t => 1 - (1 - t) * (1 - t);
const easeInCubic = t => t * t * t, easeOutCubic = t => 1 - Math.pow(1 - t, 3);
const easeInOutCubic = t => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const easeInExpo = t => t === 0 ? 0 : Math.pow(2, 10 * (t - 1));
const easeOutExpo = t => t === 1 ? 1 : 1 - Math.pow(2, -10 * t);
const easeOutElastic = t => (t === 0 || t === 1) ? t : Math.pow(2, -10 * t) * Math.sin((t * 10 - 0.75) * (2 * Math.PI / 3)) + 1;
const smoothstep = t => t * t * (3 - 2 * t);               // good default
const smootherstep = t => t * t * t * (t * (t * 6 - 15) + 10);
function easeOutBounce(t) {
  if (t < 1 / 2.75) return 7.5625 * t * t;
  if (t < 2 / 2.75) { t -= 1.5 / 2.75; return 7.5625 * t * t + 0.75; }
  if (t < 2.5 / 2.75) { t -= 2.25 / 2.75; return 7.5625 * t * t + 0.9375; }
  t -= 2.625 / 2.75; return 7.5625 * t * t + 0.984375;
}
// eased value between frames f0 and f1:
const eased = (a, b, f, f0, f1, ease) => lerp(a, b, ease(constrain((f - f0) / (f1 - f0), 0, 1)));
```

## Springs

More natural than easing: responds to force, overshoots, settles.

```javascript
class Spring {
  constructor(value, target, stiffness = 0.1, damping = 0.7) { Object.assign(this, { value, target, stiffness, damping, velocity: 0 }); }
  update() { this.velocity = (this.velocity + (this.target - this.value) * this.stiffness) * this.damping; this.value += this.velocity; return this.value; }
  isSettled(eps = 0.01) { return Math.abs(this.velocity) < eps && Math.abs(this.value - this.target) < eps; }
}
// mouse follow: s.target = mouseX; x = s.update();  stiffness 0.08, damping 0.85 feels smooth
// 2D: same with p5.Vector (force = (target - pos) * k; vel = (vel + force) * damping)
```

## Sequencing: state machines and timelines

State machine for multi-phase pieces: `IDLE -> ENTER -> ACTIVE -> EXIT`, store the frame a state began, derive `t = (frame - stateStart) / durationFrames`.

Frame-based timeline (deterministic, unlike a `millis()` one):

```javascript
class Timeline {
  constructor() { this.events = []; }
  at(startFrame, frames, fn) { this.events.push({ s: startFrame, e: startFrame + frames, fn }); return this; }
  update(frame) { for (const ev of this.events) if (frame >= ev.s && frame < ev.e) ev.fn((frame - ev.s) / (ev.e - ev.s)); }
}
// new Timeline().at(0, 60, t => title(easeOutCubic(t))).at(60, 30, t => title(1 - t)).at(90, 150, t => main(t))
```

Staggered entry: element i starts at `base + i * stagger` frames, then eases over its own duration.

## Noise-driven motion

```javascript
const x = map(noise(frame * 0.005, 0), 0, 1, 0, width);     // wandering position
const angle = noise(frame * 0.01) * TWO_PI;                  // drifting rotation
const s = map(noise(frame * 0.02), 0, 1, 0.8, 1.2);          // breathing scale
const hue = map(noise(frame * 0.003), 0, 1, 0, 360);         // slow color shift
```

For a seamless loop, sample noise on a circle: `noise(cos(TWO_PI * t) * r + ox, sin(TWO_PI * t) * r + oy)`.

## Transitions and scene fades

Slide in with `lerp(-width, 0, easeOutCubic(t))`; scale reveal with `easeOutElastic`; fade with alpha.

Every scene in a multi-scene video needs a fade in and out; hard cuts between generative scenes are jarring:

```javascript
const SCENE_FRAMES = 150, FADE = 15;          // 5 s scene, 0.5 s fades at 30 fps
let fade = 1;
if (lf < FADE) fade = lf / FADE;
if (lf > SCENE_FRAMES - FADE) fade = (SCENE_FRAMES - lf) / FADE;
fade = fade * fade * (3 - 2 * fade);           // smoothstep
// multiply alphas by fade, or tint(255, fade * 255) when compositing a scene buffer, or scale pixel values
```

## Animating static algorithms

Attractors, packings and Voronoi produce one image; in video a frozen frame reads as a glitch. Add motion:

- Progressive reveal: a radius `easeOutCubic(min(t * 1.5, 1)) * width * 0.8` from the center, soft edge over 40 px.
- Parameter sweep: `a = -1.7 + sin(t * 0.5) * 0.2` on attractor constants.
- Camera drift: `scale(1 + t * 0.05); rotate(t * 0.1)` around the center.
- Overlay life: slow ambient particles or grain over the precomputed image.

## Mouse, keyboard, touch

State: `mouseX, mouseY, pmouseX, pmouseY, movedX, movedY, mouseIsPressed, mouseButton, keyIsPressed, key, keyCode`.
Callbacks: `mousePressed, mouseReleased, mouseClicked, doubleClicked, mouseMoved, mouseDragged, mouseWheel(e)` (return false to stop page scroll), `keyPressed, keyReleased, keyTyped`.

Patterns:
- Spawn on click: push a particle at the mouse.
- Drag: on press, hit-test objects (`dist < radius`), store the offset; on drag, move; on release, clear.
- Repel: particles within 150 px get `(pos - mouse).normalize() * map(d, 0, 150, 5, 0)`.
- Multiple keys: `keys[keyCode] = true/false` in pressed/released, poll in draw.
- Touch: `touches[]`; return false from `touchStarted/touchMoved` to stop scrolling; pinch zoom from the change in distance between two touches.

Key convention for every sketch: `s` save PNG, `g` save GIF, space pause, `r` new random seed (displayed or logged), `d` debug overlay.

## DOM controls

`createSlider(min, max, value, step)`, `createButton`, `createCheckbox`, `createSelect`, `createColorPicker`, `createInput`; wire with `.input()` / `.changed()` / `.mousePressed()`; style with `.style()`, `.class()`, `.parent()`. For explorable pieces prefer `templates/viewer.html`, which builds the panel from a parameter list and keeps state in the URL.

## Audio input

Needs `p5.sound.min.js` (cdnjs addon for 1.11.3) and a user gesture (`userStartAudio()`).

```javascript
let mic, fft, amp;
function setup() { mic = new p5.AudioIn(); mic.start(); fft = new p5.FFT(0.8, 256); fft.setInput(mic); amp = new p5.Amplitude(); amp.setInput(mic); }
function draw() {
  const level = amp.getLevel();               // 0..1
  const spectrum = fft.analyze();             // 256 bins, 0..255
  const wave = fft.waveform();                // -1..1
  const bass = fft.getEnergy('bass');         // also lowMid, mid, highMid, treble (0..255)
}
// beat: bass jump > 30 since last frame and cooldown <= 0 -> beat, cooldown = 10 frames
// file: song = loadSound('track.mp3') in preload; toggle play on click
```

Audio-reactive pieces are not deterministic from a live mic; for exported video, pre-analyze the track into per-frame values (a JSON array) and drive the sketch from that.

## Scroll and visibility

Scroll-driven: fixed canvas, tall body (`500vh`), `progress = scrollY / (scrollHeight - innerHeight)` drives `t`.
Pause when hidden: on `visibilitychange`, `document.hidden ? noLoop() : loop()`.
Resize: in `windowResized()`, `resizeCanvas(...)` and recreate size-dependent buffers. For artworks with a fixed output size, keep the internal resolution fixed and scale the canvas with CSS instead (as the viewer template does), so the image never depends on the window.
