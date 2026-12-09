---
name: simple-chart-econ-explainer
description: "Approved 2D umbrella style skill for Simple Chart Economic Explainer (Weird Protocol), covering BOTH Long-Form 16:9 (6-channel fusion + 1 continuous CC-BY music track) and Vertical Short 9:16 (approved v5 Casual Finance x Monkey Explains pure #FFFFFF whiteboard, handwritten storytelling, raw highlighted primary filings, 6-fps hand-drawn line boil, NO music). Use whenever creating, scaffolding, aligning, mixing, or QC-checking any 2D economic/finance explainer video or Short."
---

# Simple Chart Economic Explainer (`simple-chart-econ-explainer`)

Use this skill whenever building any **2D economic or finance explainer video** (Long 16:9 or Short 9:16) in the approved **Simple Chart Economic Explainer** umbrella style.

> **TRIPLE-CONFIRM LOCK (`CONFIRM · CONFIRM · CONFIRM`):**
> Before modifying locked style baselines (`studio/styles/2d/{simple-chart-econ-explainer,weird-protocol,weird-protocol-shorts,master-econ-fusion}/`), cast sprites, locked YouTube branding, voice, or core `lab/kit/` scripts, ALWAYS save a backup (`python lab/kit/wp_backup.py save "<label>" --pin`) and get **3 explicit user confirmations** first. *(Creating new episodes/Shorts inside `projects/<slug>/` does not require triple-confirm.)*

---

## 1. Format Routing (Pick One Before Scaffolding)

| Format | Aspect / Render | Style Guide | Visual Law | Audio Law |
|---|---|---|---|---|
| **Long 16:9** | `1920×1080 @ 24fps` | [`studio/styles/2d/master-econ-fusion/STYLE.md`](../../studio/styles/2d/master-econ-fusion/STYLE.md) + [`studio/styles/2d/weird-protocol/STYLE.md`](../../studio/styles/2d/weird-protocol/STYLE.md) | 6-channel fusion (Casual Finance receipts, Primate/Monkey comedy, HMW cutting-mat desk, TSCS mechanical data devices, ColdFusion obsidian stakes — zero topographic contour lines) | 1-shot **Clear 2** VO (`158–175 WPM` calm/crisp) + Long music vault currently **cleared/awaiting fresh tracks** (when added: 1 continuous track per video) + `scee-pro-v1` SFX at **`-20 dB` vs VO** (speech-ducked, `-18.5 LUFS`) |
| **Short 9:16** | `1080×1920 @ 24fps` | [`studio/styles/2d/weird-protocol-shorts/STYLE.md`](../../studio/styles/2d/weird-protocol-shorts/STYLE.md) | Approved **v5 Casual Finance × Monkey Explains**: 100% pure `#FFFFFF` white canvas (zero dark cards, zero dot-grid, zero subtitle bars), live word-by-word handwritten storytelling (`drawHandStory`), raw full-width primary filings with neon highlights (`drawRawFiling`), 6-fps hand-drawn line-boil skits + desk/pointer/peek acting | 1-shot **Clear 2** VO (`165–195 WPM` fast/exciting) + **NO MUSIC** (`--no-music`, strictly user-locked) + **8–10 sparse warm micro-pops** (`pop_clean`, `paper_rustle`, `paper_swipe`, `swish`, `cash_chime`, `marker_scribble`; ear-approved meme punchlines like `vine_boom`, `bruh`, `fart_meme`, `comic_boing` sparingly on true punchlines ONLY; NO `glass_crack` spam) at **`-25 dB` vs VO** (speech-ducked, `-18.5 LUFS`) |

- **Umbrella Guide & Kit:** [`studio/styles/2d/simple-chart-econ-explainer/STYLE.md`](../../studio/styles/2d/simple-chart-econ-explainer/STYLE.md) and [`studio/styles/2d/simple-chart-econ-explainer/kit/KIT.md`](../../studio/styles/2d/simple-chart-econ-explainer/kit/KIT.md)
- **Long Reference Masters:** `projects/fed-hike-nvidia-crash/out/weird_protocol_ep1_fed_nvidia_master.mp4` (published EP1) & `projects/fed-rate-trap-12min/out/fed_rate_trap_12min_v4_master.mp4`
- **Short Reference Master:** `projects/short-fed-nvidia-week/out/weird_protocol_short_v5_casual_monkey.mp4`

---

## 2. Standard Production Pipeline & Kit Commands

### Step A — Scaffold Project (Under `projects/<slug>/`)
- **Short 9:16:**
  ```powershell
  python studio/styles/2d/simple-chart-econ-explainer/kit/scee_new.py <slug> --format short --title "Working Title"
  ```
- **Long 16:9:**
  ```powershell
  python studio/styles/2d/simple-chart-econ-explainer/kit/scee_new.py <slug> --format long --title "Working Title" --chapters 6 --target-min 12
  ```
Both copy `shared/scee_draw.js` (`window.SCEE`) and all **40 animated Little Weirdo & Friends PNG sprites** into `projects/<slug>/shared/`.

### Step B — Generate Continuous 1-Shot VO + Split WPM Gate + Script-Forced Whisper Alignment
- **Locked Voice (Both Formats):** British Male **Clear 2** (`voice_ku4zdthyaei6`, `gemini-3.8-flash-tts`, Key #1). **Strictly separate Long vs. Short TTS pacing — NEVER mix:**
  - **Long 16:9 (`--format long`):** Calm, crisp, continuous (`158–175 WPM` sweet spot, PASS `150–185 WPM`, hook `0:00–0:35` `<= 188 WPM`; anchored on `fed-rate-trap-12min` `168.8 WPM` & `EP1` `160.0 WPM`). Prompt: `"warm, crisp, articulate, dryly witty British YouTube explainer — clear enunciation, comfortable engaging steady pace, sharp investigative wit"`. **NEVER** prompt `"speaking slowly"` or `"deliberate slow pacing"` (discharged `144.5 WPM` sleepy style is rejected).
  - **Short 9:16 (`--format short`):** Fast, punchy, exciting (`165–195 WPM` sweet spot, PASS `150–200 WPM`, hook `0:00–0:10` `<= 205 WPM`; `v4_vo.wav` `151.1 WPM` baseline). Prompt: `"energetic, punchy, witty British explainer — fast crisp storytelling, sharp hooks, lively playful emphasis, zero dragging"`.
- Always run Whisper with `--script` so domain terms (`WKSI`, `12b-25`, `NT 10-Q`, tickers, `$` numbers) and clipped initial words align with exact spelling and strictly monotonic timestamps, then pass Gate 1 WPM QC:
  ```powershell
  python lab/kit/wp_whisper.py projects/<slug>/audio/master_vo.wav --script projects/<slug>/audio/script.txt --out projects/<slug>/audio/master_words.json
  python lab/kit/wp_audio_qc.py projects/<slug>/audio/master_vo.wav --format short --words projects/<slug>/audio/master_words.json --target-sec 56
  ```
  *(For Long 16:9, pass `--format long --target-min 12`.)*

### Step C — Build Visuals Using `shared/scee_draw.js` + Freshly Captured Primary Filings
- **Creativity Law ("Kit = Floor, Never Ceiling"):** Use `shared/scee_draw.js` (`drawHandLineChart`, `drawHandBarChart`, `drawCurvedArrow`, `drawRubberStamp`, `drawMagnifier`, `drawTalkingWeirdo`, `drawPeekWeirdo`, etc.) to remove boilerplate — **always invent fresh topic-specific visual metaphors and custom skits every episode**, never cookie-cutter repeat old layouts!
- Always freshly check and capture real `.gov`/SEC/FRED/FOMC filings per news topic (not canned filing assets).
- Load sprites & filings via `SCEE.loadImages(map)` and draw via `SCEE.create(canvas, { images })`.
- Pre-warm `window.render(...)` across sample timestamps inside `.then(...)`, then set boolean `window.READY = true; document.body.dataset.ready = "1";` (never assign a Promise to `window.READY`).
- Keep `0` `ctx.shadowBlur` per frame so rendering stays `< 3 ms/frame`.
- **QC Gate (Mandatory Before Render):**
  - Short: `python lab/kit/reva_render.py qc projects/<slug>/ch1.html --size 1080x1920 --gl none`
  - Long: `python lab/kit/reva_render.py qc projects/<slug>/ch1.html --size 1920x1080 --gl none`
  - Always visually inspect `qc/qc_sheet.jpg`.

### Step D — Mix Master Audio (Pre-Baked `scee-pro-v1` 49-WAV Ear-Approved SFX & Meme Vault + Procedural When Needed)
All 49 WAVs (`21` core editorial foley + `28` ear-approved meme SFX/vocals including `vine_boom`, `bruh`, `yeet`, `fbi_open_up`, `fart_meme`, `spongebob_fail`, `windows_error`, `taco_bell`, etc.) in `lab/kit/sfx_vault/` are deduped, ear-approved, and normalized to `-20.0 dBFS` active RMS (raw originals preserved in `lab/kit/sfx_vault/raw/`; full natural tails preserved on all meme & comedy clips; re-bake anytime via `python lab/kit/sfx_vault_bake.py`). **Procedural SFX generation** (`lab/kit/reva_sfx.py` primitives or custom warm-EQ'd synthesis matched to `-20 dBFS` `scee-pro-v1`) is explicitly allowed whenever a specific beat needs a custom sound not in the vault. Use meme & comedy punchlines sparingly on genuine comedic beats only.
- **Short 9:16 (NO music, `-25 dB` speech-ducked SFX, auto `-18.5 LUFS`):**
  ```powershell
  python lab/kit/wp_master_mix.py projects/<slug> --chapters 1 --vo audio/master_vo.wav --no-music --sfx-rel-db -25 --out audio/master_mix.wav
  ```
- **Long 16:9 (`-20 dB` speech-ducked SFX, auto `-18.5 LUFS`; pass `--no-music` until fresh Long music tracks are added to `lab/kit/music_vault/`):**
  ```powershell
  python lab/kit/wp_master_mix.py projects/<slug> --chapters 1,2,3,4,5,6 --out audio/master_mix.wav
  ```

### Step E — Render, Stitch, Upload Kit & Checkpoint
- Render & stitch via `lab/kit/wp_stitch.py` (auto portrait 9:16 montage + `2.0s` freeze check for Shorts; `--parallel 2` supported for faster Long chapter renders).
- **Post-Render Upload Kit (User Preference — Always Expect After Render):**
  ```powershell
  python studio/styles/2d/simple-chart-econ-explainer/kit/scee_publish_kit.py projects/<slug> --format short|long
  ```
  Always cross-check A/B Titles and the locked **All-White `#FFFFFF` Thumbnail** against **BOTH the exact opening hook (`0:00–0:20`) AND the whole video payoff** so title & thumbnail never feel off from the actual video.
- Save pinned checkpoints before major changes using `python lab/kit/wp_backup.py save "<label>" --pin --project projects/<slug>`.
