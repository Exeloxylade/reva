# REVA Colab GPU Starter Harness (STRICT OPT-IN)

> **HARD RULE:** Never run `--use-colab` or allocate a Google Colab GPU VM unless the user explicitly asks to offload a heavy GPU render. Design, code, and preview locally first (Workbench / EEVEE / Three.js).

## Local-First + Preview-First Workflow

1. **Design & Preview Locally (0 CCUs):**
   Build and iterate your `.blend`, Blender `.py` script, or CUDA script locally on your PC. Verify animation timing, camera angles, and framing locally first.
2. **Optional 3-5 Frame Lookdev Preview on Colab (~1-2 min, auto-stops VM):**
   ```cmd
   python lab/kit/reva_colab.py blender --use-colab --gpu L4 --input scene.blend --preview-frames 1,30,60 --samples 64 --out-dir preview_colab
   ```
3. **Full Render on Colab (only after user approves the preview, auto-stops VM):**
   ```cmd
   python lab/kit/reva_colab.py blender --use-colab --gpu L4 --input scene.blend --full --frames 1..120 --samples 64 --out-dir final_colab
   ```
4. **Zero-WSL Notebook Export (works immediately on Windows without WSL2):**
   ```cmd
   python lab/kit/reva_colab.py notebook --mode blender --input scene.blend --preview-frames 1,30,60 --frames 1..120 --gpu L4 --out render_colab.ipynb
   ```

## Check Environment & Setup
```cmd
python lab/kit/reva_colab.py status
python lab/kit/reva_colab.py setup-guide
```
