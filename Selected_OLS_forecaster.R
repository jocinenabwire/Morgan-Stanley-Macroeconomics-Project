source("OLS_origin_predictors.R")

# Build the selected OLS forecaster from source series already aligned by quarter.
selected_ols_forecaster <- function(outcomes, macro, balance, window_size = 32L) {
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
  stopifnot(all(lengths(levels) == nrow(outcomes)),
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
      stop(component, " OLS is rank deficient at ", origin, call. = FALSE)
    }
    list(coefficients = coefficients, response_at_origin = response[origin])
  }

  forecast_component <- function(component, fit, origin, source_paths, horizon) {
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

  function(origin, method, horizon) {
    fits <- lapply(names(specifications), fit_component, origin = origin)
    source_paths <- build_ppnr_origin_paths(levels, origin, horizon, method, window_size)
    forecast <- as.data.frame(Map(function(component, fit) {
      forecast_component(component, fit, origin, source_paths, horizon)
    }, names(specifications), fits), optional = TRUE)
    setNames(forecast, names(specifications))
  }
}
