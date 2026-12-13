---
name: vector-world-map
description: "Offline 2D Natural Earth Vector World & Regional Animated Map skill (`RevaWorldMap`, promoted from Stickman Finance 2D's Style A map). Pre-bakes all 241 real Natural Earth countries (`countries-50m.json` + `d3-geo` + `topojson-client`) ONCE onto a supersampled canvas (`< 1 ms/frame`) with style-matched themes (`vintage-parchment` for Stickman Finance 2D, `editorial-white` for Weird Protocol, `obsidian-radar` for ColdFusion stakes), animated `d3.geoInterpolate` geodesic dashed arcs, pulsing shockwaves, and exact `[lon, lat]` pins. Use whenever a 2D explainer needs a real world/regional animated map — NEVER hand-code fake SVG country polygons!"
---

# Vector World & Regional Animated Map (`vector-world-map`)

This is REVA's **offline 2D vector world map skill**, promoted directly from the verified `stickman-finance-2d` Style A map (`projects/stickman-finance-2d-showcase/index.html`) so **any** 2D REVA style can render accurate real-world geography at `< 1 ms/frame` without hand-coding ugly fake SVG polygons.

> **Choose the Right REVA Map Skill (NEVER Reinvent Maps From Scratch!):**
> - **Offline 2D Vector World / Regional Map (Stickman Finance 2D & Weird Protocol):** Use **this skill (`vector-world-map`)** via `lab/kit/reva_world_map.js` + `lab/kit/geo/`.
> - **Odysseus-Style Satellite Route Journey / Globe-to-Street Flight:** Use **[`map-video`](../map-video/SKILL.md)** (`skills/map-video/scripts/bake-map.mjs` + `templates/route-short/` or `templates/route-long/`).
> - **Texas / ERCOT Data-Center Grid Cluster Map:** Use **[`editorial-datacenter-map`](../editorial-datacenter-map/SKILL.md)** (`lab/patterns/editorial-datacenter-map/editorial_map_kit.js`).
> - **One-Command Paper Route Clip:** Use **[`animated-map`](../animated-map/SKILL.md)**.

---

## 1. Reusable Files (Stage Into `projects/<slug>/shared/`)

Copy these 4 files into `projects/<slug>/shared/` before coding your scene:
- `lab/kit/reva_world_map.js` (`window.RevaWorldMap`)
- `lab/kit/geo/d3.min.js`
- `lab/kit/geo/topojson-client.min.js`
- `lab/kit/geo/countries-50m.json` (Natural Earth 1:50m TopoJSON, 241 real countries, offline)

```powershell
Copy-Item lab\kit\reva_world_map.js, lab\kit\geo\* projects\<slug>\shared\ -Force
```

---

## 2. Automatic Style-Matched Themes (Zero Style Mixing!)

Always pick the theme that matches your project's pinned `project.json` -> `style.json`:

| Project Style (`style_id`) | `RevaWorldMap` Theme | Look |
|---|---|---|
| `stickman-finance-2d` / `crayon-capital` | `"vintage-parchment"` | Slate-teal sea (`#A8C6C0 -> #7F9F9A`), concentric coastal ripples, `#D8CCA9` parchment land, `#E6C77E` focus country highlight, `#3A2F26` charcoal coastlines, Georgia serif region labels |
| `weird-protocol` / `weird-protocol-shorts` | `"editorial-white"` | Crisp `#F8FAFC` light editorial sea, `#E2E8F0` clean slate land, `#DC2626` crimson focus country highlight & geodesic arcs, `#1E293B` ink coastlines |
| ColdFusion dark stakes scene inside `weird-protocol` | `"obsidian-radar"` | Deep `#0B0E17` dark sea, `#1E293B` slate land, `#EF4444` crimson highlight, `#F59E0B` glowing arcs |

---

## 3. Minimal Deterministic Example (`< 1 ms/frame`)

```html
<script src="shared/d3.min.js"></script>
<script src="shared/topojson-client.min.js"></script>
<script src="shared/reva_world_map.js"></script>
<svg id="stage" viewBox="0 0 1920 1080">
  <g id="map_base"></g>
  <path id="arc_1" fill="none" stroke="#B93829" stroke-width="5" stroke-dasharray="14 10" stroke-linecap="round"/>
  <g id="pin_a"></g>
</svg>
<script>
  let map = null, routePts = [];

  fetch("shared/countries-50m.json")
    .then(r => r.json())
    .then(worldData => {
      map = RevaWorldMap.bake(worldData, {
        width: 1920, height: 1080,
        theme: "vintage-parchment",   // or "editorial-white" / "obsidian-radar"
        centerLon: 88,                // rotate cleanly for Europe -> Asia -> Pacific
        fitCoords: [[-10, 60], [192, 60], [-10, -14], [192, -14]],
        highlightIds: { "392": "#E6C77E", "826": "#E3D29F", "702": "#E3D29F" },
        regionLabels: [
          { text: "A  S  I  A", lon: 92, lat: 46, sea: false, size: 28 },
          { text: "Pacific Ocean", lon: 154, lat: 24, sea: true, size: 22 }
        ]
      });
      map.mountIntoSvg(document.getElementById("map_base"));
      routePts = map.greatCircle([135.1955, 34.6901], [103.8198, 1.3521], 54);
      const pA = map.proj([135.1955, 34.6901]);
      document.getElementById("pin_a").setAttribute("transform", `translate(${pA[0].toFixed(1)}, ${pA[1].toFixed(1)})`);
      return map.readyPromise;
    })
    .then(() => {
      window.render(0);
      window.READY = true;
      document.body.dataset.ready = "1";
    });

  window.render = function(t) {
    if (!map) return;
    const u = Math.max(0, Math.min(1, (t - 1.0) / 2.2));
    const { d } = map.arcPathD(routePts, u);
    document.getElementById("arc_1").setAttribute("d", d);
  };
</script>
```

## 4. Non-Negotiable Cartography Rules
1. **NEVER hand-type fake SVG landmass polygons** when `countries-50m.json` + `RevaWorldMap.bake()` gives all 241 real countries offline.
2. **Pre-bake ONCE before `window.READY = true`** — wait on `map.readyPromise` so frame 0 is never blank and every frame renders at `< 1 ms/frame`.
3. **Frame regions with `centerLon` + `fitCoords` (`MultiPoint`)** so cross-meridian/Eurasian framing never suffers spherical polygon inversion.
4. **Common ISO-3166 Numeric IDs:** USA `"840"`, UK `"826"`, Japan `"392"`, China `"156"`, Singapore `"702"`, Germany `"276"`, France `"250"`, India `"356"`, Indonesia `"360"`, Taiwan `"158"`, South Korea `"410"`, Russia `"643"`, Brazil `"076"`, Australia `"036"`.
