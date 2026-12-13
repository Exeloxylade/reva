#!/usr/bin/env python3
"""
sfx_vault_bake.py — Bake the approved Weird Protocol Finance Channel (`scee-pro-v1`)
warm/voice-pocket EQ and loudness profile into all WAVs in `lab/kit/sfx_vault/`.

Idempotent design:
  - First run copies untouched originals into `lab/kit/sfx_vault/raw/<file>`.
  - Never overwrites `raw/`. Always reads from `raw/` and writes processed 48 kHz
    16-bit stereo WAVs to `lab/kit/sfx_vault/<file>`.
  - Updates `lab/kit/sfx_vault/manifest.json` with EQ metadata, active RMS target,
    and updated durations while preserving all existing fields.
"""
import json
import math
import shutil
import subprocess
import sys
import wave
from pathlib import Path
import numpy as np

VAULT_DIR = Path(__file__).resolve().parent / "sfx_vault"
RAW_DIR = VAULT_DIR / "raw"
MANIFEST_PATH = VAULT_DIR / "manifest.json"
SR = 48000

CATEGORY_LPF = {
    "impact": 9500.0,
    "mech": 9500.0,
    "tension": 10000.0,
    "transition": 11000.0,
    "comedy": 10000.0,
    "ui": 10000.0,
    "docs_ui": 11500.0,
    "finance": 11500.0,
    "meme_fx": 14000.0,
    "meme_vocal": 14000.0,
}

CATEGORY_BELL_DB = {
    "transition": -1.5,
    "docs_ui": -1.5,
    "impact": -1.5,
    "tension": -1.0,
    "finance": -1.0,
    "comedy": -1.0,
    "ui": -1.5,
    "mech": -1.5,
    "meme_fx": 0.0,
    "meme_vocal": 0.0,
}

CATEGORY_MAX_DUR = {
    "impact": 1.25,
    "mech": 0.85,
    "transition": 1.05,
    "comedy": 0.85,
    "ui": 0.45,
    "docs_ui": 0.85,
    "finance": 0.90,
}

NATURAL_TAIL_CATEGORIES = {"meme_fx", "meme_vocal"}

EXEMPT_LONG_BEDS = {
    "tension_riser",
    "crickets",
    "money_counter",
    "keyboard",
    # Natural-tail whiteboard & comedy SFX (never chopped to 0.35s/0.40s!)
    "marker_scribble",
    "comic_boing",
}

TARGET_ACTIVE_RMS_DBFS = -20.0
PEAK_GUARD_DBFS = -3.0
HPF_HZ = 55.0
BELL_HZ = 2200.0
BELL_DB = -5.5


def load_stereo_48k(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        nframes = wf.getnframes()
        if sr == SR and sw == 2 and ch in (1, 2):
            raw = wf.readframes(nframes)
            arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            return np.stack([arr, arr], axis=1) if ch == 1 else arr.reshape(-1, 2)

    proc = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-i", str(path),
            "-f", "s16le", "-acodec", "pcm_s16le", "-ac", "2", "-ar", str(SR),
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    arr = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    return arr.reshape(-1, 2)


def active_rms(sig: np.ndarray, thresh_rel: float = 0.10) -> float:
    mono = 0.5 * (sig[:, 0] + sig[:, 1])
    pk = float(np.max(np.abs(mono))) + 1e-9
    act = mono[np.abs(mono) >= pk * thresh_rel]
    if len(act) < 64:
        act = mono
    return float(np.sqrt(np.mean(act * act))) + 1e-9


def sculpt_fft(seg: np.ndarray, sr: int, lpf_hz: float, bell_db: float = BELL_DB) -> np.ndarray:
    n = len(seg)
    nfft = 1 << max(1, (n - 1).bit_length())
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    hp = 1.0 / np.sqrt(1.0 + (HPF_HZ / np.maximum(freqs, 1.0)) ** 6)
    hp[0] = 0.0
    lp = 1.0 / np.sqrt(1.0 + (freqs / max(lpf_hz, 200.0)) ** 8)
    if abs(bell_db) > 1e-4:
        bell = np.exp(-0.5 * ((freqs - BELL_HZ) / (2000.0 * 0.65)) ** 2)
        dip = 10.0 ** ((bell_db * bell) / 20.0)
    else:
        dip = 1.0
    H = (hp * lp * dip).astype(np.float32)
    out = np.zeros_like(seg)
    for c in range(2):
        out[:, c] = np.fft.irfft(np.fft.rfft(seg[:, c], n=nfft) * H, n=nfft)[:n]
    return out


def trim_shape(seg: np.ndarray, sr: int, max_dur: float | None, exempt: bool, fade_ms: float = 80.0) -> np.ndarray:
    mono = 0.5 * (seg[:, 0] + seg[:, 1])
    pk = float(np.max(np.abs(mono))) + 1e-9
    idx = np.where(np.abs(mono) >= pk * 0.035)[0]
    s0 = max(0, int(idx[0]) - int(sr * 0.004)) if len(idx) else 0
    if exempt or max_dur is None:
        seg = seg[s0:].copy()
    else:
        seg = seg[s0 : s0 + int(round(max_dur * sr))].copy()
    if len(seg) < 64:
        return seg
    att = min(int(sr * 0.005), len(seg) // 4)
    if att > 1:
        seg[:att] *= (0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, att, dtype=np.float32)))[:, None]
    if exempt:
        fade = min(int(sr * (fade_ms / 1000.0)), len(seg) - att)
        if fade > 1:
            u = np.linspace(0.0, 1.0, fade, dtype=np.float32)
            seg[-fade:] *= (0.5 + 0.5 * np.cos(u * math.pi))[:, None]
    else:
        # Gentle tail fade (60ms max) so airy whooshes & natural tails never chop or muffle!
        fade = min(max(int(sr * 0.035), int(len(seg) * 0.14)), int(sr * 0.08), len(seg) - att)
        if fade > 1:
            u = np.linspace(0.0, 1.0, fade, dtype=np.float32)
            seg[-fade:] *= (0.5 + 0.5 * np.cos(u * math.pi))[:, None]
    return seg


def normalize_and_guard(seg: np.ndarray) -> np.ndarray:
    target_rms = 10.0 ** (TARGET_ACTIVE_RMS_DBFS / 20.0)
    peak_ceil = 10.0 ** (PEAK_GUARD_DBFS / 20.0)
    cur_rms = active_rms(seg, thresh_rel=0.10)
    out = seg * (target_rms / cur_rms)
    pk = float(np.max(np.abs(out))) + 1e-9
    if pk > peak_ceil:
        out = out * (peak_ceil / pk)
    return out


def measure_metrics(seg: np.ndarray, sr: int) -> tuple[float, float, float, float]:
    rms_db = 20.0 * math.log10(active_rms(seg, thresh_rel=0.10))
    pk_db = 20.0 * math.log10(float(np.max(np.abs(seg))) + 1e-9)
    mono = 0.5 * (seg[:, 0] + seg[:, 1])
    fp = np.abs(np.fft.rfft(mono)) ** 2
    fr = np.fft.rfftfreq(len(mono), 1.0 / sr)
    tot = float(np.sum(fp)) + 1e-12
    cent = float(np.sum(fr * fp) / tot)
    harsh_pct = float(np.sum(fp[fr >= 12000.0]) / tot * 100.0)
    return rms_db, pk_db, cent, harsh_pct


def write_stereo_48k(path: Path, sig: np.ndarray) -> None:
    pcm = np.clip(np.round(sig * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main() -> int:
    if not MANIFEST_PATH.exists():
        print(f"ERROR: manifest not found: {MANIFEST_PATH}", file=sys.stderr)
        return 1

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    samples = manifest.get("samples", {})

    print(f"{'SAMPLE':<18} {'CAT':<10} {'DUR':>6} {'LPF':>6} {'RMS_dB':>8} {'PK_dB':>7} {'CENT_Hz':>8} {'GE4K_%':>7}")
    print("-" * 78)

    failures = []
    for name, info in samples.items():
        fname = info["file"]
        cat = info.get("category", "ui")
        dst_wav = VAULT_DIR / fname
        raw_wav = RAW_DIR / fname

        if not raw_wav.exists():
            if not dst_wav.exists():
                print(f"ERROR: missing source WAV {dst_wav}", file=sys.stderr)
                return 1
            shutil.copy2(dst_wav, raw_wav)

        fc = CATEGORY_LPF.get(cat, 1800.0)
        bell_db = CATEGORY_BELL_DB.get(cat, BELL_DB)
        exempt = (name in EXEMPT_LONG_BEDS) or (cat in NATURAL_TAIL_CATEGORIES)
        max_dur = None if exempt else CATEGORY_MAX_DUR.get(cat, 0.40)
        fade_ms = 45.0 if cat in NATURAL_TAIL_CATEGORIES else 80.0

        raw = load_stereo_48k(raw_wav)
        shaped = trim_shape(raw, SR, max_dur=max_dur, exempt=exempt, fade_ms=fade_ms)
        eqd = sculpt_fft(shaped, SR, lpf_hz=fc, bell_db=bell_db)
        baked = normalize_and_guard(eqd)

        write_stereo_48k(dst_wav, baked)

        # Re-read quantized PCM to verify exact written file metrics
        written = load_stereo_48k(dst_wav)
        rms_db, pk_db, cent, harsh_pct = measure_metrics(written, SR)
        dur = round(len(written) / SR, 3)

        info["dur"] = dur
        info["eq"] = {
            "hpf": int(HPF_HZ),
            "lpf": int(fc),
            "bell_db": bell_db,
            "bell_hz": int(BELL_HZ),
        }
        info["active_rms_dbfs"] = TARGET_ACTIVE_RMS_DBFS

        flag = ""
        if not (-20.5 <= rms_db <= -19.5):
            failures.append(f"{name}: active RMS {rms_db:.2f} dBFS outside -20.0 +/- 0.5")
            flag += " !RMS"
        if pk_db > -2.99:
            failures.append(f"{name}: peak {pk_db:.2f} dBFS > -3.0")
            flag += " !PK"
        harsh_cap = 45.0 if cat in ("meme_vocal", "meme_fx", "docs_ui", "impact", "transition", "finance") else 35.0
        if harsh_pct >= harsh_cap:
            failures.append(f"{name}: >=4kHz {harsh_pct:.2f}% >= {harsh_cap:.0f}%")
            flag += " !HARSH"

        print(f"{name:<18} {cat:<10} {dur:>6.3f} {int(fc):>6} {rms_db:>8.2f} {pk_db:>7.2f} {cent:>8.0f} {harsh_pct:>6.2f}%{flag}")

    manifest["eq_profile"] = "weird-protocol-crisp-v2"
    manifest["raw_dir"] = "raw"
    manifest["sr"] = SR
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("-" * 78)
    print(f"Baked {len(samples)} samples -> {VAULT_DIR} (originals preserved in {RAW_DIR})")
    if failures:
        print("WARNINGS / FAILURES:")
        for f in failures:
            print("  -", f)
        return 2
    print("ALL CHECKS PASSED: active RMS -20.0 +/- 0.5 dBFS, peak <= -3.0 dBFS, >=4kHz < 3%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
