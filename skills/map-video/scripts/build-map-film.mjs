// build-map-film.mjs - turn film.json + a baked map (bake-map.mjs) into a HyperFrames index.html.
//
// Usage: node build-map-film.mjs <project-dir>
// Reads  <project>/film.json and <project>/assets/<map>-track.json
// Writes <project>/index.html and <project>/assets/<map>-track.js  (track as a local script:
//        HyperFrames forbids fetch at render time, a local <script src> is fine)
//
// film.json keys: duration, accent, title, subtitle, introAt, outroAt, outroTitle, outroSub, credit,
//   map (asset base name, e.g. "yogya"), spots[]: { id, name, line, tag, flight, arrive, leave }
//   flight = when the camera leaves for this spot, arrive = camera lands, leave = next flight starts.
//   Times must match the keys in shots.json.
// Optional:
//   introPos / outroPos: "bl" | "br" | "tl" | "tr" | "top" | "center" (put text over empty ground)
//   area: { id, drawAt, drawDur, fill: 0.22, spotsFill: 0.06, spotsLine: 0.75 }
//     draws the baked border (shots.json "areas") as a line that travels around the outline,
//     with a glowing head dot, then fills it. During the spots it dims; at the outro it comes back.
import { readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";

const dir = resolve(process.argv[2] || ".");
const F = JSON.parse(readFileSync(join(dir, "film.json"), "utf8"));
const track = JSON.parse(readFileSync(join(dir, "assets", F.map + "-track.json"), "utf8"));
writeFileSync(join(dir, "assets", F.map + "-track.js"), "window.__TRACK=" + JSON.stringify(track) + ";\n");

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
const D = F.duration, A = F.accent || "#ffcc4d";
const idx = Object.fromEntries(track.places.map((p, i) => [p, i]));
for (const s of F.spots) if (!(s.id in idx)) throw new Error("spot not in track: " + s.id);

// ---- variables (editable in Studio) ----
const vars = [
  ["title", F.title], ["subtitle", F.subtitle], ["outroTitle", F.outroTitle], ["outroSub", F.outroSub],
  ...F.spots.flatMap((s) => [[s.id + "Name", s.name], [s.id + "Line", s.line], [s.id + "Tag", s.tag]]),
].map(([id, def]) => ({ id, type: "string", label: id, default: def }));

const cards = F.spots.map((s, i) => {
  // Card stays through the first ~0.7 s of the next flight so it is readable (check wants ~3.3 s+);
  // the next card only comes at the next arrive, so they never overlap.
  const start = s.arrive - 0.05, dur = +(s.leave + 0.75 - start).toFixed(2);
  return `
      <div id="card-${s.id}" class="clip card" data-start="${start}" data-duration="${dur}" data-track-kind="graphics">
        <div class="card-in" id="cardin-${s.id}">
          <div class="num">${String(i + 1).padStart(2, "0")}<span>/${String(F.spots.length).padStart(2, "0")}</span></div>
          <div class="name" data-var-text="${s.id}Name">${esc(s.name)}</div>
          <div class="line" data-var-text="${s.id}Line">${esc(s.line)}</div>
          <div class="tag" data-var-text="${s.id}Tag">${esc(s.tag)}</div>
        </div>
      </div>`;
}).join("");

const pins = F.spots.map((s) => `
        <div class="pin" id="pin-${s.id}"><div class="pin-in" id="pinin-${s.id}"><div class="dot"></div><div class="ring" id="ring-${s.id}"></div></div></div>`).join("");

// ---- sound: every hit has a cause on screen ----
let n = 0;
const au = (src, start, dur, vol) =>
  `\n      <audio id="sfx${++n}" class="clip" src="assets/${src}" data-start="${(+start).toFixed(2)}" data-duration="${dur}" data-volume="${vol}"></audio>`;
let audio = `\n      <audio id="music" class="clip" src="assets/music.wav" data-start="0" data-duration="${D}" data-volume="${F.musicVolume || 0.7}" data-fade-in="0.4" data-fade-out="2"></audio>`;
audio += au("whoosh_b.wav", 0.4, 1.1, 0.7);
audio += au("riser.wav", F.introAt - 2.0, 2.0, 0.7) + au("impact.wav", F.introAt - 0.02, 2.2, 0.9);
F.spots.forEach((s, i) => {
  audio += au(i % 2 ? "whoosh_b.wav" : "whoosh_a.wav", s.flight + 0.15, i % 2 ? 1.1 : 0.9, 0.75);
  audio += au("pop.wav", s.arrive + 0.03, 0.18, 0.8);
});
audio += au("riser.wav", F.outroAt - 2.0, 2.0, 0.7) + au("impact.wav", F.outroAt - 0.02, 2.2, 0.9);

// ---- DOM timeline ----
const tw = [];
tw.push(`tl.fromTo("#title", { y: 60, opacity: 0, scale: 1.06 }, { y: 0, opacity: 1, scale: 1, duration: 0.6, ease: "expo.out" }, ${F.introAt});`);
tw.push(`tl.fromTo("#subtitle", { y: 20, opacity: 0 }, { y: 0, opacity: 1, duration: 0.5, ease: "power3.out" }, ${F.introAt + 0.35});`);
tw.push(`tl.to("#introIn", { opacity: 0, y: -30, duration: 0.4, ease: "power2.in" }, ${F.spots[0].flight - 0.45});`);
F.spots.forEach((s) => {
  const a = s.arrive;
  tw.push(`tl.fromTo("#pinin-${s.id}", { y: -90, opacity: 0, scale: 0.6 }, { y: 0, opacity: 1, scale: 1, duration: 0.45, ease: "back.out(2.2)" }, ${a - 0.1});`);
  tw.push(`tl.fromTo("#ring-${s.id}", { scale: 0.4, opacity: 0.9 }, { scale: 2.6, opacity: 0, duration: 1.1, ease: "power2.out" }, ${a + 0.3});`);
  tw.push(`tl.fromTo("#cardin-${s.id}", { x: -60, opacity: 0 }, { x: 0, opacity: 1, duration: 0.45, ease: "expo.out" }, ${a});`);
  tw.push(`tl.fromTo("#cardin-${s.id} .tag", { scale: 0.7, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.35, ease: "back.out(2)" }, ${a + 0.35});`);
  tw.push(`tl.to("#cardin-${s.id}", { x: -40, opacity: 0, duration: 0.25, ease: "power2.in" }, ${(s.leave + 0.45).toFixed(2)});`);
});
tw.push(`tl.fromTo("#outroTitle", { y: 60, opacity: 0, scale: 1.06 }, { y: 0, opacity: 1, scale: 1, duration: 0.6, ease: "expo.out" }, ${F.outroAt});`);
tw.push(`tl.fromTo("#outroSub", { y: 20, opacity: 0 }, { y: 0, opacity: 1, duration: 0.5, ease: "power3.out" }, ${F.outroAt + 0.35});`);

// ---- area border (optional) ----
const AREA = F.area ? { fill: 0.22, spotsFill: 0.06, spotsLine: 0.75, drawDur: 2, ...F.area } : null;
let areaK = -1;
if (AREA) {
  areaK = (track.areas || []).findIndex((a) => a.id === AREA.id);
  if (areaK < 0) throw new Error(`area "${AREA.id}" not in the track: add it to shots.json "areas" and re-bake`);
  const endDraw = AREA.drawAt + AREA.drawDur;
  tw.push(`tl.fromTo("#areaFillG", { opacity: 0 }, { opacity: ${AREA.fill}, duration: 0.8, ease: "power2.out" }, ${endDraw - 0.2});`);
  tw.push(`tl.to("#areaFillG", { opacity: ${AREA.spotsFill}, duration: 0.8, ease: "power2.inOut" }, ${F.spots[0].flight});`);
  tw.push(`tl.to("#areaLineG", { opacity: ${AREA.spotsLine}, duration: 0.8, ease: "power2.inOut" }, ${F.spots[0].flight});`);
  tw.push(`tl.to("#areaFillG", { opacity: ${AREA.fill}, duration: 1.0, ease: "power2.inOut" }, ${F.spots[F.spots.length - 1].leave});`);
  tw.push(`tl.to("#areaLineG", { opacity: 1, duration: 1.0, ease: "power2.inOut" }, ${F.spots[F.spots.length - 1].leave});`);
}

const spotsJs = JSON.stringify(F.spots.map((s) => ({ id: s.id, i: idx[s.id], flight: s.flight, arrive: s.arrive })));

const html = `<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <script src="assets/${F.map}-track.js"></script>
    <style>
      :root { --ink: #ffffff; --accent: ${A}; --plate: rgba(8, 10, 16, 0.78); --font-display: "Inter", sans-serif; }
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: 1920px; height: 1080px; overflow: hidden; background: #000; }
      #root { position: relative; width: 100%; height: 100%; font-family: var(--font-display); color: var(--ink); }
      #map { position: absolute; inset: 0; width: 1920px; height: 1080px; object-fit: cover; z-index: 0; }
      #shade { position: absolute; inset: 0; z-index: 1; pointer-events: none;
        background: linear-gradient(to top right, rgba(0,0,0,0.70) 0%, rgba(0,0,0,0.25) 35%, transparent 60%),
                    radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.55) 100%); }
      #overlay { position: absolute; inset: 0; z-index: 2; }
      #route { position: absolute; inset: 0; }
      .pin { position: absolute; left: 0; top: 0; width: 0; height: 0; }
      .pin-in { position: absolute; left: -20px; top: -20px; width: 40px; height: 40px; }
      .dot { position: absolute; inset: 0; border-radius: 50%; background: var(--accent);
             border: 4px solid #fff; box-shadow: 0 4px 14px rgba(0,0,0,0.6); }
      .ring { position: absolute; inset: 0; border-radius: 50%; border: 3px solid var(--accent); opacity: 0; }
      #intro, #outro { position: absolute; inset: 0; z-index: 3; display: flex; flex-direction: column;
                       align-items: center; justify-content: center; text-align: center; }
      /* intro/outro text over empty ground, never over pins/area: F.introPos / F.outroPos = "bl" | "br" | "tl" | "tr" | "top" | "center" */
      #intro.pos-bl, #outro.pos-bl { justify-content: flex-end; align-items: flex-start; padding: 0 0 130px 140px; }
      #intro.pos-br, #outro.pos-br { justify-content: flex-end; align-items: flex-end; padding: 0 140px 130px 0; }
      #intro.pos-tl, #outro.pos-tl { justify-content: flex-start; align-items: flex-start; padding: 110px 0 0 140px; }
      #intro.pos-tr, #outro.pos-tr { justify-content: flex-start; align-items: flex-end; padding: 110px 140px 0 0; }
      #intro.pos-top, #outro.pos-top { justify-content: flex-start; padding-top: 110px; }
      #introIn, #outroIn { display: flex; flex-direction: column; align-items: center;
                           padding: 36px 64px; border-radius: 28px; background: var(--plate); }
      #title, #outroTitle { display: block; font-size: 112px; font-weight: 800; letter-spacing: 0.02em; line-height: 1; }
      #outroTitle { font-size: 84px; letter-spacing: -0.02em; }
      #subtitle, #outroSub { display: block; margin-top: 22px; font-size: 46px; font-weight: 600; color: var(--accent); }
      .card { position: absolute; left: 150px; bottom: 140px; z-index: 3; }
      .card-in { width: 760px; padding: 34px 40px; border-radius: 24px; background: var(--plate);
                 border-left: 8px solid var(--accent); }
      .num { font-size: 34px; font-weight: 800; color: var(--accent); }
      .num span { color: rgba(255,255,255,0.75); font-weight: 600; }
      .name { margin-top: 6px; font-size: 76px; font-weight: 800; letter-spacing: -0.02em; line-height: 1.02; }
      .line { margin-top: 14px; font-size: 36px; font-weight: 500; line-height: 1.25; color: rgba(255,255,255,0.95); }
      .tag { display: inline-block; margin-top: 20px; padding: 8px 20px; border-radius: 999px;
             background: var(--accent); color: #111; font-size: 28px; font-weight: 800; }
      #credit { position: absolute; right: 24px; bottom: 18px; z-index: 4; padding: 6px 12px; border-radius: 8px;
                background: rgba(0,0,0,0.6); color: rgba(255,255,255,0.85); font-size: 18px; }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="${D}" data-width="1920" data-height="1080"
         data-composition-variables='${JSON.stringify(vars).replace(/'/g, "&#39;")}'>
      <video id="map" class="clip" src="assets/${F.map}.mp4" data-start="0" data-duration="${D}" muted playsinline></video>
      <div id="shade" class="clip" data-start="0" data-duration="${D}"></div>
      <div id="overlay" class="clip" data-start="0" data-duration="${D}" data-track-kind="graphics" data-layout-allow-overflow>
        <svg id="route" width="1920" height="1080" viewBox="0 0 1920 1080">${AREA ? `
          <g id="areaFillG" opacity="0"><path id="areaFill" fill="${A}" fill-opacity="1" stroke="none" d="" /></g>
          <g id="areaLineG">
            <path id="areaGlow" fill="none" stroke="${A}" stroke-opacity="0.35" stroke-width="16" stroke-linejoin="round" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" d="" />
            <path id="areaLine" fill="none" stroke="${A}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" d="" />
            <circle id="areaHead" r="9" fill="#fff" stroke="${A}" stroke-width="4" opacity="0" />
          </g>` : ""}
          <polyline id="routeLine" fill="none" stroke="${A}" stroke-width="6" stroke-linecap="round"
                    stroke-linejoin="round" stroke-dasharray="2 14" points="" />
        </svg>${pins}
      </div>
      <div id="intro" class="clip pos-${F.introPos || "center"}" data-start="${F.introAt - 0.05}" data-duration="${(F.spots[0].flight - F.introAt + 0.05).toFixed(2)}" data-track-kind="graphics">
        <div id="introIn"><span id="title" data-var-text="title">${esc(F.title)}</span><span id="subtitle" data-var-text="subtitle">${esc(F.subtitle)}</span></div>
      </div>${cards}
      <div id="outro" class="clip pos-${F.outroPos || "bl"}" data-start="${F.outroAt - 0.05}" data-duration="${(D - F.outroAt + 0.05).toFixed(2)}" data-track-kind="graphics">
        <div id="outroIn"><span id="outroTitle" data-var-text="outroTitle">${esc(F.outroTitle)}</span><span id="outroSub" data-var-text="outroSub">${esc(F.outroSub)}</span></div>
      </div>
      <div id="credit" class="clip" data-start="0" data-duration="${D}" data-layout-ignore>${esc(F.credit)}</div>
      ${audio}
    </div>
    <script>
      // Pins + route follow the baked camera: positions come from the per-frame track.
      var T = window.__TRACK, SPOTS = ${spotsJs};
      var pinEls = SPOTS.map(function (s) { return document.getElementById("pin-" + s.id); });
      var line = document.getElementById("routeLine");
      function xyAt(t, i) {
        var f = Math.max(0, Math.min(T.frames - 1, Math.round((t - T.start) * T.fps)));
        return T.xy[f][i];
      }
      function renderAt(t) {
        var pts = [];
        SPOTS.forEach(function (s, k) {
          var p = xyAt(t, s.i), el = pinEls[k];
          el.style.transform = "translate(" + p[0] + "px," + p[1] + "px)";
          el.style.opacity = t >= s.arrive - 0.1 ? 1 : 0;
          if (k === 0 || t < s.flight) return;
          var prev = xyAt(t, SPOTS[k - 1].i);
          if (pts.length === 0) pts.push(prev);
          var u = Math.min(1, (t - s.flight) / (s.arrive - s.flight));
          u = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
          pts.push([prev[0] + (p[0] - prev[0]) * u, prev[1] + (p[1] - prev[1]) * u]);
        });
        line.setAttribute("points", pts.map(function (p) { return p[0].toFixed(1) + "," + p[1].toFixed(1); }).join(" "));
      }
      var AREA = ${AREA ? JSON.stringify({ k: areaK, drawAt: AREA.drawAt, drawDur: AREA.drawDur }) : "null"};
      if (AREA) {
        var aFill = document.getElementById("areaFill"), aLine = document.getElementById("areaLine"),
            aGlow = document.getElementById("areaGlow"), aHead = document.getElementById("areaHead");
        var AT = T.areas[AREA.k];
        // Start the draw at the top-most point of the outline on screen when the draw begins
        // (a peak or a north tip reads as a natural start). Rotates ring 0 only.
        var f0 = Math.max(0, Math.min(T.frames - 1, Math.round((AREA.drawAt - T.start) * T.fps)));
        var n0 = AT.rings[0], s0 = 0;
        for (var j = 1; j < n0; j++) if (AT.xy[f0][j * 2 + 1] < AT.xy[f0][s0 * 2 + 1]) s0 = j;
        var drawArea = function (t) {
          var f = Math.max(0, Math.min(T.frames - 1, Math.round((t - T.start) * T.fps)));
          var xy = AT.xy[f], d = "", o = 0;
          AT.rings.forEach(function (n) {
            var s = o === 0 ? s0 : 0;
            for (var i = 0; i < n; i++) { var q = o + ((i + s) % n); d += (i ? "L" : "M") + xy[q * 2] + " " + xy[q * 2 + 1]; }
            d += "Z"; o += n;
          });
          aFill.setAttribute("d", d); aLine.setAttribute("d", d); aGlow.setAttribute("d", d);
          var u = Math.max(0, Math.min(1, (t - AREA.drawAt) / AREA.drawDur));
          var p = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;   // ease in-out
          aLine.setAttribute("stroke-dashoffset", 1 - p); aGlow.setAttribute("stroke-dashoffset", 1 - p);
          if (u > 0 && u < 1) {
            var pt = aLine.getPointAtLength(aLine.getTotalLength() * p);
            aHead.setAttribute("cx", pt.x); aHead.setAttribute("cy", pt.y); aHead.setAttribute("opacity", 1);
          } else aHead.setAttribute("opacity", 0);
        };
      }
      var renderAll = function (t) { if (AREA) drawArea(t); renderAt(t); };
      window.addEventListener("hf-seek", function (e) { renderAll(e.detail.time); });
      renderAll(0);

      window.__timelines = window.__timelines || {};
      var tl = gsap.timeline({ paused: true });
      ${tw.join("\n      ")}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
`;
writeFileSync(join(dir, "index.html"), html);
console.log("wrote", join(dir, "index.html"), "with", F.spots.length, "spots,", n + 1, "audio clips");
