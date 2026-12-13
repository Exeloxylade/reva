# Weird Protocol Finance Channel (`weird-protocol-finance-channel`)

> **Status:** `APPROVED` (2026-12-10)
> **TRIPLE-CONFIRM LOCK (`CONFIRM · CONFIRM · CONFIRM`):**
> Before modifying this approved channel style, the 6-channel blueprint (`master-econ-fusion`), Shorts style (`weird-protocol-shorts`), cast sprites, locked YouTube branding, voice, or core `lab/kit/` scripts, ALWAYS ask the user **3 explicit confirmations** first (1. Confirm exact change vs. testing in a single episode, 2. Confirm backup checkpoint via `wp_backup.py save`, 3. Final Confirm to apply) — NEVER silently overwrite locked baseline files. *(Normal new episode/Short creation inside `projects/<slug>/` does not require triple-confirm.)*

---

## 1. Two Approved Formats Under One Style

| Format | Aspect / Spec | Visual Blueprint | Music Rule | SFX Rule (`scee-pro-v1`) | Reference Masters |
|---|---|---|---|---|---|
| **Long 16:9** | `1920×1080 @ 24fps` | **Original 1st (`v4`) & 2nd (`EP1`) HTML/CSS/SVG 6-Channel Fusion + Fast Creative Pacing (`10–18s/scene`, `8–12` scenes/chapter)**: **30% Casual Finance** (`#FFFFFF` dot-grid + `4–10s` `.doc-viewport` flashes), **25% TSCS** (odometers, 3D cubes, hairline charts, dominoes, maps), **15% ColdFusion** (obsidian stakes + 20–25% B-roll/plates), **12% HMW** (green mat `<= 15%`), **12% Primate** (3–4 lively skits + custom cartoon machines/props every chapter), **6% Monkey** (snappy cuts + active Little Weirdo & Friends acting `>= 2/min`) | **Steady Unducked CC0 Score (`-18.5 dB` vs VO, ZERO ducking):** `3–4` ear-verified CC0/Public Domain Freesound/Openverse mood beds (ZERO Suno) + **mandatory hard total silence drops** (`0.3–1.5s`) before deadpan punchlines + gentle outro bloom | **LOUD Unducked Meme-Rich SFX (`-7.0 dB` vs VO, ZERO ducking):** **`24–50 SFX/min`** using meme & comedy SFX generously (`>= 35%` meme/comedy hits like `vine_boom`, `bruh`, `crickets`, `spongebob_fail`, `taco_bell`, `windows_error`, `rubber_duck`, `comic_boing`, `undertaker_bell`, `fbi_open_up`, `wowwww`, `yeet`, `oof`; `< 25%` `ui_click`), broadcast `-18.5 LUFS` | Published EP1 (2nd): `projects/fed-hike-nvidia-crash/out/weird_protocol_ep1_fed_nvidia_master.mp4`<br>6-Channel Gold Benchmark (1st): `projects/fed-rate-trap-12min/out/fed_rate_trap_12min_v4_master.mp4` |
| **Short 9:16** | `1080×1920 @ 24fps` | Approved v5 Casual Finance × Monkey Explains ([`../weird-protocol-shorts/STYLE.md`](../weird-protocol-shorts/STYLE.md)): 100% pure `#FFFFFF` white canvas, live handwritten storytelling, raw highlighted primary filings, 6-fps hand-drawn line boil | **NO MUSIC** (strictly user-locked via `--no-music`) | **LOUD Unducked Meme & Comedy SFX** at **`-9.5 dB` vs active VO** (ZERO ducking), broadcast `-18.5 LUFS` | `projects/short-fed-nvidia-week/out/weird_protocol_short_v5_casual_monkey.mp4` (`56.0s`, `-18.50 LUFS`, `ZERO_FREEZES`) |

---

## 2. Shared Production Laws (Both Formats)

1. **Original Cast (`40` Animated PNG Sprites):** Always use our original **Little Weirdo & Friends** cast in [`../weird-protocol/assets/sprites/`](../weird-protocol/assets/sprites/) (24 Little Weirdo poses/cycles + Capybara, Suit Frog, Fat Meme Cat, Macro icons). Zero cloned gorillas, stickmen, or third-party channel logos.
2. **Voice, Script Duration Budgeting & Natural `1.00×` Stability Law (Same British Clear 2 Voice, Split Pacing Profiles — NEVER Time-Stretch VO!):**
   - **Locked Voice (Both Formats):** British Male **Clear 2** (`voice_ku4zdthyaei6`, `gemini-3.8-flash-tts`, Key #1).
   - **Duration & `1.00×` Speed Law:** Estimate target runtime **at scripting time** from natural word budgets (`~150 WPM` Long, `~165 WPM` Short). Once TTS generates the VO WAV, **NEVER apply `atempo`, speedup, or slowdown time-stretching** — slight post-VO duration variance (`-20%` to `+25%`) is accepted because natural voice stability outranks exact clock length.
   - **Long 16:9 (`--format long` — Natural `1.00×` Calm, Crisp, Continuous):**
     - **WPM:** Natural `1.00×` sweet spot **`138–175 WPM`**, PASS **`130–185 WPM`** (FAIL `< 120` or `> 198`), hook `0:00–0:35` `<= 195 WPM`.
     - **Directing Style:** `"warm, crisp, articulate, dryly witty British YouTube explainer — clear enunciation, comfortable engaging steady pace, sharp investigative wit"`.
     - **Discharged / Banned (`#3` Guard):** NEVER prompt `"speaking slowly"`, `"slowly and clearly"`, or `"deliberate slow pacing"` (avoids sleepy drag without resorting to post-TTS speedups).
   - **Short 9:16 (`--format short` — Natural `1.00×` Fast, Punchy, Exciting):**
     - **WPM:** Natural `1.00×` sweet spot **`150–195 WPM`**, PASS **`138–200 WPM`** (FAIL `< 128` or `> 212`), hook `0:00–0:10` `<= 210 WPM`.
     - **Directing Style:** `"energetic, punchy, witty British explainer — fast crisp storytelling, sharp hooks, lively playful emphasis, zero dragging"`.
   - Always verify natural `1.00×` stability and voice dynamics before coding visuals with `python lab/kit/wp_audio_qc.py <vo.wav> --format long|short --words <words.json>` (automatically flags `TIME_STRETCHED_VO` if `atempo` was applied).
3. **Script-Forced Word Alignment (`wp_whisper.py --script`):** Always pass the ground-truth script via `--script` so domain terms (`WKSI`, `12b-25`, `NT 10-Q`, tickers, `$` figures) and clipped initial words keep exact display spelling and strictly monotonic millisecond timestamps.
4. **LOUD Unducked Meme-Rich SFX Vault (`scee-pro-v1`, 49 Ear-Approved WAVs) & Steady Unducked CC0 Long Music:**
   - **ZERO Audio Ducking (`no sidechaincompress`):** Neither SFX nor Music ducks dynamically.
   - **LOUD Meme-Rich SFX (`-7.0 dB` vs VO on Long, `-9.5 dB` on Short):** All 49 WAVs (`21` core editorial foley + `28` ear-approved meme SFX & vocal punchlines) in [`lab/kit/sfx_vault/`](../../../../lab/kit/sfx_vault/manifest.json) stay loud, crisp, and unducked above the music bed! Use meme & comedy SFX (`vine_boom`, `bruh`, `crickets`, `spongebob_fail`, `taco_bell`, `among_us_reveal`, `windows_error`, `windows_startup`, `rubber_duck`, `comic_boing`, `undertaker_bell`, `mission_failed`, `wowwww`, `yeet`, `oof`, `fbi_open_up`, `no_god_please_no`, `drum_roll`, `heavenly_music`, `fart_meme`, `disappear_scream`, `why_are_you_running`, `hey_what_happened`) **generously and as much as possible** (`>= 35%` of total SFX; keep boring `ui_click`/`mouse_click` `< 25%`).
   - **Long 16:9 Steady CC0 Music Arc (`-18.5 dB` vs VO, ZERO ducking, ZERO Suno):** Source **3–4 distinct ear-verified CC0 / Public Domain** Openverse/Freesound beds per Long episode into `projects/<slug>/audio/music/`, author `audio/master_music_cues.json` with mandatory **`silence_drops`** (`0.3–1.5s` hard total 0.0 silence before punchlines/reveals) + **`outro_bloom`**, and verify by ear via `read_file`. **Shorts 9:16 stay strictly NO MUSIC (`--no-music`).**
5. **Fast Creative Pacing (`10–18s/scene`) & Anti-Data-Overload Law:**
   - Limit spoken narration to **1–2 headline numbers per beat** (~10–14 memorable numbers per 16-min episode — ZERO Wall Street spreadsheet dumps!), translate every finance trick into a hilarious everyday human analogy, and weave dry British jokes/skits every `20–35s`.
   - Build **`8–12` distinct fast scenes per chapter (`10–18s/scene`)**: flash real SEC/FRED receipts for **`4–10s` max** then rip/cut into **bespoke animated SVG cartoon gags & physical machines** (shredders, conveyor belts, collapsing towers, trapdoors, stamps, debt bombs) with active **Little Weirdo & Friends** comedy reactions (`>= 2/min`)!
6. **Zero-Lag 2D Canvas Performance:** Avoid heavy `ctx.shadowBlur` per frame; pre-warm `window.render(...)` during asset load before setting `window.READY = true` and `document.body.dataset.ready = "1"`.
7. **Creativity Law — "Kit = Floor, Never Ceiling":** Reusable helpers in `kit/scee_draw.js` exist strictly to save boilerplate. Every new video MUST still invent fresh topic-specific hand-drawn visual metaphors, custom props, and physical comedy skits — never cookie-cutter repeat old layouts!
8. **Post-Render Upload Kit & Hook/Video Alignment Preference:** After every completed video, expect the user to request the YouTube Upload Kit (`kit/scee_publish_kit.py`): A/B Titles, Description (with chapters & music credits on Long only, no music credits on Short), Tags, and locked **All-White `#FFFFFF` Thumbnail** — ALWAYS cross-checked against BOTH the exact opening hook (`0:00–0:20`) AND the whole video payoff so Title and Thumbnail never feel off from the actual video.

---

## 3. Reusable Style Kit (Long & Short)

All reusable drawing helpers, starters, upload-kit builder, and project scaffolding for **both 9:16 Shorts and 16:9 Long-form** live directly under this style in [`kit/KIT.md`](kit/KIT.md):
- `kit/scee_draw.js` — Resolution-aware 2D canvas drawing engine (`SCEE.loadImages`, `SCEE.create`, 6-fps hand-drawn line boil, `drawHandStory`, `drawRawFiling`, `drawCasualDesk`, `sketchRect`, `sketchLine`, `drawSpeechBubble`, `drawCashBill`, `drawGpuChip`, `drawSketchedPaper`, `drawRedMarkerX`, `popEntrance`, `drawCurvedArrow`, `drawRubberStamp`, `drawMagnifier`, `drawHandBarChart`, `drawHandLineChart`, `drawTalkingWeirdo`, `drawPeekWeirdo`).
- `showcase/kit_v2_showcase_9x16.jpg` & `showcase/kit_v2_showcase_16x9.jpg` — Visual contact sheets proving every kit v2 primitive.
- `kit/short_starter.html` — Ready-to-render `1080×1920` Short starter (`reva_render.py qc` verified).
- `kit/long_starter.html` — Ready-to-render `1920×1080` **Original 1st (`v4`) & 2nd (`EP1`) HTML/CSS/SVG 6-Channel Fusion starter** (`shared/fusion_style.css` + `shared/weird_protocol_kit.js`; copied to `fusion_starter.html` by `scee_new.py --format long`).
- `kit/scee_new.py` — One-command scaffolder for `--format short` or `--format long`.
- `kit/scee_publish_kit.py` — Hook-aligned YouTube Upload Kit generator (`out/upload_kit.md`).
