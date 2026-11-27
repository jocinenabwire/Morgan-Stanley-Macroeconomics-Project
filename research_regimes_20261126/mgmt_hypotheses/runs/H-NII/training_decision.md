# H-NII training decision (draft for coordinator custody)

Family: H-NII (Y-9C `NII`, USD bn per quarter). Period: training labels 2009 Q1–2024 Q2; latest origin 2024 Q1; latest target 2024 Q2. No row after 2024 Q2 was read, scored or used. No test-period score exists.

## Local outcome

- Gate 1 (coverage and support): passes for h1 (20 targets, 6 years), h4 (20, 6) and path (28, 8; 20 complete nine-lead origins). EVE fails the strict public-by rule by design (`assumption_based_eve`: deadline-assumed prior Y-9C).
- Gate 2 (comparators, guardrail, no-claim): no slot passes. Blocking contrasts: candidate vs no-claim (EVE 0.4%, h1 2.0%, h4 0.7%, R² < 0 in each); h1 vs F (−3.5%); h4 vs V10 and ensemble (negative); path PPNR vs F (−10.4%); NII guardrail +23% (EVE), +28% (h1), +30% (path), passes at h4 (+1.6%).
- Zero promotions. No winner, so nothing is frozen and no 2024 Q2-origin forecast is hashed.

## Raw p-values for the central registry (no local multiplicity decision)

| Item | Raw p | Note |
|---|---|---|
| explanatory_claim | 0.950411 | full-sample HAC Wald χ²(4) on the claim block; not significant |
| explanatory_stability | 0.002370 | pooled claim × post Wald χ²(4); small p = evidence of instability, not a pass |
| utility_EVE | 0.465453 | assumption-based EVE; max over 5 applicable contrasts; fails strict gate 1 |
| utility_h1 | 0.812719 | max over 9 applicable contrasts |
| utility_h4 | 0.892411 | max over 7 applicable contrasts; SR and PPNR-SR are design duplicates (NA) |
| utility_path | 0.953605 | max over 3 PPNR contrasts |

Coordinator: no H-NII utility p is below 0.10, so no H-NII slot can clear BH or BY at q = 0.10.

## Deviations requiring confirmation (details in `audit.md` §8)

1. Q rate quarter u = origin − 1, because the origin quarter's 3-month mean is not complete at the cutoff (assumed next-business-day publication lag, not verified row by row). The alternative u = origin was not run.
2. Contrasts that duplicate a required benchmark on every cell are NA, not p = 1: h4 SR and PPNR-SR (duplicates of RL), and EVE PPNR base (duplicate of aggregate RL). Read as contrast-level degeneracy; no whole slot is degenerate.
3. V10 and ensemble are required at h1 and h4 only (matched on all 180 primary cells). Not used at EVE or on the path.
4. EVE aggregate base uses saved-vintage prior-quarter Y-9C components; first-public dates are unverified.

## Firewall record

- All six inputs were gated on their leading period key before parsing. Out-of-period records skipped: 0 (`read_skip_log.csv`). Maximum output target 2024 Q2, maximum origin 2024 Q1.
- Not read: `data/ms/f_path_2024q2.csv`, `var_interest/results/rolling_forecasts.csv`, `s2_reproduce_F.R`, any test-period file.
- Inherited, for the coordinator's incident record: the D02 coverage report documents a data-agent diagnostic that printed one 2024 Q4 fee row and 2025 workbook entries. I read that description only; no such values are used here.

## Items for the coordinator

1. Confirm deviations 1–4 and the contrast-level NA treatment.
2. Run BH and BY across the 39 registry p-values (H-NII contributes the six values above).
3. Record the D02 firewall incident before any historical test release.
4. No test unlock is requested for H-NII.

Inputs and code hashes: `manifest.csv`. Checks: `checks_log.txt`.
