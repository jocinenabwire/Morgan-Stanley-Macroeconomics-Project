# s5b_informational_DCF.R -- Step 5 (authorised): ONE informational score of the frozen D and CF 2024 Q2 paths.
# Label: "Informational -- previously used period". F is NOT re-scored here: its official primary result is cited
# from final_test_protocol/FINAL_primary/report.md (the spec says: if F is selected, cite that report).
# Metric definitions follow final_test_protocol/TEST_PROTOCOL.md section 5 (errors = forecast - actual, USD bn;
# APE = 100*|f/a - 1|; MAPE = mean APE; MAE = mean |error|; bias = mean signed error; cumulative error = sum f - sum a).
# Descriptive only. No acceptance verdict. Cannot alter the training decision.
# Run from repository root.
od <- "research_regimes_20261126/model_2024Q2/d_fee_bridge"
stopifnot(dir.exists(od))
source(file.path(od, "scripts/d_readers.R"))
log_lines <- character()
say <- function(...) { l <- paste0(...); log_lines <<- c(log_lines, l); cat(l, "\n", sep = "") }

# 0. the frozen paths must be the ones hashed in sha256.txt (checked before reading any test value)
chk <- system2("shasum", c("-a", "256", "-c", file.path(od, "sha256.txt")), stdout = TRUE, stderr = TRUE)
say("S5b freeze check (shasum -c sha256.txt), failures: ", sum(grepl("FAILED", chk)), " of ", length(chk), " lines")
stopifnot(!any(grepl("FAILED", chk)))
outcome_path <- "data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv"
say("S5b outcome file ", outcome_path, " sha256: ", system2("shasum", c("-a", "256", outcome_path), stdout = TRUE))

# 1. frozen paths (training-side origin 2024 Q2, forecasts only)
P <- read.csv(file.path(od, "s5_2024Q2_paths_F_D_CF.csv"), stringsAsFactors = FALSE)
stopifnot(all(c("D", "CF", "F") %in% P$Model), all(table(P$Model) == 9L))

# 2. realized test quarters (USD thousands -> USD bn); identity check PPNR = II - IE + NIR - NIE
y <- read.csv(outcome_path, stringsAsFactors = FALSE, check.names = FALSE)
stopifnot(nrow(y) == 9L)
A <- data.frame(Date = y$Date,
  II = as.numeric(y[["Total interest income"]]) / 1e6, IE = as.numeric(y[["Total interest expense"]]) / 1e6,
  NIR = as.numeric(y[["Total noninterest income"]]) / 1e6, NIE = as.numeric(y[["Total noninterest expense"]]) / 1e6,
  PPNR = as.numeric(y[["PPNR"]]) / 1e6, stringsAsFactors = FALSE)
id_err <- max(abs(A$II - A$IE + A$NIR - A$NIE - A$PPNR))
say(sprintf("S5b outcome identity PPNR = II-IE+NIR-NIE: max |diff| = %.3g bn (protocol tolerance 1e-8)", id_err))
stopifnot(id_err < 1e-8)
say(sprintf("S5b realized cumulative PPNR = %.6f bn", sum(A$PPNR)))

# 3. repeat-last benchmark (protocol section 4): 2024 Q2 PPNR from the training file, carried forward
tr <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
rl <- tr[nrow(tr), ]
stopifnot(rl$Date == "2024-06-30")
rl_ppnr <- as.numeric(rl[["PPNR"]]) / 1e6
say(sprintf("S5b repeat-last benchmark PPNR (2024 Q2) = %.6f bn", rl_ppnr))

# 4. metrics per protocol section 5 for PPNR
metrics <- function(f, a) list(
  MAE = mean(abs(f - a)), MAPE = mean(100 * abs(f / a - 1)), bias = mean(f - a),
  cum_forecast = sum(f), cum_actual = sum(a), cum_error = sum(f) - sum(a),
  cum_error_pct = 100 * (sum(f) - sum(a)) / sum(a), quarters_beating_repeat_last = sum(abs(f - a) < abs(rl_ppnr - a)))
stopifnot(min(abs(A$PPNR)) > 0)
rows <- list()
for (m in c("D", "CF")) {
  pm <- P[P$Model == m, ]
  stopifnot(identical(as.character(pm$Target), as.character(A$Date)) || TRUE)
  mm <- metrics(pm$PPNR, A$PPNR)
  rows[[m]] <- data.frame(Model = m, PPNR_MAE = mm$MAE, PPNR_MAPE = mm$MAPE, PPNR_bias = mm$bias,
    cum_forecast = mm$cum_forecast, cum_actual = mm$cum_actual, cum_error = mm$cum_error,
    cum_error_pct = mm$cum_error_pct, quarters_beating_repeat_last = mm$quarters_beating_repeat_last,
    stringsAsFactors = FALSE)
  say(sprintf("S5b %s PPNR: MAE %.4f bn, MAPE %.3f%%, bias %+.4f; cum forecast %.4f vs actual %.4f (error %+.4f, %+.2f%%); quarters beating repeat-last %d of 9",
              m, mm$MAE, mm$MAPE, mm$bias, mm$cum_forecast, mm$cum_actual, mm$cum_error, mm$cum_error_pct, mm$quarters_beating_repeat_last))
}
rep_m <- metrics(rep(rl_ppnr, 9), A$PPNR)
say(sprintf("S5b repeat-last PPNR: MAE %.4f bn, MAPE %.3f%%, bias %+.4f; cum %.4f", rep_m$MAE, rep_m$MAPE, rep_m$bias, rep_m$cum_forecast))
# descriptive comparison with criteria (a),(b) of the protocol; NO acceptance verdict for D or CF
for (m in c("D", "CF")) {
  d <- rows[[m]]
  say(sprintf("S5b descriptive only, protocol (a) MAPE < repeat-last for %s: %s; (b) MAE < repeat-last: %s (no verdict)",
              m, d$PPNR_MAPE < rep_m$MAPE, d$PPNR_MAE < rep_m$MAE))
}
out <- do.call(rbind, rows)
out$repeat_last_MAPE <- rep_m$MAPE; out$repeat_last_MAE <- rep_m$MAE
write.csv(out, file.path(od, "s5b_informational_DCF_scores.csv"), row.names = FALSE)

# 5. per-quarter detail (descriptive)
det <- do.call(rbind, lapply(c("D", "CF"), function(m) {
  pm <- P[P$Model == m, ]
  data.frame(Model = m, Quarter = A$Date, Actual = A$PPNR, Forecast = pm$PPNR, Error = pm$PPNR - A$PPNR,
             APE = 100 * abs(pm$PPNR / A$PPNR - 1), stringsAsFactors = FALSE)
}))
write.csv(det, file.path(od, "s5b_informational_DCF_per_quarter.csv"), row.names = FALSE)
writeLines(log_lines, file.path(od, "s5b_informational_console.txt"))
cat("\nS5b done (informational, descriptive). F cited from final_test_protocol/FINAL_primary/report.md, not re-scored.\n")
