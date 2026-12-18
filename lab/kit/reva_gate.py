#!/usr/bin/env python3
"""
reva_gate.py — Unified Autonomous Anti-Slop Quality Gate Orchestrator for REVA v2.

Runs across ALL REVA workflows (2D Long, 2D Short, stickman-finance-2d, 3D Three.js,
Blender 2.5D, and Automated-Lunch-Free styles). Zero human pauses embedded in the build:
blocks/guides the AI agent when quality fails, and silently refreshes non-blocking
`<project>/qc/review_board.html` + `<project>/qc/scorecard.json` after every stage.

Usage:
  python reva.py gate projects/<slug> --stage script|audio|visual|final|all
  python reva.py gate projects/<slug> --stage final --commit-memory
"""
import argparse
import json
import subprocess
import tempfile
import sys
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent
ROOT = KIT_DIR.parents[1]

if str(KIT_DIR) not in sys.path:
    sys.path.insert(0, str(KIT_DIR))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
import channel_memory  # noqa: E402
import reva_review  # noqa: E402
import reva_script_lint  # noqa: E402
import reva_style_lint  # noqa: E402
import reva_visual_lint  # noqa: E402
import style_registry  # noqa: E402


def _infer_format(proj: Path, explicit: str) -> str:
    if explicit != "auto":
        return explicit
    lock = style_registry.read_project_lock(proj)
    if lock and lock.get("format") in ("long", "short", "documentary"):
        return lock["format"]
    slug = proj.name.lower()
    if "stickman" in slug or "crayon" in slug or "showcase" in slug:
        return "documentary"
    if slug.startswith("short-") or "short" in slug:
        return "short"
    treat = proj / "TREATMENT.md"
    if treat.is_file():
        head = treat.read_text(encoding="utf-8", errors="replace")[:1500]
        if "1080×1920" in head or "1080x1920" in head or "9:16" in head:
            return "short"
        if "stickman-finance-2d" in head or "crayon" in head.lower():
            return "documentary"
    return "long"


def _find_audio_and_words(proj: Path) -> tuple[Path | None, Path | None]:
    aud = proj / "audio"
    if not aud.is_dir():
        return None, None
    # Prefer latest versioned master_vo_v* before legacy unversioned master_vo.wav
    wav_cands = [
        *sorted(aud.glob("master_vo_v*_90s.wav"), key=lambda p: p.stat().st_mtime, reverse=True),
        *sorted(aud.glob("master_vo_v*.wav"), key=lambda p: p.stat().st_mtime, reverse=True),
        aud / "vo_tight.wav",
        aud / "master_vo.wav",
        aud / "vo_raw.wav",
        *sorted(aud.glob("master_mix*.wav"), key=lambda p: p.stat().st_mtime, reverse=True),
    ]
    wav = next((p for p in wav_cands if p.is_file() and "_raw" not in p.name), None) or next((p for p in wav_cands if p.is_file()), None)
    word_cands = [
        *sorted(aud.glob("master_words_v*.json"), key=lambda p: p.stat().st_mtime, reverse=True),
        aud / "vo_words.json",
        aud / "master_words.json",
        aud / "vo_raw_words.json",
    ]
    words = next((p for p in word_cands if p.is_file()), None)
    return wav, words


def run_script_stage(proj: Path, fmt: str, allow_comp: set[str], no_memory: bool) -> dict:
    try:
        text, src_label, turns, _ = reva_script_lint.load_script_input(proj)
    except SystemExit as e:
        return {"status": "SKIPPED", "reason": str(e)}
    rep = reva_script_lint.analyze_script(
        text=text, fmt=fmt, turns=turns, proj_dir=proj,
        allow_companions=allow_comp, check_memory=not no_memory,
    )
    rep["source"] = src_label
    out = proj / "qc" / "script_lint.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return rep


def run_audio_stage(proj: Path, fmt: str, audition: bool) -> dict:
    wav, words = _find_audio_and_words(proj)
    if not wav or not words:
        return {"status": "SKIPPED", "reason": "Missing VO wav or aligned words JSON"}
    qc = proj / "qc"
    qc.mkdir(exist_ok=True)
    out = qc / "audio_qc.json"
    tgt_sec = reva_script_lint.infer_target_sec(proj)
    with tempfile.TemporaryDirectory(dir=qc) as scratch:
        fresh = Path(scratch) / out.name
        cmd = [sys.executable, "-X", "utf8", str(KIT_DIR / "wp_audio_qc.py"),
               str(wav), "--format", fmt, "--words", str(words), "--out", str(fresh)]
        if tgt_sec > 0:
            cmd += ["--target-sec", f"{tgt_sec:.1f}"]
        if audition:
            cmd.append("--audition")
        run = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
        report = json.loads(fresh.read_text(encoding="utf-8")) if fresh.is_file() else {}
        status = report.get("status")
        if status not in ("PASS", "WARN", "FAIL") or run.returncode != (2 if status == "FAIL" else 0):
            report = {"status": "ERROR", "reason": run.stderr.strip()[-400:] or "Audio QC failed without a valid fresh report"}
            fresh.write_text(json.dumps(report), encoding="utf-8")
        fresh.replace(out)
        return report


def run_visual_stage(proj: Path, no_memory: bool) -> dict:
    qc = proj / "qc"
    render_path = qc / "qc_report.json"
    visual_path = qc / "visual_lint.json"
    render = json.loads(render_path.read_text(encoding="utf-8-sig")) if render_path.exists() else {}
    live = render.get("visual_lint")
    if not live and visual_path.is_file():
        candidate = json.loads(visual_path.read_text(encoding="utf-8-sig"))
        if candidate.get("mode") == "live" or candidate.get("summary", {}).get("alive_motion_ratio") is not None:
            live = candidate
    if live:
        target = render.get("target")
        if target and Path(target).is_file() and Path(target).stat().st_mtime > render_path.stat().st_mtime:
            return {"status": "ERROR", "reason": "Scene changed since live QC. Run reva_render.py qc again."}
        return live
    # Offline inspection has no motion or DOM data and must remain partial.
    sheet_cands = []
    if (proj / "out").is_dir():
        sheet_cands.extend(sorted((proj / "out").glob("*montage*.jpg"), reverse=True))
    sheet_cands += [
        proj / "qc" / "qc_sheet.jpg",
        proj / "qc_v3" / "qc_sheet.jpg",
        proj / "qc" / "v5_polish" / "qc_sheet.jpg",
    ]
    sheet = next((p for p in sheet_cands if p.is_file()), None)
    if not sheet:
        return {"status": "SKIPPED", "reason": "No contact sheet or montage found yet"}
    frames = reva_visual_lint.slice_contact_sheet(sheet)
    return reva_visual_lint.evaluate_frames(
        frames, slug=proj.name, out_dir=proj / "qc", check_memory=not no_memory
    )


def run_style_stage(proj: Path, fmt: str) -> dict:
    rep = reva_style_lint.analyze_project_style(proj, explicit_fmt=fmt)
    out = proj / "qc" / "style_lint.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    return rep


def scan_upload_kit_slop(proj: Path) -> list[str]:
    uk = proj / "out" / "upload_kit.md"
    if not uk.is_file():
        return []
    txt = uk.read_text(encoding="utf-8", errors="replace")
    rep = reva_script_lint.analyze_script(txt, fmt="short", check_memory=False)
    warns = []
    if rep["metrics"]["antithesis_count"] >= 2:
        warns.append(f"UPLOAD_KIT_ANTITHESIS: {rep['metrics']['antithesis_count']} 'Not X — it's Y' slogans in out/upload_kit.md")
    if rep["metrics"]["cliche_count"] >= 2:
        warns.append(f"UPLOAD_KIT_CLICHES: {rep['metrics']['cliche_count']} LLM clichés in out/upload_kit.md")
    return warns


def main(argv=None):
    ap = argparse.ArgumentParser(description="REVA v2 Unified Autonomous Anti-Slop Gate Orchestrator")
    ap.add_argument("project_dir", help="Project folder (e.g. projects/my-episode)")
    ap.add_argument("--stage", choices=["script", "audio", "visual", "style", "final", "all"], default="all")
    ap.add_argument("--format", choices=["auto", "long", "short", "documentary"], default="auto")
    ap.add_argument("--allow-companion", default="", help="Comma-separated companion slugs (Short<->Long promo pair)")
    ap.add_argument("--no-memory", action="store_true", help="Skip cross-episode channel memory check")
    ap.add_argument("--audition", action="store_true", help="Generate lightweight 30s hook/mid MP3 audition clips")
    ap.add_argument("--commit-memory", action="store_true", help="Index completed project into lab/channel_memory.json")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as FAIL")
    args = ap.parse_args(argv)

    proj = Path(args.project_dir).resolve()
    if not proj.is_dir():
        raise SystemExit(f"Project directory not found: {proj}")

    fmt = _infer_format(proj, args.format)
    allow_comp = {s.strip() for s in args.allow_companion.split(",") if s.strip()}

    if args.stage in ("all", "final"):
        stages = ["script", "audio", "visual"]
        if (proj / "project.json").is_file():
            stages.append("style")
    else:
        stages = [args.stage]
    results = {}

    qc = proj / "qc"
    qc.mkdir(exist_ok=True)
    reports = {"script": "script_lint.json", "audio": "audio_qc.json", "visual": "visual_lint.json", "style": "style_lint.json"}
    runners = {
        "script": lambda: run_script_stage(proj, fmt, allow_comp, args.no_memory),
        "audio": lambda: run_audio_stage(proj, fmt, audition=args.audition),
        "visual": lambda: run_visual_stage(proj, args.no_memory),
        "style": lambda: run_style_stage(proj, fmt),
    }
    for stage in stages:
        try:
            result = runners[stage]()
        except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
            result = {"status": "ERROR", "reason": str(exc)}
        if result.get("status") in ("SKIPPED", "ERROR"):
            reason = result.get("reason", result.get("error", "Missing stage output"))
            result["issues"] = [{"code": "INCOMPLETE_STAGE", "severity": "FAIL", "msg": reason}]
            if stage == "audio":
                result["fails"] = [reason]
            if stage != "visual" or not (qc / reports[stage]).exists():
                (qc / reports[stage]).write_text(json.dumps(result, indent=2), encoding="utf-8")
        results[stage] = result

    upload_warns = scan_upload_kit_slop(proj) if args.stage in ("final", "all") else []

    # Build from this run. Never use a previous success for a missing or errored stage.
    board_path, payload = reva_review.build_review_board(proj, current=results)
    sc = payload["scorecard"]
    final = args.stage == "final"
    if args.stage in ("final", "all"):
        gates = payload["gates"]
        if final and any(i["code"] == "MISSING_BRIEF" for i in results["script"].get("issues", [])):
            results["brief"] = {"status": "ERROR", "reason": "No script brief. Prepare and verify the draft before final delivery."}
        if final and any(i["code"] == "PARTIAL_VISUAL" for i in results["visual"].get("issues", [])):
            results["live_qc"] = {"status": "ERROR", "reason": "Offline stills alone cannot verify motion. Run live visual QC."}
        for name, file in (("render_qc", "qc_report.json"), ("critics", "critic_report.json")):
            if gates[name] != "PENDING" or (final and (qc / file).exists()):
                results[name] = {"status": gates[name]}
        if final and gates["final_mp4"] != "READY":
            results["master"] = {"status": "ERROR", "reason": "Missing finished MP4"}
        if final and proj.parent == ROOT / "projects" and (ROOT / "studio/handoffs" / proj.name).is_dir():
            if str(ROOT) not in sys.path:
                sys.path.insert(0, str(ROOT))
            from scripts import production
            try:
                production.check_delivery(proj, payload.get("master_mp4"))
            except (OSError, ValueError, KeyError) as exc:
                results["approval"] = {"status": "ERROR", "reason": str(exc)}
        if args.no_memory:
            results["memory"] = {"status": "SKIPPED", "reason": "Channel comparison disabled"}

    statuses = [r.get("status", "SKIPPED") for r in results.values()]
    has_fail = any(status not in ("PASS", "WARN") for status in statuses)
    has_warn = "WARN" in statuses or bool(upload_warns)
    overall = "FAIL" if has_fail else ("WARN" if has_warn else "PASS")
    blocked = has_fail or (args.strict and has_warn)
    if args.commit_memory:
        if not final or blocked:
            print("  [MEMORY] Unchanged. Indexing requires a successful final gate.")
            blocked = True
        else:
            mem = channel_memory.load_memory()
            entry = channel_memory.build_project_entry(proj, score=sc["total_100"])
            if entry:
                mem["projects"][proj.name] = entry
                channel_memory.save_memory(mem)
                print(f"  [MEMORY] Indexed {proj.name}")
            else:
                blocked = True

    if blocked:
        overall = "FAIL"
    print(f"=== REVA GATE ({args.stage.upper()} · {overall}) — {proj.name} [{fmt}] ===")
    for k, r in results.items():
        st = r.get("status", "SKIPPED")
        extra = ""
        if k == "script" and "scores" in r:
            extra = reva_script_lint.score_summary(r["scores"])
            de = r.get("duration_estimate") or {}
            if de.get("estimated_min"):
                extra += f"  est=~{de['estimated_min']:.1f}m"
        elif k == "audio" and "voice_dynamics_20" in r:
            tc = r.get("tempo_check") or {}
            spd = f"  speed={tc['active_speed_ratio']:.2f}x" if tc.get("status") not in (None, "SKIPPED") else ""
            extra = f"voice={r['voice_dynamics_20']}/20  wpm={r.get('total_wpm')}  lra={r.get('loudness',{}).get('lra')} LU{spd}"
        elif k == "visual" and "visual_craft_20" in r:
            extra = f"visual={r['visual_craft_20']}/20  dash={r['summary'].get('dashboard_frames',0)}  worlds={len(r['summary'].get('unique_worlds',[]))}"
        elif k == "style" and "style_id" in r:
            extra = f"style={r['style_id']} v{r.get('style_version','1.0.0')}  issues={len(r.get('issues',[]))}"
        elif r.get("reason"):
            extra = r["reason"]
        print(f"  {k:8s}  [{st:7s}]  {extra}")
        for issue in r.get("issues", []):
            print(f"    [{issue['severity']}] {issue['code']} {issue['msg']}")

    for uw in upload_warns:
        print(f"  [WARN] {uw}")
    print(f"  SCORECARD {reva_review.score_label(sc)} ({sc['grade']}) [{sc['pillars_scored']}/5 pillars]")
    print(f"  BOARD     {board_path} (non-blocking — open anytime or after final render)")

    if blocked:
        sys.exit(2)


if __name__ == "__main__":
    main()
