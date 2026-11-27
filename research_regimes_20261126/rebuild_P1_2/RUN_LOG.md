# P1.2 run log

Chronological record. Nothing here changes a frozen rule; deviations are also listed in `decision.md`.

| step | event (all on 2026-11-27) |
|---|---|
| 1 | Read the brief (rebuild_plan.md, P1.2 and shared protocol), AUDIT.md, fee-asset and fee-bridge definitions and coverage notes, and SOL_REVIEW_D.md (E*TRADE and Eaton Vance lessons). Confirmed SP500 starts 2016-11-28, so NASDAQCOM is the equity proxy. |
| 2 | **Exposure incident.** A header and row-count read used the break `quarter == "2024Q2"`. The file labels quarters `"2024 Q2"`, so the break never fired and the nine `after_2024Q2 = TRUE` fee-asset rows (2024 Q3–2026 Q3) were printed. They were not used for any input, rule, window, or score. Every later reader stops on the flag. |
| 3 | `PREREGISTRATION.md` written before any scoring code ran. §0 discloses the exposure. |
| 4 | `scripts/wm_fee_engine.py` written. The first training run crashed in `summary_stats` on a missing `R` key, after writing the predictions CSV and before any scorecard. The crash was a column-name mismatch. Fixed by adding `R` to each row. The outputs from that crashed run were deleted and regenerated. |
| 5 | Frozen hashes recorded in `sha256_freeze_before_training.txt` (script and PREREGISTRATION), before the first complete training run. |
| 6 | Training run, primary series: 324 origin × lead rows; H1 17; ALL 132; PATH 45. Outcome FAIL under §9. |
| 7 | Training run, S1 sensitivity: H1 9; outcome INCONCLUSIVE (sufficiency). |
| 8 | `scripts/summarise_training.py` written. Its hash appended to the freeze file before it ran. It produces direction hit rates, equal-origin and equal-target weighting, seasonal-reference-age strata, and the markdown scorecard. Does not alter predictions or the verdict. |
| 9 | Hand check of origin 2019 Q1: the yield median (0.01007) and the control (2437) match the stored predictions. |
| 10 | `decision.md` written from the frozen outcome. The informational run has not started. |

## Deviations found after registration (recorded, not corrected)

- **PREREGISTRATION §8, S_path expectation.** The text says "very few" complete paths, because seasonal Q4 2021 has no earlier value. The rule finds Q4 2014, so PATH has 5 origins (2021 Q1–2022 Q1; 45 cells). The rule was applied as written. The expectation was wrong.
- **PREREGISTRATION §9, FAIL wording.** It says "RL-same or SN, whichever is better". The best comparator in the sample is CTRL. Reported as a wording slip; the outcome is unaffected.
- **Hand-check of H1 count.** The pre-run estimate of about 19 h1 cells was low. The rule removes the three Q1 targets whose Q4 origin lacks WM revenue. 17 cells remain.

## Files produced at this stage

- `outputs/predictions_training_primary.csv`, `outputs/predictions_training_S1.csv`
- `outputs/scorecard_training_primary.{csv,md}`, `outputs/scorecard_training_S1.{csv,md}`
- `outputs/verdict_training_primary.json`, `outputs/verdict_training_S1.json`
- `outputs/directions_*.csv`, `outputs/equal_weighting_*.csv`, `outputs/seasonal_reference_age_*.csv`, `outputs/fallback_*.csv`, `outputs/qa_*.json`
- `decision.md`, `RUN_LOG.md`, `sha256.txt` (training hashes, written next)
- Informational outputs (`informational/`) are produced only after the training hashes are written.
