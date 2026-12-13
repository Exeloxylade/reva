#!/usr/bin/env python3
"""
reva_serve.py — Lightweight Range-capable local HTTP server + All-Projects Review Hub for REVA.

Serves `projects/` over http://127.0.0.1:<port>/ with HTTP 206 byte-range support so
HTML5 <video> seeking (J/L hotkeys and clicking timestamp flags) works smoothly.

Usage:
  python lab/kit/reva_serve.py [--port 8765] [--build-hub-only]
"""
import argparse
import html
import json
import mimetypes
import os
import re
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECTS_DIR = ROOT / "projects"


def build_hub(projects_dir: Path = PROJECTS_DIR) -> Path:
    rows = []
    for child in sorted(projects_dir.iterdir()):
        if not child.is_dir() or child.name.startswith((".", "_")):
            continue
        sc_file = child / "qc" / "scorecard.json"
        board = child / "qc" / "review_board.html"
        if not sc_file.is_file():
            continue
        try:
            data = json.loads(sc_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        sc = data.get("scorecard", {})
        sl_file = child / "qc" / "script_lint.json"
        vl_file = child / "qc" / "visual_lint.json"
        sl = json.loads(sl_file.read_text(encoding="utf-8")) if sl_file.is_file() else {}
        vl = json.loads(vl_file.read_text(encoding="utf-8")) if vl_file.is_file() else {}

        score = sc.get("total_100") if sc.get("complete") else None
        issues = []
        for iss in sl.get("issues", []):
            issues.append(f"[{iss.get('severity')}] {iss.get('code')}: {iss.get('msg')}")
        for iss in vl.get("issues", []):
            issues.append(f"[{iss.get('severity')}] {iss.get('code')}: {iss.get('msg')}")

        gates = set(data.get("gates", {}).values())
        if gates & {"FAIL", "ERROR"} or sc.get("grade") == "REVISE":
            verdict, vcls = "REVISE", "fail"
        elif score is None or "SKIPPED" in gates:
            verdict, vcls = "INCOMPLETE", "warn"
        elif gates & {"WARN", "PENDING"}:
            verdict, vcls = "CHECK WARNINGS / PENDING", "warn"
        else:
            verdict, vcls = "CHECKS PASSED", "pass"

        rows.append({
            "slug": child.name,
            "title": data.get("title", child.name),
            "score": score,
            "grade": sc.get("grade", ""),
            "verdict": verdict,
            "vcls": vcls,
            "gates": data.get("gates", {}),
            "pillars": sc.get("pillars", []),
            "issues": issues[:4],
            "has_board": board.is_file(),
            "board_rel": f"{child.name}/qc/review_board.html",
            "has_preview": (child / "preview.html").is_file(),
            "preview_rel": f"{child.name}/preview.html",
        })

    # Sort worst AI-slop risk first so problem videos jump straight to the top
    rows.sort(key=lambda r: (r["score"] if r["score"] is not None else -1, r["slug"]))

    cards_html = []
    for r in rows:
        pillar_chips = " ".join(
            f"<span class='chip'>{html.escape(p['label'].split()[0])}: <b>{'--' if p['score'] is None else str(p['score']) + '/20'}</b></span>"
            for p in r["pillars"]
        )
        issue_html = "".join(f"<li>{html.escape(i)}</li>" for i in r["issues"]) or "<li>No script or visual flags recorded.</li>"
        btn = f"<a class='open-btn' href='{html.escape(r['board_rel'])}'>Open Review Board →</a>" if r["has_board"] else ""
        pbtn = f" <a class='open-btn' style='background:#16a34a;' href='{html.escape(r['preview_rel'])}'>▶ Live Browser Preview (0s Render)</a>" if r.get("has_preview") else ""
        cards_html.append(f"""
        <div class="card {r['vcls']}">
          <div class="top">
            <div>
              <div class="slug">{html.escape(r['slug'])}</div>
              <div class="title">{html.escape(r['title'])}</div>
            </div>
            <div class="right">
              <div class="score {r['vcls']}">{'—' if r['score'] is None else str(r['score']) + '/100'}</div>
              <span class="badge {r['vcls']}">{html.escape(r['verdict'])}</span>
            </div>
          </div>
          <div class="chips">{pillar_chips}</div>
          <ul class="issues">{issue_html}</ul>
          <div class="foot">{btn}{pbtn}</div>
        </div>""")

    hub_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>REVA Channel Anti-Slop Review Hub</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f172a; color: #f8fafc; padding: 22px; max-width: 1180px; margin: 0 auto; }}
  h1 {{ font-size: 22px; font-weight: 900; margin-bottom: 6px; }}
  .sub {{ color: #94a3b8; font-size: 13.5px; margin-bottom: 20px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(500px, 1fr)); gap: 16px; }}
  @media (max-width: 600px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  .card {{ background: #1e293b; border: 1.5px solid #334155; border-radius: 14px; padding: 16px; display: flex; flex-direction: column; gap: 10px; }}
  .card.fail {{ border-left: 5px solid #ef4444; }}
  .card.warn {{ border-left: 5px solid #f59e0b; }}
  .card.pass {{ border-left: 5px solid #22c55e; }}
  .top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }}
  .slug {{ font-size: 16px; font-weight: 800; color: #f8fafc; }}
  .title {{ font-size: 12.5px; color: #94a3b8; margin-top: 2px; }}
  .right {{ text-align: right; flex-shrink: 0; }}
  .score {{ font-size: 26px; font-weight: 900; line-height: 1; }}
  .score.fail {{ color: #f87171; }} .score.warn {{ color: #fbbf24; }} .score.pass {{ color: #4ade80; }}
  .badge {{ display: inline-block; margin-top: 5px; font-size: 11px; font-weight: 800; padding: 3px 8px; border-radius: 999px; }}
  .badge.fail {{ background: rgba(239,68,68,0.2); color: #fca5a5; }}
  .badge.warn {{ background: rgba(245,158,11,0.2); color: #fde68a; }}
  .badge.pass {{ background: rgba(34,197,94,0.2); color: #86efac; }}
  .chips {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .chip {{ font-size: 11.5px; background: #0f172a; border: 1px solid #334155; padding: 3px 8px; border-radius: 7px; color: #cbd5e1; }}
  .issues {{ padding-left: 18px; font-size: 12.5px; color: #cbd5e1; display: flex; flex-direction: column; gap: 4px; }}
  .foot {{ margin-top: auto; padding-top: 6px; }}
  .open-btn {{ display: inline-block; text-decoration: none; background: #0284c7; color: #fff; font-weight: 800; font-size: 13px; padding: 8px 14px; border-radius: 9px; }}
  .open-btn:hover {{ background: #0369a1; }}
</style>
</head>
<body>
  <h1>REVA Anti-Slop Review Hub</h1>
  <div class="sub">Click any project below to watch its rendered MP4, inspect exact LLM script flags, 360px phone clutter, and YouTube Feed thumbnail simulation.</div>
  <div class="grid">{''.join(cards_html)}</div>
</body>
</html>
"""
    hub_path = projects_dir / "review_hub.html"
    hub_path.write_text(hub_html, encoding="utf-8")
    return hub_path


class RangeHTTPRequestHandler(SimpleHTTPRequestHandler):
    """SimpleHTTPRequestHandler with HTTP 206 Partial Content support for smooth MP4 seeking."""

    def log_message(self, format, *args):
        pass

    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            return super().send_head()
        if not os.path.isfile(path):
            self.send_error(404, "File not found")
            return None

        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        fsize = os.path.getsize(path)
        rng = self.headers.get("Range")
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m:
                start = int(m.group(1)) if m.group(1) else 0
                end = int(m.group(2)) if m.group(2) else fsize - 1
                end = min(end, fsize - 1)
                if start <= end < fsize:
                    length = end - start + 1
                    f = open(path, "rb")
                    f.seek(start)
                    self.send_response(206)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Range", f"bytes {start}-{end}/{fsize}")
                    self.send_header("Content-Length", str(length))
                    self.end_headers()
                    self._range_remaining = length
                    return f

        self._range_remaining = None
        f = open(path, "rb")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fsize))
        if path.lower().endswith((".html", ".htm", ".js", ".css", ".svg", ".json")):
            self.send_header("Cache-Control", "no-store, must-revalidate")
        self.end_headers()
        return f

    def copyfile(self, source, outputfile):
        rem = getattr(self, "_range_remaining", None)
        if rem is None:
            return super().copyfile(source, outputfile)
        bufsize = 64 * 1024
        while rem > 0:
            chunk = source.read(min(bufsize, rem))
            if not chunk:
                break
            outputfile.write(chunk)
            rem -= len(chunk)


def main():
    ap = argparse.ArgumentParser(description="Serve REVA projects/ with HTTP 206 MP4 seeking + Review Hub")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--dir", default=str(PROJECTS_DIR))
    ap.add_argument("--build-hub-only", action="store_true")
    args = ap.parse_args()

    pdir = Path(args.dir).resolve()
    hub = build_hub(pdir)
    print(f"REVIEW_HUB_READY -> {hub}")
    if args.build_hub_only:
        return

    os.chdir(pdir)
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), RangeHTTPRequestHandler)
    print(f"REVA_REVIEW_SERVER_LISTENING -> http://127.0.0.1:{args.port}/review_hub.html", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
