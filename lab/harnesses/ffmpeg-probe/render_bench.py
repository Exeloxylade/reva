#!/usr/bin/env python3
"""render_bench.py - REVA Compositor Test-Bench Runner (`ffmpeg-compositor` + `reva_compose`).

Supports both:
  1. Mixed-media `timeline.json` (real footage + images + documents + HTML clips)
  2. Automatic starter synthesis from `bench.json` (or `render.py` fallback) for `--at` / `--mp4`
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys


def _load_reva_compose(here):
    cur = here
    cands = [os.path.join(here, "reva_compose.py")]
    for _ in range(6):
        cands.append(os.path.join(cur, "lab", "kit", "reva_compose.py"))
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    env_lab = os.environ.get("REVA_LAB_DIR")
    if env_lab:
        cands.append(os.path.join(env_lab, "kit", "reva_compose.py"))
    for c in cands:
        if c and os.path.isfile(c):
            spec = importlib.util.spec_from_file_location("reva_compose", c)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--at", default="0,1,2", help="comma-separated t timestamps for frame extraction (default: 0,1,2)")
    ap.add_argument("--timeline", default="timeline.json", help="mixed-media EDL JSON inside bench dir")
    ap.add_argument("--mp4", action="store_true", help="render out.mp4 only without extracting out_0.png..")
    a = ap.parse_args(argv)

    here = os.path.dirname(os.path.abspath(__file__))
    cfg_path = os.path.join(here, "bench.json")
    cfg = json.load(open(cfg_path, encoding="utf-8-sig")) if os.path.isfile(cfg_path) else {}
    tl_path = os.path.join(here, a.timeline)
    out_mp4 = os.path.join(here, "out.mp4")
    times = [] if a.mp4 else [x.strip() for x in str(a.at).split(",") if x.strip()]

    rc = _load_reva_compose(here)
    if rc is not None and os.path.isfile(tl_path):
        with open(tl_path, encoding="utf-8-sig") as fp:
            spec = json.load(fp)
        res = rc.compose(spec, out_mp4, base_dir=here, stills=times)
        print(f"composed {res['shots']} shot(s) ({res['duration_sec']}s) -> {out_mp4}")
        return

    if rc is not None and cfg:
        w = int(cfg.get("width") or 1080)
        h = int(cfg.get("height") or 1920)
        fps = int(round(float(cfg.get("fps") or 30)))
        dur = max(1.0, min(10.0, float(cfg.get("duration_sec") or 3.0)))
        pal = cfg.get("palette") or {}
        main_cols = pal.get("main") or []
        accents = pal.get("accents") or []
        paper = main_cols[0]["hex"] if main_cols else "#f3f1ec"
        accent = accents[0]["hex"] if accents else "#c8323e"
        rc_sum = cfg.get("research_context") or {}
        excerpt = (rc_sum.get("what_is_it") if isinstance(rc_sum, dict) else "") or cfg.get("transcript_excerpt") or f"Compositor bench for {cfg.get('technique') or 'study'}"
        spec = {
            "width": w,
            "height": h,
            "fps": fps,
            "paper": paper,
            "accent": accent,
            "shots": [
                {
                    "type": "document",
                    "kicker": str(cfg.get("study") or "REVA COMPOSITOR"),
                    "title": str(cfg.get("technique") or "Mixed-Media Timeline"),
                    "excerpt": str(excerpt)[:260],
                    "source": str((cfg.get("engine_id") or "ffmpeg-compositor")),
                    "dur": dur,
                    "zoom_from": 1.0,
                    "zoom_to": 1.05,
                }
            ],
        }
        res = rc.compose(spec, out_mp4, base_dir=here, stills=times)
        print(f"composed starter plate ({res['duration_sec']}s) -> {out_mp4}")
        return

    legacy = os.path.join(here, "render.py")
    if os.path.isfile(legacy):
        r = subprocess.run([sys.executable, legacy, out_mp4], cwd=here)
        if r.returncode != 0:
            raise SystemExit(r.returncode)
        return
    raise SystemExit("neither reva_compose.py nor render.py found in compositor bench")


if __name__ == "__main__":
    main()
