"""Shared prewriting brief and offline script-to-evidence checks."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

PLAN = ("question", "angle", "structure", "visual_proof", "payoff")
REPO_ROOT = Path(__file__).resolve().parents[2]
GUIDE = REPO_ROOT / "studio" / "SCRIPTING.md"


def normalize(text):
    return " ".join(text.casefold().replace("’", "'").split())


def _rel_lens_label(lens_path):
    if not lens_path:
        return ""
    p = Path(lens_path).resolve()
    try:
        return p.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(p)


def prepare(project, target_min=None, target_sec=None, channel_lens=None):
    path = project / "script_brief.json"
    (project / "research").mkdir(exist_ok=True)
    lens_label = _rel_lens_label(channel_lens) if channel_lens else ""
    if not path.exists():
        brief = {"kind": "factual", **dict.fromkeys(PLAN + ("opening", "ending"), ""),
                 "claims": [dict.fromkeys(("line", "source", "file", "excerpt"), "")]}
        if lens_label:
            brief["channel_lens"] = lens_label
        if target_sec and float(target_sec) > 0:
            brief["target_sec"] = round(float(target_sec), 1)
        elif target_min and float(target_min) > 0:
            brief["target_min"] = round(float(target_min), 2)
        path.write_text(json.dumps(brief, indent=2) + "\n", encoding="utf-8")
    elif (target_sec and float(target_sec) > 0) or (target_min and float(target_min) > 0) or lens_label:
        try:
            brief = json.loads(path.read_text(encoding="utf-8-sig"))
            if isinstance(brief, dict):
                changed = False
                if lens_label and not brief.get("channel_lens"):
                    brief["channel_lens"] = lens_label
                    changed = True
                if "target_sec" not in brief and "target_min" not in brief:
                    if target_sec and float(target_sec) > 0:
                        brief["target_sec"] = round(float(target_sec), 1)
                        changed = True
                    elif target_min and float(target_min) > 0:
                        brief["target_min"] = round(float(target_min), 2)
                        changed = True
                if changed:
                    path.write_text(json.dumps(brief, indent=2) + "\n", encoding="utf-8")
        except (OSError, ValueError):
            pass
    return path


def _load_lens_for_brief(project, *, explicit_lens=None, explicit_style=None, studio_dir=None):
    try:
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        from scripts import lens_ops
        return lens_ops.resolve_lens_for_project(
            project,
            explicit_lens=explicit_lens,
            explicit_style=explicit_style,
            studio_root=studio_dir,
        )
    except Exception:
        return None, "", ""


def main(argv=None):
    from . import channel_memory
    ap = argparse.ArgumentParser(description="Prepare a writing brief without replacing existing work")
    ap.add_argument("project", type=Path)
    ap.add_argument("--target-min", type=float, default=0.0, help="Optional target runtime in minutes for script word-budget estimation")
    ap.add_argument("--target-sec", type=float, default=0.0, help="Optional target runtime in seconds for script word-budget estimation")
    ap.add_argument("--style", default=None, help="Optional style slug override for loading its Channel Story Lens")
    ap.add_argument("--lens", default=None, help="Optional Channel Story Lens slug or path override")
    ap.add_argument("--studio-dir", default=None, help="Optional studio root override")
    args = ap.parse_args(argv)
    if not args.project.is_dir():
        ap.error("Choose an existing project folder")
    print(GUIDE.read_text(encoding="utf-8"))
    lens_path, lens_src, resolved_style = _load_lens_for_brief(
        args.project,
        explicit_lens=args.lens,
        explicit_style=args.style,
        studio_dir=args.studio_dir,
    )
    if lens_path and lens_path.is_file():
        print(f"\n=== CHANNEL STORY LENS ({lens_src}) -> {lens_path} ===\n")
        print(lens_path.read_text(encoding="utf-8-sig").rstrip())
    elif resolved_style:
        print(
            f"\n(No Channel Story Lens yet for '{resolved_style}' — optional: "
            f"py -3.12 reva.py lens pull {resolved_style} <url1> <url2> or lens init {resolved_style})"
        )
    brief_path = prepare(
        args.project,
        target_min=args.target_min if args.target_min > 0 else None,
        target_sec=args.target_sec if args.target_sec > 0 else None,
        channel_lens=lens_path,
    )
    print("\nWriting brief", brief_path)
    brief_data = read_brief(args.project)
    t_sec = float(brief_data.get("target_sec") or 0.0) or (float(brief_data.get("target_min") or 0.0) * 60.0)
    if t_sec > 0:
        wpm_plan = 165.0 if t_sec <= 120.0 else 150.0
        est_words = round((t_sec / 60.0) * wpm_plan)
        print(
            f"Duration budget: ~{t_sec / 60.0:.1f} min (~{est_words:,} words @ natural 1.00x ~{wpm_plan:.0f} WPM). "
            "Calculate duration in scripting; once VO is generated, keep natural 1.00x speed (no speedup/slowdown)."
        )
    terms = set(channel_memory.tokenize(args.project.name.replace("-", " ")))
    treatment = args.project / "TREATMENT.md"
    if treatment.exists():
        terms.update(channel_memory.tokenize(treatment.read_text(encoding="utf-8-sig")[:200]))
    prior = channel_memory.load_memory()["projects"]
    for slug in sorted(prior, key=lambda s: -len(terms.intersection(prior[s].get("keywords", []))))[:5]:
        if slug != args.project.name:
            print(slug, prior[slug].get("hook", ""), prior[slug].get("story", {}))


def read_brief(project):
    if not project:
        return {}
    path = project / "script_brief.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Expected an object in script_brief.json")
    return data


def _field(row, key):
    value = row.get(key)
    return normalize(value) if isinstance(value, str) else ""


def _supported(project, row, spoken):
    if not isinstance(row, dict):
        return False
    line, quote = _field(row, "line"), _field(row, "excerpt")
    if len(line) < 8 or line not in spoken or len(quote) < 12:
        return False
    try:
        source = urlsplit(_field(row, "source"))
        if source.scheme not in ("http", "https") or not source.hostname:
            return False
        if not isinstance(row.get("file"), str) or Path(row["file"]).is_absolute():
            return False
        path = (project / row["file"]).resolve()
        if not path.is_relative_to((project / "research").resolve()) or not path.is_relative_to(project.resolve()):
            return False
        if path.suffix.lower() not in (".txt", ".md", ".htm", ".html"):
            return False
        content = normalize(path.read_text(encoding="utf-8-sig"))
        if quote not in content or _field(row, "source") not in content:
            return False
    except (KeyError, OSError, ValueError, TypeError):
        return False
    return _numbers(line) <= _numbers(quote + " " + _field(row, "calculation"))


def _numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?%?", re.sub(r"(?<=\d),(?=\d)", "", text)))


def check(project, text, issues):
    """Report coverage, never certify accuracy based on an asset count."""
    def issue(code, msg, level="FAIL"):
        issues.append({"severity": level, "code": code, "msg": msg})

    try:
        brief = read_brief(project)
    except (ValueError, OSError) as exc:
        issue("INVALID_BRIEF", str(exc))
        return {}, None
    if not brief:
        if project:
            required = (project / "script_brief.json").exists() or not any((project / "out").glob("*.mp4"))
            issue("MISSING_BRIEF", "Prepare script_brief.json with reva brief before drafting. Evidence is unscored.",
                  "FAIL" if required else "WARN")
        return {}, None

    story = {k: _field(brief, k) for k in PLAN}
    missing = [k for k, v in story.items() if v in ("", "todo", "tbd", "...") or v.startswith("<todo")]
    if missing:
        issue("UNFINISHED_PLAN", "Complete the writing brief before TTS. Missing " + ", ".join(missing))
    spoken = normalize(text)
    words = spoken.split()
    window = max(12, min(65, len(words) // 3))
    for key, chunk in (("opening", words[:window]), ("ending", words[-window:])):
        anchor = _field(brief, key)
        if len(anchor) < 6 or anchor not in " ".join(chunk):
            issue("DRAFT_MISMATCH", f"Check the {key} against the planned promise and answer. Update its exact excerpt.")
    if story["angle"] and story["angle"] == story["payoff"]:
        issue("SAME_ANGLE_AND_PAYOFF", "Describe the investigation separately from the answer.", "WARN")
    if len(words) > 35 and _field(brief, "opening") == _field(brief, "ending"):
        issue("REPEATED_PROMISE", "Check that the ending answers the opening rather than repeating it.", "WARN")
    if brief.get("kind") == "fiction":
        return story, None
    claims = brief.get("claims")
    if brief.get("kind") != "factual" or not isinstance(claims, list) or not claims:
        issue("NO_CLAIMS", "Factual scripts need claim-to-source links in script_brief.json.")
        return story, 0
    linked = []
    for idx, claim in enumerate(claims, 1):
        if _supported(project, claim, spoken):
            linked.append(_field(claim, "line"))
        else:
            issue("UNLINKED_CLAIM", f"Claim {idx} needs its spoken line, original URL and matching excerpt in a research snapshot. Check numbers and units.")
    uncovered = _numbers(spoken) - _numbers(" ".join(linked))
    if uncovered:
        issue("UNLINKED_NUMBERS", "Check unlinked figures " + ", ".join(sorted(uncovered)), "WARN")
    return story, round(20 * len(linked) / (len(claims) + len(uncovered)))
