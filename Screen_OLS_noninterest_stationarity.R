# Training-only stationarity screen for the proposed NIR/NIE OLS inputs.
#
# This is the first review step before the OLS search. It tests the response
# transforms and the small macro/balance-sheet candidate pool, but fits no OLS
# regressions and does not read the final holdout.
#
# Run only after deciding to perform this diagnostic step:
#   RUN_STATIONARITY_SCREEN <- TRUE

RUN_STATIONARITY_SCREEN <- FALSE

run_noninterest_ols_stationarity_screen <- function() {
  training_end <- "2024 Q2"
  train_file <- file.path(
    "data_splits", "train_y9c_outcomes_2009Q1_2024Q2.csv"
  )
  macro_file <- "2025-Table_1A_Historic_Domestic.csv"
  balance_sheet_file <- "Morgan_Stanley_Balance_Sheet.csv"
  output_dir <- file.path("results", "ols_noninterest_training_20261119")

  required_packages <- c("readr", "urca", "tseries")
  missing_packages <- required_packages[
    !vapply(required_packages, requireNamespace, logical(1), quietly = TRUE)
  ]
  if (length(missing_packages)) {
    stop(
      "Missing required R package(s): ",
      paste(missing_packages, collapse = ", "),
      call. = FALSE
    )
  }

  required_files <- c(train_file, macro_file, balance_sheet_file)
  missing_files <- required_files[!file.exists(required_files)]
  if (length(missing_files)) {
    stop(
      "Missing required input file(s): ",
      paste(missing_files, collapse = ", "),
      call. = FALSE
    )
  }

  quarter_from_date <- function(x) {
    date_value <- as.Date(x)
    quarter_number <- ((as.integer(format(date_value, "%m")) - 1L) %/% 3L) + 1L
    paste0(format(date_value, "%Y"), " Q", quarter_number)
  }

  difference <- function(x) {
    c(NA_real_, diff(as.numeric(x)))
  }

  percent_log_growth <- function(x, variable_name) {
    x <- as.numeric(x)
    if (any(x <= 0, na.rm = TRUE)) {
      stop(
        "Cannot calculate log growth for non-positive values in ",
        variable_name,
        call. = FALSE
      )
    }
    c(NA_real_, 100 * diff(log(x)))
  }

  # The approved Y-9C split fixes the screen's quarter range. No holdout file is read.
  raw_training <- readr::read_csv(train_file, show_col_types = FALSE)
  training <- data.frame(
    Quarter = quarter_from_date(raw_training$Date),
    NIR = as.numeric(raw_training[["Total noninterest income"]]) / 1e6,
    NIE = as.numeric(raw_training[["Total noninterest expense"]]) / 1e6,
    stringsAsFactors = FALSE
  )
  training <- training[training$Quarter <= training_end, , drop = FALSE]
  training <- training[order(training$Quarter), , drop = FALSE]
  if (nrow(training) != 62L || tail(training$Quarter, 1L) != training_end) {
    stop("Expected the approved 62-quarter Y-9C training span.", call. = FALSE)
  }

  # Read only the historical macro series that match the training quarters.
  macro_raw <- readr::read_csv(macro_file, show_col_types = FALSE)
  macro_actual <- macro_raw[macro_raw[["Scenario Name"]] == "Actual", , drop = FALSE]
  macro_match <- match(training$Quarter, as.character(macro_actual$Date))
  if (anyNA(macro_match)) stop("Macro actuals do not cover every training quarter.", call. = FALSE)
  macro <- data.frame(
    Real_GDP_Growth = as.numeric(macro_actual[["Real GDP growth"]][macro_match]),
    Rate_3M = as.numeric(macro_actual[["3-month Treasury rate"]][macro_match]),
    Rate_10Y = as.numeric(macro_actual[["10-year Treasury yield"]][macro_match]),
    BBB_Yield = as.numeric(macro_actual[["BBB corporate yield"]][macro_match]),
    VIX = as.numeric(macro_actual[["Market Volatility Index (Level)"]][macro_match]),
    stringsAsFactors = FALSE
  )
  macro$Rate_Change <- difference(macro$Rate_3M)
  macro$Rate_10Y_Change <- difference(macro$Rate_10Y)
  macro$BBB_Yield_Change <- difference(macro$BBB_Yield)

  # Screen the larger aggregate balance-sheet items considered for OLS.
  balance_raw <- readr::read_csv(balance_sheet_file, show_col_types = FALSE)
  balance_match <- match(training$Quarter, as.character(balance_raw$Date))
  if (anyNA(balance_match)) stop("Balance-sheet data do not cover every training quarter.", call. = FALSE)
  balance <- data.frame(
    Total_Assets = as.numeric(balance_raw[["Total assets"]][balance_match]),
    Trading_Assets = as.numeric(balance_raw[["Trading assets"]][balance_match]),
    Loans = as.numeric(balance_raw[["Loans held for investment"]][balance_match]),
    Total_Liabilities = as.numeric(balance_raw[["Total liabilities"]][balance_match]),
    Trading_Liabilities = as.numeric(balance_raw[["Trading liabilities"]][balance_match]),
    stringsAsFactors = FALSE
  )
  # Compare the stock levels with two common stationary alternatives:
  # quarter-to-quarter changes and percentage log growth. All five source
  # stocks are positive in the approved training period, so log growth is
  # defined for each of them.
  balance_stock_names <- c(
    "Total_Assets", "Trading_Assets", "Loans", "Total_Liabilities",
    "Trading_Liabilities"
  )
  for (stock_name in balance_stock_names) {
    balance[[paste0(stock_name, "_Change")]] <- difference(balance[[stock_name]])
    balance[[paste0(stock_name, "_Growth")]] <- percent_log_growth(
      balance[[stock_name]], stock_name
    )
  }

  # Recreate the two response transformations used by the prepared OLS script.
  for (target in c("NIR", "NIE")) {
    training[[paste0(target, "_Difference")]] <- difference(training[[target]])
    training[[paste0(target, "_LogDifference_pct")]] <- percent_log_growth(
      training[[target]], target
    )
  }

  candidate_series <- c(
    as.list(macro),
    as.list(balance),
    as.list(training[, c(
      "NIR", "NIR_Difference", "NIR_LogDifference_pct",
      "NIE", "NIE_Difference", "NIE_LogDifference_pct"
    ), drop = FALSE])
  )

  stationarity_row <- function(variable_name, values) {
    x <- as.numeric(values)
    x <- x[is.finite(x)]
    adf_fit <- tryCatch(
      suppressWarnings(urca::ur.df(
        x, type = "drift", lags = 4L, selectlags = "AIC"
      )),
      error = function(e) NULL
    )
    kpss_p <- tryCatch(
      suppressWarnings(tseries::kpss.test(x, null = "Level")$p.value),
      error = function(e) NA_real_
    )
    adf_stat <- if (is.null(adf_fit)) NA_real_ else as.numeric(adf_fit@teststat[1L])
    adf_critical <- if (is.null(adf_fit)) NA_real_ else
      as.numeric(adf_fit@cval[1L, "5pct"])
    adf_rejects_unit_root <- is.finite(adf_stat) && is.finite(adf_critical) &&
      adf_stat < adf_critical
    kpss_rejects_stationarity <- is.finite(kpss_p) && kpss_p < 0.05
    status <- if (adf_rejects_unit_root && !kpss_rejects_stationarity) {
      "Evidence supports stationarity"
    } else if (!adf_rejects_unit_root && kpss_rejects_stationarity) {
      "Evidence supports non-stationarity"
    } else {
      "Mixed or inconclusive; review series and specification"
    }
    data.frame(
      Variable = variable_name,
      Training_N = length(x),
      ADF_Lags = if (is.null(adf_fit)) NA_integer_ else adf_fit@lags,
      ADF_Statistic = adf_stat,
      ADF_5pct_Critical_Value = adf_critical,
      ADF_Rejects_Unit_Root = adf_rejects_unit_root,
      KPSS_p_value = kpss_p,
      KPSS_Rejects_Stationarity = kpss_rejects_stationarity,
      Screen_Status = status,
      stringsAsFactors = FALSE
    )
  }

  diagnostics <- do.call(rbind, lapply(
    names(candidate_series),
    function(name) stationarity_row(name, candidate_series[[name]])
  ))
  dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
  readr::write_csv(
    diagnostics,
    file.path(output_dir, "stationarity_diagnostics_training_only.csv")
  )
  readr::write_csv(
    data.frame(
      Training_Start = training$Quarter[1L],
      Training_End = training_end,
      Training_Quarters = nrow(training),
      Holdout_Loaded = FALSE,
      OLS_Fits = 0L,
      stringsAsFactors = FALSE
    ),
    file.path(output_dir, "stationarity_screen_metadata.csv")
  )

  message(
    "Training-only stationarity screen saved. Review its results before enabling OLS."
  )
  invisible(diagnostics)
}

# Safety gate: sourcing this file does nothing unless the diagnostic is enabled.
if (isTRUE(RUN_STATIONARITY_SCREEN)) {
  run_noninterest_ols_stationarity_screen()
} else {
  message(
    "Preparation only: stationarity diagnostics are not running, and no OLS models are fitted."
  )
}
