/*
 * ep2_anim.js — Upgraded 6-Channel Fusion Animation Engine for Weird Protocol EP2
 * Built on top of SCEE (`scee_draw.js`) for blazing < 2.5 ms/frame 1920x1080 @ 24fps rendering
 * with ZERO per-frame ctx.shadowBlur stalls.
 */
(function (global) {
  "use strict";

  const FONT_SANS = `"Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif`;
  const FONT_BOLD = `"Arial Black", "Segoe UI", Impact, sans-serif`;
  const FONT_MONO = `"Consolas", "Courier New", monospace`;
  const FONT_HAND = `"Comic Sans MS", "Segoe Print", cursive`;
  const FONT_SERIF = `Georgia, "Times New Roman", serif`;

  function create(canvas, d, images) {
    const ctx = canvas.getContext("2d");
    const W = canvas.width || 1920;
    const H = canvas.height || 1080;
    const clamp = d.clamp, lerp = d.lerp, inv = d.inv;
    const easeOut = d.easeOut, easeBack = d.easeBack, easeInOut = d.easeInOut;
    const rand = d.rand;

    let activeTexts = [];
    function resetTexts() { activeTexts = []; }
    function trackText(id, text, x, y, w, h) {
      if (!text) return;
      activeTexts.push({ id, text: String(text), x, y, w, h, opacity: 1 });
    }
    function getTexts() {
      if (activeTexts.length) return activeTexts;
      const lt = d.lastText && d.lastText();
      return [{ id: "stage", text: lt || "Weird Protocol EP2", opacity: 1 }];
    }

    // -------------------------------------------------------------------------
    // 1. FIVE VISUAL WORLDS (6-Channel Fusion, ZERO Topographic Contours!)
    // -------------------------------------------------------------------------
    function drawEditorialCanvas(t, crumb, badgeRight) {
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, W, H);
      // Ultra-faint 48px architectural micro-dot grid
      ctx.fillStyle = "rgba(148, 163, 184, 0.34)";
      for (let y = 48; y < H; y += 48) {
        for (let x = 48; x < W; x += 48) {
          ctx.fillRect(x - 1, y - 1, 2.5, 2.5);
        }
      }
      // Clean margin rules & registration ticks
      ctx.strokeStyle = "#e2e8f0";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(64, 42); ctx.lineTo(64, H - 42);
      ctx.moveTo(W - 64, 42); ctx.lineTo(W - 64, H - 42);
      ctx.stroke();
      // Corner + ticks
      ctx.strokeStyle = "#94a3b8"; ctx.lineWidth = 2;
      [[64, 42], [W - 64, 42], [64, H - 42], [W - 64, H - 42]].forEach(([px, py]) => {
        ctx.beginPath();
        ctx.moveTo(px - 10, py); ctx.lineTo(px + 10, py);
        ctx.moveTo(px, py - 10); ctx.lineTo(px, py + 10);
        ctx.stroke();
      });
      if (crumb) {
        ctx.fillStyle = "#b91c1c";
        ctx.fillRect(88, 36, 12, 26);
        ctx.fillStyle = "#111827";
        ctx.font = `800 20px ${FONT_MONO}`;
        ctx.textAlign = "left"; ctx.textBaseline = "middle";
        ctx.fillText(crumb.toUpperCase(), 112, 49);
      }
      if (badgeRight) {
        ctx.fillStyle = "#64748b";
        ctx.font = `700 18px ${FONT_MONO}`;
        ctx.textAlign = "right"; ctx.textBaseline = "middle";
        ctx.fillText(badgeRight.toUpperCase(), W - 88, 49);
      }
    }

    function drawCuttingMat(t, badge) {
      // Dark walnut desk border
      ctx.fillStyle = "#3b2416";
      ctx.fillRect(0, 0, W, H);
      // Wood grain subtle streaks
      ctx.fillStyle = "rgba(255,255,255,0.03)";
      for (let i = 0; i < 12; i++) {
        ctx.fillRect(0, i * 95 + 12, W, 18);
      }
      // Matte teal-green architect's cutting mat
      const pad = 34;
      ctx.fillStyle = "#1e5e49";
      ctx.fillRect(pad, pad, W - pad * 2, H - pad * 2);
      ctx.strokeStyle = "rgba(255,255,255,0.45)";
      ctx.lineWidth = 3;
      ctx.strokeRect(pad + 18, pad + 18, W - (pad + 18) * 2, H - (pad + 18) * 2);
      // Millimeter grid lines
      ctx.strokeStyle = "rgba(255,255,255,0.10)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let x = pad + 60; x < W - pad - 20; x += 60) {
        ctx.moveTo(x, pad + 18); ctx.lineTo(x, H - pad - 18);
      }
      for (let y = pad + 60; y < H - pad - 20; y += 60) {
        ctx.moveTo(pad + 18, y); ctx.lineTo(W - pad - 18, y);
      }
      ctx.stroke();
      // Subtle top-right coffee ring + wooden pencil props
      ctx.save();
      ctx.translate(W - 115, H - 108);
      ctx.fillStyle = "#0f172a";
      ctx.beginPath(); ctx.arc(4, 6, 48, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#f8fafc"; ctx.strokeStyle = "#cbd5e1"; ctx.lineWidth = 5;
      ctx.beginPath(); ctx.arc(0, 0, 46, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#451a03";
      ctx.beginPath(); ctx.arc(0, 0, 35, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
      // Yellow wooden pencil bottom-left
      ctx.save();
      ctx.translate(155, H - 92); ctx.rotate(-0.22);
      ctx.fillStyle = "#facc15"; ctx.strokeStyle = "#111827"; ctx.lineWidth = 3;
      ctx.fillRect(-90, -8, 175, 16); ctx.strokeRect(-90, -8, 175, 16);
      ctx.fillStyle = "#f472b6"; ctx.fillRect(-108, -8, 18, 16); ctx.strokeRect(-108, -8, 18, 16);
      ctx.fillStyle = "#fde68a";
      ctx.beginPath(); ctx.moveTo(85, -8); ctx.lineTo(114, 0); ctx.lineTo(85, 8); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.restore();

      if (badge) {
        ctx.fillStyle = "#111215";
        ctx.fillRect(72, 66, Math.max(360, badge.length * 13 + 38), 44);
        ctx.strokeStyle = "#facc15"; ctx.lineWidth = 2.5;
        ctx.strokeRect(72, 66, Math.max(360, badge.length * 13 + 38), 44);
        ctx.fillStyle = "#facc15";
        ctx.font = `800 18px ${FONT_MONO}`;
        ctx.textAlign = "left"; ctx.textBaseline = "middle";
        ctx.fillText(badge.toUpperCase(), 90, 88);
      }
    }

    function drawObsidianStage(t, accentCol = "#ef4444") {
      ctx.fillStyle = "#0b0e17";
      ctx.fillRect(0, 0, W, H);
      // Soft radial focal aura (fast gradient, zero shadowBlur)
      const g = ctx.createRadialGradient(W * 0.5, H * 0.45, 60, W * 0.5, H * 0.45, 820);
      g.addColorStop(0, "rgba(30, 41, 59, 0.55)");
      g.addColorStop(1, "rgba(11, 14, 23, 0)");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);
      // Subtle animated hairline grid
      ctx.strokeStyle = "rgba(148, 163, 184, 0.07)";
      ctx.lineWidth = 1;
      const ox = (t * 8) % 80;
      ctx.beginPath();
      for (let x = -ox; x < W; x += 80) { ctx.moveTo(x, 0); ctx.lineTo(x, H); }
      for (let y = 0; y < H; y += 80) { ctx.moveTo(0, y); ctx.lineTo(W, y); }
      ctx.stroke();
      // Floating dust motes (deterministic, living motion!)
      ctx.fillStyle = accentCol;
      for (let i = 0; i < 18; i++) {
        const px = ((rand(i * 11 + 3) * W + t * (10 + (i % 4) * 6)) % W);
        const py = ((rand(i * 17 + 9) * H - t * (6 + (i % 3) * 5)) % H + H) % H;
        ctx.globalAlpha = 0.14 + 0.10 * Math.sin(t * 2.2 + i);
        ctx.beginPath(); ctx.arc(px, py, 2.2 + (i % 3), 0, Math.PI * 2); ctx.fill();
      }
      ctx.globalAlpha = 1;
    }

    function drawNakedWhite(t) {
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, W, H);
    }

    // -------------------------------------------------------------------------
    // 2. CAMERA & CHOREOGRAPHED TRANSITIONS
    // -------------------------------------------------------------------------
    function withCamera(t, t0, t1, opts, fn) {
      const o = opts || {};
      const u = inv(t, t0, t1);
      const z0 = o.z0 != null ? o.z0 : 1.0;
      const z1 = o.z1 != null ? o.z1 : 1.03;
      const zoom = lerp(z0, z1, u);
      const panX = lerp(o.x0 || 0, o.x1 || 0, u);
      const panY = lerp(o.y0 || 0, o.y1 || 0, u);
      let sx = 0, sy = 0;
      if (o.shakeAt != null && t >= o.shakeAt && t < o.shakeAt + (o.shakeDur || 0.35)) {
        const su = 1 - inv(t, o.shakeAt, o.shakeAt + (o.shakeDur || 0.35));
        const amp = (o.shakeAmp || 12) * su * su;
        sx = Math.sin(t * 95) * amp;
        sy = Math.cos(t * 110) * amp * 0.7;
      }
      ctx.save();
      ctx.translate(W / 2 + panX + sx, H / 2 + panY + sy);
      ctx.scale(zoom, zoom);
      ctx.translate(-W / 2, -H / 2);
      fn();
      ctx.restore();
    }

    function drawCrimsonSlashWipe(u) {
      if (u <= 0 || u >= 1) return;
      // 0 -> 0.5 sweeps in covering screen, 0.5 -> 1 sweeps out revealing next scene
      ctx.save();
      const xStart = lerp(-W * 0.45, W * 1.45, easeInOut(u));
      const bandW = W * 0.95;
      ctx.beginPath();
      ctx.moveTo(xStart - bandW * 0.5 + 160, 0);
      ctx.lineTo(xStart + bandW * 0.5 + 160, 0);
      ctx.lineTo(xStart + bandW * 0.5 - 160, H);
      ctx.lineTo(xStart - bandW * 0.5 - 160, H);
      ctx.closePath();
      ctx.fillStyle = "#0f1013";
      ctx.fill();
      // Leading crimson stripe
      ctx.beginPath();
      ctx.moveTo(xStart + bandW * 0.5 + 130, 0);
      ctx.lineTo(xStart + bandW * 0.5 + 195, 0);
      ctx.lineTo(xStart + bandW * 0.5 - 125, H);
      ctx.lineTo(xStart + bandW * 0.5 - 190, H);
      ctx.closePath();
      ctx.fillStyle = "#dc2626";
      ctx.fill();
      ctx.restore();
    }

    function drawChapterCard(t, t0, t1, num, title, subtitle) {
      if (t < t0 || t > t1) return false;
      const dur = t1 - t0;
      const lt = t - t0;
      ctx.save();
      ctx.fillStyle = "#0b0e17";
      ctx.fillRect(0, 0, W, H);
      const inU = easeOut(inv(lt, 0.05, 0.48));
      const outFade = lt > dur - 0.35 ? 1 - inv(lt, dur - 0.35, dur) : 1;
      // Living drifting obsidian motes so chapter bumper stays dynamically alive
      ctx.fillStyle = "#ef4444";
      for (let i = 0; i < 16; i++) {
        const px = ((rand(i * 13 + 5) * W + lt * (65 + (i % 4) * 28)) % W);
        const py = ((rand(i * 19 + 7) * H - lt * (32 + (i % 3) * 18)) % H + H) % H;
        ctx.globalAlpha = 0.28 * outFade;
        ctx.beginPath(); ctx.arc(px, py, 3.5 + (i % 3), 0, Math.PI * 2); ctx.fill();
      }
      ctx.globalAlpha = outFade;

      ctx.fillStyle = "#dc2626";
      ctx.fillRect(180, 340, 14, 340 * inU);

      ctx.fillStyle = "#dc2626";
      ctx.font = `900 42px ${FONT_MONO}`;
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText(`CHAPTER ${num}`, 230, 380);

      ctx.fillStyle = "#ffffff";
      ctx.font = `900 84px ${FONT_BOLD}`;
      ctx.fillText(title, 230 + (1 - inU) * 60, 485);

      if (subtitle) {
        ctx.fillStyle = "#94a3b8";
        ctx.font = `600 36px ${FONT_SANS}`;
        ctx.fillText(subtitle, 230 + (1 - inU) * 90, 580);
      }

      // Red horizontal progress bar
      ctx.fillStyle = "rgba(255,255,255,0.14)";
      ctx.fillRect(230, 650, 580, 8);
      ctx.fillStyle = "#facc15";
      ctx.fillRect(230, 650, 580 * inv(lt, 0, dur), 8);

      ctx.restore();
      if (lt < 0.38) drawCrimsonSlashWipe(0.5 + inv(lt, 0, 0.38) * 0.5);
      if (lt > dur - 0.38) drawCrimsonSlashWipe(inv(lt, dur - 0.38, dur) * 0.5);
      trackText("ch_card", `CHAPTER ${num}: ${title}`, 230, 360, 1100, 260);
      return true;
    }

    // -------------------------------------------------------------------------
    // 3. UPGRADED LIVE MULTI-FRAME CHARACTER ACTING
    // -------------------------------------------------------------------------
    function drawActor(key, cx, cy, w, t, opts) {
      const o = opts || {};
      const enterAt = o.enterAt != null ? o.enterAt : -10;
      const enterU = enterAt > -5 ? easeBack(inv(t, enterAt, enterAt + 0.42)) : 1;
      if (enterU <= 0.02) return;

      // Auto multi-frame sprite animation swaps!
      let activeKey = key;
      const blinkPhase = (t + (o.seed || 0) * 0.7) % 3.1;
      const isBlinking = blinkPhase > 2.94;
      if (key === "weirdo_idle_talk") {
        if (isBlinking && images.weirdo_idle_blink) activeKey = "weirdo_idle_blink";
        else if (o.talking && Math.floor(t * 7.5) % 2 === 1 && images.weirdo_deadpan_idle) activeKey = "weirdo_deadpan_idle";
      } else if (key === "weirdo_pointer_talk") {
        if (isBlinking && images.weirdo_pointer_blink) activeKey = "weirdo_pointer_blink";
        else if (o.talking && Math.floor(t * 7.5) % 2 === 1 && images.weirdo_deadpan_pointer) activeKey = "weirdo_deadpan_pointer";
      } else if (key === "weirdo_walk") {
        activeKey = Math.floor(t * 6) % 2 === 0 ? "weirdo_walk_a" : "weirdo_walk_b";
      } else if (key === "weirdo_panic_fire") {
        activeKey = Math.floor(t * 8) % 2 === 0 ? "weirdo_panic_fire" : "weirdo_panic_fire_b";
      }

      const bobAmp = o.bobAmp != null ? o.bobAmp : (o.talking ? 7 : 4);
      const bobFreq = o.talking ? 8.5 : 3.2;
      const dy = Math.sin(t * bobFreq + (o.seed || 0)) * bobAmp;
      const rot = (o.rot || 0) + Math.sin(t * 2.4 + (o.seed || 1)) * (o.rotAmp != null ? o.rotAmp : 0.022);
      const sqY = 1 + Math.sin(t * bobFreq + (o.seed || 0)) * 0.018;
      const drawW = w * Math.max(0.05, enterU);

      d.drawSprite(activeKey, cx, cy + dy + (1 - enterU) * 45, drawW, rot, !!o.flipX, sqY, o.alpha != null ? o.alpha : 1);

      // Dynamic comic overlays (shock rays / sweat drops)
      if (o.mood === "shock") {
        const pulse = 1 + Math.sin(t * 14) * 0.12;
        ctx.save();
        ctx.strokeStyle = "#dc2626"; ctx.lineWidth = 6; ctx.lineCap = "round";
        const rx = drawW * 0.48 * pulse;
        const ry = drawW * 0.35 * pulse;
        [[-1, -0.5], [-1.05, 0], [1, -0.5], [1.05, 0]].forEach(([sx, sy]) => {
          ctx.beginPath();
          ctx.moveTo(cx + sx * rx * 0.85, cy + dy + sy * ry);
          ctx.lineTo(cx + sx * rx * 1.15, cy + dy + sy * ry - 14);
          ctx.stroke();
        });
        ctx.restore();
      } else if (o.mood === "sweat") {
        const dropY = ((t * 55) % 40);
        ctx.save();
        ctx.fillStyle = "#38bdf8"; ctx.strokeStyle = "#111827"; ctx.lineWidth = 3;
        const sx = cx + drawW * 0.34, sy = cy - drawW * 0.32 + dropY;
        ctx.beginPath();
        ctx.moveTo(sx, sy - 14);
        ctx.quadraticCurveTo(sx + 10, sy + 6, sx, sy + 12);
        ctx.quadraticCurveTo(sx - 10, sy + 6, sx, sy - 14);
        ctx.fill(); ctx.stroke();
        ctx.restore();
      }
    }

    // -------------------------------------------------------------------------
    // 4. SIGNATURE 6-CHANNEL PROCEDURAL DEVICES
    // -------------------------------------------------------------------------
    function drawLiquidNumber(cx, cy, text, fontSize, fillU, strokeCol = "#f8fafc", fillCol = "#facc15", t = 0) {
      ctx.save();
      ctx.font = `900 ${fontSize}px ${FONT_BOLD}`;
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      const tw = ctx.measureText(text).width;
      const th = fontSize * 0.92;
      // Hollow outline
      ctx.strokeStyle = strokeCol;
      ctx.lineWidth = Math.max(4, fontSize * 0.028);
      ctx.lineJoin = "round";
      ctx.strokeText(text, cx, cy);
      // Clipped rising liquid fill with gentle sine wave surface
      const u = clamp(fillU, 0, 1);
      if (u > 0.01) {
        ctx.save();
        ctx.beginPath();
        const topY = cy + th * 0.52 - th * 1.08 * u;
        ctx.moveTo(cx - tw * 0.65, cy + th * 0.7);
        ctx.lineTo(cx - tw * 0.65, topY);
        for (let x = -tw * 0.65; x <= tw * 0.65; x += 24) {
          ctx.lineTo(cx + x, topY + Math.sin(x * 0.03 + t * 6) * (u < 0.98 ? 7 : 0));
        }
        ctx.lineTo(cx + tw * 0.65, cy + th * 0.7);
        ctx.closePath();
        ctx.clip();
        ctx.fillStyle = fillCol;
        ctx.fillText(text, cx, cy);
        ctx.restore();
        ctx.strokeStyle = strokeCol;
        ctx.lineWidth = Math.max(3, fontSize * 0.018);
        ctx.strokeText(text, cx, cy);
      }
      ctx.restore();
      trackText("liq_" + text, text, cx - tw / 2, cy - th / 2, tw, th);
    }

    function drawSplitFlap(cx, cy, str, cardW = 76, cardH = 108, gap = 10, accentCol = "#ffffff") {
      const chars = String(str).split("");
      const totalW = chars.length * cardW + (chars.length - 1) * gap;
      const x0 = cx - totalW / 2;
      ctx.save();
      chars.forEach((ch, i) => {
        const x = x0 + i * (cardW + gap);
        const y = cy - cardH / 2;
        if (ch === "," || ch === "." || ch === " ") {
          ctx.fillStyle = accentCol === "#ffffff" ? "#111827" : accentCol;
          ctx.font = `900 ${Math.round(cardH * 0.68)}px ${FONT_MONO}`;
          ctx.textAlign = "center"; ctx.textBaseline = "middle";
          ctx.fillText(ch, x + cardW / 2, cy + 10);
          return;
        }
        // Drop shadow card
        ctx.fillStyle = "rgba(15,23,42,0.22)";
        ctx.fillRect(x + 5, y + 6, cardW, cardH);
        // Top half darker, bottom half slightly lighter
        ctx.fillStyle = "#0f172a";
        ctx.fillRect(x, y, cardW, cardH / 2);
        ctx.fillStyle = "#1e293b";
        ctx.fillRect(x, y + cardH / 2, cardW, cardH / 2);
        ctx.strokeStyle = "#334155"; ctx.lineWidth = 3;
        ctx.strokeRect(x, y, cardW, cardH);
        // Character
        ctx.fillStyle = accentCol;
        ctx.font = `900 ${Math.round(cardH * 0.64)}px ${FONT_MONO}`;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(ch, x + cardW / 2, cy + 2);
        // Center mechanical split hinge line
        ctx.strokeStyle = "#020617"; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(x, cy); ctx.lineTo(x + cardW, cy); ctx.stroke();
      });
      ctx.restore();
      trackText("flap_" + str, str, x0, cy - cardH / 2, totalW, cardH);
    }

    function drawDocumentPlate(imgKey, x, y, w, h, url, scrollFrac, highlights, opts) {
      const im = images[imgKey];
      const o = opts || {};
      const rot = o.rot || 0;
      const scale = o.scale != null ? o.scale : 1;
      if (scale <= 0.02) return;
      ctx.save();
      ctx.translate(x + w / 2, y + h / 2);
      ctx.rotate(rot);
      ctx.scale(scale, scale);
      ctx.translate(-w / 2, -h / 2);
      // Offset drop shadow (zero shadowBlur!)
      ctx.fillStyle = "rgba(15, 23, 42, 0.24)";
      ctx.fillRect(12, 14, w, h);
      // Frame
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = "#111827"; ctx.lineWidth = 4;
      ctx.strokeRect(0, 0, w, h);
      // Browser chrome top bar
      const barH = 38;
      ctx.fillStyle = "#0f172a";
      ctx.fillRect(0, 0, w, barH);
      ["#ef4444", "#f59e0b", "#22c55e"].forEach((col, i) => {
        ctx.fillStyle = col;
        ctx.beginPath(); ctx.arc(20 + i * 20, barH / 2, 6, 0, Math.PI * 2); ctx.fill();
      });
      ctx.fillStyle = "#cbd5e1";
      ctx.font = `700 15px ${FONT_MONO}`;
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText(url || "sec.gov/edgar", 86, barH / 2);

      // Clipped scrolling document body
      const bodyH = h - barH;
      ctx.save();
      ctx.beginPath();
      ctx.rect(2, barH, w - 4, bodyH - 2);
      ctx.clip();
      if (im && im.width) {
        const drawW = w - 4;
        const drawH = drawW * (im.height / im.width);
        const maxScroll = Math.max(0, drawH - bodyH);
        const sy = -maxScroll * clamp(scrollFrac || 0, 0, 1);
        ctx.drawImage(im, 2, barH + sy, drawW, drawH);
        // Highlights & callout boxes anchored in normalized plate coords!
        (highlights || []).forEach((hl) => {
          const prog = clamp(hl.prog != null ? hl.prog : 1, 0, 1);
          if (prog <= 0.01) return;
          const hx = 2 + hl.x * drawW;
          const hy = barH + sy + hl.y * drawH;
          const hw = hl.w * drawW;
          const hh = hl.h * drawH;
          if (hl.kind === "box") {
            ctx.strokeStyle = hl.col || "#dc2626";
            ctx.lineWidth = 5;
            ctx.globalAlpha = prog;
            ctx.strokeRect(hx, hy, hw, hh);
            ctx.globalAlpha = 1;
          } else {
            ctx.save();
            ctx.globalCompositeOperation = "multiply";
            ctx.fillStyle = hl.col || "#fef08a";
            ctx.fillRect(hx, hy, hw * prog, hh);
            ctx.restore();
          }
        });
      }
      ctx.restore();
      ctx.restore();
    }

    function drawSocialCommentCard(x, y, w, h, author, handle, lines, likes, u) {
      const s = easeBack(clamp(u, 0, 1));
      if (s <= 0.02) return;
      ctx.save();
      ctx.translate(x + w / 2, y + h / 2);
      ctx.scale(s, s);
      ctx.translate(-w / 2, -h / 2);
      // Offset shadow
      ctx.fillStyle = "rgba(15,23,42,0.16)";
      ctx.fillRect(10, 12, w, h);
      // Card body
      d.sketchRect(0, 0, w, h, "#ffffff", "#111827", 5, 19);
      // Avatar circle
      ctx.fillStyle = "#2563eb";
      ctx.beginPath(); ctx.arc(46, 46, 24, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#ffffff"; ctx.font = `900 22px ${FONT_SANS}`;
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(author[0], 46, 47);
      // Author + handle
      ctx.textAlign = "left";
      ctx.fillStyle = "#111827"; ctx.font = `800 24px ${FONT_SANS}`;
      ctx.fillText(author, 84, 38);
      ctx.fillStyle = "#64748b"; ctx.font = `600 18px ${FONT_SANS}`;
      ctx.fillText(handle, 84, 64);
      // Body lines
      ctx.fillStyle = "#0f172a"; ctx.font = `700 28px ${FONT_SANS}`;
      (lines || []).forEach((ln, i) => {
        ctx.fillText(ln, 34, 118 + i * 38);
      });
      // Bottom reactions bar
      ctx.fillStyle = "#dc2626"; ctx.font = `800 20px ${FONT_MONO}`;
      ctx.fillText(`😂🔥  ${likes}`, 34, h - 30);
      ctx.restore();
      trackText("soc_" + author, (lines || []).join(" "), x, y, w, h);
    }

    function drawDominoCascade(x0, yBase, items, t, tStart, spacing = 190) {
      ctx.save();
      // Floor line
      ctx.strokeStyle = "#111827"; ctx.lineWidth = 6;
      ctx.beginPath(); ctx.moveTo(x0 - 80, yBase); ctx.lineTo(x0 + items.length * spacing + 90, yBase); ctx.stroke();

      items.forEach((item, i) => {
        const hitAt = tStart + i * 0.55;
        const fallU = easeInOut(inv(t, hitAt, hitAt + 0.45));
        const maxAngle = i === items.length - 1 ? 1.48 : 0.96;
        const angle = fallU * maxAngle;
        const bx = x0 + i * spacing;
        const dw = 66, dh = 225;

        ctx.save();
        ctx.translate(bx, yBase);
        ctx.rotate(angle);
        // Domino tile
        ctx.fillStyle = item.col || "#1e293b";
        ctx.strokeStyle = "#111827"; ctx.lineWidth = 5;
        ctx.fillRect(-dw / 2, -dh, dw, dh);
        ctx.strokeRect(-dw / 2, -dh, dw, dh);
        // White center dot bar
        ctx.fillStyle = "#facc15";
        ctx.fillRect(-dw / 2 + 8, -dh + 16, dw - 16, 10);
        // Vertical label
        ctx.save();
        ctx.translate(0, -dh / 2 + 12);
        ctx.rotate(-Math.PI / 2);
        ctx.fillStyle = "#ffffff";
        ctx.font = `900 20px ${FONT_BOLD}`;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(item.label, 0, 0);
        ctx.restore();
        ctx.restore();
      });
      ctx.restore();
    }

    function drawIsoCubeGrid(cx, cy, rows, cols, litCount, litCol = "#dc2626", dimCol = "#cbd5e1") {
      const cw = 34, ch = 19, cz = 22;
      ctx.save();
      let idx = 0;
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          idx++;
          const lit = idx <= litCount;
          const x = cx + (c - r) * (cw * 0.54);
          const y = cy + (c + r) * (ch * 0.54);
          const topC = lit ? litCol : dimCol;
          const leftC = lit ? "#991b1b" : "#94a3b8";
          const rightC = lit ? "#7f1d1d" : "#64748b";
          const h = lit ? cz * 1.45 : cz;
          // Top face
          ctx.beginPath();
          ctx.moveTo(x, y - h);
          ctx.lineTo(x + cw * 0.5, y + ch * 0.5 - h);
          ctx.lineTo(x, y + ch - h);
          ctx.lineTo(x - cw * 0.5, y + ch * 0.5 - h);
          ctx.closePath();
          ctx.fillStyle = topC; ctx.fill();
          ctx.strokeStyle = "#0f172a"; ctx.lineWidth = 1.4; ctx.stroke();
          // Left face
          ctx.beginPath();
          ctx.moveTo(x - cw * 0.5, y + ch * 0.5 - h);
          ctx.lineTo(x, y + ch - h);
          ctx.lineTo(x, y + ch);
          ctx.lineTo(x - cw * 0.5, y + ch * 0.5);
          ctx.closePath();
          ctx.fillStyle = leftC; ctx.fill(); ctx.stroke();
          // Right face
          ctx.beginPath();
          ctx.moveTo(x + cw * 0.5, y + ch * 0.5 - h);
          ctx.lineTo(x, y + ch - h);
          ctx.lineTo(x, y + ch);
          ctx.lineTo(x + cw * 0.5, y + ch * 0.5);
          ctx.closePath();
          ctx.fillStyle = rightC; ctx.fill(); ctx.stroke();
        }
      }
      ctx.restore();
    }

    function drawConveyorBelt(x, y, w, h, t, speed = 120) {
      ctx.save();
      const r = h / 2;
      ctx.fillStyle = "#334155"; ctx.strokeStyle = "#111827"; ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, r);
      ctx.fill(); ctx.stroke();
      // Moving belt cleats on top edge
      ctx.strokeStyle = "#facc15"; ctx.lineWidth = 4;
      const offset = (t * speed) % 42;
      for (let bx = x + r + offset; bx < x + w - r; bx += 42) {
        ctx.beginPath(); ctx.moveTo(bx, y + 2); ctx.lineTo(bx, y + 14); ctx.stroke();
      }
      // Rotating gear rollers
      const nRoll = Math.max(3, Math.floor(w / 140));
      for (let i = 0; i < nRoll; i++) {
        const rx = lerp(x + r + 8, x + w - r - 8, i / (nRoll - 1));
        const ry = y + r;
        ctx.fillStyle = "#94a3b8"; ctx.strokeStyle = "#111827"; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.arc(rx, ry, r - 10, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        const a = t * 4.5;
        ctx.beginPath();
        ctx.moveTo(rx + Math.cos(a) * (r - 14), ry + Math.sin(a) * (r - 14));
        ctx.lineTo(rx - Math.cos(a) * (r - 14), ry - Math.sin(a) * (r - 14));
        ctx.stroke();
      }
      ctx.restore();
    }

    function drawTornQuoteCard(cx, cy, w, h, quoteLines, source, u) {
      const s = easeBack(clamp(u, 0, 1));
      if (s <= 0.02) return;
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(-0.018);
      ctx.scale(s, s);
      // Offset shadow
      ctx.fillStyle = "rgba(0,0,0,0.34)";
      ctx.fillRect(-w / 2 + 12, -h / 2 + 14, w, h);
      // Paper with jagged torn bottom edge
      ctx.fillStyle = "#fffbeb";
      ctx.strokeStyle = "#111827"; ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.moveTo(-w / 2, -h / 2);
      ctx.lineTo(w / 2, -h / 2);
      ctx.lineTo(w / 2, h / 2 - 14);
      const teeth = 26;
      for (let i = teeth; i >= 0; i--) {
        const tx = -w / 2 + (w * i) / teeth;
        const ty = h / 2 - (i % 2 === 0 ? 14 : 0);
        ctx.lineTo(tx, ty);
      }
      ctx.closePath();
      ctx.fill(); ctx.stroke();
      // Quote lines with golden highlighter strip behind key line
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      quoteLines.forEach((ln, idx) => {
        const ly = -h / 2 + 76 + idx * 54;
        if (ln.hl) {
          ctx.fillStyle = "#fef08a";
          const mw = w * 0.78;
          ctx.fillRect(-mw / 2, ly - 22, mw * clamp((u - 0.35) / 0.45, 0, 1), 44);
        }
        ctx.fillStyle = ln.col || "#111827";
        ctx.font = `italic 900 ${ln.size || 38}px ${FONT_SERIF}`;
        ctx.fillText(ln.txt, 0, ly);
      });
      if (source) {
        ctx.fillStyle = "#b91c1c";
        ctx.font = `800 20px ${FONT_MONO}`;
        ctx.fillText(source.toUpperCase(), 0, h / 2 - 44);
      }
      ctx.restore();
      trackText("quote", quoteLines.map(q => q.txt).join(" "), cx - w / 2, cy - h / 2, w, h);
    }

    function drawHeadline(text, y = 108, opts = {}) {
      const col = opts.col || "#111827";
      const size = opts.size || 58;
      const x = opts.x != null ? opts.x : W / 2;
      ctx.save();
      ctx.font = `900 ${size}px ${FONT_BOLD}`;
      ctx.textAlign = opts.align || "center";
      ctx.textBaseline = "middle";
      const tw = ctx.measureText(text).width;
      if (opts.bg) {
        ctx.fillStyle = opts.bg;
        ctx.fillRect(x - tw / 2 - 22, y - size * 0.65, tw + 44, size * 1.3);
      }
      ctx.fillStyle = col;
      ctx.fillText(text, x, y);
      if (opts.underline) {
        d.sketchLine(x - tw / 2, y + size * 0.62, x + tw / 2, y + size * 0.58, opts.underline, 8, 77);
      }
      ctx.restore();
      trackText("hl_" + y, text, x - tw / 2, y - size / 2, tw, size);
    }

    function drawParticleBurst(cx, cy, t, tBurst, col = "#facc15", count = 16) {
      const lt = t - tBurst;
      if (lt < 0 || lt > 0.85) return;
      const u = lt / 0.85;
      ctx.save();
      ctx.globalAlpha = 1 - u;
      for (let i = 0; i < count; i++) {
        const ang = (i / count) * Math.PI * 2 + rand(i * 7) * 0.3;
        const spd = 110 + rand(i * 13) * 240;
        const px = cx + Math.cos(ang) * spd * u;
        const py = cy + Math.sin(ang) * spd * u + 120 * u * u;
        ctx.fillStyle = i % 2 === 0 ? col : "#ef4444";
        ctx.fillRect(px - 6, py - 6, 12, 12);
      }
      ctx.restore();
    }

    return {
      W, H, ctx, FONT_SANS, FONT_BOLD, FONT_MONO, FONT_HAND, FONT_SERIF,
      resetTexts, trackText, getTexts,
      drawEditorialCanvas, drawCuttingMat, drawObsidianStage, drawNakedWhite,
      withCamera, drawCrimsonSlashWipe, drawChapterCard,
      drawActor, drawLiquidNumber, drawSplitFlap, drawDocumentPlate,
      drawSocialCommentCard, drawDominoCascade, drawIsoCubeGrid,
      drawConveyorBelt, drawTornQuoteCard, drawHeadline, drawParticleBurst,
    };
  }

  global.EP2 = { create };
})(window);
