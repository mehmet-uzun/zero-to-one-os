# WebGL, 3D and shaders (p5.js)

## Contents

- [Setup and coordinates](#setup-and-coordinates)
- [Primitives and transforms](#primitives-and-transforms)
- [Camera](#camera)
- [Lighting and materials](#lighting-and-materials)
- [Custom geometry](#custom-geometry)
- [GLSL shaders](#glsl-shaders)
- [Framebuffers and multi-pass](#framebuffers-and-multi-pass)
- [Gotchas](#gotchas)

## Setup and coordinates

```javascript
createCanvas(1920, 1080, WEBGL);
// origin is the CENTER of the canvas; +X right, +Y DOWN (same as 2D, checked on 1.11.3), +Z toward the viewer.
// translate(-width / 2, -height / 2) gives P2D-like top-left coordinates.
```

Use `push()`/`pop()` around every transform: the matrix stack overflows silently.

## Primitives and transforms

`box(w, h, d)`, `sphere(r, dx, dy)`, `cylinder(r, h)`, `cone(r, h)`, `torus(r, tube)`, `plane(w, h)`, `ellipsoid(rx, ry, rz)`; `translate(x, y, z)`, `rotateX/Y/Z(a)`, `scale(s)`.

## Camera

```javascript
camera(eyeX, eyeY, eyeZ, cx, cy, cz, upX, upY, upZ);   // default eye z = (height/2) / tan(PI/6)
orbitControl();                                         // drag to rotate, scroll to zoom (interactive only)
const cam = createCamera(); cam.setPosition(300, -200, 500); cam.lookAt(0, 0, 0);
// cam.move(dx, dy, dz), cam.pan(a), cam.tilt(a), cam.roll(a), cam.slerp(otherCam, t)
perspective(PI / 3, width / height, near, far);
ortho(-width / 2, width / 2, -height / 2, height / 2, 0, 2000);
```

For exported animation drive the camera from `t`, never from `orbitControl()`.

## Lighting and materials

```javascript
ambientLight(30, 30, 40);                         // fill
directionalLight(255, 240, 220, -1, -1, -1);      // key: warm
directionalLight(80, 100, 140, 1, -0.5, -1);      // fill: cool, opposite
pointLight(200, 200, 255, 0, -200, -400);         // rim: behind the subject
// spotLight(r, g, b, x, y, z, dx, dy, dz, angle, concentration); imageLight(img); lights(); noLights();
normalMaterial();                                 // debug normals
ambientMaterial(200, 100, 100); emissiveMaterial(255, 0, 100);
specularMaterial(255); shininess(50); metalness(100);
texture(img); textureMode(NORMAL); textureWrap(REPEAT);   // call texture() before the shape
```

## Custom geometry

```javascript
const shape = buildGeometry(() => {                 // build once in setup, draw with model(shape)
  for (let i = 0; i < 50; i++) { push(); translate(random(-200, 200), random(-200, 200), random(-200, 200)); sphere(10); pop(); }
});
// beginGeometry(); ...; const geo = endGeometry();
// new p5.Geometry(detailX, detailY, function () { this.vertices.push(...); this.uvs.push(u, v); this.computeFaces(); this.computeNormals(); })
```

## GLSL shaders

Full shader (vertex + fragment):

```javascript
const vert = `precision mediump float;
attribute vec3 aPosition; attribute vec2 aTexCoord; varying vec2 vTexCoord;
uniform mat4 uModelViewMatrix; uniform mat4 uProjectionMatrix;
void main() { vTexCoord = aTexCoord; gl_Position = uProjectionMatrix * uModelViewMatrix * vec4(aPosition, 1.0); }`;
const frag = `precision mediump float;
varying vec2 vTexCoord; uniform float uTime; uniform vec2 uResolution;
void main() { vec3 col = 0.5 + 0.5 * cos(uTime + vTexCoord.xyx + vec3(0.0, 2.0, 4.0)); gl_FragColor = vec4(col, 1.0); }`;
let sh;
function setup() { createCanvas(800, 800, WEBGL); sh = createShader(vert, frag); }   // never in draw()
function draw() { shader(sh); sh.setUniform('uTime', frame / 30); sh.setUniform('uResolution', [width, height]); rect(0, 0, width, height); resetShader(); }
```

Post-processing with only a fragment shader:

```javascript
const blur = createFilterShader(`precision mediump float;
varying vec2 vTexCoord; uniform sampler2D tex0; uniform vec2 texelSize;
void main() { vec4 s = vec4(0.0);
  for (int x = -2; x <= 2; x++) for (int y = -2; y <= 2; y++) s += texture2D(tex0, vTexCoord + vec2(float(x), float(y)) * texelSize);
  gl_FragColor = s / 25.0; }`);
// draw the scene, then filter(blur)
```

Uniforms: floats, `[x, y]` vec2, `[r, g, b, a]` vec4, and a `p5.Graphics` or framebuffer as a sampler. Pass time as `frame / fps` for deterministic export.

Recipes (fragment bodies with `tex0`/`vTexCoord`):
- Chromatic aberration: sample r at `+vec2(0.005, 0)`, g at center, b at `-vec2(0.005, 0)`.
- Vignette: `col *= smoothstep(0.7, 0.4, distance(vTexCoord, vec2(0.5)))`.
- Scanlines: `col -= sin(vTexCoord.y * uResolution.y * 3.14159) * 0.04`.

p5.js 2.x: `baseMaterialShader().modify({ vertexDeclarations: 'uniform float uTime;', 'vec4 getWorldPosition': '(vec4 pos) { pos.y += sin(pos.x * 0.1 + uTime) * 20.0; return pos; }' })` changes built-in shaders without full GLSL.

## Framebuffers and multi-pass

```javascript
const fbo = createFramebuffer();
fbo.begin(); clear(); rotateY(t * TWO_PI); box(200); fbo.end();
texture(fbo.color); plane(width, height);
// multi-pass: scene -> fbo A; blur shader reading A.color -> fbo B; composite B
```

## Gotchas

- Shader precision: declare `precision mediump float;` (some browsers reject shaders without it).
- Compile shaders and build geometry in `setup()`, not `draw()`.
- `blendMode()` options behave differently in WEBGL; test each one.
- Headless WebGL may render blank on machines without a GPU: `export-frames.js --gl swiftshader` (software rendering, slower).
- `toDataURL()` on a WEBGL canvas must run right after drawing (the export script reads it in the same task as `redraw()`).
