"""Regressions for portable approvals, recovery and incremental episode production."""
import json
from pathlib import Path
import tempfile
import unittest
import wave
from unittest.mock import patch
from zipfile import ZipFile

from scripts import production as studio, style_registry, vault


class BrowserTest(unittest.TestCase):
    def test_empty_browser_output_retries_but_gate_stops(self):
        from lab.kit import web_capture
        from subprocess import CompletedProcess

        with patch.object(web_capture, "_browsers", return_value=["first", "second", "third"]), \
                patch.object(web_capture.subprocess, "run") as run:
            run.side_effect = [CompletedProcess([], 0, "  "), CompletedProcess([], 0, "<title>Just a moment...</title>")]
            result = web_capture.browse_url("https://example.org/")
            self.assertTrue(result["blocked_by_gate"])
            self.assertEqual(result["browser"], "second")
            self.assertEqual(run.call_count, 2)


class StudioTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / "example"
        self.project.mkdir()
        style_registry.write_project_lock(self.project, "weird-protocol", fmt="long")
        for chapter in ["ch1.html", "ch2.html"]:
            (self.project / chapter).write_text("<script>const DUR = 2;</script>")
        audio = self.project / "audio"
        audio.mkdir()
        with wave.open(str(audio / "master_mix.wav"), "wb") as stream:
            stream.setparams((1, 2, 8000, 0, "NONE", ""))
            stream.writeframes(bytes(4 * 2 * 8000))
        context = patch.multiple(studio, HISTORY=self.root / "events", CACHE=self.root / "cache")
        context.start()
        self.addCleanup(context.stop)

    def test_change_invalidates_approval_and_only_changed_chapter(self):
        before = studio.inspect(self.project)
        with patch.object(vault, "verify", return_value=[]):
            studio.review(self.project, "approve", "", before["revision"])
        self.assertTrue(studio.inspect(self.project)["approved"])
        (self.project / "ch2.html").write_text("<script>const DUR = 3;</script>")
        after = studio.inspect(self.project)
        self.assertFalse(after["approved"])
        self.assertEqual([a["key"] == b["key"] for a, b in zip(before["chapters"], after["chapters"])],
                         [True, False])
        with self.assertRaisesRegex(ValueError, "cut changed"):
            studio.review(self.project, "approve", "", before["revision"])

    def test_audio_only_change_and_shared_asset_change(self):
        def keys(state):
            return [c["key"] for c in state["chapters"]]

        before = studio.inspect(self.project)
        (self.project / "audio/master_mix.wav").write_bytes(b"remix")
        after = studio.inspect(self.project)
        self.assertNotEqual(before["revision"], after["revision"])
        self.assertEqual(keys(before), keys(after))
        (self.project / "shared.js").write_text("new")
        self.assertTrue(set(keys(after)).isdisjoint(keys(studio.inspect(self.project))))

    def test_timestamp_and_explicit_revisions(self):
        rev = studio.inspect(self.project)["revision"]
        note = studio.review(self.project, "note", "move the label", rev, 2.25)
        self.assertEqual((note["file"], note["local"]), ("ch2.html", .25))
        with self.assertRaises(ValueError):
            studio.review(self.project, "note", "bad", rev, -1)
        with patch.object(vault, "verify", return_value=[]):
            studio.review(self.project, "approve", "", rev)
        studio.review(self.project, "revise", "change the ending", rev)
        self.assertFalse(studio.inspect(self.project)["approved"])
        self.assertEqual(len(studio.read_history(self.project)), 3)

    def test_missing_mix_and_finished_cut_block_approval(self):
        (self.project / "audio/master_mix.wav").unlink()
        with self.assertRaisesRegex(ValueError, "master_mix"):
            studio.require_ready(studio.inspect(self.project))
        style_registry.set_project_status(self.project, "finished")
        with self.assertRaisesRegex(ValueError, "Finished"):
            studio.require_ready(studio.inspect(self.project))

    def test_immutable_hash_accepts_only_line_ending_changes(self):
        path = self.project / "STYLE.md"
        path.write_bytes(b"approved\r\n")
        expected = vault.digest(path)
        path.write_bytes(b"approved\n")
        self.assertEqual(style_registry._locked_digest(path, expected), expected)
        path.write_bytes(b"altered\n")
        self.assertNotEqual(style_registry._locked_digest(path, expected), expected)

    def test_tampered_or_unsafe_bundle_never_publishes(self):
        dest = self.root / "restored"
        for name in ["file", "../escape", "C:/bad", "foo\\bad"]:
            archive = self.root / "bad.zip"
            with ZipFile(archive, "w") as z:
                z.writestr("REVA-SHA256.json", json.dumps({name: "incorrect"}))
                z.writestr(name, b"wrong")
            with self.assertRaises(ValueError):
                vault.unpack(archive, dest)
            self.assertFalse(dest.exists())
        with self.assertRaises(FileExistsError):
            vault.unpack(archive, self.project)

    def test_delivery_rejects_modified_output_and_survives_freeze(self):
        rev = studio.inspect(self.project)["revision"]
        master = self.project / "out/approved.mp4"
        master.parent.mkdir()
        master.write_bytes(b"verified")
        with patch.object(vault, "verify", return_value=[]):
            studio.review(self.project, "approve", "", rev)
            studio.record(self.project, "render", master.name, rev, file=master.name, sha256=vault.digest(master))
            style_registry.set_project_status(self.project, "finished")
            studio.check_delivery(self.project, master)
            master.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "approved Studio export"):
                studio.check_delivery(self.project, master)

    def test_cache_requires_matching_digest(self):
        studio.CACHE.mkdir()
        clip = studio.CACHE / "example.mp4"
        clip.write_bytes(b"complete")
        self.assertFalse(studio.valid_cache("example"))
        clip.with_suffix(".sha256").write_text(vault.digest(clip))
        self.assertTrue(studio.valid_cache("example"))
        clip.write_bytes(b"truncated")
        self.assertFalse(studio.valid_cache("example"))
