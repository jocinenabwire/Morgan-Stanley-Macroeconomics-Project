# Compare the frozen repeat-interest/compact OLS hybrid with repeat-last PPNR.
# Run from the project root with Rscript or source this file in RStudio.
source("OLS_origin_predictors.R")

window <- 32L
out <- file.path("results", "ppnr_repeat_interest_holdout")
train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
test <- read.csv("data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv", check.names = FALSE)
raw <- rbind(train, test)
dates <- as.Date(raw$Date)
year <- as.integer(format(dates, "%Y"))
q <- 1L + (as.integer(format(dates, "%m")) - 1L) %/% 3L
quarters <- paste(year, paste0("Q", q))
stopifnot(nrow(train) == 62L, nrow(test) == 9L, quarters[nrow(train)] == "2024 Q2",
          tail(quarters, 1L) == "2026 Q3", all(diff(4L * year + q) == 1L))

names_y9c <- c(II = "Total interest income", IE = "Total interest expense",
               NIR = "Total noninterest income", NIE = "Total noninterest expense")
bank <- setNames(raw[unname(names_y9c)] / 1e6, names(names_y9c))
bank$NII <- with(bank, II - IE)
bank$PPNR <- with(bank, NII + NIR - NIE)
stopifnot(max(abs(bank$NII - raw[["Net interest income"]] / 1e6)) < 1e-9,
          max(abs(bank$PPNR - raw$PPNR / 1e6)) < 1e-9)

# At each later origin we use the outcomes and macro observations through
# that quarter only. The five extra macro rows are the archived Fed Actuals.
origin_rows <- seq.int(nrow(train), nrow(raw) - 4L)
macro_training <- read_ppnr_origin_sources(quarters[seq_len(nrow(train))])$Macroeconomic
macro_update <- read.csv("data_splits/rolling_test_inputs/fed_2026_historic_2024Q3_2025Q3.csv",
                         check.names = FALSE)
stopifnot(all(macro_update[["Scenario Name"]] == "Actual"),
          identical(macro_update$Date, quarters[(nrow(train) + 1L):max(origin_rows)]))
drivers <- c(NIR = "Dow Jones Total Stock Market Index (Level)",
             NIE = "Commercial Real Estate Price Index (Level)")
macro <- rbind(macro_training[c("Date", unname(drivers))], macro_update[c("Date", unname(drivers))])
stopifnot(identical(macro$Date, quarters[seq_len(max(origin_rows))]))

# Same undamped specification as the training hybrid. Refitting does not
# change the model terms. Future stock and CRE levels are held flat, so the
# market regressor is zero at every forecast step.
project_noninterest <- function(level, market, form, horizon) {
  stopifnot(length(level) == length(market), length(level) >= window + 2L)
  change <- ppnr_transform_predictor(level, "Difference")
  predictor <- ppnr_transform_predictor(market, form)
  lag_change <- c(NA_real_, head(change, -1L))
  rows <- tail(seq_along(level), window)
  model <- stats::lm.fit(cbind(Intercept = 1, Market = predictor[rows], Lag = lag_change[rows]),
                         change[rows])
  beta <- model$coefficients
  stopifnot(model$rank == 3L, all(is.finite(beta)), abs(beta[["Lag"]]) < 1)
  previous_change <- tail(change, 1L)
  future_change <- numeric(horizon)
  for (lead in seq_len(horizon)) {
    previous_change <- beta[["Intercept"]] + beta[["Lag"]] * previous_change
    future_change[lead] <- previous_change
  }
  tail(level, 1L) + cumsum(future_change)
}
forecast_path <- function(history, markets, horizon) {
  final <- tail(history, 1L)
  data.frame(Forecast_II = final$II, Forecast_IE = final$IE,
    Forecast_NIR = project_noninterest(history$NIR, markets[[drivers[["NIR"]]]], "LogGrowth", horizon),
    Forecast_NIE = project_noninterest(history$NIE, markets[[drivers[["NIE"]]]], "Difference", horizon),
    Repeat_Last_PPNR = final$PPNR)
}
forecasts <- do.call(rbind, lapply(origin_rows, function(origin) {
  horizon <- nrow(bank) - origin
  history <- seq_len(origin)
  path <- forecast_path(bank[history, ], macro[history, ], horizon)
  path$Forecast_NII <- with(path, Forecast_II - Forecast_IE)
  path$Forecast_PPNR <- with(path, Forecast_NII + Forecast_NIR - Forecast_NIE)
  data.frame(Origin = quarters[origin], Fit_Start = quarters[origin - window + 1L],
             Forecast_Length = horizon, Lead = seq_len(horizon),
             Target = quarters[origin + seq_len(horizon)], path, row.names = NULL)
}))

# Bring in actual outcomes to score the previously built forecast paths.
actual <- bank[match(forecasts$Target, quarters), ]
rownames(actual) <- NULL
names(actual) <- paste0("Actual_", names(actual))
forecasts <- cbind(forecasts, actual)
stopifnot(nrow(forecasts) == sum(4:9),
          all(forecasts$Target > forecasts$Origin), all(forecasts$Actual_PPNR != 0),
          all(is.finite(as.matrix(forecasts[startsWith(names(forecasts), "Forecast_")]))))
path_scores <- do.call(rbind, lapply(origin_rows, function(o) {
  path <- forecasts[forecasts$Origin == quarters[o], ]
  hybrid_error <- path$Forecast_PPNR - path$Actual_PPNR
  last_error <- path$Repeat_Last_PPNR - path$Actual_PPNR
  stopifnot(nrow(path) == nrow(bank) - o, tail(path$Target, 1L) == tail(quarters, 1L),
            all(path$Forecast_II == bank$II[o]), all(path$Forecast_IE == bank$IE[o]))
  data.frame(Origin = quarters[o], First_Target = path$Target[1L],
             Last_Target = tail(path$Target, 1L), Quarters = nrow(path),
             Hybrid_MAPE = mean(100 * abs(hybrid_error / path$Actual_PPNR)),
             Repeat_Last_MAPE = mean(100 * abs(last_error / path$Actual_PPNR)),
             Hybrid_MAE_USD_bn = mean(abs(hybrid_error)),
             Repeat_Last_MAE_USD_bn = mean(abs(last_error)))
}))

plot_holdout <- function(forecasts, scores) {
  dark <- "#1B2D41"
  muted <- "#566678"
  blue <- "#1B6B9A"
  gray <- "#8090A3"
  grid <- "#E0E7EE"
  goal <- "#9B653F"
  old <- par(oma = c(4.2, .5, 4.2, .5))
  layout(matrix(1:2, nrow = 1), widths = c(1.11, 1))
  on.exit({layout(matrix(1)); par(old)})
  par(mar = c(5.05, 4.48, 3.0, 1.2), las = 1)

  full <- forecasts[forecasts$Forecast_Length == 9L, ]
  x <- full$Lead
  values <- range(full$Actual_PPNR, full$Forecast_PPNR)
  y_limits <- c(floor(values[1L] - .4), ceiling(values[2L] + .75))
  plot(x, full$Actual_PPNR, type = "n", axes = FALSE, bty = "n",
       ylim = y_limits, xlab = "", ylab = "")
  abline(h = axTicks(2), col = grid)
  axis(2, col.axis = muted, col.ticks = grid, cex.axis = .82)
  axis(1, at = x, labels = full$Target, tick = FALSE, col.axis = muted, cex.axis = .75)
  lines(x, full$Actual_PPNR, type = "o", col = dark, pch = 16, cex = .75, lwd = 2.5)
  lines(x, full$Forecast_PPNR, type = "o", col = blue, pch = 16, cex = .75, lwd = 2.5)
  legend("topleft", legend = c("FR Y-9C actual", "Hybrid forecast"), col = c(dark, blue),
         lwd = 2.5, pch = 16, pt.cex = .7, bty = "n", text.col = dark, cex = .88, ncol = 2L)
  title("PPNR forecast from 2024 Q2", adj = 0, line = .8, col.main = dark)
  mtext("PPNR (USD billions)", side = 2, line = 2.8, cex = .87, col = muted, las = 0)
  mtext("Target quarter", side = 1, line = 2.3, cex = .85, col = muted)

  par(mar = c(5.05, 4.17, 3.0, 1.1))
  x <- seq_len(nrow(scores))
  upper <- max(scores$Hybrid_MAPE, scores$Repeat_Last_MAPE, 25)
  plot(x, scores$Hybrid_MAPE, type = "n", xlim = c(.45, max(x) + .55),
       ylim = c(0, max(upper + 8, upper * 1.29)), axes = FALSE, bty = "n", xlab = "", ylab = "", yaxs = "i")
  abline(h = axTicks(2), col = grid)
  offset <- .18
  width <- .14
  rect(x - offset - width, 0, x - offset + width, scores$Hybrid_MAPE, col = blue, border = NA)
  rect(x + offset - width, 0, x + offset + width, scores$Repeat_Last_MAPE, col = gray, border = NA)
  abline(h = 25, col = goal, lty = 2, lwd = 1)
  text(x - offset, scores$Hybrid_MAPE, sprintf("%.1f", scores$Hybrid_MAPE), pos = 3,
       offset = .28, cex = .7, col = dark)
  text(x + offset, scores$Repeat_Last_MAPE, sprintf("%.1f", scores$Repeat_Last_MAPE), pos = 3,
       offset = .28, cex = .7, col = dark)
  axis(2, col.axis = muted, col.ticks = grid, cex.axis = .82)
  axis(1, at = x, labels = sprintf("%dQ\n%s", scores$Quarters, scores$Origin),
       tick = FALSE, col.axis = muted, cex.axis = .79)
  legend("topleft", legend = c("Hybrid", "Repeat last PPNR", "25% target"),
         pch = c(15L, 15L, NA_integer_), lty = c(NA, NA, 2), col = c(blue, gray, goal),
         ncol = 3L, bty = "n", text.col = dark, pt.cex = 1.1, cex = .77)
  title("MAPE for each forecast path", adj = 0, line = .8, col.main = dark)
  mtext("PPNR MAPE (%)", side = 2, line = 2.6, cex = .87, col = muted, las = 0)
  mtext("Forecast length and origin", side = 1, line = 3.35, cex = .84, col = muted)

  mtext("Morgan Stanley  |  Hybrid PPNR holdout", side = 3, outer = TRUE,
        adj = .012, line = 2.05, cex = 1.42, font = 2, col = dark)
  mtext("Repeat gross interest income and expense  ·  Forecast non-interest income and expense with 32-quarter OLS fits",
        side = 3, outer = TRUE, adj = .012, line = .62, cex = .86, col = muted)
  mtext("All paths end in 2026 Q3. Each bar uses the errors from one forecast origin over its own path. Target quarters overlap across paths.",
        side = 1, outer = TRUE, adj = .012, line = 1.82, cex = .79, col = muted)
  mtext("Historical test using the archived FR Y-9C and Fed Actual data available through each origin in the dataset.",
        side = 1, outer = TRUE, adj = .012, line = .52, cex = .79, col = muted)
}
dir.create(out, recursive = TRUE, showWarnings = FALSE)
write.csv(forecasts, file.path(out, "forecasts.csv"), row.names = FALSE)
write.csv(path_scores, file.path(out, "path_scores.csv"), row.names = FALSE)
png(file.path(out, "hybrid_holdout.png"), width = 2250, height = 940, res = 165, bg = "white")
tryCatch(plot_holdout(forecasts, path_scores), finally = dev.off())
if (interactive()) plot_holdout(forecasts, path_scores)
print(path_scores, row.names = FALSE, digits = 4)
