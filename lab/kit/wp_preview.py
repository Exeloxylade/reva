#!/usr/bin/env python3
"""
wp_preview.py — Instant 0-Second Live Browser Studio Preview Player for REVA.

Eliminates waiting 10+ minutes for FFmpeg MP4 renders just to inspect visuals,
timing, jokes, SFX, or edits. Builds a self-contained `preview.html` inside
`projects/<slug>/` that renders all chapter HTML pages live at 60fps synced
directly to `audio/master_preview.mp3` / `audio/master_mix.wav` / `audio/master_vo.wav`
(or a virtual clock when no audio exists yet).

Features:
  - Instant continuous playback & scrubbing across all chapters (Ch1..ChN or Pilot/Short)
  - Frame-accurate 60fps sync to master audio via `window.render(localT)`
  - Hot-reload (`R` key) to inspect HTML/SVG edits at the exact same timestamp in ~0.2s
  - Chapter jump pills, -5s/+5s (J/L), frame-step (,/.) , 0.5x..2x speed, Phone-size preview,
    Audio track switcher, and Copy-Exact-Timestamp button for fast revision notes.

Usage:
  python lab/kit/wp_preview.py projects/<slug> [--port 8765] [--build-only]
  python reva.py preview projects/<slug> [--port 8765] [--build-only]
"""
import argparse
import html as html_mod
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECTS_DIR = ROOT / "projects"

_DUR_RE = re.compile(r"\b(?:const|let|var)\s+DUR\s*=\s*([0-9]+(?:\.[0-9]+)?)\b")
_REG_DUR_RE = re.compile(r"register(?:Fusion)?Page\s*\(\s*([0-9]+(?:\.[0-9]+)?)\b")
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.I | re.S)


def _probe_html_dur(fp: Path) -> float:
    txt = fp.read_text(encoding="utf-8", errors="replace")
    m = _DUR_RE.search(txt)
    if m:
        return float(m.group(1))
    m2 = _REG_DUR_RE.search(txt)
    if m2:
        return float(m2.group(1))
    return 30.0


def _probe_html_title(fp: Path, fallback: str) -> str:
    txt = fp.read_text(encoding="utf-8", errors="replace")
    m = _TITLE_RE.search(txt)
    if m:
        raw = re.sub(r"\s+", " ", m.group(1)).strip()
        raw = re.sub(r"^Weird Protocol\s*[—\-·:]\s*", "", raw, flags=re.I)
        return raw[:64] if raw else fallback
    return fallback


def discover_chapters(proj_dir: Path, chapters_arg: str = "") -> list[dict]:
    """Discover chapter HTML pages (or pilot/short HTML) and their exact durations."""
    ev_durations = {}
    ev_meta = proj_dir / "audio" / "master_events.json"
    if ev_meta.is_file():
        try:
            data = json.loads(ev_meta.read_text(encoding="utf-8"))
            for ch in data.get("chapters") or []:
                if ch.get("html") and ch.get("dur"):
                    ev_durations[Path(ch["html"]).name] = float(ch["dur"])
        except Exception:
            pass

    files: list[Path] = []
    if chapters_arg:
        for tok in [t.strip() for t in chapters_arg.split(",") if t.strip()]:
            cand = proj_dir / (tok if tok.endswith(".html") else f"ch{tok}.html")
            if cand.is_file():
                files.append(cand)
    elif (proj_dir / "scenes.json").is_file():
        # Each standalone scene owns a page and a local clock. Never execute arbitrary manifest paths.
        names = json.loads((proj_dir / "scenes.json").read_bytes())
        if not isinstance(names, list) or not names or any(
                not isinstance(n, str) or not re.fullmatch(r"scene-[a-z0-9_-]{1,80}\.html", n) for n in names):
            raise ValueError("scenes.json needs an ordered list of scene-<id>.html files")
        if len(set(names)) != len(names):
            raise ValueError("Duplicate scene in scenes.json")
        files = [proj_dir / n for n in names]
        for page in files:
            if not page.is_file() or page.is_symlink():
                raise ValueError(f"Missing scene page: {page.name}")
            duration = _DUR_RE.search(page.read_text(encoding="utf-8"))
            if not duration or not 0 < float(duration.group(1)) < float("inf"):
                raise ValueError(f"Set an explicit positive DUR in {page.name}")
    else:
        ch_files = sorted(
            [p for p in proj_dir.glob("ch*.html") if re.match(r"^ch\d+\.html$", p.name)],
            key=lambda p: int(re.findall(r"\d+", p.name)[0]),
        )
        if ch_files:
            files = ch_files
        else:
            for name in ("pilot.html", "short.html", "video.html", "index.html"):
                cand = proj_dir / name
                if cand.is_file():
                    files = [cand]
                    break

    if not files:
        raise FileNotFoundError(f"No chapter/pilot HTML files found inside {proj_dir}")

    # Detect aspect from first HTML viewBox
    first_txt = files[0].read_text(encoding="utf-8", errors="replace")
    is_short = ('viewBox="0 0 1080 1920"' in first_txt) or ("height: 1920px" in first_txt)

    out = []
    cursor = 0.0
    for idx, fp in enumerate(files, 1):
        dur = ev_durations.get(fp.name) or _probe_html_dur(fp)
        label = fp.stem.upper()
        title = _probe_html_title(fp, label)
        out.append({
            "idx": idx,
            "file": fp.name,
            "label": label,
            "title": title,
            "start": round(cursor, 3),
            "dur": round(dur, 3),
            "end": round(cursor + dur, 3),
            "w": 1080 if is_short else 1920,
            "h": 1920 if is_short else 1080,
        })
        cursor += dur
    cut = proj_dir / "cut.json"
    if cut.exists() and not chapters_arg:
        spec = json.loads(cut.read_bytes())
        if not isinstance(spec, dict) or set(spec) != {"end"} or type(spec["end"]) not in (int, float):
            raise ValueError('cut.json needs a single numeric "end" in seconds')
        last = out[-1]
        if not last["start"] < spec["end"] <= last["end"]:
            raise ValueError("Cut end must be inside the final scene")
        last["end"] = round(spec["end"], 3)
        last["dur"] = round(last["end"] - last["start"], 3)
    return out


def discover_audio_tracks(proj_dir: Path) -> list[dict]:
    cands = [
        ("audio/master_preview.mp3", "Master Mix (Fast MP3)"),
        ("audio/master_mix.wav", "Master Mix (Lossless WAV)"),
        ("audio/master_vo.wav", "Voiceover Only (VO)"),
        ("audio/master_music.wav", "Music Bed Only"),
        ("audio/master_sfx.wav", "SFX Bus Only"),
    ]
    tracks = []
    for rel, label in cands:
        if (proj_dir / rel).is_file():
            tracks.append({"src": rel, "label": label})
    return tracks


def preview_html(proj_dir: Path, chapters_arg: str = "", *, desk=None) -> str:
    chapters = discover_chapters(proj_dir, chapters_arg)
    tracks = discover_audio_tracks(proj_dir)
    total_dur = round(sum(c["dur"] for c in chapters), 3)
    stage_w = chapters[0]["w"]
    stage_h = chapters[0]["h"]
    if (proj_dir / "scenes.json").exists():
        dims = re.search(r'<canvas width="(\d+)" height="(\d+)"', (proj_dir / chapters[0]["file"]).read_text(encoding="utf-8"))
        if dims:
            stage_w, stage_h = map(int, dims.groups())
    slug = proj_dir.name

    cfg = {
        "slug": slug,
        "totalDur": total_dur,
        "stageW": stage_w,
        "stageH": stage_h,
        "chapters": chapters,
        "tracks": tracks,
    }

    if desk:
        cfg["desk"] = desk
        stage_w, stage_h = map(int, desk["size"].split("x"))
        cfg["stageW"], cfg["stageH"] = stage_w, stage_h
    desk_script = (ROOT / "scripts/review_desk.js").read_text(encoding="utf-8") if desk else ""
    config = json.dumps(cfg).replace("<", "\\u003c")
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>REVA Live Studio Preview — {html_mod.escape(slug)}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{
    --bg: #0b0e14; --panel: #131823; --border: #253044;
    --text: #f1f5f9; --muted: #94a3b8; --accent: #ef4444; --gold: #facc15; --ok: #22c55e;
  }}
  html, body {{
    height: 100%; background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: flex; flex-direction: column; overflow: hidden; user-select: none;
  }}
  .topbar {{
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    padding: 10px 16px; background: var(--panel); border-bottom: 1px solid var(--border);
    flex-wrap: wrap;
  }}
  .brand {{ display: flex; align-items: center; gap: 10px; }}
  .dot {{ width: 10px; height: 10px; border-radius: 999px; background: var(--ok); box-shadow: 0 0 10px var(--ok); }}
  .slug {{ font-weight: 900; font-size: 14px; letter-spacing: 0.3px; }}
  .tag {{ font-size: 11px; font-weight: 800; padding: 3px 8px; border-radius: 6px; background: rgba(34,197,94,0.16); color: #86efac; }}
  .top-actions {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
  select, button {{
    background: #1e2636; color: var(--text); border: 1px solid var(--border);
    border-radius: 8px; padding: 6px 11px; font-size: 12.5px; font-weight: 700; cursor: pointer;
    transition: background 0.12s, border-color 0.12s;
  }}
  button:hover, select:hover {{ background: #29344a; border-color: #475569; }}
  button.primary {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
  button.primary:hover {{ background: #dc2626; }}
  button.active-pill {{ background: #facc15; color: #0f172a; border-color: #facc15; }}

  .viewport-wrap {{
    flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center;
    padding: 14px; position: relative; overflow: hidden;
    background: radial-gradient(circle at 50% 45%, #161d2b 0%, #090b10 75%);
  }}
  .stage-shell {{
    position: relative; background: #000; border-radius: 10px; overflow: hidden;
    box-shadow: 0 22px 60px rgba(0,0,0,0.65), 0 0 0 1px rgba(255,255,255,0.08);
    transition: width 0.2s ease, height 0.2s ease;
  }}
  .stage-scaler {{
    position: absolute; top: 0; left: 0;
    width: {stage_w}px; height: {stage_h}px;
    transform-origin: 0 0;
  }}
  iframe.ch-frame {{
    position: absolute; inset: 0; width: {stage_w}px; height: {stage_h}px;
    border: 0; display: none; background: #000;
  }}
  iframe.ch-frame.active {{ display: block; }}
  .hud-strip {{
    background: #0e131d; border-bottom: 1px solid var(--border);
    padding: 5px 16px; font-family: ui-monospace, Consolas, monospace; font-size: 12px;
    color: #cbd5e1; display: flex; align-items: center; justify-content: space-between;
  }}
  .hud-strip b {{ color: var(--gold); }}
  .toast {{
    position: absolute; bottom: 18px; left: 50%; transform: translateX(-50%);
    background: rgba(15,23,42,0.95); color: #facc15; border: 1px solid #facc15;
    padding: 7px 14px; border-radius: 999px; font-size: 12.5px; font-weight: 800;
    opacity: 0; pointer-events: none; transition: opacity 0.2s; z-index: 30;
  }}
  .toast.show {{ opacity: 1; }}

  .controls {{
    background: var(--panel); border-top: 1px solid var(--border);
    padding: 10px 16px 12px; display: flex; flex-direction: column; gap: 9px;
  }}
  .scrub-wrap {{
    position: relative; height: 26px; display: flex; align-items: center; cursor: pointer;
  }}
  .scrub-track {{
    position: relative; width: 100%; height: 9px; border-radius: 999px;
    background: #243044; overflow: visible;
  }}
  .scrub-fill {{
    position: absolute; left: 0; top: 0; bottom: 0; width: 0%;
    background: linear-gradient(90deg, #ef4444, #facc15); border-radius: 999px;
  }}
  .scrub-thumb {{
    position: absolute; top: 50%; left: 0%; width: 16px; height: 16px;
    border-radius: 50%; background: #fff; border: 3px solid #ef4444;
    transform: translate(-50%, -50%); box-shadow: 0 2px 8px rgba(0,0,0,0.5);
  }}
  .ch-tick {{
    position: absolute; top: -4px; width: 2px; height: 17px; background: rgba(255,255,255,0.45);
    pointer-events: none;
  }}
  .hover-tip {{
    position: absolute; bottom: 26px; transform: translateX(-50%);
    background: #0f172a; border: 1px solid #475569; color: #f8fafc;
    font-family: ui-monospace, Consolas, monospace; font-size: 11.5px;
    padding: 3px 8px; border-radius: 6px; white-space: nowrap; display: none; pointer-events: none;
  }}
  .ctrl-row {{
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  }}
  .ctrl-left, .ctrl-right {{ display: flex; align-items: center; gap: 7px; flex-wrap: wrap; }}
  .timecode {{
    font-family: ui-monospace, Consolas, monospace; font-size: 13.5px; font-weight: 800;
    background: #0b0e14; border: 1px solid var(--border); padding: 5px 10px; border-radius: 8px;
    min-width: 158px; text-align: center;
  }}
  .ch-bar {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
  .ch-btn {{ font-size: 12px; padding: 4px 10px; border-radius: 7px; }}
  .ch-btn.cur {{ background: #ef4444; border-color: #ef4444; color: #fff; }}
  .kbd {{ color: var(--muted); font-size: 11.5px; }}
</style>
</head>
<body>
  <div class="topbar">
    <div class="brand">
      <span class="dot"></span>
      <span class="slug">{html_mod.escape(slug)}</span>
      <span class="tag">LIVE BROWSER PREVIEW · 0s RENDER</span>
    </div>
    <div class="top-actions">
      <select id="audio-sel" title="Audio Track"></select>
      <select id="speed-sel" title="Playback Speed">
        <option value="0.5">0.5×</option>
        <option value="1" selected>1.0×</option>
        <option value="1.25">1.25×</option>
        <option value="1.5">1.5×</option>
        <option value="2">2.0×</option>
      </select>
      <button id="btn-reload" title="Hot-reload current chapter HTML (R)">↻ Reload (R)</button>
      <button id="btn-phone" title="Toggle 360px mobile readability check">📱 360px Phone</button>
      <button id="btn-copy" title="Copy current chapter & timestamp for revision notes">📋 Copy Time</button>
      <button id="btn-fs" title="Fullscreen (F)">⛶ Fullscreen</button>
    </div>
  </div>

  <div class="hud-strip"><span id="hud">Loading…</span><span style="color:#64748b;">{cfg["stageW"]}×{cfg["stageH"]} live preview</span></div>
  <div class="viewport-wrap" id="vp-wrap">
    <div class="stage-shell" id="stage-shell">
      <div class="stage-scaler" id="stage-scaler"></div>
    </div>
    <div class="toast" id="toast"></div>
  </div>

  <div class="controls">
    <div class="scrub-wrap" id="scrub-wrap">
      <div class="scrub-track" id="scrub-track">
        <div class="scrub-fill" id="scrub-fill"></div>
        <div class="scrub-thumb" id="scrub-thumb"></div>
      </div>
      <div class="hover-tip" id="hover-tip">00:00</div>
    </div>
    <div class="ctrl-row">
      <div class="ctrl-left">
        <button class="primary" id="btn-play">▶ Play</button>
        <button id="btn-back" title="Back 5s (J / Left)">⏪ -5s</button>
        <button id="btn-fwd" title="Forward 5s (L / Right)">+5s ⏩</button>
        <button id="btn-prevf" title="Prev frame (,)">◀1f</button>
        <button id="btn-nextf" title="Next frame (.)">1f▶</button>
        <span class="timecode" id="timecode">00:00.0 / 00:00.0</span>
        <input type="range" id="vol" min="0" max="1" step="0.05" value="1" style="width:76px;accent-color:#facc15;" title="Volume" />
      </div>
      <div class="ctrl-right">
        <div class="ch-bar" id="ch-bar"></div>
      </div>
    </div>
    <div class="kbd">Shortcuts: <b>Space</b> Play/Pause · <b>J / L</b> or <b>← / →</b> ±5s · <b>, / .</b> Frame step · <b>R</b> Hot-reload HTML · <b>1–9</b> Jump chapter · <b>F</b> Fullscreen</div>
  </div>

  <audio id="aud" preload="auto"></audio>

<script>
{desk_script}
const CFG = {config};
(function() {{
  const scaler = document.getElementById("stage-scaler");
  const shell = document.getElementById("stage-shell");
  const vpWrap = document.getElementById("vp-wrap");
  const hud = document.getElementById("hud");
  const toast = document.getElementById("toast");
  const aud = document.getElementById("aud");
  const audioSel = document.getElementById("audio-sel");
  const speedSel = document.getElementById("speed-sel");
  const btnPlay = document.getElementById("btn-play");
  const btnPhone = document.getElementById("btn-phone");
  const timecode = document.getElementById("timecode");
  const scrubWrap = document.getElementById("scrub-wrap");
  const scrubTrack = document.getElementById("scrub-track");
  const scrubFill = document.getElementById("scrub-fill");
  const scrubThumb = document.getElementById("scrub-thumb");
  const hoverTip = document.getElementById("hover-tip");
  const chBar = document.getElementById("ch-bar");

  let globalT = 0;
  let playing = false;
  let phoneMode = false;
  let lastWall = performance.now();
  let activeIdx = -1;
  const frames = new Map();

  function fmt(sec) {{
    sec = Math.max(0, sec || 0);
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    const d = Math.floor((sec - Math.floor(sec)) * 10);
    return `${{String(m).padStart(2, "0")}}:${{String(s).padStart(2, "0")}}.${{d}}`;
  }}

  function showToast(msg) {{
    toast.textContent = msg;
    toast.classList.add("show");
    clearTimeout(showToast._tm);
    showToast._tm = setTimeout(() => toast.classList.remove("show"), 1800);
  }}

  function layoutStage() {{
    const r = vpWrap.getBoundingClientRect();
    const pad = 28;
    const availW = Math.max(240, r.width - pad);
    const availH = Math.max(180, r.height - pad);
    const scale = phoneMode
      ? Math.min(360 / CFG.stageW, availH / CFG.stageH)
      : Math.min(availW / CFG.stageW, availH / CFG.stageH);
    shell.style.width = Math.round(CFG.stageW * scale) + "px";
    shell.style.height = Math.round(CFG.stageH * scale) + "px";
    scaler.style.transform = `scale(${{scale.toFixed(5)}})`;
  }}
  window.addEventListener("resize", layoutStage);

  function chapterFor(t) {{
    for (let i = 0; i < CFG.chapters.length; i++) {{
      const c = CFG.chapters[i];
      if (t < c.end || i === CFG.chapters.length - 1) return i;
    }}
    return 0;
  }}

  function ensureFrame(idx, forceReload = false) {{
    const c = CFG.chapters[idx];
    if (!c) return null;
    let rec = frames.get(idx);
    if (rec && !forceReload) return rec;
    if (rec && forceReload) {{
      rec.el.remove();
      frames.delete(idx);
    }}
    const ifr = document.createElement("iframe");
    ifr.className = "ch-frame";
    ifr.src = `${{c.file}}?w=${{CFG.stageW}}&h=${{CFG.stageH}}&_r=${{Date.now()}}`;
    rec = {{ el: ifr, ready: false }};
    ifr.addEventListener("load", () => {{
      const checkReady = () => {{
        try {{
          const w = ifr.contentWindow;
          if (w && typeof w.render === "function" && w.READY !== false) {{
            rec.ready = true;
            if (idx === activeIdx) renderCurrent();
            return;
          }}
        }} catch {{}}
        setTimeout(checkReady, 40);
      }};
      checkReady();
    }});
    scaler.appendChild(ifr);
    frames.set(idx, rec);
    return rec;
  }}

  function setActiveChapter(idx) {{
    if (idx === activeIdx) return;
    activeIdx = idx;
    frames.forEach((rec, k) => rec.el.classList.toggle("active", k === idx));
    const rec = ensureFrame(idx);
    if (rec) rec.el.classList.add("active");
    // Preload next chapter seamlessly so cuts never stutter!
    if (idx + 1 < CFG.chapters.length) ensureFrame(idx + 1);
    document.querySelectorAll(".ch-btn").forEach((b, k) => b.classList.toggle("cur", k === idx));
  }}

  function renderCurrent() {{
    const idx = chapterFor(globalT);
    setActiveChapter(idx);
    const c = CFG.chapters[idx];
    const localT = Math.max(0, Math.min(c.dur - 0.001, globalT - c.start));
    const rec = frames.get(idx);
    if (rec && rec.ready) {{
      try {{
        rec.el.contentWindow.render(localT);
      }} catch (e) {{
        console.error(e);
      }}
    }}
    const pct = CFG.totalDur > 0 ? (globalT / CFG.totalDur) * 100 : 0;
    scrubFill.style.width = pct.toFixed(3) + "%";
    scrubThumb.style.left = pct.toFixed(3) + "%";
    timecode.textContent = `${{fmt(globalT)}} / ${{fmt(CFG.totalDur)}}`;
    hud.textContent = `${{c.label}} · local ${{fmt(localT)}} / ${{fmt(c.dur)}} · ${{c.title}}`;
  }}

  function hasAudio() {{
    return Boolean(audioSel.value && aud.src);
  }}

  function seekTo(t) {{
    globalT = Math.max(0, Math.min(CFG.totalDur, t));
    if (hasAudio()) {{
      try {{ aud.currentTime = globalT; }} catch {{}}
    }}
    renderCurrent();
  }}

  function setPlaying(on) {{
    playing = Boolean(on);
    btnPlay.textContent = playing ? "⏸ Pause" : "▶ Play";
    lastWall = performance.now();
    if (hasAudio()) {{
      if (playing) {{
        aud.playbackRate = parseFloat(speedSel.value || "1");
        if (Math.abs((aud.currentTime || 0) - globalT) > 0.15) {{
          try {{ aud.currentTime = globalT; }} catch {{}}
        }}
        aud.play().catch(() => {{}});
      }} else {{
        aud.pause();
      }}
    }}
  }}

  // Build audio track dropdown
  if (CFG.tracks.length === 0) {{
    const opt = document.createElement("option");
    opt.value = ""; opt.textContent = "Silent Preview (No Audio)";
    audioSel.appendChild(opt);
  }} else {{
    CFG.tracks.forEach((tr, i) => {{
      const opt = document.createElement("option");
      opt.value = tr.src; opt.textContent = tr.label;
      if (i === 0) opt.selected = true;
      audioSel.appendChild(opt);
    }});
    const muteOpt = document.createElement("option");
    muteOpt.value = ""; muteOpt.textContent = "🔇 Silent Clock Only";
    audioSel.appendChild(muteOpt);
    aud.src = CFG.tracks[0].src + "?_a=" + Date.now();
  }}

  audioSel.addEventListener("change", () => {{
    const wasPlaying = playing;
    setPlaying(false);
    if (audioSel.value) {{
      aud.src = audioSel.value + "?_t=" + Date.now();
      aud.load();
      aud.addEventListener("loadedmetadata", () => {{
        seekTo(globalT);
        if (wasPlaying) setPlaying(true);
      }}, {{ once: true }});
    }} else {{
      aud.removeAttribute("src");
      if (wasPlaying) setPlaying(true);
    }}
  }});

  speedSel.addEventListener("change", () => {{
    aud.playbackRate = parseFloat(speedSel.value || "1");
  }});
  document.getElementById("vol").addEventListener("input", (e) => {{
    aud.volume = parseFloat(e.target.value);
  }});

  // Build chapter buttons & scrub ticks
  CFG.chapters.forEach((c, i) => {{
    const btn = document.createElement("button");
    btn.className = "ch-btn";
    btn.textContent = `${{c.label}} (${{fmt(c.start).slice(0,5)}})`;
    btn.title = c.title;
    btn.addEventListener("click", () => seekTo(c.start + 0.05));
    chBar.appendChild(btn);
    if (i > 0 && CFG.totalDur > 0) {{
      const tick = document.createElement("div");
      tick.className = "ch-tick";
      tick.style.left = ((c.start / CFG.totalDur) * 100).toFixed(3) + "%";
      scrubTrack.appendChild(tick);
    }}
  }});

  // Scrubbing
  let scrubbing = false;
  function timeFromEvent(e) {{
    const r = scrubTrack.getBoundingClientRect();
    const u = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width));
    return u * CFG.totalDur;
  }}
  scrubWrap.addEventListener("pointerdown", (e) => {{
    scrubbing = true;
    scrubWrap.setPointerCapture(e.pointerId);
    seekTo(timeFromEvent(e));
  }});
  scrubWrap.addEventListener("pointermove", (e) => {{
    const t = timeFromEvent(e);
    const idx = chapterFor(t);
    const r = scrubTrack.getBoundingClientRect();
    const px = Math.max(0, Math.min(r.width, e.clientX - r.left));
    hoverTip.style.display = "block";
    hoverTip.style.left = px + "px";
    hoverTip.textContent = `${{CFG.chapters[idx].label}} · ${{fmt(t)}}`;
    if (scrubbing) seekTo(t);
  }});
  scrubWrap.addEventListener("pointerup", () => {{ scrubbing = false; }});
  scrubWrap.addEventListener("pointerleave", () => {{ hoverTip.style.display = "none"; }});

  btnPlay.addEventListener("click", () => setPlaying(!playing));
  document.getElementById("btn-back").addEventListener("click", () => seekTo(globalT - 5));
  document.getElementById("btn-fwd").addEventListener("click", () => seekTo(globalT + 5));
  document.getElementById("btn-prevf").addEventListener("click", () => {{ setPlaying(false); seekTo(globalT - 1 / (CFG.desk?.fps || 24)); }});
  document.getElementById("btn-nextf").addEventListener("click", () => {{ setPlaying(false); seekTo(globalT + 1 / (CFG.desk?.fps || 24)); }});
  document.getElementById("btn-reload").addEventListener("click", () => {{
    const idx = chapterFor(globalT);
    ensureFrame(idx, true);
    frames.get(idx).el.classList.add("active");
    showToast(`Reloaded ${{CFG.chapters[idx].file}} @ ${{fmt(globalT - CFG.chapters[idx].start)}}`);
  }});
  btnPhone.addEventListener("click", () => {{
    phoneMode = !phoneMode;
    btnPhone.classList.toggle("active-pill", phoneMode);
    layoutStage();
  }});
  document.getElementById("btn-copy").addEventListener("click", () => {{
    const idx = chapterFor(globalT);
    const c = CFG.chapters[idx];
    const msg = `${{c.label}} (${{c.file}}) local=${{fmt(globalT - c.start)}} / global=${{fmt(globalT)}}`;
    navigator.clipboard?.writeText(msg).catch(() => {{}});
    showToast("Copied: " + msg);
  }});
  document.getElementById("btn-fs").addEventListener("click", () => {{
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
    else document.exitFullscreen?.();
  }});

  window.addEventListener("keydown", (e) => {{
    if (e.target && (e.target.tagName === "TEXTAREA" || e.target.tagName === "INPUT" || e.target.tagName === "SELECT")) return;
    if (e.code === "Space") {{ e.preventDefault(); setPlaying(!playing); }}
    else if (e.key === "j" || e.key === "J" || e.key === "ArrowLeft") seekTo(globalT - 5);
    else if (e.key === "l" || e.key === "L" || e.key === "ArrowRight") seekTo(globalT + 5);
    else if (e.key === ",") {{ setPlaying(false); seekTo(globalT - 1 / (CFG.desk?.fps || 24)); }}
    else if (e.key === ".") {{ setPlaying(false); seekTo(globalT + 1 / (CFG.desk?.fps || 24)); }}
    else if (e.key === "r" || e.key === "R") document.getElementById("btn-reload").click();
    else if (e.key === "f" || e.key === "F") document.getElementById("btn-fs").click();
    else if (/^[1-9]$/.test(e.key)) {{
      const k = parseInt(e.key, 10) - 1;
      if (k < CFG.chapters.length) seekTo(CFG.chapters[k].start + 0.05);
    }}
  }});

  function tick(now) {{
    const dt = (now - lastWall) / 1000;
    lastWall = now;
    if (playing) {{
      if (hasAudio() && !aud.paused && !aud.ended) {{
        globalT = aud.currentTime;
      }} else {{
        globalT += dt * parseFloat(speedSel.value || "1");
      }}
      if (globalT >= CFG.totalDur) {{
        globalT = CFG.totalDur;
        setPlaying(false);
      }}
      renderCurrent();
    }}
    requestAnimationFrame(tick);
  }}

  if (CFG.desk) {{
    window.reviewDesk({{state: CFG.desk, seekTo, setPlaying, now: () => globalT,
      ready: () => CFG.chapters.every((_, i) => frames.get(i)?.ready), audio: aud}});
  }}

  // Support URL hash or ?t=123.4 deep-linking
  const qs = new URLSearchParams(location.search);
  const initT = qs.has("t") ? parseFloat(qs.get("t")) : 0;
  layoutStage();
  seekTo(isNaN(initT) ? 0 : initT);
  requestAnimationFrame(tick);
}})();
</script>
</body>
</html>
"""
    return page


def build_preview(proj_dir: Path, chapters_arg: str = "") -> Path:
    page = preview_html(proj_dir, chapters_arg)
    out_path = proj_dir / "preview.html"
    out_path.write_text(page, encoding="utf-8")
    return out_path


def _is_server_up(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1.2) as r:
            return r.status < 500
    except Exception:
        return False


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build & serve REVA 0-Second Live Browser Studio Preview")
    ap.add_argument("project", help="Path to project directory (e.g. projects/<slug>)")
    ap.add_argument("--chapters", default="", help="Optional comma-separated chapters (e.g. 1,2,3 or pilot.html)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--build-only", action="store_true", help="Write preview.html without starting HTTP server")
    args = ap.parse_args(argv)

    proj_dir = Path(args.project).resolve()
    if not proj_dir.is_dir():
        raise SystemExit(f"Project directory not found: {proj_dir}")

    out_html = build_preview(proj_dir, args.chapters)
    try:
        rel = out_html.relative_to(PROJECTS_DIR).as_posix()
        url = f"http://127.0.0.1:{args.port}/{rel}"
    except ValueError:
        url = f"http://127.0.0.1:{args.port}/{out_html.name}"

    print(f"LIVE_PREVIEW_BUILT -> {out_html}")
    print(f"LIVE_PREVIEW_URL   -> {url}")

    if args.build_only:
        return

    if _is_server_up(args.port):
        print(f"SERVER_ALREADY_RUNNING -> {url}")
        return

    from lab.kit import reva_serve
    reva_serve.build_hub(PROJECTS_DIR)
    os.chdir(PROJECTS_DIR)
    srv = reva_serve.ThreadingHTTPServer(("127.0.0.1", args.port), reva_serve.RangeHTTPRequestHandler)
    print(f"REVA_PREVIEW_SERVER_LISTENING -> {url}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
