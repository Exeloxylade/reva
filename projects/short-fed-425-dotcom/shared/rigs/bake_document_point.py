"""Bake the editable OpenBone document gesture for REVA's frame renderer."""

from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile


RIG_DIR = Path(__file__).resolve().parent
RIG_PATH = RIG_DIR / "weirdo-document-point.obone"
OUT_DIR = RIG_DIR / "sheets"
CLIP_NAME = "Document point"


def main():
    rig = json.loads(RIG_PATH.read_text(encoding="utf-8"))
    clip = next(clip for clip in rig["animations"] if clip["name"] == CLIP_NAME)
    fps = rig["fps"]
    expected_frames = round(clip["duration"] * fps)
    npx = shutil.which("npx.cmd" if os.name == "nt" else "npx")
    if not npx:
        raise SystemExit("Node.js and npx are required to bake the editable OpenBone rig.")

    OUT_DIR.mkdir(exist_ok=True)
    with TemporaryDirectory() as temp:
        work_dir = Path(temp)
        subprocess.run(
            [npx, "--yes", "openbone@0.4.20", "export", str(RIG_PATH), "--format",
             "spritesheet", "--engine", "generic", "--animations", CLIP_NAME,
             "--fps", str(fps), "--transparent", "--out", str(work_dir)],
            check=True,
        )
        archive_path = next(work_dir.glob("*-spritesheet-generic.zip"))
        with ZipFile(archive_path) as archive:
            manifest_name = next(name for name in archive.namelist() if name.endswith(".multiatlas.json"))
            atlas_dir = PurePosixPath(manifest_name).parent
            atlas = json.loads(archive.read(manifest_name))
            pages = []
            numbered_frames = {}
            for page_number, texture in enumerate(atlas["textures"]):
                data = archive.read(str(atlas_dir / texture["image"]))
                filename = "point-" + sha256(data).hexdigest()[:12] + ".png"
                pages.append((filename, data))
                for item in texture["frames"]:
                    if item["rotated"]:
                        raise ValueError("OpenBone returned an unsupported rotated frame.")
                    rect = item["frame"]
                    trim = item["spriteSourceSize"]
                    frame_number = int(item["filename"].rsplit("_", 1)[1])
                    numbered_frames[frame_number] = [
                        page_number, rect["x"], rect["y"], rect["w"], rect["h"], trim["x"], trim["y"],
                    ]

        frames = [numbered_frames[i] for i in range(1, expected_frames + 1)]
        if len(numbered_frames) != expected_frames:
            raise ValueError(f"Expected {expected_frames} frames, got {len(numbered_frames)}.")

        playback = {
            "fps": fps,
            "origin": [rig["originX"], rig["originY"]],
            "pages": [filename for filename, _ in pages],
            "frames": frames,
        }
        manifest = "window.WEIRDO_DOCUMENT_POINT = " + json.dumps(playback, separators=(",", ":")) + ";\n"
        with TemporaryDirectory(dir=OUT_DIR) as pending_dir:
            pending = Path(pending_dir)
            for filename, data in pages:
                cached_page = OUT_DIR / filename
                if cached_page.exists() and cached_page.read_bytes() == data:
                    continue
                (pending / filename).write_bytes(data)
                (pending / filename).replace(cached_page)
            (pending / "document_point.js").write_text(manifest, encoding="utf-8")
            (pending / "document_point.js").replace(OUT_DIR / "document_point.js")
        print(f"Ready for REVA. {len(frames)} frames at {fps} fps in {len(pages)} atlas pages.")


if __name__ == "__main__":
    main()
