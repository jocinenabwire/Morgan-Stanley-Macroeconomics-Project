# Deliberately stale-information sensitivity. Use forecasts made a full
# quarter earlier, then drop their first step and score the same nine targets.
source("research_training_20261122/followup/origin_model.R")
origin_ids <- 35:53
f <- do.call(rbind, lapply(origin_ids, function(o) {
  h <- 1:9
  future <- o + h
  normal <- precompute(o, date[future])$Forecast
  stale_long <- precompute(o - 1L, date[o + 0:9])$Forecast
  stale_nine <- precompute(o - 1L, date[o + 0:8])$Forecast
  stopifnot(max(abs(as.matrix(stale_long[1:9, names(bank)] - stale_nine[names(bank)]))) < 1e-8)
  stale <- stale_long[-1L, ]
  stopifnot(identical(normal$Date, stale$Date), identical(normal$Date, date[future]))
  ppnr <- function(a) with(a, II - IE + NIR - NIE)
  stats <- function(model, known_origin, path) {
    data.frame(Model = model, Origin = q[o], Latest_input_quarter = q[known_origin], Target = q[future],
               Lead = h, Actual = train$PPNR[future] / 1e6, Forecast = path)
  }
  rbind(stats("Challenger, origin inputs", o, ppnr(normal)),
        stats("Challenger, prior-quarter inputs", o - 1L, ppnr(stale)),
        stats("Repeat last, origin inputs", o, rep(train$PPNR[o] / 1e6, 9L)),
        stats("Repeat last, prior-quarter inputs", o - 1L, rep(train$PPNR[o - 1L] / 1e6, 9L)))
}))
stopifnot(max(f$Target) == "2024 Q2", all(f$Actual > 0), all(f$Latest_input_quarter <= f$Origin))
score <- function(z, scope) do.call(rbind, lapply(split(z, z$Model), function(d) {
  data.frame(Scope = scope, Model = d$Model[1L], Origins = length(unique(d$Origin)), Cells = nrow(d),
             MAPE = 100 * mean(abs(d$Forecast / d$Actual - 1)),
             MAE = mean(abs(d$Forecast - d$Actual)))
}))
s <- rbind(score(f, "Matched 19"), score(subset(f, Origin >= "2020 Q3"), "Later seven"),
           score(subset(f, Lead >= 7L), "Matched 19 Q7–9"))
write.csv(f, file.path(out, "reporting_delay_forecasts.csv"), row.names = FALSE)
write.csv(s, file.path(out, "reporting_delay_scores.csv"), row.names = FALSE)
print(s, digits = 5, row.names = FALSE)
