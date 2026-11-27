# INFORMATIONAL ONLY - test period already spent (PREREGISTRATION.md section 8).
# Runs the pre-registered best-by-rule spec once from origin 2024 Q2 and scores 2024 Q3 - 2026 Q3.
source("/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/hamilton_gap_direct/direct_lib.R")

stopifnot(file.exists(file.path(dout, "TRAINING_VERDICT.md")))   # verdict must be written first
rule <- read.csv(file.path(dout, "direct_rule_check.csv"), stringsAsFactors = FALSE)
X <- rule$value[rule$rule == "X_best_by_rule"]
stopifnot(X %in% c("G1", "G4"))
cat("Best-by-rule spec from training:", X, "\n")

o <- 62L
stopifnot(q[o] == "2024 Q2")
td <- seq(as.Date("2024-10-01"), by = "quarter", length.out = horizon) - 1L
test <- read.csv(file.path(proj_dir, "data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv"), check.names = FALSE)
stopifnot(nrow(test) == horizon, identical(quarter(test$Date), all_labels[match(q[o], all_labels) + 1:9]))
t_nir <- test[["Total noninterest income"]] / 1e6
t_ppnr <- test[["PPNR"]] / 1e6
t_identity <- test[["Total interest income"]] / 1e6 - test[["Total interest expense"]] / 1e6 + t_nir -
  test[["Total noninterest expense"]] / 1e6
stopifnot(max(abs(t_identity - t_ppnr)) < 1e-6)

G <- gap_series(o)$G
g_ta <- ta_trend(o)
frozen <- precompute(o, td, origin_controls = quarterly_controls(o))

# Validation: frozen F's test forecasts match the saved file (as in the previous informational run).
saved <- read.csv(file.path(proj_dir, "research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv"))
saved <- saved[saved$Model == "GDP, credit and labor vintages", ]
cat(sprintf("Max |NIR_F - saved| = %.3g ; max |II_F - saved| = %.3g\n",
            max(abs(frozen$Forecast$NIR - saved$NIR)), max(abs(frozen$Forecast$II - saved$II))))
stopifnot(max(abs(frozen$Forecast$NIR - saved$NIR)) < 1e-8)

rh_X <- vapply(seq_len(horizon), function(h) direct_fit(o, h, ratio[["R_NIR"]], G, X)$yhat, 0.0)
rh_S0 <- vapply(seq_len(horizon), function(h) direct_fit(o, h, ratio[["R_NIR"]], G, "S0")$yhat, 0.0)
cand <- list(X_primary = rh_X / 100 * TA[o],
             X_secondary = rh_X / 100 * TA[o] * (1 + g_ta / 2) ^ seq_len(horizon),
             S0_primary = rh_S0 / 100 * TA[o],
             F_slot_frozen = frozen$Forecast$NIR,
             repeat_last = rep(NIR[o], horizon))

rows <- list()
for (nm in names(cand)) {
  f <- cand[[nm]]
  pf <- ppnr_candidate(frozen, f)
  rows[[nm]] <- data.frame(label = "INFORMATIONAL - test period already spent", model = nm,
                           lead = seq_len(horizon), quarter = all_labels[match(q[o], all_labels) + seq_len(horizon)],
                           NIR_forecast = f, NIR_actual = t_nir, NIR_abs_err = abs(f - t_nir),
                           PPNR_forecast = pf, PPNR_actual = t_ppnr, PPNR_abs_err = abs(pf - t_ppnr),
                           PPNR_pct_err = 100 * abs(pf - t_ppnr) / abs(t_ppnr), stringsAsFactors = FALSE)
}
long <- do.call(rbind, rows)
summ <- do.call(rbind, lapply(split(long, long$model), function(d) data.frame(
  label = "INFORMATIONAL - test period already spent", model = d$model[1], lead = "1-9",
  quarter = "2024 Q3-2026 Q3", NIR_forecast = sum(d$NIR_forecast), NIR_actual = sum(d$NIR_actual),
  NIR_abs_err = mean(d$NIR_abs_err), PPNR_forecast = sum(d$PPNR_forecast), PPNR_actual = sum(d$PPNR_actual),
  PPNR_abs_err = mean(d$PPNR_abs_err), PPNR_pct_err = mean(d$PPNR_pct_err), stringsAsFactors = FALSE)))
summ$row_type <- "summary_sum_or_MAE_MAPE"
long$row_type <- "quarter"
out <- rbind(long, summ)
write.csv(out, file.path(dout, "direct_informational_test.csv"), row.names = FALSE)

cat("\nINFORMATIONAL - test period already spent. X =", X, "\n")
print(summ[, c("model", "NIR_forecast", "NIR_actual", "NIR_abs_err", "PPNR_forecast", "PPNR_actual", "PPNR_abs_err", "PPNR_pct_err")],
      row.names = FALSE, digits = 4)
cat("\nPer-quarter NIR forecasts:\n")
print(reshape(long[, c("model", "quarter", "NIR_forecast")], idvar = "quarter", timevar = "model", direction = "wide"),
      row.names = FALSE, digits = 4)
