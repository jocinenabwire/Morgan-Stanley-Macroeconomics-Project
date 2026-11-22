# Compare the frozen candidate against persistence on identical training
# forecasts, including sensitivity to overlapping target quarters.
out <- "research_training_20261122/followup"
keys <- c("Origin", "Target", "Lead")
latest <- read.csv(file.path(out, "alfred_control_forecasts.csv"))
latest <- subset(latest, Model == "As-of credit and labor")
old <- read.csv(file.path(out, "stability_forecasts.csv"))
old <- subset(old, Model == "Repeat last PPNR")
names(old)[names(old) == "Forecast"] <- "Repeat_last"
paired <- merge(latest[c(keys, "PPNR", "PPNR_actual")], old[c(keys, "Repeat_last", "Actual")], by = keys)
stopifnot(nrow(paired) == 180L, !anyDuplicated(paired[keys]),
          max(abs(paired$Actual - paired$PPNR_actual)) < 1e-10,
          all(is.finite(paired$Repeat_last)), all(paired$Actual != 0))
paired$Candidate_APE <- 100 * abs(paired$PPNR / paired$Actual - 1)
paired$Benchmark_APE <- 100 * abs(paired$Repeat_last / paired$Actual - 1)
paired$Target_year <- substr(paired$Target, 1L, 4L)
compare <- function(y, group) {
  data.frame(Group = group, Cells = nrow(y), Origins = length(unique(y$Origin)),
             Target_quarters = length(unique(y$Target)),
             Candidate_MAPE = mean(y$Candidate_APE), Benchmark_MAPE = mean(y$Benchmark_APE),
             Candidate_MAE = mean(abs(y$PPNR - y$Actual)),
             Benchmark_MAE = mean(abs(y$Repeat_last - y$Actual)))
}
group <- function(y, col) do.call(rbind, lapply(split(y, y[[col]]), function(z) compare(z, z[[col]][1L])))
origins <- group(paired, "Origin")
horizons <- group(paired, "Lead")
later_horizons <- group(subset(paired, Origin >= "2020 Q3"), "Lead")
year <- do.call(rbind, lapply(sort(unique(paired$Target_year)), function(k) {
  compare(paired[paired$Target_year != k, ], paste("Exclude", k))
}))
calendar <- group(paired, "Target")
pooled <- compare(paired, "Equal weight per origin and lead")
pooled <- rbind(pooled, transform(pooled, Group = "Equal weight per calendar quarter",
                 Candidate_MAPE = mean(calendar$Candidate_MAPE), Benchmark_MAPE = mean(calendar$Benchmark_MAPE),
                 Candidate_MAE = mean(calendar$Candidate_MAE), Benchmark_MAE = mean(calendar$Benchmark_MAE)))
write.csv(origins, file.path(out, "frozen_stability_by_origin.csv"), row.names = FALSE)
write.csv(horizons, file.path(out, "frozen_stability_by_lead.csv"), row.names = FALSE)
write.csv(later_horizons, file.path(out, "frozen_stability_by_lead_later.csv"), row.names = FALSE)
write.csv(year, file.path(out, "frozen_stability_leave_year_out.csv"), row.names = FALSE)
write.csv(pooled, file.path(out, "frozen_stability_pooled.csv"), row.names = FALSE)
print(pooled, digits = 5, row.names = FALSE)
cat("Origin wins on MAPE:", sum(origins$Candidate_MAPE < origins$Benchmark_MAPE),
    "of", nrow(origins), "\n")
print(horizons[7:9, ], digits = 5, row.names = FALSE)
