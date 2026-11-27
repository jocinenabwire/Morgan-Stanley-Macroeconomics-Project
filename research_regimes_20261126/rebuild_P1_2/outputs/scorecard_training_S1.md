# P1.2 scorecard — training_S1

MAE in USD bn per quarter. Forecast minus actual; bias positive = over-forecast. R² vs RL-same on the same cells. Source: predictions_training_S1.csv.

## H1 complete-case sample (primary)

| model | n | target quarters | MAE | MAPE | bias | RMSE | R² vs RL-same |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 9 | 9 | 0.1740 | 0.0490 | 0.1733 | 0.2283 | -0.3620 |
| B | 9 | 9 | 0.1910 | 0.0546 | 0.1670 | 0.2371 | -0.4689 |
| C | 9 | 9 | 0.5932 | 0.1700 | -0.5932 | 0.5994 | -8.3847 |
| RL_same | 9 | 9 | 0.1822 | 0.0529 | -0.1296 | 0.1957 | 0.0000 |
| SN | 9 | 9 | 0.3903 | 0.1090 | -0.3243 | 0.4961 | -5.4281 |
| CTRL | 9 | 9 | 0.0834 | 0.0246 | -0.0459 | 0.1026 | 0.7249 |
| RL_roll | 9 | 9 | 0.1822 | 0.0529 | -0.1296 | 0.1957 | 0.0000 |

## ALL cells, MAE by lead (cells where A, RL-same, SN and CTRL are available)

| lead | n | A | B | C | RL-same | SN | CTRL | RL-roll (descriptive) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 9 | 0.1740 | 0.1910 | 0.5932 | 0.1822 | 0.3903 | 0.0834 | 0.1822 |
| 4 | 10 | 0.3252 | 0.3456 | 0.7202 | 0.4038 | 0.4038 | 0.3643 | 0.1692 |
| 9 | 4 | 0.3516 | 0.4037 | 0.6114 | 0.4220 | 0.7682 | 0.3008 | 0.1320 |
| all | 63 | 0.3058 | 0.3298 | 0.6815 | 0.3410 | 0.4391 | 0.3008 | 0.1648 |

## Direction hit rates (sign of move versus origin observation; zero actual moves excluded)

| sample | rule | nonzero | hits | hit rate |
|---|---|---:|---:|---:|
| H1 | A_engine | 9 | 7 | 0.778 |
| H1 | seasonal_sign | 9 | 3 | 0.333 |
| H1 | majority_sign | 9 | 7 | 0.778 |
| ALL | A_engine | 63 | 48 | 0.762 |
| ALL | seasonal_sign | 63 | 30 | 0.476 |
| ALL | majority_sign | 63 | 48 | 0.762 |
| PATH | A_engine | 0 | 0 | — |
| PATH | seasonal_sign | 0 | 0 | — |
| PATH | majority_sign | 0 | 0 | — |
