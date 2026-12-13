#!/usr/bin/env python3
"""
wp_audio_qc.py — Gate 2 Automated Narration Pacing, Voice Dynamics & Natural 1.00x Stability Auditor
for REVA / Weird Protocol Finance Channel (Long 16:9, Short 9:16, Documentary).

Must PASS BEFORE any HTML chapters are coded!
Duration & Stability Policy:
  - Duration is calculated during SCRIPTING (word budget vs. natural planning WPM).
  - Once VO is generated from TTS, keep natural 1.00x speech speed — NEVER apply ffmpeg
    `atempo`, `rubberband`, or speedup/slowdown time-stretching to chase an exact clock target.
  - Slightly shorter or longer final runtime (-20% to +25%) is explicitly acceptable;
    speech stability and natural cadence outrank exact clock duration.

Format profiles (natural 1.00x delivery):
  - `--format long` (16:9 calm, crisp, continuous):
      * Sweet spot 138-175 WPM | PASS 130-185 WPM (FAIL < 120 sluggish, FAIL > 198 rushed)
      * Opening Hook (0:00 - 0:35): PASS <= 195 WPM
  - `--format short` (9:16 brisk, punchy):
      * Sweet spot 150-195 WPM | PASS 138-200 WPM (FAIL < 128 sluggish, FAIL > 212 rushed)
      * Opening Hook (0:00 - 0:10): PASS <= 210 WPM
  - `--format documentary` (storybook / multi-voice skits):
      * Sweet spot 125-165 WPM | PASS 115-175 WPM (FAIL < 105 sluggish, FAIL > 190 rushed)
      * Opening Hook (0:00 - 0:15): PASS <= 190 WPM

Usage:
  Long:  python lab/kit/wp_audio_qc.py projects/<slug>/audio/master_vo.wav --format long --words projects/<slug>/audio/master_words.json
  Short: python lab/kit/wp_audio_qc.py projects/<slug>/audio/master_vo.wav --format short --words projects/<slug>/audio/master_words.json
"""
import argparse
from array import array
import json
import math
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent
RULES_PATH = KIT_DIR / "anti_slop_rules.json"


def load_audio_rules():
    if RULES_PATH.is_file():
        try:
            return json.loads(RULES_PATH.read_text(encoding="utf-8")).get("audio", {})
        except Exception:
            pass
    return {
        "natural_tempo_only": True,
        "allowed_speed_ratio": [0.97, 1.03],
        "acceptable_runtime_variance_pct": [-20.0, 25.0],
        "catastrophic_short_pct": -40.0,
        "lra_min_fail": 3.5,
        "lra_min_warn": 4.8,
        "rolling_wpm_std_min_warn": 7.0,
        "max_dead_silence_sec": 1.85,
        "min_breathers_per_min": 1.5,
    }


def active_speech_sec(path):
    """Return (total_sec, gain_invariant_active_speech_sec) for a 16-bit PCM WAV."""
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        sw = w.getsampwidth()
        n = w.getnframes()
        raw = w.readframes(n)
    total = n / float(sr) if sr > 0 else 0.0
    if sw != 2 or n == 0 or sr <= 0:
        return total, total
    hop = max(1, int(sr * 0.020))
    try:
        import numpy as np  # optional fast path
        arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        if ch > 1:
            arr = arr.reshape(-1, ch).mean(axis=1)
        m = (len(arr) // hop) * hop
        if m == 0:
            return total, total
        frames = arr[:m].reshape(-1, hop)
        rms = np.sqrt(np.mean(frames * frames, axis=1))
        nz = rms[rms > 1e-4]
        ref = float(np.percentile(nz, 90)) if len(nz) else 1.0
        act = float(np.sum(rms >= ref * 0.08)) * 0.020
        return total, max(0.05, act)
    except Exception:
        samples = array("h")
        samples.frombytes(raw)
        if ch > 1:
            mono = [sum(samples[i:i + ch]) / (ch * 32768.0) for i in range(0, len(samples) - ch + 1, ch)]
        else:
            mono = [s / 32768.0 for s in samples]
        rms_list = []
        for i in range(0, len(mono) - hop + 1, hop):
            seg = mono[i:i + hop]
            rms_list.append(math.sqrt(sum(x * x for x in seg) / hop))
        nz = sorted(r for r in rms_list if r > 1e-4)
        if not nz:
            return total, total
        ref = nz[min(len(nz) - 1, int(0.90 * len(nz)))]
        act = sum(1 for r in rms_list if r >= ref * 0.08) * 0.020
        return total, max(0.05, act)


def discover_raw_wavs(vo_abs: Path, explicit_raw: list[str] | None = None) -> list[Path]:
    if explicit_raw:
        out = []
        for item in explicit_raw:
            for tok in str(item).split(","):
                tok = tok.strip()
                if tok:
                    p = Path(tok).resolve()
                    if p.is_file() and p != vo_abs:
                        out.append(p)
        return out
    stem = vo_abs.stem
    if "_raw" in stem.lower():
        return []
    m = re.match(r"^(master_vo(?:_v\d+)?|vo(?:_v\d+)?)(?:_tight|_master|_clean)?$", stem, re.I)
    if not m:
        return []
    base = m.group(1)
    parent = vo_abs.parent
    halves = sorted(
        p.resolve() for p in parent.glob(f"{base}_half_*_raw.wav")
        if p.is_file() and p.resolve() != vo_abs
    )
    if halves:
        return halves
    single = parent / f"{base}_raw.wav"
    if single.is_file() and single.resolve() != vo_abs:
        return [single.resolve()]
    return []


def detect_silences(path, dur, noise_db=-38, min_dur=0.22):
    cmd = ["ffmpeg", "-hide_banner", "-i", path, "-af", f"silencedetect=noise={noise_db}dB:d={min_dur}", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    spans = re.findall(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", r.stderr)
    # Ignore trailing outro music-bloom silence in final 3.0s
    return [float(d) for end_s, d in spans if float(end_s) < max(0.0, dur - 0.35) or float(d) < 1.2]


def rolling_wpm_stats(words, dur, window_sec=30.0):
    if dur < window_sec * 2.2 or len(words) < 30:
        return None
    buckets = []
    t = 0.0
    while t + window_sec <= dur + 1e-3:
        cnt = sum(1 for w in words if t <= word_time(w) < t + window_sec)
        buckets.append((cnt / window_sec) * 60.0)
        t += window_sec
    if len(buckets) < 2:
        return None
    mean = sum(buckets) / len(buckets)
    std = math.sqrt(sum((b - mean) ** 2 for b in buckets) / len(buckets))
    return {"windows": len(buckets), "min": round(min(buckets), 1), "max": round(max(buckets), 1), "std": round(std, 1)}


def export_audition_clips(vo_wav, dur, out_dir):
    clips = {}
    os.makedirs(out_dir, exist_ok=True)
    hook_mp3 = os.path.join(out_dir, "audition_hook.mp3")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", vo_wav, "-ss", "0", "-t", f"{min(30.0, dur):.2f}", "-b:a", "128k", hook_mp3],
        check=False,
    )
    if os.path.isfile(hook_mp3):
        clips["hook"] = hook_mp3
    if dur >= 65.0:
        mid_start = max(30.0, dur * 0.48)
        mid_mp3 = os.path.join(out_dir, "audition_mid.mp3")
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", vo_wav, "-ss", f"{mid_start:.2f}", "-t", "25", "-b:a", "128k", mid_mp3],
            check=False,
        )
        if os.path.isfile(mid_mp3):
            clips["mid"] = mid_mp3
    return clips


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
        "label": "LONG 16:9 (natural 1.00x calm, crisp, continuous — never time-stretch VO)",
        "sweet_spot": "138-175 WPM (natural 1.00x)",
        "min_wpm_fail": 120.0,
        "min_wpm_warn": 130.0,
        "max_wpm_warn": 185.0,
        "max_wpm_fail": 198.0,
        "hook_sec": 35.0,
        "hook_max_fail": 195.0,
        "hook_min_warn": 125.0,
    },
    "short": {
        "label": "SHORT 9:16 (natural 1.00x brisk, punchy — never time-stretch VO)",
        "sweet_spot": "150-195 WPM (natural 1.00x)",
        "min_wpm_fail": 128.0,
        "min_wpm_warn": 138.0,
        "max_wpm_warn": 200.0,
        "max_wpm_fail": 212.0,
        "hook_sec": 10.0,
        "hook_max_fail": 210.0,
        "hook_min_warn": 132.0,
    },
    "documentary": {
        "label": "DOCUMENTARY / STORYBOOK (natural 1.00x dramatic pauses + skits — never time-stretch VO)",
        "sweet_spot": "125-165 WPM (natural 1.00x)",
        "min_wpm_fail": 105.0,
        "min_wpm_warn": 115.0,
        "max_wpm_warn": 175.0,
        "max_wpm_fail": 190.0,
        "hook_sec": 15.0,
        "hook_max_fail": 190.0,
        "hook_min_warn": 110.0,
    },
}


def main():
    ap = argparse.ArgumentParser(description="REVA Gate 2 Narration Pacing, Voice Dynamics & Natural 1.00x Stability QC")
    ap.add_argument("vo_wav", help="Master VO WAV file")
    ap.add_argument("--words", required=True, help="Whisper master_words.json")
    ap.add_argument("--format", choices=["long", "short", "documentary"], default="long", help="Format pacing profile: long (16:9), short (9:16), or documentary (storybook/skits)")
    ap.add_argument("--target-min", type=float, default=0.0, help="Scripted estimate in minutes (advisory — slight post-VO variance is accepted)")
    ap.add_argument("--target-sec", type=float, default=0.0, help="Scripted estimate in seconds (advisory — slight post-VO variance is accepted)")
    ap.add_argument("--split-at", type=float, default=0.0, help="Optional Half-A / Half-B join timestamp (sec)")
    ap.add_argument("--raw-wav", action="append", default=[], help="Optional raw TTS WAV(s) to verify 1.00x natural speed (auto-discovered when omitted)")
    ap.add_argument("--skip-tempo-check", action="store_true", help="Skip active-speech 1.00x comparison against raw TTS WAVs (only if whole spoken paragraphs were cut)")
    ap.add_argument("--min-wpm", type=float, default=None, help="Override minimum WPM fail threshold")
    ap.add_argument("--max-wpm", type=float, default=None, help="Override maximum WPM fail threshold")
    ap.add_argument("--out", default="", help="Optional JSON output report path (auto-writes <project>/qc/audio_qc.json if inside projects/)")
    ap.add_argument("--audition", action="store_true", help="Export lightweight 30s hook + mid MP3 audition clips into qc/")
    args = ap.parse_args()

    ar = load_audio_rules()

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
    silences = detect_silences(args.vo_wav, dur)
    roll = rolling_wpm_stats(words, dur)
    fails = []
    warns = []

    # Expressiveness / Anti-Monotony Checks (REVA v2)
    lra = full_eb.get("lra")
    if lra is not None:
        if lra < float(ar.get("lra_min_fail", 3.5)):
            fails.append(f"FLAT_ROBOTIC_LRA: Loudness Range {lra:.1f} LU < {ar.get('lra_min_fail', 3.5)} LU (monotone AI delivery)")
        elif lra < float(ar.get("lra_min_warn", 4.8)):
            warns.append(f"LOW_EXPRESSIVE_LRA: Loudness Range {lra:.1f} LU < {ar.get('lra_min_warn', 4.8)} LU (target 5.5-10.0 LU)")

    if roll and roll["std"] < float(ar.get("rolling_wpm_std_min_warn", 7.0)):
        warns.append(f"METRONOME_PACING: Rolling 30s WPM std is only {roll['std']:.1f} WPM ({roll['min']}-{roll['max']}) — vary beat tempo")

    breathers = [d for d in silences if 0.22 <= d < 0.65]
    dramatic_drops = [d for d in silences if 0.65 <= d <= float(ar.get("max_dead_silence_sec", 2.60))]
    dead_air = [d for d in silences if d > float(ar.get("max_dead_silence_sec", 2.60))]
    breathers_per_min = len(breathers) / max(0.5, dur / 60.0)
    breaks_per_min = len(dramatic_drops) / max(0.5, dur / 60.0)
    silence_pct = round(100.0 * sum(silences) / max(1.0, dur), 1)
    if dead_air:
        warns.append(f"DEAD_AIR_GAPS: {len(dead_air)} pause(s) > {ar.get('max_dead_silence_sec', 2.60)}s (max {max(dead_air):.2f}s) — trim bloated TTS gaps")
    if dur >= 45.0 and breathers_per_min < float(ar.get("min_breathers_per_min", 1.5)):
        warns.append(f"NO_BREATH_PAUSES: Only {breathers_per_min:.1f} natural breathers/min — speech may feel breathless/synthetic")
    min_breath_pct = float(ar.get("min_breathing_room_pct_long", 10.0))
    if args.format in ("long", "documentary") and dur >= 90.0 and silence_pct < min_breath_pct:
        warns.append(
            f"LOW_BREATHING_ROOM: Only {silence_pct:.1f}% pause/silence room (< {min_breath_pct:.0f}%). "
            "Use <long pause>, shorter per-chapter TTS chunks (--by-chapter --chapter-pause 1.8), and dramatic breaks so charts and jokes can land."
        )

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
    runtime_variance = None
    if tgt_sec > 0:
        pct = ((dur - tgt_sec) / tgt_sec) * 100.0
        var_bounds = ar.get("acceptable_runtime_variance_pct", [-20.0, 25.0])
        lo_var, hi_var = float(var_bounds[0]), float(var_bounds[1])
        catastrophic_short = float(ar.get("catastrophic_short_pct", -40.0))
        runtime_variance = {
            "target_sec": round(tgt_sec, 1),
            "actual_sec": round(dur, 1),
            "delta_pct": round(pct, 1),
            "acceptable_range_pct": [lo_var, hi_var],
            "status": "OK",
        }
        if pct < catastrophic_short:
            runtime_variance["status"] = "FAIL"
            fails.append(
                f"TRUNCATED_AUDIO: {dur:.1f}s vs scripted estimate {tgt_sec:.1f}s ({pct:+.1f}%) — "
                "check for cut-off TTS output (never slow down VO to pad runtime)"
            )
        elif pct < lo_var or pct > hi_var:
            runtime_variance["status"] = "WARN"
            warns.append(
                f"RUNTIME_VARIANCE_INFO: {dur:.1f}s vs scripted estimate {tgt_sec:.1f}s ({pct:+.1f}%). "
                "Slight post-VO variance is accepted — keep natural 1.00x VO stability and tune word count in scripting."
            )

    vo_abs = Path(args.vo_wav).resolve()
    tempo_check = {"status": "SKIPPED", "reason": "No raw TTS source WAV found to compare"}
    if not args.skip_tempo_check and ar.get("natural_tempo_only", True):
        raw_wavs = discover_raw_wavs(vo_abs, args.raw_wav)
        if raw_wavs:
            _, vo_act = active_speech_sec(vo_abs)
            raw_tot_sum = 0.0
            raw_act_sum = 0.0
            for rp in raw_wavs:
                rt, ra = active_speech_sec(rp)
                raw_tot_sum += rt
                raw_act_sum += ra
            speed_ratio = raw_act_sum / max(0.05, vo_act)
            tot_ratio = raw_tot_sum / max(0.05, dur)
            spd_bounds = ar.get("allowed_speed_ratio", [0.97, 1.03])
            lo_spd, hi_spd = float(spd_bounds[0]), float(spd_bounds[1])
            tempo_ok = lo_spd <= speed_ratio <= hi_spd
            tempo_check = {
                "status": "PASS" if tempo_ok else "FAIL",
                "raw_files": [p.name for p in raw_wavs],
                "raw_total_sec": round(raw_tot_sum, 2),
                "raw_active_sec": round(raw_act_sum, 2),
                "vo_active_sec": round(vo_act, 2),
                "active_speed_ratio": round(speed_ratio, 4),
                "total_duration_ratio": round(tot_ratio, 4),
                "allowed_range": [lo_spd, hi_spd],
            }
            if not tempo_ok:
                direction = "sped up" if speed_ratio > hi_spd else "slowed down"
                fails.append(
                    f"TIME_STRETCHED_VO: Master VO appears {direction} ({speed_ratio:.3f}x active speech vs raw TTS; "
                    f"allowed {lo_spd:.2f}x-{hi_spd:.2f}x). NEVER apply atempo/speedup/slowdown after VO generation — "
                    "keep natural 1.00x speech stability and accept slight runtime variance."
                )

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

    # Score voice_dynamics_20 (0..20) for Authenticity Scorecard
    v_score = 20.0
    if lra is not None:
        if lra < 3.5:
            v_score -= 7.0
        elif lra < 4.8:
            v_score -= 3.5
    if roll and roll["std"] < float(ar.get("rolling_wpm_std_min_warn", 7.0)):
        v_score -= 3.0
    if dead_air:
        v_score -= min(3.0, len(dead_air) * 1.0)
    if dur >= 45.0 and breathers_per_min < float(ar.get("min_breathers_per_min", 1.5)):
        v_score -= 2.0
    if any(f.startswith(("RUSHED_", "SLUGGISH_", "TRUNCATED_")) for f in fails):
        v_score -= 5.0
    if any(f.startswith("TIME_STRETCHED_VO") for f in fails):
        v_score -= 6.0
    v_score = max(0, min(20, round(v_score)))

    # Resolve JSON report & optional audition clips
    auto_qc_dir = (vo_abs.parent.parent / "qc") if vo_abs.parent.name == "audio" else None
    report_path = Path(args.out) if args.out else ((auto_qc_dir / "audio_qc.json") if auto_qc_dir else None)
    audition_clips = {}
    if args.audition and (auto_qc_dir or report_path):
        aud_out = str(auto_qc_dir or report_path.parent)
        audition_clips = export_audition_clips(str(vo_abs), dur, aud_out)

    qc_payload = {
        "status": "FAIL" if fails else ("WARN" if warns else "PASS"),
        "format": args.format,
        "file": str(vo_abs),
        "duration_sec": round(dur, 3),
        "word_count": total_words,
        "total_wpm": round(total_wpm, 1),
        "hook_wpm": round(hook_wpm, 1),
        "loudness": full_eb,
        "rolling_30s_wpm": roll,
        "runtime_variance": runtime_variance,
        "tempo_check": tempo_check,
        "silences": {
            "silence_pct": silence_pct,
            "breathers": len(breathers),
            "dramatic_drops": len(dramatic_drops),
            "dead_air_over_limit": len(dead_air),
            "breathers_per_min": round(breathers_per_min, 2),
            "breaks_per_min": round(breaks_per_min, 2),
        },
        "voice_dynamics_20": v_score,
        "audition_clips": audition_clips,
        "warns": warns,
        "fails": fails,
    }
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(qc_payload, indent=2), encoding="utf-8")

    print("=== REVA GATE 2: AUDIO PACING, VOICE DYNAMICS & 1.00x STABILITY QC ===")
    print(f"  Format:      {prof['label']}")
    print(f"  File:        {os.path.abspath(args.vo_wav)}")
    rv_str = f" (vs est {runtime_variance['target_sec']:.0f}s: {runtime_variance['delta_pct']:+.1f}%)" if runtime_variance else ""
    print(f"  Duration:    {dur:.3f}s ({int(dur//60)}:{dur%60:05.2f}){rv_str}")
    print(f"  Words:       {total_words} ({total_wpm:.1f} WPM overall | {hook_wpm:.1f} WPM in 0:00-0:{int(hook_sec):02d} Hook)")
    print(f"  Loudness:    {full_eb['lufs']} LUFS | LRA {full_eb['lra']} LU | Peak {full_eb['peak']} dBFS")
    if tempo_check.get("status") != "SKIPPED":
        print(f"  Tempo 1.00x: {tempo_check['active_speed_ratio']:.3f}x active vs {', '.join(tempo_check['raw_files'])} [{tempo_check['status']}]")
    if roll:
        print(f"  Dynamics:    rolling_30s={roll['min']}-{roll['max']} WPM (std={roll['std']}) | breath_room={silence_pct:.1f}% | breathers={len(breathers)} ({breathers_per_min:.1f}/min) | breaks(>=0.65s)={len(dramatic_drops)} ({breaks_per_min:.1f}/min)")
    else:
        print(f"  Dynamics:    breath_room={silence_pct:.1f}% | breathers={len(breathers)} ({breathers_per_min:.1f}/min) | breaks(>=0.65s)={len(dramatic_drops)} | dead_air={len(dead_air)}")
    print(f"  Voice Score: {v_score}/20")
    if parity_info:
        print(parity_info)
    for w in warns:
        print(f"  [WARN] {w}")
    for f in fails:
        print(f"  [FAIL] {f}")
    if report_path:
        print(f"  Report:      {report_path}")

    if fails:
        print("GATE_1_AUDIO_QC: FAIL (Fix narration pacing/expressiveness BEFORE coding any video chapters!)")
        sys.exit(2)
    print("GATE_1_AUDIO_QC: PASS")


if __name__ == "__main__":
    main()
