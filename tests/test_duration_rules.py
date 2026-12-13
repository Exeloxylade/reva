"""Regression tests for REVA natural 1.00x duration & speech-stability rules."""
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "lab" / "kit"
if str(KIT) not in sys.path:
    sys.path.insert(0, str(KIT))

import reva_brief  # noqa: E402
import reva_script_lint  # noqa: E402


def _write_speech_like_wav(path: Path, dur_sec: float = 60.0, sr: int = 24000, extra_dead_air: float = 0.0):
    """Synthesize deterministic voiced bursts + natural breathers with healthy LRA (>= 5 LU)."""
    frames = bytearray()
    total_speech = dur_sec
    t = 0.0
    cycle = 0
    while t < total_speech:
        # Alternate louder emphatic phrases and quieter conversational phrases for expressive LRA
        phrase_dur = 2.6
        gap_dur = 0.40
        amp = 0.42 if (cycle % 2 == 0) else 0.14
        freq = 165.0 if (cycle % 2 == 0) else 142.0
        n_voice = int(min(phrase_dur, total_speech - t) * sr)
        for i in range(n_voice):
            # Syllabic amplitude modulation (~4 Hz)
            env = 0.5 + 0.5 * math.sin(2.0 * math.pi * 4.0 * (i / sr))
            val = amp * env * math.sin(2.0 * math.pi * freq * (i / sr))
            s = max(-32767, min(32767, int(val * 32767)))
            frames.extend(struct.pack("<h", s))
        t += n_voice / sr
        n_gap = int(min(gap_dur, max(0.0, total_speech - t)) * sr)
        if n_gap > 0:
            frames.extend(b"\x00\x00" * n_gap)
            t += n_gap / sr
        cycle += 1
    if extra_dead_air > 0:
        frames.extend(b"\x00\x00" * int(extra_dead_air * sr))

    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(bytes(frames))


def _write_words(path: Path, count: int, dur_sec: float):
    # Vary spacing slightly across 30s halves so rolling_30s_wpm isn't dead flat
    words = []
    half = count // 2
    t = 0.2
    for i in range(count):
        step = ((dur_sec * 0.46) / max(1, half)) if i < half else ((dur_sec * 0.52) / max(1, count - half))
        words.append({"word": f"word{i}", "start": round(t, 3), "end": round(t + step * 0.7, 3)})
        t += step
    path.write_text(json.dumps({"words": words}), encoding="utf-8")


class TestDurationAndNaturalTempoRules(unittest.TestCase):
    def test_brief_persists_optional_target_and_preserves_existing(self):
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "ep"
            proj.mkdir()
            brief_path = reva_brief.prepare(proj, target_min=16.0)
            data = json.loads(brief_path.read_text(encoding="utf-8"))
            self.assertEqual(data["target_min"], 16.0)
            self.assertAlmostEqual(reva_script_lint.infer_target_sec(proj), 960.0, places=1)
            # Calling prepare() without target_min leaves existing brief untouched
            data["question"] = "Custom question"
            brief_path.write_text(json.dumps(data), encoding="utf-8")
            reva_brief.prepare(proj)
            self.assertEqual(json.loads(brief_path.read_text(encoding="utf-8")), data)

    def test_script_lint_estimates_duration_at_scripting_stage(self):
        # 150 words ~= 1.00 min at natural 1.00x Long planning baseline (150 WPM)
        sample_para = (
            "Look, Texas filed a real power grid report in December. "
            "Nobody read page four. They asked for double the state's electricity. "
            "There's no customer on paper for two thirds of those sites. "
            "Banks still lent the money anyway! "
        )
        text_on_target = "\n\n".join([sample_para] * 5)  # ~185 words -> ~1.23 min
        rep_ok = reva_script_lint.analyze_script(
            text_on_target, fmt="long", check_memory=False, target_min=1.2
        )
        self.assertIn("duration_estimate", rep_ok)
        self.assertEqual(rep_ok["duration_estimate"]["planning_wpm"], 150.0)
        self.assertNotIn("SCRIPT_DURATION_DRIFT", {i["code"] for i in rep_ok["issues"]})

        # Way off target (+100% / -60%) -> advisory WARN only, NEVER FAIL
        rep_drift = reva_script_lint.analyze_script(
            text_on_target, fmt="long", check_memory=False, target_min=3.0
        )
        codes = {i["code"]: i["severity"] for i in rep_drift["issues"]}
        self.assertEqual(codes.get("SCRIPT_DURATION_DRIFT"), "WARN")
        self.assertNotEqual(rep_drift["status"], "FAIL")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg required for audio QC test")
    def test_audio_qc_accepts_natural_144_wpm_and_slight_runtime_variance(self):
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "natural-ep"
            (proj / "audio").mkdir(parents=True)
            (proj / "qc").mkdir(parents=True)
            vo = proj / "audio" / "master_vo.wav"
            words = proj / "audio" / "master_words.json"
            out_json = proj / "qc" / "audio_qc.json"
            _write_speech_like_wav(vo, dur_sec=60.0)
            _write_words(words, count=144, dur_sec=60.0)  # 144.0 WPM natural Clear 2 pace

            # 14.3% shorter than scripted 70s estimate -> PASS (no SHRUNK_RUNTIME fail!)
            run_short = subprocess.run(
                [sys.executable, str(KIT / "wp_audio_qc.py"), str(vo),
                 "--format", "long", "--words", str(words),
                 "--target-sec", "70", "--out", str(out_json)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(run_short.returncode, 0, run_short.stdout + run_short.stderr)
            rep = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(rep["fails"], [])
            self.assertEqual(rep["runtime_variance"]["status"], "OK")

            # 20.0% longer than scripted 50s estimate -> PASS
            run_long = subprocess.run(
                [sys.executable, str(KIT / "wp_audio_qc.py"), str(vo),
                 "--format", "long", "--words", str(words),
                 "--target-sec", "50", "--out", str(out_json)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(run_long.returncode, 0, run_long.stdout + run_long.stderr)
            rep2 = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(rep2["fails"], [])
            self.assertEqual(rep2["runtime_variance"]["status"], "OK")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg required for tempo guard test")
    def test_audio_qc_blocks_atempo_and_allows_pure_silence_trim(self):
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "tempo-ep"
            aud = proj / "audio"
            qc = proj / "qc"
            aud.mkdir(parents=True)
            qc.mkdir(parents=True)
            raw_wav = aud / "master_vo_raw.wav"
            vo_wav = aud / "master_vo.wav"
            words = aud / "master_words.json"
            out_json = qc / "audio_qc.json"

            # Raw has 60s of speech + 3.0s trailing dead air; trimmed master keeps pure 1.00x speech
            _write_speech_like_wav(raw_wav, dur_sec=60.0, extra_dead_air=3.0)
            _write_speech_like_wav(vo_wav, dur_sec=60.0, extra_dead_air=0.0)
            _write_words(words, count=150, dur_sec=60.0)

            res_ok = subprocess.run(
                [sys.executable, str(KIT / "wp_audio_qc.py"), str(vo_wav),
                 "--format", "long", "--words", str(words), "--out", str(out_json)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(res_ok.returncode, 0, res_ok.stdout + res_ok.stderr)
            rep_ok = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(rep_ok["tempo_check"]["status"], "PASS")

            # Now artificially speed up with atempo=1.105 -> MUST FAIL TIME_STRETCHED_VO
            subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                 "-i", str(raw_wav), "-af", "atempo=1.105", "-ar", "48000", str(vo_wav)],
                check=True,
            )
            _write_words(words, count=150, dur_sec=57.0)
            res_fast = subprocess.run(
                [sys.executable, str(KIT / "wp_audio_qc.py"), str(vo_wav),
                 "--format", "long", "--words", str(words), "--out", str(out_json)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(res_fast.returncode, 2, res_fast.stdout + res_fast.stderr)
            rep_fast = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(rep_fast["tempo_check"]["status"], "FAIL")
            self.assertTrue(any(f.startswith("TIME_STRETCHED_VO") for f in rep_fast["fails"]))

            # Now artificially slow down with atempo=0.90 -> MUST FAIL TIME_STRETCHED_VO
            subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                 "-i", str(raw_wav), "-af", "atempo=0.90", "-ar", "48000", str(vo_wav)],
                check=True,
            )
            _write_words(words, count=150, dur_sec=70.0)
            res_slow = subprocess.run(
                [sys.executable, str(KIT / "wp_audio_qc.py"), str(vo_wav),
                 "--format", "long", "--words", str(words), "--out", str(out_json)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(res_slow.returncode, 2, res_slow.stdout + res_slow.stderr)
            rep_slow = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(rep_slow["tempo_check"]["status"], "FAIL")
            self.assertTrue(any(f.startswith("TIME_STRETCHED_VO") for f in rep_slow["fails"]))

    def test_script_lint_checks_tts_expression_and_long_pauses(self):
        # 500-word flat wall-of-text script (5 turns x 100 words, 0 long pauses, 1 narrow register)
        block = " ".join(["Look, the power grid filing showed huge debt numbers across Texas."] * 9)  # 99 words
        flat_turns = [{"chapter": 1, "style": "sharp investigative narrator", "text": block} for _ in range(5)]
        flat_text = "\n\n".join(t["text"] for t in flat_turns)
        rep_flat = reva_script_lint.analyze_script(flat_text, fmt="long", turns=flat_turns, check_memory=False)
        codes_flat = {i["code"] for i in rep_flat["issues"]}
        self.assertIn("TTS_LONG_TURNS", codes_flat)
        self.assertIn("TTS_NO_LONG_PAUSES", codes_flat)
        self.assertIn("TTS_NARROW_EXPRESSION", codes_flat)

        # Expressive multi-register script with shorter pivot turns and <long pause>
        styles = [
            "low-pitched hushed male undertone, leaning in conspiratorially, speaking softly",
            "loud full voice, shocked and animated, projecting clearly, no whispering",
            "dry deadpan British sarcasm, wry amused disbelief",
            "quiet, warm, reflective documentary weight",
        ]
        short_block = " ".join(["Look, the filing showed a strange gap."] * 5)  # 35 words
        rich_turns = [
            {"chapter": (i // 4) + 1, "style": styles[i % 4], "text": f"<long pause> {short_block} Turn {i}."}
            for i in range(14)
        ]
        rich_text = "\n\n".join(t["text"] for t in rich_turns)
        rep_rich = reva_script_lint.analyze_script(rich_text, fmt="long", turns=rich_turns, check_memory=False)
        codes_rich = {i["code"] for i in rep_rich["issues"]}
        self.assertNotIn("TTS_LONG_TURNS", codes_rich)
        self.assertNotIn("TTS_NO_LONG_PAUSES", codes_rich)
        self.assertNotIn("TTS_NARROW_EXPRESSION", codes_rich)
        self.assertEqual(len(rep_rich["tts_preflight"]["registers_used"]), 4)

    @unittest.skipUnless(shutil.which("node"), "node required for reva_tts.js dry-run")
    def test_reva_tts_by_chapter_dry_run_splits_chunks_with_pauses(self):
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "script.json"
            out_w = Path(td) / "out.wav"
            sp.write_text(json.dumps({
                "model": "gemini-3.8-flash-tts",
                "voice": "voice_ku4zdthyaei6",
                "turns": [
                    {"chapter": 1, "style": "low-pitched hushed male undertone", "text": "Look at page four."},
                    {"chapter": 1, "style": "loud full voice, shocked and animated", "text": "Zero customers!"},
                    {"chapter": 2, "style": "dry deadpan British sarcasm", "text": "<long pause> And the bank still paid.", "pause_after_sec": 2.2},
                    {"chapter": 2, "style": "quiet warm reflective weight", "text": "That changes everything."},
                ],
            }), encoding="utf-8")
            run = subprocess.run(
                ["node", str(KIT / "reva_tts.js"), str(sp), str(out_w),
                 "--by-chapter", "--chapter-pause", "1.8", "--skip-preflight", "--dry-run"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            parsed = json.loads(run.stdout)
            self.assertEqual(parsed["mode"], "by-chapter")
            self.assertEqual(len(parsed["chunks"]), 3)  # ch1 (pause 1.8), ch2_part (pause 2.2), ch2 (tail 0)
            self.assertAlmostEqual(parsed["chunks"][0]["pause_after_sec"], 1.8)
            self.assertAlmostEqual(parsed["chunks"][1]["pause_after_sec"], 2.2)


if __name__ == "__main__":
    unittest.main()
