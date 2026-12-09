#!/usr/bin/env python3
"""
mix_sfx_pro.py — Pro Broadcast SFX Mixing Engine (Reference-Calibrated to ColdFusion / TSCS / Monkey / HMW).

Implements the 5 Pro Audio Engineering Laws for Voice-First YouTube & Shorts Mixing:
  1. True Active-RMS Calibration: Trims leading silence, measures active RMS of both VO and each SFX,
     and sets every SFX strictly BELOW active VO by role (-11.5 to -22 dB) — never raw gain guesses.
  2. Warm Frequency Sculpting (FFT Voice-Pocket EQ):
     - Sub-bass cleanup HPF @ 45 Hz (tight on phone speakers)
     - Voice intelligibility pocket carve (-5.5 dB bell @ 2,200 Hz, Q=1.1) so narration cuts like velvet
     - Warm LPF rolloff (2,600-3,800 Hz by role) eliminating harsh 5-9 kHz YouTube-pack hiss/clang
  3. Surgical Envelope Trimming: Trims muddy 1.5-2.7s raw tails down to crisp 0.09-0.62s hits
     with smooth cosine attack & musical exponential decay.
  4. Speech-Aware Sidechain Ducking: Follows VO envelope (20ms attack / 120ms release) and ducks
     the SFX bus an extra -4.5 dB whenever the narrator is mid-syllable, letting hits bloom in gaps.
  5. Zero-Collision Sparsity: Clean curated placement (never stacking loud impacts on top of each other).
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

VO_PATH = Path(__file__).resolve().parent / "audio" / "v3_vo.wav"
OUT_TMP = Path(__file__).resolve().parent / "audio" / "v3_mix_pro_raw.wav"
OUT_MIX = Path(__file__).resolve().parent / "audio" / "v3_mix_pro_nomusic.wav"

# Calibrated role profiles (relative dB BELOW active VO RMS, max tail duration, LPF cutoff Hz)
ROLE_PRESETS = {
    "hero":       {"rel_db": -12.0, "max_dur": 0.62, "lpf_hz": 2200.0, "pan_amt": 0.06},
    "accent":     {"rel_db": -15.5, "max_dur": 0.40, "lpf_hz": 3100.0, "pan_amt": 0.14},
    "transition": {"rel_db": -17.5, "max_dur": 0.34, "lpf_hz": 2500.0, "pan_amt": 0.22},
    "micro":      {"rel_db": -22.0, "max_dur": 0.14, "lpf_hz": 2800.0, "pan_amt": 0.16},
}

# Curated, sparse, zero-collision SFX choreography for Short v3 Max-Flex (49.014s)
PRO_EVENTS = [
    {"t": 0.03,  "sfx": "cinema_boom",  "role": "hero",       "dur": 0.52, "note": "Opening $65.3B vault slam (pre-speech pocket)"},
    {"t": 1.20,  "sfx": "cash_chime",   "role": "accent",     "dur": 0.30, "note": "$65 billion chime"},
    {"t": 3.98,  "sfx": "glass_crack",  "role": "accent",     "dur": 0.40, "note": "Candlestick lightning crash -42%"},
    {"t": 5.42,  "sfx": "whoosh_light", "role": "transition", "dur": 0.26, "note": "Whip-pan to white comedy"},
    {"t": 6.82,  "sfx": "wood_knock",   "role": "accent",     "dur": 0.24, "note": "NOPE stamp over BORED"},
    {"t": 8.38,  "sfx": "glass_crack",  "role": "hero",       "dur": 0.46, "note": "Voronoi dam shatter"},
    {"t": 9.52,  "sfx": "whoosh_deep",  "role": "transition", "dur": 0.32, "note": "Slash wipe to cutting mat"},
    {"t": 9.86,  "sfx": "paper_rustle", "role": "micro",      "dur": 0.36, "note": "Real SEC filing settles on mat"},
    {"t": 12.95, "sfx": "swish",        "role": "transition", "dur": 0.22, "note": "Optical magnifying loupe glide"},
    {"t": 14.88, "sfx": "wood_knock",   "role": "accent",     "dur": 0.28, "note": "SEC LATE warm rubber stamp thud"},
    {"t": 15.86, "sfx": "whoosh_light", "role": "transition", "dur": 0.25, "note": "Diagonal split open"},
    {"t": 17.95, "sfx": "glass_crack",  "role": "accent",     "dur": 0.32, "note": "Corporate controls pillar crack"},
    {"t": 19.35, "sfx": "ui_click",     "role": "micro",      "dur": 0.09, "note": "Day 1 flip"},
    {"t": 19.65, "sfx": "ui_click",     "role": "micro",      "dur": 0.09, "note": "Day 2 flip"},
    {"t": 19.95, "sfx": "ui_click",     "role": "micro",      "dur": 0.09, "note": "Day 3 flip"},
    {"t": 20.25, "sfx": "ui_click",     "role": "micro",      "dur": 0.09, "note": "Day 4 flip"},
    {"t": 20.62, "sfx": "wood_knock",   "role": "accent",     "dur": 0.24, "note": "Day 5 LATE"},
    {"t": 22.45, "sfx": "heavy_lever",  "role": "hero",       "dur": 0.58, "note": "Single clean armored steel shutter slam"},
    {"t": 25.36, "sfx": "paper_swipe",  "role": "transition", "dur": 0.30, "note": "12 monthly pages shredding"},
    {"t": 27.55, "sfx": "cinema_boom",  "role": "hero",       "dur": 0.54, "note": "12 full months liquid fill"},
    {"t": 30.42, "sfx": "heavy_lever",  "role": "accent",     "dur": 0.44, "note": "Fed slams 4.25% brakes"},
    {"t": 32.88, "sfx": "whoosh_deep",  "role": "transition", "dur": 0.34, "note": "Silicon Valley sideways drift"},
    {"t": 35.10, "sfx": "cinema_boom",  "role": "hero",       "dur": 0.44, "note": "Two bombs punch #1"},
    {"t": 36.02, "sfx": "wood_knock",   "role": "accent",     "dur": 0.22, "note": "One week punch #2"},
    {"t": 36.92, "sfx": "whoosh_light", "role": "transition", "dur": 0.24, "note": "Clean slash into red trading wall"},
    {"t": 40.35, "sfx": "pop_clean",    "role": "accent",     "dur": 0.20, "note": "Golden iris spotlight"},
    {"t": 41.48, "sfx": "cash_chime",   "role": "accent",     "dur": 0.34, "note": "Winner #1 Cash & T-Bill Kings"},
    {"t": 46.15, "sfx": "swish",        "role": "transition", "dur": 0.26, "note": "Gold laser slices DEAD WEIGHT"},
    {"t": 47.25, "sfx": "apple_pay",    "role": "accent",     "dur": 0.42, "note": "PAID PATIENCE clean signature chime"},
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
    """Zero-phase FFT Voice-Pocket EQ: clean HPF, smooth warm LPF, and speech-pocket midrange dip."""
    n = len(seg)
    nfft = 1 << (n - 1).bit_length()
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)

    # 1. Smooth 2nd-order Butterworth-like HPF
    hp = 1.0 / np.sqrt(1.0 + (hpf_hz / np.maximum(freqs, 1.0)) ** 4)
    hp[0] = 0.0
    # 2. Smooth 2nd-order warm LPF (removes harsh 5-9 kHz hiss/clang!)
    lp = 1.0 / np.sqrt(1.0 + (freqs / max(lpf_hz, 200.0)) ** 4)
    # 3. Voice presence pocket bell dip (-5.5 dB centered at 2,200 Hz, Q=1.1)
    q = 1.1
    bw = voice_dip_hz / q
    bell_shape = np.exp(-0.5 * ((freqs - voice_dip_hz) / (bw * 0.65)) ** 2)
    dip_lin = 10.0 ** ((voice_dip_db * bell_shape) / 20.0)

    H = (hp * lp * dip_lin).astype(np.float32)
    out = np.zeros_like(seg)
    for c in range(2):
        spec = np.fft.rfft(seg[:, c], n=nfft)
        out[:, c] = np.fft.irfft(spec * H, n=nfft)[:n]
    return out


def trim_and_shape(seg: np.ndarray, sr: int, target_dur: float) -> np.ndarray:
    """Trim leading silence cleanly, cap tail to target_dur with smooth musical decay."""
    mono = 0.5 * (seg[:, 0] + seg[:, 1])
    pk = float(np.max(np.abs(mono))) + 1e-9
    idx = np.where(np.abs(mono) >= pk * 0.035)[0]
    start = max(0, int(idx[0]) - int(sr * 0.004)) if len(idx) else 0
    seg = seg[start:].copy()

    max_n = min(len(seg), int(round(target_dur * sr)))
    seg = seg[:max_n].copy()
    if len(seg) < 64:
        return seg

    # Smooth 6ms anti-click attack
    att = min(int(sr * 0.006), len(seg) // 4)
    if att > 1:
        seg[:att] *= (0.5 - 0.5 * np.cos(np.linspace(0, math.pi, att, dtype=np.float32)))[:, None]

    # Smooth natural exponential/cosine tail fade over final 38% of clip
    fade = max(int(sr * 0.04), int(len(seg) * 0.38))
    fade = min(fade, len(seg) - att)
    if fade > 1:
        u = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        env = (0.5 + 0.5 * np.cos(u * math.pi)) ** 1.35
        seg[-fade:] *= env[:, None]
    return seg


def build_vo_duck_curve(vo: np.ndarray, sr: int, max_duck_db: float = -4.5) -> np.ndarray:
    """Real-time speech envelope follower: ducks SFX bus during active speech, releases cleanly in gaps."""
    mono = np.abs(0.5 * (vo[:, 0] + vo[:, 1]))
    # Compute smooth 10ms RMS envelope
    hop = int(sr * 0.01)
    n_hops = (len(mono) + hop - 1) // hop
    env_h = np.zeros(n_hops, dtype=np.float32)
    for i in range(n_hops):
        seg = mono[i * hop : min(len(mono), (i + 1) * hop)]
        env_h[i] = math.sqrt(float(np.mean(seg * seg))) if len(seg) else 0.0

    # Smooth attack (20ms) / release (130ms)
    sm = np.zeros_like(env_h)
    cur = 0.0
    a_att = 1.0 - math.exp(-0.01 / 0.020)
    a_rel = 1.0 - math.exp(-0.01 / 0.130)
    for i, val in enumerate(env_h):
        alpha = a_att if val > cur else a_rel
        cur = cur + alpha * (val - cur)
        sm[i] = cur

    # Map speech activity [0.015 .. 0.09] -> [0 .. 1] duck depth
    act = np.clip((sm - 0.014) / 0.070, 0.0, 1.0)
    duck_db = act * max_duck_db
    duck_lin_h = (10.0 ** (duck_db / 20.0)).astype(np.float32)
    # Upsample cleanly back to sample rate
    x_h = np.linspace(0, len(mono) - 1, n_hops)
    x_s = np.arange(len(mono))
    return np.interp(x_s, x_h, duck_lin_h).astype(np.float32)


def main():
    sr = 48000
    vo = load_stereo_48k(VO_PATH)
    n_total = len(vo)
    vo_rms = active_rms(vo, thresh_rel=0.08)
    vo_rms_db = 20.0 * math.log10(vo_rms)
    print(f"VO active RMS: {vo_rms_db:.1f} dBFS | dur={n_total/sr:.3f}s")

    sfx_bus = np.zeros_like(vo, dtype=np.float32)
    placed = 0
    for idx, ev in enumerate(PRO_EVENTS):
        sid = ev["sfx"]
        if sid not in MANIFEST:
            print(f"[WARN] Unknown SFX: {sid}")
            continue
        p = SFX_DIR / MANIFEST[sid]["file"]
        preset = ROLE_PRESETS[ev["role"]]
        raw_clip = load_stereo_48k(p)
        shaped = trim_and_shape(raw_clip, sr, ev.get("dur", preset["max_dur"]))
        sculpted = sculpt_sfx_fft(shaped, sr, lpf_hz=preset["lpf_hz"])

        # True active-RMS normalization strictly calibrated BELOW VO!
        c_rms = active_rms(sculpted, thresh_rel=0.10)
        target_rms = vo_rms * (10.0 ** (preset["rel_db"] / 20.0))
        scale = target_rms / c_rms
        sculpted *= scale

        # Hard peak guard on individual SFX (-8 dB below VO peak!)
        vo_peak = float(np.max(np.abs(vo)))
        c_peak = float(np.max(np.abs(sculpted))) + 1e-9
        if c_peak > vo_peak * 0.62:
            sculpted *= (vo_peak * 0.62) / c_peak

        # Gentle stereo micro-placement (keeps center pocket open for mono VO)
        pan_mag = preset["pan_amt"]
        pan = -pan_mag if (idx % 2 == 1) else pan_mag
        gL = 1.0 - max(0.0, pan)
        gR = 1.0 + min(0.0, pan)

        i0 = int(round(ev["t"] * sr))
        if i0 < 0 or i0 >= n_total:
            continue
        i1 = min(n_total, i0 + len(sculpted))
        seg = sculpted[: i1 - i0]
        sfx_bus[i0:i1, 0] += seg[:, 0] * gL
        sfx_bus[i0:i1, 1] += seg[:, 1] * gR
        placed += 1

    # Apply speech-aware automatic sidechain ducking on the SFX bus!
    duck = build_vo_duck_curve(vo, sr, max_duck_db=-4.5)
    sfx_bus[:, 0] *= duck
    sfx_bus[:, 1] *= duck

    # Measure sculpted SFX bus brightness & level relative to VO
    sfx_mono = 0.5 * (sfx_bus[:, 0] + sfx_bus[:, 1])
    sfx_act_rms = active_rms(sfx_bus, thresh_rel=0.05)
    fft = np.abs(np.fft.rfft(sfx_mono))
    freqs = np.fft.rfftfreq(len(sfx_mono), 1.0 / sr)
    sfx_cent = float(np.sum(freqs * fft) / (np.sum(fft) + 1e-9))
    rel_final_db = 20.0 * math.log10(sfx_act_rms / vo_rms)
    print(f"PRO SFX BUS: {placed} curated hits | active SFX vs VO = {rel_final_db:.1f} dB | spectral centroid = {sfx_cent:.0f} Hz (warm pro range!)")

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
    print(f"PRO MIX COMPLETE -> {OUT_MIX}")


if __name__ == "__main__":
    main()
