---
name: blender-threejs-25d
description: Build or improve Three.js WebGPU explainers, Shorts, and live camera viewers that combine Blender GLB worlds with flat 2.5D characters. Use for reference-led scene adaptation, vehicle and environment design, cast staging, camera work, and verification of this pipeline.
---

# Blender GLB and Three.js WebGPU with 2.5D characters

When creating narration for a REVA episode, read [the writing guide](../../studio/SCRIPTING.md) before outlining. Run `python reva.py brief projects/<slug>`, develop the question, evidence and payoff, then draft the narration. Run `python reva.py gate projects/<slug> --stage script` before TTS. The agent handles both steps. Personal review stays outside the pipeline. Skip these steps for silent work and reference analysis.

> **Style Isolation Boundary:** Run `python reva.py focus blender-webgpu-25d` + `python reva.py styles inspect blender-webgpu-25d` when working on this style, pin 3D projects via `python reva.py project lock projects/<slug> --style blender-webgpu-25d`, and read mix/video settings strictly from `studio/styles/3d/blender-webgpu-25d/style.json`. Never browse unrelated styles or import 2D channel kits, sprites, or meme SFX (`allow_meme_sfx: false`). Verify via `python reva.py gate projects/<slug> --stage style`.

## Read the reference and set the scope

- When a video defines the scene, sample across the timeline from opening to ending. Review the relevant passages in sequence for movement, reaction shots, and cuts. Check subtitles or dialogue when they carry a requirement the picture alone cannot resolve. State which parts you sampled or watched and which audio you assessed.
- Identify what must be visible in the requested shots. Record who or what appears, where they go, how they move, and any stated count or scale. A close-up can conceal a full assembly that the wide shot or narration establishes. In the railway study, the reference calls out forty cars in the overhead race sequence. Treat that count as specific to the study.
- Identify the live viewer and the export entry point before editing. Verify the surface the user will actually use. If both are in scope, check both because the viewer and the export can use different models, cameras, and timing.

## Build and stage the scene

### Geometry and route

- Check the silhouette and proportions of hero assets in a wide view and a close-up before spending time on textures. If the cab, roof, boiler, or running gear has the wrong shape, revise the geometry and preserve its attachment points and motion.
- Build the whole assembly when the brief or reference calls for one. For a train or convoy, verify the coupled units, their count, and their spacing throughout the move. On varying grades, sample the route beneath the trucks and derive height and pitch per car. Batch repeated geometry where it helps preview performance.
- Check both ends of the route for clearance around scenery and adjacent vehicles. When different story phases share the same track or space, make their visibility explicit so the assemblies can occupy it without overlaps. Include a wide shot that shows the full assembly when its scale matters.
- Use a connected world for free flight, visible travel between adjoining locations, and continuous camera moves. If the brief permits cuts, use separate establishing, action, and reaction shots in that same world. When extending an imported terrain, join to its actual boundary vertices and blend the materials near the join. Check the widest angle for visible gaps and exposed terrain edges.
- Prefer shared instances of suitable existing props, including licensed asset-library models when relevant. For scenery with alpha cards, put the broad lighting variation into the texture and avoid casting shadows from dense ground scatter when they add little detail.

### GLB materials and lighting

- Bake Blender's world-scale box projection into explicit mesh UVs with `apply_box_uv(obj, tile_m)`. Preserve dedicated UVs on decals, signs, and leaf cards. Convert curves to meshes before writing the GLB.
- Route the diffuse texture to Principled Base Color, the Non-Color roughness texture directly to Roughness, and the OpenGL normal texture through a Normal Map node. Bake color or roughness remaps into the texture when the glTF exporter cannot represent the shader graph. Preserve the imported maps when tuning materials in Three.js. Replacement geometry and terrain shaders can own their materials.
- If a glTF foliage material arrives as alpha blend and you switch it to alpha cutout, set `transparent = false`, `alphaTest`, `depthWrite = true`, and `needsUpdate = true`.
- Start with a directional key and a gentle sky fill. Keep fog far enough back to read the important subjects, including the far end of a wide shot. Add bloom selectively to peak highlights. Narrow the directional shadow camera around the subject for close-up detail and relax it for wide shots.
- [presets.json](presets.json) holds the pinned Three.js import map and starting values for WebGPU, AgX, daylight, overcast, and TSL post-processing. Tune focus, fog, and exposure to the scene and camera distance.

### 2.5D cast and occlusion

- **Always face the camera on ONE clean plane (the core 2.5D rule):** Use a **single crisp unlit plane** (`MeshBasicMaterial`, `transparent: true`, `alphaTest: 0.14`, `side: THREE.DoubleSide`) — **never** add dark back-extrusion slab slices, and **never** lock cab characters flat to the wall (`rotation.y = 0`). Rotate open characters and wide-window characters around world Y (`obj.lookAt(camPos.x, worldPos.y, camPos.z)`), and use gentle yaw-clamped camera-tracking (`±24°`) inside narrow windows so every character stays round and camera-facing without clipping pillars or poking outside walls.
- **Keep the drawing simplified & bold, with simple live animation:** Draw each character on a live `512×512` `CanvasTexture` using clean bold-ink flat cartoon shapes and simple readable motion every frame: periodic eye blinking, directional pupil gaze, simple expression morphs (`calm`, `deadpan`, `smirk`, `smug`, `panic`), lip-synced talking mouth, gentle breathing bob, and clear prop/limb actions (rocking prop, cab lever pull, pointing/waving hands, ear/whisker flicks).
- **Derive exact CAD placement from the 3D geometry — NEVER paste a character outside a vehicle wall:**
  - **Standing on a surface/boiler:** Read the exact surface height (`centerY + radius`), place at the clear deck centerline (`z = 0`, clear of domes/fixtures), and draw boots flush with the bottom edge of the billboard (`y ≈ 504/512`) so feet plant solidly without floating or straddling.
  - **Inside a wide cab window (`width >= 1.2m`):** Place physically **inside** the hollow cab interior (`sideOffset = wallZ - 0.42`, centered on the window `x`, bottom `~0.10m` below sill `y`) so the real 3D sill and cab frame naturally occlude the lower torso while the character faces the camera.
  - **Inside a narrow cab window (`width ~ 0.6m`):** Place just behind the inner wall face (`sideOffset = wallZ - 0.14`, centered on the window `x`, bottom `~0.10m` below sill `y`) with `±24°` camera-facing yaw clamp and keep close-up cameras within `~0.5m` of perpendicular so the front pillar never hides the face.
  - **Inside an open vessel/dome (e.g., sand dome):** Center at the opening (`z = 0`) so the real 3D front rim naturally occludes the lower body while the billboard tracks the camera.
- **Verify close-up motion stills before any full render:** Always snap close-up pairs (`t` and `t + 0.7s`) across standing, wide-cab, narrow-cab, and prop-in-dome characters to prove zero floating, zero wall poke-through, clean sill occlusion, and visible eye/mouth/prop animation.

## Check the result

1. Play through the requested shots at the delivery aspect ratio in a real viewport. Check subject scale, camera continuity, character visibility, and the full assembly in the wide shot. If the user will work in the live camera, exercise the relevant controls and at least one orbit or landmark view.
2. Check the WebGPU canvas after load and after resizing. A resize during asset loading can leave the renderer with the old dimensions. Apply the resize handler after initialization as well as on window resize, and verify the canvas buffer against the viewport and pixel ratio.
3. Use programmatic checks for counts, motion, and route fit alongside visual checks for framing and occlusion. For a video deliverable, run the autonomous REVA v2 Anti-Slop gates (`python reva.py gate <proj> --stage script|audio|visual|final` + `reva_render.py qc` with `mobile_sheet.jpg` + Dual Critics from `skills/reva-qa/SKILL.md`), check the requested beats in the actual MP4, and generate the non-blocking `qc/review_board.html` before handoff.

For an export-ready scene, use the REVA renderer to preview selected beats and render the requested format.

```powershell
python lab/kit/reva_render.py still scene.html --at 0,1.5,4 --size 1080x1920 --fmt png --gl gpu
python lab/kit/reva_render.py video scene.html --out out.mp4 --size 1080x1920 --fps 30 --dur 10 --workers 4 --crf 18 --grain 0 --gl gpu
```

The original 285-frame `anim_demo.html` benchmark took 91.2 seconds on a local RX 6800S at `1080×1920 @ 30fps` with four workers. Measure revised scenes and export paths separately before quoting render speed.

## Local examples and maintenance

The train study’s live viewer, camera shots, and freight geometry are in `studies/segment-zero-train/v9_master/` as `live_viewer.html`, `railway-shots.js`, and `railway-freight.js`. The same folder has the original `anim_demo.html` benchmark scene and the Blender, texture, and character build scripts. The `studies/` folder is local to the checkout by default.

Capture reusable workflow decisions here. Update the presets for validated default settings and the lab library for verified reusable patterns. Keep scene-specific dimensions and measured timings with their study.
