---
name: reva-github-skills
description: Verified GitHub 2D & 3D video-making skills, libraries, shaders/VFX, Blender/AI-to-3D tools, and agent SKILL.md reference radar (`lab/github_video_skills.json` + `reva lab radar`). Consult BEFORE guessing engines, 3D VFX, cutaway methods, 2D motion rigs, or building new 2D/3D styles in REVA.
---

# REVA GitHub Video Skills Radar (2D & 3D Reference)

**Stop guessing tools and visual techniques.** REVA maintains a verified catalog of 50+ high-signal GitHub repositories and distilled craft principles in `lab/github_video_skills.json`, cleanly separated into **2D**, **3D**, and **Hybrid** production domains.

Always query the radar before starting a new video style, engineering cutaway, 3D VFX shot, or 2D motion graphics system:

```powershell
# Browse all verified repos grouped by 2D / 3D / Hybrid
python reva.py lab radar

# Filter strictly by 2D or 3D
python reva.py lab radar --dim 2d
python reva.py lab radar --dim 3d
python reva.py lab radar --priority adopt-now

# Search by visual problem or technique
python reva.py lab radar cutaway
python reva.py lab radar particles
python reva.py lab radar clouds
python reva.py lab radar lipsync
python reva.py lab radar pathtracer
python reva.py lab radar splat

# Inspect full techniques, solves, and install/CDN for one repo
python reva.py lab radar --show three-bvh-csg

# Print the distilled Universal, Anti-Slop 2D, and Anti-Slop 3D laws
python reva.py lab radar --laws
```

---

## Quick Decision Matrix: "I Need X -> Use Proven GitHub Repo Y"

### 1. 2D Video & Motion Graphics (Zero-Slop Craft)
| Visual Need | Proven GitHub Repo | Core Technique |
|---|---|---|
| Kill PowerPoint slide fades in HTML/SVG video | `roedyrustam/cinematic-motion-engine` | Unified `#world` spatial camera rig (`into -> settle -> look -> home`), `camThrough` Z-portals, trauma shake, SVG directional motion blur, 8 Mechanical Anti-PPT Laws |
| Rich non-slop visual styles in code (99 styles) | `lemomo-ai/lemo-opuscar` | 15 style families (risograph, halftone dossier, ink wash, papercut, cyanotype, telestrator, whiteboard, visual investigation) + `DIRECTOR.md` benchmark-first workflow |
| High-taste easing & UI/HUD timing | `emilkowalski/skills` + `greensock/GSAP` | `ease-out` enters, snappy exits, spring physics, paused master `gsap.timeline().seek(t)` |
| 2D articulated cartoon puppets + lip-sync | `roedyrustam/cinematic-motion-engine` / `rive-app/rive-wasm` | SVG joint proxies `J(el, tx, ty)` + Whisper 10-viseme syllable lip-sync (or `.riv` vector bone state machines) |
| Technical architecture & code explainers | `motion-canvas/motion-canvas` / `midrender/revideo` | TypeScript generator timelines (`yield* all/chain`) + reactive signals keeping arrows/labels glued |
| Math, physics, equations, algorithms | `ManimCommunity/manim` (+ `vumichien/manim-skill`) | Exact LaTeX/geometry morphs (`TransformMatchingTex`), vector fields, 4-role QC workflow |
| Hand-drawn / editorial / whiteboard warmth | `rough-stuff/rough` | Seeded hachure/cross-hatch sketchy SVG/Canvas strokes (zero sterile corporate vectors) |
| Data-driven charts & Vox-style 3D terrain maps | `d3/d3` + `maplibre/maplibre-gl-js` + `visgl/deck.gl` | Real lat/lon vector maps, DEM 3D terrain extrusion, animated glowing GeoJSON/TripsLayer arcs |
| Frame-exact HTML/React batch video & captions | `heygen-com/hyperframes` / `remotion-dev/remotion` (+ `remotion-dev/skills`) | Paused seekable timeline (`hf-seek` / `useCurrentFrame()`), Whisper captions, parameterized templates |
| Dense 2D particles, glows, CRT/halftone FX | `pixijs/pixijs` | WebGL2/WebGPU 2D sprite & filter pipeline where DOM/SVG bottlenecks |

### 2. 3D Video, Three.js WebGPU/TSL & VFX (Upgrading `3d/blender-webgpu-25d`)
| Visual Need | Proven GitHub Repo | Core Technique |
|---|---|---|
| Modern Three.js r185–r187 WebGPU + TSL mastery | `linegel/threejs-complete-set-of-skill` + `dgreenheck/webgpu-claude-skill` + `CloudAI-X/threejs-skills` | `WebGPURenderer`, `RenderPipeline` (`gtao`, `dof`, `bloom`, `AgX`), `HDRLoader`, `Timer`, TSL node shaders & compute buffers |
| Real lighting taste, PBR materials, temporal AA | `scottstts/Threejs-Awesome-Graphics-Agent-Skills` | Single-sun physical ratio, sun-stripped HDRI fill, TSL triplanar whiteout normals, specular AA, POM, mandatory no-post baseline |
| Real 3D cutaway slicing (tanks, engines, buildings) | `gkjohnson/three-bvh-csg` | Fast BVH 3D Boolean `SUBTRACTION` with solid cross-section cap materials (never ugly hollow clipping planes!) |
| Fire, smoke, sparks, exhaust plumes, trails | `Alchemist0823/three.quarks` / `mustache-dev/Three-VFX` | GPU instanced/compute particles, ribbons, sub-emitters, Bezier lifetime curves, deterministic `.update(dt)` |
| Realistic sky, horizon haze & volumetric clouds | `takram-design-engineering/three-geospatial` (+ `linegel` cloud skills) | Physically based Rayleigh/Mie atmospheric scattering + raymarched volumetric clouds |
| Realistic procedural trees & foliage | `dgreenheck/ez-tree` | Seeded parametric branching + bark/leaf cards (no lollipop cones/spheres) |
| Photorealistic Cycles-grade hero shots in browser | `gkjohnson/three-gpu-pathtracer` | Multi-bounce GPU path tracing accumulated per video frame (32–128 SPP) |
| Photoreal real-world backdrops inside Three.js | `sparkjsdev/spark` + `playcanvas/supersplat` | 3D Gaussian Splatting (`.ply`/`.spz`) composited natively with Three.js meshes & 2.5D characters |
| Detailed hero 3D models (never boxy primitives!) | `ahujasid/mcp-for-blender` + `Tencent-Hunyuan/Hunyuan3D-2` / `microsoft/TRELLIS` + `donmccurdy/glTF-Transform` | Author in Blender MCP or Image-to-3D GLB -> optimize with `gltf-transform` -> load in WebGPU |
| Procedural 3D object sculpting when no GLB exists | `img2threejs/img2threejs` | 8-stage vision-gated loop (`blockout -> structural -> form -> material -> surface -> lighting -> interaction -> optimization`) |
| 3D character animation, 12 principles & lip-sync | `matinsizen/ai-3d-animator-skill` + `pixiv/three-vrm` + `met4citizen/TalkingHead` | Pure seekable time functions with anticipation/squash-stretch/arcs + VRM humanoid rigs & viseme lip-sync |
| Real rigid-body, vehicle suspension & fluid physics | `dimforge/rapier` / `jrouwe/JoltPhysics.js` / `Genesis-Embodied-AI/genesis-world` | Fixed-dt deterministic collisions, tracked tank suspension (`JoltPhysics.js`), or GPU fluid/MPM sims (`Genesis`) |
| Visual cinematic camera curve editing | `theatre-js/theatre` | Interactive Bezier graph editor exporting deterministic `state.json` |

---

## Mandatory Pre-Production Check

Before building any new REVA video or new `studio/styles/<2d|3d>/<slug>/STYLE.md`:
1. Run `python reva.py lab styles list` to check approved styles (`3d/blender-webgpu-25d` is currently the approved 3D baseline; 2D has no approved style yet).
2. Run `python reva.py lab radar --dim <2d|3d> "<topic/effect>"` to pick proven GitHub libraries & techniques instead of improvising.
3. Run `python reva.py lab radar --laws` and obey the Anti-Slop laws in `TREATMENT.md` and QA review.
4. Any new style saved under `studio/styles/` must still pass the user's **`3 Pictures + 1 Video`** showcase gate (`reva lab styles showcase`) and explicit user approval (`reva lab styles approve`).
