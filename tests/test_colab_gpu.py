#!/usr/bin/env python3
"""Unit tests for the strict opt-in Google Colab GPU branch (`colab-gpu` + `reva_colab.py`)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))
sys.path.insert(0, os.path.join(REPO_ROOT, "lab", "kit"))

import lab_engine
import reva_colab


class TestColabOptInBranch(unittest.TestCase):
    def test_engines_registry_marks_colab_opt_in_only(self):
        inv = lab_engine.probe_all()
        colab = next((e for e in inv["engines"] if e["id"] == "colab-gpu"), None)
        self.assertIsNotNone(colab, "colab-gpu must be registered in lab/engines.json")
        self.assertTrue(colab["opt_in_only"])
        self.assertEqual(colab["kind"], "cloud-gpu")
        self.assertTrue(colab["harness_exists"])
        self.assertIn(colab["status"], ("partial", "ready"))

    def test_recommend_excludes_opt_in_engines_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            study_dir = os.path.join(tmp, "gpu-study")
            os.makedirs(study_dir, exist_ok=True)
            with open(os.path.join(study_dir, "study.json"), "w", encoding="utf-8") as fp:
                json.dump({"study": "gpu-study", "techniques": {}}, fp)

            rec_default = lab_engine.recommend_for_study(
                study_dir, tags="cloud-gpu,colab-gpu,cycles-optix,cuda-ai"
            )
            auto_ids = [e["id"] for e in rec_default["ready_candidates"] + rec_default["upgrade_candidates"]]
            self.assertNotIn("colab-gpu", auto_ids)
            opt_ids = [e["id"] for e in rec_default.get("opt_in_engines", [])]
            self.assertIn("colab-gpu", opt_ids)

            rec_opt_in = lab_engine.recommend_for_study(
                study_dir, tags="cloud-gpu,colab-gpu,cycles-optix", include_opt_in=True
            )
            included_ids = [e["id"] for e in rec_opt_in["ready_candidates"] + rec_opt_in["upgrade_candidates"]]
            self.assertIn("colab-gpu", included_ids)

    def test_cli_refuses_without_explicit_use_colab_flag(self):
        script = os.path.join(REPO_ROOT, "lab", "kit", "reva_colab.py")
        sample = os.path.join(REPO_ROOT, "lab", "harnesses", "blender-bpy", "render.py")
        for subcmd, extra in (
            ("blender", ["--input", sample, "--preview-frames", "1,10"]),
            ("run", ["--script", sample]),
        ):
            res = subprocess.run(
                [sys.executable, script, subcmd] + extra,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res.returncode, 0, f"{subcmd} must refuse without --use-colab")
            self.assertIn("STRICTLY OPT-IN", (res.stdout + res.stderr).upper())

    def test_win_to_wsl_path_and_frame_parsing(self):
        self.assertEqual(
            reva_colab.win_to_wsl_path(r"C:\Users\Ahmad\scene.blend"),
            "/mnt/c/Users/Ahmad/scene.blend",
        )
        prev = reva_colab.parse_frame_spec(preview_frames="1, 30, 60, 30")
        self.assertEqual(prev["mode"], "preview")
        self.assertEqual(prev["frames"], [1, 30, 60])

        full = reva_colab.parse_frame_spec(frame_range="1..120")
        self.assertEqual(full["mode"], "full")
        self.assertEqual((full["start"], full["end"]), (1, 120))
        self.assertEqual(reva_colab.parse_resolution("1920x1080"), (1920, 1080))

    def test_notebook_generation_blender_and_python(self):
        script = os.path.join(REPO_ROOT, "lab", "kit", "reva_colab.py")
        sample = os.path.join(REPO_ROOT, "lab", "harnesses", "blender-bpy", "render.py")
        with tempfile.TemporaryDirectory() as tmp:
            nb_blend = os.path.join(tmp, "blender_render.ipynb")
            res = subprocess.run(
                [
                    sys.executable, script, "notebook",
                    "--mode", "blender",
                    "--input", sample,
                    "--gpu", "L4",
                    "--preview-frames", "1,25,50",
                    "--frames", "1..90",
                    "--samples", "64",
                    "--res", "1920x1080",
                    "--out", nb_blend,
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertTrue(os.path.isfile(nb_blend))
            with open(nb_blend, encoding="utf-8") as fp:
                data = json.load(fp)
            self.assertEqual(data["nbformat"], 4)
            self.assertEqual(data["metadata"]["colab"]["gpuType"], "L4")
            joined = "\n".join("".join(c["source"]) for c in data["cells"])
            self.assertIn("PREVIEW FIRST", joined)
            self.assertIn("OPTIX", joined)
            self.assertIn("runtime.unassign()", joined)

            nb_py = os.path.join(tmp, "python_job.ipynb")
            subprocess.run(
                [
                    sys.executable, script, "notebook",
                    "--mode", "python",
                    "--input", os.path.join(REPO_ROOT, "lab", "harnesses", "colab-gpu", "render_job.py"),
                    "--gpu", "T4",
                    "--pip", "torch,numpy",
                    "--out", nb_py,
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            with open(nb_py, encoding="utf-8") as fp:
                py_data = json.load(fp)
            py_joined = "\n".join("".join(c["source"]) for c in py_data["cells"])
            self.assertIn("pip install -q torch numpy", py_joined)

    def test_blender_dry_run_preview_and_auto_stop(self):
        script = os.path.join(REPO_ROOT, "lab", "kit", "reva_colab.py")
        sample = os.path.join(REPO_ROOT, "lab", "harnesses", "blender-bpy", "render.py")
        with tempfile.TemporaryDirectory() as tmp:
            res = subprocess.run(
                [
                    sys.executable, script, "blender",
                    "--use-colab", "--dry-run",
                    "--gpu", "L4",
                    "--input", sample,
                    "--preview-frames", "1,30,60",
                    "--samples", "48",
                    "--res", "1280x720",
                    "--session", "test-preview-sess",
                    "--out-dir", tmp,
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            out = res.stdout + res.stderr
            self.assertIn("new --gpu L4 -s test-preview-sess", out)
            self.assertIn("stop -s test-preview-sess", out)
            runner_file = os.path.join(tmp, "_dry_run_colab_runner.py")
            self.assertTrue(os.path.isfile(runner_file))
            with open(runner_file, encoding="utf-8") as fp:
                runner_txt = fp.read()
            compile(runner_txt, runner_file, "exec")
            self.assertIn("'OPTIX', 'CUDA'", runner_txt)
            self.assertIn("[1, 30, 60]", runner_txt)
            self.assertIn("SAMPLES = 48", runner_txt)


if __name__ == "__main__":
    unittest.main()
