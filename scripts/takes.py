"""Keep production cuts immutable. Recover a checked snapshot into a fresh slug."""
import json
from pathlib import Path
import re
import shutil
import tempfile

from scripts import production as studio, vault

TAKES = vault.ROOT / "studio/checkpoints"


def load(project, revision, *, verify=True):
    if not isinstance(revision, str) or not re.fullmatch("[0-9a-f]{64}", revision):
        raise ValueError("Use a full checkpoint revision")
    folder = TAKES / project.name / revision
    if not folder.resolve().is_relative_to(TAKES.resolve()):
        raise ValueError("Invalid checkpoint directory")
    meta = json.loads((folder / "index.json").read_bytes())
    source = folder / "cut"
    if verify:
        files = {name: vault.digest(p) for name, p in studio.project_files(source)}
        if meta["files"] != files or meta["revision"] != revision or meta["project"] != project.name:
            raise ValueError("Checkpoint verification failed")
    return source, meta


def save(project, state):
    revision = state["revision"]
    dest = TAKES / project.name / revision
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            folder = Path(tmp) / "snapshot"
            source = folder / "cut"
            files = {}
            for name, path in studio.project_files(project):
                target = source / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
                files[name] = vault.digest(target)
            if studio.inspect(source)["revision"] != revision:
                raise ValueError("Cut changed while saving. Reload and retry.")
            meta = dict(project=project.name, revision=revision, chapters=state["chapters"], files=files,
                        style=state["style"], size=state["size"])
            (folder / "index.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
            folder.rename(dest)
    load(project, revision)
    return revision


def restore(project, revision, slug):
    if not re.fullmatch("[a-z0-9][a-z0-9-]{1,70}", slug):
        raise ValueError("Choose a new lowercase project slug")
    source, meta = load(project, revision)
    output = studio.PROJECTS / slug
    if output.exists() or output.is_symlink() or (studio.HISTORY / slug).exists():
        raise ValueError("Choose an unused slug")
    with tempfile.TemporaryDirectory(dir=studio.PROJECTS) as tmp:
        candidate = Path(tmp) / slug
        for name, fp in studio.project_files(source):
            target = candidate / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(fp, target)
            if vault.digest(target) != meta["files"][name]:
                raise ValueError("Changed during recovery")
        lock = json.loads((candidate / "project.json").read_bytes())
        lock.update(slug=slug, status="active")
        (candidate / "project.json").write_text(json.dumps(lock, indent=2), encoding="utf-8")
        current = studio.inspect(candidate)
        if current["style_lock"] != "LOCKED_OK" or any("fingerprint" in w for w in current["warnings"]):
            raise ValueError("Restore requires matching approved styles")
        candidate.rename(output)
    return output


def comparisons(project, state):
    prior = {}
    for event in reversed(state["events"]):
        revision = event["revision"]
        if (revision == state["revision"] or revision in prior or
                not (TAKES / project.name / revision / "index.json").is_file()):
            continue
        _, meta = load(project, revision, verify=False)
        if meta["style"] == state["style"] and meta["size"] == state["size"]:
            prior[revision] = {"time": event["time"], "chapters": meta["chapters"]}
    return prior
