---
name: reva-browse
description: "BRANCH 2D - REVA Web Browsing, Primary-Source Directory & Footage Hunter. Equip REVA Engineering Lab to know WHICH websites, university labs, press rooms, and RSS feeds to visit (`research sources`), scan live tech/science news (`research news`), run 2-hop primary-source footage hunting (`research hunt`: YouTube + description link mining -> headless DOM raw `.mp4`/embed harvest + contact sheets), render JS docs (`research browse`), and shop across 6 upgraded open aisles (docs, images, modern+archival footage, audio, 3D models, datasets)."
---

# REVA Browse — Primary-Source Directory, News Radar & Footage Hunter

Think of REVA Lab as an engineering newsroom + studio that needs verified outside **ingredients** before writing a script or building a scene: **original primary-source video footage**, fresh engineering stories, technical specifications, diagrams, CC soundscapes, 3D reference geometry, and datasets.

- **Curated Source Directory:** [`lab/browse_sources.json`](../../lab/browse_sources.json) (24 verified labs, press rooms, live RSS feeds & open media APIs)
- **Headless Browser Kit:** [`lab/kit/web_capture.py`](../../lab/kit/web_capture.py) (`web-browser` in [`lab/engines.json`](../../lab/engines.json))
- **CLI Entry Points:** `python reva.py research sources | news | hunt | browse | shop`

---

## 1. Know WHICH Website or Directory to Visit (`reva research sources`)

Never search blindly across the open web when high-signal primary directories exist. Ask REVA's curated registry (`lab/browse_sources.json`) which websites, university labs, press rooms, RSS feeds, or open-media APIs fit your topic:

```cmd
python reva.py research sources --query "inspection drone robotics" --video-only
python reva.py research sources --domain robotics-drones
python reva.py research sources --category university-lab
python reva.py research sources --rss-only
```

### Quick Map of High-Signal Directories (`lab/browse_sources.json`)

| Category | Best Websites / Directories to Visit | What You Get There |
|---|---|---|
| **University & Robotics Labs** | **ETH Zürich** (`mavt.ethz.ch/focus-rollout`, `ethz.ch`, `@ethzurich`), **MIT News & Robotics** (`news.mit.edu`), **EPFL News** (`actu.epfl.ch`), **TU Delft**, **CMU Robotics Institute** | Original lab prototypes + standalone project pages (`*.ethz.ch`, `*.mit.edu`, `*.github.io`) hosting **uncompressed, subtitle-free `.mp4` demos** |
| **Tech & Engineering News Radars** | **IEEE Spectrum**, **New Atlas**, **Hackster.io News**, **Tech Xplore**, **Phys.org**, **ScienceDaily**, **Interesting Engineering** | Fresh viral engineering stories — **always follow the source link/credit back to the university or company site** |
| **Paper Hubs with Video Demos** | **arXiv Robotics (`cs.RO`)**, **arXiv AI (`cs.AI`)**, **OpenAlex** | Paper abstracts linking directly to `*.github.io` project pages packed with real-robot MP4 demos |
| **Public Domain & CC Media Libraries** | **NASA Image & Video Library** (`images-api.nasa.gov`, zero-key PD 1080p MP4s), **ESA Multimedia** (CC-BY-SA), **Wikimedia Commons**, **Internet Archive**, **Openverse**, **Sketchfab** | Clean royalty-free/CC/PD footage, SVG technical diagrams, foley audio, and downloadable `.glb` 3D geometry |

---

## 2. Live News & Story Radar (`reva research news`)

Scan live verified RSS/Atom feeds (MIT News, MIT Robotics, IEEE Spectrum, New Atlas, Hackster.io, Tech Xplore, Phys.org, ScienceDaily, EPFL, NASA, ESA, arXiv `cs.RO`) to discover fresh explainable stories — works **with or without an existing study**:

```cmd
python reva.py research news --domain robotics-drones --max-results 10
python reva.py research news --query "drone OR robot" --max-results 10
python reva.py research news --source ieee-spectrum,mit-robotics,hackster-news
```

*Automatically extracts outbound project-page links (e.g. `*.github.io`, `*.ethz.ch`) embedded inside RSS/arXiv summaries.*

---

## 3. The 2-Hop Primary-Source Footage Hunter (`reva research hunt`)

**Proven Lesson (AVERO ETH Zürich Case Study):** Searching YouTube alone misses **>50% of the cleanest hero shots** (and YouTube clips often carry burned-in subtitles). The cleanest 1080p `.mp4` demos live directly inside the official lab/project website's DOM!

`reva research hunt` automates the exact **3-step primary-source chain**:
1. **Hop 1 — YouTube + Description Mining:** Searches YouTube via `python -m yt_dlp` and scans video descriptions for outbound official project/lab URLs (e.g., `https://avero.ethz.ch`).
2. **Hop 2 — Headless DOM Harvest:** Browses seed URLs (`--url`) and discovered project pages via `web_capture.py` to harvest **raw `.mp4`/`.webm`/`.mov` files**, **YouTube/Vimeo embeds**, and **secondary project links** (following news article → official lab site automatically!).
3. **Hop 3 — Download & Contact-Sheet Triage:** Optionally downloads raw `.mp4` files and/or YouTube clips into `research/assets/footage/`, writes `hunt_manifest.json`, and generates 1-image timestamped **contact sheets (`sheet_*.jpg`)** via `ffmpeg` so you can inspect every shot with `read_file` before writing a script!

```cmd
python reva.py research hunt my-study "AVERO drone ETH Zurich"
python reva.py research hunt my-study "AVERO drone ETH Zurich" --url "https://avero.ethz.ch/" --download-mp4 4 --download-yt 1
```

---

## 4. The 6 External Ingredient Aisles (`reva research shop`)

Search one aisle or `"all"` aisles in a single command, caching downloaded items under `studies/<study>/research/assets/`:

| Aisle | Flag | Live Providers (+ Optional Env Keys) | Returns / Caches |
|---|---|---|---|
| **Docs & Papers** | `--aisle docs` | Wikipedia (EN/ID), OpenAlex, **arXiv API**, DDG (`TAVILY_API_KEY`, `BRAVE_API_KEY`) | Standard summaries, paper URLs, DOI/PDF links |
| **Diagrams & Photos** | `--aisle images` | Wikimedia Commons, **Openverse Images** (`PEXELS_API_KEY`, `PIXABAY_API_KEY`) | SVG/PNG/JPG diagrams, reference photos + licenses |
| **Modern + Archival Footage** | `--aisle footage` | **YouTube (`yt-dlp`)**, **NASA Public Domain Video API**, **Wikimedia Video**, **Internet Archive**, (`PEXELS_API_KEY`) | Primary demo URLs, PD 1080p NASA MP4s, CC/archival clips |
| **CC Audio & Foley** | `--aisle audio` | **Openverse Audio**, Wikimedia Audio (`FREESOUND_API_KEY`) | CC-licensed SFX, ambient & foley MP3/WAV/OGG links |
| **3D Models & PBR/HDRI** | `--aisle models3d` | **Local Vault**, **Poly Haven (CC0)**, **Khronos glTF**, **Three.js Examples**, **NASA 3D**, **Sketchfab** (also `reva assets search/pull` for PBR textures & HDRIs via **ambientCG** / **Poly Haven**) | Downloadable `.glb`/`.gltf`, PBR textures, HDRIs + direct `reva assets pull` refs |
| **Datasets & Geo** | `--aisle data` | **OpenStreetMap Nominatim**, **World Bank Indicators** | Lat/lon bounding boxes, GeoJSON bounds, macro indicator IDs |

```cmd
python reva.py research shop my-study "inspection drone" --aisle footage --max-results 6
python reva.py research shop my-study "mars helicopter" --aisle footage --download 1
python reva.py research shop my-study "concrete stirrup 135" --aisle images --download 2
python reva.py research shop my-study "construction hammer" --aisle audio --max-results 5
```

---

## 5. Rendering JS Pages & Discovering Embedded Assets (`reva research browse`)

Use **`browse`** when a site renders diagrams, video players, or project links dynamically with JavaScript:

```cmd
python reva.py research browse my-study "https://avero.ethz.ch/" --query "propellers swivel nozzle" --discover-links
```

- Renders full client-side DOM via local Edge/Chrome `--headless=new` (`--dump-dom`).
- Strips boilerplate and caches readable text in `research/assets/<slug>.txt` + screenshot `research/assets/<slug>.png` (skip with `--no-screenshot`).
- With `--discover-links`, extracts deduplicated buckets:
  - `videos` (`.mp4`, `.webm`, `.mov`, `.m4v` from `<video>`, `<source>`, `data-src`, `og:video`, and inline JSON, with WordPress `?_=N` cache-busters normalized),
  - `embeds` (normalized YouTube & Vimeo watch URLs from `<iframe>` / links / inline scripts),
  - `project_pages` (outbound university/lab/paper/press-kit links to follow next!),
  - `images`, `documents`, `models3d`, `datasets`, `audio`.

---

## 6. When to Use Headless CLI (`reva research`) vs Interactive Agent (`/browser`)

| Use **REVA CLI (`sources` / `news` / `hunt` / `browse` / `shop`)** when... | Use **Interactive Agent Browser (`/browser`)** when... |
|---|---|
| Checking which directory to visit, scanning RSS news feeds, or running 2-hop `.mp4` footage hunts | Logging into an authenticated site or navigating gated SaaS portals |
| Batch-capturing reproducible study assets + contact sheets (`research/assets/` + `brief.json`) | Clicking UI filters, scrolling infinite galleries, or human-in-the-loop curation |
| Running automated lab pipelines or repeatable research scripts | Inspecting or debugging live interactive web apps visually |

---

## 7. Quality, Attribution & Safety Guardrails

- **Always visually inspect downloaded assets:** Open downloaded diagrams, page screenshots, and footage contact sheets (`research/assets/footage/sheet_*.jpg`) with `read_file` before writing narration or selecting clip timestamps.
- **Record primary attribution:** Always credit the originating lab, creator, or open license (`Source: ETH Zurich`, `NASA Public Domain`, `CC-BY 4.0`) inside `brief.json` and on-screen video overlays.
- **Never bypass gates or copy IP:** `web_capture.py` immediately halts and reports `blocked_by_gate` on CAPTCHA / Cloudflare walls — never attempt to bypass CAPTCHAs, paywalls, or private accounts.
