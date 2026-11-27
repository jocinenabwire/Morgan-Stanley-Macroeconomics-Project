# s2_reproduce_F.R -- Step 2 of SPEC_D_FINAL.md (section 2): reproduce F (Checkpoint 13) before any D result.
# Procedure and code pattern: research_regimes_20261126/model_2024Q2/k_test/run_k_test.R (R1-R3) and
# nni_direct_test/scripts/nni_n1_functions.R (R1c). Frozen files are NOT edited; the precompute copy only
# changes the return statement (verified below).
# Run from repository root: Rscript research_regimes_20261126/model_2024Q2/d_fee_bridge/scripts/s2_reproduce_F.R
od <- "research_regimes_20261126/model_2024Q2/d_fee_bridge"
stopifnot(dir.exists(od))
log_lines <- character()
say <- function(...) { l <- paste0(...); log_lines <<- c(log_lines, l); cat(l, "\n", sep = "") }
write_log <- function() writeLines(log_lines, file.path(od, "s2_reproduction_checks.txt"))

source("research_training_20261122/followup/origin_model.R")        # precompute, bank, train, comp, gdp, spf, ...
source("research_training_20261122/followup/alfred_control_inputs.R") # quarterly_controls(), vintages
say("S2 origin_model.R and alfred_control_inputs.R sourced from frozen paths (unedited)")

# ---- 0. precompute copy: identical body, only the return statement extended ----------------------
src <- readLines("research_training_20261122/followup/origin_model.R")
start <- grep("^precompute <- function", src); stopifnot(length(start) == 1L)
fn <- src[start:length(src)]
old_ret <- c("  list(Forecast = data.frame(Date = target_dates, II = ii, IE = ie, NIR = nir, NIE = nie),",
             "       Rate = rate, GDP_weight = rev$GDP_weight, Compensation_share = share,",
             "       Inflation_factor = inflation_factor)")
idx <- which(fn == old_ret[1L]); stopifnot(length(idx) == 1L, identical(fn[idx:(idx + 2L)], old_ret))
new_ret <- c("  list(Forecast = data.frame(Date = target_dates, II = ii, IE = ie, NIR = nir, NIE = nie),",
             "       Rate = rate, GDP_weight = rev$GDP_weight, Compensation_share = share,",
             "       Inflation_factor = inflation_factor, compact = compact, n = n, other = other)")
fn2 <- c(fn[seq_len(idx - 1L)], new_ret, fn[(idx + 3L):length(fn)])
fn2[1L] <- sub("^precompute <- function", "precompute_D <- function", fn2[1L])
# the only changed lines are the return block (diff check)
changed <- which(c(fn, rep(NA, length(fn2) - length(fn))) != c(fn2, rep(NA, length(fn) - length(fn2))))
say("S2 precompute_D copy: lines differing from frozen precompute = ", paste(changed, collapse = ","),
    " (return block only: lines ", idx, "-", idx + 2L, ", plus renamed header line 1)")
stopifnot(all(changed %in% c(1L, idx:(idx + 2L))))
eval(parse(text = fn2), envir = globalenv())

vintage_for <- function(o) {
  v <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
  stopifnot(nrow(v) >= 120L, tail(v$Quarter, 1L) == q[o - 1L])
  v
}
# 2024 Q2 origin (index 62): the nine forecast dates are the target-date labels used by F's frozen freeze file
# (run_k_test.R tg24). Only forecast labels are used; no outcome is read.
tg24 <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L

# ---- R1: copy equals original; R1c: NIR call equals F's NIR inside precompute ------------------------
for (o in c(34L, 53L)) {
  a <- precompute(o, date[o + 1:9], origin_controls = quarterly_controls(o))
  b <- precompute_D(o, date[o + 1:9], origin_controls = quarterly_controls(o))
  stopifnot(identical(a$Forecast, b$Forecast), identical(a$Compensation_share, b$Compensation_share))
}
a62 <- precompute(62L, tg24, origin_controls = quarterly_controls(62L))
b62 <- precompute_D(62L, tg24, origin_controls = quarterly_controls(62L))
say("R1 precompute_D Forecast identical to precompute at origins 34, 53 and 62 (2024 Q2): ",
    identical(a62$Forecast, b62$Forecast))
stopifnot(identical(a62$Forecast, b62$Forecast))
r1c <- sapply(c(34L, 53L, 62L), function(o) {
  known <- seq_len(o)
  rv <- forecast_nir_from_gdp(bank$NIR[known], equity[known], quarterly_controls(o), q[known], vintage_for(o),
                              window = 32L, future_equity_return = rep(0, 9L), nonnegative_gdp = FALSE, control_shifts = NULL)
  max(abs(unname(rv$Forecasts[["GDP gap average"]]) - (if (o == 62L) a62$Forecast$NIR else precompute(o, date[o + 1:9], origin_controls = quarterly_controls(o))$Forecast$NIR)))
})
say(sprintf("R1c max |NIR from income=NIR call - precompute NIR| at origins 34, 53, 62: %.3g %.3g %.3g bn", r1c[1], r1c[2], r1c[3]))
stopifnot(all(r1c < 1e-12))

# ---- 1. F's 180 cells over origins 34..53, nine leads (run_k_test.R pattern) -----------------------
origins <- 34:53
cells <- do.call(rbind, lapply(origins, function(o) {
  fF <- precompute_D(o, date[o + 1:9], origin_controls = quarterly_controls(o))
  pf <- fF$Forecast
  h <- 1:9; t <- o + h
  data.frame(Origin = q[o], Origin_index = o, Target = q[t], Target_index = t, Lead = h,
             Target_year = substr(q[t], 1L, 4L),
             II = pf$II, IE = pf$IE, NIR = pf$NIR, NIE = pf$NIE,
             PPNR_F = pf$II - pf$IE + pf$NIR - pf$NIE,
             II_A = bank$II[t], IE_A = bank$IE[t], NIR_A = bank$NIR[t], NIE_A = bank$NIE[t],
             PPNR_A = train$PPNR[t] / 1e6, C_A = comp[t],
             Share = fF$Compensation_share, Inflation_factor = fF$Inflation_factor,
             compact = fF$compact, n_NII = fF$n, other = fF$other,
             stringsAsFactors = FALSE)
}))
stopifnot(nrow(cells) == 180L)
say("S2 F cells built: ", nrow(cells), " (20 origins x 9 leads)")

# ---- R2: 180 saved 'As-of credit and labor' cells (run_k_test.R R2) -----------------------------
ref <- read.csv("research_training_20261122/followup/alfred_control_forecasts.csv")
ref <- ref[ref$Model == "As-of credit and labor", ]
m1 <- merge(cells, ref, by = c("Origin", "Lead"), suffixes = c("", "_saved"))
m1 <- m1[m1$Target == m1$Target_saved, ]
stopifnot(nrow(m1) == 180L)
d_nir   <- max(abs(m1$NIR - m1$NIR_saved))
d_ppnr  <- max(abs(m1$PPNR_F - m1$PPNR))
d_act_p <- max(abs(m1$PPNR_A - m1$PPNR_actual))
d_act_n <- max(abs(m1$NIR_A - m1$NIR_actual))
say(sprintf("R2 saved As-of credit and labor cells matched: %d of 180 (must be 180)", nrow(m1)))
say(sprintf("R2 max |NIR_F - saved NIR| over 180 cells = %.3g bn", d_nir))
say(sprintf("R2 max |PPNR_F - saved PPNR| over 180 cells = %.3g bn", d_ppnr))
say(sprintf("R2 max |actual PPNR - saved PPNR_actual| = %.3g bn; max |actual NIR - saved NIR_actual| = %.3g bn", d_act_p, d_act_n))
stopifnot(d_nir < 1e-8, d_ppnr < 1e-8, d_act_p < 1e-8, d_act_n < 1e-8)

# ---- R3: nine 2024 Q2 component forecasts from the 'GDP, credit and labor vintages' freeze -------
freeze <- read.csv("research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv")
freeze <- freeze[freeze$Model == "GDP, credit and labor vintages", ]
stopifnot(nrow(freeze) == 9L, identical(as.character(freeze$Date), as.character(b62$Forecast$Date)))
d62 <- sapply(c("II", "IE", "NIR", "NIE"), function(v) max(abs(b62$Forecast[[v]] - freeze[[v]])))
say(sprintf("R3 2024 Q2 nine-quarter components vs freeze: max |diff| II=%.3g IE=%.3g NIR=%.3g NIE=%.3g bn",
            d62[1], d62[2], d62[3], d62[4]))
stopifnot(all(d62 < 1e-8))
say(sprintf("R3 cumulative 9Q PPNR reproduced = %.10f bn (freeze-file total 30.2324526978073)",
            sum(b62$Forecast$II - b62$Forecast$IE + b62$Forecast$NIR - b62$Forecast$NIE)))

# ---- R4: training identity PPNR = II - IE + NIR - NIE in the outcome file ------------------------
id_err <- max(abs(bank$II - bank$IE + bank$NIR - bank$NIE - train$PPNR / 1e6))
say(sprintf("R4 training outcome identity: max |diff| = %.3g bn", id_err))
stopifnot(id_err < 1e-9)

# ---- F pooled scores vs the stated unrounded references (SPEC_D_FINAL section 11) ---------------
mae  <- function(f, a) mean(abs(f - a))
mape <- function(f, a) 100 * mean(abs(f / a - 1))
F_MAE  <- mae(cells$PPNR_F, cells$PPNR_A)
F_MAPE <- mape(cells$PPNR_F, cells$PPNR_A)
say(sprintf("F pooled reproduced: PPNR MAE = %.15f bn (ref 0.690385708155218); PPNR MAPE = %.13f %% (ref 19.1557144742054)",
            F_MAE, F_MAPE))
stopifnot(abs(F_MAE - 0.690385708155218) < 1e-9, abs(F_MAPE - 19.1557144742054) < 1e-9)
stopifnot(min(abs(cells$PPNR_A)) > 0)

# ---- Save F's frozen objects for step 3 (training origins) and the 2024 Q2 origin (step 5 freeze) -----
write.csv(cells, file.path(od, "s2_F_cells_180.csv"), row.names = FALSE)
obj62 <- data.frame(Origin = "2024 Q2", Lead = 1:9, Target = as.character(tg24), II = b62$Forecast$II, IE = b62$Forecast$IE,
                    NIR = b62$Forecast$NIR, NIE = b62$Forecast$NIE, compact = b62$compact, n_NII = b62$n,
                    other = b62$other, Share = b62$Compensation_share, Inflation_factor = b62$Inflation_factor,
                    stringsAsFactors = FALSE)
write.csv(obj62, file.path(od, "s2_F_forecast_2024Q2.csv"), row.names = FALSE)
say("S2 saved s2_F_cells_180.csv and s2_F_forecast_2024Q2.csv (2024 Q2 origin path, forecast only)")
say("S2 REPRODUCTION GATE PASSED: R1, R1c, R2 (180 cells), R3 (9 components), R4, F pooled reference")
write_log()
cat("\nS2 done.\n")
