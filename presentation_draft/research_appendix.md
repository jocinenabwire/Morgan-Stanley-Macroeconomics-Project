# Morgan Stanley PPNR research update

These two charts can support the discussion after the main presentation. The historical challenger has training results and a saved forecast from 2024 Q2. Its holdout score is pending.

## Historical forecasts

The original search evaluated **38.8 million documented OLS fits** and **11,000 documented VAR fits**. The later experiments kept the 32-quarter windows and nine-quarter forecast paths, then checked how much each component gained over simply repeating its last value. The strongest fixed challenger uses a damped net-interest model, a non-interest revenue model built around GDP, credit and labor, and an expense model with a compensation bridge.

| Historical training comparison | Challenger | Repeat last PPNR |
|---|---:|---:|
| All 20 origins, Q1–9 | 19.16% | 28.69% |
| Seven later origins, Q7–9 | 20.49% | 46.67% |
| Seven later origins, Q9 alone | 28.54% | 42.87% |

Using archived data lowers full-sample PPNR MAPE from 20.15% to 19.16% relative to the same model using revised credit and labor data. Each start contributes a nine-quarter forecast. The 180 forecast comparisons cover 28 distinct actual quarters. The candidate beats repeat-last on 16 of 20 starts. Repeated model development used this history.

**Suggested figure** [Historical PPNR MAPE by forecast horizon](../research_training_20261122/followup/macro_vintage_training_comparison.png)

## Stress sensitivity

Under the 2026 domestic scenarios, the candidate projects **$31.33bn** of cumulative baseline PPNR and **$13.24bn** under severe assumptions using its original credit and labor forecasts. Allowing wider BBB spreads and higher unemployment to feed into the revenue model lowers severe PPNR to **–$0.41bn**. Credit drives most of the change. Altering the six-quarter bridge shifts the severe total by only **$0.20bn** with the other assumptions fixed. The Fed published **$41.9bn** in its severe case and used a 2025 Q4 start. Our firm balances are fixed at 2024 Q2. [Fed scenarios](https://www.federalreserve.gov/publications/2026-stress-test-scenarios.htm) · [Fed results, Table A.20](https://www.federalreserve.gov/publications/files/2026-dfast-results-20260624.pdf)

**Suggested figure** [2026 quarterly and cumulative PPNR](../research_training_20261122/followup/fed_2026_transmission_sensitivity.png)

In the fully linked sensitivity, lower equity prices contribute **–$15.25bn** and wider credit spreads **–$11.95bn** to the $31.74bn difference from our baseline. The model gives the GDP downturn a positive contribution because the fitted GDP effect holds other variables fixed. That sign and the weak net-interest response are priorities for the next stress-model iteration. [Shock contributions](../research_training_20261122/followup/fed_2026_channel_contributions.png)

The company filings give two checks for the stress discussion. First, Y-9C net interest was $1.21bn higher than SEC net interest at 2024 Q2, while the reconstructed PPNR totals differed by $3m. Second, the disclosed +100 bp sensitivity for Wealth Management net interest was +$462m over a year. Our consolidated model gives about +$0.6m. These figures have different reporting scopes. They show where a better definition and exposure bridge would matter. [2024 Q2 Form 10-Q](https://www.sec.gov/Archives/edgar/data/895421/000089542124000403/ms-20240630.htm)

[Experiment log and source tables](../research_training_20261122/followup/README.md)
