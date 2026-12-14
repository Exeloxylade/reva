/*
 * scee_draw.js — Reusable 2D Canvas Drawing Engine for Simple Chart Economic Explainer.
 *
 * Works cleanly across both Short (1080x1920) and Long (1920x1080) canvases.
 * Extracted from the approved v5 Casual Finance x Monkey Explains renderer:
 *   - 6-fps deterministic hand-drawn line boil (`setTime(t)`)
 *   - Pure #FFFFFF whiteboard canvas + live word-by-word handwritten storytelling (`drawHandStory`)
 *   - Raw full-width primary-source filing viewer with highlighter sweeps (`drawRawFiling`)
 *   - Resolution-aware comic desk, speech bubbles, cash bills, GPU chips, sketched papers, red marker X
 *
 * Usage:
 *   SCEE.loadImages({ weirdo_talk: "shared/sprites/weirdo_idle_talk.png" }).then(images => {
 *     const d = SCEE.create(document.getElementById("fx"), { images });
 *     d.setTime(t);
 *     d.clearWhite();
 *     ...
 *   });
 */
(function (global) {
  "use strict";

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, u) => a + (b - a) * u;
  const inv = (t, a, b) => clamp((t - a) / Math.max(0.0001, b - a), 0, 1);
  const easeOut = (u) => 1 - Math.pow(1 - clamp(u, 0, 1), 3);
  const easeBack = (u) => {
    const c1 = 1.70158;
    const c3 = c1 + 1;
    const x = clamp(u, 0, 1);
    return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
  };
  const easeInOut = (u) => {
    const x = clamp(u, 0, 1);
    return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  };
  function rand(seed) {
    const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453123;
    return x - Math.floor(x);
  }

  function loadImages(map) {
    const out = {};
    const entries = Object.entries(map || {});
    return Promise.all(
      entries.map(
        ([k, src]) =>
          new Promise((resolve) => {
            const im = new Image();
            im.onload = () => {
              out[k] = im;
              resolve();
            };
            im.onerror = () => {
              console.error("SCEE IMG FAIL:", k, src);
              resolve();
            };
            im.src = src;
          })
      )
    ).then(() => out);
  }

  function create(canvas, opts) {
    const cfg = opts || {};
    const ctx = canvas.getContext("2d");
    const W = canvas.width || 1080;
    const H = canvas.height || 1920;
    const IMGS = cfg.images || {};
    const INK = cfg.inkColor || "#111827";
    const HAND_FONT = cfg.handFont || `"Segoe Print", "Comic Sans MS", cursive`;
    const MARKER_FONT = cfg.markerFont || `"Comic Sans MS", "Segoe Print", cursive`;

    let BOIL = 0;
    let LAST_ACTIVE_TEXT = "";

    const jitter = (seed, amp = 2.2) => (rand(seed + BOIL * 37.3) - 0.5) * 2 * amp;

    function setTime(t) {
      const sec = Math.max(0, Number(t) || 0);
      BOIL = Math.floor(sec * 6) % 2;
      LAST_ACTIVE_TEXT = "";
    }

    function clearWhite() {
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, W, H);
    }

    function drawSprite(key, cx, cy, targetW, rot = 0, flipX = false, scaleY = 1, alpha = 1) {
      const im = IMGS[key];
      if (!im || !im.width) return;
      const h = targetW * (im.height / im.width);
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(cx, cy);
      ctx.rotate(rot);
      ctx.scale(flipX ? -1 : 1, scaleY);
      ctx.drawImage(im, -targetW / 2, -h / 2, targetW, h);
      ctx.restore();
    }

    function sketchRect(x, y, w, h, fill = null, stroke = INK, lw = 5.5, seed = 1) {
      const x1 = x + jitter(seed, 2),
        y1 = y + jitter(seed + 1, 2);
      const x2 = x + w + jitter(seed + 2, 2),
        y2 = y + jitter(seed + 3, 2);
      const x3 = x + w + jitter(seed + 4, 2),
        y3 = y + h + jitter(seed + 5, 2);
      const x4 = x + jitter(seed + 6, 2),
        y4 = y + h + jitter(seed + 7, 2);
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.quadraticCurveTo((x1 + x2) / 2, (y1 + y2) / 2 + jitter(seed + 8, 2.5), x2, y2);
      ctx.quadraticCurveTo((x2 + x3) / 2 + jitter(seed + 9, 2.5), (y2 + y3) / 2, x3, y3);
      ctx.quadraticCurveTo((x3 + x4) / 2, (y3 + y4) / 2 + jitter(seed + 10, 2.5), x4, y4);
      ctx.quadraticCurveTo((x4 + x1) / 2 + jitter(seed + 11, 2.5), (y4 + y1) / 2, x1, y1);
      ctx.closePath();
      if (fill) {
        ctx.fillStyle = fill;
        ctx.fill();
      }
      if (stroke && lw > 0) {
        ctx.strokeStyle = stroke;
        ctx.lineWidth = lw;
        ctx.lineJoin = "round";
        ctx.lineCap = "round";
        ctx.stroke();
      }
    }

    function sketchLine(x1, y1, x2, y2, stroke = INK, lw = 5.5, seed = 1) {
      const mx = (x1 + x2) / 2 + jitter(seed, 3);
      const my = (y1 + y2) / 2 + jitter(seed + 5, 3);
      ctx.save();
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lw;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.quadraticCurveTo(mx, my, x2, y2);
      ctx.stroke();
      ctx.restore();
    }

    function drawSpeechBubble(cx, cy, w, h, tailX, tailY, text, fontSize = 36, col = INK, seed = 10) {
      ctx.save();
      ctx.fillStyle = "#ffffff";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 5;
      ctx.lineJoin = "round";
      ctx.beginPath();
      ctx.ellipse(cx, cy, w / 2, h / 2, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      const ang = Math.atan2(tailY - cy, tailX - cx);
      const bx1 = cx + Math.cos(ang - 0.25) * (w * 0.42);
      const by1 = cy + Math.sin(ang - 0.25) * (h * 0.42);
      const bx2 = cx + Math.cos(ang + 0.25) * (w * 0.42);
      const by2 = cy + Math.sin(ang + 0.25) * (h * 0.42);
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.moveTo(bx1, by1);
      ctx.lineTo(tailX, tailY);
      ctx.lineTo(bx2, by2);
      ctx.closePath();
      ctx.fill();
      ctx.beginPath();
      ctx.moveTo(bx1, by1);
      ctx.lineTo(tailX, tailY);
      ctx.lineTo(bx2, by2);
      ctx.stroke();
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.ellipse(cx, cy, Math.max(1, w / 2 - 4), Math.max(1, h / 2 - 4), 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = col;
      ctx.font = `700 ${fontSize}px ${HAND_FONT}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      const lines = String(text || "").split("\n");
      lines.forEach((ln, idx) => {
        ctx.fillText(ln, cx, cy + (idx - (lines.length - 1) / 2) * (fontSize * 1.18));
      });
      ctx.restore();
    }

    function drawCashBill(x, y, rot = 0, sc = 1, label = "$", tint = "#86efac") {
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(rot);
      ctx.scale(sc, sc);
      sketchRect(-48, -26, 96, 52, tint, INK, 4.5, Math.floor(x + y));
      ctx.fillStyle = "#166534";
      ctx.font = `900 28px ${MARKER_FONT}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(label, 0, 1);
      ctx.restore();
    }

    function drawGpuChip(x, y, rot = 0, sc = 1) {
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(rot);
      ctx.scale(sc, sc);
      ctx.strokeStyle = "#d97706";
      ctx.lineWidth = 4;
      for (let i = -30; i <= 30; i += 15) {
        ctx.beginPath();
        ctx.moveTo(i, -48);
        ctx.lineTo(i, -34);
        ctx.moveTo(i, 34);
        ctx.lineTo(i, 48);
        ctx.moveTo(-48, i);
        ctx.lineTo(-34, i);
        ctx.moveTo(34, i);
        ctx.lineTo(48, i);
        ctx.stroke();
      }
      sketchRect(-36, -36, 72, 72, "#22c55e", INK, 4.5, 91);
      sketchRect(-20, -20, 40, 40, "#1e293b", INK, 3.5, 92);
      ctx.fillStyle = "#86efac";
      ctx.font = "900 16px Arial Black, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("GPU", 0, 1);
      ctx.restore();
    }

    function drawSketchedPaper(cx, cy, w, h, header, headerCol = "#dc2626", rot = 0, seed = 40) {
      if (w < 4 || h < 4) return;
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(rot);
      sketchRect(-w / 2, -h / 2, w, h, "#fffbeb", INK, 5, seed);
      ctx.fillStyle = headerCol;
      let hfs = Math.round(w * 0.21);
      ctx.font = `900 ${hfs}px ${MARKER_FONT}`;
      const hw = ctx.measureText(header).width;
      if (hw > w * 0.82 && hw > 0) {
        hfs = Math.max(12, Math.floor(hfs * ((w * 0.82) / hw)));
        ctx.font = `900 ${hfs}px ${MARKER_FONT}`;
      }
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(header, 0, -h * 0.28);
      ctx.strokeStyle = "#334155";
      ctx.lineWidth = 3.5;
      ctx.lineCap = "round";
      for (let row = 0; row < 4; row++) {
        const ly = -h * 0.04 + row * (h * 0.14);
        ctx.beginPath();
        ctx.moveTo(-w * 0.34, ly);
        for (let sx = -w * 0.24; sx <= w * 0.34; sx += 16) {
          ctx.lineTo(sx, ly + (Math.round(sx) % 32 === 0 ? -3 : 3));
        }
        ctx.stroke();
      }
      ctx.restore();
    }

    function drawCasualDesk(deskY) {
      const y0 = deskY !== undefined ? deskY : Math.round(H * 0.667);
      const sx = (px1080) => (px1080 / 1080) * W;
      ctx.save();
      ctx.fillStyle = "#a16207";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 6;
      ctx.beginPath();
      ctx.moveTo(-20, y0 + 42);
      ctx.lineTo(W + 20, y0 - 22);
      ctx.lineTo(W + 20, H + 20);
      ctx.lineTo(-20, H + 20);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      sketchLine(sx(40), y0 + 115, sx(760), y0 + 80, "rgba(17,24,39,0.22)", 3, 201);
      sketchLine(sx(160), y0 + 185, sx(980), y0 + 145, "rgba(17,24,39,0.22)", 3, 202);
      // Angled hand-drawn gray laptop on right side of desk (scales with canvas width)
      ctx.fillStyle = "#94a3b8";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 5.5;
      ctx.beginPath();
      ctx.moveTo(sx(760), y0 - 125);
      ctx.lineTo(W, y0 - 160);
      ctx.lineTo(W, y0 + 95);
      ctx.lineTo(sx(800), y0 + 120);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#64748b";
      ctx.beginPath();
      ctx.moveTo(sx(725), y0 + 120);
      ctx.lineTo(W, y0 + 95);
      ctx.lineTo(W, y0 + 165);
      ctx.lineTo(sx(680), y0 + 178);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }

    function drawRedMarkerX(cx, cy, w, h, progress = 1, col = "#dc2626", lw = 15) {
      const u1 = clamp(progress * 2, 0, 1);
      const u2 = clamp(progress * 2 - 1, 0, 1);
      ctx.save();
      ctx.strokeStyle = col;
      ctx.lineWidth = lw;
      ctx.lineCap = "round";
      if (u1 > 0) {
        ctx.beginPath();
        ctx.moveTo(cx - w / 2, cy - h / 2);
        ctx.lineTo(lerp(cx - w / 2, cx + w / 2, u1), lerp(cy - h / 2, cy + h / 2, u1));
        ctx.stroke();
      }
      if (u2 > 0) {
        ctx.beginPath();
        ctx.moveTo(cx + w / 2, cy - h / 2);
        ctx.lineTo(lerp(cx + w / 2, cx - w / 2, u2), lerp(cy - h / 2, cy + h / 2, u2));
        ctx.stroke();
      }
      ctx.restore();
    }

    function drawHandStory(t, lines, startY, lineGap = 78, halo = false) {
      const maxRowW = Math.max(320, W - 140);
      const visibleJoined = [];
      for (let r = 0; r < lines.length; r++) {
        const row = lines[r];
        const items = [];
        let totalW = 0;
        for (const seg of row) {
          if (t < seg.at) continue;
          const fs = seg.size || 54;
          const font = seg.bold ? `900 ${fs}px ${MARKER_FONT}` : `700 ${fs}px ${HAND_FONT}`;
          ctx.font = font;
          const tw = ctx.measureText(seg.txt).width;
          const pop = easeBack(inv(t, seg.at, seg.at + 0.14));
          items.push({ ...seg, fs, font, tw, pop });
          totalW += tw + 18;
          visibleJoined.push(seg.txt);
        }
        if (!items.length) continue;
        totalW -= 18;
        const rowScale = totalW > maxRowW ? maxRowW / totalW : 1.0;
        const cy = startY + r * lineGap;
        ctx.save();
        ctx.translate(W / 2, cy);
        ctx.scale(rowScale, rowScale);
        let x = -totalW / 2;
        for (const it of items) {
          const cx = x + it.tw / 2;
          ctx.save();
          ctx.translate(cx, 0);
          ctx.rotate(it.tilt || 0);
          const sc = lerp(0.76, 1.0, it.pop);
          ctx.scale(sc, sc);
          ctx.font = it.font;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          if (halo) {
            ctx.lineJoin = "round";
            ctx.lineWidth = 14;
            ctx.strokeStyle = "#ffffff";
            ctx.strokeText(it.txt, 0, 0);
          }
          ctx.fillStyle = it.col || INK;
          ctx.fillText(it.txt, 0, 0);
          if (it.strikeAt !== undefined && t >= it.strikeAt) {
            const su = easeOut(inv(t, it.strikeAt, it.strikeAt + 0.24));
            ctx.strokeStyle = it.strikeCol || "#dc2626";
            ctx.lineWidth = 11;
            ctx.lineCap = "round";
            ctx.beginPath();
            ctx.moveTo(-it.tw / 2 - 8, 6);
            ctx.lineTo(lerp(-it.tw / 2 - 8, it.tw / 2 + 8, su), -6);
            ctx.stroke();
          }
          ctx.restore();
          x += it.tw + 18;
        }
        ctx.restore();
      }
      if (visibleJoined.length) LAST_ACTIVE_TEXT = visibleJoined.join(" ");
    }

    function drawRawFiling(imgKey, x, y, w, h, zoom = 1.0, panY = 0, highlights = []) {
      const im = IMGS[imgKey];
      if (!im || !im.width) return;
      ctx.save();
      ctx.beginPath();
      ctx.rect(x, y, w, h);
      ctx.clip();
      const baseSc = (w / im.width) * zoom;
      const dw = im.width * baseSc;
      const dh = im.height * baseSc;
      const dx = x + (w - dw) / 2;
      const dy = y + panY;
      ctx.drawImage(im, dx, dy, dw, dh);
      for (const hl of highlights) {
        if (hl.u <= 0) continue;
        ctx.fillStyle = hl.col || "rgba(250, 204, 21, 0.45)";
        ctx.fillRect(dx + dw * hl.rx, dy + dh * hl.ry, dw * hl.rw * clamp(hl.u, 0, 1), dh * hl.rh);
      }
      ctx.restore();
    }

    // ---- Kit v2: Hand-drawn Chart, Whiteboard & Animated Cast Primitives ----
    // (Toolkit floor to save boilerplate — never a creative ceiling!)

    function popEntrance(t, at, dur = 0.22) {
      const u = inv(t, at, at + Math.max(0.01, dur));
      return {
        u,
        scale: u <= 0 ? 0 : Math.max(0, easeBack(u)),
        alpha: clamp(u * 2.2, 0, 1),
      };
    }

    function drawCurvedArrow(x1, y1, x2, y2, opts = {}) {
      const prog = clamp(opts.progress !== undefined ? opts.progress : 1, 0, 1);
      if (prog <= 0.01) return;
      const bend = opts.bend !== undefined ? opts.bend : -45;
      const col = opts.col || INK;
      const lw = opts.lw || 5.5;
      const head = opts.head || 18;
      const seed = opts.seed || 70;

      const dx = x2 - x1;
      const dy = y2 - y1;
      const len = Math.hypot(dx, dy) || 1;
      const nx = -dy / len;
      const ny = dx / len;
      const cx = (x1 + x2) / 2 + nx * bend + jitter(seed, 2.5);
      const cy = (y1 + y2) / 2 + ny * bend + jitter(seed + 1, 2.5);

      const pt = (u) => {
        const m = 1 - u;
        return [
          m * m * x1 + 2 * m * u * cx + u * u * x2,
          m * m * y1 + 2 * m * u * cy + u * u * y2,
        ];
      };

      const steps = 22;
      ctx.save();
      ctx.strokeStyle = col;
      ctx.lineWidth = lw;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.beginPath();
      const [sx, sy] = pt(0);
      ctx.moveTo(sx, sy);
      for (let i = 1; i <= steps; i++) {
        const u = (i / steps) * prog;
        const [px, py] = pt(u);
        ctx.lineTo(px, py);
      }
      ctx.stroke();

      if (prog > 0.72) {
        const hu = clamp((prog - 0.72) / 0.28, 0, 1);
        const [ex, ey] = pt(prog);
        const [px, py] = pt(Math.max(0, prog - 0.06));
        const ang = Math.atan2(ey - py, ex - px);
        const hl = head * easeOut(hu);
        ctx.beginPath();
        ctx.moveTo(ex - Math.cos(ang - 0.52) * hl, ey - Math.sin(ang - 0.52) * hl);
        ctx.lineTo(ex, ey);
        ctx.lineTo(ex - Math.cos(ang + 0.52) * hl, ey - Math.sin(ang + 0.52) * hl);
        ctx.stroke();
      }
      ctx.restore();
    }

    function drawRubberStamp(cx, cy, text, opts = {}) {
      const prog = clamp(opts.progress !== undefined ? opts.progress : 1, 0, 1);
      if (prog <= 0.01) return;
      const col = opts.col || "#dc2626";
      const rot = opts.rot !== undefined ? opts.rot : -0.14;
      const baseSc = opts.scale !== undefined ? opts.scale : 1;
      const fontSize = opts.fontSize || 52;
      const alpha = (opts.alpha !== undefined ? opts.alpha : 1) * clamp(prog * 2.6, 0, 1);
      const seed = opts.seed || 88;
      const label = String(text || "STAMP").toUpperCase();

      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(cx, cy);
      ctx.rotate(rot);
      const slamSc = baseSc * lerp(1.48, 1.0, easeOut(prog));
      ctx.scale(slamSc, slamSc);
      ctx.font = `900 ${fontSize}px ${MARKER_FONT}`;
      const tw = ctx.measureText(label).width;
      const bw = tw + 56;
      const bh = fontSize + 38;
      sketchRect(-bw / 2, -bh / 2, bw, bh, "rgba(255,255,255,0.88)", col, 7, seed);
      sketchRect(-bw / 2 + 8, -bh / 2 + 8, bw - 16, bh - 16, null, col, 2.5, seed + 12);
      ctx.fillStyle = col;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(label, 0, 2);
      ctx.restore();
    }

    function drawMagnifier(cx, cy, r, opts = {}) {
      const angle = opts.angle !== undefined ? opts.angle : 0.78;
      const handleLen = opts.handleLen !== undefined ? opts.handleLen : r * 1.18;
      const tint = opts.tint || "rgba(254, 249, 195, 0.30)";
      const stroke = opts.stroke || INK;
      const lw = opts.lw || 6.5;
      const seed = opts.seed || 60;

      ctx.save();
      // Handle
      const hx1 = cx + Math.cos(angle) * (r + 2);
      const hy1 = cy + Math.sin(angle) * (r + 2);
      const hx2 = cx + Math.cos(angle) * (r + handleLen);
      const hy2 = cy + Math.sin(angle) * (r + handleLen);
      ctx.strokeStyle = "#92400e";
      ctx.lineWidth = lw * 2.4;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(hx1, hy1);
      ctx.lineTo(hx2, hy2);
      ctx.stroke();
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lw * 0.9;
      ctx.beginPath();
      ctx.moveTo(hx1, hy1);
      ctx.lineTo(hx2, hy2);
      ctx.stroke();

      // Glass lens
      ctx.beginPath();
      ctx.arc(cx + jitter(seed, 1.2), cy + jitter(seed + 1, 1.2), r, 0, Math.PI * 2);
      ctx.fillStyle = tint;
      ctx.fill();
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lw;
      ctx.stroke();

      // Glint arc inside glass
      ctx.strokeStyle = "rgba(255,255,255,0.85)";
      ctx.lineWidth = Math.max(3, lw * 0.75);
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.arc(cx, cy, r * 0.72, -Math.PI * 0.78, -Math.PI * 0.42);
      ctx.stroke();
      ctx.restore();
    }

    function drawHandBarChart(x, y, w, h, bars, opts = {}) {
      const list = Array.isArray(bars) ? bars : [];
      if (!list.length) return;
      const t = opts.t !== undefined ? opts.t : 10;
      const seed = opts.seed || 30;
      const animDur = opts.barAnimDur || 0.45;
      const showCard = opts.showCard !== false;
      const showGrid = opts.showGrid !== false;
      const title = opts.title || "";
      const maxVal = opts.maxVal || Math.max(...list.map((b) => Math.abs(Number(b.value) || 0)), 1) * 1.15;

      if (showCard) {
        sketchRect(x, y, w, h, "#f8fafc", INK, 5.5, seed);
      }

      const padL = 58;
      const padR = 40;
      const padT = title ? 76 : 44;
      const padB = 68;
      const px = x + padL;
      const py = y + padT;
      const pw = Math.max(80, w - padL - padR);
      const ph = Math.max(60, h - padT - padB);
      const baseY = py + ph;

      if (title) {
        ctx.save();
        ctx.fillStyle = INK;
        ctx.font = `900 ${Math.round(clamp(w * 0.044, 24, 34))}px ${MARKER_FONT}`;
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(title, px, y + 36);
        ctx.restore();
      }

      if (showGrid) {
        ctx.save();
        ctx.strokeStyle = "rgba(17,24,39,0.12)";
        ctx.lineWidth = 2;
        ctx.setLineDash([8, 8]);
        for (let g = 1; g <= 3; g++) {
          const gy = baseY - (ph * g) / 3;
          ctx.beginPath();
          ctx.moveTo(px, gy);
          ctx.lineTo(px + pw, gy);
          ctx.stroke();
        }
        ctx.restore();
      }

      // Hand-drawn axes
      sketchLine(px, py, px, baseY, INK, 4.5, seed + 2);
      sketchLine(px, baseY, px + pw, baseY, INK, 5, seed + 3);

      const slotW = pw / list.length;
      const barW = Math.min(115, slotW * 0.62);
      const lblFs = Math.round(clamp(slotW * 0.17, 20, 28));
      const valFs = Math.round(clamp(slotW * 0.19, 22, 32));

      list.forEach((b, idx) => {
        const at = b.at !== undefined ? b.at : idx * 0.18;
        const u = easeOut(inv(t, at, at + animDur));
        const frac = clamp(Math.abs(Number(b.value) || 0) / maxVal, 0, 1);
        const bh = ph * frac * u;
        const bx = px + idx * slotW + (slotW - barW) / 2;
        const bcx = bx + barW / 2;

        if (bh > 2) {
          sketchRect(bx, baseY - bh, barW, bh, b.col || "#60a5fa", INK, 4.5, seed + 10 + idx);
        }
        // X-axis label
        ctx.save();
        ctx.fillStyle = INK;
        ctx.font = `700 ${lblFs}px ${HAND_FONT}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        ctx.fillText(String(b.label || ""), bcx, baseY + 12);
        // Value pop above bar
        if (u > 0.45 && (b.display !== undefined || b.value !== undefined)) {
          ctx.globalAlpha = clamp((u - 0.45) / 0.55, 0, 1);
          ctx.fillStyle = b.textCol || INK;
          ctx.font = `900 ${valFs}px ${MARKER_FONT}`;
          ctx.textBaseline = "bottom";
          ctx.fillText(String(b.display !== undefined ? b.display : b.value), bcx, baseY - bh - 10);
        }
        ctx.restore();
      });
    }

    function drawHandLineChart(x, y, w, h, points, opts = {}) {
      const pts = Array.isArray(points) ? points : [];
      if (pts.length < 2) return;
      const t = opts.t !== undefined ? opts.t : 10;
      const startAt = opts.startAt || 0;
      const drawDur = Math.max(0.05, opts.drawDur || 1.2);
      const prog = easeInOut(inv(t, startAt, startAt + drawDur));
      const col = opts.col || "#dc2626";
      const fillCol = opts.fillCol || "rgba(220,38,38,0.12)";
      const seed = opts.seed || 50;
      const showCard = opts.showCard !== false;
      const title = opts.title || "";

      if (showCard) {
        sketchRect(x, y, w, h, "#ffffff", INK, 5.5, seed);
      }

      const padL = 62;
      const padR = 46;
      const padT = title ? 76 : 44;
      const padB = 64;
      const px = x + padL;
      const py = y + padT;
      const pw = Math.max(80, w - padL - padR);
      const ph = Math.max(60, h - padT - padB);
      const baseY = py + ph;

      const vals = pts.map((p) => Number(p.value) || 0);
      const lo = opts.minVal !== undefined && opts.minVal !== null ? opts.minVal : Math.min(...vals) * 0.9;
      const hi = opts.maxVal !== undefined && opts.maxVal !== null ? opts.maxVal : Math.max(...vals) * 1.1;
      const span = Math.max(0.0001, hi - lo);
      const yFor = (v) => baseY - clamp((v - lo) / span, 0, 1) * ph;
      const coords = pts.map((p, i) => [
        px + (i / (pts.length - 1)) * pw,
        yFor(Number(p.value) || 0),
      ]);

      if (title) {
        ctx.save();
        ctx.fillStyle = INK;
        ctx.font = `900 ${Math.round(clamp(w * 0.044, 24, 34))}px ${MARKER_FONT}`;
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(title, px, y + 36);
        ctx.restore();
      }

      // Optional horizontal threshold line (e.g. Fed 4.25% or 5.1% ceiling)
      if (opts.threshold && opts.threshold.value !== undefined) {
        const ty = yFor(Number(opts.threshold.value));
        ctx.save();
        ctx.strokeStyle = opts.threshold.col || "#b45309";
        ctx.lineWidth = 3.5;
        ctx.setLineDash([10, 8]);
        ctx.beginPath();
        ctx.moveTo(px, ty);
        ctx.lineTo(px + pw, ty);
        ctx.stroke();
        if (opts.threshold.label) {
          ctx.setLineDash([]);
          ctx.fillStyle = opts.threshold.col || "#b45309";
          ctx.font = `900 22px ${MARKER_FONT}`;
          ctx.textAlign = "right";
          ctx.textBaseline = "bottom";
          ctx.fillText(opts.threshold.label, px + pw - 6, ty - 6);
        }
        ctx.restore();
      }

      // Hand-drawn axes
      sketchLine(px, py, px, baseY, INK, 4.5, seed + 2);
      sketchLine(px, baseY, px + pw, baseY, INK, 5, seed + 3);

      // X labels
      const lblFs = Math.round(clamp(w * 0.032, 18, 26));
      ctx.save();
      ctx.fillStyle = "#475569";
      ctx.font = `700 ${lblFs}px ${HAND_FONT}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      pts.forEach((p, i) => {
        if (p.label) ctx.fillText(String(p.label), coords[i][0], baseY + 12);
      });
      ctx.restore();

      if (prog <= 0.005) return;

      // Partial animated polyline
      const totalSegs = coords.length - 1;
      const fIdx = prog * totalSegs;
      const fullSegs = Math.floor(fIdx);
      const frac = fIdx - fullSegs;
      const drawn = [];
      for (let i = 0; i <= Math.min(fullSegs, totalSegs); i++) {
        drawn.push([coords[i][0] + jitter(seed + 20 + i, 1.4), coords[i][1] + jitter(seed + 40 + i, 1.4)]);
      }
      if (fullSegs < totalSegs && frac > 0) {
        drawn.push([
          lerp(coords[fullSegs][0], coords[fullSegs + 1][0], frac),
          lerp(coords[fullSegs][1], coords[fullSegs + 1][1], frac),
        ]);
      }

      if (drawn.length >= 2) {
        // Soft area fill under curve
        ctx.save();
        ctx.fillStyle = fillCol;
        ctx.beginPath();
        ctx.moveTo(drawn[0][0], baseY);
        drawn.forEach(([dx, dy]) => ctx.lineTo(dx, dy));
        ctx.lineTo(drawn[drawn.length - 1][0], baseY);
        ctx.closePath();
        ctx.fill();

        // Bold marker curve
        ctx.strokeStyle = col;
        ctx.lineWidth = 7;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.beginPath();
        ctx.moveTo(drawn[0][0], drawn[0][1]);
        for (let i = 1; i < drawn.length; i++) ctx.lineTo(drawn[i][0], drawn[i][1]);
        ctx.stroke();

        // Dot on active tip
        const [tx, ty] = drawn[drawn.length - 1];
        ctx.fillStyle = "#ffffff";
        ctx.strokeStyle = col;
        ctx.lineWidth = 5;
        ctx.beginPath();
        ctx.arc(tx, ty, 9, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      }

      // Optional pin callout popping cleanly to full size once line reaches callout.idx
      if (opts.callout && opts.callout.idx !== undefined) {
        const ci = clamp(opts.callout.idx, 0, coords.length - 1);
        const targetProg = ci / totalSegs;
        const calloutAt = startAt + drawDur * targetProg;
        if (t >= calloutAt - 0.04) {
          const [rawCx, cy] = coords[ci];
          const cu = easeBack(inv(t, calloutAt - 0.04, calloutAt + 0.24));
          const cCol = opts.callout.col || col;
          const cTxt = String(opts.callout.text || "");
          ctx.save();
          ctx.font = `900 30px ${MARKER_FONT}`;
          const tw = ctx.measureText(cTxt).width;
          const boxW = tw + 36;
          const cx = clamp(rawCx, px + boxW / 2 + 12, px + pw - boxW / 2 - 12);
          ctx.translate(cx, Math.max(py + 34, cy - 46));
          ctx.scale(Math.max(0.01, cu), Math.max(0.01, cu));
          sketchRect(-boxW / 2, -26, boxW, 48, "#ffffff", cCol, 4.5, seed + 80);
          ctx.fillStyle = cCol;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(cTxt, 0, -1);
          ctx.restore();
        }
      }
    }

    function drawTalkingWeirdo(cx, cy, targetW, t, opts = {}) {
      const speaking = opts.speaking !== false;
      const talkKey = opts.talkKey || "weirdo_talk";
      const blinkKey = opts.blinkKey || "weirdo_blink";
      const rot = (opts.rot || 0) + (speaking ? Math.sin(t * 4.2) * 0.028 : Math.sin(t * 1.8) * 0.012);
      const flipX = Boolean(opts.flipX);
      const bobAmp = opts.bobAmp !== undefined ? opts.bobAmp : 6;
      const alpha = opts.alpha !== undefined ? opts.alpha : 1;

      const isBlink = (t % 3.2) > 3.06;
      const key = isBlink && IMGS[blinkKey] ? blinkKey : talkKey;
      const bobY = speaking ? Math.sin(t * 9.5) * bobAmp : Math.sin(t * 2.5) * (bobAmp * 0.35);
      const scaleY = speaking ? 1 + Math.sin(t * 14.0) * 0.024 : 1;
      drawSprite(key, cx, cy + bobY, targetW, rot, flipX, scaleY, alpha);
    }

    function drawPeekWeirdo(x, y, targetW, progress, opts = {}) {
      const u = clamp(progress !== undefined ? progress : 1, 0, 1);
      if (u <= 0.01) return;
      const edge = opts.edge || "top";
      const key = opts.key || "weirdo_peek";
      const flipX = Boolean(opts.flipX);
      const alpha = opts.alpha !== undefined ? opts.alpha : 1;
      const e = easeBack(u);
      const slide = (1 - e) * (targetW * 0.95);
      let px = x;
      let py = y;
      let rot = opts.rot || 0;
      if (edge === "top") py = y - slide;
      else if (edge === "left") {
        px = x - slide;
        rot = opts.rot !== undefined ? opts.rot : 0.35;
      } else if (edge === "right") {
        px = x + slide;
        rot = opts.rot !== undefined ? opts.rot : -0.35;
      }
      drawSprite(key, px, py, targetW, rot + jitter(190, 0.015), flipX, 1, alpha);
    }

    return {
      W,
      H,
      ctx,
      clamp,
      lerp,
      inv,
      easeOut,
      easeBack,
      easeInOut,
      rand,
      jitter,
      setTime,
      clearWhite,
      drawSprite,
      sketchRect,
      sketchLine,
      drawSpeechBubble,
      drawCashBill,
      drawGpuChip,
      drawSketchedPaper,
      drawCasualDesk,
      drawRedMarkerX,
      drawHandStory,
      drawRawFiling,
      popEntrance,
      drawCurvedArrow,
      drawRubberStamp,
      drawMagnifier,
      drawHandBarChart,
      drawHandLineChart,
      drawTalkingWeirdo,
      drawPeekWeirdo,
      lastText: () => LAST_ACTIVE_TEXT,
    };
  }

  global.SCEE = {
    loadImages,
    create,
    clamp,
    lerp,
    inv,
    easeOut,
    easeBack,
    easeInOut,
    rand,
  };
})(window);
