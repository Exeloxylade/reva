# Flow2API Code-Only Test Bench Harness

REVA Engineering Lab uses Flow2API for Nano Banana 3 images and Omni Flash or Veo clips. The default backend reuses Automated Lunch Free's managed service and saved accounts in background Chromium. Pass `--visible` to `accounts` or `generate` to open a browser window for that run. To use a standalone Flow2API server, set `FLOW2API_URL` and, when required, `FLOW2API_KEY` in the environment. See the [Nano Banana 3 workflow](../../../skills/reva-lab/references/flow-images.md) for references, edits, and asset review.

## Quick Commands

- Check service and account readiness with `python reva.py flow status` and `python reva.py flow accounts`.
- List image options with `python reva.py flow models --kind image`.
- Generate a vertical image with `python reva.py flow generate --kind image --aspect 9:16 --prompt "..." --out frame.jpg`.
- Animate a reference frame with `python reva.py flow generate --kind video --aspect 9:16 --seconds 6 --ref frame.jpg --prompt "..." --out clip.mp4`.
- Run inside a REVA bake-off bench (edits `bench_prompt.json` then compares against `threejs-webgl` / `hyperframes-2d`):
  `python reva_code.py bench <study> <technique> --tool flow2api`
  `python render_bench.py`
