#!/usr/bin/env python3
"""REVA PreToolUse Style-Isolation & Active-Focus Guard Hook.

Enforces two layers of protection:
  A) Active Focus Read/Write Tunnel (`.agents/focus.json`, set via `python reva.py focus <style>`):
     When focus is active, blocks `read_file`, `edit_file`, and `write_file` on:
       - Any OTHER style folder under `studio/styles/` (and the all-styles `studio/MY-STYLES.md`)
       - Any OTHER style's exclusive skill (`skills/<other-style>/` or plugin copy)
       - Any project whose `project.json` belongs to a different style family
     Universal skills (maps, charts, tts, qa, lab, browse) remain accessible.

  B) Write Protection (always active on `edit_file` / `write_file`):
       1. Direct edits to `~/.gemini/config/plugins/reva/skills/` (enforces workspace single source of truth)
       2. Direct edits to any APPROVED / locked style pack under `studio/styles/` (outside `sandbox/`)
       3. Direct edits to shared runtime kit files listed in an approved style's `locked_kit_files`
       4. Direct edits to source files inside any finished project (`status == "finished"` in `project.json`)
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN_SKILLS_DIR = (Path.home() / ".gemini" / "config" / "plugins" / "reva" / "skills").resolve()
FINISHED_ALLOWED_SUBDIRS = {"qc", "out"}

STYLE_EXCLUSIVE_SKILLS = {
    "weird-protocol-finance-channel": "weird-protocol",
    "stickman-finance-2d": "stickman-finance-2d",
    "blender-threejs-25d": "blender-webgpu-25d",
    "cozy-3d-explainer": "simple-realistic",
}


def _style_family(style_id: str | None) -> str:
    sid = (style_id or "").strip().lower()
    if not sid:
        return ""
    if sid in ("weird-protocol", "weird-protocol-shorts", "weird-protocol-finance-channel", "master-econ-fusion"):
        return "weird-protocol"
    return sid


def _is_under(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _read_json(path: Path) -> dict:
    try:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        pass
    return {}


def _check_active_focus(
    p: Path,
    *,
    root: Path,
    styles_dir: Path,
    sandbox_dir: Path,
    projects_dir: Path,
    pl_skills: Path,
    focus: dict,
) -> dict | None:
    fid = str(focus.get("style_id") or "").strip()
    if not fid:
        return None
    ffam = str(focus.get("style_family") or _style_family(fid))
    allowed_slugs = {str(x).lower() for x in (focus.get("allowed_style_slugs") or [])} | {fid.lower()}

    # 1. Block the all-styles overview doc while focused on one style
    if p == (root / "studio" / "MY-STYLES.md").resolve():
        return {
            "decision": "deny",
            "reason": (
                f"Blocked by REVA Active Focus ('{fid}'): do not read the all-styles catalog `studio/MY-STYLES.md` "
                f"while focused on '{fid}'. Run `python reva.py styles inspect {fid}` instead, or run "
                f"`python reva.py focus off` only if the user explicitly asks to see all styles."
            ),
        }

    # 2. Block reading/editing other style folders under studio/styles/
    if _is_under(p, styles_dir):
        rel_parts = p.relative_to(styles_dir).parts
        if rel_parts:
            if rel_parts[0].lower() in ("2d", "3d", "sandbox"):
                target_slug = rel_parts[1].lower() if len(rel_parts) >= 2 else ""
                bucket = rel_parts[0].lower()
            else:
                target_slug = rel_parts[0].lower()
                bucket = ""
            if target_slug:
                allowed = target_slug in allowed_slugs or _style_family(target_slug) == ffam
                if not allowed and bucket == "sandbox":
                    sb_prof = _read_json(sandbox_dir / target_slug / "style.json")
                    forked = (sb_prof.get("forked_from") or {}).get("style_id") or ""
                    if _style_family(forked) == ffam:
                        allowed = True
                if not allowed:
                    return {
                        "decision": "deny",
                        "reason": (
                            f"Blocked by REVA Active Focus ('{fid}'): do not browse or touch another style ('{target_slug}') "
                            f"while focused on '{fid}'. Use `python reva.py styles inspect {fid}` instead, or run "
                            f"`python reva.py focus off` only if the user explicitly asks to switch/compare styles."
                        ),
                    }

    # 3. Block reading/editing another style's exclusive SKILL.md (workspace or plugin)
    ws_skills = (root / "skills").resolve()
    for sroot in (ws_skills, pl_skills):
        if _is_under(p, sroot):
            sparts = p.relative_to(sroot).parts
            if sparts:
                sk = sparts[0].lower()
                sk_fam = STYLE_EXCLUSIVE_SKILLS.get(sk)
                if sk_fam and sk_fam != ffam:
                    return {
                        "decision": "deny",
                        "reason": (
                            f"Blocked by REVA Active Focus ('{fid}'): skill '{sk}' belongs to another style ('{sk_fam}'). "
                            f"Stay inside '{fid}', or run `python reva.py focus off` only if the user asks to switch styles."
                        ),
                    }

    # 4. Block reading/editing projects pinned to a different style family
    if _is_under(p, projects_dir):
        pparts = p.relative_to(projects_dir).parts
        if pparts:
            lock = _read_json(projects_dir / pparts[0] / "project.json")
            proj_sid = str(lock.get("style_id") or "")
            proj_fam = _style_family(proj_sid)
            if proj_fam and proj_fam != ffam:
                return {
                    "decision": "deny",
                    "reason": (
                        f"Blocked by REVA Active Focus ('{fid}'): project '{pparts[0]}' belongs to style '{proj_sid}', "
                        f"not '{fid}'. Inspect only '{fid}' projects via `python reva.py styles inspect {fid}`."
                    ),
                }

    return None


def evaluate_path(
    raw_path: str,
    *,
    tool_name: str = "edit_file",
    workspace_root: Path | None = None,
    plugin_skills_dir: Path | None = None,
    focus_path: Path | None = None,
) -> dict:
    if not raw_path:
        return {"decision": "allow"}
    root = (workspace_root or ROOT).resolve()
    styles_dir = (root / "studio" / "styles").resolve()
    sandbox_dir = (styles_dir / "sandbox").resolve()
    projects_dir = (root / "projects").resolve()
    pl_skills = (plugin_skills_dir or PLUGIN_SKILLS_DIR).resolve()
    tname = str(tool_name or "").strip().lower()

    p = Path(raw_path)
    if not p.is_absolute():
        p = (root / p).resolve()
    else:
        p = p.resolve()

    # Layer A: Active Single-Style Focus Guard (applies to read_file, edit_file, write_file)
    fpath = (focus_path or (root / ".agents" / "focus.json")).resolve()
    focus = _read_json(fpath)
    if focus.get("style_id"):
        denied = _check_active_focus(
            p,
            root=root,
            styles_dir=styles_dir,
            sandbox_dir=sandbox_dir,
            projects_dir=projects_dir,
            pl_skills=pl_skills,
            focus=focus,
        )
        if denied:
            return denied

    # Read calls stop here — reading your own focused/approved styles or finished projects is always allowed
    if tname == "read_file":
        return {"decision": "allow"}

    # Layer B: Write Protection (edit_file / write_file)
    # 1. Block direct edits to installed plugin skills (prevent workspace-vs-plugin split-brain)
    if _is_under(p, pl_skills):
        return {
            "decision": "deny",
            "reason": (
                "Blocked by REVA Single-Source-of-Truth Policy: do not edit installed plugin skills directly. "
                "Edit canonical workspace `skills/` and run `python reva.py sync-plugin` instead."
            ),
        }

    # 2. Block direct edits to APPROVED/locked styles outside sandbox/
    if _is_under(p, styles_dir) and not _is_under(p, sandbox_dir):
        if os.environ.get("REVA_ALLOW_LOCKED_STYLE_EDIT") != "1":
            cur = p if p.is_dir() else p.parent
            while _is_under(cur, styles_dir) and cur != styles_dir:
                sjson = _read_json(cur / "style.json")
                mjson = _read_json(cur / "meta.json")
                if sjson or mjson:
                    if sjson.get("locked") or sjson.get("status") == "approved" or mjson.get("locked") or mjson.get("status") == "approved":
                        slug = sjson.get("id") or mjson.get("slug") or cur.name
                        return {
                            "decision": "deny",
                            "reason": (
                                f"Blocked by REVA Style Isolation Policy: '{slug}' is an APPROVED locked style. "
                                f"Never mutate an approved style in-place — fork it into studio/styles/sandbox/ via "
                                f"`python reva.py styles fork {slug} {slug}-v2` instead."
                            ),
                        }
                    break
                cur = cur.parent

    # 2B. Block direct edits to shared runtime kit files owned by APPROVED/locked styles (e.g. lab/kit/fusion_style.css)
    if os.environ.get("REVA_ALLOW_LOCKED_STYLE_EDIT") != "1" and styles_dir.is_dir():
        for bucket in ("2d", "3d", ""):
            bdir = (styles_dir / bucket) if bucket else styles_dir
            if not bdir.is_dir():
                continue
            for entry in bdir.iterdir():
                if not entry.is_dir() or entry.name in ("2d", "3d", "sandbox"):
                    continue
                sjson = _read_json(entry / "style.json")
                if not (sjson.get("locked") or sjson.get("status") == "approved"):
                    continue
                sid = sjson.get("id") or entry.name
                for rel_kit in sjson.get("locked_kit_files") or []:
                    rel_norm = str(rel_kit).replace("\\", "/").lstrip("/")
                    if rel_norm and p == (root / rel_norm).resolve():
                        return {
                            "decision": "deny",
                            "reason": (
                                f"Blocked by REVA Style Isolation Policy: '{rel_norm}' is a locked runtime kit file "
                                f"for APPROVED style '{sid}'. For single-video refinements, edit the local copy inside "
                                f"`projects/<slug>/shared/` instead — never mutate the global shared kit without explicit user approval."
                            ),
                        }

    # 3. Block direct edits to source files inside finished (frozen) projects
    if _is_under(p, projects_dir):
        rel = p.relative_to(projects_dir)
        parts = rel.parts
        if len(parts) >= 2:
            proj_dir = projects_dir / parts[0]
            lock = _read_json(proj_dir / "project.json")
            if lock.get("status") == "finished":
                top_sub = parts[1].lower()
                if top_sub not in FINISHED_ALLOWED_SUBDIRS:
                    return {
                        "decision": "deny",
                        "reason": (
                            f"Blocked by REVA Style Isolation Policy: finished project '{parts[0]}' is frozen "
                            f"(status='finished' in project.json) to prevent style contamination. "
                            f"Run `python reva.py project reopen {parts[0]}` first if the user explicitly wants to modify it."
                        ),
                    }

    return {"decision": "allow"}


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return

    tc = payload.get("toolCall") or {}
    tname = str(tc.get("name") or "")
    args = tc.get("args") or {}
    raw_path = str(
        args.get("Path")
        or args.get("path")
        or args.get("TargetFile")
        or args.get("file_path")
        or ""
    ).strip()

    print(json.dumps(evaluate_path(raw_path, tool_name=tname)))


if __name__ == "__main__":
    main()
