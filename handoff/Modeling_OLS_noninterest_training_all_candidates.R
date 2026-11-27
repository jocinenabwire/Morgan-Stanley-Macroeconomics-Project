# All-source, two-stage training-only OLS search for non-interest income and expense.
# Uses current Fed Actual and Y-9C data, 32-quarter windows, 9-quarter horizons.
# Stage 1: all valid 0-3 predictor combinations across the full candidate pool.
# Stage 2: all valid 0-6 combinations across a training-only 25-term shortlist.
# The test holdout is never loaded; legacy values are not mixed with current sources.
RUN_MODEL_SEARCH <- identical(Sys.getenv("PPNR_RUN_MODEL_SEARCH"), "TRUE")
PREVIEW_ONLY <- identical(Sys.getenv("PPNR_PREVIEW_ONLY"), "TRUE")
STATIONARITY_REVIEW_COMPLETE <- file.exists(file.path(
  "results", "all_input_stationarity_20261119",
  "all_available_training_series_summary.csv"
))

run_noninterest_ols_search <- function() {
  # 1. Approved settings and controlled search stages.
  training_end <- "2024 Q2"
  window_size <- 32L
  forecast_horizon <- 9L
  minimum_predictors <- 0L
  maximum_predictors <- 6L
  stage1_maximum_predictors <- 3L
  shortlist_size <- 25L
  vif_review_limit <- 5
  progress_step_pct <- 5L
  output_dir <- Sys.getenv(
    "PPNR_OUTPUT_DIR",
    file.path("results", "ols_noninterest_all_variables_20261119")
  )
  dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
  progress_file <- file.path(output_dir, "progress.log")
  writeLines(
    "All-source training-only NIR/NIE OLS search initialized.",
    progress_file
  )

  train_file <- file.path(
    "data_splits", "train_y9c_outcomes_2009Q1_2024Q2.csv"
  )
  macro_file <- "2025-Table_1A_Historic_Domestic.csv"
  balance_sheet_file <- "Morgan_Stanley_Balance_Sheet.csv"
  stationarity_summary_file <- file.path(
    "results", "all_input_stationarity_20261119",
    "all_available_training_series_summary.csv"
  )

  required_packages <- c("readr", "lmtest")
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

  required_files <- c(train_file, macro_file, balance_sheet_file, stationarity_summary_file)
  missing_files <- required_files[!file.exists(required_files)]
  if (length(missing_files)) {
    stop(
      "Missing required input file(s): ",
      paste(missing_files, collapse = ", "),
      call. = FALSE
    )
  }

  # 2. Small helpers for dates and the transformations already considered in
  #    the II/IE work. The log-growth transformation is measured in percent.
  quarter_from_date <- function(x) {
    date_value <- as.Date(x)
    quarter_number <- ((as.integer(format(date_value, "%m")) - 1L) %/% 3L) + 1L
    paste0(format(date_value, "%Y"), " Q", quarter_number)
  }

  quarter_index <- function(x) {
    parts <- regmatches(x, regexec("^(\\d{4}) Q([1-4])$", x))
    if (any(lengths(parts) != 3L)) {
      stop("Unexpected quarter label in the prepared panel.", call. = FALSE)
    }
    vapply(parts, function(z) {
      as.integer(z[2L]) * 4L + as.integer(z[3L])
    }, integer(1))
  }

  lag_one <- function(x) {
    c(NA_real_, head(as.numeric(x), -1L))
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

  # 3. Load only the approved Y-9C training outcomes and trim all predictor
  #    tables to the same cutoff before joining. No test outcome is read.
  raw_training <- readr::read_csv(train_file, show_col_types = FALSE)
  outcomes <- data.frame(
    Quarter = quarter_from_date(raw_training$Date),
    NIR = as.numeric(raw_training[["Total noninterest income"]]) / 1e6,
    NIE = as.numeric(raw_training[["Total noninterest expense"]]) / 1e6,
    stringsAsFactors = FALSE
  )
  outcomes <- outcomes[outcomes$Quarter <= training_end, , drop = FALSE]
  outcomes <- outcomes[order(outcomes$Quarter), , drop = FALSE]

  if (nrow(outcomes) != 62L || tail(outcomes$Quarter, 1L) != training_end) {
    stop(
      "Y-9C outcomes must cover 2009 Q1 through 2024 Q2 (62 quarters).",
      call. = FALSE
    )
  }
  if (any(outcomes$NIR <= 0) || any(outcomes$NIE <= 0)) {
    stop("NIR and NIE must be positive for the log-difference forecasts.", call. = FALSE)
  }
  if (anyDuplicated(outcomes$Quarter) ||
      any(diff(quarter_index(outcomes$Quarter)) != 1L)) {
    stop("The Y-9C training quarters must be unique and consecutive.", call. = FALSE)
  }

  # Both stationary response forms are evaluated as separate candidate
  # families. Forecasts are reconstructed to the original dollar level so
  # that their MAPE/MAE and PPNR accounting contribution stay interpretable.
  for (target in c("NIR", "NIE")) {
    difference_name <- paste0(target, "_Difference")
    log_difference_name <- paste0(target, "_LogDifference_pct")
    outcomes[[difference_name]] <- difference(outcomes[[target]])
    outcomes[[log_difference_name]] <- percent_log_growth(
      outcomes[[target]], target
    )
    outcomes[[paste0(difference_name, "_Lag")]] <- lag_one(
      outcomes[[difference_name]]
    )
    outcomes[[paste0(log_difference_name, "_Lag")]] <- lag_one(
      outcomes[[log_difference_name]]
    )
  }

  # 4. Load the current Fed/Y-9C training inputs and their stationarity screen.
  #    Raw levels remain eligible OLS forecasting candidates by user decision.
  macro_raw <- readr::read_csv(macro_file, show_col_types = FALSE)
  macro_actual <- macro_raw[
    macro_raw[["Scenario Name"]] == "Actual" &
      macro_raw$Date <= training_end,
    , drop = FALSE
  ]
  macro_match <- match(outcomes$Quarter, as.character(macro_actual$Date))
  if (anyNA(macro_match)) {
    stop("Fed Actual data do not cover every training quarter.", call. = FALSE)
  }
  macro_actual <- macro_actual[macro_match, , drop = FALSE]

  balance_raw <- readr::read_csv(balance_sheet_file, show_col_types = FALSE)
  balance_match <- match(outcomes$Quarter, as.character(balance_raw$Date))
  if (anyNA(balance_match)) {
    stop("Y-9C balance-sheet data do not cover every training quarter.", call. = FALSE)
  }
  balance_training <- balance_raw[balance_match, , drop = FALSE]
  stationarity_summary <- readr::read_csv(
    stationarity_summary_file, show_col_types = FALSE
  )

  candidate_data <- data.frame(
    Quarter = outcomes$Quarter,
    stringsAsFactors = FALSE
  )
  candidate_metadata <- list()
  excluded_inputs <- list()
  add_exclusion <- function(source_name, variable_name, reason) {
    excluded_inputs[[length(excluded_inputs) + 1L]] <<- data.frame(
      Source = source_name,
      Variable = variable_name,
      Reason = reason,
      stringsAsFactors = FALSE
    )
  }
  status_is_usable_for_transform <- function(x) {
    x %in% c(
      "Evidence supports stationarity",
      "Mixed or inconclusive; review"
    )
  }
  safe_slug <- function(x) {
    slug <- gsub("[^A-Za-z0-9]+", "_", x)
    gsub("^_+|_+$", "", slug)
  }

  add_candidate_form <- function(source_name, source_class, source_variable,
                                 series_key, target_scope, form_name,
                                 values, stationarity_status, rationale) {
    class_prefix <- switch(
      source_class,
      "Macroeconomic" = "Macro",
      "Y9C balance sheet" = "Balance",
      "Rate x balance interaction" = "Interaction",
      stop("Unexpected candidate source class.", call. = FALSE)
    )
    candidate_name <- make.names(paste(
      class_prefix, safe_slug(source_variable), form_name, sep = "_"
    ))
    if (candidate_name %in% names(candidate_data)) {
      stop("Duplicate candidate column name: ", candidate_name, call. = FALSE)
    }
    candidate_data[[candidate_name]] <<- as.numeric(values)
    candidate_metadata[[length(candidate_metadata) + 1L]] <<- data.frame(
      Candidate_Name = candidate_name,
      Source = source_name,
      Source_Class = source_class,
      Original_Variable = source_variable,
      Series_Key = series_key,
      Form = form_name,
      Target_Scope = target_scope,
      Stationarity_Status = stationarity_status,
      Inclusion_Rationale = rationale,
      stringsAsFactors = FALSE
    )
  }

  add_screened_series <- function(source_name, source_class, variable_name,
                                  values, target_scope = "Both",
                                  allow_log_growth = FALSE) {
    screen_row <- stationarity_summary[
      stationarity_summary$Source == source_name &
        stationarity_summary$Variable == variable_name,
      , drop = FALSE
    ]
    if (nrow(screen_row) != 1L) {
      stop(
        "Expected one stationarity summary row for ",
        source_name, " / ", variable_name, ".",
        call. = FALSE
      )
    }
    if (screen_row$Level_N[1L] < window_size + forecast_horizon) {
      add_exclusion(
        source_name, variable_name,
        paste0(
          screen_row$Level_N[1L], " usable quarters are insufficient for ",
          "one W32/H9 rolling forecast (at least ",
          window_size + forecast_horizon, " are required)."
        )
      )
      return(invisible(NULL))
    }

    series_key <- paste(source_name, variable_name, sep = "::")
    level_status <- screen_row$Level_Status[1L]
    add_candidate_form(
      source_name, source_class, variable_name, series_key, target_scope,
      "Level", values, level_status,
      "Raw source level retained as a conditional OLS forecasting candidate."
    )

    # A change is added when the level is non-stationary/inconclusive and
    # the screened change is stationary/inconclusive. This includes the
    # specifically requested BBB-yield change for review.
    if (level_status != "Evidence supports stationarity" &&
        status_is_usable_for_transform(
          screen_row$First_Difference_Status[1L]
        )) {
      add_candidate_form(
        source_name, source_class, variable_name, series_key, target_scope,
        "Difference", difference(values),
        screen_row$First_Difference_Status[1L],
        "Added because the level is non-stationary/inconclusive and the change passed or was retained for review."
      )
    }

    # Log growth is used for positive stock/index series where the screen
    # supports stationarity. Yield log-growth is not included; quarterly yield
    # changes were the approved form. VIX remains at level.
    if (isTRUE(allow_log_growth) &&
        identical(
          screen_row$Percent_Log_Growth_Status[1L],
          "Evidence supports stationarity"
        ) &&
        all(is.finite(values)) && all(values > 0)) {
      add_candidate_form(
        source_name, source_class, variable_name, series_key, target_scope,
        "LogGrowth", percent_log_growth(values, variable_name),
        screen_row$Percent_Log_Growth_Status[1L],
        "Added because the positive-series log-growth form passed the training-only ADF/KPSS screen."
      )
    }
    invisible(NULL)
  }

  macro_names <- names(macro_actual)[
    vapply(macro_actual, is.numeric, logical(1))
  ]
  macro_log_growth_allowed <- c(
    "Unemployment rate",
    "Dow Jones Total Stock Market Index (Level)",
    "Commercial Real Estate Price Index (Level)"
  )
  for (variable_name in macro_names) {
    add_screened_series(
      "Fed_Historic_Domestic_Actual",
      "Macroeconomic",
      variable_name,
      as.numeric(macro_actual[[variable_name]]),
      target_scope = "Both",
      allow_log_growth = variable_name %in% macro_log_growth_allowed
    )
  }

  balance_names <- names(balance_training)[
    vapply(balance_training, is.numeric, logical(1))
  ]
  for (variable_name in balance_names) {
    add_screened_series(
      "Morgan_Stanley_Y9C_Balance_Sheet",
      "Y9C balance sheet",
      variable_name,
      as.numeric(balance_training[[variable_name]]),
      target_scope = "Both",
      allow_log_growth = TRUE
    )
  }

  # Rebuild all six historically used rate x balance-sheet terms from current
  # Fed Actual and Y-9C source values; do not feed stale panel values.
  rate_3m <- as.numeric(macro_actual[["3-month Treasury rate"]])
  interaction_specs <- list(
    list(name = "Rate3M_x_TradingAssets",
         balance_variable = "Trading assets", target = "NIR"),
    list(name = "Rate3M_x_ReverseRepos",
         balance_variable = "Reverse repos", target = "NIR"),
    list(name = "Rate3M_x_Loans",
         balance_variable = "Loans held for investment", target = "NIR"),
    list(name = "Rate3M_x_DomesticDeposits",
         balance_variable = "Interest-bearing domestic deposits", target = "NIE"),
    list(name = "Rate3M_x_Repos",
         balance_variable = "Repos", target = "NIE"),
    list(name = "Rate3M_x_OtherBorrowing",
         balance_variable = "Other borrowed money", target = "NIE")
  )
  for (specification in interaction_specs) {
    values <- rate_3m * as.numeric(
      balance_training[[specification$balance_variable]]
    )
    add_screened_series(
      "Existing_Rate_Balance_Interactions",
      "Rate x balance interaction",
      specification$name,
      values,
      target_scope = specification$target,
      allow_log_growth = FALSE
    )
  }

  candidate_metadata <- do.call(rbind, candidate_metadata)
  rownames(candidate_metadata) <- NULL
  candidate_exclusions <- if (length(excluded_inputs)) {
    do.call(rbind, excluded_inputs)
  } else {
    data.frame(Source = character(0), Variable = character(0),
               Reason = character(0), stringsAsFactors = FALSE)
  }

  # Outcome values are not used as future predictors. The selected target's
  # own transformed lag is separately available as the optional AR term.
  outcome_variables <- stationarity_summary$Variable[
    stationarity_summary$Source == "Morgan_Stanley_Y9C_Outcomes"
  ]
  for (variable_name in outcome_variables) {
    add_exclusion(
      "Morgan_Stanley_Y9C_Outcomes",
      variable_name,
      "Excluded as a future predictor to prevent leakage; the selected target's own transformed lag is the optional AR term."
    )
  }
  # Legacy panel values are not independent inputs. Their concepts are
  # rebuilt from canonical current sources; legacy macro values can differ.
  add_exclusion(
    "selection_data.csv / selection_expense.csv",
    "Legacy macro, balance-sheet, interaction and outcome columns",
    paste0(
      "Not loaded as independent values. Current Fed/Y-9C series and the six ",
      "historical interactions are rebuilt above; overlapping legacy macro ",
      "values differ from the current source vintage."
    )
  )
  candidate_exclusions <- do.call(rbind, excluded_inputs)
  rownames(candidate_exclusions) <- NULL

  predictor_table <- candidate_data
  predictor_metadata_for_target <- function(target) {
    candidate_metadata[
      candidate_metadata$Target_Scope %in% c("Both", target),
      , drop = FALSE
    ]
  }
  nir_candidate_metadata <- predictor_metadata_for_target("NIR")
  nie_candidate_metadata <- predictor_metadata_for_target("NIE")
  nir_predictor_names <- nir_candidate_metadata$Candidate_Name
  nie_predictor_names <- nie_candidate_metadata$Candidate_Name

  alternative_groups_for_target <- function(metadata) {
    groups <- split(metadata$Candidate_Name, metadata$Series_Key)
    Filter(function(group) length(group) > 1L, groups)
  }
  nir_alternative_groups <- alternative_groups_for_target(
    nir_candidate_metadata
  )
  nie_alternative_groups <- alternative_groups_for_target(
    nie_candidate_metadata
  )

  balance_groups_for_target <- function(metadata) {
    is_balance <- metadata$Source_Class %in% c(
      "Y9C balance sheet", "Rate x balance interaction"
    )
    groups <- split(
      metadata$Candidate_Name[is_balance],
      metadata$Series_Key[is_balance]
    )
    Filter(function(group) length(group) > 0L, groups)
  }
  nir_balance_groups <- balance_groups_for_target(nir_candidate_metadata)
  nie_balance_groups <- balance_groups_for_target(nie_candidate_metadata)
  nir_balance_terms <- unlist(nir_balance_groups, use.names = FALSE)
  nie_balance_terms <- unlist(nie_balance_groups, use.names = FALSE)

  candidate_pool_for_output <- rbind(
    transform(nir_candidate_metadata, Model_Target = "NIR"),
    transform(nie_candidate_metadata, Model_Target = "NIE")
  )
  readr::write_csv(
    candidate_pool_for_output,
    file.path(output_dir, "training_candidate_pool.csv")
  )
  readr::write_csv(
    candidate_exclusions,
    file.path(output_dir, "candidate_source_exclusions.csv")
  )

  # 6. Generate models from zero through the stage-specific maximum.
  #    Different forms of the same underlying source cannot co-occur.
  make_candidate_sets <- function(pool, target_lag, alternative_groups,
                                  maximum_size) {
    candidate_pool <- c(pool, target_lag)
    all_sets <- list(character(0))
    if (maximum_size > 0L) {
      for (size in seq_len(maximum_size)) {
        all_sets <- c(
          all_sets,
          utils::combn(candidate_pool, size, simplify = FALSE)
        )
      }
    }
    is_valid_set <- function(selected) {
      all(vapply(
        alternative_groups,
        function(group) sum(group %in% selected) <= 1L,
        logical(1)
      ))
    }
    Filter(is_valid_set, all_sets)
  }

  if (isTRUE(PREVIEW_ONLY) && !isTRUE(RUN_MODEL_SEARCH)) {
    preview_rows <- list()
    for (target in c("NIR", "NIE")) {
      pool <- if (target == "NIR") nir_predictor_names else nie_predictor_names
      alternative_groups <- if (target == "NIR") {
        nir_alternative_groups
      } else {
        nie_alternative_groups
      }
      for (transform_name in c("Difference", "LogDifference")) {
        response_lag <- if (transform_name == "Difference") {
          paste0(target, "_Difference_Lag")
        } else {
          paste0(target, "_LogDifference_pct_Lag")
        }
        stage1_sets <- make_candidate_sets(
          pool, response_lag, alternative_groups,
          stage1_maximum_predictors
        )
        preview_rows[[length(preview_rows) + 1L]] <- data.frame(
          Target = target,
          Target_Transform = transform_name,
          Candidate_Predictor_Terms = length(pool),
          Stage1_Max_Predictors = stage1_maximum_predictors,
          Stage1_Model_Count = length(stage1_sets),
          Training_Origins = 20L,
          Stage1_Origin_Fits = length(stage1_sets) * 20L,
          Stage2_Shortlist_Size = shortlist_size,
          Stage2_Max_Predictors = maximum_predictors,
          stringsAsFactors = FALSE
        )
      }
    }
    preview <- do.call(rbind, preview_rows)
    readr::write_csv(
      preview, file.path(output_dir, "candidate_count_preview.csv")
    )
    message("Candidate preview only; no regressions were fit.")
    print(preview, row.names = FALSE)
    return(invisible(preview))
  }

  # 7. VIF is recorded as a review flag, matching the II/IE search. It does not
  #    automatically delete a candidate from the forecast comparison.
  maximum_vif <- function(training_rows, selected_predictors) {
    if (!length(selected_predictors)) return(NA_real_)
    x <- training_rows[, selected_predictors, drop = FALSE]
    if (ncol(x) == 1L) return(1)
    correlation <- suppressWarnings(stats::cor(x))
    if (any(!is.finite(correlation))) return(Inf)
    vif <- tryCatch(
      diag(solve(correlation)),
      error = function(e) rep(Inf, ncol(x))
    )
    if (any(!is.finite(vif))) return(Inf)
    max(vif)
  }

  mean_or_na <- function(x) {
    if (!any(is.finite(x))) return(NA_real_)
    mean(x[is.finite(x)])
  }

  # 8. Fit one OLS equation at a single rolling origin and recursively forecast
  #    nine quarters. Future macro/balance-sheet columns are realized training
  #    values, so the resulting score is conditional on those paths.
  forecast_one_origin <- function(model_data, target, response_column,
                                  response_lag, selected_predictors,
                                  origin, origin_row, future_rows,
                                  target_transform) {
    warning_messages <- character(0)

    result <- withCallingHandlers(
      tryCatch({
        formula <- if (length(selected_predictors)) {
          stats::reformulate(selected_predictors, response = response_column)
        } else {
          stats::as.formula(paste(response_column, "~ 1"))
        }
        fitted_model <- stats::lm(
          formula,
          data = model_data[origin_row, , drop = FALSE]
        )
        fit_summary <- summary(fitted_model)

        transformed_forecast <- numeric(forecast_horizon)
        previous_transformed_value <-
          model_data[[response_column]][origin]

        for (horizon_step in seq_len(forecast_horizon)) {
          prediction_row <- model_data[
            future_rows[horizon_step], selected_predictors, drop = FALSE
          ]
          if (response_lag %in% selected_predictors) {
            prediction_row[[response_lag]] <- previous_transformed_value
          }
          transformed_forecast[horizon_step] <- if (length(selected_predictors)) {
            as.numeric(stats::predict(fitted_model, newdata = prediction_row))
          } else {
            unname(stats::coef(fitted_model)[["(Intercept)"]])
          }
          if (!is.finite(transformed_forecast[horizon_step])) {
            stop("OLS produced a non-finite transformed forecast.", call. = FALSE)
          }
          previous_transformed_value <- transformed_forecast[horizon_step]
        }

        last_actual_level <- model_data[[target]][origin]
        level_forecast <- if (target_transform == "Difference") {
          last_actual_level + cumsum(transformed_forecast)
        } else {
          last_actual_level * exp(cumsum(transformed_forecast / 100))
        }
        list(
          success = TRUE,
          forecast = level_forecast,
          training_r_squared = fit_summary$r.squared,
          training_adjusted_r_squared = fit_summary$adj.r.squared,
          error = ""
        )
      }, error = function(e) {
        list(
          success = FALSE,
          forecast = rep(NA_real_, forecast_horizon),
          training_r_squared = NA_real_,
          training_adjusted_r_squared = NA_real_,
          error = conditionMessage(e)
        )
      }),
      warning = function(warning) {
        warning_messages <<- c(warning_messages, conditionMessage(warning))
        invokeRestart("muffleWarning")
      }
    )

    result$warning_count <- length(unique(warning_messages))
    result
  }

  # Evaluate one formula on every eligible training-only origin.
  evaluate_one_model <- function(model_data, target, target_transform,
                                 response_column, response_lag,
                                 selected_predictors, candidate_id, origins) {
    ape <- matrix(NA_real_, nrow = length(origins), ncol = forecast_horizon)
    absolute_error <- matrix(NA_real_, nrow = length(origins), ncol = forecast_horizon)
    max_vif_by_origin <- rep(NA_real_, length(origins))
    training_r_squared <- rep(NA_real_, length(origins))
    training_adjusted_r_squared <- rep(NA_real_, length(origins))
    failed_origin <- logical(length(origins))
    warned_origin <- logical(length(origins))

    for (origin_number in seq_along(origins)) {
      origin <- origins[origin_number]
      training_rows <- seq.int(origin - window_size + 1L, origin)
      future_rows <- seq.int(origin + 1L, origin + forecast_horizon)
      max_vif_by_origin[origin_number] <- maximum_vif(
        model_data[training_rows, , drop = FALSE], selected_predictors
      )

      forecast_result <- forecast_one_origin(
        model_data = model_data,
        target = target,
        response_column = response_column,
        response_lag = response_lag,
        selected_predictors = selected_predictors,
        origin = origin,
        origin_row = training_rows,
        future_rows = future_rows,
        target_transform = target_transform
      )
      failed_origin[origin_number] <- !forecast_result$success
      warned_origin[origin_number] <- forecast_result$warning_count > 0L
      training_r_squared[origin_number] <- forecast_result$training_r_squared
      training_adjusted_r_squared[origin_number] <-
        forecast_result$training_adjusted_r_squared

      if (forecast_result$success) {
        actual <- model_data[[target]][future_rows]
        forecast <- forecast_result$forecast
        absolute_error[origin_number, ] <- abs(actual - forecast)
        ape[origin_number, ] <- abs(actual - forecast) / abs(actual) * 100
      }
    }

    result <- data.frame(
      Candidate_ID = candidate_id,
      Target = target,
      Target_Transform = target_transform,
      Window = window_size,
      Predictors = paste(selected_predictors, collapse = " + "),
      Predictor_Count = length(selected_predictors),
      Average_MAPE_pct = mean_or_na(as.vector(ape)),
      Average_MAE_Billions = mean_or_na(as.vector(absolute_error)),
      Mean_Training_R_Squared = mean_or_na(training_r_squared),
      Mean_Training_Adjusted_R_Squared =
        mean_or_na(training_adjusted_r_squared),
      Failed_Origins = sum(failed_origin),
      Warned_Origins = sum(warned_origin),
      Max_VIF = if (all(is.na(max_vif_by_origin))) NA_real_ else
        max(max_vif_by_origin, na.rm = TRUE),
      stringsAsFactors = FALSE
    )
    result$VIF_Flag <- if (length(selected_predictors) == 0L) {
      "Not applicable: intercept-only model"
    } else if (is.finite(result$Max_VIF) && result$Max_VIF <= vif_review_limit) {
      "Within review threshold"
    } else {
      "Review: VIF > 5 or singular"
    }
    for (horizon_step in seq_len(forecast_horizon)) {
      result[[paste0("MAPE_H", horizon_step, "_pct")]] <-
        mean_or_na(ape[, horizon_step])
      result[[paste0("MAE_H", horizon_step, "_Billions")]] <-
        mean_or_na(absolute_error[, horizon_step])
    }
    result
  }

  # 9. Run all full-pool 0-3 models, then the 0-6 finalist grid.
  detected_cores <- suppressWarnings(parallel::detectCores(logical = TRUE))
  if (length(detected_cores) != 1L || is.na(detected_cores)) {
    detected_output <- suppressWarnings(system2(
      "getconf", "_NPROCESSORS_ONLN", stdout = TRUE, stderr = FALSE
    ))
    detected_cores <- suppressWarnings(as.integer(detected_output[1L]))
  }
  if (length(detected_cores) != 1L || is.na(detected_cores) ||
      detected_cores < 1L) {
    stop(
      "Could not verify the available CPU count; refusing to guess worker count.",
      call. = FALSE
    )
  }
  requested_workers <- suppressWarnings(as.integer(
    Sys.getenv("PPNR_WORKERS", as.character(detected_cores))
  ))
  if (length(requested_workers) != 1L || is.na(requested_workers) ||
      requested_workers < 1L) {
    stop("PPNR_WORKERS must be a positive integer.", call. = FALSE)
  }
  workers <- min(detected_cores, requested_workers)
  message(
    "Detected ", detected_cores, " CPU cores; running ",
    workers, " parallel workers."
  )

  score_candidate_stage <- function(candidate_sets, stage_name, target,
                                    transform_name, target_transform,
                                    response_column, response_lag,
                                    model_data, origins) {
    candidate_ids <- sprintf(
      "%s_%s_%s_%07d",
      stage_name, target, transform_name, seq_along(candidate_sets)
    )
    specifications <- data.frame(
      Candidate_ID = candidate_ids,
      Search_Stage = stage_name,
      Target = target,
      Target_Transform = transform_name,
      Predictor_Count = lengths(candidate_sets),
      Predictors = vapply(
        candidate_sets, paste, FUN.VALUE = character(1), collapse = " + "
      ),
      stringsAsFactors = FALSE
    )
    model_origin_fits <- length(candidate_sets) * length(origins)
    message(
      stage_name, " / ", target, " / ", transform_name, ": ",
      length(candidate_sets), " formulas x ", length(origins),
      " training origins = ", model_origin_fits,
      " OLS origin fits; workers=", workers, "."
    )

    score_one <- function(i) {
      evaluate_one_model(
        model_data = model_data,
        target = target,
        target_transform = target_transform,
        response_column = response_column,
        response_lag = response_lag,
        selected_predictors = candidate_sets[[i]],
        candidate_id = candidate_ids[i],
        origins = origins
      )
    }

    candidate_numbers <- seq_along(candidate_sets)
    scores <- vector("list", length(candidate_numbers))
    batch_size <- max(
      1L,
      as.integer(ceiling(length(candidate_numbers) * progress_step_pct / 100))
    )
    candidate_batches <- split(
      candidate_numbers,
      ceiling(seq_along(candidate_numbers) / batch_size)
    )
    checkpoint_file <- file.path(
      output_dir,
      paste0(
        tolower(stage_name), "_", tolower(target), "_",
        tolower(transform_name), "_checkpoint.csv"
      )
    )
    if (file.exists(checkpoint_file)) unlink(checkpoint_file)

    completed_candidates <- 0L
    last_reported_pct <- 0L
    for (batch_number in seq_along(candidate_batches)) {
      candidate_batch <- candidate_batches[[batch_number]]
      batch_scores <- if (.Platform$OS.type == "unix" && workers > 1L) {
        parallel::mclapply(
          candidate_batch, score_one, mc.cores = workers,
          mc.preschedule = TRUE, mc.set.seed = FALSE
        )
      } else {
        lapply(candidate_batch, score_one)
      }
      if (any(vapply(batch_scores, inherits, logical(1), "try-error"))) {
        stop(
          "A worker failed during ", stage_name, " / ", target, " / ",
          transform_name, " batch ", batch_number, ".",
          call. = FALSE
        )
      }
      scores[candidate_batch] <- batch_scores
      batch_result <- do.call(rbind, batch_scores)
      batch_result$Search_Stage <- stage_name
      readr::write_csv(
        batch_result,
        checkpoint_file,
        append = file.exists(checkpoint_file)
      )

      completed_candidates <- completed_candidates + length(candidate_batch)
      completed_pct <- floor(
        completed_candidates / length(candidate_numbers) * 100
      )
      if (completed_pct >= last_reported_pct + progress_step_pct ||
          completed_candidates == length(candidate_numbers)) {
        progress_line <- sprintf(
          "%s / %s / %s: %d%% (%d/%d models; %d/%d rolling-origin fits; %d workers)",
          stage_name, target, transform_name, completed_pct,
          completed_candidates, length(candidate_numbers),
          completed_candidates * length(origins), model_origin_fits, workers
        )
        message(progress_line)
        cat(progress_line, "\n", file = progress_file, append = TRUE)
        flush.console()
        last_reported_pct <- completed_pct
      }
    }

    results <- do.call(rbind, scores)
    results$Search_Stage <- stage_name
    list(
      results = results,
      specifications = specifications,
      model_origin_fits = model_origin_fits
    )
  }

  rank_stage1_predictors <- function(results, pool, metadata) {
    model_terms <- lapply(results$Predictors, function(text) {
      if (is.na(text) || !nzchar(text)) return(character(0))
      strsplit(text, " + ", fixed = TRUE)[[1L]]
    })
    rankings <- lapply(pool, function(predictor) {
      contains <- vapply(model_terms, function(terms) {
        predictor %in% terms
      }, logical(1))
      eligible <- contains & is.finite(results$Average_MAPE_pct) &
        results$Failed_Origins == 0L
      scores <- results$Average_MAPE_pct[eligible]
      data.frame(
        Predictor = predictor,
        Models_Containing_Predictor = sum(contains),
        Valid_Models_Containing_Predictor = sum(eligible),
        Best_Stage1_MAPE_pct = if (length(scores)) min(scores) else Inf,
        Median_Stage1_MAPE_pct = if (length(scores)) {
          stats::median(scores)
        } else {
          Inf
        },
        stringsAsFactors = FALSE
      )
    })
    rankings <- do.call(rbind, rankings)
    metadata_match <- match(rankings$Predictor, metadata$Candidate_Name)
    rankings$Source_Class <- metadata$Source_Class[metadata_match]
    rankings$Original_Variable <- metadata$Original_Variable[metadata_match]
    rankings$Form <- metadata$Form[metadata_match]
    rankings <- rankings[
      order(
        rankings$Best_Stage1_MAPE_pct,
        rankings$Median_Stage1_MAPE_pct,
        rankings$Predictor
      ),
      , drop = FALSE
    ]
    rankings$Shortlist_Rank <- seq_len(nrow(rankings))
    rankings
  }

  run_target <- function(target, predictor_table, predictor_names,
                         candidate_metadata, alternative_groups) {
    panel <- merge(
      outcomes,
      predictor_table[, c("Quarter", predictor_names), drop = FALSE],
      by = "Quarter", all = FALSE, sort = TRUE
    )
    panel <- panel[panel$Quarter <= training_end, , drop = FALSE]

    transform_names <- c(
      Difference = paste0(target, "_Difference"),
      LogDifference = paste0(target, "_LogDifference_pct")
    )
    lag_names <- c(
      Difference = paste0(target, "_Difference_Lag"),
      LogDifference = paste0(target, "_LogDifference_pct_Lag")
    )

    stage1_results_all <- list()
    stage1_specs_all <- list()
    stage2_results_all <- list()
    stage2_specs_all <- list()
    shortlist_all <- list()
    model_data_by_transform <- list()
    origin_counts <- integer(0)
    stage1_origin_fits <- 0
    stage2_origin_fits <- 0

    for (transform_name in names(transform_names)) {
      response_column <- transform_names[[transform_name]]
      response_lag <- lag_names[[transform_name]]
      required_columns <- unique(c(
        "Quarter", target, response_column, response_lag, predictor_names
      ))
      model_data <- panel[
        stats::complete.cases(panel[, required_columns, drop = FALSE]),
        required_columns, drop = FALSE
      ]
      model_data <- model_data[order(model_data$Quarter), , drop = FALSE]
      model_data_by_transform[[transform_name]] <- model_data

      if (nrow(model_data) <= window_size + forecast_horizon - 1L) {
        stop(
          "Not enough complete training observations for ", target,
          " / ", transform_name, call. = FALSE
        )
      }
      if (any(diff(quarter_index(model_data$Quarter)) != 1L)) {
        stop(
          "The complete-case panel has a quarter gap for ", target,
          " / ", transform_name, call. = FALSE
        )
      }

      # Every formula shares the same 20 training-only forecast origins.
      origins <- seq.int(
        window_size,
        nrow(model_data) - forecast_horizon
      )
      if (length(origins) != 20L) {
        stop(
          "Expected 20 common training-only origins for ", target,
          " / ", transform_name, "; found ", length(origins), ".",
          call. = FALSE
        )
      }
      origin_counts[transform_name] <- length(origins)

      stage1_sets <- make_candidate_sets(
        pool = predictor_names,
        target_lag = response_lag,
        alternative_groups = alternative_groups,
        maximum_size = stage1_maximum_predictors
      )
      stage1 <- score_candidate_stage(
        candidate_sets = stage1_sets,
        stage_name = "Stage1_0to3",
        target = target,
        transform_name = transform_name,
        target_transform = if (transform_name == "Difference") {
          "Difference"
        } else {
          "LogDifference"
        },
        response_column = response_column,
        response_lag = response_lag,
        model_data = model_data,
        origins = origins
      )
      stage1_origin_fits <- stage1_origin_fits + stage1$model_origin_fits
      stage1_rankings <- rank_stage1_predictors(
        stage1$results, predictor_names, candidate_metadata
      )
      shortlist <- head(stage1_rankings, shortlist_size)
      shortlist$Target <- target
      shortlist$Target_Transform <- transform_name
      shortlist_all[[transform_name]] <- shortlist

      stage2_sets <- make_candidate_sets(
        pool = shortlist$Predictor,
        target_lag = response_lag,
        alternative_groups = alternative_groups,
        maximum_size = maximum_predictors
      )
      stage2 <- score_candidate_stage(
        candidate_sets = stage2_sets,
        stage_name = "Stage2_0to6_shortlist25",
        target = target,
        transform_name = transform_name,
        target_transform = if (transform_name == "Difference") {
          "Difference"
        } else {
          "LogDifference"
        },
        response_column = response_column,
        response_lag = response_lag,
        model_data = model_data,
        origins = origins
      )
      stage2_origin_fits <- stage2_origin_fits + stage2$model_origin_fits

      stage1_results_all[[transform_name]] <- stage1$results
      stage1_specs_all[[transform_name]] <- stage1$specifications
      stage2_results_all[[transform_name]] <- stage2$results
      stage2_specs_all[[transform_name]] <- stage2$specifications

      readr::write_csv(
        stage1$results,
        file.path(
          output_dir,
          paste0("stage1_", target, "_", transform_name, "_results.csv")
        )
      )
      readr::write_csv(
        stage1_rankings,
        file.path(
          output_dir,
          paste0("stage1_", target, "_", transform_name,
                 "_predictor_ranking.csv")
        )
      )
      readr::write_csv(
        stage2$results,
        file.path(
          output_dir,
          paste0("stage2_", target, "_", transform_name, "_results.csv")
        )
      )
      readr::write_csv(
        shortlist,
        file.path(
          output_dir,
          paste0("stage2_", target, "_", transform_name,
                 "_shortlist.csv")
        )
      )
    }

    list(
      results = do.call(rbind, stage2_results_all),
      specifications = do.call(rbind, stage2_specs_all),
      stage1_results = do.call(rbind, stage1_results_all),
      stage1_specifications = do.call(rbind, stage1_specs_all),
      shortlists = do.call(rbind, shortlist_all),
      model_data_by_transform = model_data_by_transform,
      origin_counts = origin_counts,
      stage1_origin_fits = stage1_origin_fits,
      stage2_origin_fits = stage2_origin_fits,
      total_model_origin_fits = stage1_origin_fits + stage2_origin_fits
    )
  }

  nir_run <- run_target(
    target = "NIR",
    predictor_table = predictor_table,
    predictor_names = nir_predictor_names,
    candidate_metadata = nir_candidate_metadata,
    alternative_groups = nir_alternative_groups
  )
  nie_run <- run_target(
    target = "NIE",
    predictor_table = predictor_table,
    predictor_names = nie_predictor_names,
    candidate_metadata = nie_candidate_metadata,
    alternative_groups = nie_alternative_groups
  )

  # 10. Preserve full-pool Stage 1 and finalist Stage 2 outputs separately.
  all_results <- rbind(nir_run$results, nie_run$results)
  all_specifications <- rbind(
    nir_run$specifications, nie_run$specifications
  )
  all_stage1_results <- rbind(
    nir_run$stage1_results, nie_run$stage1_results
  )
  all_stage1_specifications <- rbind(
    nir_run$stage1_specifications, nie_run$stage1_specifications
  )
  all_shortlists <- rbind(nir_run$shortlists, nie_run$shortlists)
  all_results <- all_results[
    order(all_results$Target, all_results$Target_Transform,
          all_results$Average_MAPE_pct),
    , drop = FALSE
  ]

  # Show each model's balance-sheet terms and compare it with the otherwise
  # identical formula after removing those terms. This isolates the added
  # rolling-forecast value of balance-sheet information within this candidate set.
  balance_sheet_groups <- list(
    NIR = nir_balance_groups,
    NIE = nie_balance_groups
  )
  balance_sheet_terms <- list(
    NIR = nir_balance_terms,
    NIE = nie_balance_terms
  )
  split_predictor_names <- function(predictor_text) {
    if (is.na(predictor_text) || !nzchar(predictor_text)) return(character(0))
    strsplit(predictor_text, " + ", fixed = TRUE)[[1L]]
  }

  all_results$Balance_Sheet_Predictors <- vapply(
    seq_len(nrow(all_results)),
    function(i) {
      selected <- split_predictor_names(all_results$Predictors[i])
      paste(intersect(selected, balance_sheet_terms[[all_results$Target[i]]]),
            collapse = " + ")
    },
    FUN.VALUE = character(1)
  )
  all_results$Balance_Sheet_Item_Count <- vapply(
    seq_len(nrow(all_results)),
    function(i) {
      selected <- split_predictor_names(all_results$Predictors[i])
      as.integer(sum(vapply(
        balance_sheet_groups[[all_results$Target[i]]],
        function(group) any(group %in% selected),
        logical(1)
      )))
    },
    FUN.VALUE = integer(1)
  )
  all_results$Contains_Balance_Sheet <-
    all_results$Balance_Sheet_Item_Count > 0L
  all_results$Reduced_Predictors <- vapply(
    seq_len(nrow(all_results)),
    function(i) {
      selected <- split_predictor_names(all_results$Predictors[i])
      reduced <- setdiff(
        selected, balance_sheet_terms[[all_results$Target[i]]]
      )
      paste(reduced, collapse = " + ")
    },
    FUN.VALUE = character(1)
  )

  with_balance_sheet <- all_results[
    all_results$Contains_Balance_Sheet,
    c("Target", "Target_Transform", "Reduced_Predictors", "Candidate_ID",
      "Predictors", "Balance_Sheet_Predictors", "Balance_Sheet_Item_Count",
      "Average_MAPE_pct", "Average_MAE_Billions"),
    drop = FALSE
  ]
  names(with_balance_sheet)[names(with_balance_sheet) == "Candidate_ID"] <-
    "Candidate_ID_With_Balance_Sheet"
  names(with_balance_sheet)[names(with_balance_sheet) == "Predictors"] <-
    "Predictors_With_Balance_Sheet"
  names(with_balance_sheet)[names(with_balance_sheet) == "Average_MAPE_pct"] <-
    "MAPE_With_Balance_Sheet_pct"
  names(with_balance_sheet)[names(with_balance_sheet) == "Average_MAE_Billions"] <-
    "MAE_With_Balance_Sheet_Billions"

  without_balance_sheet <- all_results[
    !all_results$Contains_Balance_Sheet,
    c("Target", "Target_Transform", "Predictors", "Candidate_ID",
      "Average_MAPE_pct", "Average_MAE_Billions"),
    drop = FALSE
  ]
  names(without_balance_sheet)[names(without_balance_sheet) == "Predictors"] <-
    "Reduced_Predictors"
  names(without_balance_sheet)[names(without_balance_sheet) == "Candidate_ID"] <-
    "Candidate_ID_Without_Balance_Sheet"
  names(without_balance_sheet)[names(without_balance_sheet) == "Average_MAPE_pct"] <-
    "MAPE_Without_Balance_Sheet_pct"
  names(without_balance_sheet)[names(without_balance_sheet) == "Average_MAE_Billions"] <-
    "MAE_Without_Balance_Sheet_Billions"

  balance_sheet_comparison <- merge(
    with_balance_sheet,
    without_balance_sheet,
    by = c("Target", "Target_Transform", "Reduced_Predictors"),
    all.x = TRUE,
    sort = FALSE
  )
  balance_sheet_comparison$Delta_MAPE_pct <-
    balance_sheet_comparison$MAPE_With_Balance_Sheet_pct -
      balance_sheet_comparison$MAPE_Without_Balance_Sheet_pct
  balance_sheet_comparison$Delta_MAE_Billions <-
    balance_sheet_comparison$MAE_With_Balance_Sheet_Billions -
      balance_sheet_comparison$MAE_Without_Balance_Sheet_Billions

  top50 <- do.call(rbind, lapply(
    split(all_results, list(all_results$Target, all_results$Target_Transform),
          drop = TRUE),
    function(group) {
      eligible <- group[
        is.finite(group$Average_MAPE_pct) & group$Failed_Origins == 0L,
        , drop = FALSE
      ]
      eligible <- eligible[order(eligible$Average_MAPE_pct), , drop = FALSE]
      head(eligible, 50L)
    }
  ))

  top10 <- do.call(rbind, lapply(
    split(top50, list(top50$Target, top50$Target_Transform), drop = TRUE),
    function(group) head(group[order(group$Average_MAPE_pct), , drop = FALSE], 10L)
  ))

  # Save coefficient estimates, model-fit statistics and residual diagnostics
  # for presentation review. These are full-training descriptive fits of
  # models selected on rolling training scores; p-values are post-selection
  # evidence and do not establish causal effects.
  safe_test_result <- function(test_call) {
    tryCatch({
      test <- test_call()
      list(
        statistic = as.numeric(test$statistic[1L]),
        p_value = as.numeric(test$p.value),
        error = ""
      )
    }, error = function(e) {
      list(statistic = NA_real_, p_value = NA_real_, error = conditionMessage(e))
    })
  }

  diagnose_full_training_model <- function(result_row) {
    target <- result_row$Target[1L]
    transform_name <- result_row$Target_Transform[1L]
    response_column <- if (transform_name == "Difference") {
      paste0(target, "_Difference")
    } else {
      paste0(target, "_LogDifference_pct")
    }
    model_data <- if (target == "NIR") {
      nir_run$model_data_by_transform[[transform_name]]
    } else {
      nie_run$model_data_by_transform[[transform_name]]
    }
    selected_predictors <- split_predictor_names(result_row$Predictors[1L])
    formula <- if (length(selected_predictors)) {
      stats::reformulate(selected_predictors, response = response_column)
    } else {
      stats::as.formula(paste(response_column, "~ 1"))
    }
    fitted_model <- stats::lm(formula, data = model_data)
    fit_summary <- summary(fitted_model)
    coefficient_table <- as.data.frame(fit_summary$coefficients)
    coefficients <- data.frame(
      Candidate_ID = result_row$Candidate_ID[1L],
      Target = target,
      Target_Transform = transform_name,
      Predictor_Set = result_row$Predictors[1L],
      Training_Observations = nrow(model_data),
      Full_Training_R_Squared = fit_summary$r.squared,
      Full_Training_Adjusted_R_Squared = fit_summary$adj.r.squared,
      Residual_Standard_Error = fit_summary$sigma,
      Term = rownames(coefficient_table),
      Estimate = coefficient_table[["Estimate"]],
      Standard_Error = coefficient_table[["Std. Error"]],
      T_Statistic = coefficient_table[["t value"]],
      P_Value_Post_Selection = coefficient_table[["Pr(>|t|)"]],
      stringsAsFactors = FALSE
    )

    # VIF is screened on every rolling estimation window above. These
    # Breusch-Pagan and Breusch-Godfrey tests are different: they diagnose the
    # residuals after fitting, so they cannot be used to screen raw predictors
    # before a model exists. Shapiro-Wilk is included as a descriptive check.
    bp_result <- safe_test_result(function() lmtest::bptest(fitted_model))
    bg_result <- safe_test_result(function() {
      lmtest::bgtest(fitted_model, order = 4L, type = "Chisq")
    })
    shapiro_p_value <- tryCatch(
      stats::shapiro.test(stats::residuals(fitted_model))$p.value,
      error = function(e) NA_real_
    )
    model_diagnostics <- data.frame(
      Candidate_ID = result_row$Candidate_ID[1L],
      Target = target,
      Target_Transform = transform_name,
      Predictor_Set = result_row$Predictors[1L],
      Training_Observations = nrow(model_data),
      Full_Training_R_Squared = fit_summary$r.squared,
      Full_Training_Adjusted_R_Squared = fit_summary$adj.r.squared,
      Residual_Standard_Error = fit_summary$sigma,
      Breusch_Pagan_Statistic = bp_result$statistic,
      Breusch_Pagan_p_value = bp_result$p_value,
      Breusch_Pagan_Error = bp_result$error,
      Breusch_Godfrey_Order = 4L,
      Breusch_Godfrey_Statistic = bg_result$statistic,
      Breusch_Godfrey_p_value = bg_result$p_value,
      Breusch_Godfrey_Error = bg_result$error,
      Shapiro_Wilk_p_value = as.numeric(shapiro_p_value),
      stringsAsFactors = FALSE
    )
    list(coefficients = coefficients, diagnostics = model_diagnostics)
  }
  full_training_details <- lapply(
    seq_len(nrow(top10)),
    function(i) diagnose_full_training_model(top10[i, , drop = FALSE])
  )
  full_training_diagnostics <- do.call(rbind, lapply(
    full_training_details, `[[`, "coefficients"
  ))
  full_training_model_diagnostics <- do.call(rbind, lapply(
    full_training_details, `[[`, "diagnostics"
  ))

  readr::write_csv(
    all_stage1_specifications,
    file.path(output_dir, "stage1_0to3_candidate_specifications.csv")
  )
  readr::write_csv(
    all_stage1_results,
    file.path(output_dir, "stage1_0to3_all_model_results.csv")
  )
  readr::write_csv(
    all_shortlists,
    file.path(output_dir, "stage2_training_only_predictor_shortlists.csv")
  )
  readr::write_csv(
    all_specifications,
    file.path(output_dir, "stage2_0to6_candidate_specifications.csv")
  )
  readr::write_csv(
    all_results,
    file.path(output_dir, "all_ols_model_results.csv")
  )
  readr::write_csv(
    top50,
    file.path(output_dir, "top50_by_target_and_transform.csv")
  )
  readr::write_csv(
    balance_sheet_comparison,
    file.path(output_dir, "balance_sheet_incremental_comparison.csv")
  )
  readr::write_csv(
    full_training_diagnostics,
    file.path(output_dir, "top10_full_training_diagnostics.csv")
  )
  readr::write_csv(
    full_training_model_diagnostics,
    file.path(output_dir, "top10_full_training_residual_tests.csv")
  )

  run_metadata <- data.frame(
    Training_Start = outcomes$Quarter[1L],
    Training_End = training_end,
    Holdout_Loaded = FALSE,
    Window_Quarters = window_size,
    Forecast_Horizon_Quarters = forecast_horizon,
    Predictor_Count_Min = minimum_predictors,
    Stage1_Predictor_Count_Max = stage1_maximum_predictors,
    Stage2_Predictor_Count_Max = maximum_predictors,
    Stage2_Shortlist_Size = shortlist_size,
    CPU_Cores_Detected = detected_cores,
    Parallel_Workers_Used = workers,
    NIR_Stage1_Candidate_Models = nrow(
      nir_run$stage1_specifications[
        nir_run$stage1_specifications$Target == "NIR", , drop = FALSE
      ]
    ),
    NIE_Stage1_Candidate_Models = nrow(
      nie_run$stage1_specifications[
        nie_run$stage1_specifications$Target == "NIE", , drop = FALSE
      ]
    ),
    NIR_Stage2_Candidate_Models = nrow(
      nir_run$specifications[
        nir_run$specifications$Target == "NIR", , drop = FALSE
      ]
    ),
    NIE_Stage2_Candidate_Models = nrow(
      nie_run$specifications[
        nie_run$specifications$Target == "NIE", , drop = FALSE
      ]
    ),
    NIR_Stage1_Origin_Fits = nir_run$stage1_origin_fits,
    NIE_Stage1_Origin_Fits = nie_run$stage1_origin_fits,
    NIR_Stage2_Origin_Fits = nir_run$stage2_origin_fits,
    NIE_Stage2_Origin_Fits = nie_run$stage2_origin_fits,
    Total_Model_Origin_Fits =
      nir_run$total_model_origin_fits + nie_run$total_model_origin_fits,
    Predictor_Terms_NIR = length(nir_predictor_names),
    Predictor_Terms_NIE = length(nie_predictor_names),
    Held_to_Maturity_Securities_Included = FALSE,
    Nonstationary_Source_Levels_Retained = TRUE,
    Future_Predictor_Values =
      "Realized training-period macro/balance-sheet values; conditional evaluation",
    Inference_Note =
      "Forecast comparison only; nonstationary levels do not establish cointegration or justify causal interpretation.",
    stringsAsFactors = FALSE
  )
  run_metadata$Completed_Model_Count <- nrow(all_results)
  readr::write_csv(run_metadata, file.path(output_dir, "run_metadata.csv"))

  readme <- c(
    "# All-source training-only non-interest OLS search",
    "",
    "This run uses only Y-9C outcomes from 2009 Q1 through 2024 Q2. The final holdout file was not loaded.",
    "The forecast horizon is nine quarters and the rolling estimation window is 32 quarters. Each target has 20 common training-only forecast origins.",
    "Stage 1 exhaustively evaluates every valid 0-3 predictor formula from the full candidate pool. Stage 2 ranks predictors using only Stage 1 training-origin scores, keeps the best 25 terms for each target/response transform, and exhaustively evaluates every valid 0-6 formula from that shortlist.",
    "The maximum of six terms includes the optional own-target transformed lag. There is no minimum; zero predictors is the intercept-only baseline.",
    "The candidate pool is built from all 16 Fed Historic Domestic Actual macro series, all Y-9C balance-sheet series with enough history for W32/H9 evaluation, and six rate x balance-sheet interactions rebuilt from current source files.",
    "All raw source levels are retained as OLS forecasting candidates by user decision. Screened changes are included when the level is non-stationary/inconclusive and the change is stationary/inconclusive. Positive-series log growth is included when supported by the screen and economically appropriate. VIX remains at level; Treasury-rate log growth is not used. Alternative forms of one source series cannot enter the same model.",
    "Held-to-maturity securities has only 38 consecutive training observations and is excluded because W32/H9 requires at least 41. Y-9C outcome fields are not future predictors; the selected target's own transformed lag is optional.",
    "Older selection-panel values are not loaded as independent data vintages. Their variable concepts are rebuilt from current Fed and Y-9C sources. An observed difference in overlapping macro values is documented in candidate_source_exclusions.csv.",
    "Progress is written in batches. Each completed batch is checkpointed to a CSV so an interruption does not erase all prior model fits.",
    "all_ols_model_results.csv contains every Stage 2 candidate result. stage1_0to3_all_model_results.csv contains every full-pool Stage 1 result.",
    "Average_MAPE_pct and Average_MAE_Billions summarize all nine forecast quarters across 20 origins. Mean_Training_R_Squared and Mean_Training_Adjusted_R_Squared describe estimation fit, not forecast accuracy.",
    "VIF is recorded for each model-origin fit as a collinearity review flag; it does not silently remove models. Breusch-Pagan, order-4 Breusch-Godfrey and Shapiro-Wilk checks are reported for the top ten final models per target/response transform and are descriptive post-selection checks.",
    "Realized macro and balance-sheet values inside training validation paths are used, so results are conditional forecast comparisons, not real-time forecasts. The holdout remains reserved for later final evaluation.",
    "NIR means non-interest income; NIE means non-interest expense. NII means net interest income (II minus IE).",
    "",
    "Key files: training_candidate_pool.csv, candidate_source_exclusions.csv, candidate_count_preview.csv, stage1_0to3_candidate_specifications.csv, stage1_0to3_all_model_results.csv, stage2_training_only_predictor_shortlists.csv, stage2_0to6_candidate_specifications.csv, all_ols_model_results.csv, top50_by_target_and_transform.csv, balance_sheet_incremental_comparison.csv, residual diagnostics and run_metadata.csv."
  )
  writeLines(readme, file.path(output_dir, "README.md"))

  message("Training-only OLS search completed. Results: ", normalizePath(output_dir))
  invisible(all_results)
}

# Default is safe: no model fitting occurs unless explicitly enabled.
if (isTRUE(RUN_MODEL_SEARCH) || isTRUE(PREVIEW_ONLY)) {
  if (!isTRUE(STATIONARITY_REVIEW_COMPLETE)) {
    stop(
      "The full training-only stationarity screen must exist before candidate generation.",
      call. = FALSE
    )
  }
  run_noninterest_ols_search()
} else {
  message(
    "The all-source training-only OLS search is prepared. ",
    "No inputs are read or regressions fit unless PPNR_RUN_MODEL_SEARCH=TRUE."
  )
}
