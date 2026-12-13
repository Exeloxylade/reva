#!/usr/bin/env python3
"""
scee_new.py — Project scaffolder for Weird Protocol Finance Channel (Short 9:16 & Long 16:9).

Usage:
  Short: python studio/styles/2d/weird-protocol-finance-channel/kit/scee_new.py <slug> --format short --title "My Short"
  Long:  python studio/styles/2d/weird-protocol-finance-channel/kit/scee_new.py <slug> --format long --title "My Episode" --chapters 6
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
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
import style_registry as SR  # noqa: E402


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

    sys.path.insert(0, str(WP_NEW.parent))
    from reva_brief import prepare
    prepare(proj, target_sec=56.0)
    lock = SR.write_project_lock(proj, "weird-protocol-shorts", fmt="short", status="active")
    prof = SR.load_style_profile(lock["style_id"], fmt="short")
    aud_cfg = prof.get("audio") or {}
    sfx_db = aud_cfg.get("sfx_rel_db", -9.5)
    duck_txt = "speech-ducked" if aud_cfg.get("ducking") else "ZERO ducking"
    treat = proj / "TREATMENT.md"
    if force or not treat.exists():
        treat.write_text(
            f"# Weird Protocol Finance Channel (Short 9:16) — {title}\n\n"
            f"- **Pinned Style Lockfile (`project.json`):** `{lock['style_id']}` v{lock['style_version']} (SHA `{lock['style_sha256'][:12]}`)\n"
            f"- **Canvas:** `1080×1920 @ 24fps` · **100% pure `#FFFFFF` white canvas** (zero dark cards, zero dot-grid, zero subtitle bars)\n"
            f"- **Target Runtime:** `~56 s` (script estimate `~150–160 words` @ natural `1.00×` `~165 WPM`; once VO is generated, keep `1.00×` natural speed — never apply `atempo`)\n"
            f"- **Voice:** British Clear 2 (`{aud_cfg.get('voice_id', 'voice_ku4zdthyaei6')}`, natural `1.00×` — never time-stretch)\n"
            f"- **Music:** **NONE** (`allow_music: false` locked in `style.json`)\n"
            f"- **SFX (auto-loaded from `style.json`):** `{sfx_db} dB` vs VO ({duck_txt}), `{aud_cfg.get('lufs_target', -18.5)} LUFS`\n\n"
            f"## Before writing\nRead studio/SCRIPTING.md and run `python reva.py brief projects/{proj.name}`. The writing agent fills script_brief.json with the viewer question, fresh angle, evidence, visual proof and payoff before drafting. Check the spoken opening and ending against it before TTS.\n\n"
            f"## Pipeline Commands (Autonomous Anti-Slop & Style-Boundary Gates)\n\n"
            f"0. **Gate 0–1 Script Anti-Slop & Channel Memory (BEFORE TTS):**\n"
            f"   ```powershell\n"
            f"   python reva.py gate projects/{proj.name} --stage script\n"
            f"   ```\n"
            f"1. **Word alignment (script-forced Whisper) + Gate 2 Voice Dynamics QC:**\n"
            f"   ```powershell\n"
            f"   python lab/kit/wp_whisper.py projects/{proj.name}/audio/master_vo.wav --script projects/{proj.name}/audio/script.txt --out projects/{proj.name}/audio/master_words.json\n"
            f"   python reva.py gate projects/{proj.name} --stage audio --audition\n"
            f"   ```\n"
            f"2. **Gate 3 Visual Anti-Slop + Style Boundary Gate + Live Preview:**\n"
            f"   ```powershell\n"
            f"   python lab/kit/reva_render.py qc projects/{proj.name}/ch1.html --size 1080x1920 --gl none\n"
            f"   python reva.py gate projects/{proj.name} --stage style\n"
            f"   python reva.py preview projects/{proj.name}\n"
            f"   ```\n"
            f"3. **Master audio mix (profile-driven from `project.json` -> `style.json`) + Final Scorecard:**\n"
            f"   ```powershell\n"
            f"   python lab/kit/wp_master_mix.py projects/{proj.name} --chapters 1 --vo audio/master_vo.wav --out audio/master_mix.wav\n"
            f"   python reva.py gate projects/{proj.name} --stage final\n"
            f"   ```\n",
            encoding="utf-8",
        )


def scaffold_long(proj: Path, slug: str, title: str, chapters: int, target_min: float, force: bool, with_short_canvas: bool = False) -> None:
    cmd = [
        sys.executable, str(WP_NEW), slug,
        "--chapters", str(chapters),
        "--title", title,
        "--target-min", str(target_min),
    ]
    if force:
        cmd.append("--force")
    subprocess.run(cmd, check=True)
    if with_short_canvas:
        shutil.copy2(KIT_DIR / "scee_draw.js", proj / "shared" / "scee_draw.js")
    starter = proj / "fusion_starter.html"
    if force or not starter.exists():
        shutil.copy2(KIT_DIR / "long_starter.html", starter)


def main() -> int:
    ap = argparse.ArgumentParser(description="Scaffold a Weird Protocol Finance Channel project (short or long).")
    ap.add_argument("slug", help="Project folder slug under projects/<slug>")
    ap.add_argument("--format", required=True, choices=["short", "long"], help="Target format: short (9:16) or long (16:9)")
    ap.add_argument("--title", default="", help="Working video title")
    ap.add_argument("--chapters", type=int, default=6, help="Chapter count for long format (default: 6)")
    ap.add_argument("--target-min", type=float, default=12.0, help="Target runtime in minutes for long format (default: 12.0)")
    ap.add_argument("--with-short-canvas", action="store_true", help="Opt-in: also copy scee_draw.js into Long shared/ (omitted by default to prevent Long/Short engine mixing)")
    ap.add_argument("--force", action="store_true", help="Allow refreshing/overwriting existing project files")
    args = ap.parse_args()

    proj = ROOT / "projects" / args.slug
    if proj.exists() and not args.force:
        print(f"ERROR: {proj} already exists. Pass --force to refresh.", file=sys.stderr)
        return 1

    title = args.title or args.slug.replace("-", " ").title()
    if args.format == "short":
        scaffold_short(proj, title, force=args.force)
        print(f"SCEE_SHORT_READY -> {proj} (pinned style=weird-protocol-shorts | ch1.html + shared/scee_draw.js + 40 sprites)")
    else:
        scaffold_long(proj, args.slug, title, args.chapters, args.target_min, force=args.force, with_short_canvas=args.with_short_canvas)
        print(f"SCEE_LONG_READY -> {proj} (pinned style=weird-protocol | fusion_starter.html + fusion_style.css + weird_protocol_kit.js)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
