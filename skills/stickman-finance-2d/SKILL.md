---
name: stickman-finance-2d
description: "Zero-Adobe 2D Hybrid Stickman Finance Explainer skill combining Crayon Capital Era-4 warm storybook rooms (Nano Banana 3 anchor-locked plates + articulated egg-capsule SVG puppets with 6-viseme Whisper lip-sync) with live animated SCEE/TSCS financial charts (comparison bars, dashed solvency thresholds, multi-year escalation curves, live loss odometers, area-fill market crash insets, and highlighted primary ledgers), narrated in British Clear 2 (voice_ku4zdthyaei6) plus multi-voice comedy skits and CC0 multi-mood scoring. Use whenever creating, scripting, staging, mixing, or QC-checking a warm storybook 2D stickman finance/economics documentary video."
---

# Stickman Finance 2D (`stickman-finance-2d`)

**For narrated episodes** — Read [the writing guide](../../studio/SCRIPTING.md) and run `python reva.py brief projects/<slug>` before drafting. The agent selects an original angle, maps claims to sources, and writes toward a concrete payoff. Check the opening and ending against the brief before TTS. Never force a speech pattern for points.

Use this skill whenever producing a **2D character-driven finance, business, or economics documentary video** (`1920×1080 @ 30 fps`) that fuses **warm storybook stickman acting** with **live animated financial charts** — built 100% with REVA's zero-Adobe pipeline.

> **Style Guide, Profile Lock & Isolation Boundary:**
> - Canonical Profile: [`studio/styles/2d/stickman-finance-2d/style.json`](../../studio/styles/2d/stickman-finance-2d/style.json) — pin every episode via `python reva.py project lock projects/<slug> --style stickman-finance-2d` and verify zero bleed via `python reva.py gate projects/<slug> --stage style`.
> - **Strict Single-Style Tunnel & Isolation:** Run `python reva.py focus stickman-finance-2d` + `python reva.py styles inspect stickman-finance-2d` when working on this style. Stay strictly inside this style's own `style.json` boundaries — never browse other styles, and never import external channel kits, foreign sprites, stark `#FFFFFF` whiteboard slides, or forbidden meme SFX (`allow_meme_sfx: false`). Learning or updating this style must NEVER touch `GEMINI.md`, `lab/kit/`, or any other approved style.
> - Style Specification: [`studio/styles/2d/stickman-finance-2d/STYLE.md`](../../studio/styles/2d/stickman-finance-2d/STYLE.md)
> - Reusable Kit & Primitives: [`studio/styles/2d/stickman-finance-2d/kit/KIT.md`](../../studio/styles/2d/stickman-finance-2d/kit/KIT.md)
> - Reference Showcase: [`projects/stickman-finance-2d-showcase/`](../../projects/stickman-finance-2d-showcase/)
> - **Hard Workspace Rule:** NEVER call the `suno` MCP server. Source all music strictly from CC0/CC-BY Openverse/Freesound or local `music_vault/` and verify every track by ear via `read_file`.

---

## 1. Visual & Audio Non-Negotiables

| Dimension | Locked Standard |
|---|---|
| **Format & Engine** | `1920×1080 @ 30.0 fps` via `hyperframes-2d` (`window.render(t)` HTML5 SVG + Nano Banana 3 plates, rendered with `lab/kit/reva_render.py --gl none --grain 0`) |
| **Voice Cast (1 RPM)** | **Narrator:** British Male **Clear 2 (`voice_ku4zdthyaei6`, Key #1)** (natural `1.00×`, `~125–165 WPM`; estimate duration in scripting at `~142 WPM`, NEVER prompt `"speaking slowly"`, NEVER apply `atempo` speedup/slowdown after VO). **Skit Cast:** Multi-voice presets (`Algenib`, `Puck`, `Charon`, etc.) in the same 1-shot `gemini-3.8-flash-tts` call, with telephone bandpass EQ (`360Hz–3.1kHz`) strictly on phone-call lines |
| **Storybook Palette** | Warm cream parchment chart/ledger paper (`#F3EDE1`), bold charcoal ink (`#1E1B18` 5–6 px), warm peach lead skin (`#E8C69B`) vs. chalk-white crowd extras (`#F5F3EE`), British racing green equity (`#3C6E57`), editorial crimson loss/crash (`#B93829` / `#C82824`), walnut wood (`#614635`), brass gold (`#D9A73B`) |
| **Charting Law** | Every chart lives natively on warm `#F3EDE1` cream parchment with `#1E1B18` borders, real Y/X ticks, dashed threshold lines, translucent area fills, live white-ring tracking dots, and unobstructed callout pins — NEVER stark clashing `#FFFFFF` whiteboard slides |
| **Map Law** | **NEVER draw fake hand-typed SVG landmass polygons.** Always copy `studio/styles/2d/stickman-finance-2d/kit/lib/{d3.min.js,topojson-client.min.js,countries-50m.json}` and render **Style A Crayon Era-4 Vintage Parchment** via `d3.geoNaturalEarth1()` + concentric coastal ripples + real country borders + true `d3.geoInterpolate` geodesic dashed arcs, pre-built **once at startup** (`< 1 ms/frame`) |
| **Subtitles Law** | **ZERO burned-in narration subtitles.** Text is strictly diegetic (chart axes/headers/callouts, ledger rows, desk props, comic speech bubbles during live character dialogue, and pure `#000000` white italic typewriter intertitles) |
| **Audio Mix** | Multi-mood CC0 score (3–4 beds per episode) + mandatory **hard music silence drop** before deadpan skit punchlines + warm `lab/kit/sfx_vault/` foley (`35–48/min`), sidechain speech-ducked (`-4.2 dB`), mastered to **`-18.0 to -18.5 LUFS`** (`TP <= -1.5 dBTP`) |

---

## 2. Standard 6-Step Production Pipeline

### Step 1 — Generate Anchor-Locked Storybook Plates (`2–4` Plates, Zero People/Text)
Generate the episode's rooms and top-down desk plates using Nano Banana 3 (`flow2api` or `image-generator`) with warm sunlit Era-4 matte storybook illustration style, **explicitly forbidding people, faces, and readable text**, and lock room continuity by passing the first plate as `--ref`:
- `assets/plate_floor.jpg` (master anchor room)
- `assets/plate_boardroom.jpg` (`--ref assets/plate_floor.jpg`)
- `assets/plate_desk.jpg` (overhead warm walnut desk with empty center for split ledger + live chart; avoid triggering filters with raw currency words like `"banknotes"`)
- Inspect every generated plate visually with `read_file` before coding.

### Step 2 — Write 1-Shot Multi-Speaker VO Script, Pass Anti-Slop Script Gate & Align Words (`1 RPM`)
Write the cast turns in `audio/vo_script.json` using the chosen voices and match numbers and dates to charts. Run the script gate before voice generation.
```powershell
python reva.py gate projects/<slug> --stage script --format documentary
electron.cmd lab\kit\reva_tts.js --input projects/<slug>/audio/vo_script.json --out projects/<slug>/audio/vo_raw.wav --strict-lint --audition
python lab/kit/wp_whisper.py projects/<slug>/audio/vo_raw.wav --out projects/<slug>/audio/vo_raw_words.json
```
1. Inspect `vo_raw.wav` silence gaps (`rms < 0.008`) and verify by ear via `read_file`.
2. Apply telephone bandpass EQ (`highpass=f=360,lowpass=f=3100,acompressor`) ONLY on phone-call spans, keep pure `1.00×` natural speech speed (never apply `atempo` speedup/slowdown; slight post-VO runtime variance is accepted), surgically trim only bloated `> 1.5 s` dead pauses (`vo_tight.wav`, preserving natural breaths), append `1.8–2.0 s` clean outro tail for solo piano bloom, re-run Whisper alignment, and pass Gate 2 Voice Dynamics & `1.00×` Stability QC (`--format documentary`):
```powershell
python lab/kit/wp_whisper.py projects/<slug>/audio/vo_tight.wav --out projects/<slug>/audio/vo_words.json
python reva.py gate projects/<slug> --stage audio --format documentary --audition
```

### Step 3 — Source CC0 Music Beds & Master Audio (`-18.0 LUFS`)
- Source 3–4 ear-verified **CC0 / Public Domain** beds matching the story's emotional acts (e.g., sneaky pizzicato caper -> **hard silence drop** on comedic twist -> tense repeating suspense piano -> mournful solo piano finale).
- Adapt [`projects/stickman-finance-2d-showcase/audio/mix_showcase.py`](../../projects/stickman-finance-2d-showcase/audio/mix_showcase.py) to sync music cuts, silence drop, and warm `lab/kit/sfx_vault/` foley (`pop_clean`, `paper_swipe`, `paper_rustle`, `marker_scribble`, `swish`, `whoosh_light`, `whoosh_deep`, `anvil_drop`, `vine_boom`, `mouse_click`, `coin_clink`) to exact `vo_words.json` timestamps.
- Always render a lightweight `master_preview.mp3` and **verify the full mix by ear with `read_file`** before animating.

### Step 4 — Write `TREATMENT.md` & Build Hybrid Stickman + Live Finance Chart Scene (`index.html`)
1. Write `projects/<slug>/TREATMENT.md` listing every shot, spoken line, visual + charting design, and `10–12` planned QA timestamps.
2. Build `projects/<slug>/index.html` using the deterministic SVG primitives from [`studio/styles/2d/stickman-finance-2d/kit/KIT.md`](../../studio/styles/2d/stickman-finance-2d/kit/KIT.md) (`createCharacter`, `getVisemeAt`, `samplePolyline`, directional `<feGaussianBlur>` motion blur with `0 0` settled lock):
   - **Trading Floor / Room Hook:** Grounded cast (legs + elliptical floor shadows) + screen-fixed upper-left **Live Odometer + Area Sparkline Card**.
   - **Balance-Sheet / Solvency Breach:** Dimmed room plate + cracking emblem/prop (Left) + **Equity vs. Loss Comparison Bar Chart** with dashed insolvency threshold & slammed rubber stamp (Right).
   - **Overhead Walnut Desk Dual-Document Split:** Tilted scrolling highlighted **Primary Ledger (`-1.1°`)** beside live animated **Multi-Year Escalation Bar + Trend Curve Chart (`+1.0°`)** with dashed threshold & callout pin.
   - **Diagonal Phone Skit:** Multi-voice 6-viseme lip-sync + speech bubbles + visual data irony (`REPORTED PROFIT` ticker vs. hidden `SECRET ACCT` sticky note) + deadpan side-eye/sweatdrop during the hard music silence drop.
   - **Macro / Geopolitical Map + Market Crash Card:** Copy `studio/styles/2d/stickman-finance-2d/kit/lib/{d3.min.js,topojson-client.min.js,countries-50m.json}` and render **Style A Vintage Parchment** via `d3.geoNaturalEarth1()` (framed with `.rotate([-centerLon, 0])` + `MultiPoint` `fitExtent`, built **once at startup** before `window.READY = true`) with concentric coastal ripples, real country borders, pulsing shockwaves on exact city `[lon, lat]`, geodesic dashed contagion arcs, and a bottom-right **Pro Area-Fill Market Crash Chart** (real Y/X ticks, vertical dashed event marker, translucent crimson area fill, white-ring tip dot, unobstructed drop callout).
   - **3-Panel Escalation & Outro:** Velocity-blurred 3-panel collapse (`0.0 px` settled blur) -> pure `#000000` italic typewriter intertitle -> quiet sunlit desk prop payoff (zero narration captions!).
3. Preload all plate images, run `window.render(0)`, then set `window.READY = true; document.body.dataset.ready = "1";`.

### Step 5 — Mandatory Autonomous Dual-Critic QA/QC Gate (`reva-qa`)
1. Run automated technical + visual anti-slop QC across `10–12` key beats (writes `qc/qc_sheet.jpg`, `qc/mobile_sheet.jpg`, `qc/qc_report.json`, and `qc/visual_lint.json`):
```powershell
python lab/kit/reva_render.py qc projects/<slug> --at <comma_beats> --size 1920x1080 --gl none --max-ms 33.0
```
2. Visually inspect BOTH `qc/qc_sheet.jpg` and `qc/mobile_sheet.jpg` (`360px` phone legibility) via `read_file`. Check specifically for: chart label vs. trend curve collisions, callout pin clearance above curves, grounded legs + shadows, zero burned-in subtitles on the final desk payoff, and crisp settled panels.
3. Run **Dual Critics** (`skills/reva-qa/SKILL.md`: Technical Critic A with `TREATMENT.md` + Blind Hostile Viewer & YPP Policy Critic B with NO `TREATMENT.md` excuses) via independent read-only subagents (`TypeName: "research"`) until both return `VERDICT: PASS`.

### Step 6 — Render Final Master MP4, Final Scorecard & Non-Blocking Review Board
```powershell
python lab/kit/reva_render.py video projects/<slug> --out projects/<slug>/out/<slug>.mp4 --size 1920x1080 --fps 30 --gl none --grain 0 --audio projects/<slug>/audio/master_audio.wav
python lab/kit/reva_render.py qa-video projects/<slug>/out/<slug>.mp4
python reva.py gate projects/<slug> --stage final --format documentary --commit-memory
```
Verify frame rate (`30 fps`), duration match, non-silent audio track, zero black/frozen corruption, and hand off both the final MP4 and the non-blocking `projects/<slug>/qc/review_board.html` (automated QC scorecard + MP4 player with 1-key timestamp flagger).
