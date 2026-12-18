"""Release workflow tests. No external services or user approvals."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import direction, production as studio, takes, vault, vision, workbench
from scripts._common import find_ffmpeg


class Release(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for context in [patch.multiple(studio, PROJECTS=self.root, HISTORY=self.root/"history", CACHE=self.root/"cache"),
                        patch.object(takes, "TAKES", self.root/"takes")]:
            context.start()
            self.addCleanup(context.stop)
        self.p = self.root / "pilot"
        studio.registry.write_project_lock(self.p, "weird-protocol", fmt="long")
        self.files = ["scene-open.html", "scene-end.html"]
        (self.p / "scenes.json").write_text(json.dumps(self.files))
        for name in self.files:
            (self.p/name).write_text("<title>Two years</title><script>const DUR = 2;</script>")

    def test_manifest_independence_and_reorder(self):
        before = studio.inspect(self.p)
        studio.review(self.p, "scene", "", before["revision"], .5)
        self.assertFalse(studio.inspect(self.p)["approved"])
        (self.p/"scenes.json").write_text(json.dumps(self.files[::-1]))
        after = studio.inspect(self.p)
        self.assertNotEqual(before["revision"], after["revision"])
        self.assertEqual(before["chapters"][0]["key"], after["chapters"][1]["key"])
        self.assertTrue(after["chapters"][1]["reviewed"])
        (self.p/self.files[0]).write_text("const DUR = 2; // revised")
        self.assertFalse(studio.inspect(self.p)["chapters"][1]["reviewed"])

    def test_reject_manifest_traversal_and_duplicates(self):
        for names in [["../cut.html"], self.files*2, ["scene-missing.html"], []]:
            (self.p/"scenes.json").write_text(json.dumps(names))
            with self.assertRaises(ValueError):
                studio.inspect(self.p)

    def test_annotation_and_learning(self):
        rev = studio.inspect(self.p)["revision"]
        for mark in [{"rect":[1,1,0,0]}, {"rect":[0,0,1,2]}, {"rect":[0,0,1,float("nan")]}]:
            with self.assertRaises(ValueError):
                studio.review(self.p, "note", "focus", rev, .5, mark)
        region = {"rect":[.1,.2,.3,.4], "target":"logo"}
        studio.review(self.p, "revise", "remove logo", rev, 2.2, region)
        (self.p/self.files[1]).write_text("const DUR = 2; // clean")
        new = studio.inspect(self.p)["revision"]
        lesson = studio.review(self.p, "lesson", "Keep the chart clear", new)
        self.assertEqual(lesson["example"]["before"], rev)
        self.assertEqual(lesson["example"]["mark"], region)
        self.assertFalse(lesson["example"]["approved"])
        unrelated = dict(project="another", style="other", events=[])
        self.assertFalse(studio.handoff(unrelated)["style_lessons"])
        unrelated["style"] = "weird-protocol"
        self.assertEqual(studio.handoff(unrelated)["style_lessons"], [lesson])

    def test_mix_preflight_and_explicit_end(self):
        import wave
        (self.p / "audio").mkdir()
        mix = self.p / "audio/master_mix.wav"
        with wave.open(str(mix), "wb") as stream:
            stream.setparams((1, 2, 8000, 0, "NONE", ""))
            stream.writeframes(bytes(3 * 2 * 8000))
        self.assertIn("Mix 3.000s", studio.inspect(self.p)["warnings"][0])
        cut = self.p / "cut.json"
        cut.write_text('{"end":3}')
        self.assertFalse(studio.inspect(self.p)["warnings"])
        cut.write_text('{"end":1}')
        with self.assertRaises(ValueError):
            studio.inspect(self.p)

    def test_checkpoint_restore_and_tamper(self):
        state = studio.inspect(self.p)
        rev = takes.save(self.p, state)
        (self.p/self.files[0]).write_text("new animation")
        restored = takes.restore(self.p, rev, "new-cut")
        self.assertIn("Two years", (restored/self.files[0]).read_text())
        self.assertFalse(studio.inspect(restored)["approved"])
        for slug in ["../escape", "new-cut", "pilot"]:
            with self.assertRaises(ValueError):
                takes.restore(self.p, rev, slug)
        folder, _ = takes.load(self.p, rev)
        (folder/self.files[0]).write_text("corrupt")
        with self.assertRaises(ValueError):
            takes.restore(self.p, rev, "another")
        self.assertFalse((self.root/"another").exists())

    def test_retention_attribution_and_isolation(self):
        csv = self.root/"analytics.csv"
        csv.write_text("seconds,retention_pct\n0,100\n1,91\n3,81\n4,82\n")
        plan = direction.direct(self.p, analytics=csv)
        self.assertEqual(plan["shots"][0]["retention_delta_pp"], -14)
        self.assertEqual(plan["review_drops"], ["s001","s002"])
        for _ in range(2):
            direction.remember(self.p, plan)
        self.assertEqual(direction.performance("weird-protocol","next")["hook"]["episodes"], 1)
        self.assertFalse(direction.performance("weird-protocol","pilot"))
        self.assertFalse(direction.performance("different","next"))
        csv.write_text("elapsedVideoTimeRatio,audienceWatchRatio\n0,1\n1,0.8\n")
        self.assertEqual(direction.retention(csv, 4)[1], (4, 80))
        csv.write_text("seconds,retention_pct\n1,99\n0,98\n")
        with self.assertRaises(ValueError):
            direction.retention(csv, 4)

    def test_storyboard_and_animatic_escape(self):
        script = self.root/"narration.txt"
        script.write_text("Over the full year prices grew 12%.")
        plan = direction.direct(self.p, script=script)
        shot = plan["shots"][0]
        self.assertTrue(shot["needs_source"])
        self.assertEqual(shot["component"], "metric")
        shot["labels"] = ["</script><b>bad", "source"]
        with tempfile.TemporaryDirectory() as dest:
            output = Path(dest)/"demo"
            workbench.draft(plan, output)
            self.assertTrue((output/"preview.html").exists())
            self.assertNotIn("</script><b>", (output/"scene-s001.html").read_text())
            with self.assertRaises(ValueError):
                workbench.draft(plan, output)

    def test_provider_is_explicit_and_advisory(self):
        plan = direction.direct(self.p)
        with self.assertRaises(ValueError):
            workbench.provider(plan,"writer","example","http://example.com/")
        with patch("urllib.request.build_opener") as opener:
            response = opener.return_value.open.return_value.__enter__.return_value
            response.read.return_value = b'{"choices":[{"message":{"content":"Tighten opening"}}]}'
            result = workbench.provider(plan,"critic","mock","http://localhost:9988/v1/chat/completions")
            request = opener.return_value.open.call_args.args[0]
            self.assertEqual(json.loads(request.data)["model"],"mock")
            self.assertEqual(result["advice"], "Tighten opening")
            self.assertFalse(studio.read_history(self.p))

    def test_inspection_of_frozen_video(self):
        target = self.root/"flat.mp4"
        subprocess.run([find_ffmpeg(), "-loglevel","error","-f","lavfi","-i","color=black:s=160x90:r=12:d=3",
                        "-c:v","libx264",str(target)], check=True)
        report = vision.analyze(target,self.root/"audit")
        self.assertEqual(report["frames"],36)
        equal = vision.compare(target, target)
        self.assertEqual(equal["changed_frames"], 0)
        self.assertIsNone(equal["audio_match"])
        warnings = {w["check"] for w in report["warnings"]}
        self.assertTrue({"near-uniform frame","no audio stream","static for two seconds"} <= warnings)
        self.assertTrue((self.root/"audit/frames.jpg").is_file())

    def test_recovery_scopes_are_separate(self):
        snapshot = json.loads(vault.BASELINE.read_bytes())
        for slug, fingerprint in snapshot["styles"].items():
            package = vault.style_files(vault.ROOT, slug)
            self.assertEqual(package["styles"], {slug:fingerprint})
            self.assertTrue(any(p.endswith(f"{slug}/style.json") for p in package["files"]))
            self.assertFalse(any(p.startswith("projects/") for p in package["files"]))
