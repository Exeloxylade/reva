# REVA Director-Coordinated QA/QC Gate (`studio/QA.md`)

QC works **with the Director**, not as a bloated generic bureaucracy. Its single purpose is verifying **Intent vs. Reality**: confirming that what the Director planned in `TREATMENT.md` (beat sheet + `STYLE.md` + user constraints) actually renders cleanly on screen without bugs or lag.

```mermaid
flowchart LR
  D["Director Plan\n(TREATMENT.md + User Brief)"] --> B["Builder Agent"]
  B --> T["1. reva_render.py qc\n(--at director beats)"]
  T -->|FAIL| B
  T -->|PASS| C["2. Independent QA Critic\n(Planned Intent vs qc_sheet.jpg)"]
  C -->|Mismatch / Defect| B
  C -->|VERDICT: PASS| U["Deliver Verified Result to User"]
```

## How Director & QC Coordinate
1. **Director Declares Intent (`TREATMENT.md` / Beat Sheet):** Lists each key timestamp and what must visibly happen on screen (subject, camera hold, callout, factual/map state, UI controls).
2. **Automated Technical Gate (`reva_render.py qc --at <director_beats>`):** Captures those exact planned timestamps into `qc/qc_sheet.jpg` and verifies `0` console/asset errors, smooth `p95_ms` frame times, `0` blank frames, and `0` cropped/overlapping `TEXTS` boxes.
3. **Independent Critic Verifies Intent vs. Reality (`reva-qa-critic`):** Inspects `qc_sheet.jpg` + `qc_report.json` against the Director's beat sheet (`skills/reva-qa/SKILL.md`).
   - Flags only genuine **Planned vs. Observed** mismatches, constraint violations, factual/visual breaks, or technical failures.
   - **Fast loop (max 2 rounds):** Do not stall over minor subjective nitpicks outside the Director's plan — fix real mismatches and ship once `VERDICT: PASS`.
