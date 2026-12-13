# Weird Protocol Finance sound direction

The AI runs this workflow for Shorts and Longs. The user can choose a video in ordinary conversation. No rating session, listening task or new score is required. Keep the channel's current voice, level, music and vault rules.

## Learn before directing

Run `python reva.py brief projects/<slug>` after scaffolding. Read `qc/sfx_direction.json` before writing. Both this command and the planner refresh the profiles in `lab/sfx_learning`. Separate the evidence by format.

- **Channel decisions** supply examples from cuts explicitly approved, chosen for posting or posted. A single video contributes at most one vote for each sound in each role. A cue with a documented action is stronger evidence than a role inferred from a sample family. Check the nearby scene before reusing an example. A selected video can contain imperfect cues.
- **External videos** supply timing and duration hints. Existing REVA studies from the six channel references enter automatically on refresh. For a new external study outside those channels, run `python reva.py sfx study <study>` after its sound measurement. For an existing local video use `python reva.py sfx add "<file.mp4>" --status reference`. No WAVs are copied. Check the analyzed duration, since REVA studies often measure only the opening 180 seconds.
- **Measurement limits** matter. Stereo differences include music, ambience and encoding noise. A missing peak does not prove silence. Weak or mono separation supplies no timing advice. The detector filters weak and very short peaks. It takes a median per video before combining videos. Three contributing videos are needed before timing affects a proposal. A cut offset describes a nearby peak, not the start of a sample. Check transient placement by ear. A caption boundary is too imprecise to position a vocal reaction.
- **Expansion** starts with `missing_from_vault`. Look for recurring actions or sounds across independent selected cuts. Check existing equivalents before proposing an addition. These are research leads only. Never restore a retired effect or import an external recording automatically. The planner re-reads the current manifest and files each time. A new approved sound can declare a list of `roles` in its manifest entry. Short restrictions still apply.

## Direct the scene before mixing

1. Mark visible contacts, turns and punchlines in the treatment. Specify where narration should be alone. A chart number or a mention of money is insufficient reason to add a cash register.
2. After aligning the VO, write `audio/sfx_beats.json` in absolute episode seconds. Use the visible contact time for a physical action and the **last word's end** for a reaction. For a transition use the cut. Mark only indispensable physical contacts as `essential`. No minimum hit count.
3. Run `python reva.py sfx plan projects/<slug> --format short` or use `--format long`. Supply `--words <path>` when the current alignment has a versioned filename. Check `qc/sfx_plan.json`. A null sample means leave that moment quiet. Roles include document, page_turn, writing, photo, click, typing, payment, coins, counting, reveal, transition, bounce, reaction, tension, impact and silence.
4. Pick by action and material. Preserve the final `role`, `anchor` and short descriptive `note` alongside each sample in `window.EV`. Convert event time to chapter-local seconds for multi-chapter animations. Keep anchor in episode seconds. Always audition the assembled voice and effects at the opening, a dense explanation and a joke. If a sound makes the fact harder to hear or spoils a reveal, drop it. Compare the line with just the voice if uncertain. Follow the current channel mix settings. No change to background music.
5. After the final stitch, run `python reva.py sfx capture "<exact.mp4>" --events projects/<slug>/audio/master_events.json` immediately, while the sheet belongs to that export. Capture stores only pending metadata keyed by the file hash. A different runtime is rejected. Matching length alone cannot identify a version, so never attach a guessed cue sheet. If the version is uncertain, omit the sheet and use the rendered audio when selected.

Example of a timed action plan

```json
{"dur": 60, "beats": [
  {"t": 2.4, "role": "silence", "note": "Let the opening figure land"},
  {"t": 8.1, "role": "document", "note": "Filing hits the desk"},
  {"t": 16.8, "role": "reaction", "note": "Final syllable of the punchline"}
]}
```

## Record a decision once

When the user approves a specific cut, says they chose it to post, or confirms publication, run the corresponding command with the exact local file. Keep approval of a single asset separate. These commands record metadata only and never upload anything.

```powershell
python reva.py sfx add "<exact.mp4>" --status approved
python reva.py sfx add "<exact.mp4>" --status selected
python reva.py sfx add "<exact.mp4>" --status posted
```

Use just the applicable status. For an older verified export, `--events <matching-sheet.json>` can provide its documented cues. Without matching capture or verified sheet, only audio timing is learned. Re-selecting the same cut does not multiply evidence. Another cut in the same project's out folder replaces the prior selection. Decisions persist as local snapshots. To withdraw a selection run `python reva.py sfx forget <project-slug-or-id>`. Run `python reva.py sfx sync` to inspect the current totals. A posting decision outside REVA is unknown until the user or a trusted record identifies it.
