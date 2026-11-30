# Simple-Realistic Architectural Explainer — Style Blueprint

> Simple, slender physical geometry photographed under calibrated afternoon sunlight so real objects stay realistic and clean UI pills carry all teaching signals — cheap in tokens, crisp in shadow depth, zero cartoon outlines.

References (grammar only): architectural cutaway model explainers, civil/mechanical miniature sunlight renders. Never copy specific scripts, channels, brands, or assets.

## 1. Essence, and what it is not

- **Real objects stay real; UI carries the signal.** Concrete looks like stone, steel looks like brushed iron, pine looks like timber, olive meadow grass looks naturally sunlit. Teaching emphasis (right/wrong/dimensions) lives cleanly in floating pills, calipers, arrows, or subtle translucent X-ray shells.
- **Cheap-token simplicity, physical credibility.** Rely on accurate slender proportions, beveled edges, lightweight `256×256` low-contrast procedural textures, crisp PCF sun shadows, and 16-tap Depth Contact AO instead of multi-megabyte 4K textures or dense meshes.
- **Not a cartoon cel render:** zero black ink outlines (`outline: false, inkK: 0`), zero toy candy-red or neon-blue painted steel, zero radioactive neon grass.
- **Not a dusty dark cave or blown-out studio white:** outdoor daylight exposure stays calibrated (`sunK: 1.18, exposure: 0.86`) so warm stone retains grain without clipping to `#ffffff`.

## 2. Materials & rendering

- **Renderer pipeline:** `RevaCanvas.boot({ style: "simple-realistic", W, H })` — 2× SSAA offscreen color+depth targets, Pass 2 Normal buffer auto-skipped for ~35% speedup, 16-tap 2-ring Depth Contact AO (`aoStrength: 0.34, aoRadius: 11`), ACES Filmic (`exposure: 0.86`) + sRGB gamma.
- **Light rig:** Key sunlight `[24, 36, 18]` (`0xfff9ee`, `sunK: 1.18`, 2048px PCF shadow map `shadowRadius: 2.4`), cool skylight/earth bounce `hemi: [0xeff5fc, 0x7c7466, 0.36]`, subtle cool fill (`0xcfe2f5, fillK: 0.12`), PMREM daylight dome env. Track shadows to hero focus via `ctx.setCam(...)`.
- **Material library (`RevaPBR`):**
  - `createSimpleMat(hex, opts)` (auto sRGB→linear conversion — mandatory on all untextured materials).
  - `createStirrupSteelMaterial()` (`#6c655e` satin steel) & `createRebarMaterial()` (oxidized dark iron `#4c3b30` + low-amplitude ribs `0.042`).
  - `createConcreteSectionMaterial()` (`#cdc6bc` fine-fleck cut face) & `createCastConcreteMaterial()` (`#c8c4bc`).
  - `createConcreteCoverGlassMaterial()` (Fresnel sky-blue X-ray casing).
  - `createTimberFormworkMaterial()`, `createSoilCutawayMaterial()`, `buildCozyGrassDiorama()` (`#769c46` natural olive grass + tufts).

## 3. Colour logic

- **World palette:** muted natural daylight anchors — sky cyclorama `#b8cad8 → #dae4ec → #eef2f5`, grass `#769c46`, earth `#946b3f → #704d2a`, concrete `#cdc6bc`, iron `#4c3b30`, steel `#6c655e`, pine `#c7954f`.
- **UI semantic palette (HUD only):** Green `#12985d` (verified / pass spec), Blue `#248bf0` (measure / highlight / active chapter number), Red `#e13b33` (failure / alert), Neutral `#1e293b` / `#96989c` (context / muted label).
- **Ratio rule:** Keep 80%+ of visible pixels calm daylight world tones; bright UI hues occupy < 10% total frame area.

## 4. Type & subtitles

- **Top Chapter Pill (`#rc-header`):** white translucent rounded pill (`rgba(255,255,255,0.97)`) with blue circular index badge (`ctx.setHeader(n, title)`).
- **Bottom Caption Bar (`#rc-caption`):** dark high-contrast rounded bar (`rgba(24,28,34,0.92)`), short single-concept line (`ctx.setCaption(text)`).
- **3D-Tracked Tags & Calipers (`ctx.hud`):** 1–2 concise labels per beat (`tag`, `caliper`, `numBadge`), short nouns or metric specs (`4 cm`, `7,5 cm`). Always verify hold duration and frame padding with `readcheck` (`max(1.5s, chars/15 + 1.5s)`).

## 5. Motion quality

- **Smooth continuous camera paths:** `RevaMotion.camTrack(ctx, keys)` monotonic interpolation — never overshoot tight close-ups or jump cut mid-explanation.
- **Physical cause → effect animation:** every mechanical state transitions cleanly via `RevaMotion.ss` / `eio` / `spring` (`0° → 135°` bend, downward load deflection, moisture ingress, spacer lift) at 30 fps.
- **Micro-life:** keep slow subtle motion or breathing orbit so no 3D frame freezes like a PowerPoint slide while narration speaks.

## 6. Camera grammar

| Move | What it expresses | Can serve |
|---|---|---|
| Tight oblique macro close-up | Isolate one critical joint or flaw | Cold-open hook (0–6s); failure reveal |
| Elevated diorama orbit | Ground subject in real scale | Overview with worker & numbered pins |
| Off-diagonal top-3/4 slice dive | Separate depth of flush/parallel parts | Clear cover / thickness caliper (`4 cm`, `7,5 cm`) |
| Smooth lateral slide (`setCam`) | Direct A-vs-B comparison | Wrong vs Right side-by-side assemblies |
| Translucent X-ray push-in | Tie surface spec to hidden core | Internal reinforcement / conduit / valve seal |
| Calm hero pull-back | Resolution & confidence | Full assembly payoff before dark checklist |

## 7. Sound palette

- **Base bed:** very subtle outdoor morning/worksite air (near silence — never loud wind loops).
- **Foley (`reva_sfx.py` via `window.EV`):** clean muted UI `pop` on tag/caliper reveals, crisp `metal` / `clack` on part placements, grounded `thump` or `crack` on load failures, soft `whoosh` on X-ray/chapter transitions, clean `ding` on verified checkmarks.
- **Pacing:** leave at least 2 near-silent drops right before major failure or fix reveals; voice compressed cleanly near `-14 LUFS`.

## 8. Native moves

- **The Cutaway Slice:** cleanly section concrete, soil, or casing down to a lush diorama plinth to measure exact hidden clearances (`4 cm`, `7,5 cm`) with zero visual clutter.
- **The Fresnel X-Ray Morph:** transition solid outer concrete/metal housing into sky-blue Fresnel translucent glass so internal parts remain anchored in space.
- **The Mechanical Stress Turn:** apply visible deflection, widening cracks, and glowing UI callouts on real muted iron/concrete without resorting to fake painted meshes.

## 9. Pitfalls of the medium

- Turning `outline: true` or `inkK > 0` turns realistic steel/concrete back into cartoon doodles.
- Raising `sunK > 1.5` or `exposure > 1.0` clips warm concrete `#cdc6bc` to pure `#ffffff` whiteout.
- Forgetting `.convertSRGBToLinear()` (use `RevaPBR.createSimpleMat`) washes flat colors pale under ACES.
- Leaving `TubeGeometry` ends uncapped or chaining `parent.add(child).position.set(...)` shifts whole assemblies unexpectedly.
- Pushing close-up slabs past viewport edges or behind `#rc-header` (`y < 230px`).

## 10. Engine & kit primitives

- Runtime: [`lab/kit/threejs_canvas.js`](../../../lab/kit/threejs_canvas.js) (`RevaCanvas.boot({ style: "simple-realistic" })`), [`lab/kit/threejs_pbr_materials.js`](../../../lab/kit/threejs_pbr_materials.js) (`RevaPBR`), [`lab/kit/threejs_schematic.js`](../../../lab/kit/threejs_schematic.js) (`RevaCAD`), [`lab/kit/reva_motion.js`](../../../lab/kit/reva_motion.js) (`RevaMotion`).
- Render & QA: `python lab/kit/reva_render.py still|video|readcheck|events|sheet|qa-video` + `python lab/kit/reva_sfx.py render`.

## 11. Variation space

Adaptable to construction, mechanical valves, plumbing, batteries, solar roofs, geology, medical devices, and logistics explainers. Swap diorama base (grass/soil plinth vs clean indoor studio floor), vary 6-act structure per `DIRECTOR.md` (`failure-first`, `inside-out`, `comparison-split`), and tune semantic UI language without breaking world realism.
