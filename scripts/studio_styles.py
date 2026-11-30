#!/usr/bin/env python3
"""Studio style blueprint management (`studio/styles/<slug>/STYLE.md`)."""
import datetime
import json
import os
import re

try:
    from . import _common as C
except ImportError:
    import _common as C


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


def _parse_style_meta(slug, path):
    title = slug
    essence = ""
    engine = ""
    with open(path, encoding="utf-8", errors="replace") as fp:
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
    return {
        "slug": slug,
        "title": title,
        "essence": essence,
        "engine_note": engine[:140],
        "path": path,
    }


def list_styles(studio_root=None):
    """List every visual style blueprint found under `studio/styles/*/STYLE.md`."""
    sdir = styles_dir(studio_root)
    if not os.path.isdir(sdir):
        return []
    rows = []
    for entry in sorted(os.listdir(sdir)):
        st_md = os.path.join(sdir, entry, "STYLE.md")
        if os.path.isfile(st_md):
            rows.append(_parse_style_meta(entry, st_md))
    return rows


def get_style_path(slug, studio_root=None):
    """Return path to `<studio>/styles/<slug>/STYLE.md` or raise if missing."""
    clean = _slugify(slug)
    p = os.path.join(styles_dir(studio_root), clean, "STYLE.md")
    if not os.path.isfile(p):
        raise FileNotFoundError(f"style not found: {clean!r} ({p})")
    return p


def read_style(slug, studio_root=None):
    """Read full STYLE.md markdown text for `slug`."""
    p = get_style_path(slug, studio_root=studio_root)
    with open(p, encoding="utf-8") as fp:
        return fp.read()


def init_style(slug, *, engine="threejs-webgl", from_study=None, study_dir=None, studio_root=None, force=False):
    """Create a 11-section `studio/styles/<slug>/STYLE.md`, pre-seeded from a studied reference video if given."""
    clean = _slugify(slug)
    dst_dir = os.path.join(styles_dir(studio_root), clean)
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
- **Lighting & post:** Measured backdrop/key rig calibrated from reference analysis; preserve 2x SSAA, Depth Contact AO, and sRGB tone mapping.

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

- Runtime: `lab/kit/threejs_canvas.js`, `lab/kit/threejs_pbr_materials.js`, `lab/kit/threejs_schematic.js`, `lab/kit/reva_motion.js`.
- Render & QA: `python lab/kit/reva_render.py` + `python lab/kit/reva_sfx.py`.

## 11. Variation space

Topic-agnostic across structural, mechanical, architectural, data, and educational explainers. Vary 6-act structure per `studio/DIRECTOR.md` (`TREATMENT.md`) while keeping materials and colour logic intact.
"""
    os.makedirs(dst_dir, exist_ok=True)
    with open(dst, "w", encoding="utf-8") as fp:
        fp.write(content)
    return _parse_style_meta(clean, dst)
