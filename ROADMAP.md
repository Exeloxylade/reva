# REVA 2.0 roadmap and release criteria

RC 1 builds on the local 1.0 baseline and Alpha 1. The production checkout stays on 1.0 while the release candidate is evaluated. Engine upgrades never promote or rewrite a creative style.

| Original milestone | Working in RC 1 | Remaining validation or extension |
|---|---|---|
| Baseline and Style Vault | Production tag, SHA-256 inventory, five independent style archives, protected cast and sound assets, project recovery | Ten rendered samples cover two 2D productions. Approve animated and sound benchmarks for the other three styles before claiming visual parity there. |
| Alpha 1 universal architecture | Shared rules, 18 guides, Codex, Gemini and Claude entry files, JSON handoffs, optional chat-completions advice | Verify a real handoff in a second agent. Test the chosen endpoint before relying on its output. |
| Alpha 2 creative memory | Timestamped decisions, next task, open changes, same-style lessons, prior feedback and revision pairs, source checkpoints | Explicit lessons are the only reusable creative feedback. No model training or automatic changes to approved styles. |
| Alpha 3 scenes and components | Ordered HTML scene manifests, local clocks, five adjustable animatic layouts and a searchable Engineering Lab | Convert older chapters only on new cuts. A single existing page is one cache unit. |
| Alpha 4 Studio | Episode filtering, storyboard jump links, box annotations, DOM targets, scene review, version wipe, checkpoint recovery and whole-cut approval | Canvas objects use coordinates unless the author exposes a DOM target. The editor changes source files through the agent. |
| Beta 1 rendering and inspection | Checksummed resumable scene clips, parallel frame capture, timing preflight, audio remux, export gate, sampled motion and sound inspection | Check warnings manually. Check motion and legibility at delivery size. |
| Beta 2 reference analysis and direction | Editable blueprints, timed narration, evidence flags, shot suggestions, SFX cues, rough animatics, optional visual critic | A rule-based suggestion cannot establish truth, creative quality or licensing. |
| RC production validation | End-to-end isolated scene exercise, full existing Short comparison, long-form frame samples, package restore checks | Complete a new creator-reviewed episode and a long-form export with real audio. Validate a new machine and second agent. |
| Stable 2.0 | Candidate available alongside 1.0 | Promote only after actual production review. Preserve tags and the old working copy. |
| 2.1 audience learning | Optional CSV import, retention deltas and same-style historical summaries | Validate on authentic exports. Direct YouTube account sync and automatic publishing remain outside this release. |

## Release checks

- Use `python reva.py vault verify --frames` on the target machine. Inspect differences and preserve the old baseline when diagnosing drift.
- Run `python -m unittest discover -s tests -v`. On Windows use `.venv\Scripts\python.exe` if the virtual environment is inactive.
- Recover a packed snapshot to an empty directory and compare project locks. Never extract over a production checkout.
- On an active test episode, review the complete picture and mix, request one revision, verify that previous approval expires, then approve the revised preview in Studio. Check the inspection sheet and final gate before delivery.
- Preserve the result of each live check in a release note. Treat absent source media as missing. Never fabricate an approval, performance data or a replacement master.

See [Production guide](PRODUCTION.md) for the working commands and [Release checks](VALIDATION.md) for the local evidence.
