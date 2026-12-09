# Blender WebGPU + 2.5D Character World — Flagship Approved 3D Style

> Rich sunlit Blender PBR 3D worlds rendered in Three.js r187 WebGPU (`AgX + GTAO + DoF + Bloom + TSL`) populated with crisp, bold-ink, live-animated 2.5D cutout characters staged physically inside the 3D geometry.

**Status:** `APPROVED` (Primary Flagship 3D Channel Style)  
**Showcase:** `showcase/pic_1.jpg`, `showcase/pic_2.jpg`, `showcase/pic_3.jpg`, `showcase/demo.mp4` (from verified `segment-zero-train` v11 master)  
**Skill & Presets:** [`skills/blender-threejs-25d/SKILL.md`](../../../../skills/blender-threejs-25d/SKILL.md) · [`skills/blender-threejs-25d/presets.json`](../../../../skills/blender-threejs-25d/presets.json)

---

## 1. Essence, and what it is not

- **Core visual thesis:** Pair grounded, tactile, weathered **PBR 3D environments** (real CC0 textures, Blender box-UV GLBs, pulled `reva assets` props, atmospheric fog, directional sunlight, GTAO crevice shadows, and shallow DoF) with **bold, charming, expressive 2.5D flat characters** that act, blink, talk, and react inside real 3D vehicles, windows, and rooms.
- **Why it wins on YouTube:** The 3D world feels warm, cinematic, and cohesive — while the bold 2.5D characters deliver huge comedic/emotional storytelling punch without hitting the uncanny valley of cheap 3D humans.
- **What it is NOT:**
  - Never flat plain WebGL2 without GTAO / AgX / PBR textures.
  - Never boxy untextured procedural hero props when pulled `reva assets` or detailed Blender PBR models exist.
  - Never dark extruded 3D slab-slices behind 2.5D characters, and never characters pasted *outside* a cab/window wall.

---

## 2. Materials & rendering

- **Renderer pipeline:** Three.js `r187` `WebGPURenderer` (`AgXToneMapping`, `SRGBColorSpace`, `PCFShadowMap`), `THREE.RenderPipeline` with 16-sample denoised **GTAO**, **Physical DoF** (`focalLength: 40`), selective **Bloom** (`threshold: 1.85`), and **TSL** organic terrain splatting.
- **Lighting presets (`presets.json`):**
  - `golden_daylight`: `daylight_clear_1k.hdr` (`envIntensity: 0.44`), warm directional key (`#ffe29c`, `4.55`), sky/ground hemisphere fill (`#96c8ff` / `#1b2a4f`), distant atmospheric fog (`near: 38, far: 115`).
  - `bright_overcast_rain`: `overcast_rain_1k.hdr` (`envIntensity: 0.58`), soft cool key (`#f5f8ff`, `2.80`), closer rain fog (`near: 26, far: 56`), wet-roughness terrain darkening.
- **GLB material hygiene:** World-scale box UV projection (`apply_box_uv`), direct Principled BSDF maps (`Diffuse` sRGB, `Roughness` Non-Color, `Normal` OpenGL), alpha-cutout foliage (`transparent: false, alphaTest, depthWrite: true`).
- **2.5D character plane:** Single crisp unlit `MeshBasicMaterial` (`transparent: true, alphaTest: 0.14, side: DoubleSide, castShadow: false`), live `512×512` `CanvasTexture` with bold `#14161c` ink outlines, blinking, gaze, expression morphs, lip-sync, and prop actions.

---

## 3. Colour logic

- **World:** Rich natural weathered PBR surfaces — muted earth, gravel, timber, painted steel (`#2c4e66`, `#7a2626`, `#c49844`), forest greens, and seasonal accents.
- **2.5D Cast:** High-contrast clean flat fills with bold `#14161c` outlines so faces and eyes pop instantaneously against detailed PBR backgrounds even on small mobile screens.

---

## 4. Type & subtitles

- **Framing:** `720×1280` (720p fast GPU default) or `1080×1920` (9:16 vertical Shorts @ 30 fps).
- **Subtitles:** Clean high-contrast bold white text with crisp dark drop-stroke centered cleanly in the lower-third safe zone; zero cluttered boxed HUD walls. Minimal floating progress/chapter indicator only when the story needs spatial tracking (e.g., hill-grade bar).

---

## 5. Motion quality

- **Connected 3D world:** Continuous travel along real 3D routes/environments — no sterile floating voids.
- **Active every frame:** Characters blink, bob, gesture, and lip-sync; vehicles roll smoothly with synced wheels/steam/grade pitch; camera uses smooth continuous moves plus crisp establishing/action/reaction cuts inside the same world.

---

## 6. Camera grammar

| Move | What it expresses | Can serve |
|---|---|---|
| Tight cab/window reaction close-up | Character attitude & comedic beat | Deadpan smirk, panic, eyebrow raise |
| Low side-tracking dolly | Speed, mechanical weight, wheel motion | Rolling trains, vehicles, chases |
| High overhead wide establishing | True scale of full assembly & route | Convoy count, race geography, landscape |
| Continuous crane/orbit reveal | Spatial connection between two zones | World transitions & payoff reveals |

---

## 7. Sound palette

- **Voiceover:** 1-shot expressive Gemini 3.8 Flash TTS (`reva_tts.js`) mastered to `-14 LUFS` (`LRA 7–9 LU`).
- **Foley & ambience:** Synced `reva_sfx.py` hits (`window.EV`), subtle world ambience (wind, rain, mechanical rumble), and intentional silence drops before punchlines.

---

## 8. Native moves

- **In-Window Occlusion Framing:** Place 2.5D characters physically *inside* hollow 3D vehicle cabs/domes/windows with yaw-clamped camera tracking (`±24°`) so real 3D sills naturally occlude the lower torso.
- **Seamless Biome / Weather Transition:** Organic TSL shader blending from sunny valley to overcast rainy pass inside one continuous world.

---

## 9. Pitfalls of the medium

- Always verify close-up motion pairs (`t` and `t + 0.7s`) so 2.5D feet plant solidly (zero floating, zero wall poke-through).
- Keep WebGPU canvas resize bound after asset initialization.
- Always pull existing CC0/open props, textures, and HDRIs via `reva assets` before modeling anything from scratch.

---

## 10. Engine & kit primitives

- Runtime: Three.js `r187` WebGPU (`three/webgpu`, `three/tsl`, `skills/blender-threejs-25d/presets.json`) + Blender 5.3 GLB export + `lab/kit/threejs_assets.js` (`RevaAssets`) + `lab/kit/reva_motion.js`.
- Render & QA: `python lab/kit/reva_render.py` (AMD GPU `D3D11 + h264_amf`, 720p default) + `lab/kit/reva_sfx.py` + `reva-qa` Critic gate.

---

## 11. Variation space

Topic-agnostic across story-driven history, absurd true stories (*Segment Zero* energy), engineering rivalries, science explainers, and serialized episodic Shorts.
