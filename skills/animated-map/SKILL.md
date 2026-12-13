---
name: animated-map
description: Make a simple animated map clip - zoom in to a place, draw a line between places with the distance, pins with names, a title card. Paper-style vector map (Natural Earth + d3-geo), places from OpenStreetMap (Nominatim), drawn frame by frame and encoded with ffmpeg, offline after the lookup. One command with Automated Lunch Free's make-map script, or the recipe to build the same map in any HTML video. Use for "where it happened", "from A to B", "how far" maps in explainers. For real satellite flights use map-video.
---

# Animated map: zoom in, draw a line, add text

Tested 2026-10-31 on this PC: Kyiv → Chernobyl, Jakarta → Bandung, Jakarta → Surabaya, Boston → Burlington,
one place (Pripyat). A 6 s 1080p clip takes about 9 s to make.

## 1. Fast path: one command

```powershell
cd "C:\Users\Ahmad\OneDrive\Documents\A AGENTIC AI WORKS\Agentic AI\Automated Lunch Free"
$log = "$env:TEMP\reva-map.log"
Start-Process node_modules\electron\dist\electron.exe -WorkingDirectory (Get-Location) -RedirectStandardOutput $log -RedirectStandardError "$log.err" -WindowStyle Hidden -Wait -ArgumentList 'scripts/make-map.js --place "Kyiv|Kyiv, Ukraine" --place "Chernobyl|Chernobyl, Kyiv Oblast, Ukraine" --route --title "Chernobyl" --sub "Northern Ukraine" --seconds 6 --out "C:\path\chernobyl-map.mp4"'
Get-Content $log   # where each place was found, then "RESULT ok <file>" or "RESULT failed <why>"
```

Electron prints nothing unless its output is redirected, so always use `Start-Process ... -RedirectStandardOutput`.

| Option | What it does |
|---|---|
| `--place "Name\|query"` | 1-3 places. The query is looked up on Nominatim; add region and country. `"Name\|query\|lat\|lon"` adds your own fallback coordinates. |
| `--route` | Great-circle line between the places, with "≈ N km". |
| `--title`, `--sub` | Title card; sub is one short line in capitals. |
| `--seconds` | 3-20, default 6. The animation takes about 3.5 s; the rest is a slow push. |
| `--aspect 9:16` | Vertical video (default 16:9). |
| `--lang id` | Indonesian number format. |
| `--accent #rrggbb` | Line and pin colour. It is made strong and mid-dark so it reads on the paper land. Default: map red. |
| `--captions bottom\|top` | Keeps that caption band clear (places, names and title move out of it). |
| `--alpha` | Transparent `.mov` (qtrle) to lay over a video, instead of `.mp4`. |

Check it before using it:

```powershell
C:\ffmpeg\bin\ffmpeg.exe -v error -y -i map.mp4 -vf "fps=2,scale=640:-1,tile=4x3" -frames:v 1 map-sheet.png
```

Look for: the zoom ends close enough that the line is long, names do not touch, the distance label is off the line,
nothing sits where captions will go.

Inside Automated Lunch Free the same map is the `map` graphic: the AI graphics plan proposes it when the
narration names real places, only on image shots (it covers the whole shot). Rules: `docs/motion-graphics.md` in the repo.

For a whole video that is one journey on a satellite map (stop by stop, a ship on a real sea route,
labels with coordinates, pictures on cards: the "route Odysseus traveled" kind of Short), use the
app's **Map Journey** preset instead: `scripts/make-video.js --preset map-journey --aspect 9:16`.
Rules, sources and licences: `docs/map-journey.md` in the repo.
Camera lesson from the reference test: at each stop keep the stop near the middle (300-650 km wide)
and let a long way in run off the frame. Fitting the whole leg into a vertical frame pushed the
stops of east-west legs to the frame's edge.

## 2. Tools

| Job | Tool | Why |
|---|---|---|
| Place → coordinates | Nominatim (OpenStreetMap) | Free, no key. Policy: at most 1 request per second, a real User-Agent, cache every answer. |
| Map shapes | Natural Earth 1:50m from world-atlas (`countries-50m.json`, 757 KB TopoJSON) | Public domain, small, countries + land in one file. |
| Projection, line, distance | d3-geo: `geoMercator().fitExtent`, `geoInterpolate`, `geoDistance`, `geoContains`, `clipExtent` | Exact great circles, tiny, no WebGL, no tiles. |
| TopoJSON → shapes | topojson-client: `feature`, `mesh` (inner borders only: `(a, b) => a !== b`) | |
| Frames | A page that draws the state at time t (a pure function), recorded frame by frame in a hidden Electron window (or headless Chrome) | Same picture every time; no real-time timers. |
| Encode | ffmpeg: qtrle `.mov` with alpha, or H.264 `.mp4` (`-pix_fmt yuv420p -crf 17`) | |

The repo vendors these as plain scripts in `src/renderer/vendor/` (licences in its README). Copy them for another project.

## 3. Recipe (build the same map in any HTML video)

1. **Find the places.** Nominatim `search?format=jsonv2&limit=1&q=...` with a User-Agent. Check `display_name`.
   A very specific query can miss ("Chernobyl Nuclear Power Plant, Kyiv Oblast, Ukraine" found nothing); then try "Name, Country".
2. **Close view.** `fitExtent([[W*.12, H*.16], [W*.88, H*.9]], box)` around the places' box (padded 1.24x).
   Never smaller than 640 km each way for one place (its country shows), 220 km for two (the line stays readable).
   Captions at the bottom: fit above them (bottom edge = caption top - 9 % of H).
3. **Wide view.** k = 5 (never so wide that the world's edge shows). The first frame is scale 1/k around the places' centre.
4. **Zoom.** `s = exp(ln(1/k) * (1 - ease(t / 1.6)))`, ease = smoothstep. Moving in log space looks like an even speed.
   Then a slow push: `* (1 + 0.035 * progress)` for the rest of the clip. One SVG group: `translate(c) scale(s) translate(-c)`,
   strokes with `vector-effect: non-scaling-stroke`.
5. **Country.** The country that contains place 1 (`geoContains`): accent fill 26 %, outline 90 %, fading in during the zoom.
   If it fills more than 45 % of the close view, fade the fill to 8 % as the camera lands (a flat tinted frame says nothing).
6. **Line.** Great circle (`geoInterpolate`, 48 steps), projected. Draw it with `stroke-dasharray: L 2L` and
   `stroke-dashoffset` from L to 0 (smoothstep), from 1.8 s for about 1 s. Hidden until it starts. A wider dark shade path under it.
7. **Distance.** `geoDistance * 6371` km; round to 10 km from 100 km up; "≈ 290 km".
   Place it off the line's middle on the upper side (the right side of a steep line), pushed out by the label's own size in that direction.
8. **Pins.** Pin 1 drops with a bounce as the zoom ends, pin 2 when the line arrives; a ring pulses out.
   The higher place's name goes above its pin, the lower one's below.
9. **Title.** The first free corner: no place under it, not in the caption band. Slides in at 0.35 s.
10. **Colour.** Sea `#cfdde6`, land `#f3eee3`, coast and borders thin and soft. One strong mid-dark accent (HSL saturation ≥ 0.62, lightness 0.44).
11. **Sound** (if the video has a sound bed): whoosh on the zoom, ink scratch on the line, a soft pop on each pin.
12. **Record** every frame at 30 fps from state(t), then encode.

## 4. Pitfalls (each one happened)

| What you see | Cause | Fix |
|---|---|---|
| A dot at the destination before the line draws | `dasharray L L` wraps a zero-length dash to the far end; round caps draw it | Gap 2L, and hide the line until it starts |
| Recording is slow (3 maps: 41 s) | The whole world's coastline (1.1 M characters of path) is painted on every frame | `clipExtent` to the widest view + 40 px: 14 s at full size |
| Soft, blurry text | Windows fits a new window inside the screen (1536×912 at 125 %), so the map was drawn at 80 % and blown up | `win.setContentSize(w, h)` after creating the window |
| A held frame, then a jump | A late paint of the previous frame was saved as this one | Draw the frame number in a small patch outside the crop; keep only the paint that carries it |
| First frame blank | A fresh window's first bitmap can be empty | Paint t=0 twice before recording |
| Captions cover the lower pin | The fit used the full height | Fit above the caption band |
| Line invisible | A pale accent (taken from a photo) on the paper land | Force saturation and lightness |
| Whole frame one flat colour | Country tint when zoomed inside the country | Fade the tint down when the country fills the view |
| A shake checker says "BAD" | Pins and labels moving on flat colour look like camera shake to a patch tracker | Skip map shots in the check (`check-video.js` does) |

## 5. Files

- Repo: `src/renderer/gfx.js` (`mountMap`), `src/renderer/vendor/`, `src/main/geocode.js`, `src/main/gfxRender.js`
  (recorder), `scripts/make-map.js`, `docs/motion-graphics.md`.
- Related REVA map skills:
  - [`map-video`](../map-video/SKILL.md) — **Odysseus-style satellite route flights** (`templates/route-short`, `templates/route-long`, `bake-map.mjs`)
  - [`vector-world-map`](../vector-world-map/SKILL.md) — **Stickman Finance 2D & Editorial offline Natural Earth vector map** (`lab/kit/reva_world_map.js` + `lab/kit/geo/countries-50m.json`, `< 1 ms/frame`)
  - [`editorial-datacenter-map`](../editorial-datacenter-map/SKILL.md) — Texas/ERCOT data-center power-grid cluster map (`editorial_map_kit.js`)
