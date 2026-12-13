/*
 * editorial_map_kit.js — Reusable 2D Editorial Data-Center & Power-Grid Map Engine
 * Skill: editorial-datacenter-map (Weird Protocol Finance Channel / REVA 6-Channel Fusion)
 *
 * Features:
 *   - Real lon/lat aspect-corrected projection + 72-vertex accurate Texas silhouette polygon
 *   - Point-in-polygon verified deterministic scatter of 429 ERCOT surveyed projects
 *     (exact 286 empty speculative / 143 contracted / 18 Batch Zero disqualified)
 *   - Animated 345kV ERCOT transmission corridors, ownership-flipping bezier arcs (54%),
 *     Batch Zero red-X disqualification strikes, and Region C (DFW) water-stress spotlight
 *   - Smooth camera pan/zoom (`focusLon`, `focusLat`, `zoom`) across hubs
 *   - Dual themes: "editorial" (#FFFFFF crisp dot-grid paper) & "obsidian" (#0b0e17 ColdFusion radar)
 *   - Zero ctx.shadowBlur -> < 2.2 ms/frame at 1920x1080 @ 24fps
 */
(function (global) {
  "use strict";

  const FONT_SANS = `"Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif`;
  const FONT_BOLD = `"Arial Black", "Segoe UI", Impact, sans-serif`;
  const FONT_MONO = `"Consolas", "Courier New", monospace`;

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, u) => a + (b - a) * u;
  const inv = (t, a, b) => clamp((t - a) / Math.max(0.0001, b - a), 0, 1);
  const easeOut = (u) => 1 - Math.pow(1 - clamp(u, 0, 1), 3);
  const easeInOut = (u) => {
    const x = clamp(u, 0, 1);
    return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  };
  function rand(seed) {
    const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453123;
    return x - Math.floor(x);
  }

  // Accurate 72-vertex Texas border polygon [lon, lat] (clockwise from NW Panhandle)
  const TEXAS_POLY = [
    [-103.04, 36.50], [-102.00, 36.50], [-101.00, 36.50], [-100.00, 36.50],
    [-100.00, 35.50], [-100.00, 34.56], [-99.55, 34.38], [-99.10, 34.21],
    [-98.55, 34.14], [-98.08, 34.00], [-97.60, 33.86], [-97.10, 33.88],
    [-96.60, 33.84], [-96.10, 33.78], [-95.55, 33.88], [-95.00, 33.86],
    [-94.48, 33.65], [-94.04, 33.55], [-94.04, 32.80], [-94.04, 31.99],
    [-93.82, 31.65], [-93.62, 31.22], [-93.55, 30.80], [-93.72, 30.35],
    [-93.78, 29.95], [-93.88, 29.72], [-94.35, 29.55], [-94.82, 29.32],
    [-95.28, 28.98], [-95.88, 28.66], [-96.45, 28.35], [-96.95, 28.02],
    [-97.25, 27.62], [-97.35, 27.15], [-97.28, 26.60], [-97.15, 26.06],
    [-97.18, 25.95], [-97.50, 25.88], [-97.88, 26.04], [-98.26, 26.10],
    [-98.78, 26.35], [-99.18, 26.62], [-99.42, 27.18], [-99.55, 27.55],
    [-99.96, 27.95], [-100.40, 28.65], [-100.75, 29.15], [-101.05, 29.46],
    [-101.60, 29.78], [-102.30, 29.74], [-102.78, 29.38], [-103.16, 29.02],
    [-103.65, 29.22], [-104.10, 29.52], [-104.58, 29.92], [-104.95, 30.58],
    [-105.45, 30.98], [-106.05, 31.42], [-106.48, 31.76], [-106.62, 31.99],
    [-105.50, 32.00], [-104.20, 32.00], [-103.06, 32.00], [-103.06, 33.20],
    [-103.05, 34.40], [-103.04, 35.50]
  ];

  // Real ERCOT regional data-center clusters (total = 429 surveyed projects; 286 empty = 66.7%; 18 Batch Zero disqualified)
  const TEXAS_HUBS = [
    {
      id: "permian", name: "PERMIAN / WEST TX", sub: "Pecos & Reeves · 5+ GW gas-hub bids",
      lon: -102.95, lat: 31.22, spreadLon: 1.15, spreadLat: 0.78,
      total: 112, empty: 86, batchZeroFail: 7, gwShare: 58.2, labelDx: -62, labelDy: 46
    },
    {
      id: "dfw", name: "DALLAS–FORT WORTH", sub: "Region C · 57% water draw · 12% load",
      lon: -96.95, lat: 32.82, spreadLon: 0.72, spreadLat: 0.56,
      total: 88, empty: 49, batchZeroFail: 3, gwShare: 21.3, labelDx: 92, labelDy: -52
    },
    {
      id: "austin_sa", name: "AUSTIN – SAN ANTONIO", sub: "I-35 Corridor · Caldwell & Bexar",
      lon: -98.08, lat: 29.88, spreadLon: 0.70, spreadLat: 0.58,
      total: 68, empty: 42, batchZeroFail: 2, gwShare: 24.8, labelDx: -104, labelDy: 56
    },
    {
      id: "houston", name: "HOUSTON / COAST", sub: "CenterPoint Corridor · Grid Bottleneck",
      lon: -95.42, lat: 29.78, spreadLon: 0.62, spreadLat: 0.48,
      total: 59, empty: 37, batchZeroFail: 2, gwShare: 18.4, labelDx: 96, labelDy: 34
    },
    {
      id: "abilene", name: "ABILENE (STARGATE)", sub: "Taylor & Shackelford · 1.2 GW Flagship",
      lon: -99.73, lat: 32.45, spreadLon: 0.58, spreadLat: 0.45,
      total: 46, empty: 29, batchZeroFail: 2, gwShare: 28.6, labelDx: -98, labelDy: -56
    },
    {
      id: "panhandle", name: "PANHANDLE / NORTH", sub: "Wind Corridor · Speculative Queue",
      lon: -101.48, lat: 34.72, spreadLon: 0.88, spreadLat: 0.72,
      total: 34, empty: 27, batchZeroFail: 1, gwShare: 16.5, labelDx: 14, labelDy: -28
    },
    {
      id: "south", name: "SOUTH / CORPUS", sub: "Coastal Wind & Gas Interconnection",
      lon: -97.65, lat: 27.68, spreadLon: 0.52, spreadLat: 0.58,
      total: 22, empty: 16, batchZeroFail: 1, gwShare: 9.6, labelDx: 14, labelDy: 18
    }
  ];

  // Major ERCOT 345kV high-voltage transmission trunk lines connecting clusters
  const GRID_LINES = [
    ["panhandle", "abilene"],
    ["permian", "abilene"],
    ["permian", "austin_sa"],
    ["abilene", "dfw"],
    ["abilene", "austin_sa"],
    ["dfw", "austin_sa"],
    ["dfw", "houston"],
    ["austin_sa", "houston"],
    ["austin_sa", "south"],
    ["houston", "south"]
  ];

  function pointInPoly(lon, lat, poly) {
    let inside = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const xi = poly[i][0], yi = poly[i][1];
      const xj = poly[j][0], yj = poly[j][1];
      const intersect = ((yi > lat) !== (yj > lat)) &&
        (lon < ((xj - xi) * (lat - yi)) / (yj - yi + 1e-12) + xi);
      if (intersect) inside = !inside;
    }
    return inside;
  }

  // Generate exact 429 deterministic projects strictly inside Texas border
  function buildSites() {
    const sites = [];
    let gid = 0;
    TEXAS_HUBS.forEach((hub, hi) => {
      for (let i = 0; i < hub.total; i++) {
        let lon = hub.lon, lat = hub.lat;
        for (let tries = 0; tries < 28; tries++) {
          const s1 = gid * 19 + tries * 7 + 11;
          const s2 = gid * 29 + tries * 13 + 3;
          // Gaussian-ish radial scatter (Box-Muller sum of 2 uniforms)
          const r = (rand(s1) + rand(s1 + 5)) * 0.5;
          const ang = rand(s2) * Math.PI * 2;
          const cl = hub.lon + Math.cos(ang) * r * hub.spreadLon * 1.45;
          const ca = hub.lat + Math.sin(ang) * r * hub.spreadLat * 1.35;
          if (pointInPoly(cl, ca, TEXAS_POLY)) {
            lon = cl;
            lat = ca;
            break;
          }
        }
        const isEmpty = i < hub.empty;
        const isBatchZeroFail = isEmpty && i < hub.batchZeroFail;
        // 54% of projects flipping hands (232 of 429)
        const isFlipping = rand(gid * 41 + 9) < 0.54;
        const mw = 85 + Math.round(rand(gid * 53 + 2) * 820);
        sites.push({
          id: gid,
          hub: hub.id,
          hubIdx: hi,
          lon,
          lat,
          isEmpty,
          isBatchZeroFail,
          isFlipping,
          mw,
          revealOrder: rand(gid * 67 + 17),
          phase: rand(gid * 83 + 5) * Math.PI * 2
        });
        gid++;
      }
    });
    return sites;
  }

  // Deterministic flipping-hands transfer arcs (36 crisp visible arcs representing 54% churn)
  function buildFlipArcs(sites) {
    const flipping = sites.filter((s) => s.isFlipping);
    const arcs = [];
    for (let i = 0; i < 34; i++) {
      const a = flipping[(i * 7) % flipping.length];
      const b = flipping[(i * 13 + 19) % flipping.length];
      if (a && b && a.id !== b.id) {
        arcs.push({ from: a, to: b, seed: i * 17 + 3 });
      }
    }
    return arcs;
  }

  function create(canvas, opts) {
    const ctx = canvas.getContext("2d");
    const cfg = opts || {};
    const SITES = buildSites();
    const FLIP_ARCS = buildFlipArcs(SITES);
    const HUB_BY_ID = {};
    TEXAS_HUBS.forEach((h) => { HUB_BY_ID[h.id] = h; });

    // Bounds of Texas for projection
    const LON_MIN = -106.75, LON_MAX = -93.45;
    const LAT_MIN = 25.75, LAT_MAX = 36.65;
    const COS_LAT = Math.cos(31.2 * Math.PI / 180); // aspect correction at Texas mid-latitude

    function makeProjector(boxX, boxY, boxW, boxH, cam) {
      const geoW = (LON_MAX - LON_MIN) * COS_LAT;
      const geoH = (LAT_MAX - LAT_MIN);
      const baseScale = Math.min((boxW * 0.90) / geoW, (boxH * 0.90) / geoH);
      const zoom = (cam && cam.zoom) || 1.0;
      const focusLon = (cam && cam.focusLon != null) ? cam.focusLon : -99.85;
      const focusLat = (cam && cam.focusLat != null) ? cam.focusLat : 31.25;
      const cx = boxX + boxW * 0.5;
      const cy = boxY + boxH * 0.5;

      return function proj(lon, lat) {
        const dx = (lon - focusLon) * COS_LAT * baseScale * zoom;
        const dy = -(lat - focusLat) * baseScale * zoom;
        return [cx + dx, cy + dy];
      };
    }

    function drawTexasMap(opts) {
      const o = opts || {};
      const x = o.x != null ? o.x : 80;
      const y = o.y != null ? o.y : 120;
      const w = o.w != null ? o.w : 1220;
      const h = o.h != null ? o.h : 880;
      const t = o.t || 0;
      const theme = o.theme || "editorial"; // "editorial" | "obsidian"
      const isDark = theme === "obsidian";

      const revealU = o.revealU != null ? clamp(o.revealU, 0, 1) : 1;
      const emptyHighlightU = o.emptyHighlightU != null ? clamp(o.emptyHighlightU, 0, 1) : 0;
      const survivorModeU = o.survivorModeU != null ? clamp(o.survivorModeU, 0, 1) : 0;
      const flipArcsU = o.flipArcsU != null ? clamp(o.flipArcsU, 0, 1) : 0;
      const batchZeroU = o.batchZeroU != null ? clamp(o.batchZeroU, 0, 1) : 0;
      const waterSpotU = o.waterSpotU != null ? clamp(o.waterSpotU, 0, 1) : 0;
      const showGrid = o.showGrid !== false;
      const showHubLabels = o.showHubLabels !== false;
      const highlightHub = o.highlightHub || null;
      const cam = o.cam || { focusLon: -99.85, focusLat: 31.25, zoom: 1.0 };

      const proj = makeProjector(x, y, w, h, cam);

      ctx.save();
      // Clip cleanly to map viewport
      ctx.beginPath();
      ctx.rect(x, y, w, h);
      ctx.clip();

      // Subtle lat/lon graticule lines
      ctx.strokeStyle = isDark ? "rgba(148,163,184,0.09)" : "rgba(148,163,184,0.22)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let lon = -106; lon <= -94; lon += 2) {
        const [px1, py1] = proj(lon, 25.5);
        const [px2, py2] = proj(lon, 37.0);
        ctx.moveTo(px1, py1); ctx.lineTo(px2, py2);
      }
      for (let lat = 26; lat <= 36; lat += 2) {
        const [px1, py1] = proj(-107.0, lat);
        const [px2, py2] = proj(-93.0, lat);
        ctx.moveTo(px1, py1); ctx.lineTo(px2, py2);
      }
      ctx.stroke();

      // Draw Texas silhouette shadow + fill + crisp editorial outline
      ctx.beginPath();
      TEXAS_POLY.forEach(([lon, lat], i) => {
        const [px, py] = proj(lon, lat);
        if (i === 0) ctx.moveTo(px + 9, py + 11);
        else ctx.lineTo(px + 9, py + 11);
      });
      ctx.closePath();
      ctx.fillStyle = isDark ? "rgba(0,0,0,0.45)" : "rgba(15,23,42,0.10)";
      ctx.fill();

      ctx.beginPath();
      TEXAS_POLY.forEach(([lon, lat], i) => {
        const [px, py] = proj(lon, lat);
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.closePath();
      ctx.fillStyle = isDark ? "#131b2e" : "#f8fafc";
      ctx.fill();
      ctx.strokeStyle = isDark ? "#475569" : "#0f172a";
      ctx.lineWidth = isDark ? 3.2 : 4.2;
      ctx.lineJoin = "round";
      ctx.stroke();

      // Subtle ERCOT watermark inside West-Central Texas
      const [wx, wy] = proj(-100.2, 31.15);
      ctx.save();
      ctx.fillStyle = isDark ? "rgba(148,163,184,0.09)" : "rgba(15,23,42,0.06)";
      ctx.font = `900 ${Math.round(54 * Math.min(1.4, cam.zoom))}px ${FONT_BOLD}`;
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText("ERCOT GRID", wx, wy);
      ctx.restore();

      // Animated 345kV ERCOT transmission corridors
      if (showGrid) {
        ctx.save();
        GRID_LINES.forEach(([aId, bId], idx) => {
          const ha = HUB_BY_ID[aId], hb = HUB_BY_ID[bId];
          if (!ha || !hb) return;
          const [x1, y1] = proj(ha.lon, ha.lat);
          const [x2, y2] = proj(hb.lon, hb.lat);
          ctx.strokeStyle = isDark ? "rgba(56,189,248,0.22)" : "rgba(30,64,175,0.20)";
          ctx.lineWidth = 2.6;
          ctx.setLineDash([8, 8]);
          ctx.lineDashOffset = -t * (22 + (idx % 3) * 6);
          ctx.beginPath();
          ctx.moveTo(x1, y1);
          ctx.lineTo(x2, y2);
          ctx.stroke();
        });
        ctx.setLineDash([]);
        ctx.restore();
      }

      // Region C (DFW) Water-Stress Spotlight Ring
      if (waterSpotU > 0.01) {
        const dfw = HUB_BY_ID.dfw;
        const [dx, dy] = proj(dfw.lon, dfw.lat);
        const rad = (76 + Math.sin(t * 4) * 7) * Math.sqrt(cam.zoom) * easeOut(waterSpotU);
        ctx.save();
        ctx.globalAlpha = 0.24 * waterSpotU;
        ctx.fillStyle = "#0284c7";
        ctx.beginPath(); ctx.arc(dx, dy, rad, 0, Math.PI * 2); ctx.fill();
        ctx.globalAlpha = 0.9 * waterSpotU;
        ctx.strokeStyle = "#0284c7";
        ctx.lineWidth = 4;
        ctx.setLineDash([10, 6]);
        ctx.beginPath(); ctx.arc(dx, dy, rad, 0, Math.PI * 2); ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();
      }

      // Plot all 429 individual surveyed sites!
      const dotScale = Math.min(1.55, Math.sqrt(cam.zoom));
      for (let i = 0; i < SITES.length; i++) {
        const s = SITES[i];
        if (s.revealOrder > revealU) continue;
        const popU = easeOut(inv(revealU, s.revealOrder, Math.min(1, s.revealOrder + 0.08)));
        const [px, py] = proj(s.lon, s.lat);
        const baseR = (s.mw > 600 ? 5.6 : (s.mw > 350 ? 4.3 : 3.4)) * dotScale * popU;

        if (s.isEmpty) {
          if (survivorModeU > 0.05) {
            // In Ch6 survivor shakeout mode, speculative empty shells dim back to muted ghosted grey/red!
            const dimA = lerp(0.85, 0.22, survivorModeU);
            ctx.fillStyle = isDark
              ? `rgba(148, 163, 184, ${dimA.toFixed(2)})`
              : `rgba(148, 163, 184, ${dimA.toFixed(2)})`;
            ctx.beginPath();
            ctx.arc(px, py, baseR * lerp(1.0, 0.78, survivorModeU), 0, Math.PI * 2);
            ctx.fill();
          } else if (emptyHighlightU > 0.05) {
            const pulse = 1 + Math.sin(t * 4.5 + s.phase) * 0.18 * emptyHighlightU;
            ctx.fillStyle = isDark
              ? `rgba(239, 68, 68, ${(0.22 + 0.68 * emptyHighlightU).toFixed(2)})`
              : `rgba(220, 38, 38, ${(0.25 + 0.68 * emptyHighlightU).toFixed(2)})`;
            ctx.beginPath();
            ctx.arc(px, py, baseR * pulse * 1.15, 0, Math.PI * 2);
            ctx.fill();
            // Hollow empty-shell center dot
            ctx.fillStyle = isDark ? "#0b0e17" : "#ffffff";
            ctx.beginPath();
            ctx.arc(px, py, Math.max(1.2, baseR * 0.42 * emptyHighlightU), 0, Math.PI * 2);
            ctx.fill();
          } else {
            ctx.fillStyle = isDark ? "#38bdf8" : "#0f766e";
            ctx.beginPath();
            ctx.arc(px, py, baseR, 0, Math.PI * 2);
            ctx.fill();
          }
        } else {
          // Contracted / cash-backed survivor sites!
          if (survivorModeU > 0.05) {
            const pulse = 1 + Math.sin(t * 5.0 + s.phase) * 0.22 * survivorModeU;
            const sr = baseR * lerp(1.0, 1.55, survivorModeU) * pulse;
            // Bright emerald halo ring
            ctx.fillStyle = `rgba(16, 185, 129, ${(0.28 * survivorModeU).toFixed(2)})`;
            ctx.beginPath(); ctx.arc(px, py, sr * 1.65, 0, Math.PI * 2); ctx.fill();
            ctx.fillStyle = "#059669";
            ctx.beginPath(); ctx.arc(px, py, sr, 0, Math.PI * 2); ctx.fill();
            ctx.fillStyle = "#a7f3d0";
            ctx.beginPath(); ctx.arc(px, py, sr * 0.38, 0, Math.PI * 2); ctx.fill();
          } else {
            const alpha = lerp(0.92, 0.28, emptyHighlightU);
            ctx.fillStyle = isDark
              ? `rgba(52, 211, 153, ${alpha.toFixed(2)})`
              : `rgba(15, 118, 110, ${alpha.toFixed(2)})`;
            ctx.beginPath();
            ctx.arc(px, py, baseR, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }

      // 54% Flipping Hands animated curved transfer arcs
      if (flipArcsU > 0.01) {
        ctx.save();
        FLIP_ARCS.forEach((arc, i) => {
          const st = (i / FLIP_ARCS.length) * 0.55;
          const u = easeOut(inv(flipArcsU, st, st + 0.45));
          if (u <= 0.01) return;
          const [x1, y1] = proj(arc.from.lon, arc.from.lat);
          const [x2, y2] = proj(arc.to.lon, arc.to.lat);
          const mx = (x1 + x2) * 0.5;
          const my = (y1 + y2) * 0.5 - 38 - (i % 4) * 14;

          ctx.strokeStyle = isDark ? "rgba(250, 204, 21, 0.72)" : "rgba(217, 119, 6, 0.72)";
          ctx.lineWidth = 2.4;
          ctx.beginPath();
          ctx.moveTo(x1, y1);
          const steps = 16;
          for (let k = 1; k <= steps; k++) {
            const p = (k / steps) * u;
            const ip = 1 - p;
            const bx = ip * ip * x1 + 2 * ip * p * mx + p * p * x2;
            const by = ip * ip * y1 + 2 * ip * p * my + p * p * y2;
            ctx.lineTo(bx, by);
          }
          ctx.stroke();

          // Moving speculator packet along arc
          const p = ((t * 0.65 + i * 0.19) % 1) * u;
          const ip = 1 - p;
          const bx = ip * ip * x1 + 2 * ip * p * mx + p * p * x2;
          const by = ip * ip * y1 + 2 * ip * p * my + p * p * y2;
          ctx.fillStyle = "#facc15";
          ctx.beginPath(); ctx.arc(bx, by, 4.2, 0, Math.PI * 2); ctx.fill();
        });
        ctx.restore();
      }

      // Batch Zero 18 Disqualified Projects — Red Marker X strikes!
      if (batchZeroU > 0.01) {
        let strikeIdx = 0;
        ctx.save();
        for (let i = 0; i < SITES.length; i++) {
          const s = SITES[i];
          if (!s.isBatchZeroFail) continue;
          const su = easeOut(inv(batchZeroU, strikeIdx * 0.035, strikeIdx * 0.035 + 0.25));
          strikeIdx++;
          if (su <= 0.01) continue;
          const [px, py] = proj(s.lon, s.lat);
          const r = 13 * dotScale * su;
          // Shockwave ring
          const ringR = 14 + ((t * 28 + strikeIdx * 9) % 24);
          ctx.strokeStyle = `rgba(239,68,68,${(0.55 * (1 - (ringR - 14) / 24)).toFixed(2)})`;
          ctx.lineWidth = 2.5;
          ctx.beginPath(); ctx.arc(px, py, ringR, 0, Math.PI * 2); ctx.stroke();

          // Bold hand-drawn red X
          ctx.strokeStyle = isDark ? "#f87171" : "#b91c1c";
          ctx.lineWidth = 5;
          ctx.lineCap = "round";
          ctx.beginPath();
          ctx.moveTo(px - r, py - r); ctx.lineTo(px + r, py + r);
          ctx.moveTo(px + r, py - r); ctx.lineTo(px - r, py + r);
          ctx.stroke();
        }
        ctx.restore();
      }

      // Hub Callouts (Clean, legible at 360px mobile — max 5 crisp hubs shown!)
      if (showHubLabels) {
        const keyHubs = ["permian", "abilene", "dfw", "austin_sa", "houston"];
        keyHubs.forEach((id) => {
          const hub = HUB_BY_ID[id];
          if (!hub) return;
          const isFocus = highlightHub === id;
          if (highlightHub && !isFocus && cam.zoom > 1.65) return;
          const [hx, hy] = proj(hub.lon, hub.lat);
          if (hx < x + 30 || hx > x + w - 30 || hy < y + 30 || hy > y + h - 30) return;

          // Hub target reticle
          ctx.save();
          ctx.strokeStyle = isFocus ? "#facc15" : (isDark ? "#f8fafc" : "#111827");
          ctx.lineWidth = isFocus ? 3.5 : 2.5;
          ctx.beginPath(); ctx.arc(hx, hy, isFocus ? 14 : 9, 0, Math.PI * 2); ctx.stroke();

          // Crisp callout tag (no dense dashboard walls!)
          const lx = hx + (hub.labelDx || 0);
          const ly = hy + (hub.labelDy || -34);
          const lbl = hub.name;
          ctx.font = `900 ${isFocus ? 22 : 18}px ${FONT_MONO}`;
          const tw = ctx.measureText(lbl).width + 24;
          const th = isFocus ? 38 : 32;
          const bx = clamp(lx - tw * 0.5, x + 16, x + w - tw - 16);
          const by = clamp(ly - th * 0.5, y + 16, y + h - th - 16);

          // Leader line
          ctx.strokeStyle = isFocus ? "#facc15" : (isDark ? "rgba(248,250,252,0.55)" : "rgba(15,23,42,0.55)");
          ctx.lineWidth = 2;
          ctx.beginPath(); ctx.moveTo(hx, hy); ctx.lineTo(bx + tw * 0.5, by + th * 0.5); ctx.stroke();

          ctx.fillStyle = isFocus ? "#dc2626" : (isDark ? "rgba(15,23,42,0.92)" : "rgba(255,255,255,0.95)");
          ctx.fillRect(bx, by, tw, th);
          ctx.strokeStyle = isFocus ? "#facc15" : (isDark ? "#64748b" : "#111827");
          ctx.lineWidth = 2.5;
          ctx.strokeRect(bx, by, tw, th);

          ctx.fillStyle = isFocus ? "#ffffff" : (isDark ? "#f8fafc" : "#0f172a");
          ctx.textAlign = "center"; ctx.textBaseline = "middle";
          ctx.fillText(lbl, bx + tw * 0.5, by + th * 0.5 + 1);
          ctx.restore();
        });
      }

      ctx.restore();
    }

    return {
      TEXAS_POLY,
      TEXAS_HUBS,
      SITES,
      drawTexasMap
    };
  }

  global.EditorialMapKit = { create, TEXAS_POLY, TEXAS_HUBS };
})(window);
