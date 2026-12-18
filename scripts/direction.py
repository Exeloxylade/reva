"""Plan shots from evidence, timed narration, style-scoped decisions and optional retention data."""
import csv
import json
import math
from pathlib import Path
import re

from scripts import production as studio, vault


def catalog():
    return json.loads((vault.ROOT / "studio/components/catalog.json").read_bytes())


def beats(text, wpm):
    cursor = 0.
    words = text.split()
    while words:
        limit = min(len(words), max(8, round(wpm * 7 / 60)))
        n = next((i for i in range(6, limit+1) if re.search(r'[.?!]$', words[i-1])), limit)
        end = cursor + n * 60 / wpm
        yield cursor, end, " ".join(words[:n])
        words, cursor = words[n:], end


def source_beats(project, state, script, wpm):
    if script:
        yield from beats(Path(script).read_text(encoding="utf-8-sig"), wpm)
        return
    words = project / "audio/master_words.json"
    tokens = json.loads(words.read_bytes()).get("words", []) if words.exists() else []
    if not state["chapters"]:
        yield from beats((project / "audio/script.txt").read_text(encoding="utf-8-sig"), wpm)
    for chapter in state["chapters"]:
        start, end = chapter["start"], chapter["end"]
        # Recognize a common REVA beat dispatch pattern. Never rewrite the original page.
        html = (project / chapter["file"]).read_text(encoding="utf-8")
        boundaries = [start + float(v) for v in re.findall(
            r"if\s*\(\s*(?:sec|t)\s*<\s*(\d+(?:\.\d+)?)\s*\)\s*beat\d+\s*\(", html)]
        times = [start] + sorted(set(t for t in boundaries if start < t < end)) + [end]
        for a, b in zip(times, times[1:]):
            words = " ".join(w["word"] for w in tokens if round(a, 3) <= w["start"] < round(b, 3))
            yield a, b, words or chapter["title"]


def retention(path, duration):
    """Accept seconds/retention_pct, or YouTube relative elapsed time and watch ratios."""
    points = []
    with Path(path).open(encoding="utf-8-sig", newline="") as fp:
        for row in csv.DictReader(fp):
            if "seconds" in row and "retention_pct" in row:
                t, value = float(row["seconds"]), float(row["retention_pct"].strip().rstrip("%"))
            elif "elapsedVideoTimeRatio" in row and "audienceWatchRatio" in row:
                t, value = float(row["elapsedVideoTimeRatio"]) * duration, float(row["audienceWatchRatio"]) * 100
            else:
                raise ValueError("Use seconds,retention_pct or elapsedVideoTimeRatio,audienceWatchRatio")
            if not 0 <= t <= duration or not math.isfinite(value) or value < 0 or points and t <= points[-1][0]:
                raise ValueError("Retention timestamps must increase within the episode and values must be nonnegative")
            points.append((t, value))
    if len(points) < 2:
        raise ValueError("At least two retention points required")
    return points


def interpolate(points, t):
    for (a, x), (b, y) in zip(points, points[1:]):
        if a <= t <= b:
            return x + (t-a) * (y-x) / (b-a)
    return None


def performance(style, exclude):
    """One observation per episode and story role. Retention changes are associations only."""
    groups = {}
    for folder in studio.HISTORY.glob("*"):
        if folder.name == exclude:
            continue
        latest = next((e for e in reversed(studio.read_history(folder))
                       if e["kind"] == "retention" and e.get("style") == style), None)
        if not latest:
            continue
        per_episode = {}
        for row in latest["observations"]:
            if row["delta_pp"] is not None:
                per_episode.setdefault(row["role"], []).append(row["delta_pp"])
        for key, values in per_episode.items():
            groups.setdefault(key, []).append(sum(values) / len(values))
    return {k: {"episodes":len(v), "mean_delta_pp":round(sum(v) / len(v), 3)} for k,v in groups.items()}


def remember(project, plan):
    if not plan["retention_source"] or studio.inspect(project)["revision"] != plan["revision"]:
        raise ValueError("Import needs retention data from the current timeline")
    observations = [dict(shot=s["id"], role=s["role"], start=s["start"], end=s["end"],
                         delta_pp=s.get("retention_delta_pp")) for s in plan["shots"]]
    return studio.record(project, "retention", "Imported retention by story beat", plan["revision"],
                         style=plan["style"], source=plan["retention_source"], observations=observations)


def direct(project, *, script=None, analytics=None, reference=None, evidence=None):
    state = studio.handoff(studio.inspect(project))
    profile = json.loads((vault.ROOT / state["style_path"] / "style.json").read_bytes())
    wpm = float(profile.get("audio", {}).get("planning_wpm") or (165 if state["format"] == "short" else 150))
    if not 1 <= wpm <= 600:
        raise ValueError("Check the style's planning_wpm")
    segments = list(source_beats(project, state, script, wpm))
    if not segments:
        raise ValueError("Supply a nonempty script or a playable project")
    duration = segments[-1][1]
    if analytics and (script or not state["chapters"]):
        raise ValueError("Use the published episode timeline to map retention")
    curve = retention(analytics, duration) if analytics else []
    refs = json.loads(Path(evidence).read_bytes()) if evidence else {}
    if not isinstance(refs, dict):
        raise ValueError("Evidence must map shot IDs to sources")
    context = {}
    if reference:
        ref = json.loads(Path(reference).read_bytes())
        if ref.get("schema") != "reva-blueprint/1":
            raise ValueError("Use a REVA blueprint")
        context = {k: ref[k] for k in ("sha256", "palette", "typical_shot_s", "possible_cuts")}
    lessons = state["style_lessons"] + [e for e in state["events"] if e["kind"] == "lesson"]
    historical = performance(state["style"], project.name)
    plans = []
    events = project / "audio/master_events.json"
    sounds = json.loads(events.read_bytes()).get("ev", []) if events.exists() and not script else []
    patterns = json.loads((vault.ROOT / "lab/library.json").read_bytes())["patterns"]
    components = {c["id"]: c for c in catalog()}
    for i, (start, end, phrase) in enumerate(segments, 1):
        start, end = round(start, 3), round(end, 3)
        sid = f"s{i:03}"
        numeric_text = re.sub(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d+(?:st|nd|rd|th)?\b", "", phrase, flags=re.I)
        numbers = re.findall(r"(?<!\w)[$+-]?\d[\d,.]*\d[%x]?|(?<!\w)\d[%x]?", numeric_text)
        terms = set(re.findall(r"[a-z]{3,}", phrase.lower()))
        component = ("source" if terms & {"filing", "statement", "report", "document", "evidence"} else
                     "comparison" if len(numbers) >= 2 else "metric" if numbers else
                     "sequence" if terms & {"then", "before", "after", "first", "because", "next"} else "focus")
        c = components[component]
        matches = [(len(terms & set(p.get("tags", []))), p["id"]) for p in patterns]
        pattern = max(matches, default=(0, None))
        shot = dict(id=sid, start=start, end=end, role="hook" if i == 1 else "payoff" if i == len(segments) else "explain",
                    narration=phrase, component=component, objective=c["objective"], motion=c["motion"],
                    focus=numbers[:2] or phrase.split()[:6], evidence=refs.get(sid), needs_source=bool(numbers and not refs.get(sid)),
                    lab_candidate=pattern[1] if pattern[0] else None,
                    sound_cues=[e for e in sounds if start <= e["t"] < end],
                    source_file=next((ch["file"] for ch in state["chapters"] if not script and ch["start"] <= start < ch["end"]), None))
        if shot["role"] in historical:
            shot["prior_retention"] = historical[shot["role"]]
        if plans and plans[-1]["component"] == component:
            shot["review"] = "Repeated layout. Hold the prior composition or change the focal point."
        if context and end - start > 2 * context["typical_shot_s"]:
            shot["pacing"] = "Longer than twice the reference mean. Check whether the hold aids comprehension."
        if curve:
            a, b = interpolate(curve, start), interpolate(curve, end)
            shot["retention_delta_pp"] = round(b-a, 3) if None not in (a, b) else None
        plans.append(shot)
    drops = sorted((s for s in plans if (s.get("retention_delta_pp") or 0) < 0), key=lambda s: s["retention_delta_pp"])
    return dict(schema="reva-storyboard/1", project=project.name, style=state["style"], revision=state["revision"],
                timing="estimate" if script or not state["chapters"] else "episode", size=state["size"], fps=state["fps"],
                duration=round(duration, 3), lessons=lessons[-10:], open_changes=state["open_changes"],
                reference=context, shots=plans, review_drops=[s["id"] for s in drops[:5]],
                retention_source=vault.digest(Path(analytics)) if analytics else None)


def export_json(path, data):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8") as fp:
        json.dump(data, fp, indent=2, ensure_ascii=False)
        fp.write("\n")
