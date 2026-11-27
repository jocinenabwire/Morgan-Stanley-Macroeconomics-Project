# run_nni_test.R -- N1 (direct NNI with F's driver set) vs frozen model F, 20 training origins.
# Training-period only: origins 34..53 (2017 Q2 .. 2022 Q1), targets to 2024 Q2. Does NOT read the 2024 Q3+ outcome file.
# Writes only NEW files into nni_direct_test/. Run once, from the repository root:
#   Rscript research_regimes_20261126/model_2024Q2/nni_direct_test/scripts/run_nni_test.R

od <- "research_regimes_20261126/model_2024Q2/nni_direct_test"
stopifnot(dir.exists(od), file.exists(file.path(od, "PREREGISTRATION.md")))
stopifnot(!file.exists(file.path(od, "decision.md")))   # run once; decision written after reading output

# ---- frozen F code path (unchanged files) ----------------------------------------
source("research_training_20261122/followup/origin_model.R")        # precompute, bank, q, gdp, equity, ...
source("research_training_20261122/followup/alfred_control_inputs.R")  # quarterly_controls()
source(file.path(od, "scripts/nni_n1_functions.R"))                 # N1 call (income = NNI)

log_lines <- character()
say <- function(...) {
  line <- paste0(...)
  log_lines <<- c(log_lines, line)
  cat(line, "\n", sep = "")
}
write_log <- function() writeLines(log_lines, file.path(od, "reproduction_checks.txt"))

# ---- 0. hashes of the pre-registration and parent spec ------------------------------
spec_line <- system2("shasum", c("-a", "256", "research_regimes_20261126/model_2024Q2/SPEC_V2.md"), stdout = TRUE)
say("SPEC_V2.md sha256: ", spec_line)
stopifnot(startsWith(spec_line, "9d7e9de3f7e91a925b75b46076f2fcc98c9e00a31179148a7fc38209c1fa8f0e"))
prereg_line <- system2("shasum", c("-a", "256", file.path(od, "PREREGISTRATION.md")), stdout = TRUE)
say("PREREGISTRATION.md sha256 (before any N1 result): ", prereg_line)

# ---- 1. reproduction of F (must pass before N1 is scored) ---------------------------
origins <- 34:53
tg24 <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L
# R1c: F's NIR call reproduces F's NIR bitwise at origins 34, 53, 62 (same function as N1, income = NIR)
r1c <- sapply(c(34L, 53L, 62L), function(o) {
  pf <- precompute(o, if (o == 62L) tg24 else date[o + 1:9], origin_controls = quarterly_controls(o))
  nir_F_call <- nir_call_F(o)$Forecasts[["GDP gap average"]]
  max(abs(nir_F_call - pf$Forecast$NIR))
})
say(sprintf("R1c max |NIR from income=NIR call - precompute NIR| at origins 34, 53, 62: %.3g %.3g %.3g bn",
            r1c[1], r1c[2], r1c[3]))
stopifnot(all(r1c < 1e-12))

cells <- do.call(rbind, lapply(origins, function(o) {
  tg <- date[o + 1:9]
  f <- precompute(o, tg, origin_controls = quarterly_controls(o))
  pf <- f$Forecast
  n1 <- n1_nni_forecast(o)$fc
  stopifnot(length(n1) == 9L, all(is.finite(n1)))
  t <- o + 1:9
  data.frame(Origin = q[o], Target = q[t], Lead = 1:9, Target_year = substr(q[t], 1L, 4L),
             II_F = pf$II, IE_F = pf$IE, NIR_F = pf$NIR, NIE_F = pf$NIE,
             NNI_F_implied = pf$NIR - pf$NIE, NNI_N1 = n1, NIE_N1 = pf$NIR - n1,
             PPNR_F = pf$II - pf$IE + pf$NIR - pf$NIE, PPNR_N1 = pf$II - pf$IE + n1,
             II_A = bank$II[t], IE_A = bank$IE[t], NIR_A = bank$NIR[t], NIE_A = bank$NIE[t],
             NNI_A = NNI_hist[t], PPNR_A = train$PPNR[t] / 1e6,
             stringsAsFactors = FALSE)
}))
stopifnot(nrow(cells) == 180L)

# R2: 180 saved "As-of credit and labor" NIR and PPNR cells (Checkpoint 13)
ref <- read.csv("research_training_20261122/followup/alfred_control_forecasts.csv")
ref <- ref[ref$Model == "As-of credit and labor", ]
m1 <- merge(cells, ref, by = c("Origin", "Target", "Lead"))
stopifnot(nrow(m1) == 180L)
d_nir <- max(abs(m1$NIR_F - m1$NIR)); d_ppnr <- max(abs(m1$PPNR_F - m1$PPNR))
say(sprintf("R2 saved As-of credit and labor cells found: %d of 180", nrow(m1)))
say(sprintf("R2 max |NIR_F - saved NIR| over 180 cells = %.3g bn; max |PPNR_F - saved PPNR| = %.3g bn", d_nir, d_ppnr))
stopifnot(d_nir < 1e-8, d_ppnr < 1e-8)

# R3: nine 2024 Q2 component forecasts from the "GDP, credit and labor vintages" freeze
b62 <- precompute(62L, tg24, origin_controls = quarterly_controls(62L))$Forecast
freeze <- read.csv("research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv")
freeze <- freeze[freeze$Model == "GDP, credit and labor vintages", ]
stopifnot(nrow(freeze) == 9L, identical(as.character(freeze$Date), as.character(b62$Date)))
d62 <- sapply(c("II", "IE", "NIR", "NIE"), function(v) max(abs(b62[[v]] - freeze[[v]])))
say(sprintf("R3 2024 Q2 nine-quarter component forecasts vs freeze: max |diff| II=%.3g IE=%.3g NIR=%.3g NIE=%.3g bn",
            d62[1], d62[2], d62[3], d62[4]))
stopifnot(all(d62 < 1e-8))
say(sprintf("R3 cumulative 9Q PPNR reproduced = %.10f bn (freeze file total 30.2324526978073)",
            sum(b62$II - b62$IE + b62$NIR - b62$NIE)))

# R4: training identity
id_err <- max(abs(cells$II_A - cells$IE_A + cells$NIR_A - cells$NIE_A - cells$PPNR_A))
say(sprintf("R4 training identity PPNR = II - IE + NIR - NIE on the 180 actual cells: max |diff| = %.3g bn", id_err))
stopifnot(id_err < 1e-9)

# R5: N1 accounting identity and NII unchanged
acc <- max(abs(cells$PPNR_N1 - (cells$II_F - cells$IE_F + cells$NNI_N1)))
acc2 <- max(abs(cells$PPNR_N1 - (cells$II_F - cells$IE_F + cells$NIR_F - cells$NIE_N1)))
say(sprintf("R5 N1 identity: PPNR_N1 = NII_F + NNI_N1 (max diff %.3g); = II_F - IE_F + NIR_F - NIE_N1 (max diff %.3g)", acc, acc2))
stopifnot(acc < 1e-12, acc2 < 1e-12)

# U-checks: finiteness, positive actuals, NNI history sanity (no N1 result used)
say(sprintf("U1 actual PPNR nonzero: min |PPNR_A| = %.4f bn (must be > 0); 180 pairs", min(abs(cells$PPNR_A))))
stopifnot(min(abs(cells$PPNR_A)) > 0)
fin <- all(is.finite(as.matrix(cells[, c("NNI_N1", "NIE_N1", "PPNR_N1", "PPNR_F", "NNI_F_implied")])))
say(sprintf("U2 all N1 and F outputs finite: %s", fin)); stopifnot(fin)
say(sprintf("U3 NNI history (bn/qtr, 62 quarters): min %.4f, max %.4f", min(NNI_hist), max(NNI_hist)))

# ---- 2. scores ------------------------------------------------------------------
mae <- function(f, a) mean(abs(f - a))
mape <- function(f, a) 100 * mean(abs(f / a - 1))
bias <- function(f, a) mean(f - a)

pooled_row <- function(model, pp, nni, nni_a, nie, nie_a, label) {
  data.frame(Model = label, Cells = nrow(cells), Origins = length(unique(cells$Origin)),
             PPNR_MAE = mae(pp, cells$PPNR_A), PPNR_MAPE = mape(pp, cells$PPNR_A), PPNR_bias = bias(pp, cells$PPNR_A),
             NNI_MAE = mae(nni, nni_a), NNI_bias = bias(nni, nni_a),
             NIE_MAE = mae(nie, cells$NIE_A), NIE_bias = bias(nie, cells$NIE_A),
             stringsAsFactors = FALSE)
}
sF <- pooled_row("F (GDP, credit and labor vintages)", cells$PPNR_F, cells$NNI_F_implied, cells$NNI_A,
                 cells$NIE_F, cells$NIE_A, "F")
sN <- pooled_row("N1 (direct NNI, F driver set)", cells$PPNR_N1, cells$NNI_N1, cells$NNI_A,
                 cells$NIE_N1, cells$NIE_A, "N1")
dif <- sN; num <- setdiff(names(sN), c("Model", "Cells", "Origins")); dif[num] <- sN[num] - sF[num]
dif$Model <- "Paired difference N1 minus F"
pooled <- rbind(sF, sN, dif)
write.csv(pooled, file.path(od, "scores_pooled.csv"), row.names = FALSE)

say(sprintf("F-implied NNI (NIR_F - NIE_F) MAE over 180 cells: %.6f bn (RESULTS.md descriptive value: 0.654)",
            sF$NNI_MAE))

by_origin <- do.call(rbind, lapply(split(cells, factor(cells$Origin, levels = q[origins])), function(d) {
  data.frame(Origin = d$Origin[1], Target_window = paste(d$Target[1], d$Target[9], sep = " to "),
             F_PPNR_MAE = mae(d$PPNR_F, d$PPNR_A), N1_PPNR_MAE = mae(d$PPNR_N1, d$PPNR_A),
             F_PPNR_MAPE = mape(d$PPNR_F, d$PPNR_A), N1_PPNR_MAPE = mape(d$PPNR_N1, d$PPNR_A),
             N1_MAE_below_F = mae(d$PPNR_N1, d$PPNR_A) < mae(d$PPNR_F, d$PPNR_A),
             N1_MAPE_below_F = mape(d$PPNR_N1, d$PPNR_A) < mape(d$PPNR_F, d$PPNR_A),
             F_cum9_NNI_error = sum(d$NNI_F_implied - d$NNI_A), N1_cum9_NNI_error = sum(d$NNI_N1 - d$NNI_A),
             F_NNI_MAE = mae(d$NNI_F_implied, d$NNI_A), N1_NNI_MAE = mae(d$NNI_N1, d$NNI_A),
             stringsAsFactors = FALSE)
}))

# Origin-observable regime labels (REGIMES.md section 1, origin side only; same formulas as k_test/run_k_test.R).
P <- m[["Dow Jones Total Stock Market Index (Level)"]]
lab <- do.call(rbind, lapply(origins, function(o) {
  d4 <- short[o] - short[o - 4L]; r4 <- P[o] / P[o - 4L] - 1; g4 <- assets[o] / assets[o - 4L] - 1
  stopifnot(is.finite(d4), is.finite(r4), is.finite(g4))
  data.frame(Origin = q[o],
             RATE_O = if (d4 > .5) "rising" else if (d4 < -.5) "falling" else "little change",
             EQ_O = if (r4 > .10) "bull" else if (r4 < -.05) "bear" else "neutral",
             BS_O = if (g4 >= .10) "fast expansion" else if (g4 >= 0) "moderate" else "contracting",
             stringsAsFactors = FALSE)
}))
by_origin <- merge(by_origin, lab, by = "Origin", sort = FALSE)
by_origin <- by_origin[order(match(by_origin$Origin, q)), ]
write.csv(by_origin, file.path(od, "scores_by_origin.csv"), row.names = FALSE)

groups <- c(as.list(1:9), list("1-4", "5-9", "1-9"))
by_lead <- do.call(rbind, lapply(groups, function(g) {
  d <- if (identical(g, "1-4")) cells[cells$Lead <= 4, ] else if (identical(g, "5-9")) cells[cells$Lead >= 5, ] else
       if (identical(g, "1-9")) cells else cells[cells$Lead == g, ]
  data.frame(Group = if (is.character(g)) paste("Leads", g) else paste("Lead", g), Cells = nrow(d),
             F_PPNR_MAE = mae(d$PPNR_F, d$PPNR_A), N1_PPNR_MAE = mae(d$PPNR_N1, d$PPNR_A),
             Diff_PPNR_MAE = mae(d$PPNR_N1, d$PPNR_A) - mae(d$PPNR_F, d$PPNR_A),
             F_PPNR_MAPE = mape(d$PPNR_F, d$PPNR_A), N1_PPNR_MAPE = mape(d$PPNR_N1, d$PPNR_A),
             Diff_PPNR_MAPE = mape(d$PPNR_N1, d$PPNR_A) - mape(d$PPNR_F, d$PPNR_A),
             F_NNI_MAE = mae(d$NNI_F_implied, d$NNI_A), N1_NNI_MAE = mae(d$NNI_N1, d$NNI_A),
             F_NNI_bias = bias(d$NNI_F_implied, d$NNI_A), N1_NNI_bias = bias(d$NNI_N1, d$NNI_A),
             stringsAsFactors = FALSE)
}))
write.csv(by_lead, file.path(od, "scores_by_lead.csv"), row.names = FALSE)

years <- sort(unique(cells$Target_year))
loyo <- do.call(rbind, lapply(c(years, "none"), function(y) {
  d <- if (y == "none") cells else cells[cells$Target_year != y, ]
  data.frame(Omitted_target_year = y, Cells = nrow(d),
             F_PPNR_MAE = mae(d$PPNR_F, d$PPNR_A), N1_PPNR_MAE = mae(d$PPNR_N1, d$PPNR_A),
             Diff_PPNR_MAE = mae(d$PPNR_N1, d$PPNR_A) - mae(d$PPNR_F, d$PPNR_A),
             F_PPNR_MAPE = mape(d$PPNR_F, d$PPNR_A), N1_PPNR_MAPE = mape(d$PPNR_N1, d$PPNR_A),
             Diff_PPNR_MAPE = mape(d$PPNR_N1, d$PPNR_A) - mape(d$PPNR_F, d$PPNR_A),
             stringsAsFactors = FALSE)
}))
loyo$Diff_MAE_strictly_negative <- loyo$Diff_PPNR_MAE < 0
write.csv(loyo, file.path(od, "leave_one_year_out.csv"), row.names = FALSE)

reg <- do.call(rbind, lapply(c("RATE_O", "EQ_O", "BS_O"), function(ax) {
  do.call(rbind, lapply(unique(by_origin[[ax]]), function(lv) {
    org <- by_origin$Origin[by_origin[[ax]] == lv]
    d <- cells[cells$Origin %in% org, ]
    bo <- by_origin[by_origin$Origin %in% org, ]
    data.frame(Axis = ax, Level = lv, Origins = length(org), Origin_list = paste(org, collapse = ";"),
               Origin_wins_MAE_N1_below_F = sum(bo$N1_MAE_below_F),
               Origin_wins_MAPE_N1_below_F = sum(bo$N1_MAPE_below_F),
               Cells = nrow(d), F_PPNR_MAE = mae(d$PPNR_F, d$PPNR_A), N1_PPNR_MAE = mae(d$PPNR_N1, d$PPNR_A),
               Diff_PPNR_MAE = mae(d$PPNR_N1, d$PPNR_A) - mae(d$PPNR_F, d$PPNR_A),
               F_NNI_MAE = mae(d$NNI_F_implied, d$NNI_A), N1_NNI_MAE = mae(d$NNI_N1, d$NNI_A),
               stringsAsFactors = FALSE)
  }))
}))
write.csv(reg, file.path(od, "regime_descriptive.csv"), row.names = FALSE)
write.csv(cells, file.path(od, "cells_N1_F_2017Q3_2024Q2.csv"), row.names = FALSE)
write_log()

# ---- 3. Decision rule (PREREGISTRATION section 5), applied mechanically ----------------
rule_a <- sN$PPNR_MAE < sF$PPNR_MAE
rule_b <- sN$PPNR_MAPE < sF$PPNR_MAPE
rule_c <- all(loyo$Diff_PPNR_MAE[loyo$Omitted_target_year != "none"] < 0)
selected <- if (rule_a && rule_b && rule_c) "N1" else "F"
cat(sprintf("\nF unrounded: PPNR MAE %.15f, MAPE %.13f\n", sF$PPNR_MAE, sF$PPNR_MAPE))
cat(sprintf("RULE a) pooled PPNR MAE N1<F: %s  (N1 %.12f vs F %.12f)\n", rule_a, sN$PPNR_MAE, sF$PPNR_MAE))
cat(sprintf("RULE b) pooled PPNR MAPE N1<F: %s  (N1 %.10f vs F %.10f)\n", rule_b, sN$PPNR_MAPE, sF$PPNR_MAPE))
cat(sprintf("RULE c) LOYO MAE diff N1-F < 0 for every omitted year: %s\n", rule_c))
cat(sprintf("SELECTED (rule applied mechanically): %s\n", selected))
writeLines(c(sprintf("rule_a_mae_N1_lt_F: %s", rule_a), sprintf("rule_b_mape_N1_lt_F: %s", rule_b),
             sprintf("rule_c_loyo_all_negative: %s", rule_c), sprintf("selected: %s", selected)),
           file.path(od, "rule_result.txt"))

cat("\n==== POOLED ====\n"); print(pooled, digits = 10, row.names = FALSE)
cat("\n==== LOYO ====\n"); print(loyo, digits = 6, row.names = FALSE)
cat("\n==== LEADS ====\n"); print(by_lead, digits = 5, row.names = FALSE)
cat("\n==== REGIMES ====\n"); print(reg, digits = 5, row.names = FALSE)
cat(sprintf("\nMean |cum 9Q NNI error| over origins: F-implied = %.6f bn, N1 = %.6f bn\n",
            mean(abs(by_origin$F_cum9_NNI_error)), mean(abs(by_origin$N1_cum9_NNI_error))))
cat(sprintf("Origin wins (PPNR MAE, N1 below F): %d of 20; (PPNR MAPE): %d of 20\n",
            sum(by_origin$N1_MAE_below_F), sum(by_origin$N1_MAPE_below_F)))
cat(sprintf("Diagnostic only: N1 GDP-term coefficients (2%% gap, Hamilton) at origin 53: %s\n",
            paste(round(n1_nni_forecast(53L)$GDP_weight, 4), collapse = ", ")))
