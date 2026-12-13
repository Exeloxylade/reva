// bake-map.mjs - bake a real-imagery map camera flight to MP4 + per-frame pin screen positions.
//
// Why bake: HyperFrames renders must be offline and identical every time. Live map tiles are
// neither. So we fly MapLibre once in headless Chrome, save every frame, and encode an MP4.
// We also save where each place lands on screen in every frame (<name>-track.json), so the
// HyperFrames composition can draw live pins, labels and routes that stick to the map.
//
// Usage:
//   node bake-map.mjs <shots.json> [--out <dir>] [--stills 0,4.5,12] [--range 0-6]
//   --stills  only write PNG stills at those seconds (fast camera check, no MP4)
//   --range   only bake that time window in seconds (quick test)
//
// shots.json:
// {
//   "name": "yogya", "fps": 30, "duration": 60, "style": "satellite",   // satellite | dark | light | {z}/{x}/{y} url
//   "projection": "globe",                                             // globe | mercator
//   "places": [{ "id": "tugu", "lng": 110.367, "lat": -7.783 }],
//   "keys": [ { "t": 0, "lng": 100, "lat": -2, "zoom": 1.8, "pitch": 0, "bearing": 0 },
//             { "t": 3, "lng": 110.36, "lat": -7.78, "zoom": 10, "arc": 0 } ]
// }
// Between two keys the camera eases (cubic in-out). "arc" on a key = how many zoom levels to pull
// out mid-flight on the way to it (a fly-over hop). Two keys at the same spot = a hold; nudge
// zoom/bearing a little between them for a slow living push.
import { readFileSync, mkdirSync, writeFileSync, existsSync, readdirSync, rmSync } from "node:fs";
import { join, resolve, dirname } from "node:path";
import { homedir } from "node:os";
import { spawnSync } from "node:child_process";
import puppeteer from "puppeteer-core";

const args = process.argv.slice(2);
if (!args[0] || args.includes("--help")) {
  console.log("usage: node bake-map.mjs <shots.json> [--out dir] [--stills 0,4.5] [--range 0-6]");
  process.exit(args[0] ? 0 : 1);
}
const opt = (k) => { const i = args.indexOf(k); return i > 0 ? args[i + 1] : null; };
const shotsPath = resolve(args[0]);
const S = JSON.parse(readFileSync(shotsPath, "utf8"));
const OUT = resolve(opt("--out") || dirname(shotsPath));
const NAME = S.name || "basemap";
const FPS = S.fps || 30, W = S.width || 1920, H = S.height || 1080;
const N = Math.round(FPS * S.duration);
const stills = opt("--stills") ? opt("--stills").split(",").map(Number) : null;
const range = opt("--range") ? opt("--range").split("-").map(Number) : null;

const TILES = {
  satellite: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
  dark: "https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png",
  light: "https://a.basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png",
}[S.style || "satellite"] || S.style;

function findChrome() {
  if (process.env.CHROME && existsSync(process.env.CHROME)) return process.env.CHROME;
  const exe = process.platform === "win32" ? "chrome-headless-shell.exe" : "chrome-headless-shell";
  for (const base of [join(homedir(), ".cache", "hyperframes", "chrome", "chrome-headless-shell"),
                      join(homedir(), ".cache", "puppeteer", "chrome-headless-shell")]) {
    if (!existsSync(base)) continue;
    for (const v of readdirSync(base).sort().reverse())
      for (const inner of readdirSync(join(base, v))) {
        const p = join(base, v, inner, exe);
        if (existsSync(p)) return p;
      }
  }
  throw new Error("No chrome-headless-shell. Run: npx.cmd -y hyperframes browser ensure");
}

// Seeded stars behind the globe so every bake is the same.
let seed = 7;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const STARS = Array.from({ length: 260 }, () =>
  `<circle cx="${(rnd() * W) | 0}" cy="${(rnd() * H) | 0}" r="${(rnd() * 1.3 + 0.3).toFixed(2)}" fill="#fff" opacity="${(rnd() * 0.6 + 0.2).toFixed(2)}"/>`).join("");

const GLOBE = (S.projection || "globe") === "globe";

// Areas (borders to draw): "areas": [{ "id": "diy", "file": "diy.geojson" }] (file from get-area.mjs).
// Outer rings only; holes are rare for admin areas and would only clutter a draw-on line.
const AREAS = (S.areas || []).map((a) => {
  const g = JSON.parse(readFileSync(resolve(dirname(shotsPath), a.file), "utf8"));
  const geom = g.geometry || g;
  const polys = geom.type === "Polygon" ? [geom.coordinates] : geom.coordinates;
  return { id: a.id, rings: polys.map((p) => p[0]) };
});
const PAGE = `<!doctype html><html><head>
<link href="https://cdn.jsdelivr.net/npm/maplibre-gl@5.24.0/dist/maplibre-gl.css" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/maplibre-gl@5.24.0/dist/maplibre-gl.js"></script>
<style>*{margin:0}html,body{width:${W}px;height:${H}px;overflow:hidden;background:radial-gradient(ellipse at 50% 55%,#0b1630 0%,#050812 55%,#020308 100%)}
svg{position:absolute;inset:0}#map{position:absolute;inset:0;width:${W}px;height:${H}px}.maplibregl-control-container{display:none!important}</style>
</head><body>${GLOBE ? `<svg width="${W}" height="${H}">${STARS}</svg>` : ""}<div id="map"></div><script>
var KEYS=${JSON.stringify(S.keys)}, PLACES=${JSON.stringify(S.places || [])}, AREAS=${JSON.stringify(AREAS)};
var map=new maplibregl.Map({container:"map",style:{version:8,projection:{type:${GLOBE ? '"globe"' : '"mercator"'}},
  sky:${GLOBE ? '{"atmosphere-blend":["interpolate",["linear"],["zoom"],0,1,5,1,7,0]}' : "undefined"},
  sources:{s:{type:"raster",tiles:[${JSON.stringify(TILES)}],tileSize:256,maxzoom:19}},
  layers:${GLOBE ? "[]" : '[{id:"bg",type:"background",paint:{"background-color":"#05070d"}}]'}.concat([{id:"s",type:"raster",source:"s",paint:{"raster-fade-duration":0}}])},
  center:[KEYS[0].lng,KEYS[0].lat],zoom:KEYS[0].zoom,interactive:false,attributionControl:false,fadeDuration:0,
  maxTileCacheSize:8000,canvasContextAttributes:{alpha:${GLOBE},preserveDrawingBuffer:true}});
function ease(x){return x<0.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;}
function lerp(a,b,s){return a+(b-a)*s;}
function camAt(t){
  var i=0; while(i<KEYS.length-2 && t>=KEYS[i+1].t) i++;
  var a=KEYS[i], b=KEYS[Math.min(i+1,KEYS.length-1)];
  var u=b.t>a.t?Math.min(1,Math.max(0,(t-a.t)/(b.t-a.t))):1, s=ease(u);
  var z=lerp(a.zoom,b.zoom,s)-(b.arc||0)*Math.sin(Math.PI*s);
  return {center:[lerp(a.lng,b.lng,s),lerp(a.lat,b.lat,s)],zoom:z,
          pitch:lerp(a.pitch||0,b.pitch||0,s),bearing:lerp(a.bearing||0,b.bearing||0,s)};
}
window.__ready=new Promise(function(r){map.on("load",r);});
window.__setCam=function(t){map.jumpTo(camAt(t));};
window.__waitIdle=function(ms){return new Promise(function(res){var t0=performance.now();
  (function poll(){ if(map.loaded()&&map.areTilesLoaded()){map.triggerRepaint();
      requestAnimationFrame(function(){requestAnimationFrame(function(){res(false);});});return;}
    if(performance.now()-t0>ms){res(true);return;} setTimeout(poll,30);})();});};
window.__project=function(){return PLACES.map(function(p){var q=map.project([p.lng,p.lat]);
  return [Math.round(q.x*10)/10,Math.round(q.y*10)/10];});};
// Every border point to screen px (ints), rings flattened in order: [x0,y0,x1,y1,...]
window.__projectAreas=function(){return AREAS.map(function(a){var o=[];a.rings.forEach(function(r){r.forEach(function(c){
  var q=map.project(c);o.push(Math.round(q.x),Math.round(q.y));});});return o;});};
</script></body></html>`;

const gl = process.env.GL === "swiftshader"
  ? ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
  : ["--use-angle=d3d11", "--enable-gpu-rasterization", "--ignore-gpu-blocklist"];
const browser = await puppeteer.launch({
  executablePath: findChrome(), headless: true,
  args: ["--no-sandbox", "--hide-scrollbars", "--enable-webgl", `--window-size=${W},${H}`, ...gl],
});
try {
  const page = await browser.newPage();
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  await page.setContent(PAGE, { waitUntil: "load" });
  await page.evaluate(() => window.__ready);

  if (stills) {
    mkdirSync(join(OUT, "stills-" + NAME), { recursive: true });
    for (const t of stills) {
      await page.evaluate((tt) => window.__setCam(tt), t);
      const late = await page.evaluate(() => window.__waitIdle(15000));
      // stills only: draw the area borders + place dots on top, to check framing
      await page.evaluate(() => {
        let svg = document.getElementById("chk");
        if (!svg) { svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"); svg.id = "chk";
          svg.setAttribute("width", innerWidth); svg.setAttribute("height", innerHeight); svg.style.zIndex = 9; document.body.appendChild(svg); }
        let html = "";
        window.__projectAreas().forEach((xy) => { const pts = []; for (let i = 0; i < xy.length; i += 2) pts.push(xy[i] + "," + xy[i + 1]);
          html += `<polygon points="${pts.join(" ")}" fill="rgba(255,194,61,0.15)" stroke="#ffc23d" stroke-width="4"/>`; });
        window.__project().forEach((p) => { html += `<circle cx="${p[0]}" cy="${p[1]}" r="9" fill="#ffc23d" stroke="#fff" stroke-width="3"/>`; });
        svg.innerHTML = html;
      });
      const p = join(OUT, "stills-" + NAME, `t${String(t).replace(".", "_")}.png`);
      await page.screenshot({ path: p });
      console.log("still", t, "s ->", p, late ? "(TILES INCOMPLETE)" : "");
    }
  } else {
    const f0 = range ? Math.round(range[0] * FPS) : 0, f1 = range ? Math.min(N, Math.round(range[1] * FPS)) : N;
    const dir = join(OUT, "frames-" + NAME);
    if (existsSync(dir)) rmSync(dir, { recursive: true });
    mkdirSync(dir, { recursive: true });
    const track = [], areaTrack = AREAS.map(() => []), late = [], t0 = Date.now();
    for (let f = f0; f < f1; f++) {
      await page.evaluate((tt) => window.__setCam(tt), f / FPS);
      if (await page.evaluate(() => window.__waitIdle(12000))) late.push(f);
      await page.screenshot({ path: join(dir, `f${String(f - f0).padStart(5, "0")}.jpg`), type: "jpeg", quality: 92, optimizeForSpeed: true });
      track.push(await page.evaluate(() => window.__project()));
      if (AREAS.length) (await page.evaluate(() => window.__projectAreas())).forEach((xy, k) => areaTrack[k].push(xy));
      if ((f - f0) % 60 === 0 || f === f1 - 1) {
        const per = (Date.now() - t0) / 1000 / (f - f0 + 1);
        console.log(`  ${f - f0 + 1}/${f1 - f0} frames, ${per.toFixed(2)} s/frame, ~${Math.ceil(per * (f1 - f - 1) / 60)} min left`);
      }
    }
    const mp4 = join(OUT, NAME + ".mp4");
    const ff = spawnSync("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(FPS), "-i", join(dir, "f%05d.jpg"),
      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "1", "-crf", "18", "-movflags", "+faststart", mp4], { stdio: "inherit" });
    if (ff.status !== 0) throw new Error("ffmpeg failed");
    writeFileSync(join(OUT, NAME + "-track.json"), JSON.stringify({
      fps: FPS, start: f0 / FPS, frames: track.length, places: (S.places || []).map((p) => p.id), xy: track,
      areas: AREAS.map((a, k) => ({ id: a.id, rings: a.rings.map((r) => r.length), xy: areaTrack[k] })) }));
    rmSync(dir, { recursive: true });
    console.log(`done -> ${mp4} + ${NAME}-track.json`);
    if (late.length) { console.error(`WARNING: ${late.length} frame(s) had unloaded tiles: ${late.slice(0, 10).join(",")}`); process.exitCode = 2; }
  }
} finally {
  await browser.close();
}
