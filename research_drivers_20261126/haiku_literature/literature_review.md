# Literature review: drivers of bank NII and NIR, and how well macro models forecast them

**Purpose.** Inform the design of small VARs for Morgan Stanley's PPNR components (NII, NIR, NIE). Research only: no model was fitted or scored, and no Y-9C observation after 2024 Q2, no `results/*holdout*` folder and no Morgan Stanley earnings material was opened. Papers published after 2024 are dated in the text.

**Model.** claude-haiku-5-5 (high effort), working alone with no subagents.

**Verification convention.** "Verified" means I read the primary PDF, the official abstract page or the working-paper text myself in this session (25 of 32 matrix entries). "Snippet" means the claim came from a search result or secondary summary only (7 entries, marked `verified_access = no`). Where a claim is my inference rather than a paper's finding, I write **Inference:**.

---

## Summary

1. **NII is mostly a margin story, and the margin is weakly tied to the short rate.** Two well-verified papers show this: Drechsler, Savov and Schnabl (2021) argue that the deposit franchise makes NIM insensitive to the short rate, and Bolotnyy, Edge and Guerrieri (2014) find that NIM time-series models barely beat a random walk. Level, slope and low-rate effects are real in cross-country and bank-level panels (Borio et al. 2015; Claessens et al. 2017; Alessandri and Nelson 2012), but they are small and sign-ambiguous in the short run.
2. **Forecast evidence is weak for the whole PPNR.** Guerrieri and Welch (2012) find that the best macro-conditioned PPNR model does not beat a random walk at all horizons. The strongest macro-forecast gains they report are for charge-offs, not revenue. **Inference:** with 62 quarters, a PPNR model should be expected to beat repeat-last mainly in the first few quarters, if at all.
3. **The Fed's own design for broker-dealer lines is structural or ratio-based, not VAR.** Trading net interest is a ratio to net trading assets regressed on the contemporaneous 3-month Treasury yield with firm fixed effects (coefficient 0.278, SE 0.023). Most non-interest-income components are a trailing 12-quarter average times a macro discount-factor path (nine of eleven; two use firm-level models). Scaling balances are deposits, card and non-card loans, and trading assets, and the Fed explicitly rejected assets under management as a scaling balance.
4. **NIR is cyclical and volatile, and its volatility is not diversifying** (Stiroh 2002/2004; DeYoung and Roland 2001). Trading revenue tracks client-facilitation and volume proxies more than asset-price moves (FEDS Notes 2017; Modig, Inanoglu and Lynch 2025). Investment-banking and asset-management sensitivities at bank level are essentially unstudied in the sources I could verify.
5. **Design implication (Inference).** Small VARs are defensible for NII margin and for trading revenue scaled by trading assets. They are unlikely to beat repeat-last or a damped benchmark for total PPNR unless tested under the same 20-origin protocol with strict benchmarks, and gains should be reported horizon by horizon.

---

## 1. NII and NIM

### 1.1 Deposit franchise, deposit betas and funding repricing

- **Drechsler, Savov and Schnabl (2021, JF 76(3); NBER w24582).** The abstract states that maturity transformation does not expose banks to significant interest-rate risk because the deposit franchise lets banks pay deposit rates that are low and insensitive to market rates. This is a mechanism claim supported by their analysis; its magnitude for Morgan Stanley's book is not stated. [Verified]
- **Dias and Scott (2025, FEDS 2025-083).** Funding betas rise with the length and size of each policy cycle. Nondeposit liabilities adjust more than deposits. Pass-through is modestly larger in loosening cycles. The relationship is described as stable over three decades for the banking system and size groups. This is the closest verified source for a cycle-dependent funding beta, with no firm-level or broker-dealer detail. [Verified, post-2024]
- **Liberty Street Economics (2023).** Deposit betas kept rising through 2022 Q4 to levels not seen since before the GFC. Banks substituted toward time deposits and FHLB funding as regular deposits fell. This documents the 2022–23 cash-sorting channel that a quantity-only deposit variable would miss. [Verified]
- **Drechsler, Savov, Schnabl and Wang (Deposit Franchise Runs; NBER w31138, earlier "Banking on Uninsured Deposits").** Franchise runs hit low-beta uninsured deposits and are more likely at high rates. Read only as a search summary. [Snippet]
- **Jiang, Matvos, Piskorski and Seru (JFE 2024; NBER w31048).** Mark-to-market losses on mostly unhedged assets create run incentives, with uninsured deposits near half of deposits. Figures come from the working paper and slides, not the JFE text. [Snippet]
- **Fed funding documentation (fall 2026, see §1.4).** Domestic time-deposit rates follow a partial-adjustment structure in which a fraction equal to the inverse of the weighted-average life reprices each quarter, with the 1-year Treasury as the reference rate. The text extraction garbles the equation, so the structure is read from the surrounding text. [Verified]

**Inference.** For a quarterly VAR, the deposit channel implies a lag structure rather than a contemporaneous response: a rate change reaches funding costs gradually, at a speed set by how much of the book reprices each quarter. Dias and Scott suggest that the lag and the pass-through depend on the cycle, so a linear VAR coefficient estimated on one cycle may not transfer to the next. The mix shift into time deposits and FHLB funding in 2022–23 is a reason to be cautious with a deposit-quantity variable whose meaning changes over time.

### 1.2 Level, slope and low-for-long effects on margins

- **Borio, Gambacorta and Hofmann (BIS WP 514, 2015; International Finance 2017).** For 109 large banks in 14 advanced economies over 1995–2012, ROA rises with the level of short-term rates and the slope of the yield curve. The NII effect dominates the drags from provisions and non-interest income. The effect is stronger when rates are low and the curve is flat. [Verified; panel regression, no out-of-sample test]
- **Claessens, Coleman and Donnelly (IFDP 1197, 2017; JFI 2018).** For 3,385 banks in 47 countries over 2005–2013, a one-point lower rate reduces NIM by 8bp, and by 20bp at low rates. Each additional low-for-long year reduces NIM by 9bp and profitability by 6bp. [Verified from the Fed abstract. A 1.25% threshold reported by a secondary source was not verified and is excluded.]
- **Alessandri and Nelson (BoE WP 452, 2012; JMCB 2015).** In a UK panel, both the level and slope of the curve raise profitability in the long run, while rising market rates compress margins in the short run because loan repricing lags. Large banks keep residual rate exposure after hedging. [Verified, working-paper abstract]

**Inference.** The sign of the rate effect on NIM is positive in the long run but can be negative in the short run (Alessandri and Nelson). A VAR with one lag will fit whichever effect dominates in its window. This favours testing a distributed lag (H03), not assuming one sign.

### 1.3 Interest-rate risk and market-based evidence

- **English, Van den Heuvel and Zakrajsek (FEDS 2012-26; JME 2018).** Bank stock prices fall after an unexpected rise in the level of interest rates. The abstract I read was truncated before the slope and mismatch results, which come from a search summary and are not used here. [Verified for the level result]
- **Begenau, Piazzesi and Schneider (NBER w21334).** Typical US banks are long both interest-rate and credit risk factors. Rate exposure used to offset credit exposure in stress, and in 2022–23 both lost value together. This is a risk-exposure result, not a forecasting result. [Verified, abstract; the search summary's 1995–2024 sample was not verified]
- **Brigida (arXiv 2510.07671, 2025).** Time-varying income and expense betas vary substantially, and their variation drives NIM-beta variation. Uncertainty in expense betas is priced. This is a post-2024 preprint, single-author. [Verified]

### 1.4 Supervisory structural and regression models

- **Federal Reserve, fall 2026 PPNR documentation (for the 2027 stress test).** This document is post-2024. The NII and noninterest-expense models are finalized. Interest income and expense on most lines are structural, based on contractual positions and balances. Net interest on trading assets and liabilities is a regression on the contemporaneous 3-month Treasury yield, normalized by net trading assets, with firm fixed effects. The estimate is 0.278 (SE 0.023). [Verified]
- **Federal Reserve, Oct 2025 PPNR documentation (2026 test).** Read only at the cover page. Its design details are taken from the fall 2026 document. [Verified cover only]
- **New York Fed CLASS (Hirtle, Kovner, Vickery and Bhanot, SR 663; JBF 2016).** The preferred NIM equation is an AR(1) in annualized NIM *levels* (lagged coefficient about 0.80), with loan-composition controls. In the preferred column the 10y–3m spread is about +0.048 (p<0.05) and the 3-month yield about +0.026 (p<0.10). Earlier specifications show near-zero, insignificant coefficients. The sample is 1991Q1–2012Q1, about 16,350 BHC and bank observations, with adjusted R² about 0.88 in the final column. The column alignment is taken from PDF text extraction and should be checked visually before it is quoted. [Verified, with caveat]

**Correction to the parallel note (NII_drivers.md).** That note describes CLASS as finding positive rate and slope relationships. This is correct for the preferred column, but the coefficients are small, marginal and not robust across specifications. CLASS also models NIM in levels with a 0.8 lag, whereas the parallel note's VAR proposals use first differences of the margin. This difference matters for the design (see §5).

### 1.5 Top-down stress-test NII and PPNR models

- **Covas, Rump and Zakrajsek (FEDS 2013-55; IJF 30(3), 2014).** A fixed-effects quantile autoregression with macro covariates gives better out-of-sample density forecasts than a linear model, mainly for net charge-offs. PPNR components are scaled by average assets and annualized. [Verified]
- **Kapinos and Mitnik (FDIC WP 2015-02; JFSR 2016).** Variable selection plus principal components on PPNR/assets and NCO/loans, applied to the 2013 and 2014 DFAST exercises. Out-of-sample accuracy is not checked here. [Verified method]
- **Bolotnyy, Edge and Guerrieri (June 2014 preliminary draft).** See §3. This is the central NIM-forecasting evidence.

---

## 2. Non-interest income (NIR)

### 2.1 Cyclicality, volatility and diversification

- **Stiroh (NY Fed SR 154, 2002 draft; JMCB 2004).** The fall in net-revenue volatility reflects lower volatility of NII, not diversification from NIR. NIR is quite volatile and has become more correlated with NII. Greater reliance on NIR, especially trading, is associated with higher risk and lower risk-adjusted profits. [Verified, draft; data to about 2001]
- **Stiroh and Rumble (JBF 2006).** Diversification gains from fee and trading income are more than offset by exposure to volatile activities for US FHCs in 1997–2002 (abstract only, via RePEc). [Snippet]
- **DeYoung and Roland (Chicago Fed WP 99-6; JFI 2001).** For 472 US commercial banks in 1988–1995, a shift toward fee-based activity raises revenue volatility, total leverage and earnings volatility. [Verified]
- **Haubrich and Young (Cleveland Fed EC 2019-14).** After the crisis, total non-interest income fell while service charges rose, and the rise was masked by declines in crisis-hit categories. The claim that banks lean on service charges when margins are low was not re-checked. [Verified for the main point]
- **Brunnermeier, Dong and Palia (2010 draft; RCFS 2020).** A higher non-interest-to-interest income ratio raises a bank's systemic-risk contribution. Trading income and investment-banking/venture income are significant, with investment banking larger. This is a systemic-risk result, not a forecast. The 5.2% figure from another draft was not used. [Verified, 2010 draft]

### 2.2 Trading revenue

- **FEDS Notes, July 2017 (Part 3).** Trading performance (VaR-adjusted) for systemically important banks is driven more by client-facilitation and market-making indicators, such as bid-ask spreads and volumes, than by asset-price changes. [Verified]
- **Modig, Inanoglu and Lynch (FEDS 2025-005).** For the 21 largest US trading firms during the 2020 COVID stress window, trading profits were consistent with volume-driven fees, commissions and wider bid-ask spreads. This supports a market-making reading rather than directional risk. [Verified, post-2024]
- **Fed fall 2026 documentation.** Sales and trading NIR is projected with a discount factor and scaled by trading assets (FR Y-9C HC row 5 in the document). [Verified]

**Inference.** The verified sources point to market turnover and bid-ask activity, not asset-price returns, as the main public drivers of trading revenue. The Fed's trading-asset scaling does not itself encode volume. Equity-volume data are public (Cboe), so the link is testable without a Morgan Stanley series (H08).

### 2.3 Investment-banking fees

No bank-level study linking investment-banking fee income to issuance or M&A volumes was found in verified sources. The Brunnermeier et al. result (IB and VC income significant for systemic risk) is the closest verified evidence. The Fed fall 2026 document projects investment-banking and merchant-banking NIR with a discount factor, without an issuance regressor. The EBA's 2025 design uses prescribed growth parameters for fee income. Commentary on IB fee cyclicality exists (industry sources), but I could not verify a peer-reviewed sensitivity.

### 2.4 Asset-management and wealth fees

No peer-reviewed bank-level estimate of fee sensitivity to equity markets or AUM was found. Two verified points bear on the design:
- The Fed explicitly rejected assets under management as a scaling balance, because it would embed a constant-AUM assumption inconsistent with market declines in the severe scenario (fall 2026 document, footnote 40). [Verified]
- Kok, Mirza and Pancaro (ECB WP 2029) find that fee and commission income over assets depends on its own lag, the short rate, stock-market returns and GDP growth in euro-area panels for 1995–2015. The signs and sizes are not stated in the abstract. [Verified abstract only]

Industry commentary links AUM growth to market performance, but it is not a verified estimate.

### 2.5 Fee and commission models in stress tests

- **Kok, Mirza and Pancaro (ECB WP 2029, 2017).** A panel model with a scenario projection. Out-of-sample accuracy is not reported in the text I read. [Verified]
- **EBA 2025 methodological note.** Net fee and commission income is projected at aggregate level with prescribed growth-rate parameters, subject to a cap of 0% in the baseline and to floors. NII is projected by banks' own models under constraints. [Verified, paragraphs 38 and 495–497]

---

## 3. Forecast evidence: what beats a naive benchmark

| Study | Target | Benchmark | Result (verified unless noted) |
|---|---|---|---|
| Guerrieri and Welch (FEDS 2012-49) | PPNR, NIM, NCO, Tier 1; top-25 BHCs | Random walk; AR-only models; Clark-West test; pseudo-out-of-sample, 40-quarter window, 9 quarters, assessed 1996–2011 | Macro helps charge-offs most, NIM and Tier 1 modestly. **PPNR does not beat the random walk at all horizons, even for the best model.** Bands are wide enough to blur scenarios. |
| Bolotnyy, Edge and Guerrieri (2014 draft) | Aggregate and individual-bank NIM | Random walk; first-difference models; bivariate NIM-Treasury models | Only an equal-weight average of many simple bivariate NIM-Treasury models beats the random walk out of sample, and only marginally. First-difference models also improve only marginally. Stress NIMs are not statistically distinct from baseline. |
| Covas, Rump and Zakrajsek (2013/2014) | Net charge-offs (PPNR not separately verified) | Linear model with the same covariates | FE-QAR gives better out-of-sample density forecasts than the linear model, mainly for NCO. |
| Marcellino, Stock and Watson (2006) | 170 US monthly macro series (not banks) | Direct multistep regressions | Iterated forecasts typically beat direct, especially with long-lag selection. |
| Bolotnyy et al. (2013), second-hand via Banco de Espana | Net charge-offs | ARDL | Full VAR and ARDL conditional forecasts are about equally good (secondary citation; not verified). |
| Brummelhuis and Luo (2019, MPRA) | Individual-bank NIM | Random walk | Some linear and ML models beat the random walk (search summary only). |

Federal Reserve supervisory documents report design and sensitivities but no out-of-sample scores for NII or NIR. I found no published VAR-versus-random-walk comparison for broker-dealer NII or NIR.

**Inference for a 62-quarter sample.** The evidence points to three limits. (a) Random-walk and damped-margin benchmarks are hard to beat for NIM and especially for PPNR (Guerrieri and Welch; Bolotnyy et al.). (b) Any gains from a VAR are most plausibly at short horizons and in NIM rather than in total PPNR. (c) With 20 overlapping origins and 9-quarter horizons, differences in MAE will rest on few independent episodes, so the decision rule must be pre-specified and tested with overlap-robust inference.

---

## 4. Gaps and what could not be verified

- **Not verified:** Drechsler, Savov and Schnabl (2017) (taken from the parallel note); Drechsler et al. on deposit franchise runs; Jiang et al. (figures from slides); Brummelhuis and Luo; Stiroh and Rumble full text; the FLARE note; the Bolotnyy et al. (2013) VAR comparison (second-hand only). These appear in the matrix with `verified_access = no`.
- **Not checked:** sample dates for Covas et al., Kapinos and Mitnik, Begenau et al. and Brunnermeier et al. (published version). Guerrieri and Welch's top-25 BHC sample is taken from the paper's text, not cross-checked against the Call Report data.
- **Not found:** a bank-level study of investment-banking fee sensitivity to issuance or M&A; a bank-level estimate of asset-management fee sensitivity to equity prices; a broker-dealer NII or NIR VAR with out-of-sample scores; a published version of Bolotnyy, Edge and Guerrieri (2014).
- **Limitation of this review.** Search results were used for leads and checked against primary sources where I could fetch them. This was a focused pass on the named papers and their main claims, not an exhaustive systematic search. I skimmed `NIR_drivers.md` headings and the candidate CSV headers only and did not reconcile it line by line with this review.

---

## 5. Design lessons for small NII and NIR VARs

**Variables and transformations**
1. **Scale everything by the balance the Fed uses.** NII margin as annualized NII over average interest-earning assets, and NIR components as ratios to their scaling balances (trading assets for sales and trading; deposits for deposit-related; non-card loans for other loan-related). Do not use AUM for asset-management lines, following the Fed's footnote 40. Dollar-level VARs confound volume growth with margin change.
2. **Margin level versus change.** CLASS models margin *levels* with a lag of about 0.8. The parallel note proposes first differences. Bolotnyy et al. find first differences improve only marginally. Test both the level AR(1) and the difference specification on the same 20 origins rather than choosing in advance.
3. **Rate measure.** The 3-month Treasury is the Fed's choice for trading NII and for the interest-bearing balances. The 1-year Treasury is the Fed's reference for time-deposit repricing. Test both as the rate variable; the choice matters for the lag structure.
4. **Term spread.** Include it as a third variable only if it improves out-of-sample MAE (H04). CLASS's support for it is marginal.
5. **Deposit quantity.** Use deposit share as a mix variable, not a price. Its meaning changed in 2022–23 (time deposits and FHLB substitution), so report it separately for pre- and post-2022 windows.

**Lags and sign restrictions**
6. **Lags.** One lag by default, with a distributed lag of 0–4 as a sensitivity (H03, H07). Funding repricing is gradual, so a single lag may understate the cumulative response.
7. **Signs.** Long-run NIM–rate sign is positive (Borio et al.; CLASS preferred). Short-run may be negative (Alessandri and Nelson). Do not impose a sign on the rate coefficient by default; test whether it is stable across windows (H03, H14). For trading NIR, impose a volume-positive sign only if the data support it.

**Pooling and panels**
8. **Pool across firms only as a sensitivity.** CLASS and the Fed trading regression use firm fixed effects. A pooled peer panel could stabilize slopes, but it adds reporting heterogeneity (the parallel note's concern is valid). Keep the single-firm VAR as the primary model.
9. **Average across small VARs.** Bolotnyy et al. find that averaging many bivariate models beats any single one, and the averaging advantage is the most robust verified result for NIM (H02). Combine candidate VARs with equal weights as a standard comparison.

**Estimation and horizon**
10. **Iterate, do not run direct, as the primary.** Marcellino et al. find iterated forecasts typically win; report direct forecasts as a robustness check (H13).
11. **Evaluate horizon by horizon.** Report MAE at horizons 1–4 and 5–9 separately. The literature suggests gains, if any, appear early.

**Benchmark to beat**
12. **Benchmark.** Repeat-last and the damped-margin benchmark for total PPNR; random walk on NIM for NII; trailing 12-quarter average for NIR components (the Fed's own NIR approach). Guerrieri and Welch show the random walk is a strong benchmark for PPNR, so success should be defined as beating both repeat-last and the damped benchmark with an overlap-robust test (H12).
13. **Do not rely on in-sample fit.** CLASS's adjusted R² of about 0.88 is in-sample; use out-of-sample MAE only.

---

## 6. Decision question for the decision maker

Should the next estimation round test the **trading-NIR ratio VAR** (H08–H09, volume-driven, scaled by trading assets) alongside the NII margin VAR (H01–H02), or first run the **averaging test** (H02) on the margin alone? The first option tests the component with the most verified structure; the second tests whether a single small VAR can beat a random walk at all, which the literature suggests is unlikely.

---

## Files

- `literature_matrix.csv`: 32 entries, with `verified_access` marked per entry.
- `hypotheses_from_literature.csv`: 14 hypotheses, each with a pre-specified rejection criterion.
- Downloaded and extracted source PDFs and pages are in the session scratchpad (`.../scratchpad/lit`), not in the project folder.
