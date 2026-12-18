#!/usr/bin/env python3
"""reva_flow.py - Embedded Code-Only Flow2API Client & Headless Automated-Lunch-Free Bridge.

Scraped and ported from Automated Lunch Free (`src/main/flow.js`, `src/main/flowModels.js`,
`src/main/clipTiming.js`, `src/main/flowSetup.js`, `resources/flow-omni-models.py`) so REVA Lab
can invoke Nano Banana 3 images and Omni 1.2 Flash / Veo 3.1 video from code.

Supports two execution paths cleanly:
  1. Direct HTTP/SSE (`FLOW2API_URL` + `FLOW2API_KEY` or `--url` / `--key`): pure Python stdlib
     against any OpenAI-compatible `flow2api` server (`/v1/models`, `/v1/chat/completions`).
  2. Automated-Lunch-Free bridge (`backend="alf"` or automatic when no direct server is set):
     reuses ALF's managed `flow2api` runtime and accounts in a background Chromium session.
"""
import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_FLOW_PORT = 8775
DEFAULT_FLOW_URL = f"http://127.0.0.1:{DEFAULT_FLOW_PORT}"
DEFAULT_IMAGE_MODEL = "gemini-nano-banana-3-image"
DEFAULT_VIDEO_MODEL = "omni-1.2-flash"
MAX_IMAGE_REFERENCES = 14

CLIP_SECONDS = tuple(range(3, 16))  # Omni 1.2 Flash supports 3..15s
LEGACY_CLIP_SECONDS = (4, 6, 8, 10)
VEO31_CLIP_SECONDS = (4, 6, 8)

IMAGE_FAMILIES = {DEFAULT_IMAGE_MODEL, "gemini-nano-banana-3"}

ASPECT_SUFFIXES = {
    "16:9": "landscape",
    "landscape": "landscape",
    "9:16": "portrait",
    "portrait": "portrait",
    "1:1": "square",
    "square": "square",
    "4:3": "four-three",
    "four-three": "four-three",
    "3:4": "three-four",
    "three-four": "three-four",
}

_IMAGE_VARIANT_RE = re.compile(
    r"^(.+?)-(?:landscape|portrait|square|four-three|three-four)(?:-(2k|4k))?$"
)
_SIZE_SUFFIX_RE = re.compile(r"^(.*)-(2k|4k)$")
_VIDEO_VARIANT_RE = re.compile(r"^(.+)-\d+s-(?:landscape|portrait)$")
_IMG_MD_RE = re.compile(r"!\[[^\]]*\]\(([^\s)]+)\)")
_VIDEO_TAG_RE = re.compile(r"""<video\b[^>]*\bsrc\s*=\s*["']([^"']+)["']""", re.I)
_DATA_URI_RE = re.compile(r"^data:([^;,]+);base64,([\s\S]+)$")
_INLINE_SVG_RE = re.compile(r"<svg\b[\s\S]*?</svg>", re.I)


def extract_inline_svg(content):
    """Extract raw inline <svg>...</svg> markup when a flow2api model returns native SVG text."""
    m = _INLINE_SVG_RE.search(str(content or ""))
    return m.group(0).strip() if m else None


def _strip_outer_bg_to_rgba(img_path, out_png, tol=28):
    """Flood-fill uniform outer background from 4 corners to alpha=0, preserving interior whites."""
    from collections import deque
    from PIL import Image

    im = Image.open(img_path).convert("RGBA")
    w, h = im.size
    px = im.load()
    corners = [px[0, 0][:3], px[w - 1, 0][:3], px[0, h - 1][:3], px[w - 1, h - 1][:3]]
    bg = tuple(int(sum(c[i] for c in corners) / 4) for i in range(3))

    def close(rgb):
        return (
            abs(rgb[0] - bg[0]) <= tol
            and abs(rgb[1] - bg[1]) <= tol
            and abs(rgb[2] - bg[2]) <= tol
        )

    visited = bytearray(w * h)
    q = deque()
    for sx, sy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if close(px[sx, sy][:3]):
            idx = sy * w + sx
            if not visited[idx]:
                visited[idx] = 1
                q.append((sx, sy))

    while q:
        x, y = q.popleft()
        r, g, b, _ = px[x, y]
        px[x, y] = (r, g, b, 0)
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                nidx = ny * w + nx
                if not visited[nidx] and close(px[nx, ny][:3]):
                    visited[nidx] = 1
                    q.append((nx, ny))

    im.save(out_png)
    return w, h


def raster_to_transparent_png(src_path, out_png, *, bg_tol=28, trim=True, pad=8):
    """Strip uniform outer background to alpha=0 RGBA PNG and optionally trim empty border margin."""
    from PIL import Image

    src_abs = os.path.abspath(src_path)
    dst_abs = os.path.abspath(out_png)
    os.makedirs(os.path.dirname(dst_abs), exist_ok=True)
    w, h = _strip_outer_bg_to_rgba(src_abs, dst_abs, tol=bg_tol)
    if trim:
        im = Image.open(dst_abs).convert("RGBA")
        alpha = im.getchannel("A")
        bbox = alpha.getbbox()
        if bbox:
            x0 = max(0, bbox[0] - pad)
            y0 = max(0, bbox[1] - pad)
            x1 = min(im.width, bbox[2] + pad)
            y1 = min(im.height, bbox[3] + pad)
            cropped = im.crop((x0, y0, x1, y1))
            cropped.save(dst_abs)
            w, h = cropped.size
    return dst_abs, os.path.getsize(dst_abs), w, h


def apply_style_art_direction(prompt, *, kind, project=None, style=None, refs=None, use_style_refs=True):
    """Apply the project/style's `flow_art` prompt prefix/suffix & optional anchor refs from `style.json`."""
    raw_prompt = str(prompt or "").strip()
    ref_list = [os.path.abspath(p) for p in (refs or []) if p]
    if not project and not style:
        if kind in ("png", "svg") and "background" not in raw_prompt.lower():
            raw_prompt = (
                f"{raw_prompt}. Isolated centered subject on a pure solid flat #FFFFFF white background, "
                "zero drop shadow, zero background scenery, crisp clean edges."
            )
        return raw_prompt, ref_list, ""

    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    scripts_dir = os.path.join(repo_root, "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import style_registry as SR  # noqa: E402

    if project:
        _lock, profile, _src = SR.resolve_project_style(project, explicit_style=style)
    else:
        profile = SR.load_style_profile(style)

    style_id = str(profile.get("id") or style or "")
    flow_art = profile.get("flow_art") or {}
    if kind in ("png", "svg"):
        prefix = str(flow_art.get("png_prompt_prefix") or "").strip()
        suffix = str(flow_art.get("png_prompt_suffix") or "").strip()
        if not suffix:
            suffix = "Isolated centered subject on a pure solid flat #FFFFFF white background, zero drop shadow, zero scenery, zero readable text."
    else:
        prefix = str(flow_art.get("plate_prompt_prefix") or "").strip()
        suffix = str(flow_art.get("plate_prompt_suffix") or "").strip()

    parts = [p for p in (prefix, raw_prompt, suffix) if p]
    final_prompt = " ".join(parts)

    if use_style_refs and kind in ("png", "svg", "image"):
        style_refs = flow_art.get("png_refs" if kind in ("png", "svg") else "plate_refs") or flow_art.get("default_refs") or []
        prepended = []
        for r in style_refs:
            r_abs = r if os.path.isabs(r) else os.path.abspath(os.path.join(repo_root, r))
            if os.path.isfile(r_abs) and r_abs not in ref_list and r_abs not in prepended:
                prepended.append(r_abs)
        ref_list = prepended + ref_list

    return final_prompt, ref_list, style_id


def raster_to_svg(src_path, svg_out, *, strip_bg=True, bg_tol=28):
    """Convert a Flow2API / Nano Banana 3 raster illustration into a crisp layered SVG via vtracer."""
    import vtracer
    from PIL import Image

    src_abs = os.path.abspath(src_path)
    dst_abs = os.path.abspath(svg_out)
    os.makedirs(os.path.dirname(dst_abs), exist_ok=True)

    tmp_rgba = None
    trace_input = src_abs
    try:
        if strip_bg:
            fd, tmp_rgba = tempfile.mkstemp(prefix="reva_svg_", suffix=".png")
            os.close(fd)
            w, h = _strip_outer_bg_to_rgba(src_abs, tmp_rgba, tol=bg_tol)
            trace_input = tmp_rgba
        else:
            with Image.open(src_abs) as im:
                w, h = im.size

        cfg = vtracer.Config(
            clustering="color-cluster",
            hierarchical="stacked",
            mode="spline",
            filter_speckle=6,
            color_precision=6,
            layer_difference=16,
            corner_threshold=55,
            length_threshold=4.0,
            max_iterations=10,
            splice_threshold=45,
            path_precision=2,
            optimize=1,
        )
        vtracer.convert_file(trace_input, dst_abs, config=cfg)
        svg_txt = open(dst_abs, "r", encoding="utf-8", errors="replace").read()
        if "viewBox=" not in svg_txt:
            svg_txt = re.sub(
                r"<svg\b([^>]*)>",
                lambda m: f'<svg{m.group(1)} viewBox="0 0 {w} {h}">',
                svg_txt,
                count=1,
            )
        with open(dst_abs, "w", encoding="utf-8") as fp:
            fp.write(svg_txt)
        return dst_abs, os.path.getsize(dst_abs)
    finally:
        if tmp_rgba and os.path.exists(tmp_rgba):
            try:
                os.remove(tmp_rgba)
            except OSError:
                pass


# ---- Model Catalog & Timing Helpers (from flowModels.js + clipTiming.js) ----

def orientation(aspect="16:9"):
    """Map aspect string ('9:16' / 'portrait') -> 'portrait' else 'landscape'."""
    a = str(aspect or "16:9").strip().lower()
    return "portrait" if a in ("9:16", "portrait") else "landscape"


def image_selection(model=DEFAULT_IMAGE_MODEL):
    """Split an image model ID into (base_family, size_tag)."""
    m_str = str(model or DEFAULT_IMAGE_MODEL).strip()
    m = _IMAGE_VARIANT_RE.match(m_str)
    if m:
        return m.group(1), m.group(2) or ""
    s = _SIZE_SUFFIX_RE.match(m_str)
    if s:
        return s.group(1), s.group(2)
    return m_str, ""


def image_request_model(model=DEFAULT_IMAGE_MODEL, aspect="16:9", size=""):
    """Resolve a Nano Banana 3 aspect and optional upscale to a Flow2API model ID."""
    family, parsed_size = image_selection(model)
    if family not in IMAGE_FAMILIES:
        raise ValueError(f"REVA uses Nano Banana 3 for images. Use {DEFAULT_IMAGE_MODEL} with --aspect and --size.")
    eff_size = str(size or parsed_size or "").strip().lower()
    if eff_size and eff_size not in ("2k", "4k"):
        raise ValueError(f"unsupported image size {eff_size!r}; use '', '2k', or '4k'")
    suffix = ASPECT_SUFFIXES.get(str(aspect or "16:9").strip().lower())
    if suffix is None:
        raise ValueError(f"unsupported Nano Banana 3 aspect {aspect!r}; use 16:9, 9:16, 1:1, 4:3, or 3:4")
    return f"{DEFAULT_IMAGE_MODEL}-{suffix}" + (f"-{eff_size}" if eff_size else "")


def supported_clip_seconds(model=DEFAULT_VIDEO_MODEL, aspect="16:9"):
    """Return allowed clip durations (seconds) for the given video model family."""
    del aspect
    family = re.sub(r"-\d+s-(?:landscape|portrait)$", "", str(model or DEFAULT_VIDEO_MODEL).strip())
    if family == DEFAULT_VIDEO_MODEL:
        return CLIP_SECONDS
    if family.startswith(("veo-3.1-", "veo_3_1_")):
        return VEO31_CLIP_SECONDS
    return LEGACY_CLIP_SECONDS


def clip_length_for(seconds, supported=CLIP_SECONDS):
    """Snap a requested duration to the nearest supported duration (ties pick shorter)."""
    val = float(seconds)
    if not (val > 0):
        raise ValueError(f"clip duration must be positive (got {seconds!r})")
    opts = sorted(set(int(x) for x in supported))
    return min(opts, key=lambda n: (abs(n - val), n))


def video_request_model(model=DEFAULT_VIDEO_MODEL, aspect="16:9", seconds=6.0):
    """Resolve concrete flow2api video model ID (parameterizes Omni/Veo family names; preserves explicit Veo keys)."""
    raw = str(model or DEFAULT_VIDEO_MODEL).strip()
    # Explicit upstream Veo model IDs (e.g. veo_3_1_i2v_s_fast_portrait_fl) do not embed `-Xs-`.
    if raw.startswith("veo_3_1_"):
        return raw
    family = re.sub(r"-\d+s-(?:landscape|portrait)$", "", raw)
    secs = clip_length_for(seconds, supported_clip_seconds(family, aspect))
    return f"{family}-{secs}s-{orientation(aspect)}"


def model_options(models, kind="all"):
    """Normalize and group raw `/v1/models` entries into clean families by image or video kind."""
    opts = {}
    for m in models or []:
        if not isinstance(m, dict) or not isinstance(m.get("id"), str):
            continue
        mid = m["id"]
        disp = m.get("display_name") or m.get("displayName") or m.get("description") or m.get("name") or ""
        if disp == mid:
            disp = ""
        family, size = image_selection(mid)
        if family in IMAGE_FAMILIES:
            if kind == "video":
                continue
            fid = DEFAULT_IMAGE_MODEL + (f"-{size}" if size else "")
            fname = "Nano Banana 3" + (f" · {size.upper()}" if size else "")
        elif kind == "image":
            continue
        elif kind != "video":
            if "image" in mid.lower() or re.search(r"Nano Banana|Image generation", disp, re.I):
                continue
            fid, fname = mid, disp or mid
        else:
            vm = _VIDEO_VARIANT_RE.match(mid)
            if vm:
                fid = vm.group(1)
                fname = re.sub(r"\s*·\s*\d+s\s*·\s*(?:landscape|portrait)$", "", disp, flags=re.I) or fid
            elif re.search(r"veo|omni|video", mid, re.I):
                fid = mid
                fname = disp or mid
            else:
                continue
        if fid not in opts:
            opts[fid] = {"id": fid, "name": fname}
    return list(opts.values())


# ---- HTTP / SSE OpenAI-Compatible Wire Helpers (from flow.js) ----

def normalize_base_url(url=None):
    raw = str(url or os.environ.get("FLOW2API_URL") or DEFAULT_FLOW_URL).strip()
    raw = re.sub(r"/+$", "", raw)
    raw = re.sub(r"/v1$", "", raw)
    return raw


def encode_image_data_uri(image_path):
    """Read local image file and encode as data:image/...;base64,... URI."""
    p = os.path.abspath(image_path)
    if not os.path.isfile(p):
        raise FileNotFoundError(f"reference image not found: {image_path}")
    ext = os.path.splitext(p)[1].lower()
    mime = "image/jpeg" if ext in (".jpg", ".jpeg") else ("image/webp" if ext == ".webp" else "image/png")
    with open(p, "rb") as fp:
        b64 = base64.b64encode(fp.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def extract_media_link(content, kind="image"):
    """Extract generated image or video URL / data-URI from chat completion text."""
    text = str(content or "")
    if kind == "image":
        m = _IMG_MD_RE.search(text)
        if m:
            return m.group(1)
    else:
        m = _VIDEO_TAG_RE.search(text)
        if m:
            return m.group(1)
    stripped = text.strip()
    if re.match(r"^(?:https?://|/tmp/|data:)", stripped):
        return stripped
    return None


def _parse_sse_line(line_bytes, log_fn=None):
    line = line_bytes.decode("utf-8", errors="replace").strip()
    if not line.startswith("data:"):
        return ""
    data = line[5:].strip()
    if not data or data == "[DONE]":
        return ""
    try:
        chunk = json.loads(data)
    except ValueError:
        return ""
    if chunk.get("error"):
        err = chunk["error"]
        raise RuntimeError(f"flow2api: {json.dumps(err)[:400]}")
    out = []
    for ch in chunk.get("choices") or []:
        delta = ch.get("delta") or ch.get("message") or {}
        if delta.get("content"):
            out.append(delta["content"])
        rc = delta.get("reasoning_content") or ""
        if rc.startswith("[account-failover]") and callable(log_fn):
            log_fn(rc)
    return "".join(out)


def _download_bytes(raw_link, base_url, api_key="", timeout=300):
    m = _DATA_URI_RE.match(raw_link)
    if m:
        return base64.b64decode(re.sub(r"\s+", "", m.group(2)))
    base = normalize_base_url(base_url) + "/v1"
    target = urllib.parse.urljoin(base + "/", raw_link)
    if raw_link.startswith("/"):
        target = normalize_base_url(base_url) + raw_link
    last_err = None
    for attempt in range(1, 4):
        try:
            headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
            req = urllib.request.Request(target, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status >= 400:
                    raise RuntimeError(f"Download failed: HTTP {resp.status}")
                return resp.read()
        except Exception as exc:
            last_err = exc
            if attempt < 3:
                time.sleep(1.5 * attempt)
    raise RuntimeError(f"Failed downloading generated media: {last_err}")


def _atomic_write(out_file, data_bytes, kind="media"):
    min_sz = 80 if kind == "svg" else 1000
    if not data_bytes or len(data_bytes) < min_sz:
        raise RuntimeError(f"flow2api returned an empty or truncated {kind} ({len(data_bytes or b'')} bytes)")
    dst = os.path.abspath(out_file)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    part = dst + ".part"
    with open(part, "wb") as fp:
        fp.write(data_bytes)
    os.replace(part, dst)
    return dst


def list_models_http(url=None, api_key=None, kind="all", raw=False, timeout=20):
    """Fetch `/v1/models` directly from a running OpenAI-compatible flow2api server."""
    base = normalize_base_url(url)
    key = api_key if api_key is not None else (os.environ.get("FLOW2API_KEY") or "")
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(f"{base}/v1/models", headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    items = body.get("data") or []
    return items if raw else model_options(items, kind=kind)


def generate_http(
    prompt,
    out_file,
    *,
    kind="image",
    model=None,
    aspect="16:9",
    seconds=6.0,
    size="",
    refs=None,
    url=None,
    api_key=None,
    timeout=1800,
    log_fn=None,
):
    """Generate one image or video via direct HTTP/SSE `/v1/chat/completions` and save atomically."""
    base = normalize_base_url(url)
    key = api_key if api_key is not None else (os.environ.get("FLOW2API_KEY") or "")
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"

    if kind not in ("image", "video"):
        raise ValueError(f"kind must be 'image' or 'video' (got {kind!r})")
    refs = list(refs or [])
    if kind == "image" and len(refs) > MAX_IMAGE_REFERENCES:
        raise ValueError(f"Nano Banana 3 accepts up to {MAX_IMAGE_REFERENCES} reference images")
    resolved_model = (
        image_request_model(model or DEFAULT_IMAGE_MODEL, aspect=aspect, size=size)
        if kind == "image"
        else video_request_model(model or DEFAULT_VIDEO_MODEL, aspect=aspect, seconds=seconds)
    )
    content_parts = [{"type": "text", "text": str(prompt)}]
    for rf in refs:
        content_parts.append({"type": "image_url", "image_url": {"url": encode_image_data_uri(rf)}})

    payload = json.dumps(
        {
            "model": resolved_model,
            "messages": [{"role": "user", "content": content_parts}],
            "stream": True,
        }
    ).encode("utf-8")
    req = urllib.request.Request(f"{base}/v1/chat/completions", data=payload, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = (resp.headers.get("content-type") or "").lower()
            if "text/event-stream" in ctype:
                chunks = []
                while True:
                    line = resp.readline()
                    if not line:
                        break
                    part = _parse_sse_line(line, log_fn=log_fn)
                    if part:
                        chunks.append(part)
                text = "".join(chunks)
            else:
                body = json.loads(resp.read().decode("utf-8"))
                if body.get("error"):
                    raise RuntimeError(f"flow2api: {json.dumps(body['error'])[:400]}")
                text = ((body.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"flow2api HTTP {exc.code}: {err_body}") from exc

    inline_svg = extract_inline_svg(text) if kind == "image" else None
    if inline_svg:
        raw_bytes = inline_svg.encode("utf-8")
        written = _atomic_write(out_file, raw_bytes, kind="svg")
        return {"ok": True, "backend": "http", "model": resolved_model, "kind": "svg", "native_svg": True, "out_file": written, "bytes": len(raw_bytes)}

    raw_link = extract_media_link(text, kind=kind)
    if not raw_link:
        raise RuntimeError(f"flow2api finished without a readable {kind}: {text[:300]}")
    raw_bytes = _download_bytes(raw_link, base_url=base, api_key=key, timeout=min(timeout, 300))
    is_svg_bytes = raw_bytes.lstrip()[:200].lower().startswith((b"<svg", b"<?xml"))
    written = _atomic_write(out_file, raw_bytes, kind="svg" if is_svg_bytes else kind)
    return {"ok": True, "backend": "http", "model": resolved_model, "kind": "svg" if is_svg_bytes else kind, "native_svg": is_svg_bytes, "out_file": written, "bytes": len(raw_bytes)}


# ---- Headless Automated-Lunch-Free Code Bridge (Zero UI) ----

def _find_app_dir(app_dir=None):
    try:
        from scripts._common import find_app
        sibling = find_app()
    except ImportError:
        sibling = None
    cands = [
        app_dir,
        os.environ.get("REVA_APP"),
        sibling,
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "Automated Lunch Free"),
        r"C:\Users\Ahmad\OneDrive\Documents\A AGENTIC AI WORKS\Agentic AI\Automated Lunch Free",
    ]
    for cand in cands:
        if not cand:
            continue
        p = os.path.abspath(os.path.expanduser(cand))
        if os.path.isfile(os.path.join(p, "src", "main", "flow.js")) and os.path.isfile(
            os.path.join(p, "src", "main", "flowSetup.js")
        ):
            return p
    return None


def _find_electron_exe(app_dir):
    if not app_dir:
        return None
    cands = [
        os.path.join(app_dir, "node_modules", "electron", "dist", "electron.exe"),
        os.path.join(app_dir, "node_modules", "electron", "dist", "electron"),
        shutil.which("electron"),
    ]
    for c in cands:
        if c and os.path.isfile(c):
            return os.path.abspath(c)
    return None


def _find_bridge_js():
    here = os.path.dirname(os.path.abspath(__file__))
    cands = [
        os.path.join(here, "flow_bridge.js"),
        os.path.abspath(os.path.join(here, "..", "harnesses", "flow2api", "flow_bridge.js")),
    ]
    for c in cands:
        if os.path.isfile(c):
            return c
    raise FileNotFoundError("flow_bridge.js not found in lab/harnesses/flow2api/")


def _run_alf_bridge(cmd_payload, *, app_dir=None, timeout=1800):
    app = _find_app_dir(app_dir)
    if not app:
        raise RuntimeError("Automated-Lunch-Free checkout not found (set REVA_APP or pass --app)")
    elec = _find_electron_exe(app)
    if not elec:
        raise RuntimeError(f"Electron binary not found inside {app}")
    bridge = _find_bridge_js()

    tmp_dir = tempfile.mkdtemp(prefix="reva_flow_")
    try:
        cmd_file = os.path.join(tmp_dir, "cmd.json")
        res_file = os.path.join(tmp_dir, "res.json")
        with open(cmd_file, "w", encoding="utf-8") as fp:
            json.dump(cmd_payload, fp)

        env = os.environ.copy()
        env.pop("ELECTRON_RUN_AS_NODE", None)
        env["REVA_APP"] = app
        env["PYTHONUTF8"] = "1"

        proc = subprocess.run(
            [elec, bridge, "--cmd-file", cmd_file, "--result-file", res_file],
            cwd=app,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        if not os.path.isfile(res_file):
            tail = (proc.stderr or proc.stdout or "").strip()[-800:]
            raise RuntimeError(f"flow_bridge.js exited {proc.returncode} without writing result:\n{tail}")
        with open(res_file, encoding="utf-8") as fp:
            res = json.load(fp)
        if not res.get("ok") and not (cmd_payload.get("action") == "batch" and isinstance(res.get("results"), list)):
            raise RuntimeError(res.get("error") or f"flow2api bridge failed ({proc.returncode})")
        return res
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _should_use_http(backend="auto", url=None, api_key=None):
    b = (backend or "auto").lower()
    if b == "http":
        return True
    if b == "alf":
        return False
    return bool(url or api_key or os.environ.get("FLOW2API_URL") or os.environ.get("FLOW2API_KEY"))


# ---- Unified Public Python API ----

def get_status(app_dir=None, url=None, api_key=None, backend="auto"):
    """Query pre-configured flow2api readiness and status without opening UI."""
    if _should_use_http(backend, url, api_key):
        models = list_models_http(url=url, api_key=api_key, raw=True, timeout=8)
        return {"ok": True, "backend": "http", "url": normalize_base_url(url), "state": "running", "model_count": len(models)}
    status = _run_alf_bridge({"action": "status"}, app_dir=app_dir, timeout=45)
    return {**status, "imageModel": DEFAULT_IMAGE_MODEL}


def list_accounts(verify=False, connect=True, visible=False, app_dir=None):
    """Inspect Google Flow accounts managed by Automated Lunch Free."""
    return _run_alf_bridge(
        {
            "action": "accounts",
            "verify": bool(verify),
            "connect": bool(connect),
            "visible": bool(visible),
        },
        app_dir=app_dir,
        timeout=240,
    )


def list_models(kind="all", raw=False, app_dir=None, url=None, api_key=None, backend="auto"):
    """List available image/video models via direct HTTP or the ALF bridge."""
    if _should_use_http(backend, url, api_key):
        items = list_models_http(url=url, api_key=api_key, kind=kind, raw=raw)
        return {"ok": True, "backend": "http", "models": items}
    result = _run_alf_bridge({"action": "models", "kind": kind}, app_dir=app_dir, timeout=180)
    if not raw:
        result["models"] = model_options(result["models"], kind=kind)
    return result


def generate(
    prompt,
    out_file,
    *,
    kind="image",
    model=None,
    aspect="16:9",
    seconds=6.0,
    size="",
    refs=None,
    to_svg=False,
    transparent=False,
    trim=True,
    bg_tol=28,
    strip_bg=True,
    keep_raster=False,
    project=None,
    style=None,
    use_style_refs=True,
    verify=False,
    wake=False,
    visible=False,
    app_dir=None,
    url=None,
    api_key=None,
    backend="auto",
    timeout=1800,
    log_fn=None,
):
    """Generate one opaque image plate, transparent RGBA PNG cutout, SVG vector, or video via flow2api."""
    orig_kind = str(kind or "").strip().lower()
    want_svg = bool(to_svg) or orig_kind == "svg" or (orig_kind == "image" and str(out_file).lower().endswith(".svg"))
    want_png = (orig_kind == "png" or bool(transparent)) and not want_svg
    api_kind = "video" if orig_kind == "video" else "image"
    if orig_kind not in ("image", "png", "svg", "video"):
        raise ValueError(f"kind must be 'image', 'png', 'svg', or 'video' (got {kind!r})")

    final_out = os.path.abspath(out_file)
    if want_svg and not final_out.lower().endswith(".svg"):
        final_out = os.path.splitext(final_out)[0] + ".svg"
    elif want_png and not final_out.lower().endswith(".png"):
        final_out = os.path.splitext(final_out)[0] + ".png"

    eff_prompt, ref_list, style_id = apply_style_art_direction(
        prompt,
        kind=("svg" if want_svg else ("png" if want_png else api_kind)),
        project=project,
        style=style,
        refs=refs,
        use_style_refs=use_style_refs,
    )
    if api_kind == "image" and len(ref_list) > MAX_IMAGE_REFERENCES:
        raise ValueError(f"Nano Banana 3 accepts up to {MAX_IMAGE_REFERENCES} reference images")
    for rf in ref_list:
        if not os.path.isfile(rf):
            raise FileNotFoundError(f"reference image not found: {rf}")

    gen_target = (os.path.splitext(final_out)[0] + "_raw.png") if (want_svg or want_png) else final_out

    if _should_use_http(backend, url, api_key):
        res = generate_http(
            eff_prompt,
            gen_target,
            kind=api_kind,
            model=model,
            aspect=aspect,
            seconds=seconds,
            size=size,
            refs=ref_list,
            url=url,
            api_key=api_key,
            timeout=timeout,
            log_fn=log_fn,
        )
    else:
        res = _run_alf_bridge(
            {
                "action": "generate",
                "kind": api_kind,
                "prompt": str(eff_prompt),
                "outFile": gen_target,
                "model": image_request_model(model, aspect=aspect, size=size) if api_kind == "image" else model or "",
                "aspect": aspect,
                "seconds": float(seconds),
                "refs": ref_list,
                "verify": bool(verify),
                "wake": bool(wake),
                "visible": bool(visible),
            },
            app_dir=app_dir,
            timeout=timeout,
        )
        if callable(log_fn):
            for line in res.get("logs") or []:
                log_fn(line)

    if style_id:
        res["style_id"] = style_id

    if want_png:
        png_path, png_bytes, pw, ph = raster_to_transparent_png(
            gen_target, final_out, bg_tol=bg_tol, trim=trim
        )
        if not keep_raster and os.path.isfile(gen_target):
            try:
                os.remove(gen_target)
            except OSError:
                pass
        res.update({
            "kind": "png",
            "transparent": True,
            "trimmed": bool(trim),
            "width": pw,
            "height": ph,
            "out_file": png_path,
            "bytes": png_bytes,
            "raster_file": gen_target if keep_raster else None,
        })
    elif want_svg:
        # Check if flow2api already returned native SVG bytes; otherwise vectorize cleanly via vtracer.
        head = open(gen_target, "rb").read(200).lstrip().lower()
        if head.startswith((b"<svg", b"<?xml")):
            shutil.move(gen_target, final_out)
            res.update({"kind": "svg", "native_svg": True, "out_file": final_out, "bytes": os.path.getsize(final_out)})
        else:
            svg_path, svg_bytes = raster_to_svg(gen_target, final_out, strip_bg=strip_bg, bg_tol=bg_tol)
            if not keep_raster and os.path.isfile(gen_target):
                try:
                    os.remove(gen_target)
                except OSError:
                    pass
            res.update({
                "kind": "svg",
                "native_svg": False,
                "vectorized": True,
                "strip_bg": strip_bg,
                "out_file": svg_path,
                "bytes": svg_bytes,
                "raster_file": gen_target if keep_raster else None,
            })
    return res


def _resolve_batch_path(raw_path, base_dir):
    p = str(raw_path or "").strip()
    if not p:
        return ""
    if os.path.isabs(p):
        return os.path.abspath(p)
    return os.path.abspath(os.path.join(base_dir, p))


def generate_batch(
    jobs,
    *,
    base_dir=None,
    out_dir=None,
    defaults=None,
    project=None,
    style=None,
    use_style_refs=True,
    skip_existing=False,
    continue_on_error=True,
    verify=False,
    visible=False,
    app_dir=None,
    url=None,
    api_key=None,
    backend="auto",
    timeout=3600,
    log_fn=None,
):
    """Generate multiple PNG/SVG/image/video assets in ONE persistent Flow2API session."""
    defs = dict(defaults or {})
    eff_base = os.path.abspath(base_dir or os.getcwd())
    eff_out_base = os.path.abspath(out_dir) if out_dir else eff_base
    eff_project = project or defs.get("project")
    eff_style = style or defs.get("style")

    prepared = []
    skipped_results = []
    for idx, raw_job in enumerate(jobs or []):
        j = dict(raw_job or {})
        jid = str(j.get("id") or f"shot_{idx + 1}")
        orig_kind = str(j.get("kind") or defs.get("kind") or "png").strip().lower()
        want_svg = bool(j.get("svg") or defs.get("svg")) or orig_kind == "svg" or (
            orig_kind == "image" and str(j.get("out") or "").lower().endswith(".svg")
        )
        want_png = (orig_kind == "png" or bool(j.get("transparent") or defs.get("transparent"))) and not want_svg
        api_kind = "video" if orig_kind == "video" else "image"
        if orig_kind not in ("image", "png", "svg", "video"):
            raise ValueError(f"job {jid!r}: kind must be 'image', 'png', 'svg', or 'video' (got {orig_kind!r})")

        out_rel = j.get("out") or (f"{jid}.mp4" if api_kind == "video" else (f"{jid}.svg" if want_svg else f"{jid}.png"))
        final_out = _resolve_batch_path(out_rel, eff_out_base)
        if want_svg and not final_out.lower().endswith(".svg"):
            final_out = os.path.splitext(final_out)[0] + ".svg"
        elif want_png and not final_out.lower().endswith(".png"):
            final_out = os.path.splitext(final_out)[0] + ".png"

        if skip_existing and os.path.isfile(final_out) and os.path.getsize(final_out) > 100:
            skipped_results.append({
                "index": idx,
                "id": jid,
                "ok": True,
                "skipped": True,
                "kind": "svg" if want_svg else ("png" if want_png else api_kind),
                "out_file": final_out,
                "bytes": os.path.getsize(final_out),
            })
            continue

        raw_refs = j.get("refs") if "refs" in j else (defs.get("refs") or [])
        resolved_refs = [_resolve_batch_path(r, eff_base) for r in (raw_refs or []) if r]
        eff_prompt, ref_list, style_id = apply_style_art_direction(
            j.get("prompt") or "",
            kind=("svg" if want_svg else ("png" if want_png else api_kind)),
            project=j.get("project") or eff_project,
            style=j.get("style") or eff_style,
            refs=resolved_refs,
            use_style_refs=bool(j.get("use_style_refs", use_style_refs)),
        )
        if api_kind == "image" and len(ref_list) > MAX_IMAGE_REFERENCES:
            raise ValueError(f"job {jid!r}: Nano Banana 3 accepts up to {MAX_IMAGE_REFERENCES} reference images")

        aspect = str(j.get("aspect") or defs.get("aspect") or ("1:1" if (want_png or want_svg) else "16:9"))
        size = str(j.get("size") or defs.get("size") or "")
        seconds = float(j.get("seconds") or defs.get("seconds") or 6.0)
        raw_model = j.get("model") or defs.get("model") or ""
        if api_kind == "image":
            resolved_model = image_request_model(raw_model or DEFAULT_IMAGE_MODEL, aspect=aspect, size=size)
        else:
            resolved_model = video_request_model(raw_model or DEFAULT_VIDEO_MODEL, aspect=aspect, seconds=seconds) if raw_model else ""

        gen_target = (os.path.splitext(final_out)[0] + "_raw.png") if (want_svg or want_png) else final_out
        os.makedirs(os.path.dirname(final_out), exist_ok=True)
        prepared.append({
            "index": idx,
            "id": jid,
            "orig_kind": orig_kind,
            "api_kind": api_kind,
            "want_png": want_png,
            "want_svg": want_svg,
            "prompt": eff_prompt,
            "model": resolved_model,
            "aspect": aspect,
            "seconds": seconds,
            "size": size,
            "refs": ref_list,
            "style_id": style_id,
            "gen_target": gen_target,
            "final_out": final_out,
            "trim": bool(j.get("trim", defs.get("trim", True))),
            "bg_tol": int(j.get("bg_tol", defs.get("bg_tol", 28))),
            "strip_bg": bool(j.get("strip_bg", defs.get("strip_bg", True))),
            "keep_raster": bool(j.get("keep_raster", defs.get("keep_raster", False))),
        })

    bridge_results_by_idx = {}
    if prepared:
        # Support chained refs between earlier & later jobs inside ONE batch (even when an earlier job is --kind png/svg)
        final_to_raw = {item["final_out"]: item["gen_target"] for item in prepared}
        for item in prepared:
            item["bridge_refs"] = [final_to_raw.get(r, r) for r in item["refs"]]

        if _should_use_http(backend, url, api_key):
            for item in prepared:
                try:
                    r = generate_http(
                        item["prompt"],
                        item["gen_target"],
                        kind=item["api_kind"],
                        model=item["model"] or None,
                        aspect=item["aspect"],
                        seconds=item["seconds"],
                        size=item["size"],
                        refs=item["bridge_refs"],
                        url=url,
                        api_key=api_key,
                        timeout=timeout,
                        log_fn=log_fn,
                    )
                    r["ok"] = True
                    bridge_results_by_idx[item["index"]] = r
                except Exception as exc:
                    bridge_results_by_idx[item["index"]] = {"ok": False, "error": str(exc), "out_file": item["gen_target"]}
                    if not continue_on_error:
                        break
        else:
            bridge_jobs = [
                {
                    "id": item["id"],
                    "kind": item["api_kind"],
                    "prompt": item["prompt"],
                    "outFile": item["gen_target"],
                    "model": item["model"],
                    "aspect": item["aspect"],
                    "seconds": item["seconds"],
                    "refs": item["bridge_refs"],
                }
                for item in prepared
            ]
            bres = _run_alf_bridge(
                {
                    "action": "batch",
                    "jobs": bridge_jobs,
                    "continueOnError": bool(continue_on_error),
                    "verify": bool(verify),
                    "visible": bool(visible),
                },
                app_dir=app_dir,
                timeout=timeout,
            )
            if callable(log_fn):
                for line in bres.get("logs") or []:
                    log_fn(line)
            for pos, r in enumerate(bres.get("results") or []):
                if pos < len(prepared):
                    bridge_results_by_idx[prepared[pos]["index"]] = r

    # Post-process every succeeded job (transparent PNG cutout / SVG vectorization)
    final_results = list(skipped_results)
    for item in prepared:
        r = dict(bridge_results_by_idx.get(item["index"]) or {"ok": False, "error": "batch stopped before execution"})
        r["index"] = item["index"]
        r["id"] = item["id"]
        if item["style_id"]:
            r["style_id"] = item["style_id"]
        if r.get("ok"):
            gen_target = item["gen_target"]
            final_out = item["final_out"]
            try:
                if item["want_png"]:
                    png_path, png_bytes, pw, ph = raster_to_transparent_png(
                        gen_target, final_out, bg_tol=item["bg_tol"], trim=item["trim"]
                    )
                    if not item["keep_raster"] and os.path.isfile(gen_target):
                        try:
                            os.remove(gen_target)
                        except OSError:
                            pass
                    r.update({
                        "kind": "png",
                        "transparent": True,
                        "trimmed": item["trim"],
                        "width": pw,
                        "height": ph,
                        "out_file": png_path,
                        "bytes": png_bytes,
                    })
                elif item["want_svg"]:
                    head = open(gen_target, "rb").read(200).lstrip().lower()
                    if head.startswith((b"<svg", b"<?xml")):
                        shutil.move(gen_target, final_out)
                        r.update({"kind": "svg", "native_svg": True, "out_file": final_out, "bytes": os.path.getsize(final_out)})
                    else:
                        svg_path, svg_bytes = raster_to_svg(gen_target, final_out, strip_bg=item["strip_bg"], bg_tol=item["bg_tol"])
                        if not item["keep_raster"] and os.path.isfile(gen_target):
                            try:
                                os.remove(gen_target)
                            except OSError:
                                pass
                        r.update({"kind": "svg", "native_svg": False, "vectorized": True, "out_file": svg_path, "bytes": svg_bytes})
            except Exception as exc:
                r["ok"] = False
                r["error"] = f"post-process failed: {exc}"
        final_results.append(r)

    final_results.sort(key=lambda x: x.get("index", 0))
    failed_n = sum(1 for r in final_results if not r.get("ok"))
    skipped_n = sum(1 for r in final_results if r.get("skipped"))
    gen_n = sum(1 for r in final_results if r.get("ok") and not r.get("skipped"))
    return {
        "ok": failed_n == 0,
        "total": len(final_results),
        "generated": gen_n,
        "skipped": skipped_n,
        "failed": failed_n,
        "results": final_results,
    }


def load_batch_manifest(manifest_path):
    """Load a Flow2API batch JSON manifest (`shots`/`jobs` list or bare list) + top-level defaults."""
    mpath = os.path.abspath(manifest_path)
    with open(mpath, encoding="utf-8-sig") as fp:
        raw = json.load(fp)
    if isinstance(raw, list):
        return raw, {}, os.path.dirname(mpath)
    if isinstance(raw, dict):
        jobs = raw.get("shots") or raw.get("jobs") or []
        defaults = {k: v for k, v in raw.items() if k not in ("shots", "jobs")}
        return jobs, defaults, os.path.dirname(mpath)
    raise ValueError(f"Unsupported batch manifest format in {mpath}")


def build_parser():
    ap = argparse.ArgumentParser(prog="reva_flow", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--app", help="Automated-Lunch-Free root override (default: REVA_APP or sibling)")
    ap.add_argument("--url", help=f"direct flow2api URL (default: FLOW2API_URL or {DEFAULT_FLOW_URL})")
    ap.add_argument("--key", help="direct flow2api API key (default: FLOW2API_KEY env)")
    ap.add_argument("--backend", default="auto", choices=("auto", "alf", "http"))
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="check installed / running flow2api status (zero UI)")

    sa = sub.add_parser("accounts", help="connect and check managed Flow accounts headlessly")
    sa.add_argument("--verify", action="store_true", help="perform active credit/studio RPC check")
    sa.add_argument("--no-connect", dest="connect", action="store_false", default=True, help="read account status without opening a Flow browser")
    sa.add_argument("--visible", action="store_true", default=False, help="use visible Chromium for this run")

    sm = sub.add_parser("models", help="list available Flow2API image/video models")
    sm.add_argument("--kind", default="all", choices=("all", "image", "video"))
    sm.add_argument("--raw", action="store_true")

    sr = sub.add_parser("resolve", help="resolve exact request model ID offline")
    sr.add_argument("--kind", required=True, choices=("image", "video"))
    sr.add_argument("--model", default="")
    sr.add_argument("--aspect", default="16:9")
    sr.add_argument("--seconds", type=float, default=6.0)
    sr.add_argument("--size", default="")

    sg = sub.add_parser("generate", help="generate one opaque plate (image), transparent RGBA cutout (png), vector (svg), or video clip")
    sg.add_argument("--kind", required=True, choices=("image", "png", "svg", "video"))
    sg.add_argument("--prompt", required=True)
    sg.add_argument("--out", required=True)
    sg.add_argument("--project", default=None, help="Project folder (auto-loads pinned style.json flow_art direction)")
    sg.add_argument("--style", default=None, help="Explicit style profile ID for flow_art direction (e.g. weird-protocol, stickman-finance-2d)")
    sg.add_argument("--model", default="", help="Nano Banana 3 is used for images/PNGs/SVGs; choose a model ID for video")
    sg.add_argument("--aspect", default="16:9")
    sg.add_argument("--seconds", type=float, default=6.0)
    sg.add_argument("--size", default="", help="image upscale suffix ('2k' or '4k')")
    sg.add_argument("--ref", action="append", default=[], help="reference image path (repeatable)")
    sg.add_argument("--no-style-refs", action="store_true", help="Skip style.json default reference anchors")
    sg.add_argument("--transparent", action="store_true", help="Strip outer background to transparent RGBA PNG (auto-enabled for --kind png)")
    sg.add_argument("--no-trim", action="store_true", help="Keep full canvas dimensions instead of trimming empty transparent margins on --kind png")
    sg.add_argument("--bg-tol", type=int, default=28, help="Background flood-fill RGB tolerance for transparent PNG/SVG cutout (default: 28)")
    sg.add_argument("--svg", action="store_true", help="output clean layered SVG (native passthrough or vtracer vectorization; auto-enabled when --out ends in .svg)")
    sg.add_argument("--keep-bg", action="store_true", help="keep solid background when vectorizing to SVG (default strips outer background to transparent)")
    sg.add_argument("--keep-raster", action="store_true", help="preserve the raw *_raw.png alongside the generated .png/.svg")
    sg.add_argument("--verify", action="store_true", help="run pre-flight credit RPC check first")
    sg.add_argument("--wake", action="store_true", help="legacy wake flag (auto-connect and wake run automatically)")
    sg.add_argument("--visible", action="store_true", default=False, help="use visible Chromium for this run")
    sg.add_argument("--timeout", type=float, default=1800.0)

    sb = sub.add_parser("batch", help="generate multiple PNG/SVG/image/video assets in ONE persistent Flow2API session")
    sb.add_argument("manifest", help="JSON manifest path containing a list of shots/jobs (supports chained --refs between shots)")
    sb.add_argument("--project", default=None, help="Project folder (auto-loads pinned style.json flow_art direction)")
    sb.add_argument("--style", default=None, help="Explicit style profile ID for flow_art direction")
    sb.add_argument("--out-dir", default=None, help="Base output directory for relative job `out` paths (defaults to manifest folder)")
    sb.add_argument("--skip-existing", action="store_true", help="Resume cleanly by skipping jobs whose output file already exists")
    sb.add_argument("--fail-fast", action="store_true", help="Stop batch immediately on the first failed item (default continues remaining items)")
    sb.add_argument("--no-style-refs", action="store_true", help="Skip style.json default reference anchors")
    sb.add_argument("--verify", action="store_true", help="run pre-flight credit RPC check once at batch start")
    sb.add_argument("--visible", action="store_true", default=False, help="use visible Chromium for this batch")
    sb.add_argument("--timeout", type=float, default=3600.0)

    return ap


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(argv)

    if a.cmd == "resolve":
        mid = (
            image_request_model(a.model or DEFAULT_IMAGE_MODEL, aspect=a.aspect, size=a.size)
            if a.kind == "image"
            else video_request_model(a.model or DEFAULT_VIDEO_MODEL, aspect=a.aspect, seconds=a.seconds)
        )
        if a.json:
            print(json.dumps({"kind": a.kind, "model": mid, "aspect": a.aspect}, indent=2))
        else:
            print(mid)
        return

    if a.cmd == "status":
        res = get_status(app_dir=a.app, url=a.url, api_key=a.key, backend=a.backend)
        if a.json:
            print(json.dumps(res, indent=2))
            return
        print(f"=== REVA FLOW2API STATUS ({res.get('backend', '?')}) ===")
        for k in ("state", "url", "installed", "flowHeadless", "headlessSupported", "imageModel", "accountReady", "activeAccounts", "model_count", "message", "error"):
            if res.get(k) is not None:
                print(f"  {k:17} {res[k]}")
        return

    if a.cmd == "accounts":
        res = list_accounts(verify=a.verify, connect=a.connect, visible=a.visible, app_dir=a.app)
        if a.json:
            print(json.dumps(res, indent=2))
            return
        accts = res.get("accounts") or []
        mode = "visible" if not res.get("headless", True) else "headless"
        print(f"=== GOOGLE FLOW ACCOUNTS ({res.get('activeAccounts', 0)}/{len(accts)} ready, {mode}) ===")
        for ac in accts:
            print(
                f"  * id={ac.get('id')} profile={ac.get('profileId', '-')} ready={ac.get('ready')} "
                f"connected={ac.get('connected')} credits={ac.get('credits')} {ac.get('problem') or ''}"
            )
        return

    if a.cmd == "models":
        res = list_models(kind=a.kind, raw=a.raw, app_dir=a.app, url=a.url, api_key=a.key, backend=a.backend)
        if a.json:
            print(json.dumps(res, indent=2))
            return
        models = res.get("models") or []
        print(f"=== FLOW2API MODELS ({len(models)}, kind={a.kind}) ===")
        for m in models:
            print(f"  * {m['id']:42} — {m.get('name', '')}")
        return

    if a.cmd == "generate":
        res = generate(
            a.prompt,
            a.out,
            kind=a.kind,
            model=a.model or None,
            aspect=a.aspect,
            seconds=a.seconds,
            size=a.size,
            refs=a.ref,
            to_svg=bool(a.svg or a.kind == "svg"),
            transparent=bool(a.transparent or a.kind == "png"),
            trim=not bool(a.no_trim),
            bg_tol=int(a.bg_tol),
            strip_bg=not bool(a.keep_bg),
            keep_raster=bool(a.keep_raster),
            project=a.project,
            style=a.style,
            use_style_refs=not bool(a.no_style_refs),
            verify=a.verify,
            wake=a.wake,
            visible=a.visible,
            app_dir=a.app,
            url=a.url,
            api_key=a.key,
            backend=a.backend,
            timeout=a.timeout,
        )
        if a.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"generated {res.get('kind')} [{res.get('model')}] -> {res.get('out_file')} ({res.get('bytes', 0)} bytes)")
        return

    if a.cmd == "batch":
        jobs, defaults, mdir = load_batch_manifest(a.manifest)
        res = generate_batch(
            jobs,
            base_dir=mdir,
            out_dir=a.out_dir or mdir,
            defaults=defaults,
            project=a.project,
            style=a.style,
            use_style_refs=not bool(a.no_style_refs),
            skip_existing=bool(a.skip_existing),
            continue_on_error=not bool(a.fail_fast),
            verify=a.verify,
            visible=a.visible,
            app_dir=a.app,
            url=a.url,
            api_key=a.key,
            backend=a.backend,
            timeout=a.timeout,
        )
        if a.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"=== FLOW2API BATCH COMPLETE (ok={res['ok']} | generated={res['generated']} | skipped={res['skipped']} | failed={res['failed']} / {res['total']}) ===")
            for r in res["results"]:
                tag = "SKIP" if r.get("skipped") else ("OK  " if r.get("ok") else "FAIL")
                extra = f" -> {r.get('out_file')} ({r.get('bytes', 0)} bytes)" if r.get("ok") else f" ERROR: {r.get('error')}"
                print(f"  [{tag}] {r.get('id', '?'):24} {extra}")
        if not res["ok"]:
            sys.exit(2)


if __name__ == "__main__":
    main()
