#!/usr/bin/env python3
"""render_bench.py - REVA Engineering Lab Test-Bench Runner for `flow2api` (code-only).

Reads sibling `bench.json` + `bench_prompt.json` (or CLI `--prompt` / `--kind`), invokes
`reva_flow.py` without opening UI windows, writes `out_0.png`.. (for image) or `out.mp4`
(for video), and prints the matching `reva-code compare` commands.
"""
import argparse
import importlib.util
import json
import os
import sys


def _load_reva_flow(here):
    cur = here
    cands = [os.path.join(here, "reva_flow.py")]
    for _ in range(6):
        cands.append(os.path.join(cur, "lab", "kit", "reva_flow.py"))
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    env_lab = os.environ.get("REVA_LAB_DIR")
    if env_lab:
        cands.append(os.path.join(env_lab, "kit", "reva_flow.py"))
    for c in cands:
        if c and os.path.isfile(c):
            spec = importlib.util.spec_from_file_location("reva_flow", c)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise SystemExit("reva_flow.py not found in bench dir or lab/kit/")


def _default_prompt_from_bench(cfg):
    specs = cfg.get("anatomy_specs") or []
    parts = []
    rc = cfg.get("research_context") or {}
    if rc.get("what_is_it"):
        parts.append(str(rc["what_is_it"]))
    for sp in specs[:3]:
        if isinstance(sp, dict):
            bit = sp.get("anatomy") or sp.get("check") or ""
            if bit:
                parts.append(str(bit))
    desc = "; ".join(parts) or cfg.get("technique") or "clean educational visual explainer plate"
    return f"Clean studio explanatory visual frame illustrating: {desc}. Zero watermarks or random gibberish text."


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--at", default="0", help="timestamps count / target markers for REVA run-bench compatibility")
    ap.add_argument("--prompt", default="", help="override prompt text (single-shot mode)")
    ap.add_argument("--kind", default="", choices=("", "image", "video"))
    ap.add_argument("--model", default="")
    ap.add_argument("--seconds", type=float, default=0.0)
    ap.add_argument("--size", default="")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--visible", action="store_true")
    a = ap.parse_args(argv)

    here = os.path.dirname(os.path.abspath(__file__))
    cfg_path = os.path.join(here, "bench.json")
    cfg = json.load(open(cfg_path, encoding="utf-8-sig")) if os.path.isfile(cfg_path) else {}

    spec_path = os.path.join(here, "bench_prompt.json")
    spec = json.load(open(spec_path, encoding="utf-8-sig")) if os.path.isfile(spec_path) else {}

    reva_flow = _load_reva_flow(here)
    aspect = spec.get("aspect") or cfg.get("aspect_ratio") or "16:9"
    kind = a.kind or spec.get("kind") or "image"
    size = a.size or spec.get("size") or ""
    seconds = a.seconds or float(spec.get("seconds") or cfg.get("duration_sec") or 6.0)
    app_dir = cfg.get("app_dir") or None

    shots = spec.get("shots")
    if a.prompt:
        jobs = [{"kind": kind, "prompt": a.prompt, "refs": spec.get("refs") or [], "out": "out.mp4" if kind == "video" else "out_0.png"}]
    elif isinstance(shots, list) and shots:
        jobs = shots
    else:
        times = [x.strip() for x in str(a.at).split(",") if x.strip()]
        prompt_base = spec.get("prompt") or _default_prompt_from_bench(cfg)
        if kind == "video":
            jobs = [{"kind": "video", "prompt": prompt_base, "refs": spec.get("refs") or [], "out": "out.mp4"}]
        else:
            jobs = [
                {
                    "kind": "image",
                    "prompt": prompt_base,
                    "refs": spec.get("refs") or [],
                    "out": f"out_{i}.png",
                }
                for i in range(max(1, len(times)))
            ]

    batch_jobs = []
    for idx, j in enumerate(jobs):
        j_kind = j.get("kind") or kind
        j_out = os.path.join(here, j.get("out") or ("out.mp4" if j_kind == "video" else f"out_{idx}.png"))
        j_refs = [os.path.join(here, r) for r in (j.get("refs", spec.get("refs")) or [])]
        saved_model = j.get("model") or spec.get("model") or ""
        j_model = a.model or saved_model or ""
        j_size = j.get("size") or size
        if j_kind in ("image", "png", "svg") and not a.model:
            j_model = ""
            j_size = j_size or reva_flow.image_selection(saved_model)[1]
        batch_jobs.append({
            "id": j.get("id") or f"shot_{idx + 1}",
            "kind": j_kind,
            "prompt": j["prompt"],
            "out": j_out,
            "model": j_model,
            "aspect": j.get("aspect") or aspect,
            "seconds": float(j.get("seconds") or seconds),
            "size": j_size,
            "refs": j_refs,
        })

    if len(batch_jobs) > 1 and hasattr(reva_flow, "generate_batch"):
        bres = reva_flow.generate_batch(
            batch_jobs,
            base_dir=here,
            out_dir=here,
            verify=a.verify,
            visible=a.visible,
            continue_on_error=False,
            app_dir=app_dir,
        )
        out_files = []
        for r in bres.get("results") or []:
            if not r.get("ok"):
                raise SystemExit(r.get("error") or f"batch shot {r.get('id')} failed")
            print(f"generated {r.get('kind')} [{r.get('model')}] -> {r.get('out_file')} ({r.get('bytes', 0)} bytes)")
            out_files.append(r["out_file"])
    else:
        out_files = []
        for bj in batch_jobs:
            res = reva_flow.generate(
                bj["prompt"],
                bj["out"],
                kind=bj["kind"],
                model=bj["model"] or None,
                aspect=bj["aspect"],
                seconds=bj["seconds"],
                size=bj["size"],
                refs=bj["refs"],
                verify=a.verify,
                visible=a.visible,
                app_dir=app_dir,
            )
            print(f"generated {res.get('kind')} [{res.get('model')}] -> {res.get('out_file')} ({res.get('bytes', 0)} bytes)")
            out_files.append(res["out_file"])

    study = cfg.get("study") or "<study>"
    tech = cfg.get("technique") or "<technique>"
    eng = cfg.get("engine_id") or "flow2api"
    joined = ",".join(out_files)
    print("\nnext compare:")
    if len(out_files) == 1 and out_files[0].endswith(".mp4"):
        print(f"  python reva_code.py compare {study} {tech} --tool {eng} --mine \"{joined}\" --mine-at 1,3 --ref-at ...")
    else:
        print(f"  python reva_code.py compare {study} {tech} --tool {eng} --mine \"{joined}\" --ref-at ...")
        print(f"  python reva_code.py compare {study} {tech} --tool {eng} --mine \"{joined}\" --ref-at ... --crop 0.15,0.22,0.70,0.52")


if __name__ == "__main__":
    main()
