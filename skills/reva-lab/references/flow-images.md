# Generate and edit images with Nano Banana 3

Use Flow2API for REVA-generated plates, character and product references, cutaways, and visual variations. Run `python reva.py flow` from the REVA checkout. Generation starts the managed service and signed-in Chromium in the background when needed. Use `python reva.py flow models --kind image` to check the catalog. The default image model is `gemini-nano-banana-3-image`.

## Choose the Right `--kind` + Always Lock to `--project` / `--style`

Always pass `--project projects/<slug>` (or `--style <style-id>`) so Flow2API automatically loads that style's `flow_art` prompt direction from `style.json` (matching line weight, color palette, and cutout rules instead of generating a random off-style look!):

| Flag | Output | Use For |
|---|---|---|
| `--kind png` | **True transparent RGBA `.png` cutout** (strips uniform outer background + trims empty border padding) | **Default for 2D props, items, objects, vehicles, icons, and character cutouts** |
| `--kind image` | Opaque full-bleed scene plate (`.jpg` / `.png`) | Full illustrated room backdrops (`stickman-finance-2d`) or ColdFusion documentary plates |
| `--kind svg` | Layered vector `.svg` (native SVG passthrough or `vtracer`) | Scalable vector props when clean SVG paths are specifically needed |
| `--kind video` | Omni 1.2 Flash / Veo 3.1 `.mp4` clip | Short moving B-roll cutaways |

```cmd
python reva.py flow generate --project projects/<slug> --kind png --aspect 1:1 --prompt "red paper shredder chewing a corporate balance sheet" --out projects/<slug>/assets/props/shredder.png
```

## Generate Multiple Props / Plates in ONE Session (`reva flow batch`)

When an episode needs multiple PNG props, room plates, or clips, write one JSON manifest and run **`python reva.py flow batch`** so Flow2API boots & connects headless Chromium **once** for the whole batch (supports chained `refs` where shot 2 references shot 1's output, plus `--skip-existing` for instant resume):

```json
{
  "kind": "png",
  "aspect": "1:1",
  "shots": [
    { "id": "shredder", "prompt": "red paper shredder chewing a balance sheet", "out": "shredder.png" },
    { "id": "vault", "prompt": "steel bank vault door cracked open with golden light", "out": "vault.png" }
  ]
}
```
```cmd
python reva.py flow batch projects/<slug>/assets/props/batch.json --project projects/<slug> --skip-existing
```

## Make an image or a series

- For an independent still, describe the subject, framing, visual treatment, and details that must be visible. Set the output ratio with `--aspect`. For a series, approve an anchor for each recurring character, product, or location that needs to stay recognizable.
- Pass relevant anchors with repeatable `--ref` flags. Order the files to match the prompt and name each one's job, such as identity, packaging, layout, or lighting. Use only the references that help that shot. Nano Banana 3 accepts up to 14. [Google Flow release notes](https://blog.google/innovation-and-ai/models-and-research/google-labs/google-flow-nano-banana-3/)
- Inspect identity, geometry, layout, and legibility at the intended crop before using the result downstream. For exact charts, maps, or evidence, use researched source material and scripted overlays.

```cmd
python reva.py flow generate --kind image --aspect 9:16 --prompt "Vertical studio product plate of a cobalt-blue ceramic radio with two cream dials. Three-quarter view, soft window light, room below for a caption." --out radio-anchor.jpg
python reva.py flow generate --kind image --aspect 9:16 --ref radio-anchor.jpg --prompt "Reference 1 defines the radio shape, finish and dials. Show that same radio on a workshop shelf at eye level in warm morning light." --out radio-shelf.jpg
```

## Edit an approved frame

Pass the image to edit as the first `--ref`. Specify the change and the details to preserve. For another round, send the last approved output. Include an original anchor when a detail must continue to match. Each CLI call supplies its own references.

```cmd
python reva.py flow generate --kind image --aspect 9:16 --ref radio-shelf.jpg --prompt "Change only the left cream dial to brushed brass. Preserve its shape and position, the blue radio, the right dial, the shelf, and the camera framing." --out radio-shelf-brass.jpg
```

## Output options and test benches

- The local catalog exposes `16:9`, `9:16`, `1:1`, `4:3`, and `3:4`, with optional `--size 2k` or `--size 4k`. Check the exact model ID offline with `python reva.py flow resolve --kind image --aspect 1:1 --size 2k`. Flow2API returns the original media bytes. Check the format and alpha channel when the next tool requires a particular container or transparency.
- For a study, use the `flow2api` bench and put the prompt, aspect, size, and ordered `refs` in `bench_prompt.json`. Relative reference paths start in the bench folder. A `shots` array allows each shot to specify its `prompt`, `out`, `aspect`, `size`, and `refs`. Shots inherit the top-level references unless they supply their own.
- Use the controls listed by `python reva.py flow generate --help` for automated jobs. Google Flow's interactive editor has additional tools.
