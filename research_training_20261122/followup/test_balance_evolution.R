# Check whether forecasting the asset/funding scale improves the rate model.
# Both the asset drift and the funding ratio use origin-only observations.
source("research_training_20261122/followup/origin_model.R")
source(file.path(out, "alfred_control_inputs.R"))
methods <- c("Frozen balances", "Growing gross exposures, frozen net scale",
             "Growing exposures and margin base", "Growing independent gross lines")

balance_path <- function(o) {
  known <- seq_len(o)
  asset_drift <- .5 * median(tail(diff(log(assets[known])), 16L))
  asset_path <- assets[o] * exp(asset_drift * (1:9))
  capital_share <- 1 - liabilities[known] / assets[known]
  stopifnot(all(capital_share > 0 & capital_share < 1), min(asset_path) > 0)
  share <- plogis(project(qlogis(capital_share), steps = 9L, p = 1L))
  list(Assets = asset_path, Liabilities = asset_path * (1 - share))
}

one_origin <- function(o) {
  target <- o + 1:9
  current <- precompute(o, date[target], origin_controls = quarterly_controls(o))
  f <- current$Forecast
  b <- balance_path(o)
  known <- seq_len(o)
  present <- cbind(Short = short[known], Term = term[known])
  path <- cbind(Short = current$Rate, Term = rep(term[o], 9L))
  independent_ii <- project_interest_ratio(400 * bank$II[known] / assets[known], present, path, o) * b$Assets / 400
  independent_ie <- project_interest_ratio(400 * bank$IE[known] / liabilities[known], present, path, o) * b$Liabilities / 400
  midpoint <- (independent_ii + independent_ie) / 2
  margin <- f$II - f$IE
  growth_margin <- margin * b$Assets / assets[o]
  do.call(rbind, lapply(seq_along(methods), function(j) {
    ii <- switch(j, f$II, midpoint + margin / 2, midpoint + growth_margin / 2, independent_ii)
    ie <- switch(j, f$IE, midpoint - margin / 2, midpoint - growth_margin / 2, independent_ie)
    n <- ii - ie
    expense <- f$NIE + .25 * current$Compensation_share * (n - margin)
    p <- n + f$NIR - expense
    data.frame(Model = methods[j], Origin = q[o], Target = q[target], Lead = 1:9,
               Asset = if (j == 1L) assets[o] else b$Assets, Asset_actual = assets[target],
               Liability = if (j == 1L) liabilities[o] else b$Liabilities, Liability_actual = liabilities[target],
               II = ii, II_actual = bank$II[target], IE = ie, IE_actual = bank$IE[target],
               Net = n, Net_actual = with(bank[target, ], II - IE),
               PPNR = p, PPNR_actual = train$PPNR[target] / 1e6)
  }))
}
f <- do.call(rbind, lapply(34:53, one_origin))
stopifnot(nrow(f) == 720L, max(f$Target) == "2024 Q2", min(f$II, f$IE) > 0)
score <- function(d, scope) do.call(rbind, lapply(split(d, d$Model), function(m) {
  data.frame(Scope = scope, Model = m$Model[1L], Cells = nrow(m),
             Asset_MAE = mean(abs(m$Asset - m$Asset_actual)),
             Liability_MAE = mean(abs(m$Liability - m$Liability_actual)),
             II_MAE = mean(abs(m$II - m$II_actual)), IE_MAE = mean(abs(m$IE - m$IE_actual)),
             Net_MAE = mean(abs(m$Net - m$Net_actual)),
             PPNR_MAPE = 100 * mean(abs(m$PPNR / m$PPNR_actual - 1)),
             PPNR_MAE = mean(abs(m$PPNR - m$PPNR_actual)))
}))
scores <- rbind(score(f, "All 20"), score(subset(f, Lead >= 7L), "All 20 Q7–9"),
                score(subset(f, Origin >= "2020 Q3"), "Later seven"),
                score(subset(f, Origin >= "2020 Q3" & Lead >= 7L), "Later seven Q7–9"))
write.csv(f, file.path(out, "balance_evolution_forecasts.csv"), row.names = FALSE)
write.csv(scores, file.path(out, "balance_evolution_scores.csv"), row.names = FALSE)
print(scores, digits = 4, row.names = FALSE)
