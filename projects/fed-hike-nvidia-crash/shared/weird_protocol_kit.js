(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const seg = (t, a, b) => (b <= a ? (t >= b ? 1 : 0) : clamp((t - a) / (b - a)));
  const eo = (t) => 1 - Math.pow(1 - clamp(t), 3);
  const eio = (t) => { const u = clamp(t); return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; };
  const step8 = (t) => Math.floor(t * 8) / 8;

  const BRAND = {
    name: "WEIRD PROTOCOL",
    white: "#ffffff",
    ink: "#111215",
    obsidian: "#0f1013",
    crimson: "#b91c1c",
    emerald: "#15803d",
    mat: "#1e5e49",
    highlighter: "#f5e042"
  };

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
     1. CRISP EDITORIAL WHITE CANVAS (#FFFFFF — Exact 12-Min Fed v4 Look!)
        Pure White (#FFFFFF) + Ultra-Faint Architectural Dot Grid + Print Hairlines
        + Corner Registration Crosshairs (+) + Crimson Masthead Bar (#B91C1C)
     ========================================================================= */
  let _bgPatternSeq = 0;
  function createEditorialBackdrop(svg, sectionTitle = "", rightTag = "WEIRD PROTOCOL", opts = {}) {
    _bgPatternSeq += 1;
    const accent = opts.accent || BRAND.crimson;
    const pid = `ledger-dots-${_bgPatternSeq}`;
    const defs = svg.querySelector("defs") || el("defs", {}, svg);
    const pat = el("pattern", { id: pid, width: 48, height: 48, patternUnits: "userSpaceOnUse" }, defs);
    el("circle", { cx: 24, cy: 24, r: 1.15, fill: "#d1d5db", opacity: 0.45 }, pat);

    const bg = el("g", {}, svg);
    el("rect", { x: 0, y: 0, width: 1920, height: 1080, fill: "#ffffff" }, bg);
    el("rect", { x: 72, y: 84, width: 1776, height: 934, fill: `url(#${pid})` }, bg);

    el("line", { x1: 72, y1: 82, x2: 72, y2: 1020, stroke: "#e5e7eb", "stroke-width": 1.2 }, bg);
    el("line", { x1: 1848, y1: 82, x2: 1848, y2: 1020, stroke: "#e5e7eb", "stroke-width": 1.2 }, bg);
    el("line", { x1: 72, y1: 1020, x2: 1848, y2: 1020, stroke: "#e5e7eb", "stroke-width": 1.2 }, bg);

    for (const [rx, ry] of [[44, 102], [1876, 102], [44, 1002], [1876, 1002]]) {
      el("path", { d: `M ${rx - 7} ${ry} L ${rx + 7} ${ry} M ${rx} ${ry - 7} L ${rx} ${ry + 7}`, stroke: "#cbd5e1", "stroke-width": 1.4 }, bg);
    }

    if (sectionTitle) {
      el("rect", { x: 72, y: 38, width: 10, height: 24, rx: 1, fill: accent }, bg);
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

  function createBrollPlayer(canvasEl, { dir, count, fps = 12, pad = 3, prefix = "f_", ext = "jpg" } = {}) {
    const ctx = canvasEl.getContext("2d");
    const frames = [];
    for (let i = 1; i <= count; i++) {
      const num = String(i).padStart(pad, "0");
      frames.push(preloadImage(`${dir}/${prefix}${num}.${ext}`));
    }
    let lastSig = "";

    return {
      frames,
      draw(localTime, { zoom = 1.0, panX = 0, panY = 0, overlay = "rgba(15,16,19,0.72)", desat = 0.78, contrast = 1.15, bright = 0.85, vignette = true } = {}) {
        if (!frames.length) return;
        const idx = ((Math.floor(Math.max(0, localTime) * fps) % count) + count) % count;
        const sig = `${idx}|${zoom.toFixed(3)}|${panX.toFixed(1)}|${panY.toFixed(1)}|${overlay}`;
        if (sig === lastSig) return;
        lastSig = sig;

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
     2. CUTTING-MAT DESK PROPS (Coffee Mug + Wooden Pencil)
     ========================================================================= */
  function addDeskProps(svg) {
    const g = el("g", { style: "pointer-events:none" }, svg);
    const pen = el("g", { transform: "translate(125, 620) rotate(-14)" }, g);
    el("rect", { x: -12, y: -230, width: 24, height: 390, rx: 4, fill: "#d99b38", stroke: "#1c1917", "stroke-width": 4, filter: "drop-shadow(6px 10px 10px rgba(0,0,0,0.4))" }, pen);
    el("rect", { x: -12, y: -265, width: 24, height: 36, rx: 3, fill: "#e88f8a", stroke: "#1c1917", "stroke-width": 4 }, pen);
    el("rect", { x: -13, y: -234, width: 26, height: 18, fill: "#cbd5e1", stroke: "#1c1917", "stroke-width": 3 }, pen);
    el("polygon", { points: "-12,160 12,160 0,210", fill: "#f3d5a5", stroke: "#1c1917", "stroke-width": 4, "stroke-linejoin": "round" }, pen);
    el("polygon", { points: "-4,193 4,193 0,210", fill: "#1c1917" }, pen);

    const mug = el("g", { transform: "translate(1795, 965)" }, g);
    el("circle", { cx: 12, cy: 16, r: 106, fill: "rgba(0,0,0,0.34)" }, mug);
    el("rect", { x: -148, y: -20, width: 52, height: 40, rx: 14, fill: "#f1efe9", stroke: "#1c1917", "stroke-width": 5 }, mug);
    el("circle", { cx: 0, cy: 0, r: 102, fill: "#f5f3ed", stroke: "#1c1917", "stroke-width": 6 }, mug);
    el("circle", { cx: 0, cy: 0, r: 80, fill: "#2c1910" }, mug);
    el("ellipse", { cx: -18, cy: -22, rx: 32, ry: 12, fill: "rgba(255,235,205,0.16)", transform: "rotate(-28)" }, mug);
    return g;
  }

  /* =========================================================================
     3. LUXURY CRIMSON AREA FRED CHART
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

    el("path", { d: areaD, fill: `url(#${idPrefix}-grad)`, "clip-path": `url(#${idPrefix}-clip)` }, cam);
    el("path", { d: lineD, fill: "none", stroke: color, "stroke-width": 6.5, "stroke-linecap": "round", "stroke-linejoin": "round", "clip-path": `url(#${idPrefix}-clip)` }, cam);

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
     4. FALLING DOMINO PHYSICS CASCADE
     ========================================================================= */
  function createFallingDominoes(svg, items, { startX = 290, gap = 265, baseY = 690 } = {}) {
    const root = el("g", {}, svg);
    el("line", { x1: 150, y1: baseY + 10, x2: 1770, y2: baseY + 10, stroke: "#c7c0b4", "stroke-width": 4, "stroke-linecap": "round" }, root);
    const nodes = items.map((it, idx) => {
      const gx = startX + idx * gap;
      const pivot = el("g", { transform: `translate(${gx}, ${baseY})` }, root);
      const isLead = idx === 0;
      const body = el("g", {}, pivot);
      el("rect", {
        x: -94, y: -230, width: 94, height: 230, rx: 10,
        fill: isLead ? "#b91c1c" : "#18191d", stroke: "#0d0d0d", "stroke-width": 4.5,
        filter: "drop-shadow(6px 10px 14px rgba(0,0,0,0.18))"
      }, body);
      el("line", { x1: -80, y1: -115, x2: -14, y2: -115, stroke: isLead ? "rgba(255,255,255,0.45)" : "rgba(255,255,255,0.28)", "stroke-width": 3 }, body);
      const pips = isLead ? [[-47, -172], [-47, -58]] : [[-66, -182], [-28, -148], [-66, -78], [-28, -42]];
      for (const [px, py] of pips) el("circle", { cx: px, cy: py, r: 7.5, fill: "#ffffff" }, body);

      const lbl = txt(it.label, { x: gx - 47, y: baseY + 56, "text-anchor": "middle", "font-size": 23, "font-weight": 800, fill: isLead ? "#b91c1c" : "#18191d", class: "ui", "data-qc": "1" }, root);
      const sub = it.sub ? txt(it.sub, { x: gx - 47, y: baseY + 86, "text-anchor": "middle", "font-size": 20, "font-weight": 700, fill: "#b91c1c", class: "ui", opacity: 0 }, root) : null;
      return { pivot, body, lbl, sub, tHit: it.tHit, isLast: idx === items.length - 1 };
    });

    return {
      root,
      update(t) {
        nodes.forEach((n) => {
          const u = seg(t, n.tHit, n.tHit + 0.42);
          const fall = u < 1 ? Math.pow(u, 1.85) : 1;
          const bounce = u >= 1 && t < n.tHit + 0.65 ? Math.sin((t - (n.tHit + 0.42)) * 28) * Math.exp(-(t - (n.tHit + 0.42)) * 12) * 3.5 : 0;
          const targetDeg = n.isLast ? 84 : 61;
          n.body.setAttribute("transform", `rotate(${(fall * targetDeg + bounce).toFixed(2)})`);
          if (n.sub) n.sub.setAttribute("opacity", eo(seg(t, n.tHit + 0.12, n.tHit + 0.35)).toFixed(2));
        });
      }
    };
  }

  /* =========================================================================
     5. MECHANICAL SPLIT-FLAP ODOMETER COUNTER (Auto-Widening Pill)
     ========================================================================= */
  function createSplitFlapOdometer(svg, { cx = 960, cy = 420, chars = 7, suffix = "TRILLION / YR" } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    const tileW = 104, gap = 12;
    const totalW = chars * tileW + (chars - 1) * gap;
    const startX = -totalW / 2;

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
     6. 3D ISOMETRIC 10x10 PERCENTAGE CUBE TRAY
     ========================================================================= */
  function createIsoCubeGrid100(svg, { cx = 960, cy = 540, greenCount = 33, redCount = 2 } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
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
     7. LIQUID-FILL HERO STAT TYPOGRAPHY (Obsidian Stage)
     ========================================================================= */
  function createLiquidFillStat(svg, { cx = 960, cy = 510, label = "5.1%", sub = "", fontSize = 260, fillCol = "#dc2626", idPrefix = "liq" } = {}) {
    const defs = svg.querySelector("defs") || el("defs", {}, svg);
    const clip = el("clipPath", { id: `${idPrefix}-clip` }, defs);
    const wavePath = el("path", { d: "M -500 300 L 500 300 L 500 300 L -500 300 Z" }, clip);

    const g = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    txt(label, {
      x: 0, y: 0, "text-anchor": "middle", "font-size": fontSize, "font-weight": 900,
      fill: "rgba(255,255,255,0.06)", stroke: "rgba(255,255,255,0.45)", "stroke-width": 4, class: "ui", "data-qc": "1"
    }, g);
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
     8. DIAGONAL CRIMSON + OBSIDIAN SLASH WIPE OVERLAY
     ========================================================================= */
  function createCrimsonSlashWipe(svg, { accent = "#b91c1c" } = {}) {
    const g = el("g", { opacity: 0, style: "pointer-events:none" }, svg);
    el("polygon", { points: "-500,0 100,0 -200,1080 -800,1080", fill: "#0f1013" }, g);
    el("polygon", { points: "100,0 280,0 -20,1080 -200,1080", fill: accent }, g);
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
     9. USER-SUPPLIED CUSTOM MASCOT SPRITE ANIMATOR
        Drop in user-drawn PNG/SVG mascot poses directly without ugly SVG redraws!
     ========================================================================= */
  function createMascotSprite(parent, { src = "", poses = null, width = 360, height = 360, scale = 1.0, flipX = false } = {}) {
    const root = el("g", {}, parent);
    const animG = el("g", {}, root);
    const poseMap = poses || { default: src };
    const imgs = {};
    let firstKey = null;

    for (const [key, url] of Object.entries(poseMap)) {
      if (!url) continue;
      if (!firstKey) firstKey = key;
      preloadImage(url);
      const im = el("image", {
        href: url,
        x: -width / 2,
        y: -height / 2,
        width,
        height,
        preserveAspectRatio: "xMidYMid meet",
        style: key === firstKey ? "display:inline" : "display:none"
      }, animG);
      imgs[key] = im;
    }

    return {
      root, animG, imgs,
      update(t, { pose = null, tilt = 0, bobAmp = 4.5, scaleMul = 1.0 } = {}) {
        if (pose && imgs[pose]) {
          for (const [k, node] of Object.entries(imgs)) node.style.display = k === pose ? "inline" : "none";
        }
        const bob = Math.sin(t * 3.8) * bobAmp;
        const micro = Math.sin(step8(t) * 4.2) * 1.1;
        const sx = (flipX ? -1 : 1) * scale * scaleMul;
        const sy = scale * scaleMul;
        animG.setAttribute("transform", `translate(0, ${bob.toFixed(1)}) rotate(${(tilt + micro).toFixed(2)}) scale(${sx.toFixed(3)}, ${sy.toFixed(3)})`);
      }
    };
  }

  /* =========================================================================
     10. SUPPORTING CAST (Dave, Richard, Fed Building, Dollar Bill)
         Note: Host role accepts custom user mascot sprites via `spriteSrc`/`poses`
     ========================================================================= */
  function createCastCharacter(parent, opts = {}) {
    const { role = "dave", scale = 1.0, pointer = "none", spriteSrc = "", poses = null } = opts;
    if (spriteSrc || poses) {
      return createMascotSprite(parent, { src: spriteSrc, poses, scale });
    }

    const root = el("g", {}, parent);
    const body = el("g", { transform: `scale(${scale})` }, root);

    if (role === "richard") {
      el("path", { d: "M -46 142 L 46 142 L 58 345 L -58 345 Z", fill: "#1e293b", stroke: "#0d0d0d", "stroke-width": 8, "stroke-linejoin": "round" }, body);
      el("polygon", { points: "-16,142 16,142 0,210", fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 4 }, body);
      el("polygon", { points: "-7,162 7,162 11,265 0,285 -11,265", fill: "#b91c1c", stroke: "#0d0d0d", "stroke-width": 3.5 }, body);
      el("path", { d: "M -28 345 L -48 475 M 28 345 L 48 475", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, body);
      el("path", { d: "M -48 182 L -96 275 M 48 182 L 96 275", fill: "none", stroke: "#0d0d0d", "stroke-width": 9, "stroke-linecap": "round" }, body);
    } else if (role === "dave") {
      el("path", { d: "M -42 142 Q 0 132 42 142 L 50 328 L -50 328 Z", fill: "#475569", stroke: "#0d0d0d", "stroke-width": 8, "stroke-linejoin": "round" }, body);
      el("line", { x1: -12, y1: 150, x2: -12, y2: 205, stroke: "#cbd5e1", "stroke-width": 4, "stroke-linecap": "round" }, body);
      el("line", { x1: 12, y1: 150, x2: 12, y2: 205, stroke: "#cbd5e1", "stroke-width": 4, "stroke-linecap": "round" }, body);
      el("path", { d: "M -24 328 L -46 462 M 24 328 L 46 462", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, body);
      el("path", { d: "M -44 180 L -96 268 M 44 180 L 96 268", fill: "none", stroke: "#0d0d0d", "stroke-width": 9, "stroke-linecap": "round" }, body);
    } else {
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
      el("path", { d: "M -110 -86 C -90 -158, 72 -164, 114 -88 C 68 -108, -45 -102, -110 -86 Z", fill: "#52525b", stroke: "#0d0d0d", "stroke-width": 6, "stroke-linejoin": "round" }, head);
      el("circle", { cx: 44, cy: -32, r: 30, fill: "rgba(255,255,255,0.22)", stroke: "#d97706", "stroke-width": 5.5 }, head);
      el("path", { d: "M 74 -26 Q 94 28 76 92", fill: "none", stroke: "#d97706", "stroke-width": 3.5 }, head);
    } else if (role === "dave") {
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

  function buildFedBuilding(x = 0, y = 0, s = 1.0, label = "THE FED") {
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
    txt(label, { x: 0, y: -64, "text-anchor": "middle", "font-size": 24, "font-weight": 800, fill: "#1a1a1a", class: "ui" }, g);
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

  function buildGpuChipCharacter(x = 0, y = 0, s = 1.0, label = "AI GPU") {
    const g = el("g", { transform: `translate(${x},${y}) scale(${s})` });
    // Golden PCB contact pins around all 4 edges
    for (let i = -3; i <= 3; i++) {
      const p = i * 32;
      el("line", { x1: p, y1: -136, x2: p, y2: -108, stroke: "#d97706", "stroke-width": 8, "stroke-linecap": "round" }, g);
      el("line", { x1: p, y1: 108, x2: p, y2: 136, stroke: "#d97706", "stroke-width": 8, "stroke-linecap": "round" }, g);
      el("line", { x1: -146, y1: p, x2: -116, y2: p, stroke: "#d97706", "stroke-width": 8, "stroke-linecap": "round" }, g);
      el("line", { x1: 116, y1: p, x2: 146, y2: p, stroke: "#d97706", "stroke-width": 8, "stroke-linecap": "round" }, g);
    }
    // Outer green/slate substrate PCB + dark silicon die
    el("rect", { x: -118, y: -110, width: 236, height: 220, rx: 18, fill: "#15803d", stroke: "#111215", "stroke-width": 8 }, g);
    el("rect", { x: -84, y: -78, width: 168, height: 156, rx: 10, fill: "#1e293b", stroke: "#111215", "stroke-width": 6 }, g);
    txt(label, { x: 0, y: -44, "text-anchor": "middle", "font-size": 22, "font-weight": 900, fill: "#86efac", "letter-spacing": 2, class: "mono" }, g);
    // Expressive cartoon eyes + pupils + mouth + sweat drop
    el("ellipse", { cx: -28, cy: 2, rx: 18, ry: 22, fill: "#ffffff", stroke: "#111215", "stroke-width": 5.5 }, g);
    el("ellipse", { cx: 28, cy: 2, rx: 18, ry: 22, fill: "#ffffff", stroke: "#111215", "stroke-width": 5.5 }, g);
    const pupL = el("circle", { cx: -25, cy: 4, r: 7, fill: "#111215" }, g);
    const pupR = el("circle", { cx: 31, cy: 4, r: 7, fill: "#111215" }, g);
    const brows = el("path", { d: "M -52 -24 L -10 -16 M 10 -16 L 52 -24", stroke: "#ffffff", "stroke-width": 5.5, "stroke-linecap": "round" }, g);
    const mouth = el("path", { d: "M -28 48 Q 0 34 28 48", fill: "none", stroke: "#ffffff", "stroke-width": 6, "stroke-linecap": "round" }, g);
    const sweat = el("path", { d: "M 98 -68 C 88 -42, 116 -36, 112 -56 Z", fill: "#60a5fa", stroke: "#111215", "stroke-width": 4, opacity: 0 }, g);
    return { g, pupL, pupR, brows, mouth, sweat };
  }

  function buildSecFolderCharacter(x = 0, y = 0, s = 1.0, badge = "FORM 10-Q") {
    const g = el("g", { transform: `translate(${x},${y}) scale(${s})` });
    // Manila/editorial SEC folder + white filing pages peeking out
    el("path", { d: "M -112 -94 L -32 -94 L -14 -72 L 116 -72 L 116 106 L -112 106 Z", fill: "#e7d3a7", stroke: "#111215", "stroke-width": 7.5, "stroke-linejoin": "round" }, g);
    el("rect", { x: -94, y: -56, width: 188, height: 146, rx: 4, fill: "#ffffff", stroke: "#111215", "stroke-width": 5 }, g);
    txt(badge, { x: 0, y: -22, "text-anchor": "middle", "font-size": 23, "font-weight": 900, fill: "#111215", class: "mono" }, g);
    // Expressive eyes
    el("ellipse", { cx: -24, cy: 20, rx: 16, ry: 20, fill: "#ffffff", stroke: "#111215", "stroke-width": 5 }, g);
    el("ellipse", { cx: 24, cy: 20, rx: 16, ry: 20, fill: "#ffffff", stroke: "#111215", "stroke-width": 5 }, g);
    const pupL = el("circle", { cx: -22, cy: 22, r: 6.5, fill: "#111215" }, g);
    const pupR = el("circle", { cx: 26, cy: 22, r: 6.5, fill: "#111215" }, g);
    // Bold crimson stamp (optional opacity control)
    const stamp = el("g", { transform: "translate(38, 62) rotate(-14)", opacity: 0 }, g);
    el("rect", { x: -64, y: -22, width: 128, height: 42, rx: 4, fill: "rgba(185,28,28,0.12)", stroke: "#b91c1c", "stroke-width": 5 }, stamp);
    txt("OVERDUE", { x: 0, y: 8, "text-anchor": "middle", "font-size": 22, "font-weight": 900, fill: "#b91c1c", class: "ui" }, stamp);
    return { g, pupL, pupR, stamp };
  }

  function buildClockBomb(x = 0, y = 0, s = 1.0, label = "2:00 PM ET") {
    const g = el("g", { transform: `translate(${x},${y}) scale(${s})` });
    // Alarm bells + feet
    el("circle", { cx: -78, cy: -84, r: 28, fill: "#b91c1c", stroke: "#111215", "stroke-width": 6 }, g);
    el("circle", { cx: 78, cy: -84, r: 28, fill: "#b91c1c", stroke: "#111215", "stroke-width": 6 }, g);
    el("circle", { cx: 0, cy: 0, r: 108, fill: "#ffffff", stroke: "#111215", "stroke-width": 10 }, g);
    el("circle", { cx: 0, cy: 0, r: 90, fill: "none", stroke: "#b91c1c", "stroke-width": 4, "stroke-dasharray": "8 8" }, g);
    for (let i = 0; i < 12; i++) {
      const a = (i * Math.PI) / 6;
      el("line", {
        x1: (Math.sin(a) * 74).toFixed(1), y1: (-Math.cos(a) * 74).toFixed(1),
        x2: (Math.sin(a) * 86).toFixed(1), y2: (-Math.cos(a) * 86).toFixed(1),
        stroke: "#111215", "stroke-width": i % 3 === 0 ? 6 : 3, "stroke-linecap": "round"
      }, g);
    }
    const hourHand = el("line", { x1: 0, y1: 0, x2: 46, y2: -26, stroke: "#111215", "stroke-width": 9, "stroke-linecap": "round" }, g);
    const minHand = el("line", { x1: 0, y1: 0, x2: 0, y2: -68, stroke: "#b91c1c", "stroke-width": 6, "stroke-linecap": "round" }, g);
    el("circle", { cx: 0, cy: 0, r: 9, fill: "#111215" }, g);
    if (label) {
      el("rect", { x: -96, y: 120, width: 192, height: 42, rx: 8, fill: "#111215" }, g);
      txt(label, { x: 0, y: 148, "text-anchor": "middle", "font-size": 22, "font-weight": 900, fill: "#ffffff", class: "mono" }, g);
    }
    return { g, hourHand, minHand };
  }

  /* =========================================================================
     11. WEIRD PROTOCOL FUN COMIC ACTOR (Real Mascot Art + Comic Reaction FX!)
         Uses the user's authentic mascot_badge.png (ZERO stiff SVG redraw!)
         paired with lively squash-stretch, smoke puffs, shock bolts, pointer & speech!
     ========================================================================= */
  function createWeirdMascotActor(parent, { imgSrc = "shared/mascot_badge.png", scale = 1.0, pointer = "none", size = 340 } = {}) {
    preloadImage(imgSrc);
    const root = el("g", {}, parent);
    const body = el("g", { transform: `scale(${scale})` }, root);

    // Optional animated wooden/gold pointer stick extending out to chart/doc
    let ptrG = null;
    if (pointer === "left" || pointer === "right") {
      const dir = pointer === "right" ? 1 : -1;
      ptrG = el("g", { transform: `translate(${dir * 95}, 65)` }, body);
      el("line", { x1: 0, y1: 0, x2: dir * 210, y2: -135, stroke: "#5a3c2b", "stroke-width": 11, "stroke-linecap": "round" }, ptrG);
      el("circle", { cx: dir * 210, cy: -135, r: 9, fill: "#ffc400", stroke: "#111215", "stroke-width": 3.5 }, ptrG);
    }

    // Authentic transparent Weird Protocol mascot image (centered at 0,0)
    const imgWrap = el("g", {}, body);
    el("image", {
      href: imgSrc,
      x: -size / 2, y: -size / 2, width: size, height: size,
      preserveAspectRatio: "xMidYMid meet"
    }, imgWrap);

    // Comic FX Layer 1: Shock Bolts & Sweat Drops
    const shockFx = el("g", { opacity: 0 }, body);
    el("path", { d: "M -155 -95 L -185 -140 L -158 -134 L -175 -172", fill: "none", stroke: "#dc2626", "stroke-width": 7, "stroke-linecap": "round", "stroke-linejoin": "round" }, shockFx);
    el("path", { d: "M 150 -105 L 182 -148 L 156 -140 L 176 -178", fill: "none", stroke: "#dc2626", "stroke-width": 7, "stroke-linecap": "round", "stroke-linejoin": "round" }, shockFx);
    el("path", { d: "M 136 -48 C 124 -16, 158 -8, 152 -32 Z", fill: "#60a5fa", stroke: "#111215", "stroke-width": 4.5 }, shockFx);
    el("path", { d: "M -140 -36 C -154 -10, -124 -4, -128 -24 Z", fill: "#60a5fa", stroke: "#111215", "stroke-width": 4.5 }, shockFx);
    txt("?!", { x: 162, y: -182, "font-size": 44, "font-weight": 900, fill: "#dc2626", class: "ui" }, shockFx);

    // Comic FX Layer 2: Post-Explosion Billowing Smoke Puffs + Dizzy Stars
    const smokeFx = el("g", { opacity: 0 }, body);
    const puffs = [
      el("circle", { cx: -52, cy: -165, r: 26, fill: "#94a3b8", stroke: "#111215", "stroke-width": 4.5 }, smokeFx),
      el("circle", { cx: 12, cy: -186, r: 34, fill: "#cbd5e1", stroke: "#111215", "stroke-width": 4.5 }, smokeFx),
      el("circle", { cx: 68, cy: -162, r: 22, fill: "#94a3b8", stroke: "#111215", "stroke-width": 4.5 }, smokeFx)
    ];
    const starA = txt("★", { x: -118, y: -155, "font-size": 34, fill: "#ffc400", stroke: "#111215", "stroke-width": 2 }, smokeFx);
    const starB = txt("★", { x: 112, y: -145, "font-size": 30, fill: "#dc2626", stroke: "#111215", "stroke-width": 2 }, smokeFx);

    // Comic FX Layer 3: Smug Sparkles
    const smugFx = el("g", { opacity: 0 }, body);
    txt("✦", { x: -148, y: -115, "font-size": 38, fill: "#ffc400", stroke: "#111215", "stroke-width": 2 }, smugFx);
    txt("✦", { x: 144, y: -128, "font-size": 32, fill: "#15803d", stroke: "#111215", "stroke-width": 2 }, smugFx);

    // Optional Dynamic Comic Speech Bubble
    const bubbleG = el("g", { transform: "translate(0, -215) scale(0)", opacity: 0 }, body);
    const bubbleRect = el("rect", { x: -175, y: -42, width: 350, height: 74, rx: 16, fill: "#ffffff", stroke: "#111215", "stroke-width": 5.5, filter: "drop-shadow(0 8px 16px rgba(0,0,0,0.16))" }, bubbleG);
    el("polygon", { points: "-18,32 14,32 -4,56", fill: "#ffffff", stroke: "#111215", "stroke-width": 5, "stroke-linejoin": "round" }, bubbleG);
    el("rect", { x: -24, y: 24, width: 44, height: 12, fill: "#ffffff" }, bubbleG);
    const bubbleTxt = txt("", { x: 0, y: 4, "text-anchor": "middle", "font-size": 24, "font-weight": 900, fill: "#111215", class: "ui", "data-qc": "1" }, bubbleG);

    return {
      root, body, bubbleG,
      update(t, { mood = "idle", tilt = 0, bobAmp = 6, flipX = false, speech = "", speechScale = 1.0, pop = 1.0 } = {}) {
        const bob = Math.sin(t * 4.4) * bobAmp;
        const boil = Math.sin(step8(t) * 6.0) * 1.4;
        const sx = (flipX ? -1 : 1) * pop;
        const squash = mood === "shock" ? (1 + Math.sin(t * 32) * 0.03) : (1 + Math.sin(t * 4.4) * 0.015);
        imgWrap.setAttribute("transform", `translate(0, ${bob.toFixed(1)}) rotate(${(tilt + boil).toFixed(2)}) scale(${(sx * (2 - squash)).toFixed(3)}, ${(pop * squash).toFixed(3)})`);

        if (ptrG) {
          const wAng = Math.sin(t * 5.2) * 6;
          const dir = pointer === "right" ? 1 : -1;
          ptrG.setAttribute("transform", `translate(${dir * 95}, ${(65 + bob * 0.5).toFixed(1)}) rotate(${wAng.toFixed(1)})`);
        }

        shockFx.setAttribute("opacity", mood === "shock" ? "1" : "0");
        smokeFx.setAttribute("opacity", mood === "smoking" ? "1" : "0");
        smugFx.setAttribute("opacity", mood === "smug" ? "1" : "0");

        if (mood === "smoking") {
          puffs.forEach((pf, i) => {
            const ph = ((t * 1.1 + i * 0.33) % 1);
            pf.setAttribute("transform", `translate(${(Math.sin(t * 2 + i) * 12).toFixed(1)}, ${(-ph * 55).toFixed(1)}) scale(${(0.75 + ph * 0.55).toFixed(2)})`);
            pf.setAttribute("opacity", (1 - ph * 0.8).toFixed(2));
          });
          starA.setAttribute("transform", `translate(0, ${(Math.sin(t * 7) * 8).toFixed(1)})`);
          starB.setAttribute("transform", `translate(0, ${(Math.cos(t * 7) * 8).toFixed(1)})`);
        }

        if (speech) {
          bubbleTxt.textContent = speech;
          const bw = Math.max(240, Math.min(480, speech.length * 14 + 54));
          bubbleRect.setAttribute("x", (-bw / 2).toFixed(0));
          bubbleRect.setAttribute("width", bw.toFixed(0));
          bubbleG.setAttribute("opacity", speechScale > 0.05 ? "1" : "0");
          bubbleG.setAttribute("transform", `translate(0, ${(-208 + bob * 0.35).toFixed(1)}) scale(${speechScale.toFixed(3)})`);
        } else {
          bubbleG.setAttribute("opacity", "0");
        }
      }
    };
  }

  /* =========================================================================
     12. WEIRD PROTOCOL COMIC SIDE-CAST (Thick-Ink White Hand-Drawn Universe!)
         ZERO Casual Finance peach circles — pure white ink heads + funny props!
         Roles: "retail_bro" (Chad 2x NVDA) | "sec_lawyer" (Gary) | "cash_king"
     ========================================================================= */
  function createComicCast(parent, { role = "retail_bro", scale = 1.0 } = {}) {
    const root = el("g", {}, parent);
    const body = el("g", { transform: `scale(${scale})` }, root);

    // Torso + dynamic arms by role
    const armL = el("g", {}, body);
    const armR = el("g", {}, body);

    if (role === "cash_king") {
      // Chill emerald-vested Treasury lounger holding golden coffee/drink
      el("path", { d: "M -66 118 Q 0 108 66 118 L 78 278 L -78 278 Z", fill: "#15803d", stroke: "#111215", "stroke-width": 8.5, "stroke-linejoin": "round" }, body);
      el("polygon", { points: "-22,118 22,118 0,192", fill: "#ffffff", stroke: "#111215", "stroke-width": 5 }, body);
      el("polygon", { points: "-8,136 8,136 12,226 0,242 -12,226", fill: "#ffc400", stroke: "#111215", "stroke-width": 4 }, body);
      el("path", { d: "M -68 156 Q -118 196 -86 242", fill: "none", stroke: "#111215", "stroke-width": 10, "stroke-linecap": "round" }, armL);
      el("path", { d: "M 68 156 L 128 192 L 146 146", fill: "none", stroke: "#111215", "stroke-width": 10, "stroke-linecap": "round", "stroke-linejoin": "round" }, armR);
      // Fancy mug / glass in right hand
      el("rect", { x: 126, y: 108, width: 42, height: 48, rx: 6, fill: "#ffc400", stroke: "#111215", "stroke-width": 5 }, armR);
      txt("4%", { x: 147, y: 140, "text-anchor": "middle", "font-size": 20, "font-weight": 900, fill: "#111215", class: "mono" }, armR);
    } else if (role === "sec_lawyer") {
      // Frantic charcoal suit + oversized flying crimson tie
      el("path", { d: "M -62 118 L 62 118 L 74 276 L -74 276 Z", fill: "#1e293b", stroke: "#111215", "stroke-width": 8.5, "stroke-linejoin": "round" }, body);
      el("polygon", { points: "-20,118 20,118 0,182", fill: "#ffffff", stroke: "#111215", "stroke-width": 4.5 }, body);
      el("polygon", { points: "-10,134 10,134 18,248 0,268 -18,248", fill: "#dc2626", stroke: "#111215", "stroke-width": 4.5 }, body);
      el("path", { d: "M -62 152 L -126 196 L -102 240", fill: "none", stroke: "#111215", "stroke-width": 10, "stroke-linecap": "round", "stroke-linejoin": "round" }, armL);
      el("path", { d: "M 62 152 L 126 196 L 102 240", fill: "none", stroke: "#111215", "stroke-width": 10, "stroke-linecap": "round", "stroke-linejoin": "round" }, armR);
    } else {
      // retail_bro ("Chad 2x"): vibrant hoodie with 2x badge + flailing hype/panic arms
      el("path", { d: "M -62 118 Q 0 108 62 118 L 72 276 L -72 276 Z", fill: "#0f172a", stroke: "#111215", "stroke-width": 8.5, "stroke-linejoin": "round" }, body);
      el("rect", { x: -42, y: 162, width: 84, height: 42, rx: 8, fill: "#22c55e", stroke: "#111215", "stroke-width": 4 }, body);
      txt("2x AI", { x: 0, y: 191, "text-anchor": "middle", "font-size": 22, "font-weight": 900, fill: "#111215", class: "mono" }, body);
      el("path", { d: "M -62 152 L -132 108 L -116 58", fill: "none", stroke: "#111215", "stroke-width": 10, "stroke-linecap": "round", "stroke-linejoin": "round" }, armL);
      el("path", { d: "M 62 152 L 132 108 L 116 58", fill: "none", stroke: "#111215", "stroke-width": 10, "stroke-linecap": "round", "stroke-linejoin": "round" }, armR);
    }

    // Thick-ink lumpy WHITE comic head (matches Weird Protocol channel identity — zero peach!)
    const headPivot = el("g", { transform: "translate(0, 114)" }, body);
    const head = el("g", { transform: "translate(0, -114)" }, headPivot);

    // Optional panic fire flames behind retail_bro head
    const fireFx = el("g", { opacity: 0 }, head);
    el("path", { d: "M -74 -92 Q -94 -158 -48 -134 Q -24 -192 8 -142 Q 46 -196 64 -132 Q 102 -156 80 -90 Z", fill: "#ef4444", stroke: "#111215", "stroke-width": 5 }, fireFx);
    el("path", { d: "M -46 -98 Q -32 -148 0 -122 Q 26 -158 46 -98 Z", fill: "#ffc400" }, fireFx);

    // Lumpy pure-white ink head
    el("path", {
      d: "M -108 -6 C -116 -64, -76 -116, 4 -118 C 82 -120, 118 -70, 114 4 C 110 76, 68 112, -4 114 C -78 116, -104 64, -108 -6 Z",
      fill: "#ffffff", stroke: "#111215", "stroke-width": 9.5, "stroke-linejoin": "round"
    }, head);

    // Role headgear / eyes
    const pupL = el("circle", { cx: -38, cy: -16, r: 7, fill: "#111215" });
    const pupR = el("circle", { cx: 38, cy: -16, r: 7, fill: "#111215" });

    if (role === "cash_king") {
      // Cool dark sunglasses with diagonal gold reflection
      el("path", { d: "M -96 -34 L -10 -34 L -16 14 Q -54 24 -90 8 Z", fill: "#111215", stroke: "#111215", "stroke-width": 6, "stroke-linejoin": "round" }, head);
      el("path", { d: "M 10 -34 L 96 -34 L 90 8 Q 54 24 16 14 Z", fill: "#111215", stroke: "#111215", "stroke-width": 6, "stroke-linejoin": "round" }, head);
      el("line", { x1: -14, y1: -24, x2: 14, y2: -24, stroke: "#111215", "stroke-width": 8 }, head);
      el("line", { x1: -76, y1: -22, x2: -54, y2: 2, stroke: "#ffc400", "stroke-width": 5, "stroke-linecap": "round" }, head);
      el("line", { x1: 30, y1: -22, x2: 52, y2: 2, stroke: "#ffc400", "stroke-width": 5, "stroke-linecap": "round" }, head);
    } else if (role === "retail_bro") {
      // Neon-green "2x NVDA" sweatband across forehead + huge wide-eyed hype/panic eyes
      el("path", { d: "M -100 -64 Q 0 -86 102 -64 L 106 -38 Q 0 -58 -104 -38 Z", fill: "#22c55e", stroke: "#111215", "stroke-width": 6 }, head);
      txt("2x NVDA", { x: 0, y: -46, "text-anchor": "middle", "font-size": 18, "font-weight": 900, fill: "#111215", class: "mono" }, head);
      el("circle", { cx: -38, cy: -12, r: 24, fill: "#ffffff", stroke: "#111215", "stroke-width": 6.5 }, head);
      el("circle", { cx: 38, cy: -12, r: 24, fill: "#ffffff", stroke: "#111215", "stroke-width": 6.5 }, head);
      head.appendChild(pupL); head.appendChild(pupR);
    } else {
      // sec_lawyer: tousled comb-over + round stressed glasses
      el("path", { d: "M -66 -108 Q -18 -144 38 -114 Q 68 -134 78 -104", fill: "none", stroke: "#111215", "stroke-width": 7, "stroke-linecap": "round" }, head);
      el("circle", { cx: -38, cy: -16, r: 28, fill: "#ffffff", stroke: "#111215", "stroke-width": 7.5 }, head);
      el("circle", { cx: 38, cy: -16, r: 28, fill: "#ffffff", stroke: "#111215", "stroke-width": 7.5 }, head);
      el("line", { x1: -10, y1: -16, x2: 10, y2: -16, stroke: "#111215", "stroke-width": 7 }, head);
      head.appendChild(pupL); head.appendChild(pupR);
    }

    // Comic Mouths
    const mouths = {
      grin: el("path", { d: "M -46 36 Q 0 82 48 34 Z", fill: "#ffffff", stroke: "#111215", "stroke-width": 7.5, "stroke-linejoin": "round" }, head),
      scream: el("ellipse", { cx: 0, cy: 52, rx: 32, ry: 34, fill: "#dc2626", stroke: "#111215", "stroke-width": 7.5, style: "display:none" }, head),
      smirk: el("path", { d: "M -36 44 Q 16 54 52 24", fill: "none", stroke: "#111215", "stroke-width": 8, "stroke-linecap": "round", style: "display:none" }, head),
      panic: el("path", { d: "M -42 56 Q -22 36 0 56 Q 22 36 42 56", fill: "none", stroke: "#111215", "stroke-width": 8, "stroke-linecap": "round", style: "display:none" }, head)
    };
    const sweat = el("path", { d: "M 92 -52 C 80 -22, 112 -14, 108 -38 Z", fill: "#60a5fa", stroke: "#111215", "stroke-width": 4, opacity: 0 }, head);

    return {
      root, body, headPivot,
      update(t, { expr = "grin", tilt = 0, gazeX = 0, gazeY = 0, bobAmp = 4.5, showSweat = false, onFire = false, flail = false } = {}) {
        const bob = Math.sin(t * 4.5) * bobAmp;
        const boil = Math.sin(step8(t) * 6.0) * 1.1;
        headPivot.setAttribute("transform", `translate(0, ${(114 + bob * 0.5).toFixed(1)}) rotate(${(tilt + boil).toFixed(2)})`);
        pupL.setAttribute("cx", (-38 + clamp(gazeX, -10, 10)).toFixed(1));
        pupL.setAttribute("cy", (-14 + clamp(gazeY, -10, 10)).toFixed(1));
        pupR.setAttribute("cx", (38 + clamp(gazeX, -10, 10)).toFixed(1));
        pupR.setAttribute("cy", (-14 + clamp(gazeY, -10, 10)).toFixed(1));
        for (const [k, m] of Object.entries(mouths)) m.style.display = k === expr ? "inline" : "none";
        sweat.setAttribute("opacity", showSweat ? "1" : "0");
        fireFx.setAttribute("opacity", onFire ? (0.85 + 0.15 * Math.sin(t * 24)).toFixed(2) : "0");
        if (flail) {
          const fl = Math.sin(t * 22) * 14;
          armL.setAttribute("transform", `translate(-62, 152) rotate(${fl.toFixed(1)}) translate(62, -152)`);
          armR.setAttribute("transform", `translate(62, 152) rotate(${(-fl).toFixed(1)}) translate(-62, -152)`);
        } else {
          armL.setAttribute("transform", "");
          armR.setAttribute("transform", "");
        }
      }
    };
  }

  /* =========================================================================
     13. KINETIC EXPLOSION & SHOCKWAVE BURST ENGINE (For Explosive Hooks!)
     ========================================================================= */
  function createExplosionBurst(svg, { cx = 960, cy = 540, scale = 1.0 } = {}) {
    const g = el("g", { transform: `translate(${cx}, ${cy}) scale(${scale})`, opacity: 0, style: "pointer-events:none" }, svg);

    // Expanding concentric shockwaves
    const ring1 = el("circle", { cx: 0, cy: 0, r: 20, fill: "none", stroke: "#ffc400", "stroke-width": 16, opacity: 0 }, g);
    const ring2 = el("circle", { cx: 0, cy: 0, r: 20, fill: "none", stroke: "#ef4444", "stroke-width": 10, opacity: 0 }, g);
    const flash = el("circle", { cx: 0, cy: 0, r: 120, fill: "#ffffff", opacity: 0 }, g);

    // Jagged 16-point comic explosion starburst
    let starPts = [];
    for (let i = 0; i < 32; i++) {
      const a = (i * Math.PI) / 16;
      const rad = i % 2 === 0 ? 225 : 108;
      starPts.push(`${(Math.cos(a) * rad).toFixed(1)},${(Math.sin(a) * rad).toFixed(1)}`);
    }
    const burstOuter = el("polygon", { points: starPts.join(" "), fill: "#dc2626", stroke: "#111215", "stroke-width": 7, "stroke-linejoin": "round" }, g);
    const burstInner = el("polygon", { points: starPts.join(" "), fill: "#ffc400", transform: "scale(0.68) rotate(11)" }, g);

    // 12 Ballistic debris shards + flying green dollar bills
    const debris = [];
    for (let i = 0; i < 12; i++) {
      const ang = (i / 12) * Math.PI * 2 + (i % 3) * 0.14;
      const spd = 290 + (i % 4) * 110;
      const isBill = i % 3 === 0;
      const node = isBill
        ? buildDollarBill(0, 0, 0, 0.72)
        : el("polygon", { points: "-16,-10 22,-4 6,16 -14,8", fill: i % 2 === 0 ? "#ffc400" : "#ef4444", stroke: "#111215", "stroke-width": 3.5 }, g);
      if (isBill) g.appendChild(node);
      debris.push({ node, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd - 90, spin: (i % 2 === 0 ? 1 : -1) * (180 + i * 25) });
    }

    return {
      g,
      update(t, tBoom, dur = 1.6) {
        const dt = t - tBoom;
        if (dt < 0 || dt > dur) {
          g.setAttribute("opacity", "0");
          return;
        }
        g.setAttribute("opacity", "1");
        const u = clamp(dt / dur);
        const blast = springPop(dt, 0, 0.28);
        const fade = 1 - eo(seg(dt, dur * 0.45, dur));

        ring1.setAttribute("r", lerp(30, 560, eo(clamp(dt / 0.75))).toFixed(1));
        ring1.setAttribute("stroke-width", lerp(22, 1, clamp(dt / 0.75)).toFixed(1));
        ring1.setAttribute("opacity", (1 - clamp(dt / 0.75)).toFixed(2));

        ring2.setAttribute("r", lerp(20, 440, eo(clamp(dt / 0.95))).toFixed(1));
        ring2.setAttribute("stroke-width", lerp(16, 1, clamp(dt / 0.95)).toFixed(1));
        ring2.setAttribute("opacity", (1 - clamp(dt / 0.95)).toFixed(2));

        flash.setAttribute("r", lerp(80, 420, clamp(dt / 0.16)).toFixed(1));
        flash.setAttribute("opacity", (1 - clamp(dt / 0.20)).toFixed(2));

        const sStar = blast * lerp(1.0, 1.35, u);
        burstOuter.setAttribute("transform", `scale(${sStar.toFixed(3)}) rotate(${(dt * 18).toFixed(1)})`);
        burstOuter.setAttribute("opacity", (fade * 0.95).toFixed(2));
        burstInner.setAttribute("transform", `scale(${(sStar * 0.68).toFixed(3)}) rotate(${(11 - dt * 24).toFixed(1)})`);
        burstInner.setAttribute("opacity", fade.toFixed(2));

        debris.forEach((d) => {
          const x = d.vx * dt;
          const y = d.vy * dt + 280 * dt * dt;
          d.node.setAttribute("transform", `translate(${x.toFixed(1)}, ${y.toFixed(1)}) rotate(${(d.spin * dt).toFixed(1)})`);
          d.node.setAttribute("opacity", fade.toFixed(2));
        });
      }
    };
  }

  /* =========================================================================
     14. SEAMLESS CROSS-CHAPTER BRIDGE WIPE (Zero Hard-Cut Seams!)
         exit: sweeps crimson+obsidian slash IN across screen over last 0.22s
         enter: sweeps exact matching slash OUT over first 0.22s of next chapter!
     ========================================================================= */
  function createSeamlessBridgeWipe(svg, DUR, { enter = false, exit = false, accent = "#b91c1c" } = {}) {
    const g = el("g", { opacity: 0, style: "pointer-events:none" }, svg);
    el("polygon", { points: "-600,0 2400,0 2100,1080 -900,1080", fill: "#0f1013" }, g);
    el("polygon", { points: "-780,0 -560,0 -860,1080 -1080,1080", fill: accent }, g);
    el("polygon", { points: "2380,0 2580,0 2280,1080 2080,1080", fill: accent }, g);
    const half = 0.22;
    return {
      g,
      update(t) {
        if (enter && t >= 0 && t <= half) {
          const u = eio(t / half);
          g.setAttribute("opacity", "1");
          g.setAttribute("transform", `translate(${lerp(0, 2900, u).toFixed(1)}, 0)`);
        } else if (exit && t >= DUR - half && t <= DUR) {
          const u = eio((t - (DUR - half)) / half);
          g.setAttribute("opacity", "1");
          g.setAttribute("transform", `translate(${lerp(-2900, 0, u).toFixed(1)}, 0)`);
        } else {
          g.setAttribute("opacity", "0");
        }
      }
    };
  }

  function registerPage(DUR, evList, renderFn) {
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
    const domImgs = Array.from(document.querySelectorAll("img")).map((im) =>
      im.complete ? (im.decode ? im.decode().catch(() => {}) : Promise.resolve()) : new Promise((res) => { im.onload = res; im.onerror = res; })
    );
    const svgImgs = Array.from(document.querySelectorAll("image")).map((im) => {
      const href = im.getAttribute("href") || im.getAttributeNS("http://www.w3.org/1999/xlink", "href");
      if (!href) return Promise.resolve();
      const tmp = new Image();
      tmp.src = href;
      return tmp.decode().catch(() => {});
    });
    Promise.all([..._PRELOADS, ...domImgs, ...svgImgs]).then(() => {
      renderFn(initT);
      window.READY = true;
      document.body.dataset.ready = "1";
    });
  }

  const API = {
    BRAND, SVG_NS, clamp, lerp, seg, eo, eio, step8, springPop, shakeXY,
    el, txt, createEditorialBackdrop, createTopoBackdrop,
    preloadImage, createBrollPlayer, addDeskProps,
    createCrimsonFredChart, createFallingDominoes, createSplitFlapOdometer,
    createIsoCubeGrid100, createLiquidFillStat, createCrimsonSlashWipe,
    createMascotSprite, createCastCharacter,
    buildFedBuilding, buildDollarBill, buildGpuChipCharacter, buildSecFolderCharacter, buildClockBomb,
    createWeirdMascotActor, createComicCast, createExplosionBurst, createSeamlessBridgeWipe,
    registerPage, registerFusionPage: registerPage
  };
  window.WP = API;
  window.FUSION = API;
})();
