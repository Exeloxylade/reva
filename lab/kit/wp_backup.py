#!/usr/bin/env python3
"""
wp_backup.py — REVA / Weird Protocol Snapshot Backup & Instant "Back Button" Rollback.

Never lose a working style, kit upgrade, or good video version while experimenting:
  - `save "<label>"`      : Snapshot styles, library.json, lab/kit scripts (+ optional --project)
  - `list`                : List all checkpoints (newest last, with pinned badge)
  - `diff [target]`       : Preview exact file differences vs. a checkpoint before rolling back
  - `back [target]`       : Instant Back Button! Auto-saves current state first (so you can undo
                            the undo), then restores target checkpoint (full or --only layer)
  - `pin <target>`        : Protect a golden checkpoint from pruning
  - `prune --keep 20`     : Clean up old unpinned auto-checkpoints

Examples:
  python lab/kit/wp_backup.py save "v1-golden-6ch-baseline" --pin
  python lab/kit/wp_backup.py save "short-v2-nomusic" --project projects/short-fed-nvidia-week --pin
  python lab/kit/wp_backup.py list
  python lab/kit/wp_backup.py diff latest
  python lab/kit/wp_backup.py back 1
  python lab/kit/wp_backup.py back latest --only styles
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKUPS_DIR = ROOT / "backups"

# Lightweight source/config extensions included for --project snapshots
PROJECT_EXTS = {
    ".html", ".htm", ".css", ".js", ".mjs", ".cjs",
    ".py", ".json", ".md", ".txt", ".yaml", ".yml", ".svg", ".srt", ".vtt"
}
# Directories skipped inside a project snapshot (keep checkpoints fast & tiny)
PROJECT_SKIP_DIRS = {"out", "node_modules", "__pycache__", ".git", "tmp", "_prev"}
# Kit extensions captured in the `kit` layer
KIT_EXTS = {".py", ".js", ".css", ".json", ".html", ".md"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip().lower()).strip("-")
    return s[:48] or "checkpoint"


def git_head() -> str:
    try:
        r = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=3
        )
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def collect_studio_files() -> list[tuple[str, Path]]:
    """Collect core style guides, metadata, and lab/library.json (lightweight text/json only)."""
    items: list[tuple[str, Path]] = []
    candidates = [
        ROOT / "studio" / "MY-STYLES.md",
        ROOT / "studio" / "DIRECTOR.md",
        ROOT / "studio" / "QA.md",
        ROOT / "studio" / "TECHNIQUE.md",
        ROOT / "studio" / "SCRIPTING.md",
        ROOT / "studio" / "SFX.md",
        ROOT / "lab" / "library.json",
    ]
    for p in candidates:
        if p.is_file():
            items.append(("styles", p))

    styles_root = ROOT / "studio" / "styles"
    if styles_root.is_dir():
        for p in sorted(styles_root.rglob("*")):
            if not p.is_file():
                continue
            # Keep STYLE.md, meta.json, manifest.json — skip giant mp4/png asset vaults (they never get overwritten by tweaks)
            if p.suffix.lower() in {".md", ".json", ".css", ".js"} and "showcase" not in p.parts:
                items.append(("styles", p))
    return items


def collect_kit_files() -> list[tuple[str, Path]]:
    items: list[tuple[str, Path]] = []
    kit_dir = ROOT / "lab" / "kit"
    if kit_dir.is_dir():
        for p in sorted(kit_dir.iterdir()):
            if p.is_file() and p.suffix.lower() in KIT_EXTS:
                items.append(("kit", p))
        for vault in ("music_vault", "sfx_vault"):
            mf = kit_dir / vault / "manifest.json"
            if mf.is_file():
                items.append(("kit", mf))
    return items


def collect_governance_files() -> list[tuple[str, Path]]:
    """Collect global rules, guard hooks, canonical skills, and style-isolation scripts."""
    items: list[tuple[str, Path]] = []
    singles = [
        ROOT / "GEMINI.md",
        ROOT / "AGENTS.md",
        ROOT / "CLAUDE.md",
        ROOT / "REVA.md",
        ROOT / ".agents" / "skills" / "reva" / "SKILL.md",
        ROOT / "SKILL.md",
        ROOT / ".agents" / "hooks.json",
        ROOT / "scripts" / "style_registry.py",
        ROOT / "scripts" / "studio_styles.py",
        ROOT / "scripts" / "plugin_sync.py",
        ROOT / "scripts" / "project_ops.py",
        ROOT / "scripts" / "focus_ops.py",
        ROOT / "scripts" / "skill_finder.py",
        ROOT / "scripts" / "sfx_learning.py",
    ]
    for p in singles:
        if p.is_file():
            items.append(("governance", p))
    hook_scripts = ROOT / ".agents" / "scripts"
    if hook_scripts.is_dir():
        for p in sorted(hook_scripts.glob("*.py")):
            items.append(("governance", p))
    skills_root = ROOT / "skills"
    if skills_root.is_dir():
        for p in sorted(skills_root.rglob("*")):
            if p.is_file() and not any(part in {"__pycache__", "node_modules", ".git"} for part in p.parts) and p.suffix.lower() in {".md", ".json"}:
                items.append(("governance", p))
    return items


def collect_project_files(project_dir: Path, include_media: bool = False) -> list[tuple[str, Path]]:
    items: list[tuple[str, Path]] = []
    if not project_dir.is_dir():
        raise FileNotFoundError(f"Project directory not found: {project_dir}")
    for root_str, dirnames, filenames in os.walk(project_dir):
        cur = Path(root_str)
        dirnames[:] = [d for d in sorted(dirnames) if d not in PROJECT_SKIP_DIRS]
        for fn in sorted(filenames):
            p = cur / fn
            if include_media or p.suffix.lower() in PROJECT_EXTS:
                items.append(("project", p))
    return items


def save_checkpoint(
    label: str,
    project: str | None = None,
    include_media: bool = False,
    pin: bool = False,
    project_only: bool = False,
) -> Path:
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now()
    ts = now.strftime("%Y%m%d_%H%M%S")
    base_id = f"{ts}_{slugify(label)}"
    ckpt_dir = BACKUPS_DIR / base_id
    suffix = 1
    while ckpt_dir.exists():
        suffix += 1
        ckpt_dir = BACKUPS_DIR / f"{base_id}_{suffix}"

    files_root = ckpt_dir / "files"
    files_root.mkdir(parents=True, exist_ok=True)

    collected: list[tuple[str, Path]] = []
    if not project_only:
        collected.extend(collect_studio_files())
        collected.extend(collect_kit_files())
        collected.extend(collect_governance_files())
    proj_rel = None
    if project:
        proj_path = Path(project)
        if not proj_path.is_absolute():
            proj_path = (ROOT / proj_path).resolve()
        proj_rel = proj_path.relative_to(ROOT).as_posix()
        collected.extend(collect_project_files(proj_path, include_media=include_media))

    seen: set[str] = set()
    entries = []
    total_bytes = 0
    for layer, src in collected:
        rel = src.resolve().relative_to(ROOT.resolve()).as_posix()
        if rel in seen:
            continue
        seen.add(rel)
        dst = files_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        size = src.stat().st_size
        total_bytes += size
        entries.append({
            "rel": rel,
            "layer": layer,
            "size": size,
            "sha256": sha256_file(src),
        })

    manifest = {
        "id": ckpt_dir.name,
        "label": label,
        "created_at": now.isoformat(timespec="seconds"),
        "pinned": bool(pin),
        "scope": "project" if project_only else ("full+project" if proj_rel else "studio+kit"),
        "project": proj_rel,
        "git_head": git_head(),
        "file_count": len(entries),
        "total_bytes": total_bytes,
        "files": entries,
    }
    (ckpt_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return ckpt_dir


def load_checkpoints() -> list[dict]:
    if not BACKUPS_DIR.is_dir():
        return []
    ckpts = []
    for d in sorted(BACKUPS_DIR.iterdir()):
        mf = d / "manifest.json"
        if d.is_dir() and mf.is_file():
            try:
                data = json.loads(mf.read_text(encoding="utf-8"))
                data["_dir"] = d
                ckpts.append(data)
            except Exception:
                continue
    return ckpts


def resolve_checkpoint(target: str | None) -> dict:
    ckpts = load_checkpoints()
    if not ckpts:
        print("No checkpoints found in backups/. Run `save` first.", file=sys.stderr)
        sys.exit(1)
    if not target or target.lower() == "latest":
        # Prefer the latest non-pre-rollback checkpoint if user just says `back`
        return ckpts[-1]
    if target.isdigit():
        idx = int(target)
        if 1 <= idx <= len(ckpts):
            return ckpts[idx - 1]
        print(f"Invalid checkpoint index #{idx} (have 1..{len(ckpts)}).", file=sys.stderr)
        sys.exit(1)
    # Match exact ID or substring of ID/label (prefer newest match)
    matches = [c for c in ckpts if target == c["id"] or target.lower() in c["id"].lower() or target.lower() in c["label"].lower()]
    if not matches:
        print(f"No checkpoint matches '{target}'. Run `list` to see IDs.", file=sys.stderr)
        sys.exit(1)
    return matches[-1]


def cmd_list(_args):
    ckpts = load_checkpoints()
    if not ckpts:
        print("No checkpoints saved yet. Create one with:")
        print('  python lab/kit/wp_backup.py save "my-label"')
        return
    print(f"=== WEIRD PROTOCOL BACKUPS ({len(ckpts)} checkpoint(s) in backups/) ===\n")
    for i, c in enumerate(ckpts, 1):
        pin_tag = "[PINNED] " if c.get("pinned") else "         "
        kb = c.get("total_bytes", 0) / 1024.0
        proj = f" | proj={c['project']}" if c.get("project") else ""
        print(
            f"  #{i:<2} {pin_tag}{c['id']}\n"
            f"       label: {c['label']}  ({c['scope']}{proj})\n"
            f"       saved: {c['created_at']} | {c['file_count']} files ({kb:.1f} KB)"
        )


def compute_diff(ckpt: dict, only: str | None = None):
    modified, missing_live, same = [], [], []
    for f in ckpt["files"]:
        if only and f["layer"] != only:
            continue
        live = ROOT / f["rel"]
        if not live.is_file():
            missing_live.append(f)
        else:
            if sha256_file(live) != f["sha256"]:
                modified.append(f)
            else:
                same.append(f)
    return modified, missing_live, same


def cmd_diff(args):
    ckpt = resolve_checkpoint(args.target)
    modified, missing_live, same = compute_diff(ckpt, only=args.only)
    print(f"=== DIFF vs #{ckpt['id']} ({ckpt['label']}) ===")
    if args.only:
        print(f"Filter: --only {args.only}")
    print(f"Unchanged: {len(same)} | Modified: {len(modified)} | Deleted since backup: {len(missing_live)}")
    for f in modified:
        print(f"  [MODIFIED] ({f['layer']}) {f['rel']}")
    for f in missing_live:
        print(f"  [MISSING ] ({f['layer']}) {f['rel']}")


def require_triple_confirm(action_desc: str, target_desc: str, confirmed_flag: bool) -> None:
    """Enforce 3 explicit user confirmations before modifying or rolling back locked files."""
    if confirmed_flag:
        return
    if not sys.stdin.isatty():
        print(
            f"BLOCKED (TRIPLE-CONFIRM REQUIRED): {action_desc} -> {target_desc}\n"
            "Ask the user 3 explicit confirmations (Confirm 1, Confirm 2, Confirm 3), "
            "then re-run with --confirm-3x.",
            file=sys.stderr,
        )
        sys.exit(2)
    prompts = [
        f"[CONFIRM 1/3] About to {action_desc} ({target_desc}). Type 'confirm' to continue: ",
        f"[CONFIRM 2/3] Are you sure you want to modify files on disk? Type 'confirm': ",
        f"[CONFIRM 3/3] FINAL CONFIRM — type 'CONFIRM' to execute: ",
    ]
    for i, prompt in enumerate(prompts, 1):
        ans = input(prompt).strip()
        expected = "CONFIRM" if i == 3 else "confirm"
        if (i == 3 and ans != "CONFIRM") or (i < 3 and ans.lower() != expected):
            print(f"Cancelled at confirmation {i}/3. Nothing changed.")
            sys.exit(1)


def cmd_back(args):
    ckpt = resolve_checkpoint(args.target)
    modified, missing_live, _same = compute_diff(ckpt, only=args.only)
    to_restore = modified + missing_live

    if not to_restore and not args.force:
        print(f"Already identical to checkpoint '{ckpt['id']}' ({ckpt['label']}). Nothing to roll back.")
        return

    layer_note = f" (--only {args.only})" if args.only else " (all layers)"
    require_triple_confirm(
        f"roll back {len(to_restore)} file(s){layer_note}",
        f"{ckpt['id']} [{ckpt['label']}]",
        args.confirm_3x,
    )

    # Safety net: ALWAYS auto-save current state before restoring (so user can undo the undo!)
    if not args.no_safety_save:
        safety_proj = ckpt.get("project")
        safety_dir = save_checkpoint(
            label=f"auto-before-back-to-{slugify(ckpt['label'])}",
            project=safety_proj,
            project_only=(ckpt.get("scope") == "project"),
        )
        print(f"[SAFETY SNAPSHOT] Saved current state before rollback -> {safety_dir.name}")

    files_root = ckpt["_dir"] / "files"
    restored = 0
    for f in (ckpt["files"] if args.force else to_restore):
        if args.only and f["layer"] != args.only:
            continue
        src = files_root / f["rel"]
        dst = ROOT / f["rel"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        restored += 1
        print(f"  [RESTORED] ({f['layer']}) {f['rel']}")

    print(f"\nBACK COMPLETE: Restored {restored} file(s) from '{ckpt['id']}' ({ckpt['label']}).")
    if not args.no_safety_save:
        print("Need to go forward again? Just run `python lab/kit/wp_backup.py back latest`!")


def cmd_save(args):
    ckpt_dir = save_checkpoint(
        label=args.label,
        project=args.project,
        include_media=args.include_media,
        pin=args.pin,
        project_only=args.project_only,
    )
    mf = json.loads((ckpt_dir / "manifest.json").read_text(encoding="utf-8"))
    pin_str = " [PINNED]" if mf["pinned"] else ""
    print(
        f"BACKUP SAVED{pin_str}: {mf['id']} ({mf['file_count']} files, "
        f"{mf['total_bytes']/1024.0:.1f} KB) -> backups/{mf['id']}"
    )


def cmd_pin(args):
    ckpt = resolve_checkpoint(args.target)
    mf_path = ckpt["_dir"] / "manifest.json"
    data = json.loads(mf_path.read_text(encoding="utf-8"))
    data["pinned"] = not args.unpin
    mf_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    state = "UNPINNED" if args.unpin else "PINNED"
    print(f"{state}: {data['id']} ({data['label']})")


def cmd_prune(args):
    ckpts = load_checkpoints()
    unpinned = [c for c in ckpts if not c.get("pinned")]
    if len(unpinned) <= args.keep:
        print(f"Nothing to prune ({len(unpinned)} unpinned <= keep {args.keep}; pinned checkpoints are always kept).")
        return
    to_remove = unpinned[:-args.keep] if args.keep > 0 else unpinned
    require_triple_confirm(
        f"permanently delete {len(to_remove)} old unpinned checkpoint(s)",
        f"keeping newest {args.keep}",
        args.confirm_3x,
    )
    for c in to_remove:
        shutil.rmtree(c["_dir"])
        print(f"  [PRUNED] {c['id']} ({c['label']})")
    print(f"Pruned {len(to_remove)} old unpinned checkpoint(s).")


def main():
    ap = argparse.ArgumentParser(description="Weird Protocol Backup & Instant Back Button")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_save = sub.add_parser("save", help="Save a new checkpoint")
    p_save.add_argument("label", help="Short human label (e.g. 'v1-golden-6ch-baseline')")
    p_save.add_argument("--project", default=None, help="Also snapshot a project folder's source files")
    p_save.add_argument("--project-only", action="store_true", help="Snapshot ONLY the --project folder (fast pre-render snapshot)")
    p_save.add_argument("--include-media", action="store_true", help="Include media files inside --project")
    p_save.add_argument("--pin", action="store_true", help="Pin checkpoint so it is never pruned")
    p_save.set_defaults(func=cmd_save)

    p_list = sub.add_parser("list", help="List saved checkpoints")
    p_list.set_defaults(func=cmd_list)

    p_diff = sub.add_parser("diff", help="Show what changed since a checkpoint")
    p_diff.add_argument("target", nargs="?", default="latest", help="Checkpoint #, ID, label substring, or 'latest'")
    p_diff.add_argument("--only", choices=["styles", "kit", "governance", "project"], default=None)
    p_diff.set_defaults(func=cmd_diff)

    p_back = sub.add_parser("back", help="Roll back to a checkpoint (auto-saves current state first)")
    p_back.add_argument("target", nargs="?", default="latest", help="Checkpoint #, ID, label substring, or 'latest'")
    p_back.add_argument("--only", choices=["styles", "kit", "governance", "project"], default=None, help="Restore only one layer so you keep other improvements")
    p_back.add_argument("--force", action="store_true", help="Rewrite all matching files even if hash matches")
    p_back.add_argument("--no-safety-save", action="store_true", help="Skip pre-rollback safety snapshot")
    p_back.add_argument("--confirm-3x", action="store_true", help="Pass ONLY after user gives 3 explicit confirmations")
    p_back.set_defaults(func=cmd_back)

    p_pin = sub.add_parser("pin", help="Pin or unpin a golden checkpoint")
    p_pin.add_argument("target", help="Checkpoint #, ID, or label substring")
    p_pin.add_argument("--unpin", action="store_true")
    p_pin.set_defaults(func=cmd_pin)

    p_prune = sub.add_parser("prune", help="Delete oldest unpinned checkpoints")
    p_prune.add_argument("--keep", type=int, default=20, help="Number of newest unpinned checkpoints to keep")
    p_prune.add_argument("--confirm-3x", action="store_true", help="Pass ONLY after user gives 3 explicit confirmations")
    p_prune.set_defaults(func=cmd_prune)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
