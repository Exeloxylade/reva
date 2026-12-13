---
name: reva-qa
description: "Autonomous Dual-Critic Anti-Slop QA/QC Gate for REVA videos, 2D/3D rigs, maps, and live web previews. Runs fail-fast automated script/audio/visual anti-slop gates (reva gate + reva_render.py qc), pairs Technical Critic A (Intent vs. Reality) with Blind Hostile Viewer & YouTube Policy Critic B (hunts AI slop, HTML dashboard clutter, and cross-episode repetition), and updates the non-blocking review_board.html before user handoff."
---

# REVA v2 Autonomous Dual-Critic QA/QC Pipeline

This pipeline is **100% self-gating** — never stall the user with mid-build approval pauses. Catch and fix AI-slop fingerprints *before* expensive TTS or full MP4 rendering, and keep `qc/review_board.html` refreshed silently for live peeking or post-finish review.

---

## Autonomous Fail-Fast Gate Sequence

### Before the first draft

Read [the writing guide](../../studio/SCRIPTING.md) and run `python reva.py brief projects/<slug>` before drafting. The agent selects an original angle, maps claims to sources, and writes toward a concrete payoff. Check the opening and ending against the brief before TTS. Never force a speech pattern for points.

### Gate 0–1 (Before TTS — 2s, 0 API Calls)
```powershell
python reva.py gate projects/<slug> --stage script --format long|short|documentary
```
Blocks the builder from spending TTS quota until the script clears:
- LLM antithesis spam (`"Not X — it's Y"`) & essay clichés (`"let that sink in"`, `"pull back the curtain"`)
- Claim links and risky expert or investment advice. Verify original passages independently. The checker measures links only.
- Script-stage natural `1.00×` runtime estimate (`est_runtime` word budget vs target — adjust length in the script BEFORE TTS, never by time-stretching VO afterward)
- Cross-episode originality against `lab/channel_memory.json`

### Gate 2 (After TTS, Before Coding Chapters — 5s)
```powershell
python reva.py gate projects/<slug> --stage audio --format long|short|documentary --audition
```
Verifies **natural `1.00×` speech stability** (automatically flags `TIME_STRETCHED_VO` if `atempo`/speedup/slowdown was applied vs raw TTS; accepts `-20%..+25%` runtime variance), natural WPM range, `LRA` expressiveness (`>= 4.8 LU` target `5.5–10.0 LU`), rolling 30s cadence dynamics, breather pauses, and exports lightweight `qc/audition_hook.mp3` for Critic B.

### Gate 3 (Before Full Render — 10s)
```powershell
python lab/kit/reva_render.py qc <scene_dir_or_html> --at <director_beat_times> --max-ms 33.0
```
Writes `qc/qc_report.json`, `qc/qc_sheet.jpg`, `qc/visual_lint.json`, and **`qc/mobile_sheet.jpg` (`360px` phone width)**:
- `0` JS/network errors, `p95_ms <= max_ms`, `0` blanks, `0` cropped/overlapping `TEXTS`
- **Visual Anti-Slop:** catches HTML SaaS-dashboard clutter (excessive boxes/pills/`>55` non-filing words), `360px` unreadable soup, dead-slideshow beats, abrupt style whiplash, and recycled frame `dHash` layouts.

### Gate 3B — Style Boundary & Visual Parity Gate (1s)
```powershell
python reva.py gate projects/<slug> --stage style
```
Verifies the project's pinned `project.json` -> `style.json` boundaries: SHA-256 lock integrity of approved styles (including locked `lab/kit/` engine files), zero forbidden cross-style shared kits/assets, zero forbidden music (`allow_music: false` on Shorts), zero leaked meme SFX in styles where `allow_meme_sfx: false`, AND builds **`qc/style_parity_sheet.jpg`** (golden `showcase/pic_1..3.jpg` on top vs. this episode's frames on bottom) for Critic A visual parity inspection!

---

## Gate 4 — Dual Independent Critics (Run in Parallel, Fresh Read-Only Subagents)

Delegate BOTH read-only Critics (`TypeName: "research"`) before rendering the final full-length MP4:

### Critic A — Technical & Director-Intent Critic
- **Inputs:** `TREATMENT.md`, `STYLE.md`, user constraints, `research/`, `qc/qc_report.json`, `qc/qc_sheet.jpg`.
- **Job:** Verify **Planned Intent vs. Rendered Reality** — beat sync, factual/geographic accuracy, anatomy, text clearance, and zero technical errors.

### Critic B — Blind Hostile Viewer & YouTube Policy Reviewer
- **Inputs (NO `TREATMENT.md` excuses!):** Script text, `qc/qc_sheet.jpg`, `qc/mobile_sheet.jpg`, thumbnails (if generated), `qc/audition_hook.mp3` (listened via `read_file`), `qc/script_lint.json`, and `channel_memory` overlap summary.
- **Job:** Act as a cynical cold YouTube viewer + YouTube Partner Program *Inauthentic Content* reviewer trying to reject the video. Must answer concretely with line numbers / timestamps:
  1. **AI Slop & Over-Polish Smell:** Quote exact lines, visuals, or voice cadence moments that sound like a spotless AI essay or teleprompter instead of a real person talking naturally.
  2. **First-30s Click-Off Risk:** Where would a real viewer get bored, confused, or cringe?
  3. **HTML Dashboard / Template Check:** Does any beat look like a Tailwind/SaaS dashboard or cluttered slide deck instead of an intentional animated frame?
  4. **YPP Inauthentic Content Risk:** Compared against past episodes in `lab/channel_memory.json`, could a reviewer view this as repetitive/mass-produced template output?
  5. **Promise vs. Payoff:** Do the title & thumbnail honestly match the opening hook and final payoff?

Both Critics output strictly:
- `VERDICT: PASS` — zero Critical/Major defects, OR
- `VERDICT: FAIL` — concise bullet list of exact timestamp/line defects + surgical fix.

Save the merged Critic outcome to `projects/<slug>/qc/critic_report.json` (`{"verdict": "PASS|FAIL", "critic_a": ..., "critic_b": ..., "findings": [...]}`).

---

## Fast Autonomous Revise Loop (Max 2 Rounds) + Non-Blocking Handoff

1. On `VERDICT: FAIL` from either Critic, fix the exact defects internally, re-run `reva_render.py qc` + `reva gate`, and re-confirm (max 2 lean rounds — never stall over minor subjective nitpicks).
2. Once both Critics return `VERDICT: PASS`, render the final MP4, run `qa-video`, and finalize:
   ```powershell
   python reva.py gate projects/<slug> --stage final --commit-memory
   ```
3. Present the finished MP4 AND the clickable non-blocking `projects/<slug>/qc/review_board.html` (automated checks with incomplete categories left unscored + MP4 player with 1-key timestamp flagger + YouTube Feed Simulator). If the user later exports `qc/human_review.json`, apply only those exact flagged timestamps/paragraphs.
