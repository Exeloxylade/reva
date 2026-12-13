/* cartoon_gags.js — Bespoke Animated SVG Physical Comedy Props & Cartoon Machines
   for "Beneath CoreWeave's Downfall: Nvidia's $118B Hidden Debt" (Fun Rebuild v2).
   Zero heavy filters; <0.4ms/frame deterministic render(t) animation on 1920x1080! */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, u) => a + (b - a) * clamp(u, 0, 1);
  const eo = (u) => 1 - Math.pow(1 - clamp(u), 3);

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

  /* 1. COREWEAVE STOCK FREEFALL ROLLERCOASTER */
  function createRollercoasterCrash(svg, { x = 140, y = 260 } = {}) {
    const root = el("g", { transform: `translate(${x}, ${y})` }, svg);
    // Support struts
    const xs = [80, 240, 400, 560, 720, 880, 1020];
    const ys = [120, 130, 185, 290, 410, 495, 535];
    xs.forEach((sx, i) => {
      el("line", { x1: sx, y1: ys[i], x2: sx, y2: 580, stroke: "#cbd5e1", "stroke-width": 7 }, root);
      if (i > 0) el("line", { x1: xs[i - 1], y1: 580, x2: sx, y2: ys[i], stroke: "#e2e8f0", "stroke-width": 3 }, root);
    });
    el("line", { x1: 20, y1: 580, x2: 1100, y2: 580, stroke: "#111215", "stroke-width": 6, "stroke-linecap": "round" }, root);
    // Track rails
    const pathD = "M 30 120 C 220 115, 340 125, 480 235 C 620 345, 760 475, 1060 545";
    el("path", { d: pathD, fill: "none", stroke: "#111215", "stroke-width": 16, "stroke-linecap": "round" }, root);
    el("path", { d: pathD, fill: "none", stroke: "#dc2626", "stroke-width": 8, "stroke-linecap": "round" }, root);
    // Animated coaster car
    const car = el("g", {}, root);
    el("rect", { x: -70, y: -56, width: 140, height: 50, rx: 14, fill: "#dc2626", stroke: "#111215", "stroke-width": 6 }, car);
    txt("CRWV", { x: 0, y: -23, "text-anchor": "middle", "font-size": 24, "font-weight": 900, fill: "#ffffff", class: "mono" }, car);
    el("circle", { cx: -42, cy: -2, r: 14, fill: "#111215" }, car);
    el("circle", { cx: 42, cy: -2, r: 14, fill: "#111215" }, car);
    // Tiny screaming stick-head passenger inside car!
    el("circle", { cx: 0, cy: -84, r: 24, fill: "#ffffff", stroke: "#111215", "stroke-width": 5 }, car);
    el("circle", { cx: -8, cy: -88, r: 3.5, fill: "#111215" }, car);
    el("circle", { cx: 8, cy: -88, r: 3.5, fill: "#111215" }, car);
    el("ellipse", { cx: 0, cy: -74, rx: 7, ry: 9, fill: "#dc2626", stroke: "#111215", "stroke-width": 2.5 }, car);
    const armL = el("line", { x1: -20, y1: -66, x2: -46, y2: -110, stroke: "#111215", "stroke-width": 5, "stroke-linecap": "round" }, car);
    const armR = el("line", { x1: 20, y1: -66, x2: 46, y2: -110, stroke: "#111215", "stroke-width": 5, "stroke-linecap": "round" }, car);
    // Flying bills trailing behind
    const bills = [0, 1, 2, 3, 4].map((i) => {
      const b = el("g", { opacity: 0 }, root);
      el("rect", { x: -24, y: -12, width: 48, height: 24, rx: 4, fill: "#22c55e", stroke: "#111215", "stroke-width": 3 }, b);
      txt("$", { x: 0, y: 6, "text-anchor": "middle", "font-size": 17, "font-weight": 900, fill: "#ffffff", class: "mono" }, b);
      return { g: b, idx: i };
    });

    const trackPts = [[60, 120, 2], [220, 125, 10], [380, 175, 28], [540, 280, 38], [720, 415, 36], [900, 505, 22], [1020, 535, 10]];
    return {
      root,
      update(p, t) {
        const u = clamp(p);
        const fi = u * (trackPts.length - 1);
        const i0 = Math.min(trackPts.length - 2, Math.floor(fi));
        const fr = fi - i0;
        const cx = lerp(trackPts[i0][0], trackPts[i0 + 1][0], fr);
        const cy = lerp(trackPts[i0][1], trackPts[i0 + 1][1], fr);
        const ang = lerp(trackPts[i0][2], trackPts[i0 + 1][2], fr) + Math.sin(t * 24) * 2.5;
        car.setAttribute("transform", `translate(${cx.toFixed(1)}, ${cy.toFixed(1)}) rotate(${ang.toFixed(1)})`);
        const flail = Math.sin(t * 26) * 14;
        armL.setAttribute("y2", (-110 + flail).toFixed(1));
        armR.setAttribute("y2", (-110 - flail).toFixed(1));
        bills.forEach((b) => {
          const ph = (t * 1.4 + b.idx * 0.21) % 1;
          const bx = cx - 50 - ph * 220;
          const by = cy - 60 - Math.sin(ph * Math.PI) * 90 + b.idx * 12;
          b.g.setAttribute("opacity", u > 0.08 ? (1 - ph).toFixed(2) : "0");
          b.g.setAttribute("transform", `translate(${bx.toFixed(1)}, ${by.toFixed(1)}) rotate(${(ph * 180 - 40).toFixed(0)})`);
        });
      }
    };
  }

  /* 2. PAYCHECK-VS-INTEREST WOODCHIPPER MACHINE */
  function createMoneyWoodchipper(svg, { cx = 960, cy = 580 } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    // Floor
    el("line", { x1: -540, y1: 245, x2: 540, y2: 245, stroke: "#111215", "stroke-width": 6, "stroke-linecap": "round" }, root);
    const body = el("g", {}, root);
    // Hopper funnel on left-top
    el("polygon", { points: "-270,-190 -70,-190 -110,-60 -230,-60", fill: "#334155", stroke: "#111215", "stroke-width": 6, "stroke-linejoin": "round" }, body);
    // Output chute on right
    el("polygon", { points: "110,-90 300,-165 320,-75 110,15", fill: "#b91c1c", stroke: "#111215", "stroke-width": 6, "stroke-linejoin": "round" }, body);
    // Main crimson shredder box
    el("rect", { x: -240, y: -70, width: 380, height: 260, rx: 18, fill: "#dc2626", stroke: "#111215", "stroke-width": 7 }, body);
    el("rect", { x: -215, y: -44, width: 330, height: 74, rx: 8, fill: "#111215" }, body);
    txt("INTEREST WOODCHIPPER", { x: -50, y: 3, "text-anchor": "middle", "font-size": 25, "font-weight": 900, fill: "#f5e042", class: "mono", "data-qc": "1" }, body);
    txt("$846M / QUARTER", { x: -50, y: 120, "text-anchor": "middle", "font-size": 36, "font-weight": 900, fill: "#ffffff", class: "ui", "data-qc": "1" }, body);
    // Spinning gears
    const g1 = el("g", { transform: "translate(-165, 165)" }, body);
    const g2 = el("g", { transform: "translate(65, 165)" }, body);
    [g1, g2].forEach((gg) => {
      el("circle", { cx: 0, cy: 0, r: 42, fill: "#475569", stroke: "#111215", "stroke-width": 6 }, gg);
      el("line", { x1: -32, y1: 0, x2: 32, y2: 0, stroke: "#f8fafc", "stroke-width": 6 }, gg);
      el("line", { x1: 0, y1: -32, x2: 0, y2: 32, stroke: "#f8fafc", "stroke-width": 6 }, gg);
      el("circle", { cx: 0, cy: 0, r: 12, fill: "#f5e042", stroke: "#111215", "stroke-width": 4 }, gg);
    });
    // Wheels under machine
    el("circle", { cx: -155, cy: 215, r: 30, fill: "#111215" }, body);
    el("circle", { cx: 65, cy: 215, r: 30, fill: "#111215" }, body);

    // Green profit bills diving into hopper
    const inBills = [0, 1, 2, 3].map((i) => {
      const g = el("g", {}, root);
      el("rect", { x: -46, y: -22, width: 92, height: 44, rx: 6, fill: "#16a34a", stroke: "#111215", "stroke-width": 4 }, g);
      txt("$207M", { x: 0, y: 8, "text-anchor": "middle", "font-size": 21, "font-weight": 900, fill: "#ffffff", class: "mono" }, g);
      return { g, i };
    });
    // Confetti shreds blasting out right chute
    const shreds = Array.from({ length: 14 }, (_, i) => {
      const col = i % 3 === 0 ? "#dc2626" : (i % 3 === 1 ? "#fca5a5" : "#86efac");
      const r = el("rect", { x: -12, y: -5, width: 24, height: 10, rx: 2, fill: col, stroke: "#111215", "stroke-width": 2 }, root);
      return { r, i };
    });

    return {
      root,
      update(t, active = 1) {
        const rumble = active * Math.sin(t * 24) * 0.9;
        body.setAttribute("transform", `translate(0, ${rumble.toFixed(1)})`);
        const ang = (t * 280 * active) % 360;
        g1.setAttribute("transform", `translate(-165, 165) rotate(${ang.toFixed(0)})`);
        g2.setAttribute("transform", `translate(65, 165) rotate(${(-ang).toFixed(0)})`);
        inBills.forEach((b) => {
          const ph = (t * 1.15 + b.i * 0.25) % 1;
          const bx = lerp(-400, -170, ph);
          const by = lerp(-310, -135, ph) - Math.sin(ph * Math.PI) * 55;
          b.g.setAttribute("opacity", active > 0.1 ? (ph < 0.88 ? "1" : ((1 - ph) / 0.12).toFixed(2)) : "0");
          b.g.setAttribute("transform", `translate(${bx.toFixed(1)}, ${by.toFixed(1)}) rotate(${lerp(-18, 42, ph).toFixed(0)})`);
        });
        shreds.forEach((s) => {
          const ph = (t * 1.9 + s.i * 0.13) % 1;
          const sx = lerp(300, 680 + (s.i % 4) * 45, ph);
          const sy = lerp(-120, 170, ph) - Math.sin(ph * Math.PI) * (95 + (s.i % 3) * 35);
          s.r.setAttribute("opacity", active > 0.1 ? (1 - ph * 0.85).toFixed(2) : "0");
          s.r.setAttribute("transform", `translate(${sx.toFixed(1)}, ${sy.toFixed(1)}) rotate(${(ph * 420 + s.i * 40).toFixed(0)})`);
        });
      }
    };
  }

  /* 3. DEBT BALLOON CRUSHING CAMPING CHAIR ($66B on $4B EQUITY) */
  function createDebtBalloon(svg, { cx = 960, cy = 620 } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    el("line", { x1: -420, y1: 230, x2: 420, y2: 230, stroke: "#111215", "stroke-width": 6 }, root);
    // Tiny creaking camping chair ($4.0B Equity)
    const chair = el("g", { transform: "translate(0, 160)" }, root);
    el("line", { x1: -70, y1: 70, x2: 70, y2: -15, stroke: "#15803d", "stroke-width": 10, "stroke-linecap": "round" }, chair);
    el("line", { x1: 70, y1: 70, x2: -70, y2: -15, stroke: "#15803d", "stroke-width": 10, "stroke-linecap": "round" }, chair);
    el("rect", { x: -95, y: -26, width: 190, height: 22, rx: 6, fill: "#16a34a", stroke: "#111215", "stroke-width": 4 }, chair);
    txt("$4.0B EQUITY CHAIR", { x: 0, y: 112, "text-anchor": "middle", "font-size": 24, "font-weight": 900, fill: "#15803d", class: "mono", "data-qc": "1" }, chair);
    // Giant inflating crimson debt boulder/balloon
    const bal = el("g", { transform: "translate(0, 20)" }, root);
    el("ellipse", { cx: 0, cy: -130, rx: 245, ry: 205, fill: "#dc2626", stroke: "#111215", "stroke-width": 8 }, bal);
    el("ellipse", { cx: -78, cy: -210, rx: 52, ry: 26, fill: "rgba(255,255,255,0.22)", transform: "rotate(-22, -78, -210)" }, bal);
    const valTxt = txt("$10.6B", { x: 0, y: -112, "text-anchor": "middle", "font-size": 92, "font-weight": 900, fill: "#ffffff", class: "ui", "data-qc": "1" }, bal);
    txt("TOTAL DEBT & LEASES", { x: 0, y: -56, "text-anchor": "middle", "font-size": 24, "font-weight": 900, fill: "#fef08a", class: "mono" }, bal);

    return {
      root,
      update(p, t) {
        const u = eo(clamp(p));
        const sc = lerp(0.36, 1.16, u) + (u > 0.85 ? Math.sin(t * 28) * 0.025 : 0);
        const squashY = lerp(1.0, 0.72, u);
        const squashX = lerp(1.0, 1.24, u);
        chair.setAttribute("transform", `translate(0, ${(160 + u * 22).toFixed(1)}) scale(${squashX.toFixed(3)}, ${squashY.toFixed(3)})`);
        bal.setAttribute("transform", `translate(0, ${(135 - sc * 35).toFixed(1)}) scale(${sc.toFixed(3)})`);
        valTxt.textContent = `$${lerp(10.6, 66.2, u).toFixed(1)}B`;
      }
    };
  }

  /* 4. GIANT TIPPING BALANCE SCALE ($105.5B REPORTED VS $118.0B ANVIL) */
  function createBalanceScaleAnvil(svg, { cx = 960, cy = 590 } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    // Fulcrum triangle
    el("polygon", { points: "-70,220 70,220 0,60", fill: "#111215" }, root);
    el("circle", { cx: 0, cy: 62, r: 16, fill: "#f5e042", stroke: "#111215", "stroke-width": 5 }, root);
    const beam = el("g", { transform: "translate(0, 62)" }, root);
    el("rect", { x: -460, y: -12, width: 920, height: 24, rx: 8, fill: "#334155", stroke: "#111215", "stroke-width": 5 }, beam);
    // Left pan: Reported Liabilities ($105.5B)
    const leftPan = el("g", { transform: "translate(-380, -12)" }, beam);
    el("rect", { x: -145, y: -135, width: 290, height: 135, rx: 12, fill: "#e2e8f0", stroke: "#111215", "stroke-width": 6 }, leftPan);
    txt("$105.5B", { x: 0, y: -62, "text-anchor": "middle", "font-size": 52, "font-weight": 900, fill: "#111215", class: "ui", "data-qc": "1" }, leftPan);
    txt("ALL REPORTED DEBT", { x: 0, y: -22, "text-anchor": "middle", "font-size": 19, "font-weight": 800, fill: "#475569", class: "mono" }, leftPan);
    // Right pan: Massive Crimson Note 10 Anvil ($118.0B)
    const rightAnvil = el("g", { transform: "translate(380, -280)", opacity: 0 }, beam);
    el("path", { d: "M -175 -165 L 175 -165 L 145 -90 L 185 -15 L -185 -15 L -145 -90 Z", fill: "#dc2626", stroke: "#111215", "stroke-width": 7, "stroke-linejoin": "round" }, rightAnvil);
    txt("$118.0B", { x: 0, y: -92, "text-anchor": "middle", "font-size": 62, "font-weight": 900, fill: "#ffffff", class: "ui", "data-qc": "1" }, rightAnvil);
    txt("NOTE 10 FOOTNOTE", { x: 0, y: -42, "text-anchor": "middle", "font-size": 21, "font-weight": 900, fill: "#fef08a", class: "mono" }, rightAnvil);

    return {
      root,
      update(dropP, t) {
        const d = eo(clamp(dropP));
        const ay = lerp(-260, -12, d);
        rightAnvil.setAttribute("opacity", clamp(dropP * 5).toFixed(2));
        rightAnvil.setAttribute("transform", `translate(380, ${ay.toFixed(1)})`);
        const hit = clamp((dropP - 0.65) / 0.35);
        const tilt = lerp(-12, 18, eo(hit)) + (hit > 0.9 ? Math.sin(t * 14) * Math.exp(-(hit - 0.9) * 15) * 4 : 0);
        beam.setAttribute("transform", `translate(0, 62) rotate(${tilt.toFixed(2)})`);
      }
    };
  }

  /* 5. CARDBOARD BOX VIE + GIANT SIGNED CHECKBOOK */
  function createCardboardBoxVIE(svg, { cx = 960, cy = 580 } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    el("line", { x1: -620, y1: 265, x2: 620, y2: 265, stroke: "#111215", "stroke-width": 6 }, root);
    // Dynamite bundle peeking inside box
    const dyn = el("g", { transform: "translate(-180, -80)" }, root);
    [-60, -20, 20, 60].forEach((dx) => {
      el("rect", { x: dx - 18, y: -155, width: 34, height: 155, rx: 6, fill: "#dc2626", stroke: "#111215", "stroke-width": 4.5 }, dyn);
    });
    el("rect", { x: -84, y: -96, width: 168, height: 34, rx: 4, fill: "#111215" }, dyn);
    txt("$118B DEBT", { x: 0, y: -71, "text-anchor": "middle", "font-size": 22, "font-weight": 900, fill: "#f5e042", class: "mono", "data-qc": "1" }, dyn);
    // Spark on fuse
    el("path", { d: "M 0 -155 Q 15 -210 55 -205", fill: "none", stroke: "#111215", "stroke-width": 5 }, dyn);
    const spark = el("circle", { cx: 56, cy: -205, r: 16, fill: "#facc15", stroke: "#dc2626", "stroke-width": 5 }, dyn);
    // Cardboard Box
    const box = el("g", { transform: "translate(-180, 95)" }, root);
    el("rect", { x: -240, y: -165, width: 480, height: 330, rx: 10, fill: "#d99b52", stroke: "#111215", "stroke-width": 7 }, box);
    el("rect", { x: -252, y: -180, width: 504, height: 42, rx: 6, fill: "#e6b373", stroke: "#111215", "stroke-width": 6 }, box);
    // Packing tape stripe
    const tape = el("rect", { x: -245, y: -162, width: 0, height: 22, fill: "#fef08a", opacity: 0.9 }, box);
    // Big stamped label
    el("rect", { x: -195, y: -85, width: 390, height: 195, rx: 8, fill: "#ffffff", stroke: "#111215", "stroke-width": 5, transform: "rotate(-3)" }, box);
    txt("DAVE'S VIE BOX", { x: 0, y: -22, "text-anchor": "middle", "font-size": 36, "font-weight": 900, fill: "#111215", class: "ui", transform: "rotate(-3)", "data-qc": "1" }, box);
    txt("TOTALLY NOT MINE!", { x: 0, y: 36, "text-anchor": "middle", "font-size": 30, "font-weight": 900, fill: "#dc2626", class: "mono", transform: "rotate(-3)", "data-qc": "1" }, box);
    txt("(Not Primary Beneficiary)", { x: 0, y: 80, "text-anchor": "middle", "font-size": 20, "font-weight": 800, fill: "#475569", class: "ui", transform: "rotate(-3)" }, box);

    // Giant Signed Blank Checkbook held outside on right!
    const chk = el("g", { transform: "translate(380, 40)", opacity: 0 }, root);
    el("rect", { x: -200, y: -105, width: 400, height: 210, rx: 12, fill: "#f0fdf4", stroke: "#15803d", "stroke-width": 6 }, chk);
    txt("NVIDIA BLANK CHECKBOOK", { x: 0, y: -56, "text-anchor": "middle", "font-size": 22, "font-weight": 900, fill: "#15803d", class: "mono" }, chk);
    txt("PAY TO: LANDLORDS", { x: -170, y: -8, "font-size": 21, "font-weight": 800, fill: "#111215", class: "mono" }, chk);
    txt("$118,000,000,000", { x: 0, y: 52, "text-anchor": "middle", "font-size": 38, "font-weight": 900, fill: "#dc2626", class: "mono", "data-qc": "1" }, chk);
    txt("SIGNED: CO-SIGNER", { x: 170, y: 88, "text-anchor": "end", "font-size": 19, "font-weight": 800, fill: "#15803d", class: "hand" }, chk);

    return {
      root,
      update(shoveP, chkP, t) {
        const sp = eo(clamp(shoveP));
        dyn.setAttribute("transform", `translate(-180, ${lerp(-185, -30, sp).toFixed(1)})`);
        tape.setAttribute("width", (eo(clamp((shoveP - 0.5) * 2)) * 490).toFixed(1));
        spark.setAttribute("r", (13 + Math.sin(t * 36) * 5).toFixed(1));
        const cp = eo(clamp(chkP));
        chk.setAttribute("opacity", cp.toFixed(2));
        chk.setAttribute("transform", `translate(${lerp(470, 380, cp).toFixed(1)}, ${(40 + Math.sin(t * 3.5) * 6).toFixed(1)}) rotate(${(Math.sin(t * 2.4) * 2.5).toFixed(1)})`);
      }
    };
  }

  /* 6. LEVEL 3 EXCEL MAGIC CONVERTER MACHINE (-$118B -> +$450M GOLD BAR!) */
  function createExcelMagicMachine(svg, { cx = 960, cy = 560 } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    el("line", { x1: -660, y1: 260, x2: 660, y2: 260, stroke: "#111215", "stroke-width": 6 }, root);
    const mach = el("g", {}, root);
    // Input funnel left
    el("polygon", { points: "-420,-130 -180,-70 -180,60 -420,120", fill: "#b91c1c", stroke: "#111215", "stroke-width": 6, "stroke-linejoin": "round" }, mach);
    // Output chute right
    el("polygon", { points: "180,-60 400,-95 400,85 180,55", fill: "#15803d", stroke: "#111215", "stroke-width": 6, "stroke-linejoin": "round" }, mach);
    // Center green Excel Magic Box
    el("rect", { x: -200, y: -155, width: 400, height: 340, rx: 22, fill: "#166534", stroke: "#111215", "stroke-width": 8 }, mach);
    el("rect", { x: -165, y: -120, width: 330, height: 85, rx: 10, fill: "#0f172a" }, mach);
    txt("LEVEL 3 EXCEL", { x: 0, y: -66, "text-anchor": "middle", "font-size": 36, "font-weight": 900, fill: "#4ade80", class: "mono", "data-qc": "1" }, mach);
    txt("MAGIC CONVERTER", { x: 0, y: 145, "text-anchor": "middle", "font-size": 24, "font-weight": 900, fill: "#fef08a", class: "mono" }, mach);
    // Spinning gears inside window
    const gw1 = el("g", { transform: "translate(-68, 42)" }, mach);
    const gw2 = el("g", { transform: "translate(68, 42)" }, mach);
    [gw1, gw2].forEach((g) => {
      el("circle", { cx: 0, cy: 0, r: 44, fill: "#facc15", stroke: "#111215", "stroke-width": 5 }, g);
      el("line", { x1: -34, y1: 0, x2: 34, y2: 0, stroke: "#111215", "stroke-width": 6 }, g);
      el("line", { x1: 0, y1: -34, x2: 0, y2: 34, stroke: "#111215", "stroke-width": 6 }, g);
    });
    // Left flying -$118B bomb going in
    const inDebt = el("g", {}, root);
    el("rect", { x: -115, y: -52, width: 230, height: 104, rx: 12, fill: "#dc2626", stroke: "#111215", "stroke-width": 6 }, inDebt);
    txt("-$118B", { x: 0, y: 16, "text-anchor": "middle", "font-size": 52, "font-weight": 900, fill: "#ffffff", class: "ui", "data-qc": "1" }, inDebt);
    // Right popping +$450M glowing gold bar coming out!
    const outGold = el("g", { opacity: 0 }, root);
    el("polygon", { points: "-135,55 -105,-55 105,-55 135,55", fill: "#facc15", stroke: "#111215", "stroke-width": 7, "stroke-linejoin": "round" }, outGold);
    txt("+$450M", { x: 0, y: 12, "text-anchor": "middle", "font-size": 48, "font-weight": 900, fill: "#111215", class: "ui", "data-qc": "1" }, outGold);
    txt("ASSET!!", { x: 0, y: 95, "text-anchor": "middle", "font-size": 34, "font-weight": 900, fill: "#15803d", class: "mono", "data-qc": "1" }, outGold);

    return {
      root,
      update(p, t) {
        const rumble = Math.sin(t * 50) * (p > 0.15 && p < 0.85 ? 4 : 1);
        mach.setAttribute("transform", `translate(${(rumble * 0.6).toFixed(1)}, ${rumble.toFixed(1)})`);
        const ang = (t * 260) % 360;
        gw1.setAttribute("transform", `translate(-68, 42) rotate(${ang.toFixed(0)})`);
        gw2.setAttribute("transform", `translate(68, 42) rotate(${(-ang).toFixed(0)})`);
        const inU = eo(clamp(p / 0.45));
        inDebt.setAttribute("transform", `translate(${lerp(-650, -320, inU).toFixed(1)}, ${(Math.sin(t * 6) * 5).toFixed(1)}) scale(${lerp(1.0, 0.78, inU).toFixed(3)})`);
        const outU = eo(clamp((p - 0.48) / 0.40));
        outGold.setAttribute("opacity", outU.toFixed(2));
        outGold.setAttribute("transform", `translate(${lerp(280, 560, outU).toFixed(1)}, ${(-10 + Math.sin(t * 4.5) * 8).toFixed(1)}) scale(${lerp(0.3, 1.08, outU).toFixed(3)})`);
      }
    };
  }

  /* 7. CIRCULAR AI GPU PAWNSHOP CONVEYOR BELT (Video 2 Buy-Borrow-Die energy!) */
  function createCircularConveyorBelt(svg, { cx = 960, cy = 580 } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    // Oval track belt
    el("rect", { x: -640, y: -210, width: 1280, height: 420, rx: 210, fill: "none", stroke: "#111215", "stroke-width": 54 }, root);
    el("rect", { x: -640, y: -210, width: 1280, height: 420, rx: 210, fill: "none", stroke: "#334155", "stroke-width": 38 }, root);
    const dashes = el("rect", { x: -640, y: -210, width: 1280, height: 420, rx: 210, fill: "none", stroke: "#f5e042", "stroke-width": 8, "stroke-dasharray": "28 24" }, root);

    // Animated moving crate / cash bundles riding the oval track (placed BEHIND stations!)
    const movers = [0, 1, 2, 3].map((i) => {
      const g = el("g", {}, root);
      const isCash = i % 2 === 0;
      el("rect", { x: -38, y: -24, width: 76, height: 48, rx: 8, fill: isCash ? "#22c55e" : "#facc15", stroke: "#111215", "stroke-width": 4 }, g);
      txt(isCash ? "$$$" : "GPU", { x: 0, y: 8, "text-anchor": "middle", "font-size": 22, "font-weight": 900, fill: "#111215", class: "mono" }, g);
      return { g, i };
    });

    // 4 Station Badges around the belt (drawn ON TOP of track & movers!)
    const stations = [
      { x: -580, y: 0, title: "1. BANK", sub: "Lends $5B @ 16%", col: "#1e293b" },
      { x: 0, y: -225, title: "2. NEOCLOUD", sub: "Buys Blackwell GPUs", col: "#b91c1c" },
      { x: 580, y: 0, title: "3. NVIDIA", sub: "Books Revenue TODAY!", col: "#15803d" },
      { x: 0, y: 225, title: "4. EMPTY SHELL?", sub: "Nvidia $32B Buyback + $118B Lease", col: "#dc2626" },
    ];
    stations.forEach((st) => {
      const g = el("g", { transform: `translate(${st.x}, ${st.y})` }, root);
      el("rect", { x: -205, y: -52, width: 410, height: 104, rx: 14, fill: st.col, stroke: "#111215", "stroke-width": 5 }, g);
      txt(st.title, { x: 0, y: -8, "text-anchor": "middle", "font-size": 28, "font-weight": 900, fill: "#f5e042", class: "mono", "data-qc": "1" }, g);
      txt(st.sub, { x: 0, y: 30, "text-anchor": "middle", "font-size": 23, "font-weight": 800, fill: "#ffffff", class: "ui" }, g);
    });
    // Center badge
    txt("PERPETUAL MONEY LOOP", { x: 0, y: 12, "text-anchor": "middle", "font-size": 36, "font-weight": 900, fill: "#111215", class: "ui", "data-qc": "1" }, root);

    function ovalPt(u) {
      const a = u * Math.PI * 2;
      return [Math.cos(a) * 600, Math.sin(a) * 205];
    }

    return {
      root,
      update(t) {
        dashes.setAttribute("stroke-dashoffset", (-t * 145).toFixed(1));
        movers.forEach((m) => {
          const [mx, my] = ovalPt((t * 0.14 + m.i * 0.25) % 1);
          m.g.setAttribute("transform", `translate(${mx.toFixed(1)}, ${my.toFixed(1)})`);
        });
      }
    };
  }

  /* 8. WOBBLING $518B JENGA COMMITMENT TOWER */
  function createJengaTower518(svg, { cx = 1360, cy = 835 } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    el("line", { x1: -340, y1: 12, x2: 340, y2: 12, stroke: "#111215", "stroke-width": 6 }, root);
    const tower = el("g", {}, root);
    const blocks = [
      { y: -115, w: 540, h: 112, amt: "$390B", lbl: "SUPPLY & FACTORIES", col: "#111215", txtCol: "#f5e042" },
      { y: -235, w: 485, h: 110, amt: "$74B",  lbl: "20-YR FUTURE LEASES", col: "#dc2626", txtCol: "#ffffff" },
      { y: -350, w: 430, h: 106, amt: "$34B",  lbl: "R&D CLOUD + CAPEX", col: "#475569", txtCol: "#ffffff" },
      { y: -462, w: 380, h: 104, amt: "$20B",  lbl: "EQUITY DEALS", col: "#15803d", txtCol: "#ffffff" },
    ].map((b, i) => {
      const g = el("g", { transform: `translate(0, ${b.y - 320})`, opacity: 0 }, tower);
      el("rect", { x: -b.w / 2, y: 0, width: b.w, height: b.h, rx: 10, fill: b.col, stroke: "#111215", "stroke-width": 5 }, g);
      txt(b.amt, { x: -b.w / 2 + 28, y: b.h * 0.64, "font-size": 44, "font-weight": 900, fill: b.txtCol, class: "mono", "data-qc": "1" }, g);
      txt(b.lbl, { x: b.w / 2 - 24, y: b.h * 0.62, "text-anchor": "end", "font-size": 24, "font-weight": 900, fill: "#ffffff", class: "ui" }, g);
      return { g, ...b, i };
    });

    return {
      root,
      update(p, t) {
        blocks.forEach((b) => {
          const u = eo(clamp((p - b.i * 0.20) / 0.25));
          b.g.setAttribute("opacity", u.toFixed(2));
          b.g.setAttribute("transform", `translate(0, ${lerp(b.y - 260, b.y, u).toFixed(1)})`);
        });
        const wobble = p > 0.65 ? Math.sin(t * 4.2) * lerp(0, 3.2, clamp((p - 0.65) / 0.35)) : 0;
        tower.setAttribute("transform", `rotate(${wobble.toFixed(2)})`);
      }
    };
  }

  /* 9. 12-MONTH GPU AGING TUNNEL (SHINY BLACKWELL -> 50% OFF eBAY BOX!) */
  function createGpuAgingTunnel(svg, { cx = 960, cy = 570 } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    el("line", { x1: -660, y1: 185, x2: 630, y2: 185, stroke: "#111215", "stroke-width": 6 }, root);
    // Left shiny new GPU gliding in
    const newGpu = el("g", {}, root);
    el("rect", { x: -135, y: -95, width: 270, height: 170, rx: 16, fill: "#15803d", stroke: "#111215", "stroke-width": 7 }, newGpu);
    el("rect", { x: -95, y: -55, width: 190, height: 90, rx: 8, fill: "#0f172a" }, newGpu);
    txt("NEW GPU", { x: 0, y: 2, "text-anchor": "middle", "font-size": 34, "font-weight": 900, fill: "#4ade80", class: "mono", "data-qc": "1" }, newGpu);
    txt("DAY 1: $40,000", { x: 0, y: 118, "text-anchor": "middle", "font-size": 26, "font-weight": 900, fill: "#15803d", class: "mono" }, newGpu);

    // Center Time Tunnel
    el("rect", { x: -195, y: -155, width: 390, height: 335, rx: 28, fill: "#111215", stroke: "#dc2626", "stroke-width": 8 }, root);
    txt("12 MONTHS", { x: 0, y: -42, "text-anchor": "middle", "font-size": 52, "font-weight": 900, fill: "#f5e042", class: "ui", "data-qc": "1" }, root);
    txt("LATER...", { x: 0, y: 24, "text-anchor": "middle", "font-size": 46, "font-weight": 900, fill: "#ffffff", class: "ui" }, root);
    txt("NEW GEN LAUNCHES!", { x: 0, y: 112, "text-anchor": "middle", "font-size": 23, "font-weight": 900, fill: "#fca5a5", class: "mono" }, root);

    // Right dusty obsolete GPU popping out
    const oldGpu = el("g", { opacity: 0 }, root);
    el("rect", { x: -135, y: -95, width: 270, height: 170, rx: 16, fill: "#78716c", stroke: "#111215", "stroke-width": 7 }, oldGpu);
    el("path", { d: "M -60 -95 L -20 -25 L -50 15 L 10 75", fill: "none", stroke: "#111215", "stroke-width": 6 }, oldGpu);
    el("rect", { x: -120, y: -32, width: 240, height: 62, rx: 8, fill: "#dc2626", transform: "rotate(-10)" }, oldGpu);
    txt("OBSOLETE!", { x: 0, y: 10, "text-anchor": "middle", "font-size": 34, "font-weight": 900, fill: "#ffffff", class: "mono", transform: "rotate(-10)", "data-qc": "1" }, oldGpu);
    txt("RESALE: PENNIES", { x: 0, y: 120, "text-anchor": "middle", "font-size": 26, "font-weight": 900, fill: "#dc2626", class: "mono" }, oldGpu);

    return {
      root,
      update(p, t) {
        const u1 = eo(clamp(p / 0.5));
        newGpu.setAttribute("transform", `translate(${lerp(-640, -455, u1).toFixed(1)}, ${(20 + Math.sin(t * 5) * 6).toFixed(1)})`);
        const u2 = eo(clamp((p - 0.45) / 0.45));
        oldGpu.setAttribute("opacity", u2.toFixed(2));
        oldGpu.setAttribute("transform", `translate(${lerp(240, 465, u2).toFixed(1)}, ${(20 + Math.sin(t * 7) * 5).toFixed(1)}) rotate(${lerp(-8, 6, u2).toFixed(1)})`);
      }
    };
  }

  /* 10. ORACLE CASH FURNACE (-$5.4B FCF BURNING + BBB- CLIFF) */
  function createCashFurnace(svg, { cx = 960, cy = 580 } = {}) {
    const root = el("g", { transform: `translate(${cx}, ${cy})` }, svg);
    el("line", { x1: -620, y1: 255, x2: 620, y2: 255, stroke: "#111215", "stroke-width": 6 }, root);
    // Brick furnace on left
    const furn = el("g", { transform: "translate(-240, 40)" }, root);
    el("rect", { x: -195, y: -185, width: 390, height: 395, rx: 20, fill: "#7f1d1d", stroke: "#111215", "stroke-width": 8 }, furn);
    el("path", { d: "M -115 210 L -115 10 A 115 115 0 0 1 115 10 L 115 210 Z", fill: "#111215" }, furn);
    // Animated flame tongues
    const flame1 = el("path", { d: "M -75 205 Q -45 45 0 15 Q 45 45 75 205 Z", fill: "#f97316" }, furn);
    const flame2 = el("path", { d: "M -45 205 Q -20 95 0 65 Q 20 95 45 205 Z", fill: "#facc15" }, furn);
    txt("-$5.4B / QTR", { x: 0, y: -120, "text-anchor": "middle", "font-size": 46, "font-weight": 900, fill: "#fef08a", class: "ui", "data-qc": "1" }, furn);
    txt("FREE CASH BURN", { x: 0, y: -76, "text-anchor": "middle", "font-size": 21, "font-weight": 900, fill: "#ffffff", class: "mono" }, furn);

    // Cash stacks diving into flames
    const bills = [0, 1, 2].map((i) => {
      const b = el("g", {}, root);
      el("rect", { x: -45, y: -22, width: 90, height: 44, rx: 6, fill: "#22c55e", stroke: "#111215", "stroke-width": 4 }, b);
      txt("$1B", { x: 0, y: 8, "text-anchor": "middle", "font-size": 24, "font-weight": 900, fill: "#ffffff", class: "mono" }, b);
      return { g: b, i };
    });

    // Right side: BBB- badge teetering on edge of JUNK cliff!
    const cliff = el("g", { transform: "translate(320, 40)" }, root);
    el("rect", { x: -240, y: 115, width: 250, height: 100, fill: "#334155", stroke: "#111215", "stroke-width": 6 }, cliff);
    txt("JUNK CLIFF ↓", { x: 140, y: 195, "text-anchor": "middle", "font-size": 30, "font-weight": 900, fill: "#dc2626", class: "mono", "data-qc": "1" }, cliff);
    const bbb = el("g", { transform: "translate(-15, 55)" }, cliff);
    el("rect", { x: -125, y: -62, width: 250, height: 120, rx: 14, fill: "#facc15", stroke: "#111215", "stroke-width": 7 }, bbb);
    txt("BBB-", { x: 0, y: 12, "text-anchor": "middle", "font-size": 68, "font-weight": 900, fill: "#111215", class: "ui", "data-qc": "1" }, bbb);
    txt("1 NOTCH ABOVE JUNK", { x: 0, y: 44, "text-anchor": "middle", "font-size": 17, "font-weight": 900, fill: "#b91c1c", class: "mono" }, bbb);

    return {
      root,
      update(t) {
        const fs = 1 + Math.sin(t * 18) * 0.12;
        flame1.setAttribute("transform", `translate(0, 205) scale(1, ${fs.toFixed(3)}) translate(0, -205)`);
        flame2.setAttribute("transform", `translate(0, 205) scale(1, ${(1 + Math.cos(t * 22) * 0.16).toFixed(3)}) translate(0, -205)`);
        bills.forEach((b) => {
          const ph = (t * 1.1 + b.i * 0.33) % 1;
          const bx = lerp(-560, -240, ph);
          const by = lerp(65, 165, ph) - Math.sin(ph * Math.PI) * 32;
          b.g.setAttribute("opacity", (1 - ph * 0.85).toFixed(2));
          b.g.setAttribute("transform", `translate(${bx.toFixed(1)}, ${by.toFixed(1)}) rotate(${(ph * 140).toFixed(0)})`);
        });
        const wob = 12 + Math.sin(t * 5.2) * 7;
        bbb.setAttribute("transform", `translate(2, 52) rotate(${wob.toFixed(1)})`);
      }
    };
  }

  window.GAGS = {
    createRollercoasterCrash,
    createMoneyWoodchipper,
    createDebtBalloon,
    createBalanceScaleAnvil,
    createCardboardBoxVIE,
    createExcelMagicMachine,
    createCircularConveyorBelt,
    createJengaTower518,
    createGpuAgingTunnel,
    createCashFurnace
  };
})();
