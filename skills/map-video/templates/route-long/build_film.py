#!/usr/bin/env python3
"""build_film.py - scene plan (keyed to spoken words) -> assets/plan.js + index.html.

Every time in the film comes from assets/timing.json through W(seg, word) / S(seg). New voice
take -> python maps.py (re-bake maps) -> python build_film.py -> render.
"""
import json, re, os, wave, contextlib

T = json.load(open("assets/timing.json", encoding="utf-8"))
SEG = {s["id"]: s for s in T["segments"]}
IDS = [s["id"] for s in T["segments"]]
VDUR = round(T["duration"], 2)
DUR = round(VDUR + 3.0, 2)
MAPS = json.loads(open("assets/maps.js", encoding="utf-8").read().split("=", 1)[1].strip().rstrip(";"))


def W(sid, word, k=0):
    key = re.sub(r"[^a-z0-9]", "", word.lower())
    hits = [w["start"] for w in SEG[sid]["words"] if re.sub(r"[^a-z0-9]", "", w["w"].lower()) == key]
    if not hits:
        raise SystemExit("missing cue %s/%s" % (sid, word))
    return round(hits[min(k, len(hits) - 1)], 2)


def S(sid):
    return round(SEG[sid]["start"], 2)


def E(sid):
    i = IDS.index(sid)
    return round(SEG[IDS[i + 1]]["start"], 2) if i + 1 < len(IDS) else DUR


def bg(img, on, kb=None):
    return {"img": img, "on": on, "kb": kb}


def tx(text, on, cls="big", off=None, x=None, y=None):
    return {"text": text, "on": on, "off": off, "cls": cls, "x": x, "y": y}


def card(img, on, off=None, x=1180, y=230, w=620, h=420, rot=2, tab=""):
    return {"img": img, "on": on, "off": off, "x": x, "y": y, "w": w, "h": h, "rot": rot, "tab": tab}


def year(text, on, off=None):
    return tx(text, on, "year", off)


def stamp(text, on, off=None, x=90, y=640):
    return tx(text, on, "stamp", off, x, y)


def chip(text, on, i, off=None, x=1360):
    return tx(text, on, "chip", off, x, (330 if x < 400 else 300) + i * 84)


SC = []


def art(a, b, bgs, items=(), cards=(), counts=(), dots=None, dark=0.45):
    SC.append({"kind": "art", "a": a, "b": b, "bg": list(bgs), "items": list(items), "cards": list(cards),
               "counts": list(counts), "dots": dots, "dark": dark})


def slate(seg, n, title, sub, img):
    SC.append({"kind": "slate", "a": S(seg) - 0.3, "b": E(seg) + 0.1, "n": n, "title": title, "sub": sub, "img": img})


def mapsc(m, a, b, items=(), cards=()):
    SC.append({"kind": "map", "m": m, "a": a, "b": b, "items": list(items), "cards": list(cards)})


# ---------------------------------------------------------------- the film
art(0, S("ch1") - 0.2,
    [bg("breda", 0), bg("run", W("hook", "Indonesia") - 0.3), bg("newamst", W("hook", "swampy") - 0.2),
     bg("manhattan", W("hook", "Manhattan") - 0.3), bg("run", W("hook", "So") - 0.2), bg("nutmeg", W("hook", "Nutmeg") - 0.25)],
    [tx("1667", 0.5, "huge", W("hook", "England") - 0.2), tx("Two empires. One deal.", W("hook", "two"), "kick", W("hook", "England") - 0.2),
     tx("A tiny island in Indonesia", W("hook", "tiny"), "kick", W("hook", "In", 1) - 0.1),
     stamp("SMALLER THAN AN AIRPORT", W("hook", "smaller"), W("hook", "In", 1) - 0.1),
     tx("New Amsterdam", W("hook", "New") - 0.1, "big", W("hook", "Today") - 0.1),
     tx("= Manhattan", W("hook", "Manhattan") - 0.1, "big", W("hook", "So") - 0.2),
     tx("Worth New York?", W("hook", "worth"), "big", W("hook", "One") - 0.1),
     tx("NUTMEG.", W("hook", "Nutmeg") - 0.05, "huge")])
slate("ch1", "01", "The only place on Earth", "The Banda Islands", "perken")
mapsc("m1", S("globe") - 0.4, S("people"),
      [tx("The Banda Sea", W("globe", "Banda") - 0.1, "kick", S("banda") + 2.0),
       tx("Walk across most of them in an hour", W("banda", "walk"), "kick", S("only") - 0.1),
       stamp("ONLY HERE", W("only", "Only") - 0.1, None, 90, 700)])
art(S("people") - 0.3, S("ch2") - 0.2,
    [bg("spices", S("people") - 0.3), bg("nutmeg", S("seed") - 0.2), bg("harvest", S("harvest") - 0.2), bg("market", S("why") - 0.2)],
    [tx("Traded with Java, Malaya, China, Arabia", W("people", "traded"), "kick", W("people", "Their") - 0.2),
     chip("RICE", W("people", "rice"), 0, S("seed") - 0.2), chip("CLOTH", W("people", "cloth"), 1, S("seed") - 0.2), chip("METAL", W("people", "metal"), 2, S("seed") - 0.2),
     tx("Rich. Busy. Free.", W("people", "rich"), "big", S("seed") - 0.2),
     tx("One fruit, two spices", W("seed", "two"), "kick", S("harvest") - 0.2),
     chip("SEED = NUTMEG", W("seed", "nutmeg"), 0, S("harvest") - 0.2), chip("RED LACE = MACE", W("seed", "mace"), 1, S("harvest") - 0.2),
     stamp("ALMOST LIKE GOLD", W("seed", "gold") - 0.1, S("harvest") - 0.2),
     tx("Still picked by hand", W("harvest", "farmers"), "kick", S("why") - 0.2),
     chip("DRIED FOR WEEKS", W("harvest", "dried"), 0, S("why") - 0.2),
     tx("Why Europe paid", S("why") + 0.1, "kick", None),
     chip("FOOD", W("why", "food"), 0), chip("WINE", W("why", "wine"), 1), chip("FEASTS", W("why", "feasts"), 2), chip("MEDICINE", W("why", "medicine"), 3),
     stamp("A PLAGUE CURE? NO.", W("why", "not") - 0.1)],
    [card("perken", W("people", "Banda") - 0.2, W("people", "Their") - 0.2, tab="Banda, Dutch map, 1600s")])
slate("ch2", "02", "The long road", "From Banda to Venice", "alex")
mapsc("m2", S("route") - 0.4, S("markup"),
      [tx("A chain of traders", W("route", "chain") - 0.1, "kick", S("nobody") + 3.5),
       stamp("NOBODY KNEW WHERE IT GREW", W("nobody", "nobody") - 0.1, S("malacca") - 0.3, 90, 760),
       tx("Venice grew rich", S("venicerich") + 0.1, "kick", None)])
art(S("markup") - 0.3, S("ch3") - 0.2,
    [bg("market", S("markup") - 0.3), bg("alex", S("blocked") - 0.2)],
    [tx("Every hand took a cut", W("markup", "Every"), "big", W("markup", "By") - 0.1),
     tx("The price multiplied", W("markup", "multiplied") - 0.1, "big", W("markup", "Whoever") - 0.2),
     stamp("SKIP THE MIDDLEMEN", W("markup", "skip") - 0.1, S("blocked") - 0.2),
     year("1453", W("blocked", "after 1453") - 0.05, None), tx("Constantinople falls", W("blocked", "Constantinople"), "kick", None),
     stamp("FIND A NEW WAY", W("blocked", "new") - 0.1)])
slate("ch3", "03", "The race to the islands", "Portugal, Spain, the Dutch", "calicut")
mapsc("m3", S("gama") - 0.4, S("magellan"),
      [year("1498", W("gama", "In 1498") - 0.05, S("columbus") - 0.1), tx("Vasco da Gama", W("gama", "Vasco"), "kick", S("columbus") - 0.1),
       year("1492", W("columbus", "in 1492") - 0.05, S("malacca2") - 0.1), tx("Columbus sails west", W("columbus", "Columbus"), "kick", S("malacca2") - 0.1),
       stamp("FOUND THE AMERICAS INSTEAD", W("columbus", "Americas") - 0.1, S("malacca2") - 0.1, 96, 740),
       year("1511", W("malacca2", "In 1511") - 0.05, S("arrive") - 0.1), year("1512", W("arrive", "in 1512") - 0.05, None),
       stamp("FIRST EUROPEANS IN BANDA", W("arrive", "first") - 0.1, None, 90, 760)],
      [card("columbus", W("columbus", "Columbus") - 0.2, S("malacca2") - 0.2, 96, 330, 560, 360, -2, "Columbus lands, 1492")])
art(S("magellan") - 0.3, S("ch4") - 0.2,
    [bg("shipEIC", S("magellan") - 0.3), bg("vocships", S("dutch") - 0.2), bg("vocships", S("monopoly") - 0.2, "in")],
    [year("1519", W("magellan", "In 1519") - 0.05, S("dutch") - 0.2), tx("Magellan sails west", W("magellan", "Magellan"), "kick", S("dutch") - 0.2),
     chip("KILLED ON THE WAY", W("magellan", "killed"), 0, S("dutch") - 0.2, 96), chip("ONE SHIP CAME HOME", W("magellan", "one"), 1, S("dutch") - 0.2, 96),
     stamp("FIRST TRIP AROUND THE WORLD", W("magellan", "voyage") - 0.1, S("dutch") - 0.2),
     year("1602", W("dutch", "In 1602") - 0.05, S("vocbig") - 0.2), tx("The VOC", W("dutch", "VOC") - 0.05, "big", S("vocbig") - 0.2),
     chip("ARMIES", W("dutch", "armies"), 0, S("vocbig") - 0.2), chip("FORTS", W("dutch", "forts"), 1, S("vocbig") - 0.2), chip("TREATIES", W("dutch", "treaties"), 2, S("vocbig") - 0.2),
     stamp("A COMPANY THAT ACTED LIKE A COUNTRY", W("dutch", "company") - 0.1, S("vocbig") - 0.2),
     tx("One of the largest trading companies ever", W("vocbig", "largest") - 0.2, "kick", S("monopoly") - 0.2),
     tx("All of it.", W("monopoly", "all") - 0.1, "huge")],
    [card("magellan", W("magellan", "Magellan") - 0.2, S("dutch") - 0.2, 1240, 200, 480, 600, 2, "Ferdinand Magellan"),
     card("voc", W("vocbig", "VOC") - 0.2, S("monopoly") - 0.2, tab="East India House, Amsterdam")])
slate("ch4", "04", "The island of Run", "The English foothold", "run")
mapsc("m4", S("run") - 0.4, S("court"),
      [tx("The smallest, most remote", W("run", "smallest"), "kick", S("runsize") - 0.1),
       stamp("ENGLISH FLAG", W("run", "flag") - 0.1, S("runsize") - 0.1, 90, 760),
       stamp("ABOUT 3 KM LONG", W("runsize", "three") - 0.1, None, 90, 760),
       chip("NO RIVER", W("runsize", "river"), 0), chip("NO HARBOUR", W("runsize", "harbour"), 1),
       chip("IN THE KING'S TITLES", W("runsize", "titles") - 0.4, 2)])
art(S("court") - 0.3, S("ch5") - 0.2,
    [bg("shipEIC", S("court") - 0.3), bg("run", S("courtend") - 0.2), bg("vocships", S("london") - 0.2)],
    [year("1616", W("court", "In 1616") - 0.05, S("courtend") - 0.2), tx("Nathaniel Courthope", W("court", "Nathaniel"), "kick", S("courtend") - 0.2),
     chip("A FEW DOZEN MEN", W("court", "dozen") - 0.2, 0, S("courtend") - 0.2), chip("ALMOST NO FOOD", W("court", "food") - 0.2, 1, S("courtend") - 0.2),
     chip("NO FRESH WATER", W("court", "water") - 0.2, 2, S("courtend") - 0.2),
     stamp("HELD OUT 4+ YEARS", W("court", "four") - 0.1, S("courtend") - 0.2),
     year("1620", W("courtend", "in 1620") - 0.05, S("london") - 0.2), stamp("COURTHOPE KILLED", W("courtend", "killed") - 0.1, S("london") - 0.2),
     tx("London: furious", W("london", "London"), "big", W("london", "But") - 0.1), tx("The Dutch were too strong", W("london", "Dutch") - 0.2, "big")])
slate("ch5", "05", "The conquest", "Banda, 1621", "coen")
art(S("coen") - 0.3, S("ch6") - 0.2,
    [bg("vocships", S("coen") - 0.3, "in"), bg(None, S("leaders") - 0.2), bg("run", S("fled") - 0.2), bg("perken", S("perken") - 0.2),
     bg("nutmeg", S("control") - 0.2), bg("belgica", S("belgica") - 0.2)],
    [year("1621", W("coen", "In 1621") - 0.05, S("leaders") - 0.2), tx("Jan Pieterszoon Coen", W("coen", "Jan"), "kick", S("leaders") - 0.2),
     chip("A FLEET", W("coen", "fleet") - 0.1, 0, S("leaders") - 0.2, 96), chip("AN ARMY", W("coen", "army") - 0.1, 1, S("leaders") - 0.2, 96),
     tx("The orang kaya", W("leaders", "orang") - 0.1, "kick", S("massacre") - 0.2),
     tx("village elders executed", W("leaders", "executed") - 0.1, "sub", S("massacre") - 0.2, 96, 560),
     tx("Banda's people", W("massacre", "Historians") - 0.2, "kick", S("fled") - 0.2),
     tx("1 dot = 100 people", W("massacre", "fifteen"), "sub", S("fled") - 0.2, 96, 860),
     tx("Survivors fled", W("fled", "fled") - 0.2, "big", S("perken") - 0.2),
     tx("Perken: plantations", W("perken", "perken") - 0.1, "kick", S("control") - 0.2),
     stamp("NUTMEG HAD ONE OWNER", W("perken", "owner") - 0.4, S("perkenier") - 0.1),
     stamp("BUY LOW. SELL IN AMSTERDAM.", W("perkenier", "sold") - 0.2, S("control") - 0.2),
     stamp("SOAKED IN LIME", W("control", "lime") - 0.1, S("belgica") - 0.2),
     tx("No one could plant them anywhere else", W("control", "plant") - 0.2, "kick", S("belgica") - 0.2),
     tx("Fort Belgica, Banda Neira", W("belgica", "Fort") - 0.1, "kick", None),
     stamp("~150 YEARS OF CONTROL", W("belgica", "century") - 0.1)],
    [card("coen", W("coen", "Jan") - 0.2, S("leaders") - 0.2, 1240, 180, 480, 620, 2, "J. P. Coen"),
     card("belgica", W("belgica", "Above") - 0.1, W("belgica", "Fort") - 0.2, 1180, 230, 620, 420, -2, "Banda Neira")],
    [{"on": W("leaders", "forty") - 0.1, "end": W("leaders", "four") + 0.4, "from": 0, "to": 44, "off": S("massacre") - 0.2, "x": 90, "y": 360, "fmt": "int"},
     {"on": W("massacre", "fifteen"), "end": W("massacre", "thousand") + 0.3, "from": 0, "to": 15000, "off": W("massacre", "thousand", 1) - 0.1, "x": 90, "y": 360, "fmt": "int"},
     {"on": W("massacre", "thousand", 1) - 0.1, "end": W("massacre", "remained") + 0.4, "from": 15000, "to": 1000, "off": S("fled") - 0.2, "x": 90, "y": 360, "fmt": "int", "red": 1}],
    {"on": W("massacre", "fifteen"), "drop": W("massacre", "thousand", 1) - 0.1, "dropEnd": W("massacre", "remained") + 0.6, "off": S("fled") - 0.2, "n": 150, "keep": 10})
slate("ch6", "06", "The swap", "Run for Manhattan", "breda")
art(S("wars") - 0.3, S("breda") - 0.2,
    [bg("newamst", S("wars") - 0.3), bg("shipEIC", S("threewars") - 0.2)],
    [year("1664", W("wars", "In 1664") - 0.05, S("threewars") - 0.2), tx("New Amsterdam", W("wars", "New") - 0.1, "kick", S("threewars") - 0.2),
     stamp("TAKEN WITHOUT A FIGHT", W("wars", "fight") - 0.3, S("threewars") - 0.2),
     tx("3 wars at sea", W("threewars", "three") - 0.1, "big", None), chip("ASIA", W("threewars", "Asia"), 0), chip("AFRICA", W("threewars", "Africa"), 1), chip("THE AMERICAS", W("threewars", "Americas"), 2)])
mapsc("m5", S("breda") - 0.4, S("stuyvesant"),
      [year("1667", W("breda", "In 1667") - 0.05, None), tx("Treaty of Breda", W("breda", "Treaty"), "kick", None)],
      [card("breda", W("breda", "Treaty") - 0.2, W("breda", "Each") + 0.6, 1200, 230, 600, 400, 2, "Peace of Breda, 1667")])
art(S("stuyvesant") - 0.3, S("ch7") - 0.2,
    [bg("newamst", S("stuyvesant") - 0.3), bg("manhattan", S("ny") - 0.2), bg("manhattan", S("nygrow") - 0.2, "out")],
    [tx("Peter Stuyvesant", W("stuyvesant", "Peter"), "kick", S("ny") - 0.2), stamp("HE SIGNED THE SURRENDER", W("stuyvesant", "signed") - 0.2, S("ny") - 0.2),
     tx("New York", W("ny", "York") - 0.15, "huge", W("ny", "At") - 0.1), stamp("THE DUTCH THOUGHT THEY WON", W("ny", "better") - 0.3, S("nygrow") - 0.2),
     tx("The biggest city in the U.S.", W("nygrow", "biggest") - 0.2, "big")],
    [card("stuyvesant", W("stuyvesant", "Peter") - 0.2, S("ny") - 0.2, 1240, 180, 480, 620, 2, "Peter Stuyvesant")])
slate("ch7", "07", "The secret escapes", "How the monopoly ended", "poivre")
mapsc("m6", S("poivre") - 0.4, S("growers"),
      [year("1770", W("poivre", "In 1770") - 0.05, S("british") - 0.1), tx("Pierre Poivre", W("poivre", "Pierre"), "kick", S("british") - 0.1),
       stamp("SMUGGLED SEEDLINGS", W("poivre", "smuggled") - 0.1, S("british") - 0.1, 90, 760),
       tx("The British carry trees west", W("british", "carried") - 0.2, "kick", S("grenada") - 0.1),
       stamp("NUTMEG ON THE FLAG", W("grenada", "flag") - 0.3, None, 90, 760)])
art(S("growers") - 0.3, DUR,
    [bg("spices", S("growers") - 0.3), bg("market", S("fall") - 0.2), bg("run", S("today") - 0.2), bg("kei", S("legacy") - 0.2),
     bg("vocships", S("lesson") - 0.2), bg("calicut", W("lesson", "ships") - 0.1), bg("columbus", W("lesson", "explorers") - 0.1),
     bg("voc", W("lesson", "company") - 0.1), bg("perken", W("lesson", "destroyed") - 0.1), bg("manhattan", S("end") - 0.2),
     bg("nutmeg", W("end", "All") - 0.2)],
    [tx("Where nutmeg grows today", S("growers") + 0.1, "kick", S("fall") - 0.2),
     chip("INDONESIA", W("growers", "Indonesia"), 0, S("fall") - 0.2), chip("INDIA", W("growers", "India"), 1, S("fall") - 0.2),
     chip("SRI LANKA", W("growers", "Sri"), 2, S("fall") - 0.2), chip("GRENADA", W("growers", "Grenada"), 3, S("fall") - 0.2),
     stamp("INDONESIA: STILL A TOP PRODUCER", W("growers", "biggest") - 0.3, S("fall") - 0.2),
     stamp("THE PRICE FELL", W("fall", "fell") - 0.2, S("today") - 0.2), tx("From wars to a kitchen drawer", W("fall", "kitchen") - 0.4, "big", S("today") - 0.2),
     tx("Banda today", S("today") + 0.1, "kick", S("legacy") - 0.2), tx("Quiet.", W("today", "quiet") - 0.1, "big", S("legacy") - 0.2),
     tx("The Kei Islands", W("legacy", "Kei") - 0.1, "kick", S("lesson") - 0.2), stamp("THE BANDANESE LANGUAGE SURVIVES", W("legacy", "language") - 0.2, S("lesson") - 0.2),
     tx("One seed", W("lesson", "single") - 0.1, "kick", S("end") - 0.2),
     chip("SHIPS AROUND AFRICA", W("lesson", "ships") - 0.1, 0, S("end") - 0.2), chip("EXPLORERS ACROSS OCEANS", W("lesson", "explorers") - 0.1, 1, S("end") - 0.2),
     chip("A COMPANY LIKE A STATE", W("lesson", "company") - 0.1, 2, S("end") - 0.2), chip("A PEOPLE DESTROYED", W("lesson", "destroyed") - 0.1, 3, S("end") - 0.2),
     tx("One of the richest cities on Earth", W("end", "richest") - 0.3, "big", W("end", "All") - 0.2),
     tx("ALL BECAUSE OF A SEED.", W("end", "All") - 0.05, "huge")])

# ---------------------------------------------------------------- sound: soft kit
sfx = []
def add(f, at, vol, d):
    sfx.append('<audio id="x%d" class="clip" src="assets/%s.wav" data-start="%.2f" data-duration="%.2f" data-volume="%.2f"></audio>' % (len(sfx), f, max(0.05, at), d, vol))
for i, s in enumerate(SC[1:]):
    add("swell_" + "abc"[i % 3], s["a"] - 0.35, 0.28, 1.0)
for s in SC:
    for it in s.get("items", []):
        if it["cls"] in ("huge", "year"):
            add("hit", it["on"], 0.15, 1.0)
        elif it["cls"] in ("stamp",):
            add("hit", it["on"], 0.10, 1.0)
        elif it["cls"] == "chip":
            add("pop_" + "ab"[len(sfx) % 2], it["on"], 0.13, 0.3)
    if s["kind"] == "map":
        M = MAPS[s["m"]]
        for st in M["stops"]:
            add("pop_a", M["start"] + st["arrive"], 0.15, 0.3)
            if st["depart"] is not None:
                add("swell_" + "abc"[len(sfx) % 3], M["start"] + st["depart"] - 0.1, 0.26, 1.0)

open("assets/plan.js", "w", encoding="utf-8").write("window.__PLAN = " + json.dumps({"dur": DUR, "scenes": SC}) + ";\n")
trk = []
for m in MAPS:
    p = "map/%s/%s-track.json" % (m, m)
    if os.path.exists(p):
        trk.append("window.__TRK[%s] = %s;" % (json.dumps(m), open(p, encoding="utf-8").read()))
open("assets/tracks.js", "w", encoding="utf-8").write("window.__TRK = {};\n" + "\n".join(trk) + "\n")
try:
    with contextlib.closing(wave.open("assets/music.wav")) as wf:
        mlen = wf.getnframes() / float(wf.getframerate())
except Exception:
    mlen = DUR
vids = "\n  ".join('<video id="mv_%s" class="full clip mapv" src="assets/%s.mp4" data-start="%.2f" data-duration="%.2f" muted playsinline></video>'
                   % (m, m, MAPS[m]["start"], MAPS[m]["dur"]) for m in MAPS)
h = open("src/film.html", encoding="utf-8").read()
h = h.replace("<!--MAPVIDEOS-->", vids).replace("<!--SFX-->", "\n  ".join(sfx))
for k, v in {"__VDUR__": VDUR, "__MDUR__": round(min(DUR, mlen), 2), "__DUR__": DUR}.items():
    h = h.replace(k, str(v))
open("index.html", "w", encoding="utf-8").write(h)
print("index.html %.2f s, %d scenes, %d sounds, %d tracks" % (DUR, len(SC), len(sfx), len(trk)))
