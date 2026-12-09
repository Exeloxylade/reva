#!/usr/bin/env python3
"""
wp_mix.py — Weird Protocol Triple-Layer Broadcast Audio Mixer.

Combines:
  1. British Male Clear 2 narration (`audio/chX_sync.wav`) [optional via --no-vo]
  2. 27-sample zero-latency Curated Studio SFX Vault (`reva_render.py events` -> `reva_sfx.py`)
  3. 3-bed free CC-BY Dynamic Music Vault (`reva_music.py` from `audio/chX_music_cues.json`)

Locked broadcast recipe (verified -18.5 +/- 1.5 LUFS, <= -1.5 dBTP):
  - VO:    pan=stereo|c0=0.69*c0|c1=0.69*c0 (asplit sidechain key)
  - SFX:   volume=0.38 (rendered at --gain 0.88)
  - Music: volume=0.40 + EQ -2.5dB @ 1.5kHz + sidechaincompress (ratio 2.4, th 0.04)
  - Limit: alimiter=limit=0.78:level=disabled:attack=3:release=40

Usage:
  python lab/kit/wp_mix.py projects/<slug> --all
  python lab/kit/wp_mix.py projects/<slug> --chapters 1,2,3
  python lab/kit/wp_mix.py --html showcase.html --cues cues.json --out demo_mix.wav --dur 12.0 --no-vo
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import wave

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
KIT = os.path.join(ROOT, "lab", "kit")


def wav_duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def html_duration(html_path):
    txt = open(html_path, "r", encoding="utf-8", errors="replace").read()
    m = re.search(r"(?:const|let|var)\s+DUR\s*=\s*([0-9]+(?:\.[0-9]+)?)", txt)
    if m:
        return float(m.group(1))
    m2 = re.search(r"register(?:Fusion)?Page\s*\(\s*([0-9]+(?:\.[0-9]+)?)", txt)
    if m2:
        return float(m2.group(1))
    raise RuntimeError(f"Could not detect DUR from {html_path}; pass --dur explicitly.")


def measure_lufs(wav_path):
    r = subprocess.run(
        ["ffmpeg", "-y", "-i", wav_path, "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    lines = [ln.strip() for ln in r.stderr.splitlines() if "I:" in ln or "Peak:" in ln]
    return " | ".join(lines[-2:]) if lines else "OK"


def mix_one(html_path, out_wav, dur=None, vo_wav=None, cues_json=None, sfx_gain=0.88, work_dir=None):
    work_dir = work_dir or os.path.dirname(os.path.abspath(out_wav))
    os.makedirs(work_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(out_wav))[0]
    ev_j = os.path.join(work_dir, f"{stem}_events.json")
    sfx_w = os.path.join(work_dir, f"{stem}_sfx.wav")
    mus_w = os.path.join(work_dir, f"{stem}_music.wav")

    if dur is None:
        if vo_wav and os.path.exists(vo_wav):
            dur = round(wav_duration(vo_wav), 3)
        else:
            dur = html_duration(html_path)

    print(f"\n=== WP MIX: {os.path.basename(html_path)} ({dur:.3f}s) ===")
    subprocess.run(
        [sys.executable, os.path.join(KIT, "reva_render.py"), "events", html_path, "--out", ev_j],
        check=True
    )
    subprocess.run(
        [sys.executable, os.path.join(KIT, "reva_sfx.py"), "render", ev_j, "--out", sfx_w, "--dur", f"{dur:.3f}", "--gain", f"{sfx_gain}"],
        check=True
    )

    has_music = bool(cues_json and os.path.exists(cues_json))
    if has_music:
        subprocess.run(
            [sys.executable, os.path.join(KIT, "reva_music.py"), "render", cues_json, "--out", mus_w, "--dur", f"{dur:.3f}"],
            check=True
        )

    has_vo = bool(vo_wav and os.path.exists(vo_wav))

    if has_vo and has_music:
        fc = (
            "[0:a]pan=stereo|c0=0.69*c0|c1=0.69*c0,asplit=2[vo][vo_sc];"
            "[1:a]volume=0.38[sfx];"
            "[2:a]volume=0.40,equalizer=f=1500:t=q:w=1.2:g=-2.5[bgm_raw];"
            "[bgm_raw][vo_sc]sidechaincompress=threshold=0.04:ratio=2.4:attack=25:release=320:makeup=1.0[bgm];"
            "[vo][sfx][bgm]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,"
            "alimiter=limit=0.78:level=disabled:attack=3:release=40[out]"
        )
        cmd = ["ffmpeg", "-y", "-i", vo_wav, "-i", sfx_w, "-i", mus_w, "-filter_complex", fc,
               "-map", "[out]", "-t", f"{dur:.3f}", "-ar", "48000", "-ac", "2", out_wav]
    elif has_vo:
        fc = (
            "[0:a]pan=stereo|c0=0.69*c0|c1=0.69*c0[vo];"
            "[1:a]volume=0.38[sfx];"
            "[vo][sfx]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
            "alimiter=limit=0.78:level=disabled:attack=3:release=40[out]"
        )
        cmd = ["ffmpeg", "-y", "-i", vo_wav, "-i", sfx_w, "-filter_complex", fc,
               "-map", "[out]", "-t", f"{dur:.3f}", "-ar", "48000", "-ac", "2", out_wav]
    elif has_music:
        # Narration-free showcase/bumper master: crisp SFX + clean music at -18.5 LUFS target
        fc = (
            "[0:a]volume=0.48[sfx];"
            "[1:a]volume=0.62[bgm];"
            "[sfx][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
            "alimiter=limit=0.76:level=disabled:attack=3:release=40[out]"
        )
        cmd = ["ffmpeg", "-y", "-i", sfx_w, "-i", mus_w, "-filter_complex", fc,
               "-map", "[out]", "-t", f"{dur:.3f}", "-ar", "48000", "-ac", "2", out_wav]
    else:
        fc = "[0:a]volume=0.55,alimiter=limit=0.76:level=disabled:attack=3:release=40[out]"
        cmd = ["ffmpeg", "-y", "-i", sfx_w, "-filter_complex", fc,
               "-map", "[out]", "-t", f"{dur:.3f}", "-ar", "48000", "-ac", "2", out_wav]

    subprocess.run(cmd, check=True, capture_output=True)
    stats = measure_lufs(out_wav)
    print(f"  MIX_OK -> {out_wav} | {stats}")
    return out_wav


def find_chapter_html(proj, ch):
    for pat in (f"ch{ch}.html", f"ch{ch}_wp.html", f"ch{ch}_fusion.html"):
        p = os.path.join(proj, pat)
        if os.path.exists(p):
            return p
    return None


def main():
    ap = argparse.ArgumentParser(description="Weird Protocol Triple-Layer Broadcast Audio Mixer")
    ap.add_argument("project_dir", nargs="?", help="Episode project directory (e.g. projects/my-episode)")
    ap.add_argument("--chapters", default="", help="Comma-separated chapter numbers (e.g. 1,2,3)")
    ap.add_argument("--all", action="store_true", help="Mix all detected chapters in project_dir")
    ap.add_argument("--html", default="", help="Single standalone HTML scene mode")
    ap.add_argument("--vo", default="", help="VO WAV path (standalone mode)")
    ap.add_argument("--cues", default="", help="Music cues JSON path (standalone mode)")
    ap.add_argument("--out", default="", help="Output mix WAV path (standalone mode)")
    ap.add_argument("--dur", type=float, default=None, help="Override duration in seconds")
    ap.add_argument("--no-vo", action="store_true", help="Mix SFX + Music only (showcase/bumper mode)")
    ap.add_argument("--sfx-gain", type=float, default=0.88, help="SFX stem gain (default: 0.88)")
    args = ap.parse_args()

    if args.html:
        out = args.out or os.path.splitext(args.html)[0] + "_mix.wav"
        vo = None if args.no_vo else (args.vo or None)
        mix_one(args.html, out, dur=args.dur, vo_wav=vo, cues_json=args.cues or None, sfx_gain=args.sfx_gain)
        return

    if not args.project_dir:
        ap.error("Provide project_dir (with --all or --chapters) OR --html for standalone mode.")

    proj = os.path.abspath(args.project_dir)
    aud = os.path.join(proj, "audio")
    os.makedirs(aud, exist_ok=True)

    if args.all:
        chs = []
        for fn in sorted(os.listdir(proj)):
            m = re.match(r"^ch(\d+)(?:_wp|_fusion)?\.html$", fn)
            if m:
                n = int(m.group(1))
                if n not in chs:
                    chs.append(n)
    else:
        chs = [int(x.strip()) for x in args.chapters.split(",") if x.strip()]

    if not chs:
        print(f"ERROR: No chapter HTML files found in {proj}", file=sys.stderr)
        sys.exit(1)

    for ch in chs:
        html = find_chapter_html(proj, ch)
        if not html:
            print(f"SKIP: ch{ch} HTML not found", file=sys.stderr)
            continue
        vo_w = None if args.no_vo else os.path.join(aud, f"ch{ch}_sync.wav")
        cues_j = os.path.join(aud, f"ch{ch}_music_cues.json")
        out_w = os.path.join(aud, f"ch{ch}_mix.wav")
        mix_one(html, out_w, dur=args.dur, vo_wav=vo_w, cues_json=cues_j, sfx_gain=args.sfx_gain, work_dir=aud)


if __name__ == "__main__":
    main()
