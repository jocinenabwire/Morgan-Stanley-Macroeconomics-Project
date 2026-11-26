# Dry-run verification (training data only)

**What was run.** `score_final_test.py` in its default *sealed* mode, which can read only the pinned training outcome file and only target windows ending by 2024 Q2. Forecasts are the frozen candidate F's saved training-origin forecasts, rebuilt in the frozen-file schema by `make_dryrun_inputs.py` (NIR: `alfred_control_forecasts.csv`; II, IE: `net_interest_forecasts.csv`, damped-margin model; NIE = NIR − frozen-implied NNI from `hypothesis_tests/forecasts_long.csv`). The saved PPNR in `alfred_control_forecasts.csv` was *not* used to build the files; it served as an independent identity check: max |II − IE + NIR − NIE − saved PPNR| over 180 cells = 1.2e-14 bn.

**Headline: origin 2022 Q1, targets 2022 Q2 – 2024 Q2 (9 quarters).**

| Metric | Script | Project's saved score (`frozen_stability_by_origin.csv`) |
|---|---|---|
| Candidate PPNR MAPE | 21.2178% | 21.2178% |
| Candidate PPNR MAE | 0.72087 bn | 0.72087 bn |
| Repeat-last PPNR MAPE | 44.2409% | 44.2409% |
| Repeat-last PPNR MAE | 1.29533 bn | 1.29533 bn |

**All 20 origins (2017 Q2 – 2022 Q1)**: 80 comparisons (4 metrics × 20 origins) agree to a maximum absolute difference of 9.95e-14. Pooled: model MAPE 19.1557%, MAE 0.6904 bn; repeat-last MAPE 28.6852%, MAE 1.0185 bn (project: 19.16% / 0.690 and 28.69% / 1.018). Full table: `DRYRUN_VERIFICATION_table.md`. Reproduce: `python3 dry_run/make_dryrun_inputs.py && python3 dry_run/verify_dryrun.py` from `final_test_protocol/`.

**Seal tests (all refused before any outcome file was opened):** origin 2024 Q2 without `--unseal`; a non-pinned outcome path (a nonexistent decoy was used, never a real sealed file); `--unseal` without protocol arguments; `--unseal` with a wrong protocol hash; `--unseal` with a correct hash but an uncommitted protocol file. No `--unseal` run succeeded, no lock file exists.

**Mechanics tests (not evidence about the model):** criteria (c)–(e) exercised on origin 2022 Q1 with a *synthetic* range (point ± 5.70bn) and the pinned cumulative taken from the saved training PPNR; a wrong hash and wrong pinned cumulative correctly fail (e) and (d). `dry_run/output_2022Q1_full/` and `output_negative_test/`.

**Not verified:** the unseal path itself (protocol-slot parsing, git-clean check, lock file, test-file read) cannot be run without opening the sealed period. The slot parser was unit-tested on the unfilled protocol. The unseal path should be reviewed by reading the code before signing.
