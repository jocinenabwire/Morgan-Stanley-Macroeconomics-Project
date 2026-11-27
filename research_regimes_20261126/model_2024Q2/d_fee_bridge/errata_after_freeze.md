# Errata written after the Step 5 freeze

Frozen files (`sha256.txt`, 32 entries) were not edited. Everything below was found after the freeze and is recorded here.

## E1 — no-op assertion in the informational script (no effect on numbers)

- File: `scripts/s5b_informational_DCF.R` (created after the freeze; hashed in `sha256_informational.txt`, not in `sha256.txt`).
- Defect: inside the D/CF loop the line `stopifnot(identical(as.character(pm$Target), as.character(A$Date)) || TRUE)` always passes, so it does not check date alignment.
- Check run afterwards: D target labels and the outcome `Date` column were compared strictly. They are identical for all nine quarters (2024-09-30 … 2026-09-30).
- Effect: none on the reported D or CF scores. The alignment was verified separately, not by the script as written.
- Not corrected in place (informational outputs are frozen under `sha256_informational.txt`).

## E2 — wording of the informational label (documentation only)

- `informational_section.md` labels the D/CF results as "Informational — previously used period" and states that F was cited, not re-scored. No change needed.

## E3 — wrong line locator in decision.md (documentation only; decision.md left unedited)

- File: `decision.md`, "Reproduction gate" bullet 1 (frozen; hashed in `sha256.txt`).
- Defect: it says the copy of `precompute` changes the return statement at "lines 83–85 of the frozen file". Those numbers are offsets inside the extracted function (as the s2 log prints them). In `research_training_20261122/followup/origin_model.R` the header (renamed) is line 45 and the return block is lines 127–129, with only line 129 gaining fields (`compact`, `n`, `other`).
- Effect: none on any number or decision. The change to the copy is exactly as verified by s2 (`lines differing = 1, 85` in extracted-function offsets).
- An attempted in-place correction was reverted at once; `sha256.txt` verifies (32 of 32 OK).

No error was found in the training steps (S1–S4) or in the frozen 2024 Q2 paths (`s5_2024Q2_paths_F_D_CF.csv`).
