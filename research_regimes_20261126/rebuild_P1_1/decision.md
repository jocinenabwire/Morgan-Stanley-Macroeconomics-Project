# P1.1 decision — filing-based PPNR run-rate control (P1.1-RR-v1.0)

Date: 2026-11-27. Written after the ranking stage (`p1_1_rank.py`) and before any 2024Q3–2026Q3 file was opened. Rule: `PREREGISTRATION.md` §7, applied mechanically to PPNR on design D1 (fixed path, 20 origins × leads 1–9, 180 cells, 28 target quarters, targets ≤ 2024Q2). Numbers are from `promotion_table.csv` and `scorecard_long.csv`.

## Verdict

**No candidate passes the historical screen. P1.1 is not promoted. C2 is not promoted. F remains the incumbent.**

The answer to the brief's first decision question is **no**. The filing-based PPNR control, as specified here, should not be approved for the main path on this evidence.

| Candidate | MAE vs stronger naive (RL, USD bn) | MAE vs F | R² vs RL | R1 | R2 | R3 | R4 | Screen |
|---|---|---|---|---|---|---|---|---|
| **P1.1** | 0.9994 vs 1.0185 (**−1.9%**, need ≤ −5%) | 0.9994 vs 0.6904 (**+44.8%**) | +0.040 | FAIL | FAIL | pass | FAIL | **FAIL** |
| **C2** | 0.7753 vs 1.0185 (−23.9%) | 0.7753 vs 0.6904 (**+12.3%**) | +0.421 | pass | FAIL | pass | FAIL | **FAIL** |

R4 is "R1–R3 still hold when each target year is omitted". It fails for both because R1 or R2 fails on the full sample.

### Paired target-block intervals (95%, 28 target-quarter blocks, 10,000 draws, seed 20261127)

| Comparison | Mean difference (USD bn/qtr, candidate − benchmark) | 95% interval |
|---|---|---|
| P1.1 − stronger naive (RL) | −0.019 (−1.9%) | [−0.164, +0.124] — includes zero |
| P1.1 − F | +0.309 (+44.8%) | [+0.139, +0.478] — excludes zero; P1.1 is worse than F |
| C2 − stronger naive (RL) | −0.243 (−23.9%) | [−0.339, −0.153] — excludes zero; C2 beats naive |
| C2 − F | +0.085 (+12.3%) | [−0.019, +0.190] — includes zero; C2 cannot be separated from F, but its point estimate is worse |

## Why P1.1 fails

- **Gross lines.** All four gross lines have higher MAE than repeat-last on D1: II +2.3%, IE +3.1%, NIR +8.0%, NIE +36.1%. NIE is the worst (MAE 1.27 vs RL 0.93, R² −0.57). NIR also fails R1–R3 (R² −0.14). II and IE have slightly positive R² vs RL (+0.05 and +0.09) because their squared errors are a little smaller, but their absolute errors are larger.
- **By lead (PPNR MAE, D1).** P1.1 is worse than repeat-last at leads 1–5 (lead 5: 1.058 vs 1.050) and better at leads 6–9 (for example lead 7: 1.181 vs 1.295). It is worse than F at every lead, and the gap is widest at leads 6–9 (lead 6: 1.057 vs 0.577 for F). The long-lead gain over repeat-last therefore does not reach the incumbent. Source: `scorecard_summary.md` §2.
- **Likely mechanism (not tested here).** The seasonal mean is built from observations two years back, and the half-retained shift at short leads and the zero shift at long leads are the only level adjustments. Why the gross lines drift away from the actuals has not been diagnosed; that would need its own brief.
- **Direction is the one bright spot.** P1.1 gets 113 of 180 PPNR direction calls right (62.8%), against 52% for seasonal repeat and 50% for the causal majority sign. Its level error is still larger than repeat-last's.

## Why C2 fails

C2 beats the naives comfortably (R1 and R3 pass; R² vs RL is +0.42), but it is 12.3% worse than F on pooled PPNR MAE. The rule requires a 5% improvement on F. The 25/75 and 75/25 sensitivities (labelled, not eligible) show the same pattern: 75/25 is 2.5% worse than F, and 25/75 is 27% worse.

## Other results (descriptive, not verdicts)

- **Fixed-path PPNR.** MAPE is 26.7% for P1.1, 28.7% for RL, 28.8% for SR and 19.2% for F. The repeat-last and F MAPEs reproduce the audit's published 28.69% and the local 19.16% exactly, which confirms the benchmark alignment.
- **Rolling repeat-last (later-information comparator, descriptive).** Its MAE is 0.633, and it is not a valid comparator for a fixed path. It is shown only for completeness.
- **h1 rolling design (D2, 23 origins).** P1.1 has PPNR MAE 0.773 vs RL 0.715 (worse). On the 15 F-matched origins, P1.1 is 22% worse than RL, and F is worse than RL too (0.829 vs 0.646). C2 passes R2 (0.82 × F) but fails R1 (1.05 × RL). D2 is descriptive only.
- **Equal-origin and equal-target weighting** do not change any ranking.

## What this run does not show

- It does not reproduce the external filing model. No code bundle was available, so this is a transparent control only.
- The P1.2 NIR bridge replacement (P1.1's "separate candidate") is **not run**. The brief makes it conditional on P1.1 qualifying, and it does not.
- No prospective evidence exists. The historical screen is development evidence on a training panel that F and the audit already used.

## Decisions taken

1. **P1.1 is not promoted.** It is not registered for prospective 2026Q4 scoring as the main path. The brief's own protocol allows prospective scoring only after a historical screen pass, and the screen failed.
2. **C2 is not promoted.** It is kept as a documented, labelled sensitivity only.
3. **F remains the incumbent** for the PPNR path. Nothing here changes the frozen F decision.
4. **The informational step (2024Q3–2026Q3) is run as specified,** with zero selection weight. It cannot change this verdict. It is run because the brief requires it once code and rules are frozen, not because it bears on the decision.

## Interpretive choices fixed before scoring (see `PREREGISTRATION.md` §4)

- Seasonal mean base, not the most recent same-quarter observation. The alternative reading is **not run**; see the decision question in the report.
- "Common" shift is read as the same formula applied to each line, with its own shift.
- Shift retention is applied to the seasonal mean. PPNR is the sum of the four line forecasts, so the accounting identity holds by construction.

## Exposure disclosure

During file inspection (before the pre-registration was written), `head -5` on `research_regimes_20261126/model_2024Q2/k_test/frozen_F_2024Q2.csv` displayed the header and the first four F forecast rows (2024Q3, 2024Q4, 2025Q1, 2025Q2). These are forecasts, not outcomes. No test outcome value was displayed. F's frozen forecast values are fixed artifacts, and the informational scoring uses them unchanged. The k_test decision also records earlier exposure of the 2024Q3 and 2024Q4 test outcome rows, which this run did not use.
