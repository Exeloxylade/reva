---
name: reva-lab
description: "BRANCH 2C - REVA Engineering Lab (Extensible Engine Registry, Multi-Tool Test Bench & Cross-Study Reusable Pattern Library). Probe all code-callable video engines on the machine (HyperFrames, Three.js, D3, FFmpeg, Automated-Lunch-Free CLI, Blender, Manim, Remotion), dynamically register new tools, search & reuse proven patterns across videos (e.g. animated maps from Video 1 on Video 2), run multi-tool bake-offs, and promote verified breakthroughs into lab/library.json. Use for 'which tool can make this video', 'test bench bake-off', 'register new video tool', or 'reuse past video pattern'."
---

# REVA Engineering Lab

When creating narration for a REVA episode, read [the writing guide](../../studio/SCRIPTING.md) before outlining. Run `python reva.py brief projects/<slug>`, develop the question, evidence and payoff, then draft the narration. Run `python reva.py gate projects/<slug> --stage script` before TTS. The agent handles both steps. Personal review stays outside the pipeline. Skip these steps for silent work and reference analysis.

**CLI:** `python reva_lab.py ...` (or `reva-lab` / `reva lab ...`).
**Data:** [`lab/engines.json`](../../lab/engines.json) (extensible code-callable engine registry), [`lab/library.json`](../../lab/library.json) (cross-study reusable pattern library), [`lab/kit/`](../../lab/kit/) (shared CAD/canvas/motion/CDP render & SFX kits), [`studio/`](../../studio/DIRECTOR.md) (`DIRECTOR.md`, `TECHNIQUE.md`, `MY-STYLES.md` & the 11-section style blueprint in `studio/styles/simple-realistic/`), [`lab/patterns/`](../../lab/patterns/) (verified code snapshots + AST symbol index), and [`lab/harnesses/`](../../lab/harnesses/) (starter test-bench rigs).

The Engineering Lab connects reference video measurements **and subject research** to **actual runnable tools** on your machine and compounds both visual learnings AND **actual structured code** across videos so Video 2's bench bootstraps straight from Video 1's proven modules and snapshots (`threejs_canvas.js` `RevaCanvas`, `threejs_pbr_materials.js` `RevaPBR`, `threejs_schematic.js` `RevaCAD`, `manim_schematic.py`, `lab/patterns/<id>/`, and the general [`cozy-3d-explainer`](../cozy-3d-explainer/SKILL.md) style guide) instead of blank starter cubes.

> For reference studies, transcribe and finish the research brief before `recommend` and `bench`. Use [`reva-browse`](../reva-browse/SKILL.md) for external source material. For direct image generation or editing, use the [Nano Banana 3 workflow](references/flow-images.md).
> **Learning-Mode Isolation Firewall:** Always scaffold new or experimental styles into `studio/styles/sandbox/` (`reva styles init <slug> --sandbox` or `reva styles fork <src> <new-slug>`). Never edit `APPROVED` styles in-place, never backport experimental taste into `GEMINI.md` or shared `lab/kit/` defaults, and never modify finished projects (`status: "finished"`).

---

## Core Capabilities

1. **Discover & Register Any Code-Callable Engine (`engines`, `register`)**
   - `python reva_lab.py engines` probes CLI binaries, Python modules, Branch 1 skills (`video-automation`, `gem-3d-world`, `map-video`, `finance-charts`, `tscs-finance-explainer`), `Automated-Lunch-Free` CLI availability (`npm run make`, `npm run map`, `npm run style-test`), and embedded code-only **`flow2api`** (`lab/kit/reva_flow.py` + `lab/harnesses/flow2api/`).
   - **Flow2API** uses the saved Flow account in background Chromium, or a standalone `FLOW2API_URL` with its API key when required. Read the [Nano Banana 3 workflow](references/flow-images.md) for stills, reference-guided editing, visual continuity, and bench prompts. Use the video catalog for Omni Flash and Veo clips.
     ```cmd
     python reva.py flow status
     python reva.py flow accounts
     python reva.py flow models --kind video
     python reva.py flow generate --kind video --aspect 9:16 --seconds 6 --ref frame.jpg --prompt "..." --out clip.mp4
     ```
   - **Opt-In Google Colab Cloud GPU Worker (`colab-gpu` — [`reva-colab`](../reva-colab/SKILL.md) + `lab/kit/reva_colab.py` + `lab/harnesses/colab-gpu/`):**
     - **STRICT OPT-IN RULE:** Never allocate a Colab GPU VM (`--use-colab`) unless the user explicitly asks to offload a GPU-heavy render (e.g., Blender Cycles animation, CUDA AI upscaling/interpolation, high-VRAM pass). `colab-gpu` is marked `opt_in_only: true` in `lab/engines.json` and excluded from automatic `recommend` results.
     - Always code, design, and preview locally first (Workbench / EEVEE / Three.js). When offloading Cycles to Colab, run `--preview-frames` (3–5 hero stills) for user approval before `--full`. The wrapper auto-stops the Colab VM (`colab stop`) in `finally:` to protect monthly Compute Units.
     ```cmd
     python lab/kit/reva_colab.py status
     python lab/kit/reva_colab.py setup-guide
     python lab/kit/reva_colab.py notebook --mode blender --input scene.blend --preview-frames 1,30,60 --gpu L4 --out render_colab.ipynb
     python lab/kit/reva_colab.py blender --use-colab --gpu L4 --input scene.blend --preview-frames 1,30,60 --out-dir preview_colab
     python lab/kit/reva_colab.py blender --use-colab --gpu L4 --input scene.blend --full --frames 1..120 --out-dir final_colab
     ```
   - When a new rendering tool comes out, register it once without modifying Python code:
     ```cmd
     python reva_lab.py register my-engine --name "My Engine" --kind code-3d --strengths "pbr-3d,volumetrics" --callable-via "my-engine render" --bin my-engine --install-hint "pip install my-engine"
     ```

2. **Check Past Learnings Before Building (`library`, `recommend`, `reuse`)**
   - Always search `lab/library.json` before designing a new rig (e.g. animated maps, line charts, low-poly 3D worlds):
     ```cmd
     python reva_lab.py library search "animated map"
     python reva_lab.py recommend my-study --tags "animated-map,route"
     ```
   - Link a matching baseline directly to a new study technique:
     ```cmd
     python reva_code.py reuse my-study geo-route --pattern animated-route-map
     ```
     This populates `notes.md` with the proven winning engine, rejected engines to skip, Branch 1 template path, baseline metrics, and a delta checklist.

3. **Run Multi-Tool Test-Bench Bake-Offs (`bench`, `run-bench`, `compare --tool`, `verdict`)**
   - When multiple candidate engines might match a reference technique, initialize & run isolated bench trials in 1 command (auto-renders stills + builds both full and zoomed compare sheets) without overwriting results:
     ```cmd
     python reva_code.py run-bench my-study hero-rig --tool threejs-webgl --at 0,1,2 --ref-at 12,14,16
     python reva_code.py run-bench my-study hero-rig --tool manim --at 0,1,2 --ref-at 12,14,16
     python reva_code.py verdict my-study hero-rig --winner threejs-webgl --rejected "manim:static 3D camera" --note "Matched reference cutaway"
     ```

4. **Three.js 3D Asset Search, Direct Download & Drop-In Vault (`assets scan|list|search|pull|inspect|preview|stage`)**
   - **Never model common props, environments, PBR materials, or HDRIs from scratch when ready CC0/open glTF assets exist.** Search local cache first (`lab/assets/catalog.json`), then pull directly from zero-key open APIs (**Poly Haven**, **ambientCG**, **Khronos glTF-Sample-Assets**, **Three.js Examples**, **NASA 3D Resources**, **Sketchfab** search + direct GLB with `SKETCHFAB_API_TOKEN`, optional **Poly Pizza** with `POLYPIZZA_API_KEY`):
     ```cmd
     python reva.py assets scan
     python reva.py assets list --kind model
     python reva.py assets search "chair" --kind model
     python reva.py assets search "brick" --kind texture
     python reva.py assets pull polyhaven:model:modern_arm_chair_01 --preview
     python reva.py assets pull --query "wooden table" --kind model --preview
     python reva.py assets inspect fox
     python reva.py assets preview wooden_crate_01
     ```
   - Drop any local asset into a Three.js scene (WebGPU or WebGL ESM) in 1 line via **`lab/kit/threejs_assets.js`** (`/@kit/threejs_assets.js` + `/@assets/` mount in `reva_render.py`):
     ```js
     import { createAssetLoader } from '/@kit/threejs_assets.js';
     const assets = await createAssetLoader({ THREE, scene, renderer });
     await assets.loadHDRI('daylight_clear_1k', { intensity: 0.55 });
     const fox = await assets.loadModel('fox', { height: 1.0, groundY: 0, centerXZ: true });
     scene.add(fox);
     assets.playClip(fox, 'Run'); // scrub deterministically with assets.setTime(t)
     ```

5. **Studio Style Blueprints (`styles list|show|init|showcase|approve|reject`) & Persistent Render/QA (`reva_render.py`, `reva_sfx.py`)**
   - Always check `styles list` first: styles are grouped under `2d/` and `3d/` with explicit approval status (`3d/blender-webgpu-25d` is currently `[APPROVED]`; `simple-realistic` is `[REJECTED]`). Every learned style needs `3 Pictures + 1 Video` in `showcase/`:
     ```cmd
     python reva_lab.py styles list
     python reva_lab.py styles show blender-webgpu-25d
     python reva_lab.py styles init my-new-style --dim 2d --from-study my-study --engine hyperframes-2d
     python reva_lab.py styles showcase my-new-style --video out.mp4 --at 2.5,18.5,45.0
     python lab/kit/reva_render.py still path/to/scene --at 0,1,2
     python lab/kit/reva_render.py readcheck path/to/scene
     python lab/kit/reva_render.py events path/to/scene --out events.json && python lab/kit/reva_sfx.py render events.json --out sfx.wav
     python lab/kit/reva_compose.py init timeline.json && python lab/kit/reva_compose.py render timeline.json --out out.mp4
     python lab/kit/reva_track.py track clip.mp4 --at 0.65,0.75 --out track.json && python lab/kit/reva_track.py place clip.mp4 char.png --track track.json --out tracked.mp4
     ```

6. **GitHub 2D & 3D Video Skills Radar (`radar`)**
   - Never guess tools, shaders, VFX, or 2D motion rigs. Search REVA's verified GitHub skills catalog (`lab/github_video_skills.json`) and anti-slop laws (see also `reva-github-skills` skill):
     ```cmd
     python reva_lab.py radar --dim 2d
     python reva_lab.py radar --dim 3d --priority adopt-now
     python reva_lab.py radar cutaway
     python reva_lab.py radar --show three-bvh-csg
     python reva_lab.py radar --laws
     ```

7. **Promote Proven Patterns Back Into the Lab (`verify --promote`, `promote`, `promote-style`)**
   - Every verified technique or delivered style feeds back into `lab/library.json`:
     ```cmd
     python reva_code.py verify my-study hero-rig --tool blender-bpy --promote --id pbr-studio-rig --category 3d-explainer --tags "3d,pbr,lighting"
     python reva_lab.py promote-style my-style-study --tags "isometric,3d"
     ```

---

## Commands Reference (`reva_lab.py`)

| Command | Job |
|---|---|
| `engines [--kind ...] [--ready-only] [--json]` | Probe all registered engines, harnesses, and Branch 1 skills |
| `register <id> --strengths "..." [...]` | Register or update a new code-callable engine in `lab/engines.json` |
| `harnesses` | List starter test-bench harnesses in `lab/harnesses/` |
| `recommend <study> [--tags "..."] [--include-opt-in] [--json]` | Match past reusable patterns and rank ready/upgrade engines for a study (excludes `opt_in_only` engines by default) |
| `library list \| search <q> \| show <id> \| code <id>` | Browse, search, inspect JSON or saved source structure + symbols |
| `kit` | List shared modular code primitives, renderer & SFX tools in `lab/kit/` |
| `assets scan \| list \| search \| pull \| inspect \| preview \| stage` | Search local vault + open 3D APIs (Poly Haven, ambientCG, Khronos, Three.js, NASA 3D, Sketchfab), auto-pull GLB/glTF/PBR/HDRI, inspect bounds/anims, and render 3-angle previews |
| `styles list \| show <slug> \| init \| showcase \| approve \| reject` | Browse 2D/3D studio style blueprints (`studio/styles/`), save `3 pics + 1 video` showcases, and approve/reject channel styles |
| `radar [query] [--dim 2d\|3d\|hybrid] [--priority ...] [--show <id>] [--laws]` | Search REVA's verified GitHub 2D & 3D video skills catalog (`lab/github_video_skills.json`) and anti-slop craft laws |
| `promote <study> <technique> [...]` | Promote a verified coding technique into `lab/library.json` |
| `promote-style <study> [...]` | Promote a completed `reva-style` style into `lab/library.json` |
| `sync-app [--app <dir>] [--json]` | Scan `Automated-Lunch-Free/styles/*` and sync all validated styles into `lab/library.json` |
