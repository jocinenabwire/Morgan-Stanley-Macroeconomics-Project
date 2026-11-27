# Morgan Stanley | Why our 2026 stress net interest income is below the Fed's

Over 2026 Q1 to 2028 Q1, our severely adverse net interest income is **$21.04bn** and the Fed's is **$44.90bn**, a **$23.86bn** gap. The model uses 2024 Q2 Morgan Stanley data, while the Fed specifies December 31, 2025 as the effective date for firms' financial data. This audit isolates the first observation carried into the recursion, the fixed scale of total assets and the history used to estimate the equation. It uses no post-cutoff company outcomes. [2026 scenario description](https://www.federalreserve.gov/publications/2026-stress-test-scenarios.htm) · [Fed published results, Table A.20](https://www.federalreserve.gov/publications/files/2026-dfast-results-20260624.pdf)

## Interest income and expense

USD billions over nine quarters. Both of our non-interest variants share these amounts.

| Component | Baseline | Severely adverse | Change |
|---|---:|---:|---:|
| Gross interest income | 101.14 | 50.71 | −50.43 |
| Gross interest expense | 78.34 | 29.67 | −48.67 |
| Net interest income | 22.80 | 21.04 | −1.76 |
| Expense on repos and federal funds | 23.22 | 17.95 | −5.28 |
| Expense on deposits | 15.24 | 4.39 | −10.85 |
| Trading liabilities, other borrowing and signed other expense | 37.37 | 4.82 | −32.55 |
| Subordinated debt expense | 2.51 | 2.51 | 0.00 |

The model forecasts **net interest income directly** from the annualized net interest income-to-average-total-assets ratio. It separately estimates interest expense for the funding categories. Gross interest income is then calculated as forecast NII plus forecast interest expense. That accounts for most of the simultaneous gross income and expense decline. For example, reducing our wholesale expense forecast by $1bn would also reduce our implied gross income by $1bn and leave net interest income unchanged. The model does not give an independent view of asset yields.

The short Treasury rate cut drives a large reduction in merged wholesale expense, which has an estimated 0.20 lag coefficient. Deposits reprice more slowly, then hit the model's zero floor in the last two stressed quarters. Repo cost begins at 2024 Q2 observed cost and adjusts by the short-rate change times repo exposure, with its own zero floor. Subordinated debt remains fixed. These are funding assumptions and can be assessed separately even though they do not drive the gap in the net model.

The fitted NII-to-assets equation is approximately:

```text
annualized NII / assets (%) =
  0.456 + 0.425 × prior quarter ratio
        + 0.0102 × three-month Treasury rate
        − 0.00974 × (ten-year Treasury yield − three-month Treasury rate)
```

Using the adverse short-rate path alone lowers our nine-quarter NII by $1.25bn relative to baseline. Using the adverse term spread alone lowers it by $0.51bn. The bridge and assets are unchanged. The two effects add exactly in this linear equation. The term-spread coefficient is a fitted association, not a causal estimate.

The Fed publishes firm-level **net** interest income for 2026. Its public firm results do not identify how much of the gross gap lies in interest income versus expense. To illustrate the arithmetic, adopting the Fed's net total with our expense fixed at $29.67bn would require $74.57bn of gross interest income. With our gross income fixed at $50.71bn, expense would instead need to be $5.81bn. These are hypothetical combinations, not estimates of the Fed's gross lines. The Fed has separate asset and funding categories, including some based on detailed portfolio information. [Results data dictionary](https://www.federalreserve.gov/supervisionreg/files/DFAST_data_dictionary_2026.pdf) · [Fed description of its PPNR models](https://www.federalreserve.gov/publications/2025-june-supervisory-stress-test-methodology-descriptions-supervisory-models.htm) · [2026 methodology updates](https://www.federalreserve.gov/publications/files/2026-february-supervisory-stress-test-methodology.pdf)

## How much does the 2024 Q2 starting point explain?

| Sensitivity, one assumption at a time | Adverse nine-quarter NII | Change versus our run |
|---|---:|---:|
| Original model | $21.04bn | — |
| Add 100 bp to the inherited ratio in 2024 Q2 | $21.05bn | +$0.013bn |
| Restore the observed 2024 Q2 ratio immediately before the Fed path | $21.53bn | +$0.49bn |
| Add 100 bp to our ratio immediately before the Fed path | $23.28bn | +$2.24bn |
| Keep the same ratio forecast and use the Fed-implied asset scale | $24.64bn | +$3.60bn |
| Repeat the observed 2024 Q2 dollar NII for nine quarters | $29.48bn | +$8.44bn |

**The inherited ratio fades quickly.** With a 0.425 quarterly lag and six bridge quarters, only 0.25% of a change to the original ratio remains by 2026 Q1. The $3.28bn reported in 2024 Q2 is the highest ratio among the last 12 training quarters after scaling by two-quarter average assets. Choosing any other initial ratio from those quarters moves the nine-quarter total by $0.004bn or less. Repeating the last reported dollar NII shows what a persistent anchor would do. It changes the forecast equation and is shown solely as a reference.

**Frozen asset scale matters more than the initial ratio.** Our balance sheet is held flat at $1.212tn in total assets. The Fed's Table A.20 pairs its projection amounts with percentages of nine-quarter average total assets. Treating both columns as rounded to one decimal implies roughly $1.418tn to $1.422tn from the four PPNR rows. At the midpoint, applying the same forecast ratio yields $24.64bn, explaining about 15% of the difference. This uses the Fed's projected average scale, not its actual year-end balance sheet. The comparison isolates size. It does not estimate the effect of a changed mix of assets and funding.

**The larger residual is a difference in net interest income per dollar of assets.** The modeled annualized ratio averages **0.77%** in our adverse path. The Fed's published total and implied balance scale correspond to about **1.41%**. Rescaling our assets leaves **$20.26bn** of the gap. Re-estimating the same model on windows from 16 to 60 quarters ending in 2024 Q2, with identical seeds and paths, gives $17.30bn–$24.94bn. The residual may include differences in portfolio mix, yields, deposit pricing, hedges, supervisory assumptions and training vintages. The public net figure does not identify their individual effects.

[Chart](interest_gap.png) · [Quarterly breakdown](quarterly_interest.csv) · [Macro driver attribution](macro_driver_effects.csv) · [Starting-point checks](starting_point_sensitivities.csv) · [Asset-scale calculation](scale_vs_margin_gap.csv)

## Reproduction

Run from the project root in RStudio after generating the existing presentation candidate CSVs.

```r
source("Analyze_PPNR_Fed2026_net_interest.R")
source("Plot_PPNR_Fed2026_net_interest.R")
```

The script reconciles the four expense categories and reproduces the original gross and net interest forecasts under both Fed paths. All diagnostic CSVs were reproduced from historical files physically truncated at 2024 Q2. Prescribed public scenario inputs and the Fed's published projections are used only as inputs to the scenario and the external comparison.
