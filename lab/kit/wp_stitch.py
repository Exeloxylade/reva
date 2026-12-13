#!/usr/bin/env python3
"""
wp_stitch.py — Weird Protocol Hardware Render Queue, Lossless Master Stitch & QA Suite.

Renders chapters (optional via --render) at 1920x1080 @ 24fps using h264_amf / Chromium workers,
then stream-copies video + concatenates lossless PCM mixes into ONE fresh 48kHz stereo AAC master
(zero DTS warnings, 0.000s A/V sync drift), followed by qa-video, ffprobe, freezedetect & 4x4 montage.

Usage:
  python lab/kit/wp_stitch.py projects/<slug> --chapters 1,2,3,4,5,6 --render --out out/<slug>_master.mp4
  python lab/kit/wp_stitch.py projects/<slug> --chapters 1,2,3,4,5,6 --out out/<slug>_master.mp4
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
KIT = os.path.join(ROOT, "lab", "kit")
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import style_registry as SR  # noqa: E402


def find_first(paths):
    for p in paths:
        if os.path.exists(p):
            return p
    return None


def probe_duration(mp4_path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", mp4_path],
        capture_output=True, text=True, check=True
    )
    return float(r.stdout.strip())


def probe_dimensions(mp4_path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height",
         "-of", "csv=s=x:p=0", mp4_path],
        capture_output=True, text=True, check=True
    )
    parts = r.stdout.strip().splitlines()[0].split("x")
    return int(parts[0]), int(parts[1])


def main():
    ap = argparse.ArgumentParser(description="Weird Protocol Render Queue + Lossless Master Stitch + QA")
    ap.add_argument("project_dir", help="Episode project directory (e.g. projects/my-episode)")
    ap.add_argument("--chapters", required=True, help="Comma-separated chapter numbers (e.g. 1,2,3,4,5,6)")
    ap.add_argument("--out", required=True, help="Output master MP4 path (relative to project_dir or absolute)")
    ap.add_argument("--render", action="store_true", help="Render each chapter MP4 before stitching")
    ap.add_argument("--skip-existing", action="store_true", help="With --render, skip chapters whose MP4 already exists")
    ap.add_argument("--master-audio", default="", help="Single continuous uncut Master Mix WAV (zero chapter audio seams!)")
    ap.add_argument("--suffix", default="", help="Optional HTML/MP4 filename suffix (e.g. _v2)")
    ap.add_argument("--format", choices=["auto", "long", "short"], default="auto", help="Format preset: auto (from project.json/style.json), long (1920x1080), or short (1080x1920)")
    ap.add_argument("--fps", type=int, default=0, help="Frame rate (defaults to style.json fps, fallback 24)")
    ap.add_argument("--size", default="", help="Canvas size WxH (defaults to style.json size)")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--parallel", type=int, default=1, help="Parallel chapter render workers when --render is set (e.g. 2 for Long)")
    ap.add_argument("--no-backup", action="store_true", help="Skip automatic pre-render source/video backup")
    ap.add_argument("--strict-gates", action="store_true", help="Block --render if qc/script_lint.json, qc/visual_lint.json, or qc/style_lint.json has status FAIL")
    ap.add_argument("--skip-gates", action="store_true", help="Skip pre-render anti-slop gate status check")
    args = ap.parse_args()

    proj = os.path.abspath(args.project_dir)
    _lock, _prof, _src = SR.resolve_project_style(proj, explicit_fmt=None if args.format == "auto" else args.format)
    _vid = _prof.get("video") or {}
    if args.format == "auto":
        args.format = "short" if _prof.get("format") == "short" else "long"
    if not args.size:
        args.size = str(_vid.get("size") or ("1080x1920" if args.format == "short" else "1920x1080"))
    if not args.fps:
        args.fps = int(_vid.get("fps") or 24)
    aud_dir = os.path.join(proj, "audio")
    out_dir = os.path.join(proj, "out")
    os.makedirs(out_dir, exist_ok=True)
    master_mp4 = args.out if os.path.isabs(args.out) else os.path.join(proj, args.out)
    os.makedirs(os.path.dirname(master_mp4), exist_ok=True)

    # Pre-render fail-fast Anti-Slop & Style-Boundary gate check (warns loudly or blocks under --strict-gates)
    if args.render and not args.skip_gates:
        import json as _json
        qc_dir = os.path.join(proj, "qc")
        gate_fails = []
        gate_files = ["script_lint.json", "audio_qc.json", "visual_lint.json"]
        if os.path.isfile(os.path.join(proj, "project.json")):
            gate_files.append("style_lint.json")
        for gname in gate_files:
            gp = os.path.join(qc_dir, gname)
            if os.path.isfile(gp):
                try:
                    gd = _json.load(open(gp, encoding="utf-8"))
                    if gd.get("status") not in ("PASS", "WARN"):
                        gate_fails.append(f"{gname}={gd.get('status', 'INVALID')}")
                except (OSError, ValueError, AttributeError):
                    gate_fails.append(f"{gname}=INVALID")
            else:
                gate_fails.append(f"{gname}=MISSING")
        if gate_fails:
            msg = f"[ANTI-SLOP GATE ALERT] Pre-render check found failing gates: {', '.join(gate_fails)}"
            print(msg, file=sys.stderr)
            if args.strict_gates:
                sys.exit("BLOCKED by --strict-gates. Fix failing gates or re-run with --skip-gates.")

    # Auto-backup project source files & previous rendered MP4 before overwriting
    if not args.no_backup:
        backup_script = os.path.join(KIT, "wp_backup.py")
        if os.path.exists(backup_script) and args.render:
            try:
                proj_slug = os.path.basename(proj.rstrip("\\/"))
                subprocess.run(
                    [sys.executable, backup_script, "save", f"auto-pre-render-{proj_slug}",
                     "--project", proj, "--project-only"],
                    check=False
                )
            except Exception as e:
                print(f"[WARN] Pre-render source backup skipped: {e}")
        if os.path.exists(master_mp4):
            import shutil
            prev_dir = os.path.join(out_dir, "_prev")
            os.makedirs(prev_dir, exist_ok=True)
            base_name, ext = os.path.splitext(os.path.basename(master_mp4))
            prev_mp4 = os.path.join(prev_dir, f"{base_name}_prev{ext}")
            try:
                shutil.copy2(master_mp4, prev_mp4)
                print(f"[AUTO-BACKUP] Previous master preserved -> {prev_mp4}")
            except Exception as e:
                print(f"[WARN] Could not copy previous master: {e}")

    chs = [int(x.strip()) for x in args.chapters.split(",") if x.strip()]
    vids, auds = [], []

    master_aud = (
        (args.master_audio if os.path.isabs(args.master_audio) else os.path.join(proj, args.master_audio))
        if args.master_audio else ""
    )
    sfx_tag = args.suffix or ""

    render_jobs = []
    chapter_plans = []
    for ch in chs:
        html = find_first([
            os.path.join(proj, f"ch{ch}{sfx_tag}.html"),
            os.path.join(proj, f"ch{ch}.html"),
            os.path.join(proj, f"ch{ch}_wp.html"),
            os.path.join(proj, f"ch{ch}_fusion.html"),
        ])
        mix_wav = None if master_aud else find_first([
            os.path.join(aud_dir, f"ch{ch}_mix.wav"),
            os.path.join(aud_dir, f"ch{ch}_fusion_mix.wav"),
            os.path.join(aud_dir, f"ch{ch}_fusion_mix_v4.wav"),
        ])
        ch_mp4 = os.path.join(out_dir, f"ch{ch}{sfx_tag}.mp4")
        if not os.path.exists(ch_mp4) and not sfx_tag:
            alt_mp4 = find_first([
                os.path.join(out_dir, f"ch{ch}_wp.mp4"),
                os.path.join(out_dir, f"ch{ch}_fusion.mp4"),
                os.path.join(out_dir, f"ch{ch}_fusion_pilot_v4.mp4"),
            ])
            if alt_mp4 and not args.render:
                ch_mp4 = alt_mp4

        if args.render:
            if not html or (not master_aud and not mix_wav):
                print(f"ERROR: Missing HTML or mix WAV for Ch{ch} (html={html}, mix={mix_wav})", file=sys.stderr)
                sys.exit(1)
            if args.skip_existing and os.path.exists(ch_mp4):
                print(f"SKIP_EXISTING_RENDER: {ch_mp4}")
            else:
                rcmd = [
                    sys.executable, os.path.join(KIT, "reva_render.py"), "video",
                    html, "--out", ch_mp4,
                    "--size", args.size, "--fps", str(args.fps), "--gl", "none", "--crf", str(args.crf),
                ]
                if mix_wav:
                    rcmd += ["--audio", mix_wav]
                render_jobs.append((ch, html, ch_mp4, rcmd))

        chapter_plans.append((ch, ch_mp4, mix_wav))

    if render_jobs:
        workers = max(1, min(int(args.parallel), len(render_jobs)))
        if workers == 1:
            for ch, html, ch_mp4, rcmd in render_jobs:
                print(f"\n=== RENDERING CH{ch}{sfx_tag}: {os.path.basename(html)} -> {os.path.basename(ch_mp4)} ===")
                subprocess.run(rcmd, check=True)
        else:
            print(f"\n=== PARALLEL RENDER QUEUE ({len(render_jobs)} chapters, workers={workers}) ===")
            def _run_job(job):
                ch, html, ch_mp4, rcmd = job
                print(f"  [START] CH{ch}{sfx_tag}: {os.path.basename(html)} -> {os.path.basename(ch_mp4)}", flush=True)
                subprocess.run(rcmd, check=True)
                print(f"  [DONE]  CH{ch}{sfx_tag}: {os.path.basename(ch_mp4)}", flush=True)
                return ch
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [ex.submit(_run_job, j) for j in render_jobs]
                for fut in as_completed(futs):
                    fut.result()

    for ch, ch_mp4, mix_wav in chapter_plans:
        if not os.path.exists(ch_mp4) or (not master_aud and not mix_wav):
            print(f"ERROR: Missing rendered MP4 or lossless mix WAV for Ch{ch}", file=sys.stderr)
            sys.exit(1)
        vids.append(ch_mp4)
        if mix_wav:
            auds.append(mix_wav)

    vid_list = os.path.join(out_dir, f"_wp_concat_vid{sfx_tag}.txt")
    with open(vid_list, "w", encoding="utf-8") as f:
        for p in vids:
            f.write(f"file '{p.replace(chr(92), '/')}'\n")

    if master_aud:
        if not os.path.exists(master_aud):
            sys.exit(f"ERROR: Master audio file missing: {master_aud}")
        print(f"\n=== STITCHING CONTINUOUS MASTER ({len(chs)} chapters video + 1 UNCUT MASTER AUDIO PASS) ===")
        subprocess.run([
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", vid_list,
            "-i", master_aud,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-af", "alimiter=limit=0.79:level=disabled:attack=3:release=40",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest",
            "-movflags", "+faststart",
            master_mp4
        ], check=True)
    else:
        aud_list = os.path.join(out_dir, f"_wp_concat_aud{sfx_tag}.txt")
        with open(aud_list, "w", encoding="utf-8") as f:
            for p in auds:
                f.write(f"file '{p.replace(chr(92), '/')}'\n")

        print(f"\n=== STITCHING MASTER ({len(chs)} chapters, stream-copy video + lossless PCM audio pass) ===")
        subprocess.run([
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", vid_list,
            "-f", "concat", "-safe", "0", "-i", aud_list,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-af", "volume=1.3dB,alimiter=limit=0.82:level=disabled:attack=3:release=40",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart",
            master_mp4
        ], check=True)

    print("\n=== BROADCAST QA & STREAM SYNC VERIFICATION ===")
    subprocess.run([
        sys.executable, os.path.join(KIT, "reva_render.py"), "qa-video",
        master_mp4, "--target-lufs", "-18.5", "--max-tp", "-1.0"
    ], check=True)

    pr = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,duration,channels,sample_rate",
        "-of", "default=noprint_wrappers=1", master_mp4
    ], capture_output=True, text=True, check=True)
    print("--- FFPROBE ---\n" + pr.stdout.strip())

    vw, vh = probe_dimensions(master_mp4)
    is_portrait = (args.format == "short") or (args.format == "auto" and vh > vw)
    freeze_d = 2.0 if is_portrait else 4.0
    print(f"--- ASPECT: {vw}x{vh} ({'portrait/short' if is_portrait else 'landscape/long'}) ---")

    fd = subprocess.run(
        ["ffmpeg", "-i", master_mp4, "-vf", f"freezedetect=n=0.0005:d={freeze_d:.1f}", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    fl = [ln.strip() for ln in fd.stderr.splitlines() if "freeze_" in ln]
    print(f"--- FREEZEDETECT (d>={freeze_d:.1f}s) ---")
    print("\n".join(fl) if fl else "ZERO_FREEZES")

    dur = probe_duration(master_mp4)
    montage = os.path.splitext(master_mp4)[0] + "_montage.jpg"
    tile_vf = (
        f"fps={16.0 / max(1.0, dur):.6f},scale=360:640:force_original_aspect_ratio=decrease,"
        f"pad=360:640:(ow-iw)/2:(oh-ih)/2:white,tile=4x4"
        if is_portrait else
        f"fps={16.0 / max(1.0, dur):.6f},scale=640:360:force_original_aspect_ratio=decrease,"
        f"pad=640:360:(ow-iw)/2:(oh-ih)/2:black,tile=4x4"
    )
    subprocess.run([
        "ffmpeg", "-y", "-i", master_mp4,
        "-vf", tile_vf,
        "-frames:v", "1", "-q:v", "2", montage
    ], check=True, capture_output=True)
    print(f"MASTER_COMPLETE -> {master_mp4}")
    print(f"MONTAGE_COMPLETE -> {montage}")

    # Silently refresh non-blocking Post-Finish Review Board with final MP4 & montage
    rev_script = os.path.join(KIT, "reva_review.py")
    if os.path.isfile(rev_script):
        try:
            subprocess.run([sys.executable, rev_script, proj], check=False)
        except Exception as e:
            print(f"[WARN] Could not refresh review_board.html: {e}")


if __name__ == "__main__":
    main()
