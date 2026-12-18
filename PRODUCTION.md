# REVA 2.0 production guide

Open **REVA Studio.cmd** on Windows. On another host activate the project environment and run `python reva.py studio open --browser`. The library and player run on the local machine. Open only trusted HTML projects. Use the setup section in [README](README.md) on a fresh host.

## Resume or start

Run `python reva.py studio resume <slug> --json` to read the style path, revision, media checks, current approvals, open changes, next task and style lessons. Pin a new project with `python reva.py project lock projects/<slug> --style <style-id> --format long` or the matching short profile. Read the pinned guide. For narration, use the writing brief and script gate in [REVA.md](REVA.md).

## Plan, inspect and draft

Use a fresh output path for each run. The following commands use the saved Short as a read-only example on a machine with its original media.

```text
python reva.py produce inspect projects/short-fed-425-dotcom/out/weird_protocol_short_fed_425_dotcom.mp4 --out .reva/reference
python reva.py produce plan short-fed-425-dotcom --reference .reva/reference/blueprint.json --out .reva/story.json
python reva.py produce draft .reva/story.json --out .reva/boards
python -m http.server 8765 --bind 127.0.0.1 --directory .reva/boards
```

- **Compare** two local videos with `python reva.py produce compare before.mp4 after.mp4 --out .reva/difference.json`. REVA checks every decoded frame, ranks the biggest differences, and compares the first decoded audio tracks. Use matching frame rates, lengths and dimensions. Codec differences can change individual pixels.
- **Inspect** decodes the video, samples at about 4 Hz by default and writes an editable JSON blueprint and a contact sheet. Use `--hz 12` to inspect faster motion. Measurements include common colors, edge density and center, optical flow, possible cuts, frame variation, audio levels and duration. A still diagram or white transition can legitimately trigger a warning. The earlier `reva_render.py qc` checks exposed text rectangles, errors, frame timing and overlaps. Pixel sampling can miss brief issues.
- **Plan** reads authored scene times, recognized beat dispatches, aligned words and SFX. For a new story add `--script path/to/script.txt` for an estimate using the pinned speech rate. Add `--evidence evidence.json` mapping shot IDs to primary sources, for example `{"s001":"source document, page 3"}`. Verify the underlying claim and units manually. Missing numeric sources are flagged. An optional reference suggests pacing. The original style remains authoritative.
- Open [the animatic](http://127.0.0.1:8765/preview.html) while the last command runs. Press Ctrl+C to stop the local server.
- **Draft** reads the editable storyboard. Change each shot's `component` and optionally set `"labels":["first","second"]`. Open **Motion library** to try the five layouts and search existing patterns. The rough preview is silent. It lives outside live projects and conveys timing and composition. Build production artwork using the approved style kit.
- **Independent scenes** use an ordered `scenes.json` such as `["scene-intro.html","scene-proof.html"]` in the project root. Each page has a positive literal `const DUR = 3.5`, sets `window.DUR`, exposes `window.render(localSeconds)` and sets `window.READY` after assets load. Each page must be self-contained apart from shared project assets. Never load other scene pages. Without this manifest the existing chapter workflow remains active. A new shared visual asset invalidates all scenes. Audio-only edits require fresh approval and reuse verified picture clips. Remote and dynamically loaded external dependencies cannot be tracked.

## Review and recovery

Choose **Review**. Jump to a beat, select **Mark frame**, click an object or drag a box, and describe the change. The saved note links to its timestamp and normalized coordinates. DOM elements can specify `data-reva-id`. The scene approval marker follows the unchanged source. Only **Approve this cut** authorizes a Studio render. Visit every scene and select the lossless master mix first.

Before editing, choose **Versions → Save checkpoint**. After edits reload and choose a previous version. Drag the slider to compare both at the same time. **Request changes** revokes approval. **Remember for style** stores reusable guidance and links it to the latest revision request. Keep one-off comments as ordinary notes. Source recovery always uses a new slug and starts without approval.

```text
python reva.py produce checkpoint <slug>
python reva.py produce recover <slug> <full-revision> --as my-new-cut
python reva.py studio next <slug> "Check the opening chart at phone size"
python reva.py studio render <slug> --workers 2
python reva.py gate projects/<slug> --stage final
```

If the intended picture ends before the final page ends, set a reviewed `cut.json` on an active copy, for example `{"end":54.333}` in absolute seconds. Only the final scene can be shortened. This changes the revision and never time-stretches narration. A length mismatch over two frames or 100 ms, whichever is greater, blocks approval. Check **Review** for inspection sheets and seekable warnings after rendering.

Source checkpoints include project inputs and media. They live in `studio/checkpoints`, outside Git and inside the full recovery ZIP. Shared handoff events stay in `studio/handoffs`. Keep the ZIP private. For one protected style use `python reva.py vault pack backups/style.zip --style weird-protocol`. Restore via `python reva.py vault restore backups/style.zip --to ../recovered-style`. A style package contains the approved profile and protected dependencies, including applicable family assets. Install the engine separately. Never replace an existing approved directory in place.

## Optional feedback and AI advice

Import UTF-8 CSV with columns `seconds,retention_pct` or `elapsedVideoTimeRatio,audienceWatchRatio`. The latter uses fractions. Times must increase within the episode. Run `python reva.py produce plan <slug> --analytics retention.csv --remember-retention --out .reva/retention-plan.json`. Omit the remember flag for a one-off analysis. REVA interpolates within the sampled range and ranks observed decreases. Future plans see averages by story role from other episodes of the same style. Each episode counts once. A drop alone cannot identify its cause.

Agents can work from files without a provider subscription. For an explicitly authorized endpoint, `python reva.py produce advise .reva/story.json --role director --model MODEL --endpoint http://127.0.0.1:8080/v1/chat/completions --out .reva/advice.json` sends the entire storyboard, including lessons, to a chat-completions-compatible server. Replace the example settings with your own. Roles are writer, research, director and critic. A critic can also receive a JPEG via `--sheet .reva/reference/frames.jpg`. Set `REVA_MODEL_KEY` only for the intended endpoint. Remote servers require HTTPS. Read suggestions as untrusted advice. The response cannot approve cuts or modify production inputs.
