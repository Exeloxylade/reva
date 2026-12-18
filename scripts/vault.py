"""Versioned style and media checks, portable recovery bundles, and visual benchmarks."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
from zipfile import ZipFile, BadZipFile

from scripts import style_registry as registry

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "studio/vault/production-v1.json"
TEXT = registry.LOCKED_KIT_EXTS | {".htm", ".jsx", ".ipynb", ".txt", ".svg", ".csv", ".srt", ".vtt", ".mjs", ".cmd"}
MEDIA = {".mp4", ".mov", ".webm", ".mp3", ".wav", ".m4a", ".flac", ".ogg", ".glb",
         ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ttf", ".woff", ".woff2", ".otf"}


def digest(path: Path, *, portable=False):
    if portable and path.suffix.lower() in TEXT:
        return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def files_under(folder):
    if folder.is_symlink():
        raise ValueError(f"Unexpected link: {folder}")
    boundary = folder.resolve()
    excluded = {"__pycache__", "node_modules", ".git", ".venv", ".reva", ".cache", "_raw_broken_backup"}
    for base, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in excluded and not (Path(base) / d).is_symlink()
                         and (Path(base) / d).resolve().is_relative_to(boundary))
        for name in sorted(files):
            path = Path(base) / name
            if not path.is_symlink() and path.is_file():
                yield path


def inventory(root):
    """Seal approved profiles, their assets, art direction, runtime and audio library."""
    styles = {}
    paths = set(files_under(root / "lab/kit/sfx_vault"))
    for slug, bucket, directory in registry.iter_style_dirs(root / "studio"):
        if bucket == "sandbox" or not (directory / "style.json").exists():
            continue
        profile = json.loads((directory / "style.json").read_bytes())
        if profile.get("status") != "approved":
            continue
        check = registry.verify_style_lock(directory, workspace_root=root)
        if not check["ok"]:
            raise ValueError(f"{slug} failed its approval lock: {check['drifted_files']}")
        styles[slug] = check["style_sha256"]
        paths.update(files_under(directory))
        for rel in profile.get("locked_kit_files", []):
            paths.add((root / rel).resolve())
    if not styles:
        raise ValueError("No approved styles to protect")
    return {"styles": styles, "files": {p.relative_to(root).as_posix(): digest(p, portable=True)
                                        for p in sorted(paths)}}


def verify(root=ROOT, baseline=BASELINE):
    saved = json.loads(baseline.read_bytes())
    problems = []
    for name, expected in saved["files"].items():
        path = root / name
        if not path.is_file() or not path.resolve().is_relative_to(root):
            problems.append(f"Missing: {name}")
        elif digest(path, portable=True) != expected:
            problems.append(f"Changed: {name}")
    for slug, expected in saved["styles"].items():
        try:
            directory = registry.find_style_dir(slug, root / "studio")
            lock = registry.verify_style_lock(directory, workspace_root=root)
            if lock["status"] != "LOCKED_OK" or lock["style_sha256"] != expected:
                problems.append(f"Invalid approval: {slug}")
        except (ValueError, OSError) as exc:
            problems.append(str(exc))
    return problems


def bundle_files(root, *, studies=False):
    # Recovery includes the engine, projects and local media even when Git ignores them.
    folders = ["projects", "studio", "skills", "scripts", "lab", "tests", ".agents"]
    if studies:
        folders.append("studies")
    for folder in folders:
        for path in files_under(root / folder):
            rel = path.relative_to(root)
            if rel.parts[:2] == ("studio", "checkpoints"):
                yield path
                continue
            if "qc" in rel.parts or path.name in ("focus.json", "review_hub.html"):
                continue
            if path.suffix.lower() in TEXT | MEDIA | {".obone", ".lock", ".bin", ".gltf", ".blend"}:
                yield path
    for path in root.iterdir():
        if path.is_file() and not path.is_symlink() and (path.suffix in TEXT or path.name in (".gitignore", ".gitattributes")):
            yield path


def style_files(root, slug):
    """Include the selected profile, family assets, pinned dependencies and sound library."""
    saved = json.loads((root / BASELINE.relative_to(ROOT)).read_bytes())
    if slug not in saved["styles"]:
        raise ValueError("Choose an approved baseline style ID")
    directory = registry.find_style_dir(slug, root / "studio")
    profile = json.loads((directory / "style.json").read_bytes())
    prefixes = [directory.relative_to(root).as_posix()+"/", "lab/kit/sfx_vault/"]
    if registry.style_family(slug) == "weird-protocol":
        prefixes.extend(["studio/styles/2d/weird-protocol/assets/", "studio/styles/2d/weird-protocol-finance-channel/kit/"])
    for project in (root / "studio/vault/frames").iterdir():
        lock = root / "projects" / project.name / "project.json"
        if lock.exists() and json.loads(lock.read_bytes())["style_id"] == slug:
            prefixes.append(project.relative_to(root).as_posix()+"/")
    files = {k: v for k, v in saved["files"].items()
             if k.startswith(tuple(prefixes)) or k in profile.get("locked_kit_files", [])}
    return {"styles": {slug:saved["styles"][slug]}, "files":files,
            "version":profile.get("style_version"), "scope":"style"}


def pack(root, output, *, studies=False, style=None):
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Choose a new archive name: {output}")
    problems = verify(root, root / BASELINE.relative_to(ROOT))
    if problems:
        raise ValueError("\n".join(problems))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        archive = Path(tmp) / "snapshot.zip"
        with ZipFile(archive, "x") as z:
            hashes = {}
            if style:
                manifest = style_files(root, style)
                data = json.dumps(manifest, indent=2).encode()
                name = BASELINE.relative_to(ROOT).as_posix()
                z.writestr(name, data)
                hashes[name] = hashlib.sha256(data).hexdigest()
                sources = (root / name for name in manifest["files"])
            else:
                sources = bundle_files(root, studies=studies)
            for path in sorted(sources):
                rel = path.relative_to(root).as_posix()
                hashes[rel] = digest(path)
                z.write(path, rel)
            z.writestr("REVA-SHA256.json", json.dumps(hashes, indent=2))
        unpack(archive)
        os.link(archive, output)
    print(f"Verified {len(hashes)} files in {output}")


def unpack(archive, destination=None):
    """Validate the whole archive. Publish a restore only into a new directory."""
    if destination and destination.exists():
        raise FileExistsError(f"Restore needs a new folder: {destination}")
    parent = destination.parent if destination else None
    if parent:
        parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive) as z, tempfile.TemporaryDirectory(dir=parent) as tmp:
        hashes = json.loads(z.read("REVA-SHA256.json"))
        names = z.namelist()
        if len(set(n.casefold() for n in names)) != len(names) or set(names) != set(hashes) | {"REVA-SHA256.json"}:
            raise ValueError("Duplicate, unlisted or missing archive entries")
        staging = Path(tmp) / "restore"
        staging.mkdir()
        for name, expected in hashes.items():
            parts = name.split("/")
            if any(part in ("", ".", "..") or part.endswith((" ", ".")) for part in parts) or ":" in name or "\\" in name:
                raise ValueError(f"Invalid archive path: {name}")
            with z.open(name) as source:
                if destination:
                    path = staging.joinpath(*parts)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as target:
                        shutil.copyfileobj(source, target)
                    actual = digest(path)
                else:
                    actual = hashlib.file_digest(source, "sha256").hexdigest()
            if actual != expected:
                raise ValueError(f"Checksum mismatch: {name}")
        if destination:
            if verify(staging, staging / BASELINE.relative_to(ROOT)):
                raise ValueError("Restored style vault failed verification")
            staging.rename(destination)
    return len(hashes)


def benchmark():
    from PIL import Image, ImageChops, ImageStat
    from lab.kit import reva_render
    folder = BASELINE.parent / "frames"
    failures = []
    for slug in sorted(folder.iterdir()):
        if not slug.is_dir():
            continue
        samples = sorted(slug.glob("t_*.png"), key=lambda p: float(p.stem[2:]))
        if not samples:
            raise ValueError(f"No reference frames in {slug}")
        with Image.open(samples[0]) as ref:
            size = "%dx%d" % ref.size
        with tempfile.TemporaryDirectory() as tmp:
            project = ROOT / "projects" / slug.name
            if slug.name == "short-fed-425-dotcom" and not (project / "shared/sprites").exists():
                # A clean clone omits duplicated project sprites. Stage a disposable fixture.
                fixture = Path(tmp) / "fixture"
                shutil.copytree(project, fixture, ignore=shutil.ignore_patterns("qc", "audio", "out", "thumbs"))
                shutil.copytree(ROOT / "studio/styles/2d/weird-protocol/assets/sprites", fixture / "shared/sprites")
                project = fixture
            reva_render.main(["still", str(project / "ch1.html"),
                              "--at", ",".join(p.stem[2:] for p in samples), "--fmt", "png",
                              "--size", size, "--gl", "none", "--out", tmp])
            for ref in samples:
                with Image.open(ref) as a, Image.open(Path(tmp) / ref.name) as b:
                    if a.size != b.size:
                        failures.append(f"Dimensions changed: {ref}")
                        continue
                    diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
                    error = max(ImageStat.Stat(diff).rms)
                    print(f"{slug.name}/{ref.name}  max channel RMS {error:.3f}")
                    if error > 3:
                        out = ROOT / ".reva/diffs" / slug.name / ref.name
                        out.parent.mkdir(parents=True, exist_ok=True)
                        diff.save(out)
                        failures.append(f"Visual regression: {out}")
    return failures


def main(argv):
    parser = argparse.ArgumentParser(prog="reva vault")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("inventory", help="Print approved style and library checksums as JSON")
    check = sub.add_parser("verify")
    check.add_argument("--frames", action="store_true", help="Render and compare production reference frames")
    for action in ("pack", "check", "restore"):
        command = sub.add_parser(action)
        command.add_argument("archive", type=Path)
        if action == "pack":
            options = command.add_mutually_exclusive_group()
            options.add_argument("--style", help="Standalone approved style package for recovery")
            options.add_argument("--studies", action="store_true", help="Include local research media")
        if action == "restore":
            command.add_argument("--to", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "inventory":
            print(json.dumps(inventory(ROOT), indent=2))
        elif args.action == "pack":
            pack(ROOT, args.archive, studies=args.studies, style=args.style)
        elif args.action == "verify":
            problems = verify()
            if args.frames and not problems:
                problems.extend(benchmark())
            if problems:
                raise ValueError("\n".join(problems))
            saved = json.loads(BASELINE.read_bytes())
            print(f"Verified {len(saved['styles'])} approvals and {len(saved['files'])} protected files")
        else:
            print(f"Verified {unpack(args.archive, getattr(args, 'to', None))} archive files")
    except (BadZipFile, KeyError, ValueError, OSError) as exc:
        raise SystemExit(f"Vault: {exc}") from exc
