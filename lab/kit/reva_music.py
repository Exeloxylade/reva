#!/usr/bin/env python3
"""reva_music.py — Multi-Mood CC0 / Public Domain Documentary Music Scorer for REVA.

Implements the stickman-finance-2d music logic across REVA Long-Form & Documentary workflows
(Shorts remain strictly NO MUSIC via `--no-music`):
  - Multi-mood act scoring (3–4 distinct ear-verified CC0 / Public Domain or CC-BY beds per episode)
  - Decodes .mp3, .wav, .ogg, .flac, .m4a cleanly via ffmpeg to 48 kHz stereo float
  - Resolves per-project `audio/music/` beds, explicit file paths, or `lab/kit/music_vault/`
  - Active-RMS normalizes every source bed to -20.0 dBFS before applying per-cue `db` (or `gain`)
  - Seamless equal-power loop crossfading (trims dead head/tail silence automatically)
  - First-class hard total silence drops (`silence_drops`: 0.3–1.5s dead silence before punchlines)
  - Smooth closing outro bloom (`outro_bloom` or per-cue `swell_start` / `swell_mult`)

Usage:
  python lab/kit/reva_music.py render cues.json --out music.wav --dur 112.0
  python lab/kit/reva_music.py list [--project projects/<slug>]
"""
import argparse
import json
import os
import subprocess
import wave
from pathlib import Path
import numpy as np

SR = 48000
VAULT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "music_vault")
AUDIO_EXTS = (".mp3", ".wav", ".ogg", ".flac", ".m4a")


def load_audio_stereo_48k(path):
    """Decode any audio format (.mp3/.wav/.ogg/.flac/.m4a) to float32 stereo 48 kHz."""
    p = str(path)
    if p.lower().endswith(".wav"):
        try:
            with wave.open(p, "rb") as wf:
                ch = wf.getnchannels()
                sr = wf.getframerate()
                sw = wf.getsampwidth()
                if sw == 2:
                    raw = wf.readframes(wf.getnframes())
                    arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
                    arr = arr.reshape(-1, ch)[:, :2] if ch >= 2 else np.stack([arr, arr], axis=1)
                    if sr != SR and len(arr) > 1:
                        n_out = max(1, int(round(len(arr) * SR / float(sr))))
                        xs = np.linspace(0, len(arr) - 1, n_out, dtype=np.float32)
                        arr = np.stack([np.interp(xs, np.arange(len(arr)), arr[:, c]) for c in (0, 1)], axis=1).astype(np.float32)
                    return arr
        except Exception:
            pass
    cmd = [
        "ffmpeg", "-hide_banner", "-v", "error", "-i", p,
        "-f", "s16le", "-acodec", "pcm_s16le", "-ar", str(SR), "-ac", "2", "-"
    ]
    raw = subprocess.check_output(cmd)
    if not raw:
        return np.zeros((SR, 2), dtype=np.float32)
    return np.frombuffer(raw, dtype="<i2").astype(np.float32).reshape(-1, 2) / 32768.0


def rms_norm(arr, target_dbfs=-20.0):
    """Normalize stereo audio by its active (non-silent) RMS to target_dbfs."""
    if len(arr) == 0:
        return arr
    active = arr[np.max(np.abs(arr), axis=1) > 0.005]
    if len(active) < 64:
        active = arr
    cur = float(np.sqrt(np.mean(active * active)))
    if cur < 1e-7:
        return arr
    target = 10.0 ** (target_dbfs / 20.0)
    return (arr * (target / cur)).astype(np.float32)


def save_wav(path, buf):
    pcm = (np.clip(buf, -0.999, 0.999) * 32767.0).astype("<i2")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def resolve_track_path(cue, cues_dir):
    """Resolve a cue's track path from explicit `file`/`path`, `<cues_dir>/music/`, or `lab/kit/music_vault/`."""
    raw_ref = str(cue.get("file") or cue.get("path") or cue.get("bed") or cue.get("track") or "").strip()
    if not raw_ref or raw_ref.lower() in ("none", "silence", "drop"):
        return None

    cues_dir_p = Path(cues_dir).resolve()
    proj_dir_p = cues_dir_p.parent if cues_dir_p.name.lower() == "audio" else cues_dir_p
    ref_p = Path(raw_ref)

    candidates = []
    if ref_p.is_absolute():
        candidates.append(ref_p)
    else:
        candidates.append(cues_dir_p / ref_p)
        candidates.append(proj_dir_p / ref_p)
        candidates.append(cues_dir_p / "music" / ref_p)
        candidates.append(Path(VAULT_DIR) / ref_p)
        if not ref_p.suffix:
            for ext in AUDIO_EXTS:
                candidates.append(cues_dir_p / "music" / f"{raw_ref}{ext}")
                candidates.append(cues_dir_p / f"{raw_ref}{ext}")
                candidates.append(Path(VAULT_DIR) / f"{raw_ref}{ext}")

    for cand in candidates:
        if cand.is_file():
            return str(cand.resolve())

    raise FileNotFoundError(
        f"Music track '{raw_ref}' not found in {cues_dir_p / 'music'} or {VAULT_DIR}. "
        "Source ear-verified CC0 / Public Domain tracks into projects/<slug>/audio/music/ (never Suno)."
    )


def loop_fill(src, n, offset_s=0.0, loop_xfade=1.5):
    if len(src) == 0 or n <= 0:
        return np.zeros((max(0, n), 2), dtype=np.float32)
    off = int(round(offset_s * SR)) % len(src)
    amp = np.max(np.abs(src), axis=1)
    active = np.where(amp > 0.005)[0]
    a0, a1 = (int(active[0]), int(active[-1]) + 1) if len(active) else (0, len(src))
    xf = min(int(round(loop_xfade * SR)), len(src) // 4)
    if (a1 - a0) < max(SR * 5, xf * 3):
        a0, a1 = 0, len(src)
    body = src[a0:a1]

    seg = np.zeros((n, 2), dtype=np.float32)
    first = src[off:a1] if off < a1 else body
    take = min(n, len(first))
    seg[:take] = first[:take]
    pos = take
    while pos < n:
        ov = min(xf, pos, len(body) // 2)
        if ov > 1:
            ang = np.linspace(0.0, np.pi * 0.5, ov, dtype=np.float32)[:, None]
            seg[pos - ov:pos] = seg[pos - ov:pos] * np.cos(ang) + body[:ov] * np.sin(ang)
        rem = body[ov:]
        if len(rem) == 0:
            rem = body
        take = min(n - pos, len(rem))
        seg[pos:pos + take] = rem[:take]
        pos += take
    return seg


def apply_silence_drops(buf, drops):
    """Carve crisp 100% total-silence pockets (stickman-finance-2d comedic/dramatic hard drops)."""
    n_total = len(buf)
    count = 0
    for d in drops or []:
        t0 = max(0.0, float(d.get("start", d.get("t0", 0.0))))
        t1 = min(n_total / float(SR), float(d.get("end", d.get("t1", 0.0))))
        if t1 <= t0:
            continue
        fo_s = max(0.01, float(d.get("fade_out", 0.04)))
        fi_s = max(0.01, float(d.get("fade_in", 0.18)))
        s0 = int(round(t0 * SR))
        s1 = int(round(t1 * SR))
        fo = min(int(round(fo_s * SR)), s0)
        fi = min(int(round(fi_s * SR)), n_total - s1)
        if fo > 1:
            buf[s0 - fo:s0] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
        buf[s0:s1] = 0.0
        if fi > 1:
            buf[s1:s1 + fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
        count += 1
    return count


def render_cues(cues_path, out_wav, dur_override=None):
    cues_dir = os.path.dirname(os.path.abspath(cues_path))
    with open(cues_path, encoding="utf-8-sig") as f:
        data = json.load(f)
    cues = data["cues"] if isinstance(data, dict) else data
    silence_drops = list(data.get("silence_drops") or []) if isinstance(data, dict) else []
    outro_bloom = (data.get("outro_bloom") or None) if isinstance(data, dict) else None
    normalize_beds = bool(data.get("normalize_beds", True)) if isinstance(data, dict) else True

    dur = float(
        dur_override
        or (data.get("dur") if isinstance(data, dict) else None)
        or max((float(c.get("end", c.get("t1", 0.0))) for c in cues), default=10.0)
    )
    n_total = max(1, int(round(dur * SR)))
    buf = np.zeros((n_total, 2), dtype=np.float32)
    cache = {}
    used_beds = []

    for c in cues:
        bed_raw = str(c.get("bed", c.get("track", ""))).strip().lower()
        if bed_raw in ("silence", "drop", "hard_drop"):
            silence_drops.append(c)
            continue
        track_path = resolve_track_path(c, cues_dir)
        if not track_path:
            continue
        if track_path not in cache:
            arr = load_audio_stereo_48k(track_path)
            cache[track_path] = rms_norm(arr, -20.0) if normalize_beds else arr
            used_beds.append(os.path.basename(track_path))
        src = cache[track_path]

        t0 = max(0.0, float(c.get("start", c.get("t0", 0.0))))
        t1 = min(dur, float(c.get("end", c.get("t1", 0.0))))
        if t1 <= t0:
            continue
        s0 = int(round(t0 * SR))
        s1 = min(n_total, int(round(t1 * SR)))
        n = s1 - s0
        if n <= 0:
            continue

        offset_s = float(c.get("offset", c.get("offset_s", 0.0)))
        xfade_sec = float(c.get("loop_xfade", 1.5))
        seg = loop_fill(src, n, offset_s=offset_s, loop_xfade=xfade_sec)

        fi = min(int(round(float(c.get("fade_in", 0.25)) * SR)), n // 2)
        fo = min(int(round(float(c.get("fade_out", 0.35)) * SR)), n // 2)
        if fi > 1:
            seg[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
        if fo > 1:
            seg[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]

        # Optional per-cue swell (e.g., solo piano bloom in closing seconds)
        if c.get("swell_start") is not None:
            sw_t = float(c["swell_start"]) - t0
            sw_m = float(c.get("swell_mult", 1.38))
            sw_i = max(0, min(n - 1, int(round(sw_t * SR))))
            if sw_i < n - 1:
                seg[sw_i:] *= np.linspace(1.0, sw_m, n - sw_i, dtype=np.float32)[:, None]

        # Stickman-finance-2d `db` targeting (reference -20 dBFS -> default -30.5 dBFS) or legacy `gain`
        if c.get("db") is not None:
            scale = 10.0 ** ((float(c["db"]) - (-20.0)) / 20.0)
        else:
            gain = float(c.get("gain", c.get("vol", 1.0)))
            scale = gain * (10.0 ** ((-30.5 - (-20.0)) / 20.0))
        buf[s0:s1] += seg * scale

    drop_count = apply_silence_drops(buf, silence_drops)

    # Optional global outro bloom swell after narration finishes
    if isinstance(outro_bloom, dict) and outro_bloom.get("start") is not None:
        sw_i = max(0, min(n_total - 1, int(round(float(outro_bloom["start"]) * SR))))
        sw_m = float(outro_bloom.get("mult", 1.38))
        if sw_i < n_total - 1:
            buf[sw_i:] *= np.linspace(1.0, sw_m, n_total - sw_i, dtype=np.float32)[:, None]
        tail_fo = min(int(round(float(outro_bloom.get("fade_out", 1.1)) * SR)), n_total - sw_i)
        if tail_fo > 1:
            buf[-tail_fo:] *= np.linspace(1.0, 0.0, tail_fo, dtype=np.float32)[:, None]

    save_wav(out_wav, buf)
    peak = float(np.abs(buf).max()) if len(buf) else 0.0
    return {
        "out_wav": os.path.abspath(out_wav),
        "dur": round(dur, 3),
        "cues": len(cues),
        "unique_beds": used_beds,
        "silence_drops": drop_count,
        "peak": round(peak, 4),
    }


def main():
    ap = argparse.ArgumentParser(prog="reva_music")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("cues_json")
    r.add_argument("--out", required=True)
    r.add_argument("--dur", type=float)
    ls = sub.add_parser("list")
    ls.add_argument("--project", default="", help="Optional project folder to also list audio/music/ tracks")
    a = ap.parse_args()
    if a.cmd == "list":
        m_path = os.path.join(VAULT_DIR, "manifest.json")
        tracks = {}
        if os.path.isfile(m_path):
            with open(m_path, encoding="utf-8") as f:
                tracks = json.load(f).get("tracks") or {}
        print("=== Global Music Vault (lab/kit/music_vault/) ===")
        if tracks:
            for k, v in tracks.items():
                print(f"  {k:16s} ({v.get('dur', 0):5.1f}s) -> {v.get('title', k)} — {v.get('creator', '?')} [{v.get('license', '?')}]")
        else:
            print("  (empty — source 3-4 ear-verified CC0 / Public Domain beds per episode into projects/<slug>/audio/music/)")
        if a.project:
            mdir = Path(a.project) / "audio" / "music"
            print(f"\n=== Project Music Beds ({mdir}) ===")
            if mdir.is_dir():
                found = [p for p in sorted(mdir.iterdir()) if p.is_file() and p.suffix.lower() in AUDIO_EXTS]
                for p in found:
                    print(f"  {p.stem:20s} -> {p.name} ({p.stat().st_size // 1024} KB)")
                if not found:
                    print("  (none yet)")
            else:
                print("  (directory not created yet)")
        return
    res = render_cues(a.cues_json, a.out, dur_override=a.dur)
    print(
        f"music rendered {res['cues']} cue(s), {len(res['unique_beds'])} bed(s), "
        f"{res['silence_drops']} silence drop(s) ({res['dur']}s, peak={res['peak']}) -> {res['out_wav']}"
    )


if __name__ == "__main__":
    main()
