#!/usr/bin/env python3
"""project_ops.py — Manage per-project style lockfiles (`projects/<slug>/project.json`).

Commands:
  python reva.py project status [projects/<slug>]
  python reva.py project lock projects/<slug> --style <style-id> [--format long|short|documentary]
  python reva.py project freeze projects/<slug>
  python reva.py project reopen projects/<slug>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import style_registry as SR  # noqa: E402


def _resolve_proj(raw: str) -> Path:
    p = Path(raw)
    if p.is_dir():
        return p.resolve()
    cand = ROOT / "projects" / raw
    if cand.is_dir():
        return cand.resolve()
    return p.resolve()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="reva project", description="Manage REVA project style lockfiles and finished-project freeze state.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    st = sub.add_parser("status", help="show style lockfile & freeze status for one or all projects")
    st.add_argument("project", nargs="?", default=None)
    st.add_argument("--json", action="store_true")

    lk = sub.add_parser("lock", help="pin a project to an exact style profile in project.json")
    lk.add_argument("project")
    lk.add_argument("--style", required=True, help="style id (e.g. weird-protocol, weird-protocol-shorts, stickman-finance-2d)")
    lk.add_argument("--format", default=None, help="optional format override (long|short|documentary)")
    lk.add_argument("--status", choices=("active", "finished"), default="active")

    fr = sub.add_parser("freeze", help="mark a completed project as finished so future learning/edits cannot contaminate it")
    fr.add_argument("project")

    ro = sub.add_parser("reopen", help="explicitly reopen a finished project for intentional edits")
    ro.add_argument("project")

    args = ap.parse_args(argv)

    if args.cmd == "status":
        if args.project:
            projs = [_resolve_proj(args.project)]
        else:
            projs = sorted([p for p in (ROOT / "projects").iterdir() if p.is_dir()], key=lambda p: p.name)
        rows = []
        for p in projs:
            lock = SR.read_project_lock(p)
            rows.append({
                "slug": p.name,
                "locked": bool(lock),
                "style_id": (lock or {}).get("style_id") or "(unlocked)",
                "format": (lock or {}).get("format") or "-",
                "status": (lock or {}).get("status") or "unlocked",
                "style_sha256": ((lock or {}).get("style_sha256") or "")[:12],
            })
        if args.json:
            print(json.dumps({"projects": rows}, indent=2))
            return 0
        print(f"=== REVA PROJECTS STYLE LOCK STATUS ({len(rows)}) ===")
        for r in rows:
            print(f"  [{r['status']:8}] {r['slug']:38} style={r['style_id']:24} fmt={r['format']:11} sha={r['style_sha256'] or '-'}")
        return 0

    proj = _resolve_proj(args.project)
    if args.cmd == "lock":
        lock = SR.write_project_lock(proj, args.style, fmt=args.format, status=args.status)
        print(f"PROJECT_LOCKED -> {proj / 'project.json'} (style={lock['style_id']} v{lock['style_version']} status={lock['status']} sha={lock['style_sha256'][:12]})")
        return 0

    if args.cmd == "freeze":
        lock = SR.set_project_status(proj, "finished")
        print(f"PROJECT_FROZEN -> {proj.name} [status=finished, style={lock['style_id']}] (protected from accidental edits)")
        return 0

    if args.cmd == "reopen":
        lock = SR.set_project_status(proj, "active")
        print(f"PROJECT_REOPENED -> {proj.name} [status=active, style={lock['style_id']}]")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
