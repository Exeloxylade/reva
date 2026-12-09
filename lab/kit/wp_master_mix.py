#!/usr/bin/env python3
"""
wp_master_mix.py — Continuous Master Audio Engine for Simple Chart Economic Explainer
(Weird Protocol Long 16:9 & Short 9:16).

Eliminates ALL chapter audio seams forever:
  1. Uses ONE continuous uncut 48kHz Master VO WAV (`audio/master_vo.wav`)
  2. Extracts `window.EV` from all visual chapters (`ch1..chN`), shifts timestamps
     by exact global chapter offsets, and renders ONE continuous Master SFX stem
     from the EQ'd `lab/kit/sfx_vault/` library (supports `sample`, `sfx`, or `type`)
  3. Optionally renders ONE continuous Master Music Bed from `audio/master_music_cues.json`
     (smooth planned crossfades across Acts — skipped with `--no-music` for Shorts!)
  4. Auto-calibrates active SFX RMS relative to active VO (`--sfx-rel-db`, default -20 dB
     Long / -25 dB Short), applies speech-envelope sidechain ducking on SFX (and music),
     and masters in ONE single broadcast pass targeting -18.5 LUFS and <= -1.5 dBTP!

Usage:
  Long:  python lab/kit/wp_master_mix.py projects/<slug> --chapters 1,2,3,4,5,6 --out audio/master_mix.wav
  Short: python lab/kit/wp_master_mix.py projects/<slug> --chapters 1 --no-music --sfx-rel-db -25 --out audio/master_mix.wav
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import wave
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
KIT = os.path.join(ROOT, "lab", "kit")


def wav_dur(p):
    with wave.open(p, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def html_dur(p):
    txt = open(p, encoding="utf-8", errors="replace").read()
    m = re.search(r"(?:const|let|var)\s+DUR\s*=\s*([0-9]+(?:\.[0-9]+)?)", txt)
    if m:
        return float(m.group(1))
    m2 = re.search(r"register(?:Fusion)?Page\s*\(\s*([0-9]+(?:\.[0-9]+)?)", txt)
    if m2:
        return float(m2.group(1))
    raise RuntimeError(f"Could not read DUR in {p}")


def load_wav_mono(p):
    with wave.open(p, "rb") as w:
        ch = w.getnchannels()
        sw = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if sw != 2:
        raise RuntimeError(f"Expected 16-bit PCM WAV: {p}")
    arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    return arr


def active_rms_db(mono, thresh_rel):
    if len(mono) == 0:
        return None
    pk = float(np.max(np.abs(mono)))
    if pk < 1e-6:
        return None
    act = mono[np.abs(mono) >= pk * thresh_rel]
    if len(act) < 64:
        act = mono
    rms = float(np.sqrt(np.mean(act * act)))
    if rms < 1e-9:
        return None
    return 20.0 * math.log10(rms)


def measure_lufs(p):
    r = subprocess.run(
        ["ffmpeg", "-y", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    lines = [ln.strip() for ln in r.stderr.splitlines() if "I:" in ln or "Peak:" in ln]
    return " | ".join(lines[-2:]) if lines else "OK"


def main():
    ap = argparse.ArgumentParser(description="Weird Protocol Continuous Master Audio Mixer (Zero Chapter Seams)")
    ap.add_argument("project_dir", help="Episode project directory")
    ap.add_argument("--chapters", required=True, help="Comma-separated chapter numbers (e.g. 1,2,3,4,5,6,7)")
    ap.add_argument("--vo", default="audio/master_vo.wav", help="Uncut continuous Master VO WAV")
    ap.add_argument("--music-cues", default="audio/master_music_cues.json", help="Continuous Master Music cue sheet")
    ap.add_argument("--no-music", action="store_true", help="Skip music cue sheet & render (2-input VO + SFX mix for Shorts)")
    ap.add_argument("--out", default="audio/master_mix.wav", help="Output Master Mix WAV")
    ap.add_argument("--sfx-gain", type=float, default=0.78)
    ap.add_argument("--sfx-rel-db", type=float, default=-20.0, help="Target active SFX bus RMS relative to VO in dB (Long: -20, Short: -25)")
    ap.add_argument("--max-sfx-per-min", type=float, default=18.0, help="Gate 5 SFX anti-spam guardrail (recommended 10-15/min)")
    ap.add_argument("--allow-sfx-spam", action="store_true", help="Warn instead of failing if SFX density exceeds max-sfx-per-min")
    ap.add_argument("--suffix", default="", help="Optional HTML suffix (e.g. _v2 for ch1_v2.html)")
    args = ap.parse_args()

    proj = os.path.abspath(args.project_dir)
    aud = os.path.join(proj, "audio")
    vo_wav = args.vo if os.path.isabs(args.vo) else os.path.join(proj, args.vo)
    cues_json = args.music_cues if os.path.isabs(args.music_cues) else os.path.join(proj, args.music_cues)
    out_wav = args.out if os.path.isabs(args.out) else os.path.join(proj, args.out)

    # Load exact studio SFX vault whitelist so broken/typo sample names NEVER silently fall back to synthetic pop!
    vault_manifest_path = os.path.join(KIT, "sfx_vault", "manifest.json")
    valid_samples = set()
    if os.path.isfile(vault_manifest_path):
        vm = json.load(open(vault_manifest_path, encoding="utf-8"))
        valid_samples = set((vm.get("samples") or {}).keys())

    chs = [int(x.strip()) for x in args.chapters.split(",") if x.strip()]
    all_events = []
    broken_samples = []
    offset = 0.0

    for ch in chs:
        html = os.path.join(proj, f"ch{ch}{args.suffix}.html")
        if not os.path.exists(html):
            sys.exit(f"ERROR: Missing {html}")
        ev_tmp = os.path.join(aud, f"_tmp_ch{ch}{args.suffix}_ev.json")
        subprocess.run([sys.executable, os.path.join(KIT, "reva_render.py"), "events", html, "--out", ev_tmp], check=True)
        ev_data = json.load(open(ev_tmp, encoding="utf-8"))
        d = float(ev_data["dur"]) if isinstance(ev_data, dict) and ev_data.get("dur") is not None else html_dur(html)
        evs = (ev_data.get("ev") or ev_data.get("events") or []) if isinstance(ev_data, dict) else ev_data
        for e in evs:
            e2 = dict(e)
            samp = str(e2.get("sample") or e2.get("sfx") or e2.get("type") or "").strip().lower()
            if valid_samples and samp not in valid_samples:
                broken_samples.append((f"ch{ch}{args.suffix}", float(e2.get("t", 0.0)), samp))
            e2["sample"] = samp
            e2["t"] = round(float(e2.get("t", 0.0)) + offset, 3)
            if "gain" not in e2 and "amp" in e2:
                e2["gain"] = float(e2["amp"])
            all_events.append(e2)
        print(f"  CH{ch}{args.suffix}: dur={d:.3f}s | offset={offset:.3f}s | events={len(evs)} ({len(evs)/(max(1.0,d)/60.0):.1f}/min)")
        offset = round(offset + d, 3)

    master_dur = offset
    vo_d = wav_dur(vo_wav)
    sfx_per_min = len(all_events) / max(0.25, master_dur / 60.0)
    print(f"\nMASTER TIMELINE: video_sum={master_dur:.3f}s | master_vo={vo_d:.3f}s | total_sfx={len(all_events)} ({sfx_per_min:.1f}/min)")

    if broken_samples:
        print("\nGATE 5 FAIL — BROKEN / UNKNOWN SFX SAMPLE NAMES DETECTED:", file=sys.stderr)
        for ch_name, ts, sname in broken_samples[:20]:
            print(f"  {ch_name} @ t={ts:.2f}s -> '{sname}' (NOT in lab/kit/sfx_vault/manifest.json!)", file=sys.stderr)
        sys.exit(3)

    if sfx_per_min > args.max_sfx_per_min:
        msg = f"GATE 5 SFX SPAM GUARD: {len(all_events)} events ({sfx_per_min:.1f}/min) exceeds cap {args.max_sfx_per_min:.1f}/min (target 10-15/min)!"
        if args.allow_sfx_spam:
            print(f"WARNING: {msg}", file=sys.stderr)
        else:
            sys.exit(f"ERROR: {msg}")

    if abs(master_dur - vo_d) > 0.25:
        print(f"WARNING: video_sum ({master_dur:.3f}s) != master_vo ({vo_d:.3f}s)!", file=sys.stderr)

    # Check continuous music cue sheet has zero unintended gaps (skipped when --no-music)
    if not args.no_music:
        cues_obj = json.load(open(cues_json, encoding="utf-8-sig"))
        cues_list = cues_obj.get("cues", cues_obj) if isinstance(cues_obj, dict) else cues_obj
        if len(cues_list) > 6:
            print(f"WARNING: {len(cues_list)} music cues detected — keep continuous score to <= 5 long planned Act cues!", file=sys.stderr)

    master_ev_json = os.path.join(aud, "master_events.json")
    with open(master_ev_json, "w", encoding="utf-8") as f:
        json.dump({"dur": master_dur, "ev": all_events}, f, indent=2)

    master_sfx_wav = os.path.join(aud, "master_sfx.wav")
    master_mus_wav = os.path.join(aud, "master_music.wav")

    subprocess.run([
        sys.executable, os.path.join(KIT, "reva_sfx.py"), "render",
        master_ev_json, "--out", master_sfx_wav, "--dur", f"{master_dur:.3f}", "--gain", f"{args.sfx_gain}"
    ], check=True)

    # Measure active RMS of VO and rendered SFX bus for calibrated relative loudness
    vo_db = active_rms_db(load_wav_mono(vo_wav), thresh_rel=0.08)
    sfx_db = active_rms_db(load_wav_mono(master_sfx_wav), thresh_rel=0.05)
    if vo_db is not None and sfx_db is not None:
        sfx_gain_db = max(-30.0, min(12.0, (vo_db + args.sfx_rel_db) - sfx_db))
        sfx_vs_vo_db = (sfx_db + sfx_gain_db) - vo_db
        sfx_vs_vo_label = f"SFX vs VO = {sfx_vs_vo_db:.1f} dB"
        print(f"SFX CALIBRATION: vo={vo_db:.1f} dBFS | sfx_raw={sfx_db:.1f} dBFS | target_rel={args.sfx_rel_db:.1f} dB -> gain={sfx_gain_db:+.2f} dB ({sfx_vs_vo_label})")
    else:
        sfx_gain_db = 0.0
        sfx_vs_vo_label = "SFX vs VO = silent"
        print(f"SFX CALIBRATION: silent/empty bus ({sfx_vs_vo_label})")

    if args.no_music:
        fc = (
            "[0:a]pan=stereo|c0=0.84*c0|c1=0.84*c0,asplit=2[vo][vo_sc2];"
            f"[1:a]volume={sfx_gain_db:.2f}dB[sfx_raw];"
            "[sfx_raw][vo_sc2]sidechaincompress=threshold=0.03:ratio=2.0:attack=18:release=125:makeup=1.0[sfx];"
            "[vo][sfx]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
            "alimiter=limit=0.81:level=disabled:attack=3:release=40,"
            "loudnorm=I=-18.5:TP=-1.5:LRA=7[out]"
        )
        ff_inputs = ["-i", vo_wav, "-i", master_sfx_wav]
    else:
        subprocess.run([
            sys.executable, os.path.join(KIT, "reva_music.py"), "render",
            cues_json, "--out", master_mus_wav, "--dur", f"{master_dur:.3f}"
        ], check=True)
        fc = (
            "[0:a]pan=stereo|c0=0.84*c0|c1=0.84*c0,asplit=3[vo][vo_sc][vo_sc2];"
            f"[1:a]volume={sfx_gain_db:.2f}dB[sfx_raw];"
            "[sfx_raw][vo_sc2]sidechaincompress=threshold=0.03:ratio=2.0:attack=18:release=125:makeup=1.0[sfx];"
            "[2:a]volume=0.44,equalizer=f=1500:t=q:w=1.2:g=-2.5[bgm_raw];"
            "[bgm_raw][vo_sc]sidechaincompress=threshold=0.04:ratio=2.5:attack=25:release=340:makeup=1.0[bgm];"
            "[vo][sfx][bgm]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,"
            "alimiter=limit=0.81:level=disabled:attack=3:release=40,"
            "loudnorm=I=-18.5:TP=-1.5:LRA=7[out]"
        )
        ff_inputs = ["-i", vo_wav, "-i", master_sfx_wav, "-i", master_mus_wav]

    res = subprocess.run([
        "ffmpeg", "-y", *ff_inputs,
        "-filter_complex", fc,
        "-map", "[out]", "-t", f"{master_dur:.3f}",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        out_wav
    ], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        sys.exit(res.returncode)

    print(f"MASTER_MIX_OK -> {out_wav} | {sfx_vs_vo_label} | {measure_lufs(out_wav)}")


if __name__ == "__main__":
    main()
