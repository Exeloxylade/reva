# Casual Finance — Whiteboard Evidence & Doodle 2D Explainer Style

> Stark pure-white (`#FFFFFF`) 2D whiteboard explainers combining real primary-source financial receipts (scrolling webpages, official PDFs, live neon highlighter sweeps, ghosted isolated-row tables, and live charts) with chunky, hand-drawn organic-ink stickman commentary and a calm, dead-dry solo voiceover.

**Status:** `CANDIDATE` (First 2D REVA Studio Style — awaiting user approval after inspecting `showcase/`)  
**Showcase:** `showcase/pic_1.jpg`, `showcase/pic_2.jpg`, `showcase/pic_3.jpg`, `showcase/demo.mp4`  
**3-Video Research Basis:**
1. `casual-finance-ai-bubble` (*They're Sacrificing Everything for the AI Bubble*, 14:16, 761K views) — `1920×1080 @ 24 fps`, `198 WPM`, `14.9 cuts/min`, `-18.41 LUFS`, `26% still / 74% moving`
2. `casual-finance-safe-place` (*The World Just Lost Its Safe Place for Money*, 13:49, 722K views) — `1920×1080 @ 24 fps`, `190 WPM`, `14.8 cuts/min`, `-18.50 LUFS`, `26% still / 74% moving`
3. `casual-finance-housing-crisis` (*The New American Housing Crisis Has Landed*, 15:21, 2.4M views) — `1920×1080 @ 24 fps`, `193 WPM`, `15.9 cuts/min`, `-19.05 LUFS`, `21% still / 79% moving`

*(Grammar and craft laws only — never copy existing channel names, host logos, exact narration scripts, or copyrighted music.)*

---

## 1. Essence, and what it is not

- **Core visual thesis:** Pair **unimpeachable primary-source receipts** (official economic papers, government tables, charts, earnings quotes cropped cleanly onto pure `#FFFFFF` white and highlighted word-for-word) with **disarmingly simple, chunky hand-drawn 2D doodles** (a warm-peach round-head host holding a wooden pointer stick + anthropomorphized economic icons) narrated in a brisk, dead-dry conversational voice.
- **Why it wins on YouTube:** Viewers immediately trust the economics because they see the real document/chart being read live — while the absurdly simple doodles, classroom chalkboard resets, and deadpan humor keep complex macro topics effortless to follow for 15+ minutes.
- **What it is NOT:**
  - Never dark cinema gradients, neon cyberpunk HUDs, glossy 3D glass charts, or moody stock-footage montages.
  - Never sterile, razor-thin corporate vector icons ("Corporate Memphis" / PowerPoint flat art) — every drawn line must have chunky, slightly imperfect hand-drawn brush weight (`6–10 px` organic black ink).
  - Never background music or noisy whoosh/pop/riser SFX spam.
  - Never unhighlighted walls of dense text left static on screen — always zoom into the exact paragraph, ghost out irrelevant rows, or sweep neon highlighter in sync with speech.

---

## 2. Materials & rendering

- **Engine & runtime:** `hyperframes-2d` (HTML5 + layered SVG/Canvas deterministic `window.render(t)` captured via upgraded `lab/kit/reva_render.py` @ `1920×1080, 24.0 fps`, auto 2D `--gl none` lossless PNG capture + `--audio` muxing, `--grain 0`, ~39 s/min).
- **Canvas polarity:** Pure `#FFFFFF` solid whiteboard void covering **60–68% of pixels** across the video. Zero drop-shadow overload, zero paper vignette, zero vignette darkening.
- **Organic Ink Linework:** All characters, props, arrows, chalkboards, and speech bubbles use **irregular hand-drawn brush ink** (`#0D0D0D`, `6–10 px` rounded strokes, subtle deterministic jitter/roughness, flat muted fills with zero airbrushed gradients).
- **Primary-Source Evidence Layer:** Crisp live-rendered HTML/SVG web articles, official reports, spreadsheets, and charts styled like real institutional sites (clean system/serif/sans editorial typography, exact hairline borders, real axis ticks) — NEVER blurry low-res screenshots.
- **Highlighter Blend Mode:** Semi-transparent neon marker bars (`mix-blend-mode: multiply`, slight organic edge irregularity) sweeping left-to-right at exact spoken reading speed (`~1.2–2.2 s/line`).
- **Chalkboard Material:** Hand-drawn crooked classroom rectangle (`#306E3E` matte green interior, `#72533E` thick brown wooden border `65–75 px`, `14–16 px` bold `#0D0D0D` ink inner/outer outlines) with casual handwritten off-white chalk text (`#F4F7F2`).

---

## 3. Colour logic

- **Measured 3-Video Palette Anchors:**
  - **Whiteboard Void (63–65%):** `#FFFFFF`
  - **Organic Ink & Primary Text:** `#0D0D0D` / `#1A1A1A`
  - **Host Skin Peach (Signature Anchor):** `#FAD6B6` / `#F8D4B5`
  - **Wooden Pointer & Chalkboard Frame:** `#5A3C2B` (pointer) / `#72533E` (frame)
  - **Chalkboard Slate Green:** `#306E3E` (chalk text `#F4F7F2`)
  - **Evidence Chrome & Neutral UI:** `#E7EDED`, `#D2E0DC`, `#1D4264` (institutional navy header)
- **Semantic Highlighter & Callout Accents (Used Sparingly on Pure White):**
  - **Highlighter 1 (Context / Setup):** Electric Cyan `#34E8F5`
  - **Highlighter 2 (Core Proof / Claim):** Neon Lime-Yellow `#E2FF32` or Warm Yellow `#FEF066`
  - **Highlighter 3 (Secondary Contrast):** Hot Pink `#FF6B9D` / Soft Amber `#FFAA5A`
  - **Handwritten Big Stats, Draw-On Boxes & Crash Arrows:** Bold Marker Red `#DC1E22` / `#E31E14`
  - **Rally Arrows, USA Map & Money Icons:** Emerald / Sage Green `#48A54E` (map/rally), `#6E9D5B` (money bag), `#A7BE9D` (Treasury scroll)
  - **Rate/Percent Coin & Gold:** Warm Orange `#E88641` (`%` coin), Gold `#F2D13D` (bullion), Ivory `#EFEDD5` (institutional building)

---

## 4. Type & subtitles

- **Framing & Aspect:** `1920×1080` (`16:9` widescreen), **`24.0 fps`**.
- **Zero Burned-In Subtitles:** Across all 3 reference videos (43+ minutes total), there are **0 burned-in captions/subtitles**. Visual clarity comes from highlighted source sentences, giant handwritten numbers, and chalkboard chapter titles.
- **3-Tier Typographic Hierarchy:**
  1. **Evidence Document Typography:** Clean institutional editorial serif/sans (`Georgia`, `Inter`, `Arial`) rendered crisp at 2× zoom so highlighted quotes read effortlessly at `22–30 px`.
  2. **Handwritten Annotations & Big Math:** Casual thick felt-tip marker handwriting (`Comic Neue` / `Patrick Hand` / `Architects Daughter` / SVG stroke-paths) in bold red `#DC1E22` (`90–145 px` for hero stats like `58%`, `$1.8T`, `38%`; `44–56 px` for equations like `$1.78T / 365 days = $4.9B`).
  3. **Chalkboard & Speech Bubbles:** Clean casual handwritten white chalk (`#F4F7F2`, `64–76 px`) centered on the green chalkboard, and crisp black hand-lettering (`#111111`, `34–44 px`) inside chunky `8 px` black-outlined oval speech bubbles.
- **Readability Gate:** Verify all on-screen annotations and chalkboard titles stay inside safe zones and hold cleanly via `python lab/kit/reva_render.py readcheck`.

---

## 5. Motion quality

- **Measured 3-Video Dynamics:**
  - **Cut / visual beat cadence:** `14.8–15.9/min` (median `2.83–3.12 s`, `p10 0.9–1.1 s`, `p90 7.9–8.5 s`).
  - **Motion share:** **`74–79%` moving/subtle**, **`21–26%` still**.
- **Anti-Slide-Deck Law (What Actually Moves):**
  - **Hard cuts only** between distinct scenes — zero cheesy PowerPoint dissolves or 3D cube spins.
  - **Smooth ease-out 2D camera zooms & pans (`0.6–0.9 s`):** Zooming from full webpage view straight into a single paragraph or table cell, or scrolling live down a document.
  - **Word-synced progressive reveals:** Neon highlighter wipes (`left -> right`), clockwise red outline boxes (`stroke-dashoffset` over `0.5–0.7 s`), and jagged red/green trend arrows drawing dynamically (`0.8–1.4 s`).
  - **Snappy 2D doodle choreography:** Characters slide/pop smoothly into frame edges (`0.25–0.45 s` ease-out), hover gently (`±8–12 px` sinusoidal float for winged props/icons), and execute **1-frame deadpan expression snaps** (smile -> neutral -> furrowed frown -> shocked open oval) directly on comedic or ironic narration beats.
  - **Rapid-pop accumulation:** Icons/houses/money bags/news strips pop in rhythmically every `0.15–0.25 s` while the narrator lists items or counts scale.

---

## 6. Camera grammar

| Move | What it expresses | Can serve |
|---|---|---|
| **Webpage Scroll + Smooth Zoom-In** (`scale 1.0 → 2.3x`) | Proving a claim straight from the receipt | Opening data hook, official quotes, FRED/BLS tables |
| **Ghosted Lower-Canvas Split** (quote in top 30%, pure white below) | Translating institutional jargon into plain visuals | Mechanism breakdown with live-drawn arrows & doodles underneath |
| **Host Side-Stand + Pointer Stick** (`x=0..460` or `x=1360..1920`) | Calm, friendly walkthrough of a chart | Opening stat hook, data interpretation, chalkboard transitions |
| **Upside-Down Top-Edge Peek** (`y=0..640`, inverted host) | Playful emphasis on a shocking probability or outlier | Chart peaks, 100% consensus bets, extreme stat callouts |
| **Chalkboard Chapter Reset** (host left + green board right, 2.0–2.8 s) | Clean structural pivot to a new concept | Introducing terms (`Rate lock`, `60 / 40`, `Market-Cap Weighting`) |
| **Full-Whiteboard Anthropomorphic Skit** (60%+ white void) | Literal visual metaphor for macro forces | Institutions vs. economy, asset comparisons, comedic punchlines |
| **Full-Frame Vertical Metaphor Pan** (e.g., Iceberg underwater pan) | Revealing hidden structural depth | Mid-video shift from surface symptom to deep root cause |

---

## 7. Sound palette

- **Measured 3-Video Baseline:** **`-18.4 to -19.05 LUFS`** (true peak `-5.7 to -6.2 dBTP`), mid/side ratio `73.2–75.4 dB` (**pure mono voice**).
- **Critical Discovery (Verified by First-Hand Listening on All 3 Videos):**
  - **0% Background Music.** Never add lo-fi beats, corporate marimba, or dramatic strings underneath.
  - **0% Noisy Swoosh / Pop SFX Spam.** The picture's clean cuts, highlighter sweeps, and deadpan expression swaps carry 100% of the rhythm without artificial sound effects.
- **Voice Directing (`reva-tts` / `gemini-3.8-flash-tts`):**
  - **Preferred Narrator Voice (Custom Designed British Male):** `voice_ku4zdthyaei6` (*Clear 2 — Smooth Confident Londoner*, early-30s modern London English, warm close-mic clarity). Do **not** double-stack `"speaking fast"` in `speech_metadata.style` — use crisp, lively, natural conversational styles (`"warm, upbeat conversational YouTube explainer, ultra clear crisp enunciation, comfortable engaging pace"`) and render at `1.0×` natural speed (zero `atempo` rushing).
  - **Reference Pace & Delivery:** Natural clear YouTube pacing (`~160–175 WPM` for Clear 2 British narrator; reference US channel was `190–198 WPM`), dry conversational charm, zero YouTube yelling, crisp `0.25–0.45 s` pauses before punchline numbers (`"...Except... you don't."`, `"...about 13 cents each."`).
  - **Mastering:** `ffmpeg -af "highpass=f=75,loudnorm=I=-18.5:TP=-3.0:LRA=7" -ac 1 -ar 48000` (pure dry mono, `0%` music, `0%` SFX).

---

## 8. Native moves

- **Signature Move 1 — Isolated-Row Table Ghosting + Live Math:** Zoom into a dense real financial table -> draw a clockwise `3 px` red outline around the target number (`0.6 s`) -> hard-fade/ghost EVERY irrelevant row to pure `#FFFFFF` white so only the 2 comparison rows remain floating on clean white -> progressively write bold red handwritten math underneath (`$1.78T / 365 days = $4.9B` vs `$1.17T / 365 days = $3.2B`) + tiny doodle icons + host sliding in from corner.
- **Signature Move 2 — Top-Third Highlighted Quote + Live Whiteboard Diagram Beneath:** Zoom an official paragraph cleanly into `y = 90..295` while masking `y > 310` to pure `#FFFFFF` -> sweep **Cyan (`#34E8F5`)** across setup sentence and **Lime-Yellow (`#E2FF32`)** across punchline sentence word-for-word -> draw live jagged red/green arrows and doodle actors directly underneath in the white void to act out the quote literally.
- **Signature Move 3 — Upside-Down Host Peek & Classroom Chalkboard Reset:** Break monotony every 45–75 seconds either by dropping the doodle host upside-down from the top edge next to a giant red stat, or cutting cleanly to the crooked hand-drawn green wooden chalkboard (`#306E3E` / `#72533E`) with a 2–4 word white chalk pivot title.

---

## 9. Pitfalls of the medium

- **Sterile Vector Slop:** Using razor-sharp geometric circles, perfect `2 px` straight lines, and flat pastel gradients destroys the hand-drawn charm. Always use organic hand-drawn SVG paths (`6–10 px` varied weight, imperfect circles, messy hair tufts, slightly crooked chalkboard frames).
- **Over-Designed Clutter:** Adding drop shadows, paper textures, tinted backgrounds, or burned-in subtitles breaks the stark `#FFFFFF` whiteboard clarity. Keep `60%+` of every frame pure crisp white.
- **Audio Over-Production:** Adding background music or constant pop/whoosh SFX immediately makes it feel like a generic faceless finance channel instead of Casual Finance's disarming dry authority.
- **Static Unhighlighted Documents:** Showing a full dense article without zooming in (`2×+`) and sweeping a neon highlighter leaves viewers squinting and breaks pacing.
- **Pointer/Text Collisions:** Verify via `reva_render.py readcheck` and visual QA that the host's head, pointer stick, and handwritten red stats never obscure the highlighted keywords or axis labels.

---

## 10. Engine & kit primitives

- **Primary Code Engine:** `hyperframes-2d` (single-file deterministic HTML + SVG/Canvas `window.render(t)` + `window.DUR` + `window.TEXTS(t)` + `lab/kit/reva_motion.js`).
- **Render & QA Pipeline:** `python lab/kit/reva_render.py still | readcheck | qc | video --fps 24 --grain 0` + `reva-qa` independent Critic gate.
- **Voice Pipeline:** `lab/kit/reva_tts.js` (`gemini-3.8-flash-tts`, 1-shot dry conversational narration, zero music/SFX) + `ffmpeg` mono loudness master.
- **Prompt-Style Companion (`Automated-Lunch-Free`):** Validated `casual-finance.style.json` + 8 golden beats (`studies/casual-finance-ai-bubble/style/casual-finance/` and `Automated Lunch Free/styles/casual-finance/`).

---

## 11. Variation space

Topic-agnostic across macroeconomics, investing, market history, corporate strategy, personal finance, tech economics, public policy, and institutional data breakdowns. Always apply `studio/DIRECTOR.md`'s Anti-Clone Guard: adapt an **original host mascot variation** (never copy Casual Finance's exact channel initials `CF` or name) and vary structure, opening paradox, math breakdown, and closing reframing to fit each new topic while keeping the stark `#FFFFFF` whiteboard receipts + organic-ink doodle grammar + dead-dry solo voice intact.
