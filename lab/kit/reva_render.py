#!/usr/bin/env python3
"""reva_render.py - Zero-Dependency Persistent Edge/Chrome CDP Renderer & QA Engine.

Uses one persistent headless browser per worker over DevTools WebSocket (no npm/Playwright)
to render deterministic HTML/Three.js scenes cleanly with:
  - WATCH_GL_LOST guard (aborts immediately on silent blank WebGL contexts)
  - Forced sRGB color profile + double-rAF flush before capture
  - Automatic GPU -> SwiftShader WebGL fallback when `--gl auto`
  - Parallel MJPEG piped FFmpeg rendering (`video`), `still`, `sheet`, `events`, `readcheck`, `qa-video`

Page contract (compatible with both studio `window.render` and REVA `window.renderAt`):
  window.DUR                 -> duration in seconds
  window.render(t)           -> pure deterministic frame draw (or window.renderAt(t))
  window.READY = true        -> set when scene & assets finish initializing (or body.dataset.ready="1")
  window.EV = [{t,type,...}] -> optional cue events for lab/kit/reva_sfx.py
  window.TEXTS(t)            -> optional text boxes [{id,text,x0,y0,x1,y1,pass?}] for readcheck
"""
import argparse
import asyncio
import base64
from concurrent.futures import ThreadPoolExecutor
import functools
import glob
import http.server
import json
import math
import os
import queue
import re
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request

try:
    import websockets
except ImportError:  # pragma: no cover - surfaced clearly at runtime
    websockets = None

_MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".cjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".hdr": "application/octet-stream",
    ".exr": "application/octet-stream",
    ".bin": "application/octet-stream",
    ".gltf": "model/gltf+json",
    ".glb": "model/gltf-binary",
    ".wasm": "application/wasm",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".mp4": "video/mp4",
    ".txt": "text/plain; charset=utf-8",
    ".map": "application/json",
}

WATCH_GL_LOST = r"""(() => {
  const own = new WeakSet(), wrapped = new WeakSet(), lost = new Set();
  const name = (c) => (c && c.id ? "canvas#" + c.id : "canvas");
  for (const C of [self.WebGLRenderingContext, self.WebGL2RenderingContext]) {
    if (!C) continue;
    const origGet = C.prototype.getExtension;
    C.prototype.getExtension = function (n) {
      const ext = origGet.apply(this, arguments);
      const cv = this.canvas;
      if (ext && /^webgl_lose_context$/i.test(n) && !wrapped.has(ext)) {
        wrapped.add(ext);
        const origLose = ext.loseContext;
        ext.loseContext = function () {
          own.add(cv);
          return origLose.apply(this, arguments);
        };
      }
      return ext;
    };
  }
  addEventListener("webglcontextlost", (e) => {
    if (own.has(e.target)) return;
    lost.add(e.target);
    window.__glLost = name(e.target);
  }, true);
  addEventListener("webglcontextrestored", (e) => {
    own.delete(e.target);
    lost.delete(e.target);
    window.__glLost = lost.size ? name([...lost][0]) : null;
  }, true);
})();"""


class GlLostError(RuntimeError):
    """Raised when the browser WebGL context drops during initialization or capture."""


def find_browser():
    """Locate Edge or Chrome binary on this machine (honors REVA_BROWSER override)."""
    # Prefer a local headless binary on Windows, where Edge may not expose CDP.
    headless = sorted(glob.glob(os.path.expandvars(
        r"%LOCALAPPDATA%\ms-playwright\chromium_headless_shell-*\chrome-headless-shell-win*\chrome-headless-shell.exe"
    )), reverse=True) if os.name == "nt" else []
    cands = [
        os.environ.get("REVA_BROWSER"),
        *headless,
        shutil.which("msedge"),
        shutil.which("msedge.exe"),
        shutil.which("chrome"),
        shutil.which("chrome.exe"),
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]
    for cand in cands:
        if cand and os.path.exists(cand):
            return os.path.abspath(cand)
    raise SystemExit("no Edge/Chrome executable found (set REVA_BROWSER to msedge/chrome path)")


def find_ffmpeg():
    """Locate ffmpeg executable on PATH or standard Windows locations."""
    hit = os.environ.get("REVA_FFMPEG") or shutil.which("ffmpeg")
    if hit and os.path.exists(hit):
        return hit
    for cand in (r"C:\ffmpeg\bin\ffmpeg.exe", r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"):
        if os.path.exists(cand):
            return cand
    raise SystemExit("ffmpeg not found on PATH (set REVA_FFMPEG or install ffmpeg)")


_SIZE_PRESETS = {
    "720p": (720, 1280),
    "720p-portrait": (720, 1280),
    "720p-wide": (1280, 720),
    "720p-landscape": (1280, 720),
    "1080p": (1080, 1920),
    "1080p-portrait": (1080, 1920),
    "1080p-wide": (1920, 1080),
    "1080p-landscape": (1920, 1080),
}


def parse_size(raw, default_w=720, default_h=1280):
    """Parse WxH string or preset (720p, 720p-wide, 1080p, 1080p-wide); even ints in [16, 8192]."""
    if not raw:
        return int(default_w), int(default_h)
    key = str(raw).strip().lower()
    if key in _SIZE_PRESETS:
        return _SIZE_PRESETS[key]
    m = re.fullmatch(r"(\d+)x(\d+)", key, re.I)
    if not m:
        raise SystemExit(f"bad --size {raw!r}: expected WxH (e.g. 720x1280) or preset (720p, 720p-wide, 1080p, 1080p-wide)")
    w, h = int(m.group(1)), int(m.group(2))
    if min(w, h) < 16 or max(w, h) > 8192 or (w % 2) or (h % 2):
        raise SystemExit(f"bad --size {raw!r}: width and height must be even integers in [16, 8192]")
    return w, h


_GPU_ENCODER_CACHE = {}


def detect_gpu_encoder(ffmpeg_bin, preference="auto"):
    """Probe and verify a working hardware GPU H.264 encoder (h264_amf, h264_nvenc, h264_qsv) with libx264 fallback."""
    pref = (preference or "auto").strip().lower()
    if pref == "cpu":
        return "libx264"
    cache_key = (ffmpeg_bin, pref)
    if cache_key in _GPU_ENCODER_CACHE:
        return _GPU_ENCODER_CACHE[cache_key]

    order_map = {
        "amf": ("h264_amf",),
        "nvenc": ("h264_nvenc",),
        "qsv": ("h264_qsv",),
        "gpu": ("h264_amf", "h264_nvenc", "h264_qsv"),
        "auto": ("h264_amf", "h264_nvenc", "h264_qsv"),
    }
    candidates = order_map.get(pref, ("h264_amf", "h264_nvenc", "h264_qsv"))
    try:
        enc_txt = subprocess.run(
            [ffmpeg_bin, "-hide_banner", "-encoders"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=8,
        ).stdout
    except Exception:
        enc_txt = ""

    chosen = "libx264"
    for cand in candidates:
        if cand not in enc_txt:
            continue
        # Live 2-frame hardware test to guarantee the GPU driver actually initializes the encoder
        try:
            r = subprocess.run(
                [
                    ffmpeg_bin, "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.1:r=24",
                    "-frames:v", "2", "-c:v", cand, "-pix_fmt", "yuv420p", "-f", "null", "-",
                ],
                capture_output=True, text=True, timeout=10,
            )
            if r.returncode == 0:
                chosen = cand
                break
        except Exception:
            continue

    if pref in ("gpu", "amf", "nvenc", "qsv") and chosen == "libx264":
        print(f"[warn] requested GPU encoder '{pref}' unavailable; falling back to libx264 fast", file=sys.stderr)
    _GPU_ENCODER_CACHE[cache_key] = chosen
    return chosen


def build_video_encode_args(encoder, crf=18):
    """Build tuned FFmpeg H.264 output flags for hardware GPU encoders or fast CPU libx264."""
    q = max(10, min(35, int(crf)))
    if encoder == "h264_amf":
        amf_qp = max(12, q - 2)
        return [
            "-c:v", "h264_amf",
            "-usage", "transcoding",
            "-quality", "quality",
            "-rc", "cqp",
            "-qp_i", str(amf_qp),
            "-qp_p", str(amf_qp),
            "-pix_fmt", "yuv420p",
        ]
    if encoder == "h264_nvenc":
        return [
            "-c:v", "h264_nvenc",
            "-preset", "p4",
            "-rc", "vbr",
            "-cq", str(q),
            "-b:v", "0",
            "-pix_fmt", "yuv420p",
        ]
    if encoder == "h264_qsv":
        return [
            "-c:v", "h264_qsv",
            "-global_quality", str(q),
            "-pix_fmt", "yuv420p",
        ]
    return [
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", str(q),
        "-pix_fmt", "yuv420p",
    ]


def resolve_target(target_path):
    """Resolve an HTML file or directory into (serve_dir, entry_filename)."""
    p = os.path.abspath(target_path)
    if not os.path.exists(p):
        raise SystemExit(f"target does not exist: {target_path!r}")
    if os.path.isfile(p):
        return os.path.dirname(p), os.path.basename(p)
    for cand in ("index.html", "bench_scene.html", "scene.html"):
        if os.path.isfile(os.path.join(p, cand)):
            return p, cand
    raise SystemExit(f"no index.html / bench_scene.html / scene.html found in {target_path!r}")


def _infer_bench_size(serve_dir):
    cfg = os.path.join(serve_dir, "bench.json")
    if os.path.isfile(cfg):
        try:
            with open(cfg, encoding="utf-8-sig") as fp:
                d = json.load(fp)
            w = int(d.get("width") or 0)
            h = int(d.get("height") or 0)
            if w >= 16 and h >= 16 and w % 2 == 0 and h % 2 == 0:
                return w, h
        except Exception:
            pass
    return 720, 1280


class _QuietHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


class _LocalServer:
    """Thread-safe local 127.0.0.1 static file server with /@kit/, /@assets/, and /@reva/ mounts."""

    def __init__(self, serve_dir):
        self.serve_dir = os.path.abspath(serve_dir)
        self.kit_dir = os.path.dirname(os.path.abspath(__file__))
        self.repo_root = os.path.abspath(os.path.join(self.kit_dir, "..", ".."))
        self.assets_dir = os.path.abspath(os.path.join(self.kit_dir, "..", "assets"))
        self._server = None
        self._thread = None
        self.port = 0

    def _make_handler(self):
        srv_obj = self

        class _Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def _send(self, code, data, ctype="text/plain; charset=utf-8"):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                host = self.headers.get("Host") or ""
                if not re.fullmatch(r"(127\.0\.0\.1|localhost)(:\d+)?", host):
                    self._send(403, b"bad host")
                    return
                raw = self.path.split("?", 1)[0].split("#", 1)[0]
                try:
                    rel = urllib.parse.unquote(raw)
                except Exception:
                    self._send(400, b"bad request")
                    return
                if "\x00" in rel:
                    self._send(400, b"bad request")
                    return

                if rel.startswith("/@kit/"):
                    base = srv_obj.kit_dir
                    rest = rel[6:]
                elif rel.startswith("/@assets/"):
                    base = srv_obj.assets_dir
                    rest = rel[9:]
                elif rel.startswith("/@reva/"):
                    base = srv_obj.repo_root
                    rest = rel[7:]
                else:
                    base = srv_obj.serve_dir
                    rest = rel.lstrip("/")

                target = os.path.abspath(os.path.join(base, rest))
                if target != base and not target.startswith(base + os.sep):
                    self._send(403, b"forbidden")
                    return
                if not os.path.isfile(target):
                    if rel == "/favicon.ico":
                        self.send_response(204)
                        self.end_headers()
                        return
                    self._send(404, b"not found")
                    return
                ext = os.path.splitext(target)[1].lower()
                ctype = _MIME_TYPES.get(ext, "application/octet-stream")
                with open(target, "rb") as fp:
                    self._send(200, fp.read(), ctype=ctype)

        return _Handler

    def __enter__(self):
        self._server = _QuietHTTPServer(("127.0.0.1", 0), self._make_handler())
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        if self._server:
            self._server.shutdown()
            self._server.server_close()
        if self._thread:
            self._thread.join(timeout=2)


def _merge_query(base_query, width, height):
    pairs = []
    seen = set()
    if base_query:
        for chunk in str(base_query).lstrip("?").split("&"):
            if not chunk:
                continue
            k = chunk.split("=", 1)[0].lower()
            seen.add(k)
            pairs.append(chunk)
    if "w" not in seen:
        pairs.append(f"w={int(width)}")
    if "h" not in seen:
        pairs.append(f"h={int(height)}")
    return "&".join(pairs)


def _format_js_exception(details):
    exc = (details or {}).get("exception") or {}
    txt = (details or {}).get("text") or "Uncaught JS exception"
    desc = exc.get("description") or exc.get("value") or ""
    line = details.get("lineNumber")
    loc = f" (line {line + 1})" if isinstance(line, int) else ""
    return f"{txt}{loc}: {desc}" if desc else f"{txt}{loc}"


class BrowserSession:
    """Single persistent headless Edge/Chrome CDP session for deterministic rendering & checks."""

    def __init__(self, url, width=1080, height=1920, gl="auto", timeout=60.0):
        if websockets is None:
            raise SystemExit("python 'websockets' package is required (pip install websockets)")
        self.url = url
        self.width = int(width)
        self.height = int(height)
        self.gl = (gl or "auto").lower()
        self.timeout = float(timeout)
        self.browser_exe = find_browser()
        self.gl_backend = self.gl
        self.renderer_name = ""
        self.has_canvas = None

        self._loop = None
        self._proc = None
        self._profile_dir = None
        self._ws = None
        self._next_id = 0
        self._page_errors = []
        self._network_errors = []
        self._req_meta = {}

    def _stderr_reader(self, pipe, q):
        try:
            for line in iter(pipe.readline, ""):
                if "DevTools listening on " in line:
                    m = re.search(r"(ws://\S+)", line)
                    if m:
                        q.put(m.group(1))
        except Exception:
            pass

    def _build_flags(self, backend):
        flags = [
            self.browser_exe,
            "--headless=new",
            "--remote-debugging-port=0",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
            "--disable-background-networking",
            "--disable-background-timer-throttling",
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
            "--disable-ipc-flooding-protection",
            "--hide-scrollbars",
            "--font-render-hinting=none",
            "--force-color-profile=srgb",
            f"--user-data-dir={self._profile_dir}",
        ]
        if backend == "none":
            flags += [
                "--disable-gpu",
                "--disable-dev-shm-usage",
            ]
        elif backend == "swiftshader":
            flags += [
                "--enable-webgl",
                "--ignore-gpu-blocklist",
                "--use-gl=angle",
                "--use-angle=swiftshader",
                "--enable-unsafe-swiftshader",
            ]
        elif backend in ("gpu", "auto"):
            flags += [
                "--enable-gpu",
                "--enable-webgl",
                "--ignore-gpu-blocklist",
                "--disable-gpu-vsync",
                "--disable-frame-rate-limit",
            ]
            if os.name == "nt":
                flags += ["--use-gl=angle", "--use-angle=d3d11"]
        flags.append("about:blank")
        return flags

    async def _cdp(self, method, params=None):
        self._next_id += 1
        req_id = self._next_id
        payload = {"id": req_id, "method": method}
        if params:
            payload["params"] = params
        await self._ws.send(json.dumps(payload))
        while True:
            raw = await self._ws.recv()
            msg = json.loads(raw)
            if "method" in msg:
                mname = msg["method"]
                p = msg.get("params") or {}
                if mname == "Runtime.exceptionThrown":
                    self._page_errors.append(_format_js_exception(p.get("exceptionDetails")))
                elif mname == "Runtime.consoleAPICalled" and p.get("type") == "error":
                    args = [a.get("value") or a.get("description") or "" for a in (p.get("args") or [])]
                    txt = " ".join(str(x) for x in args if x)
                    if txt:
                        self._page_errors.append(f"[console.error] {txt[:240]}")
                elif mname == "Network.requestWillBeSent":
                    rid = p.get("requestId")
                    if rid:
                        self._req_meta[rid] = {
                            "url": (p.get("request") or {}).get("url") or "",
                            "type": p.get("type") or "",
                        }
                elif mname == "Network.responseReceived":
                    resp = p.get("response") or {}
                    status = int(resp.get("status") or 0)
                    if status >= 400:
                        url = resp.get("url") or (self._req_meta.get(p.get("requestId")) or {}).get("url") or ""
                        self._network_errors.append(f"HTTP {status} {url[:180]}")
                elif mname == "Network.loadingFailed":
                    meta = self._req_meta.get(p.get("requestId")) or {}
                    err_txt = p.get("errorText") or "load failed"
                    rtype = p.get("type") or meta.get("type") or ""
                    # Ignore benign Chromium Media range-cancel aborts on audio/video preload
                    if not (err_txt == "net::ERR_ABORTED" and rtype == "Media"):
                        self._network_errors.append(f"{err_txt} ({rtype or 'res'}) {meta.get('url', '')[:180]}")
                continue
            if msg.get("id") == req_id:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} failed: {msg['error']}")
                return msg.get("result") or {}

    async def _eval(self, expr, await_promise=False):
        res = await self._cdp(
            "Runtime.evaluate",
            {
                "expression": expr,
                "returnByValue": True,
                "awaitPromise": bool(await_promise),
            },
        )
        if "exceptionDetails" in res:
            raise RuntimeError(_format_js_exception(res["exceptionDetails"]))
        if self._page_errors:
            err = self._page_errors[0]
            self._page_errors.clear()
            raise RuntimeError(f"Page error: {err}")
        return (res.get("result") or {}).get("value")

    async def _open_with_backend(self, backend):
        self._profile_dir = tempfile.mkdtemp(prefix="reva_cdp_")
        cmd = self._build_flags(backend)
        self._proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        ws_queue = queue.Queue()
        threading.Thread(target=self._stderr_reader, args=(self._proc.stderr, ws_queue), daemon=True).start()

        try:
            browser_ws = ws_queue.get(timeout=15.0)
        except queue.Empty:
            raise RuntimeError("Headless browser failed to start DevTools server within 15s")

        port = int(re.search(r":(\d+)/", browser_ws).group(1))
        page_ws = None
        t0 = time.monotonic()
        while time.monotonic() - t0 < 10.0:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2.0) as resp:
                    targets = json.loads(resp.read().decode("utf-8"))
                for tgt in targets:
                    if tgt.get("type") == "page" and tgt.get("webSocketDebuggerUrl"):
                        page_ws = tgt["webSocketDebuggerUrl"]
                        break
                if page_ws:
                    break
            except Exception:
                pass
            time.sleep(0.08)
        if not page_ws:
            raise RuntimeError("No DevTools page target found")

        self._ws = await websockets.connect(page_ws, max_size=64 * 1024 * 1024)
        await self._cdp("Page.enable")
        await self._cdp("Runtime.enable")
        await self._cdp("Network.enable")
        await self._cdp(
            "Emulation.setDeviceMetricsOverride",
            {"width": self.width, "height": self.height, "deviceScaleFactor": 1, "mobile": False},
        )
        await self._cdp("Page.addScriptToEvaluateOnNewDocument", {"source": WATCH_GL_LOST})
        await self._cdp("Page.navigate", {"url": self.url})

        deadline = time.monotonic() + self.timeout
        ready = False
        while time.monotonic() < deadline:
            if self._page_errors:
                raise RuntimeError(self._page_errors[0])
            if backend != "none":
                lost = await self._eval("window.__glLost || null")
                if lost:
                    raise GlLostError(f"WebGL context lost during initialization ({lost})")
            ready = bool(
                await self._eval(
                    "Boolean(window.READY === true || (document.body && document.body.dataset && document.body.dataset.ready === '1'))"
                )
            )
            if ready:
                break
            await asyncio.sleep(0.05)

        if not ready:
            raise RuntimeError(f"Timed out after {self.timeout:.0f}s waiting for window.READY / dataset.ready='1'")

        if backend != "none":
            lost = await self._eval("window.__glLost || null")
            if lost:
                raise GlLostError(f"WebGL context lost after boot ({lost})")
            info = await self._eval(
                """(() => {
                  const hasCv = Boolean(document.querySelector('canvas'));
                  if (!hasCv) return { hasCanvas: false, renderer: '' };
                  try {
                    const c = document.createElement('canvas');
                    const g = c.getContext('webgl2') || c.getContext('webgl');
                    if (!g) return { hasCanvas: true, noGl: true, renderer: '' };
                    const ext = g.getExtension('WEBGL_debug_renderer_info');
                    const r = ext ? String(g.getParameter(ext.UNMASKED_RENDERER_WEBGL) || '') : '';
                    g.getExtension('WEBGL_lose_context')?.loseContext();
                    return { hasCanvas: true, noGl: false, renderer: r };
                  } catch (e) { return { hasCanvas: true, noGl: true, renderer: String(e) }; }
                })()"""
            )
            if info and info.get("noGl"):
                raise GlLostError("WebGL context unavailable in browser")
            self.has_canvas = bool((info or {}).get("hasCanvas"))
            self.renderer_name = (info or {}).get("renderer") or ""
        else:
            self.has_canvas = bool(await self._eval("Boolean(document.querySelector('canvas'))"))
        self.gl_backend = backend

    async def _close_async(self):
        if self._ws is not None:
            try:
                await self._ws.close()
            except Exception:
                pass
            self._ws = None
        if self._proc is not None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=4.0)
            except Exception:
                try:
                    self._proc.kill()
                    self._proc.wait(timeout=2.0)
                except Exception:
                    pass
            self._proc = None
        if self._profile_dir and os.path.exists(self._profile_dir):
            for _ in range(12):
                try:
                    shutil.rmtree(self._profile_dir)
                    break
                except OSError:
                    time.sleep(0.1)
            self._profile_dir = None

    def open(self):
        self._loop = asyncio.new_event_loop()
        if self.gl == "auto":
            try:
                self._loop.run_until_complete(self._open_with_backend("gpu"))
                return self
            except GlLostError as exc:
                print(f"[note] GPU WebGL unavailable ({exc}); switching to SwiftShader", file=sys.stderr)
                self._loop.run_until_complete(self._close_async())
                self._page_errors.clear()
                self._loop.run_until_complete(self._open_with_backend("swiftshader"))
                return self
        try:
            self._loop.run_until_complete(self._open_with_backend(self.gl))
        except Exception:
            self.close()
            raise
        return self

    def close(self):
        if self._loop is not None:
            try:
                self._loop.run_until_complete(self._close_async())
            finally:
                self._loop.close()
                self._loop = None

    def __enter__(self):
        return self.open()

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def eval_js(self, expr, await_promise=False):
        return self._loop.run_until_complete(self._eval(expr, await_promise=await_promise))

    def render_at(self, t_sec, double_raf=True):
        self._loop.run_until_complete(self._render_at_async(t_sec, double_raf=double_raf))

    async def _render_at_async(self, t_sec, double_raf=True):
        raf_wait = (
            "await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));"
            if double_raf
            else "await new Promise((r) => requestAnimationFrame(r));"
        )
        lost = await self._eval(
            f"""(async () => {{
              const fn = typeof window.render === 'function' ? window.render : window.renderAt;
              if (typeof fn === 'function') await fn({float(t_sec)});
              {raf_wait}
              return window.__glLost || null;
            }})()""",
            await_promise=True,
        )
        if lost:
            raise GlLostError(f"WebGL context lost at t={t_sec}s ({lost})")

    async def _screenshot_async(self, fmt="jpeg", quality=92, optimize_for_speed=True):
        params = {"format": fmt}
        if fmt == "jpeg":
            params["quality"] = int(quality)
        if optimize_for_speed:
            params["optimizeForSpeed"] = True
        res = await self._cdp("Page.captureScreenshot", params)
        return base64.b64decode(res["data"])

    def screenshot(self, fmt="jpeg", quality=92, optimize_for_speed=True):
        return self._loop.run_until_complete(
            self._screenshot_async(fmt=fmt, quality=quality, optimize_for_speed=optimize_for_speed)
        )

    def capture_range(
        self,
        frame_indices,
        fps,
        *,
        fmt="jpeg",
        quality=92,
        double_raf=False,
        optimize_for_speed=True,
        on_frame=None,
    ):
        """Capture a sequence of frames in one persistent async event loop with pipelined output callback."""
        check_gl = self.gl_backend != "none"

        async def _run():
            for idx, f_idx in enumerate(frame_indices):
                await self._render_at_async(f_idx / fps, double_raf=double_raf)
                raw = await self._screenshot_async(
                    fmt=fmt, quality=quality, optimize_for_speed=optimize_for_speed
                )
                if on_frame is not None:
                    on_frame(raw)
                if check_gl and (idx % 30 == 29 or idx == len(frame_indices) - 1):
                    lost = await self._eval("window.__glLost || null")
                    if lost:
                        raise GlLostError(f"WebGL context lost at frame {f_idx} ({lost})")

        self._loop.run_until_complete(_run())

    def check_gl_lost(self):
        lost = self.eval_js("window.__glLost || null")
        if lost:
            raise GlLostError(f"WebGL context lost ({lost})")


def _parse_times(at_str, range_str):
    times = []
    if range_str:
        parts = [float(x) for x in str(range_str).split(":")]
        if len(parts) != 3 or parts[2] <= 0 or parts[1] < parts[0]:
            raise SystemExit(f"bad --range {range_str!r}: expected a:b:step with step > 0")
        cur, end, step = parts
        while cur <= end + 1e-9:
            times.append(round(cur, 4))
            cur += step
    if at_str:
        for tok in str(at_str).split(","):
            tok = tok.strip()
            if tok:
                times.append(float(tok))
    if not times:
        raise SystemExit("pass --at t1,t2,... or --range a:b:step")
    return times


def _tok(val):
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.3f}".rstrip("0").rstrip(".")


def cmd_still(args):
    serve_dir, entry = resolve_target(args.target)
    dw, dh = _infer_bench_size(serve_dir)
    w, h = parse_size(args.size, default_w=dw, default_h=dh)
    times = _parse_times(args.at, args.range)
    fmt = "png" if (args.fmt or "").lower() == "png" else "jpeg"
    ext = "png" if fmt == "png" else "jpg"
    out_dir = os.path.abspath(args.out or os.path.join(serve_dir, "stills"))
    os.makedirs(out_dir, exist_ok=True)
    q = _merge_query(args.q, w, h)

    written = []
    with _LocalServer(serve_dir) as srv:
        url = f"http://127.0.0.1:{srv.port}/{entry}?{q}"
        with BrowserSession(url, width=w, height=h, gl=args.gl, timeout=args.timeout) as sess:
            for ts in times:
                t0 = time.monotonic()
                sess.render_at(ts)
                raw = sess.screenshot(fmt=fmt, quality=args.quality)
                sess.check_gl_lost()
                if len(raw) < 512:
                    raise SystemExit(f"captured blank/tiny frame at t={ts}s ({len(raw)} bytes)")
                fname = f"{args.prefix}{_tok(ts)}.{ext}"
                fpath = os.path.join(out_dir, fname)
                with open(fpath, "wb") as fp:
                    fp.write(raw)
                ms = int((time.monotonic() - t0) * 1000)
                print(f"{fpath} ({w}x{h}, {ms}ms)")
                written.append(fpath)
    return written


def cmd_events(args):
    serve_dir, entry = resolve_target(args.target)
    dw, dh = _infer_bench_size(serve_dir)
    w, h = parse_size(args.size, default_w=dw, default_h=dh)
    q = _merge_query(args.q, w, h)
    out_path = os.path.abspath(args.out or os.path.join(serve_dir, "events.json"))

    with _LocalServer(serve_dir) as srv:
        url = f"http://127.0.0.1:{srv.port}/{entry}?{q}"
        with BrowserSession(url, width=w, height=h, gl=args.gl, timeout=args.timeout) as sess:
            data = sess.eval_js("({ dur: window.DUR || 0, ev: window.EV || [] })")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fp:
        json.dump(data, fp, ensure_ascii=False)
    print(f"events {len(data.get('ev') or [])} dur {data.get('dur')} -> {out_path}")
    return data


def _is_cjk(ch):
    cp = ord(ch)
    return (
        0x4E00 <= cp <= 0x9FFF
        or 0x3400 <= cp <= 0x4DBF
        or 0x3040 <= cp <= 0x30FF
        or 0xAC00 <= cp <= 0xD7AF
    )


def cmd_readcheck(args):
    serve_dir, entry = resolve_target(args.target)
    dw, dh = _infer_bench_size(serve_dir)
    w, h = parse_size(args.size, default_w=dw, default_h=dh)
    q = _merge_query(args.q, w, h)
    step = float(args.step)
    dur_override = float(args.dur) if args.dur is not None else None

    script = f"""(() => {{
      if (typeof window.TEXTS !== 'function') return {{ noTexts: true }};
      const DUR = {dur_override if dur_override is not None else 'window.DUR'};
      if (!(DUR > 0)) return {{ noDur: true }};
      const fn = typeof window.render === 'function' ? window.render : window.renderAt;
      const W = window.innerWidth, H = window.innerHeight;
      const STEP = {step};
      const seen = {{}}, partial = {{}}, passing = {{}};
      for (let t = 0; t <= DUR + 1e-9; t += STEP) {{
        const tc = Math.min(t, DUR);
        if (typeof fn === 'function') fn(tc);
        const list = window.TEXTS(tc) || [];
        const vis = new Set();
        for (const b of list) {{
          const id = String(b.id);
          const text = String(b.text || '');
          const key = id + '\\u0000' + text;
          if (b.pass) {{
            passing[key] = passing[key] || {{ id, text, t0: tc }};
            continue;
          }}
          if (!(b.x0 >= 0 && b.y0 >= 0 && b.x1 <= W && b.y1 <= H)) {{
            partial[key] = partial[key] || {{ id, text, t0: tc, box: [b.x0, b.y0, b.x1, b.y1] }};
            continue;
          }}
          vis.add(key);
          if (!seen[key]) seen[key] = {{ id, text, t0: tc, run: 0, done: false }};
          if (!seen[key].done) seen[key].run = Math.min(tc + STEP, DUR) - seen[key].t0;
        }}
        for (const k in seen) {{
          if (!vis.has(k)) seen[k].done = true;
        }}
      }}
      for (const k in partial) {{
        if (seen[k]) delete partial[k];
      }}
      return {{
        dur: DUR,
        seen: Object.values(seen),
        partial: Object.values(partial),
        passing: Object.values(passing),
      }};
    }})()"""

    with _LocalServer(serve_dir) as srv:
        url = f"http://127.0.0.1:{srv.port}/{entry}?{q}"
        with BrowserSession(url, width=w, height=h, gl=args.gl, timeout=args.timeout) as sess:
            res = sess.eval_js(script)

    if res.get("noTexts"):
        print("readcheck: NOT CHECKED — page has no window.TEXTS(t)", file=sys.stderr)
        sys.exit(2)
    if res.get("noDur"):
        print("readcheck: NOT CHECKED — window.DUR must be > 0 (or pass --dur)", file=sys.stderr)
        sys.exit(2)
    seen = res.get("seen") or []
    partial = res.get("partial") or []
    passing = res.get("passing") or []
    if not seen and not partial and not passing:
        print("readcheck: NOT CHECKED — window.TEXTS(t) returned no text items", file=sys.stderr)
        sys.exit(2)

    def need_sec(txt):
        cjk = sum(1 for ch in txt if not ch.isspace() and _is_cjk(ch))
        lat = sum(1 for ch in txt if not ch.isspace() and not _is_cjk(ch))
        return max(float(args.min), cjk / float(args.cjk_cps) + lat / float(args.latin_cps) + float(args.pad))

    bad = 0
    for s in seen:
        n = need_sec(s["text"])
        ok = s["run"] >= n - 1e-6
        if not ok:
            bad += 1
        chars = sum(1 for ch in s["text"] if not ch.isspace())
        print(
            f"{'OK ' if ok else 'BAD'} {s['id'][:18]:18} at {s['t0']:.2f}s  "
            f"{chars:3d} chars  need {n:.2f}s  got {s['run']:.2f}s  {json.dumps(s['text'][:28])}"
        )
    for s in partial:
        bad += 1
        print(f"BAD {s['id'][:18]:18} at {s['t0']:.2f}s  never fully visible  {json.dumps(s['text'][:28])}")
    for s in passing:
        print(f"--  {s['id'][:18]:18} at {s['t0']:.2f}s  passing (pass:true)  {json.dumps(s['text'][:28])}")

    if bad:
        sys.exit(1)
    return 0


def cmd_sheet(args):
    from PIL import Image, ImageDraw

    files = list(args.images)
    if not files:
        raise SystemExit("pass at least one image to tile")
    cols = max(1, int(args.cols))
    tile_w = max(64, int(args.w))
    labels = [x.strip() for x in (args.labels or "").split(",")] if args.labels else []

    with Image.open(files[0]) as im0:
        tile_h = max(64, round(tile_w * im0.height / max(1, im0.width)))
    rows = math.ceil(len(files) / cols)
    hdr_h = 26
    sheet = Image.new("RGB", (cols * tile_w, rows * (tile_h + hdr_h)), (20, 22, 26))
    draw = ImageDraw.Draw(sheet)

    for idx, fpath in enumerate(files):
        with Image.open(fpath) as im:
            tile = im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        x = (idx % cols) * tile_w
        y = (idx // cols) * (tile_h + hdr_h)
        sheet.paste(tile, (x, y + hdr_h))
        lbl = labels[idx] if idx < len(labels) and labels[idx] else os.path.basename(fpath)
        draw.text((x + 8, y + 6), lbl, fill=(235, 238, 242))

    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sheet.save(out_path, quality=90)
    print(f"{out_path} {sheet.size}")
    return out_path


def cmd_video(args):
    serve_dir, entry = resolve_target(args.target)
    dw, dh = _infer_bench_size(serve_dir)
    w, h = parse_size(args.size, default_w=dw, default_h=dh)
    fps = float(args.fps)
    if fps <= 0:
        raise SystemExit("--fps must be > 0")
    ffmpeg = find_ffmpeg()
    out_path = os.path.abspath(args.out or os.path.join(serve_dir, "out", "video.mp4"))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    audio_path = os.path.abspath(args.audio) if getattr(args, "audio", None) else None
    if audio_path and not os.path.isfile(audio_path):
        raise SystemExit(f"--audio file does not exist: {args.audio!r}")
    q = _merge_query(args.q, w, h)

    t0 = time.monotonic()
    with _LocalServer(serve_dir) as srv:
        url = f"http://127.0.0.1:{srv.port}/{entry}?{q}"
        effective_gl = (args.gl or "auto").lower()
        need_probe = (args.dur is None) or (effective_gl == "auto")
        probed_has_canvas = None
        if need_probe:
            # Fast heuristic: if --gl auto and target HTML has no <canvas>/WebGL/Three refs, probe directly with --gl none
            probe_gl = effective_gl
            if effective_gl == "auto":
                try:
                    with open(os.path.join(serve_dir, entry), encoding="utf-8", errors="ignore") as fp:
                        src_txt = fp.read()
                    if not re.search(r"<canvas\b|webgl|webgpu|THREE\.|RevaCanvas", src_txt, re.I):
                        probe_gl = "none"
                except Exception:
                    pass
            with BrowserSession(url, width=w, height=h, gl=probe_gl, timeout=args.timeout) as probe:
                dur = float(args.dur) if args.dur is not None else float(probe.eval_js("window.DUR || 0"))
                probed_has_canvas = probe.has_canvas
            if effective_gl == "auto":
                effective_gl = "gpu" if probed_has_canvas else "none"
        else:
            dur = float(args.dur)
        if dur <= 0:
            raise SystemExit(f"window.DUR must be positive (got {dur}; pass --dur to override)")

        raw_wk = str(getattr(args, "workers", "auto")).strip().lower()
        if raw_wk == "auto":
            cpus = os.cpu_count() or 8
            # 2D HTML/SVG + 2D B-roll canvas scales cleanly to 8 workers on 16-thread CPUs with GPU h264_amf/nvenc!
            wk = min(10, max(4, cpus // 2))
        else:
            wk = max(1, int(raw_wk))

        img_fmt_opt = str(getattr(args, "img_fmt", "auto")).strip().lower()
        if img_fmt_opt == "auto":
            # JPEG q94-95 is 3-4x faster in Chromium than PNG and visually identical after H.264 YUV420p encoding
            capture_fmt = "jpeg"
        elif img_fmt_opt in ("jpg", "jpeg"):
            capture_fmt = "jpeg"
        else:
            capture_fmt = "png"
        pipe_codec = "png" if capture_fmt == "png" else "mjpeg"

        total_frames = max(1, round(dur * fps))
        per = math.ceil(total_frames / wk)
        encoder = detect_gpu_encoder(ffmpeg, preference=getattr(args, "encoder", "auto"))
        enc_args = build_video_encode_args(encoder, crf=int(args.crf))
        double_raf = bool(getattr(args, "double_raf", False))
        seg_dir = tempfile.mkdtemp(prefix=".reva_segs_", dir=os.path.dirname(out_path))
        print(
            f"[reva_render] {w}x{h} @ {fps:g}fps ({total_frames} frames) | gl={effective_gl} | capture={capture_fmt} | encoder={encoder} | workers={wk}",
            file=sys.stderr,
        )

        def _worker(worker_idx):
            a = worker_idx * per
            b = min(total_frames, a + per)
            if a >= b:
                return None
            seg_name = f"seg_{worker_idx}.mp4"
            cmd = [
                ffmpeg, "-y", "-loglevel", "error",
                "-f", "image2pipe", "-framerate", str(fps), "-c:v", pipe_codec, "-i", "-",
            ]
            if float(args.grain) > 0:
                cmd += ["-vf", f"noise=alls={float(args.grain):.1f}:allf=t+u"]
            cmd += enc_args + [seg_name]
            ff = subprocess.Popen(cmd, cwd=seg_dir, stdin=subprocess.PIPE)
            write_q = queue.Queue(maxsize=16)
            writer_err = []

            def _pipe_writer():
                try:
                    while True:
                        chunk = write_q.get()
                        if chunk is None:
                            break
                        ff.stdin.write(chunk)
                except Exception as exc:
                    writer_err.append(exc)

            wt = threading.Thread(target=_pipe_writer, daemon=True)
            wt.start()
            try:
                with BrowserSession(url, width=w, height=h, gl=effective_gl, timeout=args.timeout) as sess:
                    sess.capture_range(
                        range(a, b),
                        fps,
                        fmt=capture_fmt,
                        quality=int(args.quality),
                        double_raf=double_raf,
                        optimize_for_speed=True,
                        on_frame=write_q.put,
                    )
                write_q.put(None)
                wt.join(timeout=30)
                if writer_err:
                    raise writer_err[0]
                ff.stdin.close()
                rc = ff.wait()
                if rc != 0:
                    raise RuntimeError(f"ffmpeg worker {worker_idx} ({encoder}) exited {rc}")
                return seg_name
            except Exception:
                try:
                    write_q.put(None)
                except Exception:
                    pass
                try:
                    if ff.stdin:
                        ff.stdin.close()
                except Exception:
                    pass
                ff.kill()
                ff.wait(timeout=3)
                raise

        try:
            with ThreadPoolExecutor(max_workers=wk) as pool:
                segs = list(pool.map(_worker, range(wk)))
            segs = [s for s in segs if s]
            list_path = os.path.join(seg_dir, "segs.txt")
            with open(list_path, "w", encoding="utf-8") as fp:
                fp.write("\n".join(f"file '{s}'" for s in segs))
            merged = os.path.join(seg_dir, "merged.mp4")
            concat_cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "segs.txt"]
            if audio_path:
                concat_cmd += ["-i", audio_path, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "merged.mp4"]
            else:
                concat_cmd += ["-c", "copy", "-movflags", "+faststart", "merged.mp4"]
            r = subprocess.run(
                concat_cmd,
                cwd=seg_dir,
                capture_output=True,
                text=True,
            )
            if r.returncode != 0:
                raise SystemExit(f"ffmpeg concat failed:\n{r.stderr}")
            shutil.move(merged, out_path)
        finally:
            for _ in range(12):
                try:
                    shutil.rmtree(seg_dir)
                    break
                except OSError:
                    time.sleep(0.1)

    elapsed = time.monotonic() - t0
    print(f"done {out_path} {total_frames} frames ({elapsed:.1f}s)")
    return out_path


def cmd_qa_video(args):
    ffmpeg = find_ffmpeg()
    vpath = os.path.abspath(args.video)
    if not os.path.isfile(vpath):
        raise SystemExit(f"video file not found: {args.video!r}")

    r_black = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", vpath, "-vf", "blackdetect=d=0.15:pix_th=0.05", "-an", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    blacks = re.findall(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)\s+black_duration:([0-9.]+)", r_black.stderr)

    r_eb = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", vpath, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    lufs_m = re.search(r"Integrated loudness:\s*\n\s*I:\s*([-0-9.]+)\s+LUFS", r_eb.stderr)
    tp_m = re.search(r"True peak:\s*\n\s*Peak:\s*([-0-9.]+)\s+dBFS", r_eb.stderr)
    if lufs_m is None:
        lufs_m = re.search(r"\bI:\s*([-0-9.]+)\s+LUFS", r_eb.stderr)
    if tp_m is None:
        tp_m = re.search(r"Peak:\s*([-0-9.]+)\s+dBFS", r_eb.stderr)

    lufs = float(lufs_m.group(1)) if lufs_m else None
    tp = float(tp_m.group(1)) if tp_m else None

    print("=== REVA VIDEO QA ===")
    print(f"  file        {vpath}")
    print(f"  black_spans {len(blacks)}" + (f" -> {blacks}" if blacks else " (none)"))
    if lufs is not None:
        print(f"  loudness    {lufs:.2f} LUFS (target {float(args.target_lufs):.1f} +/- 2.0)")
    else:
        print("  loudness    (no audio track)")
    if tp is not None:
        print(f"  true_peak   {tp:.2f} dBTP (limit <= {float(args.max_tp):.2f})")

    ok = not blacks
    if lufs is not None and abs(lufs - float(args.target_lufs)) > 2.5:
        ok = False
    if tp is not None and tp > float(args.max_tp) + 0.1:
        ok = False
    print(f"  status      {'OK' if ok else 'WARN'}")
    if not ok:
        sys.exit(1)
    return {"black_spans": blacks, "lufs": lufs, "true_peak": tp}


def cmd_qc(args):
    """Run automated pre-handoff QC gate (errors, 60fps perf, blanks, text bounds, contact sheet)."""
    import io
    import numpy as np
    from PIL import Image, ImageDraw

    serve_dir, entry = resolve_target(args.target)
    dw, dh = _infer_bench_size(serve_dir)
    w, h = parse_size(args.size, default_w=dw, default_h=dh)
    q = _merge_query(args.q, w, h)
    out_dir = os.path.abspath(args.out or os.path.join(serve_dir, "qc"))
    os.makedirs(out_dir, exist_ok=True)

    page_errors = []
    network_errors = []
    perf = {}
    text_issues = {"cropped": [], "overlaps": [], "checked": False}
    stills_meta = []
    blank_frames = []
    static_timeline = False
    dur = 0.0
    visual_lint = None
    sheet_path = os.path.join(out_dir, "qc_sheet.jpg")

    with _LocalServer(serve_dir) as srv:
        url = f"http://127.0.0.1:{srv.port}/{entry}?{q}"
        try:
            with BrowserSession(url, width=w, height=h, gl=args.gl, timeout=args.timeout) as sess:
                dur = float(args.dur if args.dur is not None else (sess.eval_js("Number(window.DUR || 0)") or 0.0))
                has_render = bool(sess.eval_js("typeof window.render === 'function' || typeof window.renderAt === 'function'"))
                if not has_render:
                    page_errors.append("Missing window.render(t) / window.renderAt(t) timeline contract")

                # 1. Determine sample timestamps
                if args.at:
                    sample_times = _parse_times(args.at, None)
                else:
                    n_s = max(2, int(args.samples))
                    if dur > 0:
                        sample_times = [round(dur * (i / max(1, n_s - 1)) * 0.96 + min(0.2, dur * 0.02), 2) for i in range(n_s)]
                    else:
                        sample_times = [0.0]

                # 2. Frame-time benchmark across 20 sweeps (measures real render(t) cost)
                if has_render:
                    n_bench = max(6, int(args.bench_frames))
                    bench_ts = [round((dur * i) / max(1, n_bench - 1), 3) for i in range(n_bench)] if dur > 0 else [0.0] * n_bench
                    bench_js = f"""(async () => {{
                      const fn = typeof window.render === 'function' ? window.render : window.renderAt;
                      const ts = {json.dumps(bench_ts)};
                      if (ts.length) await fn(ts[0]); // warm-up decode / texture upload
                      const dts = [];
                      for (const t of ts) {{
                        const t0 = performance.now();
                        await fn(t);
                        dts.push(performance.now() - t0);
                      }}
                      return dts;
                    }})()"""
                    dts = sess.eval_js(bench_js, await_promise=True) or []
                    if dts:
                        arr = sorted(float(x) for x in dts)
                        p95_idx = min(len(arr) - 1, int(math.floor(len(arr) * 0.95)))
                        perf = {
                            "frames": len(arr),
                            "avg_ms": round(sum(arr) / len(arr), 2),
                            "p95_ms": round(arr[p95_idx], 2),
                            "max_ms": round(arr[-1], 2),
                            "budget_ms": float(args.max_ms),
                            "pass": arr[p95_idx] <= float(args.max_ms),
                        }

                # 3. Text bounds & overlap scan across timeline (when window.TEXTS exists)
                has_texts = bool(sess.eval_js("typeof window.TEXTS === 'function'"))
                if has_texts and dur > 0:
                    text_issues["checked"] = True
                    step = max(0.25, dur / 80.0)
                    scan_js = f"""(async () => {{
                      const fn = typeof window.render === 'function' ? window.render : window.renderAt;
                      const W = {w}, H = {h}, D = {dur}, step = {step};
                      const cropped = [], overlaps = [];
                      for (let t = 0; t <= D + 1e-6; t += step) {{
                        if (typeof fn === 'function') await fn(Math.min(t, D));
                        const items = (window.TEXTS(t) || []).filter(it => it && !it.pass);
                        for (const it of items) {{
                          if (it.x0 < -2 || it.y0 < -2 || it.x1 > W + 2 || it.y1 > H + 2) {{
                            cropped.push({{ t: Number(t.toFixed(2)), id: String(it.id || ''), text: String(it.text || '').slice(0, 40) }});
                          }}
                        }}
                        for (let i = 0; i < items.length; i++) {{
                          for (let j = i + 1; j < items.length; j++) {{
                            const a = items[i], b = items[j];
                            if (a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0) {{
                              overlaps.push({{ t: Number(t.toFixed(2)), a: String(a.id || ''), b: String(b.id || '') }});
                            }}
                          }}
                        }}
                      }}
                      return {{ cropped: cropped.slice(0, 12), overlaps: overlaps.slice(0, 12) }};
                    }})()"""
                    tres = sess.eval_js(scan_js, await_promise=True) or {}
                    text_issues["cropped"] = tres.get("cropped") or []
                    text_issues["overlaps"] = tres.get("overlaps") or []

                # 4. Capture sampled key-beat stills + blank/static check + DOM/alive anti-slop metrics + contact sheet
                pil_frames = []
                gray_arrays = []
                dom_stats = []
                alive_deltas = []
                use_visual_lint = not getattr(args, "no_visual_lint", False)
                vl_mod = None
                if use_visual_lint:
                    try:
                        kit_dir = os.path.dirname(os.path.abspath(__file__))
                        if kit_dir not in sys.path:
                            sys.path.insert(0, kit_dir)
                        import reva_visual_lint as vl_mod
                    except Exception as exc:
                        page_errors.append(f"Visual lint unavailable: {exc}")
                        vl_mod = None

                for idx, ts in enumerate(sample_times):
                    if has_render:
                        sess.eval_js(f"window._revaLastT = {float(ts)};")
                        sess.render_at(ts)
                    raw_jpg = sess.screenshot(fmt="jpeg", quality=90)
                    im = Image.open(io.BytesIO(raw_jpg)).convert("RGB")
                    gray = np.asarray(im.convert("L"), dtype=np.float32)
                    luma_std = float(gray.std())
                    luma_mean = float(gray.mean())
                    is_blank = luma_std < 3.0
                    if is_blank:
                        blank_frames.append({"t": ts, "std": round(luma_std, 2), "mean": round(luma_mean, 2)})
                    stills_meta.append({"t": ts, "luma_mean": round(luma_mean, 1), "luma_std": round(luma_std, 1), "blank": is_blank})
                    pil_frames.append((ts, im))
                    gray_arrays.append(gray)

                    if vl_mod is not None:
                        try:
                            d_stat = sess.eval_js(f"({vl_mod.DOM_INSPECT_JS})()") or {}
                        except Exception:
                            d_stat = {}
                        dom_stats.append(d_stat)
                        if has_render and dur > 1.0:
                            t2 = min(dur, ts + 0.45) if ts + 0.45 <= dur else max(0.0, ts - 0.45)
                            sess.render_at(t2)
                            raw_jpg2 = sess.screenshot(fmt="jpeg", quality=90)
                            gray2 = np.asarray(Image.open(io.BytesIO(raw_jpg2)).convert("L"), dtype=np.float32)
                            alive_deltas.append(float(np.abs(gray2 - gray).mean()))

                if len(gray_arrays) >= 2 and dur > 1.0:
                    diffs = [float(np.abs(gray_arrays[i] - gray_arrays[0]).mean()) for i in range(1, len(gray_arrays))]
                    if max(diffs) < 0.5:
                        static_timeline = True

                visual_lint = None
                if vl_mod is not None and pil_frames:
                    try:
                        from pathlib import Path as _Path
                        slug_guess = _Path(serve_dir).name
                        visual_lint = vl_mod.evaluate_frames(
                            pil_frames,
                            dom_stats=dom_stats,
                            alive_deltas=alive_deltas if len(alive_deltas) == len(pil_frames) else None,
                            slug=slug_guess,
                            out_dir=_Path(out_dir),
                            check_memory=not getattr(args, "no_memory", False),
                        )
                    except Exception as _vexc:
                        visual_lint = {"status": "ERROR", "error": str(_vexc)}

                # Build labeled contact sheet (3 cols by default)
                if pil_frames:
                    cols = max(1, int(args.cols))
                    tw = max(160, int(args.tile_w))
                    th = max(90, round(tw * h / max(1, w)))
                    rows = math.ceil(len(pil_frames) / cols)
                    hdr_h = 28
                    sheet = Image.new("RGB", (cols * tw, rows * (th + hdr_h)), (16, 18, 24))
                    draw = ImageDraw.Draw(sheet)
                    for idx, (ts, im) in enumerate(pil_frames):
                        tile = im.resize((tw, th), Image.Resampling.LANCZOS)
                        x = (idx % cols) * tw
                        y = (idx // cols) * (th + hdr_h)
                        sheet.paste(tile, (x, y + hdr_h))
                        draw.rectangle([x, y, x + tw, y + hdr_h], fill=(24, 28, 38))
                        draw.text((x + 8, y + 7), f"t={ts:.2f}s (std={stills_meta[idx]['luma_std']})", fill=(248, 250, 252))
                    sheet.save(sheet_path, quality=92)

                page_errors.extend(sess._page_errors)
                network_errors.extend(sess._network_errors)
        except Exception as exc:
            page_errors.append(str(exc))

    reasons = []
    if page_errors:
        reasons.append(f"{len(page_errors)} JS/page error(s)")
    if network_errors:
        reasons.append(f"{len(network_errors)} failed network request(s)")
    if perf and not perf.get("pass", True):
        reasons.append(f"frame time p95={perf['p95_ms']}ms > {perf['budget_ms']}ms")
    if blank_frames:
        reasons.append(f"{len(blank_frames)} blank/solid frame(s)")
    if static_timeline and not args.allow_static:
        reasons.append("static timeline (frames identical across duration)")
    if text_issues["cropped"]:
        reasons.append(f"{len(text_issues['cropped'])} cropped TEXTS box(es)")
    if text_issues["overlaps"]:
        reasons.append(f"{len(text_issues['overlaps'])} overlapping TEXTS box(es)")
    if visual_lint and visual_lint.get("status") == "ERROR":
        reasons.append("Visual lint error: " + visual_lint.get("error", "unknown"))
    if visual_lint and visual_lint.get("status") == "FAIL":
        reasons.append("visual anti-slop gate FAIL (" + "; ".join(i["code"] for i in visual_lint.get("issues", []) if i.get("severity") == "FAIL") + ")")

    passed = len(reasons) == 0
    report = {
        "status": "PASS" if passed else "FAIL",
        "target": os.path.abspath(args.target),
        "size": f"{w}x{h}",
        "duration": round(dur, 3),
        "reasons": reasons,
        "page_errors": page_errors[:20],
        "network_errors": network_errors[:20],
        "perf": perf,
        "blank_frames": blank_frames,
        "static_timeline": static_timeline,
        "text_issues": text_issues,
        "stills": stills_meta,
        "sheet": sheet_path if os.path.isfile(sheet_path) else None,
        "visual_lint": visual_lint,
    }
    report_path = os.path.join(out_dir, "qc_report.json")
    with open(report_path, "w", encoding="utf-8") as fp:
        json.dump(report, fp, indent=2)

    print(f"=== REVA PRE-HANDOFF QC ({report['status']}) ===")
    print(f"  target      {report['target']} ({report['size']}, {report['duration']}s)")
    print(f"  errors      page={len(page_errors)}  network={len(network_errors)}")
    if perf:
        print(f"  perf        avg={perf['avg_ms']}ms  p95={perf['p95_ms']}ms  max={perf['max_ms']}ms  budget={perf['budget_ms']}ms")
    print(f"  frames      {len(stills_meta)} sampled  blanks={len(blank_frames)}  static={static_timeline}")
    if text_issues["checked"]:
        print(f"  texts       cropped={len(text_issues['cropped'])}  overlaps={len(text_issues['overlaps'])}")
    if visual_lint and "visual_craft_20" in visual_lint:
        vs = visual_lint["summary"]
        print(f"  anti_slop   {visual_lint['status']}  visual_craft={visual_lint['visual_craft_20']}/20  dash={vs['dashboard_frames']}  alive={vs['alive_motion_ratio']}  worlds={len(vs['unique_worlds'])}")
        for iss in visual_lint.get("issues", []):
            print(f"    [{iss['severity']}] {iss['code']}: {iss['msg']}")
        if visual_lint.get("mobile_sheet"):
            print(f"  mobile_360  {visual_lint['mobile_sheet']}")
    print(f"  report      {report_path}")
    if report["sheet"]:
        print(f"  sheet       {report['sheet']}")
    if reasons:
        print("  FAILURES    " + "; ".join(reasons))
        sys.exit(1)
    return report


def build_parser():
    ap = argparse.ArgumentParser(prog="reva_render", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def _add_common_page(sp):
        sp.add_argument("target", help="HTML file or directory containing index.html / bench_scene.html")
        sp.add_argument("--size", help="WxH viewport size or preset (default: bench.json or 720x1280 / 720p)")
        sp.add_argument("--q", default="", help="URL query parameters (e.g. 'style=simple-realistic&t=2')")
        sp.add_argument("--gl", default="auto", choices=("auto", "gpu", "swiftshader", "none"))
        sp.add_argument("--timeout", type=float, default=60.0)

    s = sub.add_parser("still", help="render one or more timestamps using one persistent browser")
    _add_common_page(s)
    s.add_argument("--at", default="", help="comma-separated timestamps in seconds (e.g. 0,1.5,4)")
    s.add_argument("--range", help="start:end:step seconds (e.g. 0:10:2)")
    s.add_argument("--out", help="output directory (default: <target>/stills)")
    s.add_argument("--prefix", default="t_")
    s.add_argument("--fmt", default="jpg", choices=("jpg", "jpeg", "png"))
    s.add_argument("--quality", type=int, default=92)

    s = sub.add_parser("video", help="render full timeline MP4 with parallel CDP workers + hardware H.264 encoder")
    _add_common_page(s)
    s.add_argument("--out", help="output MP4 path (default: <target>/out/video.mp4)")
    s.add_argument("--audio", help="optional narration/mix audio file to mux directly into the output MP4")
    s.add_argument("--fps", type=float, default=30.0)
    s.add_argument("--workers", default="auto", help="parallel browser workers (int or 'auto'; default: auto -> 8 for 2D, 4 for 3D)")
    s.add_argument("--img-fmt", default="auto", choices=("auto", "png", "jpeg"), help="capture frame format (default: auto -> lossless png for 2D, jpeg for 3D)")
    s.add_argument("--dur", type=float, help="override window.DUR")
    s.add_argument("--crf", type=int, default=18, help="quality QP/CRF (lower=sharper, default 18)")
    s.add_argument("--encoder", default="auto", choices=("auto", "gpu", "amf", "nvenc", "qsv", "cpu"), help="H.264 encoder (default: auto -> GPU AMF/NVENC/QSV)")
    s.add_argument("--double-raf", action="store_true", help="wait 2 animation frames per capture (slower; default uses 1 rAF)")
    s.add_argument("--grain", type=float, default=0.0, help="FFmpeg temporal film grain strength (0=off)")
    s.add_argument("--quality", type=int, default=92)

    s = sub.add_parser("events", help="export window.DUR + window.EV to JSON")
    _add_common_page(s)
    s.add_argument("--out", help="output JSON file (default: <target>/events.json)")

    s = sub.add_parser("readcheck", help="verify window.TEXTS(t) stay uncropped and readable long enough")
    _add_common_page(s)
    s.add_argument("--step", type=float, default=0.08)
    s.add_argument("--latin-cps", type=float, default=15.0)
    s.add_argument("--cjk-cps", type=float, default=4.5)
    s.add_argument("--pad", type=float, default=1.5)
    s.add_argument("--min", type=float, default=1.5)
    s.add_argument("--dur", type=float)

    s = sub.add_parser("sheet", help="tile frames into a dark-framed labeled contact sheet")
    s.add_argument("out", help="output image path (.jpg / .png)")
    s.add_argument("images", nargs="+")
    s.add_argument("--cols", type=int, default=4)
    s.add_argument("--w", type=int, default=480)
    s.add_argument("--labels", default="", help="comma-separated tile labels")

    s = sub.add_parser("qa-video", help="verify video loudness (-14 LUFS) and zero black frames")
    s.add_argument("video", help="MP4 video file to check")
    s.add_argument("--target-lufs", type=float, default=-14.0)
    s.add_argument("--max-tp", type=float, default=-0.6)

    s = sub.add_parser("qc", help="run pre-handoff automated QC (errors, perf, blanks, text bounds, sheet)")
    _add_common_page(s)
    s.add_argument("--out", help="output directory for qc_report.json & qc_sheet.jpg (default: <target>/qc)")
    s.add_argument("--samples", type=int, default=9, help="number of evenly spaced timeline stills for sheet")
    s.add_argument("--at", default="", help="explicit comma-separated timestamps instead of --samples")
    s.add_argument("--cols", type=int, default=3, help="contact sheet columns")
    s.add_argument("--tile-w", type=int, default=360, help="tile width in px for qc_sheet.jpg")
    s.add_argument("--bench-frames", type=int, default=20, help="number of frames for render(t) perf benchmark")
    s.add_argument("--max-ms", type=float, default=33.0, help="max allowed p95 render(t) frame time in ms")
    s.add_argument("--dur", type=float, help="override window.DUR")
    s.add_argument("--allow-static", action="store_true", help="allow static scenes without failing static check")
    s.add_argument("--no-visual-lint", action="store_true", help="skip visual anti-slop & 360px mobile sheet check")
    s.add_argument("--no-memory", action="store_true", help="skip cross-episode visual dHash check")

    return ap


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(argv)
    handlers = {
        "still": cmd_still,
        "video": cmd_video,
        "events": cmd_events,
        "readcheck": cmd_readcheck,
        "sheet": cmd_sheet,
        "qa-video": cmd_qa_video,
        "qc": cmd_qc,
    }
    handlers[a.cmd](a)


if __name__ == "__main__":
    main()
