# 02_decompose.R -- per-origin decomposition of the frozen 9-quarter NIR, NIE, NII and PPNR errors.
# Writes origin_error_decomposition.csv (long: origin x component x piece) and origin_findings.csv (wide: tests).
# Run from repo root: Rscript --vanilla research_regimes_20261126/training_diagnosis/scripts/02_decompose.R

source("research_regimes_20261126/training_diagnosis/scripts/common.R")

ORIGINS <- 34:53
long <- list(); wide <- list()
add <- function(o, comp, piece, basis, value, meaning, share = NA_real_, share_def = "") {
  long[[length(long) + 1L]] <<- data.frame(origin = q[o], origin_index = o, component = comp, piece = piece,
                                           basis = basis, value_bn = value, value_meaning = meaning,
                                           share = share, share_definition = share_def, stringsAsFactors = FALSE)
}
FC_NOTE <- "forecast change, realized-input minus frozen (bn, 9q sum)"
ER_NOTE <- "contribution to forecast-minus-actual error (bn, 9q sum)"
SH_NIR  <- "value / (actual - forecast) for NIR"
SH_ERR  <- "value / (forecast - actual) for the same component"

for (o in ORIGINS) {
  base <- run_origin(o)
  act <- actuals(o)
  rg <- regime_labels(o)
  rows <- tail(seq_len(o), 32L)

  # ---- NIR -------------------------------------------------------------------------------------
  F_nir <- sum(base$NIR); A_nir <- sum(act$NIR); e_nir <- F_nir - A_nir; miss_nir <- A_nir - F_nir
  add(o, "NIR", "error_total", "frozen", e_nir, ER_NOTE, 1, SH_ERR)

  # T1: balance-sheet scale at origin-window NIR/assets ratio, realized assets vs origin assets
  r_o <- mean(bank$NIR[rows] / assets[rows])
  S_real <- r_o * sum(act$assets - assets[o])
  add(o, "NIR", "scale_realized_assets_origin_ratio", "realized-scale (origin-window ratio)", S_real, FC_NOTE,
      S_real / miss_nir, SH_NIR)
  # T1b: origin-observable trailing-growth asset path, same ratio
  g4 <- assets[o] / assets[o - 4L] - 1
  A_trend <- assets[o] * (1 + g4)^(seq_len(9L) / 4)
  S_trend <- r_o * sum(A_trend - assets[o])
  add(o, "NIR", "scale_trailing_growth_assets_origin_ratio", "origin-observable", S_trend, FC_NOTE,
      S_trend / miss_nir, SH_NIR)

  # T2: NIR line growth vs flat origin base (realized), and frozen growth vs flat
  line_growth <- sapply(names(act$NIR_lines), function(L) sum(act$NIR_lines[[L]] - act$line_origin[[L]]))
  for (L in names(line_growth)) {
    add(o, "NIR", paste0("line_", L, "_actual_growth_vs_flat"), "realized (line split)", line_growth[[L]],
        "realized growth vs flat origin base (bn, 9q sum)", line_growth[[L]] / miss_nir, SH_NIR)
  }
  top_line <- names(line_growth)[which.max(abs(line_growth))]
  add(o, "NIR", "frozen_growth_vs_flat", "frozen", F_nir - 9 * bank$NIR[o], "frozen forecast growth vs flat (bn)",
      (F_nir - 9 * bank$NIR[o]) / miss_nir, SH_NIR)

  # T3/T4: Shapley over six realized-input groups (NIR and NIE and gross lines from the same runs)
  value_fun <- function(out) c(NIR = sum(out$NIR), NIE = sum(out$NIE), II = sum(out$II), IE = sum(out$IE))
  sh <- shapley_values(o, value_fun)
  for (g in names(sh$phi)) {
    add(o, "NIR", paste0("shapley_", g), "realized (structure vs inputs)", sh$phi[[g]][["NIR"]], FC_NOTE,
        sh$phi[[g]][["NIR"]] / miss_nir, SH_NIR)
  }
  shap_all_nir <- sh$v_full[["NIR"]] - sh$v_empty[["NIR"]]
  for (out_name in c("NIR", "NIE", "II", "IE")) {
    stopifnot(abs(sum(sapply(sh$phi, function(v) v[[out_name]])) - (sh$v_full[[out_name]] - sh$v_empty[[out_name]])) < 1e-9)
  }
  # fitted NIR-equation coefficients at origin (both GDP specifications), for the sign of each input channel
  bet <- base$nir_betas
  beta_eq <- c(bet[["2% gap change"]][["Equity"]], bet[["Hamilton"]][["Equity"]])
  beta_cr <- c(bet[["2% gap change"]][["Credit"]], bet[["Hamilton"]][["Credit"]])
  beta_vac <- c(bet[["2% gap change"]][["Vacancies"]], bet[["Hamilton"]][["Vacancies"]])
  beta_wag <- c(bet[["2% gap change"]][["Wages"]], bet[["Hamilton"]][["Wages"]])
  beta_lag <- c(bet[["2% gap change"]][["Lag"]], bet[["Hamilton"]][["Lag"]])
  add(o, "NIR", "shapley_all_six_realized", "realized (structure vs inputs)", shap_all_nir, FC_NOTE,
      shap_all_nir / miss_nir, SH_NIR)
  closure_inputs <- shap_all_nir / miss_nir
  closure_equity <- sh$phi[["Equity"]][["NIR"]] / miss_nir

  # T4b: origin-observable equity path = trailing four-quarter mean of quarterly equity return (not zero)
  eq_trail <- rep(mean(equity[(o - 3L):o]), 9L)
  trail_out <- run_origin(o, ov = list(eq = eq_trail))
  d_trail <- sum(trail_out$NIR) - F_nir
  add(o, "NIR", "equity_trailing_mean_path_origin_observable", "origin-observable", d_trail, FC_NOTE,
      d_trail / miss_nir, SH_NIR)
  closure_trail_eq <- d_trail / miss_nir

  # T5/T6: GDP and anchor contributions to the frozen NIR forecast (averaged over the two GDP specifications)
  parts <- base$nir_parts
  psum <- colSums(parts)
  for (k in names(psum)) {
    add(o, "NIR", paste0("parts_", k), "frozen structure (accounting)", psum[[k]],
        "contribution to frozen forecast change from origin (bn, 9q sum)", psum[[k]] / miss_nir, SH_NIR)
  }
  g_term <- psum[["GDP"]]; a_term <- psum[["Anchor"]]
  harm_gdp <- abs(e_nir - g_term) < abs(e_nir)
  harm_anchor <- abs(e_nir - a_term) < abs(e_nir)
  beta_2 <- base$nir_betas[["2% gap change"]][["GDP"]]
  beta_h <- base$nir_betas[["Hamilton"]][["GDP"]]
  add(o, "NIR", "gdp_coefficient_2pct_spec", "origin-observable", beta_2, "fitted GDP coefficient (NIR change per pp GDP driver)")
  add(o, "NIR", "gdp_coefficient_hamilton_spec", "origin-observable", beta_h, "fitted GDP coefficient (NIR change per pp GDP driver)")

  # ---- NIE ---------------------------------------------------------------------------------------
  R_F <- base$NIR + base$NII
  R_A <- act$NIR + act$NII
  e_nie <- sum(base$NIE) - sum(act$NIE)
  ar_unw <- sum(base$compact - act$NIE)
  ar_w <- .75 * ar_unw
  share <- base$share
  pass <- .25 * sum(share * (R_F - R_A))
  ratio_piece <- .25 * sum(share * R_A - act$comp)
  noncomp <- .25 * sum(base$other * base$inflation_factor - (act$NIE - act$comp))
  stopifnot(abs(ar_w + pass + ratio_piece + noncomp - e_nie) < 1e-9)
  full_bridge_real_rev <- sum(share * R_A - act$comp) + sum(base$other * base$inflation_factor - (act$NIE - act$comp))
  comp_ratio_real <- sum(act$comp) / sum(R_A)
  model_share <- mean(share)
  add(o, "NIE", "error_total", "frozen", e_nie, ER_NOTE, 1, SH_ERR)
  add(o, "NIE", "ar_compact_path_x0.75", "frozen structure", ar_w, ER_NOTE, ar_w / e_nie, SH_ERR)
  add(o, "NIE", "bridge_revenue_passthrough_x0.25", "frozen structure", pass, ER_NOTE, pass / e_nie, SH_ERR)
  add(o, "NIE", "bridge_compensation_ratio_x0.25", "frozen structure", ratio_piece, ER_NOTE, ratio_piece / e_nie, SH_ERR)
  add(o, "NIE", "bridge_noncompensation_x0.25", "frozen structure", noncomp, ER_NOTE, noncomp / e_nie, SH_ERR)
  add(o, "NIE", "ar_compact_path_unweighted", "frozen structure", ar_unw, ER_NOTE, NA_real_, "")
  add(o, "NIE", "bridge_fullweight_realized_revenue", "realized revenue (diagnostic)", full_bridge_real_rev,
      ER_NOTE, NA_real_, "")
  for (g in names(sh$phi)) {
    add(o, "NIE", paste0("shapley_", g), "realized (structure vs inputs)", sh$phi[[g]][["NIE"]], FC_NOTE,
        sh$phi[[g]][["NIE"]] / (-e_nie), "value / (actual - forecast) for NIE")
  }
  add(o, "NIE", "shapley_all_six_realized", "realized (structure vs inputs)", sh$v_full[["NIE"]] - sh$v_empty[["NIE"]],
      FC_NOTE, (sh$v_full[["NIE"]] - sh$v_empty[["NIE"]]) / (-e_nie), "value / (actual - forecast) for NIE")
  add(o, "NIE", "compensation_share_real_over_window", "realized", comp_ratio_real, "comp / (NIR+NII), window ratio",
      NA_real_, "")
  add(o, "NIE", "compensation_share_model_mean", "frozen", model_share, "model share (mean over window)", NA_real_, "")

  # ---- NII, gross lines ----------------------------------------------------------------------------
  e_ii <- sum(base$II - act$II); e_ie <- sum(base$IE - act$IE); e_nii <- e_ii - e_ie
  S_ii <- sum(base$II * (act$assets / assets[o] - 1))
  S_ie <- sum(base$IE * (act$liab / liabilities[o] - 1))
  add(o, "II", "error_total", "frozen", e_ii, ER_NOTE, NA_real_, "")
  add(o, "II", "scale_realized_assets_on_frozen_II", "realized-scale", S_ii, FC_NOTE,
      S_ii / (-e_ii), "value / (actual - forecast) for II")
  add(o, "IE", "error_total", "frozen", e_ie, ER_NOTE, NA_real_, "")
  add(o, "IE", "scale_realized_liabilities_on_frozen_IE", "realized-scale", S_ie, FC_NOTE,
      S_ie / (-e_ie), "value / (actual - forecast) for IE")
  add(o, "NII", "error_total_net", "frozen", e_nii, ER_NOTE, NA_real_, "")
  add(o, "NII", "scale_net_on_frozen_NII", "realized-scale", S_ii - S_ie, FC_NOTE, NA_real_, "")

  # ---- PPNR ----------------------------------------------------------------------------------------
  e_ppnr <- e_nir + e_nii - e_nie
  add(o, "PPNR", "error_total", "frozen", e_ppnr, ER_NOTE, NA_real_, "")
  add(o, "PPNR", "from_NIR", "frozen", e_nir, ER_NOTE, e_nir / e_ppnr, "share of PPNR error")
  add(o, "PPNR", "from_NII", "frozen", e_nii, ER_NOTE, e_nii / e_ppnr, "share of PPNR error")
  add(o, "PPNR", "from_NIE_negative", "frozen", -e_nie, ER_NOTE, -e_nie / e_ppnr, "share of PPNR error")

  # ---- wide findings row (pre-registered tests, REGIMES.md section 2) ---------------------------------
  wide[[length(wide) + 1L]] <- data.frame(
    origin = q[o], origin_index = o,
    err_NIR = e_nir, err_NIE = e_nie, err_II = e_ii, err_IE = e_ie, err_NII = e_nii, err_PPNR = e_ppnr,
    miss_NIR = miss_nir,
    T1_scale_realized = S_real, T1_closure = S_real / miss_nir, T1_hold = S_real / miss_nir >= 0.25,
    T1b_scale_trailing = S_trend, T1b_closure = S_trend / miss_nir, T1b_hold = S_trend / miss_nir >= 0.25,
    T2_top_line = top_line, T2_top_line_growth = line_growth[[top_line]],
    T2_growth_A220 = line_growth[["A220"]], T2_growth_C888 = line_growth[["C888"]],
    T2_growth_C886 = line_growth[["C886"]], T2_growth_Other = line_growth[["Other"]],
    T3_shapley_inputs = shap_all_nir, T3_closure = closure_inputs, T3_hold_structure = abs(closure_inputs) < 0.5,
    T4_shapley_equity = sh$phi[["Equity"]][["NIR"]], T4_closure = closure_equity, T4_hold = closure_equity >= 0.10,
    T4b_trailing_equity_change = d_trail, T4b_closure = closure_trail_eq, T4b_hold = closure_trail_eq >= 0.10,
    beta_equity_2pct = beta_eq[1], beta_equity_hamilton = beta_eq[2], beta_credit_2pct = beta_cr[1],
    beta_vacancies_2pct = beta_vac[1], beta_wages_2pct = beta_wag[1], beta_lag_2pct = beta_lag[1],
    beta_lag_hamilton = beta_lag[2],
    T5_gdp_term = g_term, T5_harmful = harm_gdp, T5b_gdp_coef_2pct = beta_2, T5b_gdp_coef_hamilton = beta_h,
    T5b_hold_both_negative = beta_2 < 0 & beta_h < 0,
    T6_anchor_term = a_term, T6_harmful = harm_anchor,
    T7_ar_share_of_NIE_error = ar_w / e_nie, T7_hold = ar_w / e_nie >= 0.5,
    T8_comp_share_real = comp_ratio_real, T8_comp_share_model = model_share,
    T8a_hold_ratio = abs(comp_ratio_real - model_share) <= 0.05,
    T8_bridge_realrev_error = full_bridge_real_rev, T8_ar_unweighted_error = ar_unw,
    T8b_hold_bridge_beats_ar = abs(full_bridge_real_rev) < abs(ar_unw),
    T8_hold = abs(comp_ratio_real - model_share) <= 0.05 & abs(full_bridge_real_rev) < abs(ar_unw),
    T9_hold_net_small = abs(e_nii) < 0.25 * max(abs(e_ii), abs(e_ie)),
    T10_gross_closure_II = S_ii / (-e_ii), T10_gross_closure_IE = S_ie / (-e_ie),
    shapley_Credit_NIR = sh$phi[["Credit"]][["NIR"]], shapley_Vacancies_NIR = sh$phi[["Vacancies"]][["NIR"]],
    shapley_Wages_NIR = sh$phi[["Wages"]][["NIR"]], shapley_GDP_NIR = sh$phi[["GDP"]][["NIR"]],
    shapley_CPI_NIE = sh$phi[["CPI"]][["NIE"]], shapley_all_NIE = sh$v_full[["NIE"]] - sh$v_empty[["NIE"]],
    shapley_runs = sh$n_runs,
    stringsAsFactors = FALSE)
  cat(sprintf("origin %s  err NIR %7.2f  miss %7.2f  S %6.2f  inputs %6.2f  eq %6.2f  gdp %6.2f  anchor %6.2f  NIE err %6.2f  AR %6.2f  top %s\n",
              q[o], e_nir, miss_nir, S_real, shap_all_nir, sh$phi[["Equity"]][["NIR"]], g_term, a_term, e_nie, ar_w, top_line))
}

long_df <- do.call(rbind, long)
wide_df <- do.call(rbind, wide)
# attach regime labels to every long row and every wide row
reg <- do.call(rbind, lapply(ORIGINS, regime_labels))
long_df <- merge(long_df, reg, by = c("origin", "origin_index"), sort = FALSE)
wide_df <- merge(wide_df, reg, by = c("origin", "origin_index"), sort = FALSE)
long_df <- long_df[order(long_df$origin_index, long_df$component), ]
wide_df <- wide_df[order(wide_df$origin_index), ]
write.csv(long_df, file.path(OUT_DIR, "origin_error_decomposition.csv"), row.names = FALSE)
write.csv(wide_df, file.path(OUT_DIR, "origin_findings.csv"), row.names = FALSE)
cat("Rows long:", nrow(long_df), " wide:", nrow(wide_df), "\n")
