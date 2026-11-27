# Morgan Stanley rotating VAR screen

Design recorded before estimation and before construction of the stand-in results. The screen asks whether a candidate explains variation in quarterly bank outcomes and whether its lags improve forecasts of those outcomes.

## Fixed systems

Use a block-exogenous VAR estimated by equation-wise OLS. Each run has one driver or a pair of drivers followed by one of three bank blocks. The driver equations use only driver lags. The bank equations use all lags. Include an intercept and three quarter-of-year indicators in every equation. The main specification uses one lag and bank ratios in levels. Also fit two lags in levels and both lag lengths with bank ratios in first differences. These specifications are fixed across drivers. Rates rotate in as candidates.

| Bank block | Equations | Outcomes reported |
|---|---|---|
| Noninterest | NIR, positive NIE | NIR, NIE, NNI = NIR − NIE |
| PPNR | PPNR | PPNR |
| Fees | C888 | Combined investment banking, advisory and management fee line C888 |

Outcomes are standalone quarterly flows in unannualized basis points of current quarter-end total assets. The level forecast of a change model starts from the observed origin ratio and cumulates forecast changes. NNI uses a [1, −1] projection of the two noninterest responses and residuals. Its fit and lag tests refer to that projection. A total-assets driver shares a balance-sheet input with every target's denominator. Treat associated results as potentially mechanical. Lags and recursive ordering impose restrictions for comparability. For balance-sheet variables in particular, excluding feedback from the modeled bank flows is a modeling assumption.

## Data and timing

All observation dates from 2024 Q3 onward are excluded before transforms, lag construction, fits, bootstrap, shortlist selection and scoring. Score only inside 2009 Q1–2024 Q2. Reindex to a quarterly calendar and retain missing quarters. A regression row requires a complete state and complete calendar lags. Forecasts require a complete origin state and 20 complete regression rows. Descriptive fits and subperiod fits require at least 12 rows and five residual degrees of freedom in the bank equations.

Use archived bank outcomes from the training split, reconcile the levels to the line extract, and use the latter for assets and C888. The historical bank state assumes the reporting quarter's bank outcomes are available. The file is a consolidated historical extract without a per-origin filing release replay.

A driver with publication lag L is placed on the model clock at observation quarter plus L. Then VAR lags operate on that clock. A quarter-lagged GDP observation reaching the model state at t can therefore first enter the bank's next-quarter forecast as a lag. Credit spreads, term spreads, output and unemployment gaps, growth rates, returns and volatility indices can enter in their supplied form. Raw Treasury and policy rate levels use first differences. Raw real GDP and bank balance-sheet levels use quarter-to-quarter 100 × log differences. Supplied transformed series are used once. The optional metadata field `screen_transform` makes the model transform explicit. Unrecognized raw series require an explicit transform or remain in the eligibility audit without a score. No unit-root preselection is performed. Report companion root radii and flag unstable fits at radius ≥ 1.

A one-value-per-quarter driver file supports a publication-lag replay of the supplied snapshot. Flag revision exposure wherever the data supply lacks auditable as-of values or documentation that the series rarely revises. A metadata claim of available vintages alone cannot establish their use. The optional `vintage_date` column can supply dated values, including revisions, in the same long file. At each origin use the latest dated record available by 60 calendar days after the origin quarter-end, capped at June 30, 2024. The publication-quarter lag still applies. For pair selection the vintage cutoff is also capped at December 31, 2016. Both bank targets and denominators remain historical extracts even if an individual driver has dated records.

## Forecast scores and selection

At each origin expand the estimation window through that quarter. Forecast drivers and outcomes recursively with future innovations set to zero and known seasonal indicators. Compute h=1 and h=4 out-of-sample R² as 1 − SSE(VAR) / SSE(repeat-last) on target ratio levels. Compare with a bank-only autoregressive block using the same estimation rows and deterministic terms. Record observations, forecast coverage, comparison R² and skill against the bank-only baseline. Negative skill means greater squared error than the corresponding benchmark.

The common ranking origins run from 2017 Q1 through 2023 Q2 for both horizons, requiring all 26 forecast comparisons at each lead. Rank separately per target and rotation type by four-quarter R², then four-quarter candidate FEVD share, then IDs. Report one-quarter skill alongside. Coverage-restricted models retain available-origin scores and remain outside the common ranking. These rankings use internal training validation to compare many models and remain subject to selection optimism.

For the pair shortlist, use only the single-driver, lag-one, levels results at pilot one-quarter origins from 2014 Q3 through 2016 Q3. Require at least five forecasts and equal origin counts across compared candidates by using the fixed last six of those origins (2015 Q2 through 2016 Q3). For each qualifying driver average its five target R² values with equal weights. Take the leading four drivers and add one declared anchor each for term spread, output gap, GDP growth and Morgan Stanley total assets, when present. Use the sorted ID to break ties, preferring the explicit optional `anchor_role` for an anchor. Enumerate all unordered pairs of this at-most-eight-driver shortlist (28 maximum). Fit pairs using the same forecast and estimation settings as single drivers. Record exclusions and the selected list. Pair members are ordered lexically before the bank block.

## Inference and comparisons

Use the lower Cholesky factor of the reduced-form innovation covariance in the declared order. Report candidate-block FEVD at 1, 4 and 8 quarters and for pairs also the component allocations. Check candidate-block invariance to reversing the pair's order and report the reversed allocations. Report signed peak impact among leads 0–8 for each candidate shock and the sign of the lead-one response. For change models also cumulate responses for a level-scale FEVD and IRF. FEVD is a forecast error variance share conditional on the specification, distinct from equation fit and out-of-sample skill.

Use 199 recursive wild-bootstrap draws for each full training fit with one shared Rademacher multiplier per quarterly residual vector. Re-estimate with the original valid regression dates and initialize with observed states outside fitted segments. Use pointwise 90% percentile bands. Retain finite-horizon results when a bootstrap root is at or above one, and record unstable and unsuccessful draws. Suppress interval estimates if fewer than 80% of the requested draws succeed. Bands reflect the chosen order and estimated specification. In-sample R² and adjusted R² refer to the native fitted outcome and use the same complete observations as the unrestricted bank equation.

Test the null of all driver-lag coefficients equal to zero in each reported target regression using a nested OLS F-test. Also report member-level tests for pairs conditional on the other candidate. Treat these conventional F-tests as nominal in the presence of heteroskedasticity, persistence and breaks. Apply Benjamini–Hochberg at q=0.05 to one family of main-specification single-driver p-values across all five outcomes. The family size is the number of estimable tests. Under a complete null with valid p-values, 0.05 × family size is the expected count of raw p-values below 0.05. Under independent all-null tests, BH has a 5% chance of any survivor. The expected survivor count under independent uniform p-values is also estimated by simulation. The actual tests share outcomes, origins and correlated drivers. Report Benjamini–Yekutieli q-values as a dependence-robust sensitivity for valid marginal p-values. Mark pair and sensitivity p-values as exploratory following shortlist selection.

Independently refit each specification on 2009 Q1–2016 Q4 and 2017 Q1–2024 Q2. Report each segment's effective sample, roots, target R²/adjusted R², p-value, four-quarter candidate FEVD and one-quarter IRF sign for each candidate shock. Treat changes across samples as descriptive stability checks.

## Provenance and validation

Use the checked-in or already archived source files. Record hashes for inputs, timing and transform choices, exclusions, and exact specifications. Validate cutoff invariance, projection and accounting identities, forecast score formulas, order invariance and bootstrap outputs. A stand-in test exercises the pipeline and supplies provisional empirical evidence. A later full-database run uses the same design and writes its own output directory.

## Full database integration

The delivered candidate catalog has a two-sided HP gap computed using future GDP. Exclude it from the screen because masking later rows leaves future information in the earlier fitted trend. Its one-sided counterpart and the recursive Hamilton gap remain eligible. Prefer the direct quarter-on-quarter annualized GDP growth candidate for the GDP growth anchor when present. Interpret the equity IDs `sp500_log_level` and `nasdaq_log_level` as index levels when their computed log differences reproduce the supplied returns. Apply log differences to Morgan Stanley balance-sheet stocks in USD billions. Leave a difference undefined across missing quarters and at zero stock levels. Use the SPF bill-rate expectation in levels.

The upstream code defines several growth and return pairs that differ only by rescaling the same series. For the following declared counterparts, consolidate a level-derived transformation into the direct growth or return series when their standardized values and coverage agree across every origin snapshot. Record the alias in the driver audit. This gives equivalent regressions one rank and one set of lag tests.

| Level ID | Canonical growth or return ID |
|---|---|
| `gdp_level_log` | `gdp_growth_qoq_ann` |
| `bank_loans_log` | `bank_loans_growth_qoq_ann` |
| `sp500_log_level` | `sp500_return_qoq` |
| `nasdaq_log_level` | `nasdaq_return_qoq` |

This integration was recorded after reviewing the producer code and before any full-database model estimation.
