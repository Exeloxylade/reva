#!/usr/bin/env python3
"""
wp_audio_qc.py — Gate 1 Automated Narration Pacing, Runtime & Voice-Parity Auditor
for Simple Chart Economic Explainer (Weird Protocol Long 16:9 & Short 9:16).

Must PASS BEFORE any HTML chapters are coded!
Strictly separates Long vs. Short WPM profiles (NEVER mixes them):
  - `--format long` (16:9 calm, crisp, continuous — anchored on fed-rate-trap 168.8 WPM & EP1 160.0 WPM):
      * Sweet spot 158-175 WPM | PASS 150-185 WPM (FAIL < 150 sluggish/sleepy like discarded #3, FAIL > 190 rushed)
      * Opening Hook (0:00 - 0:35): PASS <= 188 WPM
  - `--format short` (9:16 fast, punchy, exciting — keeps v4_vo 151.1 WPM passing, targets 165-195 WPM):
      * Sweet spot 165-195 WPM | PASS 150-200 WPM (FAIL < 148 too slow, FAIL > 208 garbled)
      * Opening Hook (0:00 - 0:10): PASS <= 205 WPM

Usage:
  Long:  python lab/kit/wp_audio_qc.py projects/<slug>/audio/master_vo.wav --format long --words projects/<slug>/audio/master_words.json --target-min 12.0
  Short: python lab/kit/wp_audio_qc.py projects/<slug>/audio/master_vo.wav --format short --words projects/<slug>/audio/master_words.json --target-sec 56
"""
import argparse
import json
import os
import re
import subprocess
import sys
import wave


def wav_dur(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def ebur128_stats(path, ss=None, t=None):
    cmd = ["ffmpeg", "-v", "info"]
    if ss is not None:
        cmd += ["-ss", f"{ss:.3f}"]
    if t is not None:
        cmd += ["-t", f"{t:.3f}"]
    cmd += ["-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    txt = r.stderr
    m_i = re.findall(r"I:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*LUFS", txt)
    m_lra = re.findall(r"LRA:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*LU", txt)
    m_pk = re.findall(r"Peak:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*dBFS", txt)
    return {
        "lufs": float(m_i[-1]) if m_i else None,
        "lra": float(m_lra[-1]) if m_lra else None,
        "peak": float(m_pk[-1]) if m_pk else None,
    }


def extract_words(words_json):
    data = json.load(open(words_json, encoding="utf-8"))
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        if "words" in data:
            return data["words"]
        if "tokens" in data:
            return data["tokens"]
    return []


def word_time(w):
    return float(w.get("t0", w.get("start", w.get("t", 0.0))))


FORMAT_PROFILES = {
    "long": {
        "label": "LONG 16:9 (calm, crisp, continuous — #1/#2 baseline, blocks sleepy #3)",
        "sweet_spot": "158-175 WPM",
        "min_wpm_fail": 150.0,
        "min_wpm_warn": 150.0,
        "max_wpm_warn": 185.0,
        "max_wpm_fail": 190.0,
        "hook_sec": 35.0,
        "hook_max_fail": 188.0,
        "hook_min_warn": 145.0,
    },
    "short": {
        "label": "SHORT 9:16 (fast, punchy, exciting — #4 baseline, Casual/Monkey speed)",
        "sweet_spot": "165-195 WPM",
        "min_wpm_fail": 148.0,
        "min_wpm_warn": 150.0,
        "max_wpm_warn": 200.0,
        "max_wpm_fail": 208.0,
        "hook_sec": 10.0,
        "hook_max_fail": 205.0,
        "hook_min_warn": 145.0,
    },
}


def main():
    ap = argparse.ArgumentParser(description="SCEE / Weird Protocol Gate 1 Narration Pacing & Parity QC")
    ap.add_argument("vo_wav", help="Master VO WAV file")
    ap.add_argument("--words", required=True, help="Whisper master_words.json")
    ap.add_argument("--format", choices=["long", "short"], default="long", help="Format pacing profile: long (16:9) or short (9:16)")
    ap.add_argument("--target-min", type=float, default=0.0, help="Target runtime in minutes (Long, e.g. 12.0)")
    ap.add_argument("--target-sec", type=float, default=0.0, help="Target runtime in seconds (Short, e.g. 56.0)")
    ap.add_argument("--split-at", type=float, default=0.0, help="Optional Half-A / Half-B join timestamp (sec)")
    ap.add_argument("--min-wpm", type=float, default=None, help="Override minimum WPM fail threshold")
    ap.add_argument("--max-wpm", type=float, default=None, help="Override maximum WPM fail threshold")
    args = ap.parse_args()

    prof = dict(FORMAT_PROFILES[args.format])
    min_fail = args.min_wpm if args.min_wpm is not None else prof["min_wpm_fail"]
    min_warn = max(min_fail, prof["min_wpm_warn"]) if args.min_wpm is None else min_fail
    max_fail = args.max_wpm if args.max_wpm is not None else prof["max_wpm_fail"]
    max_warn = min(max_fail, prof["max_wpm_warn"]) if args.max_wpm is None else max_fail
    hook_sec = prof["hook_sec"]
    hook_max_fail = prof["hook_max_fail"] if args.max_wpm is None else (max_fail + 3.0)
    hook_min_warn = prof["hook_min_warn"]

    dur = wav_dur(args.vo_wav)
    words = [
        w for w in extract_words(args.words)
        if re.search(r"[A-Za-z0-9]", str(w.get("word", w.get("w", w.get("text", "")))).strip())
    ]
    total_words = len(words)
    total_wpm = (total_words / max(1.0, dur)) * 60.0

    hook_words = [w for w in words if word_time(w) <= hook_sec]
    hook_span = min(hook_sec, dur)
    hook_wpm = (len(hook_words) / max(1.0, hook_span)) * 60.0

    full_eb = ebur128_stats(args.vo_wav)
    fails = []
    warns = []

    if total_wpm > max_fail:
        fails.append(f"RUSHED_NARRATION: {total_wpm:.1f} WPM > fail max {max_fail:.0f} WPM ({args.format} sweet spot {prof['sweet_spot']})")
    elif total_wpm > max_warn:
        warns.append(f"SLIGHTLY_FAST: {total_wpm:.1f} WPM > {max_warn:.0f} WPM ({args.format} sweet spot {prof['sweet_spot']})")

    if total_wpm < min_fail:
        fails.append(f"SLUGGISH_NARRATION: {total_wpm:.1f} WPM < fail min {min_fail:.0f} WPM (never prompt 'speaking slowly' — {args.format} sweet spot {prof['sweet_spot']})")
    elif total_wpm < min_warn:
        warns.append(f"SLOW_NARRATION: {total_wpm:.1f} WPM < {min_warn:.0f} WPM ({args.format} sweet spot {prof['sweet_spot']})")

    if hook_wpm > hook_max_fail:
        fails.append(f"RUSHED_HOOK: 0:00-0:{int(hook_sec):02d} is {hook_wpm:.1f} WPM > {hook_max_fail:.0f} WPM")
    elif hook_wpm < hook_min_warn:
        warns.append(f"SLOW_HOOK: 0:00-0:{int(hook_sec):02d} is {hook_wpm:.1f} WPM < {hook_min_warn:.0f} WPM")

    tgt_sec = args.target_sec if args.target_sec > 0 else (args.target_min * 60.0 if args.target_min > 0 else 0.0)
    if tgt_sec > 0:
        pct = ((dur - tgt_sec) / tgt_sec) * 100.0
        if pct < -8.0:
            fails.append(f"SHRUNK_RUNTIME: {dur:.1f}s vs target {tgt_sec:.1f}s ({pct:+.1f}% — never shrink runtime!)")
        elif pct > 12.0:
            warns.append(f"LONG_RUNTIME: {dur:.1f}s vs target {tgt_sec:.1f}s ({pct:+.1f}%)")

    parity_info = ""
    if args.split_at > 30.0 and args.split_at < dur - 30.0:
        s = args.split_at
        eb_a = ebur128_stats(args.vo_wav, ss=0.0, t=s)
        eb_b = ebur128_stats(args.vo_wav, ss=s, t=dur - s)
        wa = [w for w in words if word_time(w) < s]
        wb = [w for w in words if word_time(w) >= s]
        wpm_a = (len(wa) / max(1.0, s)) * 60.0
        wpm_b = (len(wb) / max(1.0, dur - s)) * 60.0
        dlufs = abs((eb_a["lufs"] or 0.0) - (eb_b["lufs"] or 0.0))
        dwpm = abs(wpm_a - wpm_b)
        parity_info = (
            f"  Half A (0..{s:.1f}s): {wpm_a:.1f} WPM | {eb_a['lufs']} LUFS | LRA {eb_a['lra']} LU\n"
            f"  Half B ({s:.1f}..{dur:.1f}s): {wpm_b:.1f} WPM | {eb_b['lufs']} LUFS | LRA {eb_b['lra']} LU\n"
            f"  Parity Delta: dLUFS={dlufs:.2f} | dWPM={dwpm:.1f}"
        )
        if dlufs > 1.5:
            fails.append(f"HALF_LOUDNESS_DRIFT: Half A vs B differs by {dlufs:.2f} LUFS (max 1.5)")
        if dwpm > 18.0:
            fails.append(f"HALF_PACE_DRIFT: Half A ({wpm_a:.1f}) vs B ({wpm_b:.1f}) differs by {dwpm:.1f} WPM (max 18)")

    print("=== SCEE / WEIRD PROTOCOL GATE 1: AUDIO PACING & VOICE PARITY QC ===")
    print(f"  Format:      {prof['label']}")
    print(f"  File:        {os.path.abspath(args.vo_wav)}")
    print(f"  Duration:    {dur:.3f}s ({int(dur//60)}:{dur%60:05.2f})")
    print(f"  Words:       {total_words} ({total_wpm:.1f} WPM overall | {hook_wpm:.1f} WPM in 0:00-0:{int(hook_sec):02d} Hook)")
    print(f"  Loudness:    {full_eb['lufs']} LUFS | LRA {full_eb['lra']} LU | Peak {full_eb['peak']} dBFS")
    if parity_info:
        print(parity_info)
    for w in warns:
        print(f"  [WARN] {w}")
    for f in fails:
        print(f"  [FAIL] {f}")

    if fails:
        print("GATE_1_AUDIO_QC: FAIL (Fix narration pacing/runtime BEFORE coding any video chapters!)")
        sys.exit(2)
    print("GATE_1_AUDIO_QC: PASS")


if __name__ == "__main__":
    main()
