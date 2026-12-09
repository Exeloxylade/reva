#!/usr/bin/env python3
"""reva_flow.py - Embedded Code-Only Flow2API Client & Headless Automated-Lunch-Free Bridge.

Scraped and ported from Automated Lunch Free (`src/main/flow.js`, `src/main/flowModels.js`,
`src/main/clipTiming.js`, `src/main/flowSetup.js`, `resources/flow-omni-models.py`) so REVA Lab
can invoke Nano Banana / Gemini Image + Omni 1.2 Flash / Veo 3.1 video purely in code (zero UI).

Supports two execution paths cleanly:
  1. Direct HTTP/SSE (`FLOW2API_URL` + `FLOW2API_KEY` or `--url` / `--key`): pure Python stdlib
     against any OpenAI-compatible `flow2api` server (`/v1/models`, `/v1/chat/completions`).
  2. Automated-Lunch-Free Headless Code Bridge (`backend="alf"` or automatic when installed):
     drives `Automated Lunch Free/node_modules/electron/dist/electron.exe` with `flow_bridge.js`
     (ZERO BrowserWindow / UI) to reuse ALF's pre-configured local `flow2api` runtime and accounts.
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

CLIP_SECONDS = tuple(range(3, 16))  # Omni 1.2 Flash supports 3..15s
LEGACY_CLIP_SECONDS = (4, 6, 8, 10)
VEO31_CLIP_SECONDS = (4, 6, 8)

IMAGE_NAMES = {
    "gemini-nano-banana-3-image": "Nano Banana 3",
    "gemini-nano-banana-3": "Nano Banana 3",
    "gemini-3.1-flash-image": "Nano Banana 2.1",
    "gemini-3.1-flash-lite-image": "Nano Banana 2 Lite",
    "gemini-3.0-pro-image": "Gemini 3.0 Pro",
}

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
    """Build exact flow2api image model ID for aspect ('16:9', '9:16', '1:1', '4:3', '3:4') & size ('', '2k', '4k')."""
    family, parsed_size = image_selection(model or DEFAULT_IMAGE_MODEL)
    eff_size = str(size or parsed_size or "").strip().lower()
    if eff_size and eff_size not in ("2k", "4k"):
        raise ValueError(f"unsupported image size {eff_size!r}; use '', '2k', or '4k'")
    suffix = ASPECT_SUFFIXES.get(str(aspect or "16:9").strip().lower(), "landscape")
    return f"{family}-{suffix}" + (f"-{eff_size}" if eff_size else "")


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
    if kind not in ("image", "video"):
        return [
            {
                "id": m.get("id", ""),
                "name": m.get("display_name") or m.get("displayName") or m.get("description") or m.get("name") or m.get("id", ""),
            }
            for m in (models or [])
            if isinstance(m, dict) and isinstance(m.get("id"), str)
        ]
    opts = {}
    for m in models or []:
        if not isinstance(m, dict) or not isinstance(m.get("id"), str):
            continue
        mid = m["id"]
        disp = m.get("display_name") or m.get("displayName") or m.get("description") or m.get("name") or ""
        if disp == mid:
            disp = ""
        if kind == "image":
            if "image" not in mid.lower() and not re.search(r"Nano Banana|Image generation", disp, re.I):
                continue
            family, size = image_selection(mid)
            fid = family + (f"-{size}" if size else "")
            fname = (disp or IMAGE_NAMES.get(family) or family) + (f" · {size.upper()}" if size else "")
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
    if not data_bytes or len(data_bytes) < 1000:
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
    resolved_model = (
        image_request_model(model or DEFAULT_IMAGE_MODEL, aspect=aspect, size=size)
        if kind == "image"
        else video_request_model(model or DEFAULT_VIDEO_MODEL, aspect=aspect, seconds=seconds)
    )
    content_parts = [{"type": "text", "text": str(prompt)}]
    for rf in refs or []:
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

    raw_link = extract_media_link(text, kind=kind)
    if not raw_link:
        raise RuntimeError(f"flow2api finished without a readable {kind}: {text[:300]}")
    raw_bytes = _download_bytes(raw_link, base_url=base, api_key=key, timeout=min(timeout, 300))
    written = _atomic_write(out_file, raw_bytes, kind=kind)
    return {"ok": True, "backend": "http", "model": resolved_model, "kind": kind, "out_file": written, "bytes": len(raw_bytes)}


# ---- Headless Automated-Lunch-Free Code Bridge (Zero UI) ----

def _find_app_dir(app_dir=None):
    cands = [
        app_dir,
        os.environ.get("REVA_APP"),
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
        if not res.get("ok"):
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
    return bool(api_key or os.environ.get("FLOW2API_KEY"))


# ---- Unified Public Python API ----

def get_status(app_dir=None, url=None, api_key=None, backend="auto"):
    """Query pre-configured flow2api readiness and status without opening UI."""
    if _should_use_http(backend, url, api_key):
        models = list_models_http(url=url, api_key=api_key, raw=True, timeout=8)
        return {"ok": True, "backend": "http", "url": normalize_base_url(url), "state": "running", "model_count": len(models)}
    return _run_alf_bridge({"action": "status"}, app_dir=app_dir, timeout=45)


def list_accounts(verify=False, connect=True, visible=False, app_dir=None):
    """Inspect connected Google Flow accounts via headless ALF bridge (no UI by default)."""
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
    """List available image/video models (either direct HTTP or headless ALF bridge)."""
    if _should_use_http(backend, url, api_key):
        items = list_models_http(url=url, api_key=api_key, kind=kind, raw=raw)
        return {"ok": True, "backend": "http", "models": items}
    return _run_alf_bridge({"action": "models", "kind": kind, "raw": bool(raw)}, app_dir=app_dir, timeout=180)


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
    """Generate one image or video purely in code using direct HTTP/SSE or headless ALF flow2api."""
    ref_list = [os.path.abspath(p) for p in (refs or []) if p]
    for rf in ref_list:
        if not os.path.isfile(rf):
            raise FileNotFoundError(f"reference image not found: {rf}")

    if _should_use_http(backend, url, api_key):
        return generate_http(
            prompt,
            out_file,
            kind=kind,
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

    res = _run_alf_bridge(
        {
            "action": "generate",
            "kind": kind,
            "prompt": str(prompt),
            "outFile": os.path.abspath(out_file),
            "model": model or "",
            "aspect": aspect,
            "seconds": float(seconds),
            "size": size or "",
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
    return res


def build_parser():
    ap = argparse.ArgumentParser(prog="reva_flow", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--app", help="Automated-Lunch-Free root override (default: REVA_APP or sibling)")
    ap.add_argument("--url", help=f"direct flow2api URL (default: FLOW2API_URL or {DEFAULT_FLOW_URL})")
    ap.add_argument("--key", help="direct flow2api API key (default: FLOW2API_KEY env)")
    ap.add_argument("--backend", default="auto", choices=("auto", "alf", "http"))
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="check installed / running flow2api status (zero UI)")

    sa = sub.add_parser("accounts", help="list connected Flow accounts and readiness (auto-connects headlessly by default)")
    sa.add_argument("--verify", action="store_true", help="perform active credit/studio RPC check")
    sa.add_argument("--no-connect", dest="connect", action="store_false", default=True, help="skip headless auto-connect before reading accounts")
    sa.add_argument("--visible", action="store_true", default=False, help="open visible Chromium instead of default headless mode")

    sm = sub.add_parser("models", help="list available Flow2API image/video models")
    sm.add_argument("--kind", default="all", choices=("all", "image", "video"))
    sm.add_argument("--raw", action="store_true")

    sr = sub.add_parser("resolve", help="resolve exact request model ID offline")
    sr.add_argument("--kind", required=True, choices=("image", "video"))
    sr.add_argument("--model", default="")
    sr.add_argument("--aspect", default="16:9")
    sr.add_argument("--seconds", type=float, default=6.0)
    sr.add_argument("--size", default="")

    sg = sub.add_parser("generate", help="generate one image or video clip in code and write --out atomically")
    sg.add_argument("--kind", required=True, choices=("image", "video"))
    sg.add_argument("--prompt", required=True)
    sg.add_argument("--out", required=True)
    sg.add_argument("--model", default="")
    sg.add_argument("--aspect", default="16:9")
    sg.add_argument("--seconds", type=float, default=6.0)
    sg.add_argument("--size", default="", help="image upscale suffix ('2k' or '4k')")
    sg.add_argument("--ref", action="append", default=[], help="reference image path (repeatable)")
    sg.add_argument("--verify", action="store_true", help="run pre-flight credit RPC check first")
    sg.add_argument("--wake", action="store_true", help="legacy wake flag (headless auto-connect & wake run automatically)")
    sg.add_argument("--visible", action="store_true", default=False, help="use visible Chromium instead of default headless mode")
    sg.add_argument("--timeout", type=float, default=1800.0)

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
        for k in ("state", "url", "installed", "flowHeadless", "headlessSupported", "accountReady", "activeAccounts", "model_count", "message", "error"):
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


if __name__ == "__main__":
    main()
