# Official Google Gemini 3.8 TTS Reference Guide

> **Source:** Official Google Gemini API Documentation (`v1beta` — GA Sep 22, 2026; Voice Remixing added Nov 4, 2026).
> Official URLs:
> - Text-to-Speech Guide: https://ai.google.dev/gemini-api/docs/speech-generation
> - Voice Design: https://ai.google.dev/gemini-api/docs/voice-design
> - Voice Remixing: https://ai.google.dev/gemini-api/docs/voice-remixing
> - Voice Replication: https://ai.google.dev/gemini-api/docs/voice-replication
> - Gemini 3.8 Flash TTS Model Page: https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash-tts

---

## 1. Supported Models (`v1beta`)

| Model | Code | Single Speaker | Multi-Speaker | Voice Design | Voice Replication | Voice Remixing | Best For |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Gemini 3.8 Flash TTS** | `gemini-3.8-flash-tts` | Yes | Yes | Yes | Yes | Yes | Studio-grade creative narration, nuanced acting, regional dialects, heavy vocal-burst tags, overlapping dialogue, long-form stability |
| **Gemini 3.8 Flash-Lite TTS** | `gemini-3.8-flash-lite-tts` | Yes | Yes | Yes | Yes | Yes | Fast, cost-efficient high-volume production, read-aloud, voice agent cascades |

* **Auto Language Detection:** Supports **130+ languages** automatically from the input transcript (including `id-ID` Indonesian and `en-US` English).
* **Default Audio Output (Unary):** Complete **24 kHz, 16-bit mono WAV (`audio/wav`)** with RIFF header. Optional `response_format.mime_type`: `"audio/l16"`, `"audio/mulaw"`, `"audio/alaw"`.

---

## 2. Core Prompting Architecture (Verbatim Transcript vs. Metadata)

Gemini 3.8 TTS treats the `text` field **strictly as a verbatim transcript**. Split instructions by scope so stage directions are never spoken aloud:

| Scope | Where to Place | Examples |
| :--- | :--- | :--- |
| **Sustained turn-level delivery** (emotion, prosody, pitch, volume/proximity, overall pace) | `annotations[].speech_metadata.style` | `"whispered urgently"`, `"speaking rapidly"`, `"speaking slowly"`, `"out of breath"`, `"sarcastic"`, `"high pitch, cheerful and excited inflection"`, `"monotone and flat"` |
| **Point-in-time vocal events** (momentary human bursts, breaths, exact pauses) | Inline in `text` using angle brackets `<...>` | `"Wait... <short pause> did you hear that? <sigh>"`, `"<cough> Thank you all..."` |

* **Mid-dialogue/mid-story shifts:** Whenever emotion, pacing, or prosody shifts, **split into separate `content` turns** with distinct `speech_metadata.style` values inside the same API request.

---

## 3. Pacing, Pauses & Emphasis

### 3 Levels of Pacing Control
1. **Micro-hesitation (punctuation):** Commas `,`, dashes `--`, and ellipses `...` for natural conversational hesitation.
2. **Exact inline pause tags:** `<short pause>` and `<long pause>` at exact script positions.
3. **Macro turn-level pace:** `"style": "speaking rapidly"` or `"style": "speaking slowly"` in `speech_metadata`.

### Word-Level Stress (Emphasis)
Capitalize specific words (**ALL-CAPS**) in the transcript, combined with punctuation and vocal tags, to place natural vocal stress on key words:
```text
This is a VERY important point!
It was a VERY long day <sigh> ... nobody listens anymore.
```

---

## 4. Official Inline Vocal Tags (35+ Point-in-Time Tags)

Always use **angle brackets (`<...>`)** and **English tag names**—even when the transcript is Indonesian or another non-English language. Stick strictly to human vocalizations (never non-vocal SFX like `<applause>` or `<thud>`).

* **Pauses & Breaths:** `<short pause>`, `<long pause>`, `<breath>`, `<heavy breath>`, `<exhales>`, `<pant>`, `<yawn>`
* **Laughter & Amusement:** `<chuckle>` / `<chuckles>`, `<laugh>` / `<laughter>`, `<giggle>`, `<snicker>`, `<cackle>`
* **Shock, Tension & Effort:** `<gasp>`, `<sigh>` / `<sighs>`, `<groan>`, `<grunt>`, `<phew>`, `<pff>`, `<tsk>`, `<argh>`, `<grr>`, `<growl>`, `<hiss>`
* **High Emotion:** `<cry>`, `<sob>`, `<whimper>`, `<cheer>`, `<scream>`, `<shout>`, `<shriek>`
* **Vocal Textures:** `<cough>`, `<throat-clearing>`, `<sneeze>`, `<snort>`, `<whispers>` / `<whispering>` *(use inline only for momentary whispers; put sustained whispering in `speech_metadata.style`)*

---

## 5. Backchannels & Overlapping Speech (`|...|`)

In multi-speaker requests, wrap brief listener reactions inside pipe characters (`|reaction|`) within the active speaker's turn:

* **Short backchannel:** `"So the launch is Thursday |oh hmm| Are we actually ready?"`
* **Interleaved / simultaneous speech** (best on `gemini-3.8-flash-tts`):
  `"one. two. three. |happy| happy |birthday| birthday!"`

---

## 6. Consistency & Anti-Drift Rules (Official)

1. **Design personas upfront in Voice Design instead of long style blocks:** Long `"Audio Profile"` paragraphs and multi-bullet `"Director's Notes"` carried over from earlier models are the **#1 cause of voice drift**.
2. **Omit meta-instructions:** Do **not** include instructions like `"do not switch speaker identity"` or `"keep the same clear voice"`—extra prompt text increases drift. Let the voice reference anchor identity and keep `style` short and focused on the current turn's acting.
3. **Never change immutable speaker traits in `style`:** Do not try to change age, gender, or permanent accent via `style`. Pick an appropriate voice from the **150+ Extended Voice Library** or create one with **Voice Design** / **Voice Remixing** (`POST /v1beta/voices` → returns persistent `voice_...` ID).

---

## 7. REST API Schema (`POST /v1beta/interactions`)

### Multi-Speaker Request
```json
{
  "model": "gemini-3.8-flash-tts",
  "input": [{
    "type": "user_input",
    "content": [
      {
        "type": "text",
        "text": "Wait... <short pause> look under that fallen log!",
        "annotations": [{
          "type": "speech_metadata",
          "speaker": "Dr. Anya",
          "style": "whispered urgently"
        }]
      },
      {
        "type": "text",
        "text": "<gasp> No way! <laugh> We found it!",
        "annotations": [{
          "type": "speech_metadata",
          "speaker": "Liam",
          "style": "warm and enthusiastic"
        }]
      }
    ]
  }],
  "response_format": { "type": "audio" },
  "generation_config": {
    "speech_config": {
      "speakers": [
        { "speaker": "Dr. Anya", "voice": "Kore" },
        { "speaker": "Liam", "voice": "Puck" }
      ]
    }
  }
}
```

### Single-Speaker `speech_config` Form
For single-speaker generation, `speech_config` is an array (`[{"voice": "Sadaltager"}]`) and `speaker` is omitted from `speech_metadata`.
