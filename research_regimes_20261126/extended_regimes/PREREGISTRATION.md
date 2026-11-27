# PREREGISTRATION.md — extended regime replay with a 20-quarter window, and asset-path rules

Written **before** any result from the 20-quarter engine, the 12 new origins or the asset-path scoring was computed. Fixed here: the window change, the origin set, the new regime labels, the asset-path rules and the decision rule. Nothing below was chosen by looking at outcomes for the new origins.

**Status of this replay.** This is a **diagnostic replay with a modified estimation window (W = 20)**. It is **not** the frozen specification (W = 32). The frozen specification is reproduced at W = 32 as a check (section 6), and the frozen files are not modified.

---

## 0. Information rule

- Only data through **2024 Q2** are used. Targets are the nine quarters o+1…o+9. The last origin, 2022 Q1 (index 53), has its last target at 2024 Q2 (index 62).
- No 2024 Q3+ outcome is opened. The Y-9C and balance-sheet files are read with the training row counts used by the frozen code (62 rows). The 2025 macro table is read with 194 rows (through 2024 Q2). The SPF workbook is read whole by `readxl`, but only the survey rows for the 32 origins are extracted; the ROUTPUT workbook extraction keeps only observations before each vintage (no observation after 2017 Q1 for the new vintages).
- **OO** = origin-observable (uses data through the origin quarter o only). **HS** = hindsight (uses the realized window o+1…o+9). HS labels are never a forecaster's regime.

## 1. The window change (W = 20)

Every estimation window in the frozen engine that is set to 32 quarters is set to W. Changes are listed so each one can be checked.

| Component | Frozen | Replay (W = 20) |
|---|---|---|
| NIR equation regression rows (`window`) | last 32 origin rows | last 20 origin rows |
| NIE AR regression rows (`rows`) | last 32 | last 20 |
| GDP-gap and control AR(2) projection fit (`project()`, `tail(x, 32)`) | 32 | W = 20 |
| CPI AR(1) centre window (`tail(prices, 32)`) | 32 | W = 20 |
| Interest-ratio and margin-change ridge windows (`window`) | 32 | W = 20 |
| NIR/assets ratio for T1 (`tail(seq_len(o), 32)`) | 32 | W = 20 |

Unchanged, and stated so they are not mistaken for changes: the Hamilton-filter sample (regression from GDP index 12 of the 1985 Q1 start, `ham_fit`), the 8-quarter level anchor, the 4-quarter other-cost mean, the 12-quarter compensation-share median and 4-quarter seasonal recent set, the four-quarter equity and trend lags, and the 1985 Q1 start of the GDP vintages.

**Earliest feasible origin.** A full 20-quarter window with lag-valid rows needs origin index o ≥ W + 2 = 22, which is **2014 Q2** (2009 Q1 is index 1; the lag of the first data row is missing). The frozen 32-quarter window needed o ≥ 34, which is 2017 Q2. So the new origins are 2014 Q2 … 2017 Q1 (indices 22–33, **12 origins**). The 2014 Q1 origin (index 21) would leave one lag-missing row in its window, so it is not run. This is "about 2014 Q1" with a full window.

**Guards that had to change, and why.**
1. GDP vintage length guard `nrow(vintage) ≥ 120`. A 2014 Q2 vintage covers 1985 Q1…2014 Q1, which is 117 quarters, so the frozen guard would reject every new origin. The replay replaces it with: the vintage starts at 1985 Q1 and ends at q(o−1). This is a history-length check, not a change to the data.
2. ALFRED control guard `length(ans) > 30`. Its input is the ALFRED history start. The archived fetch started at 2008-01-01, which gives 24–25 quarters for the 2014 origins, so the guard would reject them. The new ALFRED fetch starts at **2000-01-01**. The guard is unchanged. Quarters before 2009 do not enter any control value, because the controls use only q(1…o). The fetch re-check in section 6 confirms that archived values are unchanged.

## 2. Inputs for the new origins (as-of)

| Input | Source | As-of rule |
|---|---|---|
| GDP real-time vintages | Philadelphia Fed ROUTPUTQvQd.xlsx (SHA-256 `6a7971b3…0c`, same as the frozen archive) | vintage label = origin quarter; observations 1985 Q1 … q(o−1) |
| SPF 3-month T-bill path | Philadelphia Fed **Median** TBILL level (the frozen series; matched to the archive with max difference 0) | survey quarter = origin quarter; released on the news-release date in `spf-release-dates.txt` |
| ALFRED controls (NFCICREDIT, JTSJOL, UNEMPLOY, CIU202520A000000I) | ALFRED `alfredgraph.csv`, vintage_date = origin quarter end | observations before the origin quarter end, the frozen convention |
| Realized inputs (for HS decomposition) | latest vintages in the training files, as in the diagnosis | unchanged convention |

If any input cannot be obtained as-of, the latest vintage is used and the origin is flagged. The download log records every request, URL, timestamp, byte count and SHA-256.

## 3. Origin set and regime labels

- **Origins.** 32 in total: 20 original (2017 Q2 … 2022 Q1, indices 34–53) and 12 new (2014 Q2 … 2017 Q1, indices 22–33). Reported separately throughout.
- **Existing labels (unchanged thresholds, `REGIMES.md` section 1).** RATE_O/R (±50 bp), EQ_O/R (bull > +10%, bear < −5%), BS_O/R (fast ≥ +10%, contracting < 0), CYC_O/R (above-trend ≥ +2%).
- **New labels, fixed here.**
  - **ZERO_O [OO]:** 3-month Treasury at origin < 0.5% (zero-rate era).
  - **ZERO_R [HS]:** mean 3-month Treasury over o+1…o+9 < 0.5%.
  - **HIKE [OO, calendar]:** origin in 2015 Q4 … 2018 Q4 (the 2015–18 hiking cycle, by calendar). It is known at origin, but it is a calendar label, not a data-determined regime.
  - **Contracting balance sheet.** BS_O = contracting (g4 < 0) [OO] and BS_R = contracting (annualized < 0) [HS] are reported explicitly. They were already defined, but are now reported as their own cells.
- Regime cells with fewer than 3 origins are reported but not used in any decision.

## 4. Pre-registered finding tests (unchanged from REGIMES.md section 2, with W)

T1 (scale closure ≥ 0.25 [HS]), T1b (trailing-growth scale ≥ 0.25 [OO]), T2 (largest-|growth| NIR line, recorded), T3 (|Shapley input share| < 0.50 [HS]), T4 (realized equity closure ≥ 0.10 [HS]), T4b (trailing-mean equity closure ≥ 0.10 [OO]), T5 (GDP term harmful [HS]), T5b (both GDP coefficients negative [OO]), T6 (anchor harmful [HS]), T7 (AR share of NIE error ≥ 0.5 [HS]), T8 (compensation ratio within 0.05 and bridge beats AR [HS]), T9 (net NII small [HS]). The ratio in T1 uses W. Everything else is identical to `REGIMES.md`.

Each test is reported by origin-observable and realized level, for the 20 original origins, the 12 new origins and all 32 origins.

## 5. Asset-path rules (Task B)

Origin-observable rules. Projected total assets: A̅(o+h) = A(o)·(1+g)^h for h = 1…9, with g a quarterly growth rate fixed at origin. NIR forecast = r_o · A̅(o+h), where r_o is the mean of NIR/assets over the W-quarter origin window (the T1 ratio, so the frozen ratio structure is kept). Scale "flat" is the frozen assumption.

| ID | Rule | g (quarterly, from origin data only) |
|---|---|---|
| R0 | flat assets (frozen assumption) | g = 0 |
| R1 | trailing 4-quarter median growth, full | median of the four quarterly growth rates o−3…o |
| R1h | trailing 4-quarter median growth, halved | R1 / 2 |
| R2 | trailing 16-quarter median growth, full | median of the 16 quarterly growth rates o−15…o |
| R2h | trailing 16-quarter median growth, halved | R2 / 2 |
| R3 | domestic interest-bearing deposits trailing growth | (D(o)/D(o−4))^(1/4) − 1 applied to total assets |
| R4 | trailing 4-quarter equity index return | (P(o)/P(o−4))^(1/4) − 1 applied to total assets |
| R5 | long-run mean growth over the estimation window | mean of quarterly growth rates over the W-quarter window |

Hindsight reference, **not a rule**: HS-oracle = realized total assets A(o+h) (labelled HS, shows the ceiling of the scale channel).

## 6. Scoring and reproduction checks (fixed before results)

**Asset-path scores** (per origin, per lead h = 1…9): error = forecast − actual (bn). Reported: MAE and bias by lead, pooled over origins; the same by regime cell.

**NIR scores**: NIR MAE per origin = mean over h of |NIR̅(o+h) − NIR(o+h)|, in bn per quarter; pooled over origins and leads. Origin win = rule's per-origin NIR MAE strictly below the flat rule's.

**Reproduction checks** (all must pass before any extended result is reported):
1. W = 32 engine reproduces the frozen forecasts (`alfred_control_forecasts.csv`: NIR, PPNR for 20 origins × 9 leads) to 1e−8.
2. W = 32 engine reproduces the frozen decomposition (`origin_findings.csv`, all numeric columns) to 1e−8.
3. Extended GDP extraction for the archived range 2017 Q2 … 2022 Q1 is row-identical to `philadelphia_real_gdp_vintages.csv`.
4. SPF Median rebuild reproduces the 20 frozen rows and release dates exactly.
5. ALFRED refetch for origin 2017 Q2 with a 2000-01-01 start reproduces the archived control values for that vintage (overlapping observations) exactly.
6. Shapley efficiency holds for NIR, NIE, II, IE at every origin.

## 7. Decision rule for an asset-path rule (fixed)

A rule is **usable** only if all three hold:

1. **Overall:** pooled NIR MAE over all 32 origins and 9 leads is **below** the flat rule's.
2. **Regimes:** in **at least two regime groups**, pooled NIR MAE is below the flat rule's. A regime group is one origin-observable level from section 3 with at least 3 origins. Regime groups overlap, so an origin can count in several.
3. **Consistency:** the rule beats flat in **at least 60%** of the 32 origins (≥ 20 origins, strictly lower per-origin NIR MAE).

Failing any criterion makes the verdict **not usable**. The rule is not retuned after a result, and the HS oracle does not count toward the verdict. The original 20 origins and the 12 new origins are reported separately, but the decision uses all 32.

## 8. What would change the conclusions (noted in advance)

- Any input substituted with its latest vintage is flagged in the origin table. The origin is reported in the full 32-origin set and in a set without flagged origins. The verdict is taken on the full set, as section 7 states.
- The original 20 and the new 12 are reported separately. The verdict does not depend on the split.
