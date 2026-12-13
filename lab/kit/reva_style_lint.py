#!/usr/bin/env python3
"""reva_style_lint.py — Automated Style Boundary & Cross-Contamination Gate for REVA.

Detects when a newly learned style, wrong format kit, forbidden sprite/plate,
forbidden music bed, or leaked meme SFX contaminates a project pinned to another style.

Usage:
  python lab/kit/reva_style_lint.py projects/<slug> [--style <id>] [--strict]
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path
from typing import Any

KIT_DIR = Path(__file__).resolve().parent
ROOT = KIT_DIR.parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import style_registry as SR  # noqa: E402

try:
    import numpy as np
    from PIL import Image, ImageDraw
    import reva_visual_lint
    _HAS_PIL = True
except Exception:
    _HAS_PIL = False


def _find_showcase_images(style_dir: Path | None) -> list[Path]:
    if not style_dir:
        return []
    sh = style_dir / "showcase"
    if not sh.is_dir():
        return []
    preferred = [p for p in sorted(sh.iterdir()) if p.is_file() and re.match(r"^pic_[1-3]\.(jpg|jpeg|png|webp)$", p.name, re.I)]
    if preferred:
        return preferred[:3]
    fallback = [p for p in sorted(sh.iterdir()) if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and "montage" not in p.name.lower()]
    return fallback[:3]


def _find_episode_sheet(proj: Path) -> Path | None:
    cands = [proj / "qc" / "qc_sheet.jpg"]
    if (proj / "out").is_dir():
        cands.extend(sorted((proj / "out").glob("*montage*.jpg"), reverse=True))
    return next((p for p in cands if p.is_file()), None)


def _image_stats(imgs: list["Image.Image"]) -> dict[str, float]:
    lumas, warms, whites, darks = [], [], [], []
    for im in imgs:
        small = im.convert("RGB").resize((160, 90))
        arr = np.asarray(small, dtype=np.float32)
        r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
        luma = 0.299 * r + 0.587 * g + 0.114 * b
        lumas.append(float(np.mean(luma)))
        warms.append(float(np.mean(r - b)))
        whites.append(float(np.mean((r >= 240) & (g >= 240) & (b >= 240))))
        darks.append(float(np.mean(luma < 45)))
    return {
        "mean_luma": round(sum(lumas) / max(1, len(lumas)), 1),
        "warmth_r_minus_b": round(sum(warms) / max(1, len(warms)), 1),
        "white_share": round(sum(whites) / max(1, len(whites)), 3),
        "dark_share": round(sum(darks) / max(1, len(darks)), 3),
    }


def _build_parity_sheet(
    ref_imgs: list["Image.Image"],
    ep_imgs: list["Image.Image"],
    style_id: str,
    proj_name: str,
    out_path: Path,
) -> Path:
    tile_w, tile_h = 420, 236
    pad, hdr = 14, 34
    cols = max(1, min(3, max(len(ref_imgs), len(ep_imgs))))
    w = pad + cols * (tile_w + pad)
    h = pad + (hdr + tile_h + pad) * 2
    canvas = Image.new("RGB", (w, h), (24, 26, 30))
    draw = ImageDraw.Draw(canvas)

    rows = [
        (f"GOLDEN STYLE BASELINE: {style_id}", ref_imgs[:3], (44, 130, 92)),
        (f"THIS EPISODE: {proj_name}", ep_imgs[:3], (58, 102, 168)),
    ]
    for r_idx, (label, imgs, badge_col) in enumerate(rows):
        y0 = pad + r_idx * (hdr + tile_h + pad)
        draw.rectangle([pad, y0, w - pad, y0 + hdr - 4], fill=badge_col)
        draw.text((pad + 10, y0 + 8), label, fill=(255, 255, 255))
        for c_idx, im in enumerate(imgs):
            x0 = pad + c_idx * (tile_w + pad)
            y_img = y0 + hdr
            thumb = im.convert("RGB").copy()
            thumb.thumbnail((tile_w, tile_h))
            ox = x0 + (tile_w - thumb.width) // 2
            oy = y_img + (tile_h - thumb.height) // 2
            draw.rectangle([x0, y_img, x0 + tile_w, y_img + tile_h], fill=(14, 15, 18))
            canvas.paste(thumb, (ox, oy))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=88)
    return out_path


def evaluate_visual_parity(
    proj: Path,
    style_dir: Path | None,
    profile: dict[str, Any],
    issues: list[dict[str, str]],
) -> dict[str, Any]:
    """Compare episode qc_sheet frames against the pinned style's golden showcase images."""
    if not _HAS_PIL:
        return {"status": "SKIPPED", "reason": "PIL/numpy unavailable"}
    ref_paths = _find_showcase_images(style_dir)
    ep_sheet = _find_episode_sheet(proj)
    if not ref_paths or not ep_sheet:
        return {"status": "SKIPPED", "reason": "Missing golden showcase pictures or episode qc_sheet"}

    ref_imgs = [Image.open(p).convert("RGB") for p in ref_paths]
    raw_sliced = reva_visual_lint.slice_contact_sheet(ep_sheet)
    sliced = [item[1] if isinstance(item, tuple) else item for item in raw_sliced]
    if len(sliced) >= 3:
        idxs = [0, len(sliced) // 2, len(sliced) - 1]
        ep_imgs = [sliced[i] for i in idxs]
    elif sliced:
        ep_imgs = sliced[:3]
    else:
        ep_imgs = [Image.open(ep_sheet).convert("RGB")]

    ref_stats = _image_stats(ref_imgs)
    ep_stats = _image_stats(ep_imgs)
    sheet_path = _build_parity_sheet(
        ref_imgs, ep_imgs, profile.get("id") or "style", proj.name,
        proj / "qc" / "style_parity_sheet.jpg",
    )

    palette = ((profile.get("video") or {}).get("palette") or {})
    primary_bg = str(palette.get("primary_bg") or "").upper()
    allowed_stages = [str(x).upper() for x in (palette.get("allowed_stages") or [])]

    if primary_bg == "#FFFFFF" and allowed_stages == ["#FFFFFF"]:
        if ref_stats["white_share"] >= 0.45 and ep_stats["white_share"] < 0.30:
            issues.append({
                "code": "VISUAL_DRIFT_NON_WHITE_CANVAS",
                "severity": "WARN",
                "msg": f"Pure-white style '{profile.get('id')}' episode white_share={ep_stats['white_share']:.0%} drifted far below golden baseline ({ref_stats['white_share']:.0%}). Inspect qc/style_parity_sheet.jpg.",
            })
    elif primary_bg == "#F3EDE1":
        if ep_stats["white_share"] > 0.65 and ep_stats["warmth_r_minus_b"] < 2.0:
            issues.append({
                "code": "VISUAL_DRIFT_STARK_WHITE",
                "severity": "WARN",
                "msg": f"Warm parchment style '{profile.get('id')}' episode looks stark cold white (white_share={ep_stats['white_share']:.0%}, warmth={ep_stats['warmth_r_minus_b']}). Inspect qc/style_parity_sheet.jpg.",
            })
    if abs(ep_stats["mean_luma"] - ref_stats["mean_luma"]) > 75.0 and abs(ep_stats["dark_share"] - ref_stats["dark_share"]) > 0.40:
        issues.append({
            "code": "VISUAL_DRIFT_LUMINANCE_SHIFT",
            "severity": "WARN",
            "msg": f"Episode brightness/dark balance (luma={ep_stats['mean_luma']}, dark={ep_stats['dark_share']:.0%}) shifted strongly vs golden style (luma={ref_stats['mean_luma']}, dark={ref_stats['dark_share']:.0%}). Inspect qc/style_parity_sheet.jpg.",
        })

    return {
        "status": "CHECKED",
        "parity_sheet": "qc/style_parity_sheet.jpg",
        "golden_sources": [p.name for p in ref_paths],
        "episode_source": ep_sheet.relative_to(proj).as_posix(),
        "golden_stats": ref_stats,
        "episode_stats": ep_stats,
    }


def _scene_html_files(proj: Path) -> list[Path]:
    """Return active scene HTML files (excluding starters, previews, thumbnails, and backups)."""
    out = []
    for p in sorted(proj.glob("*.html")):
        low = p.name.lower()
        if low.startswith(("thumb", "preview")) or "starter" in low or low.endswith("_prev.html"):
            continue
        out.append(p)
    return out


def _collect_relative_files(base: Path) -> list[str]:
    if not base.is_dir():
        return []
    return [
        p.relative_to(base).as_posix()
        for p in sorted(base.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    ]


def analyze_project_style(
    proj_dir: str | Path,
    *,
    explicit_style: str | None = None,
    explicit_fmt: str | None = None,
    studio_root: str | Path | None = None,
) -> dict[str, Any]:
    proj = Path(proj_dir).resolve()
    issues: list[dict[str, str]] = []

    lock, profile, source = SR.resolve_project_style(
        proj,
        explicit_style=explicit_style,
        explicit_fmt=explicit_fmt,
        studio_root=studio_root,
    )
    style_id = profile.get("id") or "unknown"
    style_dir = Path(profile["_dir"]) if profile.get("_dir") else None
    boundaries = profile.get("boundaries") or {}
    audio_cfg = profile.get("audio") or {}
    video_cfg = profile.get("video") or {}

    if not lock:
        issues.append({
            "code": "MISSING_PROJECT_LOCK",
            "severity": "WARN",
            "msg": f"No project.json found (inferred '{style_id}'). Pin explicitly via `python reva.py project lock {proj.name} --style {style_id}`.",
        })
    else:
        if style_dir and (profile.get("locked") or profile.get("status") == "approved"):
            chk = SR.verify_style_lock(style_dir)
            if not chk["ok"]:
                issues.append({
                    "code": "APPROVED_STYLE_DRIFT",
                    "severity": "FAIL",
                    "msg": f"Approved style '{style_id}' has unapproved modifications in: {', '.join(chk['drifted_files'])}. Fork to sandbox instead of mutating approved styles.",
                })
        pinned_sha = lock.get("style_sha256") or ""
        live_sha = profile.get("_sha256") or ""
        if pinned_sha and live_sha and pinned_sha != live_sha:
            issues.append({
                "code": "STYLE_VERSION_DRIFT",
                "severity": "WARN",
                "msg": f"Project pinned style SHA {pinned_sha[:10]} differs from current '{style_id}' SHA {live_sha[:10]}.",
            })

    # 1. Shared kit file boundaries
    shared_dir = proj / "shared"
    shared_names = {p.name.lower() for p in shared_dir.iterdir() if p.is_file()} if shared_dir.is_dir() else set()
    for bad in boundaries.get("forbidden_shared_files") or []:
        if bad.lower() in shared_names:
            issues.append({
                "code": "FORBIDDEN_SHARED_FILE",
                "severity": "FAIL",
                "msg": f"shared/{bad} belongs to another style and is forbidden in '{style_id}'.",
            })

    # 2. Asset glob boundaries (sprites, room plates, etc.)
    asset_rels = (
        [f"assets/{r}" for r in _collect_relative_files(proj / "assets")]
        + [f"shared/{r}" for r in _collect_relative_files(shared_dir)]
    )
    for pat in boundaries.get("forbidden_asset_globs") or []:
        hits = [r for r in asset_rels if fnmatch.fnmatch(Path(r).name.lower(), pat.lower()) or fnmatch.fnmatch(r.lower(), pat.lower())]
        if hits:
            sample_hits = ", ".join(hits[:4])
            extra = f" (+{len(hits) - 4} more)" if len(hits) > 4 else ""
            issues.append({
                "code": "FORBIDDEN_STYLE_ASSET",
                "severity": "FAIL",
                "msg": f"Cross-style asset leak matching '{pat}' in '{style_id}': {sample_hits}{extra}",
            })

    # 3. Active HTML scene engine & pattern boundaries
    html_files = _scene_html_files(proj)
    primary_kit = [k.lower() for k in (video_cfg.get("primary_kit") or [])]
    forbidden_primary = [k.lower() for k in (boundaries.get("forbidden_primary_scripts") or [])]
    forbidden_patterns = boundaries.get("forbidden_html_patterns") or []
    forbidden_bgs = [c.lower() for c in ((video_cfg.get("palette") or {}).get("forbidden_bg") or [])]

    for hf in html_files:
        txt = hf.read_text(encoding="utf-8", errors="replace")
        low = txt.lower()
        for pat in forbidden_patterns:
            if re.search(pat, txt):
                issues.append({
                    "code": "FORBIDDEN_ENGINE_PATTERN",
                    "severity": "FAIL",
                    "msg": f"{hf.name} contains forbidden cross-style pattern /{pat}/ for style '{style_id}'.",
                })
        has_primary = all(k in low for k in primary_kit) if primary_kit else True
        for fscript in forbidden_primary:
            if fscript in low:
                if not has_primary:
                    issues.append({
                        "code": "WRONG_PRIMARY_ENGINE",
                        "severity": "FAIL",
                        "msg": f"{hf.name} imports '{fscript}' without required primary kit {primary_kit} for '{style_id}'.",
                    })
                else:
                    issues.append({
                        "code": "MIXED_KIT_IMPORT",
                        "severity": "WARN",
                        "msg": f"{hf.name} imports secondary kit '{fscript}' inside '{style_id}'; verify it is not replacing the primary engine.",
                    })
        for bg in forbidden_bgs:
            # Flag explicit body/stage/canvas background fills matching a forbidden palette hex
            bg_re = re.compile(
                rf"(?:body\s*\{{[^}}]{{0,240}}background(?:-color)?\s*:\s*{re.escape(bg)}|fillStyle\s*=\s*['\"]{re.escape(bg)}['\"])",
                re.IGNORECASE | re.DOTALL,
            )
            if bg_re.search(txt):
                issues.append({
                    "code": "PALETTE_LEAK",
                    "severity": "WARN",
                    "msg": f"{hf.name} uses background '{bg}', which is forbidden in '{style_id}' palette.",
                })

    # 4. Audio boundary checks (music, meme SFX, Suno ban)
    aud_dir = proj / "audio"
    music_cues = aud_dir / "master_music_cues.json"
    music_wav = aud_dir / "master_music.wav"
    music_dir = aud_dir / "music"
    music_files = [p for p in music_dir.iterdir() if p.is_file() and p.suffix.lower() in (".wav", ".mp3", ".ogg", ".flac")] if music_dir.is_dir() else []

    if audio_cfg.get("allow_music") is False:
        if music_cues.is_file() or music_wav.is_file() or music_files:
            issues.append({
                "code": "MUSIC_FORBIDDEN_IN_STYLE",
                "severity": "FAIL",
                "msg": f"Style '{style_id}' strictly forbids music (allow_music=false), but music assets/cues exist in audio/.",
            })

    if audio_cfg.get("forbid_suno", True) and music_cues.is_file():
        cues_txt = music_cues.read_text(encoding="utf-8", errors="replace").lower()
        if "suno" in cues_txt:
            issues.append({
                "code": "FORBIDDEN_SUNO_SOURCE",
                "severity": "FAIL",
                "msg": "master_music_cues.json references Suno, which is strictly forbidden in REVA.",
            })

    ev_path = aud_dir / "master_events.json"
    sfx_summary: dict[str, Any] = {}
    if ev_path.is_file():
        try:
            ev_obj = json.loads(ev_path.read_text(encoding="utf-8-sig"))
            evs = (ev_obj.get("ev") or ev_obj.get("events") or []) if isinstance(ev_obj, dict) else ev_obj
            samples = [str(e.get("sample") or e.get("sfx") or e.get("type") or "").strip().lower() for e in evs if isinstance(e, dict)]
            total = len(samples)
            meme_hits = [s for s in samples if s in SR.MEME_SFX_SAMPLES]
            click_hits = [s for s in samples if s in ("ui_click", "mouse_click")]
            sfx_summary = {
                "total": total,
                "meme_count": len(meme_hits),
                "meme_ratio": round(len(meme_hits) / total, 3) if total else 0.0,
                "ui_click_ratio": round(len(click_hits) / total, 3) if total else 0.0,
            }
            if audio_cfg.get("allow_meme_sfx") is False and meme_hits:
                uniq = sorted(set(meme_hits))[:6]
                issues.append({
                    "code": "MEME_SFX_FORBIDDEN_IN_STYLE",
                    "severity": "FAIL",
                    "msg": f"Style '{style_id}' forbids meme SFX (allow_meme_sfx=false), but found {len(meme_hits)} hit(s): {', '.join(uniq)}.",
                })
            elif audio_cfg.get("allow_meme_sfx") is True and total >= 20:
                max_click = float(audio_cfg.get("max_ui_click_ratio", 0.25))
                min_meme = float(audio_cfg.get("min_meme_sfx_ratio", 0.0))
                if sfx_summary["ui_click_ratio"] > max_click:
                    issues.append({
                        "code": "HIGH_UI_CLICK_FILLER",
                        "severity": "WARN",
                        "msg": f"ui_click/mouse_click ratio {sfx_summary['ui_click_ratio']:.0%} exceeds style cap {max_click:.0%}.",
                    })
                if min_meme > 0 and sfx_summary["meme_ratio"] < min_meme:
                    issues.append({
                        "code": "LOW_MEME_SFX_RATIO",
                        "severity": "WARN",
                        "msg": f"Meme/comedy SFX ratio {sfx_summary['meme_ratio']:.0%} is below style target {min_meme:.0%}.",
                    })
        except Exception as exc:
            issues.append({"code": "INVALID_EVENTS_JSON", "severity": "WARN", "msg": f"Could not parse master_events.json: {exc}"})

    # 5. Golden-Showcase Visual Parity Strip & Luminance/Warmth Drift Check
    visual_parity = evaluate_visual_parity(proj, style_dir, profile, issues)

    has_fail = any(i["severity"] == "FAIL" for i in issues)
    has_warn = any(i["severity"] == "WARN" for i in issues)
    status = "FAIL" if has_fail else ("WARN" if has_warn else "PASS")
    return {
        "status": status,
        "project": proj.name,
        "project_status": (lock or {}).get("status", "unlocked"),
        "style_id": style_id,
        "style_version": profile.get("style_version") or "1.0.0",
        "format": profile.get("format") or (lock or {}).get("format") or "long",
        "source": source,
        "html_checked": [h.name for h in html_files],
        "sfx_summary": sfx_summary,
        "visual_parity": visual_parity,
        "issues": issues,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="REVA Style Boundary & Cross-Contamination Linter")
    ap.add_argument("project_dir", help="Project folder (e.g. projects/my-episode)")
    ap.add_argument("--style", default=None, help="Optional style ID override")
    ap.add_argument("--format", default=None, help="Optional format override (long|short|documentary)")
    ap.add_argument("--out", default="", help="Optional JSON report path (default: <project>/qc/style_lint.json)")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as FAIL")
    args = ap.parse_args(argv)

    proj = Path(args.project_dir).resolve()
    rep = analyze_project_style(proj, explicit_style=args.style, explicit_fmt=args.format)
    out = Path(args.out) if args.out else (proj / "qc" / "style_lint.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")

    print(f"=== STYLE BOUNDARY LINT ({rep['status']}) — {rep['project']} [{rep['style_id']} v{rep['style_version']}] ===")
    print(f"  source={rep['source']} | project_status={rep['project_status']} | htmls={len(rep['html_checked'])}")
    if not rep["issues"]:
        print("  OK — zero style cross-contamination detected.")
    for i in rep["issues"]:
        print(f"  [{i['severity']}] {i['code']}: {i['msg']}")

    if rep["status"] == "FAIL" or (args.strict and rep["status"] == "WARN"):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
