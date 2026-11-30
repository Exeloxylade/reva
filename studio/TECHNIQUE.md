# Technique: REVA Studio Code Pipeline & Page Contract

Every code-driven film and test bench in REVA shares **one deterministic WebGL/HTML page contract**, **one zero-dependency persistent CDP renderer** (`lab/kit/reva_render.py`), and **one procedural SFX mixer** (`lab/kit/reva_sfx.py`). Pair this document with [`DIRECTOR.md`](DIRECTOR.md) and a style blueprint in [`styles/`](styles/).

```
RevaMotion.createTimeline(DUR)  ──► single source of truth
   ├─► Picture:   HTML + Three.js / RevaCanvas({ style }) + RevaMotion
   │                └─► lab/kit/reva_render.py still | video (persistent Edge CDP + FFmpeg)
   ├─► Read QA:   window.TEXTS(t) (auto-supplied by RevaCanvas.getTexts())
   │                └─► lab/kit/reva_render.py readcheck (hold time + edge crop gate)
   ├─► Sound EV:  window.EV ──► lab/kit/reva_render.py events ──► events.json
   │                └─► lab/kit/reva_sfx.py render ──► 48 kHz stereo sfx.wav (0 ms sync)
   └─► QA Master: lab/kit/reva_render.py qa-video (ebur128 LUFS/TP + blackdetect)
```

---

## 1. Universal Page Contract

Every rendered HTML page (`index.html` or `bench_scene.html`) exposes clean, pure-function globals:

```js
window.DUR = 24.0;                         // Total film duration in seconds
window.render = (t) => { ... };            // Pure, deterministic frame renderer at time t
window.renderAt = window.render;           // Backward-compatible alias for REVA benches
window.READY = true;                       // Also set document.body.dataset.ready = "1"
window.EV = [{ t: 1.2, type: "pop" }];     // Sorted sound/cue events for reva_sfx.py
window.TEXTS = (t) => [{ id, text, x0, y0, x1, y1, pass }]; // On-screen labels at t
```

- When using `RevaCanvas.boot({ style, W, H })`:
  - `window.TEXTS` is auto-wired to `ctx.getTexts()` (measures `#rc-header`, `#rc-caption`, and `.rtag` via live `getBoundingClientRect()`). Pin numbers (`.num-badge`) set `pass: true` automatically.
- When using `RevaMotion.createTimeline(DUR)`:
  - `tl.ev(t, type, opts)` registers sorted events onto `window.EV`.
  - `tl.bind(renderFn)` wires `window.DUR`, `window.EV`, `window.render`, `window.renderAt`, `window.READY = true`, and `document.body.dataset.ready = "1"`.

**Determinism Rules:**
- Zero `Date.now()`, `performance.now()`, or unseeded `Math.random()` inside `render(t)`. Use `RevaMotion.mulberry32(seed)` or `RevaMotion.hash(n)`.
- Lazy-build multi-act 3D scenes only when their `[t0, t1]` interval is active (`getAct(name, builder)`) and share cached materials so page boot stays under 150 ms.
- Always reset HUD state (`hud.clear()`) and track camera + shadows with `ctx.setCam(...)` on every `render(t)` call.
- For camera moves across macro stops, use **Fritsch–Carlson monotone cubic splines** (`RevaMotion.camTrack(ctx, keys)`) instead of Catmull-Rom splines, which overshoot around close-ups.

---

## 2. Rendering Engine (`RevaCanvas`)

Load REVA's browser kit as classic offline `<script>` tags (zero bundler, zero `npm install`):

```html
<script src="./three.min.js"></script>
<script src="./threejs_schematic.js"></script>
<script src="./threejs_pbr_materials.js"></script>
<script src="./reva_motion.js"></script>
<script src="./threejs_canvas.js"></script>
```

Switch styles cleanly at boot:

```js
const ctx = RevaCanvas.boot({
  style: "simple-realistic", // the one measured style; new presets only via registerStyle() after a reference study
  W: 1080,
  H: 1920,
});
```

Omitting `style` defaults to `"simple-realistic"` with the exact calibrated architectural daylight constants (`outline: false`, `sunK: 1.18`, `exposure: 0.86`, `aoStrength: 0.34`, zero post-blur, zero contrast/saturation distortion).

Runtime directing controls available on `ctx`:
- `ctx.setCam(px, py, pz, lx, ly, lz, fov, shadowExtent)`
- `ctx.setSunAzimuth(azDeg, elevDeg, dist)` — per-shot sun cheat so faces never go flat/backlit
- `ctx.setDof(focusDist, aperture)` — physical depth-of-field (`CoC ∝ |1/focus − 1/z|` with foreground bleed protection)
- `ctx.setTiltBand(screenY, halfWidth, amp)` — miniature horizontal tilt-shift blur band
- `ctx.getTexts()` — live bounding boxes for `readcheck`

---

## 3. Zero-Dependency Persistent CDP Capture & QA (`lab/kit/reva_render.py`)

Why persistent CDP over Chromium/Edge? Launching a fresh browser per screenshot costs ~2–4s each and times out multi-frame renders. Opening **one persistent browser session** per worker via DevTools WebSocket renders stills in tens/hundreds of milliseconds, catches silent WebGL context loss, and requires zero npm packages:

| Command | Purpose |
|---|---|
| `python lab/kit/reva_render.py still <dir-or-html> --at 0,1,2 [--range 0:10:2] [--size 1080x1920] [--q "style=simple-realistic"]` | Render stills in one persistent Edge session (`--fmt jpg\|png`, `WATCH_GL_LOST`, sRGB lock) |
| `python lab/kit/reva_render.py sheet <out.jpg> img1 img2 ... [--cols 5] [--w 420] [--labels "a,b,c"]` | Tile stills into a dark labeled comparison sheet |
| `python lab/kit/reva_render.py events <dir-or-html> [--out events.json]` | Extract `{ dur, ev }` JSON from `window.EV` |
| `python lab/kit/reva_render.py readcheck <dir-or-html> [--step 0.08]` | Verify every on-screen text stays uncropped and meets reading hold thresholds |
| `python lab/kit/reva_render.py video <dir-or-html> --out out.mp4 [--fps 24] [--workers 2] [--grain 0]` | Parallel CDP workers piping MJPEG frames to FFmpeg + lossless concat |
| `python lab/kit/reva_render.py qa-video <video.mp4> [--target-lufs -14] [--max-tp -0.6]` | Run FFmpeg `ebur128` loudness + `blackdetect` verification |

**Performance & Compression Rules:**
- Never draw procedural film grain inside HTML canvas — it defeats video inter-frame compression and stalls software GL. Add light temporal grain in FFmpeg (`--grain 4` on dark renders, `--grain 0` on clean vector/blueprint styles).
- For stepped time-lapse moments, step actor physics with `RevaMotion.stepTime(t, 8)` while advancing the camera smoothly with continuous `t`.

---

## 4. Frame-Exact Procedural Foley & Mix (`lab/kit/reva_sfx.py`)

Generate stereo 48 kHz foley directly from `events.json`:

```cmd
python lab/kit/reva_render.py events path/to/scene --out events.json
python lab/kit/reva_sfx.py render events.json --out sfx.wav
```

Supported built-in SFX primitives (plus aliases `tag`, `caliper`, `reveal`, `cut`, `impact`):
- `pop` — crisp UI tag / caliper popup
- `click` / `snap` — mechanical latch, bolt, or switch snap
- `clack` / `wood` — crisp timber/block knock (`wood_tap` alias)
- `metal` / `metal_ping` — resonant steel bar / pipe ring
- `crack` / `concrete_crack` — masonry shear/spall transient + sub rumble
- `whoosh` — filtered camera sweep or X-ray transition
- `thump` — deep weighted impact or foundation settle
- `ding` — clean triumph / rule-passed harmonic chime
- `rumble` / `step` / `shutter` — low earth bed, footstep tick, camera shutter

Every event supports `{ t, type, gain, pan (-1..1), pitch, dur }`. Final voice + SFX + music mixes should pass `qa-video` near **−14 LUFS** (`peak ≤ −0.6 dBTP`).
