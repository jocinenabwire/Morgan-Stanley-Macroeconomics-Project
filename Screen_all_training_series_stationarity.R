# Broad training-only screen of the available PPNR, macroeconomic and
# balance-sheet series, including the existing rate/balance-sheet interactions.
# It fits no forecasting regressions and never uses the holdout outcomes.

RUN_FULL_STATIONARITY_SCREEN <- FALSE

run_full_training_stationarity_screen <- function() {
  training_end <- "2024 Q2"
  training_file <- file.path(
    "data_splits", "train_y9c_outcomes_2009Q1_2024Q2.csv"
  )
  macro_file <- "2025-Table_1A_Historic_Domestic.csv"
  balance_sheet_file <- "Morgan_Stanley_Balance_Sheet.csv"
  legacy_income_file <- "selection_data.csv"
  legacy_expense_file <- "selection_expense.csv"
  output_dir <- file.path("results", "all_input_stationarity_20261119")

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

  required_files <- c(
    training_file, macro_file, balance_sheet_file,
    legacy_income_file, legacy_expense_file
  )
  missing_files <- required_files[!file.exists(required_files)]
  if (length(missing_files)) {
    stop(
      "Missing input file(s): ", paste(missing_files, collapse = ", "),
      call. = FALSE
    )
  }

  quarter_from_date <- function(x) {
    date_value <- as.Date(x)
    quarter_number <- ((as.integer(format(date_value, "%m")) - 1L) %/% 3L) + 1L
    paste0(format(date_value, "%Y"), " Q", quarter_number)
  }

  quarter_index <- function(x) {
    parts <- regmatches(x, regexec("^(\\d{4}) Q([1-4])$", x))
    if (any(lengths(parts) != 3L)) {
      stop("Unexpected quarter label.", call. = FALSE)
    }
    vapply(parts, function(z) {
      as.integer(z[2L]) * 4L + as.integer(z[3L])
    }, integer(1))
  }

  training <- readr::read_csv(training_file, show_col_types = FALSE)
  training_quarters <- quarter_from_date(training$Date)
  keep_training <- training_quarters <= training_end
  training <- training[keep_training, , drop = FALSE]
  training_quarters <- training_quarters[keep_training]
  if (length(training_quarters) != 62L || tail(training_quarters, 1L) != training_end) {
    stop("Expected the approved 62-quarter training sample.", call. = FALSE)
  }
  training_qindex <- quarter_index(training_quarters)

  macro_raw <- readr::read_csv(macro_file, show_col_types = FALSE)
  macro_actual <- macro_raw[macro_raw[["Scenario Name"]] == "Actual", , drop = FALSE]
  macro_match <- match(training_quarters, as.character(macro_actual$Date))
  if (anyNA(macro_match)) {
    stop("Actual macro series do not cover every training quarter.", call. = FALSE)
  }
  macro_training <- macro_actual[macro_match, , drop = FALSE]

  balance_raw <- readr::read_csv(balance_sheet_file, show_col_types = FALSE)
  balance_match <- match(training_quarters, as.character(balance_raw$Date))
  if (anyNA(balance_match)) {
    stop("Balance-sheet data do not cover every training quarter.", call. = FALSE)
  }
  balance_training <- balance_raw[balance_match, , drop = FALSE]

  series <- list()
  add_series <- function(source_name, variable_name, values) {
    series[[length(series) + 1L]] <<- list(
      Source = source_name,
      Variable = variable_name,
      Values = as.numeric(values)
    )
  }

  # Include every numeric column in the available macro actual series.
  macro_names <- setdiff(names(macro_training), c("Scenario Name", "Date"))
  for (variable_name in macro_names) {
    add_series(
      "Fed_Historic_Domestic_Actual", variable_name,
      macro_training[[variable_name]]
    )
  }

  # Include every numeric Y-9C balance-sheet line, not only the items chosen
  # for the preliminary OLS candidate pool.
  balance_names <- setdiff(names(balance_training), "Date")
  for (variable_name in balance_names) {
    add_series(
      "Morgan_Stanley_Y9C_Balance_Sheet", variable_name,
      balance_training[[variable_name]]
    )
  }

  # Include every available Y-9C PPNR outcome field in the training split.
  outcome_names <- setdiff(names(training), "Date")
  for (variable_name in outcome_names) {
    add_series(
      "Morgan_Stanley_Y9C_Outcomes", variable_name,
      training[[variable_name]]
    )
  }

  # Screen every numeric field in the older selection panels as well. These
  # panels contain previously engineered predictors (for example, deposit,
  # trading and rate/balance interactions) that may not be explicit columns
  # in the current source files. Their training overlap is aligned by quarter.
  add_legacy_panel_series <- function(file_name, source_name) {
    legacy <- readr::read_csv(file_name, show_col_types = FALSE)
    if (!"Quarter" %in% names(legacy)) {
      stop("Expected a Quarter column in ", file_name, call. = FALSE)
    }
    legacy_match <- match(training_quarters, as.character(legacy$Quarter))
    numeric_names <- names(legacy)[vapply(legacy, is.numeric, logical(1))]
    for (variable_name in numeric_names) {
      aligned_values <- rep(NA_real_, length(training_quarters))
      available <- !is.na(legacy_match)
      aligned_values[available] <- as.numeric(
        legacy[[variable_name]][legacy_match[available]]
      )
      add_series(source_name, variable_name, aligned_values)
    }
    length(numeric_names)
  }
  legacy_income_series <- add_legacy_panel_series(
    legacy_income_file, "Legacy_Interest_Income_Selection_Panel"
  )
  legacy_expense_series <- add_legacy_panel_series(
    legacy_expense_file, "Legacy_Interest_Expense_Selection_Panel"
  )

  # Rebuild the rate/balance-sheet interaction terms already used in the
  # earlier income and expense model scripts, aligned to the approved quarters.
  rate_3m <- as.numeric(macro_training[["3-month Treasury rate"]])
  interaction_inputs <- list(
    Rate3M_x_TradingAssets = balance_training[["Trading assets"]],
    Rate3M_x_ReverseRepos = balance_training[["Reverse repos"]],
    Rate3M_x_Loans = balance_training[["Loans held for investment"]],
    Rate3M_x_DomesticDeposits = balance_training[["Interest-bearing domestic deposits"]],
    Rate3M_x_Repos = balance_training[["Repos"]],
    Rate3M_x_OtherBorrowing = balance_training[["Other borrowed money"]]
  )
  for (variable_name in names(interaction_inputs)) {
    add_series(
      "Existing_Rate_Balance_Interactions", variable_name,
      rate_3m * as.numeric(interaction_inputs[[variable_name]])
    )
  }

  longest_contiguous_run <- function(values, qindex) {
    valid <- which(is.finite(values))
    if (!length(valid)) return(integer(0))
    run_group <- cumsum(c(TRUE, diff(qindex[valid]) != 1L))
    groups <- split(valid, run_group)
    groups[[which.max(lengths(groups))]]
  }

  difference <- function(values) {
    out <- rep(NA_real_, length(values))
    if (length(values) > 1L) {
      current <- values[-1L]
      previous <- values[-length(values)]
      adjacent <- is.finite(current) & is.finite(previous)
      changes <- rep(NA_real_, length(current))
      changes[adjacent] <- current[adjacent] - previous[adjacent]
      out[seq.int(2L, length(values))] <- changes
    }
    out
  }

  percent_log_growth <- function(values) {
    out <- rep(NA_real_, length(values))
    if (length(values) > 1L) {
      current <- values[-1L]
      previous <- values[-length(values)]
      adjacent_positive <- is.finite(current) & is.finite(previous) &
        current > 0 & previous > 0
      growth <- rep(NA_real_, length(current))
      growth[adjacent_positive] <- 100 * (
        log(current[adjacent_positive]) - log(previous[adjacent_positive])
      )
      out[seq.int(2L, length(values))] <- growth
    }
    out
  }

  run_stationarity_tests <- function(source_name, variable_name, form, values) {
    run <- longest_contiguous_run(values, training_qindex)
    x <- as.numeric(values[run])
    n <- length(x)
    start_quarter <- if (n) training_quarters[run[1L]] else NA_character_
    end_quarter <- if (n) training_quarters[tail(run, 1L)] else NA_character_
    if (n < 25L) {
      return(data.frame(
        Source = source_name, Variable = variable_name, Form = form,
        N = n, Start = start_quarter, End = end_quarter,
        ADF_Lags = NA_integer_, ADF_Statistic = NA_real_,
        ADF_5pct_Critical = NA_real_, ADF_Rejects_Unit_Root = NA,
        KPSS_p_value = NA_real_, KPSS_Rejects_Stationarity = NA,
        Status = "Not tested: fewer than 25 consecutive quarters",
        stringsAsFactors = FALSE
      ))
    }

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
      "Mixed or inconclusive; review"
    }
    adf_lags <- if (is.null(adf_fit)) NA_integer_ else as.integer(adf_fit@lags)
    data.frame(
      Source = source_name, Variable = variable_name, Form = form,
      N = n, Start = start_quarter, End = end_quarter,
      ADF_Lags = adf_lags,
      ADF_Statistic = adf_stat,
      ADF_5pct_Critical = adf_critical,
      ADF_Rejects_Unit_Root = adf_rejects_unit_root,
      KPSS_p_value = kpss_p,
      KPSS_Rejects_Stationarity = kpss_rejects_stationarity,
      Status = status,
      stringsAsFactors = FALSE
    )
  }

  test_rows <- list()
  for (input in series) {
    values <- input$Values
    test_rows[[length(test_rows) + 1L]] <- run_stationarity_tests(
      input$Source, input$Variable, "Level", values
    )
    test_rows[[length(test_rows) + 1L]] <- run_stationarity_tests(
      input$Source, input$Variable, "First_Difference", difference(values)
    )
    finite_values <- values[is.finite(values)]
    if (length(finite_values) && all(finite_values > 0)) {
      test_rows[[length(test_rows) + 1L]] <- run_stationarity_tests(
        input$Source, input$Variable, "Percent_Log_Growth",
        percent_log_growth(values)
      )
    } else {
      test_rows[[length(test_rows) + 1L]] <- data.frame(
        Source = input$Source, Variable = input$Variable,
        Form = "Percent_Log_Growth", N = 0L, Start = NA_character_,
        End = NA_character_, ADF_Lags = NA_integer_,
        ADF_Statistic = NA_real_, ADF_5pct_Critical = NA_real_,
        ADF_Rejects_Unit_Root = NA, KPSS_p_value = NA_real_,
        KPSS_Rejects_Stationarity = NA,
        Status = "Not defined: source series contains non-positive values",
        stringsAsFactors = FALSE
      )
    }
  }
  results <- do.call(rbind, test_rows)
  form_summary <- function(form_name, prefix) {
    selected <- results[results$Form == form_name, c(
      "Source", "Variable", "N", "Start", "End", "ADF_Statistic",
      "ADF_5pct_Critical", "KPSS_p_value", "Status"
    ), drop = FALSE]
    names(selected)[3:9] <- paste0(prefix, "_", c(
      "N", "Start", "End", "ADF_Statistic", "ADF_5pct_Critical",
      "KPSS_p_value", "Status"
    ))
    selected
  }
  summary_tables <- list(
    form_summary("Level", "Level"),
    form_summary("First_Difference", "First_Difference"),
    form_summary("Percent_Log_Growth", "Percent_Log_Growth")
  )
  series_summary <- Reduce(function(x, y) merge(
    x, y, by = c("Source", "Variable"), all = TRUE, sort = FALSE
  ), summary_tables)
  dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
  readr::write_csv(
    results,
    file.path(output_dir, "all_available_training_series_stationarity.csv")
  )
  readr::write_csv(
    series_summary,
    file.path(output_dir, "all_available_training_series_summary.csv")
  )
  readr::write_csv(
    data.frame(
      Training_Start = training_quarters[1L],
      Training_End = training_end,
      Training_Quarters = length(training_quarters),
      Raw_Macro_Series = length(macro_names),
      Raw_Balance_Sheet_Series = length(balance_names),
      Y9C_Outcome_Series = length(outcome_names),
      Rebuilt_Interaction_Series = length(interaction_inputs),
      Legacy_Income_Panel_Series = legacy_income_series,
      Legacy_Expense_Panel_Series = legacy_expense_series,
      Holdout_Outcomes_Loaded = FALSE,
      OLS_Fits = 0L,
      stringsAsFactors = FALSE
    ),
    file.path(output_dir, "screen_metadata.csv")
  )
  message("Broad stationarity screen saved. No OLS models were fitted.")
  invisible(results)
}

if (isTRUE(RUN_FULL_STATIONARITY_SCREEN)) {
  run_full_training_stationarity_screen()
} else {
  message("Preparation only: the broad stationarity screen is not running.")
}
