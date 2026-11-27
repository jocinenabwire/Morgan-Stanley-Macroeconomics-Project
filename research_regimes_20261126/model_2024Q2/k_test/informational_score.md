# Informational — previously used period

**Informational — previously used period.** This label is applied per SPEC_V2 §"Balance sheet, scenarios and final step" (Sol 5).

## Status of this run

No new scoring was performed. The selected model is **F** (`decision.md`: K not selected). Per SPEC_V2, the informational score is therefore the already-known F result on 2024 Q3–2026 Q3, reported by reference. The selected 2024 Q2 forecast was frozen before this note was written (`frozen_F_2024Q2.csv`, SHA-256 in `sha256.txt`). It matches the pinned F rows (`research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv`, SHA-256 `0ef10b368c0bdb50338814c4880571d7fb581b89610861111d00b1f6dcdc63fd`) line for line, with cumulative PPNR 30.2324526978 bn.

Disclosure: during setup, a `head -3` / `wc -l` on the outcome file (`data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv`) printed its header and its first two rows (2024-09-30 and 2024-12-31). Those values were not used in the decision, in the freeze or in any score. The scripts in this folder do not read that file. The unseal lock `final_test_protocol/UNSEAL_LOCK_primary.json` already exists, so `score_final_test.py --unseal` cannot run again. Nothing here changes the specification or the training decision.

## Reference: the existing F result

Source: `final_test_protocol/FINAL_primary/report.md` (SHA-256 `924a479d65d64a81fcd012b5f3f02dabbf861b45d508c9a459671bf32066b079`), scored under `TEST_PROTOCOL.md`.

- Verdict: **NOT ACCEPTED** — failed criteria (a), (b) and (c).
- (a) PPNR MAPE over 9 quarters: model 40.328% vs repeat-last 27.233%.
- (b) Mean absolute PPNR error (USD bn/qtr): model 2.5179 vs repeat-last 1.7241.
- (c) Cumulative PPNR: model 30.2325 bn; realised 52.89 bn; the actual lies outside the model's empirical 80% range [22.13, 38.34] bn.
- Cumulative error = 30.23 − 52.89 = −22.66 bn (the model under-forecasts PPNR).
- (d) accounting identity and (e) file hash: PASS.

Per the protocol, this is a single nine-quarter window and it is not a claim of general accuracy. It does not change the training decision.
