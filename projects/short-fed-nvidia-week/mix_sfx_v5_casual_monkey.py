#!/usr/bin/env python3
"""
mix_sfx_v5_casual_monkey.py — Ultra-Clean Casual Finance x Monkey Explains Audio Mix (56.000s).

Follows exact Casual Finance (dry crisp voice) + Monkey Explains (tiny warm 500-700 Hz cartoon pops) DNA:
  - ZERO cinema booms, ZERO glass crashes, ZERO dramatic trailer SFX, ZERO background music!
  - ONLY 9 light, playful, warm micro-SFX (pop_clean, bubble_pop, paper_rustle, wood_knock, swish, cash_chime)
  - 4th-order warm LPF (1,450-1,850 Hz) + -5.5 dB @ 2.2 kHz voice pocket + -5.0 dB speech ducking
  - Active SFX tucked softly -20 to -23 dB below narration (effortless, witty, human).
"""
import json
import math
import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SFX_DIR = ROOT / "lab" / "kit" / "sfx_vault" / "raw"
MANIFEST = json.loads((SFX_DIR.parent / "manifest.json").read_text(encoding="utf-8"))["samples"]

VO_PATH = Path(__file__).resolve().parent / "audio" / "v4_vo.wav"
OUT_TMP = Path(__file__).resolve().parent / "audio" / "v5_mix_raw.wav"
OUT_MIX = Path(__file__).resolve().parent / "audio" / "v5_mix_casual_monkey.wav"

V5_EVENTS = [
    {"t": 1.22,  "sfx": "pop_clean",    "rel_db": -20.5, "dur": 0.16, "lpf": 1650.0, "note": "$65B doodle pop"},
    {"t": 4.55,  "sfx": "wood_knock",   "rel_db": -19.5, "dur": 0.18, "lpf": 1500.0, "note": "-42% crayon crash bonk"},
    {"t": 6.72,  "sfx": "bubble_pop",   "rel_db": -20.0, "dur": 0.16, "lpf": 1650.0, "note": "Deadpan Cat cut pop"},
    {"t": 9.80,  "sfx": "paper_rustle", "rel_db": -21.5, "dur": 0.28, "lpf": 1800.0, "note": "Real SEC NT 10-Q slides in"},
    {"t": 15.53, "sfx": "wood_knock",   "rel_db": -19.5, "dur": 0.18, "lpf": 1550.0, "note": "LATE! rubber stamp"},
    {"t": 23.45, "sfx": "wood_knock",   "rel_db": -18.5, "dur": 0.24, "lpf": 1400.0, "note": "Cartoon shop shutter drops"},
    {"t": 27.20, "sfx": "paper_swipe",  "rel_db": -21.5, "dur": 0.24, "lpf": 1750.0, "note": "12 calendar pages rip"},
    {"t": 34.40, "sfx": "swish",        "rel_db": -21.0, "dur": 0.22, "lpf": 1600.0, "note": "Cartoon AI car skid"},
    {"t": 44.22, "sfx": "cash_chime",   "rel_db": -20.0, "dur": 0.28, "lpf": 1950.0, "note": "Winner #1 Cash Kings crown"},
]


def load_stereo_48k(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        sr, ch, sw = wf.getframerate(), wf.getnchannels(), wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return np.stack([arr, arr], axis=1) if ch == 1 else arr.reshape(-1, ch)[:, :2]


def active_rms(sig: np.ndarray, thresh_rel=0.08) -> float:
    mono = 0.5 * (sig[:, 0] + sig[:, 1])
    pk = float(np.max(np.abs(mono))) + 1e-9
    act = mono[np.abs(mono) >= pk * thresh_rel]
    if len(act) < 64:
        act = mono
    return float(np.sqrt(np.mean(act * act))) + 1e-9


def sculpt_fft(seg: np.ndarray, sr: int, lpf_hz: float) -> np.ndarray:
    n = len(seg)
    nfft = 1 << (n - 1).bit_length()
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    hp = 1.0 / np.sqrt(1.0 + (55.0 / np.maximum(freqs, 1.0)) ** 6)
    hp[0] = 0.0
    lp = 1.0 / np.sqrt(1.0 + (freqs / max(lpf_hz, 200.0)) ** 8)
    bell = np.exp(-0.5 * ((freqs - 2200.0) / (2000.0 * 0.65)) ** 2)
    dip = 10.0 ** ((-5.5 * bell) / 20.0)
    H = (hp * lp * dip).astype(np.float32)
    out = np.zeros_like(seg)
    for c in range(2):
        out[:, c] = np.fft.irfft(np.fft.rfft(seg[:, c], n=nfft) * H, n=nfft)[:n]
    return out


def trim_shape(seg: np.ndarray, sr: int, dur: float) -> np.ndarray:
    mono = 0.5 * (seg[:, 0] + seg[:, 1])
    pk = float(np.max(np.abs(mono))) + 1e-9
    idx = np.where(np.abs(mono) >= pk * 0.035)[0]
    s0 = max(0, int(idx[0]) - int(sr * 0.004)) if len(idx) else 0
    seg = seg[s0 : s0 + int(round(dur * sr))].copy()
    if len(seg) < 64:
        return seg
    att = min(int(sr * 0.005), len(seg) // 4)
    if att > 1:
        seg[:att] *= (0.5 - 0.5 * np.cos(np.linspace(0, math.pi, att, dtype=np.float32)))[:, None]
    fade = min(max(int(sr * 0.04), int(len(seg) * 0.42)), len(seg) - att)
    if fade > 1:
        u = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        seg[-fade:] *= ((0.5 + 0.5 * np.cos(u * math.pi)) ** 1.35)[:, None]
    return seg


def vo_duck(vo: np.ndarray, sr: int, max_duck_db=-5.0) -> np.ndarray:
    mono = np.abs(0.5 * (vo[:, 0] + vo[:, 1]))
    hop = int(sr * 0.01)
    n_h = (len(mono) + hop - 1) // hop
    env = np.array([math.sqrt(float(np.mean(mono[i*hop:(i+1)*hop]**2))) for i in range(n_h)], dtype=np.float32)
    sm = np.zeros_like(env)
    cur = 0.0
    aa, ar = 1.0 - math.exp(-0.01 / 0.018), 1.0 - math.exp(-0.01 / 0.12)
    for i, v in enumerate(env):
        cur += (aa if v > cur else ar) * (v - cur)
        sm[i] = cur
    act = np.clip((sm - 0.014) / 0.068, 0.0, 1.0)
    lin = (10.0 ** ((act * max_duck_db) / 20.0)).astype(np.float32)
    return np.interp(np.arange(len(mono)), np.linspace(0, len(mono) - 1, n_h), lin).astype(np.float32)


def main():
    sr = 48000
    vo = load_stereo_48k(VO_PATH)
    vo_rms = active_rms(vo)
    vo_pk = float(np.max(np.abs(vo)))
    bus = np.zeros_like(vo, dtype=np.float32)

    for idx, ev in enumerate(V5_EVENTS):
        raw = load_stereo_48k(SFX_DIR / MANIFEST[ev["sfx"]]["file"])
        sc = sculpt_fft(trim_shape(raw, sr, ev["dur"]), sr, ev["lpf"])
        sc *= (vo_rms * (10.0 ** (ev["rel_db"] / 20.0))) / active_rms(sc, 0.10)
        pk = float(np.max(np.abs(sc))) + 1e-9
        if pk > vo_pk * 0.45:
            sc *= (vo_pk * 0.45) / pk
        pan = -0.10 if idx % 2 else 0.10
        i0 = int(round(ev["t"] * sr))
        i1 = min(len(vo), i0 + len(sc))
        bus[i0:i1, 0] += sc[:i1-i0, 0] * (1.0 - max(0.0, pan))
        bus[i0:i1, 1] += sc[:i1-i0, 1] * (1.0 + min(0.0, pan))

    d = vo_duck(vo, sr, -5.0)
    bus[:, 0] *= d
    bus[:, 1] *= d

    m = 0.5 * (bus[:, 0] + bus[:, 1])
    fp = np.abs(np.fft.rfft(m)) ** 2
    fr = np.fft.rfftfreq(len(m), 1.0 / sr)
    cent = float(np.sum(fr * fp) / (np.sum(fp) + 1e-12))
    harsh = float(np.sum(fp[fr >= 4000.0]) / (np.sum(fp) + 1e-12) * 100.0)
    rel = 20.0 * math.log10(active_rms(bus, 0.05) / vo_rms)
    print(f"V5 CASUALxMONKEY SFX: {len(V5_EVENTS)} micro-pops | vs VO = {rel:.1f} dB | centroid = {cent:.0f} Hz | harsh = {harsh:.2f}%")

    mix = vo + bus
    pk = float(np.max(np.abs(mix)))
    if pk > 0.94:
        mix *= 0.94 / pk
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(OUT_TMP), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(pcm.tobytes())
    subprocess.run([
        "ffmpeg", "-y", "-i", str(OUT_TMP),
        "-af", "loudnorm=I=-18.5:TP=-1.5:LRA=7",
        "-ac", "2", "-ar", "48000", str(OUT_MIX)
    ], check=True)
    OUT_TMP.unlink(missing_ok=True)
    print(f"V5 AUDIO COMPLETE -> {OUT_MIX}")


if __name__ == "__main__":
    main()
