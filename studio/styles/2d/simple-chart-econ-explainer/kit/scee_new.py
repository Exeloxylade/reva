#!/usr/bin/env python3
"""
scee_new.py — Project scaffolder for Simple Chart Economic Explainer (Short 9:16 & Long 16:9).

Usage:
  Short: python studio/styles/2d/simple-chart-econ-explainer/kit/scee_new.py <slug> --format short --title "My Short"
  Long:  python studio/styles/2d/simple-chart-econ-explainer/kit/scee_new.py <slug> --format long --title "My Episode" --chapters 6
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent
STYLE_DIR = KIT_DIR.parent
ROOT = STYLE_DIR.parents[3]
SPRITES_SRC = ROOT / "studio" / "styles" / "2d" / "weird-protocol" / "assets" / "sprites"
WP_NEW = ROOT / "lab" / "kit" / "wp_new_episode.py"


def scaffold_short(proj: Path, title: str, force: bool) -> None:
    for sub in (
        "shared",
        "shared/sprites",
        "assets/docs",
        "assets/photos",
        "audio",
        "qc",
        "out",
    ):
        (proj / sub).mkdir(parents=True, exist_ok=True)

    # Copy all 40 Little Weirdo & Friends sprites
    if SPRITES_SRC.is_dir():
        for fn in SPRITES_SRC.iterdir():
            if fn.suffix.lower() in (".png", ".json"):
                shutil.copy2(fn, proj / "shared" / "sprites" / fn.name)

    # Copy SCEE draw helper + Short starter HTML
    shutil.copy2(KIT_DIR / "scee_draw.js", proj / "shared" / "scee_draw.js")
    ch1 = proj / "ch1.html"
    if force or not ch1.exists():
        shutil.copy2(KIT_DIR / "short_starter.html", ch1)

    treat = proj / "TREATMENT.md"
    if force or not treat.exists():
        treat.write_text(
            f"# Simple Chart Economic Explainer (Short 9:16) — {title}\n\n"
            f"- **Style:** `studio/styles/2d/simple-chart-econ-explainer/STYLE.md` (Short format -> `studio/styles/2d/weird-protocol-shorts/STYLE.md`)\n"
            f"- **Canvas:** `1080×1920 @ 24fps` · **100% pure `#FFFFFF` white canvas** (zero dark cards, zero dot-grid, zero subtitle bars)\n"
            f"- **Voice:** British Clear 2 (`voice_ku4zdthyaei6`, Key #1, natural `1.00×`)\n"
            f"- **Music:** **NONE** (strictly user-locked — pass `--no-music`)\n"
            f"- **SFX:** 8–10 sparse warm cartoon/paper micro-pops (`scee-pro-v1`) at `--sfx-rel-db -25` (no `cinema_boom` / `glass_crack`)\n\n"
            f"## Pipeline Commands\n\n"
            f"1. **Word alignment (script-forced Whisper):**\n"
            f"   ```powershell\n"
            f"   python lab/kit/wp_whisper.py projects/{proj.name}/audio/master_vo.wav --script projects/{proj.name}/audio/script.txt --out projects/{proj.name}/audio/master_words.json\n"
            f"   ```\n"
            f"2. **Visual QC:**\n"
            f"   ```powershell\n"
            f"   python lab/kit/reva_render.py qc projects/{proj.name}/ch1.html --size 1080x1920 --gl none\n"
            f"   ```\n"
            f"3. **Master audio mix (NO music, calibrated `-25 dB` speech-ducked SFX):**\n"
            f"   ```powershell\n"
            f"   python lab/kit/wp_master_mix.py projects/{proj.name} --chapters 1 --vo audio/master_vo.wav --no-music --sfx-rel-db -25 --out audio/master_mix.wav\n"
            f"   ```\n",
            encoding="utf-8",
        )


def scaffold_long(proj: Path, slug: str, title: str, chapters: int, target_min: float, force: bool) -> None:
    cmd = [
        sys.executable, str(WP_NEW), slug,
        "--chapters", str(chapters),
        "--title", title,
        "--target-min", str(target_min),
    ]
    if force:
        cmd.append("--force")
    subprocess.run(cmd, check=True)
    shutil.copy2(KIT_DIR / "scee_draw.js", proj / "shared" / "scee_draw.js")
    starter = proj / "scee_starter.html"
    if force or not starter.exists():
        shutil.copy2(KIT_DIR / "long_starter.html", starter)


def main() -> int:
    ap = argparse.ArgumentParser(description="Scaffold a Simple Chart Economic Explainer project (short or long).")
    ap.add_argument("slug", help="Project folder slug under projects/<slug>")
    ap.add_argument("--format", required=True, choices=["short", "long"], help="Target format: short (9:16) or long (16:9)")
    ap.add_argument("--title", default="", help="Working video title")
    ap.add_argument("--chapters", type=int, default=6, help="Chapter count for long format (default: 6)")
    ap.add_argument("--target-min", type=float, default=12.0, help="Target runtime in minutes for long format (default: 12.0)")
    ap.add_argument("--force", action="store_true", help="Allow refreshing/overwriting existing project files")
    args = ap.parse_args()

    proj = ROOT / "projects" / args.slug
    if proj.exists() and not args.force:
        print(f"ERROR: {proj} already exists. Pass --force to refresh.", file=sys.stderr)
        return 1

    title = args.title or args.slug.replace("-", " ").title()
    if args.format == "short":
        scaffold_short(proj, title, force=args.force)
        print(f"SCEE_SHORT_READY -> {proj} (ch1.html + shared/scee_draw.js + 40 sprites)")
    else:
        scaffold_long(proj, args.slug, title, args.chapters, args.target_min, force=args.force)
        print(f"SCEE_LONG_READY -> {proj} (scee_starter.html + shared/scee_draw.js + Weird Protocol 6-channel kit)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
