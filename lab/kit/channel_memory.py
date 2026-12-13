#!/usr/bin/env python3
"""
channel_memory.py — Persistent Cross-Episode Memory & Repetition Detector for REVA.

Indexes completed projects under projects/ into lab/channel_memory.json so new episodes
are automatically checked for cross-video script recycling, repeated talking points,
and duplicate visual layouts (YouTube Inauthentic Content Policy protection).

Usage:
  python lab/kit/channel_memory.py rebuild
  python lab/kit/channel_memory.py check projects/<slug> [--script <path>] [--allow-companion <slug>]
  python lab/kit/channel_memory.py add projects/<slug> [--score 88]
  python lab/kit/channel_memory.py list
"""
import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MEMORY_PATH = ROOT / "lab" / "channel_memory.json"
RULES_PATH = Path(__file__).resolve().parent / "anti_slop_rules.json"
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
import style_registry as SR  # noqa: E402

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with",
    "by", "from", "up", "about", "into", "over", "after", "is", "are", "was", "were",
    "be", "been", "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "must", "can", "it", "its", "this", "that",
    "these", "those", "he", "him", "his", "she", "her", "they", "them", "their", "we",
    "us", "our", "you", "your", "i", "me", "my", "as", "if", "not", "no", "so", "just",
    "than", "then", "now", "when", "what", "why", "how", "who", "all", "out", "one",
    "two", "three", "just", "very", "more", "most", "still", "even", "here", "there",
    "like", "get", "got", "going", "make", "made", "take", "takes", "right", "back",
}


def load_rules() -> dict:
    if RULES_PATH.is_file():
        return json.loads(RULES_PATH.read_text(encoding="utf-8"))
    return {"memory": {"shingle_n": 4, "text_overlap_warn": 0.14, "text_overlap_fail": 0.22, "dhash_match_bits_max": 6}}


def normalize_text(text: str) -> str:
    text = text.lower().replace("’", "'")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[^a-z0-9$%'.\s-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text: str) -> list[str]:
    norm = normalize_text(text)
    return [t.strip("'.-") for t in norm.split() if len(t.strip("'.-")) >= 2]


def make_shingles(tokens: list[str], n: int = 4) -> set[str]:
    if len(tokens) < n:
        return set()
    return {" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def top_keywords(tokens: list[str], limit: int = 35) -> list[str]:
    counts: dict[str, int] = {}
    for t in tokens:
        if t in STOPWORDS or len(t) < 3:
            continue
        counts[t] = counts.get(t, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [k for k, _ in ranked[:limit]]


def split_sentences(text: str) -> list[str]:
    cleaned = re.sub(r"<[^>]+>", " ", text)
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+|\n+", cleaned) if len(p.strip()) >= 20]
    # Fallback for unpunctuated Whisper transcripts: chunk into 20-word windows
    if len(parts) <= 2 and len(cleaned.split()) >= 60:
        words = cleaned.split()
        parts = [" ".join(words[i:i + 20]) for i in range(0, len(words), 16) if len(words[i:i + 20]) >= 10]
    return parts


def _version(path):
    return [int(n) for n in re.findall(r"\d+", path.stem)]


def read_script(path):
    if path.suffix.lower() != ".json":
        text = path.read_text(encoding="utf-8-sig").strip()
        if path.name.endswith("_transcript.txt"):
            timed = re.findall(r"(?m)^\[\s*[\d.]+s ->\s*[\d.]+s\]\s*(.*)$", text)
            if timed:
                text = " ".join(timed)
        return text, []
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict) and isinstance(data.get("turns"), list):
        turns = data["turns"]
        if not turns or any(not isinstance(t, dict) or not isinstance(t.get("text"), str)
                            or not t["text"].strip() for t in turns):
            raise ValueError(f"Invalid or empty TTS turns in {path}")
        return "\n\n".join(t["text"].strip() for t in turns), turns
    words = data.get("words") if isinstance(data, dict) else data
    if not isinstance(words, list) or "script" in path.stem:
        raise ValueError(f"Expected narration turns in {path}")
    return " ".join(str(w.get("word", w.get("w", w.get("text", "")))).strip()
                    for w in words if isinstance(w, dict)), []


def canonical_input(proj_dir):
    """Resolve authored narration ahead of alignment artifacts. Never hide a broken master."""
    aud = proj_dir / "audio"
    for pattern in ("vo_script_v*.json", "vo_script.json", "master_tts_script_v*.json",
                    "master_tts_script.json", "tts_half_*.json", "script_v*.txt", "v*_script.txt", "script.txt",
                    "master_script.txt", "ch*_script.json", "ch*_transcript.txt",
                    "script_align_v*.txt", "script_align.txt", "vo_words.json",
                    "master_words_v*.json", "master_words.json"):
        paths = sorted(aud.glob(pattern), key=lambda p: (_version(p), p.name))
        if not paths:
            continue
        if not pattern.startswith(("ch", "tts_half_")):
            paths = paths[-1:]
        inputs = [read_script(path) for path in paths]
        if any(not text.strip() for text, _ in inputs):
            raise ValueError(f"Empty narration in {pattern}")
        return ("\n\n".join(text for text, _ in inputs),
                str(Path("audio") / (pattern if len(paths) > 1 else paths[0].name)),
                [turn for _, turns in inputs for turn in turns])
    return "", "", []


def find_canonical_script(proj_dir: Path) -> tuple[str, str]:
    text, source, _ = canonical_input(proj_dir)
    return text, source


def extract_title_and_format(proj_dir: Path) -> tuple[str, str]:
    slug = proj_dir.name
    fmt = "short" if slug.startswith("short-") or "short" in slug else "long"
    treat = proj_dir / "TREATMENT.md"
    title = slug.replace("-", " ").title()
    if treat.is_file():
        head = treat.read_text(encoding="utf-8", errors="replace")[:1200]
        m = re.search(r"^#\s+(.+)$", head, re.M)
        if m:
            title = m.group(1).strip()
        if "1080×1920" in head or "1080x1920" in head or "9:16" in head:
            fmt = "short"
        elif "showcase" in slug:
            fmt = "showcase"
    return title, fmt


def compute_dhash(im, hash_size: int = 8) -> str:
    """Compute a 64-bit difference hash (dHash) hex string for a PIL image."""
    gray = im.convert("L").resize((hash_size + 1, hash_size))
    px = list(gray.tobytes())
    bits = 0
    for row in range(hash_size):
        row_start = row * (hash_size + 1)
        for col in range(hash_size):
            bits = (bits << 1) | (1 if px[row_start + col] > px[row_start + col + 1] else 0)
    return f"{bits:016x}"


def hamming_hex(h1: str, h2: str) -> int:
    try:
        return (int(h1, 16) ^ int(h2, 16)).bit_count()
    except Exception:
        return 64


def extract_visual_hashes(proj_dir: Path, max_tiles: int = 12) -> list[str]:
    """Slice contact sheets / montages into tile dHashes for cross-episode visual dedup."""
    try:
        from PIL import Image
    except ImportError:
        return []

    sheet_candidates = []
    for sub in ("qc/qc_sheet.jpg", "qc/v5_polish/qc_sheet.jpg", "qc_v3/qc_sheet.jpg"):
        p = proj_dir / sub
        if p.is_file():
            sheet_candidates.append(p)
    out_dir = proj_dir / "out"
    if out_dir.is_dir():
        sheet_candidates.extend(sorted(out_dir.glob("*montage*.jpg"), reverse=True))

    hashes = []
    seen = set()
    for path in sheet_candidates[:2]:
        try:
            im = Image.open(path).convert("RGB")
            w, h = im.size
            # Infer rough grid (3x3, 4x4, or 3x1)
            if "montage" in path.name.lower():
                cols, rows = 4, 4
            elif h > w * 1.1:
                cols, rows = 3, 3
            elif w > h * 2.5:
                cols, rows = 3, 1
            else:
                cols, rows = 3, max(1, round((h / max(1, w)) * 3 * 1.6))
                rows = min(rows, 4)
            tw, th = w // cols, h // rows
            for r in range(rows):
                for c in range(cols):
                    if len(hashes) >= max_tiles:
                        break
                    crop = im.crop((c * tw, r * th + min(26, th // 8), (c + 1) * tw, (r + 1) * th))
                    # Skip mostly black empty montage cells
                    stat = list(crop.convert("L").resize((8, 8)).tobytes())
                    if (sum(stat) / len(stat)) < 10:
                        continue
                    dh = compute_dhash(crop)
                    if dh not in seen:
                        seen.add(dh)
                        hashes.append(dh)
        except Exception:
            continue
    return hashes


def is_companion_pair(slug_a: str, slug_b: str) -> bool:
    """Only exempt exact short-<slug> pairs automatically. Other promos must be explicit."""
    a, b = slug_a.lower(), slug_b.lower()
    return a == "short-" + b or b == "short-" + a


def story_plan(project):
    path = project / "script_brief.json"
    if not path.exists():
        return {}
    doc = json.loads(path.read_text(encoding="utf-8-sig"))
    return {key: doc[key] for key in ("angle", "payoff", "structure", "visual_proof") if doc.get(key)}


def build_project_entry(proj_dir: Path, score: int | None = None) -> dict | None:
    text, src = find_canonical_script(proj_dir)
    title, fmt = extract_title_and_format(proj_dir)
    rules = load_rules().get("memory", {})
    shingle_n = int(rules.get("shingle_n", 4))

    tokens = tokenize(text)
    shingles = sorted(make_shingles(tokens, shingle_n))
    # Cap stored shingles deterministically if giant, keeping full hash coverage
    shingle_hashes = sorted({hashlib.md5(s.encode("utf-8")).hexdigest()[:12] for s in shingles})
    sents = split_sentences(text)
    kw = top_keywords(tokens, 35)
    vhashes = extract_visual_hashes(proj_dir)

    if not tokens and not vhashes:
        return None

    lock = SR.read_project_lock(proj_dir) or {}
    sid = str(lock.get("style_id") or "")
    return {
        "slug": proj_dir.name,
        "title": title,
        "format": lock.get("format") or fmt,
        "style_id": sid,
        "style_family": SR.style_family(sid),
        "script_source": src,
        "story": story_plan(proj_dir),
        "word_count": len(tokens),
        "hook": sents[0][:220] if sents else "",
        "keywords": kw,
        "shingle_hashes": shingle_hashes,
        "sentences": sents[:160],
        "visual_dhashes": vhashes,
        "authenticity_score": score,
        "indexed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def load_memory(mem_path: Path = MEMORY_PATH) -> dict:
    if mem_path.is_file():
        mem = json.loads(mem_path.read_text(encoding="utf-8-sig"))
        if not isinstance(mem, dict) or not isinstance(mem.get("projects"), dict):
            raise ValueError("Invalid channel memory. Repair the index before continuing.")
        return mem
    return {"version": "2.0.0", "updated_at": "", "projects": {}}


def save_memory(mem: dict, mem_path: Path = MEMORY_PATH) -> None:
    mem["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    mem_path.parent.mkdir(parents=True, exist_ok=True)
    mem_path.write_text(json.dumps(mem, indent=2), encoding="utf-8")


def check_against_memory(
    slug: str,
    text: str,
    visual_hashes: list[str] | None = None,
    mem_path: Path = MEMORY_PATH,
    allow_companions: set[str] | None = None,
    ignore_slugs: set[str] | None = None,
    story: dict | None = None,
    style_id: str | None = None,
) -> dict:
    rules = load_rules().get("memory", {})
    shingle_n = int(rules.get("shingle_n", 4))
    warn_th = float(rules.get("text_overlap_warn", 0.14))
    fail_th = float(rules.get("text_overlap_fail", 0.22))
    dhash_max = int(rules.get("dhash_match_bits_max", 6))

    mem = load_memory(mem_path)
    projects = mem.get("projects", {})
    allow_companions = allow_companions or set()
    ignore_slugs = (ignore_slugs or set()) | {slug}
    cur_family = SR.style_family(style_id)

    tokens = tokenize(text)
    cur_shingles = make_shingles(tokens, shingle_n)
    cur_hashes = {hashlib.md5(s.encode("utf-8")).hexdigest()[:12] for s in cur_shingles}
    cur_kw = set(top_keywords(tokens, 35))
    cur_sents = split_sentences(text)
    cur_vhashes = visual_hashes or []

    matches = []
    companion_matches = []
    max_non_companion_score = 0.0

    for other_slug, entry in projects.items():
        if other_slug in ignore_slugs:
            continue
        other_family = entry.get("style_family") or SR.style_family(entry.get("style_id"))
        if cur_family and other_family and cur_family != other_family:
            continue
        other_hashes = set(entry.get("shingle_hashes", []))
        other_kw = set(entry.get("keywords", []))
        other_sents = entry.get("sentences", [])
        other_vhashes = entry.get("visual_dhashes", [])

        # Containment + Jaccard blend so a short overlapping section inside a long episode is still caught!
        shingle_inter = len(cur_hashes & other_hashes)
        shingle_containment = shingle_inter / max(1, min(len(cur_hashes), len(other_hashes))) if cur_hashes and other_hashes else 0.0
        shingle_jaccard = shingle_inter / max(1, len(cur_hashes | other_hashes)) if cur_hashes and other_hashes else 0.0
        kw_overlap = len(cur_kw & other_kw) / max(1, min(len(cur_kw), len(other_kw))) if cur_kw and other_kw else 0.0

        # Sentence-level topic/phrase echo finder (catches recycled talking points even when paraphrased)
        echoed_sentences = []
        for s_cur in cur_sents:
            c_set = {t for t in tokenize(s_cur) if t not in STOPWORDS and len(t) >= 3}
            if len(c_set) < 4:
                continue
            best_sim = 0.0
            best_other = ""
            for s_oth in other_sents:
                o_set = {t for t in tokenize(s_oth) if t not in STOPWORDS and len(t) >= 3}
                if len(o_set) < 4:
                    continue
                sim = len(c_set & o_set) / max(1, min(len(c_set), len(o_set)))
                if sim > best_sim:
                    best_sim = sim
                    best_other = s_oth
            if best_sim >= 0.58:
                echoed_sentences.append({
                    "similarity": round(best_sim, 2),
                    "current": s_cur[:160],
                    "previous": best_other[:160],
                })

        sent_echo_ratio = len(echoed_sentences) / max(1, len(cur_sents))

        # Visual dHash near-duplicates
        dup_visuals = 0
        for vh in cur_vhashes:
            if any(hamming_hex(vh, oh) <= dhash_max for oh in other_vhashes):
                dup_visuals += 1

        # Composite repetition score (0..1)
        combined = round(
            min(1.0, 0.45 * shingle_containment + 0.30 * sent_echo_ratio + 0.25 * max(0.0, kw_overlap - 0.15)),
            3,
        )

        companion = (other_slug in allow_companions) or is_companion_pair(slug, other_slug)
        repeated = []
        for key, value in (story or {}).items():
            if key not in ("angle", "payoff", "structure", "visual_proof") or not isinstance(value, str):
                continue
            current = set(tokenize(value)) - STOPWORDS
            past = set(tokenize(entry.get("story", {}).get(key, ""))) - STOPWORDS
            if len(current) >= 3 and len(current & past) / len(current | past) >= 0.65:
                repeated.append(key)
        rec = {
            "repeated_story_fields": repeated,
            "other_slug": other_slug,
            "other_title": entry.get("title", other_slug),
            "other_format": entry.get("format", "unknown"),
            "is_companion": companion,
            "overlap_score": combined,
            "shingle_containment": round(shingle_containment, 3),
            "shingle_jaccard": round(shingle_jaccard, 3),
            "keyword_overlap": round(kw_overlap, 3),
            "echoed_sentence_count": len(echoed_sentences),
            "echoed_samples": echoed_sentences[:5],
            "duplicate_visual_tiles": dup_visuals,
        }
        if companion:
            companion_matches.append(rec)
        else:
            if repeated or combined >= min(warn_th, fail_th, 0.08) or len(echoed_sentences) >= 2 or dup_visuals >= 2:
                matches.append(rec)
            if combined > max_non_companion_score:
                max_non_companion_score = combined

    matches.sort(key=lambda r: -r["overlap_score"])
    companion_matches.sort(key=lambda r: -r["overlap_score"])

    status = "PASS"
    reasons = []
    if max_non_companion_score >= fail_th:
        status = "FAIL"
        top = matches[0]
        reasons.append(
            f"HIGH_CROSS_EPISODE_OVERLAP: {top['overlap_score']:.0%} overlap with '{top['other_slug']}' "
            f"({top['echoed_sentence_count']} echoed thesis lines, {top['keyword_overlap']:.0%} shared topic terms)"
        )
    elif max_non_companion_score >= warn_th:
        status = "WARN"
        top = matches[0]
        reasons.append(
            f"MODERATE_CROSS_EPISODE_OVERLAP: {top['overlap_score']:.0%} overlap with '{top['other_slug']}' "
            f"({top['echoed_sentence_count']} echoed lines — verify fresh angle)"
        )

    for match in matches:
        repeated = match["repeated_story_fields"]
        if len(repeated) >= 2:
            if status == "PASS":
                status = "WARN"
            reasons.append(f"Similar {', '.join(repeated)} to {match['other_slug']}. Check what this episode adds.")
    dup_vis_hits = [m for m in matches if m["duplicate_visual_tiles"] >= 2]
    if dup_vis_hits:
        if status == "PASS":
            status = "WARN"
        reasons.append(
            f"VISUAL_TEMPLATE_ECHO: {dup_vis_hits[0]['duplicate_visual_tiles']} near-identical visual beat(s) "
            f"matched '{dup_vis_hits[0]['other_slug']}'"
        )

    return {
        "status": status,
        "slug": slug,
        "indexed_projects": len(projects),
        "compared_projects": len(set(projects) - ignore_slugs) - len(companion_matches),
        "max_overlap_score": round(max_non_companion_score, 3),
        "warn_threshold": warn_th,
        "fail_threshold": fail_th,
        "reasons": reasons,
        "matches": matches[:5],
        "companion_matches": companion_matches[:3],
    }


def main():
    ap = argparse.ArgumentParser(description="REVA Cross-Episode Channel Memory & Repetition Detector")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_reb = sub.add_parser("rebuild", help="Rebuild lab/channel_memory.json across all projects/")
    p_reb.add_argument("--projects-dir", default=str(ROOT / "projects"))
    p_reb.add_argument("--memory", default=str(MEMORY_PATH))

    p_add = sub.add_parser("add", help="Index or update one project in channel memory")
    p_add.add_argument("project_dir")
    p_add.add_argument("--score", type=int, default=None)
    p_add.add_argument("--memory", default=str(MEMORY_PATH))

    p_chk = sub.add_parser("check", help="Check a project or script against channel memory")
    p_chk.add_argument("target", help="Project directory or script path")
    p_chk.add_argument("--script", default="", help="Optional explicit script path")
    p_chk.add_argument("--allow-companion", default="", help="Comma-separated companion slugs (e.g. Short promoting Long)")
    p_chk.add_argument("--ignore", default="", help="Comma-separated slugs to ignore")
    p_chk.add_argument("--memory", default=str(MEMORY_PATH))
    p_chk.add_argument("--json", action="store_true")

    p_lst = sub.add_parser("list", help="List projects indexed in channel memory")
    p_lst.add_argument("--memory", default=str(MEMORY_PATH))

    args = ap.parse_args()
    mem_path = Path(args.memory)

    if args.cmd == "rebuild":
        pdir = Path(args.projects_dir)
        mem = {"version": "2.0.0", "updated_at": "", "projects": {}}
        if pdir.is_dir():
            for child in sorted(pdir.iterdir()):
                if not child.is_dir() or child.name.startswith((".", "_")):
                    continue
                entry = build_project_entry(child)
                if entry:
                    mem["projects"][child.name] = entry
        save_memory(mem, mem_path)
        print(f"CHANNEL_MEMORY_REBUILT: {len(mem['projects'])} project(s) indexed -> {mem_path}")
        for slug, e in mem["projects"].items():
            print(f"  - {slug:30s} [{e['format']:8s}] {e['word_count']:4d} words | {len(e['visual_dhashes']):2d} visual hashes")
        return

    if args.cmd == "add":
        proj = Path(args.project_dir).resolve()
        mem = load_memory(mem_path)
        entry = build_project_entry(proj, score=args.score)
        if not entry:
            raise SystemExit(f"No script or visual sheets found to index in {proj}")
        mem["projects"][proj.name] = entry
        save_memory(mem, mem_path)
        print(f"CHANNEL_MEMORY_INDEXED: {proj.name} ({entry['word_count']} words, {len(entry['visual_dhashes'])} visual hashes)")
        return

    if args.cmd == "list":
        mem = load_memory(mem_path)
        print(f"=== REVA CHANNEL MEMORY ({len(mem.get('projects', {}))} projects) ===")
        for slug, e in mem.get("projects", {}).items():
            print(f"  {slug:30s} [{e.get('format','?'):8s}] words={e.get('word_count',0):4d}  vhash={len(e.get('visual_dhashes',[])):2d}  score={e.get('authenticity_score')}")
        return

    if args.cmd == "check":
        t = Path(args.target)
        if t.is_dir():
            slug = t.name
            if args.script:
                sp = Path(args.script)
                text, _ = read_script(sp)
            else:
                text, _ = find_canonical_script(t)
            vhashes = extract_visual_hashes(t)
        else:
            slug = t.parent.parent.name if t.parent.name == "audio" else t.stem
            text, _ = read_script(t)
            vhashes = []

        allow = {s.strip() for s in args.allow_companion.split(",") if s.strip()}
        ignore = {s.strip() for s in args.ignore.split(",") if s.strip()}
        cur_lock = SR.read_project_lock(t) if t.is_dir() else None
        res = check_against_memory(
            slug, text, visual_hashes=vhashes, mem_path=mem_path,
            allow_companions=allow, ignore_slugs=ignore,
            story=story_plan(t) if t.is_dir() else None,
            style_id=(cur_lock or {}).get("style_id"),
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"=== REVA CHANNEL MEMORY CHECK ({res['status']}) ===")
            print(f"  slug          {res['slug']} (compared vs {res['indexed_projects']} indexed projects)")
            print(f"  max_overlap   {res['max_overlap_score']:.1%} (warn>={res['warn_threshold']:.0%}, fail>={res['fail_threshold']:.0%})")
            for r in res["reasons"]:
                print(f"  [!] {r}")
            for m in res["matches"][:3]:
                print(f"  vs {m['other_slug']:28s} overlap={m['overlap_score']:.1%}  echoes={m['echoed_sentence_count']}  kw={m['keyword_overlap']:.0%}  vdup={m['duplicate_visual_tiles']}")
            for m in res["companion_matches"][:2]:
                print(f"  (companion {m['other_slug']}: {m['overlap_score']:.1%} overlap — expected promo pair)")
        if res["status"] == "FAIL":
            sys.exit(2)


if __name__ == "__main__":
    main()
