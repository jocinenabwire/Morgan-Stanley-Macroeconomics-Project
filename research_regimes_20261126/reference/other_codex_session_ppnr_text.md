[image1]: IMG

[image2]: IMG

[image3]: IMG

[image4]: IMG

[image5]: IMG

[image6]: IMG

[image7]: IMG

[image8]: IMG

[image9]: IMG

[image10]: IMG

[image11]: IMG

[image12]: IMG

[image13]: IMG

[image14]: IMG

[image15]: IMG

[image16]: IMG

[image17]: IMG

[image18]: IMG

[image19]: IMG

[image20]: IMG

[image21]: IMG

[image22]: IMG

[image23]: IMG

[image24]: IMG

[image25]: IMG

[image26]: IMG

[image27]: IMG

[image28]: IMG

[image29]: IMG

**Use $6.62B per quarter as the point benchmark.** That is Morgan Stanley’s latest reported FR Y-9C PPNR, for 2026 Q3. Carrying it forward gives $59.62B over 2026 Q4–2028 Q4. The refreshed dynamic model forecasts $6.46B in 2026 Q4 and $56.08B over nine quarters.

# Early Peer Earnings and the Training Test Split

I tested whether releases from Goldman Sachs, JPMorgan, Bank of America and Citigroup improve the Morgan Stanley estimate after quarter end. The cutoff is the day before Morgan Stanley reports. I used rolling validation through 2024 Q2 to pick the model and fit its coefficients, froze the test predictions, then scored the original nine-quarter test split. Repeating the fit without any test outcomes reproduced the locked predictions. [SEC EDGAR data](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) · [Foster’s study of earnings releases and industry peers](https://www.gsb.stanford.edu/faculty-research/working-papers/intra-industry-information-transfers-associated-earnings-releases)

![Training and test PPNR with the early peer model][image1]

**MAPE and direction.** The early-peer model lowered training-period MAPE from 19.00% to 18.44%. On the test split, MAPE fell from 8.92% to 7.01%, and average dollar error fell from $540M to $432M. It called seven of nine directions correctly, one more than the baseline, and detected the same five of six turns.

![First-filed peer release dates and changes in test error][image2]

**Where the gain came from.** The test improved in five quarters, worsened in three and tied in one. In 2024 Q4, early earnings flipped the forecast from a decline to an increase. Removing either of the two biggest gains still leaves an improvement, while removing both reverses it. The peer update improved the non-interest revenue estimate and increased the non-interest expense error from $362M to $546M.

**How to use the result.** This model is a challenger for the days before earnings. Its test quarters, 2024 Q3 through 2026 Q3, had been examined in earlier research. The paired error interval spans zero. The same settings can be scored on new results after the first peer releases for 2026 Q4 become available.

[Download the training scores, frozen predictions and SEC release records](library-file\:fde1_bGliZmlsZV9xR0dONlZ5anJUVHVZTEJiZDYxNUFR_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

# Forecast Combinations by Horizon

I combined three models that use different inputs and structures. One uses SEC filing channels, one uses macroeconomic growth, and one uses a broker-dealer panel. I compared equal and adaptive weights across 33 financial data cutoffs. The later nine test quarters had been examined in prior work. [Research on estimating forecast combination weights](https://warwick.ac.uk/fac/soc/economics/staff/academic/wallis/publications/smithwallis_obes_09.pdf)

![How the forecast combination compared with reported PPNR][image3]

**Longer horizons.** Using separate weights for the interest and non-interest pairs cut fixed-path MAPE from 13.27% to 11.32%. In quarters five through nine, MAPE fell from 18.57% to 14.25%. Both models called seven of nine directions correctly on the full path. A resampling interval for the fixed-path dollar improvement spans zero.

**Next quarter and line-item accuracy.** The equal-weight average scored 8.97% MAPE versus 8.99% for the filing model on the rolling test. Separately combining interest and non-interest lifted the stand-alone non-interest expense error on the fixed path from $0.59B to $1.21B. Keeping the filing model’s scale and using the combined net amounts brought that expense error to $0.69B and revenue error to $1.19B, while retaining the 11.32% PPNR result. I tested this adjustment after seeing the historical line errors.

![Model agreement and four-quarter anchor results][image4]

**Unanimity and annual totals.** All three models agreed in eight of nine recent rolling forecasts and were correct five times. The separate annual revenue and expense projections nearly doubled the fixed-path error. A milder variant that linked revenue and expenses still raised error to 15.40%, suggesting that the annual trends missed the pace of the expansion in non-interest income. [Research on reconciling forecasts at different horizons](https://robjhyndman.com/publications/temporal-hierarchies/)

**Fresh test.** The separate-weight challenger forecasts $7.10B in 2026 Q4, up from the last reported $6.62B. Its path and the direction votes were frozen before any Q4 results. The archive includes the quarter-by-quarter comparisons and the three new forecast manifests.

[Download the matched scores, forecast paths and validation code](library-file\:fde1_bGliZmlsZV9zNWZWSllaYUVVUW9mcEtISlUyaS1R_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

# Fees Trading and Compensation

I compared the filing-based forecast with 27 additional model variants, repeat-last and seasonal repeat. Each forecast reconciles the four reported FR Y-9C lines. I used outcomes through 2024 Q2 to select the named training-selected model. The later historical quarters had been examined before, and the new 2026 Q4 forecasts are locked for prospective scoring.

![One-quarter PPNR forecasts in training and on the historical test][image5]

**One-quarter forecast.** The size of past daily equity and Treasury moves reduced test MAPE from 8.99% to 8.37% and improved direction from six to seven correct calls out of nine. It lost to the filing model in both measures on the earlier 23-quarter replay. It is worth carrying as a challenger alongside the simpler model.

![Fixed-path PPNR and expense model comparisons][image6]

**Expense breakdown.** Segment costs lowered fixed-path PPNR MAPE from 13.27% to 10.39% while expense MAE rose from $0.59B to $1.07B. Isolating the changes showed that non-compensation costs and the reporting bridge produced most of the apparent gain. The full expense model worsened rolling next-quarter MAPE from 8.99% to 14.10%, and shrinking recent non-interest forecast errors also failed to improve the filing model.

![Wealth Management assets, fees and forecast errors][image7]

**Fee base and pricing.** Asset and yield modeling lowered next-quarter Wealth Management fee MAE from $114M to $83M, while PPNR MAPE moved from 8.99% to 9.08%. At the 2024 Q2 cutoff, the same fee model had almost double the filing model’s wealth fee error. Morgan Stanley’s disclosed advisory rate fell from 63 to 60 basis points between 2025 Q3 and 2026 Q3. I would keep the fee-rate and asset effects in the wealth forecast and evaluate them at each lead. [Morgan Stanley 2026 Q3 filing](https://www.sec.gov/Archives/edgar/data/895421/000089542126000293/ms-20260930.htm)

![Market activity and placebo effects on forecast errors][image8]

**Better-known predictors and a placebo.** Trading volume and public deal-filing counts failed to improve PPNR on the recent tests. Counting weekdays called eight of nine directions on the single fixed path with almost unchanged dollar error, then tied the filing model’s six of nine on the rolling test. The small day-50 gain from the date-based placebo is another reason to demand evidence across different periods. [Cboe market volumes](https://www.cboe.com/markets/us/equities/market-statistics/historical-market-volume) · [SEC EDGAR indexes](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data)

![Forecast sensitivity to annual equity growth][image9]

**Scenario dependence.** Assuming 14% annual equity growth took fixed-path MAPE below 10%, with one fewer correct direction. The same assumption worsened the rolling one-quarter and full training-period scores. The 5% accuracy target remains open. The Federal Reserve’s use of business-line balances and fee rates motivates testing the fee base and traded balances separately, with the realized return assumption visible. [Federal Reserve PPNR model documentation](https://www.federalreserve.gov/supervisionreg/files/fall2026_supervisory-stress-test-model-documentation-PPNR-models.pdf)

**Next reported quarter.** The filing-based day-50 challenger is $7.14B for 2026 Q4, up from the reported $6.62B for 2026 Q3. The $6.62B repeat-last benchmark and all earlier submissions are available for comparison. The bundle records the five-series scores and the separate one-quarter and fixed-path submissions.

[Download the scores, source code and frozen forecasts](library-file\:fde1_bGliZmlsZV9WV1hJZUNVUU5TaUFfUEt4cjlUaXR3_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

# Training and test results

![Morgan Stanley PPNR training and test chart][image10]

**Training-period replay.** The left panel shows three rolling nine-quarter forecasts with distinct target dates. Each path uses data through its own cutoff. Across all 20 overlapping development paths, the dynamic model had 21.47% MAPE and repeat-last had 28.69%.

**Archived test.** Both forecasts on the right use the same 2024 Q2 data cutoff. The original dynamic predictions were locked before the scoring run. These nine quarters had already been examined in earlier project work, so they provide a historical check and the newer models still need a fresh test.

The dynamic path got the direction right in six of nine quarters, versus five of nine for repeating the last four seasonal values. Its dollar error was much larger than repeat-last. I also tested weights chosen solely on the training data. They reduced test MAPE from 45.85% to 42.17%, still above repeat-last at 27.23%.

I would first test fee-bearing client assets times fee yield, then add underwriting and trading measures with compensation linked to the relevant revenues. Net non-interest earnings accounted for $2.27B of the dynamic model’s $2.83B average quarterly shortfall. Freeze each challenger and the benchmarks before the next actuals arrive, then score dollar error and up-or-down accuracy separately by lead.

[Download the plotted data CSV](library-file\:fde1_bGliZmlsZV9adFUzN0llR0VUWGtIVTdpWjBFLW9B_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

[Download all model and component scores](library-file\:fde1_bGliZmlsZV81enozZHhsMFFRN2UzZW9xSE1ZVjdB_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

# PPNR directions and turning points

The new forecast learns seasonal patterns in increases, declines, and reversals, then reconciles the four component amounts around an existing dollar forecast. At longer leads, the test compares adjacent predictions from the same forecast origin.

- [Direction and turning-points chartbook PDF](library-file\:fde1_bGliZmlsZV8zWUdWV2htM3F1U2dIOXFUVHhDNk93_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

- [Nine-quarter directional forecast CSV](library-file\:fde1_bGliZmlsZV9LXzVXV2pmdmNCQlRUWl82Q0lNckln_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

- [Direction replay data and reproducible code](library-file\:fde1_bGliZmlsZV9JZ3p4V0FUOHFIR3BHV3RDMTNvaXdn_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

## The latest direction calls

![The latest PPNR direction calls][image11]

The new nine-quarter challenger starts at $6.55B for 2026 Q4, down about $0.08B from the reported $6.62B. Both gross interest lines rise, and the modeled increase in non-interest expense exceeds the increase in non-interest revenue. The small decline is a tentative call given that the earlier $6.76B blend and the $7.01B locked forecast imply increases.

## Direction and level accuracy

![PPNR direction and level accuracy][image12]

In the recent replay, the growth model with reversals called 25 of 36 PPNR directions correctly, up from 18, while MAPE moved from 8.84% to 8.49%. Reworking the funding path raised the original nine-quarter result from 114 to 123 correct calls out of 180, with MAPE virtually flat. I would retain both as challengers because the comparisons reuse historical data and most recent direction gains come from eight distinct quarters.

## Exact-quarter reversals

![PPNR turns called in the correct quarter][image13]

The recent model caught 13 of 26 actual reversals, versus 10 for the growth baseline, while making 22 turn calls in both cases. It got 20 of 24 larger changes in the right direction, versus 15 before. The full-nine funding comparison improved from 36 to 42 turns caught out of 97.

## Direction by PPNR component

![Direction by PPNR component][image14]

In the recent replay, interest-income direction rose from 39% to 64% and interest-expense direction from 33% to 44%. Non-interest-income direction fell from 50% to 44% and non-interest-expense direction from 64% to 56%. The priority on total PPNR produced three of 36 forecasts with all five directions right, so I would keep testing fee and compensation directions separately.

The recent improvement came from declines. The model caught all 16 falling cells and nine of the 20 rising cells. Giving each of the eight target quarters equal weight puts direction accuracy at 65.6% versus 56.1%. The paired uncertainty interval for the gain spans zero.

The chartbook also shows the one-quarter misses, the market-and-oil update after day 50, and the component amounts for 2026 Q4. The earlier locked path is the prospective benchmark for the nine-quarter evaluation.

# Literature and November news update

The funding research produced a stronger historical nine-quarter challenger, and the November data produced a separate day-50 forecast for 2026 Q4. The research note maps 19 papers and official modeling documents to the tests they motivated.

- [Literature and news update PDF](library-file\:fde1_bGliZmlsZV9TSjBwU3lxYWVhcWFUem42aVBNbEhR_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

- [November PPNR forecast comparison CSV](library-file\:fde1_bGliZmlsZV91TjllZWVyTDBxamdtQkkyb01IRE9R_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

- [Literature notes data and replay code](library-file\:fde1_bGliZmlsZV8wdF9zQ0xrVWU1UDBwRjdfT2xSRUV3_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

## The 2026 Q4 forecast update

![The 2026 Q4 forecast update][image15]

The market-and-oil model gives $6.44B and the equal blend with the quarter-origin forecast gives $6.76B, compared with the previously locked $7.01B. The blend scored 9.29% over eight recent day-50 targets and 17.04% over all 27, versus 10.08% and 16.80% for the origin forecast. I would track the blend as a challenger.

## Forecast progress by horizon and cohort

![Forecast progress by horizon and cohort][image16]

A 50–50 mix with the cycle and balance funding model lowered nine-quarter MAPE from 21.47% to 19.34% on the original 20 paths. Its paired interval includes no gain, and the same mix scored 24.33% over the recent 36 cells. I would keep it as a historical challenger alongside the 8.84% recent growth-and-gap model.

## What geopolitical news added beyond prices

![What geopolitical news added beyond prices][image17]

At one quarter ahead, the global headlines index raised recent fee-revenue error by 11% and aggregate non-interest-income error by about 1% after market and oil controls. The excess bond premium cut recent non-interest-income error by 4% in its own comparison. I would keep credit conditions in the challenger set and give the headline index no automatic point-forecast weight.

## Oil supply and demand scenarios

![Oil supply and demand scenarios][image18]

Supply escalation lowered nine-quarter PPNR by $4.17B. Two scenarios with the same $15 Brent decline moved PPNR in opposite directions, up $2.34B under supply normalization and down $3.75B under weak demand. For Morgan Stanley, the accompanying equity, credit and funding reactions matter more than the oil price in isolation.

## Data available for the update

The comparable day-50 nowcast uses market observations available through November 19 and geopolitical news through November 16. The November Philadelphia Fed survey projected Q4 real GDP growth of 2.3% and headline CPI inflation of 4.0%, both annualized. The October FOMC minutes, released November 18, tied part of the inflation pressure to energy. The November EIA outlook kept Brent near $100 for the rest of 2026 while describing supply-related volatility. [Philadelphia Fed survey](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/spf-q4-2026) · [FOMC minutes](https://www.federalreserve.gov/monetarypolicy/fomcminutes20261028.htm) · [EIA November outlook](https://www.eia.gov/outlooks/steo/archives/nov26.pdf)

The Federal Reserve’s proposed non-interest-income models motivated the fee and deal-channel tests. The Fed’s recent geopolitical study tests bank stock prices, while these experiments score Morgan Stanley’s reported revenue and expenses. The appendix gives observation dates, sample sizes, and the public-data dependencies. [Fed PPNR proposal](https://www.federalreserve.gov/supervisionreg/files/fall2026_supervisory-stress-test-model-documentation-PPNR-models.pdf) · [Fed bank-stock study](https://www.federalreserve.gov/econres/notes/feds-notes/how-u-s-bank-stock-prices-respond-to-geopolitical-risk-20260602.html)

# Forecast explorer

The current forecast anchors on the 2026 Q3 filing. The dynamic path also uses the November Philadelphia Fed survey and market observations through 20 November.

![Morgan Stanley forecast and scenario paths](visualize\:fde1_bGliZmlsZV9IdUhUWDJqdzJzdDdpRWEwT1VVdWl3_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

# What held up in testing

| Model | Development MAE | Nine-quarter test MAE |
| - | -: | -: |
| Repeat last | $1.02B | $1.72B |
| GDP incumbent | $0.82B | $2.60B |
| Dynamic blend | $0.75B | $2.83B |
| Origin-anchored dynamic blend | $0.75B | $2.42B |

The common development comparison spans 20 overlapping nine-quarter forecasts. The archived test starts from 2024 Q2. The new forecasts were frozen before opening the archived outcomes. The test period had been used in earlier work.

The dynamic forecast missed the higher level of earnings. It underpredicted non-interest income by $3.35B per quarter, with a $1.09B underprediction of non-interest expense. Net non-interest accounted for $2.27B of the $2.83B PPNR shortfall.

# Economic sensitivities

The line-item NIR model matched six of seven later development-path directions. The GDP incumbent matched two. The more responsive model still had higher dollar level error. The equity shock reduced nine-quarter PPNR by about $3.4B–$3.6B in two model specifications. A parallel 100 bp increase shifted both gross interest lines by about $28B over nine quarters, with little change in net interest. GDP, wage and commercial real estate effects depend heavily on specification.

# Operating growth

Wealth Management fee-based client assets rose from $2.19T in 2024 Q2 to $3.16T in 2026 Q3. Consolidated GAAP asset-management revenue rose from $5.42B to $7.25B. A follow-up model that projects fees from fee-based assets helps explain the growth and the equity exposure. It had higher prior-period forecast error than repeat-last. [Morgan Stanley September 2026 Form 10-Q](https://www.sec.gov/Archives/edgar/data/895421/000089542126000293/ms-20260930.htm)

# Report and research files

The report covers the four lines, the frozen test, the economic input diagnostics and the Federal Reserve scenario comparison.

- [Research report and charts](library-file\:fde1_bGliZmlsZV82STRqOWFYV3JpZGdWS3BpOFNzdVBn_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

- [Quarterly forecasts CSV](library-file\:fde1_bGliZmlsZV9nWFVfb1ZFdURKSU9BengwVWk5S2x3_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

- [Reproducibility bundle with code, inputs and results](library-file\:fde1_bGliZmlsZV8wR3o1d3dTZGFRYWJKMmNSUE5zeEZn_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

## Follow-up on the 10% MAPE target

The growth and capital-markets blend scored **9.27% MAPE**, versus **19.14%** for repeat-last, across 36 retrospective forecasts from eight origins. The available horizons span one through eight quarters. Giving each origin equal weight puts the blend at **10.02%**, versus **16.71%** for repeat-last.

On the previously scored nine-quarter path from 2024 Q2, the filing-based model scored **9.75%** under a scenario with 10% annual equity growth and 6% annual asset growth. The strongest scenario scored **5.83%** under 25% annual equity growth and 14% annual asset growth. Those assumptions were explored after the path had already been scored. The best point forecast across the original 20 complete nine-quarter origins remains **21.47% MAPE**.

![Nine-quarter recovery scenarios and MAPE][image19]

In the model’s scenario tests, higher rates raise gross interest income and expense, equity declines reduce noninterest income, and higher wage growth raises noninterest expense. Every locked forecast reconciles those four components to regulatory PPNR. A separate check found that modeling disclosed net client flows cut fee revenue MAPE from 13.87% to 10.97% over 24 complete origins with a flat equity path. The change helped the longer historical replay but raised aggregate PPNR error on the more recent origins.

The blend projects **$7.01B** in 2026 Q4 versus **$6.62B** for repeat-last. Six nine-quarter paths through 2028 Q4 are locked for future scoring. The blend projects $80.70B cumulatively, a growth-sensitive result. The long-horizon anchored alternative projects $71.90B and repeat-last projects $59.62B.

- [Accuracy extension report and charts](library-file\:fde1_bGliZmlsZV9DX3Q2b19udno3eUMzSVRMc0tTYzln_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

- [Locked 2026 Q3 prospective forecast CSV](library-file\:fde1_bGliZmlsZV9NbTdJLXp2VDd2SVR1QUIycXlXWGZB_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

- [Extension bundle and original research inputs](library-file\:fde1_bGliZmlsZV9fSm16WUNsc2U0NnE0ZW1TcVlRSDhB_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

## Driver chartbook

The lagged Hamilton output gap was the clearest new candidate for medium-horizon non-interest income. This replay follows all four FR Y-9C components from the historical moves to the incremental forecast tests, then checks how different shocks change the nine-quarter PPNR path.

- [PPNR Driver Chartbook PDF](library-file\:fde1_bGliZmlsZV85MGZWakZGQjJ2TmVUY0twZFpCVkxB_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

- [Driver forecasts scores scenarios and code](library-file\:fde1_bGliZmlsZV94Q1Y5M1E3Y09HekUzVW55M3p2X1pR_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

### Forecast progress

![Forecast progress][image20]

Adding the lagged output gap to the growth and capital-markets blend lowered recent MAPE from 9.27% to 8.84%, and from 10.02% to 9.87% when each origin gets equal weight. Eight distinct target quarters leave substantial uncertainty around that small gain. I would keep the prior dynamic blend as the longer-history comparison, where it still leads at 21.47%.

### The four PPNR components

![The four PPNR components][image21]

From 2024 Q2 to 2026 Q3, the four-quarter average PPNR rose $3.27B per quarter. Non-interest income contributed $4.87B, higher operating costs absorbed $2.69B, and net interest added $1.09B. The first place I would look for a repeatable signal is inside non-interest income, especially the difference between recurring asset fees and cyclical capital-markets revenue.

### Interest income and funding costs

![Interest income and funding costs][image22]

From 2022 Q1 to 2023 Q3, gross interest income and expense rose $11.08B and $10.89B, leaving a $0.18B net gain. A distributed deposit-share signal cut one-quarter interest-expense MAE by 21% in the historical replay, with a paired interval that included zero. I would estimate repricing separately for deposits, repo and wholesale borrowing before using funding mix at longer leads.

### Equities and fee income

![Equities and fee income][image23]

The last three available quarterly equity returns cut one-quarter fee-revenue MAE by 32% across 29 historical origins and by 9% across eight later origins. A lagged credit-spread change reduced one-quarter trading error historically, then increased it by 12% on the later origins. I would model fee-paying balances first and give trading a wider scenario range.

### Economic slack and capital markets

![Economic slack and capital markets][image24]

At four quarters ahead, the lagged Hamilton gap cut non-interest-income MAE by 35% and the distributed gap cut investment-banking MAE by 33% against their benchmark. The non-interest-income gain was 21% across five recent origins, and the latest-available gap by itself was nearly flat at four quarters. This is the cycle signal I would carry forward with a small weight and compare against vintage unemployment slack and deal activity.

### Wages and compensation

![Wages and compensation][image25]

Revenue and compensation growth had a same-quarter rank correlation of 0.79. Adding lagged financial wages changed one-quarter total non-interest-expense error by roughly zero and raised four-quarter error by 19%. I would keep wages as a cost assumption and forecast bonuses against expected revenue and the compensation ratio.

### Lag and forecast horizon

![Lag and forecast horizon][image26]

Recent equity moves help near-term fees, while older or pooled measures of economic slack help farther out. Deposit share helped mainly at one quarter, and its four-quarter variants all raised interest-expense error in this replay. I would keep lead-specific rules and judge a lag by how it performs across periods.

### What held up across periods

![What held up across periods][image27]

The standalone gap reduced four-quarter non-interest-income error in both target eras and on the recent origins. Adding credit spreads gave a bigger earlier gain and raised recent error by 26%. I would reserve that joint model for a scenario until it survives a fresh cycle.

### How much better inputs could help

![How much better inputs could help][image28]

For the 2021 Q4 origin, supplying the later Treasury path cut gross interest-expense MAE from $6.02B to $0.98B per quarter, while PPNR error stayed near $2.36B. Supplying later equity prices helped PPNR in all three hindsight episodes. That makes the fee and capital-markets inputs a better place to look for near-term PPNR forecast gains.

### Conditional paths and funding stress

![Conditional paths and funding stress][image29]

A persistent 100 bp parallel rate shock changes nine-quarter PPNR by just +$0.04B in the model, while an extra 25 bp on the funding book costs $6.41B with asset yields fixed. The risk-off recession costs $12.73B and the higher-rates and sticky-wage bundle costs $10.21B. I would prioritize the funding spread paid over market rates when testing downside.

### Compare conditional paths

![Morgan Stanley conditional PPNR paths](visualize\:fde1_bGliZmlsZV9ybHhRUW9hTVlEYS0yRmlTNWg2UU53_FileDrive_2226b3fa60ec81919dab505e815ed5d2)

The fading and persistent Treasury shocks produce different gross interest lines and similar cumulative PPNR. The funding-basis shock isolates what happens when the firm pays a higher spread on its funding book while asset yields stay fixed.

### How the tests were scored

Lag 0 uses the newest available value at a forecast origin. GDP, wages and CPI carry an additional quarter for publication timing. Each challenger and its control share a bias estimate from the same matured targets. The replay approximates release dates, and a few GDP vintages have gaps.

The 8.84% is calculated across 36 retrospective forecasts for eight distinct quarters. A paired target-block interval for the MAPE change spans −2.89 to +2.31 percentage points. The previously locked forward submission remains the prospective comparison.

The Fed’s PPNR and CLASS models motivated the rate, funding, markets and expense hypotheses. FFIEC and SEC filings supply the accounting data, and the Philadelphia Fed vintage series supplies the GDP activity proxy. [Federal Reserve PPNR models](https://www.federalreserve.gov/supervisionreg/files/fall-2026-pre-provision-net-revenue-models-description.pdf) · [New York Fed CLASS model](https://www.newyorkfed.org/research/staff_reports/sr663.html) · [FR Y-9C data](https://www.ffiec.gov/npw/FinancialReport/FinancialDataDownload) · [Morgan Stanley filings](https://www.sec.gov/edgar/browse/?CIK=895421\&owner=exclude) · [Philadelphia Fed GDP vintages](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/real-time-data-set-for-macroeconomists)
