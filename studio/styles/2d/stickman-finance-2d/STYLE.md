# Stickman Finance 2D — Storybook Character & Live Finance Chart Fusion (`stickman-finance-2d`)

> Warm storybook 2D stickman documentary explainers fusing **Crayon Capital Era-4 illustrated environments & articulated egg-capsule actors** (Nano Banana 3 anchor-locked plates + SVG puppets with 6-viseme Whisper lip-sync) with **live animated SCEE/TSCS financial charts** (bar/line/area-fill charts, dashed equity/insolvency threshold lines, live loss odometers, and side-by-side primary ledgers), narrated in **British Clear 2 (`voice_ku4zdthyaei6`)** plus **multi-voice comedy skits** (`1920×1080 @ 30 fps`, `~148–160 WPM`, `-18.0 to -18.5 LUFS`, **zero Adobe tools**).

**Status:** `CANDIDATE` (Verified on `projects/stickman-finance-2d-showcase` — Barings Bank 1995 showcase, awaiting explicit user approval via `python reva_lab.py styles approve stickman-finance-2d`)  
**Lineage & Fusion Sources:**
- **Character & Storybook World:** 4-video `@Crayon_Capital` Era 1→4 study (`crayon-great-depression`, `crayon-wolf-of-wall-street`, `crayon-nvidia`, `crayon-pablo-escobar`) — warm sunbeams, walnut desks, egg-capsule puppets, vintage maps, diagonal comedy phone skits, hard music silence drops, 3-panel motion-blurred collapses.
- **British Voice & Finance Charting Craft:** `weird-protocol-finance-channel` (`scee_draw.js`) & `tscs-finance-explainer` — British Male **Clear 2** narrator (`voice_ku4zdthyaei6`), animated bar/line/area-fill charts with real Y/X axes, dashed threshold lines, active tracking tip dots, and crisp callout pins.
- **GitHub Motion Primitives (`lab/github_video_skills.json`):** `cinematic-motion-engine` velocity-linked directional `<feGaussianBlur>` (`0.0 px` blur when settled) + 6-viseme Whisper syllable lip-sync.

---

## 1. Essence, and what it is not

- **Core visual thesis:** Bridge the two highest-retaining YouTube finance genres into one zero-Adobe production system: **emotional character-driven documentary storytelling** (warm sunlit rooms, charming stickman actors, multi-voice workplace comedy) fused seamlessly with **rigorous, live-animated financial charts and primary ledgers** rendered in the exact same tactile cream-parchment & charcoal-ink visual world.
- **Why it beats pure whiteboard OR pure cartoons:**
  - Pure stickman cartoons often wave past real numbers without showing scale, thresholds, or market crashes visually.
  - Pure whiteboard charts lose cinematic immersion and human comedy after 2–3 minutes.
  - **`stickman-finance-2d`** lets a British documentary narrator guide viewers across warm trading floors, boardrooms, walnut desks, and parchment maps where every chart looks like a physical printed report, ticker, or ledger resting *inside* the story world.
- **What it is NOT:**
  - Never stark clashing `#FFFFFF` whiteboard slides pasted on top of warm illustrated rooms (all chart cards live on `#F3EDE1` cream parchment with `#1E1B18` 5–6 px ink borders and soft drop shadows).
  - Never burned-in narration subtitles cluttering the lower third.
  - Never flat, unshaded Flash stickmen without inner crescent rim-shadows, grounded legs, or contact shadows.
  - Never Adobe Animate / After Effects / Illustrator — 100% REVA deterministic code + Nano Banana 3 plates + `reva-tts` + CC0 Openverse audio + `lab/kit/sfx_vault/`.

---

## 2. Materials & rendering

- **Hybrid Zero-Adobe Pipeline (`hyperframes-2d` @ `1920×1080, 30.0 fps`):**
  - **Layer 1 (Warm Storybook Plates — Nano Banana 3 / Flow):** Generate `2–4` people-free, text-free illustrated background plates per episode (`plate_floor.jpg`, `plate_boardroom.jpg`, `plate_desk.jpg`). Lock art direction across every room by passing the master plate via `--ref assets/plate_floor.jpg`.
  - **Layer 2 (Articulated 2D Cast + Live Charts — Deterministic HTML5 SVG `window.render(t)`):** `0.2–1.0 ms/frame` capture via `lab/kit/reva_render.py` (`--gl none --grain 0`), leaving zero flicker and 100% deterministic frame seeking.
- **Organic Storybook Linework & Shading:**
  - Foreground outlines: `5–6 px` `#1E1B18` charcoal ink; internal details/axes: `3.5–4.5 px`; dashed gridlines: `2 px` `#CFC3AA`.
  - **2-Tone Cel Crescent Rim-Shadow:** Every character head, egg torso, and hero prop carries an inner right/bottom crescent shadow (`rgba(26, 18, 12, 0.18–0.22)`).
  - **Global Storybook Atmosphere:** Diagonal warm sunbeam (`#FFF2CC` `0.21 → 0`), soft warm vignette (`#1C140B` `0.42`), and subtle `6%` matte paper grain overlay (`<feTurbulence>`) unifying plates, cast, and charts.
- **Map Cartography Law (MANDATORY — Style A Vintage Parchment):** NEVER hand-type fake SVG landmass polygons! Always render geographic maps with **real `d3-geo` (`d3.geoNaturalEarth1`) + Natural Earth `countries-50m.json` + `topojson-client`** (bundled in [`kit/lib/`](kit/lib/)) styled in **Style A Crayon Era-4 Vintage Parchment** (`#A8C6C0 → #7F9F9A` slate-teal sea, `#D4E3DD`/`#BFD6D0` concentric coastal ripples, `#D8CCA9` parchment land, `#E6C77E`/`#E3D29F` highlighted focus nations, `#7A6A53` country borders, `#3A2F26` coastlines, curved `d3.geoGraticule()`, and true `d3.geoInterpolate` geodesic dashed arcs). Always pre-build all 241 country paths **once at startup** before `window.READY = true` so playback stays `< 1 ms/frame`.

---

## 3. Colour logic

- **Warm Storybook & Parchment Base:**
  - **Chart / Ledger / Report Paper:** `#F3EDE1` cream parchment (`#EAE1CE` recessed plot box, `#E2D8C4` table headers)
  - **Charcoal Ink & Dark Headers:** `#1E1B18` linework, `#2A231C` dark walnut card mastheads
  - **Walnut Desk & Warm Environments:** `#614635`, `#7D5734`, `#9D927B`, `#A1A993`
  - **Vintage Parchment Map:** Land `#D8CCA9` / `#E3D29F`, Ocean `#A5C3BD → #83A39E`, Dashed Contagion Red `#B93829`
- **Character Focal Hierarchy:**
  - **Lead Protagonist Skin:** Warm Peach `#E8C69B` (pops instantly against room & crowd) + signature accent wardrobe (e.g. `#E3B63B` yellow SIMEX jacket)
  - **Anonymous Extras / Executives:** Chalk White `#F5F3EE` with muted navy/charcoal/olive suits (`#2A2E35`, `#42464D`, `#4E575E`)
- **Semantic Financial Chart Palette (Matched to Warm Storybook Tone — Never Harsh Neon):**
  - **Equity / Solvency / Positive Profit:** Muted British Racing Green `#3C6E57` (dark ticker glow `#52C48A`)
  - **Loss / Crash / Danger / Insolvency:** Editorial Crimson `#B93829` / `#C82824` + translucent crimson area-fill gradient (`0.34 → 0.04`)
  - **Escalation Gradient Bars:** Brass Gold `#D9A73B` → Warm Ochre `#D9823B` → Burnt Sienna `#C95232` → Crimson `#B93829`
  - **Dual Document Highlighters:** Warm Yellow `#F3E2A4` (key description) + Soft Coral-Red `#F2A096` (hero loss number)
  - **Intertitle Void:** Pure `#000000` with `#FFFFFF` handwritten italic script

---

## 4. Type & subtitles

- **Framing & Aspect:** `1920×1080` (`16:9`), **`30.0 fps`**.
- **Zero Burned-In Narration Subtitles:** Spoken narration NEVER appears as bottom captions. Visible text is strictly limited to:
  1. **Chart Typography (Crisp Condensed Sans):** `Bahnschrift` / `DIN Condensed` / `Arial Narrow` (`700–900` weight) for card headers (`26–38 px`), real Y/X axis ticks (`19–22 px`), bold bar values (`26–42 px`), and callout pins (`28–34 px`).
  2. **Editorial & Historical Labels (Serif):** `Georgia` bold for bank crests, brass plaques, location pills, map labels, and source footnotes (`19 px` italic).
  3. **Storybook Character Voice & Intertitles (Handwritten):** `Segoe Print` / `Caveat` / `Bradley Hand` for name tags (`"Nick Leeson, 28"`), skit speech bubbles (`36–46 px` inside `#FFFDF7` rounded bubble with `5–6 px` ink border), and pure `#000000` italic typewriter intertitles (`72 px`).
- **Clearance Law:** Every chart value label, callout pin, and rubber stamp must maintain generous margin from plotted curves, threshold lines, and card edges — verified visually on `qc_sheet.jpg` and via `window.TEXTS()` (`cropped=0, overlaps=0`).

---

## 5. Motion quality

- **Cut Cadence:** **`10–16 cuts/min`** (typical shot length `5–10 s` when combining rich chart progression + character acting; faster `2.5–3.5 s` hits during 3-panel collapse escalations). **`0%` static frames** (every shot runs slow camera push-in `1.00 → 1.04–1.07×`, living characters, or active chart drawing).
- **Chart Animation Curves:**
  - **Bar Growth:** `0.40–1.25 s` `easeOutCubic` rising straight from baseline, value label fading in once `u > 0.45`, synced to spoken numbers.
  - **Line + Area Fill Reveal:** Smooth `easeInOutCubic` polyline interpolation (`samplePolyline`) tracing line + matching translucent gradient area fill + live **white-ring crimson tracking dot** at the active tip.
  - **Threshold Lines & Callout Pins:** Dashed horizontal threshold lines draw left-to-right (`0.40–0.55 s`) BEFORE the breaching bar or curve crosses them; callout pins pop on arrival via `easeOutBack` (`0.25 s`).
  - **Rubber Stamps (`INSOLVENT`, `INVISIBLE TO LONDON`):** `0.16 s` `easeOutCubic` slam (`scale 1.75 → 1.0`) paired with a `10 px` camera micro-shake and `anvil_drop` SFX.
- **Velocity-Linked Motion Blur (`cinematic-motion-engine`):** Multi-panel slides apply directional `<feGaussianBlur>` proportional to `(1 - u)²`, strictly clamping to **`0.00 0.00`** once settled (`u >= 1`).
- **Character Lip-Sync & Grounding:** 6-viseme Whisper syllable swap (`closed`, `mbp`, `oh`, `ah`, `ee`, `mid`) during live skit dialogue + natural blinks (`2.55 s` cycle) + elliptical floor contact shadows under every standing figure.

---

## 6. Camera grammar & chart staging patterns

| Pattern | Layout & Camera Move | Best Used For |
|---|---|---|
| **Trading Floor / Room + Floating Live Odometer HUD** | `1.00 → 1.19×` slow push-in on character + prop; screen-fixed upper-left parchment odometer + sparkline card (`510×270`) | Cold-open hooks introducing protagonist + live ticking financial stakes |
| **Split Emblem / Prop + Comparison Bar Chart** | Dimmed room plate; cracking crest/prop on Left (`40%`), Equity vs. Loss comparison bar chart with dashed threshold & rubber stamp on Right (`54%`) | Showing scale breaches (`Loss > Total Equity`), debt ceilings, solvency collapses |
| **Overhead Walnut Desk Dual-Document Split** | Top-down wood desk (`plate_desk.jpg`); scrolling highlighted Ledger tilted `-1.1°` (Left) beside animated Multi-Year Bar + Exponential Curve Chart tilted `+1.0°` (Right) | Pairing concrete primary-source proof (account rows, filings, receipts) with multi-year quantitative growth |
| **Diagonal Comic Phone Skit + Data Irony Props** | Sharp diagonal split (`1070,0 → 850,1080`) with Boss/HQ (Left) + Protagonist on phone (Right), contrasting a `REPORTED PROFIT` ticker against a hidden sticky note (`-#827M`) | Comedy breathers, corporate blindness, multi-voice punchlines with hard silence drops |
| **Vintage Parchment Route Map + Pro Area-Fill Market Chart** | Hand-inked parchment map on slate-teal sea with pulsing shockwaves & dashed contagion routes + crisp bottom-right market crash card (real Y/X ticks, vertical event marker, crimson area fill, tracking dot) | Macro/geopolitical shocks transmitting directly into market indices or currencies |
| **3-Panel Velocity-Blurred Escalation Triptych** | Dark `#0B0A09` void; 3 vertical cards sliding in from Left, Top, Right with directional blur -> `0 px` crisp lock | Stacking rapid 3-beat consequences (`Vanished → Collapsed → Sold for £1`) |
| **Pure Black Italic Intertitle → Sunlit Desk Payoff** | `#000000` typewriter sentence (`2.5–3.2 s`) hard-cutting to quiet sunlit desk prop + single physical payoff (`£1` coin glint, zero captions) | Act 4 moral weight & memorable channel signature ending |

---

## 7. Sound palette & voice cast

- **Master Target:** **`-18.0 to -18.5 LUFS`**, true peak **`-1.5 dBTP`**, `48 kHz` stereo (`highpass=f=60,loudnorm=I=-18.0:TP=-1.5:LRA=8`).
- **Locked 1-Shot Multi-Speaker Cast (`gemini-3.8-flash-tts`, 1 RPM via `lab/kit/reva_tts.js`):**
  - **Narrator (Locked):** **British Male Clear 2 (`voice_ku4zdthyaei6`, Key #1)** — warm, crisp, authoritative British documentary finance storyteller (natural `1.00×`, `~125–165 WPM`). Calculate duration in scripting (`~142 WPM` budget); **NEVER** prompt `"speaking slowly"` and **NEVER** apply `atempo` speedup/slowdown after VO generation (slight post-VO runtime variance is accepted).
  - **Skit Characters (Multi-Voice):** Pair Clear 2 with distinct preset voices (`Algenib` for posh/bewildered executives, `Puck` for breezy/deadpan traders, `Charon` / `Kore` / `Fenrir` as needed). Apply telephone bandpass EQ (`highpass=f=360,lowpass=f=3100,acompressor`) ONLY to phone-call lines.
- **Multi-Mood CC0 / Openverse Music Arc (Zero Suno, Zero Copyright Strikes):**
  - Rotate 3–4 distinct moods matched to story acts (e.g., sneaky pizzicato caper → **hard total silence drop** on comedic deadpan punchline → tense repeating suspense piano → mournful solo piano blooming on the final desk payoff).
  - Sidechain duck music `-4.2 dB` under active voice; sit music around `-30 to -32 dBFS` (`-28 dBFS` during quiet solo-piano outro).
- **Warm Editorial & Chart Foley (`lab/kit/sfx_vault/`, `~35–48 events/min`):**
  - `pop_clean` (bars popping, odometer/chart cards), `paper_swipe` / `paper_rustle` (ledger scrolls, map cuts, flying slips), `marker_scribble` + `swish` (hand-drawn circles, highlighters, threshold lines), `whoosh_light` / `whoosh_deep` (bar surges, market plunges, 3-panel slides), `anvil_drop` (rubber stamps & collapse slams), `vine_boom` (sparingly on major macro shocks/collapses), `mouse_click` (tiny deadpan eye-blink in total silence), `coin_clink` (finale payoff).

---

## 8. Native moves

1. **The Split-Desk Ledger + Growth Curve:** Lay a scrolling primary-source ledger (`-1.1°`) beside an animated multi-year escalation bar + curve chart (`+1.0°`) on a warm overhead walnut desk so viewers simultaneously read the raw secret entry AND feel the exponential financial scale.
2. **The Equity-Breach Threshold Slam:** Anchor a company's solvency bar in British racing green (`#3C6E57`), draw a dashed crimson insolvency line across the chart, then shoot the crimson hidden-loss bar violently past it and slam an angled `INSOLVENT` rubber stamp into the open upper-left chart quadrant.
3. **The Data-Irony Phone Skit + Hard Silence Drop:** Stage a diagonal multi-voice phone call between clueless headquarters (`REPORTED PROFIT` ticker) and a sweating insider (pinned `SECRET ACCT` sticky note), cutting music **100% dead silent** `0.4 s` before the deadpan punchline with a tiny `mouse_click` eye-blink.
4. **The Contagion Map + Pro Area-Fill Crash Inset:** Pair a vintage parchment geography shockwave & dashed red contagion arc with a real-axis market crash card (vertical event marker + translucent crimson area fill + white-ring active tip dot + clean callout pin).

---

## 9. Pitfalls of the medium

- **Chart Labels Colliding with Steep Exponential Curves:** When drawing a steep trend line across bar tops, shift the mid-climb bar's value label (`~30–35 px` left) and lift callout pins cleanly into open cream quadrants above plunging curves.
- **Clashing Pure-White Chart Cards:** Pure `#FFFFFF` boxes look pasted onto sunlit storybook rooms. Always render chart cards on `#F3EDE1` cream parchment with `#1E1B18` ink strokes and `softDrop` shadows.
- **Burned-In Narration Subtitles:** Never sneak narration text onto the final desk payoff or lower third; italic script belongs strictly on pure `#000000` intertitles and comic speech bubbles.
- **Floating Background Extras or Unsettled Blur:** Always give standing background stickmen grounded legs + dark elliptical floor contact shadows, and clamp directional motion-blur `stdDeviation` to `0 0` the instant panels settle.
- **Fake Hand-Typed Map Polygons:** Never hand-code rough SVG polygon blobs for continents. Always copy `kit/lib/{d3.min.js,topojson-client.min.js,countries-50m.json}` and render **Style A Vintage Parchment** with real `d3-geo` coastlines, borders, and exact city `[lon, lat]` coordinates (built once at startup, using `MultiPoint` bounds + `.rotate([-centerLon, 0])` to avoid spherical polygon winding flips).
- **Suno Restriction:** Never touch the `suno` MCP server; source all music beds from CC0/CC-BY Openverse/Freesound or local `music_vault/` and verify every bed by ear via `read_file`.

---

## 10. Reference showcase & files

- **Candidate Showcase Project:** [`projects/stickman-finance-2d-showcase/`](../../../projects/stickman-finance-2d-showcase/)
- **Director Beat Sheet:** [`projects/stickman-finance-2d-showcase/TREATMENT.md`](../../../projects/stickman-finance-2d-showcase/TREATMENT.md)
- **Audio Mixer Reference:** [`projects/stickman-finance-2d-showcase/audio/mix_showcase.py`](../../../projects/stickman-finance-2d-showcase/audio/mix_showcase.py)
- **Reusable Kit & Primitives:** [`studio/styles/2d/stickman-finance-2d/kit/KIT.md`](kit/KIT.md)
- **Discoverable Agent Skill:** [`skills/stickman-finance-2d/SKILL.md`](../../../skills/stickman-finance-2d/SKILL.md)
- **Showcase Stills & Demo Video:** [`showcase/`](showcase/) (`pic_1.jpg`, `pic_2.jpg`, `pic_3.jpg`, `demo.mp4`)

---

## 11. Verification checklist (Mandatory Before User Handoff)

1. `vo_tight.wav` ear-verified (British Clear 2 narrator crisp, skit phone EQ applied ONLY to call lines, zero clipped consonants or bloated gaps).
2. `master_audio.wav` ear-verified (`master_preview.mp3` via `read_file`) at `-18.0 to -18.5 LUFS`, `TP <= -1.5 dBTP`, hard music silence drop clean.
3. `python lab/kit/reva_render.py qc projects/<slug> --at <10-12_beats> --size 1920x1080 --gl none --max-ms 33.0` -> `PASS` (`errors=0`, `blanks=0`, `cropped=0`, `overlaps=0`).
4. Visual inspection of `qc/qc_sheet.jpg` AND independent read-only Critic subagent `VERDICT: PASS` (`reva-qa`).
5. Final MP4 rendered at `1920×1080 @ 30 fps` (`--gl none --grain 0`) and audited with `python lab/kit/reva_render.py qa-video`.
