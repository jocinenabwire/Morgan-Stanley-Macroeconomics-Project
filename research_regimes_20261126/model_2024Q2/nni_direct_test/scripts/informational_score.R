# informational_score.R -- step 5, part 2: ONE informational score of the frozen N1 path on 2024 Q3 - 2026 Q3.
# Label: "Informational — previously used period". Descriptive only; cannot change the decision.
# Runs only after freeze_step5.R has written sha256.txt. F is NOT re-scored (cite FINAL_primary/report.md).
#   Rscript research_regimes_20261126/model_2024Q2/nni_direct_test/scripts/informational_score.R
od <- "research_regimes_20261126/model_2024Q2/nni_direct_test"
stopifnot(file.exists(file.path(od, "sha256.txt")), file.exists(file.path(od, "frozen_N1_2024Q2.csv")))
stopifnot(!file.exists(file.path(od, "informational_N1_2024Q3_2026Q3.csv")))   # scored once

# ---- 1. verify frozen files against the recorded hashes before touching the outcome file ----
sha <- function(p) strsplit(system2("shasum", c("-a", "256", p), stdout = TRUE), " +")[[1L]][1L]
rec <- readLines(file.path(od, "sha256.txt"))
rec <- rec[!startsWith(rec, "#")]
parts <- do.call(rbind, strsplit(rec, "  "))
for (i in seq_len(nrow(parts))) stopifnot(sha(parts[i, 2]) == parts[i, 1])
cat(sprintf("Hash check passed for %d recorded files.\n", nrow(parts)))

# ---- 2. frozen forecasts ----------------------------------------------------------------------
fN1 <- read.csv(file.path(od, "frozen_N1_2024Q2.csv"))
fF <- read.csv(file.path(od, "frozen_F_2024Q2.csv"))
stopifnot(identical(as.character(fN1$Date), as.character(fF$Date)), nrow(fN1) == 9L)

# ---- 3. training file: origin-quarter (2024 Q2) values for repeat-last benchmarks ---------------
train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
stopifnot(tail(train$Date, 1L) == "2024-06-30")
last <- tail(train, 1L)
rl <- c(II = last[["Total interest income"]] / 1e6, IE = last[["Total interest expense"]] / 1e6,
        NIR = last[["Total noninterest income"]] / 1e6, NIE = last[["Total noninterest expense"]] / 1e6)
rl_PPNR <- rl[["II"]] - rl[["IE"]] + rl[["NIR"]] - rl[["NIE"]]
rl_NNI <- rl[["NIR"]] - rl[["NIE"]]

# ---- 4. the 80% cumulative range for N1: calibrated on its own training path errors (same method as
#         research_training_20261122/followup/estimate_error_bands.R; method checked against F's saved range) ----
cells <- read.csv(file.path(od, "cells_N1_F_2017Q3_2024Q2.csv"))
calibrate <- function(x, nominal) {
  n <- length(x); k <- ceiling((n + 1L) * nominal - 1e-10)
  stopifnot(n >= 5L, k <= n)
  sort(abs(x))[k]
}
pathN1 <- tapply(cells$PPNR_N1 - cells$PPNR_A, cells$Origin, sum)
pathF <- tapply(cells$PPNR_F - cells$PPNR_A, cells$Origin, sum)
stopifnot(length(pathN1) == 20L)
hw_F <- calibrate(pathF, .8)
rng_F_saved <- read.csv("research_training_20261122/followup/frozen_forecast_empirical_ranges.csv")
rF <- rng_F_saved[rng_F_saved$Nominal == .8 & rng_F_saved$Type == "Cumulative 9Q", ]
cat(sprintf("Method check: F 80%% cumulative half-width recomputed %.6f; saved range [%.6f, %.6f] implies %.6f\n",
            hw_F, rF$Lower, rF$Upper, (rF$Upper - rF$Lower) / 2))
stopifnot(abs(hw_F - (rF$Upper - rF$Lower) / 2) < 1e-6)
hw_N1 <- calibrate(pathN1, .8)

# ---- 5. the one read of the outcome file (USD thousands), 2024 Q3 - 2026 Q3 only -----------------
outcome_hash <- sha(file.path("data_splits", "test_y9c_outcomes_2024Q3_2026Q3.csv"))
oc <- read.csv("data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv", check.names = FALSE)
oc <- oc[oc$Date %in% fN1$Date, ]
stopifnot(nrow(oc) == 9L, identical(as.character(oc$Date), as.character(fN1$Date)))
A <- data.frame(Date = oc$Date,
                II = oc[["Total interest income"]] / 1e6, IE = oc[["Total interest expense"]] / 1e6,
                NIR = oc[["Total noninterest income"]] / 1e6, NIE = oc[["Total noninterest expense"]] / 1e6)
A$NII <- A$II - A$IE; A$NNI <- A$NIR - A$NIE; A$PPNR <- A$NII + A$NNI
idchk <- max(abs(A$NII - oc[["Net interest income"]] / 1e6), abs(A$PPNR - oc[["PPNR"]] / 1e6))
stopifnot(idchk < 1e-6)
cat(sprintf("Outcome accounting identity checked: max diff %.3g bn\n", idchk))

# ---- 6. N1 frozen path vs actual; repeat-last benchmark -----------------------------------------
N <- data.frame(Date = fN1$Date, II = fN1$II, IE = fN1$IE, NIR = fN1$NIR, NIE = fN1$NIE, NNI = fN1$NNI, PPNR = fN1$PPNR)
N$NII <- N$II - N$IE
N$err_PPNR <- N$PPNR - A$PPNR; N$APE_PPNR <- 100 * abs(N$PPNR / A$PPNR - 1)
RLp <- rl_PPNR; RLn <- rl_NNI
R <- data.frame(RL_PPNR = rep(RLp, 9), RL_NNI = rep(RLn, 9))
R$err_PPNR <- R$RL_PPNR - A$PPNR; R$APE_PPNR <- 100 * abs(R$RL_PPNR / A$PPNR - 1)
per_q <- data.frame(Date = N$Date, Actual_PPNR = A$PPNR, N1_PPNR = N$PPNR, N1_err_PPNR = N$err_PPNR,
                    N1_APE_PPNR = N$APE_PPNR, RL_PPNR = R$RL_PPNR, RL_err_PPNR = R$err_PPNR,
                    Actual_NNI = A$NNI, N1_NNI = N$NNI, N1_err_NNI = N$NNI - A$NNI,
                    RL_err_NNI = RLn - A$NNI,
                    Actual_NII = A$NII, N1_NII = N$NII, N1_err_NII = N$NII - A$NII,
                    stringsAsFactors = FALSE)
per_q$Beats_RL_abs <- abs(per_q$N1_err_PPNR) < abs(per_q$RL_err_PPNR)
write.csv(per_q, file.path(od, "informational_N1_2024Q3_2026Q3.csv"), row.names = FALSE)

mae <- function(e) mean(abs(e)); mape_from <- function(f, a) 100 * mean(abs(f / a - 1))
cat("\n==== INFORMATIONAL — previously used period: N1 (descriptive) ====\n")
cat(sprintf("PPNR  N1 : MAPE %.4f %% | MAE %.4f bn | bias %+.4f bn\n", mape_from(N$PPNR, A$PPNR), mae(N$err_PPNR), mean(N$err_PPNR)))
cat(sprintf("PPNR  RL : MAPE %.4f %% | MAE %.4f bn | bias %+.4f bn\n", mape_from(rep(RLp, 9), A$PPNR), mae(R$err_PPNR), mean(R$err_PPNR)))
cat(sprintf("NNI   N1 : MAE %.4f bn | bias %+.4f bn\n", mae(N$NNI - A$NNI), mean(N$NNI - A$NNI)))
cat(sprintf("NNI   RL : MAE %.4f bn | bias %+.4f bn\n", mae(RLn - A$NNI), mean(RLn - A$NNI)))
cat(sprintf("NII   N1 : MAPE %.4f %% | MAE %.4f bn | bias %+.4f bn\n", mape_from(N$NII, A$NII), mae(N$NII - A$NII), mean(N$NII - A$NII)))
cat(sprintf("II    N1 : MAPE %.4f %% | MAE %.4f bn | bias %+.4f bn\n", mape_from(N$II, A$II), mae(N$II - A$II), mean(N$II - A$II)))
cat(sprintf("IE    N1 : MAPE %.4f %% | MAE %.4f bn | bias %+.4f bn\n", mape_from(N$IE, A$IE), mae(N$IE - A$IE), mean(N$IE - A$IE)))
cat(sprintf("NIR   N1 : MAPE %.4f %% | MAE %.4f bn | bias %+.4f bn\n", mape_from(N$NIR, A$NIR), mae(N$NIR - A$NIR), mean(N$NIR - A$NIR)))
cat(sprintf("NIE   N1 : MAPE %.4f %% | MAE %.4f bn | bias %+.4f bn\n", mape_from(N$NIE, A$NIE), mae(N$NIE - A$NIE), mean(N$NIE - A$NIE)))
cat(sprintf("Cumulative PPNR: N1 forecast %.4f | actual %.4f | error %+.4f bn (%+.2f%% of actual)\n",
            sum(N$PPNR), sum(A$PPNR), sum(N$PPNR) - sum(A$PPNR), 100 * (sum(N$PPNR) - sum(A$PPNR)) / sum(A$PPNR)))
cat(sprintf("Cumulative contributions to PPNR error: NII %+.4f bn | NNI %+.4f bn (sum check %+.4f)\n",
            sum(N$NII) - sum(A$NII), sum(N$NNI) - sum(A$NNI), sum(N$PPNR) - sum(A$PPNR)))
cat(sprintf("Repeat-last cumulative PPNR %.4f bn; RL cumulative error %+.4f bn\n", 9 * RLp, 9 * RLp - sum(A$PPNR)))
cat(sprintf("Quarters with N1 |PPNR error| < repeat-last |error|: %d of 9\n", sum(per_q$Beats_RL_abs)))
lo <- sum(N$PPNR) - hw_N1; hi <- sum(N$PPNR) + hw_N1; act <- sum(A$PPNR)
cat(sprintf("N1 80%% cumulative range (own training calibration, half-width %.4f): [%.4f, %.4f]; actual %.4f inside: %s\n",
            hw_N1, lo, hi, act, act >= lo && act <= hi))
cat(sprintf("Outcome file SHA-256 (recorded, not part of any decision): %s\n", outcome_hash))
writeLines(c(sprintf("outcome_file_sha256: %s", outcome_hash), sprintf("N1_cum_range_halfwidth: %.6f", hw_N1),
             sprintf("F_cum_range_halfwidth_recomputed: %.6f", hw_F)),
           file.path(od, "informational_inputs.txt"))
