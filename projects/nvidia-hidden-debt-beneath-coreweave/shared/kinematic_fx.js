/* kinematic_fx.js — Deterministic 60fps Kinematic Physics, Camera Rig & Impact VFX Engine
   for Weird Protocol Finance Channel (REVA Live Browser Preview + Headless Render).
   100% pure deterministic functions of t — zero state accumulation, <0.3ms/frame, zero heavy SVG filters. */
(function () {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, u) => a + (b - a) * u;
  const seg = (t, a, b) => (b <= a ? (t >= b ? 1 : 0) : clamp((t - a) / (b - a)));
  const eo = (u) => 1 - Math.pow(1 - clamp(u), 3);
  const ei = (u) => { const c = clamp(u); return c * c * c; };

  function el(tag, attrs = {}, parent = null) {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (parent) parent.appendChild(n);
    return n;
  }
  function txt(str, attrs = {}, parent = null) {
    const n = el("text", attrs, parent);
    n.textContent = str;
    return n;
  }

  /* ---- 1. KINEMATIC PHYSICS CURVES ---- */
  function spring(t, t0, dur = 0.55, zeta = 5.4, omega = 13.8) {
    if (t <= t0) return 0;
    const u = (t - t0) / dur;
    if (u >= 1.35) return 1;
    return 1 - Math.exp(-zeta * u) * Math.cos(omega * u);
  }

  function overshoot(u, k = 1.70158) {
    const c = clamp(u) - 1;
    return 1 + (k + 1) * c * c * c + k * c * c;
  }

  function bounceOut(u) {
    const x = clamp(u);
    const n1 = 7.5625, d1 = 2.75;
    if (x < 1 / d1) return n1 * x * x;
    if (x < 2 / d1) { const a = x - 1.5 / d1; return n1 * a * a + 0.75; }
    if (x < 2.5 / d1) { const a = x - 2.25 / d1; return n1 * a * a + 0.9375; }
    const a = x - 2.625 / d1;
    return n1 * a * a + 0.984375;
  }

  /* Gravity fall + squash-and-stretch landing!
     Returns { yNorm (0=top -> 1=landed with tiny bounce), sx, sy, landed (0..1) } */
  function gravitySlam(t, t0, fallDur = 0.34) {
    if (t <= t0) return { yNorm: 0, sx: 0.92, sy: 1.12, landed: 0, dt: -1 };
    const dt = t - t0;
    if (dt < fallDur) {
      const u = dt / fallDur;
      const yNorm = u * u;
      return { yNorm, sx: lerp(0.95, 0.86, u), sy: lerp(1.06, 1.18, u), landed: 0, dt };
    }
    const post = dt - fallDur;
    const decay = Math.exp(-post * 9.5);
    const osc = Math.sin(post * 28.0) * decay;
    const bounceY = Math.max(0, Math.sin(post * 18.0)) * Math.exp(-post * 8.5) * 0.14;
    const sx = 1 + Math.max(0, -osc * 0.24 + decay * 0.18 * (post < 0.09 ? 1 : 0));
    const sy = 1 - Math.max(0, -osc * 0.22 + decay * 0.16 * (post < 0.09 ? 1 : 0));
    return { yNorm: 1 - bounceY, sx, sy, landed: clamp(post / 0.12), dt };
  }

  function pendulum(t, freq = 2.4, amp = 7, phase = 0) {
    return Math.sin(t * freq + phase) * amp;
  }

  /* Virtual 2D Camera Transform around (cx, cy) */
  function setCamera(svgEl, { zoom = 1, panX = 0, panY = 0, rot = 0, shakeX = 0, shakeY = 0, cx = 960, cy = 540 } = {}) {
    const tx = panX + shakeX;
    const ty = panY + shakeY;
    svgEl.setAttribute(
      "transform",
      `translate(${(cx + tx).toFixed(1)}, ${(cy + ty).toFixed(1)}) rotate(${rot.toFixed(2)}) scale(${zoom.toFixed(4)}) translate(${(-cx).toFixed(1)}, ${(-cy).toFixed(1)})`
    );
  }

  /* ---- 2. IMPACT BURST (Shockwave Ring + Comic Rays + Flying Sparks) ---- */
  function createImpactBurst(parent, { cx = 960, cy = 540, color = "#dc2626", ringColor = "#facc15", rays = 10, maxR = 210 } = {}) {
    const g = el("g", { transform: `translate(${cx}, ${cy})`, opacity: 0, style: "pointer-events:none" }, parent);
    const ring1 = el("circle", { cx: 0, cy: 0, r: 10, fill: "none", stroke: ringColor, "stroke-width": 14 }, g);
    const ring2 = el("circle", { cx: 0, cy: 0, r: 10, fill: "none", stroke: color, "stroke-width": 8 }, g);
    const rayEls = [];
    const sparks = [];
    for (let i = 0; i < rays; i++) {
      const ang = (i / rays) * Math.PI * 2 + (i % 2 ? 0.12 : -0.08);
      rayEls.push({
        el: el("line", { x1: 0, y1: 0, x2: 0, y2: 0, stroke: i % 2 ? ringColor : color, "stroke-width": i % 2 ? 8 : 6, "stroke-linecap": "round" }, g),
        ang,
        len: maxR * (0.68 + (i % 3) * 0.16)
      });
      sparks.push({
        el: el("rect", { x: -8, y: -5, width: 16, height: 10, rx: 3, fill: i % 2 ? "#facc15" : color, stroke: "#111215", "stroke-width": 2 }, g),
        ang: ang + 0.18,
        spd: maxR * (0.85 + (i % 4) * 0.18),
        grav: 260 + (i % 3) * 90
      });
    }
    return {
      g,
      update(t, impactT, dur = 0.62, overrideX = null, overrideY = null) {
        if (overrideX !== null && overrideY !== null) {
          g.setAttribute("transform", `translate(${overrideX.toFixed(1)}, ${overrideY.toFixed(1)})`);
        }
        const dt = t - impactT;
        if (dt < 0 || dt > dur) { g.setAttribute("opacity", "0"); return; }
        const u = dt / dur;
        const e = eo(u);
        const fade = clamp(1 - Math.pow(u, 1.5));
        g.setAttribute("opacity", fade.toFixed(2));
        ring1.setAttribute("r", lerp(18, maxR * 1.15, e).toFixed(1));
        ring1.setAttribute("stroke-width", lerp(16, 1.5, e).toFixed(1));
        ring2.setAttribute("r", lerp(8, maxR * 0.78, e).toFixed(1));
        ring2.setAttribute("stroke-width", lerp(10, 1.0, e).toFixed(1));
        rayEls.forEach((r) => {
          const r0 = lerp(16, r.len * 0.65, e);
          const r1 = lerp(38, r.len, eo(clamp(u * 1.3)));
          r.el.setAttribute("x1", (Math.cos(r.ang) * r0).toFixed(1));
          r.el.setAttribute("y1", (Math.sin(r.ang) * r0).toFixed(1));
          r.el.setAttribute("x2", (Math.cos(r.ang) * r1).toFixed(1));
          r.el.setAttribute("y2", (Math.sin(r.ang) * r1).toFixed(1));
        });
        sparks.forEach((s) => {
          const sx = Math.cos(s.ang) * s.spd * e;
          const sy = Math.sin(s.ang) * s.spd * e + 0.5 * s.grav * dt * dt;
          s.el.setAttribute("transform", `translate(${sx.toFixed(1)}, ${sy.toFixed(1)}) rotate(${(dt * 540).toFixed(0)}) scale(${lerp(1.1, 0.25, u).toFixed(2)})`);
        });
      }
    };
  }

  /* ---- 3. FLOOR DUST PUFFS (Left/Right Billowing Cartoon Clouds) ---- */
  function createDustPuff(parent, { cx = 960, cy = 820, count = 8, color = "#cbd5e1", spread = 240 } = {}) {
    const g = el("g", { transform: `translate(${cx}, ${cy})`, opacity: 0, style: "pointer-events:none" }, parent);
    const puffs = [];
    for (let i = 0; i < count; i++) {
      const dir = i % 2 === 0 ? -1 : 1;
      const tier = Math.floor(i / 2);
      puffs.push({
        el: el("circle", { cx: 0, cy: 0, r: 18 + (i % 3) * 10, fill: color, stroke: "#64748b", "stroke-width": 2.5 }, g),
        dir,
        dist: spread * (0.45 + tier * 0.24),
        lift: 28 + (i % 3) * 26
      });
    }
    return {
      g,
      update(t, impactT, dur = 0.72) {
        const dt = t - impactT;
        if (dt < 0 || dt > dur) { g.setAttribute("opacity", "0"); return; }
        const u = dt / dur;
        const e = eo(u);
        g.setAttribute("opacity", clamp(1 - u * u).toFixed(2));
        puffs.forEach((p) => {
          const px = p.dir * p.dist * e;
          const py = -p.lift * Math.sin(e * Math.PI * 0.85);
          const sc = lerp(0.4, 1.35, e);
          p.el.setAttribute("transform", `translate(${px.toFixed(1)}, ${py.toFixed(1)}) scale(${sc.toFixed(2)})`);
        });
      }
    };
  }

  /* ---- 4. HIGH-VELOCITY SPEEDLINES ---- */
  function createSpeedLines(parent, { x = 0, y = 0, w = 1920, h = 1080, count = 14, color = "#dc2626", angle = 0 } = {}) {
    const g = el("g", { opacity: 0, style: "pointer-events:none" }, parent);
    const lines = [];
    for (let i = 0; i < count; i++) {
      const ly = y + ((i + 0.5) / count) * h + ((i * 73) % 41 - 20);
      const len = 140 + (i % 4) * 95;
      lines.push({
        el: el("line", { x1: 0, y1: 0, x2: len, y2: 0, stroke: color, "stroke-width": 2.5 + (i % 3) * 2, "stroke-linecap": "round", opacity: 0.28 + (i % 3) * 0.18 }, g),
        y: ly,
        len,
        spd: 1700 + (i % 5) * 420,
        ph: (i * 0.37) % 1
      });
    }
    return {
      g,
      update(t, intensity = 1) {
        if (intensity <= 0.01) { g.setAttribute("opacity", "0"); return; }
        g.setAttribute("opacity", clamp(intensity).toFixed(2));
        lines.forEach((l) => {
          const span = w + l.len * 2;
          const px = x + w + l.len - ((t * l.spd + l.ph * span) % span);
          l.el.setAttribute("transform", `translate(${px.toFixed(1)}, ${l.y.toFixed(1)}) rotate(${angle})`);
        });
      }
    };
  }

  /* ---- 5. RIPPLING ANIMATED WATERLINE + RISING BUBBLES ---- */
  function createRippleWaterline(parent, { y = 420, x0 = 0, x1 = 1920, amp = 10, color = "#facc15", strokeW = 6 } = {}) {
    const path = el("path", { fill: "none", stroke: color, "stroke-width": strokeW, "stroke-linecap": "round" }, parent);
    return {
      path,
      update(t, progress = 1, yOffset = 0) {
        const endX = lerp(x0, x1, clamp(progress));
        if (endX <= x0 + 2) { path.setAttribute("d", ""); return; }
        const steps = 36;
        let d = "";
        for (let i = 0; i <= steps; i++) {
          const u = i / steps;
          const px = lerp(x0, endX, u);
          const py = y + yOffset + Math.sin(u * 14 + t * 5.2) * amp + Math.cos(u * 23 - t * 3.1) * (amp * 0.35);
          d += (i === 0 ? `M ${px.toFixed(1)} ${py.toFixed(1)}` : ` L ${px.toFixed(1)} ${py.toFixed(1)}`);
        }
        path.setAttribute("d", d);
      }
    };
  }

  function createBubbleField(parent, { x = 100, w = 1720, yBottom = 1080, yTop = 240, count = 16, color = "rgba(186,230,253,0.45)" } = {}) {
    const g = el("g", { style: "pointer-events:none" }, parent);
    const items = Array.from({ length: count }, (_, i) => {
      const r = 5 + (i % 5) * 4.5;
      const c = el("circle", { cx: 0, cy: 0, r, fill: "none", stroke: color, "stroke-width": 2.4 }, g);
      return {
        el: c,
        bx: x + ((i * 197 + 60) % w),
        spd: 0.11 + (i % 5) * 0.045,
        ph: (i * 0.29) % 1,
        wob: 14 + (i % 4) * 9
      };
    });
    return {
      g,
      update(t) {
        items.forEach((b) => {
          const u = (t * b.spd + b.ph) % 1;
          const py = lerp(yBottom, yTop, u);
          const px = b.bx + Math.sin(t * 2.8 + b.ph * 18) * b.wob;
          b.el.setAttribute("cx", px.toFixed(1));
          b.el.setAttribute("cy", py.toFixed(1));
          b.el.setAttribute("opacity", (Math.sin(u * Math.PI) * 0.85).toFixed(2));
        });
      }
    };
  }

  /* ---- 6. KINETIC ELASTIC STAMP SLAM ---- */
  function createKineticStamp(parent, { x = 960, y = 540, text = "STAMP!", fill = "#dc2626", ink = "#ffffff", border = "#111215", rot = -7, w = 390, h = 98, fontSize = 44 } = {}) {
    const burst = createImpactBurst(parent, { cx: x, cy: y, color: fill, ringColor: "#facc15", rays: 8, maxR: w * 0.56 });
    const g = el("g", { transform: `translate(${x}, ${y}) scale(0)`, opacity: 0 }, parent);
    el("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: 14, fill, stroke: border, "stroke-width": 7 }, g);
    el("rect", { x: -w / 2 + 9, y: -h / 2 + 9, width: w - 18, height: h - 18, rx: 8, fill: "none", stroke: ink, "stroke-width": 2.5, "stroke-dasharray": "10 6", opacity: 0.65 }, g);
    txt(text, { x: 0, y: fontSize * 0.34, "text-anchor": "middle", "font-size": fontSize, "font-weight": 900, fill: ink, class: "ui", "data-qc": "1" }, g);
    return {
      g,
      update(t, slamT) {
        burst.update(t, slamT + 0.11, 0.55);
        if (t < slamT) { g.setAttribute("opacity", "0"); return; }
        const dt = t - slamT;
        const drop = clamp(dt / 0.13);
        const sc = dt < 0.13 ? lerp(2.55, 0.92, ei(drop)) : lerp(0.92, 1.0, spring(dt, 0.13, 0.35, 6, 15));
        const r = rot + (dt < 0.25 ? Math.sin(dt * 42) * Math.exp(-dt * 12) * 5 : 0);
        g.setAttribute("opacity", clamp(dt * 16).toFixed(2));
        g.setAttribute("transform", `translate(${x}, ${y}) rotate(${r.toFixed(2)}) scale(${sc.toFixed(3)})`);
      }
    };
  }

  /* ---- 7. ELASTIC COMIC SPEECH BUBBLE (FOR SKITS) ---- */
  function createComicBubble(parent, { x = 520, y = 370, w = 520, h = 136, tailSide = "left", fill = "#ffffff", stroke = "#111215" } = {}) {
    const g = el("g", { transform: `translate(${x}, ${y}) scale(0)`, opacity: 0 }, parent);
    // Tail pointing down toward speaker
    const tx = tailSide === "left" ? -w * 0.24 : w * 0.24;
    const tipX = tailSide === "left" ? -w * 0.36 : w * 0.36;
    el("polygon", { points: `${tx - 20},${h / 2 - 4} ${tx + 24},${h / 2 - 4} ${tipX},${h / 2 + 42}`, fill, stroke, "stroke-width": 6, "stroke-linejoin": "round" }, g);
    el("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: 24, fill, stroke, "stroke-width": 6 }, g);
    // Mask inner stroke over tail seam
    el("rect", { x: tx - 24, y: h / 2 - 14, width: 52, height: 14, fill }, g);
    const l1 = txt("", { x: 0, y: -12, "text-anchor": "middle", "font-size": 27, "font-weight": 900, fill: "#111215", class: "ui" }, g);
    const l2 = txt("", { x: 0, y: 28, "text-anchor": "middle", "font-size": 27, "font-weight": 900, fill: "#111215", class: "ui" }, g);
    return {
      g,
      update(t, startT, endT, line1, line2 = "", accentFill = "#ffffff") {
        if (t < startT || t >= endT) { g.setAttribute("opacity", "0"); return; }
        const sc = spring(t, startT, 0.38, 5.8, 14.5);
        const bob = Math.sin((t - startT) * 3.8) * 4;
        g.setAttribute("opacity", clamp((t - startT) * 14).toFixed(2));
        g.setAttribute("transform", `translate(${x}, ${(y + bob).toFixed(1)}) scale(${sc.toFixed(3)})`);
        l1.textContent = line1;
        l2.textContent = line2;
        l1.setAttribute("y", line2 ? "-10" : "9");
        g.querySelector("rect").setAttribute("fill", accentFill);
        g.querySelector("polygon").setAttribute("fill", accentFill);
        g.querySelectorAll("rect")[1].setAttribute("fill", accentFill);
      }
    };
  }

  /* ---- 8. SMOKE / STEAM CHUG PARTICLES ---- */
  function createSmokePuffs(parent, { cx = 0, cy = 0, count = 7, color = "#64748b", dirX = 0, dirY = -140, maxR = 36, speed = 0.85 } = {}) {
    const g = el("g", { style: "pointer-events:none" }, parent);
    const puffs = Array.from({ length: count }, (_, i) => ({
      el: el("circle", { cx: 0, cy: 0, r: 14, fill: color, opacity: 0 }, g),
      ph: i / count,
      wob: ((i % 3) - 1) * 24
    }));
    return {
      g,
      update(t, active = 1) {
        if (active <= 0.02) { g.setAttribute("opacity", "0"); return; }
        g.setAttribute("opacity", clamp(active).toFixed(2));
        puffs.forEach((p) => {
          const u = (t * speed + p.ph) % 1;
          const px = cx + dirX * u + Math.sin(u * 7 + p.ph * 12) * p.wob;
          const py = cy + dirY * u;
          p.el.setAttribute("cx", px.toFixed(1));
          p.el.setAttribute("cy", py.toFixed(1));
          p.el.setAttribute("r", lerp(10, maxR, eo(u)).toFixed(1));
          p.el.setAttribute("opacity", (Math.sin(u * Math.PI) * 0.65).toFixed(2));
        });
      }
    };
  }

  /* ---- 9. DIZZY ORBITING STARS (FOR CRUSHED LOGOS / CRASHES) ---- */
  function createDizzyStars(parent, { cx = 0, cy = 0, rx = 140, ry = 26, count = 4 } = {}) {
    const g = el("g", { transform: `translate(${cx}, ${cy})`, opacity: 0 }, parent);
    const stars = Array.from({ length: count }, (_, i) => {
      const s = txt("★", { x: 0, y: 0, "text-anchor": "middle", "font-size": 34, "font-weight": 900, fill: "#facc15", stroke: "#111215", "stroke-width": 2 }, g);
      return { el: s, ph: (i / count) * Math.PI * 2 };
    });
    return {
      g,
      update(t, active = 1) {
        g.setAttribute("opacity", clamp(active).toFixed(2));
        if (active <= 0.02) return;
        stars.forEach((s) => {
          const a = t * 5.2 + s.ph;
          const sx = Math.cos(a) * rx;
          const sy = Math.sin(a) * ry;
          const sc = 0.72 + 0.35 * (0.5 + 0.5 * Math.sin(a));
          s.el.setAttribute("transform", `translate(${sx.toFixed(1)}, ${sy.toFixed(1)}) scale(${sc.toFixed(2)})`);
        });
      }
    };
  }

  /* ---- 10. PULSING SONAR / RADAR RINGS ---- */
  function createSonarRings(parent, { cx = 960, cy = 540, count = 3, maxR = 460, color = "#76B900", strokeW = 5 } = {}) {
    const g = el("g", { transform: `translate(${cx}, ${cy})`, style: "pointer-events:none" }, parent);
    const rings = Array.from({ length: count }, (_, i) => ({
      el: el("circle", { cx: 0, cy: 0, r: 20, fill: "none", stroke: color, "stroke-width": strokeW, opacity: 0 }, g),
      ph: i / count
    }));
    return {
      g,
      update(t, speed = 0.55, alpha = 0.65) {
        rings.forEach((r) => {
          const u = (t * speed + r.ph) % 1;
          r.el.setAttribute("r", lerp(40, maxR, eo(u)).toFixed(1));
          r.el.setAttribute("opacity", ((1 - u) * alpha).toFixed(2));
          r.el.setAttribute("stroke-width", lerp(strokeW, 1.2, u).toFixed(1));
        });
      }
    };
  }

  /* ---- 11. ANIMATED HIGHLIGHTER PEN SWEEP ---- */
  function createHighlighterTip(parent, { color = "#facc15" } = {}) {
    const g = el("g", { opacity: 0, style: "pointer-events:none" }, parent);
    // Bold angled felt marker pen
    el("polygon", { points: "0,0 16,-24 44,-14 24,10", fill: color, stroke: "#111215", "stroke-width": 4, "stroke-linejoin": "round" }, g);
    el("polygon", { points: "16,-24 92,-130 124,-108 44,-14", fill: "#1e293b", stroke: "#111215", "stroke-width": 5, "stroke-linejoin": "round" }, g);
    el("rect", { x: 46, y: -96, width: 42, height: 14, rx: 3, fill: color, transform: "rotate(-54, 67, -89)" }, g);
    return {
      g,
      update(x0, x1, y, u) {
        if (u <= 0.01 || u >= 0.99) { g.setAttribute("opacity", "0"); return; }
        const px = lerp(x0, x1, u);
        const bob = Math.sin(u * 26) * 4;
        g.setAttribute("opacity", (u < 0.1 ? u / 0.1 : (u > 0.88 ? (1 - u) / 0.12 : 1)).toFixed(2));
        g.setAttribute("transform", `translate(${px.toFixed(1)}, ${(y + bob).toFixed(1)}) rotate(${(Math.sin(u * 18) * 3).toFixed(1)})`);
      }
    };
  }

  window.KIN = {
    spring, overshoot, bounceOut, gravitySlam, pendulum, setCamera,
    createImpactBurst, createDustPuff, createSpeedLines,
    createRippleWaterline, createBubbleField, createKineticStamp,
    createComicBubble, createSmokePuffs, createDizzyStars,
    createSonarRings, createHighlighterTip
  };
})();
