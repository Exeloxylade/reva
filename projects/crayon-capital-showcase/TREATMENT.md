# TREATMENT — Barings Bank 1995 Hybrid Showcase (`crayon-capital`)

**Project:** `projects/crayon-capital-showcase/`  
**Target Style:** `studio/styles/2d/crayon-capital/STYLE.md` (`CANDIDATE` — `3 Pictures + 1 Video` Showcase)  
**Format:** `1920×1080 @ 30.0 fps`, `~36–40 s`, `-18.0 LUFS` broadcast stereo mix  
**Topic (Original & Verified):** How 28-year-old Nick Leeson hid £827 million in losses inside secret error account `88888`, collapsing 233-year-old Barings Bank (founded 1762) in February 1995 after the January 17, 1995 Kobe earthquake — leaving ING to buy the bank for **£1**.

---

## 1. Three Candidate Structures & Chosen Arc
1. *Chronological origin* (1762 → 1995): Too slow for a 38s showcase.
2. *Pure audit breakdown* (ledger only): Misses Crayon Capital's character comedy and geographical stakes.
3. **Chosen — Compressed 4-Act Crayon Capital Micro-Film:** Cold-Open Paradox + Boom → Warm Storybook Cast & Overhead Secret Ledger → Multi-Voice Diagonal Phone Skit w/ Silence-Drop Gag → Vintage Parchment Map + Motion-Blurred 3-Panel Escalation → Mournful Solo-Piano Black Intertitle & `£1` Coin Payoff.

**Anti-Clone Guard (5 of 6 Dimensions Changed vs. References):**
- Original topic (Barings Bank 1995, zero overlap with studied videos).
- Original cast (Nick in yellow SIMEX trading jacket + chalk-white London directors; ZERO glasses/bowtie mascot).
- Original opening visual (Barings 1762 bronze vault door / trading floor vs. cash stacks / Denny's).
- Original signature move (Account `88888` ledger scroll + Kobe shockwave parchment map + `£1` coin ending).
- Original soundscape (tense percussive caper → hard silence drop → mournful solo piano).

---

## 2. Hybrid Production Architecture (Zero Adobe Tools)
- **Layer 1 — Empty Warm Storybook Plates (`flow2api` Nano Banana 3, 16:9):**
  1. `assets/plate_floor.jpg` (Master Style Anchor): Empty warm sunlit 1995 Singapore SIMEX financial trading floor interior, Era-4 Crayon Capital muted earthy cel-shaded 2D illustration (`4–6 px` dark charcoal ink `#1E1B18`, muted olive-tan/walnut palette, warm diagonal window sunbeam, subtle paper grain, ZERO characters, ZERO text).
  2. `assets/plate_desk.jpg` (`--ref plate_floor.jpg`): Empty top-down overhead wooden walnut bank desk with warm desk-lamp corner glow, brass pen, coffee cup on edges, open center space for our animated HTML/SVG paper ledger (ZERO text, ZERO hands).
  3. `assets/plate_boardroom.jpg` (`--ref plate_floor.jpg`): Empty warm wood-paneled London banking boardroom with tall arched window light, leather chairs, mahogany table (ZERO characters, ZERO text).
- **Layer 2 — Code-Driven Articulated SVG/Canvas Layer (`hyperframes-2d` @ 30 fps):**
  - Articulated egg-capsule SVG puppets (2-tone inner crescent rim-shadow, `5 px` `#1E1B18` strokes, curved noodle stick arms, blinks every `2.4 s`, **6-viseme Whisper-synced lip-sync**, skin-tone `#E8C69B` lead vs. chalk-white `#F5F3EE` crowds).
  - Live animated overhead ledger scrolling to **`Account 88888`** with golden circle + yellow/crimson dual highlighter sweeps.
  - Diagonal split-screen phone call with animated telephone cord + speech bubbles (`0.2 s` pop).
  - Vintage parchment map (`#D8CCA9` land / `#9ABAB5` sea, compass rose) with animated dashed red routes (`Singapore → Kobe → London`) and expanding seismic shockwave ring.
  - 3-panel vertical montage sliding in sequentially (`0.45 s` ease-out with directional SVG `<feGaussianBlur>` motion blur).
  - Pure `#000000` black italic typing intertitle (`"233 years to build..."`) + closing warm sunlit desk with a gleaming **`£1`** coin.

---

## 3. Shot-by-Shot Beat Sheet & Audio Plan

| Shot | Time (Target — Locked to Whisper) | Visual Layer & Camera Move | Dialogue / Narration | Sound & Music State |
|---|---|---|---|---|
| **S1 — Cold Open Hook A** | `0.0–3.2 s` | `plate_floor.jpg` (slow push-in `1.00→1.06×`) + Nick (yellow jacket) tossing red loss tickets behind his back while chalk-white clerks cheer. | *Narrator:* "One 28-year-old trader hid a billion-dollar loss inside a single secret error account..." | Tense playful percussive caper groove + trading floor chatter + paper flick SFX |
| **S2 — Cold Open Hook B + Boom** | `3.2–6.4 s` | `plate_boardroom.jpg` dimmed slightly + giant Barings Bank `1762–1995` wooden crest cracking down the middle + trauma shake → **black flash**. | *Narrator:* "...and destroyed a 233-year-old British bank in a single weekend." | Crack SFX → **deep sub-bass BOOM + 0.45 s hard silence** |
| **S3 — Secret Ledger Overhead** | `6.4–13.5 s` | `plate_desk.jpg` overhead macro + crisp SVG cream ledger (`BARINGS ERROR ACCOUNTS`) scrolling smoothly (`1.6 s` ease-out) to **`88888`** → golden circle (`0.4 s`) → yellow highlight `"Hidden Losses"` → red highlight `"£827 Million"`. | *Narrator:* "Every bad trade went straight into Account Triple-Eight-Eight-Eight. Off the books. Completely invisible to London." | Quirky pizzicato caper bed resumes + paper slide + dual marker swipe SFX |
| **S4 — Multi-Voice Diagonal Phone Skit** | `13.5–22.5 s` | Sharp diagonal split-screen: Left (`plate_boardroom.jpg`) 2 chalk-white London directors in suits leaning over speakerphone; Right (`plate_floor.jpg`) Nick grinning nervously at receiver with speech bubbles + 6-viseme lip-sync. | *London Boss:* "Wait—how is one guy in Singapore making ALL of our profits?"<br>*Nick (phone EQ):* "Pure skill."<br>*[0.45s HARD SILENCE DROP]*<br>*Nick:* "...Mostly." | Office ambience + phone ring/pickup + **HARD MUSIC SILENCE DROP** on `"...Mostly."` + deadpan blink pop |
| **S5 — Parchment Map + Kobe Shockwave** | `22.5–27.5 s` | Full-frame vintage parchment map (`Singapore → Japan/Kobe → London`), compass rose, animated dashed red route + pulsing concentric crimson quake rings over Kobe, Japan (`Jan 17, 1995`) + plunging Nikkei line. | *Narrator:* "Then, in January 1995, an earthquake struck Kobe, Japan. The Tokyo market plunged—and Nick's secret bet exploded." | Thriller pulse shift + low rumble quake + map whoosh + downward whistle/thud |
| **S6 — 3-Panel Motion-Blur Escalation** | `27.5–32.2 s` | Pure `#000000` canvas; 3 vertical comic panels slide in (`0.45 s` each with directional `<feGaussianBlur>`): `[1] £827M GONE` (red ledger flames) → `[2] BANK COLLAPSED` (Barings doors chained) → `[3] SOLD FOR £1` (single gold pound coin). | *Narrator:* "Eight hundred twenty-seven million pounds vanished. Barings collapsed overnight—and was sold for one single pound." | 3 timed directional whoosh + crisp impact hits synced `0 ms` via `window.EV` |
| **S7 — Black Intertitle & Moral Payoff** | `32.2–38.5 s` | Pure `#000000` typing white italic script (`"233 years to build..."`) → slow dissolve/cut to sunlit walnut desk (`plate_desk.jpg`) with a single gleaming `£1` coin beside cracked `BARINGS 1762` nameplate + warm slow push-in (`1.00→1.05×`). | *Narrator:* "Two hundred thirty-three years to build... and one pound to buy." | **Somber solo piano + warm string pad** + metallic single coin clink & ring-out |

---

## 4. Planned QA Beats (`reva_render.py qc`)
Inspect all 7 distinct visual beats in `qc/qc_sheet.jpg`:
`1.5, 4.8, 10.5, 16.5, 25.0, 30.5, 36.0` (adjusted cleanly to exact Whisper timestamps after TTS!).
- Verify `0` JS errors, `0` failed image loads, `p95_ms <= 33 ms`, `0` clipped labels, `0` lingering motion blur on settled panels, consistent warm Era-4 storybook palette across all Nano Banana plates + SVG overlays, and clean lip-sync/eye readability.
