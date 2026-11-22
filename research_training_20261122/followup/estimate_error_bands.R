# Training illustration only. Dependence and the limited calibration sample
# prevent interpreting the chosen empirical bands as guaranteed coverage.
out <- "research_training_20261122/followup"
f <- read.csv(file.path(out, "stability_forecasts.csv"))
models <- c("Repeat last PPNR", "GDP-gap revenue average", "Operating-cost bridge",
            "Direct operating margin", "Equal cost and operating-margin forecasts")
fields <- c("Model", "Origin", "Target", "Lead", "Actual", "Forecast")
f <- subset(f, Model %in% models)[fields]
current_name <- "GDP, credit and labor vintages"
current <- read.csv(file.path(out, "alfred_control_forecasts.csv"))
current <- subset(current, Model == "As-of credit and labor")
f <- rbind(f, data.frame(Model = current_name, current[c("Origin", "Target", "Lead")],
                        Actual = current$PPNR_actual, Forecast = current$PPNR))
models <- c(models, current_name)
origins <- sort(unique(f$Origin))
target_end <- tapply(f$Target, f$Origin, max)
stopifnot(length(origins) == 20L, max(f$Target) == "2024 Q2", all(table(f$Model) == 180L))
f$Residual <- f$Actual - f$Forecast
calibrate <- function(x, nominal) {
  n <- length(x)
  k <- ceiling((n + 1L) * nominal - 1e-10)
  if (n < 5L || k > n) return(NA_real_)
  sort(abs(x))[k]
}
calibrate_origin <- function(o, model) {
  completed <- origins[target_end[origins] <= o]
  if (length(completed) < 5L) return(NULL)
  locked <- subset(f, Origin %in% completed & Model == model)
  current <- subset(f, Origin == o & Model == model)
  stopifnot(max(locked$Target) <= o, nrow(current) == 9L)
  past <- split(locked$Residual, locked$Lead)
  path_bias <- tapply(locked$Residual, locked$Origin, sum)
  for_nominal <- function(nominal) {
    widths <- vapply(past, calibrate, 0.0, nominal = nominal)
    quarterly <- data.frame(Model = model, Origin = o, Horizon = current$Lead,
                           Target = current$Target, Calibration_paths = length(completed),
                           Nominal = nominal, Actual = current$Actual, Forecast = current$Forecast,
                           Half_width = widths[as.character(current$Lead)])
    cumulative <- data.frame(Model = model, Origin = o, Horizon = 0L,
                             Target = max(current$Target), Calibration_paths = length(completed),
                             Nominal = nominal, Actual = sum(current$Actual), Forecast = sum(current$Forecast),
                             Half_width = calibrate(path_bias, nominal))
    rbind(quarterly, cumulative)
  }
  do.call(rbind, lapply(c(.8, .9), for_nominal))
}
intervals <- do.call(rbind, lapply(models, function(m) {
  do.call(rbind, lapply(origins, calibrate_origin, model = m))
}))
intervals$Lower <- intervals$Forecast - intervals$Half_width
intervals$Upper <- intervals$Forecast + intervals$Half_width
intervals$Covered <- abs(intervals$Actual - intervals$Forecast) <= intervals$Half_width
intervals$Type <- ifelse(intervals$Horizon == 0L, "Cumulative 9Q", "Quarterly")
score <- function(z) {
  groups <- split(z, list(z$Nominal, z$Model, z$Type), drop = TRUE)
  do.call(rbind, lapply(groups, function(d) {
    valid <- !is.na(d$Covered)
    data.frame(Model = d$Model[1L], Nominal = d$Nominal[1L], Type = d$Type[1L],
               Origins = length(unique(d$Origin[valid])), Observations = sum(valid),
               Coverage = mean(d$Covered[valid]), Mean_half_width_USD_bn = mean(d$Half_width[valid]))
  }))
}
s <- score(intervals)
write.csv(intervals, file.path(out, "training_empirical_bands.csv"), row.names = FALSE)
write.csv(s, file.path(out, "training_empirical_coverage.csv"), row.names = FALSE)
print(s, digits = 4, row.names = FALSE)

# For the saved fixed forecasts, every training calibration path has
# finished by 2024 Q2. No holdout outcomes enter these descriptive ranges.
saved <- read.csv(file.path(out, "frozen_macro_vintage_forecasts_2024Q2.csv"))
point <- subset(saved, Model == current_name)
point$PPNR <- with(point, II - IE + NIR - NIE)
history <- subset(f, Model == current_name)
errors_by_lead <- split(history$Residual, history$Lead)
path_error <- tapply(history$Residual, history$Origin, sum)
stopifnot(nrow(point) == 9L, length(path_error) == 20L)
range <- do.call(rbind, lapply(c(.8, .9), function(nominal) {
  width <- vapply(errors_by_lead, calibrate, 0.0, nominal = nominal)
  prediction <- c(point$PPNR, sum(point$PPNR))
  half_width <- c(width, calibrate(path_error, nominal))
  data.frame(Nominal = nominal, Horizon = c(1:9, 0L), Date = c(point$Date, tail(point$Date, 1L)),
             Type = c(rep("Quarterly", 9L), "Cumulative 9Q"), Point = prediction,
             Lower = prediction - half_width, Upper = prediction + half_width)
}))
write.csv(range, file.path(out, "frozen_forecast_empirical_ranges.csv"), row.names = FALSE)
