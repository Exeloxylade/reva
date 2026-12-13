# Weird Protocol Finance Channel — Reusable Tooling Kit (`kit/`)

This kit sits directly under `studio/styles/2d/weird-protocol-finance-channel/kit/` and powers **both 9:16 Shorts and 16:9 Long-Form** episodes.

> **Creativity Rule ("Kit = Floor, Never Ceiling"):** Use `scee_draw.js` to skip repetitive boilerplate — **never** let it replace inventing fresh topic-specific hand-drawn visual metaphors, custom props, and skits in every new video!

---

## 1. Style Kit Files (`studio/styles/2d/weird-protocol-finance-channel/kit/`)

| File | Role | Usage |
|---|---|---|
| `scee_new.py` | Project scaffolder (Short & Long) | `python studio/styles/2d/weird-protocol-finance-channel/kit/scee_new.py <slug> --format short\|long [--title "..."] [--force]` |
| `scee_draw.js` | Resolution-aware 2D Canvas drawing kit (`window.SCEE`) | Copy into `projects/<slug>/shared/scee_draw.js`; exports `SCEE.loadImages(map)` and `SCEE.create(canvas, opts)` -> `{clamp, lerp, inv, easeOut, easeBack, easeInOut, rand, jitter, setTime, clearWhite, drawSprite, sketchRect, sketchLine, drawSpeechBubble, drawCashBill, drawGpuChip, drawSketchedPaper, drawCasualDesk, drawRedMarkerX, drawHandStory, drawRawFiling, popEntrance, drawCurvedArrow, drawRubberStamp, drawMagnifier, drawHandBarChart, drawHandLineChart, drawTalkingWeirdo, drawPeekWeirdo, lastText}` |
| `scee_publish_kit.py` | Hook-aligned YouTube Upload Kit generator | `python studio/styles/2d/weird-protocol-finance-channel/kit/scee_publish_kit.py projects/<slug> --format short\|long` -> writes `out/upload_kit.md` anchored to opening hook + whole video payoff + locked `#FFFFFF` thumbnail spec |
| `short_starter.html` | Approved `1080×1920` Short starter (pure `#FFFFFF` canvas) | Copied to `ch1.html` by `scee_new.py --format short` |
| `long_starter.html` | `1920×1080` **Original 1st (`v4`) & 2nd (`EP1`) HTML/CSS/SVG 6-Channel Fusion starter** (`fusion_style.css` + `weird_protocol_kit.js`) | Copied to `fusion_starter.html` by `scee_new.py --format long` (`scee_draw.js` stays optional for Shorts or embedded `<canvas>` skits) |

---

## 2. Shared Studio Tools (`lab/kit/`)

| Tool | Role | Key Commands |
|---|---|---|
| `lab/kit/sfx_vault_bake.py` | Re-bake `scee-pro-v1` EQ across all 49 ear-approved deduped SFX WAVs (`21` core foley + `28` meme SFX; preserves raw originals in `sfx_vault/raw/` and full natural tails on all meme & comedy clips; procedural SFX via `reva_sfx.py` or custom synthesis also allowed whenever needed) | `python lab/kit/sfx_vault_bake.py` |
| `lab/kit/sfx_review_board.html` | Interactive 1-click / keyboard SFX audition & Good/Bad review board (`G`/`B`/`Space`/`T` Baked vs Raw) | Open in browser (`lab/kit/sfx_review_board.html`) |
| `lab/kit/wp_whisper.py` | Local Whisper word aligner with optional ground-truth `--script` forced alignment | `python lab/kit/wp_whisper.py <vo.wav> --script <script.txt\|.json> --out <words.json>` |
| `lab/kit/wp_audio_qc.py` | Gate 2 narration natural `1.00×` stability & voice dynamics QC (`--format long` PASS `130–185 WPM`, sweet spot `138–175`; `--format short` PASS `138–200 WPM`, sweet spot `150–195`; auto-blocks `TIME_STRETCHED_VO` `atempo` changes; accepts `-20%..+25%` runtime variance) | **Long:** `python lab/kit/wp_audio_qc.py <vo.wav> --format long --words <words.json>`<br>**Short:** `python lab/kit/wp_audio_qc.py <vo.wav> --format short --words <words.json>` |
| `lab/kit/reva_music.py` | Multi-mood CC0 / Public Domain documentary music scorer (`stickman-finance-2d` logic: decodes `.mp3/.wav/.ogg/.flac/.m4a` from `audio/music/` or `music_vault/`, RMS-normalizes to `-20 dBFS`, renders act cues with `db`, hard `silence_drops`, and `outro_bloom`) | `python lab/kit/reva_music.py render projects/<slug>/audio/master_music_cues.json --out projects/<slug>/audio/master_music.wav --dur <sec>` |
| `lab/kit/wp_master_mix.py` | Shared continuous Long + Short master audio mixer (Long: `stickman-finance-2d` multi-mood CC0 score calibrated at `--music-rel-db -12.5` + `-4.2 dB` speech ducking + `-20 dB` SFX; Short: `--no-music` + `-25 dB` SFX; `-18.5 LUFS` broadcast pass + optional `--preview-mp3`) | **Long:** `python lab/kit/wp_master_mix.py projects/<slug> --chapters 1,2,3,4,5,6 --preview-mp3 --out audio/master_mix.wav`<br>**Short (no music):** `python lab/kit/wp_master_mix.py projects/<slug> --chapters 1 --vo audio/master_vo.wav --no-music --sfx-rel-db -25 --out audio/master_mix.wav` |
| `lab/kit/reva_render.py` | Headless Chromium CDP QC contact sheets & `1080p @ 24fps` high-quality `h264_amf` rendering | **Short QC:** `python lab/kit/reva_render.py qc projects/<slug>/ch1.html --size 1080x1920 --gl none`<br>**Long QC:** `python lab/kit/reva_render.py qc projects/<slug>/ch1.html --size 1920x1080 --gl none` |
| `lab/kit/wp_new_episode.py` | Underlying 6-channel Long-form scaffolder invoked by `scee_new.py --format long` | `python lab/kit/wp_new_episode.py <slug> --chapters 6 --title "..."` |
| `lab/kit/wp_stitch.py` | Frame-exact video chapter concat + master audio mux (auto portrait 9:16 vs. landscape 16:9 montage/freeze detection + `--parallel N` Long chapter rendering) | **Short:** `python lab/kit/wp_stitch.py projects/<slug> --chapters 1 --format short --render --master-audio audio/master_mix.wav --out out/<slug>_short.mp4`<br>**Long:** `python lab/kit/wp_stitch.py projects/<slug> --chapters 1,2,3,4,5,6 --format long --render --parallel 2 --master-audio audio/master_mix.wav --out out/<slug>_master.mp4` |
| `lab/kit/wp_backup.py` | Pinned checkpoint save & Back Button rollback | `python lab/kit/wp_backup.py save "<label>" --pin --project projects/<slug>` |
| `lab/kit/reva_tts.js` | Gemini 3.8 Flash TTS (Clear 2 `voice_ku4zdthyaei6`, Key #1) | See `skills/reva-tts/SKILL.md` |
