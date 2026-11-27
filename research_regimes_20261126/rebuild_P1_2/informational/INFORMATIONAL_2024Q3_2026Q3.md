# Informational — previously used period

**Zero selection weight.** Period: target quarters 2024 Q3–2026 Q3, origins 2024 Q2–2026 Q2, frozen script `scripts/wm_fee_engine.py` (hash in `sha256_freeze_before_training.txt`).

**Exposure caveat.** The 2024 Q3–2026 Q3 fee values were displayed during an early header inspection, before the training decision (see `PREREGISTRATION.md` §0 and `RUN_LOG.md`). This is not a clean holdout. The frozen §9 rule is **not re-applied** here. The training decision in `decision.md` stands unchanged.

Sufficiency is still checked for transparency: the H1 sample has 9 target quarters, against the 12 required. The verdict file therefore reads INCONCLUSIVE for this reason alone.

## h1 sample (informational, 9 cells)

| model | n | MAE (USD bn) | MAPE | bias | R² vs repeat-last |
|---|---:|---:|---:|---:|---:|
| A | 9 | 0.065 | 0.0134 | 0.012 | 0.868 |
| B | 9 | 0.065 | 0.0131 | 0.020 | 0.855 |
| C | 8 | 0.789 | 0.1680 | -0.789 | -13.964 |
| RL_same | 9 | 0.177 | 0.0366 | -0.173 | 0.000 |
| SN | 9 | 0.657 | 0.1369 | -0.657 | -8.723 |
| CTRL | 9 | 0.105 | 0.0220 | -0.081 | 0.625 |
| RL_roll (descr.) | 9 | 0.177 | 0.0366 | -0.173 | 0.000 |

## All cells by lead (informational, 45 cells)

| lead | cells | A | B | C | RL_same | SN | CTRL | RL_roll (descr.) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 9 | 0.065 | 0.065 | 0.789 | 0.177 | 0.657 | 0.105 | 0.177 |
| 2 | 8 | 0.155 | 0.151 | 0.904 | 0.320 | 0.659 | 0.253 | 0.165 |
| 3 | 7 | 0.225 | 0.211 | 0.998 | 0.459 | 0.631 | 0.375 | 0.167 |
| 4 | 6 | 0.327 | 0.313 | 1.133 | 0.641 | 0.641 | 0.559 | 0.191 |
| 5 | 5 | 0.485 | 0.473 | 1.288 | 0.845 | 1.287 | 0.779 | 0.227 |
| 6 | 4 | 0.573 | 0.568 | 1.378 | 0.962 | 1.319 | 0.909 | 0.189 |
| 7 | 3 | 0.606 | 0.591 | 1.430 | 1.071 | 1.267 | 1.001 | 0.171 |
| 8 | 2 | 0.718 | 0.703 | 1.551 | 1.275 | 1.275 | 1.191 | 0.232 |
| 9 | 1 | 0.894 | 0.873 | 1.748 | 1.555 | 1.915 | 1.496 | 0.283 |
| all | 45 | 0.316 | 0.307 | 1.100 | 0.591 | 0.876 | 0.519 | 0.186 |

Columns are MAE in USD bn per quarter for each model on the same ALL cells, where that model is available. RL_roll is a descriptive later-information comparator.

## Per-cell values (h1)

| origin | target | actual R (mn) | A | RL_same | SN | CTRL | C |
|---|---|---:|---:|---:|---:|---:|---:|
| 2024 Q2 | 2024 Q3 | 4266.0 | 4247.3 | 3989.0 | 3629.0 | 4048.2 | 3466.7 |
| 2024 Q3 | 2024 Q4 | 4417.0 | 4405.3 | 4266.0 | 3556.0 | 4374.3 | 3647.2 |
| 2024 Q4 | 2025 Q1 | 4396.0 | 4485.8 | 4417.0 | 3829.0 | 4459.8 | 3718.1 |
| 2025 Q1 | 2025 Q2 | 4411.0 | 4456.5 | 4396.0 | 3989.0 | 4397.9 | 3721.2 |
| 2025 Q2 | 2025 Q3 | 4789.0 | 4655.5 | 4411.0 | 4266.0 | 4528.9 | 3862.1 |
| 2025 Q3 | 2025 Q4 | 5031.0 | 4975.7 | 4789.0 | 4417.0 | 4952.3 | 4133.9 |
| 2025 Q4 | 2026 Q1 | 5079.0 | 5166.5 | 5031.0 | 4396.0 | 5124.1 | 4361.6 |
| 2026 Q1 | 2026 Q2 | 5261.0 | 5237.3 | 5079.0 | 4411.0 | 5114.7 | 4425.3 |
| 2026 Q2 | 2026 Q3 | 5544.0 | 5667.8 | 5261.0 | 4789.0 | 5469.1 | — |

