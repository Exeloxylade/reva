"""Regression tests for the writing brief, automated gates and optional review board."""
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "lab" / "kit"
sys.path.insert(0, str(KIT))
import channel_memory as memory
import reva_brief as brief
import reva_gate as gate
import reva_review as review
import reva_script_lint as lint
import reva_serve as serve


class ScriptFirst(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name) / "sample"
        self.audio = self.p / "audio"
        self.qc = self.p / "qc"
        self.audio.mkdir(parents=True)
        self.qc.mkdir()
        self.line = "The shop collected $300 in deposits."
        self.text = self.line + " The orders still need to ship."
        self.script = self.audio / "vo_script.json"

    def write(self, path, data):
        path.write_text(json.dumps(data), encoding="utf-8")

    def draft(self):
        self.write(self.script, {"turns": [{"text": self.text}]})
        path = brief.prepare(self.p)
        plan = json.loads(path.read_text())
        plan.update(question="Why is cash up?", angle="Compare orders and deposits",
                    visual_proof="Overlay pending orders on the till", structure="Trace one order backwards",
                    payoff="Some cash funds pending work", opening="The shop collected", ending="need to ship.")
        claim = plan["claims"][0]
        claim.update(line=self.line, file="research/orders.txt", source="https://example.org/orders",
                     excerpt="Deposits collected totaled $300 on Friday.")
        (self.p / "research").mkdir(exist_ok=True)
        (self.p / claim["file"]).write_text(claim["source"] + "\n" + claim["excerpt"])
        self.write(path, plan)
        return path, plan

    def test_narrated_routes_use_the_same_brief_before_script_checks(self):
        skills = ("blender-scene-design", "blender-threejs-25d", "cozy-3d-explainer",
                  "reva-code", "reva-lab", "reva-qa", "reva-style", "reva-tts",
                  "weird-protocol-finance-channel", "stickman-finance-2d")
        routes = [ROOT / "skills" / name / "SKILL.md" for name in skills]
        routes += [ROOT / "studio" / "MY-STYLES.md", ROOT / "GEMINI.md", ROOT / "SKILL.md"]
        for path in routes:
            with self.subTest(route=path.name, folder=path.parent.name):
                doc = path.read_text(encoding="utf-8")
                self.assertIn("SCRIPTING.md", doc)
                self.assertIn("reva.py brief", doc)
                self.assertIn("--stage script", doc)
                self.assertLess(doc.index("reva.py brief"), doc.index("--stage script"))

    def test_draft_evidence_and_payoff(self):
        path, plan = self.draft()
        brief.prepare(self.p)
        self.assertEqual(plan, json.loads(path.read_text()))
        report = gate.run_script_stage(self.p, "short", set(), True)
        self.assertEqual(report["status"], "PASS", report["issues"])
        self.assertEqual(report["scores"]["primary_receipts_20"], 20)
        self.assertIsNone(report["scores"]["originality_policy_20"])
        (self.p / "research/orders.txt").write_text("")
        plan["ending"] = "An unrelated conclusion."
        self.write(path, plan)
        report = gate.run_script_stage(self.p, "short", set(), True)
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["scores"]["primary_receipts_20"], 0)
        self.assertTrue({"UNLINKED_CLAIM", "DRAFT_MISMATCH"} <= {i["code"] for i in report["issues"]})

    def test_plan_before_tts_and_no_points_for_files(self):
        (self.p / "research").mkdir(exist_ok=True)
        for i in range(4):
            (self.p / "research" / str(i)).touch()
        text = "According to the SEC filing, Form 10-K reported $999 billion in revenue."
        raw = lint.analyze_script(text, "short", proj_dir=self.p, check_memory=False)
        self.assertIsNone(raw["scores"]["primary_receipts_20"])
        brief.prepare(self.p)
        raw = lint.analyze_script(text, "short", proj_dir=self.p, check_memory=False)
        self.assertEqual(raw["status"], "FAIL")
        self.assertIn("UNFINISHED_PLAN", {i["code"] for i in raw["issues"]})

    def test_authored_inputs_numeric_versions_chapters_and_malformed_master(self):
        self.write(self.audio / "master_words.json", [{"word": "Maxim um fil er"}])
        (self.audio / "v4_script.txt").write_text("Maximum employment")
        self.assertEqual(memory.canonical_input(self.p)[0], "Maximum employment")
        for v in (9, 10):
            self.write(self.audio / f"master_tts_script_v{v}.json", {"turns": [{"text": f"Version {v}"}]})
        self.assertEqual(lint.load_script_input(self.p)[0], "Version 10")
        self.write(self.script, {"turns": []})
        with self.assertRaises(ValueError):
            lint.load_script_input(self.p)
        other = self.p / "chapters"
        (other / "audio").mkdir(parents=True)
        for ch in (10, 2, 1):
            self.write(other / "audio" / f"ch{ch}_script.json", {"turns": [{"text": f"Chapter {ch}"}]})
        text, _, turns, _ = lint.load_script_input(other)
        self.assertEqual(text, "Chapter 1\n\nChapter 2\n\nChapter 10")
        self.assertEqual(len(turns), 3)

    def test_phrases_finance_and_punctuation(self):
        for apostrophe in ("'", "’"):
            r = lint.analyze_script(f"Let{apostrophe}s be crystal clear.", "short", check_memory=False)
            self.assertEqual(r["metrics"]["cliche_count"], 1)
        r = lint.analyze_script("Let that sink in. Let that sink in.", "short", check_memory=False)
        self.assertEqual(r["metrics"]["cliche_count"], 2)
        r = lint.analyze_script("I'm your licensed financial advisor. My recommendation is to invest half your savings in a stock.", "short", check_memory=False)
        self.assertEqual(r["status"], "FAIL")
        self.assertGreaterEqual(r["metrics"]["ymyl_advice_hits"], 2)
        self.assertFalse(memory.is_companion_pair("short-fed-nvidia-week", "nvidia-dollar-salary-lie"))

    def test_multi_part_sources_and_repeated_narration(self):
        for part in ("b", "a"):
            self.write(self.audio / f"tts_half_{part}.json", {"turns": [{"text": "Part " + part}]})
        self.assertEqual(memory.canonical_input(self.p)[0], "Part a\n\nPart b")
        line = "A deposit stays in the account until the order ships."
        report = lint.analyze_script(line + " " + line, "short", check_memory=False)
        self.assertIn("REPEATED_LINE", {i["code"] for i in report["issues"]})

    def test_final_pass_does_not_require_creator_review(self):
        self.draft()
        (self.p / "out").mkdir()
        (self.p / "out" / "sample_master.mp4").write_bytes(b"fixture")
        self.write(self.qc / "critic_report.json", {"verdict": "PASS"})
        self.write(self.qc / "qc_report.json", {"status": "PASS", "visual_lint": {
            "mode": "live", "status": "PASS", "summary": {"alive_motion_ratio": 1},
            "visual_craft_20": 19, "frames_checked": 5}})
        audio = {"status": "PASS", "voice_dynamics_20": 18}
        with patch.object(gate, "run_audio_stage", return_value=audio), redirect_stdout(io.StringIO()):
            gate.main([str(self.p), "--stage", "final"])
            self.write(self.qc / "critic_report.json", {"verdict": "FAIL"})
            with self.assertRaises(SystemExit):
                gate.main([str(self.p), "--stage", "final"])
        self.assertFalse((self.qc / "human_review.json").exists())

    def test_structure_echo_even_with_different_words(self):
        _, plan = self.draft()
        entry = memory.build_project_entry(self.p)
        m = self.p / "mem.json"
        self.write(m, {"projects": {"old": entry}})
        rep = memory.check_against_memory("next", "Completely different vocabulary.", story=plan, mem_path=m)
        self.assertEqual(rep["status"], "WARN")
        self.assertIn("payoff", rep["matches"][0]["repeated_story_fields"])

    def test_failed_or_missing_stages_never_commit(self):
        with patch.object(memory, "save_memory") as save, redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):
                gate.main([str(self.p), "--stage", "final", "--commit-memory"])
            save.assert_not_called()
        sc = json.loads((self.qc / "scorecard.json").read_text())["scorecard"]
        self.assertIsNone(sc["total_100"])
        self.assertIn("INCOMPLETE", serve.build_hub(self.p.parent).read_text(encoding="utf-8"))

    def test_bad_audio_cannot_reuse_old_report(self):
        self.write(self.qc / "audio_qc.json", {"status": "PASS", "voice_dynamics_20": 20})
        (self.audio / "master_vo.wav").write_bytes(b"broken")
        self.write(self.audio / "master_words.json", [])
        with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            gate.main([str(self.p), "--stage", "audio", "--strict"])
        self.assertEqual(json.loads((self.qc / "audio_qc.json").read_text())["status"], "ERROR")

    def test_live_qc_survives_sheet_and_manual_review_is_outside_pipeline(self):
        live = {"status": "FAIL", "visual_craft_20": 10, "summary": {"alive_motion_ratio": 0}}
        self.write(self.qc / "visual_lint.json", live)
        self.write(self.qc / "human_review.json", {"verdict": "PASS", "note": "private text sentinel"})
        Image.new("RGB", (320, 180), "white").save(self.qc / "qc_sheet.jpg")
        self.assertEqual(gate.run_visual_stage(self.p, True), live)
        board, payload = review.build_review_board(self.p)
        self.assertEqual(payload["scorecard"]["grade"], "REVISE")
        self.assertIsNone(payload["scorecard"]["total_100"])
        self.assertNotIn("private text sentinel", board.read_text(encoding="utf-8"))
        self.assertEqual(payload["disclosure"]["recommended"], "UNKNOWN")
        self.write(self.qc / "ai_usage.json", {"real_person_impersonation": True})
        self.assertEqual(review.infer_ai_disclosure(self.p)["recommended"], "DISCLOSE")

    @unittest.skipUnless(shutil.which("node"), "Node required for local TTS dry run")
    def test_tts_preflight_read_only(self):
        self.draft()
        report = self.qc / "script_lint.json"
        self.write(report, {"status": "FAIL", "reason": "previous result"})
        before = report.read_bytes()
        cmd = ["node", str(KIT / "reva_tts.js"), str(self.script), str(self.audio / "out.wav"), "--dry-run"]
        run = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.write(self.script, {"turns": [{"text": "Buy now!"}]})
        run = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(report.read_bytes(), before)
        self.assertFalse((self.audio / "out.wav").exists())
