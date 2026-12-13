# Weird Protocol — Style Reference & Asset Libraries

> **Part of approved style: Weird Protocol Finance Channel** (`../weird-protocol-finance-channel/`) — Long-form format.

> **TRIPLE-CONFIRM LOCK (`CONFIRM · CONFIRM · CONFIRM`):**
> Before modifying this approved channel style, the 6-channel blueprint (`master-econ-fusion`), cast sprites, locked YouTube branding, voice, or core `lab/kit/` scripts, ALWAYS ask the user **3 explicit confirmations** first (1. Confirm exact change vs. testing in a single episode, 2. Confirm backup checkpoint via `wp_backup.py save`, 3. Final Confirm to apply) — NEVER silently overwrite locked baseline files. *(Normal new episode/Short creation inside `projects/<slug>/` does not require triple-confirm.)*

## Visual North Star (6 Snitched Channels — Look Here First!)
Build every long-form video & Short directly from our proven **6-Channel Fusion reference** (`18` measured studies saved in `studies/` and synthesized in `studio/styles/2d/master-econ-fusion/`):
1. **Casual Finance** (`casual-finance-ai-bubble`, `casual-finance-safe-place`, `casual-finance-housing-crisis`) — Crisp `#FFFFFF` white receipts, live scrolling `.gov`/FRED/SEC pages, ghosted math, upside-down peek
2. **Primate Economics** (`primate-ai-bubble`, `primate-401k`, `primate-inflation`) — Naked-white physical comedy skits, 10× scale zoom-outs, deadpan extreme close-ups
3. **How Money Works** (`hmw-only-variable`, `hmw-jensen-huang`, `hmw-bullshit-jobs`) — Walnut + `#1E5E49` green cutting-mat desk, tilted receipts, jagged torn-paper DoF zooms, whip-pan & iris wipes
4. **Monkey Explains** (`monkey-ai-bankrupt`, `monkey-nvidia-china`, `monkey-ai-bubble-pop`) — Hyper-snappy `1.5–2.5s` visual comedy beat cuts & meme pacing
5. **TSCS** (`tscs-ai-encryption`, `tscs-stock-market`, `tscs-indonesia-crash`) — Falling dominoes, split-flap odometers, 3D `10×10` wealth cubes, crimson FRED curves, diagonal crimson slash wipes *(NO topographic contour-line backgrounds!)*
6. **ColdFusion** (`cf-volkswagen`, `cf-xbox`, `cf-apollo13`) — Obsidian `#0F1013` cinematic stakes, liquid-fill hero stats, horizontal crisis timelines, selective-focus gray-out, pull-quote breathers

### Golden Code References
- **Long-Form 16:9 Reference Master:** `projects/fed-rate-trap-12min/out/fed_rate_trap_12min_v4_master.mp4` (`ch1_fusion.html`..`ch6_fusion.html` + `lab/kit/fusion_style.css`)
- **Vertical 9:16 Shorts Reference Master:** `projects/short-fed-nvidia-week/out/weird_protocol_short_v5_casual_monkey.mp4` (`ch1_v5_casual_monkey.html` — approved v5 Casual Finance × Monkey Explains pure `#FFFFFF` whiteboard, handwritten storytelling, raw SEC filings, 6-fps line boil, NO music; legacy v2 `weird_protocol_short_fed_nvidia_v2_nomusic.mp4` kept as archive)
- **Full 6-Channel Craft Breakdown:** `studio/styles/2d/master-econ-fusion/STYLE.md` & `meta.json`

---

## Kept Libraries (Ready to Plug In)

| Library | Path | Contents |
|---|---|---|
| **Animated Character Sprites (`40` PNGs)** | `studio/styles/2d/weird-protocol/assets/sprites/` | **Little Weirdo** (`24` sprites w/ talk, blink, walk, fire cycles) + **Support Cast** (`4` Capybara, `4` Suit Frog, `4` Fat Meme Cat, `4` Macro: `fed_temple`, `dollar_guy`, `robot_ai`, `debt_bag`) — driven by `WP.createWeirdoActor` & `WP.createSupportActor` |
| **Locked YouTube Branding (`HD`)** | `studio/styles/2d/weird-protocol/youtube/` | Option B Cutting-Mat Smug Shades Profile (`1024×1024`), Cutting-Mat Channel Banner (`2560×1440`), All-White `#FFFFFF` Dot-Grid Thumbnails (16:9 & 9:16) |
| **Canonical Style Profile** | `studio/styles/2d/weird-protocol/style.json` | Single source of truth for Long 16:9 video (`1920×1080 @ 24fps`), audio mix (`-7.0 dB` unducked meme-rich SFX, `-18.5 dB` unducked CC0 multi-mood music w/ silence drops, `-18.5 LUFS`), and asset/script boundaries |
| **Music Arc (Long 16:9 CC0)** | `audio/music/` + `lab/kit/reva_music.py` | Source **3–4 ear-verified CC0 / Public Domain** Openverse/Freesound mood beds per Long episode (ZERO Suno) + mandatory **hard total silence drops** (`0.3–1.5s`) before deadpan punchlines + gentle outro bloom via `master_music_cues.json` (calibrated by `style.json`: `-18.5 dB` vs active VO, ZERO ducking; **Shorts remain strictly `--no-music`** via `weird-protocol-shorts/style.json`) |
| **SFX Library (`49` Ear-Approved WAVs)** | `lab/kit/sfx_vault/` | Curated `scee-pro-v1` editorial foley + meme/comedy WAVs (`manifest.json`) mixed cleanly via `reva_sfx.py` / `wp_master_mix.py` according to `style.json` (`-7.0 dB` vs VO, ZERO ducking, `>= 35%` meme/comedy, `< 25%` `ui_click`) |
| **Voice** | `lab/kit/reva_tts.js` | British Male **Clear 2** (`voice_ku4zdthyaei6`, Key #1, natural calm storytelling, Whisper word-aligned via `wp_whisper.py`) |
| **Render & Kit Tools** | `lab/kit/` | `weird_protocol_kit.js`, `fusion_style.css`, `reva_render.py` (`1080p @ 24fps` high-quality `h264_amf` `-quality quality -qp 16`), `wp_new_episode.py`, `wp_master_mix.py`, `wp_stitch.py`, `wp_backup.py` *(checkpoint save & instant Back Button rollback)* |
