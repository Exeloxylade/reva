// REVA Shared 2D Vector Skeletal Rig for DragonBones + PixiJS 8
// Single shared bone + IK + keyframe library; swap crisp SVG vector skins dynamically.

window.Reva2DRig = (function () {
  const TEX_W = 1024;
  const TEX_H = 1024;

  // Atlas rects inside the 1024x1024 SVG sprite sheet
  const PARTS = {
    cape_top:  { x: 10,  y: 10,  w: 110, h: 120 },
    cape_low:  { x: 130, y: 10,  w: 120, h: 140 },
    torso:     { x: 260, y: 10,  w: 130, h: 160 },
    head:      { x: 400, y: 10,  w: 130, h: 135 },
    plume:     { x: 540, y: 10,  w: 120, h: 90  },
    thigh_f:   { x: 10,  y: 180, w: 120, h: 60  },
    calf_f:    { x: 140, y: 180, w: 120, h: 56  },
    foot_f:    { x: 270, y: 180, w: 96,  h: 52  },
    upperarm_f:{ x: 380, y: 180, w: 112, h: 52  },
    forearm_f: { x: 500, y: 180, w: 104, h: 48  },
    weapon:    { x: 10,  y: 260, w: 220, h: 140 },
    shield:    { x: 250, y: 260, w: 130, h: 160 },
    thigh_b:   { x: 400, y: 260, w: 120, h: 60  },
    calf_b:    { x: 530, y: 260, w: 120, h: 56  },
    foot_b:    { x: 660, y: 260, w: 96,  h: 52  },
    upperarm_b:{ x: 400, y: 340, w: 112, h: 52  },
    forearm_b: { x: 520, y: 340, w: 104, h: 48  },
  };

  const SKINS = {
    english_knight: {
      label: "English Knight",
      role: "Broadsword + St. George Shield",
      surcoat: "#f8fafc",
      surcoatShade: "#cbd5e1",
      trim: "#dc2626",
      emblem: "cross",
      steel: "#cbd5e1",
      steelDark: "#64748b",
      cape: "#b91c1c",
      capeShade: "#7f1d1d",
      plume: "#ef4444",
      gold: "#facc15",
      pants: "#475569",
      boot: "#334155",
      skin: "#fdba74",
      helmetType: "greathelm",
      weaponType: "broadsword",
      shieldType: "heater",
    },
    french_knight: {
      label: "French Man-at-Arms",
      role: "Longsword + Fleur-de-lis",
      surcoat: "#1d4ed8",
      surcoatShade: "#1e3a8a",
      trim: "#facc15",
      emblem: "fleur",
      steel: "#94a3b8",
      steelDark: "#475569",
      cape: "#1e40af",
      capeShade: "#172554",
      plume: "#facc15",
      gold: "#fbbf24",
      pants: "#334155",
      boot: "#1e293b",
      skin: "#fed7aa",
      helmetType: "sallet",
      weaponType: "longsword",
      shieldType: "kite",
    },
    longbowman: {
      label: "English Longbowman",
      role: "Yew Longbow + Buckler",
      surcoat: "#15803d",
      surcoatShade: "#14532d",
      trim: "#b45309",
      emblem: "strap",
      steel: "#94a3b8",
      steelDark: "#475569",
      cape: "#166534",
      capeShade: "#052e16",
      plume: "#22c55e",
      gold: "#d97706",
      pants: "#57534e",
      boot: "#44403c",
      skin: "#fdba74",
      helmetType: "kettle",
      weaponType: "bow",
      shieldType: "buckler",
    },
  };

  function svgLimb(x, y, len, rStart, rEnd, c1, c2, cuffColor) {
    // Horizontal bone-aligned capsule: start joint center = (x + 26, y + h/2), end = +len
    const sx = x + 26;
    const sy = y + 28;
    const ex = sx + len;
    return `
      <g>
        <path d="M${sx},${sy - rStart} L${ex},${sy - rEnd} A${rEnd},${rEnd} 0 0 1 ${ex},${sy + rEnd} L${sx},${sy + rStart} A${rStart},${rStart} 0 0 1 ${sx},${sy - rStart} Z"
              fill="${c1}" stroke="#0f172a" stroke-width="3.6" stroke-linejoin="round" />
        <path d="M${sx + 4},${sy + 2} L${ex - 2},${sy + 1} A${rEnd - 1},${rEnd - 1} 0 0 1 ${ex},${sy + rEnd - 1} L${sx},${sy + rStart - 1} Z"
              fill="${c2}" opacity="0.45" />
        ${cuffColor ? `<rect x="${ex - 11}" y="${sy - rEnd - 1}" width="10" height="${rEnd * 2 + 2}" rx="3" fill="${cuffColor}" stroke="#0f172a" stroke-width="2.6" />` : ""}
        <circle cx="${sx}" cy="${sy}" r="3.5" fill="#0f172a" opacity="0.22" />
      </g>`;
  }

  function buildSkinSvg(skinKey) {
    const s = SKINS[skinKey] || SKINS.english_knight;
    const P = PARTS;

    // 1. Cape top & low (smooth tapered cloak silhouette)
    const capeTop = `
      <g transform="translate(${P.cape_top.x}, ${P.cape_top.y})">
        <path d="M52,12 Q30,44 18,108 L86,108 Q80,44 68,12 Z" fill="${s.cape}" stroke="#0f172a" stroke-width="3.6" stroke-linejoin="round" />
        <path d="M52,14 Q36,48 28,104 L46,104 Q52,50 58,14 Z" fill="${s.capeShade}" opacity="0.45" />
      </g>`;
    const capeLow = `
      <g transform="translate(${P.cape_low.x}, ${P.cape_low.y})">
        <path d="M24,10 L90,10 Q98,64 84,116 Q56,126 22,112 Q16,60 24,10 Z" fill="${s.cape}" stroke="#0f172a" stroke-width="3.6" stroke-linejoin="round" />
        <path d="M22,102 Q54,114 86,106 L84,116 Q56,126 22,112 Z" fill="${s.gold}" opacity="0.9" />
      </g>`;

    // 2. Torso (3/4 heroic profile, centered around (65, 130) hip -> neck at (65, 22))
    let emblemSvg = "";
    if (s.emblem === "cross") {
      emblemSvg = `<path d="M68,36 L68,128 M36,72 L96,72" stroke="${s.trim}" stroke-width="14" stroke-linecap="round" />`;
    } else if (s.emblem === "fleur") {
      emblemSvg = `
        <path d="M68,54 C76,66 76,82 68,94 C60,82 60,66 68,54 Z" fill="${s.gold}" />
        <path d="M50,74 C58,68 64,74 68,84 C72,74 78,68 86,74 C80,86 72,88 68,88 C64,88 56,86 50,74 Z" fill="${s.gold}" />`;
    } else {
      emblemSvg = `<path d="M36,34 L94,116" stroke="#78350f" stroke-width="12" stroke-linecap="round" /><circle cx="65" cy="75" r="7" fill="${s.gold}" stroke="#0f172a" stroke-width="2.5" />`;
    }

    const torso = `
      <g transform="translate(${P.torso.x}, ${P.torso.y})">
        <!-- Tunic skirt + chest -->
        <path d="M32,28 L98,28 L106,120 Q68,144 26,120 Z" fill="${s.surcoat}" stroke="#0f172a" stroke-width="4" stroke-linejoin="round" />
        <path d="M28,28 L52,28 L48,124 Q34,122 26,118 Z" fill="${s.surcoatShade}" opacity="0.55" />
        ${emblemSvg}
        <!-- Belt + buckle -->
        <rect x="26" y="102" width="79" height="14" rx="4" fill="#78350f" stroke="#0f172a" stroke-width="3.5" />
        <rect x="64" y="100" width="16" height="18" rx="3" fill="${s.gold}" stroke="#0f172a" stroke-width="3" />
        <!-- Steel gorget collar -->
        <path d="M40,24 Q68,38 94,24 L90,14 Q68,22 44,14 Z" fill="${s.steel}" stroke="#0f172a" stroke-width="3.5" />
      </g>`;

    // 3. Head + Helmet (3/4 facing RIGHT, chin at ~(55, 118))
    let helmetSvg = "";
    if (s.helmetType === "greathelm") {
      helmetSvg = `
        <path d="M24,62 C24,18 98,18 102,62 L100,104 Q66,114 26,102 Z" fill="${s.steel}" stroke="#0f172a" stroke-width="4" />
        <path d="M24,62 C24,24 54,22 52,62 L52,106 Q36,106 26,102 Z" fill="${s.steelDark}" opacity="0.45" />
        <!-- T-visor slit + brass cross trim -->
        <path d="M46,64 L101,64" stroke="#0f172a" stroke-width="7" stroke-linecap="round" />
        <path d="M74,36 L74,98 M42,64 L100,64" stroke="${s.gold}" stroke-width="4" opacity="0.9" />
        <path d="M52,64 L96,64" stroke="#0f172a" stroke-width="5.5" stroke-linecap="round" />
        <circle cx="84" cy="64" r="2.8" fill="#fef08a" />
        <circle cx="62" cy="82" r="2.2" fill="#0f172a" /><circle cx="88" cy="82" r="2.2" fill="#0f172a" />`;
    } else if (s.helmetType === "sallet") {
      helmetSvg = `
        <circle cx="64" cy="74" r="34" fill="${s.skin}" stroke="#0f172a" stroke-width="3.8" />
        <ellipse cx="78" cy="74" rx="4.5" ry="6" fill="#0f172a" /><circle cx="79.5" cy="72" r="1.6" fill="#fff" />
        <path d="M68,88 Q79,92 88,87" fill="none" stroke="#0f172a" stroke-width="3" stroke-linecap="round" />
        <path d="M16,74 C22,22 104,20 106,64 L66,64 L38,88 L14,82 Z" fill="${s.steel}" stroke="#0f172a" stroke-width="4" stroke-linejoin="round" />
        <path d="M32,54 Q68,46 102,56" fill="none" stroke="${s.gold}" stroke-width="4" />`;
    } else {
      helmetSvg = `
        <circle cx="64" cy="76" r="33" fill="${s.skin}" stroke="#0f172a" stroke-width="3.8" />
        <ellipse cx="78" cy="74" rx="4.5" ry="6" fill="#0f172a" /><circle cx="79.5" cy="72" r="1.6" fill="#fff" />
        <path d="M68,88 Q78,94 86,88" fill="none" stroke="#0f172a" stroke-width="3" stroke-linecap="round" />
        <path d="M22,58 C28,22 98,22 102,58 Z" fill="${s.steel}" stroke="#0f172a" stroke-width="3.8" />
        <path d="M14,58 L112,58 Q112,66 104,67 L20,67 Q14,66 14,58 Z" fill="${s.steelDark}" stroke="#0f172a" stroke-width="3.8" />`;
    }
    const head = `<g transform="translate(${P.head.x}, ${P.head.y})">${helmetSvg}</g>`;

    // 4. Plume (anchor bottom-left -> sweeps left/up)
    const plume = `
      <g transform="translate(${P.plume.x}, ${P.plume.y})">
        <path d="M96,68 C78,24 34,12 10,34 C24,44 36,52 46,64 C26,64 16,74 12,82 C44,86 76,78 96,68 Z"
              fill="${s.plume}" stroke="#0f172a" stroke-width="3.8" stroke-linejoin="round" />
      </g>`;

    // 5. Legs & Arms (bone-aligned horizontal capsules with center-joint overlap!)
    const thighF = svgLimb(P.thigh_f.x, P.thigh_f.y, 48, 16, 13, s.pants, s.steelDark, null);
    const calfF  = svgLimb(P.calf_f.x,  P.calf_f.y,  48, 13, 10, s.steel, s.steelDark, s.gold);
    const thighB = svgLimb(P.thigh_b.x, P.thigh_b.y, 48, 16, 13, s.steelDark, "#0f172a", null);
    const calfB  = svgLimb(P.calf_b.x,  P.calf_b.y,  48, 13, 10, s.steelDark, "#0f172a", null);

    const upperF = svgLimb(P.upperarm_f.x, P.upperarm_f.y, 38, 14, 11, s.steel, s.steelDark, s.trim);
    const foreF  = svgLimb(P.forearm_f.x,  P.forearm_f.y,  36, 11, 10, s.steel, s.steelDark, s.gold);
    const upperB = svgLimb(P.upperarm_b.x, P.upperarm_b.y, 38, 14, 11, s.steelDark, "#0f172a", null);
    const foreB  = svgLimb(P.forearm_b.x,  P.forearm_b.y,  36, 11, 10, s.steelDark, "#0f172a", null);

    // Boots (horizontal along +X from ankle at (26,26) toward toe (74,36))
    const drawFoot = (fx, fy, fillCol) => `
      <g transform="translate(${fx}, ${fy})">
        <path d="M14,16 Q26,10 38,18 L78,24 Q88,28 84,38 L14,38 Q10,26 14,16 Z"
              fill="${fillCol}" stroke="#0f172a" stroke-width="3.6" stroke-linejoin="round" />
      </g>`;
    const footF = drawFoot(P.foot_f.x, P.foot_f.y, s.boot);
    const footB = drawFoot(P.foot_b.x, P.foot_b.y, "#1e293b");

    // 6. Weapon (hand grip center at (36, 98), blade extends UP-RIGHT along +X or -Y; we orient horizontal +X so bone angle matches directly!)
    let weaponSvg = "";
    if (s.weaponType === "broadsword" || s.weaponType === "longsword") {
      const bLen = s.weaponType === "longsword" ? 148 : 128;
      weaponSvg = `
        <g transform="translate(${P.weapon.x}, ${P.weapon.y})">
          <!-- Pommel + grip along +X (grip center at x=36, y=70) -->
          <circle cx="14" cy="70" r="9" fill="${s.gold}" stroke="#0f172a" stroke-width="3.2" />
          <rect x="20" y="64" width="30" height="12" rx="4" fill="#78350f" stroke="#0f172a" stroke-width="3" />
          <!-- Blade -->
          <path d="M54,60 L${54 + bLen},61 L${72 + bLen},70 L${54 + bLen},79 L54,80 Z"
                fill="${s.steel}" stroke="#0f172a" stroke-width="3.6" stroke-linejoin="round" />
          <line x1="60" y1="70" x2="${46 + bLen}" y2="70" stroke="#ffffff" stroke-width="3" stroke-linecap="round" />
          <!-- Crossguard -->
          <rect x="46" y="44" width="12" height="52" rx="5" fill="${s.gold}" stroke="#0f172a" stroke-width="3.4" />
          <!-- Gauntlet hand on grip -->
          <circle cx="36" cy="70" r="12" fill="${s.steel}" stroke="#0f172a" stroke-width="3.4" />
        </g>`;
    } else {
      // Yew Longbow + arrow ready (hand grip at x=42, y=70)
      weaponSvg = `
        <g transform="translate(${P.weapon.x}, ${P.weapon.y})">
          <path d="M36,12 Q78,70 36,128" fill="none" stroke="#92400e" stroke-width="10" stroke-linecap="round" />
          <path d="M36,12 Q78,70 36,128" fill="none" stroke="#0f172a" stroke-width="14" stroke-linecap="round" opacity="0.25" />
          <line x1="36" y1="14" x2="36" y2="126" stroke="#e2e8f0" stroke-width="2.5" />
          <line x1="22" y1="70" x2="122" y2="70" stroke="#d97706" stroke-width="4.5" stroke-linecap="round" />
          <polygon points="122,62 140,70 122,78" fill="#cbd5e1" stroke="#0f172a" stroke-width="2.5" />
          <circle cx="52" cy="70" r="11" fill="${s.skin}" stroke="#0f172a" stroke-width="3.2" />
        </g>`;
    }

    // 7. Shield (center at (65, 80))
    let shieldSvg = "";
    if (s.shieldType === "buckler") {
      shieldSvg = `
        <g transform="translate(${P.shield.x}, ${P.shield.y})">
          <circle cx="65" cy="80" r="36" fill="${s.steel}" stroke="#0f172a" stroke-width="4" />
          <circle cx="65" cy="80" r="24" fill="${s.surcoat}" stroke="#0f172a" stroke-width="3" />
          <circle cx="65" cy="80" r="9" fill="${s.gold}" stroke="#0f172a" stroke-width="2.8" />
        </g>`;
    } else {
      shieldSvg = `
        <g transform="translate(${P.shield.x}, ${P.shield.y})">
          <path d="M26,20 L104,20 L100,90 Q65,142 30,90 Z" fill="${s.surcoat}" stroke="#0f172a" stroke-width="4.4" stroke-linejoin="round" />
          ${s.emblem === "cross"
            ? `<path d="M65,24 L65,126 M30,66 L100,66" stroke="${s.trim}" stroke-width="14" />`
            : `<path d="M65,44 C75,60 75,80 65,98 C55,80 55,60 65,44 Z" fill="${s.gold}" />`}
          <path d="M26,20 L104,20 L100,90 Q65,142 30,90 Z" fill="none" stroke="${s.gold}" stroke-width="3" opacity="0.7" />
        </g>`;
    }

    return `<svg xmlns="http://www.w3.org/2000/svg" width="${TEX_W}" height="${TEX_H}" viewBox="0 0 ${TEX_W} ${TEX_H}">
      ${capeTop}${capeLow}${torso}${head}${plume}
      ${thighF}${calfF}${footF}${upperF}${foreF}
      ${thighB}${calfB}${footB}${upperB}${foreB}
      ${weaponSvg}${shieldSvg}
    </svg>`;
  }

  function svgToCanvasTexture(svgText) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      const blob = new Blob([svgText], { type: "image/svg+xml;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      img.onload = () => {
        const cv = document.createElement("canvas");
        cv.width = TEX_W;
        cv.height = TEX_H;
        const ctx = cv.getContext("2d");
        ctx.drawImage(img, 0, 0, TEX_W, TEX_H);
        URL.revokeObjectURL(url);
        const tex = PIXI.Texture.from(cv);
        resolve(tex);
      };
      img.onerror = (e) => {
        URL.revokeObjectURL(url);
        reject(e);
      };
      img.src = url;
    });
  }

  function buildTexJson(name) {
    return {
      name,
      imagePath: `${name}.png`,
      width: TEX_W,
      height: TEX_H,
      SubTexture: Object.entries(PARTS).map(([k, r]) => ({
        name: k,
        x: r.x,
        y: r.y,
        width: r.w,
        height: r.h,
      })),
    };
  }

  // Build shared DragonBones 2D Skeletal JSON with 2-Bone Leg IK + Bezier Keyframes
  function buildSkeletonJson() {
    // Helper for DragonBones slot display offset (aligns pivot circle with bone origin!)
    const limbDisp = (partName, boneLen) => ({
      name: partName,
      transform: { x: boneLen * 0.5 + (PARTS[partName].w * 0.5 - 26 - boneLen * 0.5), y: -PARTS[partName].h * 0.5 + 28 },
    });

    const bones = [
      { name: "root" },
      { name: "pelvis", parent: "root", length: 24, transform: { x: 0, y: -112 } },
      // Back leg (2-bone IK chain -> foot_b)
      { name: "thigh_b", parent: "pelvis", length: 48, transform: { x: -4, y: 2, skX: 84, skY: 84 } },
      { name: "calf_b", parent: "thigh_b", length: 48, transform: { x: 48, y: 0, skX: 10, skY: 10 } },
      { name: "foot_b", parent: "root", length: 24, transform: { x: -12, y: -14 } },
      // Front leg (2-bone IK chain -> foot_f)
      { name: "thigh_f", parent: "pelvis", length: 48, transform: { x: 6, y: 2, skX: 74, skY: 74 } },
      { name: "calf_f", parent: "thigh_f", length: 48, transform: { x: 48, y: 0, skX: 20, skY: 20 } },
      { name: "foot_f", parent: "root", length: 24, transform: { x: 18, y: -14 } },
      // Spine + Head + Plume + 2-part Cape
      { name: "torso", parent: "pelvis", length: 82, transform: { x: 0, y: -4, skX: -90, skY: -90 } },
      { name: "neck", parent: "torso", length: 16, transform: { x: 84, y: 0, skX: 4, skY: 4 } },
      { name: "head", parent: "neck", length: 56, transform: { x: 12, y: 0, skX: 86, skY: 86 } },
      { name: "plume", parent: "head", length: 48, transform: { x: -6, y: -58, skX: 0, skY: 0 } },
      { name: "cape_top", parent: "torso", length: 64, transform: { x: 74, y: -16, skX: 204, skY: 204 } },
      { name: "cape_low", parent: "cape_top", length: 68, transform: { x: 60, y: 0, skX: -8, skY: -8 } },
      // Back arm + shield (viewer right/front-forward upright guard!)
      { name: "upperarm_b", parent: "torso", length: 38, transform: { x: 68, y: 18, skX: 145, skY: 145 } },
      { name: "forearm_b", parent: "upperarm_b", length: 36, transform: { x: 38, y: 0, skX: -40, skY: -40 } },
      { name: "shield", parent: "forearm_b", length: 36, transform: { x: 32, y: 0, skX: -105, skY: -105 } },
      // Front arm + weapon (right sword arm, multi-joint whip!)
      { name: "upperarm_f", parent: "torso", length: 38, transform: { x: 68, y: -16, skX: 165, skY: 165 } },
      { name: "forearm_f", parent: "upperarm_f", length: 36, transform: { x: 38, y: 0, skX: -52, skY: -52 } },
      { name: "weapon", parent: "forearm_f", length: 90, transform: { x: 36, y: 0, skX: -64, skY: -64 } },
    ];

    // Draw order back-to-front (cape -> back arm/leg -> torso -> front leg -> head -> plume -> front arm/weapon -> shield)
    const slotList = [
      ["cape_low", "cape_low", { x: 32, y: 0, skX: -90, skY: -90 }],
      ["cape_top", "cape_top", { x: 32, y: 0, skX: -90, skY: -90 }],
      ["upperarm_b", "upperarm_b", limbDisp("upperarm_b", 38).transform],
      ["forearm_b", "forearm_b", limbDisp("forearm_b", 36).transform],
      ["thigh_b", "thigh_b", limbDisp("thigh_b", 48).transform],
      ["calf_b", "calf_b", limbDisp("calf_b", 48).transform],
      ["foot_b", "foot_b", { x: 22, y: -2 }],
      ["torso", "torso", { x: 46, y: 0, skX: 90, skY: 90 }],
      ["thigh_f", "thigh_f", limbDisp("thigh_f", 48).transform],
      ["calf_f", "calf_f", limbDisp("calf_f", 48).transform],
      ["foot_f", "foot_f", { x: 22, y: -2 }],
      ["head", "head", { x: -4, y: -32, skX: 0, skY: 0 }],
      ["plume", "plume", { x: -42, y: -12, skX: 0, skY: 0 }],
      ["shield", "shield", { x: 4, y: 0, skX: 96, skY: 96 }],
      ["upperarm_f", "upperarm_f", limbDisp("upperarm_f", 38).transform],
      ["forearm_f", "forearm_f", limbDisp("forearm_f", 36).transform],
      ["weapon", "weapon", { x: 74, y: 0 }],
    ];

    const slots = slotList.map(([name, parent], idx) => ({ name, parent, z: idx }));
    const skinSlots = slotList.map(([name, _, tf]) => ({
      name,
      display: [{ name, transform: tf }],
    }));

    const ik = [
      { name: "ik_leg_f", bone: "calf_f", target: "foot_f", chain: 1, bendPositive: true },
      { name: "ik_leg_b", bone: "calf_b", target: "foot_b", chain: 1, bendPositive: true },
    ];

    const k = (dur, extra) => Object.assign({ duration: dur, tweenEasing: 0 }, extra || {});
    const smooth = (dur, extra) => Object.assign({ duration: dur, curve: [0.42, 0, 0.58, 1] }, extra || {});

    const animations = [
      // 1. IDLE (breathing, weight shift, guard micro-bob, flowing cape)
      {
        name: "idle",
        duration: 48,
        playTimes: 0,
        bone: [
          { name: "pelvis", translateFrame: [smooth(24, { y: 0 }), smooth(24, { y: 4 })] },
          { name: "torso", rotateFrame: [smooth(24, { rotate: 0 }), smooth(24, { rotate: 3.5 })] },
          { name: "head", rotateFrame: [smooth(12, { rotate: -1 }), smooth(24, { rotate: 2.5 }), smooth(12, { rotate: -1 })] },
          { name: "plume", rotateFrame: [smooth(16, { rotate: -4 }), smooth(24, { rotate: 7 }), smooth(8, { rotate: -4 })] },
          { name: "cape_top", rotateFrame: [smooth(24, { rotate: -3 }), smooth(24, { rotate: 5 })] },
          { name: "cape_low", rotateFrame: [smooth(12, { rotate: 4 }), smooth(24, { rotate: -8 }), smooth(12, { rotate: 4 })] },
          { name: "upperarm_f", rotateFrame: [smooth(24, { rotate: 0 }), smooth(24, { rotate: 5 })] },
          { name: "forearm_f", rotateFrame: [smooth(24, { rotate: -4 }), smooth(24, { rotate: 6 })] },
          { name: "upperarm_b", rotateFrame: [smooth(24, { rotate: 0 }), smooth(24, { rotate: -4 })] },
        ],
      },

      // 2. MARCH (true 2-bone Foot IK walk cycle! Feet stay planted flat on ground during stance)
      {
        name: "march",
        duration: 32,
        playTimes: 0,
        bone: [
          {
            name: "pelvis",
            translateFrame: [
              smooth(8, { x: 0, y: 5 }),
              smooth(8, { x: 2, y: -5 }),
              smooth(8, { x: 0, y: 5 }),
              smooth(8, { x: 2, y: -5 }),
            ],
            rotateFrame: [smooth(8, { rotate: 2 }), smooth(8, { rotate: -2 }), smooth(8, { rotate: 2 }), smooth(8, { rotate: -2 })],
          },
          {
            name: "foot_f",
            translateFrame: [
              k(4, { x: 24, y: 0 }),
              k(4, { x: 4, y: 0 }),
              k(8, { x: -34, y: 0 }),
              k(4, { x: -24, y: -22 }),
              k(8, { x: 10, y: -26 }),
              k(4, { x: 24, y: 0 }),
            ],
            rotateFrame: [
              k(8, { rotate: 0 }),
              k(8, { rotate: 16 }),
              k(8, { rotate: -18 }),
              k(8, { rotate: 0 }),
            ],
          },
          {
            name: "foot_b",
            translateFrame: [
              k(8, { x: -34, y: 0 }),
              k(4, { x: -24, y: -22 }),
              k(8, { x: 10, y: -26 }),
              k(4, { x: 24, y: 0 }),
              k(8, { x: -34, y: 0 }),
            ],
            rotateFrame: [
              k(8, { rotate: 16 }),
              k(8, { rotate: -18 }),
              k(8, { rotate: 0 }),
              k(8, { rotate: 16 }),
            ],
          },
          { name: "torso", rotateFrame: [smooth(8, { rotate: 5 }), smooth(8, { rotate: 1 }), smooth(8, { rotate: 5 }), smooth(8, { rotate: 1 })] },
          { name: "head", rotateFrame: [smooth(8, { rotate: -4 }), smooth(8, { rotate: 2 }), smooth(8, { rotate: -4 }), smooth(8, { rotate: 2 })] },
          { name: "plume", rotateFrame: [smooth(8, { rotate: -10 }), smooth(8, { rotate: 6 }), smooth(8, { rotate: -10 }), smooth(8, { rotate: 6 })] },
          { name: "cape_top", rotateFrame: [smooth(16, { rotate: 14 }), smooth(16, { rotate: 4 })] },
          { name: "cape_low", rotateFrame: [smooth(8, { rotate: 8 }), smooth(16, { rotate: 22 }), smooth(8, { rotate: 8 })] },
          { name: "upperarm_f", rotateFrame: [smooth(16, { rotate: -22 }), smooth(16, { rotate: 16 })] },
          { name: "forearm_f", rotateFrame: [smooth(16, { rotate: -10 }), smooth(16, { rotate: 12 })] },
          { name: "weapon", rotateFrame: [smooth(16, { rotate: -6 }), smooth(16, { rotate: 10 })] },
          { name: "upperarm_b", rotateFrame: [smooth(16, { rotate: 18 }), smooth(16, { rotate: -14 })] },
          { name: "forearm_b", rotateFrame: [smooth(16, { rotate: 8 }), smooth(16, { rotate: -8 })] },
        ],
      },

      // 3. SLASH (anticipation wind-up -> torso snap -> elbow whip -> wrist follow-through -> recover!)
      {
        name: "slash",
        duration: 36,
        playTimes: 0,
        bone: [
          {
            name: "pelvis",
            translateFrame: [
              smooth(10, { x: -10, y: 6 }),
              smooth(6, { x: 18, y: 12 }),
              smooth(8, { x: 14, y: 6 }),
              smooth(12, { x: 0, y: 0 }),
            ],
          },
          {
            name: "foot_f",
            translateFrame: [
              k(10, { x: 16, y: 0 }),
              k(6, { x: 34, y: 0 }),
              k(8, { x: 34, y: 0 }),
              k(12, { x: 16, y: 0 }),
            ],
          },
          {
            name: "foot_b",
            translateFrame: [
              k(10, { x: -24, y: 0 }),
              k(6, { x: -34, y: 0 }),
              k(20, { x: -24, y: 0 }),
            ],
          },
          {
            name: "torso",
            rotateFrame: [
              smooth(10, { rotate: -16 }),
              smooth(6, { rotate: 24 }),
              smooth(8, { rotate: 18 }),
              smooth(12, { rotate: 0 }),
            ],
          },
          {
            name: "head",
            rotateFrame: [
              smooth(10, { rotate: 10 }),
              smooth(6, { rotate: -14 }),
              smooth(8, { rotate: -8 }),
              smooth(12, { rotate: 0 }),
            ],
          },
          {
            name: "upperarm_f",
            rotateFrame: [
              smooth(10, { rotate: -95 }),
              smooth(6, { rotate: 52 }),
              smooth(8, { rotate: 68 }),
              smooth(12, { rotate: 0 }),
            ],
          },
          {
            name: "forearm_f",
            rotateFrame: [
              smooth(11, { rotate: -38 }),
              smooth(6, { rotate: 28 }),
              smooth(7, { rotate: 42 }),
              smooth(12, { rotate: 0 }),
            ],
          },
          {
            name: "weapon",
            rotateFrame: [
              smooth(12, { rotate: -26 }),
              smooth(6, { rotate: 38 }),
              smooth(6, { rotate: 54 }),
              smooth(12, { rotate: 0 }),
            ],
          },
          {
            name: "upperarm_b",
            rotateFrame: [
              smooth(10, { rotate: 20 }),
              smooth(6, { rotate: -32 }),
              smooth(20, { rotate: 0 }),
            ],
          },
          {
            name: "cape_top",
            rotateFrame: [smooth(10, { rotate: -10 }), smooth(8, { rotate: 28 }), smooth(18, { rotate: 0 })],
          },
          {
            name: "cape_low",
            rotateFrame: [smooth(12, { rotate: -14 }), smooth(8, { rotate: 32 }), smooth(16, { rotate: 0 })],
          },
        ],
      },

      // 4. GUARD / SHIELD BRACE
      {
        name: "guard",
        duration: 36,
        playTimes: 0,
        bone: [
          { name: "pelvis", translateFrame: [smooth(10, { x: -4, y: 12 }), smooth(16, { x: -4, y: 14 }), smooth(10, { x: -4, y: 12 })] },
          { name: "torso", rotateFrame: [smooth(18, { rotate: 8 }), smooth(18, { rotate: 11 })] },
          { name: "head", rotateFrame: [smooth(18, { rotate: -4 }), smooth(18, { rotate: -7 })] },
          { name: "upperarm_b", rotateFrame: [smooth(18, { rotate: -36 }), smooth(18, { rotate: -42 })] },
          { name: "forearm_b", rotateFrame: [smooth(18, { rotate: -24 }), smooth(18, { rotate: -28 })] },
          { name: "shield", rotateFrame: [smooth(18, { rotate: 20 }), smooth(18, { rotate: 24 })] },
          { name: "upperarm_f", rotateFrame: [smooth(18, { rotate: -28 }), smooth(18, { rotate: -34 })] },
          { name: "forearm_f", rotateFrame: [smooth(18, { rotate: -20 }), smooth(18, { rotate: -24 })] },
          { name: "foot_f", translateFrame: [k(36, { x: 24, y: 0 })] },
          { name: "foot_b", translateFrame: [k(36, { x: -24, y: 0 })] },
        ],
      },

      // 5. RALLY / VICTORY CHEER
      {
        name: "rally",
        duration: 36,
        playTimes: 0,
        bone: [
          { name: "pelvis", translateFrame: [smooth(9, { y: -8 }), smooth(9, { y: 4 }), smooth(9, { y: -8 }), smooth(9, { y: 4 })] },
          { name: "torso", rotateFrame: [smooth(18, { rotate: -10 }), smooth(18, { rotate: -2 })] },
          { name: "head", rotateFrame: [smooth(18, { rotate: -12 }), smooth(18, { rotate: -2 })] },
          { name: "upperarm_f", rotateFrame: [smooth(10, { rotate: -118 }), smooth(8, { rotate: -92 }), smooth(10, { rotate: -118 }), smooth(8, { rotate: -92 })] },
          { name: "forearm_f", rotateFrame: [smooth(10, { rotate: -14 }), smooth(8, { rotate: 10 }), smooth(10, { rotate: -14 }), smooth(8, { rotate: 10 })] },
          { name: "weapon", rotateFrame: [smooth(10, { rotate: -12 }), smooth(8, { rotate: 14 }), smooth(10, { rotate: -12 }), smooth(8, { rotate: 14 })] },
          { name: "plume", rotateFrame: [smooth(9, { rotate: 12 }), smooth(9, { rotate: -12 }), smooth(9, { rotate: 12 }), smooth(9, { rotate: -12 })] },
          { name: "cape_top", rotateFrame: [smooth(18, { rotate: 14 }), smooth(18, { rotate: 4 })] },
        ],
      },

      // 6. HIT RECOIL
      {
        name: "hit",
        duration: 24,
        playTimes: 0,
        bone: [
          { name: "pelvis", translateFrame: [smooth(6, { x: -14, y: 6 }), smooth(18, { x: 0, y: 0 })] },
          { name: "torso", rotateFrame: [smooth(6, { rotate: -22 }), smooth(18, { rotate: 0 })] },
          { name: "head", rotateFrame: [smooth(7, { rotate: -18 }), smooth(17, { rotate: 0 })] },
          { name: "upperarm_f", rotateFrame: [smooth(6, { rotate: 26 }), smooth(18, { rotate: 0 })] },
          { name: "upperarm_b", rotateFrame: [smooth(6, { rotate: 24 }), smooth(18, { rotate: 0 })] },
          { name: "cape_top", rotateFrame: [smooth(8, { rotate: -20 }), smooth(16, { rotate: 0 })] },
        ],
      },
    ];

    return {
      frameRate: 24,
      name: "reva_2d_human",
      version: "5.5",
      compatibleVersion: "5.5",
      armature: [
        {
          type: "Armature",
          frameRate: 24,
          name: "reva_knight",
          bone: bones,
          slot: slots,
          ik,
          skin: [{ slot: skinSlots }],
          animation: animations,
        },
      ],
    };
  }

  return {
    SKINS,
    async initFactoryWithAllSkins(factory) {
      for (const skinKey of Object.keys(SKINS)) {
        const dbName = `reva_${skinKey}`;
        const skeData = buildSkeletonJson();
        const texJson = buildTexJson(dbName);
        const tex = await svgToCanvasTexture(buildSkinSvg(skinKey));
        factory.parseDragonBonesData(skeData, dbName);
        factory.parseTextureAtlasData(texJson, tex, dbName);
      }
    },

    buildDisplay(factory, skinKey) {
      return factory.buildArmatureDisplay("reva_knight", `reva_${skinKey}`);
    },
  };
})();
