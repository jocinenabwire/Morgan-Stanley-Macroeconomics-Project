# 2024 Q2 model — specification D (fee bridge), DRAFT for independent review (2026-11-27)

Status: **DRAFT. Not run. Not eligible for training selection or for the spent-period score until approved.**
Parent: `research_regimes_20261126/model_2024Q2/SPEC_V2.md` (accepted 2026-11-27; SHA-256 `9d7e9de3f7e91a925b75b46076f2fcc98c9e00a31179148a7fc38209c1fa8f0e`). Conventions for the information cutoff, base model F, the decision rule and the reporting are taken from SPEC_V2 unchanged unless stated here.
Reopens: `SOL_REVIEW.md` finding 4 (deferred D). Each finding-4 requirement is addressed in the section named in brackets below.

**Chronology disclosure (SOL_REVIEW finding 5 applies).** D is a retrospective specification. It was drafted after the frozen model F's result on the spent period 2024 Q3–2026 Q3 was known (`final_test_protocol/FINAL_primary/report.md`, not opened for this draft). Its design uses only training data through 2024 Q2 and the descriptive checks in `descriptive_checks.md`. No forecast, score or 2024 Q3+ value was computed to choose any element below. The only use of the spent period is the single informational score in §11.

**What D changes.** Only the NIR block. Net interest (NII), the NIE compact AR path, the compensation share, the other-cost term and the inflation path are F's. D's NIR is built from a C888 (FR Y-9C BHCKC888, fee line) forecast plus a forecast of the rest of NIR. NIE is then formed by F's existing 25% cost bridge on D's revenue, as a one-way link.

---

## 1. Information cutoff and issue date [Sol 1]

- Origin `o` is a reporting quarter. Targets are `o+1 … o+9`. If issuance falls inside lead 1, label that lead partly elapsed. A June 30 issue-date claim is ineligible, as in SPEC_V2.
- **Run label:** reporting-quarter pseudo-real-time replay. Real-time availability is not claimed for any input.
- **SEC inputs** (`fee_bridge_data/fee_bridge_inputs_quarterly.csv`):
  - Each quarter's value is taken from that quarter's own original filing. For Q1–Q3 this is the 10-Q. For Q4 it is the 10-K annual value less the three original 10-Q values for Q1–Q3, as the CSV records it. No later comparative column is used.
  - Availability is the filing date in `filing_date`. Observed Q1–Q3 10-Q lags are 32–36 days (median 34). Observed Q4 10-K lags are 53–61 days (median 57). See `descriptive_checks.md` §9.
  - Under the replay label, origin-quarter SEC values are included even when filed after issuance. The filing date is recorded for each value. A filing-date screen is an open choice (§14, O4).
- **Y-9C inputs** (`y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv`): one bulk retrieval, no filing or release timestamp. Public availability is **unverified**, exactly as for F's bank inputs. Disclosed, not corrected.
- **Balances** (fee-based client assets, period end) use the quarter's own filing. Q4 balances come from the 10-K. The IR-release Q4 additions in the older fee-assets extract are flows and segment revenues. D does not use them.
- **Macro inputs** are F's: archived Philadelphia Fed GDP vintages, SPF, and ALFRED control vintages dated `q[o]` (`alfred_control_inputs.R`).
- **Nothing dated after the origin** is used. The 2024 Q3–2026 Q3 rows in the source files are not read by any D step before §11.

## 2. Base model F [Sol 2]

- F = Checkpoint 13, row `GDP, credit and labor vintages`. Computed by `precompute(o, targets, origin_controls = quarterly_controls(o))` from `research_training_20261122/followup/origin_model.R` (`precompute`, lines 45–126), with window 32 and nine leads. Net interest uses the default `net_method = "Damped margin change"`.
- **Reproduction gate (before any D result):** reproduce F's 180 "As-of credit and labor" cells (`research_training_20261122/followup/alfred_control_forecasts.csv`) and its nine 2024 Q2 component forecasts (`frozen_macro_vintage_forecasts_2024Q2.csv`, "GDP, credit and labor vintages") within 1e-8 USD bn, following the R1–R3 checks in `k_test/run_k_test.R`.
- **Unrounded F references** (from `k_test/scores_pooled.csv`, row F): PPNR MAE **0.690385708155218 bn**; PPNR MAPE **19.1557144742054 %**.
- **Implementation of intermediate objects.** D reads F's internal objects from a copy of `precompute` that returns `compact`, `n`, `share`, `other` and `inflation_factor`. The copy changes only the return statement. F itself is not edited. This follows the `precompute_w` pattern of `k_test/run_k_test.R`. Reproduction must hold for the copy before use.

## 3. Data (exact definitions)

Notation: `q` is a reporting quarter. Units are USD bn unless marked. Y-9C income fields are YTD in USD thousands in the raw source.

| Symbol | Definition | Source and column | Used by |
|---|---|---|---|
| `NIR_q` | Consolidated quarterly total noninterest income. `Q1 = YTD_Q1/1e6`; `Q2–Q4 = (YTD_q − YTD_{q−1, same year})/1e6`. Equals the training column `Total noninterest income`/1e6 (max |diff| 0 thousand, checked). | Y-9C `BHCK4079` | REST, F |
| `C_q` (C888) | Same conversion as `NIR_q`, applied to `BHCKC888`. Equals CSV `fr_y9c_bhckc888_value` (USD mn) to 0 mn, checked for 2014 Q1–2024 Q2. | Y-9C `BHCKC888` | C888_D, C888_CF, REST |
| `IB_q` | SEC Institutional Securities (IS) investment banking revenue (advisory + equity and fixed-income underwriting), USD mn/1000. | CSV `is_investment_banking_revenue_value`; filing dates in `filing_date` | IB part |
| `Res_q` | `C_q − IB_q`. This is the **IS-line residual**, defined by D. It is not the CSV column `c888_less_consolidated_...`, which uses the consolidated line (§4). | Derived | Asset part |
| `FBA_q` | WM fee-based client assets, period end, USD bn. | CSV `wm_fee_based_client_assets_value` (2014 Q2 onward) | Asset part |
| `AVG_q` | `(FBA_{q−1} + FBA_q)/2`, defined only under §7. | Derived | Asset part |
| `REST_q` | `NIR_q − C_q`, the Y-9C-only rest of NIR. | Derived from the two Y-9C series | REST forecast |
| `II, IE, NIE, NIR` (bank outcomes) | As in `origin_model.R`. | Training file `data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv`, /1e6 | F |
| `COMP_q` (BHCK4135) | Compensation, YTD→quarterly as in F | Y-9C | F only |
| Descriptive only | WM asset-management revenue (`wm_asset_management_revenue_value`), IM asset-management and related fees (`im_asset_management_and_related_fees_value`), IM AUM, consolidated IB (`consolidated_investment_banking_revenue_value`), IS advisory (`is_advisory_revenue_value`), reported WM fee rate (`wm_reported_fee_based_asset_fee_rate_value`), CSV residual column | CSV | Not used in any D forecast |

All D inputs are filtered to `report_period ≤ 2024-06-30` at read time. The source files physically contain later rows. Those rows are not printed, not stored and not used.

## 4. Decomposition of C888 [Sol 1]

Identity by construction:

```
C_q = IB_q + Res_q
```

The IB part is the SEC IS line, following the brief. The residual is the arithmetic remainder. The residual is not an identified advisory numerator, and the IB part is not Y-9C's own IB component. The evidence below is from `descriptive_checks.md`.

- **IS vs consolidated IB.** The IS line is smaller than the consolidated SEC IB line in all 42 quarters (by 66–227 mn). D uses the IS line. The CSV residual column (consolidated basis) is not used.
- **Residual vs WM asset-management revenue (WM-only quarters, 2014 Q1–2020 Q3, n = 16).** `Res/WM AM` has mean 0.987 (range 0.891–1.097).
- **Residual vs WM AM + IM fees (2021 Q1–2024 Q2, n = 14).** `Res/(WM AM + IM fees)` has mean 0.851 (range 0.808–0.869). Level correlation 0.964. Correlation of quarterly log changes 0.882 (n = 13).
- **Post-EV overlap.** `(Res − WM AM)/IM fees` has mean 0.457 (range 0.339–0.547). The residual is therefore not simply WM AM plus IM fees. Part of the IM fee base sits outside C888, or the two lines differ in scope. This is not resolved.
- **Advisory share.** Advisory is a mean 0.40 of IS IB (range 0.18–0.60). An advisory-only numerator would leave on average 60% of IS IB, which is underwriting, inside the residual. Y-9C line 5(d)(2) includes underwriting, so the brief's definition is kept (§14, O1).

**Mapping limits (stated, not corrected):** (i) C888 and the SEC lines are different reporting perimeters and accounting bases. (ii) The residual mixes WM and IM asset fees, deal and consulting fees, and any other C888 items. (iii) The rate in §6 is applied to WM fee-based assets, but part of the residual moves with IM AUM, which is not in that base.

## 5. IB part forecast [Sol 4]

```
IB_hat(o, h) = (1/4) × Σ_{q ∈ W(o)} IB_q        for h = 1..9, flat
W(o) = { o−3, o−2, o−1, o }
```

No estimated parameters. Justification from training-only properties (`descriptive_checks.md` §8):

- **Seasonal indices** by quarter of year, 2014–2023: Q1 0.951, Q2 1.023, Q3 0.976, Q4 1.051. The maximum deviation from 1 is 5%. A trailing four-quarter mean contains each quarter of the year exactly once, so it carries no seasonal bias for any target quarter.
- **Persistence:** IB autocorrelation is 0.75 at lag 1 and 0.20 at lag 4. The most recent year is therefore the relevant information set. A single quarter would carry its own seasonal index and quarterly noise.
- **Rejected:** an F-style regression on IB. It would add estimated parameters with no training-only reason to expect a better level.

## 6. Asset-driven residual [Sol 2]

**Rate-eligible quarter** (see §7): `q ∉ {2020 Q4, 2021 Q1}`, with `AVG_q` defined and both `FBA_{q−1}` and `FBA_q` present.

**Origin eligibility:** `Eligible(o)` holds iff every `q ∈ W(o)` is rate-eligible.

**Rate (primary):** ratio of four-quarter sums, quarterly.

```
r(o) = [ Σ_{q ∈ W(o)} Res_q ] / [ Σ_{q ∈ W(o)} AVG_q ]     (dimensionless, quarterly)
annualized = 4 × r(o)
```

**Flat asset path.** FBA is held at its origin level for all leads. This is consistent with F, which uses a zero future equity return. Then the average balance for every forecast quarter is `FBA_o`.

**Residual forecast:**

```
Res_hat(o, h) = r(o) × FBA_o                      if Eligible(o)          [primary]
Res_hat(o, h) = (1/4) × Σ_{q ∈ W(o)} Res_q        otherwise               [fallback]
```

**C888 forecast:**

```
C888_D(o, h) = IB_hat(o) + Res_hat(o, h)
```

Flat in `h`. There is no seasonal or growth term in the C888 path.

**Sparse-history fallback.** The four-quarter rate needs five consecutive balances, which gives four `AVG` values. If that is not available, or any window quarter is not rate-eligible, the fallback in the second line above applies. No early origin receives a special rule. At the 2017 Q2 origin, 13 quarter-end balances exist (2014 Q2–2017 Q2). The required window (2016 Q2–2017 Q2) is complete, so the sparse-history fallback is not binding for any training origin.

**Identities (exact, used for the benchmark, §10):**

```
Primary:   C888_D(o,h) − C888_CF(o) = (1/4)·Σ_{q∈W} Res_q × ( FBA_o / ((1/4)·Σ_{q∈W} AVG_q) − 1 )
Fallback:  C888_D(o,h) = C888_CF(o)                                      (exact)
```

Here `C888_CF(o) = (1/4) Σ_{q∈W(o)} C_q`. The primary identity follows because `r(o)·FBA_o = mean(Res)/mean(AVG) × FBA_o`.

## 7. E*TRADE and Eaton Vance treatment [Sol 3]

Predeclared, using the public closing dates in `fee_bridge_data/definitions_and_breaks.md`.

- **E*TRADE, closed 2 October 2020.**
  - 2020 Q3 is pre-close. No pre-close balance or residual is recast onto the post-close perimeter.
  - 2020 Q4 is the first quarter-end after close. Its `AVG_2020Q4` is the midpoint of a pre-close opening balance and a post-close closing balance. The scopes disagree, so the prior close is not used as an opening proxy. `AVG_2020Q4` is therefore undefined, and 2020 Q4 is not rate-eligible.
  - 2021 Q1 uses the post-close 2020 Q4 balance as its opening, so `AVG_2021Q1` is defined.
- **Eaton Vance, closed 1 March 2021.** Eaton Vance adds IM fees and IM AUM. It does not change WM fee-based assets, so it enters only through the numerator.
  - 2021 Q1 contains about one month of acquired IM fees. It is treated as a transition quarter and is not rate-eligible.
  - From 2021 Q2 the numerator and the denominator are both on the post-Eaton Vance perimeter.
- **No adjustment.** IM fees are not subtracted. The extract has no IM fee series before 2021 Q1, so a consistent pre-acquisition residual cannot be built.
- **Straddling windows.** A window `W(o)` that contains 2020 Q4 or 2021 Q1 is ineligible, and the fallback applies. In the training panel this covers origins 2020 Q4, 2021 Q1, 2021 Q2, 2021 Q3 and 2021 Q4 (5 of 20). The primary rate applies at the other 15 training origins (2017 Q2–2020 Q3, 14 origins, and 2022 Q1).
- **Fallback caveat.** The fallback C888 level is the observed consolidated trailing mean, with no perimeter adjustment. It therefore lags the Eaton Vance step for those five origins. This is a known weakness (§13, item 6).

## 8. Rest of NIR [Sol 5]

```
REST_hat(o, h) = forecast_nir_from_gdp(
    income = REST_q for q ≤ o,
    equity_return = equity[1:o],
    controls = quarterly_controls(o),
    firm_quarters = q[1:o],
    gdp = vintage_o,                       # gdp[gdp$Vintage == q[o], c("Quarter","Real_GDP")]
    window = 32,
    future_equity_return = rep(0, 9),
    future_gdp_growth = NULL, nonnegative_gdp = FALSE, control_shifts = NULL)$Forecasts[["GDP gap average"]]

NIR_D(o, h) = C888_D(o, h) + REST_hat(o, h)
```

- The function is `gdp_revenue_model.R:58` (`forecast_nir_from_gdp`), called unchanged. Only the `income` argument changes from `bank$NIR` to `REST`. This is the same re-targeting used by `nni_direct_test/PREREGISTRATION.md` §3–4.
- Window 32. For origin 34 this covers 2009 Q3–2017 Q2. Y-9C C888 covers that range, so the window is complete.
- **Positivity:** `REST_q` is positive in all 62 training quarters (minimum 1.52 bn).
- **Stop rule.** F's checks in `forecast_nir_from_gdp` and `project` apply unchanged (`|Lag coefficient| < 0.95`, at least `window − 3` valid rows, polynomial rank and stability). If any check fails for any origin, the run stops and is reported. No substitution is made.

## 9. NII and the 25% cost bridge [Sol 6]

One-way link. D's NIR never feeds back into NII, the compact path, the share, the other-cost term or inflation.

```
NII_F(o,h)  = II_F(o,h) − IE_F(o,h)                         [F, unchanged]
NIE_D(o,h)  = 0.75 × compact_F(o,h)
              + 0.25 × [ share_F(o,h) × ( NIR_D(o,h) + NII_F(o,h) ) + other_F(o) × inflation_F(o,h) ]
PPNR_D(o,h) = NII_F(o,h) + NIR_D(o,h) − NIE_D(o,h)
```

- `compact_F`, `share_F`, `other_F`, `inflation_F` and `NII_F` are F's own objects, as defined at `origin_model.R:103` (`compact`), `:108–112` (`pct`, `share`), `:123` (`other`), `:124` (`inflation_factor`), `:75–87` (II, IE, `n`).
- In F the cost forecast is `share × (nir + n) + other × inflation` (`origin_model.R:125`). D substitutes `NIR_D` for `nir` and nothing else.
- `share_F` uses the historical share of NIR plus NII. It is not recalculated from D's forecast.

## 10. Benchmark: C888 carry-forward [Sol 7]

```
C888_CF(o, h) = (1/4) × Σ_{q ∈ W(o)} C_q           flat in h
NIR_CF(o, h)  = C888_CF(o, h) + REST_hat(o, h)     [same REST forecast as D]
NIE_CF, PPNR_CF: same §9 bridge with NIR_CF
```

- **Why the origin 4-quarter mean and not the origin value.** The 4-quarter mean is the level D reduces to in the fallback origins (§6 identity). It is seasonally neutral, like the IB part. A single-quarter value would carry its own quarter-of-year index (±5%) and quarterly noise.
- **What the comparison isolates.** `D − CF` in primary origins is exactly the asset scaling term in §6. Both use the same REST forecast and the same bridge, so the difference is attributable to the asset path and nothing else.
- **Role.** Descriptive only. CF cannot change the decision in §11.

## 11. Evaluation and decision rule [Sol 6; SPEC_V2 decision rule]

**Cells.** Origins `o = 34 … 53` (2017 Q2–2022 Q1, the same 20 training origins as F), 32-quarter windows, nine leads, 180 cells. Join F and D on (origin, target, lead). Require all 180 pairs.

**Metrics.** PPNR MAE in USD bn. PPNR MAPE = mean of `100 × |PPNR_D/PPNR_A − 1|` over cells with nonzero actuals (minimum |PPNR_A| checked > 0).

**Decision.** D replaces F **only if all three hold**:

1. Pooled PPNR MAE_D < **0.690385708155218** bn.
2. Pooled PPNR MAPE_D < **19.1557144742054** %.
3. For every target calendar year `Y ∈ {2017, …, 2024}`, with all cells of target year `Y` omitted in turn (no refit, same predictions), pooled MAE_D − MAE_F stays strictly negative.

Otherwise F stays. A cell is assigned to the year of its target quarter.

**Descriptive only (cannot change the decision):**

- Pooled PPNR metrics for CF, and CF − F, and D − CF.
- Origin wins: D vs F, and CF vs F, each out of 20, on origin-level PPNR MAE.
- Regime counts `RATE_O` and `EQ_O`, using the origin-observable definitions of `k_test/run_k_test.R` §4 (`RATE_O`: 4-origin change in the short rate, above +0.5 pp rising, below −0.5 pp falling, else little change. `EQ_O`: 4-origin equity return, above +10% bull, below −5% bear, else neutral). Realized labels are not used.
- Lead splits 1–4 and 5–9.
- Component MAE and bias for NIR, NIR_CF, NIE, II, IE and NII. The C888 and REST components are reported separately against their actuals.
- Mean across the 20 origins of the absolute nine-quarter cumulative C888 error (USD bn), for D and CF, and of NIE, as in SPEC_V2 Sol 7.

**Informational score (once, last).** After the training decision, freeze with SHA-256: this specification, all scripts, the training outputs, the decision file, and the selected 2024 Q2 path (F or D). Then score that path once over the nine fixed leads of the spent period, using the metric definitions of the prior test protocol. Label it "Informational — previously used period". The score does not change the specification or the decision.

## 12. Procedure and firewall

1. Review of this specification. Approval is required before any D forecast or score is computed.
2. Freeze this file and the scripts (SHA-256). Record the freeze in `sha256.txt`.
3. Reproduce F (R1–R3) and the copy of `precompute` (§2).
4. Build C888_D, C888_CF and REST_hat, then NIR_D and PPNR_D, on the 20 training origins. Record each origin's eligibility flag (primary or fallback).
5. Score under §11. Write the decision file.
6. Informational score under §11, only for the selected path.

**Firewall.** Training-period scripts read only the training file (62 rows, 2009 Q1–2024 Q2), the Y-9C and fee-bridge sources filtered to `≤ 2024-06-30` at read time, and F's frozen inputs. No file in `final_test_protocol/` or `data_splits/test_*` is opened before step 6.

## 13. Known weaknesses

1. **The residual is an arithmetic remainder.** `C888 − SEC IS IB` mixes Y-9C and SEC perimeters and accounting bases. It is not an identified advisory numerator. Post-EV it exceeds WM AM by 0.34–0.55 × IM fees (§4).
2. **The asset mechanism is small.** Across the 15 primary origins, the scaling term changes C888 by −2.8% to +6.4% of the carry-forward level (mean absolute 3.9%; `descriptive_checks.md` §7). D is therefore close to CF by construction. A D-beats-F result could come from the C888 level or the REST machinery rather than from the asset link. CF is required so the reader can see this.
3. **Fee-rate drift lags.** The annualized rate fell from 102.7 bps (2021 Q2) to 84.5 bps (2024 Q2) on the post-EV perimeter. A four-quarter window lags that drift, so a flat C888 path overstates C888 when the rate is falling.
4. **Rate applied to the wrong base after Eaton Vance.** The rate is set against WM fee-based assets. Part of the residual moves with IM AUM, which is not in that base (§4).
5. **C888 is flat across leads.** Neither the IB part nor the residual has a seasonal or growth term, so the Q1 (0.951) and Q4 (1.051) indices are not captured.
6. **Five of 20 training origins fall back to the carry-forward** (2020 Q4–2021 Q4), so D equals CF there by construction. For these origins the C888 level lags the Eaton Vance step (§7).
7. **Vintages.** Y-9C values have no verified public availability (as for F). SEC values use filing dates, which are conservative for the Q4 10-K values (median 57 days). The replay is not real-time.
8. **REST machinery on a new series.** F's NIR equation was not validated on rest-of-NIR. Its GDP-sign instability (`SPEC_DRAFT.md` evidence) may apply. The only safeguard is the stop rule in §8.
9. **Post-hoc design and a dependent panel.** D was proposed after the spent result. The 20-origin panel is the same panel F was chosen on (SOL_REVIEW finding 6). The choices (IS line, four-quarter window, the 2020 Q4 and 2021 Q1 exclusions) were fixed from ratio-level training properties and coverage, not from forecast accuracy. The timing is disclosed.
10. **Single rate window.** Only one window length is specified. No sensitivity is pre-registered.

## 14. Open design choices (not settled here; recommended default in bold)

- **O1. Residual basis.** **IS line (used)**, per the brief. Alternatives: the CSV consolidated basis (differs by 66–227 mn per quarter), or advisory-only (leaves ~60% of IS IB in the residual).
- **O2. Rate window length.** **Four quarters (used)**, because the rate drifts and a longer window straddles more closings. Eight quarters would make more origins ineligible.
- **O3. Fallback level.** **C888 four-quarter mean (used)**. An EV-adjusted level would need an IM fee series before 2021 Q1, which the extract does not have.
- **O4. Filing-date screen for origin-quarter SEC values.** **No screen (used), replay label.** A screen would force the fallback for every Q4 origin, because the 10-K arrives about 57 days after quarter end.
- **O5. Splitting the residual into WM and IM bases.** Not possible before 2021 Q1. **Not used.**
- **O6. Seasonal adjustment of the IB part or the residual.** **Not used**, because seasonal indices are within ±5% and the trailing mean is neutral.

## 15. Question for the reviewer

Should the five fallback origins (2020 Q4–2021 Q4, where D equals the carry-forward by construction) stay inside the 180-cell decision as specified, or do you require an EV-adjusted fallback level before approval? An EV-adjusted level cannot be built from the current extract (see O3).
