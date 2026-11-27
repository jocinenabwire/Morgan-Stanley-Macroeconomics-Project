# run_k_test.R -- SPEC_V2 comparison of frozen model F (cost weight 0.25) with
# candidate K (cost weight 1.00) on the 20 training origins 2017 Q2 .. 2022 Q1.
# Writes only NEW files into k_test/. Does not read any 2024 Q3+ outcome.
# Run from the repository root:
#   Rscript research_regimes_20261126/model_2024Q2/k_test/run_k_test.R

od <- "research_regimes_20261126/model_2024Q2/k_test"
stopifnot(dir.exists(od))
stopifnot(!file.exists(file.path(od, "decision.md")))   # run once; decision written after reading output

# ---- frozen F code path (unchanged files) ----------------------------------
source("research_training_20261122/followup/origin_model.R")       # defines precompute, train, bank, comp, ...
source("research_training_20261122/followup/alfred_control_inputs.R")  # defines quarterly_controls()

log_lines <- character()
say <- function(...) {
  line <- paste0(...)
  log_lines <<- c(log_lines, line)
  cat(line, "\n", sep = "")
}
write_log <- function() writeLines(log_lines, file.path(od, "reproduction_checks.txt"))

# ---- 0. spec hash ------------------------------------------------------------
spec_path <- "research_regimes_20261126/model_2024Q2/SPEC_V2.md"
spec_line <- system2("shasum", c("-a", "256", spec_path), stdout = TRUE)
say("SPEC_V2.md sha256: ", spec_line)
stopifnot(startsWith(spec_line, "9d7e9de3f7e91a925b75b46076f2fcc98c9e00a31179148a7fc38209c1fa8f0e"))

# ---- 1. K = F with the cost weight as a parameter -----------------------------
# The only edit to the frozen function text: the 0.25 cost weight becomes an argument.
# Every other line is copied verbatim from origin_model.R.
src <- readLines("research_training_20261122/followup/origin_model.R")
start <- grep("^precompute <- function", src)
stopifnot(length(start) == 1L)
fn <- src[start:length(src)]
old_sig <- "                       origin_controls = NULL, future_term_path = NULL) {"
old_nie <- "  nie <- .75 * compact + .25 * cost_forecast"
stopifnot(sum(fn == old_sig) == 1L, sum(fn == old_nie) == 1L)
fn[fn == old_sig] <- sub("future_term_path = NULL) {", "future_term_path = NULL, cost_weight = .25) {",
                         old_sig, fixed = TRUE)
fn[fn == old_nie] <- "  nie <- (1 - cost_weight) * compact + cost_weight * cost_forecast"
fn[1] <- sub("^precompute <- function", "precompute_w <- function", fn[1])
eval(parse(text = fn), envir = globalenv())

run_w <- function(o, w) precompute_w(o, date[o + 1:9], origin_controls = quarterly_controls(o), cost_weight = w)

# ---- 2. reproduction of F --------------------------------------------------------
ident <- sapply(c(34L, 53L), function(o) {
  a <- precompute(o, date[o + 1:9], origin_controls = quarterly_controls(o))$Forecast
  b <- precompute_w(o, date[o + 1:9], origin_controls = quarterly_controls(o), cost_weight = .25)$Forecast
  identical(a, b)
})
tg24 <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L
a62 <- precompute(62L, tg24, origin_controls = quarterly_controls(62L))$Forecast
b62 <- precompute_w(62L, tg24, origin_controls = quarterly_controls(62L), cost_weight = .25)$Forecast
say("R1 precompute_w(cost_weight=.25) identical to original precompute at origins 34, 53: ", all(ident))
say("R1 identical at origin 62 (2024 Q2 targets): ", identical(a62, b62))
stopifnot(all(ident), identical(a62, b62))

origins <- 34:53
cells <- do.call(rbind, lapply(origins, function(o) {
  fF <- run_w(o, .25)
  fK <- run_w(o, 1)
  pf <- fF$Forecast
  pk <- fK$Forecast
  stopifnot(identical(pf$II, pk$II), identical(pf$IE, pk$IE), identical(pf$NIR, pk$NIR),
            identical(fF$Compensation_share, fK$Compensation_share),
            identical(fF$Inflation_factor, fK$Inflation_factor))
  h <- 1:9
  t <- o + h
  data.frame(Origin = q[o], Target = q[t], Lead = h, Target_year = substr(q[t], 1L, 4L),
             II = pf$II, IE = pf$IE, NIR = pf$NIR,
             NIE_F = pf$NIE, NIE_K = pk$NIE,
             PPNR_F = pf$II - pf$IE + pf$NIR - pf$NIE, PPNR_K = pk$II - pk$IE + pk$NIR - pk$NIE,
             II_A = bank$II[t], IE_A = bank$IE[t], NIR_A = bank$NIR[t], NIE_A = bank$NIE[t],
             PPNR_A = train$PPNR[t] / 1e6, C_A = comp[t],
             Share = fF$Compensation_share, Inflation_factor = fF$Inflation_factor,
             stringsAsFactors = FALSE)
}))
stopifnot(nrow(cells) == 180L)

# Compare with the saved "As-of credit and labor" rows (training freeze, Checkpoint 13 controls).
ref <- read.csv("research_training_20261122/followup/alfred_control_forecasts.csv")
ref <- ref[ref$Model == "As-of credit and labor", ]
m1 <- merge(cells, ref, by = c("Origin", "Target", "Lead"))
stopifnot(nrow(m1) == 180L)
say("R2 saved As-of credit and labor cells found: ", nrow(m1), " of 180 (must be 180)")
d_nir <- max(abs(m1$NIR.x - m1$NIR.y))
d_ppnr <- max(abs(m1$PPNR_F - m1$PPNR))
d_act_ppnr <- max(abs(m1$PPNR_A - m1$PPNR_actual))
d_act_nir <- max(abs(m1$NIR_A - m1$NIR_actual))
say(sprintf("R2 max |NIR_F - saved NIR| over 180 cells = %.3g bn", d_nir))
say(sprintf("R2 max |PPNR_F - saved PPNR| over 180 cells = %.3g bn", d_ppnr))
say(sprintf("R2 max |actual PPNR - saved PPNR_actual| = %.3g bn; max |actual NIR - saved| = %.3g bn", d_act_ppnr, d_act_nir))
stopifnot(d_nir < 1e-8, d_ppnr < 1e-8, d_act_ppnr < 1e-8, d_act_nir < 1e-8)

# Nine 2024 Q2 component forecasts from the "GDP, credit and labor vintages" freeze.
freeze <- read.csv("research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv")
freeze <- freeze[freeze$Model == "GDP, credit and labor vintages", ]
stopifnot(nrow(freeze) == 9L, identical(as.character(freeze$Date), as.character(b62$Date)))
d62 <- sapply(c("II", "IE", "NIR", "NIE"), function(v) max(abs(b62[[v]] - freeze[[v]])))
say(sprintf("R3 2024 Q2 nine-quarter component forecasts vs freeze: max |diff| II=%.3g IE=%.3g NIR=%.3g NIE=%.3g bn",
            d62[1], d62[2], d62[3], d62[4]))
stopifnot(all(d62 < 1e-8))
say(sprintf("R3 cumulative 9Q PPNR reproduced = %.10f bn (freeze file total 30.2324526978073)",
            sum(b62$II - b62$IE + b62$NIR - b62$NIE)))

# Training identity in the outcome file.
id_err <- max(abs(bank$II - bank$IE + bank$NIR - bank$NIE - train$PPNR / 1e6))
say(sprintf("R4 training outcome identity PPNR = II - IE + NIR - NIE: max |diff| = %.3g bn", id_err))
stopifnot(id_err < 1e-9)

# ---- 3. K checks -------------------------------------------------------------
# 3a. Compensation series C (BHCK4135): units, sign, and C / NIE range over the 62 observed quarters.
say(sprintf("U1 C (BHCK4135, bn per quarter): min %.4f, max %.4f, all finite: %s",
            min(comp), max(comp), all(is.finite(comp))))
say(sprintf("U1 C / NIE over 62 quarters: min %.3f, max %.3f (expected inside (0,1))",
            min(comp / bank$NIE), max(comp / bank$NIE)))
stopifnot(all(is.finite(comp)), all(comp > 0), all(comp / bank$NIE < 1))
# 3b. Revenue denominator R = NIR + II - IE positive in every observed quarter.
R_all <- bank$NIR + bank$II - bank$IE
say(sprintf("U2 historical revenue denominator R = NIR+II-IE: min %.4f bn over 62 quarters (must be > 0)", min(R_all)))
stopifnot(all(R_all > 0))
# 3c. Independent recomputation of the share s(o,h) from the SPEC_V2 text.
pct_all <- comp / R_all
share_ind <- function(o, tq) {
  known <- seq_len(o)
  p <- pct_all[known]
  rec <- tail(which(substr(q[known], 6L, 7L) == substr(tq, 6L, 7L)), 4L)
  0.7 * median(tail(p, 12L)) + 0.3 * median(p[rec])
}
share_diff <- max(abs(cells$Share - unlist(lapply(origins, function(o) vapply(q[o + 1:9], function(tq) share_ind(o, tq), 0.0)))))
say(sprintf("U3 share s(o,h) independent recomputation: max |diff| = %.3g", share_diff))
stopifnot(share_diff < 1e-12)
# 3d. Independent K formula: NIE_K = s*(NIR_F+II_F-IE_F) + mean(last 4 (NIE-C)) * inflation factor.
nie_k_ind <- unlist(lapply(origins, function(o) {
  other_o <- mean(tail((bank$NIE - comp)[seq_len(o)], 4L))
  fF <- run_w(o, .25)
  pf <- fF$Forecast
  vapply(seq_len(9), function(h) {
    share_ind(o, q[o + h]) * (pf$NIR[h] + pf$II[h] - pf$IE[h]) + other_o * fF$Inflation_factor[h]
  }, 0.0)
}))
k_diff <- max(abs(cells$NIE_K - nie_k_ind))
say(sprintf("U4 NIE_K vs independent SPEC_V2 formula: max |diff| = %.3g bn", k_diff))
stopifnot(k_diff < 1e-10)
# 3e. K uses the same F paths for II, IE, NIR (checked inside the loop) and forms PPNR after NIE.
say("U5 II, IE, NIR identical between F and K for all cells (checked in the loop, identical())")
# 3f. Finiteness and sign.
fin <- all(is.finite(as.matrix(cells[, c("II", "IE", "NIR", "NIE_F", "NIE_K", "PPNR_F", "PPNR_K")])))
say(sprintf("U6 all K and F outputs finite: %s; min NIE_K = %.4f bn; min NIE_F = %.4f bn", fin, min(cells$NIE_K), min(cells$NIE_F)))
stopifnot(fin, min(cells$NIE_K) > 0)
# 3g. Actuals nonzero for MAPE.
say(sprintf("U7 actual PPNR nonzero: min |PPNR_A| = %.4f bn (must be > 0); 180 pairs: %s", min(abs(cells$PPNR_A)), nrow(cells) == 180L))
stopifnot(min(abs(cells$PPNR_A)) > 0)

# ---- 4. Origin-observable regime labels (REGIMES.md section 1, origin side only) -------
short_r <- short
P <- m[["Dow Jones Total Stock Market Index (Level)"]]
lab <- do.call(rbind, lapply(origins, function(o) {
  d4 <- short_r[o] - short_r[o - 4L]
  r4 <- P[o] / P[o - 4L] - 1
  g4 <- assets[o] / assets[o - 4L] - 1
  stopifnot(is.finite(d4), is.finite(r4), is.finite(g4))
  data.frame(Origin = q[o],
             d4_pp = d4, RATE_O = if (d4 > .5) "rising" else if (d4 < -.5) "falling" else "little change",
             R4 = r4, EQ_O = if (r4 > .10) "bull" else if (r4 < -.05) "bear" else "neutral",
             g4 = g4, BS_O = if (g4 >= .10) "fast expansion" else if (g4 >= 0) "moderate" else "contracting",
             stringsAsFactors = FALSE)
}))
cells <- merge(cells, lab[c("Origin", "RATE_O", "EQ_O", "BS_O")], by = "Origin", sort = FALSE)
cells <- cells[order(match(cells$Origin, q), cells$Lead), ]
rownames(cells) <- NULL

# ---- 5. Scores --------------------------------------------------------------
mae <- function(f, a) mean(abs(f - a))
mape <- function(f, a) 100 * mean(abs(f / a - 1))
bias <- function(f, a) mean(f - a)

summ <- function(d, s, label) {
  nie <- d[[paste0("NIE_", s)]]
  pp <- d[[paste0("PPNR_", s)]]
  data.frame(Model = label, Cells = nrow(d), Origins = length(unique(d$Origin)),
             PPNR_MAE = mae(pp, d$PPNR_A), PPNR_MAPE = mape(pp, d$PPNR_A), PPNR_bias = bias(pp, d$PPNR_A),
             NIE_MAE = mae(nie, d$NIE_A), NIE_bias = bias(nie, d$NIE_A),
             NIR_MAE = mae(d$NIR, d$NIR_A), NIR_bias = bias(d$NIR, d$NIR_A),
             II_MAE = mae(d$II, d$II_A), II_bias = bias(d$II, d$II_A),
             IE_MAE = mae(d$IE, d$IE_A), IE_bias = bias(d$IE, d$IE_A),
             NII_MAE = mae(d$II - d$IE, d$II_A - d$IE_A), NII_bias = bias(d$II - d$IE, d$II_A - d$IE_A),
             stringsAsFactors = FALSE)
}
sF <- summ(cells, "F", "F (cost weight 0.25)")
sK <- summ(cells, "K", "K (cost weight 1.00)")
diffrow <- sK
num <- setdiff(names(sK), c("Model", "Cells", "Origins"))
diffrow[num] <- sK[num] - sF[num]
diffrow$Model <- "Paired difference K minus F"
pooled <- rbind(sF, sK, diffrow)
write.csv(pooled, file.path(od, "scores_pooled.csv"), row.names = FALSE)

# Cumulative NIE by origin (SPEC_V2 Sol 7) and origin-level scores.
by_origin <- do.call(rbind, lapply(split(cells, factor(cells$Origin, levels = q[origins])), function(d) {
  eF <- sum(d$NIE_F - d$NIE_A)
  eK <- sum(d$NIE_K - d$NIE_A)
  data.frame(Origin = d$Origin[1], Target_window = paste(d$Target[1], d$Target[9], sep = " to "),
             F_PPNR_MAE = mae(d$PPNR_F, d$PPNR_A), K_PPNR_MAE = mae(d$PPNR_K, d$PPNR_A),
             F_PPNR_MAPE = mape(d$PPNR_F, d$PPNR_A), K_PPNR_MAPE = mape(d$PPNR_K, d$PPNR_A),
             K_MAE_below_F = mae(d$PPNR_K, d$PPNR_A) < mae(d$PPNR_F, d$PPNR_A),
             K_MAPE_below_F = mape(d$PPNR_K, d$PPNR_A) < mape(d$PPNR_F, d$PPNR_A),
             F_cum9_NIE_error = eF, K_cum9_NIE_error = eK,
             mean_share_model = mean(d$Share),
             mean_realised_comp_ratio = mean(d$C_A / (d$NIR_A + d$II_A - d$IE_A)),
             RATE_O = d$RATE_O[1], EQ_O = d$EQ_O[1], BS_O = d$BS_O[1],
             stringsAsFactors = FALSE)
}))
write.csv(by_origin, file.path(od, "scores_by_origin.csv"), row.names = FALSE)

# Lead splits.
groups <- c(as.list(1:9), list("1-4", "5-9", "1-9"))
by_lead <- do.call(rbind, lapply(groups, function(g) {
  d <- if (is.character(g) && g == "1-4") cells[cells$Lead <= 4, ] else
       if (is.character(g) && g == "5-9") cells[cells$Lead >= 5, ] else
       if (is.character(g) && g == "1-9") cells else cells[cells$Lead == g, ]
  data.frame(Group = if (is.character(g)) paste("Leads", g) else paste("Lead", g), Cells = nrow(d),
             F_PPNR_MAE = mae(d$PPNR_F, d$PPNR_A), K_PPNR_MAE = mae(d$PPNR_K, d$PPNR_A),
             Diff_PPNR_MAE = mae(d$PPNR_K, d$PPNR_A) - mae(d$PPNR_F, d$PPNR_A),
             F_PPNR_MAPE = mape(d$PPNR_F, d$PPNR_A), K_PPNR_MAPE = mape(d$PPNR_K, d$PPNR_A),
             Diff_PPNR_MAPE = mape(d$PPNR_K, d$PPNR_A) - mape(d$PPNR_F, d$PPNR_A),
             F_PPNR_bias = bias(d$PPNR_F, d$PPNR_A), K_PPNR_bias = bias(d$PPNR_K, d$PPNR_A),
             F_NIE_MAE = mae(d$NIE_F, d$NIE_A), K_NIE_MAE = mae(d$NIE_K, d$NIE_A),
             F_NIE_bias = bias(d$NIE_F, d$NIE_A), K_NIE_bias = bias(d$NIE_K, d$NIE_A),
             stringsAsFactors = FALSE)
}))
write.csv(by_lead, file.path(od, "scores_by_lead.csv"), row.names = FALSE)

# Leave-one-target-year-out (no refit; same predictions).
years <- sort(unique(cells$Target_year))
loyo <- do.call(rbind, lapply(c(years, "none"), function(y) {
  d <- if (y == "none") cells else cells[cells$Target_year != y, ]
  data.frame(Omitted_target_year = y, Cells = nrow(d),
             F_PPNR_MAE = mae(d$PPNR_F, d$PPNR_A), K_PPNR_MAE = mae(d$PPNR_K, d$PPNR_A),
             Diff_PPNR_MAE = mae(d$PPNR_K, d$PPNR_A) - mae(d$PPNR_F, d$PPNR_A),
             F_PPNR_MAPE = mape(d$PPNR_F, d$PPNR_A), K_PPNR_MAPE = mape(d$PPNR_K, d$PPNR_A),
             Diff_PPNR_MAPE = mape(d$PPNR_K, d$PPNR_A) - mape(d$PPNR_F, d$PPNR_A),
             stringsAsFactors = FALSE)
}))
loyo$Diff_MAE_strictly_negative <- loyo$Diff_PPNR_MAE < 0
write.csv(loyo, file.path(od, "leave_one_year_out.csv"), row.names = FALSE)

# Regime rows (origin-observable only; descriptive, no votes).
reg <- do.call(rbind, lapply(c("RATE_O", "EQ_O", "BS_O"), function(ax) {
  do.call(rbind, lapply(unique(by_origin[[ax]]), function(lv) {
    org <- by_origin$Origin[by_origin[[ax]] == lv]
    d <- cells[cells$Origin %in% org, ]
    bo <- by_origin[by_origin$Origin %in% org, ]
    data.frame(Axis = ax, Level = lv, Origins = length(org), Origin_list = paste(org, collapse = ";"),
               Origin_wins_MAE_K_below_F = sum(bo$K_MAE_below_F),
               Origin_wins_MAPE_K_below_F = sum(bo$K_MAPE_below_F),
               Cells = nrow(d),
               F_PPNR_MAE = mae(d$PPNR_F, d$PPNR_A), K_PPNR_MAE = mae(d$PPNR_K, d$PPNR_A),
               Diff_PPNR_MAE = mae(d$PPNR_K, d$PPNR_A) - mae(d$PPNR_F, d$PPNR_A),
               stringsAsFactors = FALSE)
  }))
}))
write.csv(reg, file.path(od, "regime_descriptive.csv"), row.names = FALSE)

cell_out <- cells
write.csv(cell_out, file.path(od, "cells_F_K_2017Q3_2024Q2.csv"), row.names = FALSE)

# Cutoff inputs by origin (what the saved files record).
cut <- do.call(rbind, lapply(origins, function(o) {
  s <- spf[spf$Origin == q[o], ]
  g <- gdp[gdp$Vintage == q[o], ]
  a <- vintages[vintages$Vintage_date == format(date[o], "%Y-%m-%d"), ]
  data.frame(Origin = q[o], Y9C_ReportDate = raw$ReportDate[o], Y9C_RetrievedOn = raw$RetrievedOn[o],
             Y9C_SourceURL = raw$SourceURL[o], Y9C_first_public_date = "unverified",
             BHCK4135_bn = raw$BHCK4135[o] / 1e6, II_bn = bank$II[o], IE_bn = bank$IE[o],
             NIR_bn = bank$NIR[o], NIE_bn = bank$NIE[o],
             ALFRED_vintage_date = format(date[o], "%Y-%m-%d"), ALFRED_rows_at_vintage = nrow(a),
             ALFRED_series_at_vintage = length(unique(a$Series)),
             GDP_vintage = q[o], GDP_latest_quarter_in_vintage = tail(g$Quarter, 1L),
             SPF_released = paste(s$Released, collapse = ";"), SPF_rows = nrow(s),
             stringsAsFactors = FALSE)
}))
write.csv(cut, file.path(od, "cutoff_inputs_by_origin.csv"), row.names = FALSE)

write_log()

# ---- 6. Console summary ------------------------------------------------------
cat("\n==== POOLED (180 cells) ====\n"); print(pooled, digits = 8, row.names = FALSE)
cat("\n==== LOYO ====\n"); print(loyo, digits = 6, row.names = FALSE)
cat("\n==== LEADS ====\n"); print(by_lead, digits = 5, row.names = FALSE)
cat("\n==== REGIMES ====\n"); print(reg, digits = 5, row.names = FALSE)
cat(sprintf("\nMean |cum 9Q NIE error| over origins: F = %.6f bn, K = %.6f bn\n",
            mean(abs(by_origin$F_cum9_NIE_error)), mean(abs(by_origin$K_cum9_NIE_error))))
cat(sprintf("Origin wins (PPNR MAE, K below F): %d of 20; (PPNR MAPE): %d of 20\n",
            sum(by_origin$K_MAE_below_F), sum(by_origin$K_MAPE_below_F)))

# ---- 7. Decision rule (SPEC_V2 Sol 6), applied mechanically -----------------------
rule_a <- sK$PPNR_MAE < sF$PPNR_MAE
rule_b <- sK$PPNR_MAPE < sF$PPNR_MAPE
rule_c <- all(loyo$Diff_PPNR_MAE[loyo$Omitted_target_year != "none"] < 0)
selected <- if (rule_a && rule_b && rule_c) "K" else "F"
cat(sprintf("\nRULE a) pooled PPNR MAE K<F: %s  (K %.12f vs F %.12f)\n", rule_a, sK$PPNR_MAE, sF$PPNR_MAE))
cat(sprintf("RULE b) pooled PPNR MAPE K<F: %s  (K %.10f vs F %.10f)\n", rule_b, sK$PPNR_MAPE, sF$PPNR_MAPE))
cat(sprintf("RULE c) LOYO MAE diff K-F < 0 for every omitted year: %s\n", rule_c))
cat(sprintf("SELECTED (rule applied mechanically): %s\n", selected))
writeLines(c(sprintf("rule_a_mae_K_lt_F: %s", rule_a), sprintf("rule_b_mape_K_lt_F: %s", rule_b),
             sprintf("rule_c_loyo_all_negative: %s", rule_c), sprintf("selected: %s", selected)),
           file.path(od, "rule_result.txt"))
