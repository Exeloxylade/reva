"""Tests for lightweight Channel Story Lens (`reva lens`) and `reva brief` auto-loading."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lab.kit import reva_brief
from scripts import lens_ops
from scripts import style_registry as SR


class TestChannelStoryLens(unittest.TestCase):
    def test_init_list_and_show_lens_isolated_studio(self):
        with tempfile.TemporaryDirectory() as td:
            studio = Path(td) / "studio"
            p = lens_ops.init_lens("primate-economics", studio_root=studio)
            self.assertTrue(p.is_file())
            txt = p.read_text(encoding="utf-8")
            self.assertIn("Ingredients to Hunt During Research", txt)
            self.assertIn("Signature Hook", txt)

            # Re-init without --force preserves manual edits
            p.write_text("# Custom Lens\nKeep this exact voice.\n", encoding="utf-8")
            p2 = lens_ops.init_lens("primate-economics", studio_root=studio)
            self.assertEqual(p2.read_text(encoding="utf-8"), "# Custom Lens\nKeep this exact voice.\n")

            rows = lens_ops.list_lenses(studio_root=studio)
            self.assertEqual([r["slug"] for r in rows], ["primate-economics"])

            found, src = lens_ops.find_lens_for_style("primate-economics", studio_root=studio)
            self.assertEqual(found, p.resolve())
            self.assertEqual(src, "lens:primate-economics")

    def test_pull_local_vtt_txt_and_study_preserves_custom_lens(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            studio = tdp / "studio"
            vtt = tdp / "ep1.vtt"
            vtt.write_text(
                "WEBVTT\n\n"
                "00:00:00.000 --> 00:00:03.000\n"
                "Imagine ten monkeys on an island with ten coconuts.\n\n"
                "00:00:03.000 --> 00:00:07.000\n"
                "Wait, one monkey prints 500 paper IOUs overnight.\n\n"
                "00:00:07.000 --> 00:00:11.000\n"
                "Turns out prices jump 50% and nobody owns extra coconuts?\n",
                encoding="utf-8",
            )
            study = tdp / "studies" / "cf-sample"
            (study / "ref").mkdir(parents=True)
            (study / "study.json").write_text(
                json.dumps({"title": "SEC Filing Trap", "duration": 60.0}),
                encoding="utf-8",
            )
            (study / "ref" / "transcript.txt").write_text(
                "Pull up page 14 of the SEC 10-Q filing right now. "
                "Revenue jumped $65 billion, except cash flow dropped 42%. "
                "Here's the catch nobody noticed in the quarterly report.",
                encoding="utf-8",
            )

            res = lens_ops.pull_lens(
                "demo-channel",
                [str(vtt), "cf-sample"],
                studio_root=studio,
                studies_root=tdp / "studies",
            )
            self.assertEqual(res["pulled"], 2)
            notes = Path(res["notes_path"]).read_text(encoding="utf-8")
            self.assertIn("Imagine ten monkeys", notes)
            self.assertIn("SEC Filing Trap", notes)
            self.assertIn("Wait, one monkey", notes)

            lens_file = Path(res["lens_path"])
            self.assertTrue(lens_file.is_file())
            self.assertIn("demo-channel/study_notes.md", lens_file.read_text(encoding="utf-8"))

            # Hand-edit lens then pull again -> hand edits stay intact
            lens_file.write_text("# Hand Tuned Lens\nNever overwrite me.\n", encoding="utf-8")
            lens_ops.pull_lens("demo-channel", [str(vtt)], studio_root=studio)
            self.assertIn("Never overwrite me.", lens_file.read_text(encoding="utf-8"))

    def test_weird_protocol_family_lens_and_brief_autoload_without_breaking_checks(self):
        # Verify repo starter lens resolves for weird-protocol, shorts, and umbrella
        for sid in ("weird-protocol", "weird-protocol-shorts", "weird-protocol-finance-channel"):
            lp, src = lens_ops.find_lens_for_style(sid)
            self.assertIsNotNone(lp, f"Expected starter lens for {sid}")
            self.assertEqual(lp.name, "weird-protocol.md")
            self.assertTrue(src)

        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "short-test-lens"
            proj.mkdir()
            SR.write_project_lock(proj, "weird-protocol-shorts")

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                reva_brief.main([str(proj), "--target-sec", "60"])
            out_txt = buf.getvalue()
            self.assertIn("CHANNEL STORY LENS", out_txt)
            self.assertIn("Weird Protocol Finance Channel", out_txt)
            self.assertIn("Ingredients to Hunt During Research", out_txt)

            brief = json.loads((proj / "script_brief.json").read_text(encoding="utf-8"))
            self.assertEqual(brief.get("channel_lens"), "studio/lenses/weird-protocol.md")
            self.assertEqual(brief.get("target_sec"), 60.0)

            # Confirm project-local LENS.md override takes precedence
            (proj / "LENS.md").write_text("# Project Override Lens\nSpecial angle.\n", encoding="utf-8")
            lp_ov, src_ov, _ = lens_ops.resolve_lens_for_project(proj)
            self.assertEqual(lp_ov, (proj / "LENS.md").resolve())
            self.assertIn("project:", src_ov)

    def test_cli_lens_list_and_show_commands(self):
        proc_list = subprocess.run(
            [sys.executable, str(ROOT / "reva.py"), "lens", "list", "--json"],
            capture_output=True, text=True, check=True,
        )
        rows = json.loads(proc_list.stdout)
        self.assertTrue(any(r["slug"] == "weird-protocol" for r in rows))

        proc_show = subprocess.run(
            [sys.executable, str(ROOT / "reva.py"), "lens", "show", "weird-protocol-shorts"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", check=True,
        )
        self.assertIn("Weird Protocol Finance Channel", proc_show.stdout)

    def test_locked_styles_remain_locked_ok_after_lens_addition(self):
        for slug in ("weird-protocol", "weird-protocol-shorts", "weird-protocol-finance-channel", "master-econ-fusion", "blender-webgpu-25d"):
            sdir = SR.find_style_dir(slug)
            chk = SR.verify_style_lock(sdir)
            self.assertEqual(chk["status"], "LOCKED_OK", f"Style lock drifted for {slug}: {chk}")


if __name__ == "__main__":
    unittest.main()
