# Informational — previously used period (2024Q3–2026Q3)

**Informational — previously used period.** Zero selection weight. This file does not change the verdict in `decision.md`, and the 2024Q3–2026Q3 window has already been used for the one-time final test in this repository.

Origin: 2024Q2 (fixed path, leads 1–9). Forecasts: frozen by `p1_1_rank.py` before any outcome was read (`forecasts_2024Q2_origin_frozen.csv`); F's frozen path (`k_test/frozen_F_2024Q2.csv`, SHA-256 checked against the k_test record). Outcomes: `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv`. Units: USD bn per quarter.

**Disclosure.** Before the pre-registration was written, the first four F forecast rows (2024Q3–2025Q2) were displayed by a `head` during file inspection. Those are forecasts, not outcomes. No test outcome value was displayed by this run before the decision was frozen.

Consistency checks against prior records (not inputs to scoring): actual 9-quarter PPNR sum = 52.894 bn (audit states 52.894); F 9-quarter PPNR sum = 30.232 bn (k_test record states 30.232); repeat-last 9-quarter sum = 37.377 bn (audit states 59.616).

## PPNR, pooled over leads 1–9

| candidate | MAE_bn | MAPE_pct | bias_bn | RMSE_bn | R2_vs_RL | cum9_forecast_bn | cum9_error_bn |
|---|---|---|---|---|---|---|---|
| P1.1 | 2.4502 | 40.4015 | -2.4502 | 2.6404 | -0.7621 | 30.8420 | -22.0520 |
| C2 | 2.1210 | 33.7809 | -2.1210 | 2.4024 | -0.4587 | 33.8047 | -19.0893 |
| C2-sens-25F/75RL | 1.9226 | 30.5071 | -1.9226 | 2.1952 | -0.2179 | 35.5909 | -17.3031 |
| C2-sens-75F/25RL | 2.3195 | 37.0546 | -2.3195 | 2.6104 | -0.7223 | 32.0186 | -20.8754 |
| F | 2.5179 | 40.3284 | -2.5179 | 2.8191 | -1.0087 | 30.2325 | -22.6615 |
| RL | 1.7241 | 27.2333 | -1.7241 | 1.9891 | 0.0000 | 37.3770 | -15.5170 |
| SR | 2.4243 | 40.2722 | -2.4243 | 2.6384 | -0.7595 | 31.0750 | -21.8190 |

## PPNR by lead

| candidate | scope | MAE_bn | MAPE_pct | bias_bn | R2_vs_RL |
|---|---|---|---|---|---|
| P1.1 | lead_1 | 0.8880 | 20.5651 | -0.8880 | -27.9640 |
| P1.1 | lead_2 | 2.4380 | 48.5754 | -2.4380 | -6.9256 |
| P1.1 | lead_3 | 1.4295 | 25.1451 | -1.4295 | 0.1293 |
| P1.1 | lead_4 | 1.2145 | 25.0982 | -1.2145 | -2.1343 |
| P1.1 | lead_5 | 2.7070 | 44.6479 | -2.7070 | -1.0087 |
| P1.1 | lead_6 | 3.2810 | 56.6862 | -3.2810 | -3.0270 |
| P1.1 | lead_7 | 2.9515 | 41.3781 | -2.9515 | 0.0190 |
| P1.1 | lead_8 | 3.8745 | 52.1818 | -3.8745 | -0.4022 |
| P1.1 | lead_9 | 3.2680 | 49.3357 | -3.2680 | -0.7491 |
| C2 | lead_1 | 0.3216 | 7.4475 | -0.3216 | -2.7985 |
| C2 | lead_2 | 1.0967 | 21.8501 | -1.0967 | -0.6036 |
| C2 | lead_3 | 1.8098 | 31.8349 | -1.8098 | -0.3956 |
| C2 | lead_4 | 1.0249 | 21.1798 | -1.0249 | -1.2321 |
| C2 | lead_5 | 2.3063 | 38.0384 | -2.3063 | -0.4580 |
| C2 | lead_6 | 2.0840 | 36.0056 | -2.0840 | -0.6247 |
| C2 | lead_7 | 3.4959 | 49.0109 | -3.4959 | -0.3762 |
| C2 | lead_8 | 3.8454 | 51.7902 | -3.8454 | -0.3812 |
| C2 | lead_9 | 3.1047 | 46.8702 | -3.1047 | -0.5787 |
| C2-sens-25F/75RL | lead_1 | 0.2433 | 5.6343 | -0.2433 | -1.1741 |
| C2-sens-25F/75RL | lead_2 | 0.9813 | 19.5523 | -0.9813 | -0.2841 |
| C2-sens-25F/75RL | lead_3 | 1.6709 | 29.3915 | -1.6709 | -0.1896 |
| C2-sens-25F/75RL | lead_4 | 0.8554 | 17.6781 | -0.8554 | -0.5550 |
| C2-sens-25F/75RL | lead_5 | 2.1081 | 34.7705 | -2.1081 | -0.2182 |
| C2-sens-25F/75RL | lead_6 | 1.8595 | 32.1269 | -1.8595 | -0.2935 |
| C2-sens-25F/75RL | lead_7 | 3.2380 | 45.3943 | -3.2380 | -0.1806 |
| C2-sens-25F/75RL | lead_8 | 3.5587 | 47.9288 | -3.5587 | -0.1829 |
| C2-sens-25F/75RL | lead_9 | 2.7878 | 42.0870 | -2.7878 | -0.2729 |
| C2-sens-75F/25RL | lead_1 | 0.3999 | 9.2606 | -0.3999 | -4.8732 |
| C2-sens-75F/25RL | lead_2 | 1.2120 | 24.1479 | -1.2120 | -0.9587 |
| C2-sens-75F/25RL | lead_3 | 1.9487 | 34.2784 | -1.9487 | -0.6180 |
| C2-sens-75F/25RL | lead_4 | 1.1943 | 24.6815 | -1.1943 | -2.0311 |
| C2-sens-75F/25RL | lead_5 | 2.5044 | 41.3063 | -2.5044 | -0.7193 |
| C2-sens-75F/25RL | lead_6 | 2.3085 | 39.8844 | -2.3085 | -0.9936 |
| C2-sens-75F/25RL | lead_7 | 3.7539 | 52.6275 | -3.7539 | -0.5869 |
| C2-sens-75F/25RL | lead_8 | 4.1321 | 55.6517 | -4.1321 | -0.5949 |
| C2-sens-75F/25RL | lead_9 | 3.4215 | 51.6535 | -3.4215 | -0.9173 |
| F | lead_1 | 0.4782 | 11.0737 | -0.4782 | -7.3982 |
| F | lead_2 | 1.3273 | 26.4457 | -1.3273 | -1.3491 |
| F | lead_3 | 2.0876 | 36.7218 | -2.0876 | -0.8569 |
| F | lead_4 | 1.3638 | 28.1831 | -1.3638 | -2.9522 |
| F | lead_5 | 2.7025 | 44.5743 | -2.7025 | -1.0021 |
| F | lead_6 | 2.5330 | 43.7632 | -2.5330 | -1.4002 |
| F | lead_7 | 4.0119 | 56.2441 | -4.0119 | -0.8125 |
| F | lead_8 | 4.4188 | 59.5131 | -4.4188 | -0.8239 |
| F | lead_9 | 3.7384 | 56.4367 | -3.7384 | -1.2889 |
| RL | lead_1 | 0.1650 | 3.8212 | -0.1650 | 0.0000 |
| RL | lead_2 | 0.8660 | 17.2544 | -0.8660 | 0.0000 |
| RL | lead_3 | 1.5320 | 26.9481 | -1.5320 | 0.0000 |
| RL | lead_4 | 0.6860 | 14.1765 | -0.6860 | 0.0000 |
| RL | lead_5 | 1.9100 | 31.5026 | -1.9100 | 0.0000 |
| RL | lead_6 | 1.6350 | 28.2481 | -1.6350 | 0.0000 |
| RL | lead_7 | 2.9800 | 41.7777 | -2.9800 | 0.0000 |
| RL | lead_8 | 3.2720 | 44.0673 | -3.2720 | 0.0000 |
| RL | lead_9 | 2.4710 | 37.3037 | -2.4710 | 0.0000 |
| SR | lead_1 | 1.0250 | 23.7378 | -1.0250 | -37.5904 |
| SR | lead_2 | 2.9120 | 58.0195 | -2.9120 | -10.3070 |
| SR | lead_3 | 1.3470 | 23.6939 | -1.3470 | 0.2269 |
| SR | lead_4 | 0.6860 | 14.1765 | -0.6860 | 0.0000 |
| SR | lead_5 | 2.7700 | 45.6870 | -2.7700 | -1.1033 |
| SR | lead_6 | 3.6810 | 63.5971 | -3.6810 | -4.0687 |
| SR | lead_7 | 2.7950 | 39.1841 | -2.7950 | 0.1203 |
| SR | lead_8 | 3.2720 | 44.0673 | -3.2720 | 0.0000 |
| SR | lead_9 | 3.3310 | 50.2868 | -3.3310 | -0.8172 |

## Components, pooled (no selection weight)

| line | candidate | MAE_bn | MAPE_pct | bias_bn | R2_vs_RL |
|---|---|---|---|---|---|
| II | P1.1 | 2.9024 | 17.8470 | -2.8729 | -6.0552 |
| II | F | 2.6786 | 16.3758 | -2.6165 | -4.3964 |
| II | RL | 1.1778 | 7.2443 | -0.9680 | 0.0000 |
| II | SR | 1.6257 | 10.0635 | -1.5299 | -0.7277 |
| IE | P1.1 | 2.5185 | 19.9999 | -2.1616 | -7.1971 |
| IE | F | 2.4907 | 19.6490 | -2.4612 | -6.3746 |
| IE | RL | 0.9551 | 7.5796 | -0.8240 | 0.0000 |
| IE | SR | 1.0716 | 8.5948 | -0.7862 | -0.2560 |
| NIR | P1.1 | 3.7396 | 24.4024 | -3.7396 | -0.3580 |
| NIR | F | 3.2734 | 21.1117 | -3.2734 | -0.0840 |
| NIR | RL | 3.1092 | 19.9895 | -3.1092 | 0.0000 |
| NIR | SR | 3.5472 | 23.2220 | -3.5472 | -0.2013 |
| NIE | P1.1 | 2.0007 | 15.6019 | -2.0007 | -0.5643 |
| NIE | F | 0.9109 | 6.9653 | -0.9109 | 0.6085 |
| NIE | RL | 1.5291 | 11.7827 | -1.5291 | 0.0000 |
| NIE | SR | 1.8666 | 14.5384 | -1.8666 | -0.3764 |

Cells: `informational_cells.csv`. Full scores: `informational_scores.csv`. No interval is reported here: the nine quarters form one overlapping fixed path, and the target-block interval of the ranking stage is not reproduced on it.
