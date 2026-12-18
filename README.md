# REVA 2.0 RC 1 — Reverse Engineering Video Anything

Open **REVA Studio.cmd** on Windows to review episodes. From a terminal on any supported host run `python reva.py studio open --browser`. Keep the terminal open while reviewing. Ctrl+C stops the local server.

Read the [production guide](PRODUCTION.md), [upgrade roadmap](ROADMAP.md) and [validation results](VALIDATION.md).
Use **Motion library** for editable storyboard layouts. **Review** includes frame annotations, scene decisions and version comparison.

## Production workflow

1. Read [REVA.md](REVA.md) for the shared production rules. Codex, Gemini and Claude have short entry files in the repository. Other agents with file and terminal access can start at REVA.md. Use `python reva.py skills find "task" --json` to locate the appropriate guide.
2. Use `python reva.py studio list` to check episode status and missing assets. Run `python reva.py studio resume <slug> --json` to see the pinned style, timing, cut revision, review history and recent lessons from the same style. To start a new project, use `python reva.py project lock projects/<slug> --style <style-id> --format long` and the style's existing starter.
3. Save progress with `python reva.py studio next <slug> "next task"`. Record decisions with `studio note <slug> "text" --at 12.5` and explicit reusable feedback with `studio lesson <slug> "text"`. Include the JSON events under `studio/handoffs/` when transferring work between machines. Relevant user feedback should guide future drafts. Style edits still require a sandbox fork.
4. Choose **Review** in the player. A saved note links to the exact chapter and time. **Request changes** revokes approval. Refresh the page after editing. To approve an active episode, load all chapters and select the lossless master mix. The user confirms **Approve this cut**. Finished projects support playback and notes.
5. Run `python reva.py studio render <slug> --workers 2` to produce a review MP4 in the project's `out/`. The current Studio renderer supports independent HTML scenes or legacy HTML chapters with the existing render and readiness callbacks, a locked style, and `audio/master_mix.wav`. Keep dependencies inside the project. It reuses verified scene and chapter clips in `.reva/render/`, rebuilds on shared visual changes, and remuxes audio-only edits after fresh approval. External URLs and dynamically loaded assets outside the project are outside the cache checks.
6. Run `python reva.py gate projects/<slug> --stage final` before delivery. For Studio decisions this also checks the export hash against the approved cut. Existing low-level render commands are available for legacy work and fixtures.

## Recovery and compatibility

- Run `python reva.py vault verify` to verify the production baseline, including approved style files, the saved cast, showcase assets, sound library and reference frames. Use `--frames` to render five times each from a long episode and a Short. The test checks the largest RGB channel RMS difference against 3 on a 0–255 scale. Differences go to `.reva/diffs/`. Compare on the same browser and fonts. These samples cover two earlier 2D cuts.
- A clean clone omits duplicated sprites and project audio. Use `python reva.py studio hydrate <slug>` to copy missing Weird Protocol sprite PNGs. Recover project mixes from a production bundle or the original machine.
- Use `python reva.py vault pack backups/episode-release.zip` for a local snapshot. Use a fresh filename each time. The ZIP includes the engine, supported project files, local media and exports, handoffs, tests, styles, skills and shared assets. Add the --studies flag to include local research media. The bundle excludes local environments, dependencies, Git history, caches, QC directories and previous backups. Treat the bundle as private project data.
- Verify with `python reva.py vault check backups/episode-release.zip`. Restore with `python reva.py vault restore backups/episode-release.zip --to ../reva-recovered`. Use a new destination and reinstall dependencies there. Recovery validates checksums before publishing the restored directory.

## Existing workflows

For narrated production, start with [the script guide](studio/SCRIPTING.md). The writing agent runs `python reva.py brief projects/<slug>`, prepares the story and evidence, and drafts before `python reva.py gate projects/<slug> --stage script`. Manual review stays outside scoring.

An **Engineering Lab** and video reverse-engineering toolkit for Kiro Crew, Codex, and Antigravity. **One shared measurement engine** + **extensible Engine Registry & Reusable Pattern Library (`lab/`)** feed **three specialized tools**:

| Tool / Skill | Purpose | Target |
|---|---|---|
| **[`reva-lab`](skills/reva-lab/SKILL.md)** (`reva_lab.py` / `reva-lab.cmd`) | **Engineering Lab & Studio** — probe engines, inspect `lab/kit/` (`reva_render.py`, `reva_sfx.py`, `reva_motion.js`), manage `studio/styles/` blueprints, search & reuse patterns | `lab/engines.json`, `lab/kit/`, `studio/` & `lab/library.json` |
| **[`cozy-3d-explainer`](skills/cozy-3d-explainer/SKILL.md)** | **Simple-Realistic 3D Explainer Style** — the one measured style (calibrated daylight, Contact AO, zero cartoon ink) driven by `studio/DIRECTOR.md`; reference videos are calibration tests, the goal is the style on any topic | Any `threejs-webgl` scene (`RevaCanvas` + `RevaMotion` + `RevaPBR`) |
| **[`reva-browse`](skills/reva-browse/SKILL.md)** (`reva.py research browse\|shop`) | **Web Browse & Ingredient Sourcer** — headless Edge/Chrome JS DOM + screenshot capture and 6-aisle external asset shop (`docs`, `images`, `footage`, `audio`, `models3d`, `data`) | `research/assets/` & `research/brief.{json,md}` |
| **[`reva-code`](skills/reva-code/SKILL.md)** (`reva_code.py` / `reva-code.cmd`) | **Pure coding skills** — `--grid` px rulers, 5 fps motion strips, hex palettes, stereo L-R SFX, test-bench bake-offs (`bench`, `compare --tool`, `verdict`), `verify --promote`, Branch 1 export | [`Exeloxylade/video-making-skills`](https://github.com/Exeloxylade/video-making-skills) (Branch 1) |
| **[`reva-colab`](skills/reva-colab/SKILL.md)** (`lab/kit/reva_colab.py`) | **Opt-In Google Colab Cloud GPU Worker** *(STRICT OPT-IN ONLY)* — WSL2 + `google-colab-cli` setup tutorial, preview-first Blender Cycles (OptiX/CUDA) & CUDA AI offload, auto-stop VM, zero-WSL `.ipynb` export | `lab/kit/reva_colab.py`, `lab/harnesses/colab-gpu/` |
| **[`reva-style`](skills/reva-style/SKILL.md)** (`reva_style.py` / `reva-style.cmd`) | **Prompt-style cloning** — cut cadence, still-vs-moving ratio, WPM, palette, 8 golden beats, `<id>.style.json` scaffold, local dry-run `check`, CLI delivery & promotion | `Automated-Lunch-Free` CLI (`styles/<id>/`) |

`reva.py` / `reva.cmd` remains available as a thin unified router (`reva lab ...`, `reva code ...`, `reva style ...`, or direct top-level subcommands).

## The Fundamental 3-Phase Brain + Lab Goals

1. **Transcribe First (`reva transcribe`):** Every spoken video gets a real timestamped transcript (`ref/transcript.{json,txt}`) via embedded captions, optional local/cloud STT, or compact `ref/audio.mp3` listening + import (unless explicitly marked `--silent`).
2. **Learn & Research from the Internet (`reva research`):** Extract transcript claims (`reva research claims`), search external articles/specs & Wikimedia diagrams (`search_web`, `reva research search`, `reva research images --download`), fetch real reference pages into `research/assets/` (`reva research fetch <url>`), and record **physical mechanism + verified specs + geometric anatomy + falsifiable `must_show` checks** (`--mechanism`, `--specs`, `--anatomy`, `--must-show`, `--wrong`). `research complete` blocks without verified URL/asset evidence.
3. **Schematic/Clay-First Test Bench, Zoomed Compare & Hard Audit Gate:** Build clean clay/CAD schematics with zero texture waste, compare full + `--crop` zoomed views, and pass every `checklist.json` visual item (`reva-code audit`) before `verify` or full-film assembly.

## Quick Commands

### Step 1 & 2: Fundamental Brain (`transcribe` & `research`)
```cmd
python reva.py transcribe my-study [--from-file subs.srt | --silent]
python reva.py research init my-study
python reva.py research auto my-study
python reva.py research shop my-study "concrete stirrup" --aisle all --download 1
python reva.py research browse my-study "https://..." --query "seismic hook 135" --discover-links
python reva.py research claims my-study
python reva.py research search my-study "query terms"
python reva.py research images my-study "stirrup rebar concrete" --download 1
python reva.py research fetch my-study "https://..." --query "seismic hook 135 confinement"
python reva.py research add-concept my-study --term "..." --meaning "..." --mechanism "..." --specs "..." --anatomy "..." --must-show "..." --wrong "..." --at 16.5
python reva.py research add-source my-study --title "..." --kind standard --url "https://..." --takeaway "..."
python reva.py research complete my-study --what "..." --domain "..." --implication "..."
python reva.py audit my-study <technique> --show
```

### Engineering Lab & Studio (`reva-lab` + `studio/`)
```cmd
python reva_lab.py engines
python reva_lab.py kit
python reva_lab.py styles list
python reva_lab.py styles init my-style --from-study my-study
python reva_lab.py library search "stirrup"
python reva_lab.py library code sni-stirrup-135-cutaway
python reva_lab.py recommend my-study --tags "animated-map,route"
python reva_lab.py register my-engine --name "My Engine" --kind code-3d --strengths "pbr-3d,physics" --bin my-engine
python lab/kit/reva_render.py still path/to/scene --at 0,1.5 --q "style=simple-realistic"
python lab/kit/reva_render.py readcheck path/to/scene
python reva.py flow status
python reva.py flow models --kind image
python reva.py flow generate --kind image --aspect 9:16 --prompt "..." --out frame.jpg
```

See the [Nano Banana 3 workflow](skills/reva-lab/references/flow-images.md) for image edits, visual references, and consistent subjects across shots.

### Pure Coding & Test-Bench Bake-Off (`reva-code`)
```cmd
python reva_code.py doctor
python reva_code.py scrape my-study <url-or-file>
python reva_code.py add my-study route-map --from 35 --to 59 --grid
python reva_code.py reuse my-study route-map --pattern animated-route-map
python reva_code.py bench my-study route-map --tool threejs-webgl
python reva_code.py run-bench my-study route-map --tool threejs-webgl --at 0,1,2 --ref-at 44,56,60
python reva_code.py verdict my-study route-map --winner hyperframes-2d --rejected "ffmpeg-compositor:static labels"
python reva_code.py verify my-study route-map --tool hyperframes-2d --promote --category animated-map
python reva_code.py skill my-study
```

### Prompt-Style Cloning (`reva-style` -> `Automated-Lunch-Free`)
```cmd
python reva_style.py doctor
python reva_style.py scrape my-study <url-or-file> --style my-style --beats 8
python reva_style.py beats my-study my-style --at 2,14,35,60,90,120,150,180
python reva_style.py check my-study
python reva_style.py deliver my-study --promote
```

## Repository Layout

| File | Job |
|---|---|
| [`SKILL.md`](SKILL.md) | Router directing to [`skills/reva-lab/SKILL.md`](skills/reva-lab/SKILL.md), [`skills/cozy-3d-explainer/SKILL.md`](skills/cozy-3d-explainer/SKILL.md), [`skills/reva-code/SKILL.md`](skills/reva-code/SKILL.md), [`skills/reva-colab/SKILL.md`](skills/reva-colab/SKILL.md), and [`skills/reva-style/SKILL.md`](skills/reva-style/SKILL.md) |
| [`reva_lab.py`](reva_lab.py) / [`reva-lab.cmd`](reva-lab.cmd) | Engineering Lab & Studio CLI (`engines`, `register`, `harnesses`, `recommend`, `library`, `kit`, `styles`, `promote`, `promote-style`, `sync-app`) |
| [`reva_code.py`](reva_code.py) / [`reva-code.cmd`](reva-code.cmd) | Pure coding & test-bench CLI (`add`, `bench`, `reuse`, `stills --grid`, `colors`, `sound`, `compare --tool`, `verdict`, `verify --promote`, `skill`) |
| [`reva_style.py`](reva_style.py) / [`reva-style.cmd`](reva-style.cmd) | Prompt-style cloning CLI (`scrape`, `beats`, `scaffold`, local dry-run `check`, `deliver`) |
| [`reva.py`](reva.py) / [`reva.cmd`](reva.cmd) | Unified thin router (`reva lab ...` / `reva code ...` / `reva style ...` + top-level shortcuts) |
| [`studio/`](studio/DIRECTOR.md) | Studio directing guide (`DIRECTOR.md`), page/QA contract (`TECHNIQUE.md`), style fork rules (`MY-STYLES.md`), and the one measured style (`studio/styles/simple-realistic/STYLE.md`) |
| [`lab/kit/`](lab/kit) | Zero-dependency shared modules: `threejs_canvas.js` (WebGL renderer), `reva_motion.js`, `threejs_pbr_materials.js`, `threejs_schematic.js`, `reva_render.py` (CDP runner), `reva_sfx.py` (48kHz foley), `reva_flow.py` (code-only Flow2API client), `reva_colab.py` (strict opt-in Colab GPU worker), `web_capture.py` |
| [`lab/engines.json`](lab/engines.json) | Extensible declarative registry of code-callable render/AI engines (including `flow2api` and opt-in `colab-gpu`) |
| [`lab/library.json`](lab/library.json) | Cross-study Reusable Pattern Library seeded with proven patterns |
| [`lab/harnesses/`](lab/harnesses) | Minimal starter test-bench harnesses (`ffmpeg-probe`, `hyperframes-2d`, `threejs-webgl`, `blender-bpy`, `automated-lunch-free`, `flow2api`, `colab-gpu`) |
| [`scripts/_common.py`](scripts/_common.py) | FFmpeg/ffprobe lookup, workspace/lab/Branch-1 discovery, cut detection, rolling VTT/SRT parser, Pillow palette & badges |
| [`scripts/transcribe.py`](scripts/transcribe.py) | Step 1 Brain: `ref/audio.mp3` extraction, `.srt`/`.vtt`/`.json`/`.txt` import, optional STT backends (`faster-whisper`, `whisper`, `gemini`, `groq`, `openai`) |
| [`scripts/research.py`](scripts/research.py) | Step 2 Brain: transcript claim extraction, multi-provider web search (`Wikipedia`/`OpenAlex`/`DDG`), Wikimedia image lookup, `fetch` page cache, `mechanism`/`specs`/visual-anatomy logging & evidence gate (`research/brief.{json,md}`) |
| [`scripts/lab_engine.py`](scripts/lab_engine.py) | Engine probing, custom engine registration, test-bench setup, and capability recommendations |
| [`scripts/lab_library.py`](scripts/lab_library.py) | Pattern search, cross-video reuse linking, and technique/style promotion |
| [`scripts/study_ops.py`](scripts/study_ops.py) | Shared study orchestration (`doctor`, `start`, `measure`, whole-video `colors`, dossier refresh) |
| [`scripts/teardown.py`](scripts/teardown.py) | Download (`yt-dlp`) or copy local video, detect cuts, render timestamped contact sheets, write transcripts, measure LUFS |
| [`scripts/measure.py`](scripts/measure.py) | Cut cadence (`median/p10/p90`), still/subtle/moving ratio, `max_static_sec`, multi-frame palette, WPM, style JSON values |
| [`scripts/technique.py`](scripts/technique.py) | 5 fps `strip`, full-res PNG `stills` + `--grid` coordinate overlay, multi-image `palette`, labeled `compare[_<tool>].jpg` |
| [`scripts/sfx_lab.py`](scripts/sfx_lab.py) | Stereo L-R SFX `events` (with mono/dual-mono guard), cut `side` jumps, WAV `analyze`, Pillow-rendered `audition` video |
| [`scripts/style_kit.py`](scripts/style_kit.py) | Focused `dossier.md` with lab recommendations, golden `beats.json` + preview, `scaffold_style`, `check_style_local`, `export_skill` |
| [`tests/test_reva.py`](tests/test_reva.py) | Unit + FFmpeg end-to-end tests covering `reva_lab`, `reva_code`, `reva_style`, and unified `reva` |

## Studies So Far

| Study | Went into |
|---|---|
| `finance-doc` (TSCS-style documentary) | `tscs-finance-explainer`, `finance-charts`, `video-automation` |
| `davin-kopdes` (Davin Azhar 3D Short) | `gem-3d-world`, style `warung` |
| `davin-lele` (Davin Azhar 3D Short) | `gem-3d-world`, style `kolam` (full 2m 16s film, own script) |
| `redha-beton` (3D civil engineering Short) | `gem-3d-world`, style `konstruksi`; `lib/construct3d.js` |

## Setup & Configuration (New Computer Quick Start)

Use Python 3.11 or later with FFmpeg, FFprobe and Chrome, Chromium or Edge. Create a virtual environment with `python -m venv .venv` and activate it. The Windows launcher uses the local environment when available. Use the 2.0 branch or a restored 2.0 bundle for Studio.

```powershell
python -m pip install -r requirements.txt
python reva.py doctor               # check local tools and optional integrations
python reva.py vault verify         # check saved production assets
python reva.py styles verify        # verifies SHA-256 locks on all APPROVED styles
python reva.py skills list          # confirms map-video, vector-world-map, finance-charts, etc.

# Optional: only needed when baking Odysseus satellite maps (`skills/map-video/`)
Push-Location skills\map-video\scripts; npm.cmd ci; Pop-Location
```

### Everyday Style-Isolation, Focus, Maps & Flow2API Commands
```powershell
python reva.py focus weird-protocol             # hard single-style read/edit focus tunnel (use `focus off` to clear)
python reva.py styles inspect weird-protocol    # inspect ONE style cleanly without listing any other styles
python reva.py styles fork weird-protocol weird-protocol-v2   # safe sandbox fork to experiment without mutating approved v1
python reva.py gate projects/<slug> --stage style             # automated cross-style lint + golden showcase parity sheet
python reva.py project freeze projects/<slug>                 # freeze finished project (use `reopen` to edit later)
python reva.py skills find map                                # find proven map/chart skills before coding
python reva.py flow generate --project projects/<slug> --kind png --aspect 1:1 --prompt "..." --out prop.png
python reva.py flow batch projects/<slug>/assets/props/batch.json --project projects/<slug> --skip-existing
```

- **Study folders:** Stored in `./studies/<study>/` (gitignored). Override with `REVA_WORKSPACE` or `--root <dir>`.
- **Engineering Lab:** Stored in `./lab/`. Override with `REVA_LAB_DIR` or `--lab-dir <dir>`.
- **Canonical Skills:** All 18 skills live in `./skills/`. Optional Gemini plugin installations can sync to `~/.gemini/config/plugins/reva/skills/` via `python reva.py sync-plugin` (zero Kiro Crew dependency).
- **Target app (`reva-style` & `flow2api`):** Auto-detects sibling `Automated-Lunch-Free` (or `Automated Lunch Free`). Override with `REVA_APP` or `--app <dir>`.
- **Binaries:** Uses `ffmpeg` / `ffprobe` on `PATH` (or `C:\ffmpeg\bin\`, or `REVA_FFMPEG` / `REVA_FFPROBE`), plus `node` / `electron` for rendering and `flow2api`.
