# Evaluate the four user-selected OLS formulas using only training information.
# Run from the project root with Rscript Run_selected_OLS_training.R.
source("Selected_OLS_forecaster.R")

run_selected_ols_training <- function(output_dir = file.path("results", "selected_ols_training_timing_v2")) {
  window_size <- 32L
  horizon <- 9L
  paths <- c("AR1", "LastValue")
  training <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv",
                       check.names = FALSE)
  dates <- as.Date(training$Date)
  year <- as.integer(format(dates, "%Y"))
  quarter <- 1L + (as.integer(format(dates, "%m")) - 1L) %/% 3L
  quarters <- paste(year, paste0("Q", quarter))
  stopifnot(length(quarters) == 62L, quarters[1L] == "2009 Q1",
            tail(quarters, 1L) == "2024 Q2", all(diff(4L * year + quarter) == 1L))
  origins <- seq.int(match("2017 Q2", quarters), nrow(training) - horizon)
  stopifnot(length(origins) == 20L, quarters[tail(origins, 1L)] == "2022 Q1")
  outcomes <- data.frame(
    II = training[["Total interest income"]],
    IE = training[["Total interest expense"]],
    NIR = training[["Total noninterest income"]],
    NIE = training[["Total noninterest expense"]]
  )
  ppnr <- function(x) x$II - x$IE + x$NIR - x$NIE
  outcomes$PPNR <- ppnr(outcomes)
  stopifnot(all(outcomes$PPNR == training$PPNR))

  source <- read_ppnr_origin_sources(quarters)
  macro <- source$Macroeconomic
  balance <- source$Balance
  predict_ols <- selected_ols_forecaster(outcomes, macro, balance, window_size)
  per_origin <- lapply(origins, function(origin) {
    target_rows <- origin + seq_len(horizon)
    do.call(rbind, lapply(paths, function(method) {
      forecast <- predict_ols(origin, method, horizon)
      forecast$PPNR <- ppnr(forecast)
      actual <- outcomes[target_rows, ]
      names(actual) <- paste0("Actual_", names(outcomes))
      names(forecast) <- paste0("OLS_", names(forecast))
      data.frame(Predictor_Path = method, Origin = quarters[origin],
                 Forecast_Quarter = quarters[target_rows], Horizon = seq_len(horizon),
                 actual, forecast, Benchmark_PPNR = outcomes$PPNR[origin],
                 row.names = NULL, check.names = FALSE)
    }))
  })
  forecasts <- do.call(rbind, per_origin)
  stopifnot(nrow(forecasts) == length(paths) * length(origins) * horizon,
            !anyDuplicated(forecasts[c("Predictor_Path", "Origin", "Horizon")]),
            all(forecasts$Forecast_Quarter <= tail(quarters, 1L)))

  score <- function(label, target, rows, forecast) {
    actual <- rows[[paste0("Actual_", target)]]
    stopifnot(all(is.finite(actual)), all(actual != 0))
    absolute_error <- abs(forecast - actual)
    data.frame(Model = label, Target = target, Observations = nrow(rows),
               MAPE_pct = mean(100 * absolute_error / abs(actual)),
               MAE_USD_bn = mean(absolute_error) / 1e6)
  }
  score_rows <- function(rows) {
    result <- lapply(paths, function(method) {
      group <- rows[rows$Predictor_Path == method, , drop = FALSE]
      do.call(rbind, lapply(names(outcomes), function(target) {
        score(paste("Selected OLS", method), target, group, group[[paste0("OLS_", target)]])
      }))
    })
    # The same benchmark accompanies each path. Score it once.
    group <- rows[rows$Predictor_Path == paths[1L], , drop = FALSE]
    do.call(rbind, c(result, list(score("Last observed PPNR", "PPNR", group, group$Benchmark_PPNR))))
  }
  summary <- score_rows(forecasts)
  by_horizon <- do.call(rbind, lapply(seq_len(horizon), function(h) {
    data.frame(Horizon = h, score_rows(forecasts[forecasts$Horizon == h, , drop = FALSE]))
  }))

  dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
  write.csv(forecasts, file.path(output_dir, "rolling_forecasts.csv"), row.names = FALSE)
  write.csv(summary, file.path(output_dir, "scores.csv"), row.names = FALSE)
  write.csv(by_horizon, file.path(output_dir, "scores_by_horizon.csv"), row.names = FALSE)
  print(summary[summary$Target == "PPNR", ], row.names = FALSE)
  invisible(summary)
}

run_selected_ols_training()
