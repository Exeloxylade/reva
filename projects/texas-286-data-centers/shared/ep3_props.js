/*
 * ep3_props.js — Custom Topic-Specific 2D Visual Metaphors & Props for
 * "Texas Built 286 Data Centers With NO Customers — The Next Pets.com?"
 * Zero ctx.shadowBlur -> < 2.2 ms/frame at 1920x1080 @ 24fps.
 */
(function (global) {
  "use strict";

  const FONT_SANS = `"Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif`;
  const FONT_BOLD = `"Arial Black", "Segoe UI", Impact, sans-serif`;
  const FONT_MONO = `"Consolas", "Courier New", monospace`;
  const FONT_HAND = `"Comic Sans MS", "Segoe Print", cursive`;

  function create(canvas, d) {
    const ctx = canvas.getContext("2d");
    const clamp = d.clamp, lerp = d.lerp, inv = d.inv;
    const easeOut = d.easeOut, easeBack = d.easeBack;

    // 1. Hand-drawn Data Center Shell (empty hollow vs occupied glowing racks)
    function drawServerShell(cx, cy, w, h, opts) {
      const o = opts || {};
      const t = o.t || 0;
      const occupied = !!o.occupied;
      const cracked = !!o.cracked;
      const x = cx - w / 2, y = cy - h / 2;

      ctx.save();
      // Ground shadow
      ctx.fillStyle = "rgba(15,23,42,0.16)";
      ctx.fillRect(x + 12, y + h - 8, w + 10, 16);

      // Rooftop chillers / HVAC units
      const nFans = Math.max(3, Math.floor(w / 95));
      for (let i = 0; i < nFans; i++) {
        const fx = x + 28 + i * ((w - 56) / Math.max(1, nFans - 1)) - 22;
        d.sketchRect(fx, y - 26, 44, 26, "#94a3b8", "#111827", 3.5, 30 + i);
        // Spinning fan line if occupied
        if (occupied) {
          const sp = Math.sin(t * 14 + i) * 12;
          ctx.strokeStyle = "#0f172a"; ctx.lineWidth = 3;
          ctx.beginPath(); ctx.moveTo(fx + 22 - sp, y - 13); ctx.lineTo(fx + 22 + sp, y - 13); ctx.stroke();
        }
      }

      // Main concrete tilt-wall facade
      d.sketchRect(x, y, w, h, occupied ? "#e2e8f0" : "#f1f5f9", "#111827", 5, 11);

      // Corrugated steel vertical ribs
      ctx.strokeStyle = "rgba(15,23,42,0.12)";
      ctx.lineWidth = 2;
      for (let rx = x + 28; rx < x + w - 18; rx += 28) {
        ctx.beginPath(); ctx.moveTo(rx, y + 6); ctx.lineTo(rx, y + h - 6); ctx.stroke();
      }

      // Giant cutaway interior window showing either EMPTY hollow shell or HUMMING SERVER RACKS
      const winX = x + 24, winY = y + 26, winW = w - 48, winH = h - 56;
      ctx.fillStyle = occupied ? "#0f172a" : "#1e293b";
      ctx.fillRect(winX, winY, winW, winH);
      ctx.strokeStyle = "#111827"; ctx.lineWidth = 4;
      ctx.strokeRect(winX, winY, winW, winH);

      if (occupied) {
        // Rows of emerald/cyan blinking GPU racks
        const cols = Math.max(4, Math.floor(winW / 54));
        const cw = (winW - 24) / cols;
        for (let c = 0; c < cols; c++) {
          const bx = winX + 12 + c * cw + 4;
          ctx.fillStyle = "#334155";
          ctx.fillRect(bx, winY + 14, cw - 10, winH - 26);
          for (let r = 0; r < 6; r++) {
            const blink = Math.sin(t * 7 + c * 1.7 + r * 2.3) > -0.2;
            ctx.fillStyle = blink ? "#22c55e" : "#38bdf8";
            ctx.fillRect(bx + 6, winY + 22 + r * ((winH - 44) / 6), cw - 22, 6);
          }
        }
      } else {
        // Hollow echoing concrete floor + cobweb corner + stark "EMPTY" stencil
        ctx.strokeStyle = "rgba(148,163,184,0.28)";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(winX, winY + winH); ctx.lineTo(winX + 42, winY + winH - 36);
        ctx.lineTo(winX + winW - 42, winY + winH - 36); ctx.lineTo(winX + winW, winY + winH);
        ctx.stroke();
        // Corner cobweb
        ctx.strokeStyle = "rgba(226,232,240,0.45)";
        ctx.lineWidth = 1.6;
        for (let a = 0; a <= 4; a++) {
          const ang = (a / 4) * (Math.PI / 2);
          ctx.beginPath(); ctx.moveTo(winX, winY); ctx.lineTo(winX + Math.cos(ang) * 58, winY + Math.sin(ang) * 58); ctx.stroke();
        }
        ctx.beginPath(); ctx.arc(winX, winY, 26, 0, Math.PI / 2); ctx.stroke();
        ctx.beginPath(); ctx.arc(winX, winY, 44, 0, Math.PI / 2); ctx.stroke();

        // Bold stenciled "0 CUSTOMERS" label inside empty bay
        ctx.fillStyle = "rgba(248, 113, 113, 0.92)";
        ctx.font = `900 ${Math.round(Math.min(34, w * 0.088))}px ${FONT_MONO}`;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(o.label || "EMPTY SHELL · 0 CUSTOMERS", cx, winY + winH * 0.5);
      }

      // Optional jagged red default crack across shell
      if (cracked) {
        ctx.strokeStyle = "#dc2626"; ctx.lineWidth = 6; ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(x + w * 0.52, y - 6);
        ctx.lineTo(x + w * 0.45, y + h * 0.32);
        ctx.lineTo(x + w * 0.56, y + h * 0.58);
        ctx.lineTo(x + w * 0.47, y + h + 6);
        ctx.stroke();
      }

      // Optional yard sign ("FOR LEASE · 300 MW")
      if (o.sign) {
        const sx = x + w - 90, sy = y + h - 55;
        ctx.fillStyle = "#78350f"; ctx.fillRect(sx - 4, sy, 8, 62);
        d.sketchRect(sx - 78, sy - 42, 156, 48, "#fef08a", "#b91c1c", 4, 88);
        ctx.fillStyle = "#b91c1c"; ctx.font = `900 17px ${FONT_MONO}`;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(o.sign, sx, sy - 18);
      }
      ctx.restore();
    }

    // 2. Willy-Wonka Golden ERCOT Queue Ticket
    function drawGoldenQueueTicket(cx, cy, w, h, rot, label, sub, t) {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(rot || 0);
      // Offset shadow
      ctx.fillStyle = "rgba(15,23,42,0.26)";
      ctx.fillRect(-w / 2 + 10, -h / 2 + 12, w, h);
      // Gold foil body
      const grd = ctx.createLinearGradient(-w / 2, -h / 2, w / 2, h / 2);
      grd.addColorStop(0, "#fde047");
      grd.addColorStop(0.5, "#facc15");
      grd.addColorStop(1, "#eab308");
      ctx.fillStyle = grd;
      ctx.fillRect(-w / 2, -h / 2, w, h);
      ctx.strokeStyle = "#713f12"; ctx.lineWidth = 5;
      ctx.strokeRect(-w / 2, -h / 2, w, h);
      // Inner dashed border
      ctx.strokeStyle = "#854d0e"; ctx.lineWidth = 3;
      ctx.setLineDash([10, 7]);
      ctx.strokeRect(-w / 2 + 14, -h / 2 + 14, w - 28, h - 28);
      ctx.setLineDash([]);
      // Animated shimmer stripe
      const shX = lerp(-w * 0.7, w * 0.7, (t * 0.45) % 1);
      ctx.save();
      ctx.beginPath(); ctx.rect(-w / 2, -h / 2, w, h); ctx.clip();
      ctx.fillStyle = "rgba(255,255,255,0.28)";
      ctx.beginPath();
      ctx.moveTo(shX - 24, -h / 2); ctx.lineTo(shX + 24, -h / 2);
      ctx.lineTo(shX - 36, h / 2); ctx.lineTo(shX - 84, h / 2);
      ctx.closePath(); ctx.fill();
      ctx.restore();

      ctx.fillStyle = "#422006";
      ctx.font = `900 ${Math.round(Math.min(h * 0.21, w * 0.068))}px ${FONT_BOLD}`;
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(label || "ERCOT QUEUE TICKET", 0, -16);
      ctx.font = `800 ${Math.round(Math.min(h * 0.11, w * 0.036))}px ${FONT_MONO}`;
      ctx.fillStyle = "#713f12";
      ctx.fillText(sub || "300 MW LOCKED · NO CUSTOMER YET", 0, 26);
      ctx.restore();
    }

    // 3. Relentless Monthly Debt Interest Clock
    function drawInterestClock(cx, cy, r, t, rateLabel, monthlyLabel) {
      ctx.save();
      ctx.translate(cx, cy);
      // Outer red bezel
      ctx.fillStyle = "#0f172a";
      ctx.beginPath(); ctx.arc(8, 10, r, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#dc2626";
      ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#ffffff";
      ctx.beginPath(); ctx.arc(0, 0, r * 0.86, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "#111827"; ctx.lineWidth = 5;
      ctx.stroke();

      // 12 month tick marks
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * Math.PI * 2 - Math.PI / 2;
        ctx.strokeStyle = i % 3 === 0 ? "#dc2626" : "#64748b";
        ctx.lineWidth = i % 3 === 0 ? 5 : 2.5;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * r * 0.68, Math.sin(a) * r * 0.68);
        ctx.lineTo(Math.cos(a) * r * 0.80, Math.sin(a) * r * 0.80);
        ctx.stroke();
      }
      // Sweeping monthly bill hand
      const ang = (t * 1.8) % (Math.PI * 2) - Math.PI / 2;
      ctx.strokeStyle = "#dc2626"; ctx.lineWidth = 7; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(ang) * r * 0.62, Math.sin(ang) * r * 0.62); ctx.stroke();
      // Hour hand
      const hang = (t * 0.35) % (Math.PI * 2) - Math.PI / 2;
      ctx.strokeStyle = "#111827"; ctx.lineWidth = 9;
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(hang) * r * 0.42, Math.sin(hang) * r * 0.42); ctx.stroke();
      ctx.fillStyle = "#111827"; ctx.beginPath(); ctx.arc(0, 0, 10, 0, Math.PI * 2); ctx.fill();

      // Center rate & monthly callout pill below clock
      if (rateLabel) {
        ctx.fillStyle = "#dc2626";
        ctx.font = `900 32px ${FONT_BOLD}`;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(rateLabel, 0, r + 40);
      }
      if (monthlyLabel) {
        ctx.fillStyle = "#0f172a";
        ctx.font = `800 24px ${FONT_MONO}`;
        ctx.fillText(monthlyLabel, 0, r + 76);
      }
      ctx.restore();
    }

    // 4. 5-Node Circular Leverage Loop (Bank -> Developer -> Nvidia -> Empty Shell -> Hope OpenAI -> Bank)
    function drawCircularLoop(cx, cy, rx, ry, t, revealStep, broken) {
      const nodes = [
        { label: "WALL ST BANK", sub: "15-16% Debt", col: "#1e293b", accent: "#facc15", ang: -Math.PI * 0.5 },
        { label: "DEVELOPER", sub: "CoreWeave / Spec", col: "#0f766e", accent: "#34d399", ang: -Math.PI * 0.1 },
        { label: "NVIDIA GPUs", sub: "Fast-Aging Chips", col: "#15803d", accent: "#4ade80", ang: Math.PI * 0.3 },
        { label: "EMPTY SHELL", sub: "286 TX Sites", col: "#b91c1c", accent: "#f87171", ang: Math.PI * 0.7 },
        { label: "HOPE OPENAI", sub: "$50B Cap", col: broken ? "#dc2626" : "#1d4ed8", accent: "#93c5fd", ang: Math.PI * 1.1 },
      ];

      ctx.save();
      // Connecting curved track ellipse
      ctx.strokeStyle = broken ? "rgba(220,38,38,0.45)" : "rgba(15,23,42,0.22)";
      ctx.lineWidth = 8;
      ctx.setLineDash([16, 12]);
      ctx.lineDashOffset = broken ? 0 : -t * 68;
      ctx.beginPath();
      ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);

      // Animated flowing cash/chip dots along loop
      const nPkt = broken ? 3 : 8;
      for (let i = 0; i < nPkt; i++) {
        const a = broken
          ? Math.PI * 0.82 + Math.sin(t * 14 + i) * 0.06 + i * 0.09
          : ((t * 0.55 + i / nPkt) % 1) * Math.PI * 2 - Math.PI * 0.5;
        const px = cx + Math.cos(a) * rx;
        const py = cy + Math.sin(a) * ry;
        ctx.fillStyle = broken ? "#dc2626" : "#facc15";
        ctx.strokeStyle = "#111827"; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.arc(px, py, 11, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      }

      // Draw each node cleanly
      nodes.forEach((n, idx) => {
        if (idx > revealStep) return;
        const nx = cx + Math.cos(n.ang) * rx;
        const ny = cy + Math.sin(n.ang) * ry;
        const nw = 250, nh = 96;
        ctx.fillStyle = "rgba(15,23,42,0.18)";
        ctx.fillRect(nx - nw / 2 + 8, ny - nh / 2 + 10, nw, nh);
        d.sketchRect(nx - nw / 2, ny - nh / 2, nw, nh, n.col, "#0f172a", 4.5, 40 + idx * 7);
        ctx.fillStyle = "#ffffff";
        ctx.font = `900 24px ${FONT_BOLD}`;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(n.label, nx, ny - 14);
        ctx.fillStyle = n.accent;
        ctx.font = `800 18px ${FONT_MONO}`;
        ctx.fillText(n.sub, nx, ny + 22);
      });

      // Center status stamp
      ctx.fillStyle = broken ? "#dc2626" : "#0f172a";
      ctx.font = `900 32px ${FONT_BOLD}`;
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(broken ? "LOOP SNAPPED!" : "THE LEVERAGE LOOP", cx, cy - 10);
      ctx.fillStyle = broken ? "#b91c1c" : "#64748b";
      ctx.font = `800 20px ${FONT_MONO}`;
      ctx.fillText(broken ? "ONE DEFAULT FREEZES CREDIT" : "PAYS BANK ONLY IF AI RENTS", cx, cy + 28);
      ctx.restore();
    }

    // 5. Classic 2000 Pets.com Sock Puppet Hand-Drawn Prop
    function drawSockPuppet(cx, cy, sc, t, dead) {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.scale(sc || 1, sc || 1);
      const bob = dead ? 0 : Math.sin(t * 6) * 5;
      ctx.translate(0, bob);
      if (dead) ctx.rotate(-0.35);

      // Sock body & neck
      ctx.fillStyle = "#f8fafc"; ctx.strokeStyle = "#111827"; ctx.lineWidth = 6; ctx.lineJoin = "round";
      ctx.beginPath();
      ctx.moveTo(-45, 130); ctx.lineTo(-42, -10);
      ctx.quadraticCurveTo(-45, -75, 10, -75);
      ctx.lineTo(82, -75);
      ctx.quadraticCurveTo(118, -75, 118, -36);
      ctx.quadraticCurveTo(118, -5, 76, -5);
      ctx.lineTo(35, -5); ctx.lineTo(38, 130);
      ctx.closePath();
      ctx.fill(); ctx.stroke();

      // Spotted dog patch & floppy brown ear
      ctx.fillStyle = "#78350f";
      ctx.beginPath(); ctx.ellipse(-18, -12, 24, 42, 0.25, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      // Big black button nose
      ctx.fillStyle = "#111827";
      ctx.beginPath(); ctx.arc(108, -52, 16, 0, Math.PI * 2); ctx.fill();
      // Mouth red interior
      ctx.fillStyle = "#dc2626";
      ctx.beginPath(); ctx.ellipse(72, -12, 28, dead ? 6 : 12 + Math.sin(t * 9) * 4, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      // Button eyes (X_X if dead!)
      if (dead) {
        ctx.strokeStyle = "#dc2626"; ctx.lineWidth = 6;
        [[30, -56], [58, -56]].forEach(([ex, ey]) => {
          ctx.beginPath();
          ctx.moveTo(ex - 10, ey - 10); ctx.lineTo(ex + 10, ey + 10);
          ctx.moveTo(ex + 10, ey - 10); ctx.lineTo(ex - 10, ey + 10);
          ctx.stroke();
        });
      } else {
        ctx.fillStyle = "#ffffff"; ctx.strokeStyle = "#111827"; ctx.lineWidth = 4;
        [[30, -56], [58, -56]].forEach(([ex, ey]) => {
          ctx.beginPath(); ctx.arc(ex, ey, 11, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
          ctx.fillStyle = "#111827";
          ctx.beginPath(); ctx.arc(ex + 3, ey, 5, 0, Math.PI * 2); ctx.fill();
          ctx.fillStyle = "#ffffff";
        });
      }
      // Classic red collar
      ctx.fillStyle = "#dc2626";
      ctx.fillRect(-46, 52, 88, 20);
      ctx.strokeStyle = "#111827"; ctx.lineWidth = 4;
      ctx.strokeRect(-46, 52, 88, 20);
      ctx.restore();
    }

    // 6. Texas 91.1 GW Record Peak vs 177.4 GW Requested Tower Comparison
    function drawGwTowerChart(x, y, w, h, u, t, show2032) {
      const maxGw = 200;
      const baseY = y + h - 74;
      const topY = y + 48;
      const chartH = baseY - topY;
      const gy = (gw) => baseY - (gw / maxGw) * chartH;

      ctx.save();
      // Baseline axis
      ctx.strokeStyle = "#111827"; ctx.lineWidth = 5;
      ctx.beginPath(); ctx.moveTo(x + 20, baseY); ctx.lineTo(x + w - 20, baseY); ctx.stroke();

      // Bar 1: Texas All-Time Record Peak (91.1 GW)
      const b1W = Math.min(180, w * 0.28);
      const b1X = x + w * 0.14;
      const b1H = (91.1 / maxGw) * chartH * easeOut(clamp(u * 1.4, 0, 1));
      d.sketchRect(b1X, baseY - b1H, b1W, b1H, "#0f766e", "#111827", 4.5, 61);
      ctx.fillStyle = "#0f766e"; ctx.font = `900 34px ${FONT_BOLD}`;
      ctx.textAlign = "center"; ctx.textBaseline = "bottom";
      ctx.fillText("91.1 GW", b1X + b1W / 2, baseY - b1H - 12);
      ctx.fillStyle = "#111827"; ctx.font = `800 20px ${FONT_MONO}`;
      ctx.textBaseline = "top";
      ctx.fillText("TEXAS RECORD", b1X + b1W / 2, baseY + 14);
      ctx.fillText("ALL-TIME PEAK", b1X + b1W / 2, baseY + 40);

      // Dashed red ceiling line across chart at 91.1 GW
      const ceilY = gy(91.1);
      ctx.strokeStyle = "#dc2626"; ctx.lineWidth = 3.5;
      ctx.setLineDash([12, 8]);
      ctx.beginPath(); ctx.moveTo(x + 24, ceilY); ctx.lineTo(x + w - 24, ceilY); ctx.stroke();
      ctx.setLineDash([]);

      // Bar 2: 429 Data Center Projects Requested (177.4 GW — split 39% contracted + 61% NO CUSTOMER!)
      const b2W = b1W;
      const b2X = x + w * 0.56;
      const u2 = easeOut(clamp((u - 0.22) / 0.78, 0, 1));
      const totalGw = show2032 ? 184.3 : 177.4;
      const totalH = (totalGw / maxGw) * chartH * u2;
      const contractedH = totalH * 0.39;
      const emptyH = totalH * 0.61;

      if (totalH > 4) {
        // Bottom 39% contracted/partial
        d.sketchRect(b2X, baseY - contractedH, b2W, contractedH, "#475569", "#111827", 4.5, 62);
        // Top 61% NO CUSTOMER crimson warning block
        d.sketchRect(b2X, baseY - totalH, b2W, emptyH, "#dc2626", "#111827", 4.5, 63);
        if (emptyH > 60) {
          ctx.fillStyle = "#ffffff"; ctx.font = `900 22px ${FONT_MONO}`;
          ctx.textAlign = "center"; ctx.textBaseline = "middle";
          ctx.fillText("61% EMPTY", b2X + b2W / 2, baseY - contractedH - emptyH / 2 - 12);
          ctx.fillStyle = "#fef08a"; ctx.font = `800 18px ${FONT_MONO}`;
          ctx.fillText("NO CUSTOMER", b2X + b2W / 2, baseY - contractedH - emptyH / 2 + 16);
        }
        ctx.fillStyle = "#dc2626"; ctx.font = `900 38px ${FONT_BOLD}`;
        ctx.textAlign = "center"; ctx.textBaseline = "bottom";
        ctx.fillText(`${totalGw.toFixed(1)} GW`, b2X + b2W / 2, baseY - totalH - 12);
      }
      ctx.fillStyle = "#b91c1c"; ctx.font = `800 20px ${FONT_MONO}`;
      ctx.textBaseline = "top";
      ctx.fillText(show2032 ? "2032 GROSS PEAK" : "429 DATA CENTERS", b2X + b2W / 2, baseY + 14);
      ctx.fillText("REQUESTED (~2x!)", b2X + b2W / 2, baseY + 40);
      ctx.restore();
    }

    // 7. CoreWeave SEC Q3 2026 Debt Maturity Wall (2026-2030)
    function drawMaturityWall(x, y, w, h, u) {
      const bars = [
        { yr: "2026*", val: 2.43, col: "#475569" },
        { yr: "2027",  val: 10.97, col: "#dc2626" },
        { yr: "2028",  val: 5.48, col: "#f97316" },
        { yr: "2029",  val: 4.73, col: "#f59e0b" },
        { yr: "2030",  val: 4.247, col: "#64748b" },
      ];
      const maxV = 12.5;
      const baseY = y + h - 68;
      const topY = y + 58;
      const ch = baseY - topY;
      const gap = 28;
      const bw = (w - 80 - gap * (bars.length - 1)) / bars.length;

      ctx.save();
      ctx.strokeStyle = "#111827"; ctx.lineWidth = 4.5;
      ctx.beginPath(); ctx.moveTo(x + 24, baseY); ctx.lineTo(x + w - 24, baseY); ctx.stroke();

      bars.forEach((b, i) => {
        const bu = easeOut(clamp((u - i * 0.12) / 0.45, 0, 1));
        const bh = (b.val / maxV) * ch * bu;
        const bx = x + 40 + i * (bw + gap);
        if (bh > 2) {
          d.sketchRect(bx, baseY - bh, bw, bh, b.col, "#111827", 4, 70 + i);
          ctx.fillStyle = b.yr === "2027" ? "#dc2626" : "#0f172a";
          ctx.font = `900 ${b.yr === "2027" ? 32 : 26}px ${FONT_BOLD}`;
          ctx.textAlign = "center"; ctx.textBaseline = "bottom";
          ctx.fillText(`$${b.val.toFixed(1)}B`, bx + bw / 2, baseY - bh - 10);
        }
        ctx.fillStyle = "#111827"; ctx.font = `800 22px ${FONT_MONO}`;
        ctx.textAlign = "center"; ctx.textBaseline = "top";
        ctx.fillText(b.yr, bx + bw / 2, baseY + 14);
      });
      ctx.restore();
    }

    return {
      drawServerShell,
      drawGoldenQueueTicket,
      drawInterestClock,
      drawCircularLoop,
      drawSockPuppet,
      drawGwTowerChart,
      drawMaturityWall
    };
  }

  global.EP3Props = { create };
})(window);
