"""make_shots.py - voice timing -> map camera keys (map/shots.json) + route timing (assets/route.js).

The ship arrives at each stop on the word that names it. The camera holds there, then eases to the
next stop with the same cubic in-out the baker uses, so the ship (drawn live along the sea route)
stays near the middle of the frame. Re-run after a new voice take, then re-bake the map.
"""
import json, math, re

T = json.load(open("assets/timing.json", encoding="utf-8"))
SEG = {s["id"]: s for s in T["segments"]}
DUR = round(T["duration"] + 2.6, 2)


def W(sid, word):
    k = re.sub(r"[^a-z0-9]", "", word.lower())
    for w in SEG[sid]["words"]:
        if re.sub(r"[^a-z0-9]", "", w["w"].lower()) == k:
            return w["start"]
    raise SystemExit("missing cue %s/%s" % (sid, word))


# stop: id, label, lat, lng, segment, cue word, camera zoom, label side
# One traditional reading of the route (after Peter Struck's map, University of Pennsylvania).
STOPS = [
    ("ithaca", "Ithaca", 38.40, 20.68, "ithaca", "Ithaca", 8.3, "l"),
    ("troy", "Troy", 39.957, 26.239, "troy", "Troy", 6.4, "l"),
    ("ismarus", "Ismarus", 40.90, 25.55, "ismarus", "Ismarus", 6.6, "r"),
    ("malea", "Cape Malea", 36.44, 23.20, "malea", "Malea", 6.6, "r"),
    ("cythera", "Cythera", 36.25, 22.99, "cythera", "Cythera", 6.5, "l"),
    ("lotus", "Lotus Eaters", 33.80, 10.85, "lotus", "Lotus", 6.1, "r"),
    ("cyclops", "Polyphemus", 38.02, 12.55, "cyclops", "Sicily", 6.5, "r"),
    ("aeolus", "Aeolus", 38.71, 13.18, "aeolus", "Aeolus", 6.6, "r"),
    ("laest", "Laestrygonians", 36.93, 7.76, "laest", "Laestrygonians", 6.2, "r"),
    ("circe", "Circe's Island", 39.45, 2.75, "circe", "Circe's", 6.4, "r"),
    ("under", "Cimmerians", 41.05, 1.25, "under", "underworld", 6.5, "r"),
    ("sirens", "Sirens", 39.90, 8.45, "sirens", "Sirens", 6.4, "r"),
    ("scylla", "Scylla & Charybdis", 38.25, 15.63, "scylla", "Scylla", 6.8, "r"),
    ("thrinacia", "Thrinacia", 35.90, 14.44, "thrinacia", "Thrinacia", 6.6, "r"),
    ("ogygia", "Ogygia", 36.00, -5.30, "ogygia", "Ogygia", 6.4, "r"),
    ("scheria", "Scheria", 39.62, 19.92, "scheria", "Scheria", 6.3, "r"),
    ("home", "Ithaca", 38.40, 20.68, "home", "sea", 6.7, "l"),
]
# sea waypoints between stop i-1 and stop i (keeps the route off the land)
VIA = {
    "troy": [(37.6, 20.9), (36.25, 22.0), (36.2, 23.6), (37.3, 25.0), (39.3, 25.9)],
    "ismarus": [(40.25, 25.95)],
    "malea": [(40.1, 24.8), (38.6, 24.55), (37.3, 24.0), (36.35, 23.35)],
    "cythera": [],
    "lotus": [(35.6, 21.0), (34.6, 16.5), (34.1, 12.5)],
    "cyclops": [(35.5, 12.0), (37.3, 12.1)],
    "aeolus": [(38.4, 12.6)],
    "laest": [(38.3, 12.0), (37.6, 11.0), (37.3, 9.0)],
    "circe": [(37.6, 5.0), (38.7, 3.2)],
    "under": [(40.3, 2.0)],
    "sirens": [(40.4, 3.0), (40.3, 5.5), (40.0, 7.8)],
    "scylla": [(38.8, 8.3), (38.7, 10.5), (38.9, 13.0), (38.6, 15.3)],
    "thrinacia": [(37.6, 15.6), (36.6, 15.2)],
    "ogygia": [(36.6, 13.2), (37.4, 11.4), (37.5, 8.0), (37.0, 4.0), (36.4, 0.0), (36.0, -3.0), (36.05, -5.0)],
    "scheria": [(36.3, -3.0), (37.3, 3.0), (37.7, 9.0), (37.4, 11.5), (36.6, 15.3), (37.8, 17.5), (39.2, 19.6)],
    "home": [(39.2, 20.3), (38.7, 20.45)],
}


def ease(u):
    return 4 * u * u * u if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def offset_lat(lat, zoom, px):
    # degrees of latitude that move a point px pixels on screen (mercator, 512-px tiles)
    return px * (360.0 / (512 * 2 ** zoom)) * math.cos(math.radians(lat))


places, route, stops_out, keys = [], [], [], []


def add_point(lat, lng):
    pid = "p%d" % len(places)
    places.append({"id": pid, "lat": lat, "lng": lng})
    route.append(pid)
    return len(route) - 1


def cam(t, lat, lng, zoom, pitch=18, bearing=0, arc=0):
    k = {"t": round(t, 2), "lat": round(lat - offset_lat(lat, zoom, 120), 4), "lng": round(lng, 4),
         "zoom": round(zoom, 2), "pitch": pitch, "bearing": bearing}
    if arc:
        k["arc"] = arc
    keys.append(k)


# hook: Europe -> the Mediterranean -> Troy and Ithaca, then the dive to Ithaca
# the bait: the WHOLE route is spilled over the full Mediterranean before the story starts
keys.append({"t": 0, "lat": 44.0, "lng": 14.0, "zoom": 3.3, "pitch": 0, "bearing": 0})
keys.append({"t": W("hook", "ten") - 0.4, "lat": 36.6, "lng": 10.4, "zoom": 4.3, "pitch": 0, "bearing": 0})
keys.append({"t": W("hook", "Follow") + 0.2, "lat": 36.7, "lng": 10.6, "zoom": 4.42, "pitch": 4, "bearing": 0})

prev_arrive = None
for i, (sid, label, lat, lng, seg, word, zoom, side) in enumerate(STOPS):
    arrive = round(W(seg, word) + 0.15, 2)
    if i == 0:
        idx = add_point(lat, lng)
        cam(arrive, lat, lng, zoom, pitch=24, arc=0)
        depart = None
    else:
        gap = arrive - prev_arrive
        fly = min(3.2, max(1.3, gap - 1.2))
        depart = round(arrive - fly, 2)
        p = STOPS[i - 1]
        cam(depart, p[2], p[3], p[6] + 0.25)                      # end of the hold at the last stop
        start_idx = len(route) - 1
        for (a, b) in VIA.get(sid, []):
            add_point(a, b)
        idx = add_point(lat, lng)
        hop = math.hypot(lat - p[2], (lng - p[3]) * math.cos(math.radians(lat)))
        cam(arrive, lat, lng, zoom, arc=round(min(1.2, 0.25 + hop / 9), 2))
        stops_out[-1]["leave"] = depart
    stops_out.append({"id": sid, "label": label, "lat": lat, "lng": lng, "idx": idx, "arrive": arrive,
                      "depart": depart, "from_idx": (None if i == 0 else start_idx), "side": side,
                      "cue_seg": seg, "cue_word": word})
    prev_arrive = arrive

# end: hold on Ithaca, then pull back to the whole route on "Odyssey"
last = STOPS[-1]
cam(W("home", "A") - 0.2, last[2], last[3], last[6] + 0.25)
keys.append({"t": round(W("home", "Odyssey") + 0.2, 2), "lat": 38.0, "lng": 17.6, "zoom": 4.35, "pitch": 4, "bearing": 0, "arc": 0})
keys.append({"t": DUR, "lat": 38.0, "lng": 17.6, "zoom": 4.45, "pitch": 4, "bearing": 0})
keys.sort(key=lambda k: k["t"])

shots = {"name": "med", "fps": 30, "duration": DUR, "style": "satellite", "projection": "globe",
         "width": 1080, "height": 1920, "places": places, "keys": keys}
json.dump(shots, open("map/shots.json", "w"), indent=1)
open("assets/route.js", "w", encoding="utf-8").write(
    "window.__ROUTE = " + json.dumps({"dur": DUR, "route": route, "stops": stops_out}) + ";\n")
print("dur %.2f  places %d  keys %d" % (DUR, len(places), len(keys)))
for s in stops_out:
    print("  %-10s depart %-6s arrive %6.2f" % (s["id"], s["depart"], s["arrive"]))
