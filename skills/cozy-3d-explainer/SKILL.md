---
name: cozy-3d-explainer
description: "Topic-agnostic Simple-Realistic Architectural 3D Explainer style guide, video direction, and strict DO/DON'T rulebook built on REVA's Three.js WebGL kit (threejs_canvas.js RevaCanvas + threejs_pbr_materials.js RevaPBR). Use whenever building ANY 3D educational or engineering explainer video (construction, engines, plumbing, solar, electronics, physics, biology, architecture, or machines) that needs simple cheap-token geometry with realistic daylight shading, 16-tap Depth Contact AO, true muted real-world materials (zero cartoon ink outlines or toy colors), clean continuous camera direction, and minimal 3D-tracked HUD callouts."
---

# Simple-Realistic 3D Explainer — Style, Direction & DO/DON'T Guide (`threejs-webgl`)

**For narrated episodes** — Read [the writing guide](../../studio/SCRIPTING.md) and run `python reva.py brief projects/<slug>` before drafting. The agent selects an original angle, maps claims to sources, and writes toward a concrete payoff. Check the opening and ending against the brief before TTS. Never force a speech pattern for points.

This skill defines the **complete, topic-agnostic aesthetic, directorial taste, DO/DON'T guardrails, lighting, camera grammar, material palette, and HUD rules** for procedural Three.js (`three.min.js`) explainer videos.

**Core principle:** *Simple geometry + true real-world proportions + calibrated physical daylight = looks expensive and realistic while staying cheap in tokens and fast to render.*

**Studio Architecture:**
- **Studio guides:** [`studio/DIRECTOR.md`](../../studio/DIRECTOR.md) (Sound -> Rhythm -> Camera -> Directing, `TREATMENT.md`, 3 candidate structures, anti-clone guard), [`studio/TECHNIQUE.md`](../../studio/TECHNIQUE.md) (`window.DUR`/`render`/`EV`/`TEXTS` contract), and [`studio/MY-STYLES.md`](../../studio/MY-STYLES.md) (customization tiers + learning a new style from a reference study).
- **The style:** [`studio/styles/simple-realistic/STYLE.md`](../../studio/styles/simple-realistic/STYLE.md) — the one measured style (`RevaCanvas.boot()` default). Reference videos are **calibration tests**, not something to clone: the goal is to reproduce the *style* on any new topic.
- **Never invent new styles.** Only add one when the user explicitly asks, learned from a real reference inside `studio/styles/sandbox/` (`python reva_lab.py styles init <slug> --sandbox --from-study <study>`). Keep 3D projects strictly isolated from 2D channel kits/sprites/meme SFX via `project.json` + `python reva.py gate projects/<slug> --stage style`.

**Core runtime stack (auto-staged into every `threejs-webgl` bench):**
- [`lab/kit/threejs_canvas.js`](../../lab/kit/threejs_canvas.js) (`RevaCanvas`) — self-contained 2× SSAA architectural renderer, `simple-realistic` preset (`RevaCanvas.STYLES`, `registerStyle` for future approved styles), 16-tap Depth Contact AO (`aoStrength: 0.34`), optional 24-tap Physical DoF + Tilt-Shift band (`setDof`, `setTiltBand`), `setCam` / `setSunAzimuth`, ACES Filmic (`exposure: 0.86`) + sRGB, olive-meadow grass diorama, and auto `window.TEXTS` (`getTexts()`). **Cartoon ink is OFF by default (`outline: false`)**.
- [`lab/kit/reva_motion.js`](../../lab/kit/reva_motion.js) (`RevaMotion`) — Fritsch-Carlson monotone cubic splines (`monotone`, `track`, `camTrack`), stepped diorama clocks (`stepTime`), deterministic PRNG (`mulberry32`), and `createTimeline(dur)` wiring `window.DUR`/`EV`/`render`/`renderAt`/`READY`.
- [`lab/kit/threejs_pbr_materials.js`](../../lab/kit/threejs_pbr_materials.js) (`RevaPBR`) — lightweight `256×256` calibrated realistic materials (`createSimpleMat`, dark oxidized iron, raw brushed steel, fine-fleck cut/cast concrete, golden-pine wood, layered clay earth, beveled boxes, Fresnel translucent X-ray shells, scale worker).
- [`lab/kit/threejs_schematic.js`](../../lab/kit/threejs_schematic.js) (`RevaCAD`) — structural geometry builders (`buildStirrup135`, `buildStirrup90`, `buildFailingHoop90`, `buildFilletHookBar`) with solid capped ends.
- [`lab/kit/reva_render.py`](../../lab/kit/reva_render.py) & [`lab/kit/reva_sfx.py`](../../lab/kit/reva_sfx.py) — zero-dependency persistent Edge/Chrome CDP renderer (`still`, `video`, `sheet`, `events`, `readcheck`, `qa-video`) and procedural 48 kHz stereo foley driven directly from `window.EV`.

---

## 1. Visual Aesthetic Philosophy ("Simple Geometry, Real Light, True Materials")

- **Realistic, Not Cartoon Toy:** Real-world educational 3D explainers look credible because **objects look like real physical miniatures under real afternoon sunlight** — NOT flat neon clay with thick black comic outlines.
- **Cheap-Token Simplicity:** Realism does **not** require 4K textures or 100k-polygon meshes. Simple primitives (cylinders, beveled boxes, clean tubes) with **accurate slender proportions**, subtle `256×256` low-contrast surface grain, and crisp directional shadows read immediately as photorealistic.
- **"Real Objects Stay Real — UI Carries the Signal":** Keep physical materials muted and authentic (oxidized dark iron, satin grey steel, warm stone concrete, golden pine wood, olive grass, layered brown clay). Put bright semantic colors (`blue`, `green`, `red`) **exclusively** in crisp minimal UI pills, dimension calipers, force arrows, or subtle translucent X-ray shells — **never** paint real steel candy red or bright blue just to say "wrong/right."
- **Fresnel Cutaways & Architectural Slices:** Reveal hidden interiors either with a **clean flush-cut section slice** (like an architectural cross-section resting on earth) OR a **Fresnel translucent glass casing** (`createConcreteCoverGlassMaterial`) so interior parts stay crisp in full context.

---

## 2. Explainer Video Direction & Taste (What Makes an Explainer Great)

Follow these 6 directorial rules before writing any scene code:

1. **One Idea Per Shot (Ruthless Visual Clarity):** Every beat visually proves **one** claim from the voiceover. If narration explains *4 cm cover*, show ONLY the clean top-down concrete slice, stirrup, and a single `4 cm` caliper — nothing else fighting for attention.
2. **Earn Attention in 0–6s (Cold-Open Visual Proof):** Open directly on the concrete failure or counter-intuitive detail in tight close-up (e.g., an unanchored `90°` corner hook casting sharp sunlight shadows, then opening under load) — never open on a slow logo or wall of text.
3. **Anchor Human Scale Early:** In the overview (`6–15s`), orbit out to the whole assembly grounded on a clean grass/earth diorama slice with a minimalist scale figure (`buildWorkerFigure`) or familiar reference object, then drop tiny numbered pins `(1)…(N)` showing where every rule lives in 3D space.
4. **Animate Causality, Not Slide Decks:** Never cut between static 3D stills while narration talks. Glide the camera smoothly (`setCam` interpolated as a pure function of `t`), and animate the physical cause → effect (`bend 0° → 135°`, `load → sway → bending moment`, `spacer snaps in → cover pours up`, `moisture enters → rust expands → cover lifts`).
5. **Generous Breathing Room (Mobile 9:16 Rule):** Keep the hero assembly centered inside the **middle 55% of the vertical frame** (`y ∈ [280, 1520]`) with clean sky or lawn margin around all 4 edges. Leave **80%+ of the pixels completely unobstructed** by UI.
6. **Clean Narrative Arc (6 Acts):**
   - **Act 0A (Hook):** Tight close-up of the myth/mistake and consequence.
   - **Act 0B (Overview):** Whole assembly on grounded diorama + scale reference + numbered rule pins.
   - **Acts 1..N (Numbered Rules):** For each rule: *Close-up Mechanism → 3D-Tracked Caliper Spec → Wrong-vs-Right Contrast*.
   - **Cutaway / X-Ray Payoff:** Translucent Fresnel casing tying surface specs to hidden internal forces.
   - **Full Assembly Payoff:** Calm orbit around the completed correct model in daylight.
   - **Dark Summary Checklist (`3–4s`):** Dim the 3D scene (`rgba(16, 20, 26, 0.90)`) and check off each numbered rule cleanly.

---

## 3. Strict DO & DON'T Rulebook (Proven Visual Guardrails)

Every rule below prevents a real visual failure verified in side-by-side lookdev comparisons:

### A. Lighting, Shadows & Post-Processing
| ✅ DO | ❌ DON'T |
|---|---|
| Use `RevaCanvas.boot()` defaults: **zero cartoon ink (`outline: false`, `inkK: 0`)**, calibrated afternoon sun (`sunK: 1.18`, `sunDir: [24, 36, 18]`), `hemi: 0.36`, `exposure: 0.86`, subtle 16-tap Contact AO (`aoStrength: 0.34`). | **DON'T** turn on heavy black cartoon ink outlines (`inkK: 0.54`) on realistic materials — it flattens metal and concrete into comic doodles. |
| Keep tight PCF shadows (`shadowRadius: 2.4`, `shadowExtent: 4.5–8.5` tracked via `ctx.setCam()` / `ctx.shadowAt()`) so rods and beams cast crisp diagonal shadows across grass and concrete. | **DON'T** overexpose daylight (`sunK > 1.5` + `exposure > 1.0`) — it clips warm concrete to pure `#ffffff`, erases aggregate texture, and turns steel chalk-white. |
| Add soft grounded contact AO (`makeAoDisc` / `makeStirrupAoShadow` at `0.22–0.28`) right where metal sits on cut concrete. | **DON'T** forget `.convertSRGBToLinear()` (use `RevaPBR.createSimpleMat(hex)` for every solid color) or untextured surfaces will wash out pale under ACES. |

### B. Color Restraint & Material Taste
| ✅ DO | ❌ DON'T |
|---|---|
| Keep real steel **real steel**: dark oxidized iron (`#4c3b30`, `metalness: 0.36, roughness: 0.46`) and brushed mild steel (`#6c655e`, `metalness: 0.46, roughness: 0.36`). Signal errors via UI pills/arrows or subtle stress overlays. | **DON'T** paint real structural bars neon candy-red, school-bus orange, Fisher-Price blue, or Playmobil green — it instantly destroys realism. |
| Use **subtle, low-contrast `256×256` procedural grain**: warm cement concrete (`#cdc6bc`) with small muted stone flecks, smooth layered brown clay (`#946b3f → #704d2a`), warm golden pine (`#c7954f`), and natural olive meadow grass (`#769c46`). | **DON'T** use giant high-contrast Voronoi mosaic tiles on concrete (looks like bathroom tile), white polka-dot ovals in soil (looks like baked beans), or radioactive neon-lime grass (`#9fcc70`). |
| Keep material contrast **gentle inside a surface** so shape, bevel highlights, and real shadows read first. | **DON'T** author 1024px high-frequency noisy textures that waste tokens, slow SwiftShader renders, and shimmer on motion. |

### C. 3D Structure, Anatomy & Proportions
| ✅ DO | ❌ DON'T |
|---|---|
| Use **true slender real-world proportions** (e.g. slim bars `r ≈ 0.044–0.058` on `c ≈ 0.34–0.42` cages; clean `4 cm` / `7,5 cm` cover ratios). | **DON'T** make chunky DUPLO-toy proportions (fat tree-trunk rods, huge bloated rubber hoops, or thick blocky toys). |
| Keep **anatomically faithful shapes**: `90°` hooks wrap tightly around the corner bar and lie **parallel along the side faces** (`buildStirrup90`); cross-section bars are **cut flush** (`+0.05–0.12`) with the cut face; subtle rebar ribs (`amp = 0.042`). | **DON'T** draw `90°` hooks as crossed chopsticks poking into empty air, **DON'T** stick tall brown cigar rods `1.5m` up out of a top-down cross-section, and **DON'T** over-displace rebar ribs (`amp > 0.08`) into lumpy worms. |
| **Always cap open tube/cylinder ends** with oriented matte discs and use `buildBeveledBox` on visible edges (formwork clamps, spacers, casings). | **DON'T** leave open hollow `TubeGeometry` ends visible to the camera, and **DON'T** chain `parent.add(mesh).position.set(...)` (`Group.add` returns `parent`, moving the entire group!). |

### D. Camera, Composition, HUD & Token Efficiency
| ✅ DO | ❌ DON'T |
|---|---|
| Give cross-sections and dioramas **generous lawn/sky margin on all 4 sides**; angle close-ups slightly off-diagonal so parallel bars separate cleanly and diagonal shadows read. | **DON'T** zoom so tight that slabs bleed off all 4 screen edges or push hero tops behind the chapter pill (`y < 230px`). |
| Limit each beat to **1–2 crisp short tags/calipers** (`4 cm`, `7,5 cm`, `selimut beton`, `tanah`). Use the clean white top chapter pill (`#rc-header`) and bottom dark caption pill only. | **DON'T** stack dense multi-line paragraphs, dark technical sub-bars under the header pill, or 6 colliding boxes over the hero model. |
| Build multi-act films with **lazy per-act builders** (`getAct(name, fn)`) and shared cached materials so single-frame still verification renders in ~2s and scripts stay compact and low-token. | **DON'T** eagerly instantiate all 14 acts and duplicate `512px` textures at page boot when only 1 act is visible per frame. |

---

## 4. Calibrated Daylight & Cross-Domain Kit Reference

Call `RevaCanvas.boot({ W: 1080, H: 1920 })` — these Simple-Realistic defaults are already active automatically:

| Layer / Parameter | Default Value | Purpose |
|---|---|---|
| Key Sunlight (`sunDir`, `sunK`) | `[24, 36, 18]`, `1.18` | Warm ~45° sunlight casting crisp grounded shadows |
| Skylight + Bounce (`hemi`, `fillK`) | `[0xeff5fc, 0x7c7466, 0.36]`, `0.12` | Clean cool sky + warm earth fill without flat washout |
| Shadow Map (`shadowMap`, `shadowRadius`) | `2048`, `2.4` | Sharp natural sun shadows on thin rods/pipes/clamps |
| 16-Tap Depth Contact AO | `aoStrength: 0.34`, `aoRadius: 11.0` | Realistic crevice darkening under bars, joints & seams |
| Outline Ink Pass | `outline: false`, `inkK: 0.0` | Skips Normal pass (~35% faster); pure physical shading |
| Tone Mapping | ACES Filmic (`exposure: 0.86`) + sRGB | Rich filmic midtones, real specular highlights, zero blowout |

**Cross-Domain Material & Prop Reuse (`RevaPBR` / `RevaCanvas`):**

| Universal Need | Reuse Directly From Kit | Adapt To Any Topic Via... |
|---|---|---|
| Solid matte/satin part | `RevaPBR.createSimpleMat(hex, { roughness, metalness })` | Plastics, ceramics, painted housings, rubber seals |
| Machined metal rod / pipe | `RevaPBR.createStirrupSteelMaterial({ rgb, roughness })` | Pistons, copper/steel pipes, rails, shafts, coils |
| Translucent X-ray casing | `RevaPBR.createConcreteCoverGlassMaterial({ color, rimColor })` | Glass tanks, water jackets, ducts, lungs, casings |
| Warm timber / enclosure | `RevaPBR.createTimberFormworkMaterial({ tone })` | Formwork, furniture, acoustic boxes, crates |
| Stone / concrete slice | `RevaPBR.createConcreteSectionMaterial()` / `createCastConcreteMaterial()` | Foundations, slabs, rock strata, ceramic tiles |
| Earth / terrain slice | `buildCozyGrassDiorama(...)` + `createSoilCutawayMaterial()` | Yards, geology, agriculture, buried utilities |
| Beveled prop / debris | `buildBeveledBox(...)` / `buildFracturedChunk(...)` | Clamps, spacers, enclosures, spall shards, rocks |
| Scale reference | `RevaPBR.buildWorkerFigure({ scale })` | Architecture, machines, ergonomics, safety |

---

## 5. Audio, Pacing & Two-Step Verification Workflow

- **Treatment & Beat Grid First (`studio/DIRECTOR.md`):** Author `TREATMENT.md` (3 candidate structures, chosen arc, shot list with *why*, beat table, sound table) before scene code.
- **Audio & SFX Balance (`reva_sfx.py`):** Emit hits via `RevaMotion.createTimeline(dur).ev(t, type)` -> `python lab/kit/reva_render.py events ...` -> `python lab/kit/reva_sfx.py render ...` for 0 ms sync (`pop`, `click`, `clack`, `metal`, `crack`, `whoosh`, `thump`, `ding`), leave at least 2 real silences, use J/L-cuts, and master near **`-14 LUFS`** (`peak <= -0.6 dBTP`).
- **Step 1 (Compare First + `readcheck` — Never Render Full Blind):** Capture keyframe stills fast via `python lab/kit/reva_render.py still ... --at ...` + `sheet`, verify text readability via `python lab/kit/reva_render.py readcheck ...`, and compare side-by-side (`reva-code compare`) for exposure, proportion truth, grass/sky margins, and zero HUD overlap.
- **Step 2 (Full Render After Approval + `qa-video`):** Only after keyframe comparisons pass visual QA (`8.5+/10`), run `python lab/kit/reva_render.py video ...` (`--grain 0` for this clean daylight style) followed by `qa-video`.

---

## 6. Minimal Low-Token Starter Boilerplate (~50 Lines)

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <script src="./three.min.js"></script>
  <script src="./threejs_schematic.js"></script>
  <script src="./threejs_pbr_materials.js"></script>
  <script src="./reva_motion.js"></script>
  <script src="./threejs_canvas.js"></script>
</head>
<body>
  <script>
    const ctx = RevaCanvas.boot({ style: "simple-realistic", W: 1080, H: 1920 });
    const { scene, hud, setCam, buildCozyGrassDiorama, markNoInk } = ctx;
    const tl = RevaMotion.createTimeline(6.0);
    tl.ev(0.8, "pop", { pan: 0.1 });

    // 1. Grounded natural olive-meadow diorama (or clean studio plinth)
    scene.add(buildCozyGrassDiorama(1.1, null, { size: 16, tuftCount: 190 }));

    // 2. Simple, slender realistic hero assembly (zero neon colors, zero cartoon ink)
    const steelMat = RevaPBR.createStirrupSteelMaterial();
    const housingMat = RevaPBR.createConcreteCoverGlassMaterial({ color: 0x5aa4d8 });
    const plinth = RevaPBR.buildBeveledBox(2.0, 0.22, 2.0, 0.02, RevaPBR.createCastConcreteMaterial());
    plinth.position.y = 0.11; scene.add(plinth);

    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 3.0, 24), steelMat);
    shaft.position.y = 1.72; shaft.castShadow = true; shaft.receiveShadow = true; scene.add(shaft);

    const shell = new THREE.Mesh(new THREE.BoxGeometry(1.1, 2.8, 1.1), housingMat);
    shell.position.y = 1.62; shell.renderOrder = 4; markNoInk(shell, true); scene.add(shell);

    const cam = RevaMotion.camTrack(ctx, [
      [0, [3.6, 3.4, 4.4, 0, 1.5, 0, 30, 5.0]],
      [6, [4.2, 3.8, 3.6, 0, 1.5, 0, 28, 5.0]],
    ]);

    // 3. Pure-function timestamp animation + 1-2 clean 3D-tracked callouts
    tl.bind(function (t) {
      hud.clear();
      ctx.setHeader(1, "How Check Valves Seal");
      ctx.setCaption("Back-pressure locks the inner shaft shut.");
      cam(t);

      hud.tag(RevaCAD.V(0.12, 2.1, 0), "steel shaft", "blue", 125, -45, true);
      hud.caliper(RevaCAD.V(-0.55, 0.24, 0.56), RevaCAD.V(0.55, 0.24, 0.56), "clear W", "green", "#16985c", 0, 22, 0, 34);
      ctx.render();
    });
    window.render(ctx.tInit);
  </script>
</body>
</html>
```

---

## 5. REVA v2 Autonomous Anti-Slop & Dual-Critic Gate

Before rendering any full 3D explainer MP4, run REVA's non-blocking autonomous gates:
1. Run `python reva.py gate <proj> --stage script --format documentary`.
2. **Visual & Mobile QC:** `python lab/kit/reva_render.py qc <scene_dir> --at <director_beats> --size 1080x1920` (checks perf, text bounds, `mobile_sheet.jpg`, alive motion, and clutter).
3. **Dual Critics (`skills/reva-qa/SKILL.md`):** Technical Critic A (`TREATMENT.md` vs `qc_sheet.jpg`) + Blind Hostile Viewer & YPP Policy Critic B (NO `TREATMENT.md` excuses).
4. **Post-Finish Review Board:** `python reva.py gate <proj> --stage final --commit-memory` updates `<proj>/qc/review_board.html` for non-blocking post-finish inspection.
