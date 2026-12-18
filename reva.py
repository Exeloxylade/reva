#!/usr/bin/env python3
"""reva - Unified dispatcher for REVA (Reverse Engineering Video Anything).

Three specialized tools share one measurement engine and Engineering Lab:
  reva produce <cmd>      Plan shots, build drafts, inspect video, seek advice and recover cuts
  reva studio <cmd>       Project readiness, cross-agent handoffs, preview review and cached rendering
  reva vault <cmd>        Verify saved styles and frames, pack/check/restore a production snapshot
  reva lab <cmd> ...      (or reva_lab.py / reva-lab.cmd)     Engine registry, test bench & reusable library
  reva code <cmd> ...     (or reva_code.py / reva-code.cmd)   Pure coding skills -> Branch 1
  reva style <cmd> ...    (or reva_style.py / reva-style.cmd) Prompt-style cloning -> Automated-Lunch-Free
  reva flow <cmd> ...     Nano Banana 3 images and Flow2API video, headless by default
  reva lens <cmd> ...     Channel Story Lens (init | pull | show | list) — fast transcript-to-LENS.md
  reva brief <proj>       Prepare an episode writing brief (auto-loads pinned style's Channel Story Lens)
  reva sfx <cmd> ...      Weird Protocol sound direction (sync | study | add | plan | forget)
  reva gate <proj> ...    Unified autonomous Anti-Slop & Style-Boundary gates (script/audio/visual/style/final)
  reva project <cmd> ...  Project style lockfile & finished freeze (status | lock | freeze | reopen)
  reva focus <style|off>  Hard single-style read/edit focus lock (stops browsing into other styles)
  reva skills <cmd> ...   List or search canonical REVA skills before coding (list | find <query>)
  reva sync-plugin ...    Sync canonical workspace skills/ to installed REVA plugin (or --check drift)
  reva preview <proj>     Build & launch 0-second Live Browser Studio Preview synced to master audio
  reva review <proj> ...  Generate/open non-blocking Live QA & Post-Finish Video Review Board
  reva memory <cmd> ...   Cross-episode Channel Memory (rebuild | check | add | list)

Direct top-level shortcuts also work:
  Brain:   transcribe, research
  Lab:     engines, register, harnesses, recommend, library, promote, promote-style, sync-app
  Coding:  start, add, bench, reuse, stills, colors, sound, compare, audit, verdict, verify, skill
  Style:   beats, scaffold, check, deliver
  Shared:  doctor, scrape, measure, status
"""
import argparse
import sys

import reva_code
import reva_lab
import reva_style

_BRAIN_CMDS = {"transcribe", "research"}
_LAB_CMDS = {"engines", "register", "harnesses", "recommend", "library", "kit", "promote", "promote-style", "sync-app", "styles", "assets"}
_STYLE_CMDS = {"doctor", "beats", "scaffold", "check", "deliver"}
_CODE_CMDS = {"start", "measure", "add", "bench", "run-bench", "reuse", "stills", "colors", "sound", "compare", "audit", "verdict", "verify", "skill", "status"}
_STYLE_SCRAPE_FLAGS = ("--style", "--beats", "--framing", "--app")


def _split_global_flags(argv):
    root_args = []
    lab_args = []
    studio_args = []
    rest = []
    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok == "--root" and i + 1 < len(argv):
            root_args = ["--root", argv[i + 1]]
            i += 2
        elif tok.startswith("--root="):
            root_args = [tok]
            i += 1
        elif tok == "--lab-dir" and i + 1 < len(argv):
            lab_args = ["--lab-dir", argv[i + 1]]
            i += 2
        elif tok.startswith("--lab-dir="):
            lab_args = [tok]
            i += 1
        elif tok == "--studio-dir" and i + 1 < len(argv):
            studio_args = ["--studio-dir", argv[i + 1]]
            i += 2
        elif tok.startswith("--studio-dir="):
            studio_args = [tok]
            i += 1
        else:
            rest.append(tok)
            i += 1
    return root_args, lab_args, studio_args, rest


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    root_args, lab_args, studio_args, rest = _split_global_flags(args)

    if not rest or rest[0] in ("-h", "--help"):
        ap = argparse.ArgumentParser(prog="reva", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
        ap.add_argument("--root", help="override workspace root (default: ./studies or REVA_WORKSPACE)")
        ap.add_argument("--lab-dir", help="override lab directory (default: ./lab or REVA_LAB_DIR)")
        ap.add_argument("--studio-dir", help="override studio directory (default: ./studio or REVA_STUDIO_DIR)")
        ap.add_argument("target", nargs="?", help="lab | code | style | flow | <subcommand>")
        ap.print_help()
        return

    cmd = rest[0]
    if cmd in ("-V", "--version"):
        print("REVA 2.0.0-rc.1")
        return
    if cmd == "produce":
        from scripts import workbench
        return workbench.main(rest[1:])
    if cmd == "studio":
        from scripts import production
        return production.main(rest[1:])
    if cmd == "vault":
        from scripts import vault
        return vault.main(rest[1:])
    if cmd == "lab":
        return reva_lab.main(root_args + lab_args + studio_args + rest[1:])
    if cmd == "code":
        return reva_code.main(root_args + rest[1:])
    if cmd == "style":
        return reva_style.main(root_args + rest[1:])
    if cmd == "flow":
        from lab.kit import reva_flow

        return reva_flow.main(rest[1:])
    if cmd == "lens":
        from scripts import lens_ops

        rc = lens_ops.main(studio_args + rest[1:])
        if rc:
            raise SystemExit(rc)
        return rc
    if cmd in ("brief", "sfx"):
        from pathlib import Path
        import os
        from scripts import sfx_learning
        root = Path(root_args[1] if root_args else os.getenv("REVA_WORKSPACE") or sfx_learning.ROOT / "studies")
        if cmd == "sfx":
            return sfx_learning.main(rest[1:], root)
        from lab.kit import reva_brief
        result = reva_brief.main(studio_args + rest[1:])
        try:
            proj_arg = next((t for t in rest[1:] if not t.startswith("-")), rest[1])
            sfx_learning.brief(Path(proj_arg), root)
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            print(f"SFX brief unavailable ({exc}). Writing brief preserved.", file=sys.stderr)
        return result
    if cmd == "gate":
        from lab.kit import reva_gate

        return reva_gate.main(rest[1:])
    if cmd == "project":
        from scripts import project_ops

        rc = project_ops.main(rest[1:])
        if rc:
            raise SystemExit(rc)
        return rc
    if cmd == "focus":
        from scripts import focus_ops

        rc = focus_ops.main(rest[1:])
        if rc:
            raise SystemExit(rc)
        return rc
    if cmd == "skills":
        from scripts import skill_finder

        rc = skill_finder.main(rest[1:])
        if rc:
            raise SystemExit(rc)
        return rc
    if cmd == "sync-plugin":
        from scripts import plugin_sync

        rc = plugin_sync.main(rest[1:])
        if rc:
            raise SystemExit(rc)
        return rc
    if cmd == "preview":
        from lab.kit import wp_preview

        return wp_preview.main(rest[1:])
    if cmd == "review":
        from lab.kit import reva_review

        sys.argv = ["reva_review"] + rest[1:]
        return reva_review.main()
    if cmd == "memory":
        from lab.kit import channel_memory

        sys.argv = ["channel_memory"] + rest[1:]
        return channel_memory.main()
    if cmd == "scrape":
        has_style_flag = any(
            t == f or t.startswith(f + "=")
            for t in rest[1:]
            for f in _STYLE_SCRAPE_FLAGS
        )
        target = reva_style if has_style_flag else reva_code
        return target.main(root_args + rest)
    if cmd in _BRAIN_CMDS:
        return reva_code.main(root_args + rest)
    if cmd in _LAB_CMDS:
        return reva_lab.main(root_args + lab_args + studio_args + rest)
    if cmd in _STYLE_CMDS:
        return reva_style.main(root_args + rest)
    if cmd in _CODE_CMDS:
        return reva_code.main(root_args + rest)

    raise SystemExit(
        f"unknown command {cmd!r}. Run 'reva lab --help', 'reva code --help', 'reva style --help', or 'reva --help'."
    )


if __name__ == "__main__":
    main()
