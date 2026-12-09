# Weird Protocol — Episode 1 Treatment
## Title: Why Is The Fed Raising Rates TODAY While Nvidia Is Collapsing?

- **Style:** `studio/styles/2d/weird-protocol/STYLE.md` (`[APPROVED]` — exact 12-min Fed v4 documentary standard)
- **Visual Rules:**
  - Pure crisp `#FFFFFF` canvas via `WP.createEditorialBackdrop(svg, sectionTitle, rightTag)` (`#B91C1C` crimson accent bar, faint `48px` dot grid, ZERO TSCS topo lines, ZERO `#F4F2EE` beige).
  - **NO forced channel intro bumper and NO template outro** — open immediately on the hook and end sharply on the documentary closing beat.
  - **ZERO Casual Finance peach-circle doodle heads** (`do NOT call createCastCharacter({role:"host"})`). Use expressive original institutional/object characters (`WP.buildFedBuilding`, `WP.buildGpuChipCharacter`, `WP.buildSecFolderCharacter`, `WP.buildClockBomb`, `WP.buildDollarBill`) + clean editorial investor cards, real `.gov`/SEC/FRED captures, green cutting-mat evidence desks, real 12fps B-roll (`WP.createBrollPlayer`), crimson area charts, falling dominoes, split-flap odometers, 10×10 isometric cubes, and obsidian liquid-fill hero stats!
  - Every `.doc-viewport` MUST match the plate's aspect ratio (`scrollBoxH + maxScrollY <= viewportW * (plateH / plateW) - 8`) so ZERO empty white footer space appears.
  - Every real photo / video B-roll MUST show a clean `.credit-pill` attribution.
- **Audio Standard:** British Male Clear 2 (`voice_ku4zdthyaei6`) + 27-SFX Zero-Latency Vault (`window.EV`, 45–65 cues/chapter) + 3-Bed CC-BY Music Vault (`audio/chX_music_cues.json`, beds: `investigative`, `dark_tension`, `dry_comedy` + 1–2 surgical silence gaps on punchlines).

## Verified Episode Assets (`projects/fed-hike-nvidia-crash/assets/`)

### Primary-Source Document Plates (`assets/docs/`)
- `assets/docs/fomc_statement_plate.png` (`1030×950`, H/W=`0.922`) — Federal Reserve FOMC Press Release
- `assets/docs/fed_act_2a_plate.png` (`1030×918`, H/W=`0.891`) — Federal Reserve Act Section 2A (Dual Mandate)
- `assets/docs/fred_fedfunds_plate.png` (`1170×1410`, H/W=`1.205`) — FRED Effective Federal Funds Rate
- `assets/docs/fred_cpi_plate.png` (`1170×1250`, H/W=`1.068`) — FRED CPI Inflation
- `assets/docs/fred_dgs10_plate.png` (`1170×1250`, H/W=`1.068`) — FRED 10-Year Treasury Yield
- `assets/docs/fred_mmf_plate.png` (`1170×1250`, H/W=`1.068`) — FRED Money Market Funds (`$8.44T`)
- `assets/docs/fed_dfa_plate.png` (`1230×1203`, H/W=`0.978`) — Federal Reserve Distributional Financial Accounts
- `assets/docs/fred_nasdaq_plate.png` (`1185×945`, H/W=`0.797`) — LIVE FRED Nasdaq Composite (`2026-12-08: 24,026.10`)
- `assets/docs/fred_sp500_plate.png` (`1185×945`, H/W=`0.797`) — LIVE FRED S&P 500 Index
- `assets/docs/nvda_nt10q_cover_plate.png` (`1080×1020`, H/W=`0.944`) — LIVE SEC EDGAR Nvidia Form 12b-25 (`NT 10-Q`) Cover (`0-23985`, Period Ended Oct 25, 2026)
- `assets/docs/nvda_nt10q_part3_plate.png` (`1080×1060`, H/W=`0.981`) — LIVE SEC EDGAR Nvidia `NT 10-Q` Part III Narrative (*"material weaknesses"*, *"failed to set an appropriate tone at the top"*)
- `assets/docs/sec_rule_12b25_plate.png` (`730×667`, H/W=`0.914`) — 17 CFR § 240.12b-25 (5-Day Late 10-Q Extension Rule)
- `assets/docs/sec_rule_405_wksi_plate.png` (`730×667`, H/W=`0.914`) — 17 CFR § 230.405 (WKSI / Ineligible Issuer Definition)

### Press Photos (`assets/photos/`)
- `assets/photos/eccles_fed_building.jpg` (`1920×1440`, Public Domain — Federal Reserve Eccles Building)
- `assets/photos/nyse_wall_street.jpg` (`1920×1492`, Wikimedia Commons — New York Stock Exchange)
- `assets/photos/nyse_trading_floor.jpg` (`1920×1271`, Wikimedia Commons — NYSE Trading Floor)
- `assets/photos/manhattan_towers.jpg` (`1920×814`, Public Domain — Lower Manhattan Skyline)
- `assets/photos/us_treasury_building.jpg` (`1920×1541`, Public Domain — U.S. Treasury Building)
- `assets/photos/semiconductor_wafer.jpg` (`1280×853`, NASA Public Domain — Silicon Microchip Wafer)
- `assets/photos/sec_headquarters.jpg` (`1280×1056`, CC BY 2.0 Wikimedia Commons — U.S. SEC Headquarters, Washington D.C.)

### Real 12fps Moving B-Roll Sequences (`assets/frames/`)
- `assets/frames/fed_fomc_podium` (`count: 96`, `f_001.jpg..f_096.jpg`, Credit: `FOOTAGE: FEDERAL RESERVE FOMC PODIUM`)
- `assets/frames/nyse_broll` (`count: 96`, `f_001.jpg..f_096.jpg`, Credit: `FOOTAGE: NEW YORK STOCK EXCHANGE · BROAD ST`)
- `assets/frames/ticker_broll` (`count: 78`, `f_001.jpg..f_078.jpg`, Credit: `FOOTAGE: WALL STREET TICKER · PUBLIC DOMAIN`)

## Chapter Map (Exact Structure Match)

- **Ch1 (`ch1.html`, `100.250s`):** `0:00–0:30` Hook (Today 2PM Double Bomb — Fed 4.25% + Nvidia 10-Q deadline) + `0:30–2:00` Fed — Why hike to `4.00%–4.25%`? (Fed Act Section 2A cutting mat, FRED CPI 3.7% U-turn chart, FRED 10Y 5.1% danger zone, FOMC B-roll).
- **Ch2 (`ch2.html`, `100.000s`):** `2:00–3:30` Nvidia — The `$115.8B` Paradox & The Real SEC `NT 10-Q` Bomb (Split-flap `$115.8B` revenue / `$65.3B` profit / `74.8%` margin, sweating `AI GPU` chip vs frantic `SEC 10-Q Folder`, REAL `nvda_nt10q_cover_plate.png` + REAL `nvda_nt10q_part3_plate.png` highlighting *"failed to set an appropriate tone at the top"* on green cutting mat + SEC HQ & Silicon Wafer photos!).
- **Ch3 (`ch3.html`, `93.250s`):** `3:30–5:00` Nvidia — Why Must File Today or Lose Your Shelf? (`WKSI` & `Form S-3ASR` visual "VIP Shelf vs 12-Month Trapdoor" animated diagram, REAL `sec_rule_12b25_plate.png` + REAL `sec_rule_405_wksi_plate.png` captures, animated SEC countdown clock & Form S-1 slow lane vs S-3 fast lane, credit watch impact).
- **Ch4 (`ch4.html`, `89.625s`):** `5:00–7:00` Charts — Rates Up vs Stocks Down (The DCF Duration Machine: boring grocery cash-cow vs 40x AI growth bars collapsing when risk-free rate moves 1% → 4.25%, REAL `fred_dgs10_plate.png` + REAL `fred_nasdaq_plate.png` side-by-side documentary evidence, live animated dual-axis Yield vs Multiples crimson chart, Wall Street ticker B-roll!).
- **Ch5 (`ch5.html`, TBD):** `7:00–9:00` Charts — Anatomy of Nvidia's `-42%` Collapse (Live animated crimson NVDA 2026 drawdown chart `$194.04` → `$243.37` Oct 6 peak → `$138.81` `-42.9%`, Obsidian liquid-fill `-42%` hero stat over NYSE B-roll, 3 Falling Dominoes cascade: Fed Hike → Institutional ICFR Risk Limits → 2x ETF Margin Liquidations!).
- **Ch6 (`ch6.html`, TBD):** `9:00–10:30` Payoff — Who Wins When Fed Hikes + AI Crashes? (3 Winners reveal: Winner 1 Cash/T-Bill Kings with REAL `fred_mmf_plate.png` `$8.44T` + split-flap counter, Winner 2 Fortress-Balance-Sheet Compounders + 3D 10×10 Isometric Wealth Cubes + REAL `fed_dfa_plate.png`, Winner 3 Short-Duration Cash Flow & Vol Desks over Manhattan/NYSE press plates).
- **Ch7 (`ch7.html`, TBD):** `10:30–12:00` Evergreen Payoff — The Double-Shock Survival Protocol (Obsidian `THE SURVIVAL PROTOCOL` over NYSE B-roll, All 4 Primary-Source Receipts on One Canvas — FOMC `4.25%`, FRED CPI, Nvidia `NT 10-Q`, FRED `$8.44T` MMF — animated 3-Rule Checklist cards, sharp documentary close with ZERO template outro!).
