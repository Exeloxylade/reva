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
          const needFilter = (desat > 0.001) || (Math.abs(contrast - 1.0) > 0.005) || (Math.abs(bright - 1.0) > 0.005);
          if (needFilter) {
            ctx.filter = `grayscale(${(desat * 100).toFixed(0)}%) contrast(${(contrast * 100).toFixed(0)}%) brightness(${(bright * 100).toFixed(0)}%)`;
          }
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
  function addDeskProps(svg, { pencil = true, mug = true } = {}) {
    const g = el("g", { style: "pointer-events:none" }, svg);
    if (pencil) {
      const pen = el("g", { transform: "translate(125, 620) rotate(-14)" }, g);
      el("rect", { x: -12, y: -230, width: 24, height: 390, rx: 4, fill: "#d99b38", stroke: "#1c1917", "stroke-width": 4, filter: "drop-shadow(6px 10px 10px rgba(0,0,0,0.4))" }, pen);
      el("rect", { x: -12, y: -265, width: 24, height: 36, rx: 3, fill: "#e88f8a", stroke: "#1c1917", "stroke-width": 4 }, pen);
      el("rect", { x: -13, y: -234, width: 26, height: 18, fill: "#cbd5e1", stroke: "#1c1917", "stroke-width": 3 }, pen);
      el("polygon", { points: "-12,160 12,160 0,210", fill: "#f3d5a5", stroke: "#1c1917", "stroke-width": 4, "stroke-linejoin": "round" }, pen);
      el("polygon", { points: "-4,193 4,193 0,210", fill: "#1c1917" }, pen);
    }
    if (mug) {
      const mugG = el("g", { transform: "translate(1795, 965)" }, g);
      el("circle", { cx: 12, cy: 16, r: 106, fill: "rgba(0,0,0,0.34)" }, mugG);
      el("rect", { x: -148, y: -20, width: 52, height: 40, rx: 14, fill: "#f1efe9", stroke: "#1c1917", "stroke-width": 5 }, mugG);
      el("circle", { cx: 0, cy: 0, r: 102, fill: "#f5f3ed", stroke: "#1c1917", "stroke-width": 6 }, mugG);
      el("circle", { cx: 0, cy: 0, r: 80, fill: "#2c1910" }, mugG);
      el("ellipse", { cx: -18, cy: -22, rx: 32, ry: 12, fill: "rgba(255,235,205,0.16)", transform: "rotate(-28)" }, mugG);
    }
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

  /* =========================================================================
     15. ICONIC WEIRD PROTOCOL EDITORIAL CAST (Pro-Vector Flagship Characters!)
         Cohesive, original 1M-sub editorial animal-analyst universe:
           - "host"    : Prof. Pip (Iconic White Owl · Gold-Bridge Glasses · Crimson Tie)
           - "counsel" : Claire (Compliance Cat · Cat-Eye Glasses · SEC Folder)
           - "trader"  : Leo (Retail Trader Fox · Backwards Cap · Glowing Phone)
           - "tycoon"  : Mr. Sterling (Old-Money Bear · Emerald Cardigan · Teacup)
           - "policy"  : The Chair (Central Bank Hawk · Silver Crest · Rate Lever)
         ZERO lumpy blobs, ZERO Casual Finance peach ovals, ZERO logo-PNG pasting!
     ========================================================================= */
  function createIconicCast(parent, { role = "host", scale = 1.0, badge = false, accent = "#f5b700" } = {}) {
    const root = el("g", {}, parent);
    const wrap = el("g", { transform: `scale(${scale})` }, root);

    // Soft editorial ground shadow (keeps bust grounded cleanly on white or dark)
    el("ellipse", { cx: 0, cy: 204, rx: 108, ry: 15, fill: "#0f172a", opacity: 0.09 }, wrap);

    // Optional clean subtle circular backdrop halo behind portrait
    if (badge) {
      el("circle", { cx: 0, cy: 48, r: 152, fill: accent, opacity: 0.14 }, wrap);
      el("circle", { cx: 0, cy: 48, r: 152, fill: "none", stroke: "#111215", "stroke-width": 3, "stroke-dasharray": "8 8", opacity: 0.18 }, wrap);
    }

    const bodyG = el("g", {}, wrap);
    const armL = el("g", {}, bodyG);

    // Shared clean clip for neat rounded editorial bust silhouette
    const uid = `wp-cast-${++_bgPatternSeq}`;
    const svgRoot = parent.ownerSVGElement || parent;
    const defs = svgRoot.querySelector("defs") || el("defs", {}, svgRoot);
    const bustClip = el("clipPath", { id: `${uid}-bust` }, defs);
    el("path", { d: "M -140 60 L 140 60 L 140 165 Q 140 202 0 202 Q -140 202 -140 165 Z" }, bustClip);

    // Neck sits BEHIND collar/tie so shirt collar & tie knot layer crisply in front
    el("rect", { x: -16, y: 54, width: 32, height: 42, rx: 10, fill: role === "trader" ? "#ea580c" : role === "tycoon" ? "#e7dfd1" : "#f1f5f9", stroke: "#111215", "stroke-width": 4.5 }, bodyG);

    const torso = el("g", { "clip-path": `url(#${uid}-bust)` }, bodyG);

    // ----- TORSO & WARDROBE BY ROLE -----
    if (role === "counsel") {
      // Claire: Slate-navy tailored blazer + crisp white blouse + gold collar pin
      el("path", { d: "M -84 96 Q 0 74 84 96 L 98 206 L -98 206 Z", fill: "#1e293b", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, torso);
      el("path", { d: "M 22 86 L 84 96 L 98 206 L 38 206 Z", fill: "#0f172a", opacity: 0.45 }, torso);
      el("polygon", { points: "-28,84 28,84 0,156", fill: "#ffffff", stroke: "#111215", "stroke-width": 4.5, "stroke-linejoin": "round" }, torso);
      el("path", { d: "M -28 84 L -48 128 L -18 134 L 0 156", fill: "#334155", stroke: "#111215", "stroke-width": 4, "stroke-linejoin": "round" }, torso);
      el("path", { d: "M 28 84 L 48 128 L 18 134 L 0 156", fill: "#334155", stroke: "#111215", "stroke-width": 4, "stroke-linejoin": "round" }, torso);
      el("circle", { cx: 0, cy: 102, r: 7, fill: "#f5b700", stroke: "#111215", "stroke-width": 3 }, torso);
    } else if (role === "trader") {
      // Leo: Charcoal tech hoodie + white drawstrings + subtle emerald chest stripe
      el("path", { d: "M -86 98 Q 0 76 86 98 L 98 206 L -98 206 Z", fill: "#18181b", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, torso);
      el("path", { d: "M 24 88 L 86 98 L 98 206 L 38 206 Z", fill: "#09090b", opacity: 0.5 }, torso);
      el("path", { d: "M -46 88 Q 0 120 46 88", fill: "#27272a", stroke: "#111215", "stroke-width": 4.5 }, torso);
      el("line", { x1: -18, y1: 104, x2: -22, y2: 158, stroke: "#ffffff", "stroke-width": 4, "stroke-linecap": "round" }, torso);
      el("line", { x1: 18, y1: 104, x2: 22, y2: 152, stroke: "#ffffff", "stroke-width": 4, "stroke-linecap": "round" }, torso);
      el("rect", { x: -34, y: 162, width: 68, height: 22, rx: 6, fill: "#16a34a", stroke: "#111215", "stroke-width": 3 }, torso);
      txt("2x AI", { x: 0, y: 178, "text-anchor": "middle", "font-size": 13, "font-weight": 900, fill: "#ffffff", class: "mono" }, torso);
    } else if (role === "tycoon") {
      // Mr. Sterling: Forest-green knit cardigan + Oxford shirt + burgundy bow tie
      el("path", { d: "M -92 98 Q 0 74 92 98 L 104 206 L -104 206 Z", fill: "#15803d", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, torso);
      el("path", { d: "M 26 86 L 92 98 L 104 206 L 40 206 Z", fill: "#14532d", opacity: 0.42 }, torso);
      el("polygon", { points: "-28,84 28,84 0,164", fill: "#ffffff", stroke: "#111215", "stroke-width": 4.5 }, torso);
      // Crisp burgundy bow tie
      el("polygon", { points: "-22,94 -4,104 -22,114", fill: "#991b1b", stroke: "#111215", "stroke-width": 3.5, "stroke-linejoin": "round" }, torso);
      el("polygon", { points: "22,94 4,104 22,114", fill: "#991b1b", stroke: "#111215", "stroke-width": 3.5, "stroke-linejoin": "round" }, torso);
      el("circle", { cx: 0, cy: 104, r: 6.5, fill: "#b91c1c", stroke: "#111215", "stroke-width": 3.5 }, torso);
      // Cardigan buttons
      el("circle", { cx: 0, cy: 176, r: 4.5, fill: "#f5b700", stroke: "#111215", "stroke-width": 2.5 }, torso);
    } else if (role === "policy") {
      // The Chair: Dignified charcoal double-breasted coat + navy tie + gold pin
      el("path", { d: "M -94 96 Q 0 72 94 96 L 106 206 L -106 206 Z", fill: "#1f2937", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, torso);
      el("path", { d: "M 24 84 L 94 96 L 106 206 L 42 206 Z", fill: "#111827", opacity: 0.5 }, torso);
      el("polygon", { points: "-26,82 26,82 0,152", fill: "#ffffff", stroke: "#111215", "stroke-width": 4.5 }, torso);
      el("polygon", { points: "-8,94 8,94 12,186 0,200 -12,186", fill: "#1d4ed8", stroke: "#111215", "stroke-width": 3.8, "stroke-linejoin": "round" }, torso);
      el("circle", { cx: -42, cy: 128, r: 6.5, fill: "#f5b700", stroke: "#111215", "stroke-width": 2.8 }, torso);
    } else {
      // Prof. Pip (ICONIC HOST): Tailored Obsidian Blazer + Crisp White Collar + Signature Crimson Tie!
      el("path", { d: "M -88 98 Q 0 74 88 98 L 100 206 L -100 206 Z", fill: "#111215", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, torso);
      // Subtle tailored lapel contours
      el("path", { d: "M -28 84 L -50 132 L -20 136 L 0 162", fill: "#1e293b", stroke: "#111215", "stroke-width": 4, "stroke-linejoin": "round" }, torso);
      el("path", { d: "M 28 84 L 50 132 L 20 136 L 0 162", fill: "#1e293b", stroke: "#111215", "stroke-width": 4, "stroke-linejoin": "round" }, torso);
      el("polygon", { points: "-28,84 28,84 0,160", fill: "#ffffff", stroke: "#111215", "stroke-width": 4.2, "stroke-linejoin": "round" }, torso);
      // Signature Crimson Tie + Gold Tie Bar
      el("polygon", { points: "-8,92 8,92 12,172 0,188 -12,172", fill: "#b91c1c", stroke: "#111215", "stroke-width": 3.8, "stroke-linejoin": "round" }, torso);
      el("polygon", { points: "-10,84 10,84 7,97 -7,97", fill: "#dc2626", stroke: "#111215", "stroke-width": 3.5, "stroke-linejoin": "round" }, torso);
      el("rect", { x: -11, y: 136, width: 22, height: 5.5, rx: 2, fill: "#f5b700", stroke: "#111215", "stroke-width": 2 }, torso);
      // Pocket square accent
      el("polygon", { points: "34,148 56,142 52,158 34,158", fill: "#f5b700", stroke: "#111215", "stroke-width": 2.5 }, torso);
    }

    // Crisp bottom bust curve outline so silhouette terminates cleanly
    el("path", { d: "M -98 188 Q 0 212 98 188", fill: "none", stroke: "#111215", "stroke-width": 5, "stroke-linecap": "round" }, bodyG);

    // Head sits cleanly above torso; right arm + prop sit IN FRONT of torso!
    const headPivot = el("g", { transform: "translate(0, 74)" }, bodyG);
    const headG = el("g", { transform: "translate(0, -74)" }, headPivot);
    const armR = el("g", {}, bodyG);

    // ----- HEAD SILHOUETTE & EXPRESSIVE RIG BY ROLE -----
    let pupL, pupR, browL, browR, eyeLidL, eyeLidR, mouthG, sweatFx;
    const eyeLX = -32, eyeRX = 32, eyeY = -6;
    const baseEyeY = role === "tycoon" ? eyeY - 4 : eyeY;
    const eyeR = role === "host" ? 20 : role === "trader" ? 16 : role === "tycoon" ? 13 : 15;
    const lidFill = role === "trader" ? "#ea580c" : role === "tycoon" ? "#f5f0e6" : "#f8fafc";

    // Circular clips for both eyes so eyelids NEVER spill onto glasses frames!
    const clipEL = el("clipPath", { id: `${uid}-el` }, defs);
    el("circle", { cx: eyeLX, cy: baseEyeY, r: eyeR }, clipEL);
    const clipER = el("clipPath", { id: `${uid}-er` }, defs);
    el("circle", { cx: eyeRX, cy: baseEyeY, r: eyeR }, clipER);

    function buildEyePair(parentG, { pupilR = 6.5 } = {}) {
      el("circle", { cx: eyeLX, cy: baseEyeY, r: eyeR, fill: "#ffffff", stroke: "#111215", "stroke-width": 3.5 }, parentG);
      el("circle", { cx: eyeRX, cy: baseEyeY, r: eyeR, fill: "#ffffff", stroke: "#111215", "stroke-width": 3.5 }, parentG);
      const cL = el("g", { "clip-path": `url(#${uid}-el)` }, parentG);
      const cR = el("g", { "clip-path": `url(#${uid}-er)` }, parentG);
      pupL = el("g", { transform: `translate(${eyeLX},${baseEyeY})` }, cL);
      el("circle", { cx: 0, cy: 0, r: pupilR, fill: "#111215" }, pupL);
      el("circle", { cx: -2.2, cy: -2.4, r: Math.max(1.8, pupilR * 0.34), fill: "#ffffff" }, pupL);
      pupR = el("g", { transform: `translate(${eyeRX},${baseEyeY})` }, cR);
      el("circle", { cx: 0, cy: 0, r: pupilR, fill: "#111215" }, pupR);
      el("circle", { cx: -2.2, cy: -2.4, r: Math.max(1.8, pupilR * 0.34), fill: "#ffffff" }, pupR);
      eyeLidL = el("rect", { x: eyeLX - eyeR - 2, y: baseEyeY - eyeR - 2, width: eyeR * 2 + 4, height: 0, fill: lidFill, stroke: "#111215", "stroke-width": 0 }, cL);
      eyeLidR = el("rect", { x: eyeRX - eyeR - 2, y: baseEyeY - eyeR - 2, width: eyeR * 2 + 4, height: 0, fill: lidFill, stroke: "#111215", "stroke-width": 0 }, cR);
      // Re-stroke eye rim cleanly over clipped eyelid
      el("circle", { cx: eyeLX, cy: baseEyeY, r: eyeR, fill: "none", stroke: "#111215", "stroke-width": 3.5 }, parentG);
      el("circle", { cx: eyeRX, cy: baseEyeY, r: eyeR, fill: "none", stroke: "#111215", "stroke-width": 3.5 }, parentG);
    }

    if (role === "counsel") {
      // Claire: Sleek white editorial cat with pointed ears + dark hair swoop + cat-eye glasses
      el("polygon", { points: "-68,-34 -56,-96 -16,-62", fill: "#ffffff", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, headG);
      el("polygon", { points: "-56,-42 -50,-76 -26,-56", fill: "#fbcfe8" }, headG);
      el("polygon", { points: "68,-34 56,-96 16,-62", fill: "#ffffff", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, headG);
      el("polygon", { points: "56,-42 50,-76 26,-56", fill: "#fbcfe8" }, headG);
      el("ellipse", { cx: 0, cy: 0, rx: 74, ry: 66, fill: "#ffffff", stroke: "#111215", "stroke-width": 5.5 }, headG);
      el("path", { d: "M 42 -52 A 74 66 0 0 1 20 62 A 64 58 0 0 0 42 -52 Z", fill: "#e2e8f0" }, headG);
      el("path", { d: "M -58 -40 Q -8 -74 56 -38 Q 20 -52 -58 -40 Z", fill: "#1e293b", stroke: "#111215", "stroke-width": 4, "stroke-linejoin": "round" }, headG);
      for (const sx of [-1, 1]) {
        el("line", { x1: sx * 52, y1: 18, x2: sx * 72, y2: 14, stroke: "#111215", "stroke-width": 3, "stroke-linecap": "round" }, headG);
        el("line", { x1: sx * 52, y1: 28, x2: sx * 70, y2: 30, stroke: "#111215", "stroke-width": 3, "stroke-linecap": "round" }, headG);
      }
      buildEyePair(headG, { pupilR: 6.0 });
      // Cat-eye glasses sit IN FRONT of eyes & eyelids!
      el("path", { d: "M -62 -20 L -10 -16 L -12 8 Q -36 16 -56 4 Z", fill: "#e0f2fe", "fill-opacity": 0.24, stroke: "#111215", "stroke-width": 4.8, "stroke-linejoin": "round" }, headG);
      el("path", { d: "M 62 -20 L 10 -16 L 12 8 Q 36 16 56 4 Z", fill: "#e0f2fe", "fill-opacity": 0.24, stroke: "#111215", "stroke-width": 4.8, "stroke-linejoin": "round" }, headG);
      el("line", { x1: -10, y1: -10, x2: 10, y2: -10, stroke: "#f5b700", "stroke-width": 4.5 }, headG);
      el("polygon", { points: "-6,14 6,14 0,21", fill: "#111215" }, headG);
    } else if (role === "trader") {
      // Leo: Clean geometric amber/white Fox + backwards cap
      el("polygon", { points: "-66,-28 -68,-96 -18,-60", fill: "#ea580c", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, headG);
      el("polygon", { points: "-56,-42 -58,-76 -28,-54", fill: "#fed7aa" }, headG);
      el("polygon", { points: "66,-28 68,-96 18,-60", fill: "#ea580c", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, headG);
      el("polygon", { points: "56,-42 58,-76 28,-54", fill: "#fed7aa" }, headG);
      el("path", { d: "M -76 2 C -76 -48, -42 -68, 0 -68 C 42 -68, 76 -48, 76 2 C 74 42, 34 66, 0 68 C -34 66, -74 42, -76 2 Z", fill: "#ea580c", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, headG);
      el("path", { d: "M -74 6 Q -32 2 0 26 Q 32 2 74 6 C 68 42, 32 64, 0 66 C -32 64, -68 42, -74 6 Z", fill: "#ffffff", stroke: "#111215", "stroke-width": 4.5, "stroke-linejoin": "round" }, headG);
      el("path", { d: "M -58 -44 Q 0 -86 58 -44 Z", fill: "#111215", stroke: "#111215", "stroke-width": 4.5, "stroke-linejoin": "round" }, headG);
      el("rect", { x: 42, y: -52, width: 42, height: 14, rx: 6, fill: "#16a34a", stroke: "#111215", "stroke-width": 4 }, headG);
      buildEyePair(headG, { pupilR: 6.5 });
      el("ellipse", { cx: 0, cy: 20, rx: 8, ry: 5.5, fill: "#111215" }, headG);
    } else if (role === "tycoon") {
      // Mr. Sterling: Dignified Old-Money Bear in Gold Half-Moon Glasses
      el("circle", { cx: -56, cy: -52, r: 22, fill: "#f5f0e6", stroke: "#111215", "stroke-width": 5.5 }, headG);
      el("circle", { cx: -56, cy: -52, r: 10, fill: "#d6ccb8" }, headG);
      el("circle", { cx: 56, cy: -52, r: 22, fill: "#f5f0e6", stroke: "#111215", "stroke-width": 5.5 }, headG);
      el("circle", { cx: 56, cy: -52, r: 10, fill: "#d6ccb8" }, headG);
      el("ellipse", { cx: 0, cy: 2, rx: 76, ry: 68, fill: "#f5f0e6", stroke: "#111215", "stroke-width": 5.5 }, headG);
      el("path", { d: "M 46 -50 A 76 68 0 0 1 22 66 A 64 58 0 0 0 46 -50 Z", fill: "#e7dfd1" }, headG);
      el("ellipse", { cx: 0, cy: 26, rx: 32, ry: 24, fill: "#ffffff", stroke: "#111215", "stroke-width": 3.8 }, headG);
      el("ellipse", { cx: 0, cy: 17, rx: 11, ry: 7, fill: "#111215" }, headG);
      buildEyePair(headG, { pupilR: 5.4 });
      // Gold-rimmed half-moon reading spectacles sit IN FRONT of eyes!
      el("path", { d: "M -52 -10 L -12 -10 A 20 18 0 0 1 -52 -10 Z", fill: "#fef3c7", "fill-opacity": 0.30, stroke: "#d97706", "stroke-width": 4.2 }, headG);
      el("path", { d: "M 12 -10 L 52 -10 A 20 18 0 0 1 12 -10 Z", fill: "#fef3c7", "fill-opacity": 0.30, stroke: "#d97706", "stroke-width": 4.2 }, headG);
      el("line", { x1: -12, y1: -10, x2: 12, y2: -10, stroke: "#d97706", "stroke-width": 4 }, headG);
    } else if (role === "policy") {
      // The Chair: Authoritative Sculpted Bald Eagle / Policy Hawk (sleek swept crest + noble jaw!)
      el("path", { d: "M -66 -18 C -72 -62, -40 -78, 4 -78 C 44 -78, 72 -58, 70 -14 C 68 38, 42 66, 0 68 C -42 66, -68 38, -66 -18 Z", fill: "#ffffff", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, headG);
      // Sleek sculpted swept-back silver brow crown (eagle silhouette — NOT rooster!)
      el("path", { d: "M -68 -24 C -58 -68, -10 -86, 48 -78 C 68 -75, 82 -62, 62 -46 C 36 -56, -24 -52, -68 -24 Z", fill: "#cbd5e1", stroke: "#111215", "stroke-width": 5, "stroke-linejoin": "round" }, headG);
      el("path", { d: "M 46 -42 A 70 64 0 0 1 18 64 A 60 54 0 0 0 46 -42 Z", fill: "#e2e8f0" }, headG);
      // Cheek contour feathers
      el("path", { d: "M -66 12 L -52 22 L -62 30", fill: "none", stroke: "#94a3b8", "stroke-width": 3, "stroke-linecap": "round" }, headG);
      el("path", { d: "M 66 12 L 52 22 L 62 30", fill: "none", stroke: "#94a3b8", "stroke-width": 3, "stroke-linecap": "round" }, headG);
      buildEyePair(headG, { pupilR: 6.2 });
      // Sculpted hooked golden eagle beak
      el("path", { d: "M -18 14 C -10 2, 10 2, 18 14 C 14 28, 6 44, 0 48 C -6 44, -14 28, -18 14 Z", fill: "#f5b700", stroke: "#111215", "stroke-width": 4.4, "stroke-linejoin": "round" }, headG);
      el("path", { d: "M 0 5 C 10 6, 16 10, 18 14 C 14 28, 6 44, 0 48 Z", fill: "#d97706", opacity: 0.35 }, headG);
      el("path", { d: "M -12 24 Q 0 30 12 24", fill: "none", stroke: "#111215", "stroke-width": 3, "stroke-linecap": "round" }, headG);
    } else {
      // PROF. PIP — ICONIC WEIRD PROTOCOL OWL (Flagship Brand Character!)
      el("path", { d: "M -62 -36 C -80 -64, -76 -92, -46 -86 C -34 -83, -24 -68, -16 -60 Z", fill: "#ffffff", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, headG);
      el("path", { d: "M -66 -70 C -68 -86, -54 -90, -44 -84 L -50 -64 Z", fill: "#111215" }, headG);
      el("path", { d: "M 62 -36 C 80 -64, 76 -92, 46 -86 C 34 -83, 24 -68, 16 -60 Z", fill: "#ffffff", stroke: "#111215", "stroke-width": 5.5, "stroke-linejoin": "round" }, headG);
      el("path", { d: "M 66 -70 C 68 -86, 54 -90, 44 -84 L 50 -64 Z", fill: "#111215" }, headG);

      el("ellipse", { cx: 0, cy: 2, rx: 78, ry: 68, fill: "#ffffff", stroke: "#111215", "stroke-width": 5.8 }, headG);
      el("path", { d: "M 48 -50 A 78 68 0 0 1 22 66 A 66 58 0 0 0 48 -50 Z", fill: "#e2e8f0" }, headG);
      el("path", { d: "M 0 -44 C -46 -56, -68 -24, -64 6 C -60 40, -28 56, 0 58 C 28 56, 60 40, 64 6 C 68 -24, 46 -56, 0 -44 Z", fill: "#f8fafc", stroke: "#cbd5e1", "stroke-width": 2.4 }, headG);

      buildEyePair(headG, { pupilR: 7.8 });

      // ICONIC Signature Round Editorial Spectacles sit cleanly IN FRONT of eyes & eyelids!
      el("circle", { cx: eyeLX, cy: baseEyeY, r: 27, fill: "#e0f2fe", "fill-opacity": 0.18, stroke: "#111215", "stroke-width": 5.5 }, headG);
      el("circle", { cx: eyeRX, cy: baseEyeY, r: 27, fill: "#e0f2fe", "fill-opacity": 0.18, stroke: "#111215", "stroke-width": 5.5 }, headG);
      el("path", { d: "M -5 -6 Q 0 -13 5 -6", fill: "none", stroke: "#f5b700", "stroke-width": 5.5, "stroke-linecap": "round" }, headG);
      el("line", { x1: -59, y1: -8, x2: -74, y2: -14, stroke: "#111215", "stroke-width": 5, "stroke-linecap": "round" }, headG);
      el("line", { x1: 59, y1: -8, x2: 74, y2: -14, stroke: "#111215", "stroke-width": 5, "stroke-linecap": "round" }, headG);
      el("line", { x1: -46, y1: -20, x2: -34, y2: -8, stroke: "#ffffff", "stroke-width": 3.5, "stroke-linecap": "round", opacity: 0.72 }, headG);
      el("line", { x1: 18, y1: -20, x2: 30, y2: -8, stroke: "#ffffff", "stroke-width": 3.5, "stroke-linecap": "round", opacity: 0.72 }, headG);
    }

    // Expressive Eyebrows (driven cleanly by expr)
    browL = el("path", { d: "M -52 -36 Q -32 -42 -14 -36", fill: "none", stroke: "#111215", "stroke-width": 5.5, "stroke-linecap": "round" }, headG);
    browR = el("path", { d: "M 14 -36 Q 32 -42 52 -36", fill: "none", stroke: "#111215", "stroke-width": 5.5, "stroke-linecap": "round" }, headG);

    // Mouth / Beak Group
    mouthG = el("g", {}, headG);
    let beakClosed, beakOpen, mouthPaths = {};
    if (role === "host") {
      // Crisp geometric golden owl beak (clean closed diamond + talking open)
      beakClosed = el("g", {}, mouthG);
      el("polygon", { points: "0,10 13,22 0,38 -13,22", fill: "#f5b700", stroke: "#111215", "stroke-width": 4.2, "stroke-linejoin": "round" }, beakClosed);
      el("polygon", { points: "0,10 13,22 0,38", fill: "#d97706", opacity: 0.38 }, beakClosed);
      beakOpen = el("g", { style: "display:none" }, mouthG);
      el("polygon", { points: "0,8 14,20 -14,20", fill: "#f5b700", stroke: "#111215", "stroke-width": 4, "stroke-linejoin": "round" }, beakOpen);
      el("ellipse", { cx: 0, cy: 29, rx: 10, ry: 9, fill: "#991b1b", stroke: "#111215", "stroke-width": 3.5 }, beakOpen);
      el("polygon", { points: "-11,31 11,31 0,43", fill: "#d97706", stroke: "#111215", "stroke-width": 3.5, "stroke-linejoin": "round" }, beakOpen);
    } else if (role !== "policy") {
      mouthPaths = {
        neutral: el("path", { d: "M -16 36 Q 0 42 16 36", fill: "none", stroke: "#111215", "stroke-width": 4.5, "stroke-linecap": "round" }, mouthG),
        smug: el("path", { d: "M -16 38 Q 6 44 22 28", fill: "none", stroke: "#111215", "stroke-width": 4.5, "stroke-linecap": "round", style: "display:none" }, mouthG),
        skeptical: el("path", { d: "M -16 38 L 16 34", fill: "none", stroke: "#111215", "stroke-width": 4.5, "stroke-linecap": "round", style: "display:none" }, mouthG),
        shock: el("ellipse", { cx: 0, cy: 38, rx: 12, ry: 14, fill: "#991b1b", stroke: "#111215", "stroke-width": 4.5, style: "display:none" }, mouthG),
        happy: el("path", { d: "M -20 32 Q 0 54 20 32 Z", fill: "#ffffff", stroke: "#111215", "stroke-width": 4.2, "stroke-linejoin": "round", style: "display:none" }, mouthG),
        tired: el("path", { d: "M -16 42 Q 0 34 16 42", fill: "none", stroke: "#111215", "stroke-width": 4.5, "stroke-linecap": "round", style: "display:none" }, mouthG),
      };
    }

    // Subtle editorial sweat drop (only shown when showSweat=true)
    sweatFx = el("path", { d: "M 66 -38 C 56 -16, 78 -10, 76 -28 Z", fill: "#60a5fa", stroke: "#111215", "stroke-width": 3, opacity: 0 }, headG);

    // ----- ARTICULATED GESTURE HAND + PROP (Cleanly IN FRONT of torso!) -----
    const propG = el("g", { transform: "translate(108, 134)" }, armR);
    const pawFill = role === "trader" ? "#ea580c" : role === "tycoon" ? "#f5f0e6" : "#ffffff";
    const props = {
      none: el("g", {}, propG),
      mug: el("g", { style: "display:none" }, propG),
      magnifier: el("g", { style: "display:none" }, propG),
      folder: el("g", { style: "display:none" }, propG),
      phone: el("g", { style: "display:none" }, propG),
      teacup: el("g", { style: "display:none" }, propG),
      pointer: el("g", { style: "display:none" }, propG),
      lever: el("g", { style: "display:none" }, propG),
    };
    const addPaw = (pG, px = -14, py = 12) => {
      el("ellipse", { cx: px, cy: py, rx: 14, ry: 12, fill: pawFill, stroke: "#111215", "stroke-width": 4 }, pG);
    };
    // Coffee Mug prop
    el("rect", { x: -16, y: -14, width: 38, height: 42, rx: 6, fill: "#ffffff", stroke: "#111215", "stroke-width": 4.2 }, props.mug);
    el("path", { d: "M 22 -4 C 36 -4, 36 16, 22 16", fill: "none", stroke: "#111215", "stroke-width": 4.2 }, props.mug);
    el("rect", { x: -10, y: 2, width: 26, height: 10, rx: 2, fill: "#f5b700" }, props.mug);
    addPaw(props.mug, -18, 12);
    // Magnifying Glass prop
    el("line", { x1: -12, y1: 18, x2: 14, y2: -10, stroke: "#111215", "stroke-width": 7, "stroke-linecap": "round" }, props.magnifier);
    el("circle", { cx: 28, cy: -28, r: 24, fill: "#e0f2fe", "fill-opacity": 0.45, stroke: "#111215", "stroke-width": 5 }, props.magnifier);
    el("circle", { cx: 28, cy: -28, r: 17, fill: "none", stroke: "#f5b700", "stroke-width": 2.5 }, props.magnifier);
    addPaw(props.magnifier, -10, 14);
    // SEC Manila Folder prop
    el("path", { d: "M -24 -22 L -2 -22 L 6 -14 L 38 -14 L 38 34 L -24 34 Z", fill: "#fde68a", stroke: "#111215", "stroke-width": 4.2, "stroke-linejoin": "round" }, props.folder);
    txt("10-Q", { x: 7, y: 18, "text-anchor": "middle", "font-size": 15, "font-weight": 900, fill: "#b91c1c", class: "mono" }, props.folder);
    addPaw(props.folder, -22, 14);
    // Glowing Smartphone prop
    el("rect", { x: -16, y: -28, width: 38, height: 60, rx: 7, fill: "#111215", stroke: "#111215", "stroke-width": 3.5 }, props.phone);
    el("rect", { x: -11, y: -21, width: 28, height: 44, rx: 3, fill: "#0f172a" }, props.phone);
    el("polyline", { points: "-7,8 -1,2 4,10 11,-12", fill: "none", stroke: "#ef4444", "stroke-width": 3.2, "stroke-linecap": "round", "stroke-linejoin": "round" }, props.phone);
    addPaw(props.phone, -16, 16);
    // Porcelain Teacup prop
    el("path", { d: "M -20 -4 L 24 -4 Q 22 26 2 26 Q -18 26 -20 -4 Z", fill: "#ffffff", stroke: "#111215", "stroke-width": 4 }, props.teacup);
    el("path", { d: "M 22 0 C 34 0, 34 16, 19 16", fill: "none", stroke: "#111215", "stroke-width": 3.8 }, props.teacup);
    el("ellipse", { cx: 2, cy: 28, rx: 28, ry: 6, fill: "#f8fafc", stroke: "#111215", "stroke-width": 3.5 }, props.teacup);
    el("path", { d: "M -4 -14 Q -8 -24 -2 -32 M 8 -14 Q 4 -24 10 -32", fill: "none", stroke: "#94a3b8", "stroke-width": 2.8, "stroke-linecap": "round" }, props.teacup);
    addPaw(props.teacup, -20, 14);
    // Sleek Editorial Pointer Stick
    el("line", { x1: -12, y1: 14, x2: 72, y2: -46, stroke: "#111215", "stroke-width": 5, "stroke-linecap": "round" }, props.pointer);
    el("circle", { cx: 74, cy: -48, r: 6.5, fill: "#b91c1c", stroke: "#111215", "stroke-width": 2.5 }, props.pointer);
    addPaw(props.pointer, -12, 14);
    // Brushed-Brass Policy Rate Lever prop (for Central Bank / Policy beats)
    el("rect", { x: -12, y: 20, width: 42, height: 14, rx: 4, fill: "#334155", stroke: "#111215", "stroke-width": 3.5 }, props.lever);
    el("line", { x1: 9, y1: 20, x2: 24, y2: -22, stroke: "#111215", "stroke-width": 6, "stroke-linecap": "round" }, props.lever);
    el("circle", { cx: 26, cy: -26, r: 12, fill: "#f5b700", stroke: "#111215", "stroke-width": 3.8 }, props.lever);
    addPaw(props.lever, 16, -12);

    // Optional clean editorial speech pill (generous clearance above ALL ears!)
    const speechG = el("g", { opacity: 0 }, wrap);
    const speechRect = el("rect", { x: -120, y: -174, width: 240, height: 46, rx: 12, fill: "#ffffff", stroke: "#111215", "stroke-width": 3.8, filter: "drop-shadow(0 6px 14px rgba(15,23,42,0.12))" }, speechG);
    el("polygon", { points: "-10,-128 10,-128 0,-114", fill: "#ffffff", stroke: "#111215", "stroke-width": 3.5, "stroke-linejoin": "round" }, speechG);
    el("rect", { x: -12, y: -133, width: 24, height: 8, fill: "#ffffff" }, speechG);
    const speechTxt = txt("", { x: 0, y: -145, "text-anchor": "middle", "font-size": 17, "font-weight": 800, fill: "#111215", class: "ui" }, speechG);

    const BROW_POSES = {
      neutral:   ["M -50 -36 Q -32 -42 -14 -36", "M 14 -36 Q 32 -42 50 -36"],
      skeptical: ["M -50 -30 L -14 -32",         "M 14 -44 Q 32 -54 50 -40"],
      smug:      ["M -50 -36 Q -32 -44 -14 -34", "M 14 -34 Q 32 -44 50 -36"],
      shock:     ["M -50 -44 Q -32 -56 -14 -44", "M 14 -44 Q 32 -56 50 -44"],
      tired:     ["M -50 -38 L -14 -28",         "M 14 -28 L 50 -38"],
      happy:     ["M -50 -40 Q -32 -50 -14 -40", "M 14 -40 Q 32 -50 50 -40"],
      thinking:  ["M -50 -34 Q -32 -40 -14 -34", "M 14 -46 Q 32 -52 50 -42"]
    };

    return {
      root, wrap, headPivot, propG, speechG,
      update(t, {
        expr = "neutral",
        prop = "none",
        gazeX = 0,
        gazeY = 0,
        tilt = 0,
        talking = false,
        showSweat = false,
        speech = "",
        flipX = false,
        bobAmp = 3.2
      } = {}) {
        const bob = Math.sin(t * 2.8) * bobAmp;
        const microTilt = Math.sin(t * 1.4) * 1.2 + tilt;
        bodyG.setAttribute("transform", `translate(0, ${bob.toFixed(2)}) scale(${flipX ? -1 : 1}, 1)`);
        headPivot.setAttribute("transform", `translate(0, 74) rotate(${microTilt.toFixed(2)})`);

        // Smooth natural gaze
        const gx = clamp(gazeX, -7, 7);
        const gy = clamp(gazeY, -6, 6);
        pupL.setAttribute("transform", `translate(${(eyeLX + gx).toFixed(1)}, ${(baseEyeY + gy).toFixed(1)})`);
        pupR.setAttribute("transform", `translate(${(eyeRX + gx).toFixed(1)}, ${(baseEyeY + gy).toFixed(1)})`);

        // Natural occasional blink (every ~3.8s for 0.14s) + crisp clipped half-lid for smug/tired
        const blinkPhase = (t % 3.8);
        const isBlink = blinkPhase > 3.64 && blinkPhase < 3.78;
        const fullLid = eyeR * 2 + 4;
        const lidH = isBlink ? fullLid : (expr === "tired" || expr === "smug" ? Math.round(eyeR * 0.78) : (expr === "skeptical" ? Math.round(eyeR * 0.62) : 0));
        eyeLidL.setAttribute("height", String(lidH));
        eyeLidL.setAttribute("stroke-width", lidH > 0 ? "3" : "0");
        eyeLidR.setAttribute("height", String(expr === "skeptical" && !isBlink ? 0 : lidH));
        eyeLidR.setAttribute("stroke-width", (expr === "skeptical" && !isBlink ? 0 : lidH) > 0 ? "3" : "0");

        // Eyebrow expression
        const bp = BROW_POSES[expr] || BROW_POSES.neutral;
        browL.setAttribute("d", bp[0]);
        browR.setAttribute("d", bp[1]);

        // Mouth / Beak animation
        if (role === "host") {
          const openNow = expr === "shock" || (talking && Math.sin(t * 14) > 0.1);
          beakClosed.style.display = openNow ? "none" : "inline";
          beakOpen.style.display = openNow ? "inline" : "none";
        } else if (role !== "policy") {
          const activeM = (talking && Math.sin(t * 14) > 0.35 && expr !== "shock") ? "happy" : (mouthPaths[expr] ? expr : "neutral");
          for (const [k, node] of Object.entries(mouthPaths)) node.style.display = k === activeM ? "inline" : "none";
        }

        // Sweat & Props
        sweatFx.setAttribute("opacity", showSweat ? "1" : "0");
        for (const [k, node] of Object.entries(props)) node.style.display = k === prop ? "inline" : "none";
        if (prop !== "none") {
          const pBob = Math.sin(t * 3.1 + 0.6) * 3.5;
          propG.setAttribute("transform", `translate(108, ${(134 + pBob).toFixed(1)}) rotate(${(Math.sin(t * 2.2) * 3).toFixed(1)})`);
        }

        // Crisp Editorial Speech Pill
        if (speech) {
          speechTxt.textContent = speech;
          const bw = Math.max(180, Math.min(420, speech.length * 10.5 + 48));
          speechRect.setAttribute("x", (-bw / 2).toFixed(0));
          speechRect.setAttribute("width", bw.toFixed(0));
          speechG.setAttribute("opacity", "1");
          speechG.setAttribute("transform", `translate(0, ${(bob * 0.4).toFixed(1)})`);
        } else {
          speechG.setAttribute("opacity", "0");
        }
      }
    };
  }

  /* =========================================================================
     16. OFFICIAL "LITTLE WEIRDO" 16-POSE TRANSPARENT SPRITE ACTOR (Flagship!)
         Powered by 16 razor-cut hand-drawn transparent PNG sprites in
         `shared/sprites/weirdo_<pose>.png` (Casual Finance x Flork x Monkey
         Explains viral meme energy — works on #FFFFFF, #1E5E49 & #0F1013!).
         Poses:
           Host: deadpan_pointer, deadpan_idle, thinking_glasses, reading_doc,
                 upside_down_peek, shock_head_grab, panic_fire, smug_shades
           Meme/Cast: this_is_fine, running_panic, trader_hype, trader_wrecked,
                      banker_lever, lawyer_sweat, rich_lounger, crowd_panic
     ========================================================================= */
  const WEIRDO_POSES = [
    "deadpan_pointer", "deadpan_idle", "thinking_glasses", "reading_doc",
    "upside_down_peek", "shock_head_grab", "panic_fire", "smug_shades",
    "this_is_fine", "running_panic", "trader_hype", "trader_wrecked",
    "banker_lever", "lawyer_sweat", "rich_lounger", "crowd_panic",
    "pointer_talk", "pointer_blink", "idle_talk", "idle_blink",
    "walk_a", "walk_b", "panic_fire_b", "wave_hi"
  ];
  const SUPPORT_POSES = [
    "capy_chill", "capy_coffee", "capy_shock", "capy_money",
    "frog_suit", "frog_pointer", "frog_panic", "frog_greedy",
    "cat_unimpressed", "cat_thinking", "cat_scream", "cat_sleeping",
    "fed_temple", "dollar_guy", "robot_ai", "debt_bag"
  ];
  const ALL_CAST_POSES = [...WEIRDO_POSES, ...SUPPORT_POSES];
  const _WEIRDO_SET = new Set(WEIRDO_POSES);
  function _spriteHref(dir, pName) {
    return _WEIRDO_SET.has(pName) ? `${dir}/weirdo_${pName}.png` : `${dir}/${pName}.png`;
  }

  function createWeirdoActor(parent, {
    pose = "deadpan_pointer",
    poses = null,
    height = 280,
    dir = "shared/sprites",
    anchor = "bottom",
    shadow = true
  } = {}) {
    const root = el("g", {}, parent);
    const mover = el("g", {}, root);
    const groundShadow = shadow
      ? el("ellipse", { cx: 0, cy: 0, rx: Math.round(height * 0.28), ry: Math.round(height * 0.042), fill: "#0f172a", opacity: 0.12 }, mover)
      : null;

    // Animated trailing footstep dust puffs (used during action="walk")
    const dustG = el("g", { opacity: 0 }, mover);
    const dustPuffs = [0, 1, 2].map(() => el("circle", { cx: 0, cy: -12, r: 10, fill: "#e2e8f0", stroke: "#94a3b8", "stroke-width": 2 }, dustG));

    const animG = el("g", {}, mover);
    const defaultPool = _WEIRDO_SET.has(pose) ? WEIRDO_POSES : SUPPORT_POSES;
    const loadList = Array.from(new Set([pose, ...(poses || defaultPool)]));
    const imgNodes = {};
    for (const pName of loadList) {
      const href = _spriteHref(dir, pName);
      preloadImage(href);
      const wBox = Math.round(height * 1.15);
      const yTop = anchor === "top" ? 0 : anchor === "center" ? -Math.round(height * 0.5) : -height;
      const im = el("image", {
        href,
        x: -Math.round(wBox * 0.5),
        y: yTop,
        width: wBox,
        height: height,
        preserveAspectRatio: anchor === "top" ? "xMidYMin meet" : anchor === "center" ? "xMidYMid meet" : "xMidYMax meet",
        style: pName === pose ? "display:inline" : "display:none"
      }, animG);
      imgNodes[pName] = im;
    }

    // Dynamic hand-drawn comic particle overlays (sweat, coffee steam, !/? pop, sparkles)
    const fxY = anchor === "top" ? height + 10 : anchor === "center" ? -Math.round(height * 0.52) : -Math.round(height * 0.96);
    const fxG = el("g", {}, mover);

    const sweatG = el("g", { opacity: 0 }, fxG);
    const swDrops = [
      el("path", { d: "M 0 0 C -7 12, 7 18, 5 6 Z", fill: "#60a5fa", stroke: "#111215", "stroke-width": 2.5 }, sweatG),
      el("path", { d: "M 0 0 C -6 10, 6 15, 4 5 Z", fill: "#60a5fa", stroke: "#111215", "stroke-width": 2.5 }, sweatG),
      el("path", { d: "M 0 0 C -5 9, 5 13, 3 4 Z", fill: "#93c5fd", stroke: "#111215", "stroke-width": 2.2 }, sweatG),
    ];

    const steamG = el("g", { opacity: 0 }, fxG);
    const steamLines = [0, 1, 2].map(() =>
      el("path", { d: "M 0 0 Q -7 -12 0 -24 Q 7 -36 0 -46", fill: "none", stroke: "#94a3b8", "stroke-width": 3, "stroke-linecap": "round" }, steamG)
    );

    const badgePopG = el("g", { opacity: 0 }, fxG);
    const badgePopTxt = txt("!", { x: Math.round(height * 0.34), y: fxY + 12, "text-anchor": "middle", "font-size": Math.round(height * 0.22), "font-weight": 900, fill: "#dc2626", stroke: "#111215", "stroke-width": 2.5, class: "ui" }, badgePopG);

    const sparkG = el("g", { opacity: 0 }, fxG);
    const sparks = [
      { n: txt("$", { "font-size": 24, "font-weight": 900, fill: "#16a34a", stroke: "#111215", "stroke-width": 1.2, class: "mono" }, sparkG), bx: -height * 0.36, by: fxY + 34, ph: 0 },
      { n: txt("✦", { "font-size": 22, "font-weight": 900, fill: "#f5b700", stroke: "#111215", "stroke-width": 1.0, class: "ui" }, sparkG), bx: height * 0.36, by: fxY + 18, ph: 1.8 },
      { n: txt("$", { "font-size": 20, "font-weight": 900, fill: "#16a34a", stroke: "#111215", "stroke-width": 1.2, class: "mono" }, sparkG), bx: height * 0.26, by: fxY - 12, ph: 3.4 },
    ];

    // Optional clean comic speech bubble cleanly above head
    const speechG = el("g", { opacity: 0 }, mover);
    const sTop = anchor === "top" ? height + 18 : anchor === "center" ? -Math.round(height * 0.5) - 62 : -height - 62;
    const speechRect = el("rect", {
      x: -120, y: sTop, width: 240, height: 48, rx: 14,
      fill: "#ffffff", stroke: "#111215", "stroke-width": 4,
      filter: "drop-shadow(0 6px 14px rgba(15,23,42,0.12))"
    }, speechG);
    const tailY = anchor === "top" ? sTop : sTop + 48;
    const tailTip = anchor === "top" ? sTop - 13 : sTop + 61;
    el("polygon", { points: `-10,${tailY} 10,${tailY} 0,${tailTip}`, fill: "#ffffff", stroke: "#111215", "stroke-width": 3.5, "stroke-linejoin": "round" }, speechG);
    el("rect", { x: -12, y: anchor === "top" ? tailY - 2 : tailY - 6, width: 24, height: 8, fill: "#ffffff" }, speechG);
    const speechTxt = txt("", { x: 0, y: sTop + 31, "text-anchor": "middle", "font-size": 19, "font-weight": 900, fill: "#111215", class: "ui" }, speechG);

    let activePose = pose;
    function setPoseVisible(pName) {
      if (pName === activePose || !imgNodes[pName]) return;
      if (imgNodes[activePose]) imgNodes[activePose].style.display = "none";
      imgNodes[pName].style.display = "inline";
      activePose = pName;
    }

    return {
      root, mover, animG, speechG,
      update(t, {
        pose: nextPose = pose,
        action = "idle",      // "idle" | "walk" | "panic" | "hop" | "nod" | "pointTap" | "wave"
        talking = false,      // true or Whisper speech gate -> real mouth-open frame swap + jaw bounce!
        autoBlink = true,     // natural 0.13s blink every ~3.3s on deadpan_pointer / deadpan_idle
        fx = "none",          // "none" | "sweat" | "steam" | "exclaim" | "question" | "sparkles"
        x = null,
        y = null,
        scale = 1.0,
        pop = 1.0,
        flipX = false,
        tilt = 0,
        bobAmp = 3.2,
        jitter = 0,
        opacity = 1.0,
        speech = ""
      } = {}) {
        root.setAttribute("opacity", clamp(opacity, 0, 1).toFixed(3));
        if (opacity <= 0.005 || pop <= 0.005) return;

        // 1. Resolve true animated sprite frame (Walk cycle, Panic fire flicker, Lip-sync talk, Blink!)
        let resolvedPose = nextPose;
        const blinkMod = (t % 3.4);
        const isBlink = autoBlink && blinkMod > 3.25 && blinkMod < 3.38;
        const mouthOpen = talking && (Math.sin(t * 21.0) + 0.35 * Math.sin(t * 33.0) > -0.05);

        if (action === "walk" && imgNodes.walk_a && imgNodes.walk_b) {
          const stepIdx = Math.floor(t * 7.5) % 4;
          resolvedPose = ["deadpan_idle", "walk_a", "walk_b", "walk_a"][stepIdx];
          if (!imgNodes[resolvedPose]) resolvedPose = "walk_a";
        } else if (action === "panic" && imgNodes.panic_fire && imgNodes.panic_fire_b) {
          resolvedPose = (Math.floor(t * 9.0) % 2 === 0) ? "panic_fire" : "panic_fire_b";
        } else if (action === "wave" && imgNodes.wave_hi) {
          resolvedPose = "wave_hi";
        } else if (nextPose === "deadpan_pointer") {
          if (mouthOpen && imgNodes.pointer_talk) resolvedPose = "pointer_talk";
          else if (isBlink && imgNodes.pointer_blink) resolvedPose = "pointer_blink";
        } else if (nextPose === "deadpan_idle") {
          if (mouthOpen && imgNodes.idle_talk) resolvedPose = "idle_talk";
          else if (isBlink && imgNodes.idle_blink) resolvedPose = "idle_blink";
        }
        setPoseVisible(resolvedPose);

        if (x !== null || y !== null) {
          mover.setAttribute("transform", `translate(${(x || 0).toFixed(1)}, ${(y || 0).toFixed(1)})`);
        }

        // 2. Expressive squash-and-stretch + kinetic body animation by action
        const boilT = step8(t);
        let dy = Math.sin(t * 3.4) * bobAmp;
        let dx = 0;
        let rot = Math.sin(boilT * 5.0) * 1.1 + tilt;
        let sqX = 1.0, sqY = 1.0;

        if (action === "walk") {
          const hop = Math.abs(Math.sin(t * 7.5 * Math.PI * 0.5));
          dy = -hop * 18.0;
          rot = (flipX ? -4.5 : 4.5) + Math.sin(t * 15.0) * 2.8 + tilt;
          sqY = 1.0 + (hop - 0.45) * 0.06;
          sqX = 1.0 - (hop - 0.45) * 0.04;
        } else if (action === "panic") {
          const pJit = Math.max(jitter, 4.2);
          dx = Math.sin(t * 68) * pJit;
          dy = Math.cos(t * 59) * pJit * 0.7 - Math.abs(Math.sin(t * 14)) * 9;
          rot = Math.sin(t * 28) * 4.5 + tilt;
        } else if (action === "hop") {
          const h = Math.abs(Math.sin(t * 5.5));
          dy = -h * 26.0;
          sqY = 1.0 + (h - 0.4) * 0.11;
          sqX = 1.0 - (h - 0.4) * 0.08;
        } else if (action === "nod") {
          const n = Math.sin(t * 8.0);
          dy = Math.max(0, n) * 6.0;
          rot = n * 4.2 + tilt;
        } else if (action === "pointTap") {
          const tap = Math.pow(Math.max(0, Math.sin(t * 6.2)), 3);
          dx = (flipX ? -1 : 1) * tap * 8.0;
          dy = -tap * 6.0;
          rot = (flipX ? -1 : 1) * tap * 3.2 + tilt;
        } else if (action === "wave") {
          rot = Math.sin(t * 7.5) * 4.2 + tilt;
          dy = -Math.abs(Math.sin(t * 3.75)) * 8.0;
        }

        // Lively syllable bounce while speaking (makes BOTH Little Weirdo AND Capy/Frog/Cat feel alive talking!)
        if (talking) {
          const syl = Math.max(0, Math.sin(t * 21.0));
          sqY *= 1.0 + syl * 0.038;
          sqX *= 1.0 - syl * 0.025;
          dy -= syl * 3.5;
        }
        if (jitter > 0 && action !== "panic") {
          dx += Math.sin(t * 68) * jitter;
          dy += Math.cos(t * 59) * jitter * 0.75;
        }

        const sx = (flipX ? -1 : 1) * scale * pop * sqX;
        const sy = scale * pop * sqY;
        animG.setAttribute("transform", `translate(${dx.toFixed(1)}, ${dy.toFixed(1)}) rotate(${rot.toFixed(2)}) scale(${sx.toFixed(3)}, ${sy.toFixed(3)})`);

        if (groundShadow) {
          const liftScale = clamp(1.0 + dy / 140.0, 0.65, 1.05);
          groundShadow.setAttribute("transform", `scale(${liftScale.toFixed(2)}, 1)`);
          groundShadow.setAttribute("opacity", (anchor === "bottom" && resolvedPose !== "upside_down_peek" ? 0.13 * clamp(pop) * liftScale : 0).toFixed(3));
        }

        // 3. Walk dust puffs
        if (action === "walk") {
          dustG.setAttribute("opacity", "0.85");
          const dirSign = flipX ? 1 : -1;
          dustPuffs.forEach((pf, i) => {
            const ph = (t * 2.4 + i * 0.33) % 1;
            pf.setAttribute("cx", (dirSign * (24 + ph * 68)).toFixed(1));
            pf.setAttribute("cy", (-10 - ph * 22).toFixed(1));
            pf.setAttribute("r", (6 + ph * 10).toFixed(1));
            pf.setAttribute("opacity", (1 - ph).toFixed(2));
          });
        } else {
          dustG.setAttribute("opacity", "0");
        }

        // 4. Dynamic comic particle FX overlays
        const activeFx = (fx === "none" && action === "panic") ? "sweat" : fx;
        sweatG.setAttribute("opacity", activeFx === "sweat" ? "1" : "0");
        if (activeFx === "sweat") {
          swDrops.forEach((dr, i) => {
            const ph = (t * 1.9 + i * 0.33) % 1;
            const side = i % 2 === 0 ? 1 : -1;
            const sx0 = side * (height * 0.30 + ph * 42);
            const sy0 = fxY + 34 - Math.sin(ph * Math.PI) * 32 + ph * 38;
            dr.setAttribute("transform", `translate(${sx0.toFixed(1)}, ${sy0.toFixed(1)}) rotate(${(side * (20 + ph * 35)).toFixed(0)})`);
            dr.setAttribute("opacity", (1 - ph * 0.85).toFixed(2));
          });
        }

        steamG.setAttribute("opacity", activeFx === "steam" ? "0.8" : "0");
        if (activeFx === "steam") {
          steamLines.forEach((st, i) => {
            const ph = (t * 0.9 + i * 0.33) % 1;
            const sx0 = height * 0.28 + (i - 1) * 14;
            const sy0 = fxY + height * 0.42 - ph * 34;
            st.setAttribute("transform", `translate(${sx0.toFixed(1)}, ${sy0.toFixed(1)}) scale(1, ${(0.7 + ph * 0.5).toFixed(2)})`);
            st.setAttribute("opacity", (Math.sin(ph * Math.PI)).toFixed(2));
          });
        }

        if (activeFx === "exclaim" || activeFx === "question") {
          badgePopTxt.textContent = activeFx === "exclaim" ? "!" : "?";
          badgePopTxt.setAttribute("fill", activeFx === "exclaim" ? "#dc2626" : "#f5b700");
          const bp = 1.0 + Math.sin(t * 10) * 0.1;
          badgePopG.setAttribute("opacity", "1");
          badgePopG.setAttribute("transform", `translate(0, ${(Math.sin(t * 8) * 5).toFixed(1)}) scale(${bp.toFixed(2)})`);
        } else {
          badgePopG.setAttribute("opacity", "0");
        }

        sparkG.setAttribute("opacity", activeFx === "sparkles" ? "1" : "0");
        if (activeFx === "sparkles") {
          sparks.forEach((sp) => {
            const ph = (t * 1.4 + sp.ph) % 1;
            sp.n.setAttribute("x", (sp.bx + Math.sin(t * 4 + sp.ph) * 8).toFixed(1));
            sp.n.setAttribute("y", (sp.by - ph * 34).toFixed(1));
            sp.n.setAttribute("opacity", (Math.sin(ph * Math.PI)).toFixed(2));
          });
        }

        // 5. Crisp Editorial Speech Pill
        if (speech) {
          speechTxt.textContent = speech;
          const bw = Math.max(170, Math.min(460, speech.length * 11.2 + 48));
          speechRect.setAttribute("x", (-bw / 2).toFixed(0));
          speechRect.setAttribute("width", bw.toFixed(0));
          speechG.setAttribute("opacity", "1");
          speechG.setAttribute("transform", `translate(0, ${(dy * 0.35).toFixed(1)})`);
        } else {
          speechG.setAttribute("opacity", "0");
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
    createWeirdMascotActor, createComicCast, createIconicCast, createWeirdoActor, createSupportActor: createWeirdoActor, WEIRDO_POSES, SUPPORT_POSES, ALL_CAST_POSES, createExplosionBurst, createSeamlessBridgeWipe,
    registerPage, registerFusionPage: registerPage
  };
  window.WP = API;
  window.FUSION = API;
})();
