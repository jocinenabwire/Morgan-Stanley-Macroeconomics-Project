# Generate a frozen 2024 Q2 path without reading the holdout outcomes.
source("research_training_20261122/followup/origin_model.R")

# Re-run the exact forecast assembly over the original rolling dates before
# producing the separate final-origin path. Validation files use training only.
check <- read.csv(file.path(out, "gdp_vintage_forecasts.csv"))
check <- subset(check, Model == "GDP gap average" & Vintage == "As-published GDP")
net_check <- read.csv(file.path(out, "net_interest_forecasts.csv"))
net_check <- subset(net_check, Model == "SPF short / 25% margin changes")
stopifnot(max(check$Target) == "2024 Q2", max(net_check$Target) == "2024 Q2")
max_delta <- 0
for (o in 34:53) {
  run <- precompute(o, date[o + 1:9])$Forecast
  expected <- subset(check, Origin == q[o])
  interest <- subset(net_check, Origin == q[o])
  ppnr <- with(run, II - IE + NIR - NIE)
  delta <- max(abs(run$NIR - expected$NIR_forecast), abs(ppnr - expected$PPNR_with_compensation),
               abs(run$II - interest$Forecast_II), abs(run$IE - interest$Forecast_IE))
  max_delta <- max(delta, max_delta)
}
stopifnot(max_delta < 1e-7)

targets <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L
result <- precompute(62L, targets)
challenger <- result$Forecast
last <- bank[rep(62L, 9L), ]
final <- rbind(data.frame(Model = "Vintage GDP and operating-cost bridge", challenger),
               data.frame(Model = "Carry-forward components", Date = targets, last))
stopifnot(all(is.finite(as.matrix(final[, names(bank)]))),
          all(as.matrix(final[, names(bank)]) > 0), nrow(final) == 18L)
write.csv(final, file.path(out, "frozen_forecasts_2024Q2.csv"), row.names = FALSE)
summary <- aggregate(final[names(bank)], list(Model = final$Model), sum)
summary$NII <- with(summary, II - IE)
summary$PPNR <- with(summary, NII + NIR - NIE)
write.csv(summary, file.path(out, "frozen_forecast_totals.csv"), row.names = FALSE)
print(summary, digits = 6, row.names = FALSE)
cat(sprintf("Historical path reconstruction maximum difference = %.3g billion.\n", max_delta))
