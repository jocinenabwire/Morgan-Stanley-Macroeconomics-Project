# Independent review of the Morgan Stanley PPNR summary

Reviewed `research_regimes_20261126/OSSZEFOGLALO_2026-11-27.md` on `Forecasts` at checkout HEAD `002a3a3`, including the untracked research files present in the working tree. Reviewer **GPT‑6.2 Sol**. Evidence paths are relative to the repository root. Line references to the summary refer to the version reviewed. I traced the saved scores, inspected the relevant timing and specification records, and independently recalculated the correlations and asset growth cited below. This was a review of saved results, without re-estimating the models or reproducing the external ChatGPT bundle.

**Verdict.** The summary is candid about F’s failed official test and the reuse of the test period. It is too confident about what has been shown to forecast well and too dismissive of narrower results. Report F as the historical incumbent under the pooled MAE/MAPE rules, report repeat-last as the winner of the official nine-quarter test, and put the prospective forecast log first.

**Numeric error count: 5 unique errors.** The two occurrences of the 50-series catalog count are one error. The 44% and 88% figures are valid rounding for ordinary fitted R² and are counted here because they are presented under the adjusted R² label. The VAR horizon claim, the CF definition, the balance-rule verdict and timing qualifications have separate findings.

## Findings

### 1. Error — The repeat-last MAE rounds to 1.018

**Summary line 14.** The unrounded historical pooled value is 1.01845555555556 bn per quarter, which rounds straight to 1.018 at three decimals. The displayed 1.019 follows if one rounds the already rounded 1.0185. MAPE 28.7% and R² 0 are correct. **Evidence:** `research_drivers_20261126/nii_swap_test/scores_pooled.csv:14`, `research_regimes_20261126/rebuild_P1_1/scorecard_long.csv:7`.

**Replacement**

> | Az utolsó érték továbbvitele | 1,018 | 28,7% | 0 | viszonyítás | MAPE 27,2% |

### 2. Error — D’s informational MAPE rounds to 35.2%

**Summary line 21.** The underlying value is 35.249475%. Use 35.2% at one decimal or 35.25% at two decimals. The training figures and informational R² are correct. **Evidence:** `research_regimes_20261126/model_2024Q2/d_fee_bridge/SOL_AUDIT_D.md:44–46,73–78,84–91`, `research_regimes_20261126/model_2024Q2/d_fee_bridge/informational_section.md:25`.

**Replacement for the final column**

> MAPE 35,2%, R² −0,69

### 3. Error — The current driver catalog has 60 IDs

**Summary lines 38 and 57.** The catalog has 60 entries, ten blank. The original screen catalog had 58 IDs, of which 40 were attempted. The final screen attempted 44. Fifty is only the count of nonblank entries in the current 60-entry catalog. The FRED evidence is for failed CSV requests during this build. The nominal and multiplicity counts are correct for the primary single-driver family. **Evidence:** `research_regimes_20261126/driver_database/coverage_report.md:5–8,55–64,75`, `research_regimes_20261126/var_screen/full/ranking.md:3–13`, `research_regimes_20261126/var_screen/v2/COMPARISON.md:50–59,95–101`.

**Replacement for line 57**

> A 60 jelölt változót tartalmazó adatbázisban 10 sorozat teljesen üres. Ezekhez nem volt helyi forrásállomány, és az adatbázis építésekor a FRED CSV-letöltése hibára futott. A végleges szűrésben 44 egyedi változót próbáltunk ki.

### 4. Error — The fitted R² examples mix ordinary and adjusted scores and omit the horizon

**Summary lines 44–46.** For the CBO natural unemployment predictor, PPNR/assets gives **44.3% ordinary and 39.3% adjusted** R². The C888/assets example that gives roughly 88% is also the model with CBO natural unemployment, **87.8% ordinary and 86.7% adjusted**. These are two numeric label errors. Against repeat-last, these models lose at h1 (−12.9% and −0.2%) and both have positive historical common-grid h4 skill (+5.7% and +38.5%). The PPNR result falls to −19.2% on the eight stable origins and is weak across specifications. The C888 headline does not describe the Nasdaq model, which has 86.2% ordinary / 84.9% adjusted fitted R² and −16.7% common-grid skill at h4. Quote the scales and the horizon. **Evidence:** `research_regimes_20261126/var_screen/full/ranking.md:9,15–25,43–51`, `research_regimes_20261126/var_screen/full/results_single.csv:2,7,642`, `research_regimes_20261126/var_screen/v2/COMPARISON.md:105–115,135–140,237–252`, `research_regimes_20261126/model_2024Q2/d_fee_bridge/SOL_AUDIT_D.md:82–93`.

**Replacement for lines 44–46**

> A becslési illeszkedést és az előrejelzési teljesítményt külön közöljük. A becslési mintán az egyenlet R²-e azt mutatja, hogy a modell a függő változó mintabeli szóródásából mennyit fed le. A korrigált R² figyelembe veszi a regresszorok számát. A CBO természetes munkanélküliségi rátáját tartalmazó PPNR/eszköz egyenletben a két érték 44,3% és 39,3%. A Nasdaq-hozamot tartalmazó C888/eszköz egyenletben 86,2% és 84,9%, miközben ugyanez a modell a négy negyedéves történeti előrejelzésekben −16,7%-ot ér el az utolsó érték továbbviteléhez képest.
>
> Az előrejelzési R² = 1 − MSE(modell) / MSE(naiv), azonos előrejelzési pontokra és súlyokkal. A nulla egyenlő négyzetes hibát, a pozitív érték kisebb, a negatív nagyobb négyzetes hibát jelez. F értéke +0,53 a fejlesztési időszak gördülő visszatesztjén és −1,01 az egyszeri végső teszten. Az MAE és a MAPE külön információt ad, és továbbra is ezek a rögzített kiválasztási mutatók. Becsült egyenletnél a szokásos és korrigált illeszkedési R²-et, a pontelőrejelzéseknél a viszonyítási előrejelzéshez mért R²-et közöljük.

### 5. Overstatement — F’s historical rank is metric- and sample-specific

**Summary lines 4, 10–11 and 26.** The training range is correct. The 180 scored cells come from 20 origins (2017 Q2–2022 Q1), and cover only 28 distinct target quarters. “All models” and nine preregistered alternatives are misleading as a literal experiment count. Nine is the number of challenger rows in the displayed selection if CF is treated as a control. The two-block row alone represents 30 combinations, and the Hamilton family and mixture sensitivities add further specs. S lowers pooled RMSE and h1–4 MAE. F loses to repeat-last at h1 and h2. The optional 75% F mixture marginally beats F under equal target-quarter weighting (0.6753 vs 0.6770), while it loses under the specified pooled cell weighting (0.7074 vs 0.6904). The scope of the footnote should be the variants in the table with comparable scores, since the audit also lists external point paths that historically beat repeat-last. **Evidence:** `data_splits/SPLIT_SPEC.md:5–10`, `final_test_protocol/DECISION_MEMO.md:9–20`, `research_drivers_20261126/hypothesis_tests/RESULTS.md:11,41–55,96`, `research_regimes_20261126/hamilton_gap/HAMILTON_GAP.md:23–35`, `research_regimes_20261126/rebuild_P1_1/scorecard_summary.md:5–16`, `research_regimes_20261126/chatgpt_models_audit/AUDIT.md:49–65`.

**Replacement for the headline, table heading and footnote**

> A vizsgált kilencnegyedéves modellek közül F marad a történeti viszonyítási modell. A 2024 Q2-ig tartó fejlesztési időszak gördülő visszatesztjén F érte el a legkisebb összevont PPNR MAE-t és MAPE-t. Az első két horizonton az utolsó érték továbbvitele kisebb MAE-t adott.
>
> ## Kiválasztott PPNR-változatok a fejlesztési visszateszten
>
> A 20 indulópontból egyenként 9 előrejelzés készült. A 180 előrejelzési pont 28 különböző célnegyedévre esik. A táblázat a fő jelölteket és kontrollokat mutatja. A dollárhiba oszlopban a negyedévenkénti átlagos abszolút hiba (MAE) szerepel.
>
> F elsődleges eredménye az egyszeri végső tesztből, S eredménye a másodlagos futásból származik. A többi közölt eredmény ugyanazon, már felhasznált időszak leíró összevetése. A táblázatban szereplő és ezen a fix pályán értékelt PPNR-jelöltek összesített MAPE-ja meghaladta az utolsó érték továbbvitelének hibáját.

### 6. Overstatement — The final miss is established, its cause is conditional

**Summary line 5.** The +39.6% endpoint asset growth and −29.5 bn NIR error are correct. The frozen PPNR path lost in all nine quarters and missed its 80% range, material omissions when describing rejection. NIR accounted for −29.46 bn of the signed error, with offset from lower-than-actual estimated expenses. The realized-asset exercise is an accounting/model counterfactual. Realized equity alone recovers 4.56 bn in frozen NIR and all six realized paths recover 4.07 bn. The model cannot establish which changes were inherently unforeseeable. Asset scaling on realized paths proved fragile across historical windows. **Evidence:** `final_test_protocol/FINAL_primary/report.md:5–13,41–47`, `research_diagnosis_20261126/DIAGNOSIS.md:17–33,58–88`, `research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv:63,72`, `research_regimes_20261126/extended_regimes/EXTENDED_REGIMES.md:49–56`.

**Replacement**

> F nem teljesítette az egyszeri, 2024 Q3–2026 Q3-as végső teszt elfogadási feltételeit. PPNR MAPE-ja 40,3% volt a naiv 27,2%-ával szemben, az előrejelzési R² −1,01, és F mind a kilenc negyedévben nagyobbat hibázott. Az összesített tény 52,89 mrd USD, az előrejelzés 30,23 mrd USD, az előre rögzített 80%-os sáv felső határa 38,34 mrd USD. Az alábecslés legnagyobb tétele a nem kamatjellegű bevétel (−29,5 mrd USD), amit részben ellensúlyozott a költségek alábecslése. A mérlegfőösszeg 39,6%-kal nőtt. A tényeszközpálya utólag jelentősen mérsékli a modell bevételi hibáját, de az indulóponton használható mérlegpálya-szabályok javulása gyenge és időszakfüggő.

### 7. Error — CF uses the trailing four-quarter C888 mean, and D uses a composite proxy

**Summary lines 21–22.** CF carries the mean of the most recent four origin-available C888 quarters forward. D uses trailing mean SEC IS investment-banking revenue plus a fitted composite residual rate applied to origin WM fee-based client assets, with CF as fallback. C888 and SEC investment-banking and WM fee revenue have different reporting perimeters. **Evidence:** `research_regimes_20261126/model_2024Q2/d_fee_bridge/SPEC_D_FINAL.md:5,70–87`, `research_regimes_20261126/model_2024Q2/d_fee_bridge/SOL_AUDIT_D.md:44–50`.

**Replacement model labels**

> D – C888-díjhíd (a SEC IS befektetési banki bevétel négynegyedéves átlaga + az összetett maradvány rátája × indulóponti WM díjalapú vagyon)
>
> CF – a C888 utolsó négy ismert negyedévének átlaga változatlanul továbbvíve

### 8. Omission — One balance-sheet path rule technically passed

**Summary line 28.** Eight displayed rules include flat itself, seven origin-computable alternatives and a separate realized-path comparator outside that count. The halved trailing four-quarter median growth rule passed the preset rule on 32 origins. Its 1.1% pooled gain is fragile and disappears on the original twenty. The 38% figure is correct and compares NIR MAE in this experiment against flat assets. **Evidence:** `research_regimes_20261126/extended_regimes/EXTENDED_REGIMES.md:33–56,176–200`.

**Replacement**

> A 32 indulópontos mérlegpálya-vizsgálatban a változatlan eszközpálya mellett hét előre alkalmazható szabályt néztünk. A négynegyedéves medián növekedés felezése átment a rögzített szabályon, de a NIR MAE-ja összesítve csak 1,1%-kal javult, az eredeti 20 indulóponton pedig 0,4%-kal romlott. Az utólag ismert tényleges eszközpálya ezen a mintán 38%-kal csökkenti a NIR MAE-ját a változatlan eszközpályához képest.

### 9. Overstatement — NII improvements and aggregate error cancellation

**Summary lines 7, 31 and 41.** The correlation spans two specific samples of quarterly dollar changes, 0.8882 across training and 0.9486 within the final 32 training quarters. The NII MAE comparisons are correct. The NII swap’s own diagnosis explicitly rejects its tested simple cancellation account for the training PPNR MAE increase. In the spent window S’s average NII absolute error shrinks and its cumulative NII bias worsens. S improves PPNR RMSE, bias and h1–4 MAE historically. K improves historical NIE MAE and the D bridge improves C888 vs CF on primary origins. N1 worsens historical aggregate results and descriptively improves on F on the spent period, where it remains behind repeat-last. These are different outcomes from different interventions. **Evidence:** `research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv:2–63,32–63` (Pearson on first differences), `research_drivers_20261126/nii_swap_test/decision.md:21–42`, `final_test_protocol/FINAL_primary/report.md:33–45`, `final_test_protocol/FINAL_secondary/report.md:33–45`, `research_regimes_20261126/model_2024Q2/k_test/decision.md:21–32`, `research_regimes_20261126/model_2024Q2/d_fee_bridge/SOL_AUDIT_D.md:44–50`, `research_regimes_20261126/model_2024Q2/nni_direct_test/informational_score.md:46–54`.

**Replacement for line 31 and line 41, respectively**

> A bruttó kamatbevétel és kamatráfordítás negyedéves dollárváltozásainak korrelációja 0,89 a fejlesztési időszakon és 0,95 az utolsó 32 fejlesztési negyedévben. A kamat–marzs modellátlag NII MAE-ja 0,259, F-é 0,327 mrd USD/negyedév a történeti visszateszten. A már felhasznált tesztidőszakon a két érték 0,248 és 0,298 mrd USD/negyedév. Az aggregált PPNR javulása a választott mutatótól és horizonttól függ.
>
> A komponensjavulás önmagában nem teljesítette a PPNR kiválasztási feltételeit. Az NII-csere a fejlesztési időszakon csökkentette a PPNR RMSE-jét (0,871 → 0,848 mrd USD) és az első négy horizont MAE-ját, miközben az összesített MAE és MAPE romlott. A tesztelt egyszerű hibakioltási magyarázat nem igazolódott. A teljes költséghíd csökkentette a NIE MAE-ját, de emelte a PPNR MAE-ját. A díjhíd egyes indulópontokon javította a C888 előrejelzését az egyszerű C888-kontrollhoz képest, a PPNR-hiba mégis nőtt.

### 10. Overstatement — Compensation comoves with revenue, and the impact response depends on ordering

**Summary lines 7 and 32.** The compensation ratio is about 0.44 of NIR plus NII. At 30/32 past origins the realized future ratio came within ±0.05 of the model share, a retrospective diagnostic. The +1.56 bp estimate concerns one standard-deviation NIR innovation in one recursive ordering, and the next-quarter band does not rule out positive or negative responses. Reordering the bank equations makes the same-quarter total NIE response zero by construction. **Evidence:** `research_regimes_20261126/extended_regimes/EXTENDED_REGIMES.md:23–26,49–56,188–192`, `research_regimes_20261126/var_decomposition/VAR_DECOMPOSITION.md:5,58–67`.

**Replacement**

> A bérköltség a nem kamatjellegű bevétel és a nettó kamatjövedelem összegének nagyjából 44%-a volt a vizsgált történeti ablakokban. A 32 indulópontból 30-nál a következő kilenc negyedév tényleges aránya az indulóponti modellaránytól legfeljebb 5 százalékponttal tért el. A bevételt előre soroló VAR-ban egy szórásnyi NIR-innováció mellett a bérköltség/eszköz arány az adott negyedévben 1,56 bázisponttal magasabb. Ez a sorrendtől függő becslés az együttmozgást támasztja alá. Stabil pozitív késleltetett kapcsolatot nem mutatott ki a vizsgálat.

### 11. Overstatement — FEVD is conditional attribution, with sensitivity well beyond 10%

**Summary lines 6, 40 and 47.** Baseline h4 FEVD measured macro shares are 7.2% NIR/assets and 8.7% NIE/assets, with bank-block residuals 92.8% and 91.3%. Across variants the shares reach 25.8% and 22.7%. The bank block can contain omitted common factors and measurement or composition effects. The decomposition holds the exogenous short-rate path conditional and is distinct from historical attribution and forecast validation. For C888, 25.7% equity FEVD in the main decomposition and 30.4% in the separate Nasdaq screen are compatible, and −16.7% applies to the latter’s h4 historical skill vs repeat-last. They do not prove that the market channel is intrinsically unpredictable. **Evidence:** `research_regimes_20261126/var_decomposition/VAR_DECOMPOSITION.md:7,17–23,29–52,98–115`, `research_regimes_20261126/var_screen/full/ranking.md:9–15`.

**Replacement for the FEVD claims and the C888 bullet**

> A VAR fő specifikációjában a GDP-, a Nasdaq- és a hitelpiaci innováció együtt a NIR/eszköz négy negyedéves előrejelzési hibavarianciájának 7,2%-át, a NIE/eszköz hibavarianciájának 8,7%-át adja a megadott kamatpálya mellett. A két arány az érzékenységi futásokban 6,2–25,8%, illetve 6,6–22,7%. A banki blokk a modellben külön nem azonosított közös tényezőket és összetételváltozást is tükrözhet.
>
> A C888/eszköz mutató négy negyedéves hibavarianciájából a fő dekompozíció 25,7%-ot, a Nasdaq-hozamos szűrés 30,4%-ot rendel a részvénypiaci innovációhoz. Utóbbi előrejelzési R²-e ugyanitt −16,7% az utolsó érték továbbviteléhez képest. Ez a specifikáció a történeti visszateszten nem adott négy negyedéves előrejelzési előnyt.

### 12. Overstatement — The screen supports a few relative gains and needs stability qualification

**Summary lines 7, 33 and 38.** The NIR 28–38% and NIE 34–37% endpoints are rounded **median** four-quarter bank-only R² values across matched driver samples, for two denominator conventions. The dependent variables are asset-normalized. The bank-only NNI and PPNR reference results are negative, but some single-driver NNI results are slightly positive. CBO natural unemployment has positive h4 PPNR skill in the main screen, no BY survivor and poor robustness. Instability and revised data support calling it unconfirmed, rather than diagnosing a false association. Pair testing is exploratory, with no ranked PPNR pair beating repeat-last. **Evidence:** `research_regimes_20261126/var_screen/full/ranking.md:3–11,19–25,37–51`, `research_regimes_20261126/var_screen/v2/COMPARISON.md:15–36,95–101,144–152,237–252,325–336`.

**Replacement for lines 33 and 38, respectively**

> A csak banki adatokat használó VAR négy negyedéves előrejelzési R²-e az eszközarányos történeti előrejelzésekben, a változónként illesztett minták mediánjaként, NIR-re 38,4%, NIE-re 34,2%. Késleltetett eszköznevezővel 27,7% és 36,9%. Ugyanez a banki modell nettó nem kamatjellegű eredményre és PPNR-re a naiv alatt maradt. A dollárban mért előrejelzést külön, az indulóponton rendelkezésre álló eszközpályával kell vizsgálni.
>
> Az egyváltozós VAR-szűrés fő tesztcsaládjában a 200–220 névleges tesztből 14–26 adott 5% alatti p-értéket. A teljes nullhipotézis és érvényes p-értékek mellett 10–11 volna várható. Benjamini–Hochberg után egy maradt, a CBO természetes munkanélküliségi rátája, Benjamini–Yekutieli után egy sem. A CBO-változat négy negyedéves pozitív PPNR-eredménye érzékeny a specifikációra és a gördülő becslések stabilitására. A talált jelzés további ellenőrzést igényel.

### 13. Omission — P1.2 failed, while its simple one-quarter fee control is worth keeping in view

**Summary lines 7, 34 and 51.** The +0.67 and 17 are correct for the SEC WM asset-management revenue control at the reporting-quarter 10-Q/K filing clock, when the target quarter can already be underway. The more elaborate fee model fails its primary test, and the no-gap-fill sensitivity has only nine qualifying targets. The fee engine has lower h1 MAE in the reused period, a descriptive reversal on nine rolling targets with prior outcome exposure. Integration with Y-9C NIR or PPNR was untested. **Evidence:** `research_regimes_20261126/rebuild_P1_2/decision.md:7–18,20–51,70–92,95–102`, `research_regimes_20261126/rebuild_P1_2/scripts/wm_fee_engine.py:333–354`, `research_regimes_20261126/rebuild_P1_2/informational/INFORMATIONAL_2024Q3_2026Q3.md:3–18`.

**Replacement for the short-fee bullet**

> A SEC Wealth Management vagyonkezelési bevételére az utolsó ismert díjalapú vagyon és az utolsó számított effektív díjráta szorzata az előző negyedéves 10-Q/K benyújtásakor indított, egy negyedéves történeti becslésben 17 célnegyedéven +0,67 előrejelzési R²-et adott az utolsó bevétel továbbviteléhez képest. Az összetettebb P1.2 modell ezen a mintán elbukott. A már felhasznált kilenc későbbi célnegyedéven az összetettebb modell hibája kisebb volt a kontrollénál, leíró eredményként. A díjmodell Y-9C PPNR-re gyakorolt hatását még nem teszteltük.

### 14. Overstatement — The literature, Hamilton reconstruction and planning targets have narrower meanings

**Summary lines 6, 8, 35 and 39.** Guerrieri–Welch finds that even its strongest PPNR model fails to beat the random walk at all horizons. Bolotnyy–Edge–Guerrieri primarily studies NIM. The cited Hamilton percentage claims are correctly transcribed, with incomplete external specifications and target comparability. The local isolated lag-1 rule showed a smaller NIR gain against no gap, and F already includes that equation in an average. All reported seasonal effects are correctly rounded and are training trend-adjusted levels. The PPNR correction’s MAE increase is correct. The MAPE bands are planning assumptions, with 10–12% for a favorable earnings-eve run. **Evidence:** `research_drivers_20261126/haiku_literature/literature_review.md:13–14,103–114`, `research_regimes_20261126/hamilton_gap/HAMILTON_GAP.md:48–68,89–100`, `research_regimes_20261126/chatgpt_models_audit/AUDIT.md:92,98–102`, `research_regimes_20261126/seasonality/SEASONALITY.md:7–9,19–25,72`. [Guerrieri–Welch, original paper](https://www.federalreserve.gov/pubs/feds/2012/201249/) and [Bolotnyy–Edge–Guerrieri, author-hosted draft](https://lguerrieri.com/begdraftmay4.pdf).

**Replacements for the respective claims**

> A Guerrieri–Welch vizsgálatban a legjobb PPNR-modell sem múlta felül minden horizonton a naiv előrejelzést. Bolotnyy–Edge–Guerrieri a nettó kamatmarzsra talált szerény javulást.
>
> Tájékoztató tervezési sávok a Sol-audit alapján: kedvező esetben 10–12% MAPE a gyorsjelentés előtti becslésre, 12–20% a gördülő egynegyedéves előrejelzésre és 20–30% a fix kilencnegyedéves pályára. Ezeket az azonos információs határidővel számolt naiv előrejelzéshez kell mérni új negyedéveken. Nagy rezsimváltásban a hiba a sáv fölé kerülhet.
>
> A Hamilton-gap helyi próbájában az egy negyedévvel késleltetett gap 9,9%-kal javította a NIR negyedik horizonton mért MAE-ját a gap nélküli változathoz képest, és körülbelül 4%-kal romlott F-hez képest. Az elosztott késleltetés a C888 MAE-ját 7,0%-kal növelte ezen a horizonton. Az eredeti −35%-os NIR- és −33%-os befektetési banki állítást a helyi próbák nem reprodukálták. Az eredeti kód és az illesztett célváltozók hiányában a teljes egyezés ellenőrzése nyitott.

### 15. Omission — Specify which external results were exposed and what the release panel contains

**Summary lines 49–51.** There are 125 inventory rows and 29 inspected images in the previous audit. The 13.27%, 11.32% and 7.01% correctly refer to exposed samples, with **nine** targets for each of these results. The ≤8-target qualification applies to some rolling/day-50 claims. An additional material 10.39% fixed-path extension shares the same exposure and worsens NIE/rolling results. The P1.1 baseline tested locally is a transparent control for the external approach. In the peer panel 254/255 is filing/exhibit coverage, with issuer-public times unverified and nine acceptance timestamps spot-checked. **Evidence:** `research_regimes_20261126/chatgpt_models_audit/claims_inventory.csv:1–126`, `research_regimes_20261126/chatgpt_models_audit/AUDIT.md:3–22,39–43,49–65,81–88,104–106`, `research_regimes_20261126/rebuild_P1_1/decision.md:38–49`, `research_regimes_20261126/peer_release_panel/coverage_report.md:11–44`.

**Replacement**

> A külső vizsgálat a már ismert kilenc negyedéven 13,27% MAPE-t közölt a rögzített, beadványalapú pályára és 11,32%, illetve 10,39% MAPE-t két változatára. A gyorsjelentés előtti társbanki frissítés ugyanazon kilenc célnegyedéven 8,92%-ról 7,01%-ra csökkentette a MAPE-t az azonos időpontú alapmodellhez képest. A javulás érzékeny a két legnagyobb nyereségű negyedévre. Egyes gördülő és 50. napi eredmények legfeljebb nyolc célnegyedévre épülnek. Az 5,83%-os eredmény utólag választott növekedési feltevéshez tartozik. A külső futtatási csomagok nélkül ezek részben ellenőrizhető, új tesztre váró eredmények.
>
> A helyben felépített P1.1 átlátható kontrollként gyengébb volt F-nél. A társbanki panelben 255 helyből 254 SEC-közzétételhez van dokumentált beadvány és elfogadási idő. A kibocsátói nyilvánosságra hozatal pontos ideje és a kinyert pénzügyi értékek többsége még ellenőrzésre szorul.

### 16. Omission — Narrow the vintage and incident statements

**Summary lines 54–56.** Zero of fifty historical first-public Y-9C release dates were verified in the issuer calendar. This does not show they cannot be recovered. The incident evidence is in decision records, run logs and errata. Differentiate prior human/agent exposure from use in model inputs. The recorded scores do not show the former was used for estimation or the mechanical promotion rules, but the claim that no decision could have been influenced is stronger than available evidence. **Evidence:** `research_regimes_20261126/ms_issue_dates/coverage_report.md:15–28,53–55`, `research_regimes_20261126/model_2024Q2/k_test/decision.md:77–85`, `research_regimes_20261126/model_2024Q2/nni_direct_test/decision.md:85–86`, `research_regimes_20261126/model_2024Q2/d_fee_bridge/SOL_AUDIT_D.md:65–71`, `research_regimes_20261126/model_2024Q2/d_fee_bridge/errata_after_freeze.md:17–22`, `research_regimes_20261126/rebuild_P1_2/decision.md:85–93`.

**Replacement**

> A történeti Y-9C-visszatesztek pszeudo-valós idejűek. A vizsgált 50 korábbi Y-9C jelentésből egynek sem sikerült igazolni az első nyilvános megjelenési dátumát. A rendelkezésre állás és az akkori adatverzió külön ellenőrzést igényel.
>
> A K-, N1- és P1.2-futtatás döntési feljegyzései dokumentálják a tesztadatok futtatás előtti megjelenítését. A díjhídnál egy rögzített fájl szerkesztését visszavonták, és a fájl hash-ellenőrzése utána sikerült. A feljegyzések szerint a megjelenített tényadatokat a tanulási pontszámokhoz és a rögzített kiválasztási szabályokhoz nem használták. A tesztidőszak új jelöltekre már csak leíró célra használható.

### 17. Suggestion — Protect the next clean forecast first and fix the clock conflict

**Summary lines 59–70.** The local registry contains only its header. The announced date of 2027-01-14 is correct. The log cut-off is **00:00 UTC**, which is January 13 at 19:00 New York time. The rebuild plan uses 23:59 New York time the evening before, which cannot be used unchanged in this registry. For P1.3 use matched same-clock controls, validated first releases and an explicit no-peer fallback. Archive the incumbent and naive benchmarks first. The 75/25 mix is 75% F and 25% repeat-last, an exploratory sensitivity with no historical pooled improvement over F. Separate normalized NIR/NIE forecasts, C888/WM fee forecasts and the regulatory PPNR score. Lock the rules for prospective comparison, including how matches, release dates, revisions and unstable fits are treated. A conditional VAR is appropriate for specified paths and sensitivity ranges, while the bank-specific stress response remains conditional on identification and paths. Data completion is secondary to the prospective log and peer data provenance. The command printed at line 70 really runs, but the default output is `var_screen/full/`, so using it again would write into the original comparison directory. **Evidence:** `realtime_forecast_log/registry.csv:1`, `realtime_forecast_log/deadlines.csv:2`, `realtime_forecast_log/README.md:7–24,49–54,85–91`, `research_regimes_20261126/chatgpt_models_audit/rebuild_plan.md:8–11,15–21,33–35`, `research_regimes_20261126/rebuild_P1_1/scorecard_summary.md:9–15`, `research_regimes_20261126/var_decomposition/VAR_DECOMPOSITION.md:113–122`, `research_regimes_20261126/var_screen/v2/COMPARISON.md:40–59,280–286`, `research_regimes_20261126/var_screen/run_screen.py:330–346`. [Morgan Stanley’s release announcement](https://www.morganstanley.com/press-releases/morgan-stanley-schedules-4q-and-fy-2026-investor-call).

**Replacement for the next-steps list**

> 1. **Valós idejű napló.** Elsőként az F pályáját és a vele azonos időpontban elérhető naiv kontrollokat rögzítsük. A 2026 Q4 első célnegyedév határideje 2027. január 14. 00:00 UTC. A 75% F + 25% utolsó érték keverékét és a bevételi, illetve költség-VAR-t előre meghatározott kihívóként lehet naplózni, ha az információs határidő és a modellváltozat rögzíthető. Pontozás azonos célnegyedéveken, horizontonként és komponensenként.
> 2. **Gyorsjelentés előtti becslés.** Ellenőrizzük a társbanki forrásértékeket és a nyilvánosságra hozatal idejét. A P1.3 egy előre meghatározott időpontban készüljön a napló határideje előtt, az azonos időpontú társbanki adat nélküli NIR-kontrollal és hiányzó társbanki jel esetére rögzített szabállyal.
> 3. **Feltételes forgatókönyvek.** Adjunk meg kamat-, eszköz- és piaci pályákat, majd mutassuk be, hogyan változik az előrejelzés különböző feltevésekkel. A sávoknál tüntessük fel az azonosítás és a specifikáció érzékenységét.
> 4. **Adatpótlás és szűrés.** A hiányzó sorozatok pótlása mellett ellenőrizzük a korabeli adatverziókat és a gördülő VAR-becslések stabilitását. Új futásnál a meglévő eredmények megőrzéséhez válasszunk új kimeneti könyvtárat a `--out` argumentummal.

## Numeric trace for the PPNR table

Values shown at the summary’s precision, except for the corrections above. The dashes denote values the summary does not claim. K’s informational file references the retained F forecast and contains no new K score. No comparable single 2024 Q2 test score is given in the two-block source.

| Line | Row | Historical MAE / MAPE / skill | 2024 Q3–2026 Q3 | Source |
|---|---|---|---|---|
| 13 | F | 0.690 / 19.16% / +0.53 | 40.3% / −1.01 | `final_test_protocol/FINAL_primary/report.md:5–11`; `research_regimes_20261126/model_2024Q2/d_fee_bridge/SOL_AUDIT_D.md:44,88` |
| 14 | Repeat-last | **1.018** / 28.7% / 0 | 27.2% | `research_drivers_20261126/nii_swap_test/scores_pooled.csv:14`; `final_test_protocol/FINAL_primary/report.md:9` |
| 15 | S | 0.704 / 20.47% / — | 41.0% | `research_drivers_20261126/nii_swap_test/decision.md:21`; `final_test_protocol/FINAL_secondary/report.md:9` |
| 16 | Two-block best MAPE | 0.896 / 24.09% / — | — | `research_drivers_20261126/hypothesis_tests/RESULTS.md:43–53` |
| 17 | Hamilton lag 1 alone | 0.722 / 19.32% / — | 40.9% | `research_regimes_20261126/hamilton_gap/HAMILTON_GAP.md:27–29,60` |
| 18 | Direct Hamilton G1 | 0.993 / — / — | 37.0% | `research_regimes_20261126/hamilton_gap_direct/TRAINING_VERDICT.md:9–18`; `research_regimes_20261126/hamilton_gap_direct/direct_informational_test.csv:50` |
| 19 | K | 0.727 / 20.24% / — | — | `research_regimes_20261126/model_2024Q2/k_test/decision.md:15–16`; `research_regimes_20261126/model_2024Q2/k_test/informational_score.md:5–9` |
| 20 | N1 | 0.851 / 26.97% / — | 28.6% | `research_regimes_20261126/model_2024Q2/nni_direct_test/decision.md:43`; `research_regimes_20261126/model_2024Q2/nni_direct_test/informational_score.md:48` |
| 21 | D | 0.833 / 23.47% / +0.35 | **35.2%** / −0.69 | `research_regimes_20261126/model_2024Q2/d_fee_bridge/SOL_AUDIT_D.md:45,76,89` |
| 22 | CF | 0.822 / 22.62% / +0.34 | 41.8% / −1.15 | `research_regimes_20261126/model_2024Q2/d_fee_bridge/SOL_AUDIT_D.md:46,77,90` |
| 23 | P1.1 | 0.999 / 26.7% / +0.04 | MAE 2.45 / −0.76 | `research_regimes_20261126/rebuild_P1_1/scorecard_summary.md:9`; `research_regimes_20261126/rebuild_P1_1/INFORMATIONAL_previously_used_period_2024Q3_2026Q3.md:15` |
| 24 | C2 (50% F / 50% repeat-last) | 0.775 / 21.8% / +0.42 | MAE 2.12 / −0.46 | `research_regimes_20261126/rebuild_P1_1/PREREGISTRATION.md:63`; `research_regimes_20261126/rebuild_P1_1/scorecard_summary.md:10`; `research_regimes_20261126/rebuild_P1_1/INFORMATIONAL_previously_used_period_2024Q3_2026Q3.md:16` |

For the opening “Ami működik” bullet, the replacements in findings 9–13 support this shorter wording.

> A történeti visszatesztekben az egyszerű kamat–marzs modellek javították az NII előrejelzését. Az eszközarányos NIR és NIE külön-külön mutatott négy negyedéves előnyt a naivhoz képest, a SEC Wealth Management díjbevételre pedig az egy negyedéves vagyon–díjráta kontroll adott kedvező eredményt egy kis mintán. A bérköltség és a bevétel azonos negyedévben együtt mozog. Ezekből még nem következik igazolt előny a teljes PPNR új negyedévekre készített előrejelzésében.
