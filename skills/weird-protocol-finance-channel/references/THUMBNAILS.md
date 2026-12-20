# Weird Protocol — Approved Thumbnail & Title Direction

> **Saved:** `2026-12-16` (Approved from the 20-style exploration in `studies/thumbnail-title-mastery-6ch/`).
> **Permanent Hit Library (`15` full-res `1280×720` PNGs + `hits.json` + `24` offline OFL fonts):** [`studio/thumbnails/weird-protocol/`](../../../studio/thumbnails/weird-protocol/)
> **Visual Reference Board:** [`APPROVED_15_HITS_SHEET.jpg`](APPROVED_15_HITS_SHEET.jpg)
> **Live Offline YouTube Feed Simulator (`110` real competitors):** [`studies/thumbnail-title-mastery-6ch/yt_feed_sim.html`](../../../studies/thumbnail-title-mastery-6ch/yt_feed_sim.html)

---

## 1. Approved Visual Families (`15` Saved Hits)

Treat these 15 hits as a **taste baseline, not rigid templates**. Choose the family that best fits the episode's strongest hook — and **always keep experimenting creatively** with composition, layout, and fresh clean plain colors so consecutive uploads never look identical.

| Family | Approved Numbers | Look & Feel | Best For |
|---|---|---|---|
| **Group A — Clear White** | `#01`–`#08` | Crisp pure `#FFFFFF` (or subtle faint dot-grid `#07`) with bold editorial typography, sharp contrast, and high-signal graphics | Charts (`#01`, `#04`, `#06`), stock/Google Finance drops (`#02`), 3D object + highlighter (`#03`), money loops (`#05`), logo bubbles (`#07`), bold sticker cartoons (`#08`) |
| **Group B — Proof, 3D & Paper** | `#09`–`#13` | Clean light paper/studio backdrops pairing authoritative primary evidence or tactile collage with editorial type | Real SEC Form 10-Q zooms (`#09`), studio-white 3D drama (`#10`), mixed-media photo collages (`#11`), warm newsprint broadsheets w/ `multiply`-blended ink (`#12`), light checklist + pinned Polaroids (`#13`) |
| **Group C — Plain Bold Color** | `#15`, `#16` *(and fresh equivalents)* | Clean, **plain** solid or light-grid vibrant color backdrops (`#facc15` signal yellow `#15`, `#eef4ff` ice-blue grid `#16`) — crisp, graphic, zero dark murky photo-composites | High-impact warning posters, threshold/power gauges, bold magazine covers *(also welcome to try fresh plain editorial tones like FT salmon-pink, mint, bone, cobalt, or forest green when creatively right)* |

### Explicitly Excluded / Do NOT Default To
- **`#14`** (dark cobalt ocean iceberg photo-composite) — **excluded**.
- **Group D (`#17`–`#20`)** (dark/noir moody cinematic plates) — **not** the channel default; only explore dark/noir if the user explicitly asks.
- **Zero real human faces** — never put real human photographs on Weird Protocol thumbnails.
- **Thumbnail-only paper note:** Warm newsprint (`#f4efe2` in `#12`) is strictly for **thumbnails only** — never use `#F3EDE1` or warm parchment inside video chapters (`style.json` forbids `#F3EDE1` on video stages).

---

## 2. Text, Copy & Typography Rules

- **Descriptive & self-explanatory:** The thumbnail text should clearly explain the core story, contrast, or problem at a glance (`WHO + WHAT HAPPENED / HOW BIG + WHY IT MATTERS`) — avoid vague 1–2 word cryptic labels or soft downplaying filler (e.g. `"IT'S FINE."`, `"NOTHING TO SEE."`).
- **Appealing & natural punctuation (NO forced `?`):** Do **not** slap a `?` question mark on every thumbnail. Use `?` only when it genuinely sharpens curiosity; freely use crisp periods `.`, quotes (`Still “Full.”`), contrast statements (`They earn $207M. They pay $846M in interest.`), or bold declarative hooks whenever they read stronger.
- **Scannable at `340px` feed width:** On a `1280×720` canvas, keep primary headlines large (`~64–126px`), key proof/explainer lines `>= 26–30px`, and drop unreadable micro-text.
- **Use real studio display fonts** (never default wide `Arial Black`). Offline OFL fonts are stored permanently in `studio/thumbnails/weird-protocol/fonts/` (`Anton`, `Barlow Condensed Black`, `Big Shoulders Display`, `Playfair Display`, `DM Serif Display`, `Fraunces`, `Bricolage Grotesque`, `Space Grotesk`, `Unbounded`, `Montserrat`, `Oswald`, `Rubik`, `Plus Jakarta Sans`, `Newsreader`, `Inter`, `JetBrains Mono`, `Caveat`). Always embed via `@font-face` and await `document.fonts.ready` before snapping stills.

---

## 3. Visual Ingredients & Creativity Guidelines

- **Logos:** Use crisp official SVG logos (prefer wide horizontal lockups like `[nvidia_icon] + NVIDIA` over tiny stacked icons where the wordmark turns illegible).
- **Charts & Proof:** Use clean, real-data charts (2-bar ratios, stacked splits, Google Finance-style drop cards, threshold gauges, loop diagrams) and real highlighted SEC filings (`Page 19` + popped zoomed total) whenever numbers tell the story faster. Every number on a thumbnail must match verified episode sources.
- **Illustrations & Mascot:** Mix official transparent RGBA Little Weirdo sprites (`studio/styles/2d/weird-protocol/assets/sprites/`), clean `--ref`-matched 2K illustrations, or crisp 3D/photo cutouts. Avoid generic cramped SaaS dashboards and don't force the mascot onto every single thumbnail if a pure chart/filing/collage hits harder.
- **Vary compositions (creativity is key):** Do **not** lock every upload into `[left text / right visual]`. Rotate across top full-width banners, centered diagrams/loops, broadsheet mastheads, split comparisons, 3-panel timelines, receipts, tilted documents, and fresh clean plain-color backdrops.
- **Bottom-right duration pill safe zone:** Keep all chart x-axis labels, badges, and key text outside **`x >= 1080, y >= 625`** (`1280×720`) so YouTube's timestamp pill (`18:27`) never clips them.

---

## 4. Empirical Title ↔ Thumbnail Pairing (`RAW_STUDY.md`, `n = 84`)

- **Numbers on the thumbnail, story in the title:** In the 6-channel viral study (`84` videos, median `V/S = 1.93×`), **`0 / 84`** titles used `%`, **`0 / 84`** used Wall Street jargon (`leverage`, `liquidity`, `capex`, `yield`, `collateral`), and **`1 / 84`** used `$`. Put exact dollar/percent proof on the thumbnail and plain-English curiosity/stakes in the title.
- **Title length sweet spot:** **`46–55` chars** (`2.55×` median V/S vs. `1.26×` past `55` chars).
- **Top title lift triggers:** Hidden/insider secrecy (`2.58×`), open-loop curiosity (`2.52×`), immediacy (`2.51×`), plain-English crisis/ruin words (`2.37×`).
- **Don't duplicate verbatim:** Let the thumbnail deliver the shock/fact/visual proof while the title supplies the broader curiosity hook.

---

## 5. Standard Thumbnail Production Workflow

1. Draft **3–5 genuinely distinct** `1280×720` concepts (varying layout, palette, and font pairing within the approved families above — plus 1 creative wildcard when helpful).
2. Visually inspect every rendered PNG via `read_file` for overlap, text clipping, logo scale, and bottom-right duration pill clearance.
3. Drop the top candidates into the offline **YouTube Feed Simulator** (`studies/thumbnail-title-mastery-6ch/yt_feed_sim.html` — check **Dark**, **Light**, and **Mobile** alongside the `110` real competitors) before presenting to the user.

---

## 6. Ready-to-Use Example Prompts (Do Not Skip)

Use these exact prompt patterns when generating artwork or composing a new episode's thumbnail concepts.

### A. Artwork / Plate Prompts (Flow2API / Nano Banana)
Always pass `--ref studio/styles/2d/weird-protocol/assets/sprites/weirdo_deadpan_pointer.png` whenever Little Weirdo appears, and **keep text out of the image generator** (render all words, numbers, and SVG logos cleanly in HTML/CSS using `studio/thumbnails/weird-protocol/fonts/`).

1. **Group A — Pure White 3D Metaphor (`#03` GPU Jenga style):**
   ```text
   Clean product-studio 3D render positioned on the right 45% of a 16:9 pure solid #FFFFFF white background. [SUBJECT: e.g., a towering precarious Jenga stack of matte-black AI GPU server blades, with one cracked glowing red block being pulled from the bottom]. Crisp daylight studio lighting, subtle soft contact shadow under the base, generous empty pure white negative space on the left 50% for typography. Zero text, zero logos, zero watermarks, zero real human faces.
   ```

2. **Group A — Pure White Deadpan Cartoon Scene (`#07` / `#08` style):**
   ```text
   Clean 2D editorial cartoon illustration matching the attached Little Weirdo reference (white egg-capsule body, tiny red tie, bold #111827 charcoal ink outline, flat matte fills). Placed on the right 55% of a 16:9 pure solid #FFFFFF white background, Little Weirdo is [ACTION: e.g., calmly poking a huge glossy iridescent soap bubble with a wooden stick / holding a tiny key outside a massive empty grey data-center garage with a single tumbleweed]. Keep the left 45% completely empty pure white for headline text. Zero text, zero letters, zero logos inside the image.
   ```

3. **Group B — Studio-White 3D Drama + 2D Mascot (`#10` style):**
   ```text
   High-contrast hybrid illustration on a clean bright studio-white cyclorama (#F2F2F2), 16:9. On the right half: [3D OBJECT/EVENT: e.g., a photorealistic matte-black AI server rack exploding in bright orange fire and dark smoke]. On the lower-left: the exact 2D flat-ink Little Weirdo character from the attached reference (bold #111827 outline, red tie, deadpan unbothered expression) calmly [ACTION: e.g., spraying a tiny red fire extinguisher at the inferno]. Leave the top-left 45% clean and uncluttered for bold editorial typography. Zero text, zero logos, zero human faces.
   ```

4. **Group B — Mixed-Media Photo Collage + 2D Mascot (`#11` style):**
   ```text
   Clean editorial mixed-media collage on a pure solid #FFFFFF white 16:9 background. On the right 50%: a crisp cutout photograph of [REAL OBJECT: e.g., a modern glass office skyscraper] angled slightly with a large blank glossy red hanging price tag attached to its side. In front on the lower edge: the 2D flat-ink Little Weirdo character from the attached reference smiling deadpan and gesturing at it. Left 48% completely empty pure white for headline text. Zero readable text, zero numbers, zero logos, zero human faces.
   ```

### B. Full Thumbnail Composition Prompt (for the Agent)
```text
Create 4 genuinely distinct 1280x720 thumbnail concepts for the Weird Protocol episode "[EPISODE TITLE / TOPIC]" using skills/weird-protocol-finance-channel/references/THUMBNAILS.md and studio/thumbnails/weird-protocol/.

Verified facts & numbers to show on thumbnails:
- [Fact 1, e.g., They earn $207M, pay $846M in interest]
- [Fact 2, e.g., Down 74% from $187 peak]
- [Primary source proof, e.g., SEC Form 10-Q Note 10, Page 19]

Rules:
- Vary across Group A (Clear White), Group B (Proof/Paper/Collage), and Group C (Plain Bold Color like #facc15 yellow or #eef4ff ice-blue grid). Do NOT use #14 dark ocean iceberg, Group D dark/noir plates, or real human faces.
- Make thumbnail text descriptive, appealing, and scannable at 340px width. Do NOT force a question mark (?) — mix periods, quotes, comparisons, or questions naturally.
- Use offline OFL fonts from studio/thumbnails/weird-protocol/fonts/, crisp official SVG logos, real-data charts, and transparent Little Weirdo sprites where helpful.
- Keep all text and chart x-axis labels clear of the bottom-right timestamp pill (x >= 1080, y >= 625).
- Pair each thumbnail with a 46–55 char plain-English title (numbers on thumbnail, story in title, no $/%/jargon in title).
- Render via reva_render.py still, visually inspect every PNG with read_file, and test inside studies/thumbnail-title-mastery-6ch/yt_feed_sim.html.
```

### C. Title Pairing Prompt (Quick Formula)
```text
Write 5 YouTube titles (46–55 characters) for this Weird Protocol episode. Put exact $, %, and proof on the thumbnail — NOT in the title. Use plain English (zero Wall Street jargon like leverage, liquidity, capex, collateral, yield). Open a curiosity loop or name the hidden stakes without repeating the thumbnail sentence verbatim.
```
