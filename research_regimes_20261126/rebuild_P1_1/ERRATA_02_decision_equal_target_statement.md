# Errata 02 — equal-target statement in decision.md

Applies to: `decision.md`, section "Other results (descriptive, not verdicts)", bullet "Equal-origin and equal-target weighting do not change any ranking." (SHA-256 in `sha256.txt`). `decision.md` was not edited after freezing.

**Error.** The sentence is true for the order of candidates but not for the size of the gaps. Under equal-target weighting, P1.1's PPNR MAE is 0.904 and repeat-last's is 0.971.

**Correct statement (from `scorecard_long.csv`, `cut = overall`, `MAE_equal_target_bn`, D1):**

- Order is unchanged: F 0.677 < C2 0.723 < P1.1 0.904 < RL 0.971 < SR 0.980.
- Under equal-target weighting, P1.1 is 6.9% below repeat-last. That would clear the 5% naive threshold of R1 if the rule used this weighting.
- P1.1 is still 33.5% above F under this weighting, so R2 fails and the verdict does not change.
- The pre-registered rule (PREREGISTRATION §7) uses pooled cell MAE, so this result is descriptive and does not change any PASS/FAIL entry.
- Equal-origin weighting equals pooled weighting here, because every origin contributes nine leads.

**Effect on results.** None on the verdict. The correction is recorded here so the equal-target gap is not read as a pass.
