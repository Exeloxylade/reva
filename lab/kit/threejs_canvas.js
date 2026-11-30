/* threejs_canvas.js - REVA Studio Three.js Engine (Simple-Realistic default style).
 *
 * Self-contained pipeline (requires ONLY three.min.js; zero external W3 dependency):
 *   1. Style presets: "simple-realistic" (the ONE measured & approved style). New presets are only
 *      added via RevaCanvas.registerStyle(...) after a style is learned from a reference video.
 *   2. Self-contained 2x SSAA post-process (WebGL1 + WebGL2 compatible):
 *        - 16-tap 2-Ring Depth Contact AO (automatic crevice/under-bar grounding)
 *        - Optional engine capabilities (OFF by default): 24-tap Physical DoF / screen-band blur,
 *          silhouette ink (fixed or own-color), linear contrast / saturation / warmth / vignette
 *        - ACES Filmic + sRGB output
 *   3. Runtime directing helpers: setCam, shadowAt, setSunAzimuth, setDof, setTiltBand, getTexts (window.TEXTS)
 */
(function (global) {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";
  const V = (x, y, z) => new THREE.Vector3(x, y, z);

  /* Built-in Pluggable Visual Style Presets */
  const STYLES = {
    "simple-realistic": {
      outline: false,
      inkK: 0.0,
      ownColorInk: 0.0,
      ink: 0x2e2925,
      line: 1.45,
      depthK: 0.01,
      normK: 0.54,
      sunK: 1.18,
      sunColor: 0xfff9ee,
      sunDir: [24, 36, 18],
      hemi: [0xeff5fc, 0x7c7466, 0.36],
      fillK: 0.12,
      fillColor: 0xcfe2f5,
      fillDir: [-45, 38, -42],
      exposure: 0.86,
      aoStrength: 0.34,
      aoRadius: 11.0,
      shadowRadius: 2.4,
      skyGrad: ["#b8cad8", "#dae4ec", "#eef2f5"],
      fogColor: 0xdde6ed,
      fov: 30,
      sat: 1.0,
      contrast: 1.0,
      vignette: 0.0,
      warmth: 0.0,
      dofAmount: 0.0,
      dofFocus: 5.5,
      dofAperture: 0.0,
      tiltBandY: 0.5,
      tiltBandW: 0.13,
      tiltAmp: 0.0,
      envMode: "daylight",
      hudTheme: "light",
    },
  };

  function registerStyle(slug, preset) {
    if (!slug || !preset) return null;
    const key = String(slug).trim().toLowerCase();
    STYLES[key] = Object.assign({}, STYLES["simple-realistic"], preset);
    return STYLES[key];
  }

  function mulberry32(seed) {
    let a = seed | 0;
    return function () {
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function markNoInk(obj, flag = true) {
    if (!obj) return obj;
    obj.traverse((ch) => {
      ch.userData = ch.userData || {};
      ch.userData.noInk = flag;
    });
    return obj;
  }

  function _ensureStyles() {
    if (document.getElementById("reva-canvas-style")) return;
    const st = document.createElement("style");
    st.id = "reva-canvas-style";
    st.textContent = `
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body {
        width: 100%; height: 100%; overflow: hidden;
        background: #dce5ec;
        font-family: "Inter", "Segoe UI", Arial, sans-serif;
      }
      body.rc-dark { background: #0b0e14; }
      #stage, canvas, svg#lines, #hud-host {
        position: fixed; inset: 0; width: 100%; height: 100%;
        display: block; pointer-events: none;
      }
      #rc-header {
        position: fixed; top: 124px; left: 50%; transform: translateX(-50%);
        z-index: 30; pointer-events: none;
      }
      #rc-pill {
        display: inline-flex; align-items: center; gap: 18px;
        padding: 12px 34px 12px 14px; border-radius: 999px;
        background: rgba(255, 255, 255, 0.97);
        box-shadow: 0 10px 28px rgba(18, 28, 42, 0.14);
        font-weight: 800; font-size: 38px; line-height: 1.1;
        color: #14171c; white-space: nowrap;
      }
      body.rc-dark #rc-pill {
        background: rgba(20, 26, 36, 0.94);
        border: 1.5px solid rgba(148, 163, 184, 0.28);
        color: #f1f5f9;
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.48);
      }
      #rc-pill .rc-num {
        width: 54px; height: 54px; border-radius: 50%;
        background: #1e88e5; color: #ffffff;
        display: inline-flex; align-items: center; justify-content: center;
        font-size: 31px; font-weight: 800; flex: 0 0 auto;
      }
      body.rc-dark #rc-pill .rc-num { background: #0ea5e9; }
      #rc-caption {
        position: fixed; bottom: 190px; left: 50%; transform: translateX(-50%);
        z-index: 30; pointer-events: none;
        width: max-content; max-width: calc(100% - 72px);
        padding: 15px 30px; border-radius: 18px;
        background: rgba(24, 28, 34, 0.92);
        box-shadow: 0 10px 26px rgba(10, 14, 20, 0.24);
        color: #ffffff; font-weight: 700; font-size: 34px; line-height: 1.25;
        white-space: normal; text-align: center;
      }
      body.rc-dark #rc-caption {
        background: rgba(15, 20, 28, 0.94);
        border: 1px solid rgba(148, 163, 184, 0.22);
      }
      .rtag {
        position: absolute; padding: 9px 22px; border-radius: 14px;
        font-weight: 800; font-size: 28px; line-height: 1.18;
        color: #ffffff; background: #1e293b;
        box-shadow: 0 6px 18px rgba(15, 23, 42, 0.22);
        white-space: pre-line; text-align: center; letter-spacing: -0.01em;
      }
      body.rc-dark .rtag {
        background: rgba(24, 32, 46, 0.96);
        border: 1px solid rgba(148, 163, 184, 0.30);
        box-shadow: 0 8px 22px rgba(0, 0, 0, 0.46);
      }
      .rtag.green { background: #12985d; }
      .rtag.blue  { background: #248bf0; }
      .rtag.red   { background: #e13b33; }
      .rtag.gray, .rtag.muted { background: #96989c; }
      .rtag.amber { background: #d97706; }
      body.rc-dark .rtag.green { background: #0f8a54; }
      body.rc-dark .rtag.blue  { background: #0284c7; }
      body.rc-dark .rtag.red   { background: #dc2626; }
      .rtag.num-badge {
        width: 34px; height: 34px; padding: 0; border-radius: 50%;
        background: #ffffff; color: #1e88e5; border: 3px solid #1e88e5;
        font-size: 20px; font-weight: 800;
        display: flex; align-items: center; justify-content: center;
        box-shadow: 0 3px 10px rgba(15, 23, 42, 0.20);
      }
      body.rc-dark .rtag.num-badge {
        background: #0f172a; color: #38bdf8; border-color: #38bdf8;
      }
    `;
    document.head.appendChild(st);
  }

  /* Soft vertical sky-to-horizon cyclorama background texture */
  function buildSkyBackdropTex(topHex = "#b8cad8", midHex = "#dae4ec", botHex = "#eef2f5") {
    if (Array.isArray(topHex)) {
      const arr = topHex;
      topHex = arr[0] || "#b8cad8";
      midHex = arr[1] || arr[0] || "#dae4ec";
      botHex = arr[2] || arr[1] || "#eef2f5";
    }
    const c = document.createElement("canvas");
    c.width = 16;
    c.height = 512;
    const g = c.getContext("2d");
    const gr = g.createLinearGradient(0, 0, 0, 512);
    gr.addColorStop(0.0, topHex);
    gr.addColorStop(0.55, midHex);
    gr.addColorStop(1.0, botHex);
    g.fillStyle = gr;
    g.fillRect(0, 0, 16, 512);
    const tex = new THREE.CanvasTexture(c);
    if (THREE.sRGBEncoding) tex.encoding = THREE.sRGBEncoding;
    return tex;
  }

  /* Procedural Soft Daylight Sky-Dome Environment Map (gives satin steel highlights without chrome glare) */
  function buildDaylightEnv(renderer) {
    const c = document.createElement("canvas");
    c.width = 256;
    c.height = 128;
    const g = c.getContext("2d");
    const gr = g.createLinearGradient(0, 0, 0, 128);
    gr.addColorStop(0.0, "#eef5fc");
    gr.addColorStop(0.45, "#f9f7f1");
    gr.addColorStop(0.55, "#c5d9b2");
    gr.addColorStop(1.0, "#8ba66e");
    g.fillStyle = gr;
    g.fillRect(0, 0, 256, 128);
    const sunGrad = g.createRadialGradient(78, 34, 4, 78, 34, 42);
    sunGrad.addColorStop(0.0, "rgba(255, 253, 244, 0.96)");
    sunGrad.addColorStop(1.0, "rgba(255, 253, 244, 0.0)");
    g.fillStyle = sunGrad;
    g.fillRect(28, 0, 100, 84);
    const tex = new THREE.CanvasTexture(c);
    tex.mapping = THREE.EquirectangularReflectionMapping;
    if (THREE.sRGBEncoding) tex.encoding = THREE.sRGBEncoding;
    const pmrem = new THREE.PMREMGenerator(renderer);
    const env = pmrem.fromEquirectangular(tex).texture;
    tex.dispose();
    pmrem.dispose();
    return env;
  }

  /* Dual-Softbox Dark Studio Environment Map (optional envMode: "studio-dark" for dark-backdrop scenes) */
  function buildStudioEnv(renderer) {
    const c = document.createElement("canvas");
    c.width = 256;
    c.height = 128;
    const g = c.getContext("2d");
    const gr = g.createLinearGradient(0, 0, 0, 128);
    gr.addColorStop(0.0, "#243042");
    gr.addColorStop(0.48, "#151c27");
    gr.addColorStop(1.0, "#090c12");
    g.fillStyle = gr;
    g.fillRect(0, 0, 256, 128);
    // Overhead cool key softbox
    const box1 = g.createRadialGradient(84, 30, 4, 84, 30, 44);
    box1.addColorStop(0.0, "rgba(232, 242, 255, 0.95)");
    box1.addColorStop(0.5, "rgba(180, 208, 245, 0.35)");
    box1.addColorStop(1.0, "rgba(180, 208, 245, 0.0)");
    g.fillStyle = box1;
    g.fillRect(24, 0, 120, 80);
    // Opposite warm amber rim softbox
    const box2 = g.createRadialGradient(204, 52, 4, 204, 52, 36);
    box2.addColorStop(0.0, "rgba(255, 212, 168, 0.85)");
    box2.addColorStop(1.0, "rgba(255, 212, 168, 0.0)");
    g.fillStyle = box2;
    g.fillRect(160, 14, 90, 80);
    const tex = new THREE.CanvasTexture(c);
    tex.mapping = THREE.EquirectangularReflectionMapping;
    if (THREE.sRGBEncoding) tex.encoding = THREE.sRGBEncoding;
    const pmrem = new THREE.PMREMGenerator(renderer);
    const env = pmrem.fromEquirectangular(tex).texture;
    tex.dispose();
    pmrem.dispose();
    return env;
  }

  /* Soft Radial Contact AO Disc (Grounds Vertical Rebars & Posts like Real Blender GTAO) */
  function makeAoDisc(radius, opacity = 0.36) {
    const c = document.createElement("canvas");
    c.width = 128;
    c.height = 128;
    const g = c.getContext("2d");
    const gr = g.createRadialGradient(64, 64, 12, 64, 64, 60);
    gr.addColorStop(0.0, `rgba(26, 22, 18, ${opacity})`);
    gr.addColorStop(0.55, `rgba(26, 22, 18, ${(opacity * 0.42).toFixed(3)})`);
    gr.addColorStop(1.0, "rgba(26, 22, 18, 0)");
    g.fillStyle = gr;
    g.fillRect(0, 0, 128, 128);
    const tex = new THREE.CanvasTexture(c);
    const m = new THREE.Mesh(
      new THREE.PlaneGeometry(radius * 2, radius * 2),
      new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false })
    );
    m.rotation.x = -Math.PI / 2;
    markNoInk(m, true);
    return m;
  }

  /* Soft Contact AO Shadow Ribbon Underneath a Horizontal Stirrup Loop */
  function makeStirrupAoShadow(c, rMain, rS, extFactor = 6.0, ySurf = 1.028, opacity = 0.3) {
    const d = rS * 2.0;
    const R = Math.max(rMain + rS, 2.5 * d);
    const lExt = extFactor * d;
    const half = c + R + rS * 2.6;
    const sz = 512;
    const cv = document.createElement("canvas");
    cv.width = sz;
    cv.height = sz;
    const g = cv.getContext("2d");
    const toPx = (v) => (v / (half * 2) + 0.5) * sz;

    const pts = [];
    function arc(cx, cz, a0, a1, n) {
      for (let i = 0; i <= n; i++) {
        const a = a0 + (a1 - a0) * (i / n);
        pts.push([cx + Math.cos(a) * R, cz + Math.sin(a) * R]);
      }
    }
    const dir = -Math.SQRT1_2;
    const tanA = [c + Math.cos(-Math.PI * 0.25) * R, c + Math.sin(-Math.PI * 0.25) * R];
    pts.push([tanA[0] + dir * lExt, tanA[1] + dir * lExt], tanA);
    arc(c, c, -Math.PI * 0.25, Math.PI * 0.5, 10);
    arc(-c, c, Math.PI * 0.5, Math.PI, 8);
    arc(-c, -c, Math.PI, Math.PI * 1.5, 8);
    arc(c, -c, -Math.PI * 0.5, 0, 8);
    arc(c, c, 0, Math.PI * 0.75, 10);
    const tanB = [c + Math.cos(Math.PI * 0.75) * R, c + Math.sin(Math.PI * 0.75) * R];
    pts.push([tanB[0] + dir * lExt, tanB[1] + dir * lExt]);

    g.save();
    g.filter = "blur(10px)";
    g.strokeStyle = `rgba(30, 24, 18, ${opacity})`;
    g.lineWidth = Math.max(14, ((rS * 3.8) / (half * 2)) * sz);
    g.lineCap = "round";
    g.lineJoin = "round";
    g.beginPath();
    pts.forEach(([px, pz], idx) => {
      if (idx === 0) g.moveTo(toPx(px), toPx(pz));
      else g.lineTo(toPx(px), toPx(pz));
    });
    g.stroke();
    g.restore();

    const tex = new THREE.CanvasTexture(cv);
    const m = new THREE.Mesh(
      new THREE.PlaneGeometry(half * 2, half * 2),
      new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false })
    );
    m.rotation.x = -Math.PI / 2;
    m.position.set(0.05, ySurf, 0.05);
    markNoInk(m, true);
    return m;
  }

  /* Fresh Natural Sunlit Olive-Meadow Grass Diorama + Delicate Blades + Optional Layered Soil Base */
  function buildCozyGrassDiorama(clearHalf, noInkArr, opts = {}) {
    const grp = new THREE.Group();
    const lawnSize = opts.size || 18;
    const tuftRadius = opts.tuftArea || 11.2;
    const tuftCount = opts.tuftCount || 195;
    const withSoil = opts.withSoil !== false;

    const cv = document.createElement("canvas");
    cv.width = 256;
    cv.height = 256;
    const g = cv.getContext("2d");
    g.fillStyle = "#769c46";
    g.fillRect(0, 0, 256, 256);
    const rng = mulberry32(77);
    for (let i = 0; i < 100; i++) {
      g.fillStyle = rng() > 0.5 ? "rgba(134, 174, 78, 0.18)" : "rgba(88, 124, 48, 0.16)";
      g.beginPath();
      g.arc(rng() * 256, rng() * 256, 12 + rng() * 32, 0, Math.PI * 2);
      g.fill();
    }
    const lawnTex = new THREE.CanvasTexture(cv);
    lawnTex.wrapS = lawnTex.wrapT = THREE.RepeatWrapping;
    lawnTex.repeat.set(3, 3);
    if (THREE.sRGBEncoding) lawnTex.encoding = THREE.sRGBEncoding;

    const lawnH = withSoil ? 0.18 : 0.28;
    const lawn = new THREE.Mesh(
      new THREE.BoxGeometry(lawnSize, lawnH, lawnSize),
      new THREE.MeshStandardMaterial({ map: lawnTex, roughness: 0.92, metalness: 0.0, envMapIntensity: 0.06 })
    );
    lawn.position.y = -lawnH * 0.5;
    lawn.receiveShadow = true;
    grp.add(lawn);
    markNoInk(lawn, true);
    if (noInkArr) noInkArr.push(lawn);

    if (withSoil) {
      const soilH = opts.soilHeight || 0.72;
      const soilMat =
        global.RevaPBR && global.RevaPBR.createSoilCutawayMaterial
          ? global.RevaPBR.createSoilCutawayMaterial({ rep: 2 })
          : new THREE.MeshStandardMaterial({ color: 0x8e663d, roughness: 0.94, metalness: 0.0, envMapIntensity: 0.06 });
      const soil = new THREE.Mesh(new THREE.BoxGeometry(lawnSize, soilH, lawnSize), soilMat);
      soil.position.y = -lawnH - soilH * 0.5;
      soil.receiveShadow = true;
      grp.add(soil);
      markNoInk(soil, true);
      if (noInkArr) noInkArr.push(soil);
    }

    const pos = [];
    const col = [];
    const rng2 = mulberry32(42);
    const cBase = new THREE.Color(0x3a561d);
    const cTip = new THREE.Color(0x749c40);
    if (cBase.convertSRGBToLinear) {
      cBase.convertSRGBToLinear();
      cTip.convertSRGBToLinear();
    }

    for (let t = 0; t < tuftCount; t++) {
      const gx = (rng2() - 0.5) * tuftRadius;
      const gz = (rng2() - 0.5) * tuftRadius;
      if (clearHalf > 0 && Math.abs(gx) < clearHalf + 0.16 && Math.abs(gz) < clearHalf + 0.16) continue;
      const blades = 3 + Math.floor(rng2() * 2);
      for (let b = 0; b < blades; b++) {
        const ang = (b / blades) * Math.PI * 2 + (rng2() - 0.5) * 0.6;
        const h = 0.15 + rng2() * 0.14;
        const w = 0.016 + rng2() * 0.006;
        const lean = 0.05 + rng2() * 0.07;
        const ca = Math.cos(ang);
        const sa = Math.sin(ang);
        const bx = gx + ca * 0.02;
        const bz = gz + sa * 0.02;
        const p0 = [bx - sa * w, 0.0, bz + ca * w];
        const p1 = [bx + sa * w, 0.0, bz - ca * w];
        const p2 = [bx + ca * lean, h, bz + sa * lean];
        for (const [pt, vc] of [
          [p0, cBase],
          [p1, cBase],
          [p2, cTip],
        ]) {
          pos.push(pt[0], pt[1], pt[2]);
          col.push(vc.r, vc.g, vc.b);
        }
      }
    }

    const tuftGeo = new THREE.BufferGeometry();
    tuftGeo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    tuftGeo.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
    tuftGeo.computeVertexNormals();
    const tufts = new THREE.Mesh(
      tuftGeo,
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.9,
        metalness: 0.0,
        envMapIntensity: 0.06,
        side: THREE.DoubleSide,
      })
    );
    tufts.castShadow = true;
    tufts.receiveShadow = true;
    grp.add(tufts);
    markNoInk(tufts, true);
    if (noInkArr) noInkArr.push(tufts);
    return grp;
  }

  /* Post-Processing GLSL Shader (WebGL1 + WebGL2 compatible):
   *   0. Optional 24-Tap Physical DoF + Tilt-Shift Band (with bleed guard)
   *   1. 16-Tap 2-Ring Depth Contact AO
   *   2. Optional Silhouette/Crease Ink Contour (fixed ink or own-color blend)
   *   3. Optional Linear Contrast / Saturation / Warmth + ACES Filmic + Vignette + sRGB
   */
  function _buildPostPass(rtW, rtH, camera, opts) {
    const postScene = new THREE.Scene();
    const postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const inkCol = new THREE.Color(opts.ink != null ? opts.ink : 0x2e2925);
    const mat = new THREE.ShaderMaterial({
      uniforms: {
        tColor: { value: null },
        tDepth: { value: null },
        tNorm: { value: null },
        uTexel: { value: new THREE.Vector2(1 / rtW, 1 / rtH) },
        uSsaa: { value: opts.ssaa || 2 },
        uNear: { value: camera.near },
        uFar: { value: camera.far },
        uAoStrength: { value: opts.aoStrength != null ? opts.aoStrength : 0.34 },
        uAoRadius: { value: opts.aoRadius != null ? opts.aoRadius : 11.0 },
        uDepthK: { value: opts.depthK != null ? opts.depthK : 0.01 },
        uNormK: { value: opts.normK != null ? opts.normK : 0.54 },
        uLine: { value: opts.line != null ? opts.line : 1.45 },
        inkK: { value: opts.inkK != null ? opts.inkK : opts.outline === true ? 0.5 : 0.0 },
        uOwnColorInk: { value: opts.ownColorInk != null ? opts.ownColorInk : 0.0 },
        uInkColor: { value: inkCol },
        uOutline: { value: opts.outline === true ? 1.0 : 0.0 },
        uExposure: { value: opts.exposure != null ? opts.exposure : 0.86 },
        uDofAmount: { value: opts.dofAmount != null ? opts.dofAmount : 0.0 },
        uDofFocus: { value: opts.dofFocus != null ? opts.dofFocus : 5.5 },
        uDofAperture: { value: opts.dofAperture != null ? opts.dofAperture : 0.0 },
        uTiltBandY: { value: opts.tiltBandY != null ? opts.tiltBandY : 0.5 },
        uTiltBandW: { value: opts.tiltBandW != null ? opts.tiltBandW : 0.13 },
        uTiltAmp: { value: opts.tiltAmp != null ? opts.tiltAmp : 0.0 },
        uSat: { value: opts.sat != null ? opts.sat : 1.0 },
        uContrast: { value: opts.contrast != null ? opts.contrast : 1.0 },
        uVignette: { value: opts.vignette != null ? opts.vignette : 0.0 },
        uWarmth: { value: opts.warmth != null ? opts.warmth : 0.0 },
      },
      vertexShader: `
        varying vec2 vUv;
        void main() {
          vUv = uv;
          gl_Position = vec4(position.xy, 0.0, 1.0);
        }
      `,
      fragmentShader: `
        precision highp float;
        varying vec2 vUv;
        uniform sampler2D tColor;
        uniform sampler2D tDepth;
        uniform sampler2D tNorm;
        uniform vec2 uTexel;
        uniform float uSsaa;
        uniform float uNear;
        uniform float uFar;
        uniform float uAoStrength;
        uniform float uAoRadius;
        uniform float uDepthK;
        uniform float uNormK;
        uniform float uLine;
        uniform float inkK;
        uniform float uOwnColorInk;
        uniform vec3 uInkColor;
        uniform float uOutline;
        uniform float uExposure;
        uniform float uDofAmount;
        uniform float uDofFocus;
        uniform float uDofAperture;
        uniform float uTiltBandY;
        uniform float uTiltBandW;
        uniform float uTiltAmp;
        uniform float uSat;
        uniform float uContrast;
        uniform float uVignette;
        uniform float uWarmth;

        float linDepth(vec2 uv) {
          float z = texture2D(tDepth, clamp(uv, vec2(0.0), vec2(1.0))).x;
          float ndc = z * 2.0 - 1.0;
          return (2.0 * uNear * uFar) / max(0.0001, (uFar + uNear - ndc * (uFar - uNear)));
        }

        float calcCoc(vec2 uv, float d) {
          float phys = (uDofAperture > 0.001 && uDofAmount > 0.001)
            ? uDofAperture * abs(1.0 / max(0.2, uDofFocus) - 1.0 / max(0.2, d)) * 120.0 * uDofAmount
            : 0.0;
          float dy = abs(uv.y - uTiltBandY);
          float tilt = (uTiltAmp > 0.001)
            ? uTiltAmp * pow(max(0.0, dy - uTiltBandW) / 0.5, 1.2)
            : 0.0;
          return min(24.0, max(phys, tilt));
        }

        vec3 acesFilm(vec3 x) {
          float a = 2.51, b = 0.03, c = 2.43, d = 0.59, e = 0.14;
          return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
        }

        void main() {
          vec4 base = texture2D(tColor, vUv);
          vec3 rgb = base.rgb;
          float dc = linDepth(vUv);
          float isGeo = step(dc, uFar * 0.94);

          // 0. Optional 24-Tap Physical DoF + Tilt-Shift Band (zero cost when disabled)
          if (uTiltAmp > 0.001 || (uDofAmount > 0.001 && uDofAperture > 0.001)) {
            float coc = calcCoc(vUv, dc);
            if (coc > 0.35) {
              vec3 acc = rgb;
              float wsum = 1.0;
              for (int i = 0; i < 24; i++) {
                float fi = float(i);
                float rad = coc * sqrt((fi + 0.5) / 24.0);
                float ang = fi * 2.3999632;
                vec2 suv = clamp(vUv + vec2(cos(ang), sin(ang)) * rad * uTexel * uSsaa, vec2(0.0), vec2(1.0));
                float ds = linDepth(suv);
                float sCoc = calcCoc(suv, ds);
                float allow = (ds > dc + 0.15 && coc < 2.5) ? 0.0 : 1.0;
                float w = allow * smoothstep(rad - 1.5, rad + 0.5, max(sCoc, coc * 0.65) + 0.5);
                acc += texture2D(tColor, suv).rgb * w;
                wsum += w;
              }
              rgb = acc / max(0.0001, wsum);
            }
          }

          // 1. 2-Ring 16-Tap Multi-Scale Depth GTAO (tight contact crevices + wide architectural corners)
          if (uAoStrength > 0.001 && isGeo > 0.5) {
            vec2 dirs[8];
            dirs[0] = vec2( 0.924,  0.383);
            dirs[1] = vec2(-0.383,  0.924);
            dirs[2] = vec2(-0.924, -0.383);
            dirs[3] = vec2( 0.383, -0.924);
            dirs[4] = vec2( 0.707, -0.707);
            dirs[5] = vec2(-0.707,  0.707);
            dirs[6] = vec2( 0.707,  0.707);
            dirs[7] = vec2(-0.707, -0.707);

            float occTight = 0.0;
            float occWide = 0.0;
            float r1 = uAoRadius * 0.45;
            float r2 = uAoRadius * 1.90;
            for (int i = 0; i < 8; i++) {
              float d1 = linDepth(vUv + dirs[i] * uTexel * r1);
              float df1 = dc - d1;
              occTight += smoothstep(0.65, 0.02, abs(df1)) * smoothstep(0.008, 0.14, df1);

              float d2 = linDepth(vUv + dirs[i] * uTexel * r2);
              float df2 = dc - d2;
              occWide += smoothstep(2.00, 0.08, abs(df2)) * smoothstep(0.030, 0.55, df2);
            }
            float occ = (occTight * 0.65 + occWide * 0.50) / 8.0;
            float ao = 1.0 - clamp(occ * uAoStrength, 0.0, 0.60);
            rgb *= ao;
          }

          // 2. Silhouette & Crease Ink Contour Pass (supports fixed or own-color dark ink)
          if (uOutline > 0.5 && inkK > 0.001) {
            vec2 s = uTexel * uLine;
            float dN = linDepth(vUv + vec2(0.0,  s.y));
            float dS = linDepth(vUv + vec2(0.0, -s.y));
            float dE = linDepth(vUv + vec2( s.x, 0.0));
            float dW = linDepth(vUv + vec2(-s.x, 0.0));
            float dEdge = (abs(dN - dc) + abs(dS - dc) + abs(dE - dc) + abs(dW - dc)) / max(1.0, dc);
            float inkD = smoothstep(uDepthK * 0.8, uDepthK * 2.4, dEdge);

            vec4 nc = texture2D(tNorm, vUv);
            vec4 nN = texture2D(tNorm, vUv + vec2(0.0,  s.y));
            vec4 nS = texture2D(tNorm, vUv + vec2(0.0, -s.y));
            vec4 nE = texture2D(tNorm, vUv + vec2( s.x, 0.0));
            vec4 nW = texture2D(tNorm, vUv + vec2(-s.x, 0.0));
            float mask = nc.a * nN.a * nS.a * nE.a * nW.a;
            float nDiff = length(nN.rgb - nc.rgb) + length(nS.rgb - nc.rgb) + length(nE.rgb - nc.rgb) + length(nW.rgb - nc.rgb);
            float inkN = mask * smoothstep(uNormK * 0.7, uNormK * 1.6, nDiff);

            float ink = clamp(max(inkD, inkN * 0.72), 0.0, 1.0) * inkK;
            vec3 inkTone = mix(uInkColor, rgb * 0.45, clamp(uOwnColorInk, 0.0, 1.0));
            rgb = mix(rgb, inkTone, ink);
          }

          // 3. Optional Linear Grade + ACES Filmic Tone Mapping + Optional Vignette + sRGB Gamma
          if (abs(uContrast - 1.0) > 0.001) {
            rgb = max(vec3(0.0), (rgb - vec3(0.18)) * uContrast + vec3(0.18));
          }
          if (abs(uSat - 1.0) > 0.001) {
            float luma = dot(rgb, vec3(0.2126, 0.7152, 0.0722));
            rgb = max(vec3(0.0), mix(vec3(luma), rgb, uSat));
          }
          if (abs(uWarmth) > 0.001) {
            rgb *= mix(vec3(1.0), vec3(1.06, 1.01, 0.92), clamp(uWarmth * 4.0, 0.0, 1.0));
          }
          rgb = acesFilm(rgb * uExposure);
          if (uVignette > 0.001) {
            vec2 dv = vUv - vec2(0.5);
            dv.x *= 1.15;
            rgb *= 1.0 - uVignette * smoothstep(0.28, 0.88, length(dv));
          }
          rgb = pow(rgb, vec3(1.0 / 2.2));
          gl_FragColor = vec4(rgb, 1.0);
        }
      `,
      depthTest: false,
      depthWrite: false,
    });
    postScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat));
    return { scene: postScene, camera: postCam, material: mat, uniforms: mat.uniforms };
  }

  /* Boot Self-Contained REVA Three.js Canvas */
  function boot(opts = {}) {
    _ensureStyles();
    const qs = new URLSearchParams(location.search);
    const reqStyle = String(opts.style || qs.get("style") || "simple-realistic").trim().toLowerCase();
    const activeStyle = STYLES[reqStyle] ? reqStyle : "simple-realistic";
    const merged = Object.assign({}, STYLES["simple-realistic"], STYLES[activeStyle]);
    for (const k in opts) {
      if (opts[k] !== undefined) merged[k] = opts[k];
    }

    const hudTheme = merged.hudTheme || "light";
    if (document.body) {
      document.body.classList.toggle("rc-dark", hudTheme === "dark");
    }

    const W = parseInt(merged.W || merged.w || qs.get("w") || "1080", 10);
    const H = parseInt(merged.H || merged.h || qs.get("h") || "1920", 10);
    const ssaa = Math.max(1, Math.min(2, merged.ssaa || 2));
    merged.ssaa = ssaa;
    const tInit = parseFloat(qs.get("t") || "0") || 0;

    let stage = merged.host || document.getElementById("stage");
    if (!stage) {
      stage = document.createElement("div");
      stage.id = "stage";
      document.body.appendChild(stage);
    }

    let svg = document.getElementById("lines");
    if (!svg) {
      svg = document.createElementNS(NS, "svg");
      svg.id = "lines";
      document.body.appendChild(svg);
    }
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("preserveAspectRatio", "none");

    let hudHost = document.getElementById("hud-host") || document.getElementById("chips");
    if (!hudHost) {
      hudHost = document.createElement("div");
      hudHost.id = "hud-host";
      document.body.appendChild(hudHost);
    }

    let hdr = document.getElementById("rc-header");
    if (!hdr) {
      hdr = document.createElement("div");
      hdr.id = "rc-header";
      const pill = document.createElement("div");
      pill.id = "rc-pill";
      const numEl = document.createElement("span");
      numEl.className = "rc-num";
      numEl.id = "rc-num";
      const titleEl = document.createElement("span");
      titleEl.id = "rc-title";
      pill.append(numEl, titleEl);
      hdr.appendChild(pill);
      document.body.appendChild(hdr);
    }
    let cap = document.getElementById("rc-caption");
    if (!cap) {
      cap = document.createElement("div");
      cap.id = "rc-caption";
      document.body.appendChild(cap);
    }

    function setHeader(num, title) {
      const nEl = document.getElementById("rc-num");
      const tEl = document.getElementById("rc-title");
      const hEl = document.getElementById("rc-header");
      if (nEl) nEl.textContent = num != null ? String(num) : "";
      if (nEl) nEl.style.display = num === "" || num == null ? "none" : "inline-flex";
      if (tEl) tEl.textContent = title || "";
      if (hEl) hEl.style.display = title || num != null ? "block" : "none";
    }
    function setCaption(txt) {
      const cEl = document.getElementById("rc-caption");
      if (!cEl) return;
      cEl.textContent = txt || "";
      cEl.style.display = txt ? "block" : "none";
    }
    setHeader(merged.headerNum, merged.headerTitle);
    setCaption(merged.caption || "");

    const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(1);
    renderer.setSize(W, H, false);
    renderer.shadowMap.enabled = merged.shadows !== false;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.NoToneMapping;
    stage.innerHTML = "";
    stage.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const skyBg = merged.sky != null ? new THREE.Color(merged.sky) : buildSkyBackdropTex(merged.skyGrad);
    scene.background = skyBg;
    if (merged.fog !== false) {
      scene.fog = new THREE.Fog(merged.fogColor != null ? merged.fogColor : 0xdde6ed, 42, 165);
    }
    scene.environment = merged.envMode === "studio-dark" ? buildStudioEnv(renderer) : buildDaylightEnv(renderer);

    const camera = new THREE.PerspectiveCamera(merged.fov || 30, W / H, merged.near || 0.2, merged.far || 190);
    camera.position.set(3.4, 3.8, 4.2);
    camera.lookAt(0, 1.0, 0);

    const hemiSpec = merged.hemi || [0xeff5fc, 0x7c7466, 0.36];
    const hemi = new THREE.HemisphereLight(hemiSpec[0], hemiSpec[1], hemiSpec[2]);
    scene.add(hemi);

    const curSunDir = (merged.sunDir || [24, 36, 18]).slice();
    const curLookPt = V(0, 1.0, 0);
    let curExtent = merged.shadowExtent || 5.5;

    const sun = new THREE.DirectionalLight(merged.sunColor != null ? merged.sunColor : 0xfff9ee, merged.sunK != null ? merged.sunK : 1.18);
    sun.position.set(curSunDir[0], curSunDir[1], curSunDir[2]);
    sun.castShadow = merged.shadows !== false;
    const smSz = merged.shadowMap || 2048;
    sun.shadow.mapSize.set(smSz, smSz);
    sun.shadow.camera.left = -curExtent;
    sun.shadow.camera.right = curExtent;
    sun.shadow.camera.top = curExtent * 1.25;
    sun.shadow.camera.bottom = -curExtent;
    sun.shadow.camera.near = 1;
    sun.shadow.camera.far = 140;
    sun.shadow.radius = merged.shadowRadius != null ? merged.shadowRadius : 2.4;
    sun.shadow.bias = -0.00025;
    sun.shadow.normalBias = 0.006;
    scene.add(sun);
    scene.add(sun.target);

    function shadowAt(lookPt, extent = 5.5) {
      curLookPt.copy(lookPt);
      curExtent = extent;
      sun.target.position.copy(lookPt);
      sun.position.copy(lookPt).add(V(curSunDir[0], curSunDir[1], curSunDir[2]));
      sun.target.updateMatrixWorld();
      const sc = sun.shadow.camera;
      sc.left = -extent;
      sc.right = extent;
      sc.top = extent * 1.25;
      sc.bottom = -extent;
      sc.near = 1;
      sc.far = 140;
      sc.updateProjectionMatrix();
    }

    function setSunAzimuth(azDeg, elevDeg = 50, dist = 46) {
      const az = (azDeg * Math.PI) / 180;
      const el = (elevDeg * Math.PI) / 180;
      curSunDir[0] = Math.cos(el) * Math.sin(az) * dist;
      curSunDir[1] = Math.sin(el) * dist;
      curSunDir[2] = Math.cos(el) * Math.cos(az) * dist;
      shadowAt(curLookPt, curExtent);
    }

    function setCam(px, py, pz, lx, ly, lz, fov = merged.fov || 30, extent = 5.5) {
      camera.fov = fov;
      camera.position.set(px, py, pz);
      const look = V(lx, ly, lz);
      camera.userData.target = look;
      camera.updateProjectionMatrix();
      camera.lookAt(look);
      camera.updateMatrixWorld();
      shadowAt(look, extent);
    }

    const fillDir = merged.fillDir || [-45, 38, -42];
    const fill = new THREE.DirectionalLight(merged.fillColor != null ? merged.fillColor : 0xcfe2f5, merged.fillK != null ? merged.fillK : 0.12);
    fill.position.set(fillDir[0], fillDir[1], fillDir[2]);
    scene.add(fill);

    // Setup 2x SSAA RenderTargets + DepthTexture when supported
    const rtW = W * ssaa;
    const rtH = H * ssaa;
    const hasDepth = !!(renderer.capabilities.isWebGL2 || renderer.extensions.get("WEBGL_depth_texture"));
    let colorRT = null;
    let normalRT = null;
    let post = null;
    const normMat = new THREE.MeshNormalMaterial();

    if (hasDepth && merged.post !== false) {
      const depthType = renderer.capabilities.isWebGL2 ? THREE.UnsignedIntType : THREE.UnsignedShortType;
      colorRT = new THREE.WebGLRenderTarget(rtW, rtH, {
        minFilter: THREE.LinearFilter,
        magFilter: THREE.LinearFilter,
        format: THREE.RGBAFormat,
        depthBuffer: true,
      });
      colorRT.depthTexture = new THREE.DepthTexture(rtW, rtH, depthType);
      normalRT = new THREE.WebGLRenderTarget(rtW, rtH, {
        minFilter: THREE.LinearFilter,
        magFilter: THREE.LinearFilter,
        format: THREE.RGBAFormat,
        depthBuffer: true,
      });
      post = _buildPostPass(rtW, rtH, camera, merged);
      post.uniforms.tColor.value = colorRT.texture;
      post.uniforms.tDepth.value = colorRT.depthTexture;
      post.uniforms.tNorm.value = normalRT.texture;
    } else {
      if (THREE.sRGBEncoding) renderer.outputEncoding = THREE.sRGBEncoding;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.02;
    }

    function setDof(focusDist = 5.5, aperture = 0.25) {
      if (!post) return;
      post.uniforms.uDofFocus.value = Math.max(0.2, Number(focusDist) || 5.5);
      post.uniforms.uDofAperture.value = Math.max(0.0, Number(aperture) || 0.0);
      post.uniforms.uDofAmount.value = aperture > 0.001 ? 1.0 : 0.0;
    }

    function setTiltBand(screenY = 0.5, halfWidth = 0.13, amp = 12.0) {
      if (!post) return;
      post.uniforms.uTiltBandY.value = Math.max(0.0, Math.min(1.0, Number(screenY)));
      post.uniforms.uTiltBandW.value = Math.max(0.02, Math.min(0.45, Number(halfWidth)));
      post.uniforms.uTiltAmp.value = Math.max(0.0, Number(amp) || 0.0);
    }

    function render(customScene, customCam) {
      const sc = customScene || scene;
      const cm = customCam || camera;
      if (!post || !colorRT || !normalRT) {
        renderer.render(sc, cm);
        return;
      }

      post.uniforms.uNear.value = cm.near;
      post.uniforms.uFar.value = cm.far;

      // Pass 1: Color + Depth into SSAA target
      renderer.setRenderTarget(colorRT);
      renderer.setClearColor(0x000000, 1.0);
      renderer.clear(true, true, true);
      renderer.render(sc, cm);

      // Pass 2: Normal buffer (SKIPPED automatically when outline is disabled -> ~35% faster renders!)
      const needOutline = post.uniforms.uOutline.value > 0.5 && post.uniforms.inkK.value > 0.001;
      if (needOutline) {
        const hidden = [];
        sc.traverse((o) => {
          if (!o.visible) return;
          const isTrans = !!(o.material && o.material.transparent);
          const skip = !!(o.userData && o.userData.noInk);
          if (o.isMesh && (isTrans || skip)) {
            o.visible = false;
            hidden.push(o);
          }
        });
        const prevBg = sc.background;
        const prevFog = sc.fog;
        const prevOv = sc.overrideMaterial;
        sc.background = null;
        sc.fog = null;
        sc.overrideMaterial = normMat;
        renderer.setRenderTarget(normalRT);
        renderer.setClearColor(0x000000, 0.0);
        renderer.clear(true, true, true);
        renderer.render(sc, cm);

        sc.overrideMaterial = prevOv;
        sc.background = prevBg;
        sc.fog = prevFog;
        for (const o of hidden) o.visible = true;
      }

      // Pass 3: Composite DoF + AO + Optional Ink + Grade + ACES + Vignette + sRGB
      renderer.setRenderTarget(null);
      renderer.render(post.scene, post.camera);
    }

    /* Live visible HUD/header/caption bounding boxes for automated readcheck QA */
    function getTexts() {
      const out = [];
      const hEl = document.getElementById("rc-header");
      const pEl = document.getElementById("rc-pill");
      const tEl = document.getElementById("rc-title");
      if (hEl && hEl.style.display !== "none" && tEl && tEl.textContent.trim()) {
        const r = (pEl || hEl).getBoundingClientRect();
        if (r.width > 0 && r.height > 0) {
          out.push({ id: "rc-header", text: tEl.textContent.trim(), x0: r.left, y0: r.top, x1: r.right, y1: r.bottom });
        }
      }
      const cEl = document.getElementById("rc-caption");
      if (cEl && cEl.style.display !== "none" && cEl.textContent.trim()) {
        const r = cEl.getBoundingClientRect();
        if (r.width > 0 && r.height > 0) {
          out.push({ id: "rc-caption", text: cEl.textContent.trim(), x0: r.left, y0: r.top, x1: r.right, y1: r.bottom });
        }
      }
      const tags = hudHost.querySelectorAll(".rtag");
      for (let i = 0; i < tags.length; i++) {
        const el = tags[i];
        const txt = (el.textContent || "").trim();
        if (!txt) continue;
        const r = el.getBoundingClientRect();
        if (r.width <= 0 || r.height <= 0) continue;
        out.push({
          id: el.dataset.rcId || `tag-${i}`,
          text: txt,
          x0: r.left,
          y0: r.top,
          x1: r.right,
          y1: r.bottom,
          pass: el.classList.contains("num-badge"),
        });
      }
      return out;
    }

    if (typeof global.TEXTS !== "function") {
      global.TEXTS = function () {
        return getTexts();
      };
    }

    return {
      style: activeStyle,
      W,
      H,
      tInit,
      renderer,
      scene,
      camera,
      sun,
      fill,
      hemi,
      post,
      render,
      svg,
      host: hudHost,
      setCam,
      shadowAt,
      setSunAzimuth,
      setDof,
      setTiltBand,
      setHeader,
      setCaption,
      getTexts,
      markNoInk,
      makeAoDisc,
      makeStirrupAoShadow,
      buildCozyGrassDiorama,
      createMinimalHud,
      hud: createMinimalHud(camera, svg, hudHost, W, H, hudTheme),
    };
  }

  /* Clean Minimal Reference-Style Floating HUD (Tags, Number Badges & Exact Calipers) */
  function createMinimalHud(camera, svg, host, W = 1080, H = 1920, theme = "light") {
    _ensureStyles();
    const lineColor = theme === "dark" ? "#cbd5e1" : "#22262c";
    function proj(pt) {
      const p = pt.clone().project(camera);
      return { x: (p.x * 0.5 + 0.5) * W, y: (-p.y * 0.5 + 0.5) * H };
    }
    function mk(tagName, attrs) {
      const el = document.createElementNS(NS, tagName);
      for (const k in attrs) el.setAttribute(k, attrs[k]);
      svg.appendChild(el);
      return el;
    }
    function clear() {
      svg.innerHTML = "";
      host.innerHTML = "";
    }

    function tag(pt, text, cls = "green", dx = 0, dy = 0, withLine = false) {
      const s = proj(pt);
      const el = document.createElement("div");
      el.className = "rtag " + cls;
      el.textContent = text;
      host.appendChild(el);
      const hw = (el.offsetWidth || 120) / 2;
      const tx = Math.max(32 + hw, Math.min(W - 32 - hw, s.x + dx));
      const ty = Math.max(220, Math.min(H - 270, s.y + dy));
      el.style.transform = `translate(-50%, -50%) translate(${tx.toFixed(1)}px, ${ty.toFixed(1)}px)`;
      if (withLine) {
        mk("line", { x1: s.x, y1: s.y, x2: tx, y2: ty, stroke: lineColor, "stroke-width": 3.0, "stroke-linecap": "round" });
        const strokeCol = cls === "red" ? "#e13b33" : cls === "blue" ? "#248bf0" : cls === "gray" || cls === "muted" ? "#ffffff" : "#12985d";
        const fillCol = cls === "blue" ? "#248bf0" : cls === "gray" || cls === "muted" ? "#7a7e85" : "#ffffff";
        mk("circle", { cx: s.x, cy: s.y, r: 6.0, fill: fillCol, stroke: cls === "blue" ? "#ffffff" : strokeCol, "stroke-width": 3.0 });
      }
      return el;
    }

    function numBadge(pt, n, dx = 0, dy = 0) {
      const s = proj(pt);
      const el = document.createElement("div");
      el.className = "rtag num-badge";
      el.textContent = String(n);
      host.appendChild(el);
      el.style.transform = `translate(-50%, -50%) translate(${(s.x + dx).toFixed(1)}px, ${(s.y + dy).toFixed(1)}px)`;
      return el;
    }

    function caliper(p1, p2, label, cls = "green", colorHex = "#12985d", offX = 0, offY = 0, tagDx = 0, tagDy = 0) {
      const a = proj(p1);
      const b = proj(p2);
      const ax = a.x + offX;
      const ay = a.y + offY;
      const bx = b.x + offX;
      const by = b.y + offY;
      const d = Math.hypot(bx - ax, by - ay) || 1;
      const nx = (-(by - ay) / d) * 11;
      const ny = ((bx - ax) / d) * 11;
      mk("line", { x1: ax, y1: ay, x2: bx, y2: by, stroke: colorHex, "stroke-width": 3.5, "stroke-linecap": "round" });
      mk("line", { x1: ax - nx, y1: ay - ny, x2: ax + nx, y2: ay + ny, stroke: colorHex, "stroke-width": 3.2, "stroke-linecap": "round" });
      mk("line", { x1: bx - nx, y1: by - ny, x2: bx + nx, y2: by + ny, stroke: colorHex, "stroke-width": 3.2, "stroke-linecap": "round" });
      const el = document.createElement("div");
      el.className = "rtag " + cls;
      el.textContent = label;
      host.appendChild(el);
      const hw = (el.offsetWidth || 90) / 2;
      const mx = Math.max(32 + hw, Math.min(W - 32 - hw, (ax + bx) / 2 + tagDx));
      const my = Math.max(220, Math.min(H - 270, (ay + by) / 2 + tagDy));
      el.style.transform = `translate(-50%, -50%) translate(${mx.toFixed(1)}px, ${my.toFixed(1)}px)`;
      return el;
    }

    return { proj, mk, clear, tag, numBadge, caliper };
  }

  global.RevaCanvas = {
    STYLES,
    registerStyle,
    boot,
    createMinimalHud,
    makeAoDisc,
    makeStirrupAoShadow,
    buildCozyGrassDiorama,
    markNoInk,
  };
})(typeof window !== "undefined" ? window : globalThis);
