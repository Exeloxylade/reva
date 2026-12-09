(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const seg = (t, a, b) => (b <= a ? (t >= b ? 1 : 0) : clamp((t - a) / (b - a)));
  const eo = (t) => 1 - Math.pow(1 - clamp(t), 3);
  const eio = (t) => { const u = clamp(t); return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; };
  const step8 = (t) => Math.floor(t * 8) / 8;

  function springPop(t, t0, dur = 0.36) {
    if (t < t0) return 0;
    const u = clamp((t - t0) / dur);
    if (u >= 1) return 1;
    return 1 - Math.exp(-6.5 * u) * Math.cos(10.8 * u);
  }

  function shakeXY(t, t0, ampX = 12, ampY = 8) {
    if (t < t0) return [0, 0];
    const dt = t - t0;
    if (dt > 0.55) return [0, 0];
    const dec = Math.exp(-dt * 12.0);
    return [Math.sin(dt * 88) * ampX * dec, Math.cos(dt * 74) * ampY * dec];
  }

  function el(tag, attrs = {}, parent = null) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
    if (parent) parent.appendChild(node);
    return node;
  }

  function txt(textStr, attrs = {}, parent = null) {
    const node = el("text", attrs, parent);
    node.textContent = textStr;
    return node;
  }

  /* =========================================================================
     1. ORIGINAL CRISP EDITORIAL WHITE CANVAS (#FFFFFF — ZERO Topo Lines!)
        Pure Clean White (#FFFFFF) + Ultra-Faint Neutral Architectural Dot Grid
        + Crisp Print Margin Framing Hairlines + Corner Registration Marks (+)
     ========================================================================= */
  let _bgPatternSeq = 0;
  function createEditorialBackdrop(svg, sectionTitle = "", rightTag = "MACRO EVIDENCE · DEC 2026") {
    _bgPatternSeq += 1;
    const pid = `ledger-dots-${_bgPatternSeq}`;
    const defs = svg.querySelector("defs") || el("defs", {}, svg);
    const pat = el("pattern", { id: pid, width: 48, height: 48, patternUnits: "userSpaceOnUse" }, defs);
    el("circle", { cx: 24, cy: 24, r: 1.15, fill: "#d1d5db", opacity: 0.45 }, pat);

    const bg = el("g", {}, svg);
    el("rect", { x: 0, y: 0, width: 1920, height: 1080, fill: "#ffffff" }, bg);
    el("rect", { x: 72, y: 84, width: 1776, height: 934, fill: `url(#${pid})` }, bg);

    // Crisp neutral editorial framing hairlines & bottom folio rule
    el("line", { x1: 72, y1: 82, x2: 72, y2: 1020, stroke: "#e5e7eb", "stroke-width": 1.2 }, bg);
    el("line", { x1: 1848, y1: 82, x2: 1848, y2: 1020, stroke: "#e5e7eb", "stroke-width": 1.2 }, bg);
    el("line", { x1: 72, y1: 1020, x2: 1848, y2: 1020, stroke: "#e5e7eb", "stroke-width": 1.2 }, bg);

    // Subtle architectural registration crosshairs (+) at outer margins
    for (const [rx, ry] of [[44, 102], [1876, 102], [44, 1002], [1876, 1002]]) {
      el("path", { d: `M ${rx - 7} ${ry} L ${rx + 7} ${ry} M ${rx} ${ry - 7} L ${rx} ${ry + 7}`, stroke: "#cbd5e1", "stroke-width": 1.4 }, bg);
    }

    // Running editorial masthead breadcrumb
    if (sectionTitle) {
      el("rect", { x: 72, y: 38, width: 10, height: 24, rx: 1, fill: "#b91c1c" }, bg);
      txt(sectionTitle.toUpperCase(), { x: 96, y: 58, "font-size": 20, "font-weight": 800, fill: "#111215", "letter-spacing": 1.6, class: "ui" }, bg);
    }
    if (rightTag) {
      txt(rightTag, { x: 1848, y: 57, "text-anchor": "end", "font-size": 16, "font-weight": 700, fill: "#64748b", "letter-spacing": 1.4, class: "mono" }, bg);
    }
    el("line", { x1: 72, y1: 78, x2: 1848, y2: 78, stroke: "#111215", "stroke-width": 2 }, bg);
    return bg;
  }
  const createTopoBackdrop = createEditorialBackdrop;

  /* =========================================================================
     1B. DETERMINISTIC REAL VIDEO B-ROLL CANVAS PLAYER & ASSET PRELOADER
         Preloads 12fps/24fps frame sequences BEFORE window.READY = true so
         every parallel render worker seeks frame-accurately in < 0.6ms!
     ========================================================================= */
  const _PRELOADS = [];
  function preloadImage(src) {
    const img = new Image();
    img.decoding = "async";
    img.src = src;
    const p = img.decode().catch(() => {});
    _PRELOADS.push(p);
    return img;
  }

  function createBrollPlayer(canvasEl, { dir, count, fps = 12, pad = 3, prefix = "f_", ext = "jpg", grade = "obsidian" } = {}) {
    const ctx = canvasEl.getContext("2d");
    const frames = [];
    for (let i = 1; i <= count; i++) {
      const num = String(i).padStart(pad, "0");
      frames.push(preloadImage(`${dir}/${prefix}${num}.${ext}`));
    }
    let lastDrawn = -1;
    let lastSig = "";

    return {
      frames,
      draw(localTime, { zoom = 1.0, panX = 0, panY = 0, overlay = "rgba(15,16,19,0.72)", desat = 0.78, contrast = 1.15, bright = 0.85, vignette = true } = {}) {
        if (!frames.length) return;
        const idx = ((Math.floor(Math.max(0, localTime) * fps) % count) + count) % count;
        const sig = `${idx}|${zoom.toFixed(3)}|${panX.toFixed(1)}|${panY.toFixed(1)}|${overlay}`;
        if (sig === lastSig) return;
        lastSig = sig;
        lastDrawn = idx;

        const img = frames[idx];
        const W = canvasEl.width, H = canvasEl.height;
        ctx.save();
        ctx.clearRect(0, 0, W, H);
        if (img && img.complete && img.naturalWidth > 0) {
          ctx.filter = `grayscale(${(desat * 100).toFixed(0)}%) contrast(${(contrast * 100).toFixed(0)}%) brightness(${(bright * 100).toFixed(0)}%)`;
          const iw = img.naturalWidth, ih = img.naturalHeight;
          const cover = Math.max(W / iw, H / ih) * zoom;
          const dw = iw * cover, dh = ih * cover;
          const dx = (W - dw) * 0.5 + panX;
          const dy = (H - dh) * 0.5 + panY;
          ctx.drawImage(img, dx, dy, dw, dh);
        }
        ctx.filter = "none";
        if (overlay) {
          ctx.fillStyle = overlay;
          ctx.fillRect(0, 0, W, H);
        }
        if (vignette) {
          const vg = ctx.createRadialGradient(W * 0.5, H * 0.48, W * 0.20, W * 0.5, H * 0.5, W * 0.65);
          vg.addColorStop(0, "rgba(0,0,0,0)");
          vg.addColorStop(1, "rgba(0,0,0,0.52)");
          ctx.fillStyle = vg;
          ctx.fillRect(0, 0, W, H);
        }
        ctx.restore();
      }
    };
  }

  /* =========================================================================
     2. HOW MONEY WORKS DESK DRESSING (Coffee Mug + Wooden Pencil on Cutting Mat)
     ========================================================================= */
  function addDeskProps(svg) {
    const g = el("g", { style: "pointer-events:none" }, svg);
    // Wooden pencil resting on left side of cutting mat
    const pen = el("g", { transform: "translate(125, 620) rotate(-14)" }, g);
    el("rect", { x: -12, y: -230, width: 24, height: 390, rx: 4, fill: "#d99b38", stroke: "#1c1917", "stroke-width": 4, filter: "drop-shadow(6px 10px 10px rgba(0,0,0,0.4))" }, pen);
    el("rect", { x: -12, y: -265, width: 24, height: 36, rx: 3, fill: "#e88f8a", stroke: "#1c1917", "stroke-width": 4 }, pen);
    el("rect", { x: -13, y: -234, width: 26, height: 18, fill: "#cbd5e1", stroke: "#1c1917", "stroke-width": 3 }, pen);
    el("polygon", { points: "-12,160 12,160 0,210", fill: "#f3d5a5", stroke: "#1c1917", "stroke-width": 4, "stroke-linejoin": "round" }, pen);
    el("polygon", { points: "-4,193 4,193 0,210", fill: "#1c1917" }, pen);

    // Overhead coffee mug at bottom-right corner
    const mug = el("g", { transform: "translate(1795, 965)" }, g);
    el("circle", { cx: 12, cy: 16, r: 106, fill: "rgba(0,0,0,0.34)" }, mug);
    el("rect", { x: -148, y: -20, width: 52, height: 40, rx: 14, fill: "#f1efe9", stroke: "#1c1917", "stroke-width": 5 }, mug);
    el("circle", { cx: 0, cy: 0, r: 102, fill: "#f5f3ed", stroke: "#1c1917", "stroke-width": 6 }, mug);
    el("circle", { cx: 0, cy: 0, r: 80, fill: "#2c1910" }, mug);
    el("ellipse", { cx: -18, cy: -22, rx: 32, ry: 12, fill: "rgba(255,235,205,0.16)", transform: "rotate(-28)" }, mug);
    return g;
  }

  /* =========================================================================
     3. TSCS LUXURY CRIMSON AREA FRED CHART (Zero Reflow, Crisp Typography)
     ========================================================================= */
  function createCrimsonFredChart(svgParent, opts) {
    const {
      x = 160, y = 215, w = 1180, h = 610,
      title = "", subtitle = "", source = "",
      data = [], color = "#b91c1c", fillTop = "rgba(185,28,28,0.22)",
      yMin, yMax, yTicks = [], yFmt = (v) => `${v}%`,
      xLabels = [], refLines = [], idPrefix = "cchart"
    } = opts;

    const defs = svgParent.querySelector("defs") || el("defs", {}, svgParent);
    const grad = el("linearGradient", { id: `${idPrefix}-grad`, x1: "0", y1: "0", x2: "0", y2: "1" }, defs);
    el("stop", { offset: "0%", "stop-color": fillTop }, grad);
    el("stop", { offset: "100%", "stop-color": "rgba(185,28,28,0.01)" }, grad);

    const clip = el("clipPath", { id: `${idPrefix}-clip` }, defs);
    const clipRect = el("rect", { x: x - 12, y: y - 40, width: 0, height: h + 60 }, clip);

    const root = el("g", {}, svgParent);
    const cam = el("g", {}, root);

    if (title) txt(title, { x, y: y - 78, "font-size": 44, "font-weight": 800, fill: "#111215", class: "ui", "data-qc": "1" }, cam);
    if (subtitle) txt(subtitle, { x, y: y - 36, "font-size": 22, fill: "#6b655c", class: "ui" }, cam);

    const mapY = (v) => y + h - ((v - yMin) / Math.max(1e-6, yMax - yMin)) * h;
    for (const tv of yTicks) {
      const gy = mapY(tv);
      el("line", { x1: x, y1: gy, x2: x + w, y2: gy, stroke: "#dcd6cb", "stroke-width": 1.6 }, cam);
      txt(yFmt(tv), { x: x - 18, y: gy + 7, "text-anchor": "end", "font-size": 20, "font-weight": 600, fill: "#78716c", class: "ui" }, cam);
    }
    el("line", { x1: x, y1: y + h, x2: x + w, y2: y + h, stroke: "#8c857b", "stroke-width": 2.4 }, cam);

    for (const xl of xLabels) {
      txt(xl.text, { x: x + xl.idxFrac * w, y: y + h + 36, "text-anchor": "middle", "font-size": 20, "font-weight": 600, fill: "#78716c", class: "ui" }, cam);
    }

    const pts = data.map((pt, i) => [x + (i / Math.max(1, data.length - 1)) * w, mapY(pt[1])]);
    const lineD = pts.map((p, i) => `${i === 0 ? "M" : "L"} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" ");
    const areaD = `${lineD} L ${pts[pts.length - 1][0].toFixed(1)} ${(y + h).toFixed(1)} L ${pts[0][0].toFixed(1)} ${(y + h).toFixed(1)} Z`;

    const areaPath = el("path", { d: areaD, fill: `url(#${idPrefix}-grad)`, "clip-path": `url(#${idPrefix}-clip)` }, cam);
    const linePath = el("path", { d: lineD, fill: "none", stroke: color, "stroke-width": 6.5, "stroke-linecap": "round", "stroke-linejoin": "round", "clip-path": `url(#${idPrefix}-clip)` }, cam);

    const refNodes = refLines.map((rl) => {
      const ry = mapY(rl.val);
      const lx = rl.labelLeft ? (x + 14) : (x + w - 12);
      const anchor = rl.labelLeft ? "start" : "end";
      const line = el("line", { x1: x, y1: ry, x2: x, y2: ry, stroke: rl.color || "#b91c1c", "stroke-width": 3.5, "stroke-dasharray": rl.dash || "12 9", opacity: 0 }, cam);
      const lblG = el("g", { transform: `translate(${lx}, ${ry + (rl.labelBelow ? 30 : -14)}) scale(0)` }, cam);
      txt(rl.label, { x: 0, y: 0, "text-anchor": anchor, "font-size": 24, "font-weight": 800, fill: rl.color || "#b91c1c", class: "ui" }, lblG);
      return { line, lblG, ry, lx, dy: rl.labelBelow ? 30 : -14, x1: x, x2: x + w };
    });

    const dot = el("circle", { cx: pts[0][0], cy: pts[0][1], r: 9.5, fill: color, stroke: "#ffffff", "stroke-width": 3.5, opacity: 0 }, cam);
    if (source) txt(source, { x, y: y + h + 76, "font-size": 17, fill: "#8c857b", class: "ui" }, cam);

    return {
      root, cam, pts, endPt: pts[pts.length - 1], mapY,
      update(p, t, { zoom = 1.0, refProgs = [] } = {}) {
        const u = clamp(p);
        const cx = x + w * 0.5, cy = y + h * 0.5;
        cam.setAttribute("transform", `translate(${cx.toFixed(1)},${cy.toFixed(1)}) scale(${zoom.toFixed(4)}) translate(${(-cx).toFixed(1)},${(-cy).toFixed(1)})`);
        clipRect.setAttribute("width", (u * (w + 24)).toFixed(1));
        const fIdx = u * (pts.length - 1);
        const i0 = Math.min(pts.length - 2, Math.floor(fIdx));
        const fr = fIdx - i0;
        const dx = lerp(pts[i0][0], pts[i0 + 1][0], fr);
        const dy = lerp(pts[i0][1], pts[i0 + 1][1], fr);
        dot.setAttribute("opacity", u > 0.01 ? "1" : "0");
        dot.setAttribute("cx", dx.toFixed(1));
        dot.setAttribute("cy", dy.toFixed(1));
        dot.setAttribute("r", (9.5 + Math.sin(t * 11) * 1.8).toFixed(1));
        refNodes.forEach((rn, idx) => {
          const rp = clamp(refProgs[idx] ?? 0);
          rn.line.setAttribute("opacity", rp > 0.01 ? "1" : "0");
          rn.line.setAttribute("x2", lerp(rn.x1, rn.x2, rp).toFixed(1));
          const sp = rp > 0.05 ? clamp((rp - 0.05) * 2.5, 0, 1) : 0;
          rn.lblG.setAttribute("transform", `translate(${rn.lx}, ${rn.ry + rn.dy}) scale(${sp.toFixed(3)})`);
        });
      }
    };
  }

  /* =========================================================================
     4. TSCS FALLING DOMINO PHYSICS CASCADE
     ========================================================================= */
  function createFallingDominoes(svg, items, { startX = 290, gap = 265, baseY = 690 } = {}) {
    const root = el("g", {}, svg);
    el("line", { x1: 150, y1: baseY + 10, x2: 1770, y2: baseY + 10, stroke: "#c7c0b4", "stroke-width": 4, "stroke-linecap": "round" }, root);
    const nodes = items.map((it, idx) => {
      const gx = startX + idx * gap;
      const pivot = el("g", { transform: `translate(${gx}, ${baseY})` }, root);
      const isLead = idx === 0;
      const body = el("g", {}, pivot);
      // Standing domino tile (width 94, height 230, anchored bottom-right at (47,0) for realistic forward tip!)
      el("rect", {
        x: -94, y: -230, width: 94, height: 230, rx: 10,
        fill: isLead ? "#b91c1c" : "#18191d", stroke: "#0d0d0d", "stroke-width": 4.5,
        filter: "drop-shadow(6px 10px 14px rgba(0,0,0,0.18))"
      }, body);
      el("line", { x1: -80, y1: -115, x2: -14, y2: -115, stroke: isLead ? "rgba(255,255,255,0.45)" : "rgba(255,255,255,0.28)", "stroke-width": 3 }, body);
      // Clean domino pips
      const pips = isLead ? [[-47, -172], [-47, -58]] : [[-66, -182], [-28, -148], [-66, -78], [-28, -42]];
      for (const [px, py] of pips) el("circle", { cx: px, cy: py, r: 7.5, fill: "#ffffff" }, body);

      // Ground label directly beneath domino
      const lbl = txt(it.label, { x: gx - 47, y: baseY + 56, "text-anchor": "middle", "font-size": 23, "font-weight": 800, fill: isLead ? "#b91c1c" : "#18191d", class: "ui", "data-qc": "1" }, root);
      const sub = it.sub ? txt(it.sub, { x: gx - 47, y: baseY + 86, "text-anchor": "middle", "font-size": 20, "font-weight": 700, fill: "#b91c1c", class: "ui", opacity: 0 }, root) : null;
      return { pivot, body, lbl, sub, tHit: it.tHit, isLast: idx === items.length - 1 };
    });

    return {
      root,
      update(t) {
        nodes.forEach((n, idx) => {
          const u = seg(t, n.tHit, n.tHit + 0.42);
          // Ease-in gravity acceleration then crisp settle onto next domino (or flat on ground for last!)
          const fall = u < 1 ? Math.pow(u, 1.85) : 1;
          const bounce = u >= 1 && t < n.tHit + 0.65 ? Math.sin((t - (n.tHit + 0.42)) * 28) * Math.exp(-(t - (n.tHit + 0.42)) * 12) * 3.5 : 0;
          const targetDeg = n.isLast ? 84 : 61;
          const ang = fall * targetDeg + bounce;
          n.body.setAttribute("transform", `rotate(${ang.toFixed(2)})`);
          if (n.sub) n.sub.setAttribute("opacity", eo(seg(t, n.tHit + 0.12, n.tHit + 0.35)).toFixed(2));
        });
      }
    };
  }

  /* =========================================================================
     5. TSCS MECHANICAL SPLIT-FLAP ODOMETER COUNTER
     ========================================================================= */
  function createSplitFlapOdometer(svg, { cx = 960, cy = 420, chars = 7, prefix = "$", suffix = "TRILLION / YR" } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    const tileW = 104, gap = 12;
    const totalW = chars * tileW + (chars - 1) * gap;
    const startX = -totalW / 2;

    // Outer brushed steel housing
    el("rect", {
      x: startX - 30, y: -96, width: totalW + 60, height: 192, rx: 18,
      fill: "#1b1d22", stroke: "#0b0c0e", "stroke-width": 6,
      filter: "drop-shadow(0 18px 28px rgba(0,0,0,0.22))"
    }, root);

    const slots = [];
    for (let i = 0; i < chars; i++) {
      const tx = startX + i * (tileW + gap);
      el("rect", { x: tx, y: -72, width: tileW, height: 144, rx: 8, fill: "#282b33", stroke: "#0e0f12", "stroke-width": 3 }, root);
      const tNode = txt("0", { x: tx + tileW / 2, y: 32, "text-anchor": "middle", "font-size": 92, fill: "#f8fafc", class: "mono" }, root);
      // Split-flap horizontal seam
      el("line", { x1: tx + 3, y1: 0, x2: tx + tileW - 3, y2: 0, stroke: "#0e0f12", "stroke-width": 3.5 }, root);
      slots.push(tNode);
    }

    const pillW = Math.max(460, Math.min(totalW + 120, Math.round(String(suffix || "").length * 20 + 64)));
    el("rect", { x: -pillW / 2, y: 112, width: pillW, height: 52, rx: 8, fill: "#18191d" }, root);
    const subTxt = txt(suffix, { x: 0, y: 146, "text-anchor": "middle", "font-size": 25, "font-weight": 800, fill: "#ffffff", "letter-spacing": 2.2, class: "ui", "data-qc": "1" }, root);

    return {
      root, subTxt,
      setText(str) {
        const s = String(str).padStart(chars, " ");
        for (let i = 0; i < chars; i++) {
          slots[i].textContent = s[i] || " ";
          const isAccent = s[i] === "$" || s[i] === "T";
          slots[i].setAttribute("fill", isAccent ? "#f5e042" : "#f8fafc");
        }
      }
    };
  }

  /* =========================================================================
     6. TSCS 3D ISOMETRIC 10x10 PERCENTAGE CUBE TRAY (100 Cubes = 100% Wealth)
     ========================================================================= */
  function createIsoCubeGrid100(svg, { cx = 960, cy = 540, greenCount = 33, redCount = 2 } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    // Isometric projection helpers
    const dx = 34, dy = 18, hBase = 16, hPop = 42;
    const cubes = [];

    for (let r = 0; r < 10; r++) {
      for (let c = 0; c < 10; c++) {
        const idx = r * 10 + c;
        const ix = (c - r) * dx;
        const iy = (c + r) * dy - 165;
        let role = "neutral";
        if (idx < greenCount) role = "top1";
        else if (idx >= 100 - redCount) role = "bot50";

        const g = el("g", { transform: `translate(${ix.toFixed(1)}, ${iy.toFixed(1)})` }, root);
        const topF = el("polygon", { stroke: "#18191d", "stroke-width": 1.6, "stroke-linejoin": "round" }, g);
        const leftF = el("polygon", { stroke: "#18191d", "stroke-width": 1.6, "stroke-linejoin": "round" }, g);
        const rightF = el("polygon", { stroke: "#18191d", "stroke-width": 1.6, "stroke-linejoin": "round" }, g);
        cubes.push({ g, topF, leftF, rightF, role, idx });
      }
    }

    function paintCube(cb, h, active) {
      const w = 31, d = 16;
      cb.topF.setAttribute("points", `0,${(-h - d).toFixed(1)} ${w},${(-h).toFixed(1)} 0,${(-h + d).toFixed(1)} ${-w},${(-h).toFixed(1)}`);
      cb.leftF.setAttribute("points", `${-w},${(-h).toFixed(1)} 0,${(-h + d).toFixed(1)} 0,${d} ${-w},0`);
      cb.rightF.setAttribute("points", `${w},${(-h).toFixed(1)} 0,${(-h + d).toFixed(1)} 0,${d} ${w},0`);
      if (active && cb.role === "top1") {
        cb.topF.setAttribute("fill", "#22c55e"); cb.leftF.setAttribute("fill", "#15803d"); cb.rightF.setAttribute("fill", "#166534");
      } else if (active && cb.role === "bot50") {
        cb.topF.setAttribute("fill", "#ef4444"); cb.leftF.setAttribute("fill", "#b91c1c"); cb.rightF.setAttribute("fill", "#991b1b");
      } else {
        cb.topF.setAttribute("fill", "#eae6de"); cb.leftF.setAttribute("fill", "#d6d0c4"); cb.rightF.setAttribute("fill", "#c2bbb0");
      }
    }

    cubes.forEach((cb) => paintCube(cb, hBase, false));
    return {
      root,
      update(pTop, pBot, t) {
        cubes.forEach((cb) => {
          if (cb.role === "top1") {
            const delay = (cb.idx / greenCount) * 0.72;
            const u = eo(clamp((pTop - delay) / 0.28));
            paintCube(cb, lerp(hBase, hPop + Math.sin(t * 3 + cb.idx * 0.3) * 2.5, u), u > 0.15);
          } else if (cb.role === "bot50") {
            const u = eo(pBot);
            paintCube(cb, lerp(hBase, hPop + 6, u), u > 0.15);
          }
        });
      }
    };
  }

  /* =========================================================================
     7. COLDFUSION LIQUID-FILL PERCENTAGE TYPOGRAPHY (Dark Obsidian Stage)
     ========================================================================= */
  function createLiquidFillStat(svg, { cx = 960, cy = 510, label = "5.1%", sub = "", fontSize = 260, fillCol = "#dc2626", idPrefix = "liq" } = {}) {
    const defs = svg.querySelector("defs") || el("defs", {}, svg);
    const clip = el("clipPath", { id: `${idPrefix}-clip` }, defs);
    const wavePath = el("path", { d: "M -500 300 L 500 300 L 500 300 L -500 300 Z" }, clip);

    const g = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    // Crisp hollow outline layer
    txt(label, {
      x: 0, y: 0, "text-anchor": "middle", "font-size": fontSize, "font-weight": 900,
      fill: "rgba(255,255,255,0.06)", stroke: "rgba(255,255,255,0.45)", "stroke-width": 4, class: "ui", "data-qc": "1"
    }, g);
    // Clipped molten crimson liquid fill layer
    txt(label, {
      x: 0, y: 0, "text-anchor": "middle", "font-size": fontSize, "font-weight": 900,
      fill: fillCol, "clip-path": `url(#${idPrefix}-clip)`, class: "ui"
    }, g);
    if (sub) {
      txt(sub, { x: 0, y: Math.round(fontSize * 0.34), "text-anchor": "middle", "font-size": 28, "font-weight": 700, fill: "#cbd5e1", "letter-spacing": 2.4, class: "ui", "data-qc": "1" }, g);
    }

    const topY = -fontSize * 0.78;
    const botY = fontSize * 0.10;
    return {
      g,
      update(fillFrac, t) {
        const u = clamp(fillFrac);
        const levelY = lerp(botY + 10, topY - 12, u);
        const amp = u > 0.02 && u < 0.98 ? 11 : 4;
        let d = `M -560 ${(botY + 40).toFixed(1)} L -560 ${levelY.toFixed(1)}`;
        for (let wx = -560; wx <= 560; wx += 40) {
          const wy = levelY + Math.sin(wx * 0.015 + t * 7.5) * amp;
          d += ` L ${wx} ${wy.toFixed(1)}`;
        }
        d += ` L 560 ${(botY + 40).toFixed(1)} Z`;
        wavePath.setAttribute("d", d);
      }
    };
  }

  /* =========================================================================
     8. TSCS DIAGONAL CRIMSON + OBSIDIAN SLASH WIPE OVERLAY
     ========================================================================= */
  function createCrimsonSlashWipe(svg) {
    const g = el("g", { opacity: 0, style: "pointer-events:none" }, svg);
    const dark = el("polygon", { points: "-500,0 100,0 -200,1080 -800,1080", fill: "#0f1013" }, g);
    const red = el("polygon", { points: "100,0 280,0 -20,1080 -200,1080", fill: "#b91c1c" }, g);
    return {
      g,
      update(t, marks) {
        let active = false;
        for (const t0 of marks) {
          const dur = 0.42;
          if (t >= t0 - 0.02 && t <= t0 + dur) {
            const u = eio(seg(t, t0, t0 + dur));
            const xShift = lerp(-650, 2650, u);
            g.setAttribute("opacity", "1");
            g.setAttribute("transform", `translate(${xShift.toFixed(1)}, 0)`);
            active = true;
            break;
          }
        }
        if (!active) g.setAttribute("opacity", "0");
      }
    };
  }

  /* =========================================================================
     9. ORIGINAL LIVING CAST (Dave, Richard, Host, Fed Building)
     ========================================================================= */
  function createCastCharacter(parent, { role = "dave", scale = 1.0, pointer = "none" } = {}) {
    const root = el("g", {}, parent);
    const body = el("g", { transform: `scale(${scale})` }, root);

    // Torso / outfit by role (distinct visual coding, 100% original!)
    if (role === "richard") {
      // Top-1% sleek navy suit + crimson tie + golden monocle
      el("path", { d: "M -46 142 L 46 142 L 58 345 L -58 345 Z", fill: "#1e293b", stroke: "#0d0d0d", "stroke-width": 8, "stroke-linejoin": "round" }, body);
      el("polygon", { points: "-16,142 16,142 0,210", fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 4 }, body);
      el("polygon", { points: "-7,162 7,162 11,265 0,285 -11,265", fill: "#b91c1c", stroke: "#0d0d0d", "stroke-width": 3.5 }, body);
      el("path", { d: "M -28 345 L -48 475 M 28 345 L 48 475", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, body);
      el("path", { d: "M -48 182 L -96 275 M 48 182 L 96 275", fill: "none", stroke: "#0d0d0d", "stroke-width": 9, "stroke-linecap": "round" }, body);
    } else if (role === "dave") {
      // Everyday worker hoodie (slate blue) + stick limbs
      el("path", { d: "M -42 142 Q 0 132 42 142 L 50 328 L -50 328 Z", fill: "#475569", stroke: "#0d0d0d", "stroke-width": 8, "stroke-linejoin": "round" }, body);
      el("line", { x1: -12, y1: 150, x2: -12, y2: 205, stroke: "#cbd5e1", "stroke-width": 4, "stroke-linecap": "round" }, body);
      el("line", { x1: 12, y1: 150, x2: 12, y2: 205, stroke: "#cbd5e1", "stroke-width": 4, "stroke-linecap": "round" }, body);
      el("path", { d: "M -24 328 L -46 462 M 24 328 L 46 462", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, body);
      el("path", { d: "M -44 180 L -96 268 M 44 180 L 96 268", fill: "none", stroke: "#0d0d0d", "stroke-width": 9, "stroke-linecap": "round" }, body);
    } else {
      // Original Host (classic stick torso + optional wooden pointer)
      el("path", { d: "M 2 142 Q -3 280 4 410", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, body);
      el("path", { d: "M 4 410 L -88 525 M 4 410 L 92 525", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, body);
      if (pointer === "left") {
        el("path", { d: "M 1 215 L 72 276 L 26 330 M 1 215 L -102 240", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, body);
        el("line", { x1: -58, y1: 272, x2: -320, y2: 40, stroke: "#5a3c2b", "stroke-width": 13, "stroke-linecap": "round" }, body);
      } else {
        el("path", { d: "M 1 215 L -74 295 M 1 215 L 74 295", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, body);
      }
    }

    const headPivot = el("g", { transform: "translate(0, 132)" }, body);
    const head = el("g", { transform: "translate(0, -132)" }, headPivot);

    el("path", {
      d: "M -132 -10 C -138 -96, -78 -142, 6 -140 C 92 -138, 142 -84, 138 6 C 134 90, 78 138, -4 134 C -88 130, -128 74, -132 -10 Z",
      fill: "#fad6b6", stroke: "#0d0d0d", "stroke-width": 9.5, "stroke-linejoin": "round"
    }, head);

    if (role === "richard") {
      // Slick combed-back silver-brown hair + golden monocle!
      el("path", { d: "M -110 -86 C -90 -158, 72 -164, 114 -88 C 68 -108, -45 -102, -110 -86 Z", fill: "#52525b", stroke: "#0d0d0d", "stroke-width": 6, "stroke-linejoin": "round" }, head);
      el("circle", { cx: 44, cy: -32, r: 30, fill: "rgba(255,255,255,0.22)", stroke: "#d97706", "stroke-width": 5.5 }, head);
      el("path", { d: "M 74 -26 Q 94 28 76 92", fill: "none", stroke: "#d97706", "stroke-width": 3.5 }, head);
    } else if (role === "dave") {
      // Tousled casual brown hair tuft
      el("path", { d: "M -102 -96 Q -72 -156 -22 -128 Q 14 -172 52 -126 Q 94 -152 108 -98 Q 62 -104 20 -114 Q -42 -100 -102 -96 Z", fill: "#5c3d2e", stroke: "#0d0d0d", "stroke-width": 5.5, "stroke-linejoin": "round" }, head);
    } else {
      el("path", { d: "M -104 -102 Q -78 -162 -36 -134 Q -4 -180 34 -138 Q 76 -168 106 -112 Q 68 -110 38 -118 Q 2 -108 -34 -120 Q -72 -104 -104 -102 Z", fill: "#111111", stroke: "#0d0d0d", "stroke-width": 5, "stroke-linejoin": "round" }, head);
    }

    const eyesNorm = el("g", {}, head);
    const dL = el("circle", { cx: -42, cy: -28, r: 9.5, fill: "#0d0d0d" }, eyesNorm);
    const dR = el("circle", { cx: 42, cy: -32, r: 9.5, fill: "#0d0d0d" }, eyesNorm);
    const eyesBlink = el("path", { d: "M -58 -28 L -26 -28 M 26 -32 L 58 -32", stroke: "#0d0d0d", "stroke-width": 6.5, "stroke-linecap": "round", style: "display:none" }, head);
    const eyesShock = el("g", { style: "display:none" }, head);
    el("ellipse", { cx: -42, cy: -28, rx: 15, ry: 19, fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 5.5 }, eyesShock);
    el("ellipse", { cx: 42, cy: -32, rx: 15, ry: 19, fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 5.5 }, eyesShock);
    el("circle", { cx: -42, cy: -28, r: 5.5, fill: "#0d0d0d" }, eyesShock);
    el("circle", { cx: 42, cy: -32, r: 5.5, fill: "#0d0d0d" }, eyesShock);

    const browsFrown = el("path", { d: "M -68 -56 L -22 -44 M 22 -48 L 68 -62", stroke: "#0d0d0d", "stroke-width": 6.5, "stroke-linecap": "round", style: "display:none" }, head);
    const mouths = {
      smile: el("path", { d: "M -50 22 Q -4 64 56 34", fill: "none", stroke: "#0d0d0d", "stroke-width": 9, "stroke-linecap": "round" }, head),
      deadpan: el("line", { x1: -44, y1: 36, x2: 44, y2: 36, stroke: "#0d0d0d", "stroke-width": 8.5, "stroke-linecap": "round", style: "display:none" }, head),
      frown: el("path", { d: "M -46 52 Q 0 18 48 46", fill: "none", stroke: "#0d0d0d", "stroke-width": 8.5, "stroke-linecap": "round", style: "display:none" }, head),
      smirk: el("path", { d: "M -38 38 Q 16 44 52 14", fill: "none", stroke: "#0d0d0d", "stroke-width": 8.5, "stroke-linecap": "round", style: "display:none" }, head),
      shock: el("ellipse", { cx: 4, cy: 40, rx: 28, ry: 24, fill: "#c78886", stroke: "#0d0d0d", "stroke-width": 8, style: "display:none" }, head)
    };
    const sweat = el("path", { d: "M 102 -64 C 92 -42, 118 -36, 114 -54 Z", fill: "#60a5fa", stroke: "#0d0d0d", "stroke-width": 3.5, opacity: 0 }, head);

    return {
      root, body, headPivot, sweat,
      update(t, { expr = "smile", headTilt = 0, gazeX = 0, gazeY = 0, bobAmp = 3.5, blinkPeriod = 3.1, showSweat = false } = {}) {
        const bob = Math.sin(t * 4.0) * bobAmp;
        const micro = Math.sin(step8(t) * 4.5) * 0.9;
        headPivot.setAttribute("transform", `translate(0, ${(132 + bob * 0.45).toFixed(1)}) rotate(${(headTilt + micro).toFixed(2)})`);
        const blink = ((t + 0.9) % blinkPeriod) < 0.12;
        const isShock = expr === "shock";
        eyesBlink.style.display = blink ? "inline" : "none";
        eyesNorm.style.display = !blink && !isShock ? "inline" : "none";
        eyesShock.style.display = !blink && isShock ? "inline" : "none";
        dL.setAttribute("cx", (-42 + gazeX).toFixed(1)); dL.setAttribute("cy", (-28 + gazeY).toFixed(1));
        dR.setAttribute("cx", (42 + gazeX).toFixed(1)); dR.setAttribute("cy", (-32 + gazeY).toFixed(1));
        browsFrown.style.display = (expr === "frown" || expr === "deadpan") ? "inline" : "none";
        for (const [k, m] of Object.entries(mouths)) m.style.display = k === expr ? "inline" : "none";
        sweat.setAttribute("opacity", showSweat ? "0.95" : "0");
      }
    };
  }

  function buildFedBuilding(x = 0, y = 0, s = 1.0) {
    const g = el("g", { transform: `translate(${x},${y}) scale(${s})` });
    el("rect", { x: -165, y: 115, width: 330, height: 22, rx: 3, fill: "#d9d4be", stroke: "#0d0d0d", "stroke-width": 7 }, g);
    el("rect", { x: -148, y: -48, width: 296, height: 163, fill: "#efedd5", stroke: "#0d0d0d", "stroke-width": 7, "stroke-linejoin": "round" }, g);
    for (const cx of [-114, -52, 52, 114]) {
      el("rect", { x: cx - 14, y: -44, width: 28, height: 155, fill: "#e4e0c5", stroke: "#0d0d0d", "stroke-width": 5 }, g);
    }
    el("path", { d: "M -172 -48 L 0 -132 L 172 -48 Z", fill: "#e4e0c5", stroke: "#0d0d0d", "stroke-width": 8, "stroke-linejoin": "round" }, g);
    el("line", { x1: 0, y1: -132, x2: 0, y2: -188, stroke: "#0d0d0d", "stroke-width": 5, "stroke-linecap": "round" }, g);
    el("rect", { x: 0, y: -186, width: 42, height: 24, fill: "#b91c1c", stroke: "#0d0d0d", "stroke-width": 4 }, g);
    el("rect", { x: 0, y: -186, width: 18, height: 13, fill: "#1d4264" }, g);
    txt("THE FED", { x: 0, y: -64, "text-anchor": "middle", "font-size": 24, "font-weight": 800, fill: "#1a1a1a", class: "ui" }, g);
    el("ellipse", { cx: -22, cy: 26, rx: 17, ry: 22, fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 6 }, g);
    el("ellipse", { cx: 22, cy: 26, rx: 17, ry: 22, fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 6 }, g);
    const pupL = el("circle", { cx: -18, cy: 28, r: 7, fill: "#0d0d0d" }, g);
    const pupR = el("circle", { cx: 26, cy: 28, r: 7, fill: "#0d0d0d" }, g);
    el("path", { d: "M -42 0 L -6 8 M 6 8 L 42 0", stroke: "#0d0d0d", "stroke-width": 6, "stroke-linecap": "round" }, g);
    const sweat = el("path", { d: "M 132 -12 C 122 10, 146 16, 144 -2 Z", fill: "#60a5fa", stroke: "#0d0d0d", "stroke-width": 4, opacity: 0 }, g);
    return { g, pupL, pupR, sweat };
  }

  function buildDollarBill(x = 0, y = 0, rot = 0, s = 1.0) {
    const g = el("g", { transform: `translate(${x},${y}) rotate(${rot}) scale(${s})` });
    el("rect", { x: -46, y: -23, width: 92, height: 46, rx: 4, fill: "#6dbb63", stroke: "#0d0d0d", "stroke-width": 5.5 }, g);
    el("circle", { cx: 0, cy: 0, r: 13, fill: "#9ad98c", stroke: "#0d0d0d", "stroke-width": 3 }, g);
    txt("$", { x: 0, y: 9, "text-anchor": "middle", "font-size": 25, fill: "#14532d", class: "hand" }, g);
    return g;
  }

  function registerFusionPage(DUR, evList, renderFn) {
    window.DUR = DUR;
    window.EV = evList || [];
    window.render = renderFn;
    window.renderAt = renderFn;
    window.TEXTS = function (t) {
      renderFn(t);
      const out = [];
      const active = document.querySelector(".scene.active");
      if (!active) return out;
      active.querySelectorAll("text[data-qc], [data-qc-html]").forEach((node, i) => {
        let cur = node, vis = true;
        while (cur && cur !== active) {
          const st = getComputedStyle(cur);
          const op = parseFloat(cur.getAttribute?.("opacity") ?? st.opacity ?? "1");
          if (op < 0.15 || st.display === "none" || st.visibility === "hidden") { vis = false; break; }
          cur = cur.parentNode;
        }
        if (!vis) return;
        const r = node.getBoundingClientRect();
        if (r.width < 2 || r.height < 2 || r.right <= 0 || r.bottom <= 0) return;
        out.push({
          id: node.id || `txt-${i}`,
          text: (node.textContent || "").trim(),
          x0: Math.round(r.left), y0: Math.round(r.top),
          x1: Math.round(r.right), y1: Math.round(r.bottom),
          pass: r.left >= 0 && r.top >= 0 && r.right <= 1920 && r.bottom <= 1080
        });
      });
      return out;
    };
    const params = new URLSearchParams(location.search);
    const initT = params.has("t") ? parseFloat(params.get("t")) : 0;
    // Wait for all DOM <img> elements + preloaded B-roll frame sequences to decode before marking READY!
    const domImgs = Array.from(document.querySelectorAll("img")).map((im) =>
      im.complete ? (im.decode ? im.decode().catch(() => {}) : Promise.resolve()) : new Promise((res) => { im.onload = res; im.onerror = res; })
    );
    Promise.all([..._PRELOADS, ...domImgs]).then(() => {
      renderFn(initT);
      window.READY = true;
      document.body.dataset.ready = "1";
    });
  }

  window.FUSION = {
    SVG_NS, clamp, lerp, seg, eo, eio, step8, springPop, shakeXY,
    el, txt, createEditorialBackdrop, createTopoBackdrop, preloadImage, createBrollPlayer,
    addDeskProps, createCrimsonFredChart, createFallingDominoes, createSplitFlapOdometer,
    createIsoCubeGrid100, createLiquidFillStat, createCrimsonSlashWipe, createCastCharacter,
    buildFedBuilding, buildDollarBill, registerFusionPage
  };
})();
