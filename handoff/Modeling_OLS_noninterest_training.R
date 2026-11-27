# Training-only OLS search for the two non-interest PPNR components.
#
# Preparation status:
#   - This is a separate script; it does not change the existing II/IE searches.
#   - The current candidate pool is restricted and is not an exhaustive search
#     of every available macroeconomic and Y-9C balance-sheet series.
#     Broad stationarity screening is complete, but the pool still needs review.
#   - The final holdout is never loaded.
#   - The model search is disabled by default. Review the specification and set
#     RUN_MODEL_SEARCH <- TRUE only when the search is explicitly approved.
#   - Candidate models include macro variables and stationary transforms of a
#     small set of large balance-sheet items. Nested comparisons measure their
#     added forecast value.
#   - Impulse responses and Cholesky ordering are VAR tasks, not OLS tasks.
#   - NIR/NIE difference and log-difference forms passed the existing VAR screen.
#     Aggregate balance-sheet levels did not pass the ADF/KPSS screen, so only
#     the screened stationary changes/growth rates are candidate predictors.
#   - Treasury and BBB yield levels are retained as OLS forecasting candidates
#     as requested; their quarterly changes are added as separate candidates.
#     This does not establish cointegration or justify causal interpretation.
#
# Outcome names used in this project:
#   NIR = non-interest income
#   NIE = non-interest expense
#   NII = net interest income (II - IE), so it is not the NIR outcome.

RUN_MODEL_SEARCH <- FALSE
STATIONARITY_REVIEW_COMPLETE <- FALSE

run_noninterest_ols_search <- function() {
  # 1. Approved settings. Keep these aligned with the current training design.
  training_end <- "2024 Q2"
  window_size <- 32L
  forecast_horizon <- 9L
  minimum_predictors <- 0L  # Zero means intercept-only OLS; there is no minimum.
  maximum_predictors <- 6L
  vif_review_limit <- 5
  progress_step_pct <- 5L
  output_dir <- file.path("results", "ols_noninterest_training_20261119")
  dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
  progress_file <- file.path(output_dir, "progress.log")
  writeLines(
    "Training-only NIR/NIE OLS search initialized.",
    progress_file
  )

  train_file <- file.path(
    "data_splits", "train_y9c_outcomes_2009Q1_2024Q2.csv"
  )
  macro_file <- "2025-Table_1A_Historic_Domestic.csv"
  balance_sheet_file <- "Morgan_Stanley_Balance_Sheet.csv"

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

  required_files <- c(train_file, macro_file, balance_sheet_file)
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

  # 4. Prepare a small common macro pool from the historical "Actual" series.
  #    The Fed stress-test path is outside this training-only OLS exercise.
  macro_raw <- readr::read_csv(macro_file, show_col_types = FALSE)
  macro_actual <- macro_raw[
    macro_raw[["Scenario Name"]] == "Actual" &
      macro_raw$Date <= training_end,
    , drop = FALSE
  ]
  macro_predictors <- data.frame(
    Quarter = as.character(macro_actual$Date),
    Real_GDP_Growth = as.numeric(macro_actual[["Real GDP growth"]]),
    Rate_3M = as.numeric(macro_actual[["3-month Treasury rate"]]),
    Rate_10Y = as.numeric(macro_actual[["10-year Treasury yield"]]),
    BBB_Yield = as.numeric(macro_actual[["BBB corporate yield"]]),
    VIX = as.numeric(macro_actual[["Market Volatility Index (Level)"]]),
    stringsAsFactors = FALSE
  )
  macro_predictors <- macro_predictors[
    order(macro_predictors$Quarter), , drop = FALSE
  ]
  macro_predictors$Rate_Change <- difference(macro_predictors$Rate_3M)
  macro_predictors$Rate_10Y_Change <- difference(macro_predictors$Rate_10Y)
  macro_predictors$BBB_Yield_Change <- difference(macro_predictors$BBB_Yield)
  macro_predictor_names <- c(
    "Real_GDP_Growth", "Rate_3M", "Rate_10Y", "BBB_Yield", "VIX",
    "Rate_Change", "Rate_10Y_Change", "BBB_Yield_Change"
  )

  # 5. Use only a few Y-9C balance-sheet items, as the contact recommended.
  #    NIR: total assets, trading assets and loans.
  #    NIE: total assets, total liabilities and trading liabilities.
  balance_raw <- readr::read_csv(balance_sheet_file, show_col_types = FALSE)
  balance <- data.frame(
    Quarter = as.character(balance_raw$Date),
    Total_Assets = as.numeric(balance_raw[["Total assets"]]),
    Trading_Assets = as.numeric(balance_raw[["Trading assets"]]),
    Loans = as.numeric(balance_raw[["Loans held for investment"]]),
    Total_Liabilities = as.numeric(balance_raw[["Total liabilities"]]),
    Trading_Liabilities = as.numeric(balance_raw[["Trading liabilities"]]),
    stringsAsFactors = FALSE
  )
  balance <- balance[balance$Quarter <= training_end, , drop = FALSE]
  balance <- balance[order(balance$Quarter), , drop = FALSE]
  balance$Total_Assets_Growth <- percent_log_growth(
    balance$Total_Assets, "Total_Assets"
  )
  balance$Total_Assets_Change <- difference(balance$Total_Assets)
  balance$Trading_Assets_Growth <- percent_log_growth(
    balance$Trading_Assets, "Trading_Assets"
  )
  balance$Trading_Assets_Change <- difference(balance$Trading_Assets)
  balance$Loans_Change <- difference(balance$Loans)
  # Loans log growth did not pass the ADF/KPSS screen; use the stationary change.
  balance$Total_Liabilities_Change <- difference(balance$Total_Liabilities)
  balance$Total_Liabilities_Growth <- percent_log_growth(
    balance$Total_Liabilities, "Total_Liabilities"
  )
  balance$Trading_Liabilities_Change <- difference(balance$Trading_Liabilities)
  balance$Trading_Liabilities_Growth <- percent_log_growth(
    balance$Trading_Liabilities, "Trading_Liabilities"
  )

  # The ADF/KPSS screen found non-stationarity (or inconclusive evidence) in
  # the five aggregate stock levels. Include only stationary transformations.
  # For assets and liabilities, retain both passing forms as mutually exclusive
  # candidates; for loans, retain only its passing first difference.
  nir_predictor_names <- c(
    macro_predictor_names,
    "Total_Assets_Change", "Total_Assets_Growth",
    "Trading_Assets_Change", "Trading_Assets_Growth",
    "Loans_Change"
  )
  nie_predictor_names <- c(
    macro_predictor_names,
    "Total_Assets_Change", "Total_Assets_Growth",
    "Total_Liabilities_Change", "Total_Liabilities_Growth",
    "Trading_Liabilities_Change", "Trading_Liabilities_Growth"
  )
  nir_alternative_groups <- list(
    c("Total_Assets_Change", "Total_Assets_Growth"),
    c("Trading_Assets_Change", "Trading_Assets_Growth"),
    "Loans_Change"
  )
  nie_alternative_groups <- list(
    c("Total_Assets_Change", "Total_Assets_Growth"),
    c("Total_Liabilities_Change", "Total_Liabilities_Growth"),
    c("Trading_Liabilities_Change", "Trading_Liabilities_Growth")
  )
  predictor_table <- merge(
    macro_predictors, balance, by = "Quarter", all = FALSE, sort = TRUE
  )

  # Fail early if the expected macro or balance-sheet columns are unavailable.
  missing_nir <- setdiff(nir_predictor_names, names(predictor_table))
  missing_nie <- setdiff(nie_predictor_names, names(predictor_table))
  if (length(missing_nir) || length(missing_nie)) {
    stop(
      "Candidate input columns missing. NIR: ", paste(missing_nir, collapse = ", "),
      "; NIE: ", paste(missing_nie, collapse = ", "),
      call. = FALSE
    )
  }

  # 6. Create model specifications from zero through six predictors. The
  #    zero-predictor case is the intercept-only OLS benchmark. A target lag,
  #    when selected, counts toward the six-predictor maximum.
  make_candidate_sets <- function(pool, target_lag, alternative_groups) {
    candidate_pool <- c(pool, target_lag)
    all_sets <- list()
    for (size in minimum_predictors:maximum_predictors) {
      if (size == 0L) {
        all_sets <- c(all_sets, list(character(0)))
      } else {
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

  # 9. Assemble one target panel and run the two stationary response families.
  run_target <- function(target, predictor_table, predictor_names,
                         alternative_groups) {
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

    all_results <- list()
    all_specs <- list()
    model_data_by_transform <- list()
    origin_counts <- integer(0)
    total_model_origin_fits <- 0L

    for (transform_name in names(transform_names)) {
      response_column <- transform_names[[transform_name]]
      response_lag <- lag_names[[transform_name]]
      candidate_sets <- make_candidate_sets(
        pool = predictor_names,
        target_lag = response_lag,
        alternative_groups = alternative_groups
      )
      if (!length(candidate_sets)) {
        stop("No candidate formulas generated for ", target, call. = FALSE)
      }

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

      # Origins are last-observed quarters; all fitted forecasts stop by 2024 Q2.
      origins <- seq.int(
        window_size,
        nrow(model_data) - forecast_horizon
      )
      model_origin_fits <- length(candidate_sets) * length(origins)
      origin_counts[transform_name] <- length(origins)
      total_model_origin_fits <- total_model_origin_fits + model_origin_fits
      message(
        target, " / ", transform_name, ": ", length(candidate_sets),
        " candidate formulas x ", length(origins), " training origins = ",
        model_origin_fits, " OLS origin fits."
      )

      candidate_ids <- sprintf(
        "%s_%s_%05d", target, transform_name, seq_along(candidate_sets)
      )
      all_specs[[transform_name]] <- data.frame(
        Candidate_ID = candidate_ids,
        Target = target,
        Target_Transform = transform_name,
        Predictor_Count = lengths(candidate_sets),
        Predictors = vapply(
          candidate_sets, paste, FUN.VALUE = character(1), collapse = " + "
        ),
        stringsAsFactors = FALSE
      )

      detected_cores <- parallel::detectCores(logical = FALSE)
      default_workers <- if (is.na(detected_cores)) 1L else
        max(1L, min(8L, detected_cores - 2L))
      requested_workers <- suppressWarnings(as.integer(
        Sys.getenv("PPNR_WORKERS", "")
      ))
      workers <- if (length(requested_workers) == 1L &&
                     is.finite(requested_workers) && requested_workers > 0L) {
        min(8L, requested_workers)
      } else {
        default_workers
      }

      score_one <- function(i) {
        evaluate_one_model(
          model_data = model_data,
          target = target,
          target_transform = if (transform_name == "Difference") {
            "Difference"
          } else {
            "LogDifference"
          },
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
      completed_candidates <- 0L
      last_reported_pct <- 0L
      for (candidate_batch in candidate_batches) {
        batch_scores <- if (.Platform$OS.type == "unix" && workers > 1L) {
          parallel::mclapply(
            candidate_batch, score_one, mc.cores = workers,
            mc.preschedule = TRUE, mc.set.seed = FALSE
          )
        } else {
          lapply(candidate_batch, score_one)
        }
        scores[candidate_batch] <- batch_scores
        completed_candidates <- completed_candidates + length(candidate_batch)
        completed_pct <- floor(
          completed_candidates / length(candidate_numbers) * 100
        )
        if (completed_pct >= last_reported_pct + progress_step_pct ||
            completed_candidates == length(candidate_numbers)) {
          progress_line <- sprintf(
            "%s / %s: %d%% (%d/%d candidate models; %d/%d rolling-origin fits)",
            target, transform_name, completed_pct, completed_candidates,
            length(candidate_numbers), completed_candidates * length(origins),
            model_origin_fits
          )
          message(progress_line)
          cat(progress_line, "\n", file = progress_file, append = TRUE)
          flush.console()
          last_reported_pct <- completed_pct
        }
      }
      all_results[[transform_name]] <- do.call(rbind, scores)
    }

    list(
      results = do.call(rbind, all_results),
      specifications = do.call(rbind, all_specs),
      model_data_by_transform = model_data_by_transform,
      origin_counts = origin_counts,
      total_model_origin_fits = total_model_origin_fits
    )
  }

  nir_run <- run_target(
    target = "NIR",
    predictor_table = predictor_table,
    predictor_names = nir_predictor_names,
    alternative_groups = nir_alternative_groups
  )
  nie_run <- run_target(
    target = "NIE",
    predictor_table = predictor_table,
    predictor_names = nie_predictor_names,
    alternative_groups = nie_alternative_groups
  )

  # 10. Save the complete model ranking and the best 50 per target/transformation.
  all_results <- rbind(nir_run$results, nie_run$results)
  all_specifications <- rbind(
    nir_run$specifications, nie_run$specifications
  )
  all_results <- all_results[
    order(all_results$Target, all_results$Target_Transform,
          all_results$Average_MAPE_pct),
    , drop = FALSE
  ]

  # Show each model's balance-sheet terms and compare it with the otherwise
  # identical formula after removing those terms. This isolates the added
  # rolling-forecast value of balance-sheet information within this candidate set.
  balance_sheet_groups <- list(
    NIR = nir_alternative_groups,
    NIE = nie_alternative_groups
  )
  balance_sheet_terms <- list(
    NIR = unlist(nir_alternative_groups, use.names = FALSE),
    NIE = unlist(nie_alternative_groups, use.names = FALSE)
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
    all_specifications,
    file.path(output_dir, "candidate_specifications.csv")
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
    Predictor_Count_Max = maximum_predictors,
    Distinct_Balance_Sheet_Items_Max = 3L,
    Nonstationary_Macro_Levels_Retained = TRUE,
    NIR_Candidate_Models = sum(nir_run$specifications$Target == "NIR"),
    NIE_Candidate_Models = sum(nie_run$specifications$Target == "NIE"),
    NIR_Training_Origins = nir_run$origin_counts[1L],
    NIE_Training_Origins = nie_run$origin_counts[1L],
    Total_Model_Origin_Fits =
      nir_run$total_model_origin_fits + nie_run$total_model_origin_fits,
    Future_Predictor_Values =
      "Realized training-period macro/balance-sheet values; conditional evaluation",
    Inference_Note =
      "Forecast comparison only; nonstationary macro levels are retained by design, and coefficients are not causal or cointegration-validated.",
    stringsAsFactors = FALSE
  )
  run_metadata$Completed_Model_Count <- nrow(all_results)
  readr::write_csv(run_metadata, file.path(output_dir, "run_metadata.csv"))

  readme <- c(
    "# Preliminary restricted-pool non-interest OLS search",
    "",
    "This is not an exhaustive search of all available macroeconomic and Y-9C balance-sheet variables. The broad training-only stationarity screen has been run, but this restricted candidate pool remains preliminary; review the full-series summary before treating any model ranking as final.",
    "",
    "The search uses the approved Y-9C training outcomes through 2024 Q2.",
    "The final holdout was not loaded. Forecast horizon is nine quarters and the fixed rolling window is 32 quarters.",
    "Each response is searched in first-difference and percent log-difference form; forecasts are reconstructed to component levels.",
    "Candidate formulas contain 0–6 predictors including an optional transformed target lag. Zero predictors is the intercept-only baseline.",
    "The balance-sheet pool is intentionally narrow: NIR uses changes/growth rates of total assets and trading assets plus the change in loans; NIE uses changes/growth rates of total assets, total liabilities and trading liabilities. Non-stationary balance-sheet levels are excluded. When both the first difference and log growth passed the ADF/KPSS screen, they are separate, mutually exclusive candidate forms.",
    "Macro candidates include the 3-month, 10-year and BBB yield levels and their screened quarterly changes. Non-stationary/inconclusive macro levels are retained as OLS forecasting candidates by user decision; this does not establish cointegration and limits coefficient inference.",
    "balance_sheet_incremental_comparison.csv pairs each model containing balance-sheet information with the same formula after those terms are removed.",
    "Mean_Training_R_Squared and Mean_Training_Adjusted_R_Squared summarize in-sample fit within the rolling 32-quarter estimation windows; they are not forecast-accuracy measures.",
    "progress.log reports candidate-model completion percentages within each target and response transformation.",
    "For the ten best models per target and response transform, top10_full_training_diagnostics.csv records coefficients and fit statistics; top10_full_training_residual_tests.csv reports Breusch-Pagan heteroskedasticity, order-4 Breusch-Godfrey serial-correlation and Shapiro-Wilk residual checks.",
    "Residual-test p-values are descriptive and post-selection. They should inform review of the selected specifications, not be interpreted as causal evidence or as a predictor-level screening test.",
    "VIF is flagged for review, not used to silently remove candidates.",
    "Future macro and balance-sheet predictors inside the training validation paths are realized values; scores are conditional, not real-time forecasts.",
    "NIR means non-interest income; NIE means non-interest expense. NII means net interest income (II minus IE).",
    "",
    "Files: candidate_specifications.csv, all_ols_model_results.csv, top50_by_target_and_transform.csv, balance_sheet_incremental_comparison.csv, top10_full_training_diagnostics.csv, top10_full_training_residual_tests.csv, run_metadata.csv and progress.log."
  )
  writeLines(readme, file.path(output_dir, "README.md"))

  message("Training-only OLS search completed. Results: ", normalizePath(output_dir))
  invisible(all_results)
}

# Safety gate: sourcing this file only reports that the search is prepared.
# No input files are read and no regressions are fit unless this is changed.
if (isTRUE(RUN_MODEL_SEARCH)) {
  if (!isTRUE(STATIONARITY_REVIEW_COMPLETE)) {
    stop(
      "Review stationarity diagnostics for the balance-sheet candidate variables before enabling the OLS search.",
      call. = FALSE
    )
  }
  run_noninterest_ols_search()
} else {
  message(
    "Preparation only: NIR/NIE OLS search is not running. ",
    "Review this script and explicitly enable RUN_MODEL_SEARCH when ready."
  )
}
