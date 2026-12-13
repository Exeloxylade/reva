# Make a Style Your Own (and Turn Any Studied Video Into a Reusable Style)

When creating narration for a REVA episode, read [the writing guide](SCRIPTING.md) before outlining. Run `python reva.py brief projects/<slug>`, develop the question, evidence and payoff, then draft the narration. Run `python reva.py gate projects/<slug> --stage script` before TTS. The agent handles both steps. Personal review stays outside the pipeline. Skip these steps for silent work and reference analysis.

In REVA Studio, styles are separated into **`2d/`** and **`3d/`**, explicitly tracked as **`APPROVED` / `CANDIDATE` / `REJECTED`**, and backed by a permanent visual showcase (**`3 Pictures + 1 Video`** in `showcase/{pic_1.jpg, pic_2.jpg, pic_3.jpg, demo.mp4}`):
1. **Use the Approved Key Styles by default:**
   - **2D Flagship (`[APPROVED]`):** **`Weird Protocol Finance Channel`** (`2d/weird-protocol-finance-channel`) — Umbrella 2D style covering **Long 16:9** (6-channel fusion: `2d/master-econ-fusion/STYLE.md` + `2d/weird-protocol/STYLE.md`, Long music vault currently cleared awaiting fresh tracks) and **Short 9:16** (approved v5 Casual Finance × Monkey Explains: `2d/weird-protocol-shorts/STYLE.md`, pure `#FFFFFF` white canvas, NO music), paired with its reusable `kit/` (`scee_draw.js`, `scee_new.py`, `scee_publish_kit.py` — floor, never ceiling), **40 animated Little Weirdo & Friends PNG sprites**, **49-WAV ear-approved deduped `scee-pro-v1` SFX & meme library** (`lab/kit/sfx_vault/`), and **British Clear 2** narration (`STYLE.md`).
   - **3D Flagship (`[APPROVED]`):** **`3d/blender-webgpu-25d`** — Blender PBR GLB worlds + Three.js r187 WebGPU `AgX + GTAO + DoF + Bloom + TSL` + animated 2.5D characters, showcase saved.
   - `simple-realistic` is marked **`[REJECTED]`** — do NOT default back to flat WebGL2 schematics.

> **Rule:** Never invent a new style on your own, and never assume a style is approved without the user's explicit verdict. Every learned style MUST start inside `studio/styles/sandbox/<slug>/` (`python reva.py styles init <slug> --sandbox --from-study <study>`), carry a machine-readable `style.json`, and save `3 Pictures + 1 Video` via `reva styles showcase <slug> --video <mp4> --at t1,t2,t3` before promotion (`reva styles promote <slug> --dim 2d|3d`) and approval (`reva styles approve <slug>`).
> **Enforced Immutability Lock (`style.json` SHA-256 + PreToolUse Guard Hook):** Approved styles are hash-locked (`python reva.py styles verify`) and protected against direct edits by `.agents/scripts/guard_locked_styles.py`. NEVER edit an `[APPROVED]` style in-place — fork it safely into the sandbox via `python reva.py styles fork <approved-slug> <new-slug>` (after saving a checkpoint via `python lab/kit/wp_backup.py save`), test a 30–45s pilot, and keep the approved original untouched.
2. **Distill a studied reference video into an isolated sandbox style** using `python reva_lab.py styles init <new-slug> --sandbox --dim <2d|3d> --from-study <study>` -> prove side-by-side -> save `3 Pictures + 1 Video` showcase -> `promote` -> get user approval (`approve`). Learning a new style NEVER touches `GEMINI.md`, `lab/kit/`, existing skills, or finished projects (`projects/*/project.json` with `status: "finished"`).

Do not overwrite an existing verified base style when changing its core essence — fork a new slug instead.

---

## 1. The 3 Customization Tiers (Know What Is Safe to Change)

| Tier | Sections in `STYLE.md` | Impact & Rule |
|---|---|---|
| **1. Safe to change** | **§3** palette hues within the same light/dark structure, **§4** typography & HUD badge shape, **§5** motion tempo/easing, **§7** SFX/music ensemble, **§8** swap at most 1 native move | Keeps the style's soul intact. Always record before/after choices explicitly. |
| **2. Changes its character** | **§2** materials & shaders (e.g., turning ink on/off, adding heavy DoF), **§3** light/dark polarity reversal, **§6** camera grammar | Allowed deliberately, but note what the style trades off (e.g., outlines reduce PBR realism; heavy tilt-shift shrinks sharp reading zones). |
| **3. Cannot change** | **§1** Essence & What It Is Not, **§10** Core Engine architecture | Changing these creates a **different style**, not a tweak. Fork a new slug with `python reva_lab.py styles init <new-slug>`. |

---

## 2. Turning Requests Into Concrete Style Controls

Translate subjective art notes into measurable `RevaCanvas` & `STYLE.md` changes:

| User / Creative Goal | Concrete Studio Adjustments |
|---|---|
| **"More realistic, less cartoon"** | `simple-realistic` (`outline: false, inkK: 0`), `sunK: 1.18`, `exposure: 0.86`, muted real-world materials (`#6c655e` steel, `#cdc6bc` concrete, `#769c46` grass), semantic color ONLY in UI pills |
| **"Too washed out / too dark"** | Tune `sunK` (1.05–1.30) and `exposure` (0.80–0.92) together; never `sunK > 1.5` with `exposure > 1.0` |
| **"Not grounded / floating"** | Raise `aoStrength` (0.34 → 0.42), add `makeAoDisc` contact shadows, tighten `shadowAt` extent |
| **"Wants one detail to pop"** | Keep world muted; use one UI pill / caliper accent, or an optional `ctx.setDof(focus, 0.18)` on a close-up insert only |

---

## 3. Reverse-Engineering → New Studio Style Workflow

Every viral reference video analyzed in `reva-code` can graduate into a first-class multi-topic style:

1. **Scrape & measure the reference first:**
   ```cmd
   python reva_code.py scrape my-ref <url-or-mp4> --transcribe
   ```
2. **Generate a measured 11-section style scaffold:**
   ```cmd
   python reva_lab.py styles init my-new-style --from-study my-ref --engine threejs-webgl
   ```
   This pre-fills real measured metrics (`aspect_ratio`, `WPM`, `cuts_per_min`, `still/moving`, `palette` hexes, `audio_lufs`) into `studio/styles/my-new-style/STYLE.md`.
3. **Complete §1–§11 cleanly:** Fill in the exact Essence ("What it IS and What it IS NOT"), material/shader recipes, camera grammar table, native moves, and medium pitfalls.
4. **Register a matching JS runtime preset (optional):** Call `RevaCanvas.registerStyle("my-new-style", { ... })` or add it to `RevaCanvas.STYLES`.
5. **Prove 1 side-by-side style frame FIRST:**
   ```cmd
   python lab/kit/reva_render.py still path/to/bench --at 2.0 --q "style=my-new-style" --out out_new
   python lab/kit/reva_render.py still path/to/bench --at 2.0 --q "style=simple-realistic" --out out_base
   python lab/kit/reva_render.py sheet styleframe-vs-base.jpg out_base/t_2.0.jpg out_new/t_2.0.jpg --cols 2
   ```
   Inspect `styleframe-vs-base.jpg` visually before rendering a full test video.
6. **Verify text readability & sound sync:**
   ```cmd
   python lab/kit/reva_render.py readcheck path/to/bench --q "style=my-new-style"
   python lab/kit/reva_render.py events path/to/bench --q "style=my-new-style" --out events.json
   ```
