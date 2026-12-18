#!/usr/bin/env python3
"""Canonical REVA Style Profile Registry, Immutability Locks, Sandbox Forking & Project Lockfiles.

Single source of truth so style parameters (mix dB, ducking, allowed/forbidden assets,
canvas size, fps, voice, palette) live inside each style's `style.json` rather than
hard-coded inside shared scripts or global GEMINI.md rules.
"""
from __future__ import annotations

import copy
import datetime
import hashlib
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VALID_BUCKETS = ("2d", "3d", "sandbox")
LOCKED_KIT_EXTS = {".js", ".css", ".html", ".py", ".json", ".md"}

MEME_SFX_SAMPLES = frozenset({
    "vine_boom", "bruh", "crickets", "spongebob_fail", "taco_bell", "among_us_reveal",
    "windows_error", "windows_startup", "rubber_duck", "comic_boing", "undertaker_bell",
    "mission_failed", "wowwww", "yeet", "oof", "fbi_open_up", "no_god_please_no",
    "drum_roll", "heavenly_music", "fart_meme", "disappear_scream", "why_are_you_running",
    "hey_what_happened", "thats_pretty_good", "two_hours_later", "few_moments_later",
    "hello_there", "just_do_it", "who_are_you", "mario_kart_start",
})


def default_studio_root(studio_root: str | Path | None = None) -> Path:
    if studio_root:
        return Path(studio_root).resolve()
    env = os.environ.get("REVA_STUDIO_DIR")
    if env:
        return Path(env).resolve()
    return (ROOT / "studio").resolve()


def styles_root(studio_root: str | Path | None = None) -> Path:
    return default_studio_root(studio_root) / "styles"


def slugify(raw: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", (raw or "").strip().lower()).strip("-")
    if not slug or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", slug):
        raise ValueError(f"invalid style slug {raw!r}; use lowercase letters, digits, hyphens, dots")
    return slug


def _read_json(path: Path) -> dict[str, Any] | None:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8-sig"))
    return None


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def iter_style_dirs(studio_root: str | Path | None = None):
    """Yield `(slug, bucket, style_dir_path)` across `2d/`, `3d/`, `sandbox/`, and legacy flat folders."""
    sdir = styles_root(studio_root)
    if not sdir.is_dir():
        return
    seen: set[str] = set()
    for bucket in VALID_BUCKETS:
        bdir = sdir / bucket
        if not bdir.is_dir():
            continue
        for entry in sorted(bdir.iterdir(), key=lambda p: p.name):
            if not entry.is_dir():
                continue
            if (entry / "STYLE.md").is_file() or (entry / "style.json").is_file():
                if entry.name not in seen:
                    seen.add(entry.name)
                    yield entry.name, bucket, entry
    for entry in sorted(sdir.iterdir(), key=lambda p: p.name):
        if not entry.is_dir() or entry.name in VALID_BUCKETS:
            continue
        if (entry / "STYLE.md").is_file() or (entry / "style.json").is_file():
            if entry.name not in seen:
                seen.add(entry.name)
                yield entry.name, "", entry


def find_style_dir(style_id: str, studio_root: str | Path | None = None) -> Path:
    """Locate the directory for `style_id` across `2d/`, `3d/`, `sandbox/`, and flat `styles/`."""
    raw = (style_id or "").strip().replace("\\", "/")
    sdir = styles_root(studio_root)
    # Allow explicit bucket prefix like "2d/weird-protocol" or "sandbox/my-test"
    if "/" in raw:
        cand = (sdir / raw).resolve()
        if cand.is_dir() and ((cand / "STYLE.md").is_file() or (cand / "style.json").is_file()):
            return cand
    clean = slugify(raw.split("/")[-1])
    for bucket in ("2d", "3d", "sandbox", ""):
        cand = (sdir / bucket / clean) if bucket else (sdir / clean)
        if cand.is_dir() and ((cand / "STYLE.md").is_file() or (cand / "style.json").is_file()):
            return cand.resolve()
    raise FileNotFoundError(f"style not found: {style_id!r} under {sdir}")


def default_style_profile(
    slug: str,
    *,
    dimension: str = "2d",
    fmt: str = "long",
    engine: str = "hyperframes-2d",
    status: str = "candidate",
) -> dict[str, Any]:
    """Generate a clean baseline `style.json` template for any newly initialized style."""
    is_3d = dimension == "3d" or any(k in engine.lower() for k in ("threejs", "blender", "webgpu", "webgl"))
    is_short = fmt == "short"
    size = "1080x1920" if is_short else "1920x1080"
    fps = 30 if (is_3d or fmt == "documentary") else 24
    return {
        "schema": "reva-style-profile",
        "version": 1,
        "id": slug,
        "style_version": "1.0.0",
        "dimension": "3d" if is_3d else "2d",
        "format": fmt,
        "status": status,
        "locked": status == "approved",
        "display_name": " ".join(w.capitalize() for w in slug.replace("_", "-").split("-")),
        "description": f"Isolated REVA Studio style pack for {slug}.",
        "video": {
            "size": size,
            "fps": fps,
            "engine": engine,
            "primary_kit": [],
            "optional_modules": [],
            "palette": {
                "primary_bg": "#FFFFFF",
                "allowed_stages": [],
                "forbidden_bg": [],
            },
        },
        "audio": {
            "voice_id": "",
            "planning_wpm": 165 if is_short else (142 if fmt == "documentary" else 150),
            "allow_music": not is_short,
            "music_rel_db": -18.5,
            "sfx_rel_db": -16.0,
            "ducking": True,
            "ducking_db": -4.2,
            "lufs_target": -14.0 if is_3d else -18.5,
            "max_sfx_per_min": 50.0,
            "allow_meme_sfx": False,
            "min_meme_sfx_ratio": 0.0,
            "max_ui_click_ratio": 0.35,
            "require_silence_drops": False,
            "forbid_suno": True,
        },
        "boundaries": {
            "required_shared_files": [],
            "forbidden_shared_files": [],
            "forbidden_primary_scripts": [],
            "forbidden_asset_globs": [],
            "forbidden_html_patterns": [],
            "allowed_external_modules": [],
        },
        "reference_masters": [],
        "updated_at": datetime.date.today().isoformat(),
    }


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_style_json_bytes(style_json_path: Path) -> bytes:
    """Hash `style.json` ignoring volatile lock/timestamp bookkeeping so locking is idempotent."""
    obj = _read_json(style_json_path) or {}
    cleaned = copy.deepcopy(obj)
    cleaned.pop("lock", None)
    cleaned.pop("updated_at", None)
    return json.dumps(cleaned, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _locked_digest(path: Path, expected: str | None) -> str:
    """Preserve historic locks across Git CRLF/LF conversions without relocking content."""
    data = path.read_bytes()
    digest = _sha256_bytes(data)
    if expected and expected != digest and path.suffix.lower() in LOCKED_KIT_EXTS:
        lf = data.replace(b"\r\n", b"\n")
        if expected in (_sha256_bytes(lf), _sha256_bytes(lf.replace(b"\n", b"\r\n"))):
            return expected
    return digest


def compute_style_hashes(style_dir: str | Path, *, workspace_root: str | Path | None = None) -> dict[str, Any]:
    """Compute deterministic per-file and composite SHA-256 hashes for a style pack (including `locked_kit_files`)."""
    sdir = Path(style_dir).resolve()
    wroot = Path(workspace_root).resolve() if workspace_root else ROOT
    files: dict[str, str] = {}
    style_json = sdir / "style.json"
    prof_obj: dict[str, Any] = {}
    if style_json.is_file():
        files["style.json"] = _sha256_bytes(_canonical_style_json_bytes(style_json))
        prof_obj = _read_json(style_json) or {}
    approved = (prof_obj.get("lock") or {}).get("files", {})
    style_md = sdir / "STYLE.md"
    if style_md.is_file():
        files["STYLE.md"] = _locked_digest(style_md, approved.get("STYLE.md"))
    kit_dir = sdir / "kit"
    if kit_dir.is_dir():
        for p in sorted(kit_dir.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts:
                continue
            if p.suffix.lower() in LOCKED_KIT_EXTS:
                rel = p.relative_to(sdir).as_posix()
                files[rel] = _locked_digest(p, approved.get(rel))
    for rel_kit in prof_obj.get("locked_kit_files") or []:
        rel_norm = str(rel_kit).replace("\\", "/").lstrip("/")
        if not rel_norm:
            continue
        kpath = (wroot / rel_norm).resolve()
        if kpath.is_file():
            key = f"@root/{rel_norm}"
            files[key] = _locked_digest(kpath, approved.get(key))
        else:
            files[f"@root/{rel_norm}"] = "MISSING"
    composite_payload = json.dumps(files, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {
        "style_sha256": _sha256_bytes(composite_payload),
        "files": files,
    }


def list_locked_runtime_files(
    studio_root: str | Path | None = None,
    *,
    workspace_root: str | Path | None = None,
) -> dict[Path, str]:
    """Map every `locked_kit_files` absolute path owned by an approved/locked style to its style_id."""
    wroot = Path(workspace_root).resolve() if workspace_root else ROOT
    locked_map: dict[Path, str] = {}
    for slug, bucket, sdir in iter_style_dirs(studio_root=studio_root):
        if bucket == "sandbox":
            continue
        prof = _read_json(sdir / "style.json") or {}
        if not (prof.get("locked") or prof.get("status") == "approved"):
            continue
        sid = prof.get("id") or slug
        for rel_kit in prof.get("locked_kit_files") or []:
            rel_norm = str(rel_kit).replace("\\", "/").lstrip("/")
            if rel_norm:
                locked_map[(wroot / rel_norm).resolve()] = sid
    return locked_map


def style_family(style_id: str | None) -> str:
    """Group related formats of the same channel (e.g. weird-protocol Long & Short) while isolating distinct styles."""
    sid = (style_id or "").strip().lower()
    if not sid:
        return ""
    if sid in ("weird-protocol", "weird-protocol-shorts", "weird-protocol-finance-channel", "master-econ-fusion"):
        return "weird-protocol"
    return sid


def lock_style(style_dir: str | Path, *, note: str = "", workspace_root: str | Path | None = None) -> dict[str, Any]:
    """Freeze and hash-lock an approved style pack in `style.json` and `meta.json`."""
    sdir = Path(style_dir).resolve()
    sjson_path = sdir / "style.json"
    if not sjson_path.is_file():
        meta = _read_json(sdir / "meta.json") or {}
        profile = default_style_profile(
            sdir.name,
            dimension=meta.get("dimension") or "2d",
            engine=meta.get("engine") or "hyperframes-2d",
            status="approved",
        )
        _write_json(sjson_path, profile)
    profile = _read_json(sjson_path) or {}
    profile["status"] = "approved"
    profile["locked"] = True
    profile["updated_at"] = datetime.date.today().isoformat()
    # Write first without stale lock block, then compute canonical hashes
    profile.pop("lock", None)
    _write_json(sjson_path, profile)
    hashes = compute_style_hashes(sdir, workspace_root=workspace_root)
    profile["lock"] = {
        "locked_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "style_sha256": hashes["style_sha256"],
        "files": hashes["files"],
        "note": note,
    }
    _write_json(sjson_path, profile)

    meta_path = sdir / "meta.json"
    meta = _read_json(meta_path) or {}
    meta["status"] = "approved"
    meta["locked"] = True
    meta["style_sha256"] = hashes["style_sha256"]
    if note:
        meta["status_note"] = note
    meta["updated_at"] = datetime.date.today().isoformat()
    _write_json(meta_path, meta)
    return profile


def verify_style_lock(style_dir: str | Path, *, workspace_root: str | Path | None = None) -> dict[str, Any]:
    """Verify whether a locked style pack still matches its approved SHA-256 fingerprint."""
    sdir = Path(style_dir).resolve()
    sjson_path = sdir / "style.json"
    profile = _read_json(sjson_path)
    if not profile:
        return {"slug": sdir.name, "status": "MISSING_PROFILE", "ok": False, "drifted_files": []}
    is_locked = bool(profile.get("locked") or profile.get("status") == "approved")
    lock = profile.get("lock") or {}
    expected_files = lock.get("files") or {}
    expected_sha = lock.get("style_sha256") or ""
    actual = compute_style_hashes(sdir, workspace_root=workspace_root)
    if not is_locked:
        return {
            "slug": profile.get("id") or sdir.name,
            "status": "UNLOCKED",
            "ok": True,
            "style_sha256": actual["style_sha256"],
            "drifted_files": [],
        }
    if not expected_sha:
        return {
            "slug": profile.get("id") or sdir.name,
            "status": "UNHASHED_LOCK",
            "ok": False,
            "style_sha256": actual["style_sha256"],
            "drifted_files": ["(no lock hashes recorded — run `reva styles verify --relock` or `approve`)"],
        }
    drifted = []
    all_keys = sorted(set(expected_files.keys()) | set(actual["files"].keys()))
    for k in all_keys:
        if expected_files.get(k) != actual["files"].get(k):
            drifted.append(k)
    ok = (actual["style_sha256"] == expected_sha) and not drifted
    return {
        "slug": profile.get("id") or sdir.name,
        "status": "LOCKED_OK" if ok else "DRIFTED",
        "ok": ok,
        "expected_sha256": expected_sha,
        "style_sha256": actual["style_sha256"],
        "drifted_files": drifted,
    }


def load_style_profile(
    style_id: str,
    *,
    fmt: str | None = None,
    studio_root: str | Path | None = None,
    _depth: int = 0,
) -> dict[str, Any]:
    """Load a style's `style.json` with `formats` umbrella routing and `extends` inheritance."""
    if _depth > 5:
        raise ValueError(f"cyclic style inheritance detected while resolving {style_id!r}")
    sdir = find_style_dir(style_id, studio_root=studio_root)
    sjson_path = sdir / "style.json"
    if not sjson_path.is_file():
        meta = _read_json(sdir / "meta.json") or {}
        prof = default_style_profile(
            sdir.name,
            dimension=meta.get("dimension") or "2d",
            fmt=fmt or "long",
            engine=meta.get("engine") or "hyperframes-2d",
            status=meta.get("status") or "candidate",
        )
        prof["_dir"] = str(sdir)
        prof["_sha256"] = compute_style_hashes(sdir)["style_sha256"]
        return prof

    prof = _read_json(sjson_path) or {}
    # Umbrella routing (e.g. weird-protocol-finance-channel + format=short -> weird-protocol-shorts)
    fmt_map = prof.get("formats") or {}
    if fmt and fmt.lower() in fmt_map:
        routed = fmt_map[fmt.lower()]
        if routed and routed != prof.get("id"):
            return load_style_profile(routed, fmt=fmt, studio_root=studio_root, _depth=_depth + 1)

    parent_id = prof.get("extends")
    if parent_id:
        parent = load_style_profile(parent_id, fmt=None, studio_root=studio_root, _depth=_depth + 1)
        parent.pop("_dir", None)
        parent.pop("_sha256", None)
        parent.pop("lock", None)
        merged = _deep_merge(parent, prof)
    else:
        merged = copy.deepcopy(prof)

    merged["_dir"] = str(sdir)
    merged["_sha256"] = (prof.get("lock") or {}).get("style_sha256") or compute_style_hashes(sdir)["style_sha256"]
    return merged


def fork_style(
    src_slug: str,
    new_slug: str,
    *,
    note: str = "",
    studio_root: str | Path | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Fork any existing style safely into `studio/styles/sandbox/<new_slug>/` without touching the original."""
    src_dir = find_style_dir(src_slug, studio_root=studio_root)
    clean_new = slugify(new_slug)
    dst_dir = styles_root(studio_root) / "sandbox" / clean_new
    if dst_dir.exists() and not force:
        raise FileExistsError(f"sandbox style {clean_new!r} already exists at {dst_dir} (pass --force to overwrite)")
    if dst_dir.exists():
        shutil.rmtree(dst_dir)

    shutil.copytree(src_dir, dst_dir, ignore=shutil.ignore_patterns("showcase", "__pycache__"))
    src_prof = load_style_profile(src_slug, studio_root=studio_root)
    src_sha = src_prof.get("_sha256") or ""

    sjson_path = dst_dir / "style.json"
    prof = _read_json(sjson_path) or default_style_profile(clean_new)
    prof["id"] = clean_new
    prof["status"] = "candidate"
    prof["locked"] = False
    prof["forked_from"] = {
        "style_id": src_prof.get("id") or src_dir.name,
        "style_version": src_prof.get("style_version") or "1.0.0",
        "style_sha256": src_sha,
        "forked_at": datetime.date.today().isoformat(),
        "note": note,
    }
    prof.pop("lock", None)
    prof["updated_at"] = datetime.date.today().isoformat()
    _write_json(sjson_path, prof)

    meta_path = dst_dir / "meta.json"
    meta = _read_json(meta_path) or {}
    meta.update({
        "slug": clean_new,
        "dimension": prof.get("dimension") or meta.get("dimension") or "2d",
        "status": "candidate",
        "locked": False,
        "forked_from": prof["forked_from"]["style_id"],
        "status_note": note or f"Sandbox fork of {prof['forked_from']['style_id']} — safe to experiment.",
        "showcase": {"pictures": [], "video": ""},
        "updated_at": datetime.date.today().isoformat(),
    })
    meta.pop("style_sha256", None)
    _write_json(meta_path, meta)
    return {"slug": clean_new, "dir": str(dst_dir), "forked_from": prof["forked_from"]["style_id"]}


def promote_sandbox_style(
    slug: str,
    *,
    dimension: str = "",
    studio_root: str | Path | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Promote an isolated sandbox style into `studio/styles/<2d|3d>/<slug>/` (still candidate until approved)."""
    clean = slugify(slug)
    src_dir = styles_root(studio_root) / "sandbox" / clean
    if not src_dir.is_dir():
        raise FileNotFoundError(f"sandbox style not found: {src_dir}")
    prof = _read_json(src_dir / "style.json") or {}
    dim = (dimension or prof.get("dimension") or "2d").strip().lower()
    if dim not in ("2d", "3d"):
        raise ValueError(f"invalid promotion dimension {dim!r}; choose '2d' or '3d'")
    dst_dir = styles_root(studio_root) / dim / clean
    if dst_dir.exists():
        dst_prof = _read_json(dst_dir / "style.json") or {}
        if dst_prof.get("locked") or dst_prof.get("status") == "approved":
            raise PermissionError(
                f"Cannot overwrite APPROVED locked style {clean!r} at {dst_dir}. "
                "Promote under a new versioned slug (e.g. <slug>-v2) instead."
            )
        if not force:
            raise FileExistsError(f"style already exists at {dst_dir} (pass --force to replace unlocked candidate)")
        shutil.rmtree(dst_dir)
    dst_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src_dir), str(dst_dir))
    if prof:
        prof["dimension"] = dim
        prof["updated_at"] = datetime.date.today().isoformat()
        _write_json(dst_dir / "style.json", prof)
    meta_path = dst_dir / "meta.json"
    meta = _read_json(meta_path) or {}
    meta["dimension"] = dim
    meta["updated_at"] = datetime.date.today().isoformat()
    _write_json(meta_path, meta)
    return {"slug": clean, "dimension": dim, "dir": str(dst_dir)}


# ---------------------------------------------------------------------------
# Project Lockfiles (`projects/<slug>/project.json`)
# ---------------------------------------------------------------------------

def read_project_lock(proj_dir: str | Path) -> dict[str, Any] | None:
    p = Path(proj_dir) / "project.json"
    return _read_json(p)


def write_project_lock(
    proj_dir: str | Path,
    style_id: str,
    *,
    fmt: str | None = None,
    overrides: dict[str, Any] | None = None,
    status: str = "active",
    studio_root: str | Path | None = None,
) -> dict[str, Any]:
    """Create or update `projects/<slug>/project.json` pinning this project to one exact style."""
    proj = Path(proj_dir).resolve()
    proj.mkdir(parents=True, exist_ok=True)
    prof = load_style_profile(style_id, fmt=fmt, studio_root=studio_root)
    existing = read_project_lock(proj) or {}
    eff_fmt = fmt or prof.get("format") or existing.get("format") or "long"
    lock = {
        "schema": "reva-project-lock",
        "version": 1,
        "slug": proj.name,
        "style_id": prof.get("id") or style_id,
        "style_version": prof.get("style_version") or "1.0.0",
        "style_sha256": prof.get("_sha256") or "",
        "dimension": prof.get("dimension") or "2d",
        "format": eff_fmt,
        "status": status if status in ("active", "finished") else "active",
        "overrides": overrides if overrides is not None else (existing.get("overrides") or {}),
        "created_at": existing.get("created_at") or datetime.date.today().isoformat(),
        "updated_at": datetime.date.today().isoformat(),
    }
    _write_json(proj / "project.json", lock)
    return lock


def set_project_status(proj_dir: str | Path, status: str) -> dict[str, Any]:
    if status not in ("active", "finished"):
        raise ValueError(f"invalid project status {status!r}; choose 'active' or 'finished'")
    proj = Path(proj_dir).resolve()
    lock = read_project_lock(proj)
    if not lock:
        raise FileNotFoundError(f"Missing project.json in {proj}; run `reva project lock {proj} --style <id>` first.")
    lock["status"] = status
    lock["updated_at"] = datetime.date.today().isoformat()
    _write_json(proj / "project.json", lock)
    return lock


def infer_style_for_project(proj_dir: str | Path, explicit_fmt: str | None = None) -> tuple[str, str]:
    """Legacy fallback inference ONLY when a project does not yet have `project.json`."""
    proj = Path(proj_dir)
    slug = proj.name.lower()
    if "stickman" in slug:
        return "stickman-finance-2d", "documentary"
    if "crayon" in slug:
        return "crayon-capital", "documentary"
    if slug.startswith("short-") or "short" in slug or explicit_fmt == "short":
        return "weird-protocol-shorts", "short"
    treat = proj / "TREATMENT.md"
    if treat.is_file():
        head = treat.read_text(encoding="utf-8", errors="replace")[:1800]
        if "stickman-finance-2d" in head:
            return "stickman-finance-2d", "documentary"
        if "crayon-capital" in head:
            return "crayon-capital", "documentary"
        if "blender-webgpu-25d" in head or "blender-threejs-25d" in head:
            return "blender-webgpu-25d", "3d-short"
        if "1080×1920" in head or "1080x1920" in head or "9:16" in head:
            return "weird-protocol-shorts", "short"
    if explicit_fmt == "documentary":
        return "stickman-finance-2d", "documentary"
    return "weird-protocol", "long"


def resolve_project_style(
    proj_dir: str | Path,
    *,
    explicit_style: str | None = None,
    explicit_fmt: str | None = None,
    studio_root: str | Path | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any], str]:
    """Resolve `(project_lock, merged_style_profile, source_label)` for any project directory."""
    proj = Path(proj_dir).resolve()
    lock = read_project_lock(proj)
    fmt = explicit_fmt if explicit_fmt and explicit_fmt != "auto" else None
    if explicit_style:
        prof = load_style_profile(explicit_style, fmt=fmt, studio_root=studio_root)
        src = f"cli:{prof.get('id')}"
    elif lock and lock.get("style_id"):
        eff_fmt = fmt or lock.get("format")
        prof = load_style_profile(lock["style_id"], fmt=eff_fmt, studio_root=studio_root)
        if lock.get("overrides"):
            prof = _deep_merge(prof, lock["overrides"])
        src = f"project.json:{prof.get('id')}"
    else:
        inferred_id, inferred_fmt = infer_style_for_project(proj, explicit_fmt=fmt)
        prof = load_style_profile(inferred_id, fmt=fmt or inferred_fmt, studio_root=studio_root)
        src = f"inferred:{prof.get('id')}"
    return lock, prof, src
