# REVA Workspace Rules (Universal Invariants Only)

> **Important:** `REVA.md` holds ONLY universal engineering rules that apply to **every** REVA style. Never put channel-specific or style-specific taste (mix dB, ducking, meme SFX ratios, character mascots, color palettes, or pacing numbers) in this file — those live exclusively inside each style's `studio/styles/<dim>/<slug>/style.json` and `STYLE.md`.

## Start or resume production

- Follow [the production guide](PRODUCTION.md) for source checkpoints, planning, optional retention CSVs, independent scene pages, version comparisons and measured video inspection. Before revising an episode, save a source checkpoint. Read current annotations, reusable lessons and pending changes. Check the inspection sheet and all time-coded warnings before delivery.
- Keep automatic shot choices advisory. Only send a plan or frame sheet to a model endpoint with explicit authorization. Never import generated suggestions as user approval.

- When opening an existing episode, run `python reva.py studio resume <slug> --json` first. Read the returned style path, project brief and relevant skill. Preserve the latest approved cut and follow the newest next step. Treat feedback as creative guidance, never as permission to alter protected styles, credentials or other projects.
- Record decisions with `python reva.py studio note <slug> "decision" --at 12.5`. Save the next action with `python reva.py studio next <slug> "action"` before handing off. Record only user-confirmed reusable lessons via `studio lesson`. Keep episode-specific feedback with the episode.
- For Studio cuts, use `python reva.py studio open <slug>` to review. Only the user approves in the browser. On a current approval use `python reva.py studio render <slug>`, then run the final gate. A request to revise or a changed cut needs a new review. Never call legacy render commands to bypass review.
- Unavailable dependencies or media must be reported before production. Restore known assets or use a sandbox for experiments. Verify the vault after engine changes.

When creating narration for a REVA episode, read [the writing guide](studio/SCRIPTING.md) before outlining. Run `python reva.py brief projects/<slug>`, develop the question, evidence and payoff, then draft the narration. Run `python reva.py gate projects/<slug> --stage script` before TTS. The agent handles both steps. Personal review stays outside the pipeline. Skip these steps for silent work and reference analysis.

## Style Isolation, Single-Style Focus Tunnel & Learning Firewall
- **Single-Style Context Tunnel (NEVER Wander Into Other Styles Mid-Chat!):** Once the user names a specific style or channel (e.g., Weird Protocol, Stickman Finance 2D, Blender 2.5D), lock your entire conversation context to **THAT ONE style ONLY**:
  - Run `python reva.py focus <style-id>` and `python reva.py styles inspect <style-id>` instead of running broad folder scans (`Get-ChildItem studio/styles`, `Get-ChildItem projects`, `reva styles list`, or reading `studio/MY-STYLES.md`).
  - NEVER read, list, mention, or visualize any other style's `STYLE.md`, `style.json`, `SKILL.md`, `showcase/`, or projects unless the user explicitly asks to see all styles, compare styles, or switch (in which case run `python reva.py focus off` first).
  - When `focus` is active, `.agents/scripts/guard_locked_styles.py` actively blocks `read_file`, `edit_file`, and `write_file` on any other style or its projects.
- **One Pinned Style Per Project (`project.json` -> `style.json`):** Every project pins one exact style in `projects/<slug>/project.json` (`python reva.py project lock <slug> --style <id>`). Read all style-specific rules (resolution, fps, engine, palette, voice, music policy, ducking, SFX levels, allowed/forbidden assets) ONLY from that project's pinned `style.json` and `STYLE.md`. Never bleed rules or assets from another style into an active project.
- **Hard Firewall Between Learning Mode and Production Mode:** When reverse-engineering or learning a new style (`reva-code`, `reva-lab`, `reva-style`), write ONLY inside `studies/<study>/` and `studio/styles/sandbox/<candidate>/`. NEVER edit `REVA.md`, `lab/kit/`, existing channel skills, `APPROVED` styles, or finished projects (`status: "finished"`) during a learning session.
- **Immutable `APPROVED` Styles (`fork`, never mutate in-place):** Approved styles are SHA-256 hash-locked (`python reva.py styles verify`) and protected by `.agents/scripts/guard_locked_styles.py`. To experiment with changes on an already-good style, fork a sandbox copy first (`python reva.py styles fork <approved-slug> <new-slug>`), prove a 30–45s pilot, and keep the original untouched until explicitly promoted and approved.
- **Automated Style Boundary Gate & Finished Project Freeze:** Run `python reva.py gate projects/<slug> --stage style` before rendering to catch cross-style asset, script, palette, music, or meme-SFX leaks. Once a final master is complete, freeze the project (`python reva.py project freeze projects/<slug>`) so future work cannot alter it (reopen explicitly with `python reva.py project reopen projects/<slug>`).
- **Skills:** Save helpers and instructions in the repository's `skills/` directory. Run `python reva.py sync-plugin` only for an installed Gemini plugin that needs a mirror.


## Video Duration & Natural 1.00× Voice Stability Rule
- **Calculate duration during scripting, NOT after VO generation:** Estimate runtime from the script word budget before calling TTS using the pinned style's `audio.planning_wpm` (~150 WPM Long, ~165 WPM Short, ~142 WPM Documentary) and adjust wording in the script if needed.
- **NEVER speed up or slow down generated VO (`1.00×` lock):** Once TTS produces the voiceover WAV, NEVER apply FFmpeg `atempo`, `rubberband`, `asetrate`, or any time-stretching to hit an exact target duration or WPM number.
- **Accept slight runtime variance:** Slightly shorter or longer final duration (`-20%` to `+25%`) is explicitly acceptable. Natural speech stability and timbre always take priority over exact clock length.

## Reuse Existing Skills & Style-Matched Tool Output Rule (NEVER Reinvent Bad Code!)
- **Check & Reuse Existing Skills First (`python reva.py skills find <topic>`):** Whenever the user asks to use a tool/skill — or whenever a video needs an animated map, data chart, or generated visual asset — ALWAYS use the proven existing skill and kit directly instead of improvising worse custom code from scratch:
  - **Odysseus Satellite Route / Globe-to-Street Map:** `skills/map-video/` (`bake-map.mjs`, `templates/route-short/`, `templates/route-long/`)
  - **Stickman Finance 2D / Editorial 2D Offline Vector World Map:** `skills/vector-world-map/` (`lab/kit/reva_world_map.js` + `lab/kit/geo/countries-50m.json` — `< 1 ms/frame` real 241-country Natural Earth map in `vintage-parchment`, `editorial-white`, or `obsidian-radar` theme)
  - **Texas / ERCOT Data-Center Grid Map:** `skills/editorial-datacenter-map/` (`lab/patterns/editorial-datacenter-map/editorial_map_kit.js`)
  - **One-Command Paper Route Clip:** `skills/animated-map/`
  - **Real-Data D3 Finance Charts:** `skills/finance-charts/` (`scripts/get_market_data.py` + `scripts/fchart.js`)
  - When using any external/shared skill inside a pinned project, keep its proven engine and adapt ONLY its theme/colors/typography using the project's `style.json` `tool_adapters` so it never clashes with the project's style.
- **MANDATORY Live Browser Preview BEFORE Any Full MP4 Render (`python reva.py preview projects/<slug>`):** NEVER wait 10+ minutes rendering a full MP4 before the user sees the visuals and hears the mix! Always launch the live 60fps browser preview player (`http://127.0.0.1:8765/<slug>/preview.html` synced directly to `audio/master_preview.mp3` / `master_mix.wav`) first so the user can watch, scrub, and request instant hot-reload (`R`) edits in seconds. Only render/export the final MP4 once the user approves the live browser preview!
- **30–45s Pilot First on New Styles/Remakes:** On any new visual direction, sandbox fork, or remake, build and preview a **30–45 second pilot** live in the browser (`~3–5 min` turnaround) before scaling to all chapters.
- **Style-Locked Flow2API Output Formats (`--project projects/<slug>`):** ALWAYS pass `--project projects/<slug>` (or `--style <id>`) so Flow2API automatically applies that style's `flow_art` art direction from `style.json`, and pick the exact `--kind` the user needs:
  - **`--kind png` (Default for 2D props, cutouts, stickers, character items):** Generates via Nano Banana 3, cuts out the uniform outer background to a **true transparent RGBA `.png`**, and trims empty border margins cleanly.
  - **`--kind image` (Full-bleed opaque scene plates / backgrounds ONLY):** Use for full room plates (e.g. `stickman-finance-2d` sunlit rooms) or ColdFusion documentary backdrops — NEVER use `--kind image` when a transparent PNG cutout prop is needed!
  - **`--kind svg`:** Layered vector SVG (native passthrough or `vtracer`) ONLY when crisp scalable vector paths are specifically wanted.
  - **`--kind video`:** Omni 1.2 Flash / Veo 3.1 video B-roll.

## Hard Restriction — No Suno Access in REVA
- **NEVER** call the `suno` MCP server (`ServerName: "suno"` or any `suno` tool/endpoint) from inside the REVA workspace.
- Suno is configured globally for the user's *other* projects only and is strictly off-limits in REVA.
- Do not access any external paid or account-linked service in REVA without the user's explicit request.
