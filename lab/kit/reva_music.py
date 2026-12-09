#!/usr/bin/env python3
"""reva_music.py — Dynamic multi-bed documentary music scorer for REVA.

Renders a clean 48kHz stereo music bed WAV from a JSON cue sheet referencing
curated CC-BY tracks in `lab/kit/music_vault/`, with smooth fade-ins, crossfades,
and surgical hard silence drops for comedic/dramatic punchlines.

Usage:
  python lab/kit/reva_music.py render cues.json --out music.wav --dur 112.0
  python lab/kit/reva_music.py list
"""
import argparse
import json
import os
import wave
import numpy as np

SR = 48000
VAULT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "music_vault")


def load_wav(path):
    with wave.open(path, "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    arr = arr.reshape(-1, 2) if ch == 2 else np.stack([arr, arr], axis=1)
    if sr != SR and len(arr) > 1:
        n_out = max(1, int(round(len(arr) * SR / float(sr))))
        xs = np.linspace(0, len(arr) - 1, n_out, dtype=np.float32)
        arr = np.stack([np.interp(xs, np.arange(len(arr)), arr[:, c]) for c in (0, 1)], axis=1).astype(np.float32)
    return arr


def save_wav(path, buf):
    pcm = (np.clip(buf, -0.999, 0.999) * 32767.0).astype("<i2")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def render_cues(cues_path, out_wav, dur_override=None):
    data = json.load(open(cues_path, encoding="utf-8-sig"))
    cues = data["cues"] if isinstance(data, dict) else data
    dur = float(dur_override or (data.get("dur") if isinstance(data, dict) else None) or max((float(c.get("end", c.get("t1", 0.0))) for c in cues), default=10.0))
    buf = np.zeros((int(round(dur * SR)), 2), dtype=np.float32)
    cache = {}

    for c in cues:
        bed = str(c.get("bed", c.get("track", ""))).strip().lower()
        if not bed or bed in ("none", "silence"):
            continue
        if bed not in cache:
            p = os.path.join(VAULT_DIR, f"{bed}.wav")
            if not os.path.isfile(p):
                raise FileNotFoundError(f"Music bed not found in vault: {p}")
            cache[bed] = load_wav(p)
        src = cache[bed]

        t0 = max(0.0, float(c.get("start", c.get("t0", 0.0))))
        t1 = min(dur, float(c.get("end", c.get("t1", 0.0))))
        if t1 <= t0:
            continue
        s0 = int(round(t0 * SR))
        s1 = int(round(t1 * SR))
        n = s1 - s0

        offset_s = int(round(float(c.get("offset", 0.0)) * SR)) % len(src)
        # Trim quiet silent head/tail on wraps and apply smooth equal-power crossfade looping!
        xfade_sec = float(c.get("loop_xfade", 4.0))
        xfade = min(int(round(xfade_sec * SR)), len(src) // 4)
        # Find active audio bounds (> -46 dBFS) so loop wraps never hit dead silence
        amp = np.max(np.abs(src), axis=1)
        active = np.where(amp > 0.005)[0]
        loop_start = int(active[0]) if len(active) else 0
        loop_end = int(active[-1]) + 1 if len(active) else len(src)
        if loop_end - loop_start < max(SR * 10, xfade * 3):
            loop_start, loop_end = 0, len(src)
        loop_body = src[loop_start:loop_end]

        seg = np.zeros((n, 2), dtype=np.float32)
        first_chunk = src[offset_s:loop_end]
        take0 = min(n, len(first_chunk))
        seg[:take0] = first_chunk[:take0]
        pos = take0
        while pos < n:
            ov = min(xfade, pos, len(loop_body) // 2)
            # Smooth equal-power crossfade into the next seamless repeat
            if ov > 1:
                ang = np.linspace(0.0, np.pi * 0.5, ov, dtype=np.float32)[:, None]
                seg[pos - ov:pos] = seg[pos - ov:pos] * np.cos(ang) + loop_body[:ov] * np.sin(ang)
            rem_body = loop_body[ov:]
            take = min(n - pos, len(rem_body))
            seg[pos:pos + take] = rem_body[:take]
            pos += take

        fi = min(int(round(float(c.get("fade_in", 0.45)) * SR)), n)
        fo = min(int(round(float(c.get("fade_out", 0.45)) * SR)), n)
        if fi > 1:
            seg[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
        if fo > 1:
            seg[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]

        gain = float(c.get("gain", c.get("vol", 1.0)))
        buf[s0:s1] += seg * gain

    save_wav(out_wav, buf)
    peak = float(np.abs(buf).max()) if len(buf) else 0.0
    return {"out_wav": os.path.abspath(out_wav), "dur": round(dur, 3), "cues": len(cues), "peak": round(peak, 4)}


def main():
    ap = argparse.ArgumentParser(prog="reva_music")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("cues_json")
    r.add_argument("--out", required=True)
    r.add_argument("--dur", type=float)
    sub.add_parser("list")
    a = ap.parse_args()
    if a.cmd == "list":
        m = json.load(open(os.path.join(VAULT_DIR, "manifest.json"), encoding="utf-8"))
        for k, v in m["tracks"].items():
            print(f"  {k:16s} ({v['dur']:5.1f}s) -> {v['title']} — {v['creator']} [{v['license']}]")
        return
    res = render_cues(a.cues_json, a.out, dur_override=a.dur)
    print(f"music rendered {res['cues']} cue(s) ({res['dur']}s, peak={res['peak']}) -> {res['out_wav']}")


if __name__ == "__main__":
    main()
