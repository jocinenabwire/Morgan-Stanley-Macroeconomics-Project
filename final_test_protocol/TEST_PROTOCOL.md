# Final test protocol — one-time evaluation of a frozen PPNR forecast

Status: **SIGNED 2026-11-26 (approved by the project owner in chat). Test period sealed until the single unsealing run. No realized value after 2024 Q2 has been read in preparing this protocol.**
Prepared 2026-11-26. Units: forecast files are USD bn; Y-9C outcome files are USD thousands (the script converts). Identities: NII = II − IE; NNI = NIR − NIE; PPNR = II − IE + NIR − NIE (II = total interest income, IE = total interest expense, NIR = total noninterest income, NIE = total noninterest expense; FR Y-9C items BHCK4107, BHCK4073, BHCK4079, BHCK4093).

## 1. What is tested

| Item | Value |
|---|---|
| Forecast origin | 2024 Q2 (last realized quarter, 2024-06-30) |
| Test quarters | 2024 Q3 – 2026 Q3, nine quarters (h = 1…9) |
| Outcome source | `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv` (official FR Y-9C, USD thousands). No other file is an outcome source. |
| Origin-quarter data (benchmarks) | `data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv`, SHA-256 `13f8cee39aa20fd9c9aa47f4e12f1831e21800aca3be93cc547a1e6ffaae6751` |
| Scoring code | `final_test_protocol/score_final_test.py` (Python 3, standard library only) |

The test is run **once**, on **one primary model**, after this protocol is signed and committed.

## 2. Candidates and the pre-fixed selection rule

**F — frozen candidate.** Rows `GDP, credit and labor vintages` of `research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv` (SHA-256 `0ef10b368c0bdb50338814c4880571d7fb581b89610861111d00b1f6dcdc63fd`). Cumulative nine-quarter PPNR USD 30.2325bn (recomputed from the file: 30.232452697807). Training scores, 20 origins × 9 horizons: PPNR MAPE 19.1557%, MAE 0.690386bn; later seven origins, quarters 7–9: PPNR MAPE 20.4861%. Precomputed empirical 80% cumulative range USD 22.13–38.34bn (`frozen_forecast_empirical_ranges.csv`, nominal 0.8, `Cumulative 9Q`).

**S — variant.** Same forecast with the NII block replaced by an NII ensemble. Files: `research_drivers_20261126/nii_swap_test/frozen_variant_S_forecasts_2024Q2.csv` and `frozen_sha256.txt` there. **Scored 2026-11-26 (`research_drivers_20261126/nii_swap_test/decision.md`): fails all three rules** — all-20 PPNR MAE 0.703830 bn, MAPE 20.4714%, later-seven Q7–9 MAPE 24.6229%. Cumulative nine-quarter PPNR USD 29.9822bn, empirical 80% range 24.46–35.50bn. Under the rule below, **F is primary**.

**Selection rule (fixed before S was scored; applied on training data only).** S replaces F only if all three hold, comparing S's training scores with F's *unrounded* training scores:

1. all-20 PPNR MAE < 0.690386bn (F’s published “0.690”),
2. all-20 PPNR MAPE < 19.1557% (published “19.16%”),
3. later-seven (origins 2020 Q3 – 2022 Q1), quarters 7–9 pooled PPNR MAPE ≤ 20.4861% (published “20.49%”).

Otherwise F is primary. Exactly one model is primary. The other may be reported only as a clearly labelled secondary result with no acceptance verdict, and only after the primary has been scored. The selection is made once, on the training evidence in `DECISION_MEMO.md`, before unsealing; no test-period information may influence it.

*Interpretation to confirm at sign-off:* the rule text quotes F's figures rounded (0.690 / 19.16% / 20.49%). This protocol uses the unrounded values above. The difference matters only if S lands between the rounded and unrounded value (for MAE: between 0.6900 and 0.6904).

## 3. Primary model slot (fill before unsealing)

The script reads these fields **from this file**, so the file hash covers them. Every field must be filled; the script refuses otherwise. Fill in the model name exactly as it appears in the `Model` column of the forecast file. Paths are relative to the repository root. `RANGE_FILE` must contain a row `Nominal = 0.8`, `Type = Cumulative 9Q` with `Point`, `Lower`, `Upper` (same layout as `frozen_forecast_empirical_ranges.csv`); for S it must be produced from S's own training errors before unsealing.

```
SLOT_PRIMARY_BEGIN
MODEL_ID: F
MODEL_NAME_IN_FILE: GDP, credit and labor vintages
FORECAST_FILE: research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv
FORECAST_SHA256: 0ef10b368c0bdb50338814c4880571d7fb581b89610861111d00b1f6dcdc63fd
RANGE_FILE: research_training_20261122/followup/frozen_forecast_empirical_ranges.csv
RANGE_FILE_SHA256: 39a55947ad78fbb967fb1ef160ef5dc248ca62ce9326411d4db06acbb17aaaa2
EXPECTED_CUM_PPNR_BN: 30.2324526978073
SLOT_PRIMARY_END
```

Pre-computed values for the two options (copy the chosen block into the slot):

| Field | Option F | Option S |
|---|---|---|
| MODEL_NAME_IN_FILE | `GDP, credit and labor vintages` | `Variant S: GDP, credit and labor vintages + NII ensemble D` |
| FORECAST_FILE | `research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv` | `research_drivers_20261126/nii_swap_test/frozen_variant_S_forecasts_2024Q2.csv` |
| FORECAST_SHA256 | `0ef10b368c0bdb50338814c4880571d7fb581b89610861111d00b1f6dcdc63fd` | `42ac8465902755f7b6cd9d0a61255505e40768f20739df4d6e3f8f59dda8358d` |
| RANGE_FILE | `research_training_20261122/followup/frozen_forecast_empirical_ranges.csv` | `research_drivers_20261126/nii_swap_test/variant_S_empirical_range_2024Q2.csv` |
| RANGE_FILE_SHA256 | `39a55947ad78fbb967fb1ef160ef5dc248ca62ce9326411d4db06acbb17aaaa2` | `270d4c2db4c8dc4595a7cf50f8fd8c66044466ae49f02c7367e628c93e1385b5` |
| EXPECTED_CUM_PPNR_BN | `30.2324526978073` (from `frozen_macro_vintage_totals.csv`) | `29.982235037548` |

Optional secondary slot (leave `NONE` to report no secondary). If used, fill all seven fields exactly as above for the other model.

```
SLOT_SECONDARY_BEGIN
MODEL_ID: S
MODEL_NAME_IN_FILE: Variant S: GDP, credit and labor vintages + NII ensemble D
FORECAST_FILE: research_drivers_20261126/nii_swap_test/frozen_variant_S_forecasts_2024Q2.csv
FORECAST_SHA256: 42ac8465902755f7b6cd9d0a61255505e40768f20739df4d6e3f8f59dda8358d
RANGE_FILE: research_drivers_20261126/nii_swap_test/variant_S_empirical_range_2024Q2.csv
RANGE_FILE_SHA256: 270d4c2db4c8dc4595a7cf50f8fd8c66044466ae49f02c7367e628c93e1385b5
EXPECTED_CUM_PPNR_BN: 29.982235037548
SLOT_SECONDARY_END
```

## 4. Benchmarks (computed by the same script, from data available at the 2024 Q2 origin)

- **Repeat-last PPNR:** PPNR of 2024 Q2 (from the training file) carried forward unchanged for all nine quarters.
- **Repeat-last components:** each of II, IE, NIR, NIE at its 2024 Q2 value carried forward. Because the PPNR identity is linear, its PPNR path equals repeat-last PPNR exactly (training check: carry-forward cumulative USD 37.377bn = 9 × 4.153bn). It differs only in the component-level comparison tables.

No other benchmark enters the acceptance decision.

## 5. Definitions

Errors are forecast minus actual, in USD bn. Per quarter APE = 100·|forecast/actual − 1|. **MAPE** = mean of the nine APEs. **MAE** = mean of the nine absolute errors (USD bn per quarter). **Bias** = mean signed error. **Cumulative error** = Σ forecast − Σ actual over the nine quarters. NNI and its MAPE are not reported as MAPE (the denominator can be near zero); MAE and bias only.

## 6. Acceptance criteria (primary model only; all five required)

| | Criterion | Pass condition |
|---|---|---|
| (a) | PPNR MAPE over the 9 test quarters | strictly lower than repeat-last PPNR's |
| (b) | Mean absolute PPNR error, USD bn per quarter | strictly lower than repeat-last's |
| (c) | Cumulative 9-quarter PPNR | realized cumulative PPNR lies inside the model's pre-computed empirical 80% range from the slot's range file (equivalently, cumulative error lies in [forecast − upper, forecast − lower]); the range file's point forecast must also equal the forecast file's cumulative PPNR to 1e-6 |
| (d) | Accounting identity in the forecast file | any NII / PPNR columns present equal II − IE and II − IE + NIR − NIE to within 1e-8 bn; all nine values finite; derived cumulative PPNR equals the slot's pinned value to within 1e-6 bn |
| (e) | File hash | SHA-256 of the forecast file equals the slot's value and `--expected-hash` |

Verdict: **ACCEPTED** if (a)–(e) all pass; otherwise **NOT ACCEPTED**, listing the failed criteria. “Accepted” means only that the frozen forecast beat the naive benchmark on this one nine-quarter window and its own error range held; it is not a claim of general accuracy.

## 7. Reported regardless of the verdict

For the primary (and, labelled, the secondary): per-quarter PPNR forecast, actual and error, for the model and for repeat-last; MAE, MAPE and bias for PPNR, NII, NNI (= NIR − NIE), NIR, NIE and, when the file has them, II and IE, versus repeat-last at component level; cumulative nine-quarter forecast, actual and error (USD bn and % of actual); signed contributions to the cumulative PPNR error from NII and from NIR − NIE (and from II, IE, NIR, NIE separately); number of quarters in which the model's absolute error beats repeat-last; whether the actual cumulative lies inside the 80% range, and where. II and IE are reported but are gross, largely offsetting quantities: on training (origin 2022 Q1) the model's II and IE errors are each several USD bn per quarter while the NII error is about 0.3bn, so read them together with the NII contribution, not alone. Output: `report.md`, `results.json`, `per_quarter.csv`, plus script hash and outcome-file hash.

## 8. Procedure

1. Selection (section 2) is applied from the training evidence; the primary (and optional secondary) slot is filled; the decision maker signs section 12.
2. Commit `TEST_PROTOCOL.md` (slot filled and signed, forecast and range files committed). Compute `shasum -a 256 final_test_protocol/TEST_PROTOCOL.md`.
3. Run once (primary):
   ```
   python3 final_test_protocol/score_final_test.py --unseal \
     --protocol-file final_test_protocol/TEST_PROTOCOL.md --protocol-hash <sha256> \
     --forecast-file <FORECAST_FILE> --model "<MODEL_NAME_IN_FILE>" --expected-hash <FORECAST_SHA256> \
     --range-file <RANGE_FILE> --origin 2024-06-30 \
     --outcomes data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv --role primary \
     --outdir final_test_protocol/FINAL_primary
   ```
4. Only then, optionally, the secondary with `--role secondary` and its own `--outdir`.
5. The report is published unedited. Commentary may be added only in a separate file.

The script, in unseal mode, checks: the protocol hash, that the protocol file is committed and unmodified, that all slot fields are filled and match the files and arguments, origin 2024-06-30, and that no primary run has happened before. It writes `final_test_protocol/UNSEAL_LOCK_primary.json` **before** opening the outcome file. A technical crash after the lock (not a disagreement with the result) may be re-run only if the decision maker deletes the lock and records the reason in section 12; any change to code, inputs or protocol after the first outcome read invalidates the evaluation.

Without `--unseal` the script cannot read anything after 2024 Q2: it only accepts the pinned training file, and only target windows ending by 2024 Q2. That mode was used for the dry-run verification in `dry_run/`.

## 9. If the model fails

- No re-selection, re-tuning, re-weighting or replacement on this test period. The other candidate does not step in. A failed primary is reported as failed; the secondary does not change that.
- Diagnosis of why it failed is allowed, but the test quarters are then no longer clean for any model changed in response.
- The next clean evaluation is the **2026 Q4 Y-9C release**: new forecasts must be frozen and hashed before that release, from an origin no later than 2026 Q3, and evaluated on quarters not used here.

## 10. Known limitations of this test

- Nine quarters are one realisation; the quarters are serially dependent and a single rate/market episode dominates them. Passing is weak evidence; failing is also weak evidence about the average.
- The training evidence (20 overlapping origins, 32-quarter windows) is heavily autocorrelated and the candidates were developed repeatedly on the same 62 quarters; the 80% range under-covered historically (43 of 63 quarterly values, 5 of 7 cumulative totals for F).
- Older models in this project had their holdout results viewed; these two candidates' forecasts were frozen from data through 2024 Q2 and have not been compared with any realized post-2024 Q2 value.
- Reporting-timing convention of the project (origin quarter treated as known) is unchanged.
- Repeat-last was chosen as the naive benchmark; it is much weaker than F at horizons 3–9 historically and stronger at horizons 1–2 (PPNR MAE 0.573 vs 0.682bn at h = 1 on training).

## 11. Files and hashes (for audit)

`score_final_test.py` SHA-256 is recorded in every output. Decision-level code review of the unseal path (Claude Opus 5.5, 2026-11-26): logic read end to end; one change made — in unseal mode the outcome file must be exactly `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv`, checked before the lock is written. Sealed dry run re-run after the change: identical scores (max diff 9.95e-14), no lock file. F's forecast file, range file and the outcome file are tracked in git and unmodified; `final_test_protocol/` itself is not yet committed. Dry-run material: `dry_run/` (inputs rebuilt from saved training files, per-origin outputs, `DRYRUN_VERIFICATION.md`).

## 12. Sign-off (decision maker)

| Question | Decision |
|---|---|
| 1. Primary model: F or S, per the selection rule applied to the training evidence in `DECISION_MEMO.md` | ☒ F  ☐ S — rule outcome: S failed 3 of 3 |
| 2. Unrounded thresholds in section 2 accepted | ☒ yes |
| 3. Acceptance criteria (a)–(e) and the “no re-selection” rule accepted without change | ☒ yes, unchanged |
| 4. Report the other candidate as labelled secondary | ☒ yes (S, informational, no verdict) |
| 5. Slot(s) in section 3 filled and checked against the hash files | ☒ done (hashes checked against files 2026-11-26) |
| 6. Authorise the single unsealing run | ☒ authorised |

Name: project owner (approval given in chat)  Date: 2026-11-26  (The protocol SHA-256 cannot be written into this file; record it in the commit message and pass it on the command line.)

Re-run log (technical crashes only, per section 8): ____________
