# Follow-up briefs for GPT-6 Luna max

Each brief can be handed off independently. Use the local `Forecasts` checkout of `Morgan-Stanley-Macroeconomics-Project`. The reference files are `research_regimes_20261126/var_decomposition/DESIGN.md` and `VAR_DECOMPOSITION.md`. Work in a separate new subfolder under `var_decomposition/followups/`. Preserve the baseline artifacts, label any added work as exploratory, and do not score the spent 2024 Q3–2026 Q3 period as fresh validation.

## 1. Recover the common-sample Baa credit series

**Brief to send**

> Assemble FRED BAA10Y observations from January 2008 through September 2026 and build quarterly means of nonmissing daily values. The current training archive is `research_drivers_20261126/haiku_episode_angle/data_public/BAA10Y.csv` and ends in June 2024. FRED graph CSV returned a transport error during the baseline run. Try the official FRED CSV or authenticated FRED API if already available. Record retrieval URL, timestamp, observation date range, daily count and hash. Reconcile the daily training overlap and explain any differences. Never impute a missing quarter. If retrieval succeeds, replace the credit input only in a copy of the three baseline VAR(1) workflows. Report baseline and credit-first 1/4/8 FEVD, the four-quarter total macro and credit shares, and both episode sums for training and full fits. Deliver a provenance table, quarterly panel, comparison CSV and a brief finding.

## 2. Verify the fee and compensation inputs with publication dates

**Brief to send**

> Inventory quarterly Morgan Stanley fee-based client assets, Investment Management AUM, net flows and acquisitions. Start at `research_regimes_20261126/fee_assets_data/`, `research_regimes_20261126/fee_bridge_data/` and the issuer’s quarterly earnings supplements and filings. Record period, publication timestamp with timezone when documented, document URL, page/table, units, opening and closing asset bases, cash flows, market appreciation and definition breaks. Reconcile fee-based assets and total AUM as different measures and flag overlaps between segments. Cross-check FR Y-9C BHCK4135 against the reported compensation definitions and document coverage differences. Deliver a machine-readable sources ledger, simple coverage chart and a concise assessment of which inputs can be used at the live forecast cutoff. Leave genuinely unavailable observations blank.

## 3. Reproduce the fee result under alternative inference

**Brief to send**

> Read `DESIGN.md` and run the Python and R checks. For the existing VAR(1) systems only, compute a leverage-adjusted joint wild-bootstrap sensitivity with the same fixed-rate path and common weights across equations. Write the bootstrap adjustment before opening the results, keep all original intervals for comparison, and record failed draws. Compare 95% bands for C888 after equity at leads 0–4 and NIE after the NIR innovation at leads 0–2 under both orderings. Report whether the bands still support positive fee propagation and immediate expense comovement. As a separate robustness check, replace quarter-end Nasdaq log returns with quarter-average index log returns and disclose that the innovations have a different interpretation. Deliver a script, a unified interval CSV and one overlay chart.

## 4. Prepare a prospective forecast harness

**Brief to send**

> Implement the prospective protocol in section 5 of `VAR_DECOMPOSITION.md` without changing the baseline models. Add date-stamped ALFRED pulls for historical release vintages, an as-of join and leakage audit, equal-origin 1–4-quarter forecasts, and a flat supplied nominal rate and asset scenario common to the matched model pair. Archive origin cutoff, effective input vintages, candidate hashes and levels before any target is released. Keep archived-vintage training replays descriptive. Include matched bank-only and persistence baselines plus a frozen incumbent replay where covered. Deliver a script, a schema for prospective forecasts and outcomes, a small training-only fixture for testing, and the first eligible origin calendar. Do not backdate any forecasts or characterize the spent period as confirmation.
