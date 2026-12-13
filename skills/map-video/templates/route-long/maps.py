"""maps.py - voice timing -> one baked map clip per map scene.

Each map scene gets map/<m>/shots.json (camera keys, time 0 = clip start) and the film gets
assets/maps.js (clip start/dur, stops, route) - the track per clip is wrapped by build_film.py.
Ship arrives at each stop on the word that names it. Re-run after a new voice, then re-bake.
"""
import json, math, os, re

T = json.load(open("assets/timing.json", encoding="utf-8"))
SEG = {s["id"]: s for s in T["segments"]}
ORDER = [s["id"] for s in T["segments"]]


def W(sid, word):
    k = re.sub(r"[^a-z0-9]", "", word.lower())
    for w in SEG[sid]["words"]:
        if re.sub(r"[^a-z0-9]", "", w["w"].lower()) == k:
            return w["start"]
    raise SystemExit("missing cue %s/%s" % (sid, word))


def S(sid):
    return SEG[sid]["start"]


PAD = 0.7
# stop: (id, label, lat, lng, (seg, word), zoom, side, card image or None)
MAPS = {
    "m1": {"from": S("globe") - PAD, "to": S("people") + PAD, "fly": 4.0, "route": False,
           "start": (0, 115, 1.9),
           "cams": [(("globe", "Indonesia"), -3.0, 117.5, 4.2, 0), (("globe", "Java"), -7.3, 110.5, 5.6, 10),
                    (("globe", "Bali"), -8.4, 115.2, 5.8, 14), (("globe", "Sea"), -5.2, 127.0, 6.2, 18)],
           "stops": [("banda", "Banda Islands", -4.525, 129.90, ("banda", "Banda"), 9.4, "r", None)],
           "card_at": {"banda": ("only", "nutmeg")}},
    "m2": {"from": S("route") - PAD, "to": S("markup") + PAD, "fly": 4.5, "route": True,
           "start": (-4.5, 129.9, 5.2),
           "stops": [("banda", "Banda Islands", -4.525, 129.90, ("route", "Banda"), 5.4, "r", "run"),
                     ("malacca", "Malacca", 2.19, 102.25, ("malacca", "Malacca"), 5.2, "r", "malacca"),
                     ("calicut", "Calicut", 11.25, 75.78, ("calicut", "Calicut"), 5.0, "r", "calicut"),
                     ("alex", "Alexandria", 31.20, 29.92, ("alex", "Alexandria"), 5.0, "r", "alex"),
                     ("venice", "Venice", 45.44, 12.33, ("venice", "Venetian"), 5.4, "r", "venice")],
           "via": {"malacca": [(-5.5, 120.0), (-5.0, 110.0), (-1.0, 105.0)],
                   "calicut": [(5.5, 97.5), (6.0, 88.0), (5.6, 80.5), (8.0, 76.5)],
                   "alex": [(12.6, 60.0), (12.6, 46.0), (13.5, 42.6), (20.0, 38.5), (27.5, 34.0), (29.9, 32.55), (30.6, 31.3)],
                   "venice": [(33.5, 25.0), (36.0, 21.0), (40.0, 19.0), (42.5, 16.0)]}},
    "m3": {"from": S("gama") - PAD, "to": S("magellan") + PAD, "fly": 3.6, "route": True,
           "start": (38.7, -9.15, 4.2),
           "stops": [("lisbon", "Lisbon", 38.70, -9.15, ("gama", "Portugal"), 4.0, "r", None),
                     ("cape", "Cape of Good Hope", -34.36, 18.47, ("gama", "Africa"), 2.9, "r", None),
                     ("calicut", "Calicut", 11.25, 75.78, ("gama", "Calicut"), 3.4, "r", "calicut"),
                     ("malacca", "Malacca", 2.19, 102.25, ("malacca2", "Malacca"), 4.6, "r", "malacca"),
                     ("banda", "Banda Islands", -4.525, 129.90, ("arrive", "Banda"), 5.2, "r", "run")],
           "via": {"cape": [(30.0, -14.0), (10.0, -19.0), (-5.0, -5.0), (-25.0, 8.0)],
                   "calicut": [(-30.0, 35.0), (-12.0, 48.0), (3.0, 60.0)],
                   "malacca": [(8.0, 76.5), (5.6, 80.5), (6.0, 88.0), (5.5, 97.5)],
                   "banda": [(-1.0, 105.0), (-5.0, 110.0), (-5.5, 120.0)]},
           },
    "m4": {"from": S("run") - PAD, "to": S("court") + PAD, "fly": 3.0, "route": True,
           "start": (-4.53, 129.85, 9.6),
           "stops": [("neira", "Banda Neira", -4.525, 129.90, ("run", "Run"), 9.8, "r", None),
                     ("run", "Run", -4.548, 129.68, ("run", "remote"), 10.6, "r", None)],
           "via": {"run": [(-4.58, 129.80)]}},
    "m5": {"from": S("breda") - PAD, "to": S("stuyvesant") + PAD, "fly": 4.0, "route": True,
           "start": (-4.55, 129.68, 6.0),
           "stops": [("run", "Run - kept by the Dutch", -4.548, 129.68, ("breda", "Dutch"), 6.0, "r", "run"),
                     ("ny", "New Amsterdam - kept by England", 40.70, -74.01, ("breda", "Amsterdam"), 6.4, "r", "newamst")],
           "via": {"ny": [(-8.0, 105.0), (-34.5, 18.5), (0.0, -30.0), (25.0, -62.0)]}},
    "m6": {"from": S("poivre") - PAD, "to": S("growers") + PAD, "fly": 4.0, "route": True,
           "start": (-4.53, 129.90, 4.8),
           "stops": [("banda", "Banda Islands", -4.525, 129.90, ("poivre", "Dutch"), 4.8, "r", None),
                     ("mauritius", "Mauritius", -20.25, 57.55, ("poivre", "Mauritius"), 4.8, "r", "poivre"),
                     ("ceylon", "Ceylon", 6.93, 79.85, ("british", "Ceylon"), 4.6, "r", None),
                     ("penang", "Penang", 5.41, 100.33, ("british", "Penang"), 4.8, "r", None),
                     ("grenada", "Grenada", 12.11, -61.68, ("grenada", "Grenada"), 5.0, "r", "grenada")],
           "via": {"mauritius": [(-8.0, 110.0), (-12.0, 90.0)],
                   "ceylon": [(-10.0, 70.0), (2.0, 78.0)],
                   "penang": [(5.6, 88.0), (6.0, 96.0)],
                   "grenada": [(-1.0, 98.0), (-8.0, 75.0), (-34.5, 18.5), (-15.0, -20.0), (5.0, -45.0)]}},
}


def ease(u):
    return 4 * u * u * u if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def off(lat, zoom, px=90):
    return px * (360.0 / (512 * 2 ** zoom)) * math.cos(math.radians(lat))


out = {}
for m, M in MAPS.items():
    t0 = round(M["from"], 2)
    dur = round(M["to"] - M["from"], 2)
    places, route, stops, keys = [], [], [], []

    def addp(lat, lng):
        places.append({"id": "p%d" % len(places), "lat": lat, "lng": lng})
        route.append(places[-1]["id"])
        return len(route) - 1

    def cam(t, lat, lng, zoom, pitch=14, arc=0):
        k = {"t": round(max(0, min(dur, t)), 2), "lat": round(lat - off(lat, zoom), 4), "lng": round(lng, 4), "zoom": zoom, "pitch": pitch, "bearing": 0}
        if arc:
            k["arc"] = arc
        keys.append(k)

    lat0, lng0, z0 = M["start"]
    keys.append({"t": 0, "lat": lat0, "lng": lng0, "zoom": z0, "pitch": 0, "bearing": 0})
    for (cue, la, ln, z, p) in M.get("cams", []):
        cam(W(*cue) - t0 + 0.2, la, ln, z, p)
    prev = None
    for i, (sid, label, lat, lng, cue, zoom, side, img) in enumerate(M["stops"]):
        arrive = round(W(*cue) - t0 + 0.15, 2)
        if i == 0:
            idx = addp(lat, lng)
            if not M.get("cams"):
                cam(max(0.6, arrive), lat, lng, zoom)
            else:
                cam(arrive + 0.6, lat, lng, zoom, 24)
            depart, from_idx = None, None
        else:
            p = M["stops"][i - 1]
            fly = min(M["fly"], max(1.3, arrive - prev - 0.8))
            depart = round(arrive - fly, 2)
            cam(depart, p[2], p[3], p[5] + 0.2)
            from_idx = len(route) - 1
            for (a, b) in M.get("via", {}).get(sid, []):
                addp(a, b)
            idx = addp(lat, lng)
            hop = math.hypot(lat - p[2], (lng - p[3]) * math.cos(math.radians(lat)))
            cam(arrive, lat, lng, zoom, arc=round(min(2.2, 0.2 + hop / 12), 2))
            stops[-1]["leave"] = depart
        card_on = None
        ca = M.get("card_at", {}).get(sid)
        if ca:
            card_on = round(W(*ca) - t0, 2)
            img = img or ("nutmeg" if sid == "banda" and m == "m1" else img)
        stops.append({"id": sid, "label": label, "lat": lat, "lng": lng, "idx": idx, "arrive": arrive, "depart": depart,
                      "from_idx": from_idx, "side": side, "img": img, "card_on": card_on})
        prev = arrive
    last = M["stops"][-1]
    cam(dur, last[2], last[3], last[5] + 0.35)
    keys.sort(key=lambda k: k["t"])
    os.makedirs("map/" + m, exist_ok=True)
    json.dump({"name": m, "fps": 30, "duration": dur, "style": "satellite", "projection": "globe", "width": 1920, "height": 1080,
               "places": places, "keys": keys}, open("map/%s/shots.json" % m, "w"), indent=1)
    out[m] = {"start": t0, "dur": dur, "route": route, "stops": stops, "drawRoute": M["route"]}
    print("%s  %.2f -> %.2f  (%5.1f s)  stops: %s" % (m, t0, t0 + dur, dur, ", ".join("%s@%.1f" % (s["id"], s["arrive"]) for s in stops)))
open("assets/maps.js", "w", encoding="utf-8").write("window.__MAPS = " + json.dumps(out) + ";\n")
print("total map seconds %.1f" % sum(v["dur"] for v in out.values()))
