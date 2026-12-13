# `stickman-finance-2d` Reusable Kit & Architecture Guide

This folder documents the reusable zero-Adobe building blocks proven in [`projects/stickman-finance-2d-showcase/`](../../../../projects/stickman-finance-2d-showcase/).

## 1. Core Stack (Zero Adobe Tools)

| Layer | REVA Tool / Module | Role |
|---|---|---|
| **Warm Storybook Background Plates** | `flow2api` Nano Banana 3 (`--ref plate_floor.jpg`) or `image-generator` | Generates `2–4` style-locked, people-free, text-free illustrated rooms & overhead walnut desks |
| **Articulated 2D Cast + Live Charts + Real Maps** | `hyperframes-2d` HTML5 SVG + bundled `d3-geo` (`kit/lib/d3.min.js`, `topojson-client.min.js`, `countries-50m.json`) | Renders egg-capsule puppets (5–6px ink, 2-tone crescent rim-shadow, blinks, 6-viseme lip-sync) + live animated finance charts + **Style A real Natural Earth vintage parchment maps** (built once at startup -> `< 1 ms/frame`) + directional motion-blurred panels |
| **1-Shot Multi-Speaker VO** | `electron.cmd lab\kit\reva_tts.js` (`gemini-3.8-flash-tts`, 1 RPM) | British Clear 2 Narrator (`voice_ku4zdthyaei6`, Key #1) + preset skit voices (`Algenib`, `Puck`, etc.) in a single API call |
| **Word Alignment** | `python lab/kit/wp_whisper.py` -> `vo_words.json` + `vo_words.js` | Exact millisecond word timestamps driving 6-viseme mouth shapes, chart bar pops, and SFX impacts |
| **Music + Foley Mastering** | `mix_showcase.py` + CC0 Openverse beds + `lab/kit/sfx_vault/` | Sidechain speech-ducked multi-mood score, hard comedic silence drops, 1995 phone EQ on call lines, mastered to `-18.0 LUFS` (`TP <= -1.5 dBTP`) |
| **QC & Hardware Encode** | `python lab/kit/reva_render.py qc` + `video` + `qa-video` | Automated 12-beat QC contact sheet + `1920×1080 @ 30fps` `h264_amf` MP4 export + video integrity audit |

## 2. Reusable Primitives (Copy & Adapt from `projects/stickman-finance-2d-showcase/index.html`)

1. **`createCharacter(parent, cfg)`** — Egg-capsule puppet factory supporting `skin` (`#E8C69B` lead vs. `#F5F3EE` chalk-white extra), `suit`, `tie`, `hair`, `jacketLapels`, `monocle`, `glasses`, `mustache`, `phone`, `legs`, `setMouth(viseme)`, `setEyes('open'|'side'|'closed')`, `setBrows('normal'|'angry'|'worried')`, and animated `sweat` drop.
2. **`getVisemeAt(t, tMin, tMax)`** — Deterministic 6-viseme Whisper syllable mapper (`closed`, `mbp`, `oh`, `ah`, `ee`, `mid`) driven by `window.VO_WORDS`.
3. **`samplePolyline(pts, progress, baseY)`** — Smoothly slices any financial time-series into an animated SVG curve path (`lineD`), matching translucent gradient area fill (`areaD`), and exact interpolated tip coordinates (`tip`) for the live white-ring tracking dot.
4. **Parchment Financial Chart Templates (Warm `#F3EDE1` Cards):**
   - **Live Odometer + Sparkline HUD** (`s1_odometer`): Fixed screen corner ticker ticking synchronously with a plunging/climbing area sparkline.
   - **Comparison Bar Chart + Threshold Line + Stamp** (`s2_chart`): Green solvency/baseline bar + dashed crimson limit line + breaching red loss bar + angled `INSOLVENT` rubber stamp.
   - **Split Desk Ledger + Multi-Year Escalation Bar/Curve Chart** (`s3_ledger` + `s3_chart`): Scrolling highlighted ledger (`-1.1°`) paired beside animated multi-year bars, equity threshold, exponential trend curve, and `413×` callout pin (`+1.0°`).
   - **Pro Market Crash Area-Fill Inset** (`s5_nikkei`): Real Y/X index & date ticks, vertical dashed event marker (`KOBE QUAKE`), crimson area-fill curve, white-ring tip dot, and clean callout pin.
5. **Velocity-Linked Directional Motion Blur (`mblur1..3`)** — Applies horizontal/vertical `<feGaussianBlur>` proportional to `(1 - u)²` during panel slides, guaranteed `0 0` when settled (`u >= 1`).
6. **`buildStyleAMap(worldData)` (Bundled Offline Cartography in `kit/lib/`)** — Loads `kit/lib/countries-50m.json` via `d3.min.js` + `topojson-client.min.js` and **pre-bakes the static 241-country Style A Vintage Parchment map (graticule, concentric coastal shoreline ripples, sepia drop-shadow, country fills, borders, coastlines, region labels) ONCE at startup onto a supersampled `2400×1350` offscreen `<canvas>` mounted as a single `<image>`** (60× faster headless Chromium encode!), while keeping animated `d3.geoInterpolate` geodesic dashed arcs, pulsing shockwaves, city pins, and live financial charts as crisp vector SVG on top. Always frame regions with `.rotate([-centerLon, 0])` + `MultiPoint` `fitExtent` to avoid spherical polygon winding flips.

## 3. Reference Files
- Complete working showcase scene: [`projects/stickman-finance-2d-showcase/index.html`](../../../../projects/stickman-finance-2d-showcase/index.html)
- Complete 1-shot multi-speaker VO script: [`projects/stickman-finance-2d-showcase/audio/vo_script.json`](../../../../projects/stickman-finance-2d-showcase/audio/vo_script.json)
- Complete `-18.0 LUFS` mixer with phone EQ & silence drop: [`projects/stickman-finance-2d-showcase/audio/mix_showcase.py`](../../../../projects/stickman-finance-2d-showcase/audio/mix_showcase.py)
