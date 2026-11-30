# FFmpeg Mixed-Media Compositor & Motion Tracker Harness (`ffmpeg-compositor`)

Composites **real footage (`.mp4`/`.mov`)**, **still images / AI plates / `rembg` cutouts (`.png`/`.jpg`)**, **documents (scanned `.png`, inline editorial cards, `.html` cards, or `.pdf` pages via `pymupdf`)**, and **tracked character overlays (`reva_track.py`)** into one `-14 LUFS` MP4 via `reva_compose.py`.

## Usage

- Track Frame-0 anchor across moving footage: `python reva_track.py track clip.mp4 --at 0.65,0.75 --out track.json`
- Place RGBA character/overlay with contact shadow: `python reva_track.py place clip.mp4 char.png --track track.json --out comp.mp4`
- Extract background cutout PNG (`rembg`): `python reva_track.py cutout photo.jpg cutout.png`
- Create & compose a mixed-media timeline: `python reva_compose.py init timeline.json && python reva_compose.py render timeline.json --out out.mp4`
- Run inside REVA test bench: `python render_bench.py --at 0,2,5`
