# REVA v2 Autonomous Dual-Critic QA/QC Gate (`studio/QA.md`)

REVA's QA pipeline is **100% autonomous and self-gating** — zero human pauses are embedded in the workflow. Every stage runs fast automated checks and updates a non-blocking `qc/review_board.html` so the user can peek at live QA anytime during build or review the finished MP4 at the end.

```mermaid
flowchart LR
  W["Research and script brief → Original draft → Read aloud"] --> S
  S["Gate 0-1: reva gate --stage script\n(De-Slop + Spoken Voice + Word Budget + Channel Memory)"] -->|FAIL| FIXS["AI Rewrites Script"]
  S -->|PASS| A["Gate 2: reva gate --stage audio\n(Natural 1.00x Stability + WPM + LRA + Breathers)"]
  A -->|FAIL| FIXA["AI Fixes TTS Turns"]
  A -->|PASS| V["Gate 3: reva_render.py qc\n(Perf + Clutter/Dashboard + 360px Mobile + Alive Motion)"]
  V -->|FAIL| FIXV["AI Simplifies Layout"]
  V -->|PASS| C1["Gate 4A: Technical Critic\n(TREATMENT.md vs qc_sheet.jpg)"]
  V -->|PASS| C2["Gate 4B: Blind Hostile Viewer & YPP Critic\n(NO TREATMENT.md — hunts AI slop & repetition)"]
  C1 & C2 -->|FAIL max 2 rounds| FIXV
  C1 & C2 -->|PASS| U["Render Final MP4 + Auto-Refresh review_board.html\n(Non-Blocking Post-Finish Cockpit)"]
```

## Two Complementary AI Critics (Fixing Plan-Blind QA)
1. **Critic A — Technical & Director-Intent Critic:** Has `TREATMENT.md`, `STYLE.md`, `research/`, `qc_report.json`, and `qc_sheet.jpg`. Confirms every planned beat, route, chart, and constraint actually rendered cleanly without bugs, overlaps, or lag.
2. **Critic B — Blind Hostile Viewer & YouTube Policy Reviewer (`skills/reva-qa/SKILL.md`):** Deliberately **NOT given `TREATMENT.md` excuses**. Sees only what a cold YouTube viewer and YouTube Partner Program human reviewer see: script, `qc_sheet.jpg` + `mobile_sheet.jpg`, thumbnails, hook audition audio, `script_lint.json`, and `channel_memory` overlap.
   - Hunts AI-slop phrasing, over-polished textbook-essay narration, HTML SaaS-dashboard clutter, boring first-30s hooks, and cross-episode repetition risk under YouTube's Inauthentic Content policy.
   - Outputs structured `qc/critic_report.json` + `VERDICT: PASS|FAIL` (capped at 2 fast internal revision rounds).

## Non-Blocking Post-Finish Review (`qc/review_board.html`)
- Updated automatically by `reva gate`, `wp_stitch.py`, and `python reva.py review projects/<slug>`.
- Displays the **automated diagnostic scorecard (pending until measured, never a human or YPP rating)**, live gate statuses, finished MP4 player with **1-key timestamp flagging** (`A`/`C`/`B`/`V`/`F`/`G`), script redline, 360px mobile strip, Dark/Light YouTube Feed Thumbnail Simulator, and YouTube AI Disclosure guidance.
- Personal review is outside the pipeline. No user approval or score is required. The board optionally exports `qc/human_review.json` whenever the user wants targeted post-finish fixes.
