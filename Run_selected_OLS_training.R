# Evaluate the four user-selected OLS formulas using only training information.
# Run from the project root with Rscript Run_selected_OLS_training.R.
source("OLS_origin_predictors.R")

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
  levels <- list(
    treasury3 = macro[["3-month Treasury rate"]],
    treasury5 = macro[["5-year Treasury yield"]],
    bbb = macro[["BBB corporate yield"]],
    cpi = macro[["CPI inflation rate"]],
    disposable = macro[["Real disposable income growth"]],
    stock = macro[["Dow Jones Total Stock Market Index (Level)"]],
    cre = macro[["Commercial Real Estate Price Index (Level)"]],
    loans = balance[["Loans held for investment"]],
    reverse_repos = balance[["Reverse repos"]],
    balances_us = balance[["Interest-bearing balances US"]],
    balances_foreign = balance[["Interest-bearing balances foreign"]],
    repos = balance[["Repos"]],
    subordinated_debt = balance[["Subordinated debt"]],
    trading_liabilities = balance[["Trading liabilities"]],
    borrowed = balance[["Other borrowed money"]],
    trading_assets = balance[["Trading assets"]]
  )
  stopifnot(all(lengths(levels) == length(quarters)),
            all(vapply(levels, function(x) all(is.finite(x)), logical(1))))

  # Record each term's source and transformation explicitly. Rate_Borrowing
  # multiplies the funding rate and borrowing paths before entering IE.
  predictor <- function(series, form = "Level") list(series = series, form = form)
  specifications <- list(
    II = list(response = "Level", lag = 1L, outcome_lag = "II_lag", inputs = list(
      Rate_3M = predictor("treasury3"),
      Loans = predictor("loans"),
      Reverse_Repos = predictor("reverse_repos"),
      Balances_Growth = predictor("balances_us", "LogGrowth")
    )),
    IE = list(response = "Level", lag = 0L, outcome_lag = "IE_lag", inputs = list(
      Repos = predictor("repos"),
      Subordinated_Debt = predictor("subordinated_debt"),
      Trading_Liabilities = predictor("trading_liabilities"),
      BBB_Yield = predictor("bbb"),
      Rate_Borrowing = predictor(c("treasury3", "borrowed"))
    )),
    NIR = list(response = "Difference", lag = 0L, outcome_lag = NULL, inputs = list(
      Macro_Real_disposable_income_growth_Level = predictor("disposable"),
      Balance_Reverse_repos_Difference = predictor("reverse_repos", "Difference"),
      Macro_Dow_Jones_Total_Stock_Market_Index_Level_LogGrowth = predictor("stock", "LogGrowth"),
      Macro_5_year_Treasury_yield_Difference = predictor("treasury5", "Difference"),
      Macro_CPI_inflation_rate_Difference = predictor("cpi", "Difference"),
      Balance_Interest_bearing_balances_foreign_LogGrowth = predictor("balances_foreign", "LogGrowth")
    )),
    NIE = list(response = "Difference", lag = 0L, outcome_lag = "NIE_Difference_Lag", inputs = list(
      Balance_Loans_held_for_investment_Difference = predictor("loans", "Difference"),
      Balance_Trading_assets_Difference = predictor("trading_assets", "Difference"),
      Macro_Commercial_Real_Estate_Price_Index_Level_Difference = predictor("cre", "Difference"),
      Balance_Interest_bearing_balances_foreign_Difference = predictor("balances_foreign", "Difference")
    ))
  )

  one_quarter_lag <- function(x) c(NA_real_, head(x, -1L))
  source_values <- function(source_levels, input) Reduce("*", source_levels[input$series])
  fit_component <- function(component, origin) {
    spec <- specifications[[component]]
    through_origin <- seq_len(origin)
    response <- ppnr_transform_predictor(outcomes[[component]][through_origin], spec$response)
    predictors <- lapply(spec$inputs, function(input) {
      x <- ppnr_transform_predictor(source_values(levels, input)[through_origin], input$form)
      if (spec$lag == 1L) one_quarter_lag(x) else x
    })
    if (length(spec$outcome_lag)) predictors[[spec$outcome_lag]] <- one_quarter_lag(response)
    rows <- seq.int(origin - window_size + 1L, origin)
    data <- data.frame(response = response, as.data.frame(predictors))
    fit <- stats::lm(stats::reformulate(names(predictors), response = "response"),
                     data = data[rows, ], na.action = stats::na.fail)
    coefficients <- stats::coef(fit)
    if (any(!is.finite(coefficients))) {
      stop(component, " OLS is rank deficient at ", quarters[origin], call. = FALSE)
    }
    list(coefficients = coefficients, response_at_origin = response[origin])
  }

  forecast_component <- function(component, fit, origin, source_paths) {
    spec <- specifications[[component]]
    x <- lapply(spec$inputs, function(input) {
      ppnr_future_feature(source_values(source_paths, input), input$form, horizon, spec$lag)
    })
    stopifnot(all(vapply(x, function(values) all(is.finite(values)), logical(1))))
    previous_response <- fit$response_at_origin
    previous_level <- outcomes[[component]][origin]
    forecast <- numeric(horizon)
    for (h in seq_len(horizon)) {
      inputs <- c("(Intercept)" = 1, vapply(x, function(values) values[h], numeric(1)))
      if (length(spec$outcome_lag)) inputs[spec$outcome_lag] <- previous_response
      stopifnot(setequal(names(inputs), names(fit$coefficients)))
      prediction <- sum(fit$coefficients * inputs[names(fit$coefficients)])
      forecast[h] <- if (spec$response == "Difference") previous_level + prediction else prediction
      previous_response <- prediction
      previous_level <- forecast[h]
    }
    stopifnot(all(is.finite(forecast)))
    forecast
  }

  per_origin <- lapply(origins, function(origin) {
    fits <- setNames(lapply(names(specifications), fit_component, origin = origin),
                     names(specifications))
    target_rows <- origin + seq_len(horizon)
    do.call(rbind, lapply(paths, function(method) {
      source_paths <- build_ppnr_origin_paths(levels, origin, horizon, method, window_size)
      forecast <- as.data.frame(lapply(names(specifications), function(component) {
        forecast_component(component, fits[[component]], origin, source_paths)
      }), optional = TRUE)
      names(forecast) <- names(specifications)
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
