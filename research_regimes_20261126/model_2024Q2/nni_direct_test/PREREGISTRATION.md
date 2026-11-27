# PREREGISTRATION — N1: direct NNI forecast with F's own driver set

Written 2026-11-27, **before** any N1 forecast, score, regime row or NNI error was computed. Scripts and outputs for this test are in this folder; nothing has been run for N1 when this file was written.

Parent specification: `research_regimes_20261126/model_2024Q2/SPEC_V2.md` (SHA-256 `9d7e9de3f7e91a925b75b46076f2fcc98c9e00a31179148a7fc38209c1fa8f0e`). Conventions and the reproduction procedure are taken from the accepted K test (`research_regimes_20261126/model_2024Q2/k_test/`), and its code is reused.

Prior test, not used for selection: `research_drivers_20261126/hypothesis_tests/RESULTS.md` (NNI modelled with small market VARs; lost to F). That test did not give the NNI equation F's macro drivers. This test does.

## 1. Question

Does forecasting net non-interest income NNI = NIR − NIE directly, using F's own NIR driver set and machinery, beat F's four-component PPNR forecast on the 180 training cells (20 origins × 9 leads, origins 2017 Q2 – 2022 Q1)?

## 2. Base model F (unchanged)

F = Checkpoint 13, row `GDP, credit and labor vintages` of `research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv`. Computed by `precompute(o, targets, origin_controls = quarterly_controls(o))` from `research_training_20261122/followup/origin_model.R` and `alfred_control_inputs.R`, with window 32, nine leads, and `net_method = "Damped margin change"` (default). F's 180 "As-of credit and labor" cells and its nine 2024 Q2 component forecasts must be reproduced within 1e-8 USD bn before any N1 result is scored.

## 3. The single candidate: N1

**Target.** NNI_t = NIR_t − NIE_t in USD bn per quarter, where NIR and NIE are the "Total noninterest income" and "Total noninterest expense" columns of `data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv` divided by 1e6 (the `bank` construction at `origin_model.R:34`). These columns are already quarterly. F uses them without de-cumulation. Only BHCK4135 (compensation) is year-to-date, and F de-cumulates it, but that series does not enter N1.

**Equation.** The NIR forecasting call in F, with the income argument changed from NIR to NNI:

```
rev <- forecast_nir_from_gdp(income = NNI[1:o], equity_return = equity[1:o],
                             controls = quarterly_controls(o), firm_quarters = q[1:o],
                             gdp = vintage_o, window = 32,
                             future_equity_return = rep(0, 9),
                             future_gdp_growth = NULL, nonnegative_gdp = FALSE,
                             control_shifts = NULL)
NNI_N1 = rev$Forecasts[["GDP gap average"]]
```

`vintage_o` is `gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]`, with the two checks from `precompute` (at least 120 rows; last quarter = q[o−1]). `equity`, `q`, `gdp` and `quarterly_controls` are the objects F uses. Same regressors: intercept, equity term (future equity return = 0), lagged NNI change, archived credit, vacancies and wage controls, and the two GDP-gap terms (the "2% gap change" and Hamilton sub-equations), averaged as in F. Same 32-quarter window. Same level anchor, (income[o] + cumsum(increments) + mean(last 8 income values)) / 2, applied to NNI. No other post-processing.

**Accounting identity (fixed).**
- NII_N1 = II_F − IE_F, with II_F and IE_F taken unchanged from F's `precompute` output.
- NIR_N1 = NIR_F (F's NIR forecast, unchanged).
- NIE_N1 = NIR_F − NNI_N1.
- PPNR_N1 = II_F − IE_F + NIR_F − NIE_N1 = NII_F + NNI_N1.

**Nothing else.** No other variants, no tuning, no re-weighting, no change to window, leads, controls or the equity assumption.

## 4. Mapping of F's NIR code to N1 (every NIR-specific place)

| Location | What it does for NIR in F | N1 treatment |
|---|---|---|
| `origin_model.R:93` | passes `bank$NIR[known]` as `income` to `forecast_nir_from_gdp` | pass `NNI[known]` = `bank$NIR[known] − bank$NIE[known]` |
| `origin_model.R:96` | `nir <- rev$Forecasts[["GDP gap average"]]` | `NNI_N1 <- rev$Forecasts[["GDP gap average"]]` (the NNI forecast) |
| `gdp_revenue_model.R:58–104` (`forecast_nir_from_gdp`) | function name says "nir", but the body only uses its `income` argument (differences, lags, level anchor). No NIR-named object inside. | Called unchanged with NNI as `income`. Name kept; it is a generic income-equation function. |
| `origin_model.R:98–106` (`delta`, `beta`, `compact`) | NIE AR path (`diff(bank$NIE)`) | not used by N1 (NIE is a residual, see identity above) |
| `origin_model.R:108–125` (`pct`, `share`, `cpi_path`, `other`, `cost_forecast`) | compensation-share cost bridge built on `nir + n` | not used by N1 |
| `origin_model.R:126` (`nie <- .75 * compact + .25 * cost_forecast`) | F's NIE forecast | replaced by the identity NIE_N1 = NIR_F − NNI_N1 |
| `origin_model.R:75–87` (II, IE, NII) | net interest block | unchanged (NII_F) |

Two checks in the code: the call in F's NIR path and the N1 call share one function. A reproduction check (R1c in the test script) passes `bank$NIR` to the same call at the 2024 Q2 origin and confirms that it reproduces F's NIR bitwise. This confirms the call is equivalent to F's NIR path. Any step that cannot be mapped unambiguously stops the test (section 9).

## 5. Pre-registered decision rule (SPEC_V2 Sol 6, applied mechanically)

N1 replaces F **only if all three hold**, comparing N1 with F's unrounded values on the same 180 paired cells (join on origin, target and lead, require all 180 pairs):

- (a) pooled PPNR MAE_N1 < 0.690385708155218 bn (F's unrounded value, reproduced in this run),
- (b) pooled PPNR MAPE_N1 < 19.1557144742054 % (F's unrounded value, reproduced in this run),
- (c) for every target calendar year Y in 2017…2024, with the cells of year Y omitted (no refit, same predictions), the pooled PPNR MAE difference N1 − F stays strictly negative.

Otherwise **F stays**. PPNR MAPE = mean of cell absolute percentage errors, 100 × |forecast/actual − 1|, using actual PPNR (all nonzero, minimum must exceed 0).

## 6. Descriptive only (no votes, cannot change the decision)

- Origin wins (per origin: N1 PPNR MAE and MAPE below F's), counts out of 20.
- PPNR MAE and MAPE for leads 1–4 vs 5–9, and per lead.
- NNI MAE and bias for N1, compared with F-implied NNI = NIR_F − NIE_F (the earlier descriptive figure was MAE 0.654; this run recomputes it).
- Regime groups as in `research_regimes_20261126/training_diagnosis/REGIMES.md` §1 (origin-observable only): RATE_O, EQ_O and BS_O, with the cut-offs given there. Realised labels are not used.
- Mean across the 20 origins of the absolute nine-quarter cumulative NNI error (N1 and F-implied), in USD bn.

## 7. Information convention

Reporting-quarter pseudo-real-time replay, as in the accepted K test (`k_test/CUTOFF_LOG.md`). Origin o uses rows 1…o of the Y-9C training file, the balance sheet, the 2025 Table 1A macro levels, the ALFRED control vintage dated q[o] and the Philadelphia GDP vintage of q[o]. Real-time availability is not claimed. See `CUTOFF_LOG.md` in this folder.

## 8. Firewall

- `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv` is not opened, printed or counted before step 5. Not even `head`.
- The training-period scripts read only the training file (62 rows, 2009 Q1 – 2024 Q2), the frozen F inputs and the macro files truncated at the training window, as in `origin_model.R`.
- The informational score (step 5) runs only after the 2024 Q2 forecasts of the selected model and of N1 are frozen and hashed.

## 9. Stop conditions

Stop and report, do not improvise, if any of the following happens:
- F's reproduction fails the 1e-8 tolerance (R2, R3) or the bitwise check (R1, R1c) fails.
- The N1 call violates one of `forecast_nir_from_gdp`'s `stopifnot`s, including |Lag coefficient| < 0.95 and the valid-row count.
- The NNI series or a PPNR_N1 cell is non-finite, or an actual PPNR is zero.
- A mapping in section 4 turns out to be ambiguous.

## 10. Steps and outputs

1. This pre-registration (`PREREGISTRATION.md`). Then `CUTOFF_LOG.md`.
2. Reproduce F: `reproduction_checks.txt`.
3. Build N1 on the 20 training origins and on the 2024 Q2 origin: `cells_N1_F_2017Q3_2024Q2.csv`.
4. Score (`scores_pooled.csv`, `scores_by_origin.csv`, `scores_by_lead.csv`, `leave_one_year_out.csv`, `regime_descriptive.csv`); apply the rule mechanically (`decision.md`, `rule_result.txt`).
5. Freeze the selected model's 2024 Q2 path and N1's 2024 Q2 path (`frozen_*_2024Q2.csv`, `sha256.txt`). Then one informational score on 2024 Q3 – 2026 Q3, labelled "Informational — previously used period" (`informational_score.md`).

Scripts: `scripts/` in this folder.
