# Decision memo — final one-time PPNR test

**Decision needed.** Approve the protocol and choose one frozen forecast to score once on the sealed 2024 Q3 – 2026 Q3 Y-9C quarters (9 quarters, origin 2024 Q2). Full terms: `TEST_PROTOCOL.md`. Nothing after 2024 Q2 has been read.

**Candidates (training, 20 origins × 9 horizons, USD bn).**

| | F: GDP, credit, labor vintages | S: F with NII-ensemble block | Repeat-last PPNR |
|---|---|---|---|
| PPNR MAPE | 19.16% | 20.47% | 28.69% |
| PPNR MAE | 0.690 | 0.704 | 1.018 |
| Later-seven origins, Q7–9 MAPE | 20.49% | 24.62% | 46.67% |
| Cumulative 9Q forecast / 80% range | 30.23 / 22.13–38.34 | 29.98 / 24.46–35.50 | 37.38 (carry-forward) |

F beats repeat-last at 16 of 20 origins, but loses at horizons 1–2 (MAE 0.682 vs 0.573 at h1). The NII ensembles beat F's damped margin on NII (MAE 0.250–0.263 vs 0.327), but two-block PPNR models did not beat F, S was then scored as pre-registered (`research_drivers_20261126/nii_swap_test/decision.md`): it improves PPNR bias (−0.250 → −0.031) and RMSE (0.871 → 0.848) and wins at h1–4, but loses on MAE, MAPE and late horizons, and beats F at only 9 of 20 origins. **S fails all three rules, so F is primary.**

**Selection rule (fixed in advance).** S replaces F only if on training: (1) all-20 PPNR MAE < 0.690386; (2) all-20 MAPE < 19.1557%; (3) later-seven Q7–9 MAPE ≤ 20.4861%. Otherwise F. One primary only; the other is a labelled secondary with no verdict.

**Acceptance of the primary (all five).** (a) 9-quarter PPNR MAPE below repeat-last; (b) mean absolute PPNR error (bn/quarter) below repeat-last; (c) realized cumulative PPNR inside the model's pre-computed empirical 80% range; (d) II − IE + NIR − NIE identity holds in the file; (e) file hash matches. Per-quarter, component, bias, cumulative and NII vs NIR−NIE results are reported regardless. If it fails: no re-selection or tuning on this period; next clean test is the 2026 Q4 Y-9C release.

**Risks.** (1) The 20 training origins overlap heavily (28 distinct target quarters), so 19.16% is optimistic and the 80% range under-covered (43/63 quarterly, 5/7 cumulative). (2) Both candidates were developed repeatedly on the same 62 quarters; the selection rule adds one more look. (3) Older models' test-period results were seen; these candidates' were not, but nine serially dependent quarters in one rate episode make a pass or fail weakly informative. (4) Gross II and IE errors are large and offsetting; judge on NII. (5) Dry run reproduced the project's saved scores exactly (origin 2022 Q1: 21.22% vs 44.24%; max diff 1e-13 over 20 origins), but the unseal path was by design never executed.

**Sign-off questions.**
1. Which model is primary — F or S — given the training evidence above and the rule? (Rule outcome: F; S failed 3 of 3.)
2. Do you accept the unrounded thresholds (0.690386 / 19.1557% / 20.4861%) rather than the rounded 0.690 / 19.16% / 20.49%?
3. Do you accept criteria (a)–(e) and the no-re-selection rule unchanged?
4. Report the other candidate as a labelled secondary: yes/no?
5. Authorise the single unsealing run after the slot is filled and the protocol committed?
