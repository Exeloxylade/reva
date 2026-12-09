(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const seg = (t, a, b) => (b <= a ? (t >= b ? 1 : 0) : clamp((t - a) / (b - a)));
  const eo = (t) => 1 - Math.pow(1 - clamp(t), 3);
  const eio = (t) => { const u = clamp(t); return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; };
  const step8 = (t) => Math.floor(t * 8) / 8;

  function springPop(t, t0, dur = 0.38) {
    if (t < t0) return 0;
    const u = clamp((t - t0) / dur);
    if (u >= 1) return 1;
    return 1 - Math.exp(-6.2 * u) * Math.cos(10.5 * u);
  }

  function dropBounce(t, t0, yFrom, yTo, dur = 0.54) {
    if (t < t0) return { y: yFrom, op: 0, sx: 1, sy: 1 };
    const u = clamp((t - t0) / dur);
    let b;
    if (u < 0.52) { const k = u / 0.52; b = k * k; }
    else if (u < 0.78) { const k = (u - 0.65) / 0.13; b = 1 - 0.22 * (1 - k * k); }
    else if (u < 0.92) { const k = (u - 0.85) / 0.07; b = 1 - 0.07 * (1 - k * k); }
    else b = 1;
    const impact = Math.exp(-Math.pow((u - 0.52) / 0.06, 2));
    return { y: lerp(yFrom, yTo, b), op: clamp(u * 6, 0, 1), sx: 1 + 0.16 * impact, sy: 1 - 0.14 * impact };
  }

  function shakeXY(t, t0, ampX = 14, ampY = 10) {
    if (t < t0) return [0, 0];
    const dt = t - t0;
    if (dt > 0.65) return [0, 0];
    const dec = Math.exp(-dt * 11.0);
    return [Math.sin(dt * 85) * ampX * dec, Math.cos(dt * 72) * ampY * dec];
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
     LIVING 2D DOODLE HOST RIG (6 Expressions, Blinking, Eye-Darts, Pointer)
     ========================================================================= */
  function createLivingHost(parentOrId, opts = {}) {
    const { pointer = "left", scale = 1.0, upsideDown = false, bodyVisible = true } = opts;
    const parent = typeof parentOrId === "string" ? document.getElementById(parentOrId) : parentOrId;
    const root = el("g", {}, parent);
    const flip = upsideDown ? "rotate(180) " : "";
    const bodyRoot = el("g", { transform: `${flip}scale(${scale})` }, root);

    let armPivot = null;
    if (bodyVisible) {
      el("path", { d: "M 2 142 Q -3 295 4 435", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, bodyRoot);
      el("path", { d: "M 4 435 L -98 548 M 4 435 L 106 546", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round", "stroke-linejoin": "round" }, bodyRoot);
      if (pointer === "left") {
        el("path", { d: "M 1 215 L 78 278 L 28 338", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round", "stroke-linejoin": "round" }, bodyRoot);
        armPivot = el("g", { transform: "translate(1, 215)" }, bodyRoot);
        el("path", { d: "M 0 0 L -116 30", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, armPivot);
        el("line", { x1: -66, y1: 63, x2: -366, y2: -183, stroke: "#5a3c2b", "stroke-width": 14, "stroke-linecap": "round" }, armPivot);
      } else if (pointer === "right") {
        el("path", { d: "M 1 215 L -78 278 L -28 338", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round", "stroke-linejoin": "round" }, bodyRoot);
        armPivot = el("g", { transform: "translate(1, 215)" }, bodyRoot);
        el("path", { d: "M 0 0 L 114 30", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, armPivot);
        el("line", { x1: 64, y1: 63, x2: 334, y2: -183, stroke: "#5a3c2b", "stroke-width": 14, "stroke-linecap": "round" }, armPivot);
      } else {
        el("path", { d: "M 1 215 L -76 298 M 1 215 L 78 296", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, bodyRoot);
      }
    }

    const headPivot = el("g", { transform: "translate(0, 135)" }, bodyRoot);
    const head = el("g", { transform: "translate(0, -135)" }, headPivot);

    // Original round-head peach mascot (distinct wavy hair tuft, zero CF branding)
    el("path", {
      d: "M -146 -12 C -152 -106, -86 -156, 6 -154 C 102 -152, 156 -92, 152 6 C 148 100, 86 152, -4 148 C -98 144, -142 82, -146 -12 Z",
      fill: "#fad6b6", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linejoin": "round"
    }, head);
    el("path", {
      d: "M -112 -118 Q -84 -176 -40 -146 Q -6 -196 36 -150 Q 82 -184 114 -128 Q 76 -122 44 -132 Q 4 -120 -36 -134 Q -78 -116 -112 -118 Z",
      fill: "#111111", stroke: "#0d0d0d", "stroke-width": 5, "stroke-linejoin": "round"
    }, head);

    const eyesNormal = el("g", {}, head);
    const dotL = el("circle", { cx: -48, cy: -34, r: 10, fill: "#0d0d0d" }, eyesNormal);
    const dotR = el("circle", { cx: 48, cy: -42, r: 10, fill: "#0d0d0d" }, eyesNormal);

    const eyesShock = el("g", { style: "display:none" }, head);
    el("ellipse", { cx: -48, cy: -34, rx: 16, ry: 20, fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 6 }, eyesShock);
    el("ellipse", { cx: 48, cy: -42, rx: 16, ry: 20, fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 6 }, eyesShock);
    const pupL = el("circle", { cx: -48, cy: -34, r: 6, fill: "#0d0d0d" }, eyesShock);
    const pupR = el("circle", { cx: 48, cy: -42, r: 6, fill: "#0d0d0d" }, eyesShock);

    const eyesTired = el("g", { style: "display:none" }, head);
    el("path", { d: "M -62 -46 L -34 -22 M -34 -46 L -62 -22 M 34 -54 L 62 -30 M 62 -54 L 34 -30", stroke: "#0d0d0d", "stroke-width": 7, "stroke-linecap": "round" }, eyesTired);

    const eyesBlink = el("g", { style: "display:none" }, head);
    el("path", { d: "M -64 -34 L -32 -34 M 32 -42 L 64 -42", stroke: "#0d0d0d", "stroke-width": 7, "stroke-linecap": "round" }, eyesBlink);

    const browsFrown = el("path", { d: "M -74 -64 L -26 -50 M 26 -56 L 74 -72", stroke: "#0d0d0d", "stroke-width": 7, "stroke-linecap": "round", style: "display:none" }, head);
    const browsSmirk = el("path", { d: "M -74 -66 Q -48 -84 -24 -64 M 26 -68 L 72 -62", fill: "none", stroke: "#0d0d0d", "stroke-width": 7, "stroke-linecap": "round", style: "display:none" }, head);

    const mouths = {
      smile: el("path", { d: "M -58 22 Q -6 72 64 38", fill: "none", stroke: "#0d0d0d", "stroke-width": 10, "stroke-linecap": "round" }, head),
      neutral: el("path", { d: "M -46 38 Q 0 34 48 38", fill: "none", stroke: "#0d0d0d", "stroke-width": 9, "stroke-linecap": "round", style: "display:none" }, head),
      frown: el("path", { d: "M -52 56 Q 0 18 54 48", fill: "none", stroke: "#0d0d0d", "stroke-width": 9, "stroke-linecap": "round", style: "display:none" }, head),
      smirk: el("path", { d: "M -44 42 Q 16 48 56 16", fill: "none", stroke: "#0d0d0d", "stroke-width": 9, "stroke-linecap": "round", style: "display:none" }, head),
      shock: el("path", { d: "M -34 28 C -28 8, 36 6, 44 36 C 50 68, -22 76, -34 28 Z", fill: "#c78886", stroke: "#0d0d0d", "stroke-width": 9, "stroke-linejoin": "round", style: "display:none" }, head),
      tired: el("path", { d: "M -46 48 Q -15 30 0 46 Q 18 62 48 40", fill: "none", stroke: "#0d0d0d", "stroke-width": 9, "stroke-linecap": "round", style: "display:none" }, head)
    };

    return {
      root,
      update(t, { expr = "smile", headTilt = 0, armAngle = 0, gazeX = 0, gazeY = 0, bobAmp = 4, blinkPeriod = 2.9 } = {}) {
        const s8 = step8(t);
        const bob = Math.sin(t * 4.2) * bobAmp;
        const microTilt = Math.sin(s8 * 5.0) * 1.1;
        headPivot.setAttribute("transform", `translate(0, ${(135 + bob * 0.45).toFixed(1)}) rotate(${(headTilt + microTilt).toFixed(2)})`);
        if (armPivot) armPivot.setAttribute("transform", `translate(1, ${(215 + bob * 0.25).toFixed(1)}) rotate(${armAngle.toFixed(2)})`);

        const phase = (t + 0.7) % blinkPeriod;
        const blinking = phase < 0.12 && expr !== "tired";
        const isShock = expr === "shock";
        const isTired = expr === "tired";
        eyesBlink.style.display = blinking ? "inline" : "none";
        eyesNormal.style.display = !blinking && !isShock && !isTired ? "inline" : "none";
        eyesShock.style.display = !blinking && isShock ? "inline" : "none";
        eyesTired.style.display = isTired ? "inline" : "none";

        dotL.setAttribute("cx", (-48 + gazeX).toFixed(1)); dotL.setAttribute("cy", (-34 + gazeY).toFixed(1));
        dotR.setAttribute("cx", (48 + gazeX).toFixed(1));  dotR.setAttribute("cy", (-42 + gazeY).toFixed(1));
        pupL.setAttribute("cx", (-48 + gazeX * 0.6).toFixed(1)); pupL.setAttribute("cy", (-34 + gazeY * 0.6).toFixed(1));
        pupR.setAttribute("cx", (48 + gazeX * 0.6).toFixed(1));  pupR.setAttribute("cy", (-42 + gazeY * 0.6).toFixed(1));

        browsFrown.style.display = expr === "frown" ? "inline" : "none";
        browsSmirk.style.display = expr === "smirk" ? "inline" : "none";
        for (const [k, m] of Object.entries(mouths)) m.style.display = k === expr ? "inline" : "none";
      }
    };
  }

  /* =========================================================================
     ANTHROPOMORPHIZED MACRO PROPS
     ========================================================================= */
  function buildFedBuilding(x = 0, y = 0, s = 1.0) {
    const g = el("g", { transform: `translate(${x},${y}) scale(${s})` });
    // Steps & main neoclassical block
    el("rect", { x: -165, y: 115, width: 330, height: 22, rx: 3, fill: "#d9d4be", stroke: "#0d0d0d", "stroke-width": 7 }, g);
    el("rect", { x: -148, y: -48, width: 296, height: 163, fill: "#efedd5", stroke: "#0d0d0d", "stroke-width": 7, "stroke-linejoin": "round" }, g);
    // Columns
    for (const cx of [-114, -52, 52, 114]) {
      el("rect", { x: cx - 14, y: -44, width: 28, height: 155, fill: "#e4e0c5", stroke: "#0d0d0d", "stroke-width": 5 }, g);
    }
    // Roof pediment
    el("path", { d: "M -172 -48 L 0 -132 L 172 -48 Z", fill: "#e4e0c5", stroke: "#0d0d0d", "stroke-width": 8, "stroke-linejoin": "round" }, g);
    // Tiny flagpole
    el("line", { x1: 0, y1: -132, x2: 0, y2: -188, stroke: "#0d0d0d", "stroke-width": 5, "stroke-linecap": "round" }, g);
    el("rect", { x: 0, y: -186, width: 42, height: 24, fill: "#dc1e22", stroke: "#0d0d0d", "stroke-width": 4 }, g);
    el("rect", { x: 0, y: -186, width: 18, height: 13, fill: "#1d4264" }, g);
    // "THE FED" placard on pediment
    txt("THE FED", { x: 0, y: -64, "text-anchor": "middle", "font-size": 24, "font-weight": 800, fill: "#1a1a1a", class: "ui" }, g);
    // Expressive cartoon eyes dead-center
    el("ellipse", { cx: -22, cy: 26, rx: 17, ry: 22, fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 6 }, g);
    el("ellipse", { cx: 22, cy: 26, rx: 17, ry: 22, fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 6 }, g);
    const pupL = el("circle", { cx: -18, cy: 28, r: 7, fill: "#0d0d0d" }, g);
    const pupR = el("circle", { cx: 26, cy: 28, r: 7, fill: "#0d0d0d" }, g);
    const brow = el("path", { d: "M -42 0 L -6 8 M 6 8 L 42 0", stroke: "#0d0d0d", "stroke-width": 6, "stroke-linecap": "round" }, g);
    const sweat = el("path", { d: "M 132 -12 C 122 10, 146 16, 144 -2 Z", fill: "#60a5fa", stroke: "#0d0d0d", "stroke-width": 4, opacity: 0 }, g);
    return { g, pupL, pupR, brow, sweat };
  }

  function buildTreasuryBond(x = 0, y = 0, s = 1.0, winged = true, mainLabel = "T-BILL", subLabel = "4.37% RISK-FREE") {
    const g = el("g", { transform: `translate(${x},${y}) scale(${s})` });
    let wingL = null, wingR = null;
    if (winged) {
      wingL = el("path", { d: "M -74 -10 C -145 -58, -162 -10, -116 6 C -144 26, -112 46, -74 22 Z", fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 6, "stroke-linejoin": "round" }, g);
      wingR = el("path", { d: "M 74 -10 C 145 -58, 162 -10, 116 6 C 144 26, 112 46, 74 22 Z", fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 6, "stroke-linejoin": "round" }, g);
      el("ellipse", { cx: 0, cy: -84, rx: 44, ry: 11, fill: "none", stroke: "#f2c94c", "stroke-width": 6 }, g);
    }
    el("path", { d: "M -74 -58 Q -35 -66 0 -58 Q 35 -50 74 -58 L 74 58 Q 35 66 0 58 Q -35 50 -74 58 Z", fill: "#a7be9d", stroke: "#0d0d0d", "stroke-width": 7, "stroke-linejoin": "round" }, g);
    el("rect", { x: -60, y: -44, width: 120, height: 88, fill: "none", stroke: "#e9f2e4", "stroke-width": 3, "stroke-dasharray": "6 4" }, g);
    txt("U.S. TREASURY", { x: 0, y: -14, "text-anchor": "middle", "font-size": 15, "font-weight": 800, fill: "#1b3a22", class: "ui" }, g);
    txt(mainLabel, { x: 0, y: 17, "text-anchor": "middle", "font-size": mainLabel.length > 7 ? 18 : 24, fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 1.1, class: "hand" }, g);
    txt(subLabel, { x: 0, y: 40, "text-anchor": "middle", "font-size": 12, "font-weight": 800, fill: "#173c20", class: "ui" }, g);
    return { g, wingL, wingR };
  }

  function buildHouse(x = 0, y = 0, s = 1.0, fill = "#e9e3d5", locked = false, tagText = "") {
    const g = el("g", { transform: `translate(${x},${y}) scale(${s})` });
    el("rect", { x: -82, y: -22, width: 164, height: 114, fill, stroke: "#0d0d0d", "stroke-width": 7, "stroke-linejoin": "round" }, g);
    el("path", { d: "M -102 -20 L 0 -106 L 102 -20 Z", fill: "#c26a52", stroke: "#0d0d0d", "stroke-width": 7, "stroke-linejoin": "round" }, g);
    el("rect", { x: -20, y: 26, width: 40, height: 66, fill: "#72533e", stroke: "#0d0d0d", "stroke-width": 5 }, g);
    el("rect", { x: -64, y: 0, width: 32, height: 32, fill: "#d9eef9", stroke: "#0d0d0d", "stroke-width": 4.5 }, g);
    el("rect", { x: 32, y: 0, width: 32, height: 32, fill: "#d9eef9", stroke: "#0d0d0d", "stroke-width": 4.5 }, g);
    if (locked) {
      const lk = el("g", { transform: "translate(68, -68)" }, g);
      el("path", { d: "M -16 0 L -16 -20 C -16 -38, 16 -38, 16 -20 L 16 0", fill: "none", stroke: "#0d0d0d", "stroke-width": 7 }, lk);
      el("rect", { x: -26, y: 0, width: 52, height: 42, rx: 6, fill: "#f2c94c", stroke: "#0d0d0d", "stroke-width": 6 }, lk);
      el("circle", { cx: 0, cy: 19, r: 6, fill: "#0d0d0d" }, lk);
    }
    if (tagText) {
      el("rect", { x: -112, y: 104, width: 224, height: 38, rx: 7, fill: "#ffffff", stroke: "#0d0d0d", "stroke-width": 4 }, g);
      txt(tagText, { x: 0, y: 130, "text-anchor": "middle", "font-size": 19, "font-weight": 800, fill: "#0d0d0d", class: "ui" }, g);
    }
    return g;
  }

  function buildCreditCard(x = 0, y = 0, s = 1.0, rateLabel = "21.19% APR") {
    const g = el("g", { transform: `translate(${x},${y}) scale(${s})` });
    el("rect", { x: -116, y: -66, width: 232, height: 132, rx: 14, fill: "#e04747", stroke: "#0d0d0d", "stroke-width": 7 }, g);
    el("rect", { x: -116, y: -38, width: 232, height: 24, fill: "#1e293b" }, g);
    el("rect", { x: -94, y: 2, width: 40, height: 28, rx: 5, fill: "#f2d13d", stroke: "#0d0d0d", "stroke-width": 4 }, g);
    txt(rateLabel, { x: 26, y: 26, "text-anchor": "middle", "font-size": 21, "font-weight": 800, fill: "#ffffff", class: "ui" }, g);
    txt("VARIABLE CREDIT CARD", { x: 0, y: 54, "text-anchor": "middle", "font-size": 13, "font-weight": 700, fill: "#fee2e2", class: "ui" }, g);
    return g;
  }

  function buildMoneyBag(x = 0, y = 0, s = 1.0) {
    const g = el("g", { transform: `translate(${x},${y}) scale(${s})` });
    el("path", { d: "M -22 -48 L -8 -24 L 12 -24 L 26 -48 L 8 -40 L 0 -52 L -10 -40 Z", fill: "#6e9d5b", stroke: "#0d0d0d", "stroke-width": 6, "stroke-linejoin": "round" }, g);
    el("path", { d: "M -14 -24 C -48 -14, -56 44, -22 54 C 0 60, 28 58, 38 46 C 56 26, 46 -16, 14 -24 Z", fill: "#6e9d5b", stroke: "#0d0d0d", "stroke-width": 7, "stroke-linejoin": "round" }, g);
    el("line", { x1: -16, y1: -22, x2: 18, y2: -22, stroke: "#d4aa38", "stroke-width": 7, "stroke-linecap": "round" }, g);
    txt("$", { x: 0, y: 32, "text-anchor": "middle", "font-size": 42, fill: "#f2df5c", stroke: "#0d0d0d", "stroke-width": 2, class: "hand" }, g);
    return g;
  }

  function buildDollarBill(x = 0, y = 0, rot = 0, s = 1.0) {
    const g = el("g", { transform: `translate(${x},${y}) rotate(${rot}) scale(${s})` });
    el("rect", { x: -48, y: -24, width: 96, height: 48, rx: 4, fill: "#7cc26b", stroke: "#0d0d0d", "stroke-width": 6 }, g);
    el("circle", { cx: 0, cy: 0, r: 14, fill: "#a4db94", stroke: "#0d0d0d", "stroke-width": 3 }, g);
    txt("$", { x: 0, y: 10, "text-anchor": "middle", "font-size": 26, fill: "#1b4d16", class: "hand" }, g);
    return g;
  }

  function buildBuilding(x, y, w, h, fill = "#b8cedd", sunglasses = false) {
    const g = el("g", { transform: `translate(${x},${y})` });
    el("rect", { x: 0, y: 0, width: w, height: h, fill, stroke: "#0d0d0d", "stroke-width": 7, "stroke-linejoin": "round" }, g);
    const cols = Math.max(2, Math.floor((w - 22) / 30));
    const rows = Math.max(2, Math.floor((h - 36) / 32));
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        el("rect", { x: 14 + c * ((w - 28) / cols), y: 16 + r * ((h - 38) / rows), width: 16, height: 18, fill: "#eaf2f7", stroke: "#0d0d0d", "stroke-width": 3.5 }, g);
      }
    }
    if (sunglasses) {
      const sy = h * 0.28;
      el("rect", { x: w * 0.14, y: sy, width: w * 0.32, height: 26, rx: 4, fill: "#111111", stroke: "#0d0d0d", "stroke-width": 4 }, g);
      el("rect", { x: w * 0.54, y: sy, width: w * 0.32, height: 26, rx: 4, fill: "#111111", stroke: "#0d0d0d", "stroke-width": 4 }, g);
      el("line", { x1: w * 0.46, y1: sy + 10, x2: w * 0.54, y2: sy + 10, stroke: "#111111", "stroke-width": 6 }, g);
      el("path", { d: `M ${w*0.30} ${sy+48} Q ${w*0.50} ${sy+64} ${w*0.72} ${sy+42}`, fill: "none", stroke: "#0d0d0d", "stroke-width": 7, "stroke-linecap": "round" }, g);
    }
    return g;
  }

  function buildMiniStickman(x = 0, y = 0, s = 1.0, expr = "neutral") {
    const g = el("g", { transform: `translate(${x},${y}) scale(${s})` });
    el("circle", { cx: 0, cy: -52, r: 24, fill: "#fad6b6", stroke: "#0d0d0d", "stroke-width": 5 }, g);
    el("circle", { cx: -8, cy: -56, r: 3.5, fill: "#0d0d0d" }, g);
    el("circle", { cx: 8, cy: -56, r: 3.5, fill: "#0d0d0d" }, g);
    if (expr === "smile") el("path", { d: "M -9 -44 Q 0 -36 9 -44", fill: "none", stroke: "#0d0d0d", "stroke-width": 4, "stroke-linecap": "round" }, g);
    else if (expr === "sad") el("path", { d: "M -9 -38 Q 0 -46 9 -38", fill: "none", stroke: "#0d0d0d", "stroke-width": 4, "stroke-linecap": "round" }, g);
    else el("line", { x1: -8, y1: -42, x2: 8, y2: -42, stroke: "#0d0d0d", "stroke-width": 4, "stroke-linecap": "round" }, g);
    el("path", { d: "M 0 -28 L 0 22 M 0 -12 L -26 -2 M 0 -12 L 26 -2 M 0 22 L -18 52 M 0 22 L 18 52", fill: "none", stroke: "#0d0d0d", "stroke-width": 5.5, "stroke-linecap": "round" }, g);
    return g;
  }

  function buildPercentCoin(x = 0, y = 0, r = 38, label = "%", fill = "#e88641") {
    const g = el("g", { transform: `translate(${x},${y})` });
    el("circle", { cx: 0, cy: 0, r, fill, stroke: "#0d0d0d", "stroke-width": 6 }, g);
    txt(label, { x: 0, y: r * 0.34, "text-anchor": "middle", "font-size": Math.round(r * 0.85), fill: "#ffffff", class: "hand" }, g);
    return g;
  }

  function buildHighlighterPen(id) {
    const g = el("g", { id, opacity: 0 });
    el("path", { d: "M 0 0 L 16 -10 L 58 -92 L 36 -104 L -6 -22 Z", fill: "#1e293b", stroke: "#0d0d0d", "stroke-width": 4.5, "stroke-linejoin": "round" }, g);
    const nib = el("path", { d: "M 2 -2 L 16 -10 L 34 -46 L 14 -56 L -4 -20 Z", fill: "#34e8f5", stroke: "#0d0d0d", "stroke-width": 3.5, "stroke-linejoin": "round" }, g);
    return { g, nib };
  }

  function buildChalkboardScene(svgEl, hostId, line1, line2, idPrefix) {
    const defs = svgEl.querySelector("defs") || el("defs", {}, svgEl);
    const cp1 = el("clipPath", { id: `${idPrefix}-cp1` }, defs);
    const r1 = el("rect", { x: 790, y: 230, width: 0, height: 150 }, cp1);
    const cp2 = el("clipPath", { id: `${idPrefix}-cp2` }, defs);
    const r2 = el("rect", { x: 790, y: 380, width: 0, height: 180 }, cp2);

    const boardWrap = el("g", { transform: "translate(1280, 440)" }, svgEl);
    const bInner = el("g", { transform: "translate(-1280, -440)" }, boardWrap);
    el("path", { d: "M 738 118 L 1806 124 L 1812 764 L 744 774 Z", fill: "#72533e", stroke: "#0d0d0d", "stroke-width": 15, "stroke-linejoin": "round" }, bInner);
    el("path", { d: "M 806 184 L 1740 190 L 1744 698 L 810 706 Z", fill: "#306e3e", stroke: "#0d0d0d", "stroke-width": 12, "stroke-linejoin": "round" }, bInner);
    el("rect", { x: 1120, y: 696, width: 120, height: 18, rx: 5, fill: "#f4f7f2", stroke: "#0d0d0d", "stroke-width": 4 }, bInner);
    const t1 = txt(line1, { x: 1275, y: 388, "text-anchor": "middle", "font-size": 74, fill: "#f4f7f2", class: "hand", "clip-path": `url(#${idPrefix}-cp1)` }, bInner);
    const t2 = txt(line2, { x: 1275, y: 494, "text-anchor": "middle", "font-size": 74, fill: "#f4f7f2", class: "hand", "clip-path": `url(#${idPrefix}-cp2)` }, bInner);

    const dustG = el("g", {}, bInner);
    const dustSpecs = [
      [1010, 412, -26, 22], [1180, 418, 12, 26], [1370, 410, 28, 22],
      [1060, 514, -20, 26], [1280, 512, 18, 24], [1460, 516, 30, 18]
    ].map(([x, y, dx, dy], idx) => ({
      c: el("circle", { cx: x, cy: y, r: 5, fill: "#f4f7f2", opacity: 0 }, dustG),
      x, y, dx, dy, delay: idx < 3 ? 0.30 + idx * 0.12 : 0.80 + (idx - 3) * 0.12
    }));

    const hostG = el("g", { id: hostId, transform: "translate(425, 485)" }, svgEl);
    const host = createLivingHost(hostG, { pointer: "right", scale: 0.96 });

    return {
      update(t, t0) {
        const dt = t - t0;
        const bPop = springPop(t, t0, 0.34);
        boardWrap.setAttribute("transform", `translate(1280, 440) scale(${lerp(0.92, 1.0, bPop).toFixed(4)})`);
        r1.setAttribute("width", (eo(seg(dt, 0.18, 0.72)) * 980).toFixed(1));
        r2.setAttribute("width", (eo(seg(dt, 0.70, 1.25)) * 980).toFixed(1));
        for (const d of dustSpecs) {
          const u = seg(dt, d.delay, d.delay + 0.45);
          d.c.setAttribute("opacity", (u > 0 && u < 1 ? Math.sin(u * Math.PI) * 0.7 : 0).toFixed(2));
          d.c.setAttribute("cx", (d.x + d.dx * u).toFixed(1));
          d.c.setAttribute("cy", (d.y + d.dy * u).toFixed(1));
        }
        const tap1 = Math.exp(-Math.pow((dt - 0.42) / 0.11, 2)) * -14;
        const tap2 = Math.exp(-Math.pow((dt - 0.95) / 0.11, 2)) * -16;
        const smirk = dt >= 1.50;
        host.update(t, {
          expr: smirk ? "smirk" : "smile",
          headTilt: smirk ? 6 : -3 + (tap1 + tap2) * 0.25,
          armAngle: tap1 + tap2,
          gazeX: smirk ? 4 : 8,
          gazeY: -3
        });
      }
    };
  }

  /* =========================================================================
     REAL FRED ANIMATED SVG LINE CHART (Zero Layout Reflow in render(t)!)
     ========================================================================= */
  function createFredChart(svgParent, opts) {
    const {
      x = 170, y = 210, w = 1180, h = 640,
      title = "", subtitle = "", source = "Source: Federal Reserve Bank of St. Louis (FRED)",
      series = [], // [{ data: [[date,val],...], color: "#1d6fb8", strokeWidth: 7 }]
      yMin, yMax, yTicks = [], yFmt = (v) => `${v}%`,
      xLabels = [], // [{ idxFrac: 0..1, text: "2020" }]
      refLines = [], // [{ val: 2.0, color: "#48a54e", label: "2.0% Fed Target", dash: "12 10" }]
    } = opts;

    const root = el("g", {}, svgParent);
    const cam = el("g", {}, root);

    if (title) txt(title, { x, y: y - 78, "font-size": 44, "font-weight": 800, fill: "#111827", class: "ui" }, cam);
    if (subtitle) txt(subtitle, { x, y: y - 34, "font-size": 24, fill: "#64748b", class: "ui" }, cam);

    const mapY = (v) => y + h - ((v - yMin) / Math.max(1e-6, yMax - yMin)) * h;

    // Gridlines + Y labels
    for (const tv of yTicks) {
      const gy = mapY(tv);
      el("line", { x1: x, y1: gy, x2: x + w, y2: gy, stroke: "#e5e9ed", "stroke-width": 2 }, cam);
      txt(yFmt(tv), { x: x - 18, y: gy + 8, "text-anchor": "end", "font-size": 22, fill: "#64748b", class: "ui" }, cam);
    }
    el("line", { x1: x, y1: y + h, x2: x + w, y2: y + h, stroke: "#94a3b8", "stroke-width": 3 }, cam);

    // X labels
    for (const xl of xLabels) {
      txt(xl.text, { x: x + xl.idxFrac * w, y: y + h + 38, "text-anchor": "middle", "font-size": 22, fill: "#64748b", class: "ui" }, cam);
    }

    // Optional reference lines (hidden until revealed via refProgress)
    const refNodes = refLines.map((rl) => {
      const ry = mapY(rl.val);
      const dyLbl = rl.labelBelow ? 34 : -14;
      const lx = rl.labelLeft ? (x + 14) : (x + w - 10);
      const anchor = rl.labelLeft ? "start" : "end";
      const line = el("line", {
        x1: x, y1: ry, x2: x, y2: ry,
        stroke: rl.color || "#dc1e22", "stroke-width": 4.5, "stroke-dasharray": rl.dash || "14 10", opacity: 0
      }, cam);
      const lblG = el("g", { transform: `translate(${lx}, ${ry + dyLbl}) scale(0)` }, cam);
      txt(rl.label, { x: 0, y: 0, "text-anchor": anchor, "font-size": 28, fill: rl.color || "#dc1e22", class: "hand" }, lblG);
      return { line, lblG, ry, dyLbl, lx, x1: x, x2: x + w };
    });

    // Series curves + pre-sampled points
    const lines = series.map((s) => {
      const pts = s.data.map((pt, i) => [
        x + (i / Math.max(1, s.data.length - 1)) * w,
        mapY(pt[1])
      ]);
      const dStr = pts.map((p, i) => `${i === 0 ? "M" : "L"} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" ");
      const path = el("path", {
        d: dStr, fill: "none", stroke: s.color || "#1d6fb8",
        "stroke-width": s.strokeWidth || 7.5, "stroke-linecap": "round", "stroke-linejoin": "round"
      }, cam);
      const totalLen = path.getTotalLength();
      path.setAttribute("stroke-dasharray", totalLen.toFixed(1));
      path.setAttribute("stroke-dashoffset", totalLen.toFixed(1));
      const SAMPLES = 220;
      const sampled = [];
      for (let i = 0; i <= SAMPLES; i++) {
        const p = path.getPointAtLength((i / SAMPLES) * totalLen);
        sampled.push([p.x, p.y]);
      }
      const dot = el("circle", { cx: sampled[0][0], cy: sampled[0][1], r: 10, fill: s.dotColor || s.color || "#dc1e22", stroke: "#ffffff", "stroke-width": 3, opacity: 0 }, cam);
      return { path, totalLen, sampled, SAMPLES, dot, endPt: pts[pts.length - 1] };
    });

    if (source) txt(source, { x, y: y + h + 84, "font-size": 19, fill: "#94a3b8", class: "ui" }, cam);

    return {
      root, cam, lines, refNodes, mapY,
      update(pList, t, { zoom = 1.0, refProgs = [] } = {}) {
        const cx = x + w * 0.5, cy = y + h * 0.5;
        cam.setAttribute("transform", `translate(${cx.toFixed(1)},${cy.toFixed(1)}) scale(${zoom.toFixed(4)}) translate(${(-cx).toFixed(1)},${(-cy).toFixed(1)})`);
        lines.forEach((ln, idx) => {
          const p = clamp(Array.isArray(pList) ? (pList[idx] ?? 0) : pList);
          ln.path.setAttribute("stroke-dashoffset", ((1 - p) * ln.totalLen).toFixed(1));
          ln.path.setAttribute("opacity", p > 0.001 ? "1" : "0");
          const fi = p * ln.SAMPLES;
          const i0 = Math.min(ln.SAMPLES - 1, Math.floor(fi));
          const fr = fi - i0;
          const dx = lerp(ln.sampled[i0][0], ln.sampled[i0 + 1][0], fr);
          const dy = lerp(ln.sampled[i0][1], ln.sampled[i0 + 1][1], fr);
          ln.dot.setAttribute("opacity", p > 0.01 ? "1" : "0");
          ln.dot.setAttribute("cx", dx.toFixed(1));
          ln.dot.setAttribute("cy", dy.toFixed(1));
          ln.dot.setAttribute("r", (10 + Math.sin(t * 14) * 2).toFixed(1));
        });
        refNodes.forEach((rn, idx) => {
          const rp = clamp(refProgs[idx] ?? 0);
          rn.line.setAttribute("opacity", rp > 0.01 ? "1" : "0");
          rn.line.setAttribute("x2", lerp(rn.x1, rn.x2, rp).toFixed(1));
          const sp = rp > 0.05 ? clamp((rp - 0.05) * 2.5, 0, 1) : 0;
          rn.lblG.setAttribute("transform", `translate(${rn.lx}, ${rn.ry + rn.dyLbl}) scale(${sp.toFixed(3)})`);
        });
      }
    };
  }

  function registerPageContract(DUR, renderFn) {
    window.DUR = DUR;
    window.EV = [];
    window.render = renderFn;
    window.renderAt = renderFn;
    window.TEXTS = function (t) {
      renderFn(t);
      const out = [];
      const active = document.querySelector(".scene.active");
      if (!active) return out;
      active.querySelectorAll("text[data-qc], .tbl-brand").forEach((node, i) => {
        const st = getComputedStyle(node);
        const op = parseFloat(node.getAttribute("opacity") ?? st.opacity ?? "1");
        if (op < 0.15 || st.display === "none") return;
        const r = node.getBoundingClientRect();
        if (r.width < 2 || r.height < 2 || r.right <= 0 || r.bottom <= 0) return;
        // Skip scrolled items intentionally clipped above an overflow:hidden viewport
        const vp = node.closest(".doc-viewport, .tbl-viewport");
        if (vp) {
          const vr = vp.getBoundingClientRect();
          if (r.bottom <= vr.top + 48 || r.top >= vr.bottom) return;
        }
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
    renderFn(params.has("t") ? parseFloat(params.get("t")) : 0);
    window.READY = true;
    document.body.dataset.ready = "1";
  }

  window.CF = {
    SVG_NS, clamp, lerp, seg, eo, eio, step8, springPop, dropBounce, shakeXY,
    el, txt, createLivingHost, buildFedBuilding, buildTreasuryBond, buildHouse,
    buildCreditCard, buildMoneyBag, buildDollarBill, buildBuilding, buildMiniStickman,
    buildPercentCoin, buildHighlighterPen, buildChalkboardScene, createFredChart,
    registerPageContract
  };
})();
