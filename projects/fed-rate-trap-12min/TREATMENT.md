# TREATMENT.md — Why Is The Fed Raising Rates AGAIN Today? The 5.1% Trap

- **Project:** `projects/fed-rate-trap-12min`
- **Target Runtime:** **~12:00** (`~720 s`, 6 chapters × ~2:00 each, `1920×1080 @ 24.0 fps`)
- **Style:** `studio/styles/2d/casual-finance/STYLE.md` (Stark `#FFFFFF` whiteboard void ~64%, chunky `#0D0D0D` hand-drawn organic ink, live-scrolled primary-source Federal Reserve / FRED / BLS receipts with neon highlighter sweeps, ghosted spreadsheet math, green classroom chalkboard pivots, living 2D doodle host rig)
- **Narrator:** Custom Designed British Male **Clear 2 (`voice_ku4zdthyaei6`)**, `1.0×` natural crisp pace (~165 WPM, ~1,980 words), pure dry mono `-18.5 LUFS`, **0% background music, 0% swoosh/pop SFX**.
- **Date Anchor + Evergreen Dual Hook:** Anchored on **December 9, 2026** (FOMC +25 bps hike to `4.00%–4.25%` under Chair Kevin Warsh, 10-Year Treasury flirting with **`5.1%`**, mortgages at `7.21%`, credit cards at `21.19%`), built around the **evergreen structural thesis**: *Why Fed rate hikes are trapped between inflation and a 5.1% bond ceiling — and why every hike acts like a wealth-transfer machine that makes asset-holders richer and borrowers poorer.*

---

## 1. Three Candidate Structures (Director's Choice)

1. **Candidate A — Pure Breaking-News FOMC Breakdown:** Walks chronologically through today's press conference, dot plot, and Wall Street reaction. *(Rejected: ages in 48 hours and lacks the deep evergreen inequality payoff.)*
2. **Candidate B — Pure Academic Monetary Theory:** Explains Taylor Rule, Phillips Curve, and money supply before mentioning December 2026. *(Rejected: misses the urgent Dec 9 hook and loses casual viewers in minute 1.)*
3. **Candidate C — Urgent Dec 9 Hook → The 5.1% Trap → The Two-Way Wealth Transfer Machine (CHOSEN):** Opens on Frame 1 with today's Dec 9 hike to `4.25%` + the paradox (rates are rising *again* while everyone feels squeezed), reveals the **5.1% Bond-Market Trap** forcing the Fed's hand, then systematically proves with live Federal Reserve FRED receipts how the exact same rate hike **punishes the Bottom 50% (variable debt + 7.21% mortgages)** while **paying the Top 1% ($8.44T money market cash machine + 35× cash gap)** and **barely touching mega-corporations (fixed-rate debt lock-in)** — closing with the labor-market paradox and an evergreen reframing that holds up for years.

---

## 2. Anti-Clone Guard (Changed vs. S&P 500 Demo)
- **Structure:** 6-chapter full-length documentary essay (`12 min`) instead of 60 s teaser.
- **Opening Frame:** Live `FEDFUNDS` U-turn curve + giant Federal Reserve building pulling the `4.25%` lever (not 500-tile grid).
- **Signature Native Moves:** Adds **Live Ctrl+F Dual Receipt Split**, **Live 10-Year Treasury `5.1%` Ceiling Pressure Gauge**, **Tilting Wealth Balance Scale (`32.5%` vs `2.3%`)**, **Corporate Fixed-Debt Padlock vs Cash Fountain**, and **Beveridge/Hiring Cooling Tug-of-War**.
- **Ending:** Synthesizes all 4 real FRED receipts back into the opening `4.25% / 5.1%` trap with a custom minimalist subscribe end-card (zero `'CF'` branding).

---

## 3. Verified Live Primary-Source Receipts (`research/fred_data.json`, pulled Dec 9, 2026)

| Indicator | FRED Series | Verified Live Value (Late 2026) | Historical Comparison |
|---|---|---|---|
| Effective Fed Funds Rate | `FEDFUNDS` | `3.88%` (Nov) → **`4.00%–4.25%`** (Dec 9 hike) | `0.05%` (2020), `5.33%` (2023–24), `19.1%` (Volcker 1981) |
| 10-Year Treasury Yield | `DGS10` | **`5.01%–5.08%`** (Dec 2–7, 2026 — **The 5.1% Trap**) | `0.72%` (Aug 2020), `4.24%` (Jun 2025) |
| 3-Month T-Bill Yield | `DGS3MO` | **`4.37%`** (Dec 7, 2026) | `0.05%` (2020–21) |
| Headline CPI YoY | `CPIAUCSL_YOY` | **`3.72%`** (Sep 2026, up from `2.65%` Dec 2025) | `8.98%` peak (Jun 2022) |
| Core PCE YoY (Fed Target 2.0%) | `PCEPILFE_YOY` | **`3.26%`** (Oct 2026 — 4 consecutive monthly climbs) | `2.78%` (Jun 2024) |
| 30-Year Fixed Mortgage | `MORTGAGE30US` | **`7.21%`** (Dec 3, 2026) | `2.73%` (Jan 2021) |
| Credit Card APR (All Plans) | `TERMCBCCALLNS` | **`21.19%`** (Q3 2026) | `14.51%` (Nov 2021) |
| Revolving Credit Card Debt | `CCLACBW027SBOG` | **`$1.105 Trillion`** (Nov 25, 2026) | `$770B` (2021) |
| Money Market Fund Assets | `MMMFFAQ027S` | **`$8.44 Trillion`** (Q2 2026) | `$4.00T` (2019), `$5.09T` (2022) |
| Top 1% Net Worth Share & Level | `WFRBST01134` / `WFRBLT01026` | **`32.5%`** (**`$60.31 Trillion`**) | `22.8%` (1990), `29.0%` (2020) |
| Bottom 50% Net Worth Share & Level | `WFRBSB50215` / `WFRBLB50107` | **`2.3%`** (**`$4.28 Trillion`**) | `3.5%` (1990), `2.6%` (2022) |
| Liquid Checkable Deposits (1% vs B50%) | `WFRBLT01007` / `WFRBLB50088` | **`$1.96T`** vs **`$55.95B`** (**`35×` gap**) | Widened steadily post-2020 |
| Nonfinancial Corporate Cash | `BOGZ1FL103020005Q` | **`$2.79 Trillion`** | Locked-in 2020–21 bonds |
| Corporate Net Interest Paid | `B471RC1Q027SBEA` | **`$364.7B`** (barely `+7%` vs `$339.9B` in 2020!) | Flat despite 80× Fed rate jump |
| US Federal Interest Payments | `A091RC1Q027SBEA` | **`$1.33 Trillion / yr`** (Q3 2026) | `$544B` (Q1 2020 — **`+144%`**) |
| Unemployment & Job Openings | `UNRATE` / `JTSJOL` | **`4.0%`** / **`7.74M`** | Openings down from `12.30M` (2022) |

---

## 4. Six-Chapter Master Blueprint (~2:00 per chapter = ~12:00 total)

### Chapter 1 (~2:00) — **The Dec 9 Shock & The 5.1% Trap**
- **1.1 Paradox Cold Open:** Live `FEDFUNDS` U-turn chart (`5.33%` -> cut to `3.63%` -> Sept hike -> **Dec 9 hike to `4.25%`**!) + cartoon Fed Building pulling lever + red `2ND HIKE!` burst.
- **1.2 Immediate Household Shockwave:** 3 gravity-dropping bills slamming onto a stickman worker: `7.21%` Mortgage, `21.19%` Credit Card, Tighter Job Market.
- **1.3 Bust the Simple Myth:** *"Most people think the Fed hikes because they hate borrowers — or to cool everything equally. Except... they're trapped."*
- **1.4 Live Receipt — 10-Year Treasury (`DGS10`):** Real FRED curve racing to `5.08%` right below a pulsing dashed red ceiling labeled **`5.1% TRAP`**, upside-down host peeking from top edge!
- **1.5 Chalkboard Pivot #1:** **`The 5.1% Trap`** — explaining the impossible bind: don't hike and bond markets push yields past `5.1%` + `$1.33T` federal interest explodes; DO hike and working households absorb the pain while asset holders cash in.
- **1.6 Chapter Hook Bridge:** *"Here's why the Fed feels forced to pull the trigger — and the hidden mechanism that turns every hike into a one-way wealth transfer."*

### Chapter 2 (~2:00) — **Why They "Have" To Hike (Inside the Fed's Rulebook)**
- **2.1 Live Scrolled Federal Reserve Act / FOMC Rulebook Receipt:** Tall official page scrolling to **Section 2A (Dual Mandate)** + cyan/yellow neon highlighter gliding word-for-word (*"maximum employment, stable prices"*).
- **2.2 Real Inflation U-Turn Chart (`CPIAUCSL_YOY` + `PCEPILFE_YOY`):** Real FRED curves showing CPI dropping from `8.98%` -> `2.65%` then **turning UP to `3.72%`**, and Core PCE climbing 4 straight months to **`3.26%`** vs the dashed `2.0%` green target!
- **2.3 Historical Ghost — The 1970s "Double Peak" Warning (`FEDFUNDS` 1970–1982):** Real FRED Volcker chart showing Arthur Burns cutting too early -> inflation roaring back -> Volcker forced to hike to **`19.1%`**! Cartoon Fed Building sweating nervously looking at 1970s ghost.
- **2.4 Bond Vigilantes Doodle Skit:** Winged US Treasury Bond demanding higher yield when inflation rises -> pushing `DGS10` toward `5.1%` -> US Federal Interest (`$544B` -> **`$1.33 TRILLION/yr`**!) red bar racing upward.
- **2.5 Plain-English Translation Gag:** Institutional quote (*"sufficiently restrictive stance to anchor long-run expectations"*) -> *"In plain English: if we blink now, the bond market sets mortgage rates to 8% for us."*
- **2.6 Bridge to Inequality:** *"Okay — so that's why the Fed hikes. Now here's the part nobody in the press conference talks about..."*

### Chapter 3 (~2:00) — **Channel 1: The Variable-Debt Squeeze (How the Bottom 50% Pays)**
- **3.1 Chalkboard Pivot #2:** **`Who Pays the Bill?`**
- **3.2 Real 30-Year Mortgage Chart (`MORTGAGE30US` 2020–2026):** `2.73%` (2021) -> **`7.21%`** (Dec 2026) with racing dot + giant red `+4.48 pts` arrow.
- **3.3 Ghosted Mortgage Math Breakdown:** Dense bank loan sheet ghosts away to 2 rows on `#FFFFFF`: `$400,000` mortgage at `2.73%` (`$1,629/mo`) vs `7.21%` (`$2,718/mo`) -> bold red handwritten **`+$1,089 / MONTH = +$392,000 EXTRA`** for the exact same house!
- **3.4 Real Credit Card APR + `$1.105T` Debt Receipt (`TERMCBCCALLNS` + `CCLACBW027SBOG`):** Live curve spiking from `14.51%` -> **`21.19%`** alongside **`$1.105 TRILLION`** revolving balances!
- **3.5 Ghosted Household Cashflow Math:** Working household carrying `$8,000` balance at `21.19%` = `$1,695/yr` just in interest; aggregate US households paying **`~$234 BILLION/year`** on cards alone while delinquencies sit at `2.83%`.
- **3.6 Doodle Skit — The Rate-Lock Wall:** Homeowners who bought in 2020 sitting inside cozy `2.7%` padlocked houses while young/working families stand outside facing a towering `7.21%` brick wall.

### Chapter 4 (~2:00) — **Channel 2: The Risk-Free Cash Machine (How the Rich Collect)**
- **4.1 Chalkboard Pivot #3:** **`The Cash Machine`**
- **4.2 Live FRED Money Market Fund Explosion (`MMMFFAQ027S` 2019–2026):** Rocket climb from `$4.00T` -> **`$8.44 TRILLION`**!
- **4.3 Live Federal Reserve Distributional Financial Accounts (DFA) Webpage + Highlighter:** Scrolling Fed DFA table highlighting **Top 1% = `32.5%` (`$60.31T`)** vs **Bottom 50% = `2.3%` (`$4.28T`)** + **Liquid Checkable Cash: `$1.96T` vs `$55.95B` (`35×` gap!)**.
- **4.4 Ghosted Cash-Yield Math Breakdown:**
  - Row A: **`$8.44 Trillion × 4.37% = $368 Billion / year`** (**`$1.01 BILLION EVERY SINGLE DAY`** risk-free!)
  - Row B: Wealthy household with `$10,000,000` in T-bills @ `4.37%` = **`$437,000 / year` doing NOTHING** vs Bottom-50% household average liquid cash `$850` @ `4.37%` = **`$37 / year`** (barely 4 coffees!).
- **4.5 Anthropomorphic Doodle Skit — The Asymmetric Scale:** Giant balance scale tilting violently toward a smiling Top-1% tower showered in `$` bills from winged Treasury Bonds, while Bottom-50% stickmen try to hold up `21.19%` credit-card boulders.
- **4.6 Real Wealth Share Divergence Chart (`WFRBST01134` vs `WFRBSB50215` 1990–2026):** Top 1% climbing `22.8% -> 32.5%` while Bottom 50% flatlines/sinks `3.5% -> 2.3%`!

### Chapter 5 (~2:00) — **Channel 3: The Corporate Lock-In & Cash-Buyer Advantage**
- **5.1 Chalkboard Pivot #4:** **`The Corporate Shield`**
- **5.2 The Paradox Proof — Real FRED Corporate Net Interest (`B471RC1Q027SBEA`):** Fed rates jumped **80×** (`0.05% -> 4.25%`), yet US corporate net interest payments barely budged (`$339.9B` in 2020 -> `$364.7B` in 2026, **`+7%`**!) — upside-down shocked host!
- **5.3 Ctrl+F Dual Receipt Comparison:** Side-by-side comparison: **Big Public Corporations** (`$2.79T` cash earning `4.37%` + 2020–21 `2.8%` fixed 10-year bonds locked in!) vs **Small Businesses & Families** (floating bank lines + `21.19%` cards + `7.21%` mortgages!).
- **5.4 Doodle Skit — The Arbitrage Machine:** Buff Mega-Corp tower with sunglasses borrowing at `2.8%` (fixed padlock!) and dropping its cash straight into `4.37%` T-bills — literally getting a **FREE `+1.57%` RAISE** every time the Fed hikes!
- **5.5 The Cash-Buyer Real Estate Discount:** Mortgage buyers priced out at `7.21%` -> housing competition drops -> all-cash wealthy buyers walk past the `7.21%` mortgage wall untouched and pick up assets without paying a penny of mortgage interest!
- **5.6 Bridge to Jobs:** *"So big corporations are shielded, rich savers get paid more... then how do rate hikes actually slow inflation at all?"*

### Chapter 6 (~2:00) — **The Job Market Lever & The Evergreen Takeaway**
- **6.1 Chalkboard Pivot #5:** **`The Only Lever Left`**
- **6.2 Real Labor Market Chart (`JTSJOL` Job Openings + `UNRATE` 2021–2026):** Job openings dropping from `12.30M` -> `7.74M` while unemployment ticks around `4.0%–4.1%` — explaining why the Fed can't fix supply shocks, so rate hikes work by **cooling hiring & wage leverage**.
- **6.3 Plain-English Mechanism Skit:** Cartoon Fed Building swinging a giant sledgehammer labeled `4.25%` trying to hit a tiny mosquito labeled `3.7% INFLATION` — missing the shielded Mega-Corp & Cash Tower and smashing right into new borrowers, small businesses, and job switchers!
- **6.4 The Evergreen 3-Rule Playbook (Works Today & in 6 Months):** Three crisp animated visual rules on pure `#FFFFFF` (1. Never carry `21%` variable debt while rates stay above `4%`, 2. Move idle `0.05%` bank cash into `4%+` Treasury/money-market yields so you're on the collecting side, 3. Understand why fixed-rate leverage + cash buffers beat variable exposure in every hiking cycle).
- **6.5 Structural Synthesis & Mic-Drop Closing Line:** Tie all 4 real receipts back together (`4.25%` today, `5.1%` bond trap, `$8.44T` cash machine, `32.5%` vs `2.3%` wealth split): *"The Fed raises rates to cool the economy — but because the rich hold cash and fixed debt while everyone else holds variable debt, the cure always bills the bottom half first and pays the top half interest."*
- **6.6 Signature Minimalist Whiteboard Outro (`6 s`):** Hand-drawn subscribe circle, next-video rectangle, live animated Clear 2 host waving, clean summary scorecard (zero `'CF'` branding).
