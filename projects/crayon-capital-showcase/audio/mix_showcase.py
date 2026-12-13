#!/usr/bin/env python3
"""Mix Barings Bank 1995 hybrid showcase master audio (-18.0 LUFS, stereo 48kHz).
Combines 1-shot 3-speaker VO (vo_tight.wav), 3 ear-verified CC0 music beds with
hard comedic/dramatic silence drops, and warm sfx_vault foley synced to exact Whisper words.
"""
import json
import os
import subprocess
import wave
import numpy as np

SR = 48000
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
SFX_DIR = os.path.join(ROOT, "lab", "kit", "sfx_vault")
MUS_DIR = os.path.join(BASE, "music")


def decode_to_stereo_48k(path):
    cmd = [
        "ffmpeg", "-hide_banner", "-v", "error", "-i", path,
        "-f", "s16le", "-acodec", "pcm_s16le", "-ar", str(SR), "-ac", "2", "-"
    ]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, dtype="<i2").astype(np.float32).reshape(-1, 2) / 32768.0


def save_wav_48k(path, arr):
    pcm = (np.clip(arr, -0.999, 0.999) * 32767.0).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def rms_norm(arr, target_dbfs=-20.0):
    active = arr[np.max(np.abs(arr), axis=1) > 0.005]
    cur = np.sqrt(np.mean(active ** 2)) if len(active) else 1e-6
    target = 10.0 ** (target_dbfs / 20.0)
    return arr * (target / max(cur, 1e-6))


def loop_fill(src, n, offset_s=0.0):
    off = int(round(offset_s * SR)) % len(src)
    # Trim silent lead/tail for clean loop
    amp = np.max(np.abs(src), axis=1)
    act = np.where(amp > 0.005)[0]
    a0, a1 = (int(act[0]), int(act[-1]) + 1) if len(act) else (0, len(src))
    body = src[a0:a1] if (a1 - a0) > SR * 5 else src
    out = np.zeros((n, 2), dtype=np.float32)
    pos = 0
    first = src[off:a1] if off < a1 else body
    take = min(n, len(first))
    out[:take] = first[:take]
    pos = take
    xf = min(int(SR * 1.5), len(body) // 4)
    while pos < n:
        ov = min(xf, pos, len(body) // 2)
        if ov > 1:
            ang = np.linspace(0, np.pi * 0.5, ov, dtype=np.float32)[:, None]
            out[pos - ov:pos] = out[pos - ov:pos] * np.cos(ang) + body[:ov] * np.sin(ang)
        rem = body[ov:]
        take = min(n - pos, len(rem))
        out[pos:pos + take] = rem[:take]
        pos += take
    return out


def add_bed(buf, track_path, t0, t1, db=-18.0, fade_in=0.25, fade_out=0.35, offset_s=0.0):
    src = rms_norm(decode_to_stereo_48k(track_path), -20.0)
    s0 = int(round(t0 * SR))
    s1 = min(len(buf), int(round(t1 * SR)))
    n = s1 - s0
    if n <= 0:
        return
    seg = loop_fill(src, n, offset_s=offset_s)
    fi = min(int(round(fade_in * SR)), n // 3)
    fo = min(int(round(fade_out * SR)), n // 3)
    if fi > 1:
        seg[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
    if fo > 1:
        seg[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    gain = 10.0 ** ((db + 20.0) / 20.0) * 0.1  # relative to -20 dBFS base -> exact dBFS
    # Cleaner: since src is -20 dBFS, scaling by 10**((target_dbfs - (-20))/20) hits exact target_dbfs
    seg *= 10.0 ** ((db - (-20.0)) / 20.0)
    buf[s0:s1] += seg


def add_sfx(buf, name, t, gain_db=-14.0, pan=0.0, max_dur=None):
    p = os.path.join(SFX_DIR, f"{name}.wav")
    if not os.path.exists(p):
        print("MISSING SFX:", p)
        return
    arr = decode_to_stereo_48k(p)
    if max_dur is not None:
        m = int(round(max_dur * SR))
        if len(arr) > m:
            arr = arr[:m].copy()
            fo = min(int(SR * 0.08), len(arr) // 3)
            arr[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    # Apply subtle stereo pan (-1 left .. +1 right)
    l_g = np.cos((pan + 1.0) * np.pi / 4.0) * np.sqrt(2.0)
    r_g = np.sin((pan + 1.0) * np.pi / 4.0) * np.sqrt(2.0)
    scale = 10.0 ** (gain_db / 20.0)
    arr[:, 0] *= scale * l_g
    arr[:, 1] *= scale * r_g
    s0 = int(round(t * SR))
    s1 = min(len(buf), s0 + len(arr))
    if s1 > s0 >= 0:
        buf[s0:s1] += arr[:s1 - s0]


def main():
    vo = decode_to_stereo_48k(os.path.join(BASE, "vo_tight.wav"))
    # Normalize active VO to -18.0 dBFS cleanly
    vo = rms_norm(vo, -18.0)
    n = len(vo)
    dur = n / SR
    print(f"VO length: {dur:.3f}s ({n} samples)")

    # Compute smooth voice speech-envelope ducking curve (ducks music -4.5 dB during speech)
    mono_abs = np.max(np.abs(vo), axis=1)
    win = int(SR * 0.12)
    kernel = np.ones(win, dtype=np.float32) / win
    env = np.convolve(mono_abs, kernel, mode="same")
    speech_mask = np.clip((env - 0.012) / 0.04, 0.0, 1.0)
    duck = 1.0 - 0.38 * speech_mask  # ~ -4.2 dB sidechain duck under active voice

    music = np.zeros((n, 2), dtype=np.float32)
    # 1. Cold Open (0.00 -> 12.02s): sneaky pizzicato caper, HARD STOP before boom!
    add_bed(music, os.path.join(MUS_DIR, "pizz_caper.mp3"), 0.00, 12.02, db=-31.0, fade_in=0.15, fade_out=0.06, offset_s=0.0)
    # 2. Ledger + London Phone Skit (12.90 -> 26.95s): pizzicato caper resumes, HARD SILENCE DROP at 26.95s!
    add_bed(music, os.path.join(MUS_DIR, "pizz_caper.mp3"), 12.90, 26.95, db=-32.0, fade_in=0.18, fade_out=0.04, offset_s=12.5)
    # -- 26.95 -> 29.05s: TOTAL MUSIC SILENCE for Nick's deadpan "...Mostly." punchline! --
    # 3. Kobe Earthquake + 3-Panel Collapse (29.10 -> 46.50s): tense repeating piano suspense!
    add_bed(music, os.path.join(MUS_DIR, "suspense_bed.mp3"), 29.10, 46.50, db=-30.5, fade_in=0.25, fade_out=0.40, offset_s=0.0)
    # 4. Act 4 Moral Finale (46.80 -> end): warm mournful solo piano blooming in final 1.6s!
    add_bed(music, os.path.join(MUS_DIR, "piano_simple.mp3"), 46.80, dur, db=-28.0, fade_in=0.60, fade_out=1.20, offset_s=0.0)
    # Gentle swell on solo piano during final tail (53.8s -> end)
    t_sw = int(round(53.6 * SR))
    if t_sw < n:
        music[t_sw:] *= np.linspace(1.0, 1.35, n - t_sw, dtype=np.float32)[:, None]

    music *= duck[:, None]

    # Warm diegetic & impact SFX layer (~28 deliberate synced events -> ~30-45/min warm Crayon rhythm)
    sfx = np.zeros((n, 2), dtype=np.float32)
    events = [
        # Shot 1: Trading floor + tossing red loss slips into 88888 safe
        ("money_counter", 0.20, -14.0, -0.35, 1.4),
        ("pop_clean",     0.60, -13.0,  0.25, None),
        ("paper_swipe",   3.25, -10.0,  0.30, None),
        ("paper_rustle",  4.50, -11.0,  0.25, None),
        ("paper_swipe",   5.65, -10.0,  0.30, None),
        ("ui_click",      6.35, -11.0,  0.00, None),
        # Shot 2: Barings crest cracking -> sub-bass BOOM into silence
        ("glass_crack",   7.46, -11.0,  0.00, None),
        ("tension_riser", 10.90, -13.0, 0.00, 0.90),
        ("vine_boom",     12.02, -5.0,  0.00, 0.85),
        # Shot 3: Overhead Desk Ledger scroll + dual highlighter + stamp
        ("paper_rustle",  12.95, -9.0,  0.00, None),
        ("paper_swipe",   14.10, -11.0, -0.15, None),
        ("marker_scribble", 15.35, -9.0, 0.15, 0.78),
        ("swish",         16.45, -10.0, 0.20, None),
        ("swish",         17.85, -10.0, -0.20, None),
        ("anvil_drop",    18.46, -11.0, 0.10, None),
        # Shot 4: Diagonal phone split skit + silence drop
        ("whoosh_light",  20.15, -11.0, 0.00, None),
        ("pop_clean",     22.48, -11.0, -0.45, None),
        ("pop_clean",     26.14, -10.0,  0.45, None),
        ("mouse_click",   27.68, -12.0,  0.40, None),  # tiny deadpan eye-blink click in pure silence!
        # Shot 5: Vintage Parchment Map + Kobe earthquake + Nikkei crash
        ("paper_swipe",   29.15, -9.0,  0.00, None),
        ("vine_boom",     31.48, -6.5,  0.30, 0.95),
        ("whoosh_deep",   34.95, -9.5,  0.15, None),
        ("glass_crack",   36.85, -9.0, -0.20, None),
        # Shot 6: 3-Panel Motion-Blurred Escalation (exact 0ms on panel slide impacts!)
        ("whoosh_light",  38.30, -8.5, -0.55, None),
        ("anvil_drop",    38.75, -10.5,-0.55, None),
        ("whoosh_light",  42.00, -8.5,  0.00, None),
        ("anvil_drop",    42.45, -10.0, 0.00, None),
        ("whoosh_light",  44.45, -8.5,  0.55, None),
        ("coin_clink",    44.95, -7.5,  0.55, None),
        # Shot 7: Black Intertitle + single gleaming £1 coin clink on walnut desk
        ("ui_click",      47.35, -14.0, 0.00, None),
        ("ui_click",      48.05, -14.0, 0.00, None),
        ("coin_clink",    51.75, -6.5,  0.00, None),
    ]
    for name, t, gdb, pan, md in events:
        add_sfx(sfx, name, t, gain_db=gdb, pan=pan, max_dur=md)

    mix = vo + music + sfx
    raw_mix = os.path.join(BASE, "_mix_raw.wav")
    final_mix = os.path.join(BASE, "master_audio.wav")
    save_wav_48k(raw_mix, mix)

    # Broadcast master to exact Crayon Capital -18.0 LUFS (-1.5 dBTP, LRA 8)
    subprocess.run([
        "ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", raw_mix,
        "-af", "highpass=f=60,loudnorm=I=-18.0:TP=-1.5:LRA=8",
        "-ar", str(SR), "-ac", "2", final_mix
    ], check=True)
    os.remove(raw_mix)

    # Measure final loudness
    out = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", final_mix, "-af", "loudnorm=print_format=json", "-f", "null", "-"
    ], capture_output=True, text=True).stderr
    idx = out.rfind("{")
    stats = json.loads(out[idx:]) if idx >= 0 else {}
    print(f"MASTER_AUDIO_OK -> {final_mix} | dur={dur:.2f}s | LUFS={stats.get('input_i')} | TP={stats.get('input_tp')} | LRA={stats.get('input_lra')}")


if __name__ == "__main__":
    main()
