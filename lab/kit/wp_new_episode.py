#!/usr/bin/env python3
"""
wp_new_episode.py — Scaffold a brand-new Weird Protocol v3 2D documentary episode.

Usage:
  python lab/kit/wp_new_episode.py <slug> --chapters 6 --title "Working Title" --target-min 12
"""
import argparse
from pathlib import Path
from reva_brief import prepare
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STYLE_DIR = os.path.join(ROOT, "studio", "styles", "2d", "weird-protocol")
STYLE_ASSETS = os.path.join(STYLE_DIR, "assets")
KIT_DIR = os.path.join(ROOT, "lab", "kit")
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
import style_registry as SR  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="Scaffold a new Weird Protocol v3 episode workspace.")
    ap.add_argument("slug", help="Episode folder slug under projects/<slug>")
    ap.add_argument("--chapters", type=int, default=6, help="Number of visual chapters (default: 6)")
    ap.add_argument("--title", default="", help="Episode working title")
    ap.add_argument("--target-min", type=float, default=12.0, help="Target runtime in minutes (default: 12.0)")
    ap.add_argument("--style", default="weird-protocol", help="Locked style profile id (default: weird-protocol)")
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
        "audio/music",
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

    prepare(Path(proj), target_min=args.target_min)
    lock = SR.write_project_lock(proj, args.style, fmt="long", status="active")
    prof = SR.load_style_profile(lock["style_id"], fmt="long")
    aud_cfg = prof.get("audio") or {}
    vid_cfg = prof.get("video") or {}
    duck_txt = f"speech-ducked ({aud_cfg.get('ducking_db', -4.2)} dB)" if aud_cfg.get("ducking") else "ZERO ducking"
    title = args.title or args.slug.replace("-", " ").title()
    wpm = float(aud_cfg.get("planning_wpm", 150.0))
    est_words = round(args.target_min * wpm)
    treat_path = os.path.join(proj, "TREATMENT.md")
    if not os.path.exists(treat_path):
        ch_rows = "\n".join(
            f"| Ch{i} | `ch{i}.html` | TBD | TBD |"
            for i in range(1, args.chapters + 1)
        )
        with open(treat_path, "w", encoding="utf-8") as f:
            f.write(
                f"# Weird Protocol — {title}\n\n"
                f"- **Pinned Style Lockfile (`project.json`):** `{lock['style_id']}` v{lock['style_version']} (`{vid_cfg.get('size', '1920x1080')} @ {vid_cfg.get('fps', 24)}fps`, SHA `{lock['style_sha256'][:12]}`)\n"
                f"- **Visual Engine:** Build natively on `shared/fusion_style.css` + `shared/weird_protocol_kit.js` (6-Channel HTML/CSS/SVG Fusion — NEVER replace with Short canvas `scee_draw.js`!).\n"
                f"- **Target Runtime:** `~{args.target_min:.1f} min` (script estimate `~{est_words:,} words` @ natural `1.00×` `~{int(wpm)} WPM` — once VO is generated, keep `1.00×` natural speed; never apply `atempo`) · **Voice:** `{aud_cfg.get('voice_id', 'voice_ku4zdthyaei6')}`\n"
                f"- **Audio Profile (auto-loaded from `style.json` by `wp_master_mix.py`):** SFX `{aud_cfg.get('sfx_rel_db', -7.0)} dB` vs VO ({duck_txt}), Music `{aud_cfg.get('music_rel_db', -18.5)} dB` vs VO (CC0/Public Domain beds + hard silence drops, ZERO Suno), `{aud_cfg.get('lufs_target', -18.5)} LUFS`\n"
                f"- **Libraries:** `shared/sprites/` (40 PNGs: Little Weirdo + Support Cast) · `audio/music/` (CC0 beds) · `lab/kit/sfx_vault/` (49 ear-approved WAVs)\n\n"
                f"## Before writing\nRead studio/SCRIPTING.md and run `python reva.py brief projects/{args.slug}`. The writing agent fills script_brief.json with the viewer question, fresh angle, evidence, visual proof and payoff before drafting. Check the spoken opening and ending against it before TTS.\n\n"
                f"## Autonomous Anti-Slop & Style-Boundary Gates (Run Automatically Before Render)\n"
                f"- [ ] **Gate 0–1 (Before TTS):** `python reva.py gate projects/{args.slug} --stage script`\n"
                f"- [ ] **Gate 2 (Before Chapters):** `python reva.py gate projects/{args.slug} --stage audio --audition`\n"
                f"- [ ] **Gate 3 (Before Render):** `python lab/kit/reva_render.py qc projects/{args.slug}/ch1.html --size {vid_cfg.get('size', '1920x1080')} --gl none`\n"
                f"- [ ] **Style Boundary Gate:** `python reva.py gate projects/{args.slug} --stage style`\n"
                f"- [ ] **Live Browser Preview First:** `python reva.py preview projects/{args.slug}`\n"
                f"- [ ] **Post-Finish Review Board (Non-Blocking):** `projects/{args.slug}/qc/review_board.html`\n\n"
                f"| Ch | File | Window | Key Visual Moves |\n"
                f"|---|---|---|---|\n"
                f"{ch_rows}\n"
            )

    print(f"WEIRD_PROTOCOL_EPISODE_READY -> {proj} (pinned style={lock['style_id']})")


if __name__ == "__main__":
    main()
