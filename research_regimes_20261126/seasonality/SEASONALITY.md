# Morgan Stanley FR Y-9C quarterly seasonality

## Answer first

**Yes, some underlying series have economically meaningful quarterly patterns, especially noninterest income (NIR) and its trading line A220. Evidence is weaker for aggregate PPNR, and there is no strong seasonality in the compensation share used by the frozen model. A simple, origin-only seasonal adjustment did not improve the frozen model’s training forecasts.**

In 2009 Q1–2024 Q2, trend-adjusted NIR was **$0.408bn (4.7%) above its sample annual average in Q1** and **$0.552bn (6.4%) below it in Q4**. A220 was **$0.472bn (18.9%) above its mean in Q1** and **$0.386bn (15.5%) below it in Q4**. HAC tests with a four-quarter bandwidth support those level effects after Benjamini–Hochberg adjustment across the 29 series/transformation tests (NIR p=.0066, adjusted p=.0406; A220 p=.0098, adjusted p=.0406). The directions and dollar magnitudes persist in the separate 2009 Q1–2026 Q3 check.

Aggregate PPNR has a sizable estimated Q1-to-Q4 contrast, but its level seasonality is **not statistically robust** in the training sample (HAC p=.120; Kruskal–Wallis p=.079). Adding an origin-only, 32-quarter trend-adjusted PPNR quarter effect to the frozen forecasts raises MAE from **$0.690bn to $0.729bn (+5.6%)** and MAPE from **19.16% to 19.86%**. This exploratory adjustment improved MAE at 7 of 20 origins and worsened it at 13.

The saved frozen-model PPNR errors are most negative in Q1, which means F underforecast there: mean error (forecast minus actual) was **–$0.536bn in Q1**, compared with **+$0.014bn in Q4**. But these are overlapping forecasts. When errors are first averaged to 28 distinct target quarters, quarter effects are not significant in the small-sample HAC check (p=.107; Kruskal–Wallis p=.155). I treat the quarter pattern as descriptive, not settled evidence that seasonal correction improves forecasts.

## Effect sizes in the training sample

Effects below are from a linear trend plus quarter-dummy regression. Each quarter effect is relative to the equal-weight average of four quarters; percentage effects are relative to the series mean. Dollar amounts are USD billions. The F-test p-value tests equality of quarter effects with Newey–West/HAC errors (four lags). The * means the HAC p-value remains below .05 after the 29 related tests within this sample are adjusted by Benjamini–Hochberg.

| Series | Q1 effect | Q4 effect | Seasonal range | HAC p (adjusted) | Training verdict in levels |
|---|---:|---:|---:|---:|---|
| PPNR | +$0.335bn (+14.7%) | –$0.669bn (–29.3%) | $1.005bn (44.0% of mean) | .120 (.194) | Large contrast, uncertain |
| NII | –$0.080bn (–6.1%) | +$0.000bn (+0.0%) | $0.143bn (10.9%) | .282 (.340) | No clear seasonality |
| NIR | +$0.408bn (+4.7%) | –$0.552bn (–6.4%) | $0.960bn (11.2%) | .0066 (.0406)* | Seasonal |
| NIE | –$0.007bn (–0.1%) | +$0.118bn (+1.5%) | $0.325bn (4.3%) | .480 (.530) | No clear seasonality |
| NNI = NIR − NIE | +$0.415bn (+42.8%) | –$0.670bn (–69.0%) | $1.085bn (111.8%) | .083 (.142) | Suggestive; mainly follows NIR |
| Compensation | +$0.154bn (+3.3%) | –$0.162bn (–3.5%) | $0.316bn (6.8%) | .064 (.123) | Suggestive, not robust in levels |
| A220 trading | +$0.472bn (+18.9%) | –$0.386bn (–15.5%) | $0.858bn (34.4%) | .0098 (.0406)* | Seasonal |
| C888 IB/advisory/management | –$0.096bn (–2.5%) | +$0.077bn (+2.0%) | $0.173bn (4.6%) | .324 (.376) | No clear dollar-level seasonality |
| C886 brokerage | +$0.056bn (+3.2%) | +$0.004bn (+0.2%) | $0.103bn (5.9%) | .494 (.530) | No clear seasonality |
| Compensation / (NIR + NII) | +0.18 pp | +1.20 pp | 1.92 pp (4.0% of mean) | .790 (.790) | No clear seasonality |

For the other transformations, the compact verdicts below give the training-window HAC p-value (raw / adjusted across the 29 tests). `N/A` means asset scaling is not meaningful for the already dimensionless compensation share. “Mixed” means the HAC result is not robust after correction or differs from the detrended Kruskal–Wallis result.

| Series | Levels | Ratio to assets | Quarter-to-quarter change |
|---|---|---|---|
| PPNR | .120 / .194; no robust level effect | .212 / .279; no | .050 / .115; mixed (detrended KW .006 / .026) |
| NII | .282 / .340; no | .052 / .115; no | .021 / .078; mixed |
| NIR | .0066 / .0406; seasonal | .0074 / .0406; seasonal | .000007 / .00021; seasonal |
| NIE | .480 / .530; no | .155 / .215; no | .273 / .340; no |
| NNI | .083 / .142; suggestive (KW .023 / .065) | .132 / .201; no | .025 / .080; mixed (KW .0006 / .0096) |
| Compensation | .064 / .123; suggestive | .068 / .123; mixed (KW .014 / .046) | .0043 / .0406; seasonal |
| A220 trading | .0098 / .0406; seasonal | .030 / .087; mixed (KW .0045 / .0259) | .0014 / .0204; seasonal |
| C888 IB/advisory/management | .324 / .376; no | .0088 / .0406; small ratio effect | .051 / .115; no |
| C886 brokerage | .494 / .530; no | .151 / .215; no | .063 / .123; mixed (KW .0015 / .0120) |
| Compensation / (NIR + NII) | .790 / .790; no | N/A | .676 / .701; no |

For the native compensation share, the mean is 48.5%; quarter effects are only 0.18 to 1.20 percentage points and the joint test is far from significant. Its ratio-to-assets transformation is not meaningful, so it is reported only in its native ratio and its quarter-to-quarter changes.

NIR/total-assets also has a seasonal signal (Q1 +0.0278 percentage points of assets; Q4 –0.0558; HAC p=.0074, adjusted p=.0406). C888/total-assets has a small but statistically detectable pattern (Q1 –0.0168; Q4 +0.0126 percentage points of assets; HAC p=.0088, adjusted p=.0406), even though its dollar-level test is null. This is a reason to inspect normalized fee-line forecasts, not to impose a large dollar seasonal factor. A220/total-assets is directionally similar (Q1 +0.0454; Q4 –0.0409 percentage points) but its HAC p=.0301 becomes .0873 after adjustment.

The transformation-level results for every series are in [seasonality_tests.csv](seasonality_tests.csv). Effects in ratios to total assets are percentages of assets (so 0.01 is one basis point of assets); quarter-to-quarter changes are in USD bn for flow series and percentage points for ratios. Q1 compensation/NIR effects and the STL factors are in [seasonal_factors.csv](seasonal_factors.csv).

## Stability and separate full-sample check

I compared 2009–2016 (32 quarters) with 2017–2024 Q2 (30 quarters), testing interactions between the quarter effects and the later-period indicator. **No series/transformation has a seasonality-change interaction that survives adjustment for the 29 comparisons**; the smallest raw interaction p-value is .027, but its adjusted value is .521. The NIR Q1/Q4 pattern appears in both subperiods. A220’s estimated range rises from $0.491bn in 2009–2016 to $1.189bn in 2017–2024 Q2, with the same high-Q1/low-Q4 shape, but the interaction test does not establish a change (p=.479). Subperiod-specific significant tests are reported in [seasonality_stability_tests.csv](seasonality_stability_tests.csv); each subperiod has only about 30 observations, so these are low-power checks.

The separately labelled 2009 Q1–2026 Q3 check includes the previously used test period. NIR’s Q1/Q4 deviations are +$0.453bn (+4.8%) and –$0.631bn (–6.7%), with HAC p=.0034 (adjusted .0165). A220’s are +$0.503bn (+18.6%) and –$0.479bn (–17.7%), with p=.0022 (adjusted .0125). PPNR’s estimated range remains about $1.000bn (36.5% of its higher full-sample mean), but its HAC p=.0718. These full-sample results are a check only; they do not change the training-window conclusion or model choice.

STL additive decomposition gives similar training-window seasonal factors: NIR averages +$0.367bn in Q1 and –$0.578bn in Q4; A220 averages +$0.491bn and –$0.532bn; compensation averages +$0.352bn and –$0.295bn. These seasonal components vary across years, so the factors are descriptive summaries, not a fixed adjustment validated for forecasting. The model used was Python 3.9.6 with statsmodels 0.14.6, SciPy 1.13.1, pandas 2.3.3, NumPy 2.0.2 and matplotlib 3.9.4. X-13 was unavailable; the R package needed for HEGY/Canova–Hansen seasonal-unit-root tests (`uroot`) was not installed. No seasonal-unit-root conclusion is made.

## Forecasting relevance and recommendation

The forecast check uses only the saved F predictions for the 20 training origins (2017 Q2–2022 Q1) and nine leads (180 cells), matched to the 2009 Q1–2024 Q2 actuals. Error means by target quarter are:

| Target quarter | Mean error, F − actual | MAE | RMSE | Mean absolute percentage error |
|---|---:|---:|---:|---:|
| Q1 | –$0.536bn | $0.896bn | $1.050bn | 23.13% |
| Q2 | –$0.342bn | $0.623bn | $0.826bn | 15.53% |
| Q3 | –$0.136bn | $0.495bn | $0.692bn | 13.22% |
| Q4 | +$0.014bn | $0.748bn | $0.879bn | 24.74% |

The raw 180-cell grouping is suggestive, but gives every overlapping forecast cell equal weight. In the distinct-target-quarter sensitivity (28 quarters), HAC with a linear trend and mean lead gives p=.107; Kruskal–Wallis gives p=.155. Do not interpret the unclustered cell-level Kruskal–Wallis p-value in the CSV as independent-observation evidence.

The tested adjustment was fixed before scoring: at each origin, fit a linear trend and calendar-quarter effects to the most recent 32 known PPNR observations, then add that origin-only target-quarter deviation to F. No outcome after an origin enters its adjustment. It raises MAE by $0.039bn (5.6%) and MAPE by 0.70 percentage points. Treat this as an exploratory candidate for a later pre-registered evaluation, not a selected change. The older same-quarter-repeat benchmarks also did not beat repeat-last PPNR on the prior training comparison (29.44–29.99% MAPE versus 28.69%; see [follow-up README, Checkpoint 1](../../research_training_20261122/followup/README.md)).

**Recommendation:**

1. **NIR and A220:** carry calendar-quarter effects or additive seasonal factors as explicit component-model challengers, re-estimated using information available at each origin. Consider effects both in USD and relative to assets. Check the trading line separately because it accounts for much of the NIR pattern.
2. **PPNR and NNI:** do not apply an unconditional seasonal factor yet. Their large Q1/Q4 contrasts are plausible economically, but level tests are not robust, and the origin-only PPNR correction worsened this training backtest. Re-evaluate only in a pre-registered, independent future-origin comparison.
3. **Compensation and costs:** retain the frozen bridge’s existing same-calendar-quarter median share as a limited safeguard. F estimates compensation/(NIR + NII) using 70% recent share information and 30% same-quarter medians from up to four past observations. The observed share itself has no detectable quarterly pattern. Do not seasonally adjust all NIE based on these results; check compensation and other expense separately.
4. **NII, NIE, C888 and C886:** avoid blanket seasonal dummies in dollar forecasts. The C888/asset ratio result can be monitored as a small normalized sensitivity; other apparent effects are weak or conflicting across tests.
5. **No seasonal differencing:** X-13 and HEGY/Canova–Hansen were unavailable, and these data do not justify imposing a seasonal unit root or differencing every series at lag four.

The frozen model **partly captures only a potential compensation-share pattern** through its same-calendar-quarter median. It contains no explicit seasonal forecast for NIR/A220 or aggregate PPNR; its “other NIE” bridge uses a recent-quarter mean. The backtest does not show that adding an aggregate PPNR seasonal offset improves F.

## Accounting and interpretation limits

Y-9C income-statement items are stored year-to-date and the source builder converts them to standalone quarters by differencing adjacent YTD reports within the calendar year; Q1 uses its reported first-quarter amount. Total assets are quarter-end stocks and are not differenced. Q4 standalone flows therefore contain the annual total less the first nine months, including any year-end true-ups. This conversion is required for valid quarterly comparisons, but revisions or year-end estimates can affect the calculated Q4 amount.

The Q1 compensation increase is consistent with a payroll-tax reset, and Q4 expense/revenue movements could reflect year-end accrual or valuation adjustments. Those are possible accounting mechanisms, not mechanisms identified by these regressions. Trading revenue is volatile, and the series are from one institution with 62 training quarters. HAC and nonparametric tests do not remove structural breaks, macro cycles, model-selection reuse or multiple-comparison concerns. Results are descriptive and not causal.

## Reproduction and files

Run from the project repository root:

```sh
python3 research_regimes_20261126/seasonality/run_seasonality.py
```

The script first evaluates 2009 Q1–2024 Q2, then emits the separately labelled full-sample check. It verifies exact training reconciliation of II, IE, NIR, NIE, NII and PPNR between the supplied outcome split and derived line file. Saved forecast cells are the selected frozen F, not candidate K.

- [Training dollar-level quarterly effects](seasonal_effects_levels_training.png)
- [Training effects as a share of assets](seasonal_effects_asset_ratio_training.png)
- [Frozen PPNR errors by target quarter](frozen_ppnr_errors_by_quarter.png)
- [Per-quarter forecast errors](forecast_error_by_quarter.csv)
- [Origin-only seasonal adjustment comparison](forecast_adjustment_scores.csv)
- [Methods and run environment](run_notes.txt)
