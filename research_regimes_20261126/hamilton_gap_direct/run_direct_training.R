# TRAINING ONLY: origins 2017 Q2 - 2022 Q1 (PREREGISTRATION.md sections 1-9).
source("/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/hamilton_gap_direct/direct_lib.R")

specs_d <- c("S0", "G1", "G4")
tgts <- names(ratio)

# ---- Validation V4/V5 (structure, no results) ----------------------------------------
resid_id <- max(abs(bank$II - bank$IE + bank$NIR - bank$NIE - train$PPNR / 1e6))
cat(sprintf("V4 PPNR identity in training file, max residual: %.3g bn\n", resid_id))
stopifnot(resid_id < 1e-6)
v5 <- max(abs(vapply(tgts, function(tg) max(abs(ratio[[tg]] * TA / 100 - line_bn[[tg]])), 0.0)))
cat(sprintf("V5 ratio construction, max |R*TA/100 - X|: %.3g bn\n", v5))
stopifnot(v5 < 1e-9)

# ---- Main loop ---------------------------------------------------------------------------
out <- list(); fitlog <- list(); v1 <- list()
saved <- read.csv(file.path(proj_dir, "research_regimes_20261126/hamilton_gap/forecasts_training_long.csv"))
saved_F <- saved[saved$target == "T1_NIR_USD" & saved$spec == "F_slot", ]

for (o in origins) {
  td <- date[o + seq_len(horizon)]
  ctrl <- quarterly_controls(o)
  frozen <- precompute(o, td, origin_controls = ctrl)
  G <- gap_series(o)$G
  g_ta <- ta_trend(o)
  t_idx <- o + seq_len(horizon)
  ppnr_act <- train$PPNR[t_idx] / 1e6

  # V1: F NIR and PPNR match the saved training forecasts for this origin.
  sF <- saved_F[saved_F$origin_index == o, ]
  stopifnot(nrow(sF) == horizon, identical(sF$lead, seq_len(horizon)))
  v1[[as.character(o)]] <- data.frame(origin = q[o],
    nir = max(abs(frozen$Forecast$NIR - sF$forecast)),
    ppnr = max(abs(ppnr_candidate(frozen, frozen$Forecast$NIR) - sF$ppnr_forecast)))

  # Direct ratio forecasts, one fit per lead, target and spec.
  rh <- list()
  for (tg in tgts) for (sp in specs_d) rh[[paste(tg, sp)]] <- numeric(horizon)
  for (h in seq_len(horizon)) for (tg in tgts) for (sp in specs_d) {
    f <- direct_fit(o, h, ratio[[tg]], G, sp)
    rh[[paste(tg, sp)]][h] <- f$yhat
    fitlog[[length(fitlog) + 1L]] <- data.frame(origin_index = o, lead = h, target = tg, spec = sp,
                                                n_pairs = f$n, tmin = f$tmin, tmax = f$tmax)
  }

  mk <- function(tg, sp, conv, dol, rat = rep(NA_real_, horizon), ra = rep(NA_real_, horizon),
                 ppnr = rep(NA_real_, horizon)) {
    act_d <- line_bn[[tg]][t_idx]
    data.frame(origin_index = o, origin = q[o], lead = seq_len(horizon), target = tg, spec = sp, conv = conv,
               dollar_hat = dol, dollar_act = act_d, dollar_abs_err = abs(dol - act_d),
               ratio_hat = rat, ratio_act = ra, ratio_abs_err_bp = 100 * abs(rat - ra),
               ppnr_hat = ppnr, ppnr_act = ppnr_act, ppnr_abs_err = abs(ppnr - ppnr_act),
               ppnr_pct_err = 100 * abs(ppnr - ppnr_act) / abs(ppnr_act), stringsAsFactors = FALSE)
  }
  for (sp in specs_d) for (tg in tgts) {
    r_h <- rh[[paste(tg, sp)]]
    r_a <- ratio[[tg]][t_idx]
    dP <- r_h / 100 * TA[o]                                   # primary: assets held at origin
    dS <- r_h / 100 * TA[o] * (1 + g_ta / 2) ^ seq_len(horizon)  # secondary: half trend
    pP <- if (tg == "R_NIR") ppnr_candidate(frozen, dP) else NULL
    pS <- if (tg == "R_NIR") ppnr_candidate(frozen, dS) else NULL
    out[[length(out) + 1L]] <- mk(tg, sp, "P", dP, r_h, r_a, if (is.null(pP)) rep(NA_real_, horizon) else pP)
    out[[length(out) + 1L]] <- mk(tg, sp, "S", dS, r_h, r_a, if (is.null(pS)) rep(NA_real_, horizon) else pS)
  }
  # Benchmarks: frozen F NIR slot and repeat-last NIR (no conversion step, conv = "none").
  out[[length(out) + 1L]] <- mk("R_NIR", "F_slot", "none", frozen$Forecast$NIR,
                                ppnr = ppnr_candidate(frozen, frozen$Forecast$NIR))
  out[[length(out) + 1L]] <- mk("R_NIR", "repeat_last", "none", rep(NIR[o], horizon),
                                ppnr = ppnr_candidate(frozen, rep(NIR[o], horizon)))
}

long <- do.call(rbind, out)
fits <- do.call(rbind, fitlog)
v1 <- do.call(rbind, v1)
write.csv(long, file.path(dout, "direct_forecasts_training_long.csv"), row.names = FALSE)
write.csv(fits, file.path(dout, "direct_fit_log_training.csv"), row.names = FALSE)

cat(sprintf("\nV1 F replication vs saved training file (20 origins): max |NIR diff| = %.3g bn, max |PPNR diff| = %.3g bn\n",
            max(v1$nir), max(v1$ppnr)))
stopifnot(max(v1$nir) < 1e-8, max(v1$ppnr) < 1e-8)
cat(sprintf("V3 pairs per fit: min n = %d, max n = %d; max(target index - origin) = %d (must be 0)\n",
            min(fits$n_pairs), max(fits$n_pairs), max(fits$tmax - fits$origin_index)))
stopifnot(all(fits$tmax <= fits$origin_index), min(fits$n_pairs) >= min_pairs)

# ---- Scoring -------------------------------------------------------------------------------
prim <- c("P", "none"); seco <- c("S", "none")
origin_mean <- function(tg, sp, conv, leads, metric, oset = NULL) {
  d <- long[long$target == tg & long$spec == sp & long$conv %in% conv & long$lead %in% leads, ]
  if (!is.null(oset)) d <- d[d$origin_index %in% oset, ]
  a <- aggregate(d[[metric]], by = list(origin_index = d$origin_index), FUN = mean)
  names(a)[2] <- "value"
  a
}
paired <- function(tg, sp, base, leads, metric, conv_sp = prim, conv_base = prim, oset = NULL) {
  a <- origin_mean(tg, sp, conv_sp, leads, metric, oset)
  b <- origin_mean(tg, base, conv_base, leads, metric, oset)
  m <- merge(a, b, by = "origin_index", suffixes = c("_c", "_b"))
  d <- m$value_c - m$value_b
  set.seed(seed)
  bs <- replicate(2000L, mean(sample(d, replace = TRUE)))
  data.frame(target = tg, spec = sp, base = base, n_origins = nrow(m),
             cand = mean(m$value_c), base_value = mean(m$value_b), diff = mean(d),
             origins_improved = sum(d < 0), origins_worse = sum(d > 0),
             boot_lo = unname(quantile(bs, .025)), boot_hi = unname(quantile(bs, .975)),
             stringsAsFactors = FALSE)
}
lead_groups <- list("1-4" = 1:4, "5-9" = 5:9, "1-9" = 1:9)

score_rows <- list()
add <- function(lbl, row) { score_rows[[length(score_rows) + 1L]] <<- cbind(data.frame(lbl, stringsAsFactors = FALSE), row) }
for (lg in names(lead_groups)) {
  for (sp in c("G1", "G4", "S0")) {
    add(data.frame(lead_group = lg, metric = "NIR_dollar_primary", conv = "P"), paired("R_NIR", sp, "F_slot", lead_groups[[lg]], "dollar_abs_err", prim, prim))
    add(data.frame(lead_group = lg, metric = "NIR_dollar_secondary", conv = "S"), paired("R_NIR", sp, "F_slot", lead_groups[[lg]], "dollar_abs_err", seco, "none"))
    add(data.frame(lead_group = lg, metric = "PPNR_MAE_primary", conv = "P"), paired("R_NIR", sp, "F_slot", lead_groups[[lg]], "ppnr_abs_err", prim, "none"))
    add(data.frame(lead_group = lg, metric = "PPNR_MAPE_primary", conv = "P"), paired("R_NIR", sp, "F_slot", lead_groups[[lg]], "ppnr_pct_err", prim, "none"))
  }
  for (sp in c("G1", "G4")) {
    add(data.frame(lead_group = lg, metric = "NIR_dollar_primary_vs_S0", conv = "P"), paired("R_NIR", sp, "S0", lead_groups[[lg]], "dollar_abs_err", prim, prim))
  }
  add(data.frame(lead_group = lg, metric = "NIR_dollar_repeat_last_vs_F", conv = "none"), paired("R_NIR", "repeat_last", "F_slot", lead_groups[[lg]], "dollar_abs_err", "none", "none"))
  for (tg in c("R_A220", "R_C888", "R_C886")) for (sp in c("G1", "G4")) {
    add(data.frame(lead_group = lg, metric = paste0(tg, "_dollar_primary_vs_S0"), conv = "P"), paired(tg, sp, "S0", lead_groups[[lg]], "dollar_abs_err", prim, prim))
    add(data.frame(lead_group = lg, metric = paste0(tg, "_ratio_bp_vs_S0"), conv = "ratio"), paired(tg, sp, "S0", lead_groups[[lg]], "ratio_abs_err_bp", "P", "P"))
  }
}
scores <- do.call(rbind, score_rows)
write.csv(scores, file.path(dout, "direct_scores_training.csv"), row.names = FALSE)

# Per-lead NIR MAE, primary and F.
perlead <- do.call(rbind, lapply(1:9, function(h) {
  get <- function(sp, conv) mean(long$dollar_abs_err[long$target == "R_NIR" & long$spec == sp & long$conv %in% conv & long$lead == h])
  data.frame(lead = h, F_slot = get("F_slot", "none"), S0 = get("S0", "P"), G1 = get("G1", "P"), G4 = get("G4", "P"),
             repeat_last = get("repeat_last", "none"))
}))
write.csv(perlead, file.path(dout, "direct_nir_mae_by_lead_training.csv"), row.names = FALSE)

# ---- Best-by-rule spec X (primary, all leads) ---------------------------------------------
mae_all <- function(sp, conv = prim) mean(long$dollar_abs_err[long$target == "R_NIR" & long$spec == sp & long$conv %in% conv])
mae_X <- c(G1 = mae_all("G1"), G4 = mae_all("G4"))
X <- if (mae_X[["G1"]] <= mae_X[["G4"]]) "G1" else "G4"
F_mae <- mae_all("F_slot", "none")
F_ppnr <- mean(long$ppnr_abs_err[long$spec == "F_slot"])
X_mae <- mae_all(X)
X_ppnr <- mean(long$ppnr_abs_err[long$target == "R_NIR" & long$spec == X & long$conv == "P"])
X_paired <- paired("R_NIR", X, "F_slot", 1:9, "dollar_abs_err", prim, "none")
X_ppnr_paired <- paired("R_NIR", X, "F_slot", 1:9, "ppnr_abs_err", prim, "none")

# ---- Regimes (origin-defined, reused from the previous test's regime file) ----------------------
reg <- read.csv(file.path(proj_dir, "research_regimes_20261126/hamilton_gap/regime_variables_by_origin.csv"))
reg$rate <- ifelse(reg$rate_change_pp > .5, "rising", ifelse(reg$rate_change_pp < -.5, "falling", "stable"))
reg$equity <- ifelse(reg$equity_ret_pct >= 0, "equity_up", "equity_down")
reg$cycle <- paste0("gap_", reg$gap_lag1_sign)
stopifnot(identical(reg$origin_index, origins))
reg_types <- list(rate = "rate", equity = "equity", cycle = "cycle")
reg_rows <- list()
for (rt in names(reg_types)) for (grp in sort(unique(reg[[reg_types[[rt]]]]))) {
  oset <- reg$origin_index[reg[[reg_types[[rt]]]] == grp]
  for (sp in unique(c(X, "G1", "G4", "S0"))) {
    sp_row <- paired("R_NIR", sp, "F_slot", 1:9, "dollar_abs_err", prim, "none", oset)
    reg_rows[[length(reg_rows) + 1L]] <- cbind(data.frame(regime_type = rt, regime = grp, eligible_n4 = length(oset) >= 4L,
                                                          spec = sp, stringsAsFactors = FALSE), sp_row[, -(1:2)])
  }
}
reg_scores <- do.call(rbind, reg_rows)
write.csv(reg_scores, file.path(dout, "direct_scores_by_regime_training.csv"), row.names = FALSE)

# ---- Decision rule (PREREGISTRATION 7.6): D1-D4 for X ----------------------------------------------
rg <- reg_scores[reg_scores$spec == X & reg_scores$eligible_n4, ]
groups_gain <- sum(rg$diff < 0)
rule <- data.frame(
  rule = c("X_best_by_rule", "D1_X_NIR_MAE_below_1.178_literal", "D1_X_NIR_MAE_below_F_exact_1.1785",
           "D2_origins_better_than_F_ge_11", "D3_X_PPNR_MAE_below_0.690_literal", "D3_X_PPNR_MAE_below_F_exact_0.690386",
           "D4_regime_groups_gain_ge_2", "F_NIR_MAE", "F_PPNR_MAE", "X_NIR_MAE_primary", "X_PPNR_MAE_primary",
           "X_vs_F_NIR_origins_improved", "D4_detail"),
  value = c(X, round(X_mae, 6), round(X_mae, 6), X_paired$origins_improved, round(X_ppnr, 6), round(X_ppnr, 6),
            groups_gain, round(F_mae, 6), round(F_ppnr, 6), round(X_mae, 6), round(X_ppnr, 6),
            X_paired$origins_improved,
            paste0(rg$regime_type, "=", rg$regime, " diff=", round(rg$diff, 3), collapse = "; ")),
  pass = c(NA, X_mae < 1.178, X_mae < 1.1785, X_paired$origins_improved >= 11, X_ppnr < 0.690, X_ppnr < 0.690386,
           groups_gain >= 2, NA, NA, NA, NA, NA, NA),
  stringsAsFactors = FALSE)
write.csv(rule, file.path(dout, "direct_rule_check.csv"), row.names = FALSE)

cat("\nNIR dollar MAE, all 20 origins, leads 1-9 (primary = assets at origin):\n")
print(round(c(F_slot = F_mae, repeat_last = mae_all("repeat_last", "none"), S0 = mae_all("S0"),
              G1 = mae_X[["G1"]], G4 = mae_X[["G4"]]), 4))
cat("\nSecondary (trend assets), all-lead NIR MAE: S0 =", round(mae_all("S0", seco), 4),
    " G1 =", round(mae_all("G1", seco), 4), " G4 =", round(mae_all("G4", seco), 4), "\n")
cat("\nNIR MAE by lead (primary; F and repeat-last use no conversion):\n"); print(round(perlead, 4), row.names = FALSE)
cat("\nScores (primary NIR, paired vs F; lead 1-9):\n")
print(scores[scores$metric %in% c("NIR_dollar_primary", "PPNR_MAE_primary", "NIR_dollar_secondary") & scores$lead_group == "1-9",
             c("metric", "spec", "cand", "base_value", "diff", "origins_improved", "origins_worse", "boot_lo", "boot_hi")],
      row.names = FALSE, digits = 4)
cat("\nLine-item ratio and dollar scores (1-9, vs S0):\n")
print(scores[grepl("_vs_S0|_bp_", scores$metric) & scores$lead_group == "1-9",
             c("metric", "spec", "cand", "base_value", "diff", "origins_improved", "origins_worse")], row.names = FALSE, digits = 4)
cat("\nRegimes (primary NIR dollar MAE vs F, leads 1-9):\n")
print(reg_scores[, c("regime_type", "regime", "eligible_n4", "spec", "n_origins", "cand", "base_value", "diff", "origins_improved", "origins_worse")],
      row.names = FALSE, digits = 4)
cat("\nDECISION RULE (training):\n"); print(rule, row.names = FALSE)
cat("\nX =", X, "\n")
cat("rows written:", nrow(long), "forecast rows;", nrow(scores), "score rows;", nrow(reg_scores), "regime rows\n")
