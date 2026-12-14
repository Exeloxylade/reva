#!/usr/bin/env python3
"""lens_ops.py — Lightweight Transcript-to-Channel-Story-Lens CLI (`reva lens`).

Captures a channel's Step 0+1 creative identity (what ingredients to hunt in research,
hook shape, explanation style, story turns, voice/humor, boundaries) in one short,
human-readable `studio/lenses/<slug>.md` file — zero rigid JSON rules or percentages.

Usage:
  py -3.12 reva.py lens init <slug>
  py -3.12 reva.py lens pull <slug> <url-or-file-or-study> [...]
  py -3.12 reva.py lens show <slug-or-project-dir>
  py -3.12 reva.py lens list
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from . import _common as C
from . import style_registry as SR

ROOT = Path(__file__).resolve().parents[1]

_TURN_RE = re.compile(
    r"\b(?:wait|but|except|however|until|instead|turns out|here'?s the (?:thing|catch|twist|weird part|problem|crazy part)|problem is|the weird part|the funny part|spoiler)\b",
    re.I,
)
_ANALOGY_RE = re.compile(
    r"\b(?:imagine|picture this|think of|suppose|let'?s say|pretend|like a|basically like|same way)\b",
    re.I,
)
_RECEIPT_RE = re.compile(
    r"\b(?:filing|filings|sec|10-[kq]|fomc|fred|chart|graph|report|statement|footnote|page \d+|balance sheet|earnings|quarterly|annual report|data shows)\b",
    re.I,
)
_NUMBER_RE = re.compile(r"(?:\$|€|£)?\b\d+(?:[.,]\d+)?(?:\s*(?:%|percent|billion|million|trillion|thousand|[bmk]\b))?", re.I)


def lenses_root(studio_root: str | Path | None = None) -> Path:
    return SR.default_studio_root(studio_root) / "lenses"


def _style_family(style_id: str) -> str:
    sid = (style_id or "").strip().lower()
    if sid in ("weird-protocol", "weird-protocol-shorts", "weird-protocol-finance-channel", "master-econ-fusion"):
        return "weird-protocol"
    return sid


def _is_url(raw: str) -> bool:
    return bool(re.match(r"^https?://", (raw or "").strip(), re.I))


def _clean_display_name(slug: str, explicit: str = "") -> str:
    if explicit and explicit.strip():
        return explicit.strip()
    return " ".join(w.capitalize() for w in re.split(r"[-_]+", slug) if w)


def _lens_template(slug: str, display_name: str, *, notes_rel: str = "") -> str:
    title = _clean_display_name(slug, display_name)
    notes_line = (
        f"\n> Raw transcript study notes: `{notes_rel}`\n" if notes_rel else "\n"
    )
    return (
        f"# Channel Story Lens — {title}\n\n"
        "> Short creative compass for **Step 0+1 (Research + Title + Hook + Script + Narration)**.\n"
        "> Keep this light (~20 lines). Use it to guide what ingredients you hunt for and keep every episode in the same voice — never turn it into rigid percentages or a stiff checklist.\n"
        f"{notes_line}\n"
        "## 1. Ingredients to Hunt During Research\n"
        "- What specific contradiction, receipt, mechanism, or everyday example makes a topic fit this channel?\n\n"
        "## 2. Signature Hook (0–10s)\n"
        "- How does this channel create an immediate curiosity itch in the first 2–3 sentences?\n\n"
        "## 3. Explanation Lens\n"
        "- How does this channel make hard ideas click (analogy-first, receipt-first, or receipt -> simple analogy)? What boring details do we deliberately skip?\n\n"
        "## 4. Story Turns & Payoff\n"
        "- How do we reopen curiosity before tension drops (`Wait / But / Except...`), and what concrete one-sentence \"aha!\" does the viewer leave with?\n\n"
        "## 5. Voice, Humor & Boundaries\n"
        "- **Voice:** Who is speaking and what is their attitude?\n"
        "- **Humor:** How do jokes land naturally (contrast, dry understatement, absurd analogy)?\n"
        "- **Never sound like:** 2–3 habits from other channels to keep out so this channel stays unmistakably itself.\n"
    )


def find_lens_for_style(
    style_id: str,
    *,
    fmt: str | None = None,
    studio_root: str | Path | None = None,
) -> tuple[Path | None, str]:
    """Resolve `LENS.md` for a style slug without mutating locked styles.

    Search order:
      1. `studio/lenses/<slug>.md`
      2. `<style_dir>/LENS.md` (unlocked/sandbox style-local lens)
      3. Routed format / `extends` parent style's lens
      4. Style-family lens (e.g. `weird-protocol-*` -> `studio/lenses/weird-protocol.md`)
    """
    raw = (style_id or "").strip()
    if not raw:
        return None, ""
    lroot = lenses_root(studio_root)

    # Direct file path support
    direct = Path(raw)
    if direct.is_file():
        return direct.resolve(), f"path:{direct.name}"

    try:
        clean = SR.slugify(raw.split("/")[-1])
    except ValueError:
        return None, ""

    candidates: list[tuple[str, str]] = [(clean, f"lens:{clean}")]
    style_dirs: list[tuple[Path, str]] = []

    try:
        prof = SR.load_style_profile(raw, fmt=fmt, studio_root=studio_root)
        pid = str(prof.get("id") or clean).strip().lower()
        if pid and pid != clean:
            candidates.insert(0, (pid, f"lens:{pid}"))
        if prof.get("_dir"):
            style_dirs.append((Path(prof["_dir"]), f"style:{pid}"))
        ext = str(prof.get("extends") or "").strip().lower()
        if ext and ext not in {c[0] for c in candidates}:
            candidates.append((ext, f"extends:{ext}"))
            try:
                pdir = SR.find_style_dir(ext, studio_root=studio_root)
                style_dirs.append((pdir, f"style:{ext}"))
            except FileNotFoundError:
                pass
    except FileNotFoundError:
        pass

    fam = _style_family(candidates[0][0])
    if fam and fam not in {c[0] for c in candidates}:
        candidates.append((fam, f"family:{fam}"))

    # 1. Check studio/lenses/<slug>.md for exact/routed slug first
    first_slug, first_label = candidates[0]
    p0 = lroot / f"{first_slug}.md"
    if p0.is_file():
        return p0.resolve(), first_label

    # 2. Check style-local LENS.md (e.g. sandbox style)
    if style_dirs:
        local = style_dirs[0][0] / "LENS.md"
        if local.is_file():
            return local.resolve(), style_dirs[0][1]

    # 3. Check remaining studio/lenses/ fallbacks (original slug, extends, family)
    for slug_c, label_c in candidates[1:]:
        pc = lroot / f"{slug_c}.md"
        if pc.is_file():
            return pc.resolve(), label_c

    # 4. Check parent style-local LENS.md
    for sdir, label_s in style_dirs[1:]:
        ploc = sdir / "LENS.md"
        if ploc.is_file():
            return ploc.resolve(), label_s

    return None, ""


def resolve_lens_for_project(
    project_dir: str | Path,
    *,
    explicit_lens: str | None = None,
    explicit_style: str | None = None,
    studio_root: str | Path | None = None,
) -> tuple[Path | None, str, str]:
    """Resolve `(lens_path, lens_source, resolved_style_id)` for a project directory."""
    proj = Path(project_dir).resolve()

    if explicit_lens:
        lp, src = find_lens_for_style(explicit_lens, studio_root=studio_root)
        return lp, src, explicit_style or explicit_lens

    proj_lens = proj / "LENS.md"
    style_id = explicit_style or ""
    fmt = None
    try:
        lock, prof, _ = SR.resolve_project_style(
            proj,
            explicit_style=explicit_style,
            studio_root=studio_root,
        )
        style_id = str(prof.get("id") or (lock or {}).get("style_id") or style_id)
        fmt = (lock or {}).get("format") or prof.get("format")
    except FileNotFoundError:
        pass

    if proj_lens.is_file():
        return proj_lens.resolve(), f"project:{proj.name}/LENS.md", style_id

    if style_id:
        lp, src = find_lens_for_style(style_id, fmt=fmt, studio_root=studio_root)
        return lp, src, style_id

    return None, "", ""


def init_lens(
    slug: str,
    *,
    display_name: str = "",
    studio_root: str | Path | None = None,
    force: bool = False,
    notes_rel: str = "",
) -> Path:
    clean = SR.slugify(slug)
    lroot = lenses_root(studio_root)
    lroot.mkdir(parents=True, exist_ok=True)
    dst = lroot / f"{clean}.md"
    if dst.is_file() and not force:
        return dst.resolve()
    dst.write_text(_lens_template(clean, display_name, notes_rel=notes_rel), encoding="utf-8")
    return dst.resolve()


def list_lenses(studio_root: str | Path | None = None) -> list[dict[str, Any]]:
    sroot = SR.default_studio_root(studio_root)
    lroot = lenses_root(sroot)
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()

    if lroot.is_dir():
        for p in sorted(lroot.glob("*.md"), key=lambda x: x.name):
            slug = p.stem
            seen.add(slug)
            src_dir = lroot / slug / "sources"
            src_count = len(list(src_dir.glob("*.txt"))) if src_dir.is_dir() else 0
            first_h1 = ""
            for ln in p.read_text(encoding="utf-8-sig", errors="replace").splitlines():
                if ln.strip().startswith("# "):
                    first_h1 = ln.strip()[2:].strip()
                    break
            rows.append({
                "slug": slug,
                "title": first_h1 or slug,
                "path": str(p.resolve()),
                "scope": "studio/lenses",
                "pulled_transcripts": src_count,
            })

    for slug, bucket, sdir in SR.iter_style_dirs(sroot):
        loc = sdir / "LENS.md"
        if loc.is_file():
            rows.append({
                "slug": slug,
                "title": slug,
                "path": str(loc.resolve()),
                "scope": f"style/{bucket or 'root'}",
                "pulled_transcripts": 0,
            })
    return rows


def _summarize_transcript(
    text: str,
    *,
    title: str = "",
    url: str = "",
    duration_sec: float = 0.0,
    cues: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    clean_text = " ".join((text or "").split())
    words = clean_text.split()
    wc = len(words)
    wpm = round((wc / (duration_sec / 60.0)), 1) if duration_sec and duration_sec >= 5.0 and wc else None

    hook_60 = " ".join(words[:60]) + (" ..." if wc > 60 else "")
    ending_50 = ("... " if wc > 50 else "") + " ".join(words[-50:]) if wc else ""

    # Split into rough sentence chunks for readable observational snippets
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean_text) if s.strip()]
    turn_hits: list[str] = []
    for s in sents:
        if _TURN_RE.search(s):
            turn_hits.append(s[:180])
            if len(turn_hits) >= 8:
                break
    if not turn_hits and cues:
        for c in cues:
            t_txt = str(c.get("text") or "").strip()
            if _TURN_RE.search(t_txt):
                turn_hits.append(f"[{C.fmt_ts(c.get('start', 0))}] {t_txt[:160]}")
                if len(turn_hits) >= 8:
                    break

    analogy_count = len(_ANALOGY_RE.findall(clean_text))
    receipt_count = len(_RECEIPT_RE.findall(clean_text))
    number_count = len(_NUMBER_RE.findall(clean_text))
    question_count = clean_text.count("?")

    mins = max(0.5, (duration_sec / 60.0) if duration_sec and duration_sec > 0 else (wc / 155.0 if wc else 1.0))
    return {
        "title": title,
        "url": url,
        "duration_sec": round(float(duration_sec or 0.0), 1),
        "words": wc,
        "approx_wpm": wpm,
        "hook_60w": hook_60,
        "ending_50w": ending_50,
        "numbers_per_min": round(number_count / mins, 1),
        "analogy_cues": analogy_count,
        "receipt_cues": receipt_count,
        "questions": question_count,
        "turn_snippets": turn_hits,
    }


def _load_local_source(src_path: Path) -> list[dict[str, Any]]:
    """Read a local .vtt/.srt/.txt/.md file or an existing REVA study directory."""
    if src_path.is_dir():
        ref_dir = src_path / "ref" if (src_path / "ref").is_dir() else src_path
        tr_json = ref_dir / "transcript.json"
        tr_txt = ref_dir / "transcript.txt"
        title = src_path.name
        url = ""
        dur = 0.0
        st_json = src_path / "study.json"
        if st_json.is_file():
            try:
                st = json.loads(st_json.read_text(encoding="utf-8-sig"))
                title = str(st.get("title") or title)
                url = str(st.get("source") or st.get("url") or "")
                dur = float(st.get("duration") or 0.0)
            except Exception:
                pass
        if tr_json.is_file():
            data = json.loads(tr_json.read_text(encoding="utf-8-sig"))
            cues = data.get("cues") or []
            text = str(data.get("text") or " ".join(c.get("text", "") for c in cues))
            dur = dur or float(data.get("duration") or data.get("talk_span_sec") or 0.0)
            return [{"id": SR.slugify(src_path.name), "title": title, "url": url, "duration": dur, "text": text, "cues": cues}]
        if tr_txt.is_file():
            text = tr_txt.read_text(encoding="utf-8-sig", errors="replace")
            return [{"id": SR.slugify(src_path.name), "title": title, "url": url, "duration": dur, "text": text, "cues": []}]
        sub = C.pick_subtitle_file(str(ref_dir))
        if sub:
            parsed = C.parse_subtitles(sub)
            return [{"id": SR.slugify(src_path.name), "title": title, "url": url, "duration": dur or parsed["talk_span_sec"], "text": parsed["text"], "cues": parsed["cues"]}]
        raise FileNotFoundError(f"No transcript found inside study directory: {src_path}")

    ext = src_path.suffix.lower()
    if ext in (".vtt", ".srt"):
        parsed = C.parse_subtitles(str(src_path))
        return [{
            "id": SR.slugify(src_path.stem),
            "title": src_path.stem,
            "url": "",
            "duration": parsed["talk_span_sec"],
            "text": parsed["text"],
            "cues": parsed["cues"],
        }]
    text = src_path.read_text(encoding="utf-8-sig", errors="replace")
    return [{
        "id": SR.slugify(src_path.stem),
        "title": src_path.stem,
        "url": "",
        "duration": 0.0,
        "text": text,
        "cues": [],
    }]


def _pull_url_subtitles(url: str, *, lang: str = "en", max_videos: int = 5) -> list[dict[str, Any]]:
    """Fast transcript-only pull via yt-dlp (`--skip-download`, zero video bytes)."""
    yt_dlp = shutil.which("yt-dlp")
    if yt_dlp:
        base_cmd = [yt_dlp]
    else:
        base_cmd = [sys.executable, "-m", "yt_dlp"]

    sub_langs = f"{lang}.*,{lang},en-orig,en.*,en" if lang and lang != "en" else "en-orig,en.*,en"
    items: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="reva_lens_") as td:
        out_tpl = os.path.join(td, "%(id)s.%(ext)s")
        cmd = [
            *base_cmd,
            "--skip-download",
            "--write-subs",
            "--write-auto-subs",
            "--sub-langs", sub_langs,
            "--sub-format", "vtt/srt/best",
            "--write-info-json",
            "--no-warnings",
            "--ignore-errors",
            "--playlist-end", str(max(1, int(max_videos))),
            "-o", out_tpl,
            url,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        tdp = Path(td)
        info_files = sorted(tdp.glob("*.info.json"))
        sub_files = sorted(list(tdp.glob("*.vtt")) + list(tdp.glob("*.srt")))

        if not info_files and not sub_files:
            err = (proc.stderr or proc.stdout or "").strip()[-400:]
            raise RuntimeError(f"yt-dlp could not fetch subtitles for {url}: {err or 'no subtitles available'}")

        by_id: dict[str, dict[str, Any]] = {}
        for inf in info_files:
            try:
                meta = json.loads(inf.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                continue
            vid = str(meta.get("id") or inf.name.split(".")[0])
            by_id[vid] = {
                "id": vid,
                "title": str(meta.get("title") or vid),
                "url": str(meta.get("webpage_url") or url),
                "duration": float(meta.get("duration") or 0.0),
                "channel": str(meta.get("channel") or meta.get("uploader") or ""),
            }

        # Group subtitle files by video id prefix
        subs_by_id: dict[str, list[Path]] = {}
        for sf in sub_files:
            vid = sf.name.split(".")[0]
            subs_by_id.setdefault(vid, []).append(sf)

        all_ids = list(dict.fromkeys(list(by_id.keys()) + list(subs_by_id.keys())))
        for vid in all_ids[:max_videos]:
            cands = subs_by_id.get(vid) or []
            if not cands:
                continue
            # Prefer exact lang / -orig over translated auto-subs
            def _rank(p: Path) -> tuple[int, str]:
                nm = p.name.lower()
                if f".{lang}-orig." in nm or ".en-orig." in nm:
                    return (0, nm)
                if f".{lang}." in nm or ".en." in nm:
                    return (1, nm)
                return (2, nm)
            best_sub = sorted(cands, key=_rank)[0]
            parsed = C.parse_subtitles(str(best_sub))
            if not parsed["text"]:
                continue
            meta = by_id.get(vid) or {"id": vid, "title": vid, "url": url, "duration": 0.0}
            items.append({
                "id": vid,
                "title": meta["title"],
                "url": meta["url"],
                "duration": meta["duration"] or parsed["talk_span_sec"],
                "text": parsed["text"],
                "cues": parsed["cues"],
            })

    if not items:
        raise RuntimeError(f"No readable captions/subtitles found for {url}")
    return items


def _render_study_notes(slug: str, display_name: str, summaries: list[dict[str, Any]]) -> str:
    title = _clean_display_name(slug, display_name)
    lines = [
        f"# Transcript Study Notes — {title}",
        "",
        f"Pulled {len(summaries)} transcript(s) on {datetime.date.today().isoformat()}. "
        "Scan the opening hooks, turns, and signals side-by-side to distill the short 5-section Channel Lens in `../"
        f"{slug}.md`.",
        "",
        "| # | Title | Dur | Words | ~WPM | Numbers/min | Analogy cues | Receipt/Chart cues | Questions |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for i, s in enumerate(summaries, 1):
        dur_lbl = C.fmt_ts(s["duration_sec"]) if s["duration_sec"] > 0 else "—"
        wpm_lbl = f"{s['approx_wpm']:.0f}" if s["approx_wpm"] else "—"
        safe_t = (s["title"] or f"Video {i}").replace("|", "/")[:48]
        lines.append(
            f"| {i} | {safe_t} | {dur_lbl} | {s['words']} | {wpm_lbl} | "
            f"{s['numbers_per_min']} | {s['analogy_cues']} | {s['receipt_cues']} | {s['questions']} |"
        )

    lines.append("")
    for i, s in enumerate(summaries, 1):
        lines.append(f"## {i}. {s['title'] or f'Transcript {i}'}")
        if s.get("url"):
            lines.append(f"- **Source:** {s['url']}")
        if s.get("source_file"):
            lines.append(f"- **Transcript:** `sources/{s['source_file']}`")
        lines.append(f"- **Opening (~60 words):** {s['hook_60w'] or '(empty)'}")
        lines.append(f"- **Ending (~50 words):** {s['ending_50w'] or '(empty)'}")
        if s.get("turn_snippets"):
            lines.append("- **Spotted pivots / re-hooks:**")
            for sn in s["turn_snippets"][:6]:
                lines.append(f"  - {sn}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def pull_lens(
    slug: str,
    sources: list[str],
    *,
    lang: str = "en",
    max_videos: int = 5,
    studio_root: str | Path | None = None,
    studies_root: str | Path | None = None,
    display_name: str = "",
    force_lens: bool = False,
) -> dict[str, Any]:
    """Pull transcripts from URLs, local subtitle/text files, or existing studies and build study_notes.md + LENS.md."""
    clean = SR.slugify(slug)
    lroot = lenses_root(studio_root)
    work_dir = lroot / clean
    src_dir = work_dir / "sources"
    src_dir.mkdir(parents=True, exist_ok=True)
    st_root = Path(studies_root).resolve() if studies_root else (ROOT / "studies")

    collected: list[dict[str, Any]] = []
    errors: list[str] = []

    for raw in sources:
        item = (raw or "").strip()
        if not item:
            continue
        try:
            if _is_url(item):
                collected.extend(_pull_url_subtitles(item, lang=lang, max_videos=max_videos))
            else:
                p = Path(item)
                if not p.exists() and (st_root / item).is_dir():
                    p = st_root / item
                if not p.exists():
                    raise FileNotFoundError(f"Source not found (not a URL, file, or study): {item}")
                collected.extend(_load_local_source(p))
        except Exception as exc:
            errors.append(f"{item}: {exc}")

    if not collected:
        raise RuntimeError("No transcripts could be extracted." + (f" Errors: {'; '.join(errors)}" if errors else ""))

    summaries: list[dict[str, Any]] = []
    for idx, rec in enumerate(collected, 1):
        vid_slug = SR.slugify(str(rec.get("id") or f"clip-{idx}"))[:48]
        fname = f"{idx:02d}_{vid_slug}.txt"
        out_txt = src_dir / fname
        cues = rec.get("cues") or []
        if cues:
            body = "\n".join(f"[{C.fmt_ts(c.get('start', 0))}] {c.get('text', '')}" for c in cues) + "\n"
        else:
            body = (rec.get("text") or "").strip() + "\n"
        out_txt.write_text(body, encoding="utf-8")

        summ = _summarize_transcript(
            rec.get("text") or "",
            title=str(rec.get("title") or vid_slug),
            url=str(rec.get("url") or ""),
            duration_sec=float(rec.get("duration") or 0.0),
            cues=cues,
        )
        summ["source_file"] = fname
        summaries.append(summ)

    notes_path = work_dir / "study_notes.md"
    notes_path.write_text(_render_study_notes(clean, display_name, summaries), encoding="utf-8")

    manifest_path = work_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "slug": clean,
                "updated_at": datetime.date.today().isoformat(),
                "count": len(summaries),
                "sources": summaries,
                "errors": errors,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    lens_path = init_lens(
        clean,
        display_name=display_name,
        studio_root=studio_root,
        force=force_lens,
        notes_rel=f"{clean}/study_notes.md",
    )

    return {
        "slug": clean,
        "lens_path": str(lens_path),
        "notes_path": str(notes_path.resolve()),
        "sources_dir": str(src_dir.resolve()),
        "pulled": len(summaries),
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="reva lens",
        description="Lightweight Channel Story Lens manager (transcript pull -> 1-page LENS.md -> reva brief).",
    )
    ap.add_argument("--studio-dir", default=None, help="Override studio directory (default: ./studio)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Create a clean 1-page studio/lenses/<slug>.md starter")
    p_init.add_argument("slug", help="Style or channel slug (e.g. weird-protocol, primate-economics)")
    p_init.add_argument("--display-name", default="", help="Optional human title")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing lens file")

    p_pull = sub.add_parser("pull", help="Pull transcripts from 1-5 YouTube URLs, local files, or studies")
    p_pull.add_argument("slug", help="Style or channel slug to save under studio/lenses/<slug>")
    p_pull.add_argument("sources", nargs="+", help="YouTube URLs, local .vtt/.srt/.txt files, or study slugs/dirs")
    p_pull.add_argument("--lang", default="en", help="Preferred subtitle language code (default: en)")
    p_pull.add_argument("--max-videos", type=int, default=5, help="Max videos per playlist/channel URL (default: 5)")
    p_pull.add_argument("--display-name", default="", help="Optional human title")
    p_pull.add_argument("--force-lens", action="store_true", help="Reset existing LENS.md template")
    p_pull.add_argument("--json", action="store_true")

    p_show = sub.add_parser("show", help="Resolve and display the active Story Lens for a style or project")
    p_show.add_argument("target", help="Style slug (e.g. weird-protocol) or project path (e.g. projects/my-ep)")
    p_show.add_argument("--style", default=None, help="Optional style override when target is a project")
    p_show.add_argument("--json", action="store_true")

    p_list = sub.add_parser("list", help="List available Channel Story Lenses")
    p_list.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    sroot = args.studio_dir

    if args.cmd == "init":
        p = init_lens(args.slug, display_name=args.display_name, studio_root=sroot, force=args.force)
        print(f"LENS_READY -> {p}")
        return 0

    if args.cmd == "pull":
        res = pull_lens(
            args.slug,
            args.sources,
            lang=args.lang,
            max_videos=args.max_videos,
            studio_root=sroot,
            display_name=args.display_name,
            force_lens=args.force_lens,
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"=== REVA LENS PULL ({res['slug']}) ===")
            print(f"  transcripts pulled : {res['pulled']}")
            print(f"  study notes        : {res['notes_path']}")
            print(f"  channel lens       : {res['lens_path']}")
            if res["errors"]:
                print(f"  warnings ({len(res['errors'])})       : {'; '.join(res['errors'])}")
        return 0

    if args.cmd == "show":
        target = Path(args.target)
        if target.is_dir():
            lp, src, sid = resolve_lens_for_project(target, explicit_style=args.style, studio_root=sroot)
        else:
            sid = args.style or args.target
            lp, src = find_lens_for_style(sid, studio_root=sroot)
        if args.json:
            print(json.dumps({
                "found": bool(lp),
                "style_id": sid,
                "source": src,
                "path": str(lp) if lp else "",
                "content": lp.read_text(encoding="utf-8-sig") if lp else "",
            }, indent=2))
            return 0 if lp else 2
        if not lp:
            print(f"No Story Lens found for {args.target!r}. Create one with: py -3.12 reva.py lens init {sid}")
            return 2
        print(f"=== CHANNEL STORY LENS ({src}) -> {lp} ===\n")
        print(lp.read_text(encoding="utf-8-sig").rstrip())
        return 0

    if args.cmd == "list":
        rows = list_lenses(studio_root=sroot)
        if args.json:
            print(json.dumps(rows, indent=2))
            return 0
        print(f"=== REVA CHANNEL STORY LENSES ({len(rows)}) ===")
        if not rows:
            print("  (none yet — run `py -3.12 reva.py lens init <style>` or `reva lens pull <style> <url...>`)")
        for r in rows:
            extra = f" | {r['pulled_transcripts']} transcript(s)" if r["pulled_transcripts"] else ""
            print(f"  {r['slug']:30s} [{r['scope']}]{extra} -> {r['path']}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
