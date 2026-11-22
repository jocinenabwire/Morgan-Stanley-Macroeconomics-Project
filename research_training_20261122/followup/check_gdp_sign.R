# Test one economic sign guardrail without adding new explanatory variables.
source("research_training_20261122/followup/origin_model.R")
sig <- do.call(rbind, lapply(34:53, function(o) {
  future <- o + 1:9
  unrestricted <- precompute(o, date[future])
  constrained <- precompute(o, date[future], nonnegative_gdp = TRUE)
  stopifnot(all(constrained$GDP_weight >= 0))
  bind <- function(model, forecasts) {
    f <- forecasts$Forecast
    data.frame(Model = model, Origin = q[o], Target = q[future], Lead = 1:9,
               Trend_gap_beta = forecasts$GDP_weight[["2% gap change"]],
               Hamilton_beta = forecasts$GDP_weight[["Hamilton"]],
               NIR_forecast = f$NIR, NIR_actual = bank$NIR[future],
               PPNR_forecast = with(f, II - IE + NIR - NIE), PPNR_actual = train$PPNR[future] / 1e6)
  }
  rbind(bind("Unrestricted GDP", unrestricted), bind("Nonnegative GDP slope", constrained))
}))
stopifnot(max(sig$Target) == "2024 Q2")
score <- function(x, label) do.call(rbind, lapply(split(x, x$Model), function(d) {
  data.frame(Scope = label, Model = d$Model[1L], Cells = nrow(d),
             NIR_MAPE = 100 * mean(abs(d$NIR_forecast / d$NIR_actual - 1)),
             PPNR_MAPE = 100 * mean(abs(d$PPNR_forecast / d$PPNR_actual - 1)),
             PPNR_MAE = mean(abs(d$PPNR_forecast - d$PPNR_actual)))
}))
results <- rbind(score(sig, "All 20"), score(subset(sig, Origin >= "2020 Q3"), "Later seven"),
                 score(subset(sig, Lead >= 7L), "All 20 Q7–9"))
last <- nrow(bank)
target_dates <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L
as_of <- gdp[gdp$Vintage == q[last], c("Quarter", "Real_GDP")]
base_path <- project(diff1(100 * log(as_of$Real_GDP)), steps = 10L)
shock <- base_path + c(0, rep(.5, 4L), rep(0, 5L))
responses <- do.call(rbind, lapply(c(FALSE, TRUE), function(constrained) {
  base <- precompute(last, target_dates, future_gdp_growth = base_path, nonnegative_gdp = constrained)
  alt <- precompute(last, target_dates, future_gdp_growth = shock, nonnegative_gdp = constrained)
  change <- colSums(alt$Forecast[names(bank)] - base$Forecast[names(bank)])
  data.frame(Nonnegative_GDP = constrained,
             Trend_gap_beta = base$GDP_weight[["2% gap change"]],
             Hamilton_beta = base$GDP_weight[["Hamilton"]],
             NIR_change_USD_bn = change[["NIR"]], NIE_change_USD_bn = change[["NIE"]],
             PPNR_change_USD_bn = change[["NIR"]] - change[["NIE"]])
}))
write.csv(sig, file.path(out, "gdp_sign_forecasts.csv"), row.names = FALSE)
write.csv(results, file.path(out, "gdp_sign_scores.csv"), row.names = FALSE)
write.csv(responses, file.path(out, "gdp_sign_stress_sensitivity.csv"), row.names = FALSE)
print(results, digits = 5, row.names = FALSE)
print(responses, digits = 5, row.names = FALSE)
