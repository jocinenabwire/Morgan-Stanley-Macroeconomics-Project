# REGIMES.md — pre-registered regime definitions and finding tests

Written **before** any decomposition result was computed. Cut-offs, windows and tests below are fixed. They were not chosen by looking at the origin-level outcomes.

## 0. Information rule

Everything here uses data through **2024 Q2 only**. Targets are the training quarters o+1 … o+9 for the 20 frozen origins o = 2017 Q2 … 2022 Q1 (origin indices 34 … 53 in `data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv`). No 2024 Q3+ outcome is opened. The frozen model reads the Y-9C raw file and the 2025 macro table only up to the training rows, because it indexes them by the training quarters.

**Origin-observable** labels use information known at the origin quarter o (rows ≤ o).
**Realized** labels use the nine-quarter window o+1 … o+9 and are hindsight. They are kept separate everywhere in the outputs and must never be used as a forecaster's real-time regime.

## 1. Regime axes

Each axis is a small set of levels. Axes are reported one at a time (marginal), not as a cross-product, because 20 origins cannot fill a cross-product.

### 1a. Rate regime (3-month Treasury)

Series: `3-month Treasury rate` in `2025-Table_1A_Historic_Domestic.csv`, the same series the frozen model uses (pp, quarterly).

| Axis | Definition | Levels |
|---|---|---|
| RATE_O (origin) | d4 = r3m(o) − r3m(o−4), pp | rising: d4 > +0.50; falling: d4 < −0.50; little change: otherwise |
| RATE_R (realized) | Δ = mean(r3m over o+1…o+9) − r3m(o), pp | rising: Δ > +0.50; falling: Δ < −0.50; little change: otherwise |

The ±50 bp cut-off is the one used in `research_training_20261122/followup/README.md`, Checkpoint 15.

### 1b. Equity regime (Dow Jones Total Stock Market Index level)

Series: `Dow Jones Total Stock Market Index (Level)` in the same table (the frozen model's equity series).

| Axis | Definition | Levels |
|---|---|---|
| EQ_O (origin) | trailing simple 4-quarter return R4 = P(o)/P(o−4) − 1 | bull: R4 > +10%; bear: R4 < −5%; neutral: otherwise |
| EQ_R (realized) | annualized return over the window, (P(o+9)/P(o))^(4/9) − 1 | bull: > +10%; bear: < −5%; neutral: otherwise |

The realized window is annualized so that it uses the same thresholds as the trailing four-quarter return.

### 1c. Balance-sheet regime (total assets, `Morgan_Stanley_Balance_Sheet.csv`, "Total assets")

| Axis | Definition | Levels |
|---|---|---|
| BS_O (origin) | trailing 4-quarter growth g4 = A(o)/A(o−4) − 1 | fast expansion: g4 ≥ +10%; moderate: 0 ≤ g4 < +10%; contracting: g4 < 0 |
| BS_R (realized) | annualized growth over the window, (A(o+9)/A(o))^(4/9) − 1 | same three levels, same thresholds |

### 1d. Cycle regime (optional, real GDP)

| Axis | Definition | Levels |
|---|---|---|
| CYC_O (origin) | trailing 4-quarter real GDP growth to q(o−1), from the vintage available at origin o (`philadelphia_real_gdp_vintages.csv`) | above-trend: ≥ +2.0%; below-trend: < +2.0% |
| CYC_R (realized) | annualized growth over the nine GDP steps o−1 → o+8, from FRED GDPC1 (latest vintage) | above-trend: ≥ +2.0%; below-trend: < +2.0% |

The GDP steps match the nine forecast quarters, because the NIR equation uses the GDP driver lagged one quarter.

## 2. Pre-registered finding tests (per origin)

Notation: e = F − A is the frozen forecast error over nine quarters, in bn (positive = over-forecast). "Holds" means the stated condition is met at that origin. The regime summary reports, by level, how many origins hold each test and the median size.

| ID | Finding (from DIAGNOSIS.md) | Test per origin | Holds if |
|---|---|---|---|
| T1 | Balance-sheet scale is a large NIR error source | S = Σh (r_o/100)(A(o+h) − A(o)); r_o = mean of 100·NIR/A over the 32-quarter origin window; closure = S/(A−F) | closure ≥ 0.25 (S has the sign that closes the miss) |
| T2 | Miss sits in trading (A220), C888 or brokerage (C886) | line growth vs flat base: Σh (L(o+h) − L(o)), for A220 = `nir_trading`, C888 = `nir_investment_banking`, C886 = `nir_brokerage`, other = total NIR − those three | largest-|growth| line is recorded (one of four); report which |
| T3 | Realized inputs remove little of the NIR miss (structure dominates) | Shapley share of all-six-realized inputs, NIR: s_in = Shapley(total)/(A−F) | \|s_in\| < 0.50 |
| T4 | Equity channel (hindsight) helps | Shapley share of realized equity alone, NIR: s_eq = Shapley(equity)/(A−F) | s_eq ≥ +0.10 |
| T5 | GDP term is systematically harmful | g = Σh of the GDP contribution to the NIR forecast, averaged over the two GDP specifications; harmful if \|e − g\| < \|e\| | harmful |
| T5b | GDP coefficient negative | sign of the fitted GDP coefficient, both specifications, at origin | both negative |
| T6 | Level anchor is harmful | a = Σh (mean8 − NIR(o))/2 = 4.5·(mean8 − NIR(o)); harmful if \|e − a\| < \|e\| | harmful |
| T7 | AR path dominates the NIE miss | 0.75·Σh(compact − NIE_act) as a share of the NIE error | share ≥ 0.50 |
| T8 | Compensation tracks revenue | (a) realized comp/(NIR+NII) within ±0.05 of the model's share; and (b) \|bridge error with realized revenue\| < \|AR-path error\| | both (a) and (b) |
| T9 | Net NII is small only because gross lines offset | \|e_NII\| < 0.25·max(\|e_II\|, \|e_IE\|) | holds |
| T10 | Gross lines carry the scale omission | scale share of gross lines: Σh II(h)·(A(o+h)/A(o) − 1) − Σh IE(h)·(L(o+h)/L(o) − 1), and its closure of the gross error | reported (no threshold; descriptive) |

Sign convention: positive = forecast above actual. "Closure" = the part of the miss the piece would remove if added to the forecast (positive when it moves the forecast toward the actual).

## 3. Reporting

- Counts per regime level for each axis (origin-observable and realized separately).
- For each finding and level: number of origins that hold, out of the origins at that level, the median size, and the sign.
- Origins are overlapping nine-quarter windows, so counts are not independent. This is stated in the results.

## 4. Scope limits, fixed in advance

- The frozen spec needs a 32-quarter window and archived GDP and ALFRED vintages. Both begin at the 2017 Q2 origin. The two earlier origins the window allows (2016 Q4, 2017 Q1) cannot be replayed on archival inputs, so they are not run. Running them on latest-vintage inputs would change the specification.
- Realized inputs use the latest vintages (training data only), not ALFRED vintages. This is the same convention as the diagnosis.
- Rates and the net-interest path are held at the frozen values in every counterfactual, as in the diagnosis.
