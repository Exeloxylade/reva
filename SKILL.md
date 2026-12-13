---
name: reva
description: "REVA routes video reverse engineering, style analysis, asset sourcing, animation techniques, Blender scene design, and test benches to its specialized workflows. Use for REVA image generation and reference-guided editing with Nano Banana 3 through Flow2API, or to run REVA's code, style, and engineering-lab tools."
---

# REVA: Engineering Lab & Reverse-Engineering Suite

REVA pairs **one shared Understanding Brain + Measurement Engine** with an **Engineering Lab** (`lab/engines.json`, `lab/library.json`, `lab/kit/`, `lab/patterns/`, `lab/harnesses/`) across **four specialized tools and skill guides**:

## Before writing any narrated episode

Follow [the writing guide](studio/SCRIPTING.md) and run `python reva.py brief projects/<slug>` before outlining. Estimate duration at script time (~150 WPM Long, ~165 WPM Short, ~142 WPM Documentary); once TTS generates the VO, keep natural `1.00×` speed (never apply `atempo` speedup/slowdown — slight runtime variance is accepted). The agent researches and drafts autonomously, then runs the script gate. Personal review is separate.

For Weird Protocol Finance, use [sound direction](studio/SFX.md) during planning, when studying external video, after stitching and when the user approves a cut or chooses one to post. Record the exact cut once. Never ask for per-sound ratings.

## The Fundamental 3-Phase Brain (Always Run in Order)

Run this sequence for reference-analysis studies. For direct Blender scene design and troubleshooting, follow the Blender scene design guide in the routing table.

1. **Transcribe First (`reva transcribe <study>`):** Extract speech from subtitles, auto-STT, or direct agent listening (`ref/audio.mp3` + `--from-file`/`--from-text`, or `--silent` for pure ASMR).
2. **Learn & Research from the Internet (`reva research ...`):** Read `ref/transcript.txt` and `research/brief.md`. Use `reva research auto <study>` or `reva-browse` (`reva research shop` across 6 external ingredient aisles + `reva research browse` for JS-rendered pages/screenshots), then lock **physical mechanism + verified specs + geometric anatomy + falsifiable `must_show` checks** (`reva research add-concept --mechanism ... --specs ... --anatomy ... --must-show ... --wrong ...`). `research complete` enforces real external URL/asset evidence.
3. **Schematic/Clay Test Bench, 1-Command Run & Hard Visual Audit (`bench` -> `run-bench` -> `audit` -> `verify`):** Never waste time polishing rebar bumps, wood grain, concrete speckles, or grass inside a test bench. Build clean matte clay/CAD schematics focusing 100% on exact geometry, proportions, and causal explanation; run `reva-code run-bench <study> <technique>` to render stills + generate **both full and `--crop` zoomed comparisons** in one command; pass every `must_show` check (`reva-code audit`); then run `verify`.

| If your goal is... | Load this Skill | Run this Tool | Output Target |
|---|---|---|---|
| **Discover/register engines, inspect `lab/kit/`, browse verified code, or manage `studio/styles/`** | [`skills/reva-lab/SKILL.md`](skills/reva-lab/SKILL.md) | `python reva_lab.py ...` *(or `reva-lab` / `reva lab`)* | `lab/engines.json`, `lab/kit/`, `studio/styles/` & `lab/library.json` |
| **Build ANY 3D explainer in the Simple-Realistic Three.js style** (the one measured style; references are calibration tests, the goal is the style on new topics) | [`skills/cozy-3d-explainer/SKILL.md`](skills/cozy-3d-explainer/SKILL.md) | `python reva_code.py bench <study> <tech> --tool threejs-webgl` | Any-topic `threejs-webgl` scenes (`RevaCanvas` + `RevaMotion` + `RevaPBR`) |
| **Design, troubleshoot, or polish a scene for rendering in Blender** | [`skills/blender-scene-design/SKILL.md`](skills/blender-scene-design/SKILL.md) | Blender interface or `bpy` | Blender scene, shot previews, or render |
| **Build or refine a Blender GLB / Three.js WebGPU scene with a 2.5D cast** | [`skills/blender-threejs-25d/SKILL.md`](skills/blender-threejs-25d/SKILL.md) | Open the study’s live viewer or use `python lab/kit/reva_render.py` for export | Verified scene, camera playback, or video export |
| **Discover news, find primary-source websites/labs, hunt raw `.mp4` footage & shop ingredients** | [`skills/reva-browse/SKILL.md`](skills/reva-browse/SKILL.md) | `python reva.py research sources\|news\|hunt\|shop\|browse ...` | `lab/browse_sources.json`, `research/assets/` & `brief.{json,md}` |
| **Pure coding & animation skills** (`--grid` px layout, 5 fps timing, stereo SFX, `run-bench`, `verdict`, `verify --promote`) | [`skills/reva-code/SKILL.md`](skills/reva-code/SKILL.md) | `python reva_code.py ...` *(or `reva-code` / `reva code`)* | `skill-export.md` → **Branch 1 (`video-making-skills`)** & `lab/patterns/` |
| **Autonomous Anti-Slop Gates, Dual-Critic QA & Non-Blocking Review Board** (Script de-slop + Channel Memory + Voice LRA + Visual dashboard/360px mobile check + Blind Hostile Viewer/YPP Critic + post-finish MP4 review board) | [`skills/reva-qa/SKILL.md`](skills/reva-qa/SKILL.md) | `python reva.py gate <proj> --stage script\|audio\|visual\|final` · `python reva.py review <proj>` · `python reva.py memory rebuild\|check` | `qc/script_lint.json`, `qc/audio_qc.json`, `qc/visual_lint.json`, `qc/mobile_sheet.jpg`, `qc/scorecard.json`, `qc/review_board.html` & `lab/channel_memory.json` |
| **Opt-In Cloud GPU Render Offload (`colab-gpu`)** *(STRICT OPT-IN ONLY — never invoke unless the user explicitly asks; always design & preview locally first)* | [`skills/reva-colab/SKILL.md`](skills/reva-colab/SKILL.md) | `python lab/kit/reva_colab.py status\|usage\|notebook\|blender\|run` | Remote Blender Cycles (OptiX/CUDA) or CUDA AI outputs pulled back to local study + auto-stopped VM |
| **Prompt-style cloning** (art style, 5–8 `picture_rules`, `framing`, `scene_cards`, cut pace, still-vs-video ratio, WPM, palette, 8 golden beats) | [`skills/reva-style/SKILL.md`](skills/reva-style/SKILL.md) | `python reva_style.py ...` *(or `reva-style` / `reva style`)* | `<id>.style.json` → **`Automated-Lunch-Free` CLI** |

For direct image generation, reference-guided edits, or consistent assets across shots, use the [Nano Banana 3 workflow](skills/reva-lab/references/flow-images.md) and `python reva.py flow generate --kind image`.

All tools store study folders in `./studies/<study>/` (or `REVA_WORKSPACE` / `--root`) and check environment health with:

```cmd
python reva_lab.py engines
python reva_code.py doctor
python reva_style.py doctor
```

Read the matching `SKILL.md` (`skills/reva-lab/SKILL.md`, `skills/reva-code/SKILL.md`, or `skills/reva-style/SKILL.md`) before starting a study.
