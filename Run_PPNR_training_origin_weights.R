# Re-score fixed nine-quarter forecast paths with equal and double-late weights.
# Run from the project root. This script reads archived training outputs only.
out <- file.path("results", "ppnr_training_origin_weights")
read_training <- function(path) {
  tab <- read.csv(file.path("results", path))
  stopifnot(all(tab$Target <= "2024 Q2"))
  tab[tab$Origin <= "2022 Q1", ]
}
regime <- read_training("ppnr_rate_regime_training/forecasts.csv")
repair <- read_training("ppnr_net_interest_repair/forecasts_and_component_errors.csv")
noninterest <- read_training("ppnr_vintage_rates_noninterest/noninterest_predictions.csv")
reference <- subset(regime, Model == "Repeat last PPNR")
origins <- unique(reference$Origin)
late <- origins >= "2020 Q3"
stopifnot(length(origins) == 20L, sum(late) == 7L, origins[1L] == "2017 Q2",
          tail(origins, 1L) == "2022 Q1", all(table(reference$Origin) == 9L))
aligned <- function(tab, lead = "Lead") {
  stopifnot(identical(tab$Origin, reference$Origin), identical(tab$Target, reference$Target),
            identical(tab[[lead]], reference$Lead),
            identical(tab$Actual_PPNR, reference$Actual_PPNR))
  tab
}
pick <- function(tab, model, lead = "Lead") aligned(tab[tab$Model == model, ], lead)
parts <- function(nii, nir, nie) {
  data.frame(NII = nii, NIR = nir, NIE = nie, PPNR = nii + nir - nie)
}
existing <- function(tab, model) {
  z <- pick(tab, model)
  p <- parts(z$Forecast_NII, z$Forecast_NIR, z$Forecast_NIE)
  stopifnot(max(abs(p$PPNR - z$Forecast_PPNR)) < 1e-8)
  p
}

# Control the interest block to see which non-interest paths improve total PPNR.
flat_nii <- reference$Forecast_NII
controlled <- list(
  "Repeat last PPNR" = existing(regime, "Repeat last PPNR"),
  "Compact OLS" = existing(repair, "Repeat NII + compact"),
  "Compact OLS with 4Q revenue blend" = existing(repair, "Repeat NII + blend NIR with 4Q average"),
  "Compact OLS with 8Q revenue blend" = existing(repair, "Repeat NII + blend NIR with 8Q average"))
projected <- subset(noninterest, Method == "Projected market")
for (model in c("Trailing four mean", "Seasonal naive", "Previous compact, half change",
                "Split income only", "Split expense only", "Split income and expense")) {
  z <- pick(projected, model, "Horizon")
  controlled[[model]] <- parts(flat_nii, z$NIR, z$NIE)
}
stopifnot(all(vapply(controlled, function(z) identical(z$NII, flat_nii), logical(1))))
all_models <- c(controlled, list(
  "Direct rate-based NII + compact OLS" = existing(regime, "Direct NII macro + compact"),
  "Origin-anchored NII + compact OLS" = existing(repair, "Origin-anchored NII response + compact"),
  "Anchored NII + trailing four" = existing(regime, "Anchored NII + trailing four"),
  "Anchored NII + split non-interest" = existing(regime, "Anchored NII + split"),
  "Corrected selected OLS AR1" = existing(regime, "Corrected OLS AR1"),
  "Frozen interest and non-interest VAR" = existing(regime, "Legacy VAR")))

# A model-origin score averages horizons inside its own path first.
# Normalization then gives a late origin exactly twice the weight of an early one.
weights <- data.frame(Origin = origins, Later_Origin = late,
                      Equal = rep(1 / length(origins), length(origins)),
                      Late_Double = (1L + late) / (length(origins) + sum(late)),
                      Late_Only = late / sum(late))
actual <- with(reference, parts(Actual_NII, Actual_NIR, Actual_NIE))
stopifnot(all(actual$PPNR != 0), all(actual$NIR != 0), all(actual$NIE != 0))
score_path <- function(f, a) {
  pct <- function(name) mean(100 * abs(f[[name]] / a[[name]] - 1))
  c(PPNR_MAPE = pct("PPNR"), PPNR_MAE_USD_bn = mean(abs(f$PPNR - a$PPNR)),
    NIR_MAPE = pct("NIR"), NIE_MAPE = pct("NIE"),
    NII_MAE_USD_bn = mean(abs(f$NII - a$NII)),
    Net_Noninterest_MAE_USD_bn = mean(abs((f$NIR - f$NIE) - (a$NIR - a$NIE))))
}
horizon_sets <- list("1-9" = 1:9, "7-9" = 7:9)
path_scores <- do.call(rbind, lapply(names(all_models), function(model) {
  f <- all_models[[model]]
  do.call(rbind, lapply(names(horizon_sets), function(h) {
    do.call(rbind, lapply(origins, function(o) {
      rows <- reference$Origin == o & reference$Lead %in% horizon_sets[[h]]
      data.frame(Model = model, Origin = o, Horizons = h,
                 as.list(score_path(f[rows, ], actual[rows, ])))
    }))
  }))
}))
metric_cols <- setdiff(names(path_scores), c("Model", "Origin", "Horizons"))
weighted <- do.call(rbind, lapply(c("Equal", "Late_Double", "Late_Only"), function(scheme) {
  do.call(rbind, lapply(names(all_models), function(model) {
    do.call(rbind, lapply(names(horizon_sets), function(h) {
      z <- subset(path_scores, Model == model & Horizons == h)
      stopifnot(identical(z$Origin, weights$Origin))
      data.frame(Model = model, Horizons = h, Weighting = scheme,
                 Interest_Block = if (model %in% names(controlled)) "Repeat last" else "Modeled",
                 as.list(vapply(z[metric_cols], stats::weighted.mean, numeric(1), w = weights[[scheme]])))
    }))
  }))
}))
rank_table <- function(h, block) {
  z <- weighted[weighted$Horizons == h & weighted$Interest_Block %in% block, ]
  z$Rank <- ave(z$PPNR_MAPE, z$Weighting, FUN = rank, ties.method = "min")
  z[order(z$Weighting, z$Rank), ]
}
benchmarks <- subset(weighted, Horizons == "1-9" & Model == "Repeat last PPNR")
stopifnot(abs(benchmarks$PPNR_MAPE[benchmarks$Weighting == "Equal"] - 28.6852161031218) < 1e-8)
dir.create(out, showWarnings = FALSE, recursive = TRUE)
write.csv(weights, file.path(out, "origin_weights.csv"), row.names = FALSE)
write.csv(path_scores, file.path(out, "scores_by_origin.csv"), row.names = FALSE)
write.csv(weighted, file.path(out, "weighted_model_scores.csv"), row.names = FALSE)
print(rank_table("1-9", c("Repeat last", "Modeled"))[c("Weighting", "Rank", "Model", "PPNR_MAPE")],
      row.names = FALSE, digits = 4)
