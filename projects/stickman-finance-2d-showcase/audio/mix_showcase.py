#!/usr/bin/env python3
"""Mix stickman-finance-2d showcase master audio (-18.0 LUFS, stereo 48kHz).
Combines British Clear 2 Narrator + Boss (Algenib) + Phone-EQ Nick (Puck) VO,
3 ear-verified CC0 music beds with hard silence drop, and warm sfx_vault foley
synced to exact Whisper word timestamps in vo_words.json.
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


def add_bed(buf, track_path, t0, t1, db=-30.0, fade_in=0.25, fade_out=0.35, offset_s=0.0):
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
    vo = rms_norm(vo, -18.0)
    n = len(vo)
    dur = n / SR
    print(f"VO length: {dur:.3f}s ({n} samples)")

    # Smooth sidechain speech-envelope ducking (~ -4.2 dB under active voice)
    mono_abs = np.max(np.abs(vo), axis=1)
    win = int(SR * 0.12)
    kernel = np.ones(win, dtype=np.float32) / win
    env = np.convolve(mono_abs, kernel, mode="same")
    speech_mask = np.clip((env - 0.012) / 0.04, 0.0, 1.0)
    duck = 1.0 - 0.38 * speech_mask

    music = np.zeros((n, 2), dtype=np.float32)
    # 1. Cold Open (0.00 -> 11.20s): sneaky pizzicato caper, HARD STOP right before weekend boom!
    add_bed(music, os.path.join(MUS_DIR, "pizz_caper.mp3"), 0.00, 11.20, db=-31.0, fade_in=0.15, fade_out=0.05, offset_s=0.0)
    # 2. Desk Ledger+Chart + London Phone Skit (11.75 -> 29.55s): pizzicato resumes, HARD SILENCE DROP at 29.55s!
    add_bed(music, os.path.join(MUS_DIR, "pizz_caper.mp3"), 11.75, 29.55, db=-32.0, fade_in=0.18, fade_out=0.04, offset_s=11.8)
    # -- 29.55 -> 31.15s: TOTAL MUSIC SILENCE for Nick's deadpan "...Mostly." punchline! --
    # 3. Kobe Quake + Nikkei Area Chart + 3-Panel Collapse (31.20 -> 51.45s): tense repeating piano suspense!
    add_bed(music, os.path.join(MUS_DIR, "suspense_bed.mp3"), 31.20, 51.45, db=-30.5, fade_in=0.25, fade_out=0.35, offset_s=0.0)
    # 4. Act 4 Moral Finale (51.65 -> end): warm mournful solo piano blooming in final 2.0s!
    add_bed(music, os.path.join(MUS_DIR, "piano_simple.mp3"), 51.65, dur, db=-28.0, fade_in=0.55, fade_out=1.10, offset_s=0.0)
    t_sw = int(round(55.7 * SR))
    if t_sw < n:
        music[t_sw:] *= np.linspace(1.0, 1.38, n - t_sw, dtype=np.float32)[:, None]

    music *= duck[:, None]

    # Warm diegetic & impact SFX layer (~36 synced events -> ~37/min warm Crayon + SCEE chart rhythm)
    sfx = np.zeros((n, 2), dtype=np.float32)
    events = [
        # Shot 1 (0.00 - 6.30s): Trading floor + tossing red loss slips + live odometer ticks
        ("money_counter",   0.18, -14.5, -0.35, 1.3),
        ("pop_clean",       0.60, -13.0, -0.20, None),
        ("pop_clean",       1.98, -12.5, -0.40, None),  # Live loss odometer card pop
        ("paper_swipe",     2.60, -10.5,  0.30, None),
        ("paper_rustle",    3.70, -11.0,  0.25, None),
        ("paper_swipe",     4.80, -10.5,  0.30, None),
        ("ui_click",        5.60, -11.0,  0.35, None),  # Safe 88888 dial lock
        # Shot 2 (6.30 - 11.65s): Barings crest crack + Equity vs Loss bar chart -> BOOM
        ("glass_crack",     6.55, -10.5, -0.35, None),
        ("pop_clean",       6.95, -12.0,  0.35, None),  # Equity £470M bar
        ("swish",           7.60, -12.5,  0.35, None),  # Insolvency dashed threshold line
        ("whoosh_light",    8.40, -11.0,  0.40, None),  # Loss £827M bar blasting past limit
        ("anvil_drop",      9.85, -10.5,  0.40, None),  # INSOLVENT stamp slam
        ("vine_boom",      11.20,  -5.5,  0.00, 0.70),  # Single weekend collapse boom
        # Shot 3 (11.65 - 22.35s): Overhead desk — Right Escalation Chart + Left 88888 Ledger
        ("paper_rustle",   11.72, -10.0,  0.00, None),
        ("pop_clean",      11.98, -12.0,  0.40, None),  # 1992 £2M bar
        ("pop_clean",      12.75, -12.0,  0.42, None),  # 1993 £23M bar
        ("pop_clean",      13.45, -11.5,  0.45, None),  # 1994 £208M bar
        ("whoosh_light",   14.05, -10.5,  0.45, None),  # 1995 £827M bar shoots past £470M equity line
        ("pop_clean",      14.70, -11.0,  0.50, None),  # 413x callout pin
        ("paper_swipe",    15.35, -10.5, -0.35, None),  # Ledger scroll begins
        ("marker_scribble",17.90,  -9.0, -0.35, 0.75),  # Crimson circle around 88888
        ("swish",          19.60, -10.0, -0.30, None),  # Yellow highlighter sweep ("Off the books")
        ("swish",          20.45, -10.5, -0.25, None),  # Crimson highlighter sweep
        ("anvil_drop",     21.15, -10.5, -0.30, None),  # INVISIBLE TO LONDON stamp slam
        # Shot 4 (22.35 - 31.15s): Diagonal split phone skit + HARD SILENCE DROP
        ("whoosh_light",   22.38, -11.0,  0.00, None),
        ("pop_clean",      23.52, -11.5, -0.45, None),  # Boss speech bubble
        ("pop_clean",      28.37, -10.5,  0.45, None),  # Nick "Pure skill."
        ("mouse_click",    29.96, -12.0,  0.40, None),  # Tiny eye-blink click in pure silence!
        # Shot 5 (31.15 - 41.45s): Vintage Parchment Map + Kobe quake + Pro Nikkei 225 Area Chart
        ("paper_swipe",    31.20,  -9.5,  0.00, None),
        ("vine_boom",      34.25,  -6.5,  0.30, 0.90),  # Kobe earthquake shockwave
        ("pop_clean",      36.45, -11.5,  0.40, None),  # Nikkei 225 card pop
        ("whoosh_deep",    37.35,  -9.5,  0.35, None),  # Nikkei -7.0% plunge draw
        ("glass_crack",    40.30,  -9.0, -0.10, None),  # 88888 secret bet exploded!
        # Shot 6 (41.45 - 51.60s): 3-Panel Motion-Blurred Escalation (0ms on impact!)
        ("whoosh_light",   41.45,  -8.5, -0.55, None),
        ("anvil_drop",     41.90, -10.5, -0.55, None),  # Panel 1: £827M VANISHED
        ("whoosh_light",   45.85,  -8.5,  0.00, None),
        ("anvil_drop",     46.30, -10.0,  0.00, None),  # Panel 2: COLLAPSED OVERNIGHT
        ("whoosh_light",   48.85,  -8.5,  0.55, None),
        ("coin_clink",     49.32,  -7.5,  0.55, None),  # Panel 3: SOLD FOR £1
        # Shot 7 (51.60 - 57.92s): Black Intertitle + sunlit walnut desk £1 coin drop
        ("ui_click",       52.00, -14.0,  0.00, None),
        ("ui_click",       52.75, -14.0,  0.00, None),
        ("coin_clink",     55.20,  -6.5,  0.00, None),  # Gleaming £1 coin clinks on desk
    ]
    for name, t, gdb, pan, md in events:
        add_sfx(sfx, name, t, gain_db=gdb, pan=pan, max_dur=md)

    mix = vo + music + sfx
    raw_mix = os.path.join(BASE, "_mix_raw.wav")
    final_mix = os.path.join(BASE, "master_audio.wav")
    preview_mp3 = os.path.join(BASE, "master_preview.mp3")
    save_wav_48k(raw_mix, mix)

    # Broadcast master to exact -18.0 LUFS (-1.5 dBTP, LRA 8)
    subprocess.run([
        "ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", raw_mix,
        "-af", "highpass=f=60,loudnorm=I=-18.0:TP=-1.5:LRA=8",
        "-ar", str(SR), "-ac", "2", final_mix
    ], check=True)
    os.remove(raw_mix)

    # Lightweight MP3 preview so we can verify directly by ear
    subprocess.run([
        "ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", final_mix,
        "-b:a", "128k", preview_mp3
    ], check=True)

    # Measure final loudness cleanly
    out = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", final_mix, "-af", "loudnorm=print_format=json", "-f", "null", "-"
    ], capture_output=True, text=True).stderr
    idx0 = out.rfind("{")
    idx1 = out.rfind("}")
    stats = json.loads(out[idx0:idx1 + 1]) if (idx0 >= 0 and idx1 > idx0) else {}
    print(f"MASTER_AUDIO_OK -> {final_mix} | dur={dur:.2f}s | LUFS={stats.get('input_i')} | TP={stats.get('input_tp')} | LRA={stats.get('input_lra')}")


if __name__ == "__main__":
    main()
