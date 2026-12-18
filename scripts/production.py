"""Shared production state for the REVA CLI, editing agents and local review desk."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

from lab.kit import wp_preview
from scripts import style_registry as registry, vault

ROOT = vault.ROOT
PROJECTS = ROOT / "projects"
HISTORY = ROOT / "studio/handoffs"
CACHE = ROOT / ".reva/render"
SPRITES = ROOT / "studio/styles/2d/weird-protocol/assets/sprites"


def project_path(raw):
    path = Path(raw)
    if len(path.parts) == 1:
        path = PROJECTS / path
    path = path.resolve()
    if path.parent != PROJECTS.resolve() or not (path / "project.json").is_file():
        raise ValueError("Select a project with a project.json lock under projects/")
    return path


def read_history(project):
    folder = HISTORY / project.name
    return [json.loads(file.read_bytes()) for file in sorted(folder.glob("*.json"))]


def record(project, kind, text, revision, **details):
    """One atomic event per file allows separate agents to contribute without lost updates."""
    now = datetime.now(timezone.utc)
    event = dict(time=now.isoformat(), kind=kind, text=text, revision=revision, **details)
    folder = HISTORY / project.name
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (now.strftime("%Y%m%dT%H%M%S%f") + "-" + uuid.uuid4().hex + ".json")
    temp = path.with_suffix(".tmp")
    try:
        temp.write_text(json.dumps(event, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    return event


def hydrate(project):
    """Materialize only missing copies of the approved cast. Never replace custom poses."""
    lock = registry.read_project_lock(project)
    if registry.style_family(lock["style_id"]) != "weird-protocol":
        raise ValueError("This sprite kit belongs to the Weird Protocol family")
    if vault.verify():
        raise ValueError("Verify the vault before copying the approved sprites")
    target = project / "shared/sprites"
    if not target.resolve().is_relative_to(project):
        raise ValueError("Sprite directory escapes this project")
    target.mkdir(parents=True, exist_ok=True)
    restored = 0
    for source in sorted(SPRITES.glob("*.png")):
        destination = target / source.name
        if not destination.exists():
            with tempfile.TemporaryDirectory(dir=target) as tmp:
                staging = Path(tmp) / source.name
                shutil.copyfile(source, staging)
                os.link(staging, destination)
            restored += 1
    print(f"Restored {restored} missing sprite images to {target}")


def project_files(project):
    for path in vault.files_under(project):
        rel = path.relative_to(project)
        if rel.parts[0] in {"qc", "out", "thumbs", "preview.html"}:
            continue
        yield rel.as_posix(), path


def mix_seconds(path):
    import wave
    try:
        with wave.open(str(path), "rb") as stream:
            return stream.getnframes() / stream.getframerate()
    except (EOFError, wave.Error):
        # Float WAV and some WAVE_FORMAT_EXTENSIBLE files need FFprobe.
        from scripts._common import find_ffprobe
        probe = subprocess.run([find_ffprobe(), "-v", "error", "-select_streams", "a:0",
                                "-show_entries", "stream=duration", "-of", "csv=p=0", str(path)], capture_output=True)
        if probe.returncode:
            raise ValueError("Invalid mix")
        return float(probe.stdout.strip())


def inspect(project):
    lock, profile, _ = registry.resolve_project_style(project, studio_root=ROOT / "studio")
    style = registry.verify_style_lock(profile["_dir"], workspace_root=ROOT)
    warnings = []
    if style["status"] != "LOCKED_OK":
        warnings.append(f"Style is {style['status']}")
    if lock.get("style_sha256") != style.get("style_sha256"):
        warnings.append("Project style fingerprint differs from the current style")
    try:
        chapters = wp_preview.discover_chapters(project)
    except FileNotFoundError:
        chapters = []
        warnings.append("No playable chapter HTML yet")
    video = profile.get("video", {})
    fps = float(video.get("fps") or 24)
    size = video.get("size") or "1920x1080"
    if not re.fullmatch(r"[1-9]\d*x[1-9]\d*", size) or not math.isfinite(fps) or fps <= 0:
        raise ValueError("Invalid style size or frame rate")
    inputs = {name: vault.digest(p, portable=True) for name, p in project_files(project)}
    # Freezing an episode changes bookkeeping, not the content the viewer approved.
    inputs["project.json"] = vault.fingerprint({k: v for k, v in lock.items()
                                               if k not in ("status", "updated_at", "created_at")})
    master = "audio/master_mix.wav"
    if master not in inputs:
        warnings.append(f"Missing {master}")
    elif chapters:
        try:
            duration = mix_seconds(project / master)
            expected = round(chapters[-1]["end"] * fps) / fps
            if not math.isfinite(duration) or duration <= 0:
                raise ValueError("Invalid mix duration")
            if abs(duration - expected) > max(.1, 2 / fps):
                warnings.append(f"Mix {duration:.3f}s vs picture {expected:.3f}s. Review the ending before approval.")
        except (ValueError, OSError):
            warnings.append("Cannot decode audio/master_mix.wav")
    chapter_names = {c["file"] for c in chapters}
    common = {k: v for k, v in inputs.items() if k not in chapter_names and k not in ("scenes.json", "cut.json") and not k.startswith("audio/")}
    # Audio timing data may drive visuals. Only pure sound files can be remuxed independently.
    common.update({key: value for key, value in inputs.items() if key.startswith("audio/")
                   and Path(key).suffix.lower() not in {".wav", ".m4a", ".mp3", ".flac", ".ogg"}})
    common["renderer"] = vault.digest(ROOT / "lab/kit/reva_render.py", portable=True)
    common["profile"] = vault.fingerprint({k: v for k, v in profile.items() if k != "_dir"})
    common["preview"] = vault.digest(Path(wp_preview.__file__), portable=True)
    common["pipeline"] = vault.digest(Path(__file__), portable=True)
    shared_hash = vault.fingerprint(common)
    for c in chapters:
        html = (project / c["file"]).read_text(encoding="utf-8")
        if "scenes.json" in inputs and re.search(r"scene-[a-z0-9_-]+\.html", html, re.I):
            warnings.append(f"Scene pages must be independent: {c['file']}")
        if "shared/sprites" in html and not (project / "shared/sprites").is_dir():
            warnings.append("Missing project sprites. Run reva studio hydrate " + project.name)
        refs = re.findall(r"""["']((?:shared|assets)/[^"'?#\r\n]+\.(?:png|webp|jpg|css|js|svg|mp4))["']""", html, re.I)
        warnings.extend(f"Missing {ref}" for ref in sorted(set(refs)) if ref not in inputs)
        frames = round(c["end"] * fps) - round(c["start"] * fps)
        if frames < 1:
            warnings.append(f"Invalid duration in {c['file']}")
        c["frames"] = frames
        c["key"] = vault.fingerprint([shared_hash, c["file"], inputs[c["file"]], frames, size, fps])
        c["cached"] = valid_cache(c["key"])
    revision = vault.fingerprint([shared_hash, inputs, [(c["file"], c["key"]) for c in chapters]])
    history = read_history(project)
    decisions = [e for e in history if e["kind"] in ("approve", "revise")]
    approved = bool(decisions and decisions[-1]["kind"] == "approve" and decisions[-1]["revision"] == revision)
    for c in chapters:
        votes = [e for e in history if e["kind"] in ("scene", "revise") and
                 (e["kind"] == "revise" or e.get("scene_key") == c["key"])]
        c["reviewed"] = bool(votes and votes[-1]["kind"] == "scene")
    guidance = Path(profile["_dir"]).relative_to(ROOT).as_posix()
    return {"project": project.name, "status": lock["status"], "style": profile["id"],
            "style_path": guidance, "style_lock": style["status"], "format": lock["format"],
            "revision": revision, "approved": approved, "warnings": list(dict.fromkeys(warnings)),
            "size": size, "fps": fps, "duration": chapters[-1]["end"] if chapters else 0,
            "chapters": chapters, "audio": wp_preview.discover_audio_tracks(project),
            "events": history}


def review(project, kind, text, revision, seconds=None, mark=None):
    state = inspect(project)
    if revision != state["revision"]:
        raise ValueError("This cut changed. Reload the preview and review the new revision.")
    if kind not in ("note", "next", "lesson", "revise", "approve", "scene"):
        raise ValueError("Unknown review action")
    if kind == "revise" and state["status"] == "finished":
        raise ValueError("Finished projects accept notes. Reopen the project before requesting a revision.")
    if kind == "scene":
        if state["status"] != "active" or seconds is None or state["style_lock"] != "LOCKED_OK":
            raise ValueError("Choose a scene on an active locked project")
        text = "Scene approved"
    if kind == "approve":
        require_ready(state)
        text = "Preview approved for this cut"
    if not isinstance(text, str) or not text.strip() or len(text) > 4000:
        raise ValueError("Enter 1 to 4000 characters")
    details = {"style": state["style"]}
    if kind == "lesson":
        # Only explicit lessons travel across projects. Keep the latest critique and revision pair.
        prior = next((e for e in reversed(state["events"]) if e["kind"] == "revise"), None)
        if prior:
            details["example"] = {"before":prior["revision"], "after":revision, "approved":state["approved"],
                                  "feedback":prior["text"], "source":project.name,
                                  "seconds":prior.get("seconds"), "mark":prior.get("mark")}
    if seconds is not None:
        if not isinstance(seconds, (float, int)) or not 0 <= seconds <= state["duration"] or not state["chapters"]:
            raise ValueError("Timestamp outside the episode")
        chapters = state["chapters"]
        chapter = next((c for c in chapters if seconds < c["end"]), chapters[-1])
        details.update(seconds=round(seconds, 3), file=chapter["file"], local=round(seconds - chapter["start"], 3))
        details["scene_key"] = chapter["key"]
    if mark is not None:
        if seconds is None or kind not in ("note", "revise", "lesson") or not isinstance(mark, dict):
            raise ValueError("A mark needs a timed note")
        rect = mark.get("rect")
        if (not isinstance(rect, list) or len(rect) != 4
                or not all(type(n) in (int, float) and 0 <= n <= 1 for n in rect)
                or rect[0] > rect[2] or rect[1] > rect[3]):
            raise ValueError("Invalid selection")
        details["mark"] = {"rect": rect, "target": str(mark.get("target", ""))[:120]}
    return record(project, kind, text.strip(), revision, **details)


def require_ready(state):
    if state["status"] != "active":
        raise ValueError("Finished projects are read-only. Create an active cut to render.")
    if state["warnings"]:
        raise ValueError("\n".join(state["warnings"]))
    problems = vault.verify()
    if problems:
        raise ValueError("\n".join(problems))


def valid_cache(key):
    path = CACHE / (key + ".mp4")
    checksum = path.with_suffix(".sha256")
    return path.is_file() and checksum.is_file() and checksum.read_text().strip() == vault.digest(path)


def check_export(path, state):
    """Catch silently truncated chapters or a mismatched mix before publishing."""
    from scripts._common import find_ffprobe
    probe = subprocess.run([find_ffprobe(), "-v", "error", "-show_streams", "-of", "json", str(path)],
                           capture_output=True, check=True)
    streams = {s["codec_type"]: s for s in json.loads(probe.stdout)["streams"]}
    if "audio" not in streams or "video" not in streams:
        raise ValueError("The assembled video needs both picture and sound")
    video = streams["video"]
    if f"{video['width']}x{video['height']}" != state["size"]:
        raise ValueError("Export size differs from the pinned style")
    expected = sum(chapter["frames"] for chapter in state["chapters"])
    if int(video["nb_frames"]) != expected:
        raise ValueError("Export frame count differs from the chapter timeline")
    if abs(float(video["duration"]) - expected / state["fps"]) > max(.04, 1 / state["fps"]):
        raise ValueError("Video duration differs from the approved frame rate")
    if abs(float(streams["audio"]["duration"]) - expected / state["fps"]) > max(0.1, 2 / state["fps"]):
        raise ValueError("Audio and picture durations differ. Check the master mix and chapter timings.")


def check_delivery(project, master):
    """Existing legacy cuts remain eligible for the existing final gate."""
    history = read_history(project)
    if not any(event["kind"] in ("approve", "revise", "render") for event in history):
        return
    state = inspect(project)
    if not state["approved"]:
        raise ValueError("The current revision needs a new preview approval")
    exports = [event for event in history if event["kind"] == "render" and event["revision"] == state["revision"]]
    if not exports or not master:
        raise ValueError("No Studio export for this revision")
    if Path(master).name != exports[-1]["file"] or vault.digest(Path(master)) != exports[-1]["sha256"]:
        raise ValueError("Final MP4 does not match the approved Studio export")
    problems = vault.verify()
    if problems:
        raise ValueError("\n".join(problems))


def render(project, state, workers):
    from lab.kit import reva_render
    require_ready(state)
    if not state["approved"]:
        raise ValueError("Open the review desk and approve this revision before rendering")
    if not 1 <= workers <= 16:
        raise ValueError("Use 1 to 16 workers")
    subprocess.run([sys.executable, str(ROOT / "reva.py"), "gate", str(project), "--stage", "style"],
                   check=True, cwd=ROOT)
    CACHE.mkdir(parents=True, exist_ok=True)
    output = project / "out"
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        staging = Path(tmp)
        segments = []
        for c in state["chapters"]:
            key = c["key"]
            cached = CACHE / (key + ".mp4")
            if not valid_cache(key):
                segment = staging / "clip.mp4"
                reva_render.main(["video", str(project / c["file"]), "--out", str(segment),
                                  "--fps", str(state["fps"]), "--size", state["size"],
                                  "--dur", str(c["frames"] / state["fps"]), "--encoder", "cpu",
                                  "--workers", str(workers), "--img-fmt", "png"])
                current = inspect(project)
                if current["revision"] != state["revision"] or not current["approved"] or current["status"] != "active":
                    raise ValueError("Source changed during render. Review the new cut.")
                checksum = staging / "clip.sha256"
                checksum.write_text(vault.digest(segment))
                os.replace(segment, cached)
                os.replace(checksum, cached.with_suffix(".sha256"))
            else:
                print("Reusing", c["file"])
            segments.append(f"file '../{cached.name}'")
        playlist = staging / "clips.txt"
        playlist.write_text("\n".join(segments) + "\n", encoding="utf-8")
        result = staging / "episode.mp4"
        subprocess.run([reva_render.find_ffmpeg(), "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", str(playlist), "-i", str(project / "audio/master_mix.wav"),
                        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                        "-b:a", "192k", "-movflags", "+faststart", str(result)], check=True)
        check_export(result, state)
        from scripts.vision import analyze
        analysis = analyze(result, staging / "inspection")
        current = inspect(project)
        if not current["approved"] or current["revision"] != state["revision"]:
            raise ValueError("Approval changed during render. Output withheld.")
        require_ready(current)
        target = output / ("reva-" + state["revision"][:16] + ".mp4")
        checksum = vault.digest(result)
        if checksum != analysis["sha256"]:
            raise ValueError("Export changed during inspection")
        audit = project / "qc" / "inspections" / (checksum + "-" + uuid.uuid4().hex[:8])
        audit.parent.mkdir(parents=True, exist_ok=True)
        (staging / "inspection").rename(audit)
        os.replace(result, target)
        record(project, "render", target.name, state["revision"], file=target.name, sha256=checksum,
               inspection=audit.relative_to(project).as_posix(), warnings=analysis["warnings"])
        print(f"Inspection: {audit} ({len(analysis['warnings'])} warnings)")
        print(f"Review master: {target}\nRun reva gate {project} --stage final before delivery.")


def handoff(state):
    previous = []
    for directory in HISTORY.glob("*"):
        if directory.name != state["project"]:
            previous.extend(e for e in read_history(directory)
                            if e.get("kind") == "lesson" and e.get("style") == state["style"])
    state["style_lessons"] = sorted(previous, key=lambda e: e["time"])[-10:]
    state["next"] = next((e for e in reversed(state["events"]) if e["kind"] == "next"), None)
    state["open_changes"] = []
    for e in state["events"]:
        if e["kind"] == "approve":
            state["open_changes"].clear()
        elif e["kind"] == "revise":
            state["open_changes"].append(e)
    return state


def describe(state):
    print(f"{state['project']} | {state['status']} | {state['style']} | {state['style_lock']}")
    print(f"Read {state['style_path']}/STYLE.md and style.json")
    print(f"{state['size']} at {state['fps']:g} fps | {state['duration']:g}s | {state['revision'][:16]}")
    print("Approval:", "current" if state["approved"] else "no current approval")
    for message in state["warnings"]:
        print("CHECK", message)
    for c in state["chapters"]:
        print(f"{c['start']:8.2f}s  {c['file']:18} {'cached' if c['cached'] else 'uncached'}  {c['title']}")
    for e in state.get("style_lessons", []) + state["events"]:
        location = f" {e['file']} +{e['local']}s" if "local" in e else ""
        print(f"{e['time'][:16]} {e['kind']}{location}  {e['text']}")


def main(argv):
    parser = argparse.ArgumentParser(prog="reva studio")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("list", "resume", "note", "next", "lesson", "revise", "hydrate", "open", "render"):
        cmd = sub.add_parser(name)
        if name == "open":
            cmd.add_argument("project", nargs="?")
        elif name != "list":
            cmd.add_argument("project")
        if name in ("resume", "list"):
            cmd.add_argument("--json", action="store_true")
        elif name in ("note", "next", "lesson", "revise"):
            cmd.add_argument("text")
            cmd.add_argument("--at", type=float)
        elif name == "open":
            cmd.add_argument("--port", type=int, default=0)
            cmd.add_argument("--browser", action="store_true")
        elif name == "render":
            cmd.add_argument("--workers", type=int, default=2)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "list":
            states = [inspect(p.parent) for p in sorted(PROJECTS.glob("*/project.json"))]
            if args.json:
                print(json.dumps(states, indent=2))
            else:
                for s in states:
                    print(f"{s['project']:40} {s['status']:10} {s['style']:24} {len(s['chapters'])} chapters",
                          " / ".join(s["warnings"][:3]) or "ready for review")
            return
        if args.cmd == "open":
            from scripts.review_desk import serve
            project = project_path(args.project) if args.project else None
            return serve(project, args.port, args.browser)
        project = project_path(args.project)
        if args.cmd == "hydrate":
            return hydrate(project)
        state = inspect(project)
        if args.cmd == "resume":
            handoff(state)
            if args.json:
                print(json.dumps(state, indent=2))
            else:
                describe(state)
        elif args.cmd == "render":
            render(project, state, args.workers)
        else:
            print(json.dumps(review(project, args.cmd, args.text, state["revision"], args.at)))
    except (KeyError, ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Studio: {exc}") from exc
