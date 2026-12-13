#!/usr/bin/env python3
"""
wp_master_mix.py — Continuous Master Audio Engine for Weird Protocol Finance Channel
(Weird Protocol Long 16:9 & Short 9:16).

Eliminates ALL chapter audio seams forever:
  1. Uses ONE continuous uncut 48kHz Master VO WAV (`audio/master_vo.wav`)
  2. Extracts `window.EV` from all visual chapters (`ch1..chN`), shifts timestamps
     by exact global chapter offsets, and renders ONE continuous Master SFX stem
     from the EQ'd `lab/kit/sfx_vault/` library (supports `sample`, `sfx`, or `type`)
  3. For Long 16:9 / Documentary: renders ONE continuous Multi-Mood CC0 / Public Domain Score
     from `audio/master_music_cues.json` using the `stickman-finance-2d` music logic (3-4 ear-verified
     mood beds matched to story acts, hard total silence drops before punchlines, gentle outro bloom,
     calibrated steady active music RMS `-18.5 dB` vs active VO with ZERO ducking — skipped with `--no-music` for Shorts!)
  4. Auto-calibrates active SFX RMS relative to active VO (`--sfx-rel-db`, default `-7.0 dB`
     Long / `-9.5 dB` Short) with ZERO ducking (`no sidechaincompress`) so meme & comedy SFX stay LOUD,
     and masters in ONE single broadcast pass targeting -18.5 LUFS and <= -1.5 dBTP!

Usage:
  Long:  python lab/kit/wp_master_mix.py projects/<slug> --chapters 1,2,3,4,5,6 --out audio/master_mix.wav
  Short: python lab/kit/wp_master_mix.py projects/<slug> --chapters 1 --no-music --sfx-rel-db -9.5 --out audio/master_mix.wav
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
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import style_registry as SR  # noqa: E402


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
    ap = argparse.ArgumentParser(description="REVA Profile-Driven Continuous Master Audio Mixer (Zero Chapter Seams)")
    ap.add_argument("project_dir", help="Episode project directory")
    ap.add_argument("--chapters", required=True, help="Comma-separated chapter numbers (e.g. 1,2,3,4,5,6,7)")
    ap.add_argument("--style", default=None, help="Optional style profile override (defaults to project.json)")
    ap.add_argument("--vo", default="audio/master_vo.wav", help="Uncut continuous Master VO WAV")
    ap.add_argument("--music-cues", default="audio/master_music_cues.json", help="Continuous Master Music cue sheet")
    ap.add_argument("--no-music", action="store_true", help="Skip music cue sheet & render (auto-enforced when style.json has allow_music=false)")
    ap.add_argument("--out", default="audio/master_mix.wav", help="Output Master Mix WAV")
    ap.add_argument("--sfx-gain", type=float, default=0.92)
    ap.add_argument("--sfx-rel-db", type=float, default=None, help="Target active SFX bus RMS relative to VO in dB (defaults to style.json)")
    ap.add_argument("--music-rel-db", type=float, default=None, help="Target active Music bus RMS relative to VO in dB (defaults to style.json)")
    ap.add_argument("--ducking", dest="ducking", action="store_true", default=None, help="Enable sidechain speech ducking (defaults to style.json)")
    ap.add_argument("--no-ducking", dest="ducking", action="store_false", help="Disable sidechain speech ducking (defaults to style.json)")
    ap.add_argument("--preview-mp3", action="store_true", help="Also export lightweight 128k audio/master_preview.mp3 for direct ear verification")
    ap.add_argument("--max-sfx-per-min", type=float, default=None, help="Gate 5 SFX density cap (defaults to style.json)")
    ap.add_argument("--allow-sfx-spam", action="store_true", help="Warn instead of failing if SFX density exceeds max-sfx-per-min")
    ap.add_argument("--allow-cross-style", action="store_true", help="Warn instead of failing if SFX violates style.json allow_meme_sfx boundary")
    ap.add_argument("--suffix", default="", help="Optional HTML suffix (e.g. _v2 for ch1_v2.html)")
    args = ap.parse_args()

    proj = os.path.abspath(args.project_dir)
    _lock, profile, prof_src = SR.resolve_project_style(proj, explicit_style=args.style)
    audio_cfg = profile.get("audio") or {}
    style_id = profile.get("id") or "weird-protocol"
    allow_music = bool(audio_cfg.get("allow_music", True))
    if not allow_music and not args.no_music:
        print(f"STYLE PROFILE [{style_id}]: allow_music=false -> auto-enforcing --no-music.")
        args.no_music = True
    if args.sfx_rel_db is None:
        args.sfx_rel_db = float(audio_cfg.get("sfx_rel_db", -7.0))
    if args.music_rel_db is None:
        raw_m = audio_cfg.get("music_rel_db")
        args.music_rel_db = float(-18.5 if raw_m is None else raw_m)
    if args.max_sfx_per_min is None:
        args.max_sfx_per_min = float(audio_cfg.get("max_sfx_per_min", 65.0))
    use_ducking = bool(audio_cfg.get("ducking", False)) if args.ducking is None else bool(args.ducking)
    ducking_db = abs(float(audio_cfg.get("ducking_db", -4.2)))
    lufs_target = float(audio_cfg.get("lufs_target", -18.5))
    allow_meme_sfx = bool(audio_cfg.get("allow_meme_sfx", True))
    max_click_ratio = float(audio_cfg.get("max_ui_click_ratio", 0.25))
    print(f"STYLE MIX PROFILE [{style_id} via {prof_src}]: music={'OFF' if args.no_music else f'{args.music_rel_db:.1f} dB'} | sfx={args.sfx_rel_db:.1f} dB | ducking={'ON' if use_ducking else 'OFF'} | meme_sfx={'ALLOW' if allow_meme_sfx else 'FORBID'} | lufs={lufs_target:.1f}")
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
    meme_samples = SR.MEME_SFX_SAMPLES | {"anvil_drop", "glass_crack"}
    strict_meme_samples = SR.MEME_SFX_SAMPLES
    meme_cnt = sum(1 for e in all_events if e.get("sample") in meme_samples)
    strict_meme_hits = sorted({e.get("sample") for e in all_events if e.get("sample") in strict_meme_samples})
    click_cnt = sum(1 for e in all_events if e.get("sample") in ("ui_click", "mouse_click"))
    print(f"\nMASTER TIMELINE: video_sum={master_dur:.3f}s | master_vo={vo_d:.3f}s | total_sfx={len(all_events)} ({sfx_per_min:.1f}/min)")
    print(f"SFX FUN TELEMETRY: meme/comedy/impact={meme_cnt} ({100.0*meme_cnt/max(1,len(all_events)):.0f}%) | ui/mouse_clicks={click_cnt} ({100.0*click_cnt/max(1,len(all_events)):.0f}%)")
    if not allow_meme_sfx and strict_meme_hits:
        msg = f"STYLE BOUNDARY FAIL [{style_id}]: allow_meme_sfx=false, but found meme SFX {strict_meme_hits}. Remove leaked meme SFX or pass --allow-cross-style."
        if args.allow_cross_style:
            print(f"  [WARN] {msg}", file=sys.stderr)
        else:
            sys.exit(f"ERROR: {msg}")
    if len(all_events) >= 20 and click_cnt / len(all_events) > max_click_ratio:
        print(f"  [WARN] High ui_click filler ratio (>{max_click_ratio:.0%}) for style '{style_id}'!")

    if broken_samples:
        print("\nGATE 5 FAIL — BROKEN / UNKNOWN SFX SAMPLE NAMES DETECTED:", file=sys.stderr)
        for ch_name, ts, sname in broken_samples[:20]:
            print(f"  {ch_name} @ t={ts:.2f}s -> '{sname}' (NOT in lab/kit/sfx_vault/manifest.json!)", file=sys.stderr)
        sys.exit(3)

    if sfx_per_min > args.max_sfx_per_min:
        msg = f"GATE 5 SFX SPAM GUARD: {len(all_events)} events ({sfx_per_min:.1f}/min) exceeds cap {args.max_sfx_per_min:.1f}/min (Long target 28-42/min; Short target 8-12/min)!"
        if args.allow_sfx_spam:
            print(f"WARNING: {msg}", file=sys.stderr)
        else:
            sys.exit(f"ERROR: {msg}")

    if abs(master_dur - vo_d) > 0.25:
        print(f"WARNING: video_sum ({master_dur:.3f}s) != master_vo ({vo_d:.3f}s)!", file=sys.stderr)

    # Validate multi-mood CC0 music cue sheet when music is enabled (skipped for Shorts via --no-music)
    if not args.no_music:
        if not os.path.isfile(cues_json):
            sys.exit(
                f"ERROR: Missing music cue sheet {cues_json}. "
                "Source 3-4 ear-verified CC0/Openverse mood beds into audio/music/ and write audio/master_music_cues.json "
                "(stickman-finance-2d multi-mood score + hard silence drops), or pass --no-music for Shorts."
            )
        cues_obj = json.load(open(cues_json, encoding="utf-8-sig"))
        cues_list = cues_obj.get("cues", cues_obj) if isinstance(cues_obj, dict) else cues_obj
        drops_list = (cues_obj.get("silence_drops") or []) if isinstance(cues_obj, dict) else []
        uniq_beds = {str(c.get("file") or c.get("path") or c.get("bed") or c.get("track") or "").strip().lower()
                     for c in cues_list if isinstance(c, dict)} - {"", "none", "silence", "drop", "hard_drop"}
        print(f"MUSIC PLAN (stickman-finance-2d multi-mood): {len(cues_list)} cue(s), {len(uniq_beds)} mood bed(s), {len(drops_list)} explicit silence drop(s)")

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
        if use_ducking:
            ratio = max(1.5, min(6.0, 1.0 + ducking_db * 0.45))
            fc = (
                "[0:a]pan=stereo|c0=0.84*c0|c1=0.84*c0,asplit=2[vo][vo_sc];"
                f"[1:a]volume={sfx_gain_db:.2f}dB[sfx_raw];"
                f"[sfx_raw][vo_sc]sidechaincompress=threshold=0.04:ratio={ratio:.2f}:attack=12:release=180[sfx];"
                "[vo][sfx]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0,"
                "alimiter=limit=0.72:level=disabled:attack=2:release=40,"
                f"loudnorm=I={lufs_target:.1f}:TP=-2.0:LRA=8[out]"
            )
        else:
            fc = (
                "[0:a]pan=stereo|c0=0.84*c0|c1=0.84*c0[vo];"
                f"[1:a]volume={sfx_gain_db:.2f}dB[sfx];"
                "[vo][sfx]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0,"
                "alimiter=limit=0.72:level=disabled:attack=2:release=40,"
                f"loudnorm=I={lufs_target:.1f}:TP=-2.0:LRA=8[out]"
            )
        ff_inputs = ["-i", vo_wav, "-i", master_sfx_wav]
    else:
        subprocess.run([
            sys.executable, os.path.join(KIT, "reva_music.py"), "render",
            cues_json, "--out", master_mus_wav, "--dur", f"{master_dur:.3f}"
        ], check=True)
        mus_db = active_rms_db(load_wav_mono(master_mus_wav), thresh_rel=0.08)
        if vo_db is not None and mus_db is not None:
            mus_gain_db = max(-28.0, min(18.0, (vo_db + args.music_rel_db) - mus_db))
            mus_vs_vo_db = (mus_db + mus_gain_db) - vo_db
            print(f"MUSIC CALIBRATION: vo={vo_db:.1f} dBFS | mus_raw={mus_db:.1f} dBFS | target_rel={args.music_rel_db:.1f} dB -> gain={mus_gain_db:+.2f} dB (Music vs VO = {mus_vs_vo_db:.1f} dB, ducking={'ON' if use_ducking else 'OFF'})")
        else:
            mus_gain_db = 0.0
            print("MUSIC CALIBRATION: silent/empty music bus")
        if use_ducking:
            ratio = max(1.5, min(6.0, 1.0 + ducking_db * 0.45))
            fc = (
                "[0:a]pan=stereo|c0=0.84*c0|c1=0.84*c0,asplit=2[vo][vo_sc];"
                f"[1:a]volume={sfx_gain_db:.2f}dB[sfx];"
                f"[2:a]volume={mus_gain_db:.2f}dB,equalizer=f=1500:t=q:w=1.2:g=-2.5[bgm_raw];"
                f"[bgm_raw][vo_sc]sidechaincompress=threshold=0.04:ratio={ratio:.2f}:attack=20:release=260[bgm];"
                "[vo][sfx][bgm]amix=inputs=3:duration=longest:dropout_transition=0:normalize=0,"
                "alimiter=limit=0.72:level=disabled:attack=2:release=40,"
                f"loudnorm=I={lufs_target:.1f}:TP=-2.0:LRA=9[out]"
            )
        else:
            fc = (
                "[0:a]pan=stereo|c0=0.84*c0|c1=0.84*c0[vo];"
                f"[1:a]volume={sfx_gain_db:.2f}dB[sfx];"
                f"[2:a]volume={mus_gain_db:.2f}dB,equalizer=f=1500:t=q:w=1.2:g=-2.5[bgm];"
                "[vo][sfx][bgm]amix=inputs=3:duration=longest:dropout_transition=0:normalize=0,"
                "alimiter=limit=0.72:level=disabled:attack=2:release=40,"
                f"loudnorm=I={lufs_target:.1f}:TP=-2.0:LRA=9[out]"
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

    if args.preview_mp3:
        prev_mp3 = os.path.join(aud, "master_preview.mp3")
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-v", "error",
            "-i", out_wav, "-b:a", "128k", prev_mp3
        ], check=False)
        if os.path.isfile(prev_mp3):
            print(f"PREVIEW_MP3 -> {prev_mp3} (verify by ear with read_file)")

    print(f"MASTER_MIX_OK -> {out_wav} | {sfx_vs_vo_label} | {measure_lufs(out_wav)}")


if __name__ == "__main__":
    main()
