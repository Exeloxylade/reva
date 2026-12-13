#!/usr/bin/env python3
"""plugin_sync.py — Single-Source-of-Truth Sync & Drift Check between REVA Workspace and Installed Plugin.

Eliminates workspace-vs-plugin split-brain by treating `REVA/skills/` as canonical
and syncing cleanly into `~/.gemini/config/plugins/reva/skills/` (or checking drift with `--check`).

Usage:
  python reva.py sync-plugin --check
  python reva.py sync-plugin
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLUGIN_DIR = Path.home() / ".gemini" / "config" / "plugins" / "reva"
SYNC_SKIP_DIRS = {"__pycache__", ".git", "node_modules"}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _collect_tree(base: Path) -> dict[str, Path]:
    out: dict[str, Path] = {}
    if not base.is_dir():
        return out
    for p in sorted(base.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SYNC_SKIP_DIRS for part in p.parts):
            continue
        rel = p.relative_to(base).as_posix()
        out[rel] = p
    return out


def check_drift(workspace_root: Path | None = None, plugin_root: Path | None = None) -> dict:
    ws_root = (workspace_root or ROOT).resolve()
    pl_root = (plugin_root or Path(os.environ.get("REVA_PLUGIN_DIR") or DEFAULT_PLUGIN_DIR)).resolve()
    ws_skills = ws_root / "skills"
    pl_skills = pl_root / "skills"

    ws_files = _collect_tree(ws_skills)
    pl_files = _collect_tree(pl_skills)

    only_ws = sorted(set(ws_files) - set(pl_files))
    only_pl = sorted(set(pl_files) - set(ws_files))
    differ = sorted(
        rel for rel in (set(ws_files) & set(pl_files))
        if _sha256(ws_files[rel]) != _sha256(pl_files[rel])
    )
    ok = not (only_ws or only_pl or differ)
    return {
        "ok": ok,
        "workspace_skills": str(ws_skills),
        "plugin_skills": str(pl_skills),
        "plugin_exists": pl_root.is_dir(),
        "only_in_workspace": only_ws,
        "only_in_plugin": only_pl,
        "diverged": differ,
        "total_workspace_files": len(ws_files),
    }


def sync_skills(workspace_root: Path | None = None, plugin_root: Path | None = None, *, prune: bool = False) -> dict:
    ws_root = (workspace_root or ROOT).resolve()
    pl_root = (plugin_root or Path(os.environ.get("REVA_PLUGIN_DIR") or DEFAULT_PLUGIN_DIR)).resolve()
    ws_skills = ws_root / "skills"
    pl_skills = pl_root / "skills"

    if not ws_skills.is_dir():
        raise FileNotFoundError(f"Canonical workspace skills dir missing: {ws_skills}")
    pl_skills.mkdir(parents=True, exist_ok=True)

    ws_files = _collect_tree(ws_skills)
    pl_files = _collect_tree(pl_skills)
    copied: list[str] = []
    removed: list[str] = []

    for rel, src in ws_files.items():
        dst = pl_skills / rel
        if not dst.is_file() or _sha256(src) != _sha256(dst):
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied.append(rel)

    if prune:
        for rel in sorted(set(pl_files) - set(ws_files)):
            dst = pl_skills / rel
            if dst.is_file():
                dst.unlink()
                removed.append(rel)

    after = check_drift(ws_root, pl_root)
    return {
        "copied": copied,
        "removed": removed,
        "status": after,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="reva sync-plugin", description="Sync canonical workspace skills/ to the installed REVA plugin (or check drift).")
    ap.add_argument("--check", action="store_true", help="Check for workspace-vs-plugin drift without writing")
    ap.add_argument("--prune", action="store_true", help="Remove stale files in plugin skills/ that no longer exist in workspace skills/")
    ap.add_argument("--plugin-dir", default=None, help="Override plugin directory")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    pl = Path(args.plugin_dir) if args.plugin_dir else None
    if args.check:
        rep = check_drift(plugin_root=pl)
        if args.json:
            print(json.dumps(rep, indent=2))
        else:
            state = "IN_SYNC" if rep["ok"] else "DRIFT_DETECTED"
            print(f"=== REVA PLUGIN SKILL SYNC CHECK [{state}] ===")
            print(f"  workspace: {rep['workspace_skills']} ({rep['total_workspace_files']} files)")
            print(f"  plugin:    {rep['plugin_skills']}")
            if rep["diverged"]:
                print(f"  diverged ({len(rep['diverged'])}): {', '.join(rep['diverged'][:12])}")
            if rep["only_in_workspace"]:
                print(f"  only in workspace ({len(rep['only_in_workspace'])}): {', '.join(rep['only_in_workspace'][:12])}")
            if rep["only_in_plugin"]:
                print(f"  only in plugin ({len(rep['only_in_plugin'])}): {', '.join(rep['only_in_plugin'][:12])}")
        return 0 if rep["ok"] else 2

    res = sync_skills(plugin_root=pl, prune=args.prune)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"=== REVA PLUGIN SYNC COMPLETE ===")
        print(f"  copied: {len(res['copied'])} | pruned: {len(res['removed'])} | in_sync={res['status']['ok']}")
        for rel in res["copied"][:20]:
            print(f"  -> {rel}")
    return 0 if res["status"]["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
