# Do the bank holdings' own explanations of profitability hold up — and are they useful to us?

Final assessment, 2026-11-27 (revised after GPT-6.2 Sol's review, `central/SOL_FINAL_VERDICT.md`). Guidance: GPT-6.2 Sol (program design `PROGRAM.md`, central registry/audit `central/`, final review), Claude Opus 5.5 (coordination, lead decisions). Models built and run by Claude Haiku 5.5 agents (`runs/H-*`, `central/test_scoring*`); data by GPT-6 Luna max and Haiku (`data/`).

## Answer
What Morgan Stanley and its peers say **holds up in part** on the 2009–2024 Q2 training data: compensation moved with net revenue, and Morgan Stanley's non-interest revenue moved with the peer capital-markets cycle. Both are provisional associations. None of the 24 registered utility slots met the promotion criteria; some showed small gains over a matched comparator. On the previously used 2024 Q3–2026 Q3 test period, the compensation-adjusted nine-quarter PPNR path improved slightly on F and lost to repeat-last in all nine quarters. Four-quarter NII beat repeat-last and its no-claim model, with a 4.6% MAE gain over the latter on nine observations. The earnings-eve investment-banking candidate beat repeat-last and lost to its no-claim model. **These results support explanation and conditional scenarios. Forecast and nowcast adoption requires prospective evidence.**

## Training-period results (6 families, 39 registered tests; BH q ≤ 0.10: 3 survivors, all q = 0.0689; BY: 0)
| Management claim | Explanatory result | Multiplicity | Forecasting usefulness |
|---|---|---|---|
| Compensation scales with revenue (H-COMP) | +$0.24 per $1 of net revenue in the same quarter (n = 60), p = 0.005; adj. R² 0.26 → 0.52; era slopes 0.19 / 0.42 (stability unresolved) | BH survivor, not BY | not promoted (EVE −8.8 %, h1 −6.4 % vs no-claim twin; path +0.14 % vs F, needs 5 %) |
| Industry capital-markets cycle — peers' IB + Equities (H-IND) | faster peer YoY growth ↔ larger MS non-interest revenue increase (n = 34, 2015–2024 Q2), p = 0.005; adj. R² 0.41 → 0.53 | BH survivor, not BY | not promoted: earnings-eve NIR MAE 0.15 % higher than the no-claim model's; PPNR path MAE 16.0 % higher than F's |
| Peer IB revenue → MS investment banking (H-IB) | positive, p = 0.019; adj. R² −0.01 → 0.25 | not significant after BH | not promoted |
| Trading ← market volume, volatility (H-TRD) | not significant (p = 0.51) | — | not promoted |
| NII ← rates, deposit mix, lending, balance sheet (H-NII) | pooled margin-driver block unsupported (p = 0.950); funding-exposure and loan-growth slopes had the opposite signs, all four slope intervals include zero; a change in slopes between eras passed BH only (p = 0.00237) | instability: BH only | not promoted |
| WM fees ← market levels, flows (H-FEE) | registered design had 4 usable explanatory rows (10 in sensitivity), 16 original-filing-verified WM revenue quarters, no Q4 flows; no augmented forecast could be fitted | — | earlier P1.2 (h1, 17 targets): last-assets × last-yield control R² +0.67 vs repeat-last, richer fee engine lost to it; in the current H-FEE snapshot the asset/yield fallback had higher MAE than repeat-last in every scorable slot |

## Test period 2024 Q3–2026 Q3 (descriptive — previously used for F; no promotion possible)
Best available models selected by training score and frozen with SHA-256 before outcomes were read (`central/TEST_SELECTION.md`).
| Slot | Selected model | Result |
|---|---|---|
| 9-quarter PPNR path | H-COMP | MAPE 39.9 % vs F 40.3 % vs repeat-last 27.2 %; MAE 2.49 vs 2.52 vs 1.72 $bn; R² vs repeat-last −0.95; vs F 3 wins, 4 losses, 2 ties; lost to repeat-last in all 9 quarters |
| 4 quarters ahead (NII, 9 origins) | H-NII | MAE 0.259 vs no-claim 0.271 vs repeat-last 0.484 $bn (R² vs repeat-last +0.69). The no-claim model captured most of the gain over repeat-last; the claim block reduced MAE by $0.0125bn (4.6 %) vs the no-claim model (relative R² +0.141, lower error in 5 of 9 quarters) — a small descriptive incremental gain. Aggregate PPNR: one matched F key only |
| Earnings eve (SEC IS investment banking, 9 targets, peer signal active in 7) | H-IB | MAE 0.222 vs no-claim 0.179 vs repeat-last 0.245 $bn; beat repeat-last but lost to its no-claim model — adding the peer signal made it worse |

Run 1: `central/test_scoring/score_report.md`. Run 2 (lead decisions in §0: MS SEC IB admitted at filing dates; DGS3MO treated as unrevised market data published next business day): `central/test_scoring_v2/score_report_v2.md`. Sol judged both decisions acceptable for a descriptive score; neither changes the zero-promotion verdict.

## What this means for us
1. **Narrative:** the training data support two provisional conditional associations — about $0.24 more compensation per $1 of net revenue in the same quarter, and a larger quarter-to-quarter increase in Morgan Stanley non-interest revenue when peers' combined IB and Equities revenue grows faster. The pooled NII margin-driver story is not supported; an accounting decomposition assigns $1.75bn of the $2.73bn cumulative training NII increase to asset scale and $0.98bn to margin.
2. **Scenarios:** use the compensation and industry estimates as separate conditional scenario sensitivities, with their uncertainty shown.
3. **Forecasting:** retain the existing PPNR specification; no claim model earned a place in the PPNR forecast or the earnings-eve nowcast.
4. **Nowcasting with peer releases:** the no-claim nowcast had the lowest MAE in the descriptive replay. Peer verification remains limited (15 of 137 admitted training IB observations spot-checked; v2 did not verify test operands against original exhibits; 29 of 287 for the broader H-IND panel). Use the timestamped prospective log (`realtime_forecast_log/`) from the first eligible 2026 Q4 issue to assess nowcast skill.

## Caveats
Regulatory earnings-eve training used assumed Y-9C deadlines; H-IB used SEC filing and peer-release bounds. Independent IPO, bond-issuance and M&A histories were unavailable. v2 downloaded DGS3MO from FRED with exact historical release vintages unverified. Estimable pooled claim fits used 34–60 quarters; registered predictive grids had about 3–7 effective bootstrap blocks. The training audit found no evidence that upstream date and value exposures entered a training decision. Run 1 printed a different-perimeter MS IB series before sealing; v2 read run 1's NII and PPNR actuals and materialized mixed-period input records while filtering. Both reports document sealing before their scoring joins.

## Files
`PROGRAM.md`, `USEFULNESS_CRITERIA.md`, `runs/H-*/`, `central/REGISTRY.csv`, `central/SCOREBOARD.md`, `central/AUDIT_PROGRAM.md`, `central/TEST_SELECTION.md`, `central/test_scoring/`, `central/test_scoring_v2/`, `central/SOL_FINAL_VERDICT.md`.
