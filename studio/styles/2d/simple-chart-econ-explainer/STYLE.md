# Simple Chart Economic Explainer (`simple-chart-econ-explainer`)

> **Status:** `APPROVED` (2026-12-10)
> **TRIPLE-CONFIRM LOCK (`CONFIRM · CONFIRM · CONFIRM`):**
> Before modifying this approved channel style, the 6-channel blueprint (`master-econ-fusion`), Shorts style (`weird-protocol-shorts`), cast sprites, locked YouTube branding, voice, or core `lab/kit/` scripts, ALWAYS ask the user **3 explicit confirmations** first (1. Confirm exact change vs. testing in a single episode, 2. Confirm backup checkpoint via `wp_backup.py save`, 3. Final Confirm to apply) — NEVER silently overwrite locked baseline files. *(Normal new episode/Short creation inside `projects/<slug>/` does not require triple-confirm.)*

---

## 1. Two Approved Formats Under One Style

| Format | Aspect / Spec | Visual Blueprint | Music Rule | SFX Rule (`scee-pro-v1`) | Reference Masters |
|---|---|---|---|---|---|
| **Long 16:9** | `1920×1080 @ 24fps` | 6-Channel Fusion ([`../master-econ-fusion/STYLE.md`](../master-econ-fusion/STYLE.md) + [`../weird-protocol/STYLE.md`](../weird-protocol/STYLE.md)) | **Awaiting fresh Long music** (previous 5 CC-BY tracks deleted by user; Shorts stay NO music; when music is added, use 1 continuous track per Long video) | Calibrated **`-20 dB` vs active VO**, speech-envelope sidechain ducked (`10–15/min`), broadcast `-18.5 LUFS` | Published EP1: `projects/fed-hike-nvidia-crash/out/weird_protocol_ep1_fed_nvidia_master.mp4`<br>6-Channel Code Benchmark: `projects/fed-rate-trap-12min/out/fed_rate_trap_12min_v4_master.mp4` |
| **Short 9:16** | `1080×1920 @ 24fps` | Approved v5 Casual Finance × Monkey Explains ([`../weird-protocol-shorts/STYLE.md`](../weird-protocol-shorts/STYLE.md)): 100% pure `#FFFFFF` white canvas, live handwritten storytelling, raw highlighted primary filings, 6-fps hand-drawn line boil | **NO MUSIC** (strictly user-locked via `--no-music`) | Sparse **`8–10` warm cartoon/paper micro-pops** per 60s at **`-25 dB` vs active VO**, speech-envelope sidechain ducked, broadcast `-18.5 LUFS` (no `cinema_boom` / `glass_crack`) | `projects/short-fed-nvidia-week/out/weird_protocol_short_v5_casual_monkey.mp4` (`56.0s`, `-18.50 LUFS`, `ZERO_FREEZES`) |

---

## 2. Shared Production Laws (Both Formats)

1. **Original Cast (`40` Animated PNG Sprites):** Always use our original **Little Weirdo & Friends** cast in [`../weird-protocol/assets/sprites/`](../weird-protocol/assets/sprites/) (24 Little Weirdo poses/cycles + Capybara, Suit Frog, Fat Meme Cat, Macro icons). Zero cloned gorillas, stickmen, or third-party channel logos.
2. **Voice & Split TTS Pacing (Same British Clear 2 Voice, Two Separate Pacing Profiles — NEVER Mix!):**
   - **Locked Voice (Both Formats):** British Male **Clear 2** (`voice_ku4zdthyaei6`, `gemini-3.8-flash-tts`, Key #1).
   - **Long 16:9 (`--format long` — Calm, Crisp, Continuous):**
     - **WPM:** Sweet spot **`158–175 WPM`**, PASS **`150–185 WPM`**, hook `0:00–0:35` `<= 188 WPM` (anchored on approved `#1` `fed-rate-trap-12min` at `168.8 WPM` and `#2` `EP1` at `160.0 WPM`).
     - **Directing Style:** `"warm, crisp, articulate, dryly witty British YouTube explainer — clear enunciation, comfortable engaging steady pace, sharp investigative wit"`.
     - **Discharged / Banned (`#3` Guard):** NEVER prompt `"speaking slowly"`, `"slowly and clearly"`, or `"deliberate slow pacing"` (discharged `fed-nvidia-same-week` `144.5 WPM` sluggish delivery is rejected by `wp_audio_qc.py --format long`).
   - **Short 9:16 (`--format short` — Fast, Punchy, Exciting):**
     - **WPM:** Sweet spot **`165–195 WPM`**, PASS **`150–200 WPM`**, hook `0:00–0:10` `<= 205 WPM` (`#4` `v4_vo.wav` at `151.1 WPM` accepted as baseline; target faster Casual Finance `187` / Monkey Explains `167` energy).
     - **Directing Style:** `"energetic, punchy, witty British explainer — fast crisp storytelling, sharp hooks, lively playful emphasis, zero dragging"`.
   - Always verify narration pacing before coding visuals with `python lab/kit/wp_audio_qc.py <vo.wav> --format long|short --words <words.json>`.
3. **Script-Forced Word Alignment (`wp_whisper.py --script`):** Always pass the ground-truth script via `--script` so domain terms (`WKSI`, `12b-25`, `NT 10-Q`, tickers, `$` figures) and clipped initial words keep exact display spelling and strictly monotonic millisecond timestamps.
4. **Unified Warm SFX Library (`scee-pro-v1`, 49 Ear-Approved WAVs + Procedural When Needed):** All 49 WAVs (`21` core editorial foley + `28` ear-approved meme SFX & vocal punchlines, deduped & ear-verified) in [`lab/kit/sfx_vault/`](../../../../lab/kit/sfx_vault/manifest.json) are normalized to `-20.0 dBFS` active RMS (untouched originals preserved permanently in `lab/kit/sfx_vault/raw/`). Foley keeps warm `1400–1950 Hz` LPF + `-5.5 dB @ 2.2 kHz` voice-pocket carve; `meme_fx` (`2.8 kHz` LPF) and `meme_vocal` (`4.8 kHz` clear vocal anti-hiss LPF) preserve full natural comedic tails — never cut too fast or hard! Use meme punchlines (`vine_boom`, `bruh`, `yeet`, `fbi_open_up`, `fart_meme`, `comic_boing`, etc.) **sparingly** on genuine comedic beats only. **Procedural SFX generation** (`lab/kit/reva_sfx.py` primitives or custom warm-EQ'd procedural numpy/scipy synthesis matched to `-20 dBFS` `scee-pro-v1`) is also explicitly **allowed whenever a beat needs a custom sound not in the vault**. Mix both Long and Short through `lab/kit/wp_master_mix.py` (auto `-18.5 LUFS` loudnorm).
5. **Raw Primary-Source Evidence:** Always freshly inspect and capture real `.gov`, SEC EDGAR, FRED, and FOMC primary filings per topic — never reuse stale captures or fake official documents.
6. **Zero-Lag 2D Canvas Performance:** Avoid heavy `ctx.shadowBlur` per frame; pre-warm `window.render(...)` during asset load before setting `window.READY = true` and `document.body.dataset.ready = "1"`.
7. **Creativity Law — "Kit = Floor, Never Ceiling":** Reusable helpers in `kit/scee_draw.js` exist strictly to save boilerplate. Every new video MUST still invent fresh topic-specific hand-drawn visual metaphors, custom props, and physical comedy skits — never cookie-cutter repeat old layouts!
8. **Post-Render Upload Kit & Hook/Video Alignment Preference:** After every completed video, expect the user to request the YouTube Upload Kit (`kit/scee_publish_kit.py`): A/B Titles, Description (with chapters & music credits on Long only, no music credits on Short), Tags, and locked **All-White `#FFFFFF` Thumbnail** — ALWAYS cross-checked against BOTH the exact opening hook (`0:00–0:20`) AND the whole video payoff so Title and Thumbnail never feel off from the actual video.

---

## 3. Reusable Style Kit (Long & Short)

All reusable drawing helpers, starters, upload-kit builder, and project scaffolding for **both 9:16 Shorts and 16:9 Long-form** live directly under this style in [`kit/KIT.md`](kit/KIT.md):
- `kit/scee_draw.js` — Resolution-aware 2D canvas drawing engine (`SCEE.loadImages`, `SCEE.create`, 6-fps hand-drawn line boil, `drawHandStory`, `drawRawFiling`, `drawCasualDesk`, `sketchRect`, `sketchLine`, `drawSpeechBubble`, `drawCashBill`, `drawGpuChip`, `drawSketchedPaper`, `drawRedMarkerX`, `popEntrance`, `drawCurvedArrow`, `drawRubberStamp`, `drawMagnifier`, `drawHandBarChart`, `drawHandLineChart`, `drawTalkingWeirdo`, `drawPeekWeirdo`).
- `showcase/kit_v2_showcase_9x16.jpg` & `showcase/kit_v2_showcase_16x9.jpg` — Visual contact sheets proving every kit v2 primitive.
- `kit/short_starter.html` — Ready-to-render `1080×1920` Short starter (`reva_render.py qc` verified).
- `kit/long_starter.html` — Ready-to-render `1920×1080` Long-form starter (`reva_render.py qc` verified).
- `kit/scee_new.py` — One-command scaffolder for `--format short` or `--format long`.
- `kit/scee_publish_kit.py` — Hook-aligned YouTube Upload Kit generator (`out/upload_kit.md`).
