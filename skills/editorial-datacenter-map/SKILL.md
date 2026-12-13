---
name: editorial-datacenter-map
description: Reusable 2D editorial animated map skill for data centers, power grids, real-estate clusters, and infrastructure booms inside REVA / Weird Protocol Finance Channel 16:9 and 9:16 videos (`editorial_map_kit.js`). Use whenever plotting real geographic polygons, regional clusters, grid corridors, speculative vs. contracted ratios, animated transfer arcs, disqualification strikes, and smooth camera zooms without heavy WebGL overhead or SaaS dashboard clutter.
---

# Editorial Data-Center & Power-Grid Map (`editorial-datacenter-map`)

This skill equips REVA 2D explainer episodes with a blazing-fast (`< 2.2 ms/frame` @ `1920x1080`, zero `ctx.shadowBlur`, zero topographic contour lines) Canvas 2D geographic visualization engine designed specifically for **Weird Protocol Finance Channel** (both Crisp `#FFFFFF` Editorial Paper and `#0B0E17` ColdFusion Dark Obsidian Radar worlds).

## Reusable Code Module
- **Pattern Snapshot:** `lab/patterns/editorial-datacenter-map/editorial_map_kit.js`
- **Active Episode Copy:** Copy `editorial_map_kit.js` into `projects/<slug>/shared/editorial_map_kit.js` and load via `<script src="shared/editorial_map_kit.js"></script>`.

## Design Laws (Anti-Slop & Mobile Legibility)
1. **Real Geographic Silhouettes & Aspect Correction:** Always project `(lon, lat)` using mid-latitude cosine correction (`cos(midLat)`) and verify point-in-polygon (`pointInPoly`) so scattered sites never spill outside state/country borders.
2. **One Map Focus + One Clean Side Ledger:** Keep the map generous (`~62%–68%` of frame width) and pair it with at most ONE crisp high-contrast numeric focal block (e.g., `177.4 GW vs 91.1 GW` or `286 / 429 = 67%`) so it stays razor-legible at `360px` phone width.
3. **Zero Topographic Contours & Zero SaaS Cards:** Use subtle `2°` lat/lon hairline graticules, bold ink state silhouettes, animated dashed transmission corridors, and clean max-5 hub tags — never cluttered sidebar widgets or pill-badge tables.
4. **Progressive Narrative Layers (`0 -> 1` Seekable Parameters):**
   - `revealU`: ripples total surveyed facilities onto the map in real time.
   - `emptyHighlightU`: dims contracted facilities and pulses speculative/empty shells in crimson hollow rings.
   - `survivorModeU`: inverts focus for shakeout verdicts — dims speculative shells and pulses cash-backed contracted sites in glowing emerald halos.
   - `flipArcsU`: animates curved ownership-transfer arcs across flipping projects.
   - `batchZeroU`: drops animated hand-drawn red `X` strikes + shockwave rings onto audited/disqualified sites.
   - `waterSpotU`: highlights regional resource/water stress zones (e.g. Region C DFW).
   - `cam`: `{ focusLon, focusLat, zoom }` for continuous smooth pan/zoom onto regional hubs (`permian`, `abilene`, `dfw`, `austin_sa`, `houston`).

## Minimal Usage Example
```js
const mapKit = EditorialMapKit.create(canvas);
mapKit.drawTexasMap({
  x: 70, y: 120, w: 1200, h: 880, t,
  theme: "editorial",         // or "obsidian"
  revealU: 1.0,               // 0..1 progressive reveal of 429 sites
  emptyHighlightU: 1.0,       // 0..1 isolate 286 empty sites
  flipArcsU: 0.0,             // 0..1 animated 54% ownership-flip arcs
  batchZeroU: 0.0,            // 0..1 red-X strikes on 18 Batch Zero fails
  waterSpotU: 0.0,            // 0..1 DFW water-stress spotlight
  highlightHub: "abilene",    // optional hub focus label
  cam: { focusLon: -99.85, focusLat: 31.25, zoom: 1.0 }
});
```
