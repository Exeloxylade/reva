#!/usr/bin/env python3
"""focus_ops.py — Active Single-Style Focus Lock for REVA (`.agents/focus.json`).

Prevents thinking models from wandering into unrelated styles during a chat or production session.
When focus is set (e.g. `python reva.py focus weird-protocol`), `.agents/scripts/guard_locked_styles.py`
blocks `read_file`, `edit_file`, and `write_file` on other styles, other styles' exclusive skills,
and other styles' projects until `python reva.py focus off` is run.

Usage:
  python reva.py focus <style-id>
  python reva.py focus status
  python reva.py focus off
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOCUS_PATH = ROOT / ".agents" / "focus.json"
SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import style_registry as SR  # noqa: E402

# Map style-exclusive skills -> their style family. Universal utility skills (maps, charts, qa, tts, lab) stay always allowed.
STYLE_EXCLUSIVE_SKILLS = {
    "weird-protocol-finance-channel": "weird-protocol",
    "stickman-finance-2d": "stickman-finance-2d",
    "blender-threejs-25d": "blender-webgpu-25d",
    "cozy-3d-explainer": "simple-realistic",
}


def read_focus(focus_path: Path | None = None) -> dict | None:
    p = (focus_path or FOCUS_PATH).resolve()
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict) and data.get("style_id"):
            return data
    except Exception:
        pass
    return None


def set_focus(style_id: str, *, studio_root: str | Path | None = None, focus_path: Path | None = None) -> dict:
    prof = SR.load_style_profile(style_id, studio_root=studio_root)
    resolved_id = str(prof.get("id") or style_id)
    family = SR.style_family(resolved_id)
    allowed_slugs = sorted({
        slug for slug, _bucket, _dir in SR.iter_style_dirs(studio_root=studio_root)
        if SR.style_family(slug) == family
    } | {resolved_id})
    payload = {
        "schema": "reva-focus-lock",
        "version": 1,
        "style_id": resolved_id,
        "style_family": family,
        "dimension": prof.get("dimension") or "2d",
        "allowed_style_slugs": allowed_slugs,
        "set_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    p = (focus_path or FOCUS_PATH).resolve()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def clear_focus(focus_path: Path | None = None) -> bool:
    p = (focus_path or FOCUS_PATH).resolve()
    if p.is_file():
        p.unlink()
        return True
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="reva focus", description="Lock agent browsing/reads to ONE active REVA style (or turn focus off).")
    ap.add_argument("target", nargs="?", default="status", help="<style-id> | status | off")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    tgt = (args.target or "status").strip().lower()
    if tgt == "status":
        cur = read_focus()
        if args.json:
            print(json.dumps({"active": bool(cur), "focus": cur}, indent=2))
            return 0
        if not cur:
            print("REVA FOCUS: OFF (all styles visible)")
        else:
            print(f"REVA FOCUS: ACTIVE -> {cur['style_id']} (family={cur['style_family']}, allowed={', '.join(cur['allowed_style_slugs'])})")
        return 0

    if tgt in ("off", "clear", "none", "reset"):
        removed = clear_focus()
        if args.json:
            print(json.dumps({"active": False, "cleared": removed}, indent=2))
        else:
            print("REVA FOCUS: OFF (cleared active single-style read lock)")
        return 0

    try:
        data = set_focus(args.target)
    except Exception as exc:
        raise SystemExit(f"Cannot set focus to {args.target!r}: {exc}")
    if args.json:
        print(json.dumps({"active": True, "focus": data}, indent=2))
    else:
        print(f"REVA FOCUS LOCKED -> {data['style_id']} (family={data['style_family']})")
        print(f"  allowed styles: {', '.join(data['allowed_style_slugs'])}")
        print(f"  inspect cleanly: python reva.py styles inspect {data['style_id']}")
        print("  clear when switching: python reva.py focus off")
    return 0


if __name__ == "__main__":
    sys.exit(main())
