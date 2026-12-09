# Trifecta Econ — 3-Channel Hybrid Visual Style Guide (`trifecta-econ`)

> **Synthesized from 9 measured REVA Code studies across 3 channels:**
> - **Primate Economics (`@Primateeconomics`):** `primate-ai-bubble` (Latest #1, 298K), `primate-401k` (Latest #2, 139K), `primate-inflation` (#1 All-Time, 1.8M)
> - **How Money Works (`@HowMoneyWorks`):** `hmw-only-variable` (Latest #1, 509K), `hmw-jensen-huang` (Latest #2, 734K), `hmw-bullshit-jobs` (#1 All-Time, 6.1M)
> - **Casual Finance (`studio/styles/2d/casual-finance/STYLE.md`):** `casual-finance-ai-bubble`, `casual-finance-housing-crisis`, `casual-finance-safe-place`

---

## 1. Measured Reference Benchmarks (6 New Studies)

| Study | Channel | Role | Runtime | Views | Cuts/min | Median Shot | Still % | WPM | Loudness | Stereo SFX/min |
|---|---|---|---|---|---|---|---|---|---|---|
| `primate-inflation` | Primate Economics | #1 Popular | 2m 30s | 1.8M | **25.2** | **1.73 s** | 62% | 131–148 | -19.5 LUFS | 79.5 |
| `primate-401k` | Primate Economics | Latest #2 | 10m 04s | 139K | **18.8** | **2.30 s** | 54% | 150 | -20.9 LUFS | 83.0 |
| `primate-ai-bubble` | Primate Economics | Latest #1 | 9m 35s | 298K | **19.0** | **2.33 s** | 59% | 148 | -15.0 LUFS | 95.0 |
| `hmw-only-variable` | How Money Works | Latest #1 | 13m 35s | 509K | **11.0** | **3.37 s** | **2%** | 196 | -19.9 LUFS | 98.0 |
| `hmw-jensen-huang` | How Money Works | Latest #2 | 14m 34s | 734K | **25.6** | **0.83 s** | **2%** | 203 | -22.0 LUFS | 64.0 |
| `hmw-bullshit-jobs` | How Money Works | #1 Popular | 10m 10s | 6.1M | cross-dissolve | long b-roll | **0%** | 194 | -17.5 LUFS | 62.3 |

---

## 2. Core Anti-Clone Guard
- **NEVER clone signature channel IP:** No gorillas/bananas (Primate Economics), no green `$?` circle head (How Money Works), no `'CF'` initials (Casual Finance).
- **Use an original recurring cast:** e.g. **Host** (original round-head wavy-hair narrator rig) + **Dave** (everyday worker/renter/borrower) + **Richard** (top-1% cash/asset holder in monocle/suit) + **Suit-and-Tie Central Banker / Mega-Corp Boss**.

---

## 3. The 3 Visual Modes (Never Slide Decks!)

### HARD RULE #1: ZERO POWERPOINT CARDS
- Never trap bullet lists or explanations inside generic rounded-corner colored rectangles (`rx="18"`).
- Every single beat MUST use one of the **3 physical/narrative modes** below.

### Mode A — Tactile Cutting-Mat Desk & Torn-Paper Receipts *(from How Money Works 2026)*
- **When:** Official Fed statements, FRED releases, BLS tables, economic research papers, news headlines.
- **Stage:** Warm dark walnut desktop border (`#4b3424`) framing a matte teal-green architect's cutting mat (`#2d8a64` with fine white 40px/10px grid lines and soft overhead vignette). Corner desk dressing: coffee cup (bottom-right), wooden pencil (left), notebook edge (top-left).
- **Paper Physics:** Receipts land tilted `±1.5°–3°` with realistic drop shadow (`drop-shadow(0 14px 24px rgba(0,0,0,0.34))`). Masthead strip identifies source cleanly (`FEDERAL RESERVE`, `FRED`, `BLS`, `FREDDIE MAC`).
- **Torn-Paper Callout + DoF Blur:** Key sentence tears out with a jagged SVG paper bottom edge, scales up `1.12×` in foreground while the full document behind blurs & dims (`filter: blur(5px) brightness(0.68)`), and a warm golden-yellow (`#f4e542`) or neon cyan (`#34e8f5`) highlighter sweeps smoothly line by line (`background: linear-gradient(...)` + `box-decoration-break: clone`).
- **Transitions:** Fast directional **whip-pan motion blur** (`translateX` + `blur(10px)` for `0.28 s`) sliding one receipt off-desk and the next onto the mat.

### Mode B — Naked-White Slapstick Skits & Scale Comedy *(from Primate Economics)*
- **When:** Human impact, cause-and-effect metaphors, mechanisms, comedic hooks, playable rules.
- **Stage:** Stark `#FFFFFF` void, chunky `#0D0D0D` organic hand-drawn ink lines (`stroke-width: 6–10`), zero boxes.
- **Signature Visual Moves:**
  1. **Cold-Open Story Hook:** Open with a 15–25 s visual mini-skit featuring **Dave** vs. **Richard** before showing a single chart.
  2. **10× Camera Scale Zoom-Outs:** Start tight on a tiny prop (a tiny `$37` coin stack or small flame) -> smoothly zoom camera way out (`scale 1.0 → 0.16`) to reveal a towering 35-story `$1.96T` cash skyscraper or raging `$234B` credit-card bonfire dwarfing Dave!
  3. **Crowd Escalation:** Multiply 2 stickmen → 6 → 24 → packed wall-to-wall crowd in rapid `0.4 s` pops.
  4. **Deadpan Extreme Face Close-Up:** Fill half the screen with a deadpan squinting face + tiny whispered deadpan caption beside it (`"dave does not love this"` / `"oh boy I hope this works out"`), holding `1.5–2.2 s` for comedic timing.
  5. **Physical Action Props:** Concrete physical objects for every abstract concept — unplugging a wall socket, locking a chunky yellow bank safe, giant scissors slicing a flaming `21%` credit card in half, pouring coins from a leaky `0.05%` piggybank into a glowing `4.37%` T-bill vault, or stacking labeled cardboard boxes on a wooden desk (`Rent`, `Mortgage`, `Cards`, `Jobs`).
  6. **Bold Naked Typography:** Hand-drawn chapter titles (`1`, `2`, `3`) with tiny 4-point yellow sparkle stars directly on `#FFFFFF`, plus giant naked numbers floating over props (`$2,718 / MO` over a house).

### Mode C — Wood-Framed FRED Whiteboard & Ghosted Math *(Casual Finance × How Money Works)*
- **When:** Real live FRED time-series charts & raw household arithmetic.
- **Stage:** Either a **wood-framed classroom whiteboard** (with dry-erase marker tray) or **corkboard with red thumbtacks** mounted on a softly lit green grid wall, OR stark `#FFFFFF` whiteboard for **ghosted institutional tables** (clutter rows fade to `opacity: 0.06` -> bold hand-scrawled red math below).
- **Break the Chart Frame:** Characters physically interact with the data — Dave hanging off the `5.1%` Treasury ceiling, sliding down the `12.3M → 7.74M` JOLTS job-openings cliff, or standing on the `2.73%` mortgage floor looking up at a towering `7.21%` cliff!
- **Foreground Host with Depth-of-Field:** When the host steps forward to react or shrug, softly blur the whiteboard behind him (`blur(5px)`) so focus snaps cleanly to his expression.

---

## 4. Pacing, Camera & Audio Discipline
- **Target Visual Still %:** **`< 5%` dead static** (zero multi-second dead freezes! Always keep gentle `1.00 → 1.04` camera push-in, living character blinking/breathing, flickering flames, swaying props, or subtle paper drift).
- **Shot Rhythm:** Median visual beat every **`2.0–3.5 s`** (`15–22 visual beats/min`); alternate fast `1.5 s` comedic reaction cuts with `4–6 s` evidence reveals.
- **Chapter Transitions:** Bold **green circular iris/arc wipe** (`0.38 s`) OR **whip-pan desk slide** between acts (never monotonous hard cuts only).
- **Climax & Ending Contrast:** Shift out of white/green into a **cinematic warm sunset / dusk horizon silhouette** for the final emotional takeaway before a clean minimalist outro.
- **Audio & Tactile SFX:** Clear 2 British narrator (`-18.5 LUFS`), `0.45–0.65 s` natural breath pause between chapters, and optional **whisper-quiet tactile foley** (`-26 to -34 dB` under voice via `window.EV` → `reva_sfx.py`: crisp `20 ms` paper slide/tick, soft pop, dry-erase marker swoosh, gentle iris whoosh — zero loud cheesy SFX and zero distracting music!).
