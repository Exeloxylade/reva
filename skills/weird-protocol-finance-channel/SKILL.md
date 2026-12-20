---
name: weird-protocol-finance-channel
description: "Approved 2D umbrella style skill for Weird Protocol Finance Channel (Weird Protocol), routing Long-Form 16:9 to `studio/styles/2d/weird-protocol/style.json` (6-channel HTML/CSS/SVG fusion, level-matched unducked meme-rich SFX at -15.5 dB vs VO, steady unducked CC0 score w/ hard silence drops) and Vertical Short 9:16 to `studio/styles/2d/weird-protocol-shorts/style.json` (approved v5 Casual Finance x Monkey Explains pure #FFFFFF whiteboard, 6-fps hand-drawn line boil, level-matched SFX at -15.5 dB vs VO, NO music). Use whenever creating, scaffolding, aligning, mixing, or QC-checking a Weird Protocol Finance Channel video or Short."
---

# Weird Protocol Finance Channel (`weird-protocol-finance-channel`)

**For narrated episodes** — Read [the writing guide](../../studio/SCRIPTING.md) and run `python reva.py brief projects/<slug>` before drafting. The agent selects an original angle, maps claims to sources, and writes toward a concrete payoff. Check the opening and ending against the brief before TTS. Never force a speech pattern for points.

Use this skill ONLY when producing or discussing a **Weird Protocol Finance Channel** Long 16:9 or Short 9:16 video. Stay strictly inside this style's own `style.json`, `STYLE.md`, `showcase/`, and matching projects (`python reva.py focus weird-protocol` + `python reva.py styles inspect weird-protocol`) — never browse, read, or bring up unrelated styles unless the user explicitly asks.

> **STYLE ISOLATION & ENFORCED IMMUTABILITY LOCK:**
> - **Single Source of Truth:** All exact audio/video/boundary parameters live in [`studio/styles/2d/weird-protocol/style.json`](../../studio/styles/2d/weird-protocol/style.json) (Long 16:9) and [`studio/styles/2d/weird-protocol-shorts/style.json`](../../studio/styles/2d/weird-protocol-shorts/style.json) (Short 9:16) — read automatically via `projects/<slug>/project.json`.
> - **NEVER edit approved baselines in-place** (`studio/styles/2d/{weird-protocol,weird-protocol-shorts,weird-protocol-finance-channel,master-econ-fusion}/`). Approved styles are SHA-256 locked (`python reva.py styles verify`) and guarded by `.agents/scripts/guard_locked_styles.py`. To experiment with a new direction, run `python reva.py styles fork weird-protocol weird-protocol-v2` into `studio/styles/sandbox/` first!
> - **Freeze completed episodes:** Once a master MP4 is finished, run `python reva.py project freeze projects/<slug>` so future learning or experiments cannot touch it.

---

## Continuous SFX learning

Follow [sound direction](../../studio/SFX.md) for both formats. Read the refreshed `qc/sfx_direction.json` at brief time. After voice alignment and before authoring `window.EV`, write timed action beats, run `python reva.py sfx plan projects/<slug> --format short|long` and use the resulting shortlist. Listen to the mixed opening, a dense explanation and a punchline. Preserve the actual role and action note on each cue.

After stitching, run `python reva.py sfx capture <exact.mp4> --events projects/<slug>/audio/master_events.json` with the matching sheet. Only when the user approves a cut, picks it for posting or confirms publication, run `python reva.py sfx add <exact.mp4> --status approved|selected|posted` using that decision. A final render, successful gate or generated upload kit never implies selection. For an external reference use `--status reference` or `python reva.py sfx study <study>`. No per-cue ratings or score changes.

## 1. Format Routing (Strictly Split Profiles — Never Mix Long & Short Kits!)

| Format | Pinned `style_id` | Aspect / Render | Visual Law | Audio Law (`style.json`) |
|---|---|---|---|---|
| **Long 16:9** | `weird-protocol` | `1920×1080 @ 24fps` | **HTML/CSS/SVG 6-Channel Fusion** (`shared/fusion_style.css` + `shared/weird_protocol_kit.js`, NEVER Short canvas `scee_draw.js`!) + **Fast Creative Pacing (`10–18s/scene`, `8–12` scenes/chapter)**: **30% Casual Finance** (`#FFFFFF` dot-grid + `4–10s` `.doc-viewport` flashes), **25% TSCS** (odometers, 3D cubes, hairline charts, dominoes, optional `editorial_map_kit.js` maps), **15% ColdFusion** (obsidian stakes + 20–25% B-roll/plates), **12% HMW** (green mat `<= 15%`), **12% Primate** (3–4 lively multi-voice skits + custom animated SVG machines/props), **6% Monkey** (snappy cuts + active Little Weirdo & Friends reactions `>= 2/min`) | 1-shot **Clear 2** VO (natural `1.00×`, `138–175 WPM` — never `atempo`) + **ZERO DUCKING** + **Level-Matched Unducked Meme-Rich SFX (`-15.5 dB` vs VO, 50 ms max-RMS leveled per `style.json` `audio.sfx_level_match`, `>= 35%` meme/comedy hits, `< 25%` `ui_click`)** + **Steady Unducked CC0 Multi-Mood Score (`-18.5 dB` vs VO, 3–4 Freesound/Openverse beds, ZERO Suno, mandatory `0.3–1.5s` hard silence drops, gentle outro bloom, `-18.5 LUFS`)** |
| **Short 9:16** | `weird-protocol-shorts` | `1080×1920 @ 24fps` | Approved **v5 Casual Finance × Monkey Explains** (`shared/scee_draw.js`, ZERO `fusion_style.css`/`weird_protocol_kit.js`): 100% pure `#FFFFFF` white canvas (zero dark cards, zero dot-grid, zero subtitle bars), live word-by-word handwritten storytelling (`drawHandStory`), raw full-width primary filings (`drawRawFiling`), 6-fps hand-drawn line-boil skits + desk/pointer/peek acting | 1-shot **Clear 2** VO (natural `1.00×`, `150–195 WPM` fast/exciting — never `atempo`) + **NO MUSIC** (`allow_music: false` enforced by `style.json`) + **Level-Matched Unducked Meme & Comedy SFX (`-15.5 dB` vs VO, 50 ms max-RMS leveled per `style.json` `audio.sfx_level_match`, ZERO ducking, `-18.5 LUFS`)** |

- **Umbrella Guide & Kit:** [`studio/styles/2d/weird-protocol-finance-channel/STYLE.md`](../../studio/styles/2d/weird-protocol-finance-channel/STYLE.md) and [`studio/styles/2d/weird-protocol-finance-channel/kit/KIT.md`](../../studio/styles/2d/weird-protocol-finance-channel/kit/KIT.md)
- **Long Reference Masters:** `projects/fed-hike-nvidia-crash/out/weird_protocol_ep1_fed_nvidia_master.mp4` (published EP1) & `projects/fed-rate-trap-12min/out/fed_rate_trap_12min_v4_master.mp4`
- **Short Reference Master:** `projects/short-fed-nvidia-week/out/weird_protocol_short_v5_casual_monkey.mp4`

---

## 2. Standard Production Pipeline & Kit Commands

### Step A — Scaffold Project & Pin `project.json` Lockfile (Under `projects/<slug>/`)
- **Short 9:16** (pins `style_id: "weird-protocol-shorts"`, copies ONLY `scee_draw.js` + 40 sprites):
  ```powershell
  python studio/styles/2d/weird-protocol-finance-channel/kit/scee_new.py <slug> --format short --title "Working Title"
  ```
- **Long 16:9** (pins `style_id: "weird-protocol"`, copies ONLY `fusion_style.css` + `weird_protocol_kit.js` + 40 sprites — omits `scee_draw.js` so Long & Short engines never mix):
  ```powershell
  python studio/styles/2d/weird-protocol-finance-channel/kit/scee_new.py <slug> --format long --title "Working Title" --chapters 6 --target-min 12
  ```

### Step B — Story-First Script, Gate 0–1 (BEFORE TTS), 1-Shot VO & Whisper Alignment
- **Story & Comedy First — Anti-Data-Overload Law:** Keep every core fact SEC/FRED-verified, limit spoken scenes to **1–2 headline numbers per beat** (~10–14 memorable numbers across a 16-min Long episode — never 40+ footnote dumps), translate accounting tricks into hilarious everyday human analogies, and deliver dry British wit/payoffs every `~20–35s` (plus 3–4 multi-voice comedy skits per Long episode).
- Run `python reva.py gate projects/<slug> --stage script` — format auto-resolves from `project.json`. Fix any `FAIL` BEFORE calling TTS.
- **Locked Voice & Natural `1.00×` Stability Law:** British Male **Clear 2** (`voice_ku4zdthyaei6`, `gemini-3.8-flash-tts`). Estimate runtime during scripting (`~150 WPM` Long / `~165 WPM` Short). **NEVER apply `atempo` speedup/slowdown after VO generation.**
  - **Long 16:9:** `reva_tts.js --by-chapter --chapter-pause 1.8`, split turns at ironic/emotional pivots, cycle all 4 vocal registers + `<long pause>` breathers (`14–20%`), optionally mix 3–4 multi-voice comedy skits (`Algenib`, `Puck`, `Kore`). NEVER prompt `"speaking slowly"`.
  - **Short 9:16:** Energetic, punchy, witty British explainer (`150–195 WPM`, crisp inline tags `<short pause>`, `<breath>`, `<pff>`, `<chuckle>`).
- Align words with `--script` and pass Gate 2 Voice Dynamics QC:
  ```powershell
  python lab/kit/wp_whisper.py projects/<slug>/audio/master_vo.wav --script projects/<slug>/audio/script.txt --out projects/<slug>/audio/master_words.json
  python reva.py gate projects/<slug> --stage audio --audition
  ```

### Step C — Build Visuals, Run Style-Boundary Gate & Live Browser Preview First
- **Long 16:9:** Build on `shared/fusion_style.css` + `shared/weird_protocol_kit.js`. Flash real SEC/FRED receipts (`data-role="evidence-doc"`) for **`4–10s` max**, then rip/cut into bespoke animated cartoon machines, physical visual metaphors, and active **Little Weirdo & Friends** reactions (`>= 2/min`). For custom illustrated props, generate **style-locked transparent PNG cutouts** via `python reva.py flow generate --project projects/<slug> --kind png --aspect 1:1 --prompt "..." --out projects/<slug>/assets/props/<prop>.png` (or `--kind svg` for scalable vectors, `--kind image` ONLY for full-bleed plates). For maps, reuse `skills/vector-world-map/` (`editorial-white` / `obsidian-radar`), `skills/map-video/`, or `skills/editorial-datacenter-map/` — NEVER hand-code fake map polygons.
- **Short 9:16:** Build on pure `#FFFFFF` 2D Canvas (`shared/scee_draw.js`).
- **Anti-Dashboard Law:** Max 1 focal visual idea per shot — never cram 4+ rounded UI cards or `> 35` non-filing words onto one frame.
- **Automated Visual + Style-Boundary Gates + Live Browser Preview (BEFORE MP4 Render):**
  ```powershell
  python lab/kit/reva_render.py qc projects/<slug>/ch1.html --gl none
  python reva.py gate projects/<slug> --stage style
  python reva.py preview projects/<slug>
  ```
  Verify `qc/qc_sheet.jpg`, `qc/mobile_sheet.jpg`, `qc/style_lint.json` (`0` cross-style leaks), Dual Critics (`skills/reva-qa/SKILL.md`), and live browser preview (`http://127.0.0.1:8765/<slug>/preview.html`) BEFORE running `wp_stitch.py --render`!

### Step D — Profile-Driven Master Audio Mix (`wp_master_mix.py`)
`wp_master_mix.py` automatically loads all mix parameters from `projects/<slug>/project.json` -> `style.json` (ZERO ducking, **`-15.5 dB`** Long & Short level-matched meme-rich SFX from the 49-WAV `lab/kit/sfx_vault/`, `-18.5 dB` unducked CC0 Long music with `silence_drops`, auto-enforced `--no-music` on Shorts, `-18.5 LUFS`).
- **Per-Cue 50 ms Max-RMS Leveling (Mandatory before final mix):** Raw vault WAVs are normalized to `-20 dBFS` average RMS (including quiet tails), so short/spiky sounds otherwise hit `4–6 dB` hotter than softer cues. Before mixing, match each `EV` entry's `gain = 10 ** ((target - raw_50ms_max_rms_dbfs) / 20)` (clamped `0.14..0.68`) using `style.json` `audio.sfx_level_match` (`-24.5 dBFS` short punch accents, `-26.5 dBFS` subtle transitions/stings, `-28.0 dBFS` sustained melodic stings, `-30.5 dBFS` under-VO `drum_roll`/`money_counter`; caps `rubber_duck <= 0.42`, `money_counter <= 0.20`), and avoid stacking two SFX within `< 0.25s`.
- **Short 9:16:**
  ```powershell
  python lab/kit/wp_master_mix.py projects/<slug> --chapters 1 --vo audio/master_vo.wav --out audio/master_mix.wav
  ```
- **Long 16:9** (source 3–4 ear-verified CC0/Public Domain beds into `audio/music/` — ZERO Suno — author `audio/master_music_cues.json` with `silence_drops` & `outro_bloom`, verify preview MP3 by ear via `read_file`):
  ```powershell
  python lab/kit/wp_master_mix.py projects/<slug> --chapters 1,2,3,4,5,6 --preview-mp3 --out audio/master_mix.wav
  ```

### Step E — Render, Stitch, Upload Kit, Final Gate & Freeze Finished Project
- Render & stitch via `lab/kit/wp_stitch.py` (reads size/fps from `project.json` -> `style.json` and checks `style_lint.json` alongside anti-slop gates).
- Generate hook-aligned Upload Kit, build & feed-test the `1280×720` thumbnail following **Section 3** ([`references/THUMBNAILS.md`](references/THUMBNAILS.md)), run Final Gate, and **freeze the completed project** so future work cannot contaminate it:
  ```powershell
  python studio/styles/2d/weird-protocol-finance-channel/kit/scee_publish_kit.py projects/<slug> --format short|long
  python reva.py gate projects/<slug> --stage final --commit-memory
  python reva.py project freeze projects/<slug>
  ```
- Save pinned checkpoints before major changes via `python lab/kit/wp_backup.py save "<label>" --pin --project projects/<slug>`.

---

## 3. Approved Thumbnail & Title Direction (Creativity-First)

Read [`references/THUMBNAILS.md`](references/THUMBNAILS.md) and inspect [`references/APPROVED_15_HITS_SHEET.jpg`](references/APPROVED_15_HITS_SHEET.jpg) whenever designing thumbnails or upload-kit titles for Weird Protocol. Full-res `1280×720` reference PNGs, `hits.json`, and `24` offline OFL display fonts live permanently in `studio/thumbnails/weird-protocol/`.

- **Approved families (`15` hits):** **Group A — Clear White** (`#01`–`#08`), **Group B — Hybrid Proof, 3D & Editorial Paper** (`#09`–`#13`), and **Group C — Plain Bold Solid/Grid Color** (`#15`, `#16`, and fresh clean plain-color equivalents). **Excluded by default:** `#14` (dark ocean iceberg) and **Group D** (`#17`–`#20`, dark/noir plates). **Zero real human faces.**
- **Text & titles:** Write **descriptive, appealing, self-explanatory** thumbnail text (clear at `340px` width; do **not** force `?` on every thumbnail — mix `.`, `?`, quotes, and direct comparisons naturally). Keep exact `$` / `%` / technical proof on the thumbnail and plain-English curiosity/stakes in the title (`46–55` chars sweet spot, avoid repeating the thumbnail sentence verbatim).
- **Creativity & safe zone:** Mix official SVG logos, clean real-data charts, real highlighted SEC filings, transparent Little Weirdo sprites, and clean 2K illustrations. **Vary layouts creatively** across uploads (never lock into one cookie-cutter left-text/right-chart grid). Keep text and chart x-axis labels out of YouTube's bottom-right timestamp pill (`x >= 1080, y >= 625`), and test finalists inside `studies/thumbnail-title-mastery-6ch/yt_feed_sim.html` (Dark + Light + Mobile) before handoff.
