// get-area.mjs - download a real admin border (province, city, country) from OpenStreetMap Nominatim.
// Usage: node get-area.mjs "<query>" <out.geojson> [simplify-degrees=0.002]
// Prints every match so you can check it is the right place (osm_type should be "relation",
// class "boundary"). Writes the first boundary match. Respect Nominatim: 1 request, with User-Agent.
import { writeFileSync } from "node:fs";

//
// --ne: use Natural Earth 10m provinces instead (LAND-ONLY coastline). Use it when the OSM border
//       includes a sea zone (OSM coastal provinces often do: a big box over the ocean).
//       Query = province name as Natural Earth spells it, e.g. "Yogyakarta". ~40 MB download, cached.
const argv = process.argv.slice(2);
if (argv.includes("--ne")) {
  const [name, outNe] = argv.filter((a) => a !== "--ne");
  const { existsSync, readFileSync, mkdirSync } = await import("node:fs");
  const { join } = await import("node:path");
  const { homedir } = await import("node:os");
  const dir = join(homedir(), ".cache", "map-video"); mkdirSync(dir, { recursive: true });
  const cache = join(dir, "ne_10m_admin_1.geojson");
  if (!existsSync(cache)) {
    console.log("downloading Natural Earth 10m provinces (~40 MB, once)...");
    const r = await fetch("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_1_states_provinces.geojson");
    if (!r.ok) throw new Error("download HTTP " + r.status);
    writeFileSync(cache, Buffer.from(await r.arrayBuffer()));
  }
  const fc = JSON.parse(readFileSync(cache, "utf8"));
  const low = name.toLowerCase();
  const hits = fc.features.filter((f) => [f.properties.name, f.properties.name_en, f.properties.name_alt, f.properties.woe_name]
    .some((v) => v && String(v).toLowerCase().includes(low)));
  hits.forEach((f, i) => console.log(`${i}: ${f.properties.name} | ${f.properties.admin} | ${f.geometry.type}`));
  if (!hits.length) throw new Error("no Natural Earth province matches " + name);
  writeFileSync(outNe, JSON.stringify({ type: "Feature", properties: { name: hits[0].properties.name, source: "Natural Earth" }, geometry: hits[0].geometry }));
  console.log("wrote", outNe, "(first match)");
  process.exit(0);
}
// --union <out.geojson> "<q1>" "<q2>" ... : merge several OSM areas into ONE outline (e.g. the
//   regencies of a province, which stop at the coast, when the province border has a sea zone).
//   Edges two areas share are inner lines and get dropped; the rest is chained into the outline,
//   then simplified (~90 m). Prints the point count; check the still.
if (argv[0] === "--union") {
  const [, outU, ...qs] = argv;
  const K = (c) => c[0].toFixed(7) + "," + c[1].toFixed(7);
  const count = new Map(), coord = new Map();
  for (const qq of qs) {
    const u = "https://nominatim.openstreetmap.org/search?format=json&limit=3&polygon_geojson=1&polygon_threshold=0&q=" + encodeURIComponent(qq);
    const rows = await (await fetch(u, { headers: { "User-Agent": "reva-map-video/1.0" } })).json();
    const hit = rows.find((r) => r.class === "boundary" && /Polygon/.test(r.geojson?.type || ""));
    if (!hit) throw new Error("no boundary for " + qq);
    console.log("got", hit.display_name.slice(0, 70));
    const polys = hit.geojson.type === "Polygon" ? [hit.geojson.coordinates] : hit.geojson.coordinates;
    for (const p of polys) {
      const r = p[0];
      for (let i = 0; i < r.length - 1; i++) {
        const a = K(r[i]), b = K(r[i + 1]); if (a === b) continue;
        coord.set(a, r[i]); coord.set(b, r[i + 1]);
        const e = a < b ? a + "|" + b : b + "|" + a;
        count.set(e, (count.get(e) || 0) + 1);
      }
    }
    await new Promise((r) => setTimeout(r, 1100));
  }
  const adj = new Map();
  for (const [e, n] of count) if (n === 1) { const [a, b] = e.split("|");
    (adj.get(a) || adj.set(a, []).get(a)).push(b); (adj.get(b) || adj.set(b, []).get(b)).push(a); }
  const used = new Set(), rings = [];
  for (const start of adj.keys()) {
    const ring = [start]; let prev = null, cur = start;
    for (;;) {
      const nxt = (adj.get(cur) || []).find((n) => n !== prev && !used.has(cur < n ? cur + "|" + n : n + "|" + cur));
      if (!nxt) break;
      used.add(cur < nxt ? cur + "|" + nxt : nxt + "|" + cur); prev = cur; cur = nxt; ring.push(cur);
      if (cur === start) break;
    }
    if (ring.length > 3) rings.push(ring.map((k) => coord.get(k)));
  }
  rings.sort((a, b) => b.length - a.length);
  const dp = (pts, eps) => { if (pts.length < 3) return pts; let dmax = 0, idx = 0; const [x1, y1] = pts[0], [x2, y2] = pts[pts.length - 1];
    for (let i = 1; i < pts.length - 1; i++) { const [x, y] = pts[i]; const d = Math.abs((y2 - y1) * x - (x2 - x1) * y + x2 * y1 - y2 * x1) / (Math.hypot(y2 - y1, x2 - x1) || 1e-12); if (d > dmax) { dmax = d; idx = i; } }
    return dmax > eps ? dp(pts.slice(0, idx + 1), eps).slice(0, -1).concat(dp(pts.slice(idx), eps)) : [pts[0], pts[pts.length - 1]]; };
  // A closed ring starts and ends on the same point, so split it at the point farthest from the
  // start and simplify each half (plain Douglas-Peucker on a loop collapses to 2 points).
  const R = rings[0]; let far = 1, fd = 0;
  R.forEach((c, i) => { const d = Math.hypot(c[0] - R[0][0], c[1] - R[0][1]); if (d > fd) { fd = d; far = i; } });
  const outer = dp(R.slice(0, far + 1), 0.0008).slice(0, -1).concat(dp(R.slice(far), 0.0008));
  console.log(`rings found: ${rings.length} (sizes ${rings.slice(0, 4).map((r) => r.length).join(",")}); outline ${rings[0].length} -> ${outer.length} points`);
  writeFileSync(outU, JSON.stringify({ type: "Feature", properties: { name: "union", parts: qs }, geometry: { type: "Polygon", coordinates: [outer] } }));
  console.log("wrote", outU);
  process.exit(0);
}
const [q, out, thr = "0.002"] = argv;
if (!q || !out) { console.log('usage: node get-area.mjs "<query>" <out.geojson> [simplify] | --ne "<province>" <out>'); process.exit(1); }
const url = "https://nominatim.openstreetmap.org/search?format=json&limit=5&polygon_geojson=1&polygon_threshold=" +
  thr + "&q=" + encodeURIComponent(q);
const res = await fetch(url, { headers: { "User-Agent": "reva-map-video/1.0" } });
if (!res.ok) throw new Error("Nominatim HTTP " + res.status);
const rows = await res.json();
rows.forEach((r, i) => console.log(`${i}: ${r.osm_type}/${r.class}/${r.type} | ${r.display_name.slice(0, 90)} | ${r.geojson?.type}`));
const hit = rows.find((r) => r.class === "boundary" && /Polygon/.test(r.geojson?.type || ""));
if (!hit) throw new Error("no boundary polygon in the matches; try a fuller query");
const g = hit.geojson;
const polys = g.type === "Polygon" ? [g.coordinates] : g.coordinates;
const pts = polys.reduce((n, p) => n + p[0].length, 0);
writeFileSync(out, JSON.stringify({ type: "Feature", properties: { name: hit.display_name, osm: hit.osm_type + "/" + hit.osm_id }, geometry: g }));
console.log(`wrote ${out}: ${polys.length} polygon(s), ${pts} points, bbox ${hit.boundingbox.join(",")}`);
