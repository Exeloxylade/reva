#!/usr/bin/env python3
"""reva_sfx.py - Procedural 48 kHz Studio Foley & Frame-Exact `events.json` Stereo Mixer.

Deterministic numpy/scipy procedural sound effects synced to window.EV timelines.
Every synth primitive returns a mono float32 ndarray @ 48000 Hz.
"""
import argparse
import json
import os
import wave
import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, sosfilt

SR = 48000
_rng = np.random.default_rng(7)


def t_(d):
    return np.arange(int(round(d * SR)), dtype=np.float32) / SR


def env_exp(d, tau):
    return np.exp(-t_(d) / max(1e-5, float(tau))).astype(np.float32)


def bp(x, lo, hi, o=2):
    return sosfilt(butter(o, [max(10.0, lo), min(SR * 0.48, hi)], "band", fs=SR, output="sos"), x).astype(np.float32)


def lp(x, f, o=2):
    return sosfilt(butter(o, min(SR * 0.48, max(20.0, f)), "low", fs=SR, output="sos"), x).astype(np.float32)


def hp(x, f, o=2):
    return sosfilt(butter(o, max(20.0, min(SR * 0.48, f)), "high", fs=SR, output="sos"), x).astype(np.float32)


def noise(d):
    return _rng.standard_normal(int(round(d * SR))).astype(np.float32)


def norm(x, p=1.0):
    m = float(np.abs(x).max()) if len(x) else 0.0
    return (x * (p / m)).astype(np.float32) if m > 0 else x.astype(np.float32)


def brown(d):
    w = np.cumsum(noise(d))
    if len(w) > 1:
        w -= np.linspace(w[0], w[-1], len(w))
    return norm(hp(w, 20.0))


def repitch(x, pitch=1.0):
    p = float(pitch)
    if abs(p - 1.0) < 1e-3 or len(x) < 4:
        return x
    new_len = max(4, int(round(len(x) / max(0.25, min(4.0, p)))))
    xp = np.linspace(0.0, 1.0, len(x), endpoint=True)
    xnew = np.linspace(0.0, 1.0, new_len, endpoint=True)
    return np.interp(xnew, xp, x).astype(np.float32)


# ---- Procedural Studio Primitives ----

def pop(v=1.0, pitch=1.0, dur=None):
    """Crisp UI tag / caliper popup."""
    d = float(dur or 0.14)
    tt = t_(d)
    f = (460.0 + 1350.0 * (tt / max(1e-4, d))) * float(pitch)
    sig = np.sin(2.0 * np.pi * np.cumsum(f) / SR) * env_exp(d, 0.036)
    return norm(sig) * float(v)


def click(v=1.0, pitch=1.0, dur=None):
    """Crisp mechanical latch / plastic brick snap."""
    d = float(dur or 0.06)
    tt = t_(d)
    p = float(pitch)
    tr = hp(noise(d), 2400) * env_exp(d, 0.0018)
    res = sum(
        a * np.sin(2.0 * np.pi * f * p * tt) * env_exp(d, tau)
        for f, a, tau in ((2900, 0.6, 0.012), (4600, 0.4, 0.008), (1500, 0.35, 0.018))
    )
    body = np.sin(2.0 * np.pi * 190.0 * p * tt) * env_exp(d, 0.01) * 0.5
    return norm(tr * 0.8 + res + body) * float(v)


def snap(v=1.0, pitch=1.0, dur=None):
    """Sharp metallic fastener or clamp lock."""
    d = float(dur or 0.09)
    tt = t_(d)
    p = float(pitch)
    tr = bp(noise(d), 1600, 7500) * env_exp(d, 0.004)
    ping = np.sin(2.0 * np.pi * 3200 * p * tt) * env_exp(d, 0.015) * 0.5
    thud = np.sin(2.0 * np.pi * 240 * p * tt) * env_exp(d, 0.012) * 0.5
    return norm(tr + ping + thud) * float(v)


def clack(v=1.0, pitch=1.0, dur=None):
    """Warm timber / model block settle onto tabletop."""
    d = float(dur or 0.09)
    tt = t_(d)
    p = float(pitch)
    x = hp(noise(d), 1200) * env_exp(d, 0.004) + sum(
        a * np.sin(2.0 * np.pi * f * p * tt) * env_exp(d, tau)
        for f, a, tau in ((1150, 0.6, 0.02), (2250, 0.45, 0.012), (380, 0.55, 0.032))
    )
    return norm(x) * float(v)


def wood_tap(v=1.0, pitch=1.0, dur=None):
    """Dry timber block tap for maquettes and woodwork."""
    d = float(dur or 0.08)
    tt = t_(d)
    p = float(pitch)
    sig = sum(
        a * np.sin(2.0 * np.pi * f * p * tt) * env_exp(d, tau)
        for f, a, tau in ((520, 0.7, 0.018), (940, 0.5, 0.012), (1680, 0.25, 0.007))
    ) + bp(noise(d), 800, 3200) * env_exp(d, 0.003) * 0.35
    return norm(sig) * float(v)


def metal_ping(v=1.0, pitch=1.0, dur=None):
    """Satin brushed steel / brushed aluminum ring."""
    d = float(dur or 0.45)
    tt = t_(d)
    p = float(pitch)
    modes = ((1480, 1.0, 0.11), (2690, 0.55, 0.075), (4120, 0.35, 0.045), (5680, 0.18, 0.025))
    sig = sum(a * np.sin(2.0 * np.pi * f * p * tt) * env_exp(d, tau) for f, a, tau in modes)
    hit = hp(noise(d), 2200) * env_exp(d, 0.0025) * 0.45
    return norm(sig + hit) * float(v)


def concrete_crack(v=1.0, pitch=1.0, dur=None):
    """Crisp masonry shear / fracture transient with weighted low settle."""
    d = float(dur or 0.28)
    tt = t_(d)
    p = float(pitch)
    crack = bp(noise(d), 900, 6200) * env_exp(d, 0.014)
    grit = hp(noise(d), 3000) * env_exp(d, 0.04) * 0.45
    sub = np.sin(2.0 * np.pi * 88.0 * p * tt * (1.0 - 0.35 * tt)) * env_exp(d, 0.055) * 0.75
    return norm(crack + grit + sub) * float(v)


def whoosh(v=1.0, pitch=1.0, dur=None):
    """Smooth bandpass air sweep for camera glides and X-ray reveals."""
    d = float(dur or 0.36)
    n = noise(d)
    tt = t_(d)
    out = np.zeros_like(n)
    p = float(pitch)
    for i in range(0, len(n), 480):
        hi = min(len(n), i + 480)
        f = (550.0 + 2400.0 * np.sin(np.pi * i / max(1, len(n)))) * p
        seg = bp(n[max(0, i - 1920):hi], f * 0.7, f * 1.3)[-(hi - i):]
        out[i:hi] = seg
    env = np.sin(np.pi * tt / max(1e-4, d)) ** 2
    return norm(out * env) * float(v)


def thump(v=1.0, pitch=1.0, dur=None, f=72.0):
    """Weighted physical seat / ground thump."""
    d = float(dur or 0.32)
    tt = t_(d)
    freq = float(f) * float(pitch)
    sig = np.sin(2.0 * np.pi * freq * tt * (1.0 - 0.3 * tt)) * env_exp(d, 0.065)
    air = lp(noise(d), 320.0) * env_exp(d, 0.022) * 0.5
    return norm(sig + air) * float(v)


def ding(v=1.0, pitch=1.0, dur=None):
    """Clean harmonic verification / rule-passed bell."""
    d = float(dur or 1.4)
    tt = t_(d)
    p = float(pitch)
    modes = ((1318, 1.0, 0.55), (2637, 0.5, 0.32), (3951, 0.28, 0.18), (1976, 0.24, 0.45))
    x = sum(a * np.sin(2.0 * np.pi * f * p * tt) * env_exp(d, tau) for f, a, tau in modes)
    return norm(x) * float(v)


def rumble(v=1.0, pitch=1.0, dur=None):
    """Subtle low earth / machinery bed rumble."""
    d = float(dur or 1.2)
    tt = t_(d)
    b = lp(brown(d), 190.0 * float(pitch))
    env = np.sin(np.pi * tt / max(1e-4, d)) ** 1.5
    return norm(b * env) * float(v)


def step(v=1.0, pitch=1.0, dur=None):
    """Micro drafting / time-lapse step tick."""
    d = float(dur or 0.045)
    tt = t_(d)
    p = float(pitch)
    return norm(hp(noise(d), 1800) * env_exp(d, 0.004) + np.sin(2.0 * np.pi * 2200 * p * tt) * env_exp(d, 0.006) * 0.5) * float(v)


def shutter(v=1.0, pitch=1.0, dur=None):
    """Clean mechanical camera shutter snap."""
    return snap(v=v, pitch=float(pitch) * 1.15, dur=dur or 0.07)


SFX_REGISTRY = {
    "pop": pop,
    "tag": pop,
    "caliper": pop,
    "click": click,
    "cut": click,
    "snap": snap,
    "clack": clack,
    "wood": wood_tap,
    "wood_tap": wood_tap,
    "metal": metal_ping,
    "metal_ping": metal_ping,
    "crack": concrete_crack,
    "concrete_crack": concrete_crack,
    "whoosh": whoosh,
    "reveal": whoosh,
    "thump": thump,
    "impact": thump,
    "ding": ding,
    "rumble": rumble,
    "step": step,
    "shutter": shutter,
}


SFX_VAULT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sfx_vault")
_VAULT_CACHE = {}


def load_vault_sample(name, v=1.0, pitch=1.0, dur=None):
    """Load a curated 48kHz stereo WAV from lab/kit/sfx_vault/ with optional pitch resample and dur trim."""
    key = str(name or "").strip().lower()
    if not key:
        return None
    if key not in _VAULT_CACHE:
        path = os.path.join(SFX_VAULT_DIR, f"{key}.wav")
        if not os.path.isfile(path):
            _VAULT_CACHE[key] = None
        else:
            with wave.open(path, "rb") as wf:
                ch = wf.getnchannels()
                file_sr = wf.getframerate()
                raw = wf.readframes(wf.getnframes())
            arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
            arr = arr.reshape(-1, 2) if ch == 2 else np.stack([arr, arr], axis=1)
            if file_sr != SR and len(arr) > 1:
                n_out = max(1, int(round(len(arr) * SR / float(file_sr))))
                xs = np.linspace(0, len(arr) - 1, n_out, dtype=np.float32)
                arr = np.stack([np.interp(xs, np.arange(len(arr)), arr[:, c]) for c in (0, 1)], axis=1).astype(np.float32)
            _VAULT_CACHE[key] = arr
    base = _VAULT_CACHE.get(key)
    if base is None:
        return None
    out = base.copy()
    p = float(pitch or 1.0)
    if abs(p - 1.0) > 1e-3 and len(out) > 2:
        n_out = max(2, int(round(len(out) / p)))
        xs = np.linspace(0, len(out) - 1, n_out, dtype=np.float32)
        out = np.stack([np.interp(xs, np.arange(len(out)), out[:, c]) for c in (0, 1)], axis=1).astype(np.float32)
    if dur is not None:
        max_n = max(1, int(round(float(dur) * SR)))
        if len(out) > max_n:
            out = out[:max_n].copy()
            fo = min(int(0.035 * SR), len(out))
            if fo > 1:
                out[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    return (out * float(v)).astype(np.float32)


def synth_event(kind, v=1.0, pitch=1.0, dur=None):
    samp = load_vault_sample(kind, v=v, pitch=pitch, dur=dur)
    if samp is not None:
        return samp
    fn = SFX_REGISTRY.get(str(kind or "pop").strip().lower(), pop)
    return fn(v=v, pitch=pitch, dur=dur)


def compress(x, thr=0.25, ratio=3.5, att=0.004, rel=0.08):
    env = np.zeros_like(x)
    a = float(np.exp(-1.0 / (att * SR)))
    r = float(np.exp(-1.0 / (rel * SR)))
    e = 0.0
    ax = np.abs(x)
    for i in range(len(x)):
        c = float(ax[i])
        e = a * e + (1.0 - a) * c if c > e else r * e + (1.0 - r) * c
        env[i] = e
    g = np.where(env > thr, (thr + (env - thr) / ratio) / np.maximum(env, 1e-9), 1.0)
    return (x * g).astype(np.float32)


def limit(x, ceil=0.9, look=0.005):
    n = max(1, int(look * SR))
    pk = np.abs(x)
    m = maximum_filter1d(pk, size=2 * n + 1)
    g = np.minimum(1.0, ceil / np.maximum(m, 1e-9))
    g = uniform_filter1d(g, size=n)
    return (x * g).astype(np.float32)


def add(buf, x, at, gain=1.0, pan=0.0):
    s = int(round(float(at) * SR))
    if s >= len(buf) or s + len(x) <= 0:
        return
    if s < 0:
        x = x[-s:]
        s = 0
    e = min(len(buf), s + len(x))
    n = e - s
    if n <= 0:
        return
    pan_c = max(-1.0, min(1.0, float(pan)))
    ang = (pan_c + 1.0) * (np.pi / 4.0)
    l = np.cos(ang) * 1.4142135 * float(gain)
    r = np.sin(ang) * 1.4142135 * float(gain)
    if x.ndim == 2:
        buf[s:e, 0] += x[:n, 0] * l
        buf[s:e, 1] += x[:n, 1] * r
    else:
        buf[s:e, 0] += x[:n] * l
        buf[s:e, 1] += x[:n] * r


def save_wav(out_path, buf, sr=SR):
    clipped = np.clip(buf, -0.999, 0.999)
    pcm = (clipped * 32767.0).astype("<i2")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with wave.open(out_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(int(sr))
        wf.writeframes(pcm.tobytes())


def render_events(events_or_path, out_wav, *, dur_override=None, master_gain=0.85):
    if isinstance(events_or_path, str):
        with open(events_or_path, encoding="utf-8-sig") as fp:
            data = json.load(fp)
    else:
        data = events_or_path or {}

    if isinstance(data, list):
        evs = data
        dur = float(dur_override or (max((float(e.get("t") or 0) for e in evs), default=1.0) + 1.0))
    else:
        evs = list(data.get("ev") or [])
        dur = float(dur_override or data.get("dur") or (max((float(e.get("t") or 0) for e in evs), default=1.0) + 1.0))

    dur = max(0.25, dur)
    buf = np.zeros((int(round(dur * SR)), 2), dtype=np.float32)
    for ev in evs:
        sig = synth_event(
            ev.get("sample") or ev.get("type", "pop"),
            v=float(ev.get("v", 1.0)),
            pitch=float(ev.get("pitch", 1.0)),
            dur=ev.get("dur"),
        )
        add(buf, sig, float(ev.get("t") or 0.0), gain=float(ev.get("gain", ev.get("amp", 0.55))), pan=float(ev.get("pan", 0.0)))

    buf[:, 0] = limit(buf[:, 0] * float(master_gain), ceil=0.92)
    buf[:, 1] = limit(buf[:, 1] * float(master_gain), ceil=0.92)
    save_wav(out_wav, buf, sr=SR)
    peak = float(np.abs(buf).max()) if len(buf) else 0.0
    return {"out_wav": os.path.abspath(out_wav), "duration_sec": round(dur, 3), "events": len(evs), "peak": round(peak, 4)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="reva_sfx", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("render", help="synthesize 48kHz stereo WAV from events.json")
    s.add_argument("events_json", help="events.json exported by reva_render.py events")
    s.add_argument("--out", default="sfx.wav")
    s.add_argument("--dur", type=float)
    s.add_argument("--gain", type=float, default=0.85)

    sub.add_parser("list", help="list available procedural SFX types and aliases")

    a = ap.parse_args(argv)
    if a.cmd == "list":
        print("Curated Studio Vault (lab/kit/sfx_vault/):")
        if os.path.isdir(SFX_VAULT_DIR):
            for fn in sorted(os.listdir(SFX_VAULT_DIR)):
                if fn.endswith(".wav"):
                    print(f"  {fn[:-4]:16} -> sfx_vault/{fn}")
        print("\nProcedural Primitives:")
        for k in sorted(SFX_REGISTRY.keys()):
            print(f"  {k:16} -> {SFX_REGISTRY[k].__name__}")
        return
    res = render_events(a.events_json, a.out, dur_override=a.dur, master_gain=a.gain)
    print(f"sfx rendered {res['events']} event(s) ({res['duration_sec']}s, peak={res['peak']}) -> {res['out_wav']}")


if __name__ == "__main__":
    main()
