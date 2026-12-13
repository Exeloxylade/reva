"""No external network, channel writes or per-sound ratings."""
import io
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import sfx_learning as s


def sample(duration):
    return {"dur": duration, "usage": "test"}


BANK = {"swish": sample(.2), "paper_swipe": sample(.4), "paper_rustle": sample(.2),
        "bruh": sample(.48), "pop_clean": sample(.15), "whoosh_deep": sample(.6)}


def row(status="selected", name="one", fmt="short", events=()):
    return {"status": status, "id": name, "format": fmt, "events": events}


class Memory(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d = Path(temp.name)
        self.root = self.d / "studies"
        for p in (patch.object(s, "MEM", self.d/"memory"),
                  patch.object(s, "vault", return_value=BANK),
                  patch.object(s._common, "probe_media", return_value={
                      "has_audio": True, "width": 1080, "height": 1920, "duration": 60})):
            p.start()
            self.addCleanup(p.stop)
        self.video = self.d / "ep" / "out" / "chosen.mp4"
        self.video.parent.mkdir(parents=True)
        self.video.write_bytes(b"original")
        self.events = self.d / "sheet.json"
        s.write(self.events, {"dur":60, "ev":[{"t":4,"sample":"swish","role":"transition"}]})

    def test_pending_is_not_a_vote_and_approval_is_idempotent(self):
        s.capture(self.video, self.events)
        self.assertEqual(list(s.sources(self.root)), [])
        for status in ["approved", "selected", "posted"]:
            s.register(self.video, status)
        saved, = s.sources(self.root)
        self.assertEqual(saved["status"], "posted")
        self.assertEqual(saved["events"][0]["sample"], "swish")
        with redirect_stdout(io.StringIO()):
            s.main(["forget","ep"], self.root)
        self.assertEqual(list(s.sources(self.root)), [])

    def test_recut_same_duration_does_not_inherit_sheet(self):
        s.capture(self.video, self.events)
        s.register(self.video, "selected")
        self.video.write_bytes(b"different version")
        with patch.object(s, "analyze", return_value={"peaks":[]}) as probe:
            s.register(self.video, "selected")
            probe.assert_called_once()
        saved, = s.sources(self.root)
        self.assertNotIn("events", saved)

    def test_bad_cuts_and_reference_cannot_supply_choices(self):
        for obj in [{"dur":59,"ev":[]},{"dur":60,"ev":[{"t":61,"sample":"swish"}]},
                    {"dur":60,"video_sha256":"wrong","ev":[]}]:
            s.write(self.events,obj)
            with self.assertRaises(ValueError):
                s.register(self.video, "selected", self.events)
        with self.assertRaises(ValueError):
            s.register(self.video, "reference", self.events)
        with self.assertRaises(ValueError):
            s.register(self.video, "draft")

    def test_one_vote_per_video_and_role_with_format_and_vault_isolation(self):
        cue = {"t":1,"sample":"paper_swipe","role":"document"}
        rows = [row(events=[cue]*5+[{"t":3,"sample":"obsolete"}]),
                row(fmt="long",events=[cue]), row(status="reference",events=[cue])]
        p = s.profile(rows,"short",BANK)
        self.assertEqual(p["votes"],{"document":{"paper_swipe":1}})
        self.assertEqual(p["missing_from_vault"],{"obsolete":["one"]})
        act = [{"role":"document","t":12}]
        self.assertEqual(s.plan(act,p,BANK,60)[0]["sample"],"paper_swipe")
        self.assertEqual(s.plan(act,s.profile([],"short",BANK),BANK,60)[0]["sample"],"paper_rustle")

    def test_no_vocal_overlap_or_forced_filler(self):
        p = s.profile([], "short", BANK)
        actions = [{"role":"reaction","t":5},{"role":"reaction","t":14},{"role":"silence","t":23}]
        plan = s.plan(actions,p,BANK,60,[{"start":5.1,"end":7},{"start":15,"end":17}])
        self.assertEqual([x["sample"] for x in plan], [None,"bruh",None])
        self.assertGreater(plan[1]["t"],14)
        self.assertIsNone(s.plan(actions,p,BANK,60)[0]["sample"])

    def test_repeated_sound_and_short_restrictions(self):
        p = s.profile([], "short", BANK)
        a = [{"role":"transition","t":t} for t in [2,4,9,25]]
        self.assertEqual([x["sample"] for x in s.plan(a,p,BANK,60)],["swish",None,None,"swish"])

    def test_external_study_filter_dedup_and_timing(self):
        e = {"jump_db":14,"peak_dbfs":-16,"vs_voice_db":-9,"kind":"pop / tick","t":2.07,"len_s":.4}
        snd = {"duration_sec":60,"events":[e,dict(e,peak_dbfs=-80)],"stereo_separation":True}
        self.assertFalse(s.observations(dict(snd,stereo_separation=False))["peaks"])
        for i in range(5):
            d = self.root / str(i) / "ref"
            s.write(d/"sound.json",snd)
            s.write(d/"teardown.json",{"uploader":"Other" if i==4 else "TSCS","source":str(i%3),
                  "aspect_ratio":"9:16","shots":{"list":[{"start":2}]}})
        p = s.profile(list(s.sources(self.root)),"short",BANK)
        self.assertEqual(len(p["sources"]),3)
        self.assertFalse(p["votes"])
        self.assertEqual(p["timing_hints"]["peak_minus_cut"],{"videos":3,"median_s":.07})
        self.assertEqual(s.plan([{"role":"transition","t":5}],p,BANK,60)[0]["t"],5.07)
        self.assertEqual(s.plan([{"role":"document","t":5}],p,BANK,60)[0]["sample"],"paper_swipe")

    def test_brief_is_scoped_and_does_not_write_to_scorecard(self):
        proj = self.d/"episode"
        proj.mkdir()
        target = proj/"qc/sfx_direction.json"
        s.brief(proj,self.root)
        self.assertFalse(target.exists())
        (proj/"TREATMENT.md").write_text("Weird Protocol Finance (Short 9:16)")
        with redirect_stdout(io.StringIO()):
            s.brief(proj,self.root)
        self.assertEqual(s.read(target)["format"],"short")
        self.assertFalse((proj/"qc/scorecard.json").exists())
