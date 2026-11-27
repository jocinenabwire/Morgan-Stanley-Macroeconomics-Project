# 09_asset_paths.R -- Task B: origin-observable asset-path rules, scored on all 32 origins (W = 20 ratio window).
# Rules, scoring and decision rule are exactly those in PREREGISTRATION.md sections 5-7. No rule was added,
# removed or retuned after seeing a score. The HS oracle (realized assets) is a ceiling, not a rule.
#
# Outputs: asset_path_scores.csv (rule x origin), asset_path_by_lead.csv (rule x lead), asset_path_by_regime.csv,
#          asset_path_summary.csv (overall, wins, regime groups, verdict).
#
# Run from the repository root:
#   Rscript --vanilla research_regimes_20261126/extended_regimes/scripts/09_asset_paths.R

suppressWarnings(source("research_regimes_20261126/extended_regimes/scripts/05_ext_engine.R"))
WIN <- 20L
ORIGINS <- 22:53
ORIG_OLD <- 34:53
D <- b[["Interest-bearing domestic deposits"]] / 1e6          # origin-known client balance (bn)
stopifnot(length(D) == 62L, all(is.finite(D)), all(is.finite(assets)))
gq <- c(NA, assets[-1L] / assets[-length(assets)] - 1)          # quarterly total-asset growth (origin-known)

RULES <- c("R0_flat", "R1_med4_full", "R1_med4_half", "R2_med16_full", "R2_med16_half",
           "R3_deposit_growth", "R4_equity_return", "R5_window_mean_growth")

rule_growth <- function(o) {
  g4_dep <- (D[o] / D[o - 4L])^(1 / 4) - 1
  g4_eq <- (DJ[o] / DJ[o - 4L])^(1 / 4) - 1
  g_med4 <- median(gq[(o - 3L):o])
  g_med16 <- median(gq[(o - 15L):o])
  g_mean <- mean(gq[(o - WIN + 1L):o])
  c(R0_flat = 0, R1_med4_full = g_med4, R1_med4_half = g_med4 / 2, R2_med16_full = g_med16,
    R2_med16_half = g_med16 / 2, R3_deposit_growth = g4_dep, R4_equity_return = g4_eq,
    R5_window_mean_growth = g_mean)
}

rows <- list(); lead_rows <- list(); origin_regime <- list()
for (o in ORIGINS) {
  rr <- tail(seq_len(o), WIN)
  r_o <- mean(bank$NIR[rr] / assets[rr])                       # T1 ratio, origin window (W = 20)
  h <- 1:9
  A <- assets[o + h]; N <- bank$NIR[o + h]
  g_all <- rule_growth(o)
  reg <- regime_labels_w(o)
  origin_regime[[length(origin_regime) + 1L]] <- reg
  set_label <- if (o %in% ORIG_OLD) "original20" else "new12"
  flat_nir_mae <- mean(abs(r_o * assets[o] - N))
  for (rule in RULES) {
    g <- g_all[[rule]]
    Ahat <- assets[o] * (1 + g)^h
    Nhat <- r_o * Ahat
    rows[[length(rows) + 1L]] <- data.frame(
      rule = rule, origin = q[o], origin_index = o, origin_set = set_label, quarterly_growth = g,
      asset_mae = mean(abs(Ahat - A)), asset_bias = mean(Ahat - A),
      nir_mae = mean(abs(Nhat - N)), nir_bias = mean(Nhat - N),
      nir_mae_flat = flat_nir_mae, win_vs_flat = mean(abs(Nhat - N)) < flat_nir_mae,
      kind = ifelse(rule == "R0_flat", "frozen assumption (flat)", "origin-observable rule"),
      stringsAsFactors = FALSE)
    lead_rows[[length(lead_rows) + 1L]] <- data.frame(
      rule = rule, origin = q[o], origin_index = o, lead = h, asset_forecast = Ahat, asset_actual = A,
      asset_error = Ahat - A, nir_forecast = Nhat, nir_actual = N, nir_error = Nhat - N,
      stringsAsFactors = FALSE)
  }
  # HS oracle: realized total assets, origin ratio (ceiling; hindsight; not a rule)
  Nor <- r_o * A
  rows[[length(rows) + 1L]] <- data.frame(
    rule = "HS_oracle_realized_assets", origin = q[o], origin_index = o, origin_set = set_label,
    quarterly_growth = NA_real_, asset_mae = 0, asset_bias = 0, nir_mae = mean(abs(Nor - N)),
    nir_bias = mean(Nor - N), nir_mae_flat = flat_nir_mae,
    win_vs_flat = mean(abs(Nor - N)) < flat_nir_mae, kind = "HS hindsight ceiling (not a rule)",
    stringsAsFactors = FALSE)
}
scores <- do.call(rbind, rows)
leads <- do.call(rbind, lead_rows)
regs <- do.call(rbind, origin_regime)
stopifnot(nrow(regs) == length(ORIGINS))

# ---- pooled NIR and asset metrics -----------------------------------------------------------------------------

# ---- regime groups: each origin-observable level with >= 3 origins (PREREGISTRATION section 7) ------------------
GROUP_AXES <- c("RATE_O", "EQ_O", "BS_O", "CYC_O", "ZERO_O", "HIKE_CAL")
groups <- list()
for (ax in GROUP_AXES) {
  for (lv in unique(regs[[ax]])) {
    members <- regs$origin[regs[[ax]] == lv]
    if (length(members) >= 3L) groups[[length(groups) + 1L]] <- list(axis = ax, level = as.character(lv), origins = members)
  }
}
group_label <- function(g) paste0(g$axis, "=", g$level)

summary_rows <- list(); regime_rows <- list()
for (rule in RULES) {
  s <- scores[scores$rule == rule, ]
  f <- scores[scores$rule == "R0_flat", ]
  stopifnot(identical(s$origin, f$origin))
  lr <- leads[leads$rule == rule, ]
  wins <- sum(s$win_vs_flat)
  n_or <- nrow(s)
  nir_all <- mean(s$nir_mae); nir_flat_all <- mean(f$nir_mae)
  beats_overall <- nir_all < nir_flat_all
  grp_beats <- 0L
  for (g in groups) {
    idx <- s$origin %in% g$origins
    beat <- mean(s$nir_mae[idx]) < mean(f$nir_mae[idx])
    grp_beats <- grp_beats + as.integer(beat)
    regime_rows[[length(regime_rows) + 1L]] <- data.frame(
      rule = rule, group = group_label(g), n_origins = sum(idx),
      nir_mae_rule = mean(s$nir_mae[idx]), nir_mae_flat = mean(f$nir_mae[idx]),
      beats_flat = beat, stringsAsFactors = FALSE)
  }
  win_share <- wins / n_or
  usable <- beats_overall && grp_beats >= 2L && win_share >= 0.6
  summary_rows[[length(summary_rows) + 1L]] <- data.frame(
    rule = rule, kind = s$kind[1],
    nir_mae_all32 = nir_all, nir_mae_flat_all32 = nir_flat_all, nir_mae_change_pct = 100 * (nir_all / nir_flat_all - 1),
    asset_mae_all32 = mean(abs(lr$asset_error)),
    asset_bias_all32 = mean(lr$asset_error),
    wins_vs_flat = wins, origins = n_or, win_share = win_share,
    nir_mae_orig20 = mean(s$nir_mae[s$origin_set == "original20"]),
    nir_mae_new12 = mean(s$nir_mae[s$origin_set == "new12"]),
    nir_mae_flat_orig20 = mean(f$nir_mae[f$origin_set == "original20"]),
    nir_mae_flat_new12 = mean(f$nir_mae[f$origin_set == "new12"]),
    groups_tested = length(groups), groups_beating_flat = grp_beats,
    test_overall = beats_overall, test_regimes = grp_beats >= 2L, test_consistency = win_share >= 0.6,
    verdict = ifelse(rule == "HS_oracle_realized_assets", "HS ceiling, not a rule",
                     ifelse(usable, "USABLE", "NOT USABLE")),
    stringsAsFactors = FALSE)
}
# the hindsight oracle is appended for reference only
s_oracle <- scores[scores$rule == "HS_oracle_realized_assets", ]
summary_df <- do.call(rbind, summary_rows)
summary_df <- rbind(summary_df[summary_df$rule != "HS_oracle_realized_assets", ],
                    summary_df[summary_df$rule == "HS_oracle_realized_assets", ])

# asset-path metrics by lead, pooled over origins
by_lead <- do.call(rbind, lapply(RULES, function(rule) {
  lr <- leads[leads$rule == rule, ]
  do.call(rbind, lapply(1:9, function(hh) {
    x <- lr[lr$lead == hh, ]
    data.frame(rule = rule, lead = hh, n_origins = nrow(x), asset_mae = mean(abs(x$asset_error)),
               asset_bias = mean(x$asset_error), nir_mae = mean(abs(x$nir_error)), stringsAsFactors = FALSE)
  }))
}))
regime_df <- do.call(rbind, regime_rows)

# exploratory: trailing growth vs realized growth, as in the training diagnosis (reference only)
tr_g4 <- sapply(ORIGINS, function(o) assets[o] / assets[o - 4L] - 1)
re_g <- sapply(ORIGINS, function(o) (assets[o + 9L] / assets[o])^(4 / 9) - 1)
spearman <- cor(tr_g4, re_g, method = "spearman")

write.csv(scores, file.path(E, "asset_path_scores.csv"), row.names = FALSE)
write.csv(by_lead, file.path(E, "asset_path_by_lead.csv"), row.names = FALSE)
write.csv(regime_df, file.path(E, "asset_path_by_regime.csv"), row.names = FALSE)
write.csv(summary_df, file.path(E, "asset_path_summary.csv"), row.names = FALSE)
write.csv(leads, file.path(E, "asset_path_origin_lead_detail.csv"), row.names = FALSE)

cat("Groups tested (n>=3):", paste(sapply(groups, group_label), collapse = ", "), "\n")
cat(sprintf("Spearman(trailing 4q asset growth, realized annualized 9q growth) over 32 origins: %.2f\n", spearman))
print(summary_df[, c("rule", "nir_mae_all32", "nir_mae_flat_all32", "nir_mae_change_pct", "wins_vs_flat", "origins",
                     "groups_beating_flat", "test_overall", "test_regimes", "test_consistency", "verdict")], digits = 4)
print(by_lead[by_lead$lead %in% c(1, 5, 9), ], digits = 4)
