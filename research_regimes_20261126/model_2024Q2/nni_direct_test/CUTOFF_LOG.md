# CUTOFF_LOG — information convention for the N1 (direct NNI) vs F training comparison

Spec: `research_regimes_20261126/model_2024Q2/SPEC_V2.md` §"Information cutoff and issue date" (Sol 1). Preregistration: `PREREGISTRATION.md` (this folder), written before any N1 result.

## 1. Run label

**Reporting-quarter pseudo-real-time replay.** Real-time availability is not substantiated. The reason is the same as in the accepted K test (`../k_test/CUTOFF_LOG.md` §1): the first public availability of the origin-quarter FR Y-9C inputs is unverified, and the saved Y-9C source has a single bulk retrieval date (2026-11-15) and no filing or release timestamps.

Consequence: this is a retrospective decision on a dependent training panel. It is not a real-time result.

## 2. Inputs (same screened inputs for F and N1)

N1 uses only inputs that F already uses. Both models read the same bank and macro rows through origin o:

| Input | Observed through | Note |
|---|---|---|
| Y-9C NIR and NIE (`Total noninterest income`, `Total noninterest expense`) | rows 1..o | N1's target is NNI = NIR − NIE from these rows. F uses NIR (income equation) and NIE (its own NIE path). |
| Y-9C II and IE | rows 1..o | used only through F's NII block, unchanged |
| Equity (Dow Jones index, log-difference) | rows 1..o | same as F (`origin_model.R:39`) |
| GDP-gap driver | Philadelphia Fed vintage labelled q(o), latest quarter q(o−1) | same as F (`origin_model.R:89–90`) |
| Credit, vacancies, wages | ALFRED vintage dated date[o] (origin quarter-end), rows through o−1 | same as F (`alfred_control_inputs.R`) |
| Future equity return | fixed at 0 for all nine leads | same as F (`origin_model.R:63`) |

No input dated after the origin is used. N1 introduces no new data source.

## 3. Issue date and lead status

- Intended issue date = first documented public availability of origin-quarter FR Y-9C inputs. **Unverified for all 20 origins.** No issue date is claimed.
- Lead 1 status (partly elapsed or complete) cannot be determined. It is left unresolved, as in the K test.
- Leads are target reporting quarters o+1 … o+9, as in F.

## 4. Series without an as-published vintage (disclosed)

As in the K test (`../k_test/CUTOFF_LOG.md` §5): the Y-9C bank inputs (NIR, NIE, II, IE, BHCK4135), the balance sheet and the 2025 Table 1A macro levels (3-month Treasury, 10-year yield, Dow Jones index, CRE price index, CPI) carry no as-published vintage. Latest-vintage values are used for the whole history. These are the same for F and N1.

## 5. What this run does not claim

- No real-time availability is claimed (SPEC_V2 §1).
- No release-audited replay is run.
- The 2024 Q3 – 2026 Q3 outcome file is not read before step 5 of the test (see PREREGISTRATION §8).
