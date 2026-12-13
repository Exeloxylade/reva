# Writing an episode before production

The writing agent owns this work. Do it before choosing a scene template, writing narration, or generating audio. The viewer should finish able to explain something specific. The creator's personal review stays outside production.

## Find the story in the evidence

Run `python reva.py brief projects/<slug>` to prepare `script_brief.json` and see related episodes. The Short and Long scaffolders already prepare the file. Read the nearest scripts, including promos. Keep the channel's voice and visual identity. Identify a question the earlier episodes left open. If swapping two company names would leave the same story, change the investigation.

* Write the viewer's **question** in their words. Pin down what they already know and the decision, surprise or consequence that makes the question matter.
* Inspect the original record. Check date, units, comparison period, denominator, jurisdiction and anything that weakens the headline. Separate observations, your calculation and speculation. Never invent a quote, motive, credential or audience reaction. For finance, explain the mechanism and limits. Avoid personalized advice and certainty about returns.
* Explore at least two plausible answers or openings privately. Choose the one the evidence best supports. Record **angle** (the work you did), **structure** (how the argument develops), **visual_proof** (what the viewer can see) and **payoff** (the answer in ordinary language). Use these fields as planning notes. Change the plan if the research changes.
* For factual work keep **kind** as `factual`. Record every load-bearing claim, especially the headline, quantities, allegations and comparisons. Store a local text copy of the relevant original passage in `research/` with its source URL. For an original fictional story use `fiction` and empty claims. Real-world assertions inside a skit still need evidence.

## Write from that investigation

Start on the most revealing action, object, or discrepancy. Let the first lines deliver some of the title's promise. Name who did what. Explain the causal step a viewer could miss. A chart should make a comparison visible while narration explains why it matters. Cut sections that only repeat the premise or announce a reveal.

A Short can follow one revealing example to a complete answer. A Long can test a plausible competing explanation and show where it fails. Each chapter should change what the viewer knows. A promo earns its own insight. Choose the sequence that fits this case. Never import a reference's sentences, fixed chapter arc, joke schedule or outro.

For example, a fictional shop ends Friday with twice the usual cash. A draft that says “Everything changed on Friday” hides the useful detail. Try “By closing time the till held twice as much cash. Half belonged to customers waiting for Monday’s deliveries.” Show the pending orders beside the till. The audience can now explain why the owner still has to budget for deliveries. Use this reasoning to develop an original example.

Read the draft aloud in the intended language. Use the speaker's vocabulary, contractions, complete sentences, fragments, silence or humour where they make sense. Remove forced mistakes, fake intimacy, empty cliffhangers and slogans. End when the opening question has a concrete answer. Read the opening and closing back to back and check the title against both.

### Fun Storytelling & Anti-Data-Overload Law (Weird Protocol Standard)
Verified facts make a channel trustworthy; **story, analogies, and comedy make people actually watch.**
- **Max 1–2 headline numbers per visual beat (~10–14 memorable numbers per 16-min Long episode):** Do NOT dump 40 SEC footnote numbers into the voiceover like an equity-research memo. Pick the handful of jaw-dropping numbers that carry the story and cut every sub-footnote that slows the viewer down.
- **Translate every finance trick into a funny everyday analogy:** Never leave accounting jargon (VIEs, Level 3 derivatives, credit guarantees, subordination, RPO) abstract — immediately compare it to something absurdly relatable (a broke roommate's Lamborghini lease, a pawnshop co-signing its own customers, calling an IOU a profit).
- **Comedy & Reaction Rhythm (`every 20–35s`):** Weave dry British sarcasm, absurd visual setups, playful meme-SFX punchlines, and 3–4 crisp multi-voice character skits throughout the entire video — never isolate humor into only two spots 8 minutes apart.

## Connect the draft to the brief

In `script_brief.json` set **opening** and **ending** to distinctive exact excerpts near the start and end of the final narration, excluding performance tags. Each claim uses **line** (exact spoken passage), **source** (original URL), **file** (project-relative text snapshot), and **excerpt** (exact supporting passage). For derived numbers include **calculation** with the inputs, arithmetic and units. Verify the reasoning against the actual record. The offline tool checks text links and flags unmatched numbers. It cannot verify truth, authority or context.

Use `audio/vo_script.json` or `audio/master_tts_script.json` as the narration master. Keep alignment text derived from it. Run `python reva.py gate projects/<slug> --stage script` before TTS. Fix the underlying issue in the research or draft. Never rewrite for a target contraction rate or add performance tags for points.

### Duration Budgeting (Script Time Only — Never Time-Stretch VO)
Estimate target runtime while drafting the script from natural `1.00×` speaking rates (`~150 WPM` Long, `~165 WPM` Short, `~142 WPM` Documentary) — `reva gate --stage script` prints the live estimate before TTS. Adjust length by tightening or expanding the draft *before* generating speech. Once the VO WAV is generated, keep pure `1.00×` natural playback speed: NEVER apply `atempo`, speedup, or slowdown filters to hit an exact runtime. Slightly shorter or longer finished audio (`-20%` to `+25%`) is acceptable because voice stability outranks exact duration.

Record the actual final cut's AI use in `qc/ai_usage.json` when known. Set `complete` to true only after checking the whole cut. Use booleans for `realistic_synthetic_scene`, `altered_real_event`, `real_person_impersonation` and `ai_music_main_focus`. Keep unused assets out. Missing information stays unknown. This guidance is outside scoring.

## How production uses the checks

The agent completes this file. The creator never has to fill it in. The brief command preserves an existing draft. Unfinished plans and broken claim links fail before speech generation. Archived projects without a brief can still be inspected. Supply a brief when bringing an archive back into production. For a Short that intentionally promotes a differently named Long, pass `--allow-companion <long-slug>` to both the gate and TTS.

The five automated categories cover wording, claim links, visual craft, voice and channel overlap. An unmeasured category leaves the total blank. A high total cannot cancel a failed check. The total has no personal review, simulated viewer satisfaction or monetization prediction. Use the AI critics for contextual reasoning. Personal notes and timestamp flags are optional and separate.

Run live QC before final delivery. A still sheet cannot measure animation. Render the master and run video QA before `python reva.py gate projects/<slug> --stage final --commit-memory`. Only successful final runs can add the episode through the gate.
