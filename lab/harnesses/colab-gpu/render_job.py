#!/usr/bin/env python3
"""Starter CUDA/GPU worker script for `reva_colab.py run --use-colab --script render_job.py`."""
import argparse
import os
import subprocess


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="run fast preview pass first")
    ap.add_argument("--out-dir", default="/content/outputs")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    subprocess.run(["nvidia-smi"], check=False)
    mode = "preview" if args.preview else "full"
    marker = os.path.join(args.out_dir, f"job_{mode}.txt")
    with open(marker, "w", encoding="utf-8") as fp:
        fp.write(f"REVA Colab GPU starter job completed ({mode}).\n")
    print(f"[render_job] wrote {marker}")


if __name__ == "__main__":
    main()
