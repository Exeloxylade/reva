---
name: reva-colab
description: "STRICT OPT-IN Google Colab Cloud GPU Render Worker skill & complete Windows/WSL2 setup tutorial for REVA (`lab/kit/reva_colab.py` + `lab/harnesses/colab-gpu/`). NEVER use automatically — only invoke when the user explicitly requests offloading a GPU-heavy render (Blender Cycles OptiX/CUDA animations, CUDA AI upscaling/interpolation/tracking, or high-VRAM jobs). Always design, code, and preview locally first, run `--preview-frames` lookdev checks before `--full`, and auto-stop VMs to protect Compute Units."
---

# REVA Opt-In Google Colab Cloud GPU Worker (`reva-colab`)

> **HARD OPT-IN RULE:** Never allocate a Google Colab GPU VM (`--use-colab`) unless the user **explicitly asks** to offload a render to Google Colab. `colab-gpu` is marked `"opt_in_only": true` in [`lab/engines.json`](../../lab/engines.json) and excluded from automatic `reva-lab recommend` results.

**CLI:** `python lab/kit/reva_colab.py ...`
**Harness:** [`lab/harnesses/colab-gpu/`](../../lab/harnesses/colab-gpu/README.md) (`README.md`, `colab_job.json`, `render_job.py`, `REVA_Blender_T4_Worker.ipynb`)
**Tests:** [`tests/test_colab_gpu.py`](../../tests/test_colab_gpu.py)

---

## 1. Local-First + Preview-First Workflow (Mandatory)

Coding, design, iteration, and live previews **always stay on your local PC (0 CCUs)**:

1. **Design & Animate Locally (0 CCUs):**
   - Build and iterate your `.blend` / Blender `.py` / Three.js / HyperFrames / CUDA script locally.
   - Verify camera angles, timing, proportions, and motion using fast local previews (Blender Workbench/EEVEE playblasts or `reva_render.py still`).
2. **Optional 3–5 Frame Lookdev Preview on Colab (only when user requests):**
   - Render 3–5 hero frames at final Cycles GPU quality (`--preview-frames 1,30,60`) and download them to your PC.
   - Visually inspect lighting, materials, and denoising before spending runtime on the full animation.
3. **Full GPU Render on Colab (only after user approves the preview):**
   - Run `--full --frames 1..120`, download `colab_outputs.zip` (PNGs + H.264 MP4) back to your local study folder, and **automatically terminate the VM (`colab stop`)** in a `finally:` block so idle VMs never leak Compute Units or free T4 quota.
4. **Final Mix & QA Locally (0 CCUs):**
   - Audio/SFX mastering, captions, compositing, and `reva-qa` review happen back on your local machine.

---

## 2. Which GPU Should You Choose?

| GPU Flag | Hardware | Best For | Tier Required |
|---|---|---|---|
| `--gpu T4` *(default)* | NVIDIA T4 (16 GB VRAM) | Free-tier offload, CUDA-only AI tools (upscalers, RIFE, tracking), lighter Cycles jobs | **Free Colab** (1 GPU at a time, ~2–4 hrs/day dynamic) or Pro |
| `--gpu L4` | NVIDIA L4 (24 GB VRAM, Ada RT Cores) | **Best sweet spot for Blender Cycles OptiX** (~3–4× faster than T4, ~2–3× cheaper in CCUs than A100) | Colab Pro / Google AI Pro (when CCUs active) / Pay-As-You-Go |
| `--gpu G4` / `A100` | High-end / 40–80 GB VRAM | Huge AI models or scenes exceeding 24 GB VRAM | Colab Pro / Pro+ / Google AI Ultra |

*(Note: On a laptop with a dedicated GPU such as an AMD RX 6800S, local Blender Workbench/EEVEE and single-frame Cycles checks are already fast. Use Colab mainly for multi-hundred-frame Cycles animations, CUDA-only AI tools, or keeping your laptop cool and free during long renders.)*

---

## 3. One-Time Windows Setup Tutorial (WSL2 + `google-colab-cli`)

Google's official `google-colab-cli` depends on POSIX `termios`/`tty`, so on Windows it runs cleanly inside **WSL2 Ubuntu**, while `reva_colab.py` automatically translates Windows paths (`C:\...` → `/mnt/c/...`).

### Step A — Enable WSL2 (Administrator PowerShell, once + reboot)
1. Press the **Windows key**, type **`PowerShell`**, click **Run as administrator**.
2. Run:
   ```powershell
   wsl --install
   ```
3. **Restart your PC.**

### Step B — Install Ubuntu into WSL2 (normal PowerShell, if not auto-installed)
```powershell
wsl --install -d Ubuntu --no-launch
```

### Step C — Install `uv` + `google-colab-cli` + Persistent Keyring inside WSL2
> **Important Windows/WSL gotcha:** Headless WSL Ubuntu has no desktop keyring daemon, so without `keyrings.alt` the CLI forgets your login after every command. Always include `--with "keyrings.alt"`!

Run from PowerShell:
```powershell
@'
set -e
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv tool install --force google-colab-cli --with 'jupyter-kernel-client<1.0' --with 'keyrings.alt'
ln -sf "$HOME/.local/bin/colab" /usr/local/bin/colab
ln -sf "$HOME/.local/bin/uv" /usr/local/bin/uv
colab version
'@ | ForEach-Object { $_ -replace "`r`n", "`n" } | wsl bash -s
```

### Step D — One-Time Google Sign-In (0 CCUs, does NOT start a GPU)
Run:
```powershell
wsl bash -lc "colab usage"
```
1. Open the printed Google OAuth URL in your browser.
2. Sign in with your Google account and click **Allow**.
3. Copy the displayed **authorization code** and paste it back into the terminal.
4. Confirm persistence (second run must succeed with zero prompts and zero warnings):
   ```powershell
   python lab/kit/reva_colab.py status
   python lab/kit/reva_colab.py usage
   python reva_lab.py engines --kind cloud-gpu
   ```
   Expected result: `colab-gpu` shows **`[READY]`** and **`[OPT-IN ONLY]`**, `Active assignments: 0`.

---

## 4. Usage Reference (`reva_colab.py`)

### Read-Only / Safe Checks (0 CCUs, no `--use-colab` needed)
```cmd
:: Check WSL/CLI readiness
python lab/kit/reva_colab.py status

:: Check live Compute Unit balance & active VMs
python lab/kit/reva_colab.py usage

:: Check active Colab sessions directly
wsl bash -lc "colab sessions"

:: Print Windows setup instructions anytime
python lab/kit/reva_colab.py setup-guide
```

### Blender Cycles GPU Offload (STRICT OPT-IN — requires `--use-colab`)
```cmd
:: 1. Dry-run first if you want to inspect the exact remote plan (0 CCUs)
python lab/kit/reva_colab.py blender --use-colab --dry-run --gpu T4 --input scene.blend --preview-frames 1,30,60 --out-dir preview_colab

:: 2. Render 3-frame Cycles lookdev preview first (downloads PNGs + auto-stops VM)
python lab/kit/reva_colab.py blender --use-colab --gpu T4 --input scene.blend --preview-frames 1,30,60 --samples 64 --res 1920x1080 --out-dir preview_colab

:: 3. After user approves preview, render full animation + MP4 (downloads zip + auto-stops VM)
python lab/kit/reva_colab.py blender --use-colab --gpu T4 --input scene.blend --full --frames 1..120 --samples 64 --res 1920x1080 --fps 30 --out-dir final_colab

:: Optional: bundle textures/assets folder alongside .blend or .py
python lab/kit/reva_colab.py blender --use-colab --gpu L4 --input render.py --assets-dir ./textures --full --frames 1..120 --out-dir final_colab
```

### Generic CUDA / Python GPU Script Offload (STRICT OPT-IN — requires `--use-colab`)
```cmd
python lab/kit/reva_colab.py run --use-colab --gpu T4 --script my_cuda_job.py --upload input.mp4 --download /content/outputs/upscaled.mp4 --out-dir colab_out
```

### Zero-WSL Fallback: Self-Contained Notebook Export (0 CCUs, works on any PC)
```cmd
:: Blender Cycles preview-first notebook
python lab/kit/reva_colab.py notebook --mode blender --input scene.blend --gpu T4 --preview-frames 1,30,60 --frames 1..120 --samples 64 --out render_colab.ipynb

:: Custom Python/CUDA notebook
python lab/kit/reva_colab.py notebook --mode python --input my_cuda_job.py --gpu T4 --pip torch,numpy --out cuda_job.ipynb
```
Upload the generated `.ipynb` in Colab via **File → Upload notebook**, choose **Runtime → Change runtime type → T4/L4 GPU**, run Steps 1–3 to inspect preview stills inline, then Step 4–5 to render, download, and disconnect (`runtime.unassign()`).

---

## 5. Emergency Cleanup & Troubleshooting

- **Ensure zero Colab VMs are left running:**
  ```cmd
  wsl bash -lc "colab stop --all"
  ```
- **"REFUSED: Google Colab cloud GPU is strictly OPT-IN":** Intentional safety guard — only add `--use-colab` when the user explicitly requests Colab offload.
- **"Could not save OAuth token to OS keyring":** Re-run Step C with `--with 'keyrings.alt'`, then run `wsl bash -lc "colab usage"` once to save the token.
- **Google AI Pro shows `0.00 compute units` / L4 missing:** Check (1) same Gmail in Colab vs Google One, (2) not on a free trial/promo month (Colab units start after the first paid charge), (3) main plan payer vs Family Sharing member, or (4) submit **Help → Send feedback** in Colab / contact Google One Support to sync entitlements. Meanwhile, free `--gpu T4` works right away.
- **WSL cold-start delay:** The first `wsl` call after idling takes ~5–10 seconds to wake the Linux VM (`reva_colab.py` and `lab_engine.py` allow a 12s probe window).
- **Long Cycles frames timing out:** `reva_colab.py` passes `--timeout 0` to `colab exec` so slow raytraced frames never trip `colab`'s default 30-second output timeout.
- **Re-login / switch Google account:**
  ```cmd
  wsl bash -lc "colab logout && colab usage"
  ```
