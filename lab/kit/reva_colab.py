#!/usr/bin/env python3
"""reva_colab.py - Opt-In Google Colab Cloud GPU Render Worker for REVA Engineering Lab.

STRICT OPT-IN POLICY:
  Never spin up a Colab GPU runtime unless the user explicitly asks to offload a heavy
  GPU render (e.g., Blender Cycles animation, CUDA AI upscaling/interpolation, high-VRAM jobs).
  Always design, code, and preview locally first (Workbench / EEVEE / Three.js).

Features:
  - Hard `--use-colab` safety gate on every command that allocates a remote GPU VM.
  - Preview-first workflow (`--preview-frames 1,30,60`) to inspect 3-5 Cycles stills before
    committing Compute Units to a full frame sequence.
  - Guaranteed `colab stop` cleanup in `try ... finally` so idle VMs never leak Google AI Pro
    Compute Units (200 CCUs/month).
  - Seamless Windows -> WSL2 bridge for Google's official `google-colab-cli`, PLUS an
    immediate zero-WSL `.ipynb` notebook generator (`notebook` subcommand).
"""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

VALID_GPUS = ("T4", "L4", "G4", "A100", "H100")
DEFAULT_GPU = "T4"
DEFAULT_BLENDER_VERSION = "4.3.2"

OPT_IN_REFUSAL = (
    "REFUSED: Google Colab cloud GPU is strictly OPT-IN to protect your Colab Compute Units.\n"
    "  * Design, code, and preview locally first (Workbench / EEVEE / Three.js).\n"
    "  * Only pass `--use-colab` when the user explicitly requests offloading to Google Colab.\n"
    "  * Tip: Use `python lab/kit/reva_colab.py status` or `notebook ...` safely without a VM."
)


# ---- Path & Environment Helpers ----

def win_to_wsl_path(path):
    """Convert a Windows path (e.g. C:\\Users\\foo\\bar) into its WSL /mnt/<drive>/... equivalent."""
    p = os.path.abspath(path)
    m = re.match(r"^([a-zA-Z]):[\\/](.*)$", p)
    if m:
        drive = m.group(1).lower()
        rest = m.group(2).replace("\\", "/")
        return f"/mnt/{drive}/{rest}"
    return p.replace("\\", "/")


def parse_frame_spec(preview_frames=None, frame_range=None):
    """Parse preview frame list ('1,30,60') or range ('1..120' or '1-120')."""
    if preview_frames:
        frames = []
        for tok in str(preview_frames).split(","):
            tok = tok.strip()
            if not tok:
                continue
            val = int(tok)
            if val < 0:
                raise ValueError(f"frame index must be >= 0, got {val}")
            if val not in frames:
                frames.append(val)
        if not frames:
            raise ValueError("--preview-frames did not contain any valid frame numbers")
        return {"mode": "preview", "frames": frames, "start": min(frames), "end": max(frames)}

    if frame_range:
        raw = str(frame_range).strip()
        m = re.match(r"^(\d+)\s*(?:\.\.|-|:)\s*(\d+)$", raw)
        if m:
            s, e = int(m.group(1)), int(m.group(2))
            if e < s:
                raise ValueError(f"invalid frame range {raw!r}: end < start")
            return {"mode": "full", "frames": None, "start": s, "end": e}
        if raw.isdigit():
            val = int(raw)
            return {"mode": "preview", "frames": [val], "start": val, "end": val}
        raise ValueError(f"invalid frame range {raw!r}; use START..END (e.g. 1..120)")

    return {"mode": "preview", "frames": [1], "start": 1, "end": 1}


def parse_resolution(res_str):
    """Parse '1920x1080' into (1920, 1080) or return None."""
    if not res_str:
        return None
    m = re.match(r"^(\d+)\s*[xX]\s*(\d+)$", str(res_str).strip())
    if not m:
        raise ValueError(f"invalid --res {res_str!r}; expected WIDTHxHEIGHT (e.g. 1920x1080)")
    return int(m.group(1)), int(m.group(2))


def detect_colab_backend():
    """Inspect local machine for native `colab` CLI or WSL2 `colab` CLI."""
    native = shutil.which("colab")
    info = {
        "os": os.name,
        "python": sys.executable,
        "python_version": sys.version.split()[0],
        "native_colab": native or "",
        "wsl_installed": False,
        "wsl_distros": [],
        "wsl_colab": "",
        "backend": "notebook-only",
        "cli_ready": False,
        "notebook_ready": True,
    }
    if native:
        info["backend"] = "native"
        info["cli_ready"] = True
        return info

    if os.name == "nt" and shutil.which("wsl"):
        try:
            res = subprocess.run(["wsl", "--list", "--quiet"], capture_output=True, timeout=10.0)
            raw = (res.stdout or b"").replace(b"\x00", b"").decode("utf-8", errors="ignore")
            distros = [line.strip() for line in raw.splitlines() if line.strip()]
            if res.returncode == 0 and distros:
                info["wsl_installed"] = True
                info["wsl_distros"] = distros
                chk = subprocess.run(
                    ["wsl", "bash", "-lc", "command -v colab"],
                    capture_output=True,
                    text=True,
                    timeout=12.0,
                )
                hit = (chk.stdout or "").strip()
                if chk.returncode == 0 and hit:
                    info["wsl_colab"] = hit
                    info["backend"] = "wsl"
                    info["cli_ready"] = True
        except Exception:
            pass
    return info


def require_opt_in(use_colab):
    """Hard guard refusing any cloud GPU operation without explicit `--use-colab`."""
    if not use_colab:
        raise SystemExit(OPT_IN_REFUSAL)


def _colab_cmd(backend_info, colab_args):
    """Build subprocess argv for invoking `colab` either natively or via WSL2."""
    backend = backend_info.get("backend")
    if backend == "native":
        return ["colab"] + list(colab_args)
    if backend == "wsl":
        joined = " ".join(shlex.quote(str(a)) for a in colab_args)
        return ["wsl", "bash", "-lc", f"colab {joined}"]
    raise SystemExit(
        "google-colab-cli is not installed yet on this machine.\n"
        "  * Option 1 (1-command CLI): run `python lab/kit/reva_colab.py setup-guide` to install WSL2 + google-colab-cli.\n"
        "  * Option 2 (works today, zero WSL): run `python lab/kit/reva_colab.py notebook ...` to generate a ready-to-run .ipynb."
    )


def _run_step(argv, dry_run=False, check=True):
    pretty = " ".join(argv)
    print(f"[reva-colab] $ {pretty}")
    if dry_run:
        return 0
    res = subprocess.run(argv)
    if check and res.returncode != 0:
        raise SystemExit(f"colab command failed (exit {res.returncode}): {pretty}")
    return res.returncode


def _format_local_for_backend(local_path, backend_info):
    if backend_info.get("backend") == "wsl":
        return win_to_wsl_path(local_path)
    return os.path.abspath(local_path)


# ---- Remote Blender Cycles GPU Runner Generator ----

def build_blender_remote_script(
    input_filename,
    frame_spec,
    samples=64,
    resolution=None,
    fps=30,
    blender_version=DEFAULT_BLENDER_VERSION,
    make_mp4=True,
    has_assets_zip=False,
    extra_args="",
):
    """Generate the Python script that runs inside Google Colab to render Blender Cycles on GPU."""
    is_blend = input_filename.lower().endswith(".blend")
    major_minor = ".".join(str(blender_version).split(".")[:2])
    tarball_name = f"blender-{blender_version}-linux-x64.tar.xz"
    download_url = f"https://download.blender.org/release/Blender{major_minor}/{tarball_name}"

    res_x = resolution[0] if resolution else 0
    res_y = resolution[1] if resolution else 0

    return f'''#!/usr/bin/env python3
"""Auto-generated by REVA reva_colab.py — runs inside Google Colab GPU runtime."""
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

WORK_DIR = "/content/reva_job"
OUT_DIR = os.path.join(WORK_DIR, "outputs")
BLENDER_ROOT = "/content/blender"
BLENDER_VER = {blender_version!r}
BLENDER_URL = {download_url!r}
INPUT_FILE = {input_filename!r}
IS_BLEND = {is_blend!r}
FRAME_SPEC = {json.dumps(frame_spec)}
SAMPLES = {int(samples)}
RES_X = {int(res_x)}
RES_Y = {int(res_y)}
FPS = {int(fps)}
MAKE_MP4 = {bool(make_mp4)!r}
HAS_ASSETS_ZIP = {bool(has_assets_zip)!r}
EXTRA_ARGS = {extra_args!r}

os.makedirs(WORK_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

print("=== [1/5] GPU CHECK ===")
subprocess.run(["nvidia-smi"], check=False)

if HAS_ASSETS_ZIP and os.path.exists("/content/reva_assets.zip"):
    print("=== [2/5] UNPACKING ASSETS ===")
    with zipfile.ZipFile("/content/reva_assets.zip", "r") as zf:
        zf.extractall(WORK_DIR)

src_in = os.path.join("/content", INPUT_FILE)
dst_in = os.path.join(WORK_DIR, INPUT_FILE)
if os.path.exists(src_in) and os.path.abspath(src_in) != os.path.abspath(dst_in):
    shutil.copy2(src_in, dst_in)

print("=== [3/5] ENSURING PORTABLE BLENDER ===")
blender_bin = os.path.join(BLENDER_ROOT, f"blender-{{BLENDER_VER}}-linux-x64", "blender")
if not os.path.exists(blender_bin):
    os.makedirs(BLENDER_ROOT, exist_ok=True)
    tar_path = os.path.join(BLENDER_ROOT, f"blender-{{BLENDER_VER}}-linux-x64.tar.xz")
    if not os.path.exists(tar_path):
        print(f"Downloading {{BLENDER_URL}} ...")
        subprocess.run(["curl", "-L", "--fail", "-o", tar_path, BLENDER_URL], check=True)
    subprocess.run(["tar", "-xf", tar_path, "-C", BLENDER_ROOT], check=True)

hook_path = os.path.join(WORK_DIR, "_reva_cycles_gpu_hook.py")
hook_code = """import bpy, os, sys
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'GPU'
scene.cycles.samples = {int(samples)}
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass

prefs = bpy.context.preferences.addons['cycles'].preferences
chosen_backend = 'CPU'
for backend in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = backend
        prefs.get_devices()
        gpu_found = False
        for d in prefs.devices:
            if d.type == backend:
                d.use = True
                gpu_found = True
            elif d.type == 'CPU':
                d.use = False
        if gpu_found:
            chosen_backend = backend
            break
    except Exception:
        continue
if chosen_backend == 'CPU':
    scene.cycles.device = 'CPU'
print('[reva-colab] Cycles backend:', chosen_backend, '| samples:', scene.cycles.samples)

if {int(res_x)} > 0 and {int(res_y)} > 0:
    scene.render.resolution_x = {int(res_x)}
    scene.render.resolution_y = {int(res_y)}
    scene.render.resolution_percentage = 100

scene.render.image_settings.file_format = 'PNG'
spec = {json.dumps(frame_spec)}
out_dir = '/content/reva_job/outputs'
if spec['mode'] == 'preview' and spec.get('frames'):
    for fnum in spec['frames']:
        scene.frame_set(int(fnum))
        scene.render.filepath = os.path.join(out_dir, f'frame_{{int(fnum):04d}}.png')
        bpy.ops.render.render(write_still=True)
        print('[reva-colab] rendered preview frame:', scene.render.filepath)
else:
    scene.frame_start = int(spec['start'])
    scene.frame_end = int(spec['end'])
    scene.render.filepath = os.path.join(out_dir, 'frame_')
    bpy.ops.render.render(animation=True)
    print('[reva-colab] rendered full animation:', scene.frame_start, '..', scene.frame_end)
"""
with open(hook_path, "w", encoding="utf-8") as fp:
    fp.write(hook_code)

print("=== [4/5] RUNNING BLENDER CYCLES GPU RENDER ===")
if IS_BLEND:
    cmd = [blender_bin, "-b", dst_in, "-P", hook_path]
else:
    cmd = [blender_bin, "-b", "-P", dst_in, "-P", hook_path]
if EXTRA_ARGS:
    cmd.extend(["--"] + EXTRA_ARGS.split())
subprocess.run(cmd, cwd=WORK_DIR, check=True)

if MAKE_MP4 and FRAME_SPEC["mode"] == "full":
    pngs = sorted(f for f in os.listdir(OUT_DIR) if f.lower().endswith(".png"))
    if pngs:
        mp4_out = os.path.join(OUT_DIR, "render_colab.mp4")
        start_num = int(FRAME_SPEC["start"])
        ff_cmd = [
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-start_number", str(start_num),
            "-i", os.path.join(OUT_DIR, "frame_%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            mp4_out,
        ]
        subprocess.run(ff_cmd, check=False)

print("=== [5/5] PACKING OUTPUTS ===")
zip_out = "/content/colab_outputs.zip"
with zipfile.ZipFile(zip_out, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, _, files in os.walk(OUT_DIR):
        for fname in sorted(files):
            full = os.path.join(root, fname)
            rel = os.path.relpath(full, OUT_DIR)
            zf.write(full, rel)
print(f"[reva-colab] DONE -> {{zip_out}} ({{os.path.getsize(zip_out)}} bytes)")
'''


# ---- Notebook Generator (Zero-WSL Ready Today!) ----

def _md_cell(lines):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line if line.endswith("\n") else line + "\n" for line in lines],
    }


def _code_cell(code_text):
    lines = code_text.splitlines(True)
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": lines,
    }


def build_colab_notebook(
    mode,
    input_path=None,
    gpu=DEFAULT_GPU,
    preview_frames="1,30,60",
    frame_range="1..120",
    samples=64,
    resolution=None,
    fps=30,
    blender_version=DEFAULT_BLENDER_VERSION,
    pip_packages=None,
):
    """Create a valid nbformat v4 .ipynb dict for preview-first GPU rendering on Google Colab."""
    fname = os.path.basename(input_path) if input_path else ("scene.blend" if mode == "blender" else "render_job.py")
    embedded_code = ""
    if input_path and os.path.isfile(input_path) and input_path.lower().endswith(".py"):
        with open(input_path, encoding="utf-8", errors="replace") as fp:
            embedded_code = fp.read()

    cells = [
        _md_cell([
            f"# REVA Opt-In Google Colab GPU Render Worker ({mode.upper()})",
            "",
            f"- **Recommended GPU:** `{gpu}` (Runtime → Change runtime type → **{gpu} GPU**)",
            "- **Workflow:** Run Step 1 (GPU check) → Step 2 (Upload/Setup) → **Step 3 (Preview Stills FIRST)** → approve look → **Step 4 (Full Render)** → Step 5 (Download & Disconnect Runtime to save Compute Units).",
        ]),
        _code_cell(
            "# Step 1: Verify GPU & Compute Environment\n"
            "!nvidia-smi\n"
        ),
    ]

    if mode == "blender":
        major_minor = ".".join(str(blender_version).split(".")[:2])
        tar_name = f"blender-{blender_version}-linux-x64.tar.xz"
        url = f"https://download.blender.org/release/Blender{major_minor}/{tar_name}"
        res_x = resolution[0] if resolution else 0
        res_y = resolution[1] if resolution else 0
        cells.append(_code_cell(
            f"# Step 2: Install Portable Blender {blender_version} + Upload Scene\n"
            "import os\n"
            "from google.colab import files\n\n"
            f"BLENDER_VER = {blender_version!r}\n"
            f"BLENDER_BIN = f'/content/blender/blender-{{BLENDER_VER}}-linux-x64/blender'\n"
            "if not os.path.exists(BLENDER_BIN):\n"
            "    !mkdir -p /content/blender\n"
            f"    !curl -L --fail -o /content/blender/{tar_name} {url}\n"
            f"    !tar -xf /content/blender/{tar_name} -C /content/blender\n"
            "print('Blender ready:', BLENDER_BIN)\n\n"
            "# Upload your .blend or .py scene (and optional assets.zip) from your PC:\n"
            "uploaded = files.upload()\n"
            f"INPUT_FILE = next(iter(uploaded.keys()), {fname!r})\n"
            "print('Active input file:', INPUT_FILE)\n"
        ))

        if embedded_code:
            cells.append(_code_cell(
                f"# Optional: Write embedded local script `{fname}` directly without manual upload\n"
                f"with open('/content/{fname}', 'w', encoding='utf-8') as fp:\n"
                f"    fp.write({embedded_code!r})\n"
                f"INPUT_FILE = {fname!r}\n"
                "print('Wrote embedded script:', INPUT_FILE)\n"
            ))

        cells.append(_code_cell(
            "# Step 3: PREVIEW FIRST — Render 3-5 Hero Frames on Cycles GPU & Inspect Inline\n"
            "import glob, os, subprocess\n"
            "from IPython.display import Image, display\n\n"
            f"PREVIEW_FRAMES = {[int(x.strip()) for x in str(preview_frames).split(',') if x.strip()]}\n"
            f"SAMPLES = {int(samples)}\n"
            f"RES_X, RES_Y = {int(res_x)}, {int(res_y)}\n"
            "os.makedirs('/content/preview_out', exist_ok=True)\n\n"
            "hook = f'''import bpy, os\n"
            "scene = bpy.context.scene\n"
            "scene.render.engine = \"CYCLES\"\n"
            "scene.cycles.device = \"GPU\"\n"
            "scene.cycles.samples = {SAMPLES}\n"
            "scene.cycles.use_denoising = True\n"
            "prefs = bpy.context.preferences.addons[\"cycles\"].preferences\n"
            "for bk in (\"OPTIX\", \"CUDA\"):\n"
            "    try:\n"
            "        prefs.compute_device_type = bk\n"
            "        prefs.get_devices()\n"
            "        if any(d.type == bk for d in prefs.devices):\n"
            "            for d in prefs.devices: d.use = (d.type == bk)\n"
            "            print(\"Cycles backend:\", bk); break\n"
            "    except Exception: pass\n"
            "if {RES_X} > 0 and {RES_Y} > 0:\n"
            "    scene.render.resolution_x, scene.render.resolution_y = {RES_X}, {RES_Y}\n"
            "scene.render.image_settings.file_format = \"PNG\"\n"
            "for f in {PREVIEW_FRAMES}:\n"
            "    scene.frame_set(int(f))\n"
            "    scene.render.filepath = f\"/content/preview_out/preview_{{int(f):04d}}.png\"\n"
            "    bpy.ops.render.render(write_still=True)\n"
            "'''\n"
            "open('/content/_preview_hook.py', 'w').write(hook)\n"
            "in_path = f'/content/{INPUT_FILE}'\n"
            "cmd = [BLENDER_BIN, '-b', in_path, '-P', '/content/_preview_hook.py'] if in_path.endswith('.blend') else [BLENDER_BIN, '-b', '-P', in_path, '-P', '/content/_preview_hook.py']\n"
            "subprocess.run(cmd, check=True)\n\n"
            "for p in sorted(glob.glob('/content/preview_out/*.png')):\n"
            "    print(p)\n"
            "    display(Image(filename=p, width=640))\n"
        ))

        fspec = parse_frame_spec(frame_range=frame_range)
        cells.append(_code_cell(
            "# Step 4: FULL RENDER (Run ONLY after approving Step 3 preview stills!)\n"
            "import os, subprocess\n"
            f"FRAME_START, FRAME_END = {int(fspec['start'])}, {int(fspec['end'])}\n"
            f"FPS = {int(fps)}\n"
            "os.makedirs('/content/final_out', exist_ok=True)\n\n"
            "full_hook = f'''import bpy\n"
            "scene = bpy.context.scene\n"
            "scene.render.engine = \"CYCLES\"\n"
            "scene.cycles.device = \"GPU\"\n"
            "scene.cycles.samples = {SAMPLES}\n"
            "scene.cycles.use_denoising = True\n"
            "prefs = bpy.context.preferences.addons[\"cycles\"].preferences\n"
            "for bk in (\"OPTIX\", \"CUDA\"):\n"
            "    try:\n"
            "        prefs.compute_device_type = bk\n"
            "        prefs.get_devices()\n"
            "        if any(d.type == bk for d in prefs.devices):\n"
            "            for d in prefs.devices: d.use = (d.type == bk)\n"
            "            break\n"
            "    except Exception: pass\n"
            "if {RES_X} > 0 and {RES_Y} > 0:\n"
            "    scene.render.resolution_x, scene.render.resolution_y = {RES_X}, {RES_Y}\n"
            "scene.frame_start, scene.frame_end = {FRAME_START}, {FRAME_END}\n"
            "scene.render.image_settings.file_format = \"PNG\"\n"
            "scene.render.filepath = \"/content/final_out/frame_\"\n"
            "bpy.ops.render.render(animation=True)\n"
            "'''\n"
            "open('/content/_full_hook.py', 'w').write(full_hook)\n"
            "in_path = f'/content/{INPUT_FILE}'\n"
            "cmd = [BLENDER_BIN, '-b', in_path, '-P', '/content/_full_hook.py'] if in_path.endswith('.blend') else [BLENDER_BIN, '-b', '-P', in_path, '-P', '/content/_full_hook.py']\n"
            "subprocess.run(cmd, check=True)\n"
            "!ffmpeg -y -framerate {FPS} -start_number {FRAME_START} -i /content/final_out/frame_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 /content/final_out/render_colab.mp4\n"
            "!cd /content/final_out && zip -r /content/colab_outputs.zip .\n"
        ))
    else:
        pkgs = " ".join(pip_packages or [])
        pip_line = f"!pip install -q {pkgs}\n" if pkgs else "# !pip install -q torch torchvision ...\n"
        cells.append(_code_cell(
            "# Step 2: Install Dependencies & Stage Local Script\n"
            + pip_line
            + (
                f"with open('/content/{fname}', 'w', encoding='utf-8') as fp:\n"
                f"    fp.write({embedded_code!r})\n"
                f"print('Staged script:', '/content/{fname}')\n"
                if embedded_code
                else "from google.colab import files\nfiles.upload()\n"
            )
        ))
        cells.append(_code_cell(
            "# Step 3: PREVIEW RUN FIRST (fast check before full batch)\n"
            f"!python /content/{fname} --preview\n"
        ))
        cells.append(_code_cell(
            "# Step 4: FULL GPU RUN (only after approving preview)\n"
            f"!python /content/{fname}\n"
            "!cd /content && zip -r /content/colab_outputs.zip outputs/\n"
        ))

    cells.append(_code_cell(
        "# Step 5: Download Outputs & Immediately Disconnect Runtime (Protects Compute Units!)\n"
        "import os\n"
        "from google.colab import files, runtime\n\n"
        "if os.path.exists('/content/colab_outputs.zip'):\n"
        "    files.download('/content/colab_outputs.zip')\n"
        "else:\n"
        "    print('No /content/colab_outputs.zip found — check Step 3/4 output.')\n\n"
        "# Uncomment below to auto-disconnect VM right after download finishes:\n"
        "# runtime.unassign()\n"
    ))

    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
            "accelerator": "GPU",
            "colab": {"provenance": [], "gpuType": gpu},
        },
        "cells": cells,
    }


# ---- CLI Subcommands ----

def cmd_status(a):
    info = detect_colab_backend()
    if a.json:
        print(json.dumps(info, indent=2))
        return
    print("=== REVA GOOGLE COLAB GPU WORKER STATUS ===")
    print("  policy         STRICT OPT-IN ONLY (requires --use-colab)")
    print(f"  backend        {info['backend']}")
    print(f"  cli_ready      {info['cli_ready']} (1-command headless GPU offload)")
    print(f"  notebook_ready {info['notebook_ready']} (zero-WSL .ipynb generator)")
    if info["native_colab"]:
        print(f"  native_colab   {info['native_colab']}")
    if info["os"] == "nt":
        print(f"  wsl_installed  {info['wsl_installed']}" + (f" ({', '.join(info['wsl_distros'])})" if info["wsl_distros"] else ""))
        if info["wsl_colab"]:
            print(f"  wsl_colab      {info['wsl_colab']}")
    if not info["cli_ready"]:
        print("\n  Next step for 1-command CLI offload: python lab/kit/reva_colab.py setup-guide")
        print("  Or generate a Colab notebook today:  python lab/kit/reva_colab.py notebook --mode blender --input <file> --out render_colab.ipynb")


def cmd_setup_guide(a):
    print("""=== REVA GOOGLE COLAB CLI SETUP GUIDE (WINDOWS + WSL2) ===

1. Verify your Google AI Pro Compute Units (200 CCUs/month):
   Open https://colab.research.google.com -> top-right runtime menu -> View resources.

2. Install WSL2 (one-time, Administrator PowerShell, then reboot):
   wsl --install

3. Inside Ubuntu (WSL terminal), install uv + Google's official google-colab-cli:
   curl -LsSf https://astral.sh/uv/install.sh | sh
   uv tool install google-colab-cli --with "jupyter-kernel-client<1.0" --with "keyrings.alt"

4. Authenticate once (prints an OAuth link you open in your Windows browser):
   colab new -s auth-check
   colab stop -s auth-check

5. Verify REVA sees it automatically:
   python lab/kit/reva_colab.py status
   python reva_lab.py engines

6. Usage (STRICT OPT-IN — preview first, then full render):
   # 3-frame Cycles lookdev preview on L4 GPU (~1-2 min, auto-stops VM):
   python lab/kit/reva_colab.py blender --use-colab --gpu L4 --input scene.blend --preview-frames 1,30,60 --out-dir preview_colab

   # Full Cycles render after you approve the preview (auto-stops VM):
   python lab/kit/reva_colab.py blender --use-colab --gpu L4 --input scene.blend --full --frames 1..120 --out-dir final_colab

   # Zero-WSL alternative (works immediately today):
   python lab/kit/reva_colab.py notebook --mode blender --input scene.blend --preview-frames 1,30,60 --out render_colab.ipynb
""")


def cmd_notebook(a):
    res = parse_resolution(a.res) if a.res else None
    pkgs = [p.strip() for p in (a.pip or "").split(",") if p.strip()]
    nb = build_colab_notebook(
        mode=a.mode,
        input_path=a.input,
        gpu=a.gpu,
        preview_frames=a.preview_frames,
        frame_range=a.frames,
        samples=a.samples,
        resolution=res,
        fps=a.fps,
        blender_version=a.blender_version,
        pip_packages=pkgs,
    )
    out_path = os.path.abspath(a.out)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fp:
        json.dump(nb, fp, indent=2, ensure_ascii=False)
        fp.write("\n")
    print(f"wrote Colab GPU notebook ({a.mode}, gpu={a.gpu}) -> {out_path}")


def cmd_run(a):
    require_opt_in(a.use_colab)
    if not os.path.isfile(a.script):
        raise SystemExit(f"script not found: {a.script}")
    backend = detect_colab_backend()
    if not backend["cli_ready"] and not a.dry_run:
        _colab_cmd(backend, ["version"])  # raises helpful instructions
    if a.dry_run and not backend["cli_ready"]:
        backend = dict(backend, backend="wsl" if os.name == "nt" else "native")

    session = a.session or f"reva-gpu-{int(time.time())}"
    out_dir = os.path.abspath(a.out_dir)
    os.makedirs(out_dir, exist_ok=True)

    started = False
    try:
        _run_step(_colab_cmd(backend, ["new", "--gpu", a.gpu, "-s", session]), dry_run=a.dry_run)
        started = True

        for up in (a.upload or []):
            if not os.path.exists(up):
                raise SystemExit(f"upload path not found: {up}")
            remote_name = os.path.basename(os.path.abspath(up))
            local_ref = _format_local_for_backend(up, backend)
            _run_step(_colab_cmd(backend, ["upload", "-s", session, local_ref, f"/content/{remote_name}"]), dry_run=a.dry_run)

        script_ref = _format_local_for_backend(a.script, backend)
        _run_step(_colab_cmd(backend, ["exec", "-s", session, "--timeout", "0", "-f", script_ref]), dry_run=a.dry_run)

        for dl in (a.download or []):
            dl_name = os.path.basename(dl.rstrip("/")) or "output"
            local_dst = _format_local_for_backend(os.path.join(out_dir, dl_name), backend)
            _run_step(_colab_cmd(backend, ["download", "-s", session, dl, local_dst]), dry_run=a.dry_run)
    finally:
        if started and not a.keep_alive:
            print(f"[reva-colab] Auto-stopping Colab session '{session}' to protect Compute Units...")
            _run_step(_colab_cmd(backend, ["stop", "-s", session]), dry_run=a.dry_run, check=False)


def cmd_blender(a):
    require_opt_in(a.use_colab)
    if not os.path.isfile(a.input):
        raise SystemExit(f"Blender input file not found: {a.input}")

    if a.full and a.preview_frames:
        raise SystemExit("pass either --preview-frames OR --full, not both")
    if a.full:
        frame_spec = parse_frame_spec(frame_range=a.frames)
    else:
        frame_spec = parse_frame_spec(preview_frames=a.preview_frames or "1")
    resolution = parse_resolution(a.res) if a.res else None

    backend = detect_colab_backend()
    if not backend["cli_ready"] and not a.dry_run:
        _colab_cmd(backend, ["version"])
    if a.dry_run and not backend["cli_ready"]:
        backend = dict(backend, backend="wsl" if os.name == "nt" else "native")

    session = a.session or f"reva-blender-{int(time.time())}"
    out_dir = os.path.abspath(a.out_dir)
    os.makedirs(out_dir, exist_ok=True)

    input_abs = os.path.abspath(a.input)
    input_name = os.path.basename(input_abs)

    tmp_dir = tempfile.mkdtemp(prefix="reva_colab_")
    assets_zip = None
    started = False
    try:
        if a.assets_dir:
            if not os.path.isdir(a.assets_dir):
                raise SystemExit(f"assets directory not found: {a.assets_dir}")
            assets_zip = os.path.join(tmp_dir, "reva_assets.zip")
            with zipfile.ZipFile(assets_zip, "w", zipfile.ZIP_DEFLATED) as zf:
                for root, _, files in os.walk(a.assets_dir):
                    for fname in sorted(files):
                        full = os.path.join(root, fname)
                        zf.write(full, os.path.relpath(full, a.assets_dir))

        remote_py = build_blender_remote_script(
            input_filename=input_name,
            frame_spec=frame_spec,
            samples=a.samples,
            resolution=resolution,
            fps=a.fps,
            blender_version=a.blender_version,
            make_mp4=(not a.no_mp4),
            has_assets_zip=bool(assets_zip),
            extra_args=a.extra_args or "",
        )
        runner_path = os.path.join(tmp_dir, "_reva_colab_blender_runner.py")
        with open(runner_path, "w", encoding="utf-8") as fp:
            fp.write(remote_py)

        if a.dry_run:
            saved_preview_runner = os.path.join(out_dir, "_dry_run_colab_runner.py")
            shutil.copy2(runner_path, saved_preview_runner)
            print(f"[reva-colab] dry-run runner written -> {saved_preview_runner}")

        _run_step(_colab_cmd(backend, ["new", "--gpu", a.gpu, "-s", session]), dry_run=a.dry_run)
        started = True

        _run_step(
            _colab_cmd(backend, ["upload", "-s", session, _format_local_for_backend(input_abs, backend), f"/content/{input_name}"]),
            dry_run=a.dry_run,
        )
        if assets_zip:
            _run_step(
                _colab_cmd(backend, ["upload", "-s", session, _format_local_for_backend(assets_zip, backend), "/content/reva_assets.zip"]),
                dry_run=a.dry_run,
            )

        _run_step(
            _colab_cmd(backend, ["exec", "-s", session, "--timeout", "0", "-f", _format_local_for_backend(runner_path, backend)]),
            dry_run=a.dry_run,
        )

        local_zip = os.path.join(out_dir, "colab_outputs.zip")
        _run_step(
            _colab_cmd(backend, ["download", "-s", session, "/content/colab_outputs.zip", _format_local_for_backend(local_zip, backend)]),
            dry_run=a.dry_run,
        )

        if not a.dry_run and os.path.isfile(local_zip):
            with zipfile.ZipFile(local_zip, "r") as zf:
                zf.extractall(out_dir)
            print(f"[reva-colab] Extracted render outputs -> {out_dir}")
    finally:
        if started and not a.keep_alive:
            print(f"[reva-colab] Auto-stopping Colab session '{session}' to protect Compute Units...")
            _run_step(_colab_cmd(backend, ["stop", "-s", session]), dry_run=a.dry_run, check=False)
        shutil.rmtree(tmp_dir, ignore_errors=True)


def cmd_usage(a):
    backend = detect_colab_backend()
    _run_step(_colab_cmd(backend, ["usage"]))


def build_parser():
    ap = argparse.ArgumentParser(
        prog="reva_colab.py",
        description="REVA Strict Opt-In Google Colab Cloud GPU Render Worker",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("status", help="check native/WSL google-colab-cli and notebook readiness (0 CCUs)")
    s.add_argument("--json", action="store_true")

    sub.add_parser("usage", help="check Google Colab Compute Unit balance & burn rates via colab CLI (0 CCUs)")

    sub.add_parser("setup-guide", help="print Windows WSL2 + google-colab-cli setup steps (0 CCUs)")

    s = sub.add_parser("notebook", help="generate a preview-first .ipynb Colab GPU notebook (zero WSL, 0 CCUs)")
    s.add_argument("--mode", choices=("blender", "python"), default="blender")
    s.add_argument("--input", help="local .blend or .py file to bundle/reference")
    s.add_argument("--gpu", choices=VALID_GPUS, default=DEFAULT_GPU)
    s.add_argument("--preview-frames", default="1,30,60", help="comma-separated hero frames for Step 3 lookdev preview")
    s.add_argument("--frames", default="1..120", help="full animation frame range for Step 4 (START..END)")
    s.add_argument("--samples", type=int, default=64)
    s.add_argument("--res", help="override resolution WIDTHxHEIGHT (e.g. 1920x1080)")
    s.add_argument("--fps", type=int, default=30)
    s.add_argument("--blender-version", default=DEFAULT_BLENDER_VERSION)
    s.add_argument("--pip", help="comma-separated pip packages for --mode python")
    s.add_argument("--out", required=True, help="output .ipynb path")

    s = sub.add_parser("run", help="run a local Python GPU script on Google Colab (requires --use-colab)")
    s.add_argument("--use-colab", action="store_true", help="REQUIRED explicit opt-in flag to allocate a Colab GPU VM")
    s.add_argument("--gpu", choices=VALID_GPUS, default=DEFAULT_GPU)
    s.add_argument("--script", required=True, help="local .py script to run remotely")
    s.add_argument("--upload", action="append", default=[], help="local file to upload to /content/<name> (repeatable)")
    s.add_argument("--download", action="append", default=[], help="remote file path to download (repeatable)")
    s.add_argument("--out-dir", default="colab_out", help="local output directory")
    s.add_argument("--session", help="optional custom Colab session name")
    s.add_argument("--keep-alive", action="store_true", help="do not auto-stop VM after download (not recommended)")
    s.add_argument("--dry-run", action="store_true", help="print commands without allocating a VM")

    s = sub.add_parser("blender", help="render Blender Cycles on Colab GPU with preview-first + auto-stop (requires --use-colab)")
    s.add_argument("--use-colab", action="store_true", help="REQUIRED explicit opt-in flag to allocate a Colab GPU VM")
    s.add_argument("--gpu", choices=VALID_GPUS, default=DEFAULT_GPU)
    s.add_argument("--input", required=True, help="local .blend file or Blender Python .py scene script")
    s.add_argument("--assets-dir", help="optional local textures/assets folder to zip & unpack on Colab")
    s.add_argument("--preview-frames", help="comma-separated hero frames to render first (e.g. 1,30,60)")
    s.add_argument("--full", action="store_true", help="render full animation range (only after approving preview!)")
    s.add_argument("--frames", default="1..90", help="frame range for --full mode (START..END)")
    s.add_argument("--samples", type=int, default=64)
    s.add_argument("--res", help="override resolution WIDTHxHEIGHT (e.g. 1920x1080)")
    s.add_argument("--fps", type=int, default=30)
    s.add_argument("--blender-version", default=DEFAULT_BLENDER_VERSION)
    s.add_argument("--no-mp4", action="store_true", help="skip ffmpeg MP4 assembly in --full mode")
    s.add_argument("--extra-args", default="", help="extra CLI args passed after `--` to Blender script")
    s.add_argument("--out-dir", default="colab_out", help="local output directory")
    s.add_argument("--session", help="optional custom Colab session name")
    s.add_argument("--keep-alive", action="store_true", help="do not auto-stop VM after download (not recommended)")
    s.add_argument("--dry-run", action="store_true", help="generate runner and print commands without allocating a VM")

    return ap


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(argv)
    dispatch = {
        "status": cmd_status,
        "usage": cmd_usage,
        "setup-guide": cmd_setup_guide,
        "notebook": cmd_notebook,
        "run": cmd_run,
        "blender": cmd_blender,
    }
    dispatch[a.cmd](a)


if __name__ == "__main__":
    main()
