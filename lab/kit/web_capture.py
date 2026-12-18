#!/usr/bin/env python3
"""web_capture.py - Shared REVA Lab headless browser kit for JS DOM rendering, screenshots, and asset discovery.

Uses the local Chromium/Edge executable via `--headless=new` (`--dump-dom` + `--screenshot`)
and NEVER bypasses CAPTCHA or anti-bot walls (returns blocked_by_gate=True cleanly).
"""
import html.parser
import os
import re
import shutil
import subprocess
import tempfile
import urllib.parse

_GATE_MARKERS = (
    ("cf-challenge", "Cloudflare challenge"),
    ("cf_chl_opt", "Cloudflare challenge"),
    ("verify you are human", "Human verification gate"),
    ("are you a robot", "Bot verification gate"),
    ("i am not a robot", "CAPTCHA challenge"),
    ("g-recaptcha", "reCAPTCHA gate"),
    ("hcaptcha", "hCaptcha gate"),
    ("cf-turnstile", "Cloudflare Turnstile gate"),
    ("attention required! | cloudflare", "Cloudflare block page"),
)

_MEDIA_EXTS = {
    "images": (".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif"),
    "documents": (".pdf",),
    "videos": (".mp4", ".webm", ".mov", ".m4v"),
    "models3d": (".glb", ".gltf", ".obj", ".stl", ".fbx"),
    "datasets": (".csv", ".json", ".geojson", ".tsv", ".xlsx"),
    "audio": (".mp3", ".wav", ".ogg", ".flac", ".m4a"),
}

_ALL_LINK_BUCKETS = tuple(_MEDIA_EXTS.keys()) + ("embeds", "project_pages")

_SOCIAL_NOISE_HOSTS = (
    "facebook.com", "fb.com", "twitter.com", "x.com", "instagram.com",
    "linkedin.com", "tiktok.com", "pinterest.com", "reddit.com", "whatsapp.com",
    "t.me", "telegram.me", "mailto:", "doubleclick.net", "googletagmanager.com",
    "google-analytics.com", "fonts.googleapis.com", "fonts.gstatic.com",
    "cookiebot.com", "onetrust.com", "gravatar.com",
)

_PRIMARY_DOMAIN_SUFFIXES = (
    ".edu", ".ac.uk", ".ac.jp", ".ac.ch", ".ethz.ch", ".epfl.ch", ".tudelft.nl",
    ".mpg.de", ".fraunhofer.de", ".cnrs.fr", ".github.io", ".gov", ".esa.int",
    ".cern", "arxiv.org", "doi.org", "nature.com", "science.org", "ieee.org",
)

_PROJECT_PATH_HINTS = (
    "press", "media-kit", "mediakit", "newsroom", "project", "paper",
    "research", "demo", "video", "rollout", "publication", "lab", "robotics",
)

_YT_ID_RE = re.compile(
    r"(?:youtube\.com/(?:watch\?[^\"'\s<>]*v=|embed/|shorts/|live/)|youtu\.be/)([A-Za-z0-9_-]{11})",
    re.I,
)
_VIMEO_ID_RE = re.compile(r"(?:player\.)?vimeo\.com/(?:video/)?(\d{6,12})", re.I)
_INLINE_VIDEO_URL_RE = re.compile(r"https?://[^\s\"'<>\\)]+\.(?:mp4|webm|mov|m4v)(?:\?[^\s\"'<>\\)]*)?", re.I)
_PLAIN_URL_RE = re.compile(r"https?://[^\s\"'<>()\[\]]+", re.I)


def _normalize_media_url(abs_u):
    """Strip cache-buster query params (e.g. WordPress ?_=2) and fragments for clean dedup."""
    parsed = urllib.parse.urlsplit(abs_u)
    if parsed.query:
        pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=False)
        kept = [(k, v) for k, v in pairs if k not in ("_", "v", "ver", "t", "cb", "cachebust")]
        query = urllib.parse.urlencode(kept)
    else:
        query = ""
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, query, ""))


def _normalize_embed_url(abs_u):
    """Normalize YouTube/Vimeo embed or watch URLs to canonical watch URLs, else ''."""
    m_yt = _YT_ID_RE.search(abs_u or "")
    if m_yt:
        return f"https://www.youtube.com/watch?v={m_yt.group(1)}"
    m_vm = _VIMEO_ID_RE.search(abs_u or "")
    if m_vm:
        return f"https://vimeo.com/{m_vm.group(1)}"
    return ""


def _is_primary_project_url(abs_u, base_host=""):
    """Heuristic: identify outbound university/lab/project/press-kit URLs worth following in hop 2."""
    parsed = urllib.parse.urlsplit(abs_u or "")
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return False
    host = parsed.netloc.lower().split(":")[0]
    if host.startswith("www."):
        host_bare = host[4:]
    else:
        host_bare = host
    if any(host_bare == s or host_bare.endswith("." + s) for s in _SOCIAL_NOISE_HOSTS if "." in s):
        return False
    path_low = (parsed.path or "").lower()
    if any(path_low.endswith(ext) for exts in _MEDIA_EXTS.values() for ext in exts):
        return False
    if any(path_low.endswith(ext) for ext in (".css", ".js", ".ico", ".xml", ".rss", ".woff", ".woff2", ".ttf")):
        return False
    is_primary_host = any(host_bare == suf.lstrip(".") or host_bare.endswith(suf) for suf in _PRIMARY_DOMAIN_SUFFIXES)
    is_project_path = any(tok in path_low for tok in _PROJECT_PATH_HINTS)
    same_host = bool(base_host and (host_bare == base_host or host_bare.endswith("." + base_host)))
    if is_primary_host and not same_host:
        return True
    if is_primary_host and same_host and is_project_path:
        return True
    if not same_host and is_project_path and host_bare not in ("youtube.com", "youtu.be", "vimeo.com"):
        return True
    return False


def extract_urls_from_text(text, base_url=""):
    """Extract video embeds, direct media files, and primary project/lab URLs from plain text (e.g. YT description)."""
    out = {"videos": [], "embeds": [], "project_pages": [], "other_urls": []}
    seen = set()
    base_host = urllib.parse.urlsplit(base_url or "").netloc.lower().lstrip("www.") if base_url else ""
    for raw in _PLAIN_URL_RE.findall(text or ""):
        u = raw.rstrip(".,;:!?\"'")
        if not u or u in seen:
            continue
        seen.add(u)
        emb = _normalize_embed_url(u)
        if emb:
            if emb not in out["embeds"]:
                out["embeds"].append(emb)
            continue
        norm = _normalize_media_url(u)
        path_low = urllib.parse.urlsplit(norm).path.lower()
        if any(path_low.endswith(ext) for ext in _MEDIA_EXTS["videos"]):
            if norm not in out["videos"]:
                out["videos"].append(norm)
            continue
        if _is_primary_project_url(u, base_host=base_host):
            if u not in out["project_pages"]:
                out["project_pages"].append(u)
            continue
        host = urllib.parse.urlsplit(u).netloc.lower().split(":")[0]
        host_bare = host[4:] if host.startswith("www.") else host
        if not any(host_bare == s or host_bare.endswith("." + s) for s in _SOCIAL_NOISE_HOSTS if "." in s):
            if u not in out["other_urls"]:
                out["other_urls"].append(u)
    return out


def _browsers():
    """A valid explicit override always wins, even if it cannot dump the DOM."""
    override = os.environ.get("REVA_BROWSER")
    if override and os.path.isfile(override):
        yield os.path.abspath(override)
        return
    cands = [
        shutil.which("chrome"),
        shutil.which("chrome.exe"),
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for candidate in dict.fromkeys(cands):
        if candidate and os.path.isfile(candidate):
            yield os.path.abspath(candidate)


def find_browser():
    return next(_browsers(), None)


def detect_captcha_or_gate(html_text):
    """Return gate reason string if HTML appears gated by a CAPTCHA/anti-bot wall, else ''."""
    low = (html_text or "").lower()
    if not low:
        return ""
    for needle, reason in _GATE_MARKERS:
        if needle in low:
            return reason
    if "<title>just a moment..." in low or "checking your browser before accessing" in low:
        return "Cloudflare browser check"
    return ""


class _LinkHarvester(html.parser.HTMLParser):
    def __init__(self, base_url):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.base_host = urllib.parse.urlsplit(base_url or "").netloc.lower()
        if self.base_host.startswith("www."):
            self.base_host = self.base_host[4:]
        self.links = {k: [] for k in _ALL_LINK_BUCKETS}
        self._seen = {k: set() for k in _ALL_LINK_BUCKETS}

    def _add(self, bucket, url):
        if url and url not in self._seen[bucket]:
            self._seen[bucket].add(url)
            self.links[bucket].append(url)

    def _classify(self, raw_url, allow_project=False):
        if not raw_url:
            return
        u = raw_url.strip()
        if not u or u.startswith(("data:", "javascript:", "mailto:", "#")):
            return
        abs_u = urllib.parse.urljoin(self.base_url, u)
        emb = _normalize_embed_url(abs_u)
        if emb:
            self._add("embeds", emb)
            return
        norm_u = _normalize_media_url(abs_u)
        path = urllib.parse.urlparse(norm_u).path.lower()
        for bucket, exts in _MEDIA_EXTS.items():
            if any(path.endswith(ext) for ext in exts):
                self._add(bucket, norm_u)
                return
        if allow_project and _is_primary_project_url(abs_u, base_host=self.base_host):
            clean_p = urllib.parse.urlunsplit(urllib.parse.urlsplit(abs_u)[:4] + ("",))
            self._add("project_pages", clean_p)

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        ad = dict(attrs)
        if t in ("img", "source", "video", "audio", "embed"):
            for key in ("src", "data-src", "data-video", "data-video-url", "data-mp4"):
                self._classify(ad.get(key))
            srcset = ad.get("srcset") or ad.get("data-srcset") or ""
            if srcset:
                first = srcset.split(",")[0].strip().split(" ")[0]
                self._classify(first)
        elif t == "iframe":
            self._classify(ad.get("src"))
            self._classify(ad.get("data-src"))
        elif t == "meta":
            prop = (ad.get("property") or ad.get("name") or "").lower()
            if "video" in prop or "player" in prop:
                self._classify(ad.get("content"))
        elif t in ("a", "link"):
            self._classify(ad.get("href"), allow_project=(t == "a"))


def extract_media_links(html_text, base_url=""):
    """Extract categorized media, document, 3D model, dataset, audio, video embeds & outbound project links."""
    raw = html_text or ""
    p = _LinkHarvester(base_url or "")
    try:
        p.feed(raw)
        p.close()
    except Exception:
        pass
    # Also sweep raw DOM/JSON for inline .mp4/.webm/.mov URLs and YouTube/Vimeo embed strings
    for m in _INLINE_VIDEO_URL_RE.findall(raw):
        cleaned = m.replace("\\/", "/").rstrip("\\")
        p._classify(cleaned)
    for m in _YT_ID_RE.finditer(raw):
        p._add("embeds", f"https://www.youtube.com/watch?v={m.group(1)}")
    for m in _VIMEO_ID_RE.finditer(raw):
        p._add("embeds", f"https://vimeo.com/{m.group(1)}")
    return {k: v[:25] for k, v in p.links.items()}


def browse_url(
    url,
    *,
    out_dir=None,
    screenshot=False,
    width=1440,
    height=1600,
    wait_ms=4000,
    slug="page",
):
    """Render URL with headless Edge/Chrome, return rendered DOM HTML, optional screenshot PNG, and discovered assets."""
    target = (url or "").strip()
    if not target:
        raise ValueError("browse_url requires non-empty URL")
    result = None
    for browser in _browsers():
        result = _capture(browser, target, out_dir, screenshot, width, height, wait_ms, slug)
        # Some Edge builds return success without producing any DOM at all.
        # Only retry that specific case. Respect a real page or a gate immediately.
        if result is not None:
            return result
    raise RuntimeError("No browser returned a DOM. Set REVA_BROWSER to a working Chrome or Edge executable.")


def _capture(browser, target, out_dir, screenshot, width, height, wait_ms, slug):
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", slug or "page").strip("-").lower()[:48] or "page"
    prof = tempfile.mkdtemp(prefix="reva_browse_")
    common_flags = [
        browser,
        "--headless=new",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--disable-gpu-sandbox",
        "--hide-scrollbars",
        f"--user-data-dir={prof}",
        f"--virtual-time-budget={int(wait_ms)}",
    ]

    try:
        dom_cmd = common_flags + ["--dump-dom", target]
        r_dom = subprocess.run(
            dom_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90
        )
        if r_dom.returncode != 0:
            return {
                "ok": False,
                "blocked_by_gate": False,
                "reason": (r_dom.stderr or r_dom.stdout or f"exit {r_dom.returncode}").strip()[-500:],
                "url": target,
                "dom_html": "",
                "screenshot_path": "",
                "media_links": {k: [] for k in _ALL_LINK_BUCKETS},
                "browser": browser,
            }

        dom_html = r_dom.stdout or ""
        if not dom_html.strip():
            return None
        gate = detect_captcha_or_gate(dom_html)
        if gate:
            return {
                "ok": False,
                "blocked_by_gate": True,
                "reason": gate,
                "url": target,
                "dom_html": "",
                "screenshot_path": "",
                "media_links": {k: [] for k in _ALL_LINK_BUCKETS},
                "browser": browser,
            }

        png_path = ""
        if screenshot:
            if not out_dir:
                raise ValueError("out_dir required when screenshot=True")
            os.makedirs(out_dir, exist_ok=True)
            png_path = os.path.join(out_dir, f"{safe_slug}.png")
            shot_cmd = common_flags + [
                "--force-device-scale-factor=1",
                f"--window-size={int(width)},{int(height)}",
                f"--screenshot={png_path}",
                target,
            ]
            r_shot = subprocess.run(
                shot_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90
            )
            if r_shot.returncode != 0 or not os.path.exists(png_path):
                png_path = ""

        links = extract_media_links(dom_html, base_url=target)
        return {
            "ok": True,
            "blocked_by_gate": False,
            "reason": "",
            "url": target,
            "dom_html": dom_html,
            "screenshot_path": png_path,
            "media_links": links,
            "browser": browser,
        }
    finally:
        shutil.rmtree(prof, ignore_errors=True)
