---
name: reva-qa
description: "Internal Two-Agent QA/QC Critic Gate for REVA videos, 2D/3D rigs, maps, and live web previews. Coordinates directly with the Director's plan (TREATMENT.md / beat sheet + STYLE.md + user brief) to verify that what was intended actually appears cleanly on screen, paired with fast automated technical QC (reva_render.py qc) before user handoff."
---

# REVA Director-Coordinated QA/QC Pipeline

QC does **not** stall builds over bloated generic checklists. Its core job is **Intent vs. Reality**: coordinate directly with the **Director's plan (`TREATMENT.md` / beat sheet + `STYLE.md` + user constraints)** and verify that what was planned actually shows up cleanly on screen — without crashes, lag, or visual glitches.

---

## Fast Pre-Handoff Gate (3 Lean Steps)

### 1. Automated Technical Check on the Director's Planned Beats (`reva_render.py qc`)

Pass the Director's key beat timestamps (`--at ...` from `TREATMENT.md`, or `--samples 9` when evenly spaced):

```cmd
python lab/kit/reva_render.py qc <scene_dir_or_html> --at <director_beat_times> --max-ms 33.0
```

This single fast headless pass writes `<dir>/qc/qc_report.json` + `<dir>/qc/qc_sheet.jpg` and catches objective breakage immediately:
- `0` JS exceptions / `console.error` and `0` failed asset loads (`HTTP >= 400`)
- Smooth steady-state frame time (`p95_ms <= max_ms`)
- `0` blank frames, non-static timeline, `0` cropped/overlapping `window.TEXTS(t)` boxes

---

### 2. Director-Aligned Critic Review (`reva-qa-critic`)

Hand off to an **independent read-only QA/QC Critic subagent** (`EnableWriteTools: false`, fresh context) with:
1. **Director's Plan:** `TREATMENT.md` (or shot/beat sheet stating what each beat is supposed to show), `STYLE.md` (if used), and the user's explicit constraints.
2. **Evidence:** `qc/qc_report.json`, `qc/qc_sheet.jpg` (visually inspected via `read_file`), and `research/` notes (if factual/geographic).

The Critic evaluates **only what matters** — **Planned Intent vs. Rendered Reality**:
1. **Shot-by-Shot Intent Match:** For each planned beat in the Director's sheet, does `qc_sheet.jpg` actually show the intended subject, action, camera framing, and sync? (e.g., if Director planned *"Hold on Ogygia while narrating Calypso"*, Ogygia must actually be centered on screen at that timestamp.)
2. **User Constraints & Style Fidelity:** Obeys every explicit requirement/negative constraint from the user and chosen `STYLE.md` (no unrequested UI clutter, wrong dimension, or unwanted renders).
3. **Domain & Visual Sanity:** Independent facts/routes/anatomy match `research/` (zero overland sea cuts, zero chronological errors, zero broken joints, no clipped/slashed text).
4. **Technical Health:** `qc_report.json` is `PASS` (`0` errors, smooth frame budget).

Output strictly:
- `VERDICT: PASS` — intent matches reality with zero Critical/Major defects, OR
- `VERDICT: FAIL` — concise bullet list of exact mismatches between **Planned** vs **Observed** + concrete fix.

---

### 3. Fast Internal Revise Loop (Max 2 Rounds — Don't Over-Hold)

- On `VERDICT: FAIL`, fix the reported mismatches internally, re-run `reva_render.py qc`, and confirm with the Critic.
- Keep it fast and practical (**at most 2 internal revision rounds**): do not hold up delivery nitpicking minor taste items outside the Director's plan.
- Once `VERDICT: PASS` (and `qa-video` passes if an MP4 was requested), present the verified build to the user.
