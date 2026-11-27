# EXTENDED_REGIMES.md — regime replay with 12 new origins, and asset-path rules

> **Diagnostic replay with a modified estimation window (W = 20). This is not the frozen specification (W = 32).** The frozen spec reproduces exactly at W = 32 (section 3). Every extended number below comes from the W = 20 replay, unless labelled "frozen W = 32". Data through 2024 Q2 only. Nothing in the frozen tree was modified, and nothing was committed.

**Labels.** [OO] = origin-observable (known at the origin). [HS] = hindsight (uses the realized nine-quarter window). Sets: **orig20** = original 20 origins (2017 Q2 – 2022 Q1, the frozen set), **new12** = new origins (2014 Q2 – 2017 Q1), **all32** = both. Errors are forecast − actual, nine-quarter sums in bn; a negative NIR error is an under-forecast.

---

## 1. Bottom line (numbers first)

### 1a. Finding tests

| Test (basis) | all32 (W=20) | orig20 (W=20) | new12 (W=20) | orig20 frozen (W=32) |
|---|---|---|---|---|
| **T1** scale closure ≥ 0.25 **[HS]** | **12/32** (median 0.10) | **10/20** (median 0.41) | **2/12** (median −0.00) | 15/20 |
| **T1b** trailing-growth scale ≥ 0.25 **[OO]** | 12/32 (median 0.05) | 11/20 (median 0.29) | 1/12 (median −0.06) | 11/20 |
| **T3** structure dominates (\|share\| < 0.5) **[HS]** | 8/32 | 8/20 | **0/12** | 5/20 |
| **T4** realized equity closure ≥ 0.10 **[HS]** | 12/32 | 10/20 | 2/12 | 10/20 |
| **T4b** trailing-mean equity closure ≥ 0.10 **[OO]** | 12/32 | 10/20 | 2/12 | 8/20 |
| **T5** GDP term harmful **[HS]** | 17/32 | 11/20 | 6/12 | 9/20 |
| **T5b** GDP coefficient negative, both specs **[OO]** | 23/32 | **19/20** | **4/12** | 12/20 |
| **T6** anchor harmful **[HS]** | 12/32 | 9/20 | 3/12 | 8/20 |
| **T7** AR path ≥ 50% of NIE error **[HS]** | 30/32 | 19/20 | 11/12 | 18/20 |
| **T8** compensation ratio within ±0.05 and bridge beats AR **[HS]** | 26/32 | 19/20 | 7/12 | 18/20 |
| compensation gap within ±0.05 alone **[HS]** | 30/32 (median −0.02) | 20/20 (median −0.01) | 10/12 (median −0.04) | — |
| **T8c** bridge-only NIE beats frozen NIE (exploratory) | 19/32 | 12/20 | 7/12 | 13/20 |
| **T9** net NII small **[HS]** | 14/32 | 12/20 | 2/12 | 12/20 |
| NIR under-forecast (error < 0) | 22/32 | 14/20 | 8/12 | 15/20 |
| Sum \|NIR error\| (bn) | 375.4 | 201.8 | 173.6 | 148.7 |

The W = 20 column for orig20 is the same origins under the shorter window. The frozen W = 32 column is the TRAINING_DIAGNOSIS result for the same origins. The W = 32 values reproduce the diagnosis exactly (section 3).

### 1b. Asset-path rules (Task B; NIR MAE in bn per quarter, 32 origins × 9 leads)

Flat assets is the frozen assumption. The decision rule is in `PREREGISTRATION.md` section 7 and was applied unchanged.

| Rule | NIR MAE all32 (vs flat) | orig20 | new12 | wins vs flat (of 32) | regime groups beaten (of 14) | Verdict |
|---|---|---|---|---|---|---|
| R0 flat (frozen) | **1.233** | 1.547 | 0.710 | — | — | baseline |
| R1 4-quarter median growth, full | 1.290 (+4.6%) | 1.670 (+8.0%) | 0.658 (−7.4%) | 21 | 6 | not usable (overall fails) |
| **R1 4-quarter median growth, halved** | **1.220 (−1.1%)** | 1.554 (+0.4%) | 0.662 (−6.7%) | 21 | 9 | **usable under the rule, fragile** (section 1c) |
| R2 16-quarter median growth, full | 1.218 (−1.2%) | 1.536 (−0.7%) | 0.688 (−3.1%) | 16 | 9 | not usable (consistency 50%) |
| R2 16-quarter median growth, halved | 1.216 (−1.4%) | 1.526 (−1.4%) | 0.698 (−1.6%) | 18 | 10 | not usable (consistency 56%) |
| R3 deposit growth | 2.371 (+92%) | 2.767 | 1.711 | 13 | 3 | not usable |
| R4 equity-index return | 2.192 (+78%) | 2.836 | 1.118 | 9 | 1 | not usable |
| R5 long-run mean growth (window) | 1.308 (+6.1%) | 1.660 (+7.3%) | 0.722 (+1.7%) | 20 | 6 | not usable (overall fails) |
| HS oracle: realized assets | 0.767 | 0.892 | 0.558 | 32 | — | hindsight ceiling, not a rule |

### 1c. What this means

1. **The balance-sheet scale finding does not carry to the extended sample.** The training result (T1 15/20, median closure 0.90 at W = 32) falls to 10/20 on the same origins at W = 20 (median 0.41), and to **2/12 on the new origins** (median 0). Under hindsight, scale holds in realized fast-expansion windows (6/6) but in only 5/23 moderate and 1/3 contracting windows (all32 [HS]). The origin-observable trailing-growth version fails in both sets (T1b 11/20 and 1/12). Trailing asset growth does not predict realized growth: Spearman −0.57 on orig20 (reproduces the diagnosis), **−0.09 on new12** and −0.01 on all32.
2. **The GDP coefficient sign is not stable across the extended sample.** It is negative in 19/20 of the original origins (W = 20; 12/20 at W = 32), but in only **4/12** new origins. This is a window and regime dependence, not the training-supported constant it was described as.
3. **Two findings are robust across all 32 origins.** The NIE error is mainly the AR path (T7 30/32; median share 0.92), and compensation stays at about 0.44 of revenue (gap within ±0.05 in 30/32; range −0.062 to +0.005). The bridge-only NIE beats the frozen NIE in 19/32 (exploratory).
4. **The largest miss is in the new sample.** NIR error is −36.9 bn at 2015 Q4, the largest of all 32 origins (the largest original-20 miss at W = 20 is +28.0 at 2020 Q3). Under-forecasting is the rule in the new sample too (8/12 origins; median error −14.7 bn vs −4.1 bn for orig20).
5. **Regimes, [OO] unless marked.** The scale test fails in the zero-rate era (4/19 origin-observable zero-rate origins, vs 8/13 not zero-rate) and in the hiking window (4/13 vs 8/19). Contracting origin-observable balance sheets (7 origins, all new) give 0/7 for scale. Equity bear (2 origins) remains too thin for conclusions.
6. **Asset-path rule.** One rule, R1 (4-quarter median growth, halved), meets the pre-registered rule: it beats flat overall (−1.1%), in 9 of 14 regime groups, and in 21 of 32 origins. It is **fragile**, for four reasons: (i) its gain is entirely in the new origins (−6.7%), while it is slightly worse on the original 20 (+0.4%); (ii) it beats flat only at leads 1–5 (−0.03 to −0.09 bn) and loses at leads 6–8 (+0.04 to +0.08 bn); (iii) it loses in the zero-rate (+6.7%) and fast-expansion groups (+47%); (iv) several of its nine "wins" are negligible (contracting 0.702 vs 0.703). I read the pass as a weak pass of the rule's letter, not as evidence of a usable forecasting gain. The verdict is the rule's, not a recommendation.

---

## 2. What was run, and what changed from the frozen specification

| Item | Frozen (TRAINING_DIAGNOSIS) | This replay |
|---|---|---|
| Estimation window | 32 quarters | **20 quarters** (every window that was 32: NIR and NIE regressions, GDP-gap and control AR(2) fit, CPI centre, ratio windows) |
| Origins | 20 (2017 Q2 – 2022 Q1) | **32** (2014 Q2 – 2022 Q1); 2014 Q1 is not feasible under a full 20-quarter window with lag-valid rows |
| GDP vintages | 2017 Q2 – 2022 Q1 + 2024 Q2 | + **2014 Q2 – 2017 Q1** (ROUTPUTQvQd, same workbook and SHA) |
| SPF rate path | Median TBILL, 2017 Q2 – 2022 Q1 | + **2014 Q2 – 2017 Q1** (same series, news-release dates) |
| ALFRED controls | 2017 Q2 – 2024 Q2 (fetch from 2008) | + **2014 Q2 – 2017 Q1** (fetch from 2000); wages flagged at 2014 Q2 and 2014 Q3 |
| Regime labels | RATE, EQ, BS, CYC (± thresholds) | + **ZERO_O/ZERO_R** (3-month < 0.5%), **HIKE_CAL** (origin 2015 Q4 – 2018 Q4, calendar) |
| Decomposition, Shapley, tests | six-group Shapley; T1–T9 | unchanged |

The guards that had to change are listed in `PREREGISTRATION.md` section 1: the vintage-length guard (120 quarters; a 2014 Q2 vintage holds 117) is replaced with "starts 1985 Q1 and ends q(o−1)", and the ALFRED start date moved to 2000 so the existing "> 30 quarters" guard passes. Neither change alters any value the model uses at the original origins (section 3).

Engine: `scripts/05_ext_engine.R`. It sources the frozen data layer `research_training_20261122/followup/origin_model.R` and the frozen net-interest ridge functions. The GDP driver, NIR engine and origin run were ported line by line with the window as an argument.

---

## 3. Reproduction checks (`reproduction_checks.txt`, `input_checks.txt`)

Pre-registered tolerance 1e-8. All pass.

- **Forecasts at W = 32** vs `alfred_control_forecasts.csv` ("As-of credit and labor"), 20 origins × 9 leads: max |NIR diff| = 5.0e−14, max |PPNR diff| = 6.7e−15.
- **Decomposition at W = 32** vs `origin_findings.csv`: 59 shared columns, max |diff| = 5.0e−14. Logical and label columns identical.
- **Long decomposition at W = 32** vs `origin_error_decomposition.csv`: 1,040 rows, max |diff| = 5.3e−14.
- **Input checks.** Re-extraction of the archived GDP range is byte-identical to the frozen file. The SPF Median rebuild reproduces the 20 frozen rows exactly (max diff 0), and the Mean series does not (so Median is the series used). An ALFRED refetch with the 2000 start reproduces the 757 archived observations for vintage 2017 Q2 exactly.
- **Engine check against the TRAINING_DIAGNOSIS table.** At W = 32 the new engine reproduces T1 15, T1b 11, T3 5, T4 10, T4b 8, T5 9, T5b 12, T6 8, T7 18, T8 18, T9 12 and T8c 13 (the TRAINING_DIAGNOSIS counts).
- Shapley efficiency for NIR, NIE, II and IE is asserted at every origin.

---

## 4. Inputs and the download log

Folder `inputs/`. Every download is in `inputs/download_log.csv` with its URL, timestamp, byte count and SHA-256 (58 rows, including 52 ALFRED requests and the 404 records).

| File | Source | SHA-256 (derived or raw) |
|---|---|---|
| `raw/philly_routput/ROUTPUTQvQd.xlsx` | Philadelphia Fed real-time GDP | `6a7971b31b7336551705465de8a0855826f3652abe112406f52b2c2ed0994c0c` (equal to the frozen archive) |
| `philadelphia_real_gdp_vintages_2014Q2_2017Q1.csv` | extracted by `03_extract_gdp_vintages.py` | `d6b229ba14b41d95f1f4eb8f36e323cb68bd1da20e4f89a6a5b0d6ae31d88dae` |
| `raw/philly_spf_tbill/Median_TBILL_Level.xlsx` | Philadelphia Fed SPF | `ccc7d07e354eed5300bea6c6b021076498a0762e98a6975d5ce4b963041b3f54` |
| `raw/philly_spf_tbill/Mean_TBILL_Level.xlsx` | Philadelphia Fed SPF (not used; does not match) | `632cc123dc52ea805e58fbb9132471e16a04f759982c677c9148387c294832e8` |
| `raw/philly_spf_tbill/Individual_TBILL.xlsx` | Philadelphia Fed SPF (inspection only, not used) | `c50af8c4eaa232b7c8b899895a2d9a22758de5f5229dbc3fa2aa335ed247872c` |
| `raw/philly_spf_tbill/spf-release-dates.txt` | Philadelphia Fed SPF deadline and news-release dates | `b5dd7c4c4b9114e455c3cce4aa55f6d90283e10b6fd34d781e46f2533812f390` |
| `spf_treasury_median_2014Q2_2017Q1.csv` | built by `04_build_spf_extended.R` | `6a69c89728ec328c6678ee75278f9fdc241dec71a6b301ace2aa45ac62b5a9d6` |
| `spf_treasury_median_extended.csv` | 12 new + 20 archived + 2024 Q2 | `ca52f23e6ecbc0262f9e75411827f9a21cc9b79a6e2f747439080f1e7d6efc66` |
| `raw/alfred/*.csv` | ALFRED `alfredgraph.csv`, one file per request | per file in the log |
| `alfred_controls_vintages_2014Q2_2017Q1.csv` | built by `02_fetch_alfred_extended.py` | `1ea089970d2f04e6a99d620a387261c55a008b908d20e34446816de9873e825c` |
| `alfred_as_of_availability.csv` | availability of each series and vintage | `992c0528d21fbfede24bd5a7169633e6f8bc1b9a616c72982a3b7e6e31ce26da` |
| `check/alfred_refetch_2017Q2_cosd2000.csv` | refetch check | `6aae2f2f9afa7d0276746b909e7fdbc1159c874ede6b1387e96b447bb89db03f` |
| `check/archived_range_recheck.csv` | GDP extraction check (equals the frozen file) | `154751ff670c1b5a5c9ff49cbd176a4c45e653812e3ffed4619b1c80bf921aa9` |

Flagged inputs: the CIU202520A000000I wage control at **2014 Q2 and 2014 Q3** is taken from the latest vintage (the training file), because ALFRED does not hold the series at those vintages. The task rule says to use the latest vintage and to flag it. Sensitivity in section 6b.

---

## 5. Findings by regime: original 20 vs new origins

The full tables are in `REGIMES_EXTENDED.md` (generated) and the per-origin appendix is in `per_origin_table_extended.md`. Each cell is holds/origins (median). Key cells, all32 [except where stated]:

| Level | n | T1 [HS] scale | T1b [OO] trailing scale | T5b [OO] GDP coef negative | T8 [HS] compensation + bridge |
|---|---:|---|---|---|---|
| Zero-rate, origin rate < 0.5% [OO] | 19 | 4/19 | 5/19 | 11/19 | 14/19 |
| Not zero-rate [OO] | 13 | 8/13 | 7/13 | 12/13 | 12/13 |
| 2015–18 hiking window (calendar) [OO] | 13 | 4/13 | 5/13 | 10/13 | 12/13 |
| Other years [OO] | 19 | 8/19 | 7/19 | 13/19 | 14/19 |
| Balance sheet contracting, origin [OO] | 7 | **0/7** | 1/7 | 1/7 | 4/7 |
| Balance sheet moderate, origin [OO] | 21 | 10/21 | 9/21 | 18/21 | 18/21 |
| Balance sheet fast expansion, origin [OO] | 4 | 2/4 | 2/4 | 4/4 | 4/4 |
| Rate rising, origin [OO] | 8 | 4/8 | 5/8 | 7/8 | 7/8 |
| Rate falling, origin [OO] | 6 | 3/6 | 2/6 | 6/6 | 6/6 |
| Rate little change, origin [OO] | 18 | 5/18 | 5/18 | 10/18 | 13/18 |
| Balance sheet fast expansion, realized [HS] | 6 | 6/6 | 3/6 | 6/6 | 6/6 |
| Balance sheet contracting, realized [HS] | 3 | 1/3 | 1/3 | 1/3 | 2/3 |

- **Original 20 (orig20, W = 20).** Scale holds 10/20 (median 0.41); the origin-observable zero-rate cell is 2/8 and the not-zero-rate cell 8/12. The GDP coefficient is negative in 19/20 origins. Contracting origin-observable balance sheets: none in the original sample.
- **New origins (new12, W = 20).** Scale holds in 2/12 (median 0). The zero-rate origins (11 of 12) hold 2/11. Contracting origin-observable balance sheets (7 of 7) hold 0/7. The GDP coefficient is negative in only 4/12. Realized inputs are large: structure dominates (|share| < 0.5) in **0/12**. The realized-input Shapley share is at least half the miss in absolute terms at all 12 new origins, in both directions, and some are several times the miss.
- **Rate.** The ±50 bp cut-off does not capture the 2015–18 hiking cycle. All 12 new origins are "little change" at the origin (RATE_O), so the origin-observable rate split has no new rising or falling cells. Realized, 7 of 12 new windows are "rising". The hiking window is therefore a calendar label, and it does not separate the outcomes cleanly.
- **Miss line (T2).** Largest line by realized growth: C888 in 13/20 (orig20, W = 20; 13/20 frozen) and in 3/12 new origins; A220 (trading) in 6/20 orig20 and 5/12 new; "other" in 1/20 orig20 and 4/12 new. C886 (brokerage) is the largest line in **0** of 32 origins, as in the diagnosis.

---

## 6. Asset-path rules (Task B)

Rule definitions and decision rule are in `PREREGISTRATION.md` sections 5 and 7. Scores are in `asset_path_scores.csv` (rule × origin), `asset_path_by_lead.csv`, `asset_path_by_regime.csv`, `asset_path_summary.csv`, and `asset_path_origin_lead_detail.csv`.

### 6a. Asset-path error by lead (32 origins, flat vs R1 halved vs R2 halved)

| Rule | Lead 1: MAE / bias (bn) | Lead 5: MAE / bias | Lead 9: MAE / bias |
|---|---|---|---|
| R0 flat | 22.9 / −10.9 | 63.8 / −55.7 | 105.5 / −104.0 |
| R1 4q median, halved | 22.7 / −5.8 | 61.0 / −29.9 | 106.0 / −56.4 |
| R2 16q median, halved | 22.6 / −7.6 | 60.1 / −39.3 | 98.6 / −74.1 |

Flat assets under-forecast by about $104 bn at lead 9 (a systematic bias from balance-sheet growth). Trailing growth removes much of the bias but not the spread. R1 halved narrows the bias at all leads, yet its asset MAE is no better than flat at lead 9, which matches its NIR result (worse at leads 6–9).

NIR MAE by lead, R1 halved minus flat (bn; negative = R1 better): h1 −0.031, h2 −0.065, h3 −0.085, h4 −0.071, h5 −0.048, h6 +0.041, h7 +0.077, h8 +0.051, h9 +0.006.

### 6b. R1 halved by regime group (pre-registered groups, n ≥ 3, origin-observable)

| Group | n | NIR MAE rule | NIR MAE flat | Beats flat |
|---|---:|---:|---:|---|
| Rate rising | 8 | 1.053 | 1.123 | yes |
| Rate falling | 6 | 2.006 | 2.125 | yes |
| Rate little change | 18 | 1.031 | 0.985 | **no** |
| Equity bull | 21 | 1.115 | 1.064 | **no** |
| Equity neutral | 9 | 1.248 | 1.383 | yes |
| Balance sheet moderate | 21 | 1.345 | 1.455 | yes |
| Balance sheet contracting | 7 | 0.702 | 0.703 | yes (margin 0.001) |
| Balance sheet fast expansion | 4 | 1.467 | 0.998 | **no** |
| Cycle above-trend | 21 | 1.287 | 1.288 | yes (margin 0.001) |
| Cycle below-trend | 11 | 1.091 | 1.129 | yes |
| Zero-rate (origin) | 19 | 1.060 | 0.993 | **no** |
| Not zero-rate | 13 | 1.452 | 1.584 | yes |
| 2015–18 hiking window (calendar) | 19 (not hiking) | 1.504 | 1.464 | **no** |
| 2015–18 hiking window | 13 | 0.804 | 0.897 | yes |

Groups beaten: 9 of 14. Some pass on margins of 0.001 bn.

**Sensitivity.** Excluding the two origins with flagged wages (2014 Q2, 2014 Q3; 30 origins), R1 halved still meets the rule: NIR MAE −1.1% vs flat, 19/30 wins, 7 groups beaten. The verdict does not depend on the flagged origins (`sensitivity_extended.txt`).

### 6c. Verdicts

- **Usable under the pre-registered rule:** R1 halved (section 1b).
- **Not usable:** R1 full and R5 (overall worse than flat), R2 full and R2 halved (overall better by 1–1.4%, but wins 16/32 and 18/32, below the 60% rule), R3 and R4 (much worse).
- **HS oracle (realized assets):** NIR MAE 0.767 against 1.233 for flat. Knowing the true asset path would cut flat NIR MAE by 38%. No origin-observable rule gets close to that.

---

## 7. Hindsight and origin-observable labels

- **[OO] (origin-observable, usable at the origin):** trailing growth scale (T1b), trailing-mean equity (T4b), GDP coefficient sign (T5b), bridge-only weight (T8c forecast), the regime labels at the origin (RATE_O, EQ_O, BS_O, CYC_O, ZERO_O, HIKE_CAL), and all six asset-path rules R0–R5.
- **[HS] (hindsight, needs the realized window):** realized scale (T1), structure vs inputs (T3), realized equity (T4), GDP term and anchor harm (T5, T6), AR share (T7), compensation and bridge ratio (T8), net NII (T9), the realized regime labels (RATE_R, EQ_R, BS_R, CYC_R, ZERO_R), and the HS oracle.
- **T8c** is labelled exploratory. Its forecast is origin-observable, but the test ("beats frozen") is judged on realized error.
- No [HS] quantity is used as a forecaster's regime or as a rule input.

---

## 8. Limitations

1. **Modified window.** The W = 20 replay is not the frozen specification. Its original-20 results differ from W = 32: sum |NIR error| 201.8 vs 148.7 bn, sign of NIR error changed in 3/20 origins, and |change| > 5 bn in 7/20. Conclusions about the original 20 depend on the window.
2. **Overlapping windows.** 32 nine-quarter windows form roughly 6–8 independent episodes. Counts are descriptive. No significance tests were run.
3. **Thin cells.** Equity bear has 2 origins. Contracting balance sheet: 7 origin-observable (new only) and 3 realized. Zero-rate and hiking cells contain 6–19 origins depending on the set, and they overlap heavily.
4. **Small misses.** Four origins have |NIR miss| < 2 bn (2016 Q4, 2017 Q2, 2021 Q1, 2021 Q2). Ratio tests there are unstable (2016 Q4 T1 closure −6.75). Test medians and holds are reported with and without them (`sensitivity_extended.txt`): scale holds 10/28 on the ≥ 2 bn subset. The AR share at 2014 Q2 (−8.3) divides by a 0.10 bn NIE error and is meaningless.
5. **Flagged wages.** 2014 Q2 and 2014 Q3 take the latest-vintage wage control. Excluding them does not change any asset-path verdict (section 6b).
6. **Latest-vintage realized inputs.** Realized macro inputs and realized GDP use latest vintages, as in the diagnosis. The realized input shares (T3) may be overstated for new origins, where macro data were revised most.
7. **Rate threshold.** The ±50 bp cut-off does not capture the 2015–18 hiking cycle (25 bp steps). Hiking is a calendar label.
8. **Asset-path rules are accounting identities applied to a fixed ratio.** They do not re-estimate the NIR equation. The ratio is the origin-window NIR/assets mean (W = 20).
9. **The R1 verdict is on a small margin.** It is a pass of a pre-registered rule with a 1.1% gain, and the rule does not require a minimum effect size (section 1c). That is a limit of the rule, which I did not change after seeing results.
10. **Not run.** Origins before 2014 Q2 cannot satisfy a full 20-quarter window with lag-valid rows (the 2014 Q1 origin would have one lag-missing row). The 2009–2013 zero-rate period therefore is not covered.
11. **SPF Median workbook** is read whole and includes survey rows through 2026. Only the 2014–2017 rows are used. This is an input, not an outcome, and no outcome after 2024 Q2 was opened.

---

## 9. Files

Folder `research_regimes_20261126/extended_regimes/`:

- `PREREGISTRATION.md`: window change, origin set, guards, new labels, asset rules, decision rule. Written before any W = 20 result.
- `REGIMES_EXTENDED.md`: regime definitions and the generated finding tables (all32, orig20, new12, frozen W = 32).
- `EXTENDED_REGIMES.md`: this report.
- `origin_error_decomposition_extended.csv`: long decomposition, 32 origins, with regime labels and set label (1,664 rows).
- `origin_findings_extended.csv`: per-origin tests (wide).
- `asset_path_scores.csv`: rule × origin scores (288 rows, plus the HS oracle).
- `asset_path_by_lead.csv`, `asset_path_origin_lead_detail.csv`, `asset_path_by_regime.csv`, `asset_path_summary.csv`.
- `regime_summary_extended.csv`, `regime_tables_extended.md`, `per_origin_table_extended.md`, `headline_numbers_extended.txt`, `sensitivity_extended.txt`.
- `reproduction_checks.txt`, `input_checks.txt`.
- `inputs/`: vintage files, raw downloads and the download log (`inputs/download_log.csv`).
- `scripts/`: `02_fetch_alfred_extended.py`, `03_extract_gdp_vintages.py`, `04_build_spf_extended.R`, `05_ext_engine.R` (engine), `06_reproduce_ext.R`, `07_run_w20.R`, `08_regime_tables.R`, `09_asset_paths.R`, `10_sensitivity.R`, `11_headline.R`, `12_per_origin_table.R`. Run in that order from the repository root.

Frozen files read and not modified: `research_training_20261122/followup/{origin_model.R, gdp_revenue_model.R, net_interest_model.R, alfred_control_inputs.R (not sourced), alfred_control_forecasts.csv, alfred_controls_vintages.csv, philadelphia_real_gdp_vintages.csv, philadelphia_real_gdp_2024Q2.csv, spf_2024Q2.csv, extract_philadelphia_gdp.py, fetch_alfred_controls.py}`; `research_regimes_20261126/training_diagnosis/{origin_findings.csv, origin_error_decomposition.csv, scripts/common.R}` (read for reproduction, not modified); `data_splits/`, `Morgan_Stanley_Balance_Sheet.csv`, `2025-Table_1A_Historic_Domestic.csv`, `research_drivers_20261126/haiku_episode_angle/data_public/ms_lines_quarterly_2009Q1_2024Q2.csv`.

---

## 10. Decision question

Should the R1 asset rule (4-quarter median growth, halved) go into the design of the next holdout (2026 Q4 onward) as a **conditional candidate**, given that it passes the pre-registered rule only narrowly (−1.1% NIR MAE, 21 of 32 origins), gains only in the new 2014–2017 origins, and loses in the zero-rate and fast-expansion groups? Or should it be dropped, leaving flat assets as the baseline until a rule is found that beats flat on the original 20 origins as well?
