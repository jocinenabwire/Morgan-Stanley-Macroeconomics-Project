# Training-origin results (PREREGISTRATION.md sections 3-7). Training data only (origins 2017 Q2 - 2022 Q1).
source("/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/hamilton_gap/hamilton_gap_lib.R")

origins <- 34:53
stopifnot(identical(q[origins], q[origins]))
res <- list(); gap_rows <- list(); reg_rows <- list()

for (o in origins) {
  td <- date[o + seq_len(horizon)]
  r <- run_origin(o, td)
  tg <- o + seq_len(horizon)
  G <- r$gap$G
  src <- r$gap$source

  # Gap series used at this origin (vintage quarters plus the projected quarters after it).
  keep <- which(!is.na(G) & seq_along(G) >= match("2005 Q1", all_labels) & seq_along(G) <= r$p_o + horizon)
  gap_rows[[as.character(o)]] <- data.frame(origin = q[o], quarter = all_labels[keep], gap_pct = G[keep],
                                            source = src[keep], stringsAsFactors = FALSE)

  # Regime variables, defined at the origin.
  reg_rows[[as.character(o)]] <- data.frame(origin_index = o, origin = q[o],
                                            rate_change_pp = short[o] - short[o - 4L],
                                            equity_ret_pct = sum(equity[(o - 3L):o]),
                                            gap_lag1_sign = ifelse(G[r$p_o - 1L] >= 0, "positive", "negative"),
                                            gap_lag1_value = G[r$p_o - 1L],
                                            stringsAsFactors = FALSE)

  # T1: total NIR (USD bn) and the frozen PPNR plug-in.
  cand <- c(r$nir_hat, list(F_slot = r$frozen$Forecast$NIR, repeat_last = rep(NIR[o], horizon)))
  act_nir <- NIR[tg]
  ppnr_act <- train$PPNR[tg] / 1e6
  for (nm in names(cand)) {
    f <- cand[[nm]]
    pf <- ppnr_candidate(r$frozen, f)
    res[[length(res) + 1L]] <- data.frame(
      origin_index = o, origin = q[o], target = "T1_NIR_USD", spec = nm, lead = seq_len(horizon),
      forecast = f, actual = act_nir, dollar_abs_err = abs(f - act_nir),
      ratio_forecast_pct = NA_real_, ratio_actual_pct = NA_real_, ratio_abs_err_bp = NA_real_,
      ppnr_forecast = pf, ppnr_actual = ppnr_act, ppnr_abs_err = abs(pf - ppnr_act),
      ppnr_pct_err = 100 * abs(pf - ppnr_act) / abs(ppnr_act), stringsAsFactors = FALSE)
  }

  # T2-T5: ratios to quarter-end total assets. Dollar error uses realized assets (oracle), labelled.
  for (tn in names(lines_bn)) {
    ratio_act <- 100 * lines_bn[[tn]][tg] / TA[tg]
    cand_r <- c(setNames(lapply(names(specs), function(sid) r$ratio_hat[[paste(sid, tn)]]), names(specs)),
                list(repeat_last = rep(100 * lines_bn[[tn]][o] / TA[o], horizon)))
    for (nm in names(cand_r)) {
      rf <- cand_r[[nm]]
      df_ <- rf / 100 * TA[tg]
      act_d <- lines_bn[[tn]][tg]
      res[[length(res) + 1L]] <- data.frame(
        origin_index = o, origin = q[o], target = tn, spec = nm, lead = seq_len(horizon),
        forecast = df_, actual = act_d, dollar_abs_err = abs(df_ - act_d),
        ratio_forecast_pct = rf, ratio_actual_pct = ratio_act, ratio_abs_err_bp = 100 * abs(rf - ratio_act),
        ppnr_forecast = NA_real_, ppnr_actual = NA_real_, ppnr_abs_err = NA_real_, ppnr_pct_err = NA_real_,
        stringsAsFactors = FALSE)
    }
  }
}

df <- do.call(rbind, res)
gaps <- do.call(rbind, gap_rows)
regimes <- do.call(rbind, reg_rows)
write.csv(gaps, file.path(out_dir, "gap_series_by_origin.csv"), row.names = FALSE)
write.csv(df, file.path(out_dir, "forecasts_training_long.csv"), row.names = FALSE)
write.csv(regimes, file.path(out_dir, "regime_variables_by_origin.csv"), row.names = FALSE)

# ---- Paired scoring --------------------------------------------------------
origin_level <- function(d, leads, metric) {
  s <- d[d$lead %in% leads & !is.na(d[[metric]]), ]
  out <- aggregate(s[[metric]], by = list(target = s$target, spec = s$spec, origin_index = s$origin_index), FUN = mean)
  names(out)[4] <- "value"
  out
}

pair_score <- function(ol, tgt, spec, base, origin_subset = NULL) {
  a <- ol[ol$target == tgt & ol$spec == spec, c("origin_index", "value")]
  b <- ol[ol$target == tgt & ol$spec == base, c("origin_index", "value")]
  m <- merge(a, b, by = "origin_index", suffixes = c("_x", "_y"))
  if (!is.null(origin_subset)) m <- m[m$origin_index %in% origin_subset, ]
  d <- m$value_x - m$value_y
  set.seed(20261126)
  bs <- replicate(2000L, mean(sample(d, replace = TRUE)))
  data.frame(n_origins = nrow(m), value = mean(m$value_x), base_value = mean(m$value_y),
             diff = mean(d), origins_improved = sum(d < 0), origins_worse = sum(d > 0),
             boot_lo = unname(quantile(bs, .025)), boot_hi = unname(quantile(bs, .975)),
             stringsAsFactors = FALSE)
}

lead_groups <- list("1-4" = 1:4, "5-9" = 5:9, "1-9" = 1:9)
metrics <- c(dollar_abs_err = "dollar_abs_err", ratio_abs_err_bp = "ratio_abs_err_bp",
             ppnr_abs_err = "ppnr_abs_err", ppnr_pct_err = "ppnr_pct_err")
cand_specs <- c(names(specs), "F_slot", "repeat_last")

score_rows <- list()
for (lg in names(lead_groups)) {
  for (mt in names(metrics)) {
    ol <- origin_level(df, lead_groups[[lg]], metrics[[mt]])
    tgts <- if (mt %in% c("ppnr_abs_err", "ppnr_pct_err")) "T1_NIR_USD" else targets
    bases <- if (mt %in% c("ppnr_abs_err", "ppnr_pct_err")) "F_slot" else c("S0", "F_slot")
    for (tgt in tgts) {
      specs_here <- intersect(cand_specs, unique(ol$spec[ol$target == tgt]))
      for (sp in specs_here) {
        for (bs_ in bases) {
          if (sp == bs_) next
          if (!(bs_ %in% ol$spec[ol$target == tgt])) next
          if (bs_ == "F_slot" && tgt != "T1_NIR_USD") next
          sc <- pair_score(ol, tgt, sp, bs_)
          score_rows[[length(score_rows) + 1L]] <- cbind(
            data.frame(target = tgt, spec = sp, lead_group = lg, metric = mt, base = bs_, stringsAsFactors = FALSE), sc)
        }
      }
    }
  }
}
scores <- do.call(rbind, score_rows)
write.csv(scores, file.path(out_dir, "scores_training.csv"), row.names = FALSE)

# ---- Regimes --------------------------------------------------------------
rate_group <- function(x) ifelse(x > .5, "rising", ifelse(x < -.5, "falling", "stable"))
regimes$rate_regime <- rate_group(regimes$rate_change_pp)
regimes$equity_regime <- ifelse(regimes$equity_ret_pct >= 0, "equity_up", "equity_down")
regimes$cycle_regime <- paste0("gap_", regimes$gap_lag1_sign)
reg_types <- list(rate = "rate_regime", equity = "equity_regime", cycle = "cycle_regime")
reg_score <- list()
for (lg in c("1-4", "5-9", "1-9")) {
  for (mt in c("dollar_abs_err", "ppnr_abs_err")) {
    ol <- origin_level(df, lead_groups[[lg]], metrics[[mt]])
    tgts <- if (mt == "ppnr_abs_err") "T1_NIR_USD" else c("T1_NIR_USD", "T2_NIR_TA", "T3_A220_TA", "T4_C888_TA", "T5_C886_TA")
    for (rt in names(reg_types)) {
      col <- reg_types[[rt]]
      for (grp in sort(unique(regimes[[col]]))) {
        oset <- regimes$origin_index[regimes[[col]] == grp]
        for (tgt in tgts) {
          for (sp in paste0("S", 1:5)) {
            base <- if (mt == "ppnr_abs_err") "F_slot" else "S0"
            sc <- pair_score(ol, tgt, sp, base, origin_subset = oset)
            reg_score[[length(reg_score) + 1L]] <- cbind(
              data.frame(regime_type = rt, regime = grp, target = tgt, spec = sp, lead_group = lg,
                         metric = mt, base = base, eligible_n4 = length(oset) >= 4L,
                         stringsAsFactors = FALSE), sc)
          }
        }
      }
    }
  }
}
reg_scores <- do.call(rbind, reg_score)
write.csv(reg_scores, file.path(out_dir, "scores_by_regime.csv"), row.names = FALSE)

# ---- Pre-registered best-by-rule and decision checks (training only) ------------
ol19 <- origin_level(df, 1:9, "dollar_abs_err")
mae_by_spec <- sapply(paste0("S", 1:5), function(sp) mean(ol19$value[ol19$target == "T1_NIR_USD" & ol19$spec == sp]))
X <- names(which.min(mae_by_spec))
R1 <- pair_score(ol19, "T1_NIR_USD", X, "S0")
ppnr_ol <- origin_level(df, 1:9, "ppnr_abs_err")
R3 <- pair_score(ppnr_ol, "T1_NIR_USD", X, "F_slot")
ol14 <- origin_level(df, 1:4, "dollar_abs_err")
ol59 <- origin_level(df, 5:9, "dollar_abs_err")
R5a <- pair_score(ol14, "T1_NIR_USD", X, "S0")
R5b <- pair_score(ol59, "T1_NIR_USD", X, "S0")
rg <- reg_scores[reg_scores$spec == X & reg_scores$target == "T1_NIR_USD" & reg_scores$lead_group == "1-9" &
                   reg_scores$metric == "dollar_abs_err" & reg_scores$base == "S0" & reg_scores$eligible_n4, ]
groups_better <- sum(rg$diff < 0)
groups_worse <- sum(rg$diff > 0)
checks <- data.frame(
  rule = c("best_by_rule_X", "R1_all_origin_NIR_MAE_below_S0", "R2_origins_improved_ge_13",
           "R3_PPNR_MAE_below_F", "R4_regime_groups_better_ge_2_and_worse_le_1", "R5_both_lead_blocks_below_S0"),
  value = c(X, round(R1$diff, 4), R1$origins_improved, round(R3$diff, 4),
            paste0("better=", groups_better, "; worse=", groups_worse, "; eligible=", nrow(rg)),
            paste0("1-4 diff=", round(R5a$diff, 4), "; 5-9 diff=", round(R5b$diff, 4))),
  pass = c(NA, R1$diff < 0, R1$origins_improved >= 13, R3$diff < 0,
           groups_better >= 2 && groups_worse <= 1, R5a$diff < 0 && R5b$diff < 0),
  stringsAsFactors = FALSE)
write.csv(checks, file.path(out_dir, "decision_rule_check.csv"), row.names = FALSE)

cat("NIR dollar MAE by spec (all 20 origins, leads 1-9):\n"); print(round(mae_by_spec, 4))
print(checks)
cat("\nrows written:", nrow(df), "forecast rows;", nrow(scores), "score rows;", nrow(reg_scores), "regime rows\n")
