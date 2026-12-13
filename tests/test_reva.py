#!/usr/bin/env python3
"""Automated unit + FFmpeg end-to-end tests for reva_code, reva_style, and unified reva."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "scripts")
REVA_PY = os.path.join(REPO, "reva.py")
REVA_CODE_PY = os.path.join(REPO, "reva_code.py")
REVA_LAB_PY = os.path.join(REPO, "reva_lab.py")
REVA_STYLE_PY = os.path.join(REPO, "reva_style.py")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import _common as C
import style_kit


def run_cli(entry, workspace, *args, lab_dir=None, check=True):
    env = os.environ.copy()
    env["REVA_WORKSPACE"] = workspace
    if lab_dir:
        env["REVA_LAB_DIR"] = lab_dir
    r = subprocess.run(
        [sys.executable, entry, *map(str, args)],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and r.returncode != 0:
        raise AssertionError(
            f"{os.path.basename(entry)} {' '.join(map(str, args))} failed ({r.returncode}):\n"
            f"STDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}"
        )
    return r


def _fill_placeholders(obj):
    if isinstance(obj, dict):
        return {k: _fill_placeholders(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_fill_placeholders(v) for v in obj]
    if isinstance(obj, str) and re.search(r"<[^>\n]{2,}>", obj):
        return "Sample clean rule for automated verification"
    return obj


class TestCommonUnit(unittest.TestCase):
    def test_timestamp_helpers(self):
        self.assertEqual(C.norm_ts(" 44.0 "), "44")
        self.assertEqual(C.norm_ts("44.500"), "44.5")
        self.assertEqual(C.norm_ts("-0.0"), "0")
        self.assertEqual(C.ts_token("44.50"), "44_5")
        self.assertEqual(C.fmt_ts(0), "00:00")
        self.assertEqual(C.fmt_ts(65.2), "01:05")
        self.assertEqual(C.fmt_ts(3661), "1:01:01")

    def test_parse_rolling_vtt_preserves_later_repeats(self):
        vtt = (
            "WEBVTT\nKind: captions\nLanguage: en\n\n"
            "00:00.000 --> 00:02.000\n"
            "Hello world\n\n"
            "00:02.000 --> 00:04.000\n"
            "Hello world\n"
            "second line here\n\n"
            "00:04.000 --> 00:06.000\n"
            "second line here\n"
            "third line\n\n"
            "00:12.000 --> 00:14.000\n"
            "Hello world\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "ref.en.vtt")
            with open(p, "w", encoding="utf-8") as fp:
                fp.write(vtt)
            parsed = C.parse_subtitles(p)
            texts = [c["text"] for c in parsed["cues"]]
            self.assertEqual(texts, ["Hello world", "second line here", "third line", "Hello world"])
            self.assertEqual(parsed["words"], 9)
            self.assertIn("second line here", C.narration_at(parsed["cues"], 3.0))

    def test_parse_progressive_vtt_and_srt(self):
        vtt = (
            "WEBVTT\n\n"
            "00:01.000 --> 00:01.500\n<c>First</c>\n\n"
            "00:01.500 --> 00:02.500\n<c>First</c> <c>sentence</c>\n\n"
            "00:02.500 --> 00:03.500\nFirst sentence complete\n"
        )
        srt = (
            "1\n00:00:00,500 --> 00:00:02,000\nLine one.\n\n"
            "2\n00:00:02,500 --> 00:00:04,500\nLine two.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            pv = os.path.join(tmp, "prog.vtt")
            ps = os.path.join(tmp, "sub.srt")
            with open(pv, "w", encoding="utf-8") as fp:
                fp.write(vtt)
            with open(ps, "w", encoding="utf-8") as fp:
                fp.write(srt)
            p1 = C.parse_subtitles(pv)
            self.assertEqual([c["text"] for c in p1["cues"]], ["First sentence complete"])
            p2 = C.parse_subtitles(ps)
            self.assertEqual([c["text"] for c in p2["cues"]], ["Line one.", "Line two."])

    def test_find_placeholders(self):
        obj = {"a": "clean", "b": ["<TODO: fill>", {"c": "value <ok>"}]}
        hits = style_kit.find_placeholders(obj)
        self.assertEqual(len(hits), 2)
        self.assertEqual(hits[0][0], "b[0]")


class TestRevaSplitTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="reva_e2e_")
        cls.ws = os.path.join(cls.tmp.name, "studies")
        cls.media = os.path.join(cls.tmp.name, "media")
        cls.lab_dir = os.path.join(cls.tmp.name, "lab")
        os.makedirs(cls.ws, exist_ok=True)
        os.makedirs(cls.media, exist_ok=True)
        shutil.copytree(os.path.join(REPO, "lab"), cls.lab_dir)
        ff = C.find_ffmpeg()

        # 1. sample_wide.mp4: 9s 640x360 stereo video with 3 cuts (static -> moving -> static) + 2 stereo SFX bursts.
        cls.wide_mp4 = os.path.join(cls.media, "sample_wide.mp4")
        r = C.run_cmd([
            ff, "-hide_banner", "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=0xe9e8e6:s=640x360:d=3:r=24",
            "-f", "lavfi", "-i", "color=c=0x1976d2:s=640x360:d=3:r=24",
            "-f", "lavfi", "-i", "color=c=0xffffff:s=120x120:d=3:r=24",
            "-f", "lavfi", "-i", "color=c=0x1c1c1c:s=640x360:d=3:r=24",
            "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=48000:duration=9",
            "-f", "lavfi", "-i", "sine=frequency=650:sample_rate=48000:duration=0.4",
            "-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000:duration=0.4",
            "-filter_complex", (
                "[0]drawbox=x=80:y=60:w=220:h=160:color=0x8b1a2b:t=fill[v0];"
                "[1][2]overlay=x='40+120*t':y=120[v1];"
                "[3]drawbox=x=200:y=100:w=200:h=140:color=0xfc6428:t=fill[v2];"
                "[v0][v1][v2]concat=n=3:v=1:a=0[vout];"
                "[4]volume=0.25,asplit=2[vl][vr];"
                "[5]adelay=3000|3000,volume=0.8,apad=whole_dur=9[s1];"
                "[6]adelay=6000|6000,volume=0.8,apad=whole_dur=9[s2];"
                "[vl][s1]amix=inputs=2:normalize=0:duration=first[left];"
                "[vr][s2]amix=inputs=2:normalize=0:duration=first[right];"
                "[left][right]join=inputs=2:channel_layout=stereo[aout]"
            ),
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            cls.wide_mp4,
        ])
        if r.returncode != 0:
            raise RuntimeError(f"failed creating sample_wide.mp4: {r.stderr}")

        with open(os.path.join(cls.media, "sample_wide.vtt"), "w", encoding="utf-8") as fp:
            fp.write(
                "WEBVTT\n\n"
                "00:00.200 --> 00:02.800\n"
                "Welcome to the first cream card scene.\n\n"
                "00:03.100 --> 00:05.800\n"
                "Now the white square moves across blue.\n\n"
                "00:06.100 --> 00:08.800\n"
                "Finally the dark card ends the example.\n"
            )

        # 2. sample_short_mono.mp4: 5s 360x640 vertical mono video with 4 fast 1.25s shots.
        cls.short_mp4 = os.path.join(cls.media, "sample_short_mono.mp4")
        r = C.run_cmd([
            ff, "-hide_banner", "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=0xa8c8af:s=360x640:d=1.25:r=24",
            "-f", "lavfi", "-i", "color=c=0xd98a1a:s=360x640:d=1.25:r=24",
            "-f", "lavfi", "-i", "color=c=0x215d98:s=360x640:d=1.25:r=24",
            "-f", "lavfi", "-i", "color=c=0xfc6428:s=360x640:d=1.25:r=24",
            "-f", "lavfi", "-i", "sine=frequency=330:sample_rate=48000:duration=5",
            "-filter_complex", "[0][1][2][3]concat=n=4:v=1:a=0[vout]",
            "-map", "[vout]", "-map", "4:a", "-ac", "1",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            cls.short_mp4,
        ])
        if r.returncode != 0:
            raise RuntimeError(f"failed creating sample_short_mono.mp4: {r.stderr}")

        # 3. sample_rebuild.mp4: 4s 480x360 (different aspect ratio for compare test).
        cls.rebuild_mp4 = os.path.join(cls.media, "sample_rebuild.mp4")
        r = C.run_cmd([
            ff, "-hide_banner", "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=0xe9e8e6:s=480x360:d=4:r=24",
            "-vf", "drawbox=x=60:y=50:w=180:h=140:color=0x8b1a2b:t=fill",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an",
            cls.rebuild_mp4,
        ])
        if r.returncode != 0:
            raise RuntimeError(f"failed creating sample_rebuild.mp4: {r.stderr}")

        # 4. WAVs for sfx_lab analyze & audition.
        cls.sfx_wav = os.path.join(cls.media, "pop.wav")
        cls.voice_wav = os.path.join(cls.media, "voice.wav")
        r1 = C.run_cmd([ff, "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=450:r=48000:d=0.35", "-af", "afade=t=in:d=0.02,afade=t=out:st=0.1:d=0.25", cls.sfx_wav])
        r2 = C.run_cmd([ff, "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=180:r=48000:d=3.5", cls.voice_wav])
        if r1.returncode != 0 or r2.returncode != 0:
            raise RuntimeError("failed creating sample WAV fixtures")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_01_doctors_and_isolation(self):
        rc = run_cli(REVA_CODE_PY, self.ws, "doctor")
        self.assertIn("REVA CODE DOCTOR", rc.stdout)
        self.assertNotIn("Automated-Lunch-Free", rc.stdout)
        self.assertIn("status     OK", rc.stdout)

        rs = run_cli(REVA_STYLE_PY, self.ws, "doctor")
        self.assertIn("REVA STYLE DOCTOR", rs.stdout)
        self.assertIn("status     OK", rs.stdout)

        # CLI isolation: coding tool must reject style-only cmds, and vice versa.
        self.assertNotEqual(run_cli(REVA_CODE_PY, self.ws, "deliver", "x", check=False).returncode, 0)
        self.assertNotEqual(run_cli(REVA_STYLE_PY, self.ws, "add", "x", "tech", "--from", "0", "--to", "1", check=False).returncode, 0)

    def test_02_reva_code_e2e_with_grid_and_skill(self):
        from PIL import Image

        run_cli(REVA_CODE_PY, self.ws, "scrape", "code-wide", self.wide_mp4)
        sdir = os.path.join(self.ws, "code-wide")
        for rel in ("study.json", "dossier.md", "ref/teardown.json", "ref/measure.json", "ref/sound.json", "ref/transcript.json", "ref/contact-sheet-1.jpg"):
            self.assertTrue(os.path.exists(os.path.join(sdir, rel)), f"missing {rel}")
        self.assertFalse(os.path.exists(os.path.join(sdir, "style")))

        with open(os.path.join(sdir, "ref", "sound.json"), encoding="utf-8") as fp:
            snd = json.load(fp)
        self.assertTrue(snd["stereo_separation"])
        self.assertLess(snd["duration_sec"], 12.0)
        self.assertGreaterEqual(snd["event_count"], 2)

        with open(os.path.join(sdir, "ref", "measure.json"), encoding="utf-8") as fp:
            ms = json.load(fp)
        self.assertEqual(ms["aspect_ratio"], "16:9")
        self.assertGreaterEqual(ms["motion"]["still"], 1)
        self.assertGreaterEqual(ms["motion"]["moving"], 1)

        # Isolate 1 technique with --grid pixel coordinate overlays.
        run_cli(REVA_CODE_PY, self.ws, "add", "code-wide", "card-scene", "--from", "0", "--to", "3", "--grid")
        theirs = os.path.join(sdir, "card-scene", "theirs")
        self.assertTrue(os.path.exists(os.path.join(theirs, "_strip_0-3.jpg")))
        self.assertEqual([f for f in os.listdir(theirs) if re.match(r"^s\d+\.jpg$", f)], [])

        run_cli(REVA_CODE_PY, self.ws, "stills", "code-wide", "card-scene", "--at", "1.5", "--grid")
        full_png = os.path.join(theirs, "full_1_5.png")
        grid_png = os.path.join(theirs, "grid_1_5.png")
        self.assertTrue(os.path.exists(full_png))
        self.assertTrue(os.path.exists(grid_png))
        with Image.open(grid_png) as gim:
            self.assertEqual(gim.size, (640, 360))

        with open(os.path.join(sdir, "card-scene", "notes.md"), encoding="utf-8") as fp:
            notes = fp.read()
        self.assertIn("640x360", notes)
        self.assertIn("Rendering Stack Hypothesis", notes)

        run_cli(REVA_CODE_PY, self.ws, "colors", "code-wide", "card-scene", "--at", "1.5")
        run_cli(REVA_CODE_PY, self.ws, "colors", "code-wide")

        run_cli(
            REVA_CODE_PY, self.ws, "compare", "code-wide", "card-scene",
            "--mine", self.rebuild_mp4, "--mine-at", "1,2", "--ref-at", "0.5,2.5",
        )
        self.assertTrue(os.path.exists(os.path.join(sdir, "card-scene", "compare.jpg")))
        self.assertFalse(os.path.exists(os.path.join(sdir, "card-scene", "_mine_0.png")))

        run_cli(REVA_CODE_PY, self.ws, "verify", "code-wide", "card-scene", "--note", "Eye-checked synthetic match")
        run_cli(REVA_CODE_PY, self.ws, "skill", "code-wide")
        with open(os.path.join(sdir, "skill-export.md"), encoding="utf-8") as fp:
            self.assertIn("[VERIFIED] card-scene", fp.read())

        st_out = run_cli(REVA_CODE_PY, self.ws, "status")
        self.assertIn("[verified ]", st_out.stdout)

    def test_03_reva_style_e2e_with_check_and_deliver(self):
        # Style scrape defaults style_id = study name when --style is omitted.
        run_cli(REVA_STYLE_PY, self.ws, "scrape", "demo-style", self.wide_mp4, "--beats", "4")
        sdir = os.path.join(self.ws, "demo-style")
        style_file = os.path.join(sdir, "style", "demo-style", "demo-style.style.json")
        self.assertTrue(os.path.exists(style_file))
        self.assertTrue(os.path.exists(os.path.join(sdir, "style", "demo-style", "demo-style.md")))
        self.assertTrue(os.path.exists(os.path.join(sdir, "style", "demo-style", "test", "beats.json")))
        self.assertTrue(os.path.exists(os.path.join(sdir, "style", "demo-style", "test", "beats-preview.jpg")))

        with open(style_file, "rb") as fp:
            self.assertFalse(fp.read(3).startswith(b"\xef\xbb\xbf"), "style json must not have UTF-8 BOM")
        with open(style_file, encoding="utf-8") as fp:
            st = json.load(fp)
        self.assertEqual(st["direction"]["default_aspect"], "16:9")

        with open(os.path.join(sdir, "style", "demo-style", "test", "beats.json"), encoding="utf-8") as fp:
            beats = json.load(fp)
        self.assertEqual(len(beats), 4)
        for b in beats:
            self.assertTrue(os.path.exists(os.path.join(sdir, "style", "demo-style", "test", b["ref"])))
            self.assertNotIn("no subtitles", b["narration"])

        # Dry-run check MUST fail while <TODO:...> placeholders remain.
        bad_chk = run_cli(REVA_STYLE_PY, self.ws, "check", "demo-style", check=False)
        self.assertNotEqual(bad_chk.returncode, 0)
        self.assertIn("placeholders", bad_chk.stdout)

        # Fill placeholders & test dry-run check against REAL Automated-Lunch-Free style-check.js!
        completed = _fill_placeholders(st)
        with open(style_file, "w", encoding="utf-8") as fp:
            json.dump(completed, fp, indent=2)
        ok_chk = run_cli(REVA_STYLE_PY, self.ws, "check", "demo-style")
        self.assertIn("placeholders 0 (OK)", ok_chk.stdout)
        if C.find_app():
            self.assertIn("app check    OK", ok_chk.stdout)

        # Deliver into isolated mock_app (never touching real Automated-Lunch-Free/styles/).
        mock_app = os.path.join(self.tmp.name, "mock_app")
        os.makedirs(os.path.join(mock_app, "styles"), exist_ok=True)
        os.makedirs(os.path.join(mock_app, "scripts"), exist_ok=True)
        with open(os.path.join(mock_app, "scripts", "style-check.js"), "w", encoding="utf-8") as fp:
            fp.write("console.log('MOCK OK');\n")

        run_cli(REVA_STYLE_PY, self.ws, "deliver", "demo-style", "--app", mock_app)
        self.assertTrue(os.path.exists(os.path.join(mock_app, "styles", "demo-style", "demo-style.style.json")))

        st_out = run_cli(REVA_STYLE_PY, self.ws, "status")
        self.assertIn("ready", st_out.stdout)
        self.assertIn("delivered:passed", st_out.stdout)

    def test_04_vertical_mono_fast_cuts_and_router(self):
        run_cli(REVA_PY, self.ws, "code", "scrape", "code-short", self.short_mp4)
        sdir = os.path.join(self.ws, "code-short")
        with open(os.path.join(sdir, "ref", "measure.json"), encoding="utf-8") as fp:
            ms = json.load(fp)
        self.assertEqual(ms["aspect_ratio"], "9:16")
        self.assertGreater(ms["motion"]["samples"], 0)
        with open(os.path.join(sdir, "ref", "sound.json"), encoding="utf-8") as fp:
            snd = json.load(fp)
        self.assertFalse(snd["stereo_separation"])
        self.assertIsNone(snd["events_per_min"])

        r_doc = run_cli(REVA_PY, self.ws, "doctor")
        self.assertIn("status     OK", r_doc.stdout)
        r_cs = run_cli(REVA_PY, self.ws, "code", "status")
        self.assertIn("code-short", r_cs.stdout)
        r_ss = run_cli(REVA_PY, self.ws, "style", "status")
        self.assertIn("demo-style", r_ss.stdout)

    def test_05_sfx_analyze_and_audition(self):
        sfx_script = os.path.join(SCRIPTS, "sfx_lab.py")
        r = C.run_cmd([sys.executable, sfx_script, "analyze", self.sfx_wav])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("pop.wav", r.stdout)

        out_mp4 = os.path.join(self.tmp.name, "audition.mp4")
        r2 = C.run_cmd([
            sys.executable, sfx_script, "audition", self.sfx_wav,
            "--voice", self.voice_wav, "--voice-at", "0", "--out", out_mp4,
        ])
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertTrue(os.path.exists(out_mp4))
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "_audition")))

    def test_06_lab_engines_register_and_library_search(self):
        eng_res = run_cli(REVA_LAB_PY, self.ws, "engines", "--json", lab_dir=self.lab_dir)
        inv = json.loads(eng_res.stdout)
        by_id = {e["id"]: e for e in inv["engines"]}
        self.assertIn("ffmpeg-compositor", by_id)
        self.assertEqual(by_id["ffmpeg-compositor"]["status"], "ready")
        self.assertIn("automated-lunch-free", by_id)

        srch = run_cli(REVA_LAB_PY, self.ws, "library", "search", "animated map", lab_dir=self.lab_dir)
        self.assertIn("animated-route-map", srch.stdout)

        # Register a brand-new code-callable engine dynamically and confirm discovery.
        run_cli(
            REVA_LAB_PY, self.ws, "register", "nextgen-volumetrics",
            "--name", "NextGen Volumetrics CLI",
            "--kind", "code-3d",
            "--strengths", "volumetrics,fog,3d-explainer",
            "--callable-via", "python -V",
            "--bin", "python",
            "--install-hint", "pip install nextgen-vol",
            lab_dir=self.lab_dir,
        )
        eng_after = json.loads(run_cli(REVA_LAB_PY, self.ws, "engines", "--json", lab_dir=self.lab_dir).stdout)
        new_eng = next(e for e in eng_after["engines"] if e["id"] == "nextgen-volumetrics")
        self.assertEqual(new_eng["status"], "ready")

        har = run_cli(REVA_LAB_PY, self.ws, "harnesses", lab_dir=self.lab_dir)
        self.assertIn("ffmpeg-compositor", har.stdout)

    def test_07_multi_tool_bakeoff_and_cross_video_reuse_e2e(self):
        # --- Video 1: scrape, isolate, bench trial, bake-off compare, verdict, verify + promote ---
        run_cli(REVA_CODE_PY, self.ws, "scrape", "v1-map", self.wide_mp4, lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "add", "v1-map", "route-map", "--from", "0", "--to", "3", "--grid", lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "bench", "v1-map", "route-map", "--tool", "ffmpeg-compositor", lab_dir=self.lab_dir)

        bench_dir = os.path.join(self.ws, "v1-map", "route-map", "bench", "ffmpeg-compositor")
        render_py = os.path.join(bench_dir, "render.py")
        self.assertTrue(os.path.exists(render_py))
        self.assertTrue(os.path.exists(os.path.join(bench_dir, "bench.json")))

        # Actually run the copied starter harness to render an MP4 clip.
        bench_out = os.path.join(bench_dir, "out.mp4")
        rr = C.run_cmd([sys.executable, render_py, bench_out])
        self.assertEqual(rr.returncode, 0, rr.stderr)
        self.assertTrue(os.path.exists(bench_out))

        # Multi-tool bake-off comparisons.
        run_cli(
            REVA_CODE_PY, self.ws, "compare", "v1-map", "route-map",
            "--tool", "ffmpeg-compositor", "--mine", bench_out, "--mine-at", "1,2", "--ref-at", "0.5,2.5",
            lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_CODE_PY, self.ws, "compare", "v1-map", "route-map",
            "--tool", "hyperframes-2d", "--mine", self.rebuild_mp4, "--mine-at", "1,2", "--ref-at", "0.5,2.5",
            lab_dir=self.lab_dir,
        )
        tech_dir = os.path.join(self.ws, "v1-map", "route-map")
        self.assertTrue(os.path.exists(os.path.join(tech_dir, "compare_ffmpeg-compositor.jpg")))
        self.assertTrue(os.path.exists(os.path.join(tech_dir, "compare_hyperframes-2d.jpg")))
        self.assertTrue(os.path.exists(os.path.join(tech_dir, "compare.jpg")))

        run_cli(
            REVA_CODE_PY, self.ws, "verdict", "v1-map", "route-map",
            "--winner", "ffmpeg-compositor",
            "--rejected", "hyperframes-2d:overkill for test",
            "--note", "Matched palette and layout",
            lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_CODE_PY, self.ws, "verify", "v1-map", "route-map",
            "--tool", "ffmpeg-compositor", "--promote",
            "--id", "test-route-map", "--category", "animated-map",
            "--tags", "map,route,trail", "--note", "Eye-checked bake-off winner",
            lab_dir=self.lab_dir,
        )
        run_cli(REVA_CODE_PY, self.ws, "skill", "v1-map", lab_dir=self.lab_dir)
        with open(os.path.join(self.ws, "v1-map", "skill-export.md"), encoding="utf-8") as fp:
            exp = fp.read()
        self.assertIn("Winning engine:** `ffmpeg-compositor`", exp)
        self.assertIn("`hyperframes-2d` (overkill for test)", exp)
        self.assertIn("Promoted to library:** `test-route-map`", exp)

        # --- Video 2: recommend discovers Video 1 pattern, reuse links it, promote appends v2-geo ---
        run_cli(REVA_CODE_PY, self.ws, "scrape", "v2-geo", self.wide_mp4, lab_dir=self.lab_dir)
        rec_out = run_cli(REVA_LAB_PY, self.ws, "recommend", "v2-geo", "--tags", "animated-map,route", lab_dir=self.lab_dir)
        self.assertIn("test-route-map", rec_out.stdout)

        add_out = run_cli(REVA_CODE_PY, self.ws, "add", "v2-geo", "geo-route", "--from", "0", "--to", "3", lab_dir=self.lab_dir)
        self.assertIn("route", add_out.stdout.lower())

        run_cli(REVA_CODE_PY, self.ws, "reuse", "v2-geo", "geo-route", "--pattern", "test-route-map", lab_dir=self.lab_dir)
        with open(os.path.join(self.ws, "v2-geo", "geo-route", "notes.md"), encoding="utf-8") as fp:
            v2_notes = fp.read()
        self.assertIn("Reused Baseline (from `test-route-map`)", v2_notes)
        self.assertIn("hyperframes-2d (overkill for test)", v2_notes)

        run_cli(
            REVA_CODE_PY, self.ws, "compare", "v2-geo", "geo-route",
            "--tool", "ffmpeg-compositor", "--mine", self.rebuild_mp4, "--mine-at", "1,2", "--ref-at", "0.5,2.5",
            lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_CODE_PY, self.ws, "verify", "v2-geo", "geo-route",
            "--tool", "ffmpeg-compositor", "--promote", "--pattern-id", "test-route-map",
            lab_dir=self.lab_dir,
        )
        with open(os.path.join(self.lab_dir, "library.json"), encoding="utf-8") as fp:
            lib = json.load(fp)
        pat = next(p for p in lib["patterns"] if p["id"] == "test-route-map")
        self.assertEqual(pat["used_in"], ["v1-map", "v2-geo"])

    def test_08_router_lab_and_style_promote(self):
        r1 = run_cli(REVA_PY, self.ws, "lab", "engines", lab_dir=self.lab_dir)
        self.assertIn("REVA ENGINEERING LAB", r1.stdout)
        r2 = run_cli(REVA_PY, self.ws, "library", "search", "animated map", lab_dir=self.lab_dir)
        self.assertIn("animated-route-map", r2.stdout)

        # Ensure demo-style from test_03 (or create one if test_08 runs standalone) can be promoted.
        if not os.path.exists(os.path.join(self.ws, "demo-style", "study.json")):
            run_cli(REVA_STYLE_PY, self.ws, "scrape", "demo-style", self.wide_mp4, "--beats", "2", lab_dir=self.lab_dir)
            sf = os.path.join(self.ws, "demo-style", "style", "demo-style", "demo-style.style.json")
            with open(sf, encoding="utf-8") as fp:
                sdata = _fill_placeholders(json.load(fp))
            with open(sf, "w", encoding="utf-8") as fp:
                json.dump(sdata, fp, indent=2)

        rp = run_cli(REVA_LAB_PY, self.ws, "promote-style", "demo-style", "--tags", "clean,cards", lab_dir=self.lab_dir)
        self.assertIn("prompt-style-demo-style", rp.stdout)

    def test_09_silent_asmr_scaffold_and_sync_app(self):
        run_cli(
            REVA_STYLE_PY, self.ws, "scrape", "asmr-cook", self.short_mp4,
            "--beats", "2", "--framing", "fixed-tabletop", "--silent-asmr", "--domain", "culinary",
            lab_dir=self.lab_dir,
        )
        sf = os.path.join(self.ws, "asmr-cook", "style", "asmr-cook", "asmr-cook.style.json")
        with open(sf, encoding="utf-8") as fp:
            sdata = json.load(fp)
        self.assertEqual(sdata["look"]["framing"], "fixed-tabletop")
        self.assertEqual(sdata["direction"]["voice"], "off")
        self.assertEqual(sdata["direction"]["prompt_profile"], "silent-process-asmr")
        self.assertEqual(sdata["direction"]["domain"], "culinary")
        self.assertFalse(sdata["direction"]["graphics"])

        completed = _fill_placeholders(sdata)
        with open(sf, "w", encoding="utf-8") as fp:
            json.dump(completed, fp, indent=2)
        chk = run_cli(REVA_STYLE_PY, self.ws, "check", "asmr-cook", lab_dir=self.lab_dir)
        self.assertIn("placeholders 0 (OK)", chk.stdout)

        # Build a mock_app with one validated silent-ASMR style and sync into isolated lab_dir.
        mock_app = os.path.join(self.tmp.name, "mock_app_sync")
        os.makedirs(os.path.join(mock_app, "styles", "asmr-cook"), exist_ok=True)
        os.makedirs(os.path.join(mock_app, "scripts"), exist_ok=True)
        with open(os.path.join(mock_app, "scripts", "style-check.js"), "w", encoding="utf-8") as fp:
            fp.write("console.log('MOCK OK');\n")
        shutil.copy2(sf, os.path.join(mock_app, "styles", "asmr-cook", "asmr-cook.style.json"))

        sync_res = run_cli(REVA_LAB_PY, self.ws, "sync-app", "--app", mock_app, lab_dir=self.lab_dir)
        self.assertIn("prompt-style-asmr-cook", sync_res.stdout)

        s_asmr = run_cli(REVA_LAB_PY, self.ws, "library", "search", "asmr", lab_dir=self.lab_dir)
        self.assertIn("prompt-style-asmr-cook", s_asmr.stdout)
        s_tab = run_cli(REVA_LAB_PY, self.ws, "library", "search", "fixed-tabletop", lab_dir=self.lab_dir)
        self.assertIn("prompt-style-asmr-cook", s_tab.stdout)

    def test_10_transcribe_and_research_brain_e2e(self):
        # 1. Scraping video with audio + no subs auto-extracts ref/audio.mp3 and seeds research/brief.{json,md}.
        run_cli(REVA_PY, self.ws, "code", "scrape", "brain-short", self.short_mp4, lab_dir=self.lab_dir)
        sdir = os.path.join(self.ws, "brain-short")
        self.assertTrue(os.path.exists(os.path.join(sdir, "ref", "audio.mp3")))
        self.assertTrue(os.path.exists(os.path.join(sdir, "research", "brief.json")))
        self.assertTrue(os.path.exists(os.path.join(sdir, "research", "brief.md")))

        with open(os.path.join(sdir, "study.json"), encoding="utf-8") as fp:
            st0 = json.load(fp)
        self.assertEqual(st0["transcript_status"], "needed")
        self.assertEqual(st0["research"]["status"], "draft")

        # 2. --from-file works with Whisper/timing.json segments schema AND updates measure/dossier/beats.
        seg_json = os.path.join(self.tmp.name, "timing_segments.json")
        with open(seg_json, "w", encoding="utf-8") as fp:
            json.dump({
                "segments": [
                    {"start": 0.2, "end": 2.3, "text": "Reinforced concrete hooks need 135 degree bends per SNI 2847."},
                    {"start": 2.6, "end": 4.8, "text": "Minimum 4 cm indoor concrete cover prevents rebar corrosion."},
                ]
            }, fp)
        run_cli(REVA_PY, self.ws, "transcribe", "brain-short", "--from-file", seg_json, "--lang", "en", lab_dir=self.lab_dir)
        self.assertTrue(os.path.exists(os.path.join(sdir, "ref", "transcript.json")))
        self.assertTrue(os.path.exists(os.path.join(sdir, "ref", "transcript.txt")))
        self.assertTrue(os.path.exists(os.path.join(sdir, "ref", "script.txt")))
        self.assertTrue(os.path.exists(os.path.join(sdir, "ref", "ref.transcribed.srt")))

        run_cli(REVA_STYLE_PY, self.ws, "scaffold", "brain-short", lab_dir=self.lab_dir)
        run_cli(REVA_STYLE_PY, self.ws, "beats", "brain-short", "--auto", "--count", "2", lab_dir=self.lab_dir)
        with open(os.path.join(sdir, "style", "brain-short", "test", "beats.json"), encoding="utf-8") as fp:
            beats = json.load(fp)
        self.assertNotIn("no subtitles", beats[0]["narration"])
        self.assertIn("Reinforced concrete hooks", beats[0]["narration"])

        # Re-importing from .srt via --force also works cleanly.
        srt_path = os.path.join(self.tmp.name, "reimport.srt")
        with open(srt_path, "w", encoding="utf-8") as fp:
            fp.write(
                "1\n00:00:00,200 --> 00:00:02,400\nStirrup hook 135 degrees per SNI 2847.\n\n"
                "2\n00:00:02,600 --> 00:00:04,900\nConcrete cover stays 4 cm indoors.\n"
            )
        run_cli(REVA_PY, self.ws, "transcribe", "brain-short", "--from-file", srt_path, "--lang", "en", "--force", lab_dir=self.lab_dir)

        # Strict research check fails while research is still draft.
        sf = os.path.join(sdir, "style", "brain-short", "brain-short.style.json")
        with open(sf, encoding="utf-8") as fp:
            sdata = _fill_placeholders(json.load(fp))
        with open(sf, "w", encoding="utf-8") as fp:
            json.dump(sdata, fp, indent=2)
        strict_bad = run_cli(REVA_STYLE_PY, self.ws, "check", "brain-short", "--strict-research", lab_dir=self.lab_dir, check=False)
        self.assertNotEqual(strict_bad.returncode, 0)

        # 3. Silent mode works cleanly on ASMR/silent clips.
        run_cli(REVA_PY, self.ws, "code", "scrape", "brain-silent", self.short_mp4, lab_dir=self.lab_dir)
        run_cli(REVA_PY, self.ws, "transcribe", "brain-silent", "--silent", lab_dir=self.lab_dir)
        with open(os.path.join(self.ws, "brain-silent", "study.json"), encoding="utf-8") as fp:
            self.assertEqual(json.load(fp)["transcript_status"], "silent")

        # 4. Research complete refuses empty brief unless concepts/sources exist.
        empty_comp = run_cli(
            REVA_PY, self.ws, "research", "complete", "brain-short",
            "--what", "Concrete stirrup rules", "--domain", "civil-engineering",
            lab_dir=self.lab_dir, check=False,
        )
        self.assertNotEqual(empty_comp.returncode, 0)

        # Add concept, local source asset, visual item, and complete brief.
        ref_note_file = os.path.join(self.tmp.name, "sni2847-notes.txt")
        with open(ref_note_file, "w", encoding="utf-8") as fp:
            fp.write("SNI 2847 135-degree seismic hook >= 6d and >= 75mm.\n")

        run_cli(
            REVA_PY, self.ws, "research", "add-concept", "brain-short",
            "--term", "3d-explainer cutaway",
            "--meaning", "135-degree seismic hoop confinement inside concrete core",
            "--visual", "Bent bar around corner longitudinal rebar with angle arc",
            "--at", "0.5,1.8",
            lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_PY, self.ws, "research", "add-source", "brain-short",
            "--title", "SNI 2847 Stirrup Hook Provision",
            "--kind", "standard",
            "--url", "https://example.org/sni-2847",
            "--takeaway", "135 deg hook prevents stirrup opening under lateral seismic spalling",
            "--asset", ref_note_file,
            lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_PY, self.ws, "research", "add-visual", "brain-short",
            "--item", "Corner rebar stirrup bend",
            "--why", "Must show inner bend diameter + 6d leg extension",
            "--needs-ref",
            lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_PY, self.ws, "research", "complete", "brain-short",
            "--what", "Reinforced concrete seismic stirrup hook and cover explainer",
            "--domain", "civil-engineering",
            "--thesis", "Concrete failure happens when confinement hooks open at 90 degrees or cover is too thin",
            "--implication", "Use 3D structural cutaway showing concrete spalling and 135-degree hook angle gauge",
            lab_dir=self.lab_dir,
        )
        self.assertTrue(os.path.exists(os.path.join(sdir, "research", "assets", "sni2847-notes.txt")))

        # 5. add + bench inherit transcript excerpt & research context.
        run_cli(REVA_CODE_PY, self.ws, "add", "brain-short", "stirrup-hook", "--from", "0", "--to", "2.5", lab_dir=self.lab_dir)
        with open(os.path.join(sdir, "stirrup-hook", "notes.md"), encoding="utf-8") as fp:
            notes = fp.read()
        self.assertIn("Subject Context & Spoken Narration", notes)
        self.assertIn("Stirrup hook 135 degrees per SNI 2847.", notes)
        self.assertIn("civil-engineering", notes)

        run_cli(REVA_CODE_PY, self.ws, "bench", "brain-short", "stirrup-hook", "--tool", "ffmpeg-compositor", lab_dir=self.lab_dir)
        with open(os.path.join(sdir, "stirrup-hook", "bench", "ffmpeg-compositor", "bench.json"), encoding="utf-8") as fp:
            bcfg = json.load(fp)
        self.assertTrue(bcfg["transcript_excerpt"])
        self.assertEqual(bcfg["research_context"]["status"], "researched")

        # 6. recommend picks up researched domain & concept tokens.
        rec = json.loads(run_cli(REVA_LAB_PY, self.ws, "recommend", "brain-short", "--json", lab_dir=self.lab_dir).stdout)
        self.assertIn("civil-engineering", rec["signals"])

        # 7. skill-export.md includes research section & has no missing transcript/research gaps.
        run_cli(REVA_CODE_PY, self.ws, "skill", "brain-short", lab_dir=self.lab_dir)
        with open(os.path.join(sdir, "skill-export.md"), encoding="utf-8") as fp:
            exp = fp.read()
        self.assertIn("## Subject Understanding & Research Sources", exp)
        self.assertIn("SNI 2847 Stirrup Hook Provision", exp)
        self.assertNotIn("Transcript missing", exp)
        self.assertNotIn("Subject research brief is still", exp)

        # 8. Strict research check now passes cleanly.
        ok_strict = run_cli(REVA_STYLE_PY, self.ws, "check", "brain-short", "--strict-research", lab_dir=self.lab_dir)
        self.assertIn("transcript   OK", ok_strict.stdout)
        self.assertIn("research     OK", ok_strict.stdout)

    def test_11_visual_anatomy_bench_and_audit_gate_e2e(self):
        from PIL import Image, ImageDraw

        run_cli(REVA_PY, self.ws, "code", "scrape", "brain-audit", self.short_mp4, lab_dir=self.lab_dir)
        run_cli(REVA_PY, self.ws, "transcribe", "brain-audit", "--silent", lab_dir=self.lab_dir)
        run_cli(
            REVA_PY, self.ws, "research", "add-concept", "brain-audit",
            "--term", "Stirrup 135 hook",
            "--meaning", "Continuous closed hoop wrapping 4 corner bars with 135-deg parallel tails into core",
            "--mechanism", "Cover spalling exposes 90-deg tails, whereas 135-deg tails stay locked in core",
            "--specs", "D_bend >= 4*db; l_ext = max(6*db, 75 mm)",
            "--anatomy", "Single TubeGeometry path wraps outside corner bars then folds both ends 135-deg inward",
            "--must-show", "Single continuous loop wraps outside all 4 corner bars",
            "--must-show", "Parallel 135-deg tails penetrate core inside hoop",
            "--wrong", "Floating detached sticks or unbent outward tail",
            "--at", "0,3",
            lab_dir=self.lab_dir,
        )
        # Internet evidence gate blocks complete until a verified external URL or local asset exists.
        no_ev = run_cli(
            REVA_PY, self.ws, "research", "complete", "brain-audit",
            "--what", "SNI 2847 stirrup hook anatomy check", "--domain", "civil-engineering",
            lab_dir=self.lab_dir, check=False,
        )
        self.assertNotEqual(no_ev.returncode, 0)
        self.assertIn("internet evidence gate", no_ev.stdout + no_ev.stderr)

        run_cli(
            REVA_PY, self.ws, "research", "add-source", "brain-audit",
            "--title", "SNI 2847 Table 25.3.2", "--kind", "standard",
            "--url", "https://en.wikipedia.org/wiki/Rebar",
            "--takeaway", "135-deg hook extension max(6db, 75 mm)",
            lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_PY, self.ws, "research", "complete", "brain-audit",
            "--what", "SNI 2847 stirrup hook anatomy check", "--domain", "civil-engineering",
            lab_dir=self.lab_dir,
        )

        # 1. add & bench seed checklist.json + anatomy_specs in bench.json
        run_cli(REVA_CODE_PY, self.ws, "add", "brain-audit", "stirrup-rig", "--from", "0", "--to", "3", lab_dir=self.lab_dir)
        sdir = os.path.join(self.ws, "brain-audit")
        tech_dir = os.path.join(sdir, "stirrup-rig")
        with open(os.path.join(tech_dir, "notes.md"), encoding="utf-8") as fp:
            notes = fp.read()
        self.assertIn("Anatomy (Stirrup 135 hook)", notes)
        self.assertIn("Avoid trap", notes)

        run_cli(REVA_CODE_PY, self.ws, "bench", "brain-audit", "stirrup-rig", "--tool", "threejs-webgl", lab_dir=self.lab_dir)
        bench_dir = os.path.join(tech_dir, "bench", "threejs-webgl")
        self.assertTrue(os.path.exists(os.path.join(bench_dir, "bench_scene.html")))
        self.assertTrue(os.path.exists(os.path.join(bench_dir, "render_bench.py")))
        with open(os.path.join(bench_dir, "bench.json"), encoding="utf-8") as fp:
            bcfg = json.load(fp)
        self.assertEqual(bcfg["checklist_items"], 2)
        self.assertGreaterEqual(len(bcfg["anatomy_specs"]), 2)

        # 2. compare supports direct PNG stills + --crop zoom + schematic banner
        p1 = os.path.join(self.tmp.name, "mine_0.png")
        p2 = os.path.join(self.tmp.name, "mine_1.png")
        schem = os.path.join(self.tmp.name, "schem.png")
        for idx, dst in enumerate((p1, p2, schem)):
            im = Image.new("RGB", (240, 320), (220 - idx * 20, 225, 230))
            d = ImageDraw.Draw(im)
            d.rectangle([50, 70, 190, 250], outline=(139, 26, 43), width=6)
            im.save(dst)

        run_cli(
            REVA_CODE_PY, self.ws, "compare", "brain-audit", "stirrup-rig",
            "--tool", "threejs-webgl", "--mine", f"{p1},{p2}", "--ref-at", "0.5,2.5",
            lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_CODE_PY, self.ws, "compare", "brain-audit", "stirrup-rig",
            "--tool", "threejs-webgl", "--mine", f"{p1},{p2}", "--ref-at", "0.5,2.5",
            "--crop", "0.2,0.2,0.6,0.6", "--schematic", schem,
            lab_dir=self.lab_dir,
        )
        self.assertTrue(os.path.exists(os.path.join(tech_dir, "compare_threejs-webgl.jpg")))
        self.assertTrue(os.path.exists(os.path.join(tech_dir, "compare_threejs-webgl_zoom.jpg")))
        self.assertTrue(os.path.exists(p1))

        # 3. Hard visual audit gate blocks verify while pending or failing
        blk1 = run_cli(
            REVA_CODE_PY, self.ws, "verify", "brain-audit", "stirrup-rig",
            "--tool", "threejs-webgl", lab_dir=self.lab_dir, check=False,
        )
        self.assertNotEqual(blk1.returncode, 0)
        self.assertIn("visual audit gate blocked verify", blk1.stdout + blk1.stderr)

        run_cli(REVA_CODE_PY, self.ws, "audit", "brain-audit", "stirrup-rig", "--pass", "1", "--fail", "2", "--note", "needs fix", lab_dir=self.lab_dir)
        blk2 = run_cli(
            REVA_CODE_PY, self.ws, "verify", "brain-audit", "stirrup-rig",
            "--tool", "threejs-webgl", lab_dir=self.lab_dir, check=False,
        )
        self.assertNotEqual(blk2.returncode, 0)

        # 4. Passing all items unblocks verify and records 2/2 PASS in skill-export.md
        aud_ok = run_cli(REVA_CODE_PY, self.ws, "audit", "brain-audit", "stirrup-rig", "--pass", "2", "--note", "Verified in zoom", lab_dir=self.lab_dir)
        self.assertIn("2/2 pass", aud_ok.stdout)
        run_cli(REVA_CODE_PY, self.ws, "verify", "brain-audit", "stirrup-rig", "--tool", "threejs-webgl", lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "skill", "brain-audit", lab_dir=self.lab_dir)
        with open(os.path.join(sdir, "skill-export.md"), encoding="utf-8") as fp:
            exp = fp.read()
        self.assertIn("Visual audit:** `2/2 PASS`", exp)
        self.assertNotIn("unfinished visual audit checkpoint", exp)

    def test_12_internet_research_claims_fetch_and_evidence_gate(self):
        run_cli(REVA_PY, self.ws, "code", "scrape", "net-brain", self.short_mp4, lab_dir=self.lab_dir)
        sdir = os.path.join(self.ws, "net-brain")

        srt_path = os.path.join(self.tmp.name, "net_claims.srt")
        with open(srt_path, "w", encoding="utf-8") as fp:
            fp.write(
                "1\n00:00:00,200 --> 00:00:02,200\nKait sengkang 135 derajat minimal 6d atau 75 mm karena mencegah begel terbuka.\n\n"
                "2\n00:00:02,400 --> 00:00:04,500\nSelimut beton yang terkelupas membuat kait 90 derajat lepas dan besi utama buckling.\n"
            )
        run_cli(REVA_PY, self.ws, "transcribe", "net-brain", "--from-file", srt_path, "--lang", "id", lab_dir=self.lab_dir)

        cl_out = run_cli(REVA_PY, self.ws, "research", "claims", "net-brain", lab_dir=self.lab_dir)
        self.assertIn("VERIFIABLE TRANSCRIPT CLAIMS", cl_out.stdout)
        self.assertIn("135 derajat", cl_out.stdout)
        self.assertIn("query:", cl_out.stdout)

        # Offline fetch against a local HTML engineering standard page via file:// URL.
        html_path = os.path.join(self.tmp.name, "sni_2847_extract.html")
        with open(html_path, "w", encoding="utf-8") as fp:
            fp.write(
                "<!doctype html><html><head><title>SNI 2847 Seismic Hook Rule</title>"
                "<script>window.noise='skip me';</script></head><body>"
                "<p>Nav noise skipped here.</p>"
                "<p>Per SNI 2847 Tabel 25.3.2, a 135 degree seismic stirrup hook needs inside bend diameter 4db and extension max(6db, 75 mm) anchored inside the confined concrete core.</p>"
                "<p>When outer concrete cover spalls under seismic drift, a 90 degree hook loses support and pops open, causing longitudinal rebar buckling.</p>"
                "</body></html>"
            )
        from pathlib import Path
        file_url = Path(html_path).resolve().as_uri()
        f_out = run_cli(
            REVA_PY, self.ws, "research", "fetch", "net-brain", file_url,
            "--kind", "standard", "--query", "135 degree hook confined core", lab_dir=self.lab_dir,
        )
        self.assertIn("SNI 2847 Seismic Hook Rule", f_out.stdout)
        self.assertIn("135 degree seismic stirrup hook", f_out.stdout)
        self.assertNotIn("skip me", f_out.stdout)

        cached_txt = os.path.join(sdir, "research", "assets", "sni_2847_extract.txt")
        self.assertTrue(os.path.exists(cached_txt))

        # Test internet-evidence gate independently on a fresh study whose source lacks URL/asset.
        run_cli(REVA_PY, self.ws, "code", "scrape", "net-gate", self.short_mp4, lab_dir=self.lab_dir)
        run_cli(REVA_PY, self.ws, "transcribe", "net-gate", "--silent", lab_dir=self.lab_dir)
        run_cli(
            REVA_PY, self.ws, "research", "add-source", "net-gate",
            "--title", "Memory note without URL or file", "--kind", "standard",
            "--takeaway", "Not yet backed by external URL", lab_dir=self.lab_dir,
        )
        blocked = run_cli(
            REVA_PY, self.ws, "research", "complete", "net-gate",
            "--what", "Gate check", "--domain", "civil-engineering",
            lab_dir=self.lab_dir, check=False,
        )
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("internet evidence gate", blocked.stdout + blocked.stderr)

        # Complete net-brain (has fetched source + mechanism + specs) and propagate downstream.
        run_cli(
            REVA_PY, self.ws, "research", "add-concept", "net-brain",
            "--term", "Seismic 135 hook",
            "--meaning", "Stirrup hook anchored into confined concrete core",
            "--mechanism", "Cover spalling unbraces 90-deg hooks while 135-deg tails stay locked in core concrete",
            "--specs", "D_bend >= 4db (D10-D16); l_ext = max(6db, 75 mm)",
            "--anatomy", "Closed stirrup wraps 4 corner bars; both tails fold 135-deg inward",
            "--must-show", "Outer cover spall exposes 90-deg failure while 135-deg stays anchored in core",
            "--at", "0,4", lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_PY, self.ws, "research", "complete", "net-brain",
            "--what", "SNI 2847 seismic stirrup confinement mechanism",
            "--domain", "civil-engineering", lab_dir=self.lab_dir,
        )
        run_cli(REVA_CODE_PY, self.ws, "add", "net-brain", "stirrup-mech", "--from", "0", "--to", "4", lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "bench", "net-brain", "stirrup-mech", "--tool", "threejs-webgl", lab_dir=self.lab_dir)

        with open(os.path.join(sdir, "stirrup-mech", "notes.md"), encoding="utf-8") as fp:
            notes = fp.read()
        self.assertIn("Mechanism (Seismic 135 hook)", notes)
        self.assertIn("Verified specs:** D_bend >= 4db", notes)

        with open(os.path.join(sdir, "stirrup-mech", "bench", "threejs-webgl", "bench.json"), encoding="utf-8") as fp:
            bcfg = json.load(fp)
        self.assertEqual(bcfg["render_mode"], "schematic-clay-first")
        self.assertEqual(bcfg["anatomy_specs"][0]["specs"], "D_bend >= 4db (D10-D16); l_ext = max(6db, 75 mm)")

        run_cli(REVA_CODE_PY, self.ws, "compare", "net-brain", "stirrup-mech", "--tool", "threejs-webgl", "--mine", self.rebuild_mp4, "--mine-at", "1", "--ref-at", "1", lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "audit", "net-brain", "stirrup-mech", "--pass", "1", "--note", "schematic ok", lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "verify", "net-brain", "stirrup-mech", "--tool", "threejs-webgl", lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "skill", "net-brain", lab_dir=self.lab_dir)
        with open(os.path.join(sdir, "skill-export.md"), encoding="utf-8") as fp:
            exp = fp.read()
        self.assertIn("SNI 2847 Seismic Hook Rule", exp)
        self.assertIn("specs: D_bend >= 4db", exp)

    def test_13_research_auto_and_run_bench_workflow(self):
        from pathlib import Path
        from PIL import Image, ImageDraw

        run_cli(REVA_PY, self.ws, "code", "scrape", "auto-flow", self.short_mp4, lab_dir=self.lab_dir)
        sdir = os.path.join(self.ws, "auto-flow")

        srt_path = os.path.join(self.tmp.name, "auto_claims.srt")
        with open(srt_path, "w", encoding="utf-8") as fp:
            fp.write("1\n00:00:00,200 --> 00:00:02,500\nKait sengkang 135 derajat minimal 6d mencegah begel terbuka.\n")
        run_cli(REVA_PY, self.ws, "transcribe", "auto-flow", "--from-file", srt_path, "--lang", "id", lab_dir=self.lab_dir)

        # Prepare offline HTML + PNG fixtures for research.auto_research
        local_html = os.path.join(self.tmp.name, "auto_ref.html")
        with open(local_html, "w", encoding="utf-8") as fp:
            fp.write("<html><head><title>Offline SNI Ref</title></head><body><p>SNI 2847 requires 135 degree hook >= 6d and 75 mm inside core concrete.</p></body></html>")
        local_png = os.path.join(self.tmp.name, "auto_diag.png")
        Image.new("RGB", (320, 200), (240, 244, 248)).save(local_png)

        import research as mod_research

        orig_ws = mod_research.web_search
        orig_si = mod_research.search_images
        try:
            mod_research.web_search = lambda q, max_results=5: [
                {"title": "Offline SNI Ref", "url": Path(local_html).resolve().as_uri(), "snippet": "135 deg hook", "provider": "mock"}
            ]
            mod_research.search_images = lambda q, max_results=3, include_pdf=False: [
                {"title": "auto-diagram.png", "url": Path(local_png).resolve().as_uri(), "mime": "image/png", "width": 320, "height": 200, "description": "diag", "provider": "mock"}
            ]
            ares = mod_research.auto_research(sdir, max_claims=1, download_images=1, fetch_pages=1, max_results=3)
        finally:
            mod_research.web_search = orig_ws
            mod_research.search_images = orig_si

        self.assertEqual(len(ares["downloaded_images"]), 1)
        self.assertEqual(len(ares["fetched_pages"]), 1)
        self.assertTrue(mod_research.has_verified_source(sdir))

        run_cli(
            REVA_PY, self.ws, "research", "add-concept", "auto-flow",
            "--term", "Auto Hook 135", "--meaning", "Stirrup hook in core",
            "--must-show", "Stub schematic square passes full and zoom compare",
            "--at", "0,2", lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_PY, self.ws, "research", "complete", "auto-flow",
            "--what", "Offline auto research smoke study", "--domain", "civil-engineering",
            lab_dir=self.lab_dir,
        )

        run_cli(REVA_CODE_PY, self.ws, "add", "auto-flow", "auto-rig", "--from", "0", "--to", "3", lab_dir=self.lab_dir)
        # Stage fast deterministic render_bench.py stub in bench/threejs-webgl
        bench_dir = os.path.join(sdir, "auto-flow" if False else "auto-rig", "bench", "threejs-webgl")
        run_cli(REVA_CODE_PY, self.ws, "bench", "auto-flow", "auto-rig", "--tool", "threejs-webgl", lab_dir=self.lab_dir)
        stub_runner = os.path.join(bench_dir, "render_bench.py")
        with open(stub_runner, "w", encoding="utf-8") as fp:
            fp.write(
                "import argparse, os\n"
                "from PIL import Image, ImageDraw\n"
                "ap = argparse.ArgumentParser(); ap.add_argument('--at', default='0,1')\n"
                "a = ap.parse_args()\n"
                "here = os.path.dirname(os.path.abspath(__file__))\n"
                "for i, _ in enumerate(a.at.split(',')):\n"
                "    im = Image.new('RGB', (360, 240), (238, 243, 247))\n"
                "    ImageDraw.Draw(im).rectangle([80, 50, 280, 190], outline=(224, 122, 20), width=8)\n"
                "    im.save(os.path.join(here, f'out_{i}.png'))\n"
            )

        rb = run_cli(
            REVA_CODE_PY, self.ws, "run-bench", "auto-flow", "auto-rig",
            "--tool", "threejs-webgl", "--at", "0,1", "--ref-at", "0.5,2.5",
            lab_dir=self.lab_dir,
        )
        self.assertIn("AUDIT STATUS:", rb.stdout)
        tech_dir = os.path.join(sdir, "auto-rig")
        self.assertTrue(os.path.exists(os.path.join(tech_dir, "compare_threejs-webgl.jpg")))
        self.assertTrue(os.path.exists(os.path.join(tech_dir, "compare_threejs-webgl_zoom.jpg")))

    def test_14_structured_code_kit_promote_and_reuse_bootstrap(self):
        from PIL import Image, ImageDraw

        # Video 1 builds a custom structured RevaCAD bench, verifies, and promotes it.
        run_cli(REVA_PY, self.ws, "code", "scrape", "vid1-struct", self.short_mp4, lab_dir=self.lab_dir)
        run_cli(REVA_PY, self.ws, "transcribe", "vid1-struct", "--silent", lab_dir=self.lab_dir)
        run_cli(
            REVA_PY, self.ws, "research", "add-concept", "vid1-struct",
            "--term", "Beam Stirrup Rig", "--meaning", "Structured beam rig",
            "--must-show", "Beam rig renders cleanly", "--at", "0,2", lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_PY, self.ws, "research", "add-source", "vid1-struct",
            "--title", "Beam Ref", "--kind", "standard", "--url", "https://en.wikipedia.org/wiki/Rebar",
            lab_dir=self.lab_dir,
        )
        run_cli(
            REVA_PY, self.ws, "research", "complete", "vid1-struct",
            "--what", "Beam structural study", "--domain", "civil-engineering", lab_dir=self.lab_dir,
        )
        run_cli(REVA_CODE_PY, self.ws, "add", "vid1-struct", "beam-rig", "--from", "0", "--to", "3", lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "bench", "vid1-struct", "beam-rig", "--tool", "threejs-webgl", lab_dir=self.lab_dir)

        sdir1 = os.path.join(self.ws, "vid1-struct")
        bdir1 = os.path.join(sdir1, "beam-rig", "bench", "threejs-webgl")
        # Lab kit primitive was auto-staged into Video 1's bench.
        self.assertTrue(os.path.exists(os.path.join(bdir1, "threejs_schematic.js")))

        scene1 = os.path.join(bdir1, "bench_scene.html")
        with open(scene1, "w", encoding="utf-8") as fp:
            fp.write(
                "<!doctype html><html><script src='./three.min.js'></script>"
                "<script src='./threejs_schematic.js'></script><body><script>\n"
                "function buildCustomBeamRig(span, depth) { return { span, depth }; }\n"
                "const ctx = RevaCAD.boot({ headerNum: 1, headerTitle: 'Beam' });\n"
                "</script></body></html>\n"
            )

        p0 = os.path.join(self.tmp.name, "s14_0.png")
        im = Image.new("RGB", (320, 200), (238, 243, 247))
        ImageDraw.Draw(im).rectangle([40, 40, 280, 160], outline=(224, 122, 20), width=6)
        im.save(p0)
        run_cli(REVA_CODE_PY, self.ws, "compare", "vid1-struct", "beam-rig", "--tool", "threejs-webgl", "--mine", p0, "--ref-at", "1", lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "audit", "vid1-struct", "beam-rig", "--pass", "1", "--note", "ok", lab_dir=self.lab_dir)
        run_cli(
            REVA_CODE_PY, self.ws, "verify", "vid1-struct", "beam-rig",
            "--tool", "threejs-webgl", "--promote", "--id", "test-beam-rig",
            "--category", "3d-explainer", "--tags", "beam,revacad", lab_dir=self.lab_dir,
        )

        # Pattern code snapshot + extracted AST/JS symbol structure exist in isolated lab_dir.
        snap_scene = os.path.join(self.lab_dir, "patterns", "test-beam-rig", "bench_scene.html")
        snap_meta = os.path.join(self.lab_dir, "patterns", "test-beam-rig", "pattern.json")
        self.assertTrue(os.path.exists(snap_scene))
        self.assertTrue(os.path.exists(snap_meta))

        code_cmd = run_cli(REVA_LAB_PY, self.ws, "library", "code", "test-beam-rig", lab_dir=self.lab_dir)
        self.assertIn("buildCustomBeamRig", code_cmd.stdout)
        self.assertIn("RevaCAD", code_cmd.stdout)

        srch_sym = run_cli(REVA_LAB_PY, self.ws, "library", "search", "buildCustomBeamRig", lab_dir=self.lab_dir)
        self.assertIn("test-beam-rig", srch_sym.stdout)

        kit_out = run_cli(REVA_LAB_PY, self.ws, "kit", lab_dir=self.lab_dir)
        self.assertIn("threejs_schematic.js", kit_out.stdout)

        # Video 2 reuses test-beam-rig and gets Video 1's proven bench_scene.html automatically!
        run_cli(REVA_PY, self.ws, "code", "scrape", "vid2-struct", self.short_mp4, lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "add", "vid2-struct", "beam-copy", "--from", "0", "--to", "3", lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "reuse", "vid2-struct", "beam-copy", "--pattern", "test-beam-rig", lab_dir=self.lab_dir)
        b_out = run_cli(REVA_CODE_PY, self.ws, "bench", "vid2-struct", "beam-copy", "--tool", "threejs-webgl", lab_dir=self.lab_dir)
        self.assertIn("bootstrapped from: test-beam-rig", b_out.stdout)

        sdir2 = os.path.join(self.ws, "vid2-struct")
        scene2 = os.path.join(sdir2, "beam-copy", "bench", "threejs-webgl", "bench_scene.html")
        with open(scene2, encoding="utf-8") as fp:
            self.assertIn("buildCustomBeamRig", fp.read())
        with open(os.path.join(sdir2, "beam-copy", "bench", "threejs-webgl", "bench.json"), encoding="utf-8") as fp:
            bcfg2 = json.load(fp)
        self.assertEqual(bcfg2["bootstrapped_from_pattern"], "test-beam-rig")
        self.assertIn("threejs_schematic.js", bcfg2["kit_files"])

    def test_15_web_browser_browse_and_ingredient_shop(self):
        from pathlib import Path
        from PIL import Image

        # 1. Lab engine registry lists web-browser [READY] and kit includes web_capture.py.
        eng_out = run_cli(REVA_LAB_PY, self.ws, "engines", lab_dir=self.lab_dir)
        self.assertIn("[READY  ] web-browser", eng_out.stdout)
        kit_out = run_cli(REVA_LAB_PY, self.ws, "kit", lab_dir=self.lab_dir)
        self.assertIn("web_capture.py", kit_out.stdout)

        # 2. web_capture gate & media link extractor work cleanly.
        kit_dir = os.path.join(REPO, "lab", "kit")
        if kit_dir not in sys.path:
            sys.path.insert(0, kit_dir)
        import web_capture

        self.assertTrue(web_capture.detect_captcha_or_gate("<html><title>Just a moment...</title><div class='cf-turnstile'></div></html>"))
        self.assertEqual(web_capture.detect_captcha_or_gate("<html><body>Clean Engineering Docs</body></html>"), "")
        links = web_capture.extract_media_links(
            '<img src="img/hook.svg"><a href="spec.pdf">Spec</a><a href="part.glb">3D</a><a href="data.csv">CSV</a>',
            base_url="https://example.org/docs/page.html",
        )
        self.assertIn("https://example.org/docs/img/hook.svg", links["images"])
        self.assertIn("https://example.org/docs/spec.pdf", links["documents"])
        self.assertIn("https://example.org/docs/part.glb", links["models3d"])
        self.assertIn("https://example.org/docs/data.csv", links["datasets"])

        # 3. Live headless Edge/Chrome JS DOM + screenshot via `reva research browse`.
        run_cli(REVA_PY, self.ws, "code", "scrape", "browse-study", self.short_mp4, lab_dir=self.lab_dir)
        run_cli(REVA_PY, self.ws, "transcribe", "browse-study", "--silent", lab_dir=self.lab_dir)
        sdir = os.path.join(self.ws, "browse-study")

        js_html = os.path.join(self.tmp.name, "dynamic_sni.html")
        with open(js_html, "w", encoding="utf-8") as fp:
            fp.write(
                "<!doctype html><html><head><title>Dynamic Spec Page</title></head>"
                "<body><div id='app'>Loading...</div>"
                "<script>"
                "document.getElementById('app').innerHTML = "
                "'<p>SNI 2847 dynamic 135 deg hook requires 6d and 75 mm inside core concrete.</p>"
                "<img src=\"diagram.svg\"><a href=\"model.glb\">GLB</a><a href=\"metrics.csv\">CSV</a>';"
                "</script></body></html>"
            )
        file_url = Path(js_html).resolve().as_uri()
        br_out = run_cli(
            REVA_PY, self.ws, "research", "browse", "browse-study", file_url,
            "--query", "135 deg hook core concrete", "--discover-links", lab_dir=self.lab_dir,
        )
        self.assertIn("SNI 2847 dynamic 135 deg hook", br_out.stdout)
        self.assertIn("screenshot", br_out.stdout)
        self.assertIn("links[models3d]", br_out.stdout)
        self.assertTrue(os.path.exists(os.path.join(sdir, "research", "assets", "dynamic_sni.txt")))
        self.assertTrue(os.path.exists(os.path.join(sdir, "research", "assets", "dynamic_sni.png")))

        # 4. 6-aisle ingredient shop offline + optional asset download.
        import research as mod_research
        dl_png = os.path.join(self.tmp.name, "shop_diag.png")
        Image.new("RGB", (200, 140), (230, 240, 245)).save(dl_png)
        dl_uri = Path(dl_png).resolve().as_uri()
        orig_map = dict(mod_research._AISLE_MAP)
        try:
            mod_research._AISLE_MAP.update({
                "docs": lambda q, max_results=5: [{"aisle": "docs", "kind": "paper", "title": "arXiv RC Hook", "url": "https://arxiv.org/abs/1", "download_url": "", "license": "arXiv", "provider": "arxiv", "snippet": "hook paper"}],
                "images": lambda q, max_results=5: [{"aisle": "images", "kind": "image", "title": "Shop Diagram", "url": dl_uri, "download_url": dl_uri, "license": "CC0", "provider": "wikimedia", "snippet": "diagram"}],
                "footage": lambda q, max_results=5: [{"aisle": "footage", "kind": "footage", "title": "Archive Pour Clip", "url": "https://archive.org/details/x", "download_url": "", "license": "PD", "provider": "internet-archive", "snippet": "clip"}],
                "audio": lambda q, max_results=5: [{"aisle": "audio", "kind": "audio", "title": "Hammer CC", "url": "https://openverse.org/a", "download_url": "", "license": "CC-BY", "provider": "openverse-audio", "snippet": "sfx"}],
                "models3d": lambda q, max_results=5: [{"aisle": "models3d", "kind": "model3d", "title": "Column GLB", "url": "https://sketchfab.com/m", "download_url": "", "license": "CC-BY", "provider": "sketchfab", "snippet": "3d"}],
                "data": lambda q, max_results=5: [{"aisle": "data", "kind": "dataset", "title": "Jakarta OSM", "url": "https://osm.org/r/1", "download_url": "", "license": "ODbL", "provider": "nominatim", "snippet": "lat/lon"}],
            })
            sh_res = mod_research.shop_ingredients(sdir, "stirrup concrete", aisle="all", max_results=2, download=1)
        finally:
            mod_research._AISLE_MAP.update(orig_map)

        self.assertEqual(len(sh_res["items"]), 6)
        self.assertEqual(len(sh_res["downloaded"]), 1)
        self.assertTrue(os.path.exists(os.path.join(sdir, sh_res["downloaded"][0]["local_asset"])))

    def test_16_studio_styles_sfx_and_persistent_cdp_render(self):
        import wave
        from PIL import Image

        # 1. Verify studio/styles list (2D/3D + approved/rejected + showcase) & show on repo studio blueprints.
        ls_out = run_cli(REVA_LAB_PY, self.ws, "styles", "list", lab_dir=self.lab_dir)
        self.assertIn("blender-webgpu-25d", ls_out.stdout)
        self.assertIn("[APPROVED ]", ls_out.stdout)
        self.assertIn("simple-realistic", ls_out.stdout)

        show_out = run_cli(REVA_LAB_PY, self.ws, "styles", "show", "blender-webgpu-25d", lab_dir=self.lab_dir)
        self.assertIn("## 1. Essence, and what it is not", show_out.stdout)
        self.assertIn("## 11. Variation space", show_out.stdout)

        # 2. Verify `styles init --from-study` + showcase (3 pics + 1 video) + approve/reject into an isolated studio dir.
        run_cli(REVA_PY, self.ws, "code", "scrape", "style-src", self.wide_mp4, lab_dir=self.lab_dir)
        tmp_studio = os.path.join(self.tmp.name, "studio_isolated")
        shutil.copytree(os.path.join(REPO, "studio"), tmp_studio, ignore=shutil.ignore_patterns("showcase"))
        init_out = run_cli(
            REVA_LAB_PY,
            self.ws,
            "--studio-dir",
            tmp_studio,
            "styles",
            "init",
            "test-viral-style",
            "--from-study",
            "style-src",
            "--engine",
            "threejs-webgl",
            lab_dir=self.lab_dir,
        )
        self.assertIn("test-viral-style", init_out.stdout)
        created_md = os.path.join(tmp_studio, "styles", "test-viral-style", "STYLE.md")
        self.assertTrue(os.path.isfile(created_md))
        with open(created_md, encoding="utf-8") as fp:
            md_txt = fp.read()
        self.assertIn("Derived from REVA study `style-src`", md_txt)
        self.assertIn("16:9", md_txt)
        self.assertIn("## 11. Variation space", md_txt)

        # 3. Verify `reva_sfx.py` synthesizes a valid stereo 48kHz WAV from events.json.
        kit_dir = os.path.join(REPO, "lab", "kit")
        if kit_dir not in sys.path:
            sys.path.insert(0, kit_dir)
        import reva_sfx
        import reva_render

        ev_path = os.path.join(self.tmp.name, "sfx_events.json")
        wav_out = os.path.join(self.tmp.name, "sfx_out.wav")
        with open(ev_path, "w", encoding="utf-8") as fp:
            json.dump(
                {
                    "dur": 2.2,
                    "ev": [
                        {"t": 0.1, "type": "pop", "pan": -0.4},
                        {"t": 0.5, "type": "whoosh", "pan": 0.0},
                        {"t": 1.0, "type": "metal_ping", "pan": 0.35},
                        {"t": 1.4, "type": "concrete_crack"},
                        {"t": 1.8, "type": "thump"},
                    ],
                },
                fp,
            )
        sfx_res = reva_sfx.render_events(ev_path, wav_out)
        self.assertTrue(os.path.isfile(wav_out))
        self.assertGreater(sfx_res["peak"], 0.1)
        with wave.open(wav_out, "rb") as wf:
            self.assertEqual(wf.getnchannels(), 2)
            self.assertEqual(wf.getframerate(), 48000)
            self.assertGreater(wf.getnframes(), 96000)

        # 4. Verify `reva_render.py` (events, readcheck pass & fail, persistent CDP still, sheet).
        cdp_dir = os.path.join(self.tmp.name, "cdp_demo")
        os.makedirs(cdp_dir, exist_ok=True)
        html_path = os.path.join(cdp_dir, "index.html")
        with open(html_path, "w", encoding="utf-8") as fp:
            fp.write(
                """<!doctype html><html><body style="margin:0;background:#1e293b;">
                <canvas id="c" width="320" height="240"></canvas>
                <div id="lbl" style="position:fixed;left:24px;top:24px;color:#fff;font:bold 18px sans-serif;">Clean OK</div>
                <script>
                  const qs = new URLSearchParams(location.search);
                  const bad = qs.get('bad_read') === '1';
                  window.DUR = 3.0;
                  window.EV = [{ t: 0.25, type: 'pop' }, { t: 1.5, type: 'click' }];
                  window.render = (t) => {
                    const c = document.getElementById('c');
                    const g = c.getContext('2d');
                    g.fillStyle = '#1e293b'; g.fillRect(0, 0, 320, 240);
                    g.fillStyle = '#248bf0'; g.fillRect(40 + t * 40, 80, 90, 90);
                    const lbl = document.getElementById('lbl');
                    if (bad) {
                      lbl.style.display = (t >= 0.4 && t <= 0.8) ? 'block' : 'none';
                      lbl.textContent = 'This label flashes too briefly to read safely!';
                    } else {
                      lbl.style.display = 'block';
                      lbl.textContent = 'Clean OK';
                    }
                  };
                  window.TEXTS = (t) => {
                    const lbl = document.getElementById('lbl');
                    if (lbl.style.display === 'none') return [];
                    const r = lbl.getBoundingClientRect();
                    return [{ id: 'lbl', text: lbl.textContent, x0: r.left, y0: r.top, x1: r.right, y1: r.bottom }];
                  };
                  window.render(0);
                  window.READY = true;
                </script></body></html>"""
            )

        ev_json = os.path.join(self.tmp.name, "cdp_events.json")
        r_ev = subprocess.run(
            [sys.executable, os.path.join(kit_dir, "reva_render.py"), "events", cdp_dir, "--size", "320x240", "--gl", "none", "--out", ev_json],
            cwd=REPO, capture_output=True, text=True,
        )
        self.assertEqual(r_ev.returncode, 0, msg=r_ev.stderr)
        with open(ev_json, encoding="utf-8") as fp:
            ev_data = json.load(fp)
        self.assertEqual(ev_data["dur"], 3.0)
        self.assertEqual(len(ev_data["ev"]), 2)

        r_rc_ok = subprocess.run(
            [sys.executable, os.path.join(kit_dir, "reva_render.py"), "readcheck", cdp_dir, "--size", "320x240", "--gl", "none", "--step", "0.1"],
            cwd=REPO, capture_output=True, text=True,
        )
        self.assertEqual(r_rc_ok.returncode, 0, msg=r_rc_ok.stdout + r_rc_ok.stderr)

        r_rc_bad = subprocess.run(
            [sys.executable, os.path.join(kit_dir, "reva_render.py"), "readcheck", cdp_dir, "--size", "320x240", "--gl", "none", "--step", "0.1", "--q", "bad_read=1"],
            cwd=REPO, capture_output=True, text=True,
        )
        self.assertEqual(r_rc_bad.returncode, 1, msg=r_rc_bad.stdout + r_rc_bad.stderr)

        stills_dir = os.path.join(self.tmp.name, "cdp_stills")
        r_st = subprocess.run(
            [sys.executable, os.path.join(kit_dir, "reva_render.py"), "still", cdp_dir, "--at", "0.2,1.5", "--size", "320x240", "--gl", "none", "--out", stills_dir],
            cwd=REPO, capture_output=True, text=True,
        )
        self.assertEqual(r_st.returncode, 0, msg=r_st.stderr)
        img0 = os.path.join(stills_dir, "t_0.2.jpg")
        img1 = os.path.join(stills_dir, "t_1.5.jpg")
        self.assertTrue(os.path.isfile(img0) and os.path.getsize(img0) > 1000)
        self.assertTrue(os.path.isfile(img1) and os.path.getsize(img1) > 1000)

        sheet_out = os.path.join(self.tmp.name, "cdp_sheet.jpg")
        r_sh = subprocess.run(
            [sys.executable, os.path.join(kit_dir, "reva_render.py"), "sheet", sheet_out, img0, img1, "--cols", "2", "--w", "320", "--labels", "t0,t1"],
            cwd=REPO, capture_output=True, text=True,
        )
        self.assertEqual(r_sh.returncode, 0, msg=r_sh.stderr)
        with Image.open(sheet_out) as sh_im:
            self.assertEqual(sh_im.size, (640, 266))

    def test_17_flow2api_client_models_mock_sse_and_bench(self):
        import http.server
        import threading
        from unittest.mock import patch

        kit_dir = os.path.join(REPO, "lab", "kit")
        if kit_dir not in sys.path:
            sys.path.insert(0, kit_dir)
        import reva_flow

        # 1. Offline model ID & Omni 1.2 / Veo 3.1 clip-duration resolution parity.
        self.assertEqual(reva_flow.DEFAULT_IMAGE_MODEL, "gemini-nano-banana-3-image")
        self.assertEqual(reva_flow.image_request_model("gemini-nano-banana-3-image", "9:16"), "gemini-nano-banana-3-image-portrait")
        self.assertEqual(reva_flow.image_request_model("gemini-nano-banana-3-landscape-2k", "9:16"), "gemini-nano-banana-3-image-portrait-2k")
        self.assertEqual(reva_flow.image_request_model(aspect="1:1", size="4k"), "gemini-nano-banana-3-image-square-4k")
        with self.assertRaisesRegex(ValueError, "REVA uses Nano Banana 3"):
            reva_flow.image_request_model("gemini-3.1-flash-image", "9:16")
        with self.assertRaisesRegex(ValueError, "up to 14"):
            reva_flow.generate("Too many references", "out.jpg", refs=["reference.png"] * 15)
        self.assertEqual(reva_flow.clip_length_for(6.4, reva_flow.supported_clip_seconds("omni-1.2-flash")), 6)
        self.assertEqual(reva_flow.clip_length_for(12.2, reva_flow.supported_clip_seconds("omni-1.2-flash")), 12)
        self.assertEqual(reva_flow.video_request_model("omni-1.2-flash", "9:16", 7.0), "omni-1.2-flash-7s-portrait")
        self.assertEqual(reva_flow.video_request_model("veo_3_1_i2v_s_fast_portrait_fl", "9:16", 6.0), "veo_3_1_i2v_s_fast_portrait_fl")

        opts_img = reva_flow.model_options(
            [
                {"id": "gemini-nano-banana-3-image-landscape", "display_name": "Nano Banana 3"},
                {"id": "gemini-nano-banana-3-image-portrait", "display_name": "Nano Banana 3"},
                {"id": "gemini-3.1-flash-image-portrait", "display_name": "Nano Banana 2"},
                {"id": "omni-1.2-flash-6s-portrait", "display_name": "Omni 1.2 Flash · 6s · portrait"},
            ],
            kind="image",
        )
        self.assertEqual(len(opts_img), 1)
        self.assertEqual(opts_img[0]["id"], "gemini-nano-banana-3-image")
        opts_vid = reva_flow.model_options(
            [
                {"id": "omni-1.2-flash-6s-portrait", "display_name": "Omni 1.2 Flash · 6s · portrait"},
                {"id": "omni-1.2-flash-8s-landscape", "display_name": "Omni 1.2 Flash · 8s · landscape"},
            ],
            kind="video",
        )
        self.assertEqual([o["id"] for o in opts_vid], ["omni-1.2-flash"])

        # 2. Local OpenAI-compatible HTTP/SSE mock Flow2API server.
        seen_requests = []
        fake_png = b"\x89PNG\r\n\x1a\n" + (b"MOCKPNGDATA" * 160)
        fake_mp4 = b"\x00\x00\x00\x18ftypmp42" + (b"MOCKMP4DATA" * 200)

        class _FlowMockHandler(http.server.BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_GET(self):
                if self.headers.get("Authorization") != "Bearer test-flow-secret":
                    self.send_response(401)
                    self.end_headers()
                    return
                if self.path == "/v1/models":
                    payload = json.dumps({
                        "data": [
                            {"id": "gemini-nano-banana-3-image-portrait", "display_name": "Nano Banana 3"},
                            {"id": "gemini-3.1-flash-image-portrait", "display_name": "Nano Banana 2"},
                            {"id": "omni-1.2-flash-6s-portrait", "display_name": "Omni 1.2 Flash · 6s · portrait"},
                        ]
                    }).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                elif self.path == "/tmp/mock_frame.png":
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", str(len(fake_png)))
                    self.end_headers()
                    self.wfile.write(fake_png)
                elif self.path == "/tmp/mock_clip.mp4":
                    self.send_response(200)
                    self.send_header("Content-Type", "video/mp4")
                    self.send_header("Content-Length", str(len(fake_mp4)))
                    self.end_headers()
                    self.wfile.write(fake_mp4)
                else:
                    self.send_response(404)
                    self.end_headers()

            def do_POST(self):
                if self.headers.get("Authorization") != "Bearer test-flow-secret":
                    self.send_response(401)
                    self.end_headers()
                    return
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                seen_requests.append(body)
                model = body.get("model", "")
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.end_headers()
                if "image" in model:
                    ev1 = json.dumps({"choices": [{"delta": {"content": "![generated](/tmp/mock_frame.png)"}}]})
                else:
                    ev0 = json.dumps({"choices": [{"delta": {"reasoning_content": "[account-failover] switched cleanly"}}]})
                    self.wfile.write(f"data: {ev0}\n\n".encode("utf-8"))
                    ev1 = json.dumps({"choices": [{"delta": {"content": '<video src="/tmp/mock_clip.mp4"></video>'}}]})
                self.wfile.write(f"data: {ev1}\n\n".encode("utf-8"))
                self.wfile.write(b"data: [DONE]\n\n")

        srv = http.server.HTTPServer(("127.0.0.1", 0), _FlowMockHandler)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            mock_url = f"http://127.0.0.1:{port}"
            mods = reva_flow.list_models(kind="video", url=mock_url, api_key="test-flow-secret")
            self.assertEqual([m["id"] for m in mods["models"]], ["omni-1.2-flash"])
            image_mods = reva_flow.list_models(kind="image", url=mock_url, api_key="test-flow-secret")
            self.assertEqual([m["id"] for m in image_mods["models"]], [reva_flow.DEFAULT_IMAGE_MODEL])
            with patch.dict(os.environ, {"FLOW2API_URL": mock_url, "FLOW2API_KEY": ""}):
                self.assertTrue(reva_flow._should_use_http())

            out_img = os.path.join(self.tmp.name, "flow_gen.png")
            r_img = reva_flow.generate(
                "Studio hydraulic valve cutaway",
                out_img,
                kind="image",
                aspect="9:16",
                url=mock_url,
                api_key="test-flow-secret",
                backend="http",
            )
            self.assertEqual(r_img["model"], "gemini-nano-banana-3-image-portrait")
            self.assertTrue(os.path.isfile(out_img))
            with open(out_img, "rb") as fp:
                self.assertEqual(fp.read(), fake_png)

            out_vid = os.path.join(self.tmp.name, "flow_gen.mp4")
            failover_logs = []
            r_vid = reva_flow.generate(
                "Smooth camera push on valve seal",
                out_vid,
                kind="video",
                aspect="9:16",
                seconds=6.0,
                refs=[out_img],
                url=mock_url,
                api_key="test-flow-secret",
                backend="http",
                log_fn=failover_logs.append,
            )
            self.assertEqual(r_vid["model"], "omni-1.2-flash-6s-portrait")
            self.assertTrue(os.path.isfile(out_vid))
            with open(out_vid, "rb") as fp:
                self.assertEqual(fp.read(), fake_mp4)
            self.assertTrue(any("[account-failover]" in x for x in failover_logs))
            # Reference image was encoded cleanly as data:image/png;base64,... URI.
            vid_parts = seen_requests[-1]["messages"][0]["content"]
            self.assertEqual(vid_parts[1]["type"], "image_url")
            self.assertTrue(vid_parts[1]["image_url"]["url"].startswith("data:image/png;base64,"))

            # 3. Verify `flow2api` engine registration & REVA bench harness integration.
            eng_out = run_cli(REVA_LAB_PY, self.ws, "engines", "--json", lab_dir=self.lab_dir)
            eng_ids = [e["id"] for e in json.loads(eng_out.stdout)["engines"]]
            self.assertIn("flow2api", eng_ids)

            run_cli(REVA_CODE_PY, self.ws, "scrape", "flow-bench-study", self.short_mp4, lab_dir=self.lab_dir)
            run_cli(REVA_CODE_PY, self.ws, "add", "flow-bench-study", "hero-plate", "--from", "0", "--to", "3", lab_dir=self.lab_dir)
            b_res = run_cli(REVA_CODE_PY, self.ws, "bench", "flow-bench-study", "hero-plate", "--tool", "flow2api", lab_dir=self.lab_dir)
            self.assertIn("flow_bridge.js", b_res.stdout)
            bdir = os.path.join(self.ws, "flow-bench-study", "hero-plate", "bench", "flow2api")
            for reqf in ("reva_flow.py", "flow_bridge.js", "render_bench.py", "bench_prompt.json", "bench.json"):
                self.assertTrue(os.path.isfile(os.path.join(bdir, reqf)), f"missing {reqf}")

            env = os.environ.copy()
            env["FLOW2API_URL"] = mock_url
            env["FLOW2API_KEY"] = "test-flow-secret"
            rr = subprocess.run(
                [sys.executable, os.path.join(bdir, "render_bench.py"), "--at", "0"],
                cwd=bdir,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(rr.returncode, 0, msg=rr.stdout + rr.stderr)
            self.assertTrue(os.path.isfile(os.path.join(bdir, "out_0.png")))
            self.assertIn("reva_code.py compare flow-bench-study hero-plate --tool flow2api", rr.stdout)

            with open(os.path.join(bdir, "bench_prompt.json"), "w", encoding="utf-8") as fp:
                json.dump({"refs": [out_img], "model": "gemini-3.1-flash-image-landscape-2k",
                           "shots": [{"prompt": "Recolor the valve", "aspect": "3:4", "out": "edit.png"}]}, fp)
            rr = subprocess.run([sys.executable, os.path.join(bdir, "render_bench.py")], cwd=bdir, env=env, capture_output=True, text=True)
            self.assertEqual(rr.returncode, 0, msg=rr.stdout + rr.stderr)
            self.assertEqual(seen_requests[-1]["model"], "gemini-nano-banana-3-image-three-four-2k")
            self.assertEqual(seen_requests[-1]["messages"][0]["content"][1]["type"], "image_url")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_18_flow2api_headless_bridge_and_retry(self):
        """Verify headless startup and retry despite the saved visible mode, plus the per-run override."""
        import importlib.util
        from unittest.mock import patch

        rf_path = os.path.join(REPO, "lab", "kit", "reva_flow.py")
        spec = importlib.util.spec_from_file_location("reva_flow_mod2", rf_path)
        reva_flow = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reva_flow)

        with patch.object(reva_flow, "_run_alf_bridge", return_value={"ok": True}) as bridge:
            reva_flow.generate("Square product plate", "out.jpg", aspect="1:1", size="4k", backend="alf")
            self.assertEqual(bridge.call_args.args[0]["model"], "gemini-nano-banana-3-image-square-4k")

        ap = reva_flow.build_parser()
        acc_def = ap.parse_args(["accounts"])
        self.assertTrue(acc_def.connect)
        self.assertFalse(acc_def.visible)
        acc_no_conn = ap.parse_args(["accounts", "--no-connect", "--visible"])
        self.assertFalse(acc_no_conn.connect)
        self.assertTrue(acc_no_conn.visible)
        gen_def = ap.parse_args(["generate", "--kind", "image", "--prompt", "hi", "--out", "o.png"])
        self.assertFalse(gen_def.visible)
        gen_vis = ap.parse_args(["generate", "--kind", "image", "--prompt", "hi", "--out", "o.png", "--visible"])
        self.assertTrue(gen_vis.visible)

        node = shutil.which("node")
        if not node:
            return
        bridge_js = os.path.join(REPO, "lab", "harnesses", "flow2api", "flow_bridge.js")
        chk = subprocess.run([node, "--check", bridge_js], capture_output=True, text=True)
        self.assertEqual(chk.returncode, 0, msg=chk.stderr)

        with tempfile.TemporaryDirectory() as td:
            app_dir = os.path.join(td, "mock-alf")
            main_dir = os.path.join(app_dir, "src", "main")
            os.makedirs(main_dir, exist_ok=True)
            trace_file = os.path.join(td, "trace.json")

            with open(os.path.join(main_dir, "settings.js"), "w", encoding="utf-8") as fp:
                fp.write(
                    "exports.getSettings = () => ({ flowLocalEnabled: true, flowHeadless: false, imageModel: 'gemini-nano-banana-3-image', videoModel: 'omni-1.2-flash' });\n"
                    "exports.getSecret = k => ({ flowLocalKey: 'sec-local-key', flowAdmin: 'sec-admin-pass', flowKey: '' }[k] || '');\n"
                )
            with open(os.path.join(main_dir, "providers.js"), "w", encoding="utf-8") as fp:
                fp.write(
                    "exports.safeError = (err, secrets=[]) => {\n"
                    "  let s = String(err && err.message ? err.message : err);\n"
                    "  for (const k of secrets) if (k) s = s.split(k).join('[redacted]');\n"
                    "  return s;\n"
                    "};\n"
                )
            with open(os.path.join(main_dir, "flowBrowser.js"), "w", encoding="utf-8") as fp:
                fp.write(
                    "exports.hasProfile = () => true;\n"
                )
            with open(os.path.join(main_dir, "flowSetup.js"), "w", encoding="utf-8") as fp:
                fp.write(
                    "const fs = require('fs');\n"
                    "const tracePath = process.env.TRACE_FILE;\n"
                    "const record = (ev) => {\n"
                    "  const arr = fs.existsSync(tracePath) ? JSON.parse(fs.readFileSync(tracePath, 'utf8')) : [];\n"
                    "  arr.push(ev);\n"
                    "  fs.writeFileSync(tracePath, JSON.stringify(arr));\n"
                    "};\n"
                    "const flowBrowser = require('./flowBrowser');\n"
                    "let st = { state: 'installed', installed: true, accountReady: false, activeAccounts: 0, accounts: [] };\n"
                    "exports.localFlowUrl = () => 'http://127.0.0.1:1';\n"
                    "exports.status = () => st;\n"
                    "exports.start = async () => {\n"
                    "  record({ fn: 'start', hasProfile: flowBrowser.hasProfile('flow1'), mode: process.env.FL_FLOW_HEADLESS });\n"
                    "  st = { ...st, state: 'running' };\n"
                    "};\n"
                    "exports.connectCli = async ({ headless, log }) => {\n"
                    "  record({ fn: 'connectCli', headless, mode: process.env.FL_FLOW_HEADLESS });\n"
                    "  if (typeof log === 'function') log('token=sec-local-key ready');\n"
                    "  st = { state: 'running', installed: true, accountReady: true, activeAccounts: 1, accounts: [{ id: 1, enabled: true, connected: true, ready: true, credits: 1050, profileId: 'flow1', problem: '' }] };\n"
                    "  return { ownFlow: true };\n"
                    "};\n"
                    "exports.check = async () => st;\n"
                    "exports.checkAccounts = async () => { record({ fn: 'checkAccounts' }); return st; };\n"
                    "exports.wakeFlow = async ({ log }) => { record({ fn: 'wakeFlow', mode: process.env.FL_FLOW_HEADLESS }); if (typeof log === 'function') log('woke headless'); };\n"
                    "exports.shutdown = () => { record({ fn: 'shutdown' }); st = { ...st, state: 'installed' }; };\n"
                    "exports.stop = () => { record({ fn: 'stop' }); };\n"
                )
            with open(os.path.join(main_dir, "flow.js"), "w", encoding="utf-8") as fp:
                fp.write(
                    "const fs = require('fs');\n"
                    "let tries = 0;\n"
                    "exports.videoModel = () => 'omni-1.2-flash-6s-landscape';\n"
                    "exports.clipSeconds = s => Math.round(s);\n"
                    "exports.orientation = a => a === '9:16' ? 'portrait' : 'landscape';\n"
                    "exports.listModels = async () => [{ id: 'omni-1.2-flash', name: 'Omni' }, { id: 'gemini-nano-banana-3-image', name: 'Img' }];\n"
                    "exports.generate = async ({ outFile }) => {\n"
                    "  tries += 1;\n"
                    "  if (tries === 1) throw new Error('page_not_ready: Flow studio is not ready');\n"
                    "  fs.writeFileSync(outFile, Buffer.alloc(2048, 7));\n"
                    "};\n"
                )

            runner = os.path.join(td, "run_bridge.js")
            with open(runner, "w", encoding="utf-8") as fp:
                fp.write(
                    "const Module = require('module');\n"
                    "const origLoad = Module._load;\n"
                    "Module._load = function(request, parent, isMain) {\n"
                    "  if (request === 'electron') {\n"
                    "    return { app: { setPath: () => {}, on: () => {}, whenReady: () => Promise.resolve(), exit: code => process.exit(code) } };\n"
                    "  }\n"
                    "  return origLoad.apply(this, arguments);\n"
                    "};\n"
                    "require(process.env.BRIDGE_JS);\n"
                )

            def _invoke(cmd_obj):
                if os.path.exists(trace_file):
                    os.remove(trace_file)
                cmd_p = os.path.join(td, "cmd.json")
                res_p = os.path.join(td, "res.json")
                with open(cmd_p, "w", encoding="utf-8") as fp:
                    json.dump(cmd_obj, fp)
                env = os.environ.copy()
                env["REVA_APP"] = app_dir
                env["FL_USER_DATA"] = td
                env["TRACE_FILE"] = trace_file
                env["BRIDGE_JS"] = bridge_js
                p = subprocess.run(
                    [node, runner, "--cmd-file", cmd_p, "--result-file", res_p],
                    capture_output=True,
                    text=True,
                    env=env,
                    timeout=20,
                )
                self.assertEqual(p.returncode, 0, msg=p.stdout + p.stderr)
                with open(res_p, encoding="utf-8") as fp1, open(trace_file, encoding="utf-8") as fp2:
                    return json.load(fp1), json.load(fp2)

            res_acc, tr_acc = _invoke({"action": "accounts"})
            self.assertTrue(res_acc["ok"])
            self.assertTrue(res_acc["headless"])
            self.assertEqual(res_acc["activeAccounts"], 1)
            self.assertIn({"fn": "connectCli", "headless": True, "mode": "1"}, tr_acc)
            self.assertTrue(any(e.get("fn") == "shutdown" for e in tr_acc))
            self.assertFalse(any("sec-local-key" in l for l in res_acc.get("logs", [])))

            res_visible, tr_visible = _invoke({"action": "accounts", "visible": True})
            self.assertFalse(res_visible["headless"])
            self.assertIn({"fn": "connectCli", "headless": False, "mode": "0"}, tr_visible)

            res_mod, tr_mod = _invoke({"action": "models", "kind": "video"})
            self.assertTrue(res_mod["ok"])
            self.assertEqual([m["id"] for m in reva_flow.model_options(res_mod["models"], kind="video")], ["omni-1.2-flash"])
            self.assertIn({"fn": "start", "hasProfile": False, "mode": "0"}, tr_mod)
            self.assertTrue(any(e.get("fn") == "shutdown" for e in tr_mod))

            out_img = os.path.join(td, "out_retry.png")
            model = "gemini-nano-banana-3-image-square-4k"
            res_gen, tr_gen = _invoke({"action": "generate", "kind": "image", "model": model, "prompt": "Test valve", "outFile": out_img, "retryWaitMs": 10})
            self.assertTrue(res_gen["ok"])
            self.assertEqual(res_gen["model"], model)
            self.assertTrue(os.path.isfile(out_img))
            self.assertEqual([e.get("fn") for e in tr_gen], ["connectCli", "wakeFlow", "shutdown"])
            self.assertIn({"fn": "wakeFlow", "mode": "1"}, tr_gen)

    def test_19_whisper_cli_and_mixed_media_compose(self):
        """Verify local whisper-cli discovery/JSON parser, npm JS lib staging, and reva_compose footage+image+doc pipeline."""
        import importlib.util
        from unittest.mock import patch
        from PIL import Image, ImageDraw
        import transcribe
        import lab_engine

        # 1. whisper-cli parser & auto-backend integration (mocked runner, isolated temp audio/model)
        with tempfile.TemporaryDirectory() as wtmp:
            fake_cli = os.path.join(wtmp, "whisper-cli.exe")
            fake_mdl = os.path.join(wtmp, "ggml-small.bin")
            fake_aud = os.path.join(wtmp, "sample.mp3")
            with open(fake_cli, "wb") as fp:
                fp.write(b"MZ")
            with open(fake_mdl, "wb") as fp:
                fp.write(b"\0" * 1_100_000)
            with open(fake_aud, "wb") as fp:
                fp.write(b"ID3")

            old_cli = os.environ.get("REVA_WHISPER_CLI")
            old_mdl = os.environ.get("REVA_WHISPER_MODEL")
            os.environ["REVA_WHISPER_CLI"] = fake_cli
            os.environ["REVA_WHISPER_MODEL"] = fake_mdl
            try:
                avail = transcribe.detect_backends()
                self.assertTrue(avail["whisper-cli"])
                self.assertIn("whisper-cli", transcribe.ready_backend_names(avail))

                def _fake_run(cmd, cwd=None):
                    self.assertIn("-oj", cmd)
                    self.assertIn("-sns", cmd)
                    of_idx = cmd.index("-of")
                    jout = cmd[of_idx + 1] + ".json"
                    with open(jout, "w", encoding="utf-8") as fp:
                        json.dump({
                            "result": {"language": "id"},
                            "transcription": [
                                {"offsets": {"from": 0, "to": 600}, "text": "[BLANK_AUDIO]"},
                                {"offsets": {"from": 600, "to": 2500}, "text": " Tekanan katup hidrolik meningkat."},
                            ],
                        }, fp)
                    return subprocess.CompletedProcess(cmd, 0, "", "")

                with patch.object(C, "run_cmd", side_effect=_fake_run):
                    cues, det_lang = transcribe._run_whisper_cli(fake_aud)
                self.assertEqual(det_lang, "id")
                self.assertEqual(len(cues), 1)
                self.assertEqual(cues[0]["text"], "Tekanan katup hidrolik meningkat.")
                self.assertAlmostEqual(cues[0]["start"], 0.6, places=2)
            finally:
                if old_cli is None:
                    os.environ.pop("REVA_WHISPER_CLI", None)
                else:
                    os.environ["REVA_WHISPER_CLI"] = old_cli
                if old_mdl is None:
                    os.environ.pop("REVA_WHISPER_MODEL", None)
                else:
                    os.environ["REVA_WHISPER_MODEL"] = old_mdl

        # 2. Mixed-media compositor: real footage + still photo + inline document card + scanned doc + audio + run-bench
        rc_path = os.path.join(REPO, "lab", "kit", "reva_compose.py")
        spec = importlib.util.spec_from_file_location("reva_compose_mod", rc_path)
        reva_compose = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reva_compose)

        with tempfile.TemporaryDirectory() as ctmp:
            photo = os.path.join(ctmp, "photo.png")
            im = Image.new("RGB", (640, 360), (210, 220, 230))
            ImageDraw.Draw(im).rectangle([120, 60, 520, 300], fill=(45, 95, 160))
            im.save(photo)

            scan_doc = os.path.join(ctmp, "scan_doc.png")
            dim = Image.new("RGB", (800, 500), (250, 248, 242))
            dd = ImageDraw.Draw(dim)
            dd.rectangle([40, 40, 760, 460], outline=(60, 60, 70), width=4)
            dd.rectangle([100, 160, 700, 210], fill=(225, 225, 225))
            dim.save(scan_doc)

            bed_wav = os.path.join(ctmp, "bed.wav")
            ff = reva_compose.find_ffmpeg()
            subprocess.run([ff, "-hide_banner", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=48000:duration=6", bed_wav], check=True)

            out_mp4 = os.path.join(ctmp, "mixed.mp4")
            tl = {
                "width": 640,
                "height": 360,
                "fps": 24,
                "shots": [
                    {"type": "video", "src": self.wide_mp4, "trim_start": 0.0, "dur": 1.6, "fit": "card", "caption": "Real footage shot"},
                    {"type": "image", "src": photo, "dur": 1.5, "fit": "card", "tilt_deg": -2.5, "zoom_from": 1.0, "zoom_to": 1.08, "transition": "fade", "trans_dur": 0.25},
                    {
                        "type": "document",
                        "kicker": "Clause 25.3",
                        "title": "Seismic Hook Spec",
                        "excerpt": "Hooks require 135-degree bend extensions inside the confined core.",
                        "source": "SNI 2847",
                        "highlight_text": "135-degree bend extensions",
                        "dur": 1.6,
                        "transition": "wipeleft",
                        "trans_dur": 0.25,
                    },
                    {"type": "document", "src": scan_doc, "dur": 1.4, "highlight_box": [0.15, 0.35, 0.7, 0.1], "transition": "cut"},
                ],
                "audio": {"bed": bed_wav, "bed_gain": 0.25, "loudnorm": True},
            }
            comp_res = reva_compose.compose(tl, out_mp4, base_dir=ctmp, stills=[0.5, 2.5, 4.5])
            self.assertTrue(os.path.isfile(out_mp4))
            self.assertEqual(len(comp_res["stills"]), 3)
            meta = C.probe_media(out_mp4)
            self.assertEqual((meta["width"], meta["height"]), (640, 360))
            self.assertTrue(meta["has_audio"])

        # 3. `ffmpeg-compositor` now supports `reva-code run-bench` + npm bundle staging
        run_cli(REVA_CODE_PY, self.ws, "scrape", "comp-study", self.wide_mp4, lab_dir=self.lab_dir)
        run_cli(REVA_CODE_PY, self.ws, "add", "comp-study", "mixed-seq", "--from", "0", "--to", "3", lab_dir=self.lab_dir)
        rb_comp = run_cli(
            REVA_CODE_PY, self.ws, "run-bench", "comp-study", "mixed-seq",
            "--tool", "ffmpeg-compositor", "--at", "0.4,1.2", "--ref-at", "0.5,2.5",
            lab_dir=self.lab_dir,
        )
        self.assertIn("composed starter plate", rb_comp.stdout + rb_comp.stderr)
        tech_comp = os.path.join(self.ws, "comp-study", "mixed-seq")
        self.assertTrue(os.path.isfile(os.path.join(tech_comp, "compare_ffmpeg-compositor.jpg")))
        self.assertTrue(os.path.isfile(os.path.join(tech_comp, "bench", "ffmpeg-compositor", "reva_compose.py")))
        self.assertTrue(lab_engine._find_three_js())

    def test_20_motion_track_pdf_and_rembg_cutout(self):
        """Verify OpenCV optical-flow anchor tracking, tracked character overlay, PyMuPDF document ingestion, and rembg availability."""
        import importlib.util
        import numpy as np
        import pymupdf
        from PIL import Image, ImageDraw

        rt_path = os.path.join(REPO, "lab", "kit", "reva_track.py")
        spec_t = importlib.util.spec_from_file_location("reva_track_mod20", rt_path)
        reva_track = importlib.util.module_from_spec(spec_t)
        spec_t.loader.exec_module(reva_track)

        rc_path = os.path.join(REPO, "lab", "kit", "reva_compose.py")
        spec_c = importlib.util.spec_from_file_location("reva_compose_mod20", rc_path)
        reva_compose = importlib.util.module_from_spec(spec_c)
        spec_c.loader.exec_module(reva_compose)

        # 1. Cross-interpreter rembg availability check (Python 3.13)
        self.assertTrue(reva_track.find_rembg_python())

        with tempfile.TemporaryDirectory() as td:
            # 2. Build textured panning scene where features drift right by +4px/frame
            pan_mp4 = os.path.join(td, "pan_scene.mp4")
            ff = reva_track.find_ffmpeg()
            W, H = 480, 270
            nframes = 18
            cmd = [
                ff, "-hide_banner", "-v", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", pan_mp4,
            ]
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for i in range(nframes):
                dx = i * 4
                img = Image.new("RGB", (W, H), (210, 214, 220))
                d = ImageDraw.Draw(img)
                # Rich checkerboard / floor tiles shifting by dx
                for gx in range(-40, W + 40, 28):
                    for gy in range(40, H - 20, 28):
                        col = (120, 130, 145) if ((gx // 28 + gy // 28) % 2 == 0) else (175, 182, 190)
                        d.rectangle([gx + dx, gy, gx + dx + 22, gy + 22], fill=col)
                d.rectangle([140 + dx, 150, 172 + dx, 182], fill=(200, 40, 50))
                arr = np.array(img)[:, :, ::-1]
                proc.stdin.write(arr.tobytes())
            proc.stdin.close()
            self.assertEqual(proc.wait(timeout=30), 0)

            tdata = reva_track.track(pan_mp4, anchor_norm=(156 / W, 166 / H), out_json=os.path.join(td, "track.json"))
            self.assertEqual(tdata["frame_count"], nframes)
            shift_x = tdata["frames"][-1]["x"] - tdata["frames"][0]["x"]
            self.assertGreater(shift_x, 45.0, msg=f"expected tracker to follow +68px rightward pan, got dx={shift_x}")

            # 3. Transparent character sprite placed onto moving footage + PyMuPDF multi-page PDF document shot
            char_png = os.path.join(td, "char_rgba.png")
            cim = Image.new("RGBA", (120, 180), (0, 0, 0, 0))
            cd = ImageDraw.Draw(cim)
            cd.ellipse([36, 12, 84, 60], fill=(35, 95, 200, 255))
            cd.rectangle([42, 62, 78, 130], fill=(35, 95, 200, 255))
            cd.line([(48, 130), (42, 174)], fill=(20, 40, 70, 255), width=8)
            cd.line([(72, 130), (78, 174)], fill=(20, 40, 70, 255), width=8)
            cim.save(char_png)

            pdf_path = os.path.join(td, "spec.pdf")
            doc = pymupdf.open()
            pg = doc.new_page(width=595, height=420)
            pg.insert_text((48, 80), "SNI 2847 Clause 25.3 - Minimum 135-deg Hook Extension", fontsize=18)
            doc.save(pdf_path)
            doc.close()

            out_comp = os.path.join(td, "tracked_plus_pdf.mp4")
            comp = reva_compose.compose(
                {
                    "width": 640,
                    "height": 360,
                    "fps": 24,
                    "shots": [
                        {
                            "type": "video",
                            "src": pan_mp4,
                            "dur": 0.75,
                            "overlay": {"src": char_png, "at": [156 / W, 166 / H], "scale": 0.42, "shadow": True},
                        },
                        {
                            "type": "document",
                            "src": pdf_path,
                            "page": 1,
                            "dur": 1.2,
                            "highlight_box": [0.15, 0.25, 0.65, 0.1],
                            "transition": "fade",
                            "trans_dur": 0.2,
                        },
                    ],
                },
                out_comp,
                base_dir=td,
                stills=[0.2, 1.2],
            )
            self.assertTrue(os.path.isfile(out_comp))
            self.assertEqual(len(comp["stills"]), 2)
            meta = C.probe_media(out_comp)
            self.assertEqual((meta["width"], meta["height"]), (640, 360))

    def test_21_pre_handoff_qc_gate(self):
        """Verify `reva_render.py qc` passes clean animated scenes and rejects broken/blank/cropped ones."""
        render_py = os.path.join(REPO, "lab", "kit", "reva_render.py")
        with tempfile.TemporaryDirectory() as td:
            good_dir = os.path.join(td, "good_scene")
            os.makedirs(good_dir, exist_ok=True)
            with open(os.path.join(good_dir, "index.html"), "w", encoding="utf-8") as fp:
                fp.write(
                    """<!doctype html><html><body style="margin:0;background:#0f172a;">
                    <canvas id="c" width="320" height="240"></canvas>
                    <script>
                      const cv = document.getElementById('c');
                      const ctx = cv.getContext('2d');
                      window.DUR = 3.0;
                      window.render = function(t) {
                        ctx.fillStyle = '#0f172a'; ctx.fillRect(0, 0, 320, 240);
                        ctx.fillStyle = '#facc15'; ctx.fillRect(20 + t * 60, 80, 70, 70);
                      };
                      window.TEXTS = function(t) {
                        return [{ id: 'title', text: 'Clean Title', x0: 20, y0: 20, x1: 180, y1: 50 }];
                      };
                      window.render(0);
                      window.READY = true;
                    </script></body></html>"""
                )

            p_ok = subprocess.run(
                [sys.executable, render_py, "qc", good_dir, "--size", "320x240", "--samples", "4", "--cols", "2", "--tile-w", "160", "--gl", "none"],
                capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(p_ok.returncode, 0, msg=p_ok.stdout + "\n" + p_ok.stderr)
            with open(os.path.join(good_dir, "qc", "qc_report.json"), encoding="utf-8") as fp:
                rep_ok = json.load(fp)
            self.assertEqual(rep_ok["status"], "PASS")
            self.assertTrue(os.path.isfile(os.path.join(good_dir, "qc", "qc_sheet.jpg")))

            # Broken scene: cropped text + blank canvas -> must FAIL (exit code 1)
            bad_dir = os.path.join(td, "bad_scene")
            os.makedirs(bad_dir, exist_ok=True)
            with open(os.path.join(bad_dir, "index.html"), "w", encoding="utf-8") as fp:
                fp.write(
                    """<!doctype html><html><body style="margin:0;background:#000;">
                    <script>
                      window.DUR = 2.0;
                      window.render = function(t) {};
                      window.TEXTS = function(t) {
                        return [{ id: 'bad', text: 'Clipped', x0: 290, y0: 10, x1: 360, y1: 40 }];
                      };
                      window.READY = true;
                    </script></body></html>"""
                )
            p_bad = subprocess.run(
                [sys.executable, render_py, "qc", bad_dir, "--size", "320x240", "--samples", "3", "--cols", "3", "--tile-w", "160", "--gl", "none"],
                capture_output=True, text=True, timeout=60,
            )
            self.assertNotEqual(p_bad.returncode, 0, msg="expected QC gate to reject blank+cropped scene")
            with open(os.path.join(bad_dir, "qc", "qc_report.json"), encoding="utf-8") as fp:
                rep_bad = json.load(fp)
            self.assertEqual(rep_bad["status"], "FAIL")
            self.assertTrue(len(rep_bad["blank_frames"]) > 0)
            self.assertTrue(len(rep_bad["text_issues"]["cropped"]) > 0)

    def test_22_browse_directory_news_radar_and_footage_hunt(self):
        from pathlib import Path

        kit_dir = os.path.join(REPO, "lab", "kit")
        if kit_dir not in sys.path:
            sys.path.insert(0, kit_dir)
        import web_capture
        import research as mod_research

        # 1. Upgraded web_capture link/embed/project-page discovery + WordPress ?_=N dedup.
        sample_html = (
            '<html><head><meta property="og:video" content="https://lab.ethz.ch/demo.mp4?_=2"></head>'
            '<body>'
            '<video src="https://lab.ethz.ch/demo.mp4?_=3"></video>'
            '<video data-src="https://lab.ethz.ch/demo.mp4"></video>'
            '<iframe src="https://www.youtube.com/embed/9URnHWqpSHI?rel=0"></iframe>'
            '<a href="https://avero.ethz.ch/">Official AVERO Lab</a>'
            '<a href="https://facebook.com/sharer/sharer.php">Share</a>'
            '</body></html>'
        )
        ml = web_capture.extract_media_links(sample_html, base_url="https://news.example.com/story")
        self.assertEqual(ml["videos"], ["https://lab.ethz.ch/demo.mp4"])
        self.assertIn("https://www.youtube.com/watch?v=9URnHWqpSHI", ml["embeds"])
        self.assertIn("https://avero.ethz.ch/", ml["project_pages"])
        self.assertFalse(any("facebook.com" in u for u in ml["project_pages"]))

        txt_urls = web_capture.extract_urls_from_text(
            "Follow the team: https://avero.ethz.ch and watch https://youtu.be/9URnHWqpSHI or https://x.com/eth"
        )
        self.assertIn("https://avero.ethz.ch", txt_urls["project_pages"])
        self.assertIn("https://www.youtube.com/watch?v=9URnHWqpSHI", txt_urls["embeds"])

        # 2. Curated directory (`reva research sources`) works without an existing study.
        src_out = run_cli(
            REVA_PY, self.ws, "research", "sources",
            "--query", "inspection drone robotics", "--video-only", "--json",
            lab_dir=self.lab_dir,
        )
        recs = json.loads(src_out.stdout)
        self.assertTrue(len(recs) >= 3)
        ids = [r["id"] for r in recs]
        self.assertTrue(any(x in ids[:5] for x in ("eth-zurich-focus", "mit-robotics", "ieee-spectrum")))

        # 3. Offline RSS 2.0 + Atom feed parser & discover_news.
        rss_path = os.path.join(self.tmp.name, "mock_feed.xml")
        with open(rss_path, "w", encoding="utf-8") as fp:
            fp.write(
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<feed xmlns="http://www.w3.org/2005/Atom">'
                '<entry><title>AVERO Enclosed-Propeller Inspection Drone</title>'
                '<link rel="alternate" href="https://news.example.org/avero"/>'
                '<updated>2026-01-05T10:00:00Z</updated>'
                '<summary>Built at ETH Zurich. Project page: https://avero.ethz.ch/</summary>'
                '</entry></feed>'
            )
        rss_uri = Path(rss_path).resolve().as_uri()
        feed_items = mod_research.fetch_rss_feed(rss_uri, max_items=5)
        self.assertEqual(len(feed_items), 1)
        self.assertEqual(feed_items[0]["title"], "AVERO Enclosed-Propeller Inspection Drone")
        self.assertIn("https://avero.ethz.ch/", feed_items[0]["project_links"])

        # 4. Offline 2-hop footage hunt: local HTML page -> raw MP4 download + ffmpeg contact sheet.
        run_cli(REVA_PY, self.ws, "code", "scrape", "hunt-study", self.short_mp4, lab_dir=self.lab_dir)
        sdir = os.path.join(self.ws, "hunt-study")
        mp4_uri = Path(self.short_mp4).resolve().as_uri()
        proj_html = os.path.join(self.tmp.name, "mock_project_site.html")
        with open(proj_html, "w", encoding="utf-8") as fp:
            fp.write(
                f"<!doctype html><html><head><title>Mock Lab Demo</title></head>"
                f"<body><video src='{mp4_uri}'></video>"
                f"<iframe src='https://www.youtube.com/embed/9URnHWqpSHI'></iframe></body></html>"
            )
        proj_uri = Path(proj_html).resolve().as_uri()
        h_res = mod_research.hunt_primary_footage(
            sdir,
            query="",
            seed_urls=[proj_uri],
            max_yt=0,
            max_pages=1,
            download_mp4=1,
            download_yt=0,
            contact_sheets=True,
            lab_dir=self.lab_dir,
        )
        self.assertEqual(len(h_res["direct_videos"]), 1)
        self.assertIn("https://www.youtube.com/watch?v=9URnHWqpSHI", h_res["embedded_videos"])
        self.assertEqual(len(h_res["downloaded"]), 1)
        dl_asset = os.path.join(sdir, h_res["downloaded"][0]["local_asset"])
        self.assertTrue(os.path.isfile(dl_asset))
        sheet_rel = h_res["downloaded"][0]["contact_sheet"]
        self.assertTrue(bool(sheet_rel))
        self.assertTrue(os.path.isfile(os.path.join(sdir, sheet_rel)))
        self.assertTrue(os.path.isfile(os.path.join(sdir, h_res["manifest_asset"])))


class TestThreeJsAssetsVault(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = os.path.join(self.tmp.name, "studies")
        self.lab_dir = os.path.join(self.tmp.name, "lab")
        os.makedirs(self.ws, exist_ok=True)
        os.makedirs(os.path.join(self.lab_dir, "assets", "models3d", "demo_box"), exist_ok=True)
        os.makedirs(os.path.join(self.lab_dir, "assets", "textures", "stone_floor"), exist_ok=True)
        os.makedirs(os.path.join(self.lab_dir, "assets", "hdri"), exist_ok=True)

        # Synthetic minimal valid glTF with node transform, bounds, and 1 animation clip
        gltf_doc = {
            "asset": {"version": "2.0", "generator": "REVA-Test"},
            "scene": 0,
            "scenes": [{"nodes": [0]}],
            "nodes": [{"name": "CrateLid", "mesh": 0, "scale": [2.0, 2.0, 2.0]}],
            "meshes": [{"name": "BoxMesh", "primitives": [{"attributes": {"POSITION": 0}, "indices": 1, "mode": 4}]}],
            "accessors": [
                {"count": 8, "type": "VEC3", "min": [-0.5, 0.0, -0.25], "max": [0.5, 1.0, 0.25]},
                {"count": 36, "type": "SCALAR"},
            ],
            "materials": [{"name": "Wood", "alphaMode": "MASK"}],
            "animations": [{"name": "OpenLid"}],
        }
        with open(os.path.join(self.lab_dir, "assets", "models3d", "demo_box", "demo_box.gltf"), "w", encoding="utf-8") as fp:
            json.dump(gltf_doc, fp)

        # Synthetic minimal valid GLB binary
        import struct
        raw_json = json.dumps(gltf_doc).encode("utf-8")
        pad = (4 - (len(raw_json) % 4)) % 4
        raw_json += b" " * pad
        glb_bytes = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(raw_json)) + struct.pack("<II", len(raw_json), 0x4E4F534A) + raw_json
        with open(os.path.join(self.lab_dir, "assets", "models3d", "mini_robot.glb"), "wb") as fp:
            fp.write(glb_bytes)

        # Synthetic PBR texture maps + HDRI
        for fn in ("diffuse.jpg", "nor_gl.jpg", "rough.jpg"):
            with open(os.path.join(self.lab_dir, "assets", "textures", "stone_floor", fn), "wb") as fp:
                fp.write(b"\xff\xd8\xff\xd9")
        with open(os.path.join(self.lab_dir, "assets", "hdri", "studio_sky_1k.hdr"), "wb") as fp:
            fp.write(b"#?RADIANCE\n\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_scan_list_search_inspect_stage_offline(self):
        # 1. Scan & build catalog.json
        r_scan = run_cli(REVA_PY, self.ws, "assets", "scan", "--json", lab_dir=self.lab_dir)
        cat = json.loads(r_scan.stdout)
        self.assertEqual(cat["schema"], "reva-threejs-assets")
        ids = {a["id"]: a for a in cat["assets"]}
        self.assertIn("demo_box", ids)
        self.assertIn("mini_robot", ids)
        self.assertIn("stone_floor", ids)
        self.assertIn("studio_sky_1k", ids)

        # Verify pure-Python glTF + GLB bounds & animation extraction (scale=2 applied)
        box_meta = ids["demo_box"]["gltf"]
        self.assertEqual(box_meta["size_m"], [2.0, 2.0, 1.0])
        self.assertEqual(box_meta["triangles"], 12)
        self.assertEqual(box_meta["animations"], ["OpenLid"])
        self.assertEqual(box_meta["alpha_modes"], ["MASK"])
        self.assertEqual(ids["mini_robot"]["gltf"]["format"], "glb")
        self.assertEqual(ids["mini_robot"]["gltf"]["size_m"], [2.0, 2.0, 1.0])

        # Verify PBR map slot resolution
        self.assertIn("map", ids["stone_floor"]["maps"])
        self.assertIn("normalMap", ids["stone_floor"]["maps"])
        self.assertIn("roughnessMap", ids["stone_floor"]["maps"])

        # 2. Local search via unified `reva assets search` (matches both by ID and by glTF node name)
        r_sr = run_cli(REVA_PY, self.ws, "assets", "search", "demo_box", "--provider", "local", "--json", lab_dir=self.lab_dir)
        sr = json.loads(r_sr.stdout)
        self.assertEqual(sr["count"], 1)
        self.assertEqual(sr["results"][0]["provider_id"], "demo_box")

        r_node = run_cli(REVA_PY, self.ws, "assets", "search", "CrateLid", "--provider", "local", "--json", lab_dir=self.lab_dir)
        sr_node = json.loads(r_node.stdout)
        self.assertEqual(sr_node["count"], 2)

        # 3. Inspect outputs Three.js snippet with playClip
        r_in = run_cli(REVA_PY, self.ws, "assets", "inspect", "demo_box", lab_dir=self.lab_dir)
        self.assertIn("assets.loadModel", r_in.stdout)
        self.assertIn('playClip(obj, "OpenLid")', r_in.stdout)

        # 4. Stage copies asset cleanly to standalone target folder
        stage_dir = os.path.join(self.tmp.name, "scene_bundle", "assets")
        run_cli(REVA_PY, self.ws, "assets", "stage", "demo_box", "--to", stage_dir, lab_dir=self.lab_dir)
        self.assertTrue(os.path.isfile(os.path.join(stage_dir, "models3d", "demo_box", "demo_box.gltf")))


class TestGitHubVideoSkillsRadar(unittest.TestCase):
    def test_catalog_schema_and_radar_cli(self):
        real_lab = os.path.join(REPO, "lab")
        r_all = run_cli(REVA_PY, REPO, "lab", "radar", "--json", lab_dir=real_lab)
        items = json.loads(r_all.stdout)
        self.assertGreaterEqual(len(items), 60)
        dims = {x["dimension"] for x in items}
        self.assertEqual(dims, {"2d", "3d", "hybrid"})

        # Verify 2D vs 3D filtering and keyword ranking
        r_2d = run_cli(REVA_PY, REPO, "lab", "radar", "--dim", "2d", "--json", lab_dir=real_lab)
        items_2d = json.loads(r_2d.stdout)
        self.assertTrue(all(x["dimension"] == "2d" for x in items_2d))
        self.assertGreaterEqual(len(items_2d), 20)

        r_cut = run_cli(REVA_PY, REPO, "lab", "radar", "cutaway", "--json", lab_dir=real_lab)
        cut_ids = [x["id"] for x in json.loads(r_cut.stdout)]
        self.assertEqual(cut_ids[0], "three-bvh-csg")

        r_show = run_cli(REVA_PY, REPO, "lab", "radar", "--show", "lemo-opuscar", lab_dir=real_lab)
        self.assertIn("lemomo-ai/lemo-opuscar", r_show.stdout)

        r_laws = run_cli(REVA_PY, REPO, "lab", "radar", "--laws", "--json", lab_dir=real_lab)
        laws = json.loads(r_laws.stdout)
        self.assertIn("anti_slop_2d", laws)
        self.assertIn("anti_slop_3d", laws)


if __name__ == "__main__":
    unittest.main()
