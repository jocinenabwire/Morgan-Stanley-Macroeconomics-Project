# Preparation-only input and candidate review for an origin-only II backtest.
#
# By default this script prepares inputs and search counts only. The optional
# search uses training-period data through 2024 Q2, a 32-quarter window and a
# nine-quarter forecast. It compares AR(1) and last-value predictor paths.
# Every origin uses only information through the prior quarter; future actual
# predictor values are never passed into the model. II is modeled in levels,
# with optional II_lag recursion, matching the Interest Expense specification.

training_end <- "2024 Q2"
window_size <- 32L
forecast_horizon <- 9L
minimum_predictors <- 0L
maximum_predictors <- 6L
stage1_maximum_predictors <- 3L
stage2_shortlist_size <- 3L
predictor_path_methods <- c("AR1", "LastValue")
RUN_MODEL_SEARCH <- identical(Sys.getenv("PPNR_RUN_II_SEARCH"), "TRUE")

output_dir <- file.path("results", "ii_origin_only_preparation_20261120")

quarter_from_date <- function(x) {
  date_value <- as.Date(x)
  quarter_number <- ((as.integer(format(date_value, "%m")) - 1L) %/% 3L) + 1L
  paste0(format(date_value, "%Y"), " Q", quarter_number)
}

quarter_index <- function(x) {
  parts <- strsplit(as.character(x), " Q", fixed = TRUE)
  if (any(lengths(parts) != 2L)) {
    stop("Unexpected quarter label.", call. = FALSE)
  }
  vapply(parts, function(z) {
    as.integer(z[1L]) * 4L + as.integer(z[2L]) - 1L
  }, integer(1))
}

quarter_label <- function(index) {
  paste0(index %/% 4L, " Q", index %% 4L + 1L)
}

lag_one <- function(x) c(NA_real_, head(as.numeric(x), -1L))

difference <- function(x) c(NA_real_, diff(as.numeric(x)))

percent_log_growth <- function(x) {
  x <- as.numeric(x)
  result <- rep(NA_real_, length(x))
  if (length(x) > 1L) {
    for (i in 2L:length(x)) {
      if (is.finite(x[i]) && is.finite(x[i - 1L]) &&
          x[i] > 0 && x[i - 1L] > 0) {
        result[i] <- 100 * (log(x[i]) - log(x[i - 1L]))
      }
    }
  }
  result
}

safe_slug <- function(x) {
  slug <- gsub("[^A-Za-z0-9]+", "_", x)
  gsub("^_+|_+$", "", slug)
}

status_is_usable_for_transform <- function(x) {
  x %in% c(
    "Evidence supports stationarity",
    "Mixed or inconclusive; review"
  )
}

# Define an AR(1) in raw levels, estimated only from the supplied history.
# This helper is included for the later forecast-path step; it is not called
# by this preparation-only script.
forecast_raw_series <- function(history, steps, method, window_size = 32L) {
  history <- as.numeric(history)
  if (steps < 0L || !length(history) || !is.finite(tail(history, 1L))) {
    stop("A forecast path needs a finite latest observation and nonnegative horizon.",
         call. = FALSE)
  }
  if (method == "LastValue") return(rep(tail(history, 1L), steps))
  if (method != "AR1" || length(history) < window_size ||
      any(!is.finite(tail(history, window_size)))) {
    stop("AR1 needs a complete, contiguous W32 history.", call. = FALSE)
  }
  history <- tail(history, window_size)
  if (stats::sd(history) < sqrt(.Machine$double.eps)) {
    return(rep(tail(history, 1L), steps))
  }
  lagged <- head(history, -1L)
  current <- tail(history, -1L)
  fit <- stats::lm(current ~ lagged)
  coefficients <- stats::coef(fit)
  if (length(coefficients) != 2L || any(!is.finite(coefficients))) {
    stop("AR1 returned non-finite coefficients.", call. = FALSE)
  }
  result <- numeric(steps)
  previous <- tail(history, 1L)
  for (i in seq_len(steps)) {
    result[i] <- coefficients[1L] + coefficients[2L] * previous
    if (!is.finite(result[i])) {
      stop("AR1 produced a non-finite forecast.", call. = FALSE)
    }
    previous <- result[i]
  }
  result
}

# 1. Load the approved training outcomes and source inputs.
outcome_file <- file.path(
  "data_splits", "train_y9c_outcomes_2009Q1_2024Q2.csv"
)
macro_file <- "2025-Table_1A_Historic_Domestic.csv"
balance_file <- "Morgan_Stanley_Balance_Sheet.csv"
stationarity_file <- file.path(
  "results", "all_input_stationarity_20261119",
  "all_available_training_series_summary.csv"
)
required_files <- c(outcome_file, macro_file, balance_file, stationarity_file)
missing_files <- required_files[!file.exists(required_files)]
if (length(missing_files)) {
  stop("Missing input file(s): ", paste(missing_files, collapse = ", "),
       call. = FALSE)
}

# The Y-9C outcome file already contains only the 2009 Q1–2024 Q2 training set.
outcomes_raw <- read.csv(outcome_file, check.names = FALSE)
outcome_quarters <- quarter_from_date(outcomes_raw$Date)
outcomes <- data.frame(
  Quarter = outcome_quarters,
  II = as.numeric(outcomes_raw[["Total interest income"]]),
  stringsAsFactors = FALSE
)
if (nrow(outcomes) != 62L || tail(outcomes$Quarter, 1L) != training_end ||
    anyDuplicated(outcomes$Quarter) ||
    any(diff(quarter_index(outcomes$Quarter)) != 1L)) {
  stop("Training outcomes must be consecutive from 2009 Q1 to 2024 Q2.",
       call. = FALSE)
}
outcomes$II_lag <- lag_one(outcomes$II)

# Read only source rows needed through the training cutoff.
macro_raw <- read.csv(macro_file, nrows = 194L, check.names = FALSE)
macro_actual <- macro_raw[
  macro_raw[["Scenario Name"]] == "Actual" &
    macro_raw$Date <= training_end,
  , drop = FALSE
]
macro_match <- match(outcome_quarters, as.character(macro_actual$Date))
if (anyNA(macro_match) || tail(macro_actual$Date, 1L) != training_end) {
  stop("Fed Actual inputs must cover training through 2024 Q2.",
       call. = FALSE)
}
macro_training <- macro_actual[macro_match, , drop = FALSE]

balance_raw <- read.csv(balance_file, nrows = 62L, check.names = FALSE)
balance_match <- match(outcome_quarters, as.character(balance_raw$Date))
if (anyNA(balance_match) || tail(balance_raw$Date, 1L) != training_end) {
  stop("Y-9C balance-sheet inputs must cover training through 2024 Q2.",
       call. = FALSE)
}
balance_training <- balance_raw[balance_match, , drop = FALSE]
stationarity_summary <- read.csv(stationarity_file, check.names = FALSE)

# 2. Store current raw series by source identity. Candidate features for target
#    quarter q use source observations from q-1, matching the II panel's lag.
raw_series <- list()
raw_metadata <- list()
add_raw_series <- function(source, source_class, variable_name, values) {
  series_key <- paste(source, variable_name, sep = "::")
  series_id <- make.names(paste(source_class, safe_slug(variable_name),
                                sep = "_"))
  if (series_id %in% names(raw_series)) {
    stop("Duplicate raw series identifier: ", series_id, call. = FALSE)
  }
  raw_series[[series_id]] <<- as.numeric(values)
  raw_metadata[[length(raw_metadata) + 1L]] <<- data.frame(
    Series_ID = series_id,
    Series_Key = series_key,
    Source = source,
    Source_Class = source_class,
    Original_Variable = variable_name,
    stringsAsFactors = FALSE
  )
  series_id
}

macro_numeric_names <- names(macro_training)[
  vapply(macro_training, is.numeric, logical(1))
]
balance_numeric_names <- names(balance_training)[
  vapply(balance_training, is.numeric, logical(1))
]

for (variable_name in macro_numeric_names) {
  add_raw_series(
    "Fed_Historic_Domestic_Actual", "Macroeconomic", variable_name,
    macro_training[[variable_name]]
  )
}
for (variable_name in balance_numeric_names) {
  add_raw_series(
    "Morgan_Stanley_Y9C_Balance_Sheet", "Y9C balance sheet", variable_name,
    balance_training[[variable_name]]
  )
}

# Interest-income interactions retained from the existing II candidate family.
interaction_specs <- list(
  list(name = "Rate3M_x_TradingAssets", balance = "Trading assets"),
  list(name = "Rate3M_x_ReverseRepos", balance = "Reverse repos"),
  list(name = "Rate3M_x_Loans", balance = "Loans held for investment")
)
rate_3m <- as.numeric(macro_training[["3-month Treasury rate"]])
interaction_ids <- character(length(interaction_specs))
for (i in seq_along(interaction_specs)) {
  specification <- interaction_specs[[i]]
  interaction_ids[i] <- add_raw_series(
    "Existing_Rate_Balance_Interactions", "Rate x balance interaction",
    specification$name,
    rate_3m * as.numeric(balance_training[[specification$balance]])
  )
}

rate_3m_series_id <- make.names(paste(
  "Macroeconomic", safe_slug("3-month Treasury rate"), sep = "_"
))
interaction_map <- lapply(seq_along(interaction_specs), function(i) {
  balance_name <- interaction_specs[[i]]$balance
  list(
    interaction_id = interaction_ids[i],
    rate_id = rate_3m_series_id,
    balance_id = make.names(paste(
      "Y9C balance sheet", safe_slug(balance_name), sep = "_"
    ))
  )
})

raw_metadata <- do.call(rbind, raw_metadata)
rownames(raw_metadata) <- NULL

# 3. Rebuild candidate forms from the training-only stationarity screen.
candidate_data <- data.frame(Quarter = outcome_quarters,
                             stringsAsFactors = FALSE)
candidate_metadata <- list()
candidate_exclusions <- list()

add_exclusion <- function(source, variable_name, reason) {
  candidate_exclusions[[length(candidate_exclusions) + 1L]] <<- data.frame(
    Source = source,
    Variable = variable_name,
    Reason = reason,
    stringsAsFactors = FALSE
  )
}

add_screened_series <- function(source, source_class, variable_name,
                                series_id, target_scope = "II",
                                allow_log_growth = FALSE) {
  screen_row <- stationarity_summary[
    stationarity_summary$Source == source &
      stationarity_summary$Variable == variable_name,
    , drop = FALSE
  ]
  if (nrow(screen_row) != 1L) {
    stop("Expected one stationarity row for ", source, " / ", variable_name,
         call. = FALSE)
  }
  if (screen_row$Level_N[1L] < window_size + forecast_horizon) {
    add_exclusion(
      source, variable_name,
      paste0(screen_row$Level_N[1L], " usable quarters; W32/H9 needs at least ",
             window_size + forecast_horizon, ".")
    )
    return(invisible(NULL))
  }

  # The source value used for target q is the latest value available from q-1.
  lagged_source <- lag_one(raw_series[[series_id]])
  series_key <- paste(source, variable_name, sep = "::")
  class_prefix <- switch(
    source_class,
    "Macroeconomic" = "Macro",
    "Y9C balance sheet" = "Balance",
    "Rate x balance interaction" = "Interaction",
    stop("Unexpected source class.", call. = FALSE)
  )

  add_form <- function(form_name, values, status, rationale) {
    candidate_name <- make.names(paste(
      class_prefix, safe_slug(variable_name), form_name, sep = "_"
    ))
    if (candidate_name %in% names(candidate_data)) {
      stop("Duplicate candidate name: ", candidate_name, call. = FALSE)
    }
    candidate_data[[candidate_name]] <<- as.numeric(values)
    candidate_metadata[[length(candidate_metadata) + 1L]] <<- data.frame(
      Candidate_Name = candidate_name,
      Series_ID = series_id,
      Series_Key = series_key,
      Source = source,
      Source_Class = source_class,
      Original_Variable = variable_name,
      Form = form_name,
      Target_Scope = target_scope,
      Stationarity_Status = status,
      stringsAsFactors = FALSE
    )
  }

  level_status <- screen_row$Level_Status[1L]
  add_form(
    "Level", lagged_source, level_status,
    "Raw source level retained as an OLS forecasting candidate."
  )

  if (level_status != "Evidence supports stationarity" &&
      status_is_usable_for_transform(screen_row$First_Difference_Status[1L])) {
    add_form(
      "Difference", difference(lagged_source),
      screen_row$First_Difference_Status[1L],
      "Training-only screen supports retaining the first difference."
    )
  }

  if (isTRUE(allow_log_growth) &&
      identical(screen_row$Percent_Log_Growth_Status[1L],
                "Evidence supports stationarity") &&
      all(is.finite(raw_series[[series_id]])) &&
      all(raw_series[[series_id]] > 0)) {
    add_form(
      "LogGrowth", percent_log_growth(lagged_source),
      screen_row$Percent_Log_Growth_Status[1L],
      "Positive-series log growth passed the training-only screen."
    )
  }
  invisible(NULL)
}

macro_log_growth_allowed <- c(
  "Unemployment rate",
  "Dow Jones Total Stock Market Index (Level)",
  "Commercial Real Estate Price Index (Level)"
)
for (variable_name in macro_numeric_names) {
  series_id <- make.names(paste("Macroeconomic", safe_slug(variable_name),
                                sep = "_"))
  add_screened_series(
    "Fed_Historic_Domestic_Actual", "Macroeconomic", variable_name,
    series_id, allow_log_growth = variable_name %in% macro_log_growth_allowed
  )
}
for (variable_name in balance_numeric_names) {
  series_id <- make.names(paste("Y9C balance sheet", safe_slug(variable_name),
                                sep = "_"))
  add_screened_series(
    "Morgan_Stanley_Y9C_Balance_Sheet", "Y9C balance sheet", variable_name,
    series_id, allow_log_growth = TRUE
  )
}
for (i in seq_along(interaction_specs)) {
  specification <- interaction_specs[[i]]
  series_id <- interaction_ids[i]
  add_screened_series(
    "Existing_Rate_Balance_Interactions", "Rate x balance interaction",
    specification$name, series_id, allow_log_growth = FALSE
  )
}

# Create a predictor-only path for one nine-quarter rolling forecast. At the
# forecast start q, the latest observed source values are from q-1. These are
# used for horizon 1; horizons 2–9 use AR(1) or last-value projections.
make_future_candidate_paths <- function(forecast_start_quarter, path_method) {
  if (!path_method %in% predictor_path_methods) {
    stop("Unknown predictor path method.", call. = FALSE)
  }
  forecast_start_index <- quarter_index(forecast_start_quarter)
  cutoff_quarter <- quarter_label(forecast_start_index - 1L)
  cutoff_row <- match(cutoff_quarter, outcome_quarters)
  if (is.na(cutoff_row) || cutoff_row < window_size) {
    stop("The information cutoff does not contain a full W32 history.",
         call. = FALSE)
  }
  future_quarters <- quarter_label(
    forecast_start_index + seq_len(forecast_horizon) - 1L
  )
  observed_series_ids <- unique(candidate_metadata$Series_ID)
  base_series_ids <- setdiff(observed_series_ids, interaction_ids)
  raw_paths <- setNames(vector("list", length(observed_series_ids)),
                        observed_series_ids)

  for (series_id in base_series_ids) {
    history <- raw_series[[series_id]][seq_len(cutoff_row)]
    projected <- tryCatch(
      c(tail(history, 1L), forecast_raw_series(
        history, forecast_horizon - 1L, path_method, window_size
      )),
      error = function(e) rep(NA_real_, forecast_horizon)
    )
    raw_paths[[series_id]] <- projected
  }
  for (mapping in interaction_map) {
    if (mapping$interaction_id %in% observed_series_ids) {
      raw_paths[[mapping$interaction_id]] <-
        raw_paths[[mapping$rate_id]] * raw_paths[[mapping$balance_id]]
    }
  }

  future_features <- data.frame(
    Quarter = future_quarters,
    stringsAsFactors = FALSE
  )
  for (row in seq_len(nrow(candidate_metadata))) {
    feature_name <- candidate_metadata$Candidate_Name[row]
    series_id <- candidate_metadata$Series_ID[row]
    path <- raw_paths[[series_id]]
    previous_row <- cutoff_row - 1L
    previous_value <- if (previous_row >= 1L) {
      raw_series[[series_id]][previous_row]
    } else {
      NA_real_
    }
    if (candidate_metadata$Form[row] == "Level") {
      feature_values <- path
    } else if (candidate_metadata$Form[row] == "Difference") {
      feature_values <- difference(c(previous_value, path))[-1L]
    } else {
      feature_values <- percent_log_growth(c(previous_value, path))[-1L]
    }
    future_features[[feature_name]] <- feature_values
  }
  future_features
}

candidate_metadata <- do.call(rbind, candidate_metadata)
rownames(candidate_metadata) <- NULL
candidate_exclusions <- if (length(candidate_exclusions)) {
  do.call(rbind, candidate_exclusions)
} else {
  data.frame(Source = character(0), Variable = character(0),
             Reason = character(0), stringsAsFactors = FALSE)
}

# 5. Count the full-pool 0–3 screening formulas. The later search will select
#    a training-only 3-term shortlist and compare 0–6 term formulas.
candidate_names <- candidate_metadata$Candidate_Name
alternative_groups <- Filter(
  function(x) length(x) > 1L,
  split(candidate_metadata$Candidate_Name, candidate_metadata$Series_Key)
)

# 4. Define every training-only rolling origin: fit on the previous 32
#    quarters, then score the next quarter and the following eight.
candidate_panel <- cbind(
  outcomes,
  candidate_data[, setdiff(names(candidate_data), "Quarter"), drop = FALSE]
)
required_columns <- c("Quarter", "II", "II_lag", candidate_names)
model_data <- candidate_panel[
  stats::complete.cases(candidate_panel[, required_columns, drop = FALSE]),
  required_columns, drop = FALSE
]
model_data <- model_data[order(quarter_index(model_data$Quarter)), , drop = FALSE]
if (any(diff(quarter_index(model_data$Quarter)) != 1L)) {
  stop("The complete-case II panel has a quarter gap.", call. = FALSE)
}
if (nrow(model_data) < window_size + forecast_horizon) {
  stop("Not enough common training rows for W32/H9.", call. = FALSE)
}
origin_indices <- seq.int(window_size, nrow(model_data) - forecast_horizon)
if (length(origin_indices) != 20L) {
  stop("Expected 20 common rolling origins; found ",
       length(origin_indices), ".", call. = FALSE)
}
origin_grid <- data.frame(
  Rolling_Origin_Number = seq_along(origin_indices),
  Training_First_Quarter = vapply(origin_indices, function(i) {
    model_data$Quarter[i - window_size + 1L]
  }, character(1)),
  Information_Cutoff_Quarter = model_data$Quarter[origin_indices],
  Forecast_Start_Quarter = model_data$Quarter[origin_indices + 1L],
  Forecast_End_Quarter = model_data$Quarter[origin_indices + forecast_horizon],
  Training_Observations = window_size,
  Forecast_Horizon_Quarters = forecast_horizon,
  stringsAsFactors = FALSE
)

count_valid_combinations <- function(pool, target_lag, maximum_size,
                                     alternative_groups) {
  candidate_pool <- c(pool, target_lag)
  counts <- integer(maximum_size + 1L)
  counts[1L] <- 1L
  if (maximum_size > 0L) {
    for (size in seq_len(maximum_size)) {
      sets <- utils::combn(candidate_pool, size, simplify = FALSE)
      valid <- vapply(sets, function(selected) {
        all(vapply(alternative_groups, function(group) {
          sum(group %in% selected) <= 1L
        }, logical(1)))
      }, logical(1))
      counts[size + 1L] <- sum(valid)
    }
  }
  counts
}

response_lag <- "II_lag"
stage1_count_by_size <- count_valid_combinations(
  candidate_names, response_lag, stage1_maximum_predictors,
  alternative_groups
)
stage1_model_count <- sum(stage1_count_by_size)

dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
utils::write.csv(
  candidate_metadata,
  file.path(output_dir, "ii_all_source_candidate_pool.csv"),
  row.names = FALSE
)
utils::write.csv(
  cbind(outcomes, candidate_data[, setdiff(names(candidate_data), "Quarter"),
                                  drop = FALSE]),
  file.path(output_dir, "ii_candidate_panel_training.csv"),
  row.names = FALSE
)
utils::write.csv(
  raw_metadata,
  file.path(output_dir, "ii_raw_source_series_audit.csv"),
  row.names = FALSE
)
utils::write.csv(
  origin_grid,
  file.path(output_dir, "ii_rolling_origin_grid_training.csv"),
  row.names = FALSE
)
utils::write.csv(
  candidate_exclusions,
  file.path(output_dir, "ii_candidate_exclusions.csv"),
  row.names = FALSE
)

candidate_count_preview <- data.frame(
  Target = "II",
  Response_Form = "Level",
  Candidate_Predictor_Terms = length(candidate_names),
  Stage1_Maximum_Predictors = stage1_maximum_predictors,
  Stage1_Models_0_Terms = stage1_count_by_size[1L],
  Stage1_Models_1_Term = stage1_count_by_size[2L],
  Stage1_Models_2_Terms = stage1_count_by_size[3L],
  Stage1_Models_3_Terms = stage1_count_by_size[4L],
  Stage1_Total_Models = stage1_model_count,
  Training_Origins = length(origin_indices),
  Stage1_Origin_Fits_Per_Path_Method =
    stage1_model_count * length(origin_indices),
  Stage1_Origin_Fits_Both_Path_Methods =
    stage1_model_count * length(origin_indices) * length(predictor_path_methods),
  Stage2_Shortlist_Size = stage2_shortlist_size,
  Stage2_Maximum_Predictors = maximum_predictors,
  Origin_First_Forecast = origin_grid$Forecast_Start_Quarter[1L],
  Origin_Last_Forecast = tail(origin_grid$Forecast_Start_Quarter, 1L),
  Forecast_End_First = origin_grid$Forecast_End_Quarter[1L],
  Forecast_End_Last = tail(origin_grid$Forecast_End_Quarter, 1L),
  Predictor_Path_Methods = paste(predictor_path_methods, collapse = ", "),
  Information_Timing = "32 quarters through the prior quarter; forecast current quarter plus 8, recursively.",
  AR_Lag_Handling = "Actual II_lag at horizon 1; prior predicted II at horizons 2–9.",
  Error_Weighting = "Equal weight across every origin and horizon; no recency weighting.",
  stringsAsFactors = FALSE
)
utils::write.csv(
  candidate_count_preview,
  file.path(output_dir, "ii_candidate_count_preview.csv"),
  row.names = FALSE
)

fit_count_summary <- data.frame(
  Stage = "Stage 1: full candidate pool, 0–3 terms",
  Response_Form = "II level",
  Predictor_Path_Methods = length(predictor_path_methods),
  Candidate_Models = stage1_model_count,
  Rolling_Origins = length(origin_indices),
  Origin_Fits_Per_Path_Method = stage1_model_count * length(origin_indices),
  Origin_Fits_Both_Path_Methods =
    stage1_model_count * length(origin_indices) * length(predictor_path_methods),
  Stage2_Count = "Added after the training-only Stage 1 shortlist is ranked.",
  Error_Weighting = "Equal weight across every origin and horizon; no recency weighting.",
  stringsAsFactors = FALSE
)
utils::write.csv(
  fit_count_summary,
  file.path(output_dir, "ii_search_fit_count_preview.csv"),
  row.names = FALSE
)

run_ii_model_search <- function() {
  # Candidate search follows the approved two-stage design: full-pool 0–3,
  # then the 3 training-ranked terms with 0–6 terms (including II_lag).
  make_candidate_sets <- function(pool, maximum_size) {
    candidate_pool <- c(pool, "II_lag")
    candidate_sets <- list(character(0))
    if (maximum_size > 0L) {
      largest_size <- min(maximum_size, length(candidate_pool))
      for (size in seq_len(largest_size)) {
        combinations <- utils::combn(candidate_pool, size, simplify = FALSE)
        valid <- vapply(combinations, function(selected) {
          all(vapply(alternative_groups, function(group) {
            sum(group %in% selected) <= 1L
          }, logical(1)))
        }, logical(1))
        candidate_sets <- c(candidate_sets, combinations[valid])
      }
    }
    candidate_sets
  }

  maximum_vif <- function(training, selected) {
    if (!length(selected)) return(NA_real_)
    predictors <- training[, selected, drop = FALSE]
    if (ncol(predictors) == 1L) return(1)
    correlation <- suppressWarnings(stats::cor(predictors))
    if (any(!is.finite(correlation))) return(Inf)
    vif <- tryCatch(diag(solve(correlation)), error = function(e) {
      rep(Inf, ncol(predictors))
    })
    if (any(!is.finite(vif))) return(Inf)
    max(vif)
  }

  score_candidate <- function(selected, candidate_id, path_method,
                              future_paths) {
    absolute_percentage_error <- matrix(
      NA_real_, nrow = length(origin_indices), ncol = forecast_horizon
    )
    absolute_error <- matrix(
      NA_real_, nrow = length(origin_indices), ncol = forecast_horizon
    )
    failed_origin <- logical(length(origin_indices))
    warned_origin <- logical(length(origin_indices))
    training_r_squared <- rep(NA_real_, length(origin_indices))
    max_vif <- rep(NA_real_, length(origin_indices))
    first_error <- ""

    for (origin_number in seq_along(origin_indices)) {
      origin <- origin_indices[origin_number]
      training_rows <- seq.int(origin - window_size + 1L, origin)
      future_rows <- seq.int(origin + 1L, origin + forecast_horizon)
      training <- model_data[training_rows, , drop = FALSE]
      forecast_start <- model_data$Quarter[origin + 1L]
      future_features <- future_paths[[forecast_start]]
      max_vif[origin_number] <- maximum_vif(training, selected)
      warning_count <- 0L

      forecast_result <- withCallingHandlers(
        tryCatch({
          formula <- if (length(selected)) {
            stats::reformulate(selected, response = "II")
          } else {
            stats::as.formula("II ~ 1")
          }
          fitted_model <- stats::lm(formula, data = training)
          training_r_squared[origin_number] <-
            summary(fitted_model)$r.squared
          recursive_ii <- tail(training$II, 1L)
          exogenous_selected <- setdiff(selected, "II_lag")

          for (horizon_step in seq_len(forecast_horizon)) {
            new_data <- future_features[
              horizon_step, exogenous_selected, drop = FALSE
            ]
            if ("II_lag" %in% selected) {
              # Use the last observed II at h=1, then the previous forecast.
              new_data$II_lag <- recursive_ii
            }
            prediction <- if (length(selected)) {
              as.numeric(stats::predict(fitted_model, newdata = new_data))
            } else {
              unname(stats::coef(fitted_model)[["(Intercept)"]])
            }
            if (length(prediction) != 1L || !is.finite(prediction)) {
              stop("OLS produced a non-finite II forecast.", call. = FALSE)
            }
            actual <- model_data$II[future_rows[horizon_step]]
            absolute_error[origin_number, horizon_step] <-
              abs(actual - prediction)
            absolute_percentage_error[origin_number, horizon_step] <-
              abs(actual - prediction) / abs(actual) * 100
            recursive_ii <- prediction
          }
          list(success = TRUE, error = "")
        }, error = function(e) {
          list(success = FALSE, error = conditionMessage(e))
        }),
        warning = function(w) {
          warning_count <<- warning_count + 1L
          invokeRestart("muffleWarning")
        }
      )
      failed_origin[origin_number] <- !forecast_result$success
      warned_origin[origin_number] <- warning_count > 0L
      if (failed_origin[origin_number] && !nzchar(first_error)) {
        first_error <- forecast_result$error
      }
    }

    all_origins_valid <- !any(failed_origin)
    result <- data.frame(
      Candidate_ID = candidate_id,
      Path_Method = path_method,
      Predictors = if (length(selected)) paste(selected, collapse = " + ") else
        "(Intercept only)",
      Predictor_Count = length(selected),
      Average_MAPE_All = if (all_origins_valid) {
        mean(absolute_percentage_error)
      } else {
        NA_real_
      },
      Average_MAE_Billions_All = if (all_origins_valid) {
        mean(absolute_error) / 1e6
      } else {
        NA_real_
      },
      Mean_Training_R_Squared = if (any(is.finite(training_r_squared))) {
        mean(training_r_squared[is.finite(training_r_squared)])
      } else {
        NA_real_
      },
      Max_VIF = if (all(is.na(max_vif))) NA_real_ else
        max(max_vif, na.rm = TRUE),
      Failed_Origins = sum(failed_origin),
      Warned_Origins = sum(warned_origin),
      First_Error = first_error,
      stringsAsFactors = FALSE
    )
    for (horizon_step in seq_len(forecast_horizon)) {
      result[[paste0("MAPE_H", horizon_step)]] <- if (all_origins_valid) {
        mean(absolute_percentage_error[, horizon_step])
      } else {
        NA_real_
      }
      result[[paste0("MAE_Billions_H", horizon_step)]] <- if (all_origins_valid) {
        mean(absolute_error[, horizon_step]) / 1e6
      } else {
        NA_real_
      }
    }
    result
  }

  rank_stage1_predictors <- function(results) {
    model_terms <- lapply(results$Predictors, function(text) {
      if (is.na(text) || text == "(Intercept only)") return(character(0))
      strsplit(text, " + ", fixed = TRUE)[[1L]]
    })
    rankings <- lapply(candidate_names, function(predictor) {
      contains <- vapply(model_terms, function(terms) {
        predictor %in% terms
      }, logical(1))
      valid <- contains & is.finite(results$Average_MAPE_All) &
        results$Failed_Origins == 0L
      scores <- results$Average_MAPE_All[valid]
      data.frame(
        Predictor = predictor,
        Models_Containing_Predictor = sum(contains),
        Valid_Models_Containing_Predictor = sum(valid),
        Best_Stage1_MAPE = if (length(scores)) min(scores) else Inf,
        Median_Stage1_MAPE = if (length(scores)) stats::median(scores) else Inf,
        stringsAsFactors = FALSE
      )
    })
    rankings <- do.call(rbind, rankings)
    rankings <- rankings[order(
      rankings$Best_Stage1_MAPE,
      rankings$Median_Stage1_MAPE,
      rankings$Predictor
    ), , drop = FALSE]
    rankings$Shortlist_Rank <- seq_len(nrow(rankings))
    rankings
  }

  # Respect the approved eight-worker ceiling. Core discovery is unreliable
  # in some RStudio/macOS environments, so use the explicit approved setting.
  requested_workers <- suppressWarnings(as.integer(
    Sys.getenv("PPNR_II_WORKERS", "8")
  ))
  if (length(requested_workers) != 1L || is.na(requested_workers) ||
      requested_workers < 1L) {
    stop("PPNR_II_WORKERS must be a positive integer.", call. = FALSE)
  }
  workers <- min(8L, requested_workers)
  progress_file <- file.path(output_dir, "ii_search_progress.log")
  writeLines("II origin-only training search started.", progress_file)

  score_stage <- function(candidate_sets, stage_label, path_method,
                          future_paths) {
    stage_count <- length(candidate_sets)
    candidate_ids <- sprintf("%s_%s_%06d", stage_label, path_method,
                             seq_len(stage_count))
    specifications <- data.frame(
      Candidate_ID = candidate_ids,
      Stage = stage_label,
      Path_Method = path_method,
      Predictor_Count = lengths(candidate_sets),
      Predictors = vapply(candidate_sets, function(x) {
        if (length(x)) paste(x, collapse = " + ") else "(Intercept only)"
      }, character(1)),
      stringsAsFactors = FALSE
    )
    checkpoint_file <- file.path(
      output_dir,
      paste0("checkpoint_", tolower(stage_label), "_", path_method, ".csv")
    )
    if (file.exists(checkpoint_file)) unlink(checkpoint_file)
    batch_size <- max(1L, as.integer(ceiling(stage_count * 0.05)))
    batch_starts <- seq.int(1L, stage_count, by = batch_size)
    all_results <- vector("list", stage_count)
    completed <- 0L

    for (batch_number in seq_along(batch_starts)) {
      batch_start <- batch_starts[batch_number]
      batch_end <- min(batch_start + batch_size - 1L, stage_count)
      batch_indices <- seq.int(batch_start, batch_end)
      score_one <- function(i) score_candidate(
        candidate_sets[[i]], candidate_ids[i], path_method, future_paths
      )
      batch_results <- if (.Platform$OS.type == "unix" && workers > 1L) {
        parallel::mclapply(
          batch_indices, score_one, mc.cores = min(workers, length(batch_indices)),
          mc.preschedule = TRUE, mc.set.seed = FALSE
        )
      } else {
        lapply(batch_indices, score_one)
      }
      if (any(vapply(batch_results, inherits, logical(1), "try-error"))) {
        stop("A worker failed in ", stage_label, " / ", path_method,
             " batch ", batch_number, ".", call. = FALSE)
      }
      all_results[batch_indices] <- batch_results
      batch_frame <- do.call(rbind, batch_results)
      write.table(
        batch_frame, checkpoint_file, sep = ",", row.names = FALSE,
        col.names = !file.exists(checkpoint_file), append = file.exists(checkpoint_file),
        qmethod = "double"
      )
      completed <- completed + length(batch_indices)
      progress_line <- sprintf(
        "%s / %s: %.1f%% (%d/%d models; %d/%d model-origin fits; %d workers)",
        stage_label, path_method, completed / stage_count * 100,
        completed, stage_count, completed * length(origin_indices),
        stage_count * length(origin_indices),
        min(workers, length(batch_indices))
      )
      message(progress_line)
      cat(progress_line, "\n", file = progress_file, append = TRUE)
    }
    list(
      results = do.call(rbind, all_results),
      specifications = specifications,
      origin_fits = stage_count * length(origin_indices)
    )
  }

  all_stage2_results <- list()
  metadata_rows <- list()
  for (path_method in predictor_path_methods) {
    future_paths <- setNames(lapply(origin_indices, function(origin) {
      forecast_start <- model_data$Quarter[origin + 1L]
      make_future_candidate_paths(forecast_start, path_method)
    }), model_data$Quarter[origin_indices + 1L])

    stage1_sets <- make_candidate_sets(
      candidate_names, stage1_maximum_predictors
    )
    stage1_result_file <- file.path(
      output_dir, paste0("stage1_all_results_", path_method, ".csv")
    )
    stage1_specification_file <- file.path(
      output_dir, paste0("stage1_specifications_", path_method, ".csv")
    )
    expected_stage1_ids <- sprintf(
      "%s_%s_%06d", "Stage1_0to3", path_method, seq_along(stage1_sets)
    )
    can_reuse_stage1 <- file.exists(stage1_result_file) &&
      file.exists(stage1_specification_file)
    if (can_reuse_stage1) {
      previous_results <- read.csv(stage1_result_file, check.names = FALSE)
      previous_specifications <- read.csv(
        stage1_specification_file, check.names = FALSE
      )
      can_reuse_stage1 <-
        nrow(previous_results) == length(stage1_sets) &&
        nrow(previous_specifications) == length(stage1_sets) &&
        identical(as.character(previous_results$Candidate_ID),
                  expected_stage1_ids) &&
        identical(as.character(previous_specifications$Candidate_ID),
                  expected_stage1_ids) &&
        all(as.character(previous_results$Path_Method) == path_method)
    }

    if (can_reuse_stage1) {
      message("Reusing complete Stage 1 results for ", path_method, ".")
      stage1 <- list(
        results = previous_results,
        specifications = previous_specifications,
        origin_fits = length(stage1_sets) * length(origin_indices)
      )
    } else {
      stage1 <- score_stage(
        stage1_sets, "Stage1_0to3", path_method, future_paths
      )
      utils::write.csv(stage1$results, stage1_result_file, row.names = FALSE)
      utils::write.csv(
        stage1$specifications, stage1_specification_file, row.names = FALSE
      )
    }

    rankings <- rank_stage1_predictors(stage1$results)
    shortlist <- head(rankings, stage2_shortlist_size)
    utils::write.csv(
      rankings,
      file.path(output_dir, paste0("stage1_predictor_ranking_", path_method, ".csv")),
      row.names = FALSE
    )
    utils::write.csv(
      shortlist,
      file.path(output_dir, paste0("stage2_shortlist_", path_method, ".csv")),
      row.names = FALSE
    )

    stage2_sets <- make_candidate_sets(shortlist$Predictor,
                                       maximum_predictors)
    stage2 <- score_stage(
      stage2_sets, "Stage2_0to6_Shortlist3", path_method, future_paths
    )
    utils::write.csv(
      stage2$results,
      file.path(output_dir, paste0("stage2_all_results_", path_method, ".csv")),
      row.names = FALSE
    )
    utils::write.csv(
      stage2$specifications,
      file.path(output_dir, paste0("stage2_specifications_", path_method, ".csv")),
      row.names = FALSE
    )

    mape_ranked <- stage2$results[
      order(stage2$results$Average_MAPE_All, na.last = TRUE), , drop = FALSE
    ]
    mae_ranked <- stage2$results[
      order(stage2$results$Average_MAE_Billions_All, na.last = TRUE),
      , drop = FALSE
    ]
    utils::write.csv(
      head(mape_ranked, 50L),
      file.path(output_dir, paste0("top50_mape_", path_method, ".csv")),
      row.names = FALSE
    )
    utils::write.csv(
      head(mae_ranked, 50L),
      file.path(output_dir, paste0("top50_mae_", path_method, ".csv")),
      row.names = FALSE
    )

    all_stage2_results[[path_method]] <- stage2$results
    metadata_rows[[path_method]] <- data.frame(
      Path_Method = path_method,
      Stage1_Candidates = length(stage1_sets),
      Stage1_Origins = length(origin_indices),
      Stage1_Origin_Fits = stage1$origin_fits,
      Stage2_Candidates = length(stage2_sets),
      Stage2_Origins = length(origin_indices),
      Stage2_Origin_Fits = stage2$origin_fits,
      Workers = workers,
      stringsAsFactors = FALSE
    )
  }

  combined <- do.call(rbind, all_stage2_results)
  combined <- combined[order(combined$Average_MAPE_All,
                             combined$Average_MAE_Billions_All,
                             na.last = TRUE), , drop = FALSE]
  utils::write.csv(
    combined,
    file.path(output_dir, "ii_stage2_all_results_both_paths.csv"),
    row.names = FALSE
  )
  run_metadata <- do.call(rbind, metadata_rows)
  run_metadata$Training_End <- training_end
  run_metadata$Window_Quarters <- window_size
  run_metadata$Forecast_Horizon_Quarters <- forecast_horizon
  run_metadata$Predictor_Terms <- length(candidate_names)
  run_metadata$Predictor_Count_Min <- minimum_predictors
  run_metadata$Predictor_Count_Max <- maximum_predictors
  run_metadata$Holdout_Loaded <- FALSE
  run_metadata$Future_Actual_Predictors_Used <- FALSE
  run_metadata$AR_Lag_Rule <-
    "Use last observed II at horizon 1, then prior predicted II at horizons 2–9."
  run_metadata$Error_Weighting <-
    "Equal weight across every origin and horizon; no recency weighting."
  utils::write.csv(
    run_metadata,
    file.path(output_dir, "ii_origin_only_run_metadata.csv"),
    row.names = FALSE
  )
  message("II origin-only search completed. Results are in ", output_dir, ".")
  invisible(list(results = combined, metadata = run_metadata))
}

if (isTRUE(RUN_MODEL_SEARCH)) {
  run_ii_model_search()
} else {
  message(
    "Preparation only: no OLS regressions were fitted. All-source II candidates: ",
    length(candidate_names), "; Stage 1 formulas: ",
    stage1_model_count, "; rolling origins: ", length(origin_indices),
    "; Stage 1 fits per path method: ",
    stage1_model_count * length(origin_indices), "."
  )
}
