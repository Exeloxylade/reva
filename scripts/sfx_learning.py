"""Contextual SFX memory for Weird Protocol. No scores, no writes to vault or mixes."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import tempfile

from . import _common
from . import style_registry as _SR

ROOT = Path(__file__).resolve().parents[1]
MEM = ROOT / "lab/sfx_learning"
VAULT = ROOT / "lab/kit/sfx_vault"
CHANNELS = {"ColdFusion", "How Money Works", "Primate Economics", "TSCS", "MonkeyExplains", "Casual Finance"}
# Purpose is assigned from the scene by the director, never from a spoken dollar amount.
ROLES = {
    "document": "paper_rustle paper_swipe",
    "page_turn": "paper_swipe paper_rustle",
    "writing": "marker_scribble", "photo": "camera_shutter",
    "click": "ui_click mouse_click", "typing": "keyboard",
    "payment": "apple_pay cash_chime", "coins": "coin_clink",
    "counting": "money_counter", "reveal": "pop_clean ui_click",
    "transition": "swish whoosh_light whoosh_sweep whoosh_deep",
    "bounce": "comic_boing", "reaction": "bruh oof crickets",
    "tension": "tension_riser", "impact": "anvil_drop", "silence": "",
}
SHORT = set("pop_clean paper_rustle paper_swipe swish cash_chime marker_scribble comic_boing bruh oof vine_boom".split())
CHOICES = ("approved", "selected", "posted")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, data):
    text = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    write_text(path, text)


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as f:
        f.write(text)
    os.replace(f.name, path)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def seconds(x):
    t = float(x)
    if not math.isfinite(t) or t < 0:
        raise ValueError(f"Invalid timestamp {x}")
    return t


def length_check(sheet, dur):
    if abs(seconds(sheet["dur"]) - dur) > .25:
        raise ValueError(f"Different cut: sheet {sheet['dur']}s vs video {dur}s")


def compact_events(sheet, dur):
    length_check(sheet, dur)
    result = []
    for e in sheet["ev"]:
        t = seconds(e["t"])
        sample = e.get("sample") or e.get("sfx") or e.get("type")
        if t >= dur or not isinstance(sample, str) or not sample.strip():
            raise ValueError(f"Unusable event at {t}s")
        x = {"t": round(t, 3), "sample": sample.strip().lower()}
        for key in ("role", "note"):
            if e.get(key):
                x[key] = str(e[key])[:150]
        if "anchor" in e:
            x["anchor"] = seconds(e["anchor"])
        result.append(x)
    return sorted(result, key=lambda x: x["t"])


def observations(sound, cuts=(), captions=()):
    """Side peaks include music and stereo speech. Never infer a WAV identity or silence."""
    dur = seconds(sound["duration_sec"])
    out = {"analyzed_s": dur, "peaks": []}
    if not sound.get("stereo_separation") or float(sound.get("mid_to_side_db") or 0) > 55:
        out["uncertain"] = "insufficient stereo separation"
        return out
    for e in sound["events"]:
        t = seconds(e["t"])
        if (t >= dur or e["jump_db"] < 10 or e["peak_dbfs"] < -45 or
                e["vs_voice_db"] < -24 or e["len_s"] < .06 or e["kind"] == "sparkle / hiss"):
            continue
        near = [c for c in cuts if c > 0 and abs(c-t) <= .35]
        item = {"t": t, "duration": e["len_s"], "shape": e["kind"]}
        if near:
            item["cut_offset"] = round(t - min(near, key=lambda c: abs(c-t)), 3)
        if captions:
            # Store timing only. Do not duplicate speech or treat subtitles as instructions.
            ends = [c["end"] for c in captions if abs(c["end"]-t) <= .35]
            if ends:
                item["caption_offset"] = round(t - min(ends, key=lambda c: abs(c-t)), 3)
        out["peaks"].append(item)
    return out


def analyze(path, dur):
    """Bound memory use on long videos. External audio remains in its original file."""
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "events.json"
        merged = {"analyzed_s": 0, "peaks": []}
        for start in range(0, math.ceil(dur), 120):
            if dur-start <= 2:
                break
            subprocess.run([sys.executable, str(ROOT / "scripts/sfx_lab.py"), "events",
                            str(path), "--start", str(start), "--dur", "120", "--json", str(report)],
                           stdout=subprocess.DEVNULL, check=True)
            sound = read(report)
            for e in sound["events"]:
                e["t"] = round(e["t"] - start, 3)
            result = observations(sound)
            for e in result["peaks"]:
                e["t"] = round(e["t"] + start, 3)
            merged["peaks"].extend(result["peaks"])
            merged["analyzed_s"] += result["analyzed_s"]
        if not merged["peaks"]:
            merged["uncertain"] = "no reliable stereo observations"
        return merged


def video_info(path):
    meta = _common.probe_media(str(path))
    dur = seconds(meta["duration"])
    if not meta["has_audio"] or not meta["width"] or dur <= 0:
        raise ValueError("Use a video with audio")
    return {"sha256": digest(path), "file": path.name, "duration": dur,
            "format": "short" if meta["height"] > meta["width"] else "long"}


def bind(row, events):
    sheet = read(events)
    if sheet.get("video_sha256", row["sha256"]) != row["sha256"]:
        raise ValueError("Cue sheet belongs to another export")
    return {**row, "events": compact_events(sheet, row["duration"]), "sheet_sha256": digest(events)}


def capture(video, events):
    """Snapshot only. Unselected render metadata is never a learning input."""
    row = bind(video_info(video), events)
    path = MEM / "pending" / (row["sha256"] + ".json")
    write(path, row)
    return path


def register(path, status, events=None, evidence=""):
    path = path.resolve()
    if status not in (*CHOICES, "reference") or (status == "reference" and events):
        raise ValueError("External references cannot supply approved sample names")
    row = video_info(path)
    sha = row["sha256"]
    own = status in CHOICES
    project = path.parent.parent if own and path.parent.name == "out" else None
    slug = project.name if project else sha
    folder = MEM / ("choices" if own else "references")
    target = folder / (slug + ".json")
    prev = read(target) if target.is_file() else {}
    snapshot = MEM / "pending" / (sha + ".json")
    if events:
        row = bind(row, events)
    elif own and snapshot.is_file():
        cached = read(snapshot)
        if cached["sha256"] != sha:
            raise ValueError("Mismatched snapshot")
        row.update(events=cached["events"], sheet_sha256=cached["sheet_sha256"])
    elif prev.get("sha256") == sha:
        row = prev
    else:
        row.update(analyze(path, row["duration"]))
    if prev.get("sha256") == sha and prev.get("basis"):
        row.setdefault("basis", prev["basis"])
    row["status"] = status
    if evidence:
        row["basis"] = evidence
    write(target, row)
    return target


def studies(root):
    """Only the six source channels are automatic. Allow extra studies by explicit opt-in."""
    seen = set()
    for path in sorted(root.glob("*/ref/sound.json")):
        d = path.parent
        try:
            td = read(d / "teardown.json") if (d / "teardown.json").exists() else {}
            if td.get("uploader") not in CHANNELS and not (d / "weird_protocol_sfx.flag").exists():
                continue
            snd = read(path)
            key = td.get("source") or snd.get("video") or str(d)
            if key in seen:
                continue
            aspect = td.get("aspect_ratio") or read(d / "measure.json")["aspect_ratio"]
            w, h = map(float, aspect.split(":"))
            cuts = [s["start"] for s in td.get("shots", {}).get("list", [])]
            captions = read(d / "transcript.json").get("cues", []) if (d / "transcript.json").exists() else []
            obs = observations(snd, cuts, captions)
            seen.add(key)
            yield {"id": d.parent.name, "format": "short" if h > w else "long",
                   "status": "reference", **obs}
        except (ValueError, KeyError, OSError, TypeError, AttributeError) as exc:
            print(f"Skipped invalid SFX study {d.parent.name}: {exc}", file=sys.stderr)


def sources(root):
    seen = set()
    for kind in ("choices", "references"):
        for path in sorted((MEM / kind).glob("*.json")):
            r = read(path)
            if r["status"] not in (CHOICES if kind == "choices" else ("reference",)):
                raise ValueError(f"Invalid source status in {path}")
            if r["sha256"] not in seen:
                seen.add(r["sha256"])
                yield {**r, "id": path.stem}
    yield from studies(root)


def vault():
    return {n: m for n, m in read(VAULT / "manifest.json")["samples"].items()
            if (VAULT / m["file"]).is_file()}


def profile(rows, fmt, bank):
    votes, gaps, spans, offsets = defaultdict(Counter), defaultdict(set), [], []
    examples, cuts, endings, leads = [], [], [], []
    sources_used = []
    for r in rows:
        if r["format"] != fmt:
            continue
        src = r["id"]
        events = r.get("events", [])
        summary = {"id": src, "status": r["status"], "named_cues": len(events),
                   "observed_peaks": len(r.get("peaks", []))}
        for key in ("analyzed_s", "uncertain", "file"):
            if key in r:
                summary[key] = r[key]
        sources_used.append(summary)
        # One vote per role and sound per selected cut. Ten repeats do not mean ten votes.
        if r["status"] in CHOICES:
            used = set()
            for e in events:
                name = e["sample"]
                if name not in bank:
                    gaps[name].add(src)
                    continue
                role = e.get("role")
                if not role:
                    role = next((k for k, v in ROLES.items() if name in v.split()), None)
                if role not in ROLES or (role, name) in used:
                    continue
                used.add((role, name))
                votes[role][name] += 1
                examples.append({"source": src, "role": role,
                                 "role_basis": "cue" if e.get("role") else "sample family", **e})
        peaks = r.get("peaks", [])
        if peaks:
            spans.append(median(p["duration"] for p in peaks))
            # Retain one inspectable alignment per video, without storing any source media.
            nearby = [p for p in peaks if "cut_offset" in p]
            if nearby:
                leads.append({"source": src, **min(nearby, key=lambda p: abs(p["cut_offset"]))})
        for field, dest in [("cut_offset", cuts), ("caption_offset", endings)]:
            values = [p[field] for p in peaks if field in p]
            if values:
                dest.append(median(values))
        if events:
            values = [b["t"]-a["t"] for a,b in zip(events,events[1:]) if b["t"]-a["t"] > 0]
            if values:
                offsets.append(median(values))
    return {"format": fmt, "sources": sources_used, "examples": examples, "cut_examples": leads,
            "votes": {k: dict(v) for k, v in votes.items()},
            "missing_from_vault": {k: sorted(v) for k,v in sorted(gaps.items())},
            "median_cue_gap_s": round(median(offsets), 3) if offsets else None,
            "timing_hints": {k: {"videos": len(v), "median_s": round(median(v),3) if v else None}
                             for k,v in (("peak_length",spans), ("peak_minus_cut",cuts),
                                         ("peak_minus_caption_end",endings))}}


def plan(beats, profile, bank, dur, words=()):
    """An advisory shortlist for the director. Never overwrite the animation's window.EV."""
    short = profile["format"] == "short"
    hints = profile["timing_hints"]
    count = Counter()
    last = {}
    last_end = -100
    output = []
    # Keep the episode's measured cadence subordinate to the current channel limits.
    spacing = max(60 / (10 if short else 15), min(8, profile["median_cue_gap_s"] or 0))
    for b in sorted(beats, key=lambda b: seconds(b["t"])):
        anchor = seconds(b["t"])
        if anchor >= dur:
            raise ValueError(f"Beat past duration at {anchor}")
        role = b["role"]
        if role not in ROLES:
            raise ValueError(f"Unknown SFX role {role}. Use one of {', '.join(ROLES)}")
        votes = profile["votes"].get(role, {})
        t = anchor
        target_length = hints["peak_length"]
        if role == "transition":
            hint = hints["peak_minus_cut"]
            if hint["videos"] >= 3:
                t = max(0, anchor + max(-.12, min(.12, hint["median_s"])))
        if role == "reaction":
            t += .08  # Anchor reactions to the end of the joke.
        t = round(t, 3)
        item = {"anchor": anchor, "role": role, "note": str(b.get("note", "")),
                "sample": None, "t": t}
        output.append(item)
        if role == "silence":
            item["reason"] = "Intentional space"
            continue
        if t - last_end < .4 or (last and t - max(last.values()) < spacing and not b.get("essential")):
            item["reason"] = "Leave room after the preceding cue"
            continue
        if sum(count.values()) >= math.ceil(dur * (10 if short else 15) / 60):
            item["reason"] = "Channel density limit"
            continue
        options = []
        # A previous use cannot make an unrelated effect fit this particular action.
        names = ROLES[role].split() + [n for n,m in bank.items() if role in m.get("roles", [])]
        for name in dict.fromkeys(names):
            if name not in bank or (short and name not in SHORT):
                continue
            m = bank[name]
            tail = seconds(m["dur"])
            if t+tail > dur or t-last.get(name,-100) < (25 if role=="reaction" else 10):
                continue
            if role == "reaction":
                if not words or any(w["start"] < t+tail and w["end"] > t for w in words):
                    continue
            # Prefer independent channel precedents. Use transient length only as a tie-break.
            dist = abs(tail-target_length["median_s"]) if target_length["videos"] >= 3 else 0
            exact = [e for e in profile["examples"] if e["role_basis"] == "cue"
                     and e["sample"] == name and e["role"] == role]
            options.append(((count[name], -len(exact), -votes.get(name,0), dist), name))
        if not options:
            item["reason"] = ("No clear narration gap for a reaction" if role=="reaction"
                              else "No fitting available sound within the timing and repeat limits")
            continue
        options.sort(key=lambda pair: pair[0])
        name = options[0][1]
        item.update(sample=name, other_options=[s for _,s in options[1:3]],
                    supporting_cuts=votes.get(name,0), reason=bank[name]["usage"])
        count[name] += 1
        last[name] = t
        last_end = t + bank[name]["dur"]
    return output


def summary(p):
    selected = [r for r in p["sources"] if r["status"] in CHOICES]
    refs = [r for r in p["sources"] if r["status"] == "reference"]
    return (f"{p['format'].upper()} | {len(selected)} chosen cuts, "
            f"{sum(s['named_cues'] for s in selected)} documented cues, "
            f"{len(refs)} external studies ({sum(bool(s['observed_peaks']) for s in refs)} with usable peaks)")


def report(profiles):
    lines = ["# Weird Protocol Finance · SFX memory", "",
             "This report refreshes during briefing and sound planning. Each selected cut contributes once per sound and role. The counts measure use, never quality.", ""]
    gaps = defaultdict(set)
    for p in profiles.values():
        lines.extend(["## " + p["format"].title() + " format", "", summary(p), "",
                      "| Channel decision | Export | Documented cues |", "|---|---|---:|"])
        for r in p["sources"]:
            if r["status"] in CHOICES:
                lines.append(f"| {r['status']} | `{r['file']}` | {r['named_cues']} |")
        lines.extend(["", "### Timing observations", "",
                      "Only the measured portions of references contribute. Stereo peaks can include music. Missing peaks do not prove silence.", ""])
        for key, label in [("peak_length", "Peak length"), ("peak_minus_cut", "Peak relative to a nearby cut")]:
            hint = p["timing_hints"][key]
            if hint["videos"]:
                lines.append(f"- {label} had a median of {hint['median_s']:g} s across {hint['videos']} videos.")
        lines.extend(["", "### Examples from chosen cuts", "",
                      "A sample family is an inferred use. Check the scene for context.", "",
                      "| Action | Sound | Episode time | Evidence |", "|---|---|---:|---|"])
        for e in p["examples"]:
            lines.append(f"| {e['role']} | `{e['sample']}` | {e['t']:g} s | {e.get('note') or e['role_basis']} |")
        lines.append("")
        for name, ids in p["missing_from_vault"].items():
            gaps[name].update(ids)
    lines.extend(["## Expansion leads", "",
                  "These historical cue names are absent from the current vault. Check for renamed equivalents and intentional retirements before adding anything.", ""])
    for name, ids in sorted(gaps.items(), key=lambda x: (-len(x[1]), x[0])):
        lines.append(f"- `{name}` appeared in " + ", ".join(sorted(ids)) + ".")
    return "\n".join(lines) + "\n"


def sync(root):
    bank = vault()
    rows = list(sources(root))
    profiles = {fmt: profile(rows, fmt, bank) for fmt in ("short","long")}
    write(MEM / "profiles.json", profiles)
    write_text(MEM / "report.md", report(profiles))
    for p in profiles.values():
        print(summary(p))
    return profiles, bank


def brief(project, root):
    lock = _SR.read_project_lock(project)
    if lock and lock.get("style_id"):
        if _SR.style_family(lock.get("style_id")) != "weird-protocol":
            return
        fmt = "short" if lock.get("format") == "short" else "long"
    else:
        treatment = project / "TREATMENT.md"
        text = treatment.read_text(encoding="utf-8-sig")[:600] if treatment.exists() else ""
        if not ((project/"shared/scee_draw.js").exists() or "weird protocol" in text.lower()):
            return
        fmt = "short" if re.search(r"9:16|1080[×x]1920|\bshort\b",text,re.I) or project.name.startswith("short-") else "long"
    profiles, _ = sync(root)
    p = profiles[fmt]
    write(project / "qc/sfx_direction.json", p)
    print("SFX direction", project / "qc/sfx_direction.json")
    print("Plan visible actions, joke endings and deliberate quiet. Read studio/SFX.md before animation.")
    print("Precedents by role", p["votes"])
    print("Approximate timing only", p["timing_hints"])


def main(argv, root):
    parser = argparse.ArgumentParser(prog="reva sfx", description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("sync", help="Refresh both profiles from channel decisions and local studies")
    cap = sub.add_parser("capture", help="Bind a finished export to its cue sheet without learning from it")
    cap.add_argument("video", type=Path)
    cap.add_argument("--events", type=Path, required=True)
    add = sub.add_parser("add", help="Record a specific reference or an explicit channel decision")
    add.add_argument("video", type=Path)
    add.add_argument("--status", required=True, choices=(*CHOICES,"reference"))
    add.add_argument("--events", type=Path, help="Confirmed cue sheet belonging to this exact cut")
    add.add_argument("--basis", default="", help="Source of the publication or selection decision")
    ref = sub.add_parser("study", help="Opt an existing external REVA study into the channel")
    ref.add_argument("name")
    forget = sub.add_parser("forget", help="Withdraw one channel choice by project or file ID")
    forget.add_argument("id")
    draft = sub.add_parser("plan", help="Suggest cues from timed visual actions and voice gaps")
    draft.add_argument("project", type=Path)
    draft.add_argument("--format", required=True, choices=["short","long"])
    draft.add_argument("--beats", type=Path)
    draft.add_argument("--words", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "capture":
            print("Pending only", capture(args.video, args.events))
            return
        if args.action == "add":
            print("Registered", register(args.video, args.status, args.events, args.basis))
        if args.action == "study":
            folder = (root / args.name).resolve()
            if folder.parent != root.resolve() or not (folder/"ref/sound.json").is_file():
                parser.error("Choose a measured study from the studies folder")
            (folder/"ref/weird_protocol_sfx.flag").touch()
        if args.action == "forget":
            path = (MEM / "choices" / (args.id + ".json")).resolve()
            if path.parent != (MEM / "choices").resolve() or not path.is_file():
                parser.error("Unknown selection")
            path.unlink()
        profiles, bank = sync(root)
        if args.action == "plan":
            p = args.project
            sheet = read(args.beats or p / "audio/sfx_beats.json")
            dur = seconds(sheet["dur"])
            words = read(args.words or p / "audio/master_words.json")
            length_check(words, dur)
            result = plan(sheet["beats"], profiles[args.format], bank, dur, words["words"])
            out = p / "qc/sfx_plan.json"
            write(out, {"dur":dur, "format":args.format, "decisions": result})
            print("SFX plan", out, "|", sum(bool(e["sample"]) for e in result), "cues proposed")
    except (ValueError, KeyError, OSError, TypeError, RuntimeError, subprocess.CalledProcessError) as e:
        parser.error(str(e))
