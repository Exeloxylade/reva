#!/usr/bin/env python3
"""build_film.py - src/film.html -> index.html: fill durations, add swish/tick sounds from route timing,
and wrap the baked map track as a JS global."""
import json, wave, contextlib, os

T = json.load(open("assets/timing.json", encoding="utf-8"))
RT = json.loads(open("assets/route.js", encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";"))
dur = RT["dur"]
try:
    with contextlib.closing(wave.open("assets/music.wav")) as wf:
        mlen = wf.getnframes() / float(wf.getframerate())
except Exception:
    mlen = dur

if os.path.exists("map/med-track.json"):
    open("assets/med-track.js", "w", encoding="utf-8").write(
        "window.__MED_TRACK = " + open("map/med-track.json", encoding="utf-8").read() + ";\n")

sfx = []
def add(f, at, vol, d):
    sfx.append('<audio id="x%d" class="clip" src="assets/%s.wav" data-start="%.2f" data-duration="%.2f" data-volume="%.2f"></audio>'
               % (len(sfx), f, max(0.05, at), d, vol))
for i, s in enumerate(RT["stops"]):
    if s["depart"] is not None:
        add("swell_" + "abc"[i % 3], s["depart"] - 0.1, 0.30, 1.0)
    add("pop_" + "ab"[i % 2], s["arrive"], 0.15, 0.3)
segs = {s["id"]: s for s in T["segments"]}
ten = next(w["start"] for w in segs["hook"]["words"] if w["w"].lower().startswith("ten"))
ody = next(w["start"] for w in segs["home"]["words"] if w["w"].lower().startswith("odyssey"))
add("hit", ten, 0.16, 1.0)
add("swell_long", ody - 1.6, 0.40, 2.0); add("hit", ody - 0.2, 0.16, 1.0)

h = open("src/film.html", encoding="utf-8").read()
for k, v in {"__VDUR__": round(T["duration"], 2), "__MDUR__": round(min(dur, mlen), 2), "__DUR__": dur}.items():
    h = h.replace(k, str(v))
h = h.replace("<!--SFX-->", "\n  ".join(sfx))
open("index.html", "w", encoding="utf-8").write(h)
print("index.html %.2f s, %d sounds" % (dur, len(sfx)))
