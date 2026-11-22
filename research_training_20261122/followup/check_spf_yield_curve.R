# Evaluate the Philadelphia Fed's median forecast of the Treasury spread.
# Keep the short-rate path and all four fitted component equations fixed.
source("research_training_20261122/followup/origin_model.R")
source(file.path(out, "alfred_control_inputs.R"))
survey <- read.csv(file.path(out, "spf_yield_spreads.csv"))
survey$Origin <- with(survey, paste(Year, paste0("Q", Quarter)))
stopifnot(identical(survey$Origin, q[c(34:53, 62L)]))
curve <- function(o, targets) {
  s <- survey[survey$Origin == q[o], ]
  years <- as.integer(format(targets, "%Y")) - s$Year
  as.numeric(s[1L, c(paste0("SPR", 3:6), paste0("SPR", LETTERS[1L + years[5:9]]))])
}
forecast <- function(o) {
  targets <- o + 1:9
  ctrl <- quarterly_controls(o)
  paths <- list("Constant spread" = rep(term[o], 9L), "SPF median spread" = curve(o, date[targets]))
  do.call(rbind, lapply(names(paths), function(id) {
    f <- precompute(o, date[targets], origin_controls = ctrl, future_term_path = paths[[id]])$Forecast
    data.frame(Model = id, Origin = q[o], Target = q[targets], Lead = 1:9, Spread = paths[[id]],
               Actual_spread = term[targets], II = f$II, IE = f$IE,
               Actual_II = bank$II[targets], Actual_IE = bank$IE[targets],
               PPNR = with(f, II - IE + NIR - NIE), Actual_PPNR = train$PPNR[targets] / 1e6)
  }))
}
f <- do.call(rbind, lapply(34:53, forecast))
stopifnot(nrow(f) == 360L, max(f$Target) == "2024 Q2", all(is.finite(f$Spread)))
score <- function(data, scope) do.call(rbind, lapply(split(data, data$Model), function(x) {
  data.frame(Scope = scope, Model = x$Model[1L], Cells = nrow(x),
             Spread_MAE = mean(abs(x$Spread - x$Actual_spread)),
             II_MAE = mean(abs(x$II - x$Actual_II)), IE_MAE = mean(abs(x$IE - x$Actual_IE)),
             Net_MAE = mean(abs((x$II - x$IE) - (x$Actual_II - x$Actual_IE))),
             PPNR_MAPE = 100 * mean(abs(x$PPNR / x$Actual_PPNR - 1)),
             PPNR_MAE = mean(abs(x$PPNR - x$Actual_PPNR)))
}))
scores <- rbind(score(f, "All 20"), score(subset(f, Lead >= 7L), "All 20 Q7–9"),
                score(subset(f, Origin >= "2020 Q3"), "Later seven"),
                score(subset(f, Origin >= "2020 Q3" & Lead >= 7L), "Later seven Q7–9"))
write.csv(f, file.path(out, "spf_yield_curve_forecasts.csv"), row.names = FALSE)
write.csv(scores, file.path(out, "spf_yield_curve_scores.csv"), row.names = FALSE)
print(scores, digits = 4, row.names = FALSE)
