# Cement Deposit Visualizer — Full Project Handoff

## What This Project Is

A **cinematic, single-page web application** visualizing a real cement raw-material feasibility study conducted in Morocco. The data was collected in January 2009 (Moroccan engineering thesis, original author "Asmae") and reopened in May 2026 for follow-up analysis.

The deposit is in the **Pre-Rif limestone belt**, 33 km north of LafargeHolcim's Meknès cement plant.

**The central question the app must answer:**
> *Can this deposit feed a cement kiln?*

---

## The Data Source

**Google Sheet (live, private):**
`https://docs.google.com/spreadsheets/d/1xV0hdyrqz8iBQvX9cVKWxEzSo9eXCPOJdoLi5jdD2s4/edit`

### Structure
- Each row = one sample = one **4-metre vertical rock slice**
- **488 total rows** = 56 boreholes × 8–13 samples each
- Columns: `Sample` (ID), `X`, `Y` (Lambert Maroc Nord metres), `Z1`, `Z2` (elevations m a.s.l.), `SiO2`, `Al2O3`, `Fe2O3`, `MgO`, `MnO`, `CaO`, `Na2O`, `K2O`, `TiO2`, `P2O5` (all wt%)
- **Coordinate system:** EPSG:26191 (Lambert Maroc Nord) → must be reprojected to EPSG:4326 (WGS84)

### Verified Data Stats (confirmed before coding)
| Metric | Value |
|--------|-------|
| Total rows | 488 |
| Unique boreholes (unique X,Y pairs) | 56 |
| X range | 487,253 – 488,275 m |
| Y range | 398,488 – 402,805 m |
| Z1 range | 348 – 639 m a.s.l. |
| Z2 range | 344 – 635 m a.s.l. |
| Mean CaO | 44.38% |
| Max CaO | 59.05% |
| Mean SiO2 | 18.05% |
| Mean MgO | 0.56% |
| Mean P2O5 | 0.669% |
| Eligible samples (all criteria) | 0 of 488 (0%) |

---

## Data Corrections Applied (Permanent, Baked into data.js)

### 1. Q49-2 — MgO ↔ CaO Transposition
- **Raw:** MgO = 52.40%, CaO = 0.09% → geologically impossible
- **Fixed:** MgO = 0.09%, CaO = 52.40% → normal marly limestone
- **Applied in:** `gen_data.py` before any computation

### 2. 35 Rows with Missing P2O5
- **Boreholes affected:** P73, Q49, Q39, R17, R10, S15 (and others)
- **Treatment:** Marked as `incomplete = true`
- **Rules:**
  - Show in all visual layers (3D view etc.)
  - Exclude from eligibility calculations
  - Exclude from blend optimizer (Layer 5)
  - Show ⚠️ badge in UI

---

## Cement Chemistry — Key Formulas

```
LSF (Lime Saturation Factor) = 100 × CaO / (2.8×SiO2 + 1.18×Al2O3 + 0.65×Fe2O3)
SR  (Silica Ratio)            = SiO2 / (Al2O3 + Fe2O3)
AR  (Alumina Ratio)           = Al2O3 / Fe2O3
```

### Eligibility Criteria (ALL must be met simultaneously)
```
92 ≤ LSF ≤ 98
2.0 ≤ SR ≤ 3.0
1.5 ≤ AR ≤ 2.5
MgO ≤ 5%
P2O5 ≤ 0.5%
P2O5 must not be missing (incomplete rows excluded)
```

> **Important geological note:** 0% of individual rock samples pass all criteria. This is expected and correct. Individual limestone core samples have LSF >> 100 by nature. The 92–98 target applies to the final **blended** cement raw mix (limestone + clay + corrective). The visualisation shows which zones are closest to target and helps the engineer design the blend.

### LSF Color Map (used throughout the app)
| Range | Color | Label |
|-------|-------|-------|
| < 90 | `#D04A3C` (red) | LOW |
| 90–92 | `#E89B3C` (amber) | BORDERLINE |
| 92–98 | `#4A9A4A` (green) | OPTIMAL |
| 98–105 | `#3B82C4` (blue) | LIME-RICH |
| > 105 | `#6B4FB8` (purple) | EXCESS LIME |

---

## Coordinate Reprojection

**Projection:** Lambert Conformal Conic (Lambert Maroc Nord, EPSG:26191)
- Ellipsoid: Clarke 1880 (a = 6378249.145 m, 1/f = 293.465)
- Lat of origin / Standard parallel: 33.3° N
- Central meridian: 5.4° W
- Scale factor k₀ = 0.999625769
- False Easting = 500,000 m, False Northing = 300,000 m

**Verified spot checks:**
| Sample | Lambert X | Lambert Y | WGS84 Lat | WGS84 Lon |
|--------|-----------|-----------|-----------|-----------|
| P57'bis-2 | 487,486 | 402,437 | 34.22381° N | 5.53584° W |
| R14-6 | 487,644 | 399,390 | 34.19633° N | 5.53408° W |
| S26-N12 | 487,800 | 400,180 | 34.20346° N | 5.53240° W |

**Deposit centroid (WGS84):** 34.20532° N, 5.53320° W

---

## Project File Structure

```
C:\Users\HP\cement-viz\
│
├── index.html        ← Main app (Layer 1 + Layer 2, ~900 lines)
├── data.js           ← Pre-computed borehole GeoJSON (generated, 35 KB)
├── gen_data.py       ← Python data pipeline (run to regenerate data.js)
│
└── .playwright-verify\
    ├── verify2.mjs   ← Playwright screenshot test suite
    ├── s1_sitemap.png
    ├── s2_tooltip.png
    ├── s3_summary.png
    ├── s4_filters_active.png
    └── s5_clicked_borehole.png
```

**To run locally:**
```bash
cd C:\Users\HP\cement-viz
python -m http.server 8080
# Open http://localhost:8080
```

**To regenerate data.js** (e.g. after fixing more data issues):
```bash
python gen_data.py
```

---

## Tech Stack

| Concern | Choice |
|---------|--------|
| Map engine | MapLibre GL JS v4.5.2 (CDN) |
| Base tiles | ESRI World Imagery (free, no key) |
| Fonts | Google Fonts — Playfair Display (titles), Inter (UI), JetBrains Mono (numbers) |
| Charts | Vanilla SVG (inline, no lib) |
| Reprojection | Pure JS implementation of LCC (baked into gen_data.py at build time; no proj4 dependency needed at runtime) |
| Build | No bundler — plain HTML + JS + CSS, served by Python HTTP server |
| Testing | Playwright (Node.js) for screenshots |

---

## Design System

All layers must use this design language:

| Token | Value |
|-------|-------|
| Background | `#0E0E10` |
| Panel background | `#17171B` |
| Border | `#2A2A2E` |
| Body text | `#E8E8E5` |
| Muted text | `#666` |
| Accent / amber | `#E89B3C` |
| UI font | `Inter` |
| Number font | `JetBrains Mono` |
| Title font | `Playfair Display` |
| **No** shadows | — |
| **No** blur / glassmorphism | — |
| Flat panels only | — |

---

## What Has Been Built

### Layer 1 — Morocco Cinematic Intro ✅ COMPLETE

**Trigger:** Page load

**Behaviour:**
1. Full-screen MapLibre satellite map centered on Morocco (zoom 5.5)
2. Title overlay: *"A 1 km × 4 km strip in the Pre-Rif"*
3. Subtitle: *"488 rock samples · 56 boreholes · One question — can it feed a cement kiln?"*
4. Pulsing amber dot at the deposit location (34.205° N, −5.531° W)
5. After **3.5 seconds** OR on first scroll/click/keypress: fly-in animation (4 s) to zoom 14, pitch 45°, bearing −18°
6. On arrival: calls `initLayer2()`

**Back button behaviour:** "← Back to Morocco" reverses the flyTo and re-arms the zoom trigger.

### Layer 2 — Borehole Site Map ✅ COMPLETE

**Trigger:** Automatically activates when Layer 1 fly-in completes

**Behaviour:**
1. Camera transitions from pitch 45° → pitch 0°, zoom 14 → 14.5, centred on deposit centroid
2. 56 borehole circles appear via MapLibre `circle-layer` (NOT HTML markers)
3. Right panel fades in (320 px, collapsible)

**Circle encoding:**
- **Colour** = mean LSF (diverging 5-colour scale above)
- **Size** = linear interpolation on sample count (small borehole → small dot)
- **White 2px stroke** = borehole has ≥ 1 eligible sample; dark stroke otherwise
- **⚠ symbol layer** = any sample missing P2O5

**Hover tooltip** (floating, follows cursor):
- Borehole ID, lat/lon + Lambert X/Y
- Depth range (Z1_max → Z2_min)
- Sample count (+ incomplete count if any)
- Mean LSF + colour-coded label
- Eligible count
- Mean CaO, SiO2, MgO

**Right panel — 3 tabs:**

*Summary:* 56 boreholes / 488 samples / 35 incomplete / chemistry table (10 oxides) / cement ratios (LSF, SR, AR). Counts update live when filters are applied.

*Distribution:* SVG mini-histograms of LSF, SR, AR across all 488 samples. Target windows shaded green/blue/purple. Location inset note (no external map widget).

*Filters:* Dual-range sliders for LSF, SR, AR. Single-max sliders for MgO and P₂O₅. Toggles: "Show only boreholes with ≥1 eligible sample" / "Hide incomplete boreholes". Live map filtering via `map.setFilter()`. Reset button.

**Click on a borehole circle:**
- `flyTo` → zoom 16.5, pitch 45°, duration 1.5 s
- Amber ring highlight on selected dot
- "LAYER 3 — 3D BOREHOLE VIEW · LOADING…" badge appears bottom-right
- Layer 3 logic NOT yet built (placeholder only)

---

## What Still Needs to Be Built

### Layer 3 — 3D Borehole Column View 🔲 NOT STARTED

**Trigger:** Click on a borehole circle in Layer 2

**Goal:** Show the vertical geology of the selected borehole as an interactive 3D column.

**Spec:**
- The selected borehole is centred on screen (zoom 16.5, pitch 45° from Layer 2 click)
- Render the borehole as a **vertical 3D prism** using MapLibre's `fill-extrusion` layer OR a Three.js overlay
- Each 4-metre sample interval = one coloured block stacked vertically
- Block colour = same LSF colour scale (diverging 5-colour)
- Eligible intervals (if any) pulsing/glowing green outline
- Incomplete intervals (missing P2O5) shown with striped/hatched texture
- Hover over a block → sample tooltip:
  - Sample ID (e.g. "P57'bis-4")
  - Z1–Z2 (depth interval)
  - All 10 oxide values (wt%)
  - LSF, SR, AR values
  - Eligibility status
- **Left panel** (same dark style, 280 px):
  - Borehole header: ID, total depth, sample count
  - Vertical chemistry profile chart: line chart of CaO, SiO2, MgO vs depth
  - Target window bands drawn on chart
- **Navigation:** "← Back to site map" returns to Layer 2 without losing filter state
- **Layer 4 placeholder badge** bottom-right when any block is clicked

### Layer 4 — Cross-Section View 🔲 NOT STARTED

**Trigger:** Button in Layer 3 OR a dedicated "Cross-section" tool in Layer 2

**Goal:** Show a 2D geological cross-section through multiple boreholes along a user-drawn line.

**Spec:**
- User draws a line across the Layer 2 map (click to start, click to end)
- App finds all boreholes within N metres of that line (suggest N = 200 m)
- Renders a 2D panel: X axis = distance along line (metres), Y axis = elevation (m a.s.l.)
- Each borehole projected onto the line, samples drawn as coloured rectangles (LSF colour)
- Interpolation between boreholes shown as faded gradient (NOT hard lines — geologically honest)
- Annotations: borehole ID labels at top, Z elevation axis on left
- Export button: "Save as PNG"

### Layer 5 — Blend Optimizer 🔲 NOT STARTED

**Trigger:** "Run Blend" button in the right panel

**Goal:** Given the 488 samples (minus the 35 incomplete ones), find a weighted combination that hits the target cement raw mix chemistry.

**Spec:**
- **Input:** Target recipe (default: LSF 95, SR 2.5, AR 2.0)
- **Algorithm:** Weighted least-squares or simplex over the 453 complete samples
- **Output:**
  - Pie chart of which boreholes / depth zones contribute what fraction
  - Resulting blend chemistry table (10 oxides + LSF/SR/AR)
  - Estimated Bogue mineralogy (C3S, C2S, C3A, C4AF) from the blend
  - "Blend quality" traffic light: GREEN if all 5 criteria met, AMBER if ≤2 fail, RED otherwise
- The 35 incomplete rows are **excluded** from the blend pool (P2O5 unknown = can't verify the 0.5% limit)
- Sliders let the user adjust target LSF/SR/AR and watch the blend update live

---

## Data.js Schema Reference

`data.js` exports these globals (all `const`, not on `window`):

```javascript
BOREHOLES_GEOJSON   // GeoJSON FeatureCollection, 56 features
DEPOSIT_CENTROID    // { lat: 34.20532, lng: -5.533195 }
GLOBAL_STATS        // aggregate stats for the summary panel
HIST_LSF            // Float32Array-like array of 488 sample LSF values (for histograms)
HIST_SR             // 488 sample SR values
HIST_AR             // 488 sample AR values
```

**Per-borehole feature `properties`:**

```javascript
{
  bhId:            "P57'bis",     // borehole name
  lamX:            487486,        // Lambert Easting
  lamY:            402437,        // Lambert Northing
  count:           7,             // number of samples
  incomplete:      false,         // any sample missing P2O5?
  incompleteCount: 0,
  eligibleCount:   0,             // samples passing all 5 criteria
  z1max:           597,           // top elevation (m a.s.l.)
  z2min:           569,           // bottom elevation (m a.s.l.)
  meanLSF:         148.0,         // mean of per-sample LSF values
  meanSR:          11.98,
  meanAR:          2.19,
  lsfColor:        "#6B4FB8",     // pre-computed colour string
  lsfLabel:        "EXCESS LIME", // pre-computed label
  meanSiO2:        14.74,
  meanAl2O3:       0.814,
  meanFe2O3:       0.374,
  meanMgO:         0.397,
  meanMnO:         0.01,
  meanCaO:         46.96,
  meanNa2O:        0.244,
  meanK2O:         0.289,
  meanTiO2:        0.057,
  meanP2O5:        1.114
}
```

**GLOBAL_STATS shape:**
```javascript
{
  totalSamples:    488,
  totalBoreholes:  56,
  incompleteCount: 35,
  eligibleCount:   0,
  rejMgO:          2,      // samples failing MgO > 5%
  rejP2O5:         323,    // samples failing P2O5 > 0.5%
  weightedMeans:   { SiO2: 18.05, Al2O3: ..., CaO: 44.38, ... },
  meanLSF:         107.3,  // deposit-wide mean LSF
  meanSR:          14.2,
  meanAR:          42.1    // inflated by S-series near-zero Fe2O3
}
```

> **Note on AR:** Many S-series boreholes have Fe2O3 ≈ 0.004 wt% (nearly zero iron). This causes AR = Al2O3 / Fe2O3 to be artificially very high (100–300). This is not a data error — it reflects a geologically distinct siliceous zone. When filtering by AR in the UI, the slider defaults (0–10) cover the normal limestone range. S-series boreholes exceed the slider max and are shown correctly on the map regardless.

---

## Key Architecture Decisions

1. **No bundler.** Plain HTML + `<script src="data.js">`. One `index.html`, one `data.js`. Python HTTP server only.
2. **MapLibre circle-layer for dots**, NOT HTML markers. Important for performance with many points.
3. **Feature state for hover** (`map.setFeatureState`). The GeoJSON features have integer `id` fields (0–55) so no `promoteId` needed.
4. **Data pre-computed at build time** by `gen_data.py`. The browser gets clean JSON — no Lambert math at runtime.
5. **`getFilteredBoreholes()` must mirror `buildMapFilter()`.** Only apply a filter dimension if its value has moved from the default extreme (e.g. `if (f.srMax < 30) ...`). This prevents S-series high-SR boreholes being excluded at default state.
6. **Layer transitions** are driven by `map.flyTo` + `map.easeTo` callbacks, not by routing. There is no URL state.
7. **`window.map = map`** is set explicitly so Playwright and browser console tools can call `map.project()`.

---

## Borehole Color Distribution (at current state)

| LSF range | Count | Zone type |
|-----------|-------|-----------|
| > 105 (purple) | 24 | Classic limestone (high CaO, low SiO2) |
| < 90 (red) | 19 | Siliceous zones (S-series, high SiO2) |
| 90–92 (amber) | 4 | Transitional |
| 92–98 (green) | 3 | R14, R32, Q24 — closest to target |
| 98–105 (blue) | 3 | Q49, S26, S16 — slightly lime-rich |
| No colour (#888) | 3 | S7, S6, S15 — all samples incomplete |

---

## Instructions for the Next AI

1. **Run the app first:** `cd C:\Users\HP\cement-viz && python -m http.server 8080`, then open `http://localhost:8080`. Layer 1 and Layer 2 are working.

2. **Do not modify `data.js` by hand.** Edit `gen_data.py` and re-run `python gen_data.py` to regenerate it.

3. **Layer 3 is next.** The click handler in Layer 2 already fires `map.flyTo({zoom: 16.5, pitch: 45})` and shows the "LAYER 3 — 3D BOREHOLE VIEW · LOADING…" badge. You need to replace that placeholder with the real Layer 3 UI.

4. **To get per-sample data for Layer 3** (the individual 4m intervals of a selected borehole), you must re-read the Google Sheet or embed the full 488-row sample dataset. Currently `data.js` only contains per-borehole aggregates. You will need to add `const SAMPLES = [...]` to `data.js` (run `gen_data.py` to include raw samples, or read the Sheet again).

5. **Verify with Playwright** the same way Layer 1 and Layer 2 were verified:
   ```bash
   cd C:\Users\HP\cement-viz\.playwright-verify
   node verify2.mjs   # (or write a new verify3.mjs)
   ```

6. **Stop after each layer ships.** Do not start Layer 4 until Layer 3 is approved by the user.

---

*Last updated: Layer 2 shipped and verified. Layer 3 pending.*
