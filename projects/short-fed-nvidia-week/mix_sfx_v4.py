#!/usr/bin/env python3
"""
mix_sfx_v4.py — 30-Short 6-Channel Calibrated Pro SFX Mixing Engine for Short v4 (56.000s).

Follows all 4 Iron Laws measured across 30 real YouTube Shorts (up to 15M views):
  1. Sparse & Literally Motivated: ONLY 13 curated hits across 56s (ZERO cut-whoosh spam, ZERO collisions).
  2. Warm Low-Mid Sculpting (300-1,400 Hz core, <3% harshness):
     48 Hz HPF + (-5.5 dB bell @ 2,200 Hz) + warm LPF (1,600-2,500 Hz).
  3. True Active-RMS Calibration Strictly Below VO (-14.5 to -21.0 dB) + -5.0 dB Speech-Envelope Ducking.
  4. Razor-Tight Micro-Tails (0.18-0.48s) with cosine anti-click attack & exponential tail fade.
  5. ZERO background music (user-locked).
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
OUT_TMP = Path(__file__).resolve().parent / "audio" / "v4_mix_pro_raw.wav"
OUT_MIX = Path(__file__).resolve().parent / "audio" / "v4_mix_pro_nomusic.wav"

ROLE_PRESETS = {
    "hero":       {"rel_db": -14.5, "max_dur": 0.48, "lpf_hz": 1350.0, "pan_amt": 0.05},
    "accent":     {"rel_db": -17.5, "max_dur": 0.36, "lpf_hz": 1950.0, "pan_amt": 0.12},
    "transition": {"rel_db": -19.5, "max_dur": 0.28, "lpf_hz": 1650.0, "pan_amt": 0.18},
    "micro":      {"rel_db": -21.5, "max_dur": 0.32, "lpf_hz": 1850.0, "pan_amt": 0.14},
}

# 13 ultra-clean, sparse, literally motivated hits aligned to exact v4_words.json timestamps
V4_SFX_EVENTS = [
    {"t": 0.02,  "sfx": "cinema_boom",  "role": "hero",   "dur": 0.44, "note": "Opening $65.3B vault anchor (pre-speech pocket)"},
    {"t": 1.22,  "sfx": "cash_chime",   "role": "accent", "dur": 0.28, "note": "$65 billion subtle HMW cha-ching"},
    {"t": 4.22,  "sfx": "glass_crack",  "role": "accent", "dur": 0.34, "note": "Crash 42% chart break"},
    {"t": 6.82,  "sfx": "pop_clean",    "role": "accent", "dur": 0.18, "note": "Primate deadpan Cat close-up pop ('bored of GPUs?')"},
    {"t": 8.72,  "sfx": "glass_crack",  "role": "hero",   "dur": 0.42, "note": "Dam Voronoi fracture ('cracked the dam?')"},
    {"t": 9.72,  "sfx": "paper_rustle", "role": "micro",  "dur": 0.32, "note": "Real SEC Form NT 10-Q settles on cutting mat"},
    {"t": 15.53, "sfx": "wood_knock",   "role": "accent", "dur": 0.22, "note": "Warm rubber 'SEC LATE' stamp thud"},
    {"t": 23.45, "sfx": "heavy_lever",  "role": "hero",   "dur": 0.48, "note": "Single clean armored steel shutter slam"},
    {"t": 28.85, "sfx": "cinema_boom",  "role": "hero",   "dur": 0.46, "note": "Obsidian 12 full months sub-bass drop"},
    {"t": 31.68, "sfx": "heavy_lever",  "role": "accent", "dur": 0.36, "note": "Fed slams 4.25% brakes"},
    {"t": 36.75, "sfx": "cinema_boom",  "role": "hero",   "dur": 0.42, "note": "Two bombs, one week anchor"},
    {"t": 44.22, "sfx": "cash_chime",   "role": "accent", "dur": 0.32, "note": "Winner #1: Cash & T-Bill Kings ping"},
    {"t": 49.70, "sfx": "apple_pay",    "role": "accent", "dur": 0.38, "note": "Paid patience signature chime"},
]


def load_stereo_48k(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        sr, ch, sw = wf.getframerate(), wf.getnchannels(), wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    assert sr == 48000 and sw == 2, f"Expected 48kHz 16-bit WAV: {path}"
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 1:
        return np.stack([arr, arr], axis=1)
    return arr.reshape(-1, ch)[:, :2]


def active_rms(sig_stereo: np.ndarray, thresh_rel=0.08) -> float:
    mono = 0.5 * (sig_stereo[:, 0] + sig_stereo[:, 1])
    pk = float(np.max(np.abs(mono))) + 1e-9
    active = mono[np.abs(mono) >= pk * thresh_rel]
    if len(active) < 64:
        active = mono
    return float(np.sqrt(np.mean(active * active))) + 1e-9


def sculpt_sfx_fft(seg: np.ndarray, sr: int, lpf_hz: float, hpf_hz: float = 48.0,
                   voice_dip_hz: float = 2200.0, voice_dip_db: float = -5.5) -> np.ndarray:
    n = len(seg)
    nfft = 1 << (n - 1).bit_length()
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    hp = 1.0 / np.sqrt(1.0 + (hpf_hz / np.maximum(freqs, 1.0)) ** 6)
    hp[0] = 0.0
    # 4th-order (-24 dB/oct) smooth warm LPF to eliminate 4-20 kHz YouTube pack hiss/clang
    lp = 1.0 / np.sqrt(1.0 + (freqs / max(lpf_hz, 200.0)) ** 8)
    bw = voice_dip_hz / 1.1
    bell = np.exp(-0.5 * ((freqs - voice_dip_hz) / (bw * 0.65)) ** 2)
    dip = 10.0 ** ((voice_dip_db * bell) / 20.0)
    H = (hp * lp * dip).astype(np.float32)
    out = np.zeros_like(seg)
    for c in range(2):
        out[:, c] = np.fft.irfft(np.fft.rfft(seg[:, c], n=nfft) * H, n=nfft)[:n]
    return out


def trim_and_shape(seg: np.ndarray, sr: int, target_dur: float) -> np.ndarray:
    mono = 0.5 * (seg[:, 0] + seg[:, 1])
    pk = float(np.max(np.abs(mono))) + 1e-9
    idx = np.where(np.abs(mono) >= pk * 0.035)[0]
    start = max(0, int(idx[0]) - int(sr * 0.004)) if len(idx) else 0
    seg = seg[start:].copy()
    seg = seg[: min(len(seg), int(round(target_dur * sr)))].copy()
    if len(seg) < 64:
        return seg
    att = min(int(sr * 0.006), len(seg) // 4)
    if att > 1:
        seg[:att] *= (0.5 - 0.5 * np.cos(np.linspace(0, math.pi, att, dtype=np.float32)))[:, None]
    fade = min(max(int(sr * 0.045), int(len(seg) * 0.40)), len(seg) - att)
    if fade > 1:
        u = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        seg[-fade:] *= ((0.5 + 0.5 * np.cos(u * math.pi)) ** 1.35)[:, None]
    return seg


def build_vo_duck_curve(vo: np.ndarray, sr: int, max_duck_db: float = -5.0) -> np.ndarray:
    mono = np.abs(0.5 * (vo[:, 0] + vo[:, 1]))
    hop = int(sr * 0.01)
    n_hops = (len(mono) + hop - 1) // hop
    env_h = np.zeros(n_hops, dtype=np.float32)
    for i in range(n_hops):
        seg = mono[i * hop : min(len(mono), (i + 1) * hop)]
        env_h[i] = math.sqrt(float(np.mean(seg * seg))) if len(seg) else 0.0
    sm = np.zeros_like(env_h)
    cur = 0.0
    a_att = 1.0 - math.exp(-0.01 / 0.018)
    a_rel = 1.0 - math.exp(-0.01 / 0.125)
    for i, val in enumerate(env_h):
        cur = cur + (a_att if val > cur else a_rel) * (val - cur)
        sm[i] = cur
    act = np.clip((sm - 0.014) / 0.068, 0.0, 1.0)
    duck_lin_h = (10.0 ** ((act * max_duck_db) / 20.0)).astype(np.float32)
    return np.interp(np.arange(len(mono)), np.linspace(0, len(mono) - 1, n_hops), duck_lin_h).astype(np.float32)


def main():
    sr = 48000
    vo = load_stereo_48k(VO_PATH)
    n_total = len(vo)
    vo_rms = active_rms(vo, thresh_rel=0.08)
    vo_peak = float(np.max(np.abs(vo)))
    print(f"V4 VO active RMS: {20*math.log10(vo_rms):.1f} dBFS | dur={n_total/sr:.3f}s")

    sfx_bus = np.zeros_like(vo, dtype=np.float32)
    placed = 0
    for idx, ev in enumerate(V4_SFX_EVENTS):
        sid = ev["sfx"]
        preset = ROLE_PRESETS[ev["role"]]
        raw_clip = load_stereo_48k(SFX_DIR / MANIFEST[sid]["file"])
        shaped = trim_and_shape(raw_clip, sr, ev.get("dur", preset["max_dur"]))
        sculpted = sculpt_sfx_fft(shaped, sr, lpf_hz=preset["lpf_hz"])

        c_rms = active_rms(sculpted, thresh_rel=0.10)
        sculpted *= (vo_rms * (10.0 ** (preset["rel_db"] / 20.0))) / c_rms

        c_peak = float(np.max(np.abs(sculpted))) + 1e-9
        if c_peak > vo_peak * 0.55:
            sculpted *= (vo_peak * 0.55) / c_peak

        pan = (-preset["pan_amt"]) if (idx % 2 == 1) else preset["pan_amt"]
        gL, gR = 1.0 - max(0.0, pan), 1.0 + min(0.0, pan)

        i0 = int(round(ev["t"] * sr))
        i1 = min(n_total, i0 + len(sculpted))
        if i0 < 0 or i0 >= n_total:
            continue
        seg = sculpted[: i1 - i0]
        sfx_bus[i0:i1, 0] += seg[:, 0] * gL
        sfx_bus[i0:i1, 1] += seg[:, 1] * gR
        placed += 1

    duck = build_vo_duck_curve(vo, sr, max_duck_db=-5.0)
    sfx_bus[:, 0] *= duck
    sfx_bus[:, 1] *= duck

    sfx_mono = 0.5 * (sfx_bus[:, 0] + sfx_bus[:, 1])
    sfx_act_rms = active_rms(sfx_bus, thresh_rel=0.05)
    fft_p = np.abs(np.fft.rfft(sfx_mono)) ** 2
    freqs = np.fft.rfftfreq(len(sfx_mono), 1.0 / sr)
    cent = float(np.sum(freqs * fft_p) / (np.sum(fft_p) + 1e-12))
    harsh = float(np.sum(fft_p[freqs >= 4000.0]) / (np.sum(fft_p) + 1e-12) * 100.0)
    rel_db = 20.0 * math.log10(sfx_act_rms / vo_rms)
    print(f"V4 PRO SFX BUS: {placed} sparse hits | active SFX vs VO = {rel_db:.1f} dB | centroid = {cent:.0f} Hz | harsh(>=4kHz) = {harsh:.1f}%")

    mix = vo + sfx_bus
    pk = float(np.max(np.abs(mix)))
    if pk > 0.94:
        mix *= 0.94 / pk

    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(OUT_TMP), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    subprocess.run([
        "ffmpeg", "-y", "-i", str(OUT_TMP),
        "-af", "loudnorm=I=-18.5:TP=-1.5:LRA=7",
        "-ac", "2", "-ar", "48000", str(OUT_MIX)
    ], check=True)
    OUT_TMP.unlink(missing_ok=True)
    print(f"V4 30-SHORT PRO MIX COMPLETE -> {OUT_MIX}")


if __name__ == "__main__":
    main()
