/* reva_motion.js - REVA Studio Deterministic Motion, Monotone Cubic Spline,
 * Camera Track & Timeline/Event Contract Engine (zero external dependencies).
 *
 * Exposes window.RevaMotion:
 *   - Deterministic PRNG & noise: mulberry32, hash, vnoise, stepTime
 *   - Easing & envelopes: TAU, clamp, lerp, seg, ss, eio, eo, ei, back, spring, env
 *   - Monotone cubic interpolation (Fritsch-Carlson): monotone, track, camTrack
 *   - Page & SFX timeline contract: createTimeline(dur) -> ev() + bind()
 *     (sets window.DUR, window.EV, window.render, window.renderAt, window.READY)
 */
(function (global) {
  "use strict";

  const TAU = Math.PI * 2;
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const seg = (t, a, b) => (Math.abs(b - a) < 1e-9 ? (t >= b ? 1 : 0) : clamp((t - a) / (b - a)));
  const ss = (t) => {
    const u = clamp(t);
    return u * u * (3 - 2 * u);
  };
  const eio = (t) => {
    const u = clamp(t);
    return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
  };
  const eo = (t) => 1 - Math.pow(1 - clamp(t), 3);
  const ei = (t) => Math.pow(clamp(t), 3);
  const back = (t, s = 1.8) => {
    const u = clamp(t) - 1;
    return 1 + u * u * ((s + 1) * u + s);
  };
  const spring = (t, k = 7, z = 0.35) => {
    const u = Math.max(0, t);
    return 1 - Math.exp(-z * k * u) * Math.cos(k * Math.sqrt(Math.max(1e-4, 1 - z * z)) * u * 1.6);
  };
  const env = (t, a, b, fi = 0.3, fo = 0.3) => Math.min(seg(t, a, a + fi), 1 - seg(t, b - fo, b));

  function mulberry32(seed) {
    let a = seed | 0;
    return function () {
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function hash(n) {
    const v = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return v - Math.floor(v);
  }

  function vnoise(x) {
    const i = Math.floor(x);
    const f = x - i;
    const u = f * f * (3 - 2 * f);
    return lerp(hash(i), hash(i + 1), u);
  }

  /* Snap world actor simulation clock to hz steps/sec while camera remains continuous */
  function stepTime(t, hz = 8) {
    return hz > 0 ? Math.floor(Math.max(0, t) * hz) / hz : t;
  }

  /* Fritsch-Carlson monotone cubic interpolation (prevents macro camera overshoot) */
  function monotone(keys) {
    if (!keys || !keys.length) return () => 0;
    if (keys.length === 1) {
      const y0 = keys[0][1];
      return () => y0;
    }
    const sorted = keys.slice().sort((a, b) => a[0] - b[0]);
    const n = sorted.length;
    const xs = sorted.map((k) => k[0]);
    const ys = sorted.map((k) => k[1]);
    const d = [];
    const m = new Array(n).fill(0);
    for (let i = 0; i < n - 1; i++) {
      const dx = Math.max(1e-6, xs[i + 1] - xs[i]);
      d.push((ys[i + 1] - ys[i]) / dx);
    }
    m[0] = d[0];
    m[n - 1] = d[n - 2];
    for (let i = 1; i < n - 1; i++) {
      m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
    }
    for (let i = 0; i < n - 1; i++) {
      if (Math.abs(d[i]) < 1e-12) {
        m[i] = 0;
        m[i + 1] = 0;
        continue;
      }
      const a = m[i] / d[i];
      const b = m[i + 1] / d[i];
      const s = a * a + b * b;
      if (s > 9) {
        const k = 3 / Math.sqrt(s);
        m[i] = k * a * d[i];
        m[i + 1] = k * b * d[i];
      }
    }
    return function (t) {
      if (t <= xs[0]) return ys[0];
      if (t >= xs[n - 1]) return ys[n - 1];
      let i = 0;
      while (i < n - 2 && t > xs[i + 1]) i++;
      const h = Math.max(1e-6, xs[i + 1] - xs[i]);
      const u = (t - xs[i]) / h;
      const u2 = u * u;
      const u3 = u2 * u;
      return (
        (2 * u3 - 3 * u2 + 1) * ys[i] +
        (u3 - 2 * u2 + u) * h * m[i] +
        (-2 * u3 + 3 * u2) * ys[i + 1] +
        (u3 - u2) * h * m[i + 1]
      );
    };
  }

  /* Multi-dimensional keyframe track: [[t, [a, b, ...]], ...] -> t => [a(t), b(t), ...] */
  function track(keys) {
    if (!keys || !keys.length) return () => [];
    const dim = keys[0][1].length;
    const fs = [];
    for (let j = 0; j < dim; j++) {
      fs.push(monotone(keys.map((k) => [k[0], k[1][j]])));
    }
    return (t) => fs.map((f) => f(t));
  }

  /* Monotone camera path bound to ctx.setCam(px, py, pz, lx, ly, lz, fov, shadowExtent) */
  function camTrack(ctx, keys) {
    const normKeys = keys.map(([t, v]) => [
      t,
      [
        v[0],
        v[1],
        v[2],
        v[3],
        v[4],
        v[5],
        v.length > 6 && v[6] != null ? v[6] : 30,
        v.length > 7 && v[7] != null ? v[7] : 5.5,
      ],
    ]);
    const fn = track(normKeys);
    return function (t) {
      const p = fn(t);
      if (ctx && typeof ctx.setCam === "function") {
        ctx.setCam(p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7]);
      }
      return p;
    };
  }

  /* Single timeline driving picture, EV sound hits, DUR & READY page contract */
  function createTimeline(dur) {
    const duration = Math.max(0.1, Number(dur) || 1.0);
    const events = [];
    function ev(t, type, opts = {}) {
      const item = Object.assign(
        {
          t: Math.round(clamp(Number(t) || 0, 0, duration) * 10000) / 10000,
          type: String(type || "pop"),
        },
        opts
      );
      events.push(item);
      events.sort((a, b) => a.t - b.t);
      return item;
    }
    function clear() {
      events.length = 0;
    }
    function bind(renderFn) {
      global.DUR = duration;
      global.EV = events;
      const wrapped = function (t) {
        return renderFn(Number(t) || 0);
      };
      global.render = wrapped;
      global.renderAt = wrapped;
      if (typeof global.READY === "undefined") {
        global.READY = true;
      }
      if (typeof document !== "undefined" && document.body) {
        document.body.dataset.ready = "1";
      }
      return wrapped;
    }
    return { dur: duration, events, ev, clear, bind };
  }

  global.RevaMotion = {
    TAU,
    clamp,
    lerp,
    seg,
    ss,
    eio,
    eo,
    ei,
    back,
    spring,
    env,
    mulberry32,
    hash,
    vnoise,
    stepTime,
    monotone,
    track,
    camTrack,
    createTimeline,
  };
})(typeof window !== "undefined" ? window : globalThis);
