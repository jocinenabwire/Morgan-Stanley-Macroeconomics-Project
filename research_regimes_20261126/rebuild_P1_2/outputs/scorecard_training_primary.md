# P1.2 scorecard — training_primary

MAE in USD bn per quarter. Forecast minus actual; bias positive = over-forecast. R² vs RL-same on the same cells. Source: predictions_training_primary.csv.

## H1 complete-case sample (primary)

| model | n | target quarters | MAE | MAPE | bias | RMSE | R² vs RL-same |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 17 | 17 | 0.1557 | 0.0470 | 0.1553 | 0.1940 | -0.4677 |
| B | 17 | 17 | 0.1636 | 0.0496 | 0.1509 | 0.1965 | -0.5059 |
| C | 17 | 17 | 0.5757 | 0.1738 | -0.5757 | 0.5844 | -12.3150 |
| RL_same | 17 | 17 | 0.1404 | 0.0433 | -0.0699 | 0.1601 | 0.0000 |
| SN | 17 | 17 | 0.3815 | 0.1071 | -0.2719 | 0.5526 | -10.9092 |
| CTRL | 17 | 17 | 0.0726 | 0.0222 | -0.0196 | 0.0920 | 0.6702 |
| RL_roll | 17 | 17 | 0.1404 | 0.0433 | -0.0699 | 0.1601 | 0.0000 |

## ALL cells, MAE by lead (cells where A, RL-same, SN and CTRL are available)

| lead | n | A | B | C | RL-same | SN | CTRL | RL-roll (descriptive) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 17 | 0.1557 | 0.1636 | 0.5757 | 0.1404 | 0.3815 | 0.0726 | 0.1404 |
| 4 | 17 | 0.3349 | 0.3374 | 0.6408 | 0.3345 | 0.3345 | 0.3164 | 0.1421 |
| 9 | 11 | 0.4189 | 0.4391 | 0.8062 | 0.5913 | 0.9965 | 0.5358 | 0.1401 |
| all | 132 | 0.3453 | 0.3535 | 0.6687 | 0.3520 | 0.4933 | 0.3310 | 0.1372 |

## Direction hit rates (sign of move versus origin observation; zero actual moves excluded)

| sample | rule | nonzero | hits | hit rate |
|---|---|---:|---:|---:|
| H1 | A_engine | 17 | 12 | 0.706 |
| H1 | seasonal_sign | 16 | 7 | 0.438 |
| H1 | majority_sign | 17 | 11 | 0.647 |
| ALL | A_engine | 132 | 95 | 0.720 |
| ALL | seasonal_sign | 120 | 59 | 0.492 |
| ALL | majority_sign | 132 | 95 | 0.720 |
| PATH | A_engine | 45 | 21 | 0.467 |
| PATH | seasonal_sign | 38 | 14 | 0.368 |
| PATH | majority_sign | 45 | 21 | 0.467 |
