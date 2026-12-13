# Weird Protocol Shorts — Approved Casual Finance × Monkey Explains Style (`weird-protocol-shorts`)

> **Part of approved style: Weird Protocol Finance Channel** (`../weird-protocol-finance-channel/`) — Short format.

> **Status:** `APPROVED` (User-approved on 2026-12-10 from `weird_protocol_short_v5_casual_monkey.mp4` — **LOCKED under Triple-Confirm Rule: NEVER modify without 3 explicit user confirmations + `wp_backup.py save`**).
> **Primary Visual DNA:** **Casual Finance (`@CasuallyFinance`) × Monkey Explains (`@MonkeyExplains1999`)**, built on our original **Weird Protocol (`Little Weirdo & Friends`)** cast.
> **Full 30-Short Research Archive:** All 30 reverse-engineered Shorts (`6 channels × 5 Shorts`) remain permanently archived in `studies/short-{cf_cas,monkey,primate,hmw,tscs,coldf}-{1..5}/` with visual sheets in `refs/`.

---

## 1. Approved Visual Law (Pure Casual Finance × Monkey Explains — ZERO Templates!)

1. **100% Pure Naked `#FFFFFF` White Paper Canvas (`0:00` -> End):**
   - **NO** dark obsidian scenes, **NO** green cutting mats, **NO** dark B-roll overlays, **NO** dot-grid wallpaper, **NO** SaaS rounded shadow cards, **NO** top progress bars, **NO** top header banners, and **NO** separate bottom subtitle bars!
   - Clean, luminous, distraction-free white space so the viewer's eye locks straight onto the handwritten joke, real document, and cartoon skit.
2. **Casual Finance Live Handwritten Whiteboard Storytelling (`drawHandStory`):**
   - Conversational handwritten ink typography (`"Segoe Print", "Comic Sans MS", cursive`) pops word-by-word directly inside each beat's open white space — **NOT** rigid `Arial Black` subtitle boxes!
   - Inline huge slanted hand-marker callout figures (`$65 BILLION`, `-42%`, `NT 10-Q`, `5-day`, `12 FULL MONTHS`, `4.25%`) in Crimson `#DC2626` or Emerald `#15803D`, plus hand-drawn red/green marker strike-throughs (`bored`, `dead weight`) and cheeky whiteboard micro-math (`= $725M every single day!!`).
   - Add a soft white brush halo (`strokeStyle = "#ffffff", lineWidth = 14`) whenever handwritten words sit over a raw filing so every word stays crisp.
3. **Casual Finance Raw Primary-Source Filings + Foreground Character Acting:**
   - Drop real primary-source `.gov` / SEC / Fed documents (`nt10q_cover`, `nt10q_part3`, `sec_12b25`, `sec_wksi`, `fomc_plate`) **RAW & FULL-WIDTH** directly on `#FFFFFF` white (no card borders, no cutting mat) with gentle zoom/pan + sweeping **mint-green (`rgba(110,231,183,0.55)`) & neon-yellow (`rgba(250,204,21,0.55)`) highlighter bars** over the exact real lines.
   - Stage **BIG (`360–510px`) Little Weirdo** interacting directly with the document:
     - Pointing straight at the highlighted line with a hand-drawn wooden pointer stick (drawn BEHIND handwritten text!).
     - Sitting behind a hand-drawn wooden desk & gray laptop (`drawCasualDesk`) holding a red-bordered sketched paper (`LATE!`, `DEBT`, `LOAN`).
     - Peeking **upside-down from the top-right edge** (`weirdo_upside_down_peek.png`).
     - Squinting through a hand-drawn magnifying glass at a giant `?`.
4. **Monkey Explains Bold-Ink Hand-Drawn Cartoon Skits (`6 fps` Line Boil):**
   - Every spoken metaphor is physically acted out as a visual comedy skit using thick `5–6px` `#111827` hand-drawn ink outlines with subtle **6-fps deterministic 2-frame line boil (`BOIL = Math.floor(t * 6) % 2`)** and flat comic fills (`#4ade80`, `#f87171`, `#fef08a`, `#93c5fd`, `#cbd5e1`, `#a16207`).
   - Signature recurring skits: money-printer GPU machine (`BRRRR!`), red crayon crash bonk with dizzy stars, deadpan full-frame Cat jump-cut (`"yeah, no."`), cracking concrete `$65B` dam + `?` picket sign, crooked whiteboard divider split, slamming comic shop shutter, ripping 12-month wall calendar, Banker Weirdo pulling his own brake lever (`"SCREEECH!!"`), sideways-skidding `AI TECH` car with puffy gray smoke clouds, 3 red monitors `"This Is Fine"`, falling golden crown on Cash Kings, crossed-out `DEAD WEIGHT` iron ball -> lounging `PAID PATIENCE`, and real filings beating a crossed-out screaming hype smartphone.
5. **Original Cast & Anti-Clone Guard:**
   - Use ONLY our original **Little Weirdo & Friends** cast (`weirdo_*`, `cat_*`, `capy_*`, `frog_*`, `robot_ai`, `fed_temple`) — zero gorillas, zero stickmen, zero Casual Finance initials (`CF`).
   - Keep `avg < 3ms/frame` (`0` `ctx.shadowBlur`, pure 2D canvas) for ultra-fast `1080×1920 @ 24fps` rendering (`~40s` for a full 1-minute Short!).

---

## 2. Approved Shorts Audio Law (Casual Finance Clarity × Monkey Explains Micro-Pops)

- **ZERO Background Music** (strictly user-locked!).
- **Fast, Punchy British Clear 2 Voiceover (`voice_ku4zdthyaei6`, `--format short`, natural `1.00×`):** Sweet spot **`150–195 WPM`** (PASS `138–200 WPM`, hook `0:00–0:10` `<= 210 WPM`), `-18.5 LUFS`, `48 kHz` stereo — calculate target duration during scripting (`~165 WPM` budget), never use sluggish `"speaking slowly"` prompts, and **never apply `atempo` speedup/slowdown after VO generation** (slight runtime variance is accepted). Verify with `wp_audio_qc.py --format short`.
- **Canonical Audio Profile (`style.json`):** `allow_music: false`, `ducking: false`, `sfx_rel_db: -9.5`, `lufs_target: -18.5`, `allow_meme_sfx: true` (read automatically by `wp_master_mix.py` via `project.json` — never manually overridden with Long-form music!).
- **Loud, Punchy Unducked Comedy & Foley SFX (`-9.5 dB` vs VO, ZERO ducking):**
  - Use ear-approved cartoon/paper foley (`pop_clean`, `paper_rustle`, `paper_swipe`, `swish`, `cash_chime`, `marker_scribble`) + punchy meme/comedy hits (`vine_boom`, `bruh`, `comic_boing`, `spongebob_fail`, `taco_bell`, `windows_error`, `fart_meme`) on genuine punchlines and comedic reveals — **ZERO** background music and `< 25%` `ui_click` filler.

---

## 3. Verified Reference Proofs (Saved Permanently in `showcase/`)

- Master Video Reference: `projects/short-fed-nvidia-week/out/weird_protocol_short_v5_casual_monkey.mp4` (`56.000s`, `1080×1920 @ 24fps`, `-18.50 LUFS`, `ZERO_FREEZES`)
- Reusable Template HTML: `showcase/ch1_v5_casual_monkey_template.html` (`avg 1.63ms/frame`, `p95 7.3ms`)
- Visual Proof Sheets: `showcase/v5_casual_monkey_19skits.jpg`, `showcase/v5_casual_monkey_polished.jpg`, `showcase/v5_casual_monkey_montage.jpg`
- Pro Mixer Script: `projects/short-fed-nvidia-week/mix_sfx_v5_casual_monkey.py`

---

## 4. 30-Short 6-Channel Benchmark Archive (Reference Context)

| Channel | Handle | Top Views | Med Dur | Cuts/min | Med Shot | WPM | SFX/min |
|---|---|---:|---:|---:|---:|---:|---:|
| **Casual Finance (Primary Visual)** | `@CasuallyFinance` | **178K** | **60.4 s** | **20.2** | **2.29 s** | **187** | 0 (dry VO) |
| **Monkey Explains (Primary Skit)** | `@MonkeyExplains1999` | **58K** | 78.1 s | **21.9** | **2.10 s** | 167 | 56.3 (warm pops) |
| **Primate Economics** | `@Primateeconomics` | **15.0M** | 50.2 s | 23.9 | 2.05 s | 136 | sparse comedy |
| **How Money Works** | `@HowMoneyWorks` | **2.9M** | 57.5 s | 20.5 | 2.72 s | 197 | sparse foley |
| **ColdFusion** | `@ColdFusion` | 95K | 74.7 s | 8.4 | 3.67 s | 173 | subtle swells |
| **TSCS** | `@TSCS-Research` | 34K | 57.8 s | cont. | cont. | 166 | deep warm hits |
