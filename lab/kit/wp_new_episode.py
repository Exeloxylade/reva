#!/usr/bin/env python3
"""
wp_new_episode.py — Scaffold a brand-new Weird Protocol v3 2D documentary episode.

Usage:
  python lab/kit/wp_new_episode.py <slug> --chapters 6 --title "Working Title" --target-min 12
"""
import argparse
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STYLE_DIR = os.path.join(ROOT, "studio", "styles", "2d", "weird-protocol")
STYLE_ASSETS = os.path.join(STYLE_DIR, "assets")
KIT_DIR = os.path.join(ROOT, "lab", "kit")


def main():
    ap = argparse.ArgumentParser(description="Scaffold a new Weird Protocol v3 episode workspace.")
    ap.add_argument("slug", help="Episode folder slug under projects/<slug>")
    ap.add_argument("--chapters", type=int, default=6, help="Number of visual chapters (default: 6)")
    ap.add_argument("--title", default="", help="Episode working title")
    ap.add_argument("--target-min", type=float, default=12.0, help="Target runtime in minutes (default: 12.0)")
    ap.add_argument("--force", action="store_true", help="Refresh shared kit & assets if project already exists")
    args = ap.parse_args()

    proj = os.path.join(ROOT, "projects", args.slug)
    if os.path.exists(proj) and not args.force:
        print(f"ERROR: {proj} already exists. Pass --force to refresh shared kit/assets.", file=sys.stderr)
        sys.exit(1)

    for sub in (
        "shared",
        "shared/sprites",
        "assets/docs",
        "assets/photos",
        "assets/frames",
        "audio",
        "qc",
        "out",
    ):
        os.makedirs(os.path.join(proj, sub), exist_ok=True)

    # Copy engine + 6-channel fusion CSS + 40 Little Weirdo & Friends PNG sprites
    for fn in ("weird_protocol_kit.js", "weird_protocol.css", "fusion_style.css"):
        src_kit = os.path.join(KIT_DIR, fn)
        if os.path.exists(src_kit):
            shutil.copy2(src_kit, os.path.join(proj, "shared", fn))
    sprites_src = os.path.join(STYLE_ASSETS, "sprites")
    if os.path.isdir(sprites_src):
        for fn in os.listdir(sprites_src):
            if fn.endswith((".png", ".json")):
                shutil.copy2(os.path.join(sprites_src, fn), os.path.join(proj, "shared", "sprites", fn))
    for fn in ("logo_clean.png", "wordmark.png"):
        src = os.path.join(STYLE_ASSETS, fn)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(proj, "shared", fn))

    title = args.title or args.slug.replace("-", " ").title()
    treat_path = os.path.join(proj, "TREATMENT.md")
    if not os.path.exists(treat_path):
        ch_rows = "\n".join(
            f"| Ch{i} | `ch{i}.html` | TBD | TBD |"
            for i in range(1, args.chapters + 1)
        )
        with open(treat_path, "w", encoding="utf-8") as f:
            f.write(
                f"# Weird Protocol — {title}\n\n"
                f"- **Visual Reference:** `projects/fed-rate-trap-12min/ch1_fusion.html..ch6_fusion.html` & `studio/styles/2d/master-econ-fusion/STYLE.md`\n"
                f"- **Target Runtime:** `{args.target_min:.1f} min` · **Voice:** British Clear 2 (`voice_ku4zdthyaei6`, Key #1)\n"
                f"- **Libraries:** `shared/sprites/` (40 PNGs: Little Weirdo + Support Cast) · `lab/kit/music_vault/` (1 track continuous) · `lab/kit/sfx_vault/` (27 WAVs)\n\n"
                f"| Ch | File | Window | Key Visual Moves |\n"
                f"|---|---|---|---|\n"
                f"{ch_rows}\n"
            )

    print(f"WEIRD_PROTOCOL_EPISODE_READY -> {proj}")


if __name__ == "__main__":
    main()
