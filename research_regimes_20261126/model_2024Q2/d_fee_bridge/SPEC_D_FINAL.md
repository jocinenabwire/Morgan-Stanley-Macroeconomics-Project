FINAL — draft + SOL_REVIEW_D findings 1–7 applied verbatim; written before any D/CF/F score

# 2024 Q2 model — specification D (fee bridge), DRAFT for independent review (2026-11-27)

D is eligible for a single training-only comparison as a composite C888 proxy under this amendment to SPEC_V2. An identified advisory-fee bridge and K+D remain deferred. Retain total SEC IS investment banking revenue in the subtraction. `Res = C888 − IS_IB` is an arithmetic remainder spanning two reporting bases. Call `r` the composite residual-to-WM-FBA ratio. Report the pre-Eaton Vance comparison as quarters with reported WM asset-management revenue and unavailable IM fees. The excess over WM asset-management revenue is a descriptive gap. It cannot allocate fees between Y-9C lines or establish IM exposure. Use one WM asset base for this proxy. Coverage and scope do not support a WM/IM split on the paired panel. Before proposing an identified bridge, document a dated WM advisory numerator mapped to C888 and forecast the remaining deal, IM and other C888 items separately.
Parent: `research_regimes_20261126/model_2024Q2/SPEC_V2.md` (accepted 2026-11-27; SHA-256 `9d7e9de3f7e91a925b75b46076f2fcc98c9e00a31179148a7fc38209c1fa8f0e`). Conventions for the information cutoff, base model F, the decision rule and the reporting are taken from SPEC_V2 unchanged unless stated here.
Reopens: `SOL_REVIEW.md` finding 4 (deferred D). Each finding-4 requirement is addressed in the section named in brackets below.

**Chronology disclosure (SOL_REVIEW finding 5 applies).** D is a retrospective specification. It was drafted after the frozen model F's result on the spent period 2024 Q3–2026 Q3 was known (`final_test_protocol/FINAL_primary/report.md`, not opened for this draft). Its design uses only training data through 2024 Q2 and the descriptive checks in `descriptive_checks.md`. No forecast, score or 2024 Q3+ value was computed to choose any element below. The only use of the spent period is the single informational score in §11.

**What D changes.** Only the NIR block. Net interest (NII), the NIE compact AR path, the compensation share, the other-cost term and the inflation path are F's. D's NIR is built from a C888 (FR Y-9C BHCKC888, fee line) forecast plus a forecast of the rest of NIR. NIE is then formed by F's existing 25% cost bridge on D's revenue, as a one-way link.

---

## 1. Information cutoff and issue date [Sol 1]

Run a reporting-quarter pseudo-real-time replay. Keep observations through report quarter `o` and targets `o+1…o+9` for F, D and CF. Keep F’s archived Philadelphia Fed GDP and SPF conventions, its origin-quarter-end ALFRED vintage and its frozen historical macro inputs. In this diagnostic, the origin-quarter original SEC 10-Q or 10-K filing date is the SEC source cutoff `T_SEC(o)`. Use an SEC input only after matching the metric, current-period table, reporting scope and supporting filing accession to a document public by `T_SEC(o)`. For derived Q4 IS IB, date the value at the latest of the four supporting filing dates. Keep the four inputs and check their scope before subtraction. Use the original filing vintage for this comparison. Keep the unknown restatement flag and leave first-public dates blank where unverified. The SEC cutoff does not establish first-public Y-9C availability or issuance for F, D or CF. Log `T_SEC(o)`, the dated source for every required SEC input, the SEC and acquisition eligibility flags, and Y-9C public date and source vintage as unverified. For lead 1, report whether the SEC cutoff falls in that quarter and leave actual issue status unknown. Apply no date-after-quarter-end ban to an original SEC filing for an eligible report period. Exclude later comparative values and releases that do not match the exact metric, scope and value. Before an issue-date or operational claim, audit the exact Y-9C vintages and public dates, screen D’s SEC inputs against the documented F issue date and recompute the paired F reference on the common admissible bank data. A 10-Q/10-K lag, a regulatory submission deadline and a bulk retrieval date do not establish that issue date.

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

Use training-only inputs or bounded reads of the chronological extracts that stop on the 2024-06-30 row. Assert expected counts, unique consecutive report dates and exact cutoff date before computing. Anchor each fit and each asset calculation to the current origin’s prefix. Audit inputs without reading spent-period rows or reports. The descriptive script’s existing filter retained a training-only table after iterating its source CSVs. Use a bounded reader for any rerun under this firewall.

## 4. Decomposition of C888 [Sol 1]

Identity by construction:

```
C_q = IB_q + Res_q
```


- **IS vs consolidated IB.** The IS line is smaller than the consolidated SEC IB line in all 42 quarters (by 66–227 mn). D uses the IS line. The CSV residual column (consolidated basis) is not used.

## 5. IB part forecast [Sol 4]

```
IB_hat(o, h) = (1/4) × Σ_{q ∈ W(o)} IB_q        for h = 1..9, flat
W(o) = { o−3, o−2, o−1, o }
```

No estimated parameters. Justification from training-only properties (`descriptive_checks.md` §8):

Use one flat forecast without seasonal adjustment. The four-quarter IS IB mean includes each calendar quarter once. The descriptive IS IB indices range from 0.951 to 1.051. This supports a simple annual-average level and leaves target-quarter seasonal errors possible. Neither residual nor total C888 seasonality was separately established. Treat flat WM FBA as the asset assumption in this test and leave flow sensitivity out. Describe any post-close ratio drift as measured historical drift, with possible forecast implications.
- **Rejected:** an F-style regression on IB. It would add estimated parameters with no training-only reason to expect a better level.

## 6. Asset-driven residual [Sol 2]

Use the primary branch only when `W(o)` contains four consecutive rate-eligible quarters, all four C888 and cutoff-admissible SEC IS IB observations are finite, and all five cutoff-admissible WM balances are finite, positive and comparable within each midpoint. For an eligible origin, use `C888_D = mean(IB over W) + sum(C888 − IB over W) / sum(AVG over W) × FBA_o`. At any ineligible origin set `C888_D = C888_CF = mean(C888 over W)` directly and record the reason. In this branch do not compute unavailable SEC subcomponents or replace them with zeros. Stop if any of the four C888 values needed for CF is missing or nonfinite, or if F or REST fails a required check. Verify bitwise equality of the constructed C888 fallback and the same CF input, finite outputs and paired PPNR identity. Never backfill a broken rate window with earlier clean quarters.

**Flat asset path.** FBA is held at its origin level for all leads. Then the average balance for every forecast quarter is `FBA_o`.

Flat in `h`. There is no seasonal or growth term in the C888 path.

**Identities (exact, used for the benchmark, §10):**

```
Primary:   C888_D(o,h) − C888_CF(o) = (1/4)·Σ_{q∈W} Res_q × ( FBA_o / ((1/4)·Σ_{q∈W} AVG_q) − 1 )
Fallback:  C888_D(o,h) = C888_CF(o)                                      (exact)
```

Here `C888_CF(o) = (1/4) Σ_{q∈W(o)} C_q`. The primary identity follows because `r(o)·FBA_o = mean(Res)/mean(AVG) × FBA_o`.

## 7. E*TRADE and Eaton Vance treatment [Sol 3]

Assign acquisition scope by observation quarter and never recast a pre-close observation. A closing after the observation-quarter end can be public by the SEC cutoff. This model holds the reporting-quarter perimeter in its projection and adds no acquisition uplift from subsequent observations. Exclude 2020 Q4 because its WM endpoints span the E*TRADE close. Exclude 2021 Q1 because the numerator contains a partial quarter of Eaton Vance despite comparable WM endpoints. From 2021 Q2 the numerator reflects the post-Eaton Vance perimeter and the denominator remains WM-only. Require four consecutive complete eligible quarters and five consecutive comparable WM balances. If a window includes either transition quarter, use the trailing four-quarter observed C888 mean directly. Keep all five acquisition fallback origins in the 180-cell comparison and report them separately. Use no EV adjustment. The fallback can blend acquisition perimeters, and the primary-origin evidence is predominantly pre-E*TRADE.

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

- **Why the origin 4-quarter mean and not the origin value.** The 4-quarter mean is the level D reduces to in the fallback origins (§6 identity).
- **What the comparison isolates.** `D − CF` in primary origins is exactly the asset scaling term in §6. Both use the same REST forecast and the same bridge, so the difference is attributable to the asset path and nothing else.
Require 180 matched F, D and CF cells with identical origin, target, lead and actuals. D wins the retrospective comparison only if pooled PPNR MAE and MAPE are both strictly below F’s unrounded reproduced references of 0.690385708155218 USD bn and 19.1557144742054%, pooled MAE_D − MAE_F stays strictly negative after omitting each target calendar year in turn without refitting, and pooled PPNR MAE_D and MAPE_D are both strictly below the corresponding unrounded CF metrics. Otherwise retain F. Report CF versus F descriptively. CF is a comparator for the asset term and is ineligible for selection in this run. Report the paired D-minus-CF PPNR and C888 MAE differences on primary origins and the PPNR tie on fallback origins. These subset results are descriptive. The omitted-year check is a stability test on overlapping training cells. A pass is evidence for the full proxy’s historical PPNR forecasts. Claims about an identified advisory fee, direct C888 accuracy and a live forecast require separate evidence.

## 11. Evaluation and decision rule [Sol 6; SPEC_V2 decision rule]

**Cells.** Origins `o = 34 … 53` (2017 Q2–2022 Q1, the same 20 training origins as F), 32-quarter windows, nine leads, 180 cells. Join F and D on (origin, target, lead). Require all 180 pairs.

**Metrics.** PPNR MAE in USD bn. PPNR MAPE = mean of `100 × |PPNR_D/PPNR_A − 1|` over cells with nonzero actuals (minimum |PPNR_A| checked > 0).


**Descriptive only (cannot change the decision):**

- Pooled PPNR metrics for CF, and CF − F, and D − CF.
- Origin wins: D vs F, and CF vs F, each out of 20, on origin-level PPNR MAE.
- Regime counts `RATE_O` and `EQ_O`, using the origin-observable definitions of `k_test/run_k_test.R` §4 (`RATE_O`: 4-origin change in the short rate, above +0.5 pp rising, below −0.5 pp falling, else little change. `EQ_O`: 4-origin equity return, above +10% bull, below −5% bear, else neutral). Realized labels are not used.
- Lead splits 1–4 and 5–9.
- Component MAE and bias for NIR, NIR_CF, NIE, II, IE and NII. The C888 and REST components are reported separately against their actuals.
- Mean across the 20 origins of the absolute nine-quarter cumulative C888 error (USD bn), for D and CF, and of NIE, as in SPEC_V2 Sol 7.
- Report the paired D-minus-CF PPNR and C888 MAE differences on primary origins and the PPNR tie on fallback origins. These subset results are descriptive.
- Report CF versus F descriptively.

This approval covers the through-2024-Q2 training comparison. Freeze the amended specification, scripts, training outputs and decision with SHA-256. Any separately authorized score on the previously used period follows SPEC_V2’s one-path freeze and informational label and cannot alter the training decision.

## 12. Procedure and firewall

1. Review of this specification. Approval is required before any D forecast or score is computed.
2. Freeze this file and the scripts (SHA-256). Record the freeze in `sha256.txt`.
3. Reproduce F (R1–R3) and the copy of `precompute` (§2).
4. Build C888_D, C888_CF and REST_hat, then NIR_D and PPNR_D, on the 20 training origins. Record each origin's eligibility flag (primary or fallback).
5. Score under §11. Write the decision file.


## 13. Known weaknesses

1. **The residual is an arithmetic remainder.** `C888 − SEC IS IB` mixes Y-9C and SEC perimeters and accounting bases. It is not an identified advisory numerator. Post-EV it exceeds WM AM by 0.34–0.55 × IM fees (§4).
2. **The asset mechanism is small.** Across the 15 primary origins, the scaling term changes C888 by −2.8% to +6.4% of the carry-forward level (mean absolute 3.9%; `descriptive_checks.md` §7). D is therefore close to CF by construction. A D-beats-F result could come from the C888 level or the REST machinery rather than from the asset link. CF is required so the reader can see this.
3. **Fee-rate drift lags.** The annualized rate fell from 102.7 bps (2021 Q2) to 84.5 bps (2024 Q2) on the post-EV perimeter. A four-quarter window lags that drift, so a flat C888 path overstates C888 when the rate is falling.
4. **Rate applied to the wrong base after Eaton Vance.** The rate is set against WM fee-based assets. Part of the residual moves with IM AUM, which is not in that base (§4).
5. **C888 is flat across leads.** Neither the IB part nor the residual has a seasonal or growth term, so the Q1 (0.951) and Q4 (1.051) indices are not captured.
8. **REST machinery on a new series.** F's NIR equation was not validated on rest-of-NIR. Its GDP-sign instability (`SPEC_DRAFT.md` evidence) may apply. The only safeguard is the stop rule in §8.
9. **Post-hoc design and a dependent panel.** D was proposed after the spent result. The 20-origin panel is the same panel F was chosen on (SOL_REVIEW finding 6). The choices (IS line, four-quarter window, the 2020 Q4 and 2021 Q1 exclusions) were fixed from ratio-level training properties and coverage, not from forecast accuracy. The timing is disclosed.
10. **Single rate window.** Only one window length is specified. No sensitivity is pre-registered.

## 14. Open design choices (not settled here; recommended default in bold)


## 15. Question for the reviewer

Should the five fallback origins (2020 Q4–2021 Q4, where D equals the carry-forward by construction) stay inside the 180-cell decision as specified, or do you require an EV-adjusted fallback level before approval? An EV-adjusted level cannot be built from the current extract (see O3).


---

## Appendix — SOL_REVIEW_D finding → replaced section (mapping)

Rule applied: each finding's replacement block is inserted once, at the first named location in document order. Other named locations for that finding are removed (literal reading of "replace X, Y and Z with the following"). Line numbers are those of SPEC_D_DRAFT.md.

| Finding (SOL_REVIEW_D) | Named target(s) in draft | Where the verbatim block sits in FINAL | Other edits |
|---|---|---|---|
| 1 — numerator and residual (O1, O5) | status line 3; interpretation lines 60, 63–68; O1 (l.238); O5 (l.242) | §0 status position (replaces line 3, the draft status) | lines 60, 63–68, 238, 242 removed; §4 line 62 kept |
| 2 — SEC cutoff and Y-9C vintage (O4) | §1 (l.15–24); §13 item 7 (l.231); O4 (l.241) | §1 body | §13 item 7 and O4 removed; §1 heading kept |
| 3 — CF as decision comparator | §10 Role (l.185); §11 Decision (l.193–199); §11 descriptive list (l.201–208); §11 last paragraph (l.210); §12 step 6 (l.219) | §10 Role position (verbatim decision block); §11 last paragraph (second block) | §11 Decision removed; two verbatim descriptive bullets appended to the §11 list; §12 step 6 removed |
| 4 — perimeters and fallback (O2, O3) | §7 perimeter/straddling/fallback (l.126–137); §13 item 6 (l.230); O2 (l.239); O3 (l.240) | §7 body | §13 item 6, O2, O3 removed |
| 5 — fallback that survives missing SEC data | §6 eligibility and branch formulas (l.85–95, 98–104, 105–110, 113–114) | §6 body (replaces l.85–95) | residual-forecast and C888-forecast formulas and sparse-history paragraph removed; 'Flat asset path' l.96 kept for Finding 7; identities l.115–122 kept |
| 6 — literal training firewall | §3 cutoff sentence (l.50); §12 firewall (l.221) | §3 position (l.50) | §12 firewall paragraph removed |
| 7 — flat path, seasonal claims (O6) | seasonality/persistence in §5 (l.79–80); rationale l.96; §10 seasonal sentences (l.183); O6 (l.243) | §5 position (l.79–80) | l.96 rationale sentence removed; two seasonal sentences removed from l.183; O6 removed |

Status line at top added as requested: "FINAL — draft + SOL_REVIEW_D findings 1–7 applied verbatim; written before any D/CF/F score". Parent reference and hash (draft line 4) kept.
