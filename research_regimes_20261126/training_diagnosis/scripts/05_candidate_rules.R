# 05_candidate_rules.R -- training-only scorecard for candidate design rules.
# Each candidate changes the frozen 9-quarter forecast by an amount computed ONLY from data through the origin
# (except the two hindsight benchmarks, labelled). Scored on the 20 frozen origins: how many origins the rule
# improves (|error| falls), median change in |error|, and the same by origin-observable regime level.
# Run from repo root: Rscript --vanilla research_regimes_20261126/training_diagnosis/scripts/05_candidate_rules.R

source("research_regimes_20261126/training_diagnosis/scripts/common.R")
OUT_DIR <- "research_regimes_20261126/training_diagnosis"
w <- read.csv(file.path(OUT_DIR, "origin_findings.csv"), stringsAsFactors = FALSE)
ORIG <- 34:53
rows_out <- list()

for (o in ORIG) {
  base <- run_origin(o)
  act <- actuals(o)
  i <- which(w$origin_index == o)
  F_nir <- sum(base$NIR); A_nir <- sum(act$NIR); e_nir <- F_nir - A_nir
  F_nie <- sum(base$NIE); A_nie <- sum(act$NIE); e_nie <- F_nie - A_nie
  rr <- mean(bank$NIR[tail(seq_len(o), 32L)] / assets[tail(seq_len(o), 32L)])

  # C-scale-32: asset path = 32-quarter average annual growth (origin-observable)
  g32 <- (assets[o] / assets[o - 31L])^(4 / 31) - 1
  S32 <- rr * sum(assets[o] * (1 + g32)^(seq_len(9L) / 4) - assets[o])

  # C-nonneg-GDP: refit the NIR equation with a non-negative GDP coefficient (frozen function, NIR only)
  vint <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
  nn <- forecast_nir_from_gdp(bank$NIR[seq_len(o)], equity[seq_len(o)], as_of_controls(o), q[seq_len(o)], vint,
                              window = 32L, future_equity_return = rep(0, 9L), nonnegative_gdp = TRUE)
  e_nn <- sum(nn$Forecasts[["GDP gap average"]]) - A_nir

  # C-NIE-bridge-only: NIE from the cost bridge alone (weight 1), frozen revenue
  bridge_F <- base$share * (base$NIR + base$NII) + base$other * base$inflation_factor
  e_bridge <- sum(bridge_F - act$NIE)

  # hindsight references (not candidates)
  S_real <- w$T1_scale_realized[i]
  eq_real <- w$T4_shapley_equity[i]

  cand <- data.frame(
    origin = q[o], origin_index = o,
    err_frozen_NIR = e_nir, err_frozen_NIE = e_nie,
    NIR_scale_trailing4q = e_nir + w$T1b_scale_trailing[i],
    NIR_scale_avg32q = e_nir + S32,
    NIR_frozen = e_nir,
    NIR_no_anchor = e_nir - w$T6_anchor_term[i],
    NIR_no_GDP_term = e_nir - w$T5_gdp_term[i],
    NIR_nonnegative_GDP = e_nn,
    NIR_trailing_mean_equity = e_nir + w$T4b_trailing_equity_change[i],
    NIE_bridge_only = e_bridge,
    NIR_hindsight_realized_assets_scale = e_nir + S_real,
    NIR_hindsight_realized_equity = e_nir + eq_real,
    stringsAsFactors = FALSE)
  rows_out[[length(rows_out) + 1L]] <- cand
}
cand <- do.call(rbind, rows_out)
reg <- do.call(rbind, lapply(ORIG, regime_labels))
cand <- merge(cand, reg, by = c("origin", "origin_index"))

# Scorecard
CANDS <- list(
  list(name = "scale NIR with trailing 4q asset growth", col = "NIR_scale_trailing4q", base = "NIR_frozen", kind = "origin-observable"),
  list(name = "scale NIR with 32q average asset growth", col = "NIR_scale_avg32q", base = "NIR_frozen", kind = "origin-observable"),
  list(name = "drop 8-quarter-mean anchor in NIR", col = "NIR_no_anchor", base = "NIR_frozen", kind = "origin-observable"),
  list(name = "drop GDP term in NIR", col = "NIR_no_GDP_term", base = "NIR_frozen", kind = "origin-observable"),
  list(name = "non-negative GDP coefficient (sign gate)", col = "NIR_nonnegative_GDP", base = "NIR_frozen", kind = "origin-observable"),
  list(name = "trailing-mean equity path (not zero)", col = "NIR_trailing_mean_equity", base = "NIR_frozen", kind = "origin-observable"),
  list(name = "NIE from cost bridge only (weight 1)", col = "NIE_bridge_only", base = "NIE_frozen", kind = "origin-observable"),
  list(name = "HINDSIGHT: realized assets scale", col = "NIR_hindsight_realized_assets_scale", base = "NIR_frozen", kind = "hindsight"),
  list(name = "HINDSIGHT: realized equity", col = "NIR_hindsight_realized_equity", base = "NIR_frozen", kind = "hindsight")
)
score <- function(sub, cd) {
  f <- if (cd$base == "NIR_frozen") sub$err_frozen_NIR else sub$err_frozen_NIE
  n <- if (cd$col %in% names(sub)) sub[[cd$col]] else NA
  ok <- is.finite(n)
  imp <- abs(n) < abs(f)
  data.frame(candidate = cd$name, kind = cd$kind, n_origins = sum(ok), n_improved = sum(imp[ok]),
             median_abs_err_change = median(abs(n[ok]) - abs(f[ok])),
             sum_abs_err_frozen = sum(abs(f[ok])), sum_abs_err_candidate = sum(abs(n[ok])),
             stringsAsFactors = FALSE)
}
tab <- do.call(rbind, lapply(CANDS, function(cd) score(cand, cd)))
tab$pct_abs_error_change <- round(100 * (tab$sum_abs_err_candidate / tab$sum_abs_err_frozen - 1), 1)
# by origin-observable regime (candidates only)
by_reg <- list()
for (ax in c("RATE_O", "EQ_O", "BS_O", "CYC_O")) for (lvl in sort(unique(cand[[ax]]))) {
  sub <- cand[cand[[ax]] == lvl, ]
  for (cd in CANDS[1:7]) {
    s <- score(sub, cd)
    by_reg[[length(by_reg) + 1L]] <- data.frame(axis = ax, level = lvl, n_level = nrow(sub), s, stringsAsFactors = FALSE)
  }
}
by_reg <- do.call(rbind, by_reg)
write.csv(cand, file.path(OUT_DIR, "candidate_rule_errors_by_origin.csv"), row.names = FALSE)
write.csv(tab, file.path(OUT_DIR, "candidate_rule_scorecard.csv"), row.names = FALSE)
write.csv(by_reg, file.path(OUT_DIR, "candidate_rule_scorecard_by_regime.csv"), row.names = FALSE)
options(width = 220)
print(tab, row.names = FALSE, digits = 4)
cat("\nBy origin-observable regime (improved / n):\n")
by_reg$cell <- paste0(by_reg$n_improved, "/", by_reg$n_origins)
print(reshape(by_reg[, c("axis", "level", "candidate", "cell")], idvar = c("axis", "level"), timevar = "candidate",
              direction = "wide")[, 1:8], row.names = FALSE)
