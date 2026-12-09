#!/usr/bin/env python3
"""
scee_publish_kit.py — Hook-Aligned YouTube Upload Kit Generator for Simple Chart Economic Explainer.

Auto-extracts the exact opening hook, closing payoff, chapter timestamps (Long),
and exact CC-BY music credits (Long ONLY — omitted on Shorts) directly from the
finished project so Titles, Descriptions, and All-White #FFFFFF Thumbnails stay
100% faithful to the actual video.

Usage:
  Short: python studio/styles/2d/simple-chart-econ-explainer/kit/scee_publish_kit.py projects/<slug> --format short
  Long:  python studio/styles/2d/simple-chart-econ-explainer/kit/scee_publish_kit.py projects/<slug> --format long
"""
import argparse
import json
import re
import sys
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent
ROOT = KIT_DIR.parents[4]
MUSIC_MANIFEST = ROOT / "lab" / "kit" / "music_vault" / "manifest.json"


def fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60}:{s % 60:02d}"


def load_words(proj: Path, explicit: str | None) -> tuple[list[dict], float]:
    candidates = []
    if explicit:
        p = Path(explicit)
        candidates.append(p if p.is_absolute() else proj / p)
    else:
        candidates += [
            proj / "audio" / "master_words.json",
            proj / "qc" / "v4_words_scripted_test.json",
            proj / "audio" / "v4_words.json",
        ]
    for p in candidates:
        if p.is_file():
            data = json.loads(p.read_text(encoding="utf-8-sig"))
            words = data.get("words", data) if isinstance(data, dict) else data
            dur = float(data.get("dur", 0.0)) if isinstance(data, dict) else 0.0
            if not dur and words:
                dur = float(words[-1].get("end", words[-1].get("start", 0.0)))
            return words, dur
    return [], 0.0


def excerpt_words(words: list[dict], t_start: float, t_end: float) -> str:
    toks = []
    for w in words:
        st = float(w.get("start", w.get("t0", 0.0)))
        if t_start <= st <= t_end:
            tok = str(w.get("word", w.get("w", ""))).strip()
            if tok:
                toks.append(tok)
    return " ".join(toks)


def parse_treatment(proj: Path) -> tuple[str, list[tuple[str, str, str]]]:
    treat = proj / "TREATMENT.md"
    title = proj.name.replace("-", " ").title()
    chapters = []
    if not treat.is_file():
        return title, chapters
    lines = treat.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    for ln in lines:
        if ln.startswith("# "):
            title = ln[2:].strip()
            break
    for ln in lines:
        if ln.strip().startswith("|") and not re.match(r"^\|\s*-+", ln.strip()):
            cols = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cols) >= 4 and cols[0].lower() not in ("ch", "chapter", "#"):
                chapters.append((cols[0], cols[2], cols[3]))
    return title, chapters


def collect_music_credits(proj: Path) -> list[str]:
    cues_p = proj / "audio" / "master_music_cues.json"
    if not cues_p.is_file():
        return []
    cues_obj = json.loads(cues_p.read_text(encoding="utf-8-sig"))
    cues = cues_obj.get("cues", cues_obj) if isinstance(cues_obj, dict) else cues_obj
    beds = []
    for c in cues:
        if isinstance(c, dict) and c.get("bed") and c["bed"] not in beds:
            beds.append(c["bed"])
    tracks = {}
    if MUSIC_MANIFEST.is_file():
        tracks = (json.loads(MUSIC_MANIFEST.read_text(encoding="utf-8-sig")).get("tracks") or {})
    credits = []
    for bed in beds:
        meta = tracks.get(bed)
        if isinstance(meta, dict) and meta.get("credit"):
            credits.append(meta["credit"])
        else:
            credits.append(f"[VERIFY CREDIT BEFORE UPLOAD] Track bed '{bed}' not found in lab/kit/music_vault/manifest.json")
    return credits


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate a hook-aligned YouTube Upload Kit for SCEE videos.")
    ap.add_argument("project_dir", help="Project directory (e.g. projects/short-fed-nvidia-week)")
    ap.add_argument("--format", required=True, choices=["long", "short"], help="Target format: long (16:9) or short (9:16)")
    ap.add_argument("--words", default=None, help="Optional path to Whisper words JSON")
    ap.add_argument("--out", default="out/upload_kit.md", help="Output markdown path (relative to project_dir or absolute)")
    args = ap.parse_args()

    proj = Path(args.project_dir).resolve()
    if not proj.is_dir():
        print(f"ERROR: Project directory not found: {proj}", file=sys.stderr)
        return 1

    title, chapters = parse_treatment(proj)
    words, dur = load_words(proj, args.words)

    hook_window = 10.0 if args.format == "short" else 20.0
    hook_text = excerpt_words(words, 0.0, hook_window) if words else "[Run wp_whisper.py --script to auto-fill exact opening hook]"
    payoff_text = excerpt_words(words, max(0.0, dur - 15.0), dur + 1.0) if words and dur > 0 else "[Auto-filled from final 15s of master_words.json]"
    thumb_size = "1080×1920 (9:16 Vertical)" if args.format == "short" else "1280×720 (16:9 Widescreen)"

    lines = [
        f"# Upload Kit ({args.format.upper()}) — {title}",
        "",
        f"- **Project:** `{proj.name}` · **Format:** `{'Short 9:16' if args.format == 'short' else 'Long 16:9'}` · **Runtime:** `{fmt_mmss(dur) if dur else 'TBD'}`",
        "",
        "---",
        "",
        "## 1. Hook & Whole-Video Alignment Anchor (Check Before Writing Title or Thumbnail!)",
        f"- **Exact Opening Hook (`0:00–0:{int(hook_window):02d}`):**",
        f"  > {hook_text}",
        "- **Exact Closing Payoff (Final 15s):**",
        f"  > {payoff_text}",
        "- **Mandatory Alignment Check:**",
        "  - [ ] Title A/B options directly match BOTH the opening hook AND the full-video payoff (zero clickbait mismatch).",
        "  - [ ] Thumbnail visual directly mirrors a real chart, filing, or skit inside the video.",
        f"  - [ ] Thumbnail uses locked **All-White `#FFFFFF` style** (`{thumb_size}`), Little Weirdo focal reaction, bold 2–4 word hook text, zero dark clutter.",
        "",
        "---",
        "",
        "## 2. A/B Title Ideas (Craft Live Against Hook + Payoff Above)",
        "- **Option A (Curiosity / Hook Match):** `[Draft from opening hook above]`",
        "- **Option B (Sharp Contrast / Number):** `[Draft from hero stat + payoff above]`",
        "- **Option C (Punchy Short-Form / Direct):** `[Draft concise 45-60 char variant]`",
        "",
        "---",
        "",
        "## 3. YouTube Description Draft",
        "",
        "```text",
        "[2-sentence summary matching the opening hook and primary-source evidence shown in the video.]",
        "",
        "Sources shown in this video:",
        "- [Add exact .gov / SEC EDGAR / FRED / FOMC links shown on screen]",
    ]

    if args.format == "long":
        lines += ["", "Chapters:", "0:00 Hook"]
        if chapters:
            for ch, win, desc in chapters:
                lines.append(f"{win} {ch} — {desc}")
        else:
            lines.append("[Fill exact MM:SS chapter timestamps from rendered master]")
        credits = collect_music_credits(proj)
        lines += ["", "Music Credits:"]
        if credits:
            lines.extend(credits)
        else:
            lines.append("[No music cues detected — add exact track attribution if Long background music is used]")
    else:
        lines += ["", "#shorts #finance #economics #weirdprotocol"]

    lines += [
        "```",
        "",
        "---",
        "",
        "## 4. Tags & Pinned Comment",
        "- **Tags:** `weird protocol, simple chart economic explainer, economics explained, finance, [topic keywords]`",
        "- **Pinned Comment:** `[1-line witty follow-up question tying back to the closing payoff]`",
        "",
        "---",
        "",
        "## 5. Locked All-White Thumbnail Brief",
        f"- **Canvas:** Pure crisp `#FFFFFF` white background (`{thumb_size}`) matching our video whiteboard.",
        "- **Subject:** Little Weirdo reacting to the single clearest visual proof from the opening hook (1 bold hand-drawn chart OR real highlighted filing — never crowded).",
        "- **Text Overlay:** Max 2–4 bold words complementing (not repeating word-for-word) the Title.",
    ]

    out_p = Path(args.out)
    if not out_p.is_absolute():
        out_p = proj / out_p
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"UPLOAD_KIT_READY -> {out_p} (format={args.format}, words={len(words)}, dur={dur:.1f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
