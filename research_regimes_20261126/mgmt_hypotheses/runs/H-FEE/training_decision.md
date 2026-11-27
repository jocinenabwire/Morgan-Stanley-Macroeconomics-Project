# H-FEE training decision (for coordinator hashing)

Scope: `briefs/12_H_FEE.md`, training period only (targets ≤ 2024 Q2). Outputs in `runs/H-FEE/`. Details and reasons in `audit.md`.

1. **Model status.** Target: SEC WM asset-management revenue (USD bn). Subline-only (bridge unbridged). No NIR, PPNR or aggregate revision. No path slot.
2. **Explanatory claim (raw p = 1.000).** Insufficient support: primary n=4 (rank 4 of 7 parameters), sensitivity n=10 (rank 6 of 7).
3. **Explanatory stability (raw p = 1.000).** Insufficient support: era rows 1 (2009–2016) and 3 (2017–2024).
4. **Utility slots (EVE, h1, h4): raw p = NA.** Design flaw, degenerate by construction. The flow feature (four consecutive released quarters) is undefined on the D02 snapshot, so the augmented fit never runs. Candidate ≡ no-claim ≡ B on every cell, and coverage gate 1 fails (claim revision operational 0/26, 0/20, 0/20).
5. **Utility path (raw p = 1.000).** Inapplicable (no validated regulatory bridge).
6. **Promotions: zero.** No winner, no freeze, no test scoring. No test unlock requested.
7. **Firewall.** 0 out-of-period records materialised in the four gated inputs. Two minor events on the run side, and two upstream data-agent incidents disclosed in D02's coverage report (not reproduced here). Details in `audit.md` §10.
8. **Hashes.** Code and input hashes in `manifest.csv`. This decision file's hash in `training_decision.sha256`.
