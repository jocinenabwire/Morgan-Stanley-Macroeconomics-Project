# Errata to PREREGISTRATION.md (not an edit of the frozen file)

Written after the training decision. The frozen PREREGISTRATION.md (sha256 in `sha256_freeze_before_training.txt`) is unchanged. Neither erratum changes a rule, threshold, window or input.

1. **§8, S_path expectation.** The sentence "Expected to be very few origins, since targets Q4 2018–Q4 2020 are missing and seasonal Q4 2021 has no earlier Q4 value" is wrong. The seasonal benchmark takes the latest available same-quarter value, and Q4 2014 exists (fee-bridge fill). So the path sample has five complete origins (2021 Q1–2022 Q1; 45 cells). The rule was applied as written; only the expectation was wrong.

2. **§9, FAIL outcome wording.** "retain the benchmark (RL-same or SN, whichever is better)" should read "retain the best comparator in the sample". In the training sample that is the last-assets × last-yield control (CTRL), with MAE 0.073 against 0.140 for repeat-last. The outcome (no promotion) is unchanged.

3. **§0, exposure.** The label break in the early header check compared against "2024Q2"; the file uses "2024 Q2", so the break never fired. The §0 wording is accurate. Nine fee-asset rows (2024 Q3–2026 Q3) were displayed and not used.
