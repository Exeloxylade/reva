# Flow2API Code-Only Test Bench Harness

Generates **Nano Banana 2.1 / Gemini Image** frames and **Omni 1.2 Flash (3–15s) / Veo 3.1** video clips directly in code inside REVA Engineering Lab — **zero UI, automatic headless Chromium connection**, reusing `Automated Lunch Free`'s pre-configured local `flow2api` service (`flowSetup.connectCli` + `--headless` + `wakeFlow` auto-retry + `shutdown` cleanup) or direct `FLOW2API_URL` / `FLOW2API_KEY` HTTP/SSE.

## Quick Commands

- Check readiness (zero UI): `python lab/kit/reva_flow.py status`
- Connect headlessly & check Flow accounts (no manual browser needed): `python lab/kit/reva_flow.py accounts`
- List models (fast HTTP-only startup without launching Chrome): `python lab/kit/reva_flow.py models --kind video`
- Generate an image plate directly (auto-starts `flow2api` + connects headless Flow):
  `python lab/kit/reva_flow.py generate --kind image --aspect 9:16 --prompt "..." --out frame.png`
- Generate an Omni 1.2 Flash clip from a reference frame:
  `python lab/kit/reva_flow.py generate --kind video --aspect 9:16 --seconds 6 --ref frame.png --prompt "..." --out clip.mp4`
- Run inside a REVA bake-off bench (edits `bench_prompt.json` then compares against `threejs-webgl` / `hyperframes-2d`):
  `python reva_code.py bench <study> <technique> --tool flow2api`
  `python render_bench.py`
