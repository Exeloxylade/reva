#!/usr/bin/env python3
"""
reva_review.py — Non-Blocking Live QA & Post-Finish Video Review Board Generator.

Generates a self-contained, local interactive HTML board at `<project>/qc/review_board.html`.
Never pauses or blocks the autonomous workflow:
  - Open mid-build to inspect live gate status & QA strips anytime.
  - Open after the final MP4 finishes to watch the video with 1-key timestamp flagging
    (A=Feels AI, C=Cluttered, B=Boring/Slow, V=Voice Weird, F=Joke Missed, G=Love This),
    inspect the automated checks, test thumbnails in a Dark/Light YouTube Feed
    Simulator, check YouTube AI Disclosure guidance, and export `human_review.json`.

Usage:
  python lab/kit/reva_review.py projects/<slug> [--out qc/review_board.html] [--open]
"""
import argparse
import html
import json
import os
import re
import webbrowser
from datetime import datetime
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent


def _read_json(p: Path) -> dict | None:
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception:
            return None
    return None


def _rel(target: Path | None, base_dir: Path) -> str:
    if not target or not target.exists():
        return ""
    try:
        return os.path.relpath(target, base_dir).replace("\\", "/")
    except Exception:
        return target.as_uri()


def _find_latest(proj: Path, patterns: list[str], exclude_sub: tuple[str, ...] = ("_prev", "ch1.", "ch2.", "ch3.", "ch4.", "ch5.", "ch6.")) -> Path | None:
    found = []
    for pat in patterns:
        for p in proj.glob(pat):
            if not p.is_file():
                continue
            low = p.name.lower()
            if any(ex in low for ex in exclude_sub):
                continue
            found.append(p)
    if not found:
        return None
    found.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return found[0]


def infer_ai_disclosure(proj: Path) -> dict:
    """Describe declared usage in the final cut. Asset names cannot establish provenance."""
    usage = _read_json(proj / "qc" / "ai_usage.json") or {}
    fields = ("realistic_synthetic_scene", "altered_real_event", "real_person_impersonation", "ai_music_main_focus")
    detected = [k.replace("_", " ") for k in fields if usage.get(k) is True]
    if detected:
        return {"recommended": "DISCLOSE", "level": "warn", "reason": "Declared in the final cut — " + ", ".join(detected)}
    if usage.get("complete") is True and all(usage.get(k) is False for k in fields):
        return {"recommended": "NO DECLARED TRIGGER", "level": "ok",
                "reason": "Based only on the recorded uses in this cut. Check current YouTube guidance for other uses."}
    return {"recommended": "UNKNOWN", "level": "warn",
            "reason": "Incomplete final-cut AI usage record. Check generated footage, altered events, impersonation and music."}


def extract_upload_title(proj: Path) -> str:
    uk = proj / "out" / "upload_kit.md"
    if uk.is_file():
        txt = uk.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"(?im)^\|[^|]*primary[^|]*\|\s*`([^`\n]+)`", txt)
        if m:
            return m.group(1)
        m = re.search(r"^`([^`\n]{18,75})`", txt)
        if m and not m.group(1).endswith((".mp4", ".jpg", ".png", ".wav")):
            return m.group(1).strip()
    tr = proj / "TREATMENT.md"
    if tr.is_file():
        m = re.search(r"^#\s+(.+)$", tr.read_text(encoding="utf-8", errors="replace"), re.M)
        if m:
            return m.group(1).strip()
    return proj.name.replace("-", " ").title()


def score_label(sc):
    return f"{sc['total_100']}/100" if sc["complete"] else "PENDING"


def compute_scorecard(script_lint: dict | None, audio_qc: dict | None, visual_lint: dict | None, critic: dict | None) -> dict:
    s_sc = (script_lint or {}).get("scores", {})
    p_script = s_sc.get("script_humanness_20")
    p_receipts = s_sc.get("primary_receipts_20")
    p_orig = s_sc.get("originality_policy_20")
    p_voice = (audio_qc or {}).get("voice_dynamics_20")
    p_visual = (visual_lint or {}).get("visual_craft_20")

    pillars = [
        {"key": "script", "label": "Script wording", "score": p_script, "max": 20, "status": (script_lint or {}).get("status", "PENDING")},
        {"key": "receipts", "label": "Claim links", "score": p_receipts, "max": 20, "status": (script_lint or {}).get("status", "PENDING")},
        {"key": "visual", "label": "Visual Craft & Anti-Clutter", "score": p_visual, "max": 20, "status": (visual_lint or {}).get("status", "PENDING")},
        {"key": "voice", "label": "Voice Dynamics & Pacing", "score": p_voice, "max": 20, "status": (audio_qc or {}).get("status", "PENDING")},
        {"key": "originality", "label": "Channel overlap", "score": p_orig, "max": 20, "status": ((script_lint or {}).get("channel_memory") or {}).get("status", "PENDING")},
    ]

    visual = visual_lint or {}
    if (visual.get("mode") == "offline"
            or visual.get("summary", {}).get("alive_motion_ratio", 1) is None
            or any(i.get("code") == "PARTIAL_VISUAL" for i in visual.get("issues", []))):
        pillars[2]["score"] = None
    for pillar in pillars:
        if pillar["status"] not in ("PASS", "WARN", "FAIL"):
            pillar["score"] = None
    known = [p["score"] for p in pillars if isinstance(p["score"], (int, float))]
    complete = len(known) == len(pillars)
    total = int(round(sum(known))) if complete else None
    statuses = {p["status"] for p in pillars}
    statuses.add(str((critic or {}).get("verdict", "")).upper())
    if statuses & {"FAIL", "ERROR"}:
        grade = "REVISE"
    elif not complete:
        grade = "INCOMPLETE"
    elif "WARN" in statuses:
        grade = "WARNINGS"
    else:
        grade = "CHECKS PASSED"

    return {
        "total_100": total,
        "complete": complete,
        "pillars_scored": len(known),
        "grade": grade,
        "pillars": pillars,
    }


def build_review_board(proj_dir: Path, out_html: Path | None = None, *, current=None) -> tuple[Path, dict]:
    proj = proj_dir.resolve()
    qc_dir = proj / "qc"
    qc_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_html.resolve() if out_html else (qc_dir / "review_board.html")
    base_dir = out_path.parent

    script_lint = _read_json(qc_dir / "script_lint.json")
    audio_qc = _read_json(qc_dir / "audio_qc.json")
    qc_report = _read_json(qc_dir / "qc_report.json")
    visual_lint = (qc_report or {}).get("visual_lint") or _read_json(qc_dir / "visual_lint.json")
    critic_report = _read_json(qc_dir / "critic_report.json")
    current = current or {}
    script_lint = current.get("script", script_lint)
    audio_qc = current.get("audio", audio_qc)
    visual_lint = current.get("visual", visual_lint)

    scorecard = compute_scorecard(script_lint, audio_qc, visual_lint, critic_report)
    disclosure = infer_ai_disclosure(proj)
    title = extract_upload_title(proj)

    # Discover media assets cleanly
    master_mp4 = _find_latest(proj, ["out/*master*.mp4", "out/*showcase*.mp4", "out/*short*.mp4", "out/*.mp4"])
    if master_mp4 and master_mp4.stat().st_size == 0:
        master_mp4 = None
    if (qc_report or {}).get("status") in {"FAIL", "ERROR"}:
        scorecard["grade"] = "REVISE"
    preview_audio = _find_latest(proj, ["qc/audition_hook.mp3", "audio/master_preview.mp3", "audio/master_mix*.wav", "audio/vo_tight.wav", "audio/master_vo*.wav"], exclude_sub=())
    mid_audio = _find_latest(proj, ["qc/audition_mid.mp3"], exclude_sub=())
    qc_sheet = _find_latest(proj, ["qc/qc_sheet.jpg", "qc_v3/qc_sheet.jpg", "qc/v5_polish/qc_sheet.jpg"], exclude_sub=())
    mobile_sheet = _find_latest(proj, ["qc/mobile_sheet.jpg"], exclude_sub=())
    montage = _find_latest(proj, ["out/*montage*.jpg"], exclude_sub=())
    thumb = _find_latest(proj, ["out/*thumb*.jpg", "out/*cover*.jpg", "out/*thumb*.png"], exclude_sub=("0.5.",))

    # Write combined scorecard.json alongside the HTML board
    scorecard_payload = {
        "slug": proj.name,
        "title": title,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "scorecard": scorecard,
        "disclosure": disclosure,
        "gates": {
            "script": (script_lint or {}).get("status", "PENDING"),
            "memory": ((script_lint or {}).get("channel_memory") or {}).get("status", "PENDING"),
            "audio": (audio_qc or {}).get("status", "PENDING"),
            "visual": (visual_lint or {}).get("status", "PENDING"),
            "render_qc": (qc_report or {}).get("status", "PENDING"),
            "critics": (critic_report or {}).get("verdict", "PENDING"),
            "final_mp4": "READY" if master_mp4 else "PENDING",
        },
        "master_mp4": str(master_mp4) if master_mp4 else None,
    }
    (qc_dir / "scorecard.json").write_text(json.dumps(scorecard_payload, indent=2), encoding="utf-8")

    # Embed compact board data safely into self-contained HTML
    board_data = {
        "slug": proj.name,
        "title": title,
        "generated_at": scorecard_payload["generated_at"],
        "gates": scorecard_payload["gates"],
        "scorecard": scorecard,
        "disclosure": disclosure,
        "media": {
            "mp4": _rel(master_mp4, base_dir),
            "mp4_name": master_mp4.name if master_mp4 else "",
            "audio_hook": _rel(preview_audio, base_dir),
            "audio_mid": _rel(mid_audio, base_dir),
            "qc_sheet": _rel(qc_sheet, base_dir),
            "mobile_sheet": _rel(mobile_sheet, base_dir),
            "montage": _rel(montage, base_dir),
            "thumb": _rel(thumb, base_dir),
        },
        "script_lint": {
            "status": (script_lint or {}).get("status", "PENDING"),
            "word_count": (script_lint or {}).get("word_count", 0),
            "metrics": (script_lint or {}).get("metrics", {}),
            "issues": (script_lint or {}).get("issues", []),
            "line_flags": (script_lint or {}).get("line_flags", []),
            "paragraphs": (script_lint or {}).get("paragraphs", []),
            "channel_memory": {
                "status": ((script_lint or {}).get("channel_memory") or {}).get("status", "PENDING"),
                "max_overlap_score": ((script_lint or {}).get("channel_memory") or {}).get("max_overlap_score", 0),
                "matches": ((script_lint or {}).get("channel_memory") or {}).get("matches", [])[:3],
                "reasons": ((script_lint or {}).get("channel_memory") or {}).get("reasons", []),
            },
        },
        "audio_qc": audio_qc or {},
        "visual_lint": {
            "status": (visual_lint or {}).get("status", "PENDING"),
            "visual_craft_20": (visual_lint or {}).get("visual_craft_20"),
            "summary": (visual_lint or {}).get("summary", {}),
            "issues": (visual_lint or {}).get("issues", []),
        },
        "critic_report": critic_report or {},
    }

    safe_json = json.dumps(board_data).replace("</script>", "<\\/script>")
    esc_title = html.escape(f"REVA Review Board — {proj.name}")

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{esc_title}</title>
<style>
  :root {{
    --bg: #0f172a; --card: #1e293b; --card2: #0b1220; --ink: #f8fafc; --muted: #94a3b8;
    --line: #334155; --pass: #22c55e; --warn: #f59e0b; --fail: #ef4444; --blue: #38bdf8;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--ink); padding: 18px; max-width: 1320px; margin: 0 auto; line-height: 1.45; }}
  header {{ position: sticky; top: 8px; z-index: 20; background: rgba(15,23,42,0.96); backdrop-filter: blur(8px); border: 1.5px solid var(--line); border-radius: 14px; padding: 14px 18px; margin-bottom: 16px; box-shadow: 0 10px 30px rgba(0,0,0,0.35); }}
  .row {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; }}
  h1 {{ font-size: 18px; font-weight: 800; letter-spacing: -0.01em; }}
  .sub {{ font-size: 12.5px; color: var(--muted); }}
  .pills {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }}
  .pill {{ font-size: 11.5px; font-weight: 700; padding: 3px 9px; border-radius: 999px; border: 1px solid var(--line); background: #1e293b; color: #cbd5e1; }}
  .pill.PASS, .pill.READY, .pill.ok {{ background: rgba(34,197,94,0.16); border-color: #22c55e; color: #86efac; }}
  .pill.WARN, .pill.warn {{ background: rgba(245,158,11,0.16); border-color: #f59e0b; color: #fde68a; }}
  .pill.FAIL, .pill.BLOCK {{ background: rgba(239,68,68,0.18); border-color: #ef4444; color: #fca5a5; }}
  .tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }}
  button {{ cursor: pointer; font-weight: 700; font-size: 12.5px; padding: 7px 12px; border-radius: 9px; border: 1.5px solid var(--line); background: var(--card); color: var(--ink); transition: 0.12s; }}
  button:hover {{ border-color: var(--blue); }}
  button.active {{ background: #0284c7; border-color: #38bdf8; color: #fff; }}
  button.primary {{ background: #16a34a; border-color: #22c55e; color: #fff; }}
  button.flag-btn {{ padding: 5px 9px; font-size: 12px; }}
  .grid2 {{ display: grid; grid-template-columns: 1.35fr 1fr; gap: 16px; }}
  @media (max-width: 980px) {{ .grid2 {{ grid-template-columns: 1fr; }} }}
  .card {{ background: var(--card); border: 1.5px solid var(--line); border-radius: 14px; padding: 15px; margin-bottom: 16px; }}
  .card h2 {{ font-size: 15px; font-weight: 800; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; }}
  .score-big {{ font-size: 36px; font-weight: 900; line-height: 1; }}
  .bar-row {{ margin: 8px 0; }}
  .bar-head {{ display: flex; justify-content: space-between; font-size: 12.5px; font-weight: 700; margin-bottom: 3px; }}
  .bar-bg {{ height: 9px; background: #0f172a; border-radius: 999px; overflow: hidden; border: 1px solid #334155; }}
  .bar-fill {{ height: 100%; border-radius: 999px; transition: width 0.3s; }}
  video {{ width: 100%; max-height: 540px; border-radius: 10px; background: #000; border: 1px solid var(--line); }}
  audio {{ width: 100%; margin: 6px 0; }}
  .kbd-bar {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }}
  kbd {{ background: #0f172a; border: 1px solid #475569; border-radius: 5px; padding: 1px 5px; font-family: monospace; font-size: 11px; color: #38bdf8; }}
  .flag-list {{ max-height: 360px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; margin-top: 10px; }}
  .flag-item {{ background: var(--card2); border: 1px solid var(--line); border-radius: 9px; padding: 9px 11px; font-size: 12.5px; }}
  .flag-item .meta {{ display: flex; justify-content: space-between; gap: 8px; margin-bottom: 4px; font-weight: 700; }}
  .flag-item input {{ width: 100%; margin-top: 5px; background: #1e293b; border: 1px solid #475569; color: #f8fafc; padding: 5px 8px; border-radius: 6px; font-size: 12px; }}
  .para {{ background: var(--card2); border: 1px solid var(--line); border-radius: 10px; padding: 10px 12px; margin-bottom: 10px; font-size: 13.5px; }}
  .para.has-fail {{ border-left: 4px solid var(--fail); }}
  .para.has-warn {{ border-left: 4px solid var(--warn); }}
  .tag {{ display: inline-block; font-size: 10.5px; font-weight: 800; padding: 2px 6px; border-radius: 5px; margin-right: 5px; margin-bottom: 4px; }}
  .tag.fail {{ background: rgba(239,68,68,0.22); color: #fca5a5; }}
  .tag.warn {{ background: rgba(245,158,11,0.22); color: #fde68a; }}
  .sheet-img {{ width: 100%; border-radius: 10px; border: 1px solid var(--line); margin-top: 8px; }}
  .tab-panel {{ display: none; }}
  .tab-panel.active {{ display: block; }}

  .yt-feed {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; padding: 16px; border-radius: 12px; transition: 0.15s; }}
  .yt-feed.dark {{ background: #0f0f0f; color: #f1f1f1; }}
  .yt-feed.light {{ background: #ffffff; color: #0f0f0f; border: 1px solid #cbd5e1; }}
  .yt-feed.mobile {{ grid-template-columns: 1fr; max-width: 390px; margin: 0 auto; }}
  .yt-card {{ font-family: Roboto, Arial, sans-serif; }}
  .yt-thumb {{ width: 100%; aspect-ratio: 16/9; border-radius: 10px; object-fit: cover; background: #272727; display: block; }}
  .yt-dummy {{ width: 100%; aspect-ratio: 16/9; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 13px; padding: 12px; text-align: center; }}
  .yt-title {{ font-size: 13.5px; font-weight: 700; margin-top: 7px; line-height: 1.3; }}
  .yt-meta {{ font-size: 11.5px; opacity: 0.68; margin-top: 3px; }}
  .issue-line {{ padding: 7px 10px; border-radius: 8px; margin-bottom: 6px; font-size: 12.5px; background: var(--card2); border-left: 3px solid var(--warn); }}
  .issue-line.FAIL {{ border-left-color: var(--fail); }}
</style>
</head>
<body>
<header>
  <div class="row">
    <div>
      <h1 id="hdrTitle">REVA Review Board</h1>
      <div class="sub" id="hdrSub">Non-blocking live QA &amp; post-finish review cockpit</div>
    </div>
    <div class="row">
      <a href="../../review_hub.html" style="text-decoration:none"><button type="button">← All Projects Hub</button></a>
      <button class="primary" onclick="exportReview()">Export human_review.json</button>
      <button onclick="copyAgentFixPrompt()">Copy Fix Prompt</button>
    </div>
  </div>
  <div class="pills" id="gatePills"></div>
  <div class="tabs">
    <button class="active" data-tab="watch" onclick="showTab('watch', this)">1. Watch &amp; Flag MP4</button>
    <button data-tab="script" onclick="showTab('script', this)">2. Script Redline &amp; Originality</button>
    <button data-tab="visual" onclick="showTab('visual', this)">3. Visual QA &amp; 360px Mobile</button>
    <button data-tab="feed" onclick="showTab('feed', this)">4. YouTube Feed &amp; Disclosure</button>
  </div>
</header>

<!-- TAB 1: WATCH & FLAG + SCORECARD -->
<section id="tab-watch" class="tab-panel active">
  <div class="grid2">
    <div>
      <div class="card">
        <h2><span>Finished Video &amp; Live Timestamp Flagger</span><span class="sub" id="mediaLabel"></span></h2>
        <div id="playerWrap"></div>
        <div class="kbd-bar">
          <button class="flag-btn" onclick="addTimeFlag('FEELS_AI')"><kbd>A</kbd> Feels AI</button>
          <button class="flag-btn" onclick="addTimeFlag('CLUTTERED')"><kbd>C</kbd> Cluttered</button>
          <button class="flag-btn" onclick="addTimeFlag('BORING_SLOW')"><kbd>B</kbd> Boring/Slow</button>
          <button class="flag-btn" onclick="addTimeFlag('VOICE_WEIRD')"><kbd>V</kbd> Voice Weird</button>
          <button class="flag-btn" onclick="addTimeFlag('JOKE_MISSED')"><kbd>F</kbd> Joke Missed</button>
          <button class="flag-btn" onclick="addTimeFlag('LOVE_THIS')"><kbd>G</kbd> Love This</button>
          <span class="sub" style="margin-left:auto"><kbd>Space</kbd> Play · <kbd>J</kbd>/<kbd>L</kbd> ±5s</span>
        </div>
        <div class="flag-list" id="flagList"></div>
      </div>

      <div class="card" id="issuesCard">
        <h2>Automated Anti-Slop &amp; Critic Warnings</h2>
        <div id="issuesList"></div>
      </div>
    </div>

    <div>
      <div class="card">
        <h2><span>Automated checks</span><span class="pill" id="gradePill"></span></h2>
        <div class="row" style="margin-bottom:10px">
          <div class="score-big" id="scoreBig">--</div>
          <div class="sub" id="scoreMeta"></div>
        </div>
        <div id="scoreBars"></div>
      </div>

      <div class="card">
        <h2>Optional private notes · outside scoring</h2>
        <textarea id="overallNote" rows="3" placeholder="Optional overall reaction or direction note for next revision..." style="width:100%;margin-top:8px;background:#0b1220;border:1px solid #334155;color:#f8fafc;border-radius:8px;padding:8px;font-size:12.5px;"></textarea>
      </div>
    </div>
  </div>
</section>

<!-- TAB 2: SCRIPT REDLINE -->
<section id="tab-script" class="tab-panel">
  <div class="card">
    <h2><span>Script Anti-Slop &amp; Spoken-Voice Redline</span><span class="sub" id="scriptStats"></span></h2>
    <div id="memoryBox" style="margin-bottom:12px"></div>
    <div id="scriptParas"></div>
  </div>
</section>

<!-- TAB 3: VISUAL QA & 360px MOBILE -->
<section id="tab-visual" class="tab-panel">
  <div class="card">
    <h2><span>360px Mobile Legibility Strip &amp; Contact Sheets</span><span class="sub" id="visualStats"></span></h2>
    <div id="visualWrap"></div>
  </div>
</section>

<!-- TAB 4: YOUTUBE FEED SIMULATOR & AI DISCLOSURE -->
<section id="tab-feed" class="tab-panel">
  <div class="card">
    <h2>
      <span>YouTube Feed Thumbnail Simulator</span>
      <span>
        <button onclick="setFeedMode('dark')">Dark Mode</button>
        <button onclick="setFeedMode('light')">Light Mode</button>
        <button onclick="toggleFeedMobile()">Toggle 360px Phone</button>
      </span>
    </h2>
    <div id="ytFeed" class="yt-feed dark"></div>
  </div>
  <div class="card">
    <h2><span>YouTube AI Disclosure Assistant</span><span class="pill" id="discPill"></span></h2>
    <p id="discReason" class="sub" style="font-size:13.5px;color:#e2e8f0"></p>
  </div>
</section>

<script>
const DATA = {safe_json};
const STORE_KEY = 'reva_human_review_' + DATA.slug;
let state = {{ flags: [], paraFlags: {{}}, note: '' }};
try {{
  const saved = JSON.parse(localStorage.getItem(STORE_KEY) || 'null');
  if (saved) state = Object.assign(state, saved);
}} catch (_) {{}}

function saveState() {{ try {{ localStorage.setItem(STORE_KEY, JSON.stringify(state)); }} catch (_) {{}} }}
function fmtTime(s) {{ s = Math.max(0, Number(s) || 0); const m = Math.floor(s / 60); const r = (s % 60).toFixed(1).padStart(4, '0'); return `${{m}}:${{r}}`; }}

function showTab(id, btn) {{
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tabs button').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + id).classList.add('active');
  if (btn) btn.classList.add('active');
}}

function initHeader() {{
  document.getElementById('hdrTitle').textContent = `REVA Review Board — ${{DATA.slug}}`;
  document.getElementById('hdrSub').textContent = `${{DATA.title}} · Updated ${{DATA.generated_at}} (Non-blocking: inspect anytime or after final render)`;
  const gp = document.getElementById('gatePills');
  gp.innerHTML = Object.entries(DATA.gates).map(([k, v]) => `<span class="pill ${{v}}">${{k.toUpperCase()}}: ${{v}}</span>`).join('');
}}

function initScorecard() {{
  const sc = DATA.scorecard;
  const severity = sc.grade === 'REVISE' ? 'FAIL' : (sc.grade === 'CHECKS PASSED' ? 'PASS' : 'WARN');
  document.getElementById('scoreBig').textContent = sc.complete ? `${{sc.total_100}}/100` : '—';
  document.getElementById('scoreBig').style.color = severity === 'FAIL' ? '#ef4444' : (severity === 'PASS' ? '#22c55e' : '#f59e0b');
  document.getElementById('gradePill').textContent = sc.grade;
  document.getElementById('gradePill').className = 'pill ' + severity;
  document.getElementById('scoreMeta').textContent = `${{sc.pillars_scored}}/5 pillars scored`;

  document.getElementById('scoreBars').innerHTML = sc.pillars.map(p => {{
    const val = p.score == null ? 0 : p.score;
    const pct = Math.round((val / p.max) * 100);
    const col = p.score == null ? '#475569' : (val >= 16 ? '#22c55e' : (val >= 12 ? '#f59e0b' : '#ef4444'));
    return `<div class="bar-row"><div class="bar-head"><span>${{p.label}}</span><span>${{p.score == null ? 'PENDING' : val + '/' + p.max}}</span></div><div class="bar-bg"><div class="bar-fill" style="width:${{pct}}%;background:${{col}}"></div></div></div>`;
  }}).join('');
}}

function initPlayer() {{
  const wrap = document.getElementById('playerWrap');
  const m = DATA.media;
  if (m.mp4) {{
    document.getElementById('mediaLabel').textContent = m.mp4_name;
    wrap.innerHTML = `<video id="mainMedia" controls preload="metadata" src="${{m.mp4}}"></video>`;
  }} else if (m.audio_hook) {{
    document.getElementById('mediaLabel').textContent = 'Audio preview (MP4 not rendered yet)';
    wrap.innerHTML = `<div class="sub" style="margin-bottom:6px">Hook / Voice Audition:</div><audio id="mainMedia" controls src="${{m.audio_hook}}"></audio>` +
      (m.audio_mid ? `<div class="sub">Mid-Video Audition:</div><audio controls src="${{m.audio_mid}}"></audio>` : '');
  }} else {{
    wrap.innerHTML = `<div class="sub" style="padding:20px;background:#0b1220;border-radius:10px">No MP4 or audio generated yet — live Script/QA tabs are ready above.</div>`;
  }}
}}

function addTimeFlag(tag) {{
  const el = document.getElementById('mainMedia');
  const t = el ? Number(el.currentTime || 0) : 0;
  state.flags.push({{ id: Date.now(), t: Number(t.toFixed(1)), tag, note: '' }});
  state.flags.sort((a, b) => a.t - b.t);
  saveState();
  renderFlags();
}}

function seekTo(t) {{
  const el = document.getElementById('mainMedia');
  if (el) {{ el.currentTime = t; el.play().catch(() => {{}}); }}
}}

function removeFlag(id) {{
  state.flags = state.flags.filter(f => f.id !== id);
  saveState();
  renderFlags();
}}

function updateFlagNote(id, val) {{
  const f = state.flags.find(x => x.id === id);
  if (f) {{ f.note = val; saveState(); }}
}}

function renderFlags() {{
  const el = document.getElementById('flagList');
  if (!state.flags.length) {{
    el.innerHTML = `<div class="sub" style="padding:8px 0">No timestamp flags yet. While watching, hit <kbd>A</kbd>/<kbd>C</kbd>/<kbd>B</kbd>/<kbd>V</kbd>/<kbd>F</kbd>/<kbd>G</kbd> to pin the exact second.</div>`;
    return;
  }}
  el.innerHTML = state.flags.map(f => `
    <div class="flag-item">
      <div class="meta">
        <span><a href="#" onclick="seekTo(${{f.t}});return false" style="color:#38bdf8;text-decoration:none">@ ${{fmtTime(f.t)}}</a> · <strong>${{f.tag}}</strong></span>
        <button style="padding:2px 7px;font-size:11px" onclick="removeFlag(${{f.id}})">✕</button>
      </div>
      <input type="text" value="${{(f.note || '').replace(/"/g, '&quot;')}}" placeholder="Optional 4-word note..." oninput="updateFlagNote(${{f.id}}, this.value)" />
    </div>
  `).join('');
}}

function initIssues() {{
  const all = [];
  (DATA.script_lint.issues || []).forEach(i => all.push({{ src: 'SCRIPT', sev: i.severity, msg: `${{i.code}}: ${{i.msg}}` }}));
  (DATA.audio_qc.fails || []).forEach(m => all.push({{ src: 'AUDIO', sev: 'FAIL', msg: m }}));
  (DATA.audio_qc.warns || []).forEach(m => all.push({{ src: 'AUDIO', sev: 'WARN', msg: m }}));
  (DATA.visual_lint.issues || []).forEach(i => all.push({{ src: 'VISUAL', sev: i.severity, msg: `${{i.code}}: ${{i.msg}}` }}));
  if (DATA.critic_report && DATA.critic_report.findings) {{
    DATA.critic_report.findings.forEach(f => all.push({{ src: 'CRITIC', sev: f.severity || 'WARN', msg: f.message || String(f) }}));
  }}
  const box = document.getElementById('issuesList');
  if (!all.length) {{
    box.innerHTML = `<div class="pill">No recorded findings. Check stage coverage above.</div>`;
    return;
  }}
  box.innerHTML = all.map(x => `<div class="issue-line ${{x.sev}}"><strong>[${{x.src}} · ${{x.sev}}]</strong> ${{x.msg}}</div>`).join('');
}}

function initNotes() {{
  const noteEl = document.getElementById('overallNote');
  noteEl.value = state.note || '';
  noteEl.oninput = () => {{ state.note = noteEl.value; saveState(); }};
}}

function initScriptTab() {{
  const sl = DATA.script_lint;
  const m = sl.metrics || {{}};
  document.getElementById('scriptStats').textContent = sl.word_count
    ? `${{sl.word_count}} words · Antithesis: ${{m.antithesis_count || 0}} · Clichés: ${{m.cliche_count || 0}} · Contractions: ${{Math.round((m.contraction_ratio || 0) * 100)}}%`
    : 'Run reva gate --stage script to populate';

  const mem = sl.channel_memory || {{}};
  const mb = document.getElementById('memoryBox');
  if (mem.matches && mem.matches.length) {{
    mb.innerHTML = `<div class="issue-line ${{mem.status}}"><strong>[CHANNEL MEMORY · ${{mem.status}}]</strong> Max cross-episode overlap: ${{Math.round((mem.max_overlap_score || 0) * 100)}}% — ` +
      mem.matches.map(x => `${{x.other_slug}} (${{Math.round(x.overlap_score * 100)}}%, ${{x.echoed_sentence_count}} echoed lines)`).join(' · ') + `</div>`;
  }}

  const flagsByPara = {{}};
  (sl.line_flags || []).forEach(f => {{ (flagsByPara[f.paragraph] = flagsByPara[f.paragraph] || []).push(f); }});
  const wrap = document.getElementById('scriptParas');
  wrap.innerHTML = (sl.paragraphs || []).map((p, i) => {{
    const pnum = i + 1;
    const fl = flagsByPara[pnum] || [];
    const cls = fl.some(x => x.severity === 'fail') ? 'has-fail' : (fl.length ? 'has-warn' : '');
    const tags = fl.map(x => `<span class="tag ${{x.severity}}">${{x.kind.toUpperCase()}}: ${{x.snippet}}</span>`).join('');
    const curMark = state.paraFlags[pnum] || '';
    return `<div class="para ${{cls}}">
      <div class="row" style="margin-bottom:5px"><span class="sub"><strong>P${{pnum}}</strong></span>
        <span>
          <button style="padding:2px 7px;font-size:11px;${{curMark==='AI'?'background:#dc2626':''}}" onclick="markPara(${{pnum}},'AI')">Sounds AI</button>
          <button style="padding:2px 7px;font-size:11px;${{curMark==='SPOKEN'?'background:#d97706':''}}" onclick="markPara(${{pnum}},'SPOKEN')">More Spoken</button>
          <button style="padding:2px 7px;font-size:11px;${{curMark==='CUT'?'background:#475569':''}}" onclick="markPara(${{pnum}},'CUT')">Trim</button>
        </span>
      </div>
      <div>${{tags}}</div>
      <div>${{p.replace(/</g, '&lt;')}}</div>
    </div>`;
  }}).join('') || `<div class="sub">No script report yet.</div>`;
}}

function markPara(pnum, val) {{
  state.paraFlags[pnum] = (state.paraFlags[pnum] === val) ? '' : val;
  saveState();
  initScriptTab();
}}

function initVisualTab() {{
  const m = DATA.media;
  const vl = DATA.visual_lint;
  document.getElementById('visualStats').textContent = vl.visual_craft_20 != null
    ? `Visual Craft: ${{vl.visual_craft_20}}/20 · Dashboard frames: ${{(vl.summary || {{}}).dashboard_frames || 0}}`
    : 'Run reva gate --stage visual to populate';
  let h = '';
  if (m.mobile_sheet) h += `<h3>360px Phone Legibility Strip</h3><img class="sheet-img" src="${{m.mobile_sheet}}" />`;
  if (m.qc_sheet) h += `<h3 style="margin-top:14px">Director Beat Contact Sheet</h3><img class="sheet-img" src="${{m.qc_sheet}}" />`;
  if (m.montage) h += `<h3 style="margin-top:14px">Final Render Montage</h3><img class="sheet-img" src="${{m.montage}}" />`;
  document.getElementById('visualWrap').innerHTML = h || `<div class="sub">No visual contact sheets found yet.</div>`;
}}

function initFeedTab() {{
  const m = DATA.media;
  const feed = document.getElementById('ytFeed');
  const comps = [
    ['How Airlines Secretly Became Banks', 'Wendover Productions · 2.1M views · 5 days ago', '#1e3a8a'],
    ['Why Nobody Can Afford Homes Anymore', 'How Money Works · 740K views · 2 days ago', '#14532d'],
    ['Inside The $40B Chip Supply Squeeze', 'Bloomberg Originals · 312K views · 1 day ago', '#3f3f46'],
    ['The Weird Math Behind Index Funds', 'Plain Bagel · 189K views · 4 days ago', '#7c2d12'],
    ['Why Central Banks Fear 5% Yields', 'Economics Explained · 490K views · 3 days ago', '#581c87']
  ];
  const ourThumb = m.thumb
    ? `<img class="yt-thumb" src="${{m.thumb}}" />`
    : `<div class="yt-dummy" style="background:#334155">No thumbnail yet (add out/*thumb*.jpg)</div>`;
  const cards = [
    `<div class="yt-card" style="outline:2px solid #38bdf8;border-radius:12px;padding:6px">${{ourThumb}}<div class="yt-title">${{DATA.title}}</div><div class="yt-meta">YOUR CHANNEL · Just now</div></div>`,
    ...comps.map(c => `<div class="yt-card" style="padding:6px"><div class="yt-dummy" style="background:${{c[2]}};color:#fff">${{c[0]}}</div><div class="yt-title">${{c[0]}}</div><div class="yt-meta">${{c[1]}}</div></div>`)
  ];
  // Put our video in slot #2 so you compare it naturally in the grid!
  const ordered = [cards[1], cards[0], cards[2], cards[3], cards[4], cards[5]];
  feed.innerHTML = ordered.join('');

  const d = DATA.disclosure;
  document.getElementById('discPill').textContent = d.recommended;
  document.getElementById('discPill').className = 'pill ' + d.level;
  document.getElementById('discReason').textContent = d.reason;
}}

function setFeedMode(mode) {{
  const f = document.getElementById('ytFeed');
  f.classList.remove('dark', 'light');
  f.classList.add(mode);
}}
function toggleFeedMobile() {{ document.getElementById('ytFeed').classList.toggle('mobile'); }}

function buildExportPayload() {{
  return {{
    slug: DATA.slug,
    reviewed_at: new Date().toISOString(),
    timestamp_flags: state.flags,
    paragraph_flags: Object.fromEntries(Object.entries(state.paraFlags).filter(([_, v]) => v)),
    overall_note: state.note
  }};
}}

function exportReview() {{
  const blob = new Blob([JSON.stringify(buildExportPayload(), null, 2)], {{ type: 'application/json' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'human_review.json';
  a.click();
}}

function copyAgentFixPrompt() {{
  const p = buildExportPayload();
  const lines = [`Fix my review flags for projects/${{DATA.slug}}:`];
  p.timestamp_flags.forEach(f => lines.push(`- @ ${{fmtTime(f.t)}} [${{f.tag}}] ${{f.note || ''}}`));
  Object.entries(p.paragraph_flags).forEach(([k, v]) => lines.push(`- Script P${{k}} [${{v}}]`));
  if (p.overall_note) lines.push(`- Note: ${{p.overall_note}}`);
  navigator.clipboard.writeText(lines.join('\\n')).then(() => alert('Copied surgical fix prompt to clipboard!'));
}}

document.addEventListener('keydown', e => {{
  if (e.target && ['INPUT', 'TEXTAREA'].includes(e.target.tagName)) return;
  const k = e.key.toLowerCase();
  const el = document.getElementById('mainMedia');
  if (k === ' ' && el) {{ e.preventDefault(); el.paused ? el.play() : el.pause(); }}
  else if (k === 'j' && el) el.currentTime = Math.max(0, el.currentTime - 5);
  else if (k === 'l' && el) el.currentTime = Math.min(el.duration || 9999, el.currentTime + 5);
  else if (k === 'a') addTimeFlag('FEELS_AI');
  else if (k === 'c') addTimeFlag('CLUTTERED');
  else if (k === 'b') addTimeFlag('BORING_SLOW');
  else if (k === 'v') addTimeFlag('VOICE_WEIRD');
  else if (k === 'f') addTimeFlag('JOKE_MISSED');
  else if (k === 'g') addTimeFlag('LOVE_THIS');
}});

initHeader(); initScorecard(); initPlayer(); renderFlags(); initIssues(); initNotes(); initScriptTab(); initVisualTab(); initFeedTab();
</script>
</body>
</html>
"""
    out_path.write_text(html_doc, encoding="utf-8")
    return out_path, scorecard_payload


def main():
    ap = argparse.ArgumentParser(description="REVA Non-Blocking Live QA & Post-Finish Review Board")
    ap.add_argument("project_dir", help="Project directory (e.g. projects/my-episode)")
    ap.add_argument("--out", default="", help="Optional output HTML path (default: <project>/qc/review_board.html)")
    ap.add_argument("--open", action="store_true", help="Open generated review board in default browser")
    args = ap.parse_args()

    out_p = Path(args.out) if args.out else None
    board_path, payload = build_review_board(Path(args.project_dir), out_p)
    sc = payload["scorecard"]
    print(f"REVA_REVIEW_BOARD_READY -> {board_path}")
    print(f"  Scorecard:  {score_label(sc)} ({sc['grade']}) [{sc['pillars_scored']}/5 pillars]")
    print(f"  Disclosure: {payload['disclosure']['recommended']}")
    if args.open:
        webbrowser.open(board_path.as_uri())


if __name__ == "__main__":
    main()
