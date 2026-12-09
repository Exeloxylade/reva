#!/usr/bin/env python3
"""Studio style blueprint management (`studio/styles/[2d|3d/]<slug>/STYLE.md` + `meta.json` + `showcase/`)."""
import datetime
import json
import os
import re
import shutil
import subprocess

try:
    from . import _common as C
except ImportError:
    import _common as C

VALID_DIMS = ("2d", "3d")
VALID_STATUSES = ("approved", "candidate", "rejected")


def styles_dir(studio_root=None):
    """Return path to `studio/styles/`."""
    return os.path.join(C.studio_dir(studio_root), "styles")


def _slugify(raw):
    slug = re.sub(r"[^a-zA-Z0-9-]+", "-", (raw or "").strip().lower()).strip("-")
    if not slug or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        raise ValueError(f"invalid style slug {raw!r}; use lowercase letters, digits, hyphens")
    return slug


def _read_json(path):
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8-sig") as fp:
            return json.load(fp)
    return None


def _write_json(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fp:
        json.dump(data, fp, indent=2, ensure_ascii=False)
        fp.write("\n")


def _style_dirs_iter(studio_root=None):
    """Yield `(slug, dim_hint, style_dir_abs)` across `studio/styles/<slug>/` and `studio/styles/<2d|3d>/<slug>/`."""
    sdir = styles_dir(studio_root)
    if not os.path.isdir(sdir):
        return
    seen = set()
    # Prefer dimension-grouped folders (2d/, 3d/) first, then flat legacy folders
    for dim in VALID_DIMS:
        ddir = os.path.join(sdir, dim)
        if not os.path.isdir(ddir):
            continue
        for entry in sorted(os.listdir(ddir)):
            cand = os.path.join(ddir, entry)
            if os.path.isfile(os.path.join(cand, "STYLE.md")) and entry not in seen:
                seen.add(entry)
                yield entry, dim, cand
    for entry in sorted(os.listdir(sdir)):
        if entry in VALID_DIMS:
            continue
        cand = os.path.join(sdir, entry)
        if os.path.isfile(os.path.join(cand, "STYLE.md")) and entry not in seen:
            seen.add(entry)
            yield entry, "", cand


def _infer_dimension(dim_hint, engine_note, slug, saved_dim=""):
    if saved_dim in VALID_DIMS:
        return saved_dim
    if dim_hint in VALID_DIMS:
        return dim_hint
    hay = f"{slug} {engine_note}".lower()
    if any(k in hay for k in ("threejs", "webgpu", "webgl", "blender", "3d", "25d", "simple-realistic")):
        return "3d"
    return "2d"


def _scan_showcase(style_dir):
    sh_dir = os.path.join(style_dir, "showcase")
    pics = []
    video = ""
    if os.path.isdir(sh_dir):
        for fn in sorted(os.listdir(sh_dir)):
            low = fn.lower()
            full = os.path.join(sh_dir, fn)
            if not os.path.isfile(full):
                continue
            if low.endswith((".jpg", ".jpeg", ".png", ".webp")):
                pics.append(os.path.join("showcase", fn).replace("\\", "/"))
            elif low.endswith((".mp4", ".webm", ".mov")) and not video:
                video = os.path.join("showcase", fn).replace("\\", "/")
    return {"pictures": pics, "video": video}


def _parse_style_meta(slug, style_md_path, dim_hint=""):
    style_dir = os.path.dirname(os.path.abspath(style_md_path))
    meta_json = _read_json(os.path.join(style_dir, "meta.json")) or {}
    title = slug
    essence = ""
    engine = ""
    with open(style_md_path, encoding="utf-8", errors="replace") as fp:
        lines = fp.readlines()
    in_engine_sec = False
    for line in lines:
        s = line.strip()
        if s.startswith("# ") and title == slug:
            title = s[2:].strip()
        elif s.startswith("> ") and not essence:
            essence = s[2:].strip()
        elif s.startswith("## 10."):
            in_engine_sec = True
        elif in_engine_sec and s.startswith("## "):
            in_engine_sec = False
        elif in_engine_sec and not engine and s.startswith("- "):
            engine = s[2:].strip()

    dim = _infer_dimension(dim_hint, engine, slug, meta_json.get("dimension") or "")
    status = meta_json.get("status") if meta_json.get("status") in VALID_STATUSES else "candidate"
    showcase = _scan_showcase(style_dir)
    return {
        "slug": slug,
        "dimension": dim,
        "status": status,
        "status_note": meta_json.get("status_note") or "",
        "title": title,
        "essence": essence,
        "engine_note": meta_json.get("engine") or engine[:140],
        "showcase": showcase,
        "showcase_ready": len(showcase["pictures"]) >= 3 and bool(showcase["video"]),
        "dir": style_dir,
        "path": style_md_path,
    }


def list_styles(studio_root=None, *, dimension=None, status=None):
    """List every visual style blueprint found under `studio/styles/` (supports 2d/, 3d/, and flat)."""
    rows = []
    for slug, dim_hint, d_abs in _style_dirs_iter(studio_root):
        meta = _parse_style_meta(slug, os.path.join(d_abs, "STYLE.md"), dim_hint=dim_hint)
        if dimension and meta["dimension"] != dimension.lower():
            continue
        if status and meta["status"] != status.lower():
            continue
        rows.append(meta)
    # Sort: 2d then 3d; approved first, then candidate, then rejected
    rank = {"approved": 0, "candidate": 1, "rejected": 2}
    rows.sort(key=lambda r: (r["dimension"], rank.get(r["status"], 9), r["slug"]))
    return rows


def get_style_path(slug, studio_root=None):
    """Return path to `STYLE.md` for `slug` (checks `2d/`, `3d/`, and flat `styles/<slug>/`)."""
    clean = _slugify(slug)
    sdir = styles_dir(studio_root)
    for cand in (
        os.path.join(sdir, "3d", clean, "STYLE.md"),
        os.path.join(sdir, "2d", clean, "STYLE.md"),
        os.path.join(sdir, clean, "STYLE.md"),
    ):
        if os.path.isfile(cand):
            return cand
    raise FileNotFoundError(f"style not found: {clean!r} under {sdir}")


def read_style(slug, studio_root=None):
    """Read full STYLE.md markdown text for `slug`."""
    p = get_style_path(slug, studio_root=studio_root)
    with open(p, encoding="utf-8") as fp:
        return fp.read()


def set_style_status(slug, status, *, note="", studio_root=None):
    """Mark a style explicitly as `approved`, `candidate`, or `rejected` in `meta.json`."""
    st = (status or "").strip().lower()
    if st not in VALID_STATUSES:
        raise ValueError(f"invalid status {status!r}; choose from {', '.join(VALID_STATUSES)}")
    style_md = get_style_path(slug, studio_root=studio_root)
    style_dir = os.path.dirname(style_md)
    meta_path = os.path.join(style_dir, "meta.json")
    cur = _read_json(meta_path) or {}
    parsed = _parse_style_meta(_slugify(slug), style_md)
    cur.update({
        "slug": parsed["slug"],
        "dimension": cur.get("dimension") or parsed["dimension"],
        "status": st,
        "status_note": (note or cur.get("status_note") or "").strip(),
        "engine": cur.get("engine") or parsed["engine_note"],
        "showcase": _scan_showcase(style_dir),
        "updated_at": datetime.date.today().isoformat(),
    })
    _write_json(meta_path, cur)
    return _parse_style_meta(parsed["slug"], style_md, dim_hint=cur["dimension"])


def save_showcase(slug, video_path, *, at_times=None, pictures=None, studio_root=None):
    """Save 1 demo video + 3 hero pictures into `<style_dir>/showcase/{demo.mp4, pic_1.jpg, pic_2.jpg, pic_3.jpg}`."""
    style_md = get_style_path(slug, studio_root=studio_root)
    style_dir = os.path.dirname(style_md)
    sh_dir = os.path.join(style_dir, "showcase")
    os.makedirs(sh_dir, exist_ok=True)

    v_src = os.path.abspath(video_path)
    if not os.path.isfile(v_src):
        raise FileNotFoundError(f"showcase video not found: {video_path!r}")
    v_dst = os.path.join(sh_dir, "demo.mp4")
    if os.path.abspath(v_src) != os.path.abspath(v_dst):
        shutil.copy2(v_src, v_dst)

    saved_pics = []
    if pictures:
        for idx, p_in in enumerate(pictures[:3], start=1):
            p_abs = os.path.abspath(p_in)
            if not os.path.isfile(p_abs):
                raise FileNotFoundError(f"showcase picture not found: {p_in!r}")
            ext = os.path.splitext(p_abs)[1].lower() or ".jpg"
            p_dst = os.path.join(sh_dir, f"pic_{idx}{ext}")
            shutil.copy2(p_abs, p_dst)
            saved_pics.append(p_dst)
    else:
        ffmpeg = C.find_ffmpeg()
        if not ffmpeg:
            raise RuntimeError("ffmpeg not found on PATH to extract showcase pictures")
        if at_times:
            ts_list = [float(x) for x in at_times[:3]]
        else:
            info = C.probe_media(v_dst)
            dur = max(1.0, float(info.get("duration") or 10.0))
            ts_list = [round(dur * f, 2) for f in (0.15, 0.50, 0.82)]
        for idx, ts in enumerate(ts_list, start=1):
            p_dst = os.path.join(sh_dir, f"pic_{idx}.jpg")
            cmd = [
                ffmpeg, "-y", "-v", "error",
                "-ss", f"{ts:.3f}", "-i", v_dst,
                "-frames:v", "1", "-q:v", "2", p_dst,
            ]
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            if r.returncode != 0 or not os.path.isfile(p_dst):
                raise RuntimeError(f"failed extracting showcase pic_{idx} at {ts}s: {r.stderr}")
            saved_pics.append(p_dst)

    # Refresh meta.json with showcase references
    meta_path = os.path.join(style_dir, "meta.json")
    cur = _read_json(meta_path) or {}
    parsed = _parse_style_meta(_slugify(slug), style_md)
    cur.update({
        "slug": parsed["slug"],
        "dimension": cur.get("dimension") or parsed["dimension"],
        "status": cur.get("status") or parsed["status"],
        "engine": cur.get("engine") or parsed["engine_note"],
        "showcase": _scan_showcase(style_dir),
        "updated_at": datetime.date.today().isoformat(),
    })
    _write_json(meta_path, cur)
    return {
        "slug": parsed["slug"],
        "showcase_dir": sh_dir,
        "video": v_dst,
        "pictures": saved_pics,
    }


def init_style(slug, *, dimension="", engine="threejs-webgl", from_study=None, study_dir=None, studio_root=None, force=False, status="candidate"):
    """Create an 11-section `STYLE.md` + `meta.json`, optionally under `2d/` or `3d/`."""
    clean = _slugify(slug)
    dim = (dimension or "").strip().lower()
    if dim and dim not in VALID_DIMS:
        raise ValueError(f"invalid dimension {dimension!r}; choose '2d' or '3d'")
    base_dir = os.path.join(styles_dir(studio_root), dim) if dim else styles_dir(studio_root)
    dst_dir = os.path.join(base_dir, clean)
    dst = os.path.join(dst_dir, "STYLE.md")
    if os.path.exists(dst) and not force:
        raise FileExistsError(f"style {clean!r} already exists at {dst} (pass --force to overwrite)")

    title = " ".join(w.capitalize() for w in clean.split("-"))
    aspect = "9:16"
    fps = 30
    wpm = "n/a"
    cuts_pm = "n/a"
    still_share = "n/a"
    moving_share = "n/a"
    lufs = "-14.0"
    sfx_pm = "n/a"
    palette_hex = ["#cdc6bc", "#769c46", "#6c655e", "#4c3b30"]
    domain_note = "topic-agnostic code-driven explainer"
    ref_line = f"Distilled via REVA Studio scaffold ({datetime.date.today().isoformat()})."

    if study_dir and os.path.isdir(study_dir):
        ms = _read_json(os.path.join(study_dir, "ref", "measure.json")) or {}
        td = _read_json(os.path.join(study_dir, "ref", "teardown.json")) or {}
        snd = _read_json(os.path.join(study_dir, "ref", "sound.json")) or {}
        rb = _read_json(os.path.join(study_dir, "research", "brief.json")) or {}

        video = td.get("video") or {}
        aspect = td.get("aspect_ratio") or ms.get("aspect_ratio") or aspect
        fps = video.get("fps") or fps
        cuts = ms.get("cuts") or {}
        cuts_pm = cuts.get("per_min", cuts_pm)
        motion = ms.get("motion") or {}
        still_share = motion.get("still_share", still_share)
        moving_share = motion.get("moving_share", moving_share)
        wpm = ms.get("wpm") or (ms.get("speech") or {}).get("wpm") or wpm
        lufs = snd.get("integrated_lufs") or lufs
        sfx_pm = snd.get("events_per_min", sfx_pm)

        pal = ms.get("palette") or {}
        colors = []
        for grp in ("main", "accents", "dominant", "all"):
            for item in pal.get(grp) or []:
                hx = item.get("hex") if isinstance(item, dict) else str(item)
                if hx and hx.startswith("#") and hx not in colors:
                    colors.append(hx)
        if colors:
            palette_hex = colors[:6]
        if rb.get("domain"):
            domain_note = rb.get("domain")
        src_name = from_study or os.path.basename(os.path.abspath(study_dir))
        ref_line = (
            f"Derived from REVA study `{src_name}` ({domain_note}) — "
            f"aspect {aspect}, {fps} fps, cuts/min={cuts_pm}, moving={moving_share}, WPM={wpm}."
        )

    pal_str = ", ".join(f"`{h}`" for h in palette_hex)
    content = f"""# {title} — Style Blueprint

> Custom REVA Studio style targeting `{engine}` ({ref_line}).

References (grammar only): {ref_line} Never copy existing channels, scripts, logos, or characters.

## 1. Essence, and what it is not

- **Core visual thesis:** Define the unmistakable lighting, proportion, and staging signature for `{clean}` across any topic in `{domain_note}`.
- **What it is not:** List the visual anti-patterns to avoid (e.g., flat toy clay, unmotivated static slides, clashing UI clutter).

## 2. Materials & rendering

- **Engine & preset:** `{engine}` via `RevaCanvas.boot({{ style: "{clean}" }})` (register via `RevaCanvas.registerStyle("{clean}", ...)`).
- **Lighting & post:** Measured backdrop/key rig calibrated from reference analysis; preserve clean contact AO and calibrated tone mapping.

## 3. Colour logic

- **Measured palette anchors:** {pal_str}.
- **Role separation:** Keep 80%+ pixels in calm world surfaces; reserve high-saturation semantic accents strictly for UI callouts or active mechanism highlights.

## 4. Type & subtitles

- **Framing & aspect:** `{aspect}` (`{fps} fps`). Keep chapter pills and short labels clear of the central hero zone.
- **Readability cadence:** Target voice pace ~`{wpm}` WPM; verify all on-screen labels with `python lab/kit/reva_render.py readcheck`.

## 5. Motion quality

- **Measured dynamics:** cuts/min `{cuts_pm}`, still share `{still_share}`, moving share `{moving_share}`.
- **Camera & causality:** Use smooth `RevaMotion.camTrack` monotonic splines and continuous physical cause-effect motion on every beat.

## 6. Camera grammar

| Move | What it expresses | Can serve |
|---|---|---|
| Elevated establishing orbit | Full spatial system context | Opening overview & numbered pins |
| Tight close-up oblique macro | Focus on critical joint / cause | Cold-open hook & mechanism proof |
| Orthogonal / section dive | Exact clearance & measurement | Dimension caliper specs |
| Calm payoff pull-back | Resolution & synthesis | Closing hero & checklist reveal |

## 7. Sound palette

- **Measured baseline:** ~`{lufs}` LUFS, SFX density `{sfx_pm}` events/min (`reva_sfx.py` driven by `window.EV`).
- **Audio layers:** Subtle ambient bed, material-matched foley, rhythmic musical pulse, and at least 2 intentional silences before key reveals.

## 8. Native moves

- **Signature Move 1:** Define this style's signature camera/cutaway/light transition.
- **Signature Move 2:** Define a causal failure-to-fix reveal native to this style.

## 9. Pitfalls of the medium

- Document geometric, lighting, or UI collision failures uncovered in `reva-code compare --crop` tests.
- Keep style-frame parity verified on a single side-by-side still before rendering full video.

## 10. Engine & kit primitives

- Runtime: `{engine}` + `lab/kit/threejs_assets.js` + `lab/kit/reva_motion.js`.
- Render & QA: `python lab/kit/reva_render.py` + `python lab/kit/reva_sfx.py`.

## 11. Variation space

Topic-agnostic across explainers and serialized storytelling. Vary act structure per `studio/DIRECTOR.md` (`TREATMENT.md`) while keeping materials and colour logic intact.
"""
    os.makedirs(dst_dir, exist_ok=True)
    with open(dst, "w", encoding="utf-8") as fp:
        fp.write(content)
    eff_dim = _infer_dimension(dim, engine, clean)
    _write_json(os.path.join(dst_dir, "meta.json"), {
        "slug": clean,
        "dimension": eff_dim,
        "status": status if status in VALID_STATUSES else "candidate",
        "status_note": "",
        "engine": engine,
        "showcase": {"pictures": [], "video": ""},
        "updated_at": datetime.date.today().isoformat(),
    })
    return _parse_style_meta(clean, dst, dim_hint=eff_dim)
