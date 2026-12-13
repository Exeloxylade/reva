#!/usr/bin/env python3
"""skill_finder.py — Discover canonical REVA skills and reusable kits before writing custom code.

Usage:
  python reva.py skills list
  python reva.py skills find <query> [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"


def _parse_frontmatter(md_path: Path) -> tuple[str, str]:
    txt = md_path.read_text(encoding="utf-8", errors="replace")
    name = md_path.parent.name
    desc = ""
    if txt.startswith("---"):
        parts = txt.split("---", 2)
        if len(parts) >= 3:
            fm = parts[1]
            m_name = re.search(r"(?m)^name:\s*(.+)$", fm)
            m_desc = re.search(r"(?m)^description:\s*(.+)$", fm)
            if m_name:
                name = m_name.group(1).strip().strip('"').strip("'")
            if m_desc:
                desc = m_desc.group(1).strip().strip('"').strip("'")
    return name, desc


def collect_skills(root: Path | None = None) -> list[dict]:
    base = (root or ROOT).resolve()
    sdir = base / "skills"
    rows: list[dict] = []
    if not sdir.is_dir():
        return rows
    for entry in sorted(sdir.iterdir(), key=lambda p: p.name):
        if not entry.is_dir():
            continue
        md = entry / "SKILL.md"
        if not md.is_file():
            continue
        name, desc = _parse_frontmatter(md)
        helpers = []
        for sub in ("scripts", "templates", "references"):
            sp = entry / sub
            if sp.is_dir():
                helpers.append(sub + "/")
        rows.append({
            "name": name,
            "slug": entry.name,
            "description": desc,
            "path": md.relative_to(base).as_posix(),
            "helpers": helpers,
        })
    return rows


def find_skills(query: str, root: Path | None = None) -> list[dict]:
    q_tokens = [t for t in re.split(r"[^a-z0-9]+", (query or "").lower()) if t]
    rows = collect_skills(root)
    if not q_tokens:
        return rows
    scored = []
    for r in rows:
        hay = f"{r['name']} {r['slug']} {r['description']}".lower()
        score = 0
        for tok in q_tokens:
            if tok in r["slug"].lower() or tok in r["name"].lower():
                score += 4
            elif tok in hay:
                score += 2
        if score > 0:
            item = dict(r)
            item["_score"] = score
            scored.append(item)
    scored.sort(key=lambda x: (-x["_score"], x["name"]))
    return scored


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="reva skills", description="List or search canonical REVA skills before writing custom code.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sl = sub.add_parser("list", help="list all canonical REVA skills in skills/")
    sl.add_argument("--json", action="store_true")
    sf = sub.add_parser("find", help="search skills by keyword (e.g. map, chart, flow, 3d)")
    sf.add_argument("query")
    sf.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    rows = collect_skills() if args.cmd == "list" else find_skills(args.query)
    if args.json:
        print(json.dumps({"count": len(rows), "skills": rows}, indent=2))
        return 0

    hdr = f"=== REVA CANONICAL SKILLS ({len(rows)}) ===" if args.cmd == "list" else f"=== REVA SKILL SEARCH: {args.query!r} ({len(rows)} match(es)) ==="
    print(hdr)
    if not rows:
        print("  (no matching skills found)")
        return 0
    for r in rows:
        extra = f" [{', '.join(r['helpers'])}]" if r["helpers"] else ""
        print(f"  * {r['name']:32} -> {r['path']}{extra}")
        if r["description"]:
            print(f"    {r['description'][:130]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
