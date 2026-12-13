"""Automated stdlib unittest suite for REVA v2 Anti-Slop Gates, Channel Memory, Visual Lint, and Review Board."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "lab" / "kit"
if str(KIT) not in sys.path:
    sys.path.insert(0, str(KIT))

import channel_memory  # noqa: E402
import reva_review  # noqa: E402
import reva_script_lint  # noqa: E402
import reva_visual_lint  # noqa: E402


class TestAntiSlopGates(unittest.TestCase):
    def test_script_lint_flags_llm_slop_and_antithesis(self):
        slop = (
            "Pause and let that sink in. Pull back the curtain and let's be crystal clear.\n\n"
            "A one-dollar salary is not a sacrifice — it's a system. "
            "It is not poverty — it is a trick. "
            "We do not see the real numbers because they are not obvious. "
            "Here is the million-dollar question every single viewer should care about."
        )
        rep = reva_script_lint.analyze_script(slop, fmt="short", check_memory=False)
        self.assertEqual(rep["status"], "FAIL")
        self.assertGreaterEqual(rep["metrics"]["antithesis_count"], 2)
        self.assertGreaterEqual(rep["metrics"]["cliche_count"], 4)
        self.assertLessEqual(rep["scores"]["script_humanness_20"], 8)

    def test_script_lint_rewards_unselfconscious_spoken_english_and_blocks_cringe_stutters(self):
        natural_spoken = (
            "Wait—there's three weird things buried on page four of Nvidia's actual SEC Form NT 10-Q. "
            "First, they didn't file on time. Seriously. A three-trillion-dollar company missed its deadline.\n\n"
            "Look, nobody on Facebook reads forty-page filings when there's a shiny one-dollar headline right in front of them. "
            "And the wild part? While Jensen took one dollar on paper, the interim CFO walked out with $20.25 million."
        )
        rep_ok = reva_script_lint.analyze_script(natural_spoken, fmt="short", check_memory=False)
        self.assertEqual(rep_ok["status"], "PASS")
        self.assertGreaterEqual(rep_ok["scores"]["script_humanness_20"], 17)
        self.assertEqual(rep_ok["metrics"]["cringe_stutter_count"], 0)
        self.assertGreaterEqual(rep_ok["metrics"]["contraction_ratio"], 0.8)

        cringe = (
            "Uhh wait, umm, oops I misspoke haha! Sorry, let me say that again. "
            "Nvidia filed Form NT 10-Q late."
        )
        rep_bad = reva_script_lint.analyze_script(cringe, fmt="short", check_memory=False)
        self.assertEqual(rep_bad["status"], "FAIL")
        self.assertGreaterEqual(rep_bad["metrics"]["cringe_stutter_count"], 2)

    def test_script_lint_flags_ymyl_financial_advice(self):
        risky = "You should buy Nvidia stock right now — it's a guaranteed return and you should go all in on chips!"
        rep = reva_script_lint.analyze_script(risky, fmt="short", check_memory=False)
        self.assertEqual(rep["status"], "FAIL")
        self.assertGreaterEqual(rep["metrics"]["ymyl_advice_hits"], 2)

    def test_channel_memory_detects_cross_episode_recycling(self):
        with tempfile.TemporaryDirectory() as td:
            mem_file = Path(td) / "mem.json"
            ep1_text = (
                "On December ninth the Federal Reserve raised interest rates back to four point two five percent. "
                "Global AI buildout debt hit six hundred eighty billion dollars on top of three trillion in leases. "
                "Remember Pets.com in the year two thousand? Zero profit AI wrapper companies face that exact cliff."
            )
            mem = {"version": "2.0.0", "updated_at": "", "projects": {
                "ep1-fed-trap": {
                    "slug": "ep1-fed-trap",
                    "title": "EP1 Fed Trap",
                    "format": "long",
                    "word_count": len(ep1_text.split()),
                    "keywords": channel_memory.top_keywords(channel_memory.tokenize(ep1_text)),
                    "shingle_hashes": list({
                        hashlib.md5(s.encode()).hexdigest()[:12]
                        for s in channel_memory.make_shingles(channel_memory.tokenize(ep1_text), 4)
                    }),
                    "sentences": channel_memory.split_sentences(ep1_text),
                    "visual_dhashes": [],
                }
            }}
            channel_memory.save_memory(mem, mem_file)

            res = channel_memory.check_against_memory("ep2-salary", ep1_text, mem_path=mem_file)
            self.assertEqual(res["status"], "FAIL")
            self.assertGreaterEqual(res["max_overlap_score"], 0.22)

            res_comp = channel_memory.check_against_memory("short-ep1-fed-trap", ep1_text, mem_path=mem_file)
            self.assertEqual(res_comp["status"], "PASS")
            self.assertEqual(len(res_comp["companion_matches"]), 1)

    def test_visual_lint_catches_dom_saas_dashboard_and_generates_mobile_strip(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            clean = Image.new("RGB", (640, 360), (255, 255, 255))
            d = ImageDraw.Draw(clean)
            d.rectangle([200, 120, 440, 240], outline=(30, 30, 30), width=4)

            rep_clean = reva_visual_lint.evaluate_frames(
                [(1.0, clean), (2.0, clean)],
                dom_stats=[{"visible_words": 8, "card_boxes": 0, "pill_badges": 0, "is_evidence_doc": False}] * 2,
                alive_deltas=[2.5, 3.1],
                slug="clean-test",
                out_dir=tmp / "clean",
                check_memory=False,
            )
            self.assertEqual(rep_clean["status"], "PASS")
            self.assertEqual(rep_clean["visual_craft_20"], 20)
            self.assertTrue((tmp / "clean" / "mobile_sheet.jpg").is_file())

            rep_dash = reva_visual_lint.evaluate_frames(
                [(1.0, clean), (2.0, clean), (3.0, clean)],
                dom_stats=[{"visible_words": 72, "card_boxes": 7, "pill_badges": 9, "checkmark_items": 3, "is_evidence_doc": False}] * 3,
                alive_deltas=[0.0, 0.0, 0.0],
                slug="dash-test",
                out_dir=tmp / "dash",
                check_memory=False,
            )
            self.assertEqual(rep_dash["status"], "FAIL")
            self.assertLessEqual(rep_dash["visual_craft_20"], 10)

    def test_review_board_generates_self_contained_html_and_scorecard(self):
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "demo-ep"
            (proj / "qc").mkdir(parents=True)
            (proj / "qc" / "script_lint.json").write_text(json.dumps({
                "status": "PASS", "word_count": 150,
                "scores": {"script_humanness_20": 18, "primary_receipts_20": 17, "originality_policy_20": 20},
                "metrics": {"antithesis_count": 0, "cliche_count": 0, "contraction_ratio": 0.9},
                "issues": [], "line_flags": [], "paragraphs": ["Hello world test paragraph."],
                "channel_memory": {"status": "PASS", "max_overlap_score": 0.0, "matches": [], "reasons": []},
            }), encoding="utf-8")
            (proj / "qc" / "audio_qc.json").write_text(json.dumps({
                "status": "PASS", "voice_dynamics_20": 19, "warns": [], "fails": [],
            }), encoding="utf-8")
            (proj / "qc" / "visual_lint.json").write_text(json.dumps({
                "status": "PASS", "visual_craft_20": 18, "summary": {"dashboard_frames": 0}, "issues": [],
            }), encoding="utf-8")

            board, payload = reva_review.build_review_board(proj)
            self.assertTrue(board.is_file())
            self.assertTrue((proj / "qc" / "scorecard.json").is_file())
            self.assertEqual(payload["scorecard"]["total_100"], 92)
            self.assertIn("REVA Review Board", board.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
