# Directing a REVA Studio Film

The universal filmmaking and visual-explainer directing method shared across every style in `studio/styles/*/STYLE.md`. Pair this document with:
- [`TECHNIQUE.md`](TECHNIQUE.md) — deterministic timeline contract, persistent CDP rendering, audio sync, and QA checks.
- One `studio/styles/<slug>/STYLE.md` — the chosen style's 11-section visual, camera, material, and sound invariants.

You are the director, not a tech demo. A film is judged in this order: **sound → rhythm → camera → directing** (clarity, causality, staging, emotional arc). Clean 3D frames are only the starting point.

---

## 1. Take the Brief & Anchor Research First

Before sketching shots, lock two foundations:
1. **Subject truth (REVA Brain):** Understand the real mechanism, verified standards/specs, geometric anatomy, and falsifiable `must_show` checkpoints (`reva transcribe` → `reva research ...`). Never animate guesses.
2. **Production defaults:**
   - Length **30–90 s** (tight beats padded; avoid meandering filler).
   - Aspect ratio matched to target surface: **1080×1920** (vertical explainer/Shorts, 30 fps default) or **1920×1080** (widescreen 24/30 fps). Override with `--size WxH` and `--fps N`.
   - Default visual loudness target: **−14 LUFS**, true peak ≤ **−0.6 dBTP**.
   - Keep **80%+ of pixels completely unobstructed** by UI cards; on mobile 9:16 keep hero geometry inside the middle 55% (`y ∈ [280, 1520]`).

---

## 2. Treatment Before Code (`TREATMENT.md`) — Plus Anti-Clone Guard

Never write scene HTML straight from a template without a plan, and never blindly clone a demo or reference video shot-for-shot. Write a concise `TREATMENT.md` first containing:
1. **Three candidate structures** (a few lines each — e.g., *failure-then-fix*, *outside-to-inside X-ray*, *progressive stress countdown*), then state the chosen structure and why.
2. **Logline & 6-Act Arc**:
   - **Cold-Open Visual Proof (0–6s):** Earn attention immediately with a concrete failure, paradox, or physical reveal — never a slow logo card.
   - **Overview & Human Scale (6–15s):** Orbit to the whole grounded diorama/assembly with a human scale anchor (`buildWorkerFigure` or familiar object) and numbered locator pins `(1)…(N)`.
   - **Rule / Mechanism Sequence (Acts 1..N):** **One Idea Per Shot** — *Close-up Mechanism → 3D-Tracked Caliper Spec → Wrong-vs-Right Contrast*.
   - **Cutaway / X-Ray Payoff:** Reveal hidden internal forces or cavities via clean flush section slices or Fresnel translucent shells (`createConcreteCoverGlassMaterial`).
   - **Completed Assembly Payoff:** Calm continuous orbit around the finished, working system.
   - **Summary Checklist (3–4s):** Dim the 3D viewport smoothly (`rgba(16, 20, 26, 0.90)`) and check off each rule cleanly.
3. **Shot list with *why***: framing, angle, camera move, focus/band target, duration, and what single claim it proves.
4. **Beat sheet & timing grid**: second-by-second visual state paired with voiceover lines and `window.EV` sound hits.
5. **Sound design table**: per section, list ambience bed, material-matched procedural foley (`events.json`), and musical pulse state.

**Anti-Clone Guard (*Not the demo again*):** When building from an existing style or studied reference, change at least **4 of 6 dimensions** to fit your new topic: structure, opening frame, signature native move, camera path, sound shape, and ending.

---

## 3. Explainer Clarity Rules (Animate Causality, Not Slide Decks)

- **One Idea Per Shot:** Never stack multiple competing specs into one frame. When proving `4 cm` cover, show ONLY the concrete slice, stirrup, and one crisp `4 cm` caliper.
- **Animate Causality:** If narration talks while the 3D scene sits static, the explainer has failed. Move both the camera (`RevaMotion.camTrack` monotonic splines, zero overshoot) and the mechanism (`bend 0° → 135°`, `load → sway → spall`, `spacer lifts cage`, `pressure shuts valve`).
- **One World → Screen Function:** Every 2D pill, leader line, caliper, or focus band tracks 3D coordinates through `ctx.hud.proj(pt)` — never hand-typed screen offsets that drift when the camera moves.
- **Readable Type Discipline:**
  - Subtitles stay ≥ `max(1.8 s, speech_duration + 0.6 s)`.
  - On-screen labels remain fully inside the viewport for at least `max(1.5 s, latin_chars / 15 + 1.5 s)` (or `cjk_chars / 4.5 + 1.5 s`), verified automatically by `python lab/kit/reva_render.py readcheck`.

---

## 4. Sound Is Half the Film (Grid First, 3 Layers, Real Silences)

- **Lock to one timeline (`RevaMotion.createTimeline`):** Export visual hits to `window.EV` so `lab/kit/reva_sfx.py` places every click, pop, thump, metallic ring, or crack at **0 ms offset** from the picture.
- **Three audio layers:**
  1. Subtle environmental bed (subtle room tone, wind, or ambient pad).
  2. Material-matched procedural foley (`clack`, `metal_ping`, `concrete_crack`, `wood_tap`, `snap`, `whoosh`, `pop`).
  3. Restraint in music — score with pulse/percussion/plucked textures matching the style palette. Avoid syrupy generic "piano and strings".
- **At least two intentional silences** (or sudden dropouts) right before major turns or failure reveals; the first sound returning after silence carries maximum weight.
- **Audio transitions (J-cuts & L-cuts):** Bring the next act's sound slightly early (`-0.25 s`) or let the previous act's resonance trail over a camera transition at least twice per film.
- **Voice priority:** Compress narration first and duck music/bed beneath speech so every syllable reads effortlessly.

---

## 5. Prove One Real Frame Before Rendering Full Video

Never burn full-length renders blind:
1. Render **style frames & key timestamps first** (`python lab/kit/reva_render.py still` + `sheet` or `reva-code compare --crop`).
2. Check side-by-side against `STYLE.md` and `must_show` checkpoints (`reva-code audit`).
3. Only after every checked frame looks credible, cohesive, and legible should you render the full timeline (`reva_render.py video`) and run final audio/black-frame QA (`reva_render.py qa-video`).

---

## 6. Director-Coordinated QA/QC Gate Before User Handoff (`studio/QA.md`)

QC coordinates directly with your Director plan (`TREATMENT.md` / beat sheet) to confirm **what was intended actually shows up cleanly on screen** — fast and focused, without stalling on bloated checklists:
1. Run `python lab/kit/reva_render.py qc <target> --at <planned_beat_times>` (or `--samples 9`) to capture the planned beats into `qc/qc_sheet.jpg` and verify technical health (`qc/qc_report.json`: `0` errors, smooth `p95_ms` frame time, `0` blanks/crops).
2. Hand `TREATMENT.md` (planned intent per beat), user constraints, `qc_report.json`, and `qc_sheet.jpg` to an **independent read-only QA/QC Critic subagent** (`skills/reva-qa/SKILL.md`).
3. If the Critic spots real **Planned vs. Observed** mismatches or technical/visual breaks (`VERDICT: FAIL`), fix them internally, re-run `qc`, and re-confirm (max 2 lean rounds). Deliver to the user once `VERDICT: PASS`.
