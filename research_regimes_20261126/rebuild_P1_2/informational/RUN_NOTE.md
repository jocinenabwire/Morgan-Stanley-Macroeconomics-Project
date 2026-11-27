# Informational run note

- Run after the training decision and `sha256.txt` were written. The frozen script was checked against `sha256_freeze_before_training.txt` immediately before the run (OK).
- Command: `python3 -I scripts/wm_fee_engine.py --mode informational` (primary series). Output: `predictions_informational_primary.csv`, `scorecard_informational_primary.csv`, `verdict_informational_primary.json`, `fallback_informational_primary.csv`, `qa_informational_primary.json`.
- Summary written by `scripts/report_informational.py` into `INFORMATIONAL_2024Q3_2026Q3.md` (labelled "Informational — previously used period").
- The verdict JSON reads INCONCLUSIVE because the informational H1 sample has 9 target quarters (12 required). The frozen §9 rule was not re-applied to these cells, and the training decision is unchanged.
- This period is not a clean holdout (PREREGISTRATION §0 and ERRATA item 3).
