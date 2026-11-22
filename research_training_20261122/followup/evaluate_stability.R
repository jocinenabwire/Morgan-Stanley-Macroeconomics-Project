# Run after the three follow-up experiments. Uses saved training predictions only.
out <- "research_training_20261122/followup"
load_forecasts <- function(filename, mapping) {
  z <- read.csv(file.path(out, filename))
  z <- subset(z, Series == "PPNR" & Model %in% names(mapping))
  z$Model <- unname(mapping[z$Model])
  z[c("Model", "Origin", "Target", "Lead", "Actual", "Forecast")]
}
direct <- c("Repeat last PPNR" = "Repeat last PPNR",
            "Archived repeat-interest hybrid" = "Prior repeat-interest hybrid",
            "Direct dollar plus macro + GDP average" = "Direct revenue blend")
operating <- c("GDP-gap average / repeat rates" = "GDP-gap revenue average",
               "GDP-gap average / damped margin" = "Damped net margin",
               "25% compensation and inflation costs" = "Operating-cost bridge",
               "25% direct net operating contribution" = "Direct operating margin")
f <- rbind(load_forecasts("direct_forecasts.csv", direct),
           load_forecasts("operating_margin_forecasts.csv", operating))
stopifnot(max(f$Target) == "2024 Q2", all(f$Origin < f$Target),
          all(table(f$Model) == 180L), all(f$Actual > 0),
          !anyDuplicated(f[c("Model", "Origin", "Lead")]))

pick <- c("Operating-cost bridge", "Direct operating margin")
# Fixed sensitivity: equal weights between the two component-based ideas.
a <- subset(f, Model == pick[1L])
b <- subset(f, Model == pick[2L])
keys <- c("Origin", "Target", "Lead", "Actual")
stopifnot(identical(unname(as.matrix(a[keys])), unname(as.matrix(b[keys]))))
a$Model <- "Equal cost and operating-margin forecasts"
a$Forecast <- (a$Forecast + b$Forecast) / 2
f <- rbind(f, a)
benchmark <- "Repeat last PPNR"
challenger <- "GDP-gap revenue average"
f$AE <- abs(f$Forecast - f$Actual)
f$APE <- 100 * f$AE / abs(f$Actual)
f$Bias <- f$Forecast - f$Actual
ref <- f[f$Model == benchmark, c("Origin", "Target", "Lead", "Actual", "AE", "APE")]
names(ref)[5:6] <- c("Benchmark_AE", "Benchmark_APE")
f <- merge(f, ref, by = c("Origin", "Target", "Lead", "Actual"), sort = FALSE)
best <- f[f$Model == challenger, c("Origin", "Target", "Lead", "Actual", "AE", "APE")]
names(best)[5:6] <- c("GDP_Average_AE", "GDP_Average_APE")
f <- merge(f, best, by = c("Origin", "Target", "Lead", "Actual"), sort = FALSE)
stopifnot(nrow(f) == 180L * length(unique(f$Model)))

score <- function(data, label, weight_by_quarter = FALSE) {
  do.call(rbind, lapply(split(data, data$Model), function(x) {
    mean_loss <- if (weight_by_quarter) function(k) mean(tapply(k, x$Target, mean)) else mean
    data.frame(Scope = label, Model = x$Model[1L], Origins = length(unique(x$Origin)),
               Quarters = length(unique(x$Target)), Cells = nrow(x),
               MAPE = mean_loss(x$APE), MAE = mean_loss(x$AE), Bias = mean_loss(x$Bias),
               MAPE_Delta_vs_repeat_last = mean_loss(x$APE - x$Benchmark_APE),
               MAPE_Delta_vs_GDP = mean_loss(x$APE - x$GDP_Average_APE),
               MAE_Delta_vs_GDP = mean_loss(x$AE - x$GDP_Average_AE))
  }))
}
scopes <- list(
  "All 20" = f,
  "Later seven" = subset(f, Origin >= "2020 Q3"),
  "All 20 Q7–9" = subset(f, Lead >= 7L),
  "Later seven Q7–9" = subset(f, Origin >= "2020 Q3" & Lead >= 7L),
  "All 20, actual PPNR above $2bn" = subset(f, Actual > 2),
  "Initial tightening outcomes 2017 Q3–2018 Q4" = subset(f, Target <= "2018 Q4"),
  "Pandemic onset 2020" = subset(f, startsWith(Target, "2020")),
  "Later tightening outcomes 2022 Q2–2023 Q3" = subset(f, Target >= "2022 Q2" & Target <= "2023 Q3")
)
res <- do.call(rbind, c(lapply(names(scopes), function(l) score(scopes[[l]], l)),
                      list(score(f, "Equal weight per target quarter", weight_by_quarter = TRUE))))
leave_year <- do.call(rbind, lapply(unique(substr(f$Target, 1L, 4L)), function(year) {
  score(subset(f, !startsWith(Target, year)), paste("Exclude target year", year))
}))
by_origin <- do.call(rbind, lapply(sort(unique(f$Origin)), function(o) {
  score(f[f$Origin == o, ], o)
}))
by_target <- do.call(rbind, lapply(sort(unique(f$Target)), function(t) {
  score(f[f$Target == t, ], t)
}))

# Historical replay of a rolling selection rule, restricted to complete
# nine-quarter outcomes that arrived by the next origin.
origin_end <- tapply(f$Target, f$Origin, max)
origins <- sort(names(origin_end))
mature <- lapply(origins, function(o) origins[origin_end[origins] <= o])
names(mature) <- origins
rank_one <- function(o, loss) {
  known <- mature[[o]]
  if (length(known) < 5L) return(NULL)
  history <- by_origin[by_origin$Scope %in% known & by_origin$Model != benchmark, ]
  stopifnot(all(origin_end[history$Scope] <= o))
  best <- tapply(history[[loss]], history$Model, mean)
  name <- names(which.min(best))
  row <- by_origin[by_origin$Scope == o & by_origin$Model == name, ]
  data.frame(Loss = loss, Origin = o, Completed_paths = length(known), Selected_model = name,
             MAPE = row$MAPE, MAE = row$MAE,
             Repeat_MAPE = by_origin$MAPE[by_origin$Scope == o & by_origin$Model == benchmark],
             GDP_Average_MAPE = by_origin$MAPE[by_origin$Scope == o & by_origin$Model == challenger])
}
chronological <- do.call(rbind, c(lapply(origins, rank_one, loss = "MAPE"), lapply(origins, rank_one, loss = "MAE")))
write.csv(res, file.path(out, "stability_scorecard.csv"), row.names = FALSE)
write.csv(leave_year, file.path(out, "leave_target_year_out.csv"), row.names = FALSE)
write.csv(by_origin, file.path(out, "stability_by_origin.csv"), row.names = FALSE)
write.csv(by_target, file.path(out, "stability_by_target.csv"), row.names = FALSE)
write.csv(chronological, file.path(out, "rolling_selection_audit.csv"), row.names = FALSE)
write.csv(f, file.path(out, "stability_forecasts.csv"), row.names = FALSE)
print(subset(res, Scope %in% c("All 20","Later seven","Later seven Q7–9","Equal weight per target quarter"))[
        , c("Scope","Model","MAPE","MAE")], row.names = FALSE, digits = 5)
