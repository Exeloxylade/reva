---
name: reva-tts
description: "Expressive 1-Shot Multi-Voice & Story-Driven TTS Directing Skill for REVA built on Gemini 3.8 Flash TTS (v1beta/interactions) + local ffmpeg post-production. Use whenever generating narration, multi-speaker dialogues (1 to 5+ voices in 1 RPM), Indonesian or English storytelling voiceovers, dynamic pacing/intonation shifts, or cinema-grade audio mastering without wasting API requests."
---

# REVA TTS — Expressive 1-Shot Multi-Voice Directing (`gemini-3.8-flash-tts`)

This skill gives REVA a **studio-grade, RPM-efficient TTS workflow** powered by **Gemini 3.8 Flash TTS** (`POST /v1beta/interactions`) and local `ffmpeg` slicing/mastering.

**Core principle:** *Generate the entire narrative or multi-speaker drama in **ONE single API call (1 RPM)** with beat-level `speech_metadata.style` turns, then slice, tighten, mix SFX, and master locally at **0 RPM**.*

**Directory & References:**
- **Reusable 1-Shot CLI Runner:** [`lab/kit/reva_tts.js`](../../lab/kit/reva_tts.js) (auto-uses Automated Lunch Free's multi-key Electron store OR `GEMINI_API_KEY` env var)
- **Official Google Gemini 3.8 TTS Reference:** [`references/gemini-3.8-tts-official.md`](references/gemini-3.8-tts-official.md) (verbatim API schema, 35+ vocal tags, Voice Design / Remixing / Replication, official anti-drift rules)
- **Proven 5-Speaker Indonesian Template:** [`examples/id-5speaker-script.json`](examples/id-5speaker-script.json)

---

## 1. Quickstart — How to Call `reva_tts.js`

### Option A: Using Automated Lunch Free's Configured Keys (Recommended — Zero Key Pasting)
```powershell
& "C:\Users\Ahmad\OneDrive\Documents\A AGENTIC AI WORKS\Agentic AI\Automated Lunch Free\node_modules\.bin\electron.cmd" `
  "lab\kit\reva_tts.js" "path\to\script.json" "path\to\out.wav"
```
*Automatically rotates across all configured keys (`geminiKey` + `ttsExtraKeys`) if a key hits HTTP `429`.*

### Option B: Plain Node with Environment Variable
```powershell
$env:GEMINI_API_KEY = "..."
node lab\kit\reva_tts.js path\to\script.json path\to\out.wav
```

### Dry-Run Validation (0 RPM — Check Payload Before Spending a Request)
```powershell
node lab\kit\reva_tts.js path\to\script.json path\to\out.wav --dry-run
```

---

## 2. The 6 Golden Production Rules (Field-Tested in REVA)

These rules combine the [official Gemini 3.8 TTS spec](references/gemini-3.8-tts-official.md) with REVA's live Indonesian 2-speaker, 3-speaker, and 5-speaker (2m 35s) field tests:

1. **Strict RPM Hygiene — Always 1-Shot First:**
   * Pack an entire 1–3 minute narration or **up to 5+ speakers** into **1 single `v1beta/interactions` request (1 RPM)**.
   * Never spend separate API calls per sentence. If you need tighter pauses, re-timed beats, or SFX overlays, **slice and mix the single WAV locally with `ffmpeg` (0 RPM)**.
2. **Never Stamp Flat WPM Boilerplate:**
   * **DON'T:** Repeat `"Engaging storyteller, unhurried 145 WPM pace"` or `"keep the same clear voice"` on every turn—it flattens pacing contrast and increases voice drift.
   * **DO:** Keep each turn's `speech_metadata.style` **short and high-contrast** (4–10 words describing *this beat's* pace, energy, and emotion).
3. **3-Layer Pacing + ALL-CAPS Word Stress:**
   * **Micro:** Use `...` and `--` for conversational hesitation.
   * **Exact beats:** Use `<short pause>` (~0.4s) and `<long pause>` (~1.0s).
   * **Macro:** Shift turn-level speed in `style` (`"speaking briskly"` / `"speaking rapidly"` vs. `"speaking slowly and deliberately"`).
   * **Stress:** Put key words in **ALL-CAPS** (`"Ini BUKAN glitch"`, `"satu keputusan KECIL"`).
4. **Always Use English Inline Vocal Tags (Even for Indonesian!):**
   * Point-in-time vocal tags (`<breath>`, `<sigh>`, `<chuckle>`, `<laugh>`, `<phew>`, `<pff>`, `<throat-clearing>`, `<gasp>`) MUST be written in English inside `<...>` brackets.
   * *Explainer tip:* `<gasp>` stretches dramatically (~1.5s)—great for horror/drama, but for snappy YouTube explainers skip `<gasp>` and use `ALL-CAPS` + `!`.
5. **Whisper-Reset Rule (Prevents Whisper Inertia):**
   * Once a speaker whispers in one turn, they tend to stay breathy/hushed on their next turn unless explicitly reset.
   * Always add **`"loud full voice, projecting clearly, no whispering"`** on their next full-voice beat to trigger a clean +7–10 dB dynamic jump.
6. **Male Whisper Gender-Lock Rule:**
   * Pure `"whispered"` removes vocal-cord fundamental pitch, which can make a younger male voice (`Puck`) briefly sound female-leaning next to a female speaker (`Kore`).
   * For quiet male tension next to a female character, use **`"low-pitched hushed male undertone, speaking softly"`** instead of pure `"whispered"`.

---

## 3. Ready-to-Use Beat Archetype Library (`speech_metadata.style`)

Use these proven, concise turn styles to shape pacing, dynamics, and story-driven intonation:

| Story Beat | Recommended `style` | Expected Dynamic / Pacing |
| :--- | :--- | :--- |
| **Cold-Open Hook** | `"curious, energetic storytelling hook, speaking briskly"` | Fast, bright, `-18 dBFS` |
| **Calm Exposition** | `"warm, calm documentary narrator, speaking slowly and deliberately"` | Unhurried, grounded, `-20 to -22 dBFS` |
| **Hushed Tension (Female)** | `"whispered urgently, tense and hushed"` | Intimate whisper, `-27 to -29 dBFS` |
| **Hushed Tension (Male)** | `"low-pitched hushed male undertone, speaking softly and nervously"` | Low-register tension, identity locked |
| **Building Suspense** | `"tense, speaking rapidly with building suspense"` | Accelerating tempo, tight pauses |
| **Shocked / Loud Reveal** | `"loud full voice, shocked and animated, projecting clearly, no whispering"` | +7–10 dB projection snap, `-16 to -19 dBFS` |
| **Firm / Analytical** | `"firm, sharp, serious and analytical"` | Crisp consonants, authoritative |
| **Breezy / Comic Relief** | `"bright, breezy, slightly amused casual tone"` | Light pitch lift, playful cadence |
| **Emotional Confession** | `"quiet, tired, emotional vulnerability, speaking slowly"` | Soft, intimate, `-25 dBFS` |
| **Wry / Warm Payoff** | `"warm, wry deadpan humor, unhurried reflective cadence"` | Warm downward resolution |

---

## 4. Proven Cast Presets (High Vocal Contrast)

When casting 2 to 5 speakers in 1 shot, pick voices with **maximally separated timbre and gender**:

| Role | Voice ID | Vocal Profile |
| :--- | :--- | :--- |
| **Documentary Narrator** | `Sadaltager` | Warm, deep, knowledgeable male (rock-solid across 2.5+ min) |
| **Young Reactive Male** | `Puck` | Lively, upbeat, expressive younger male |
| **Firm / Analytical Female** | `Kore` | Crisp, firm, clear female lead |
| **Bright / Casual Female** | `Aoede` | Breezy, warm, playful younger female |
| **Older Boss / Authority** | `Algenib` | Gravelly, deep, mature older male |
| **Dark Dramatic Storyteller** | `en-us-zali` | Dark fantasy / thriller tone (Voice Library) |
| **Adventure Storyteller** | `en-us-enzo` | Energetic narrative host (Voice Library) |

*Want a permanent custom channel voice?* Use Gemini's **Voice Design** or **Voice Remixing** (`POST /v1beta/voices`) to create a saved `voice_...` ID and pass it as `"voice": "voice_..."` in `speakers`.

---

## 5. Local Acoustic QC & Mastering (`0 RPM`)

After generating a master WAV, always **listen directly** (`read_file` on the `.wav`) AND run quick acoustic verification:

### Check Loudness (LUFS / LRA) & Pause Slice Points
```powershell
ffmpeg -i out.wav -af "ebur128=framelog=quiet" -f null -
ffmpeg -i out.wav -af "silencedetect=noise=-38dB:d=0.25" -f null -
```
* **Healthy expressive target:** `LRA` (Loudness Range) between **`6.0` and `10.0 LU`** (flat robotic TTS sits at `2–3 LU`).

### YouTube-Ready Dynamic-Preserving Master (`-14 LUFS`, 0 RPM)
```powershell
ffmpeg -y -i out.wav -af "highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9" -ar 48000 out_master.wav
```
*Setting `LRA=9` preserves the whisper-to-shout cinema dynamics instead of squashing them flat.*
