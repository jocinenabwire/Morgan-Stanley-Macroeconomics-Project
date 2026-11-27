# Training verdict: direct, origin-known Hamilton gap

Written after `run_direct_training.R` (output in `direct_training_run_output.txt`), before the informational run. Training data only: origins 2017 Q2 – 2022 Q1, leads 1–9. Design and rule fixed in `PREREGISTRATION.md`.

## Verdict

**The direct gap does not enter the 2024 Q2 model.** All four rules fail (literal thresholds, D1 and D3, and also against F's exact values).

Best-by-rule spec X = **G1** (point gap: the origin's newest-vintage Hamilton gap, G^(o)[o−1]). G1's all-lead NIR MAE is 1.5479; G4 (4-quarter distributed-lag gap) is 1.6637.

## Rule results (PREREGISTRATION 7.6)

| Rule | Result | Threshold | Pass |
|---|---|---|---|
| D1: X all-lead primary NIR MAE | 1.5479 | < 1.178 (literal); F exact 1.1785 | no |
| D2: origins where X beats F (origin mean over leads 1–9) | 2 of 20 (18 worse) | ≥ 11 | no |
| D3: X PPNR MAE, plugged into F's slot | 0.9931 | < 0.690 (literal); F exact 0.690386 | no |
| D4: eligible regime groups where X's NIR MAE < F's | 0 of 6 | ≥ 2 | no |

Paired vs F, all leads: NIR diff +0.369 (95% origin bootstrap [0.148, 0.617]); PPNR diff +0.303 [0.138, 0.485].

## Numbers behind the verdict

**NIR dollar MAE, primary (assets at origin), 20 origins, leads 1–9:**

| Model | MAE (USD bn/qtr) |
|---|---|
| F (frozen NIR slot) | 1.1785 |
| Repeat-last NIR | 1.6029 |
| S0 direct, no gap | 1.5647 |
| **G1 direct, point gap** | **1.5479** |
| G4 direct, DL gap | 1.6637 |

- G1 vs S0 (the within-design test): −0.017, 11 origins better, 9 worse. A small gain, not a clear one.
- G4 vs S0: +0.099, 8 better, 12 worse.
- Secondary (half-trend assets): S0 1.5274, G1 1.4590 (11 better / 9 worse vs S0), G4 1.5219 (10 / 10). The secondary result does not change any verdict; only the primary decides.

**Where G1 differs from F, by lead** (primary, mean abs error):

| Leads | G1 | F | G1 − F | G1 − S0 |
|---|---|---|---|---|
| 1–2 | 0.87 | 1.03 | −0.163 (only 9 of 20 origins better than F) | −0.210 |
| 3–4 | 1.33 | 1.16 | +0.165 | −0.117 |
| 5–9 | 1.91 | 1.24 | +0.664 | +0.100 |

G1 is better than F at leads 1–2 on average. But the gain is concentrated in a few origins, and G1 is worse at every lead from 3 to 9. The all-lead rule therefore fails on the long leads.

**Line items (supporting, not decisive; dollars primary, vs S0):** A220 G1 +0.224 (worse), C888 G1 −0.021 (7 of 20 better), C886 G1 −0.007 (9 of 20). Ratio errors in bp: A220 +2.0 bp worse; C888 −0.03 bp; C886 +0.14 bp. No line item shows a clear gain.

**Regime groups (NIR primary, leads 1–9, G1 minus F; origins as in the previous test):**

| Group (n origins) | G1 − F | Verdict |
|---|---|---|
| Rate falling (6) | +0.464 | no gain |
| Rate stable (6) | +0.466 | no gain |
| Rate rising (8) | +0.226 | no gain |
| Equity up (18) | +0.393 | no gain |
| Equity down (2) | +0.155 | no verdict (n < 4) |
| Gap at origin negative (8) | +0.232 | no gain |
| Gap at origin positive (12) | +0.461 | no gain |

Every eligible group is worse than F. The S0 comparison by group is in `direct_scores_by_regime_training.csv`.

## Validation (code checks, all passed)

- **V1 (F replication):** F's NIR and PPNR match the saved training file at all 20 origins. Max |diff| 4.97e−14 bn (NIR), 5.33e−15 (PPNR).
- **V2 (no projected gap):** asserted inside `direct_fit()` at every fit. No regressor uses a quarter at or after the origin.
- **V3 (pairs):** every fit has target ≤ origin (max(target − origin) = 0). Pairs per fit: min 25, max 32, all ≥ 20.
- **V4 (PPNR identity in the training file):** max residual 2.2e−15 bn.
- **V5 (ratio construction):** max |R·TA/100 − X| 1.8e−15 bn.
- **V6 (independent cross-check, `validate_direct_fit.R`):** 56 of 72 sampled fits match an independent `lm()` that indexes gaps by quarter label, to ≤ 1.1e−16. The 16 skipped fits need gap quarters before 2009 Q1, which the label-based check cannot index. They use the same code path as the checked ones.

## Caveats on reading this verdict

1. **Not a like-for-like comparison with F.** The direct design has no equity term and no credit, vacancy or wage controls. F has them all, plus the GDP-gap equation. The gap is judged against S0 (the same direct design without it) and against F (which the rule requires). G1's loss to F at long leads is probably the missing equity and control terms, not the gap alone. This is stated in PREREGISTRATION section 10, not discovered afterwards.
2. History gaps come from origin o's vintage (PREREGISTRATION 2.4). This may flatter the gap design.
3. Twenty origins overlap heavily. The regime groups overlap heavily too (the falling-rate and negative-gap groups are mostly 2020–2021).

## Next step

The informational run (PREREGISTRATION 8) uses X = G1 from origin 2024 Q2, on the 2024 Q3 – 2026 Q3 test window. Its output will be labelled informational and is not a basis for any change to this verdict.
