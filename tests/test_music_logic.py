"""Regression tests for REVA stickman-finance-2d multi-mood CC0 music logic."""
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "lab" / "kit"
WP_KIT = ROOT / "studio" / "styles" / "2d" / "weird-protocol-finance-channel" / "kit"
if str(KIT) not in sys.path:
    sys.path.insert(0, str(KIT))
if str(WP_KIT) not in sys.path:
    sys.path.insert(0, str(WP_KIT))

import reva_music  # noqa: E402
import scee_publish_kit  # noqa: E402


def _write_tone_wav(path: Path, dur_sec: float = 4.0, freq: float = 220.0, amp: float = 0.25, sr: int = 48000):
    t = np.arange(int(dur_sec * sr), dtype=np.float32) / float(sr)
    sig = (amp * np.sin(2.0 * math.pi * freq * t)).astype(np.float32)
    stereo = np.stack([sig, sig], axis=1)
    pcm = (np.clip(stereo, -0.999, 0.999) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


class TestStickmanMusicLogic(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg required to test mp3 music decoding")
    def test_multi_mood_mp3_and_wav_with_hard_silence_drop_and_outro_bloom(self):
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "demo-long"
            aud = proj / "audio"
            mdir = aud / "music"
            mdir.mkdir(parents=True)

            # Bed 1: quiet WAV (amp 0.05) -> tests active RMS normalization
            bed1 = mdir / "caper_bed.wav"
            _write_tone_wav(bed1, dur_sec=4.0, freq=260.0, amp=0.05)

            # Bed 2: louder MP3 (amp 0.55) -> tests ffmpeg MP3 decode + RMS normalization
            bed2_wav = mdir / "_tmp_piano.wav"
            bed2_mp3 = mdir / "finale_piano.mp3"
            _write_tone_wav(bed2_wav, dur_sec=4.0, freq=180.0, amp=0.55)
            subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-v", "error", "-i", str(bed2_wav), "-b:a", "128k", str(bed2_mp3)],
                check=True,
            )
            bed2_wav.unlink()

            cues_path = aud / "master_music_cues.json"
            cues_path.write_text(json.dumps({
                "dur": 12.0,
                "tracks": {
                    "caper_bed": {"title": "Sneaky Pizzicato", "license": "CC0"},
                    "finale_piano": {"title": "Quiet Solo Piano", "creator": "Jane Doe", "license": "CC-BY 4.0"},
                },
                "cues": [
                    {"bed": "caper_bed", "start": 0.0, "end": 7.0, "db": -31.0, "fade_in": 0.15, "fade_out": 0.2},
                    {"bed": "finale_piano", "start": 7.0, "end": 12.0, "db": -28.0, "fade_in": 0.2, "fade_out": 0.2},
                ],
                "silence_drops": [
                    {"start": 3.0, "end": 4.2, "fade_out": 0.04, "fade_in": 0.12, "note": "Hard comedy punchline drop"}
                ],
                "outro_bloom": {"start": 10.0, "mult": 1.38, "fade_out": 0.4},
            }, indent=2), encoding="utf-8")

            out_wav = aud / "master_music.wav"
            res = reva_music.render_cues(str(cues_path), str(out_wav), dur_override=12.0)
            self.assertEqual(res["silence_drops"], 1)
            self.assertEqual(len(res["unique_beds"]), 2)
            self.assertTrue(out_wav.is_file())

            arr = reva_music.load_audio_stereo_48k(out_wav)
            sr = reva_music.SR
            # 1) Hard total silence drop (3.05..4.15s) MUST be pure 0.0
            drop_peak = float(np.max(np.abs(arr[int(3.05 * sr):int(4.15 * sr)])))
            self.assertLess(drop_peak, 1e-4, f"Expected hard total silence during drop, got peak={drop_peak}")

            # 2) Finale (-28 dB) MUST be noticeably louder (~+3 dB) than caper (-31 dB), despite opposing raw amps
            rms_caper = float(np.sqrt(np.mean(arr[int(1.0 * sr):int(2.5 * sr)] ** 2)))
            rms_finale = float(np.sqrt(np.mean(arr[int(7.6 * sr):int(9.4 * sr)] ** 2)))
            diff_db = 20.0 * math.log10(max(rms_finale, 1e-7) / max(rms_caper, 1e-7))
            self.assertAlmostEqual(diff_db, 3.0, delta=0.8)

            # 3) Outro bloom (10.8..11.4s) should swell above pre-bloom finale (8.0..9.2s)
            rms_bloom = float(np.sqrt(np.mean(arr[int(10.8 * sr):int(11.4 * sr)] ** 2)))
            self.assertGreater(rms_bloom, rms_finale * 1.12)

            # 4) Publish kit credits handle both CC0 and CC-BY cleanly
            credits = scee_publish_kit.collect_music_credits(proj)
            self.assertEqual(len(credits), 2)
            self.assertIn("CC0", credits[0])
            self.assertNotIn("VERIFY", credits[0])
            self.assertIn("Jane Doe", credits[1])
            self.assertIn("CC-BY 4.0", credits[1])


if __name__ == "__main__":
    unittest.main()
