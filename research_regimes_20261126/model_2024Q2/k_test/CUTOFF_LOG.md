# CUTOFF_LOG — information convention for the F vs K training comparison

Spec: `research_regimes_20261126/model_2024Q2/SPEC_V2.md` §"Information cutoff and issue date" (Sol 1).
Per-origin input table: `cutoff_inputs_by_origin.csv` (same folder, written by `run_k_test.R`).

## 1. Run label

**Reporting-quarter pseudo-real-time replay.** Real-time availability is not substantiated.

Reason: the first documented public availability date of the origin-quarter FR Y-9C inputs is **not verified** anywhere in the workspace. The saved Y-9C source records only:

- `RetrievedOn = 2026-11-15` for all 62 rows (a single bulk retrieval date, not a filing or release date);
- `SourceURL` pointing to an FFIEC zip keyed by report period (e.g. `BHCF20170630.ZIP`), which identifies the report period, not the filing date;
- no submission, acceptance or release timestamp.

`SOL_REVIEW.md` §1 also records that the relative public release dates of FBA and Y-9C rows are unverified, and that a known late value (the 2023 Q4 flow from the 4Q 2024 earnings release) sits in a row whose primary filing date is February 2024.

Consequence under SPEC_V2 §1: "If archived firm vintages or publication dates are unverified, the saved-data comparison is a reporting-quarter pseudo-real-time replay and cannot substantiate real-time availability." The decision (`decision.md`) is therefore a retrospective decision on a dependent training panel, not a real-time result.

## 2. Issue date and lead status

- **Intended issue date** = first documented public availability of origin-quarter FR Y-9C inputs. **Unverified for all 20 origins.** No issue date is claimed.
- No June 30 issue-date claim is made (the spec makes it ineligible with same-quarter firm inputs; this run uses same-quarter BHCK4135 and Y-9C flows).
- **Lead 1 status cannot be determined.** Whether issuance falls inside target quarter o+1 is unknown, so lead 1 is neither labelled "partly elapsed" nor "complete". This is an open limitation, not a resolved label.
- Leads are target reporting quarters o+1 … o+9 (as in F).

## 3. Observation convention used by the frozen code (F, unchanged)

Verified in code, not assumed:

| Input | Observed through | Vintage convention (as in F) | Source |
|---|---|---|---|
| Bank Y-9C series (II, IE, NIR, NIE, BHCK4135) | rows 1..o (`known <- seq_len(o)`) | latest retrieval, no as-published vintage | `origin_model.R:49,74–78,98,108,123` |
| Balance sheet (total assets, liabilities) | rows 1..o | latest, no as-published vintage | `origin_model.R:42–43` |
| Rates, equity, CRE index, CPI (2025 Table 1A) | rows 1..o | latest, no as-published vintage | `origin_model.R:37–41`; `2025-Table_1A_Historic_Domestic.csv` |
| Credit (NFCICREDIT), vacancies (JTSJOL/UNEMPLOY), wages (CIU202520A000000I) | ALFRED vintage dated the **origin quarter-end** (`Vintage_date = date[o]`); rows through o−1 used (last aligned row never used) | ALFRED snapshot | `alfred_control_inputs.R:7–34`; `alfred_controls_vintages.csv` |
| Real GDP | Philadelphia Fed mid-quarter ROUTPUT vintage labelled by origin quarter; latest quarter in vintage = q(o−1) | as-published vintage | `origin_model.R:89–90`; `philadelphia_real_gdp_vintages.csv` |
| SPF Treasury-bill path (TBILL keys) | survey released **before** origin quarter-end (`Released` ≤ date[o]); checked by `stopifnot` | as-published release | `origin_model.R:24,28`; `spf_2024Q2.csv`, `spf_treasury_vintages.csv` |

ALFRED controls were checked against the origin quarter-end snapshot, so they are at most as late as the quarter end. They do not use data after o. The Y-9C source and macro level tables do not carry as-published dates (see §5).

## 4. Per-origin inputs (20 origins, 2017 Q2 – 2022 Q1)

Columns: origin o; Y-9C report period; RetrievedOn (same for all); BHCK4135 (USD bn, YTD value as stored); ALFRED vintage date; GDP vintage label and its latest quarter; SPF release date.

| Origin | Y-9C report period (RetrievedOn) | BHCK4135 bn (YTD) | ALFRED vintage | GDP vintage (latest qtr) | SPF released |
|---|---|---|---|---|---|
| 2017 Q2 | 2017-06-30 (2026-11-15) | 8.718 | 2017-06-30 | 2017 Q2 (2017 Q1) | 2017-05-12 |
| 2017 Q3 | 2017-09-30 (2026-11-15) | 12.887 | 2017-09-30 | 2017 Q3 (2017 Q2) | 2017-08-11 |
| 2017 Q4 | 2017-12-31 (2026-11-15) | 17.166 | 2017-12-31 | 2017 Q4 (2017 Q3) | 2017-11-13 |
| 2018 Q1 | 2018-03-31 (2026-11-15) | 4.914 | 2018-03-31 | 2018 Q1 (2017 Q4) | 2018-02-09 |
| 2018 Q2 | 2018-06-30 (2026-11-15) | 9.535 | 2018-06-30 | 2018 Q2 (2018 Q1) | 2018-05-11 |
| 2018 Q3 | 2018-09-30 (2026-11-15) | 13.845 | 2018-09-30 | 2018 Q3 (2018 Q2) | 2018-08-10 |
| 2018 Q4 | 2018-12-31 (2026-11-15) | 17.632 | 2018-12-31 | 2018 Q4 (2018 Q3) | 2018-11-13 |
| 2019 Q1 | 2019-03-31 (2026-11-15) | 4.651 | 2019-03-31 | 2019 Q1 (2018 Q4) | 2019-03-22 |
| 2019 Q2 | 2019-06-30 (2026-11-15) | 9.182 | 2019-06-30 | 2019 Q2 (2019 Q1) | 2019-05-10 |
| 2019 Q3 | 2019-09-30 (2026-11-15) | 13.609 | 2019-09-30 | 2019 Q3 (2019 Q2) | 2019-08-09 |
| 2019 Q4 | 2019-12-31 (2026-11-15) | 18.837 | 2019-12-31 | 2019 Q4 (2019 Q3) | 2019-11-15 |
| 2020 Q1 | 2020-03-31 (2026-11-15) | 4.283 | 2020-03-31 | 2020 Q1 (2019 Q4) | 2020-02-14 |
| 2020 Q2 | 2020-06-30 (2026-11-15) | 10.318 | 2020-06-30 | 2020 Q2 (2020 Q1) | 2020-05-15 |
| 2020 Q3 | 2020-09-30 (2026-11-15) | 15.404 | 2020-09-30 | 2020 Q3 (2020 Q2) | 2020-08-14 |
| 2020 Q4 | 2020-12-31 (2026-11-15) | 20.854 | 2020-12-31 | 2020 Q4 (2020 Q3) | 2020-11-16 |
| 2021 Q1 | 2021-03-31 (2026-11-15) | 6.787 | 2021-03-31 | 2021 Q1 (2020 Q4) | 2021-02-12 |
| 2021 Q2 | 2021-06-30 (2026-11-15) | 13.206 | 2021-06-30 | 2021 Q2 (2021 Q1) | 2021-05-14 |
| 2021 Q3 | 2021-09-30 (2026-11-15) | 19.120 | 2021-09-30 | 2021 Q3 (2021 Q2) | 2021-08-13 |
| 2021 Q4 | 2021-12-31 (2026-11-15) | 24.608 | 2021-12-31 | 2021 Q4 (2021 Q3) | 2021-11-15 |
| 2022 Q1 | 2022-03-31 (2026-11-15) | 6.278 | 2022-03-31 | 2022 Q1 (2021 Q4) | 2022-02-11 |

ALFRED rows at each vintage: 757–1139 (4 series). SPF: one release per origin. The BHCK4135 column is the stored YTD value; the flow used in the model is its within-year difference (Q2–Q4) or the Q1 value.

For every origin, the GDP vintage's latest quarter is q(o−1) and the SPF release precedes the origin quarter-end. Both conditions are enforced by `stopifnot` in the frozen code. Each ALFRED vintage uses the origin quarter-end date, so it is no later than that quarter-end.

## 5. Series without an as-published vintage (disclosed, per SPEC_V2 §1)

- **FR Y-9C bank inputs** (II, IE, NIR, NIE, BHCK4135, Balance sheet line items): latest retrieval 2026-11-15; first public availability **unverified**. Labelled pseudo-real-time.
- **2025 Table 1A** macro levels (3-month Treasury, 10-year yield, Dow Jones index, CRE price index, CPI inflation): **no as-published vintage**. Latest-vintage series used for the whole history. These enter F's NIR/NII path, so they are a further deviation from real time.
- **`Morgan_Stanley_Balance_Sheet.csv`** (total assets, liabilities): latest, no vintage.
- **`results/ppnr_component_output_gaps_training/indicators.csv`** (vacancy, wage controls): used only by the "Revised credit and labor" alternative in the frozen comparison, **not** by F ("As-of credit and labor" uses ALFRED vintages). Not used by F.
- **2023 Q4 flow** (`SOL_REVIEW.md` §1): taken from the 4Q 2024 earnings release despite a February 2024 primary filing date. It is an **actual** for scoring, not an input: it affects the scored actuals for origins whose 9-quarter window contains 2023 Q4 (origins 2021 Q3, 2021 Q4, 2022 Q1 among the 20 training origins; index 60 = 2023 Q4, origins 51–53), and the recorded vintage of that value is not documented. Not corrected.
- Original filing values with an unknown restatement flag are treated as usable from the dated original filing. The flag does not establish that no later revision exists.

## 6. What this run does not claim

- No real-time availability is claimed (SPEC_V2 §1).
- No release-audited replay was run. The spec requires that a future release-audited replay use the same screened firm inputs for both models and recompute F's paired references on that replay.
- No future-filing or future-release SEC input is used.
- No 2024 Q3+ outcome is read by the training run. The 2024 Q3–2026 Q3 informational step is handled separately (`informational_score.md`).
