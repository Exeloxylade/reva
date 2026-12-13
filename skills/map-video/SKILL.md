---
name: map-video
description: "Odysseus-style satellite animated map & route-story video skill (`map-video`): real Esri/MapLibre satellite flights, glowing dashed sea/land routes, stop-by-stop pins, picture cards, globe-to-street dives, and live HTML overlays (templates: `route-short` for 9:16 Odysseus-style journey Shorts, `route-long` for 16:9 multi-map films). Use whenever building a satellite flight, route journey (Odysseus style), travel guide, or globe-to-street animated map. For flat 2D offline Natural Earth vector maps (Stickman Finance 2D / Editorial themes), use `vector-world-map`."
---

# Map video: research -> plan -> bake -> build -> test -> render

Tested on this Windows machine (both 60 s city-spot flights and viral Odysseus-style vertical `route-short` & 16:9 `route-long` journeys).

> **REVA Map Skill Routing (Use the Right Proven Engine — NEVER Hand-Code Fake Maps!):**
> - **Odysseus Satellite Route / Globe-to-Street Flight:** Use **this skill (`skills/map-video/`)** — real satellite tiles via `bake-map.mjs`, `templates/route-short/` (Odysseus 9:16), `templates/route-long/` (16:9).
> - **Stickman Finance 2D / Editorial 2D Offline Vector World Map:** Use **[`vector-world-map`](../vector-world-map/SKILL.md)** (`lab/kit/reva_world_map.js` + `lab/kit/geo/countries-50m.json` — `< 1 ms/frame` real Natural Earth 241-country map in `vintage-parchment`, `editorial-white`, or `obsidian-radar` theme).
> - **Texas / ERCOT Data-Center Grid Map:** Use **[`editorial-datacenter-map`](../editorial-datacenter-map/SKILL.md)** (`lab/patterns/editorial-datacenter-map/editorial_map_kit.js`).
> - **One-Command Paper Route Clip:** Use **[`animated-map`](../animated-map/SKILL.md)** (`Automated Lunch Free` `scripts/make-map.js`).

> **Style Adaptation:** When embedding a baked `map-video` clip inside a REVA project (`projects/<slug>/`), adapt card typography, accent colors, and audio (`lab/kit/reva_sfx.py` / `wp_master_mix.py`) to match that project's pinned `project.json` -> `style.json`.

## How it fits together

```
research.md (facts + coords) -> shots.json (camera keys) -> bake-map.mjs -> <map>.mp4 + <map>-track.json
                                film.json (spots, text, times) ----------> build-map-film.mjs -> index.html
make_audio.py (3d-motion-video skill) -> assets/*.wav  -----------------------^
index.html -> hyperframes check -> snapshot -> render -> audio measure
```

| File | Job |
|---|---|
| `scripts/bake-map.mjs` | Flies MapLibre over satellite tiles in headless Chrome, writes MP4 + where every place is on screen each frame |
| `scripts/build-map-film.mjs` | Writes `index.html`: map video, pins, route, cards, intro/outro, all sound clips |
| `scripts/package.json` | `puppeteer-core` (run `npm.cmd install` once inside `skills/map-video/scripts/` if `node_modules` is absent) |
| `lab/kit/reva_sfx.py` + `lab/kit/reva_music.py` | REVA synced foley + CC0 music beds (zero Suno) |

Why bake: renders must be offline and the same every time. Live tiles are not. The map is baked once to MP4; pins/route/cards stay live HTML, so text is editable.

## 1. Research

- Pick 5-8 spots. More than 8 in 60 s feels rushed (6 s each works).
- For each spot: name, one short true fact (<= 8 words), one "do this" tag (2-3 words). Use facts you can check; avoid exact prices, hours, dates you are unsure of.
- Get coordinates from Nominatim, 1 request per second, with a User-Agent:
  ```powershell
  Invoke-RestMethod -Uri ("https://nominatim.openstreetmap.org/search?format=json&limit=3&q=" + [uri]::EscapeDataString("Tamansari Water Castle, Kraton, Yogyakarta")) -Headers @{ 'User-Agent' = 'reva-map-video/1.0' }
  ```
  CHECK the `display_name`. Short names match wrong places ("Jalan Malioboro" hit Jakarta, "Taman Sari Yogyakarta" hit a park in Sleman). Add the district/city to the query and pick the right row.
- Write `research.md` in the project: spot, fact, tag, lat/lng, source.

## 1b. Get the area border (draw the line first)

The usual opener: dive to the area, HOLD, a line travels around the border, the area fills, the title lands. Get a real border:

```powershell
cd skills\map-video\scripts
# a) one OSM area (city, regency, country):
node get-area.mjs "Kota Yogyakarta, Daerah Istimewa Yogyakarta" <project>\map\area.geojson
# b) coastal PROVINCE: OSM includes a sea zone (a big box over the ocean). Merge its land
#    regencies instead; shared inner edges are dropped, outline simplified to ~90 m:
node get-area.mjs --union <project>\map\diy.geojson "Kabupaten Sleman, Daerah Istimewa Yogyakarta" "Kota Yogyakarta, Daerah Istimewa Yogyakarta" "Kabupaten Bantul, Daerah Istimewa Yogyakarta" "Kabupaten Kulon Progo, Daerah Istimewa Yogyakarta" "Kabupaten Gunungkidul, Daerah Istimewa Yogyakarta"
# c) fallback, land-only but rough (straight-ish edges): Natural Earth 10m
node get-area.mjs --ne "Yogyakarta" <project>\map\diy.geojson
```
Expect `rings found: 1` from `--union`. More rings = the parts don't touch, or a name hit the wrong place.
Then add `"areas": [{ "id": "diy", "file": "diy.geojson" }]` to `shots.json`. `--stills` draws the border and pins on the stills so you can check the fit before the long bake.
In `film.json`: `"area": { "id": "diy", "drawAt": 5.2, "drawDur": 2.0 }`. The camera must already be holding still when the draw starts. Riser + impact land with the title when the line closes (`introAt` = drawAt + drawDur).
Fit zoom: the whole area plus every pin on screen (Yogyakarta: centre -7.86, 110.37, zoom 9.85).

## 2. Plan

- Order spots as a route (by geography, not fame), so flights are short and the route line reads well.
- Timing for 60 s with a border opener (tested): 0-3.2 globe -> island, 3.2-5.6 dive to area, 5.2-7.2 border draws, 7.2 title, hold to 10, then 8 spots x 5.5 s (2 s flight + 3.5 s hold), 54-56.2 back to the area view, 56.4 closing line, end 60. Any text holds >= 2 s (`check` craft rule: ~0.5 s + 0.3 s per word).
- Without a border: intro 0-6, spots 6 s each, outro last ~6 s.
- Camera keys in `shots.json` (see `scripts/bake-map.mjs` header). Per spot: an arrive key and a hold key (same place, +0.3 zoom, +6-8 deg bearing, +2 pitch = slow living push). `arc` on the arrive key pulls the camera up mid-flight: 2.5-3 for 10-30 km hops, ~1 for hops under 2 km, 0 when only zooming in.
- Zoom guide on Esri satellite: temple/landmark 16.5-17.5, street 17, volcano 12.5, beach 14.5, city 9.7, country 5.5, globe 1.85.
- Pitch: 40-55 is nice. Above ~50 at zoom 14+ the far tiles load at mixed detail (blocky patches on water). Keep beaches/coast <= 40.
- Zoom >= 18 looks blurry in many cities. Stay <= 17.5.
- `film.json` times (`flight`, `arrive`, `leave`) MUST match the shots keys.

## 3. Bake the map

Camera check first (fast, ~3 s a still), then look at the stills:
```powershell
cd skills\map-video\scripts
node bake-map.mjs <project>\map\shots.json --stills 0,3.2,6,10,16,22
```
Tile stills into one sheet with ffmpeg `xstack` and read it. Fix keys, repeat.

Full bake (60 s = 1800 frames took ~14 min at ~0.47 s/frame on this PC). Use `Start-Process`:
```powershell
$d = "<project>\map"
$scriptsDir = (Resolve-Path "skills\map-video\scripts").Path
Start-Process -FilePath node -ArgumentList @("bake-map.mjs", "`"$d\shots.json`"") -WorkingDirectory $scriptsDir -RedirectStandardOutput "$d\bake.log" -RedirectStandardError "$d\bake.err" -WindowStyle Hidden
```
Watch `bake.log`. Exit code 2 = some frames had unloaded tiles (listed in bake.err): re-bake that part or slow that flight.
Then copy `yogya.mp4` + `yogya-track.json` into `<project>\assets\`. `--range 6-12` bakes a part for a quick test.

## 4. Sound

Use REVA's audio stack (`lab/kit/reva_sfx.py` + `lab/kit/reva_music.py` + `lab/kit/wp_master_mix.py`) matched to the project's pinned `style.json` (zero Suno). Place whoosh on every flight, pop on every pin landing, riser + impact into the intro title and outro line.

## 5. Build + test + render

```powershell
$builder = (Resolve-Path "skills\map-video\scripts\build-map-film.mjs").Path
cd <project>
node $builder .
npx.cmd -y hyperframes@0.8.222 check --json        # parse with ConvertFrom-Json, print findings only
npx.cmd -y hyperframes@0.8.222 snapshot --at 4.5,10,22,34,46,52,58
npx.cmd -y hyperframes@0.8.222 render -o renders/<name>.mp4
npx.cmd -y hyperframes@0.8.222 audio renders/<name>.mp4 --json
```
Look at the contact sheet: pin sits ON the place, card readable, route joins the right pins, no blocky tiles, credit visible.

Share copy (HyperFrames output was 448 MB for 60 s of satellite detail):
```powershell
ffmpeg -y -i renders/<name>.mp4 -c:v libx264 -preset slow -crf 24 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart renders/<name>-share.mp4
```
60 s -> 86 MB. Render took ~3 min; the baked map MP4 is ~480 MB (all-intra, kept for seeking).

## What the Yogyakarta test taught (fixed in the scripts)

| Found | Fix |
|---|---|
| Cards 3.0-3.2 s on screen, `check` wants ~3.3 s+ for 13 words | Card stays into the next flight: fades out at leave+0.45 (next card only comes at next arrive) |
| OSM province border had a sea box over the ocean | `get-area.mjs --union` of the land regencies (they stop at the coast) |
| Natural Earth border too rough | Only a fallback (`--ne`) |
| Border draw started at a random point mid-east | Builder starts the draw at the top-most point on screen (Merapi peak) |
| Closed ring simplified to 2 points | Split the ring at its far point, simplify each half |
| `.pos-*` corner classes lost to `#intro {}` id rule | Selectors are `#intro.pos-bl, #outro.pos-bl` |
| `read_file` on a just-written PNG said "not found" | Read it again a moment later |
| End title covered pins (centre, then top, then bottom-left) | `film.json` `"outroPos"`: `bl`/`br`/`tl`/`tr`/`top`, outro title 84 px. Snapshot the last second and pick the empty corner |
| Music at 0.7 measured -19.4 LUFS | `"musicVolume": 1.0` gave -17.9 LUFS, peak -1.5 dB, no clipping |
| Pins too small at 28 px | 40 px pin with white ring |
| Satellite cloud patch at Parangtritis zoom 14.7 | Real imagery seam; move the centre or zoom a bit if it shows |
| `nested_structure_needs_subcomposition` lint warnings | Only a Studio-timeline hint; render is fine. Split scenes into sub-compositions only if the user wants to edit in Studio |

## Rules

- Credit the imagery on screen: "Imagery: Esri, Maxar, Earthstar Geographics" (Carto: "© CARTO, © OpenStreetMap"). Builder adds it with `data-layout-ignore`.
- No network at render: track data loads as a local `<script src="assets/<map>-track.js">` (builder writes it). No `fetch`.
- Pins/route are positioned in an `hf-seek` listener from the track (frame = round((t - start) * fps)). The pin wrapper gets the position; GSAP animates only the inner element (never both on one element).
- Map `<video>` is `muted`; all sound is separate `<audio>` with ids.
- Cards on a dark plate (`rgba(8,10,16,0.78)`) so contrast passes over bright imagery.
- Windows: `npx.cmd`, `npm.cmd`; write files UTF-8 without BOM.

## Also see

`3d-motion-video` (sound script, HyperFrames rules), `hyperframes-motion-designer`. Registry: `heygen-com/hyperframes` (`references/film.md` "Maps and real places", `scripts/bake-basemap.mjs`), `iart-ai/map-animation-skills/map-animation` (Vox-style 12 fps stutter, D3 vector maps).

## Route story films (ship sails a dashed route, stop by stop) - tested 2026-10-31

Reverse-engineered with REVA from two viral Odyssey Shorts (HGPWorld, @guilherme_publi). Two templates:

| Template | Use | Tested film |
|---|---|---|
| `templates\route-short\` | one vertical 1080x1920 map flight, one route, 1-2 min | `videos\odyssey-route` (95 s, 17 stops) |
| `templates\route-long\` | 16:9 long film: several baked map clips + painting scenes + chapter slates, 5-10 min | `videos\nutmeg-war` (9 min 49 s, 6 maps, 22 scenes) |

Route-short pipeline: `script.json` -> voice (`vm voice`, or `tts.py`) -> `python make_shots.py` (stops keyed to the word that
names them; ship arrives on that word; camera holds, then flies) -> `node bake-map.mjs map\shots.json` -> copy `med.mp4`
-> `python build_film.py` (wraps the track as JS, adds swell/pop/hit sounds) -> snapshot -> render.
Route-long: same, but `maps.py` writes one `map\<m>\shots.json` per map scene (bake them 3 at a time), and the whole
film is a scene plan in `build_film.py` (`art` / `slate` / `mapsc`, every time from `W(seg, word)`); `src\film.html` is generic.

The look (measured from the references):
- Glowing white dashed route (`stroke-dasharray 18 14`, 6 px, plus a 9 px blurred glow) that draws as a red ship sails it.
- Stop label: Bebas Neue 54-60 px, gold underline that wipes in, a small `lat / lon` line under it.
- Rounded picture card (white 5 px border, radius 22) on a thin tether line to the pin.
- **The bait**: the first ~8 s show the WHOLE route drawn over the whole region with every pin, under a big title
  ("10 YEARS?"), then it clears and the story starts at stop 1. Do not skip it - the reference opens this way.
- Sea waypoints (`VIA`) between stops keep the line off land; check them on `--stills`.
- Myth / legend places: copy the reference's reading (read the label positions off its frames) and show a note on screen
  that it is one reading. Real places: Nominatim first.

Gotchas found:
- `bake.log` keeps the OLD "done" line until node rewrites it: wait for the new log, or delete it before Start-Process.
  A stale copy of `med.mp4` + a new track = pins in the wrong place.
- Banda-size islands at zoom >= 10.5 show dark low-detail tiles in Esri; stay <= 9.8 there.
- Years in edge-tts word timing come glued to the word before ("In 1498"): cue them as `W(seg, "In 1498")`.
- A 10-min film: 173 s of map = 6 bakes (~25 min, 3 parallel), render ~25 min at 1080p. Picture search hits Wikimedia
  429 after ~25 requests in a row: pause a few seconds between calls.
