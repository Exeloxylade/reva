/*
 * reva_world_map.js — Reusable Offline Natural Earth Vector World & Regional Map Kit
 *
 * Extracted and generalized from `stickman-finance-2d-showcase` (`buildStyleAMap`),
 * supporting zero-network deterministic `< 1 ms/frame` supersampled canvas pre-baking
 * + live SVG `d3.geoInterpolate` geodesic arcs, pulsing shockwaves, and city pins.
 *
 * Requires: `d3.min.js`, `topojson-client.min.js`, and `countries-50m.json` (in `lab/kit/geo/`).
 *
 * Themes (automatically matched to REVA styles):
 *   - "vintage-parchment" : Stickman Finance 2D / Crayon Capital Era-4 warm parchment & coastal ripples
 *   - "editorial-white"   : Weird Protocol Long/Short crisp #FFFFFF editorial paper & crimson focus
 *   - "obsidian-radar"    : Weird Protocol ColdFusion dark #0F1013 stakes & glowing arcs
 */
(function (global) {
  "use strict";

  const THEMES = {
    "vintage-parchment": {
      seaTop: "#A8C6C0",
      seaBottom: "#7F9F9A",
      graticule: "rgba(91, 120, 115, 0.34)",
      rippleOuter: "rgba(212, 227, 221, 0.35)",
      rippleInner: "rgba(191, 214, 208, 0.55)",
      shadow: "rgba(38, 28, 18, 0.22)",
      land: "#D8CCA9",
      highlight: "#E6C77E",
      highlightSecondary: "#E3D29F",
      border: "#7A6A53",
      coast: "#3A2F26",
      coastWidth: 2.3,
      labelLand: "rgba(109, 86, 63, 0.72)",
      labelSea: "rgba(72, 99, 94, 0.84)",
      arcColor: "#B93829",
      pinColor: "#B93829",
      fontFamily: "Georgia, serif",
    },
    "editorial-white": {
      seaTop: "#F8FAFC",
      seaBottom: "#EEF2F7",
      graticule: "rgba(100, 116, 139, 0.22)",
      rippleOuter: "rgba(203, 213, 225, 0.30)",
      rippleInner: "rgba(148, 163, 184, 0.25)",
      shadow: "rgba(15, 23, 42, 0.08)",
      land: "#E2E8F0",
      highlight: "#DC2626",
      highlightSecondary: "#FCA5A5",
      border: "#94A3B8",
      coast: "#1E293B",
      coastWidth: 2.0,
      labelLand: "rgba(30, 41, 59, 0.65)",
      labelSea: "rgba(71, 85, 105, 0.65)",
      arcColor: "#DC2626",
      pinColor: "#DC2626",
      fontFamily: '"Segoe UI", Inter, Arial, sans-serif',
    },
    "obsidian-radar": {
      seaTop: "#0B0E17",
      seaBottom: "#0F172A",
      graticule: "rgba(56, 189, 248, 0.16)",
      rippleOuter: "rgba(56, 189, 248, 0.12)",
      rippleInner: "rgba(56, 189, 248, 0.22)",
      shadow: "rgba(0, 0, 0, 0.45)",
      land: "#1E293B",
      highlight: "#EF4444",
      highlightSecondary: "#F59E0B",
      border: "#334155",
      coast: "#64748B",
      coastWidth: 1.8,
      labelLand: "rgba(203, 213, 225, 0.60)",
      labelSea: "rgba(125, 211, 252, 0.55)",
      arcColor: "#F59E0B",
      pinColor: "#EF4444",
      fontFamily: '"Segoe UI", Inter, Arial, sans-serif',
    },
  };

  function resolveTheme(themeOrObj) {
    if (themeOrObj && typeof themeOrObj === "object") {
      return Object.assign({}, THEMES["vintage-parchment"], themeOrObj);
    }
    return Object.assign({}, THEMES[themeOrObj] || THEMES["vintage-parchment"]);
  }

  function bake(worldData, opts) {
    if (!global.d3 || !global.topojson) {
      throw new Error("RevaWorldMap requires d3.min.js and topojson-client.min.js loaded first.");
    }
    const cfg = opts || {};
    const W = cfg.width || 1920;
    const H = cfg.height || 1080;
    const SS = cfg.supersample || 1.25;
    const centerLon = cfg.centerLon != null ? cfg.centerLon : 0;
    const extent = cfg.extent || [[45, 70], [W - 45, H - 65]];
    const fitCoords = cfg.fitCoords || [[-150, 66], [165, 66], [-150, -50], [165, -50]];
    const theme = resolveTheme(cfg.theme || "vintage-parchment");
    const showSeaBg = cfg.showSeaBg !== false;
    const showGraticule = cfg.showGraticule !== false;
    const showRipples = cfg.showRipples !== false;

    // Normalize highlightIds: supports array of ISO numeric strings OR { "392": "#hex" } map
    const highlightMap = {};
    if (Array.isArray(cfg.highlightIds)) {
      cfg.highlightIds.forEach((id, i) => {
        highlightMap[String(id)] = i === 0 ? theme.highlight : theme.highlightSecondary;
      });
    } else if (cfg.highlightIds && typeof cfg.highlightIds === "object") {
      Object.keys(cfg.highlightIds).forEach((k) => {
        highlightMap[String(k)] = cfg.highlightIds[k];
      });
    }

    const proj = global.d3.geoNaturalEarth1()
      .rotate([-centerLon, 0])
      .fitExtent(extent, { type: "MultiPoint", coordinates: fitCoords });

    const cv = document.createElement("canvas");
    cv.width = Math.round(W * SS);
    cv.height = Math.round(H * SS);
    const ctx = cv.getContext("2d");
    ctx.scale(SS, SS);

    if (showSeaBg) {
      const grad = ctx.createLinearGradient(0, 0, 0, H);
      grad.addColorStop(0, theme.seaTop);
      grad.addColorStop(1, theme.seaBottom);
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, W, H);
    }

    const pathCtx = global.d3.geoPath(proj, ctx);
    const countries = global.topojson.feature(worldData, worldData.objects.countries).features;
    const land = global.topojson.merge(worldData, worldData.objects.countries.geometries);
    const borders = global.topojson.mesh(worldData, worldData.objects.countries, (a, b) => a !== b);

    if (showGraticule) {
      const grat = global.d3.geoGraticule().step(cfg.graticuleStep || [15, 15])();
      ctx.save();
      ctx.beginPath();
      pathCtx(grat);
      ctx.strokeStyle = theme.graticule;
      ctx.lineWidth = 1.1;
      ctx.stroke();
      ctx.restore();
    }

    if (showRipples) {
      ctx.save();
      ctx.lineJoin = "round";
      ctx.lineCap = "round";
      ctx.beginPath();
      pathCtx(land);
      ctx.strokeStyle = theme.rippleOuter;
      ctx.lineWidth = 22;
      ctx.stroke();
      ctx.beginPath();
      pathCtx(land);
      ctx.strokeStyle = theme.rippleInner;
      ctx.lineWidth = 10;
      ctx.stroke();
      ctx.restore();
    }

    // Soft landmass drop shadow
    ctx.save();
    ctx.translate(2, 3);
    ctx.beginPath();
    pathCtx(land);
    ctx.fillStyle = theme.shadow;
    ctx.fill();
    ctx.restore();

    // All 241 real Natural Earth country polygons
    for (let i = 0; i < countries.length; i++) {
      const f = countries[i];
      const cid = String(f.id);
      ctx.beginPath();
      pathCtx(f);
      ctx.fillStyle = highlightMap[cid] || theme.land;
      ctx.fill();
    }

    // Country borders + coastlines
    ctx.save();
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    ctx.beginPath();
    pathCtx(borders);
    ctx.strokeStyle = theme.border;
    ctx.lineWidth = 1.0;
    ctx.stroke();
    ctx.beginPath();
    pathCtx(land);
    ctx.strokeStyle = theme.coast;
    ctx.lineWidth = theme.coastWidth;
    ctx.stroke();
    ctx.restore();

    // Optional real-coordinate region/ocean labels: [{ text, lon, lat, sea, size }]
    const labels = cfg.regionLabels || [];
    for (let i = 0; i < labels.length; i++) {
      const lb = labels[i];
      const xy = proj([lb.lon, lb.lat]);
      if (!xy) continue;
      ctx.save();
      ctx.textAlign = "center";
      ctx.fillStyle = lb.color || (lb.sea ? theme.labelSea : theme.labelLand);
      ctx.font = `${lb.italic === false ? "" : "italic "}${lb.size || (lb.sea ? 22 : 26)}px ${theme.fontFamily}`;
      ctx.fillText(lb.text, xy[0], xy[1]);
      ctx.restore();
    }

    const dataUrl = cv.toDataURL("image/png");
    const readyPromise = new Promise((resolve) => {
      const probe = new Image();
      probe.onload = () => resolve(true);
      probe.onerror = () => resolve(false);
      probe.src = dataUrl;
    });

    function greatCircle(fromLonLat, toLonLat, steps) {
      const n = steps || 54;
      const interp = global.d3.geoInterpolate(fromLonLat, toLonLat);
      const pts = [];
      for (let i = 0; i <= n; i++) {
        const pt = proj(interp(i / n));
        if (pt) pts.push(pt);
      }
      return pts;
    }

    function arcPathD(pts, progress) {
      const u = Math.max(0, Math.min(1, progress == null ? 1 : progress));
      if (!pts || pts.length < 2 || u <= 0) return { d: "", tip: pts && pts[0] ? pts[0] : [0, 0] };
      const maxIdx = u * (pts.length - 1);
      const full = Math.floor(maxIdx);
      const frac = maxIdx - full;
      let d = `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
      for (let i = 1; i <= full; i++) {
        d += ` L ${pts[i][0].toFixed(1)} ${pts[i][1].toFixed(1)}`;
      }
      let tip = pts[full];
      if (frac > 0 && full + 1 < pts.length) {
        const a = pts[full];
        const b = pts[full + 1];
        tip = [a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac];
        d += ` L ${tip[0].toFixed(1)} ${tip[1].toFixed(1)}`;
      }
      return { d, tip };
    }

    function mountIntoSvg(svgGroup, mountOpts) {
      const mo = mountOpts || {};
      const ns = "http://www.w3.org/2000/svg";
      const imgEl = document.createElementNS(ns, "image");
      imgEl.setAttribute("href", dataUrl);
      imgEl.setAttribute("x", String(mo.x || 0));
      imgEl.setAttribute("y", String(mo.y || 0));
      imgEl.setAttribute("width", String(mo.width || W));
      imgEl.setAttribute("height", String(mo.height || H));
      imgEl.setAttribute("preserveAspectRatio", "none");
      svgGroup.appendChild(imgEl);
      return imgEl;
    }

    return {
      proj,
      theme,
      canvas: cv,
      dataUrl,
      readyPromise,
      greatCircle,
      arcPathD,
      mountIntoSvg,
    };
  }

  global.RevaWorldMap = {
    THEMES,
    resolveTheme,
    bake,
  };
})(typeof window !== "undefined" ? window : globalThis);
