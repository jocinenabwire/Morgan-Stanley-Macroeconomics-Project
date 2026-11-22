# Explore the former high-performing Interest Income specification.
#
# This is a separate, exploratory training-only experiment. It preserves the
# old model's conditional evaluation: future explanatory-variable values from
# the training period are supplied at each forecast horizon. It does not load
# or use the final holdout. The saved prior brute-force results are also mined
# first, so previously fitted regressions are not unnecessarily repeated.

Sys.setenv(PPNR_RUN_II_SEARCH = "FALSE")
source("Modeling_II_origin_only_training.R")

output_dir <- file.path("results", "ii_legacy_neighborhood_training_20261120")
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

legacy_variables <- c(
  "Rate_3M",
  "Loans",
  "Rate_Loans",
  "Trading_Growth",
  "Balances_Growth",
  "Rate_Repos_Change"
)

# These mappings were compared against the historical selection_data.csv.
# The six current candidate series match the old columns exactly on every
# common quarter from 2009 Q3 through 2024 Q2.
legacy_base_terms <- c(
  "Macro_3_month_Treasury_rate_Level",
  "Balance_Loans_held_for_investment_Level",
  "Interaction_Rate3M_x_Loans_Level",
  "Balance_Trading_assets_LogGrowth",
  "Balance_Interest_bearing_balances_US_LogGrowth",
  "Interaction_Rate3M_x_ReverseRepos_Difference"
)

if (length(legacy_base_terms) != 6L ||
    !all(legacy_base_terms %in% candidate_names)) {
  stop("A legacy baseline term is missing from the current candidate pool.",
       call. = FALSE)
}

legacy_results_file <- file.path(
  "results", "rolling_backtest", "interest_income_all_model_results.rds"
)
if (!file.exists(legacy_results_file)) {
  stop("The saved earlier II model results are missing.", call. = FALSE)
}

legacy_results_all <- readRDS(legacy_results_file)
legacy_results <- legacy_results_all[
  legacy_results_all$Window == window_size &
    is.finite(legacy_results_all$Average_MAPE_Common), , drop = FALSE
]
split_terms <- function(x) {
  if (is.na(x) || !nzchar(x)) return(character(0))
  trimws(strsplit(x, " + ", fixed = TRUE)[[1L]])
}
legacy_term_lists <- lapply(legacy_results$Variables, split_terms)
legacy_results$Edit_Distance_From_Old_Best <- vapply(
  legacy_term_lists,
  function(terms) {
    sum(!legacy_variables %in% terms) + sum(!terms %in% legacy_variables)
  },
  integer(1)
)
legacy_results <- legacy_results[order(
  legacy_results$Edit_Distance_From_Old_Best,
  legacy_results$Average_MAPE_Common
), , drop = FALSE]
legacy_nearest_1000 <- utils::head(legacy_results, 1000L)
utils::write.csv(
  legacy_nearest_1000,
  file.path(output_dir, "ii_previous_search_nearest_1000_conditional.csv"),
  row.names = FALSE
)

# Build a deterministic 1,000-model neighborhood from the expanded current
# candidate pool. All subsets of the six-term baseline are included (0–6
# terms). The remaining candidates replace or supplement 1–3 baseline terms,
# while retaining at least three original terms and never exceeding six terms.
is_valid_specification <- function(selected) {
  if (length(selected) > maximum_predictors || anyDuplicated(selected)) {
    return(FALSE)
  }
  if (!all(vapply(alternative_groups, function(group) {
    sum(group %in% selected) <= 1L
  }, logical(1)))) {
    return(FALSE)
  }

  interaction_requirements <- list(
    Interaction_Rate3M_x_TradingAssets_Level = c(
      "Macro_3_month_Treasury_rate_Level", "Balance_Trading_assets_Level"
    ),
    Interaction_Rate3M_x_ReverseRepos_Level = c(
      "Macro_3_month_Treasury_rate_Level", "Balance_Reverse_repos_Level"
    ),
    Interaction_Rate3M_x_Loans_Level = c(
      "Macro_3_month_Treasury_rate_Level",
      "Balance_Loans_held_for_investment_Level"
    )
  )
  for (interaction in names(interaction_requirements)) {
    if (interaction %in% selected &&
        !all(interaction_requirements[[interaction]] %in% selected)) {
      return(FALSE)
    }
  }
  TRUE
}

set.seed(20261120)
specifications <- list()
specification_keys <- character(0)
add_specification <- function(selected) {
  selected <- sort(unique(selected))
  if (!is_valid_specification(selected)) return(invisible(FALSE))
  key <- paste(selected, collapse = "\r")
  if (key %in% specification_keys) return(invisible(FALSE))
  specifications[[length(specifications) + 1L]] <<- selected
  specification_keys <<- c(specification_keys, key)
  invisible(TRUE)
}

# Include the full 0–6-term subset ladder of the legacy model, so the
# experiment does not impose a minimum number of predictors.
for (term_count in 0:maximum_predictors) {
  if (term_count == 0L) {
    add_specification(character(0))
  } else {
    base_subsets <- utils::combn(
      legacy_base_terms, term_count, simplify = FALSE
    )
    for (selected in base_subsets) add_specification(selected)
  }
}

all_available_terms <- c(candidate_names, "II_lag")
attempts <- 0L
maximum_attempts <- 200000L
while (length(specifications) < 1000L && attempts < maximum_attempts) {
  attempts <- attempts + 1L
  removed_count <- sample(1:3, 1L)
  removed_terms <- sample(legacy_base_terms, removed_count)
  retained_terms <- setdiff(legacy_base_terms, removed_terms)
  max_additions <- min(3L, maximum_predictors - length(retained_terms))
  if (max_additions < 1L) next
  addition_count <- sample(seq_len(max_additions), 1L)

  possible_additions <- setdiff(all_available_terms, retained_terms)
  possible_additions <- possible_additions[vapply(
    possible_additions,
    function(term) is_valid_specification(c(retained_terms, term)),
    logical(1)
  )]
  if (length(possible_additions) < addition_count) next
  added_terms <- sample(possible_additions, addition_count)
  add_specification(c(retained_terms, added_terms))
}

if (length(specifications) != 1000L) {
  stop("Could not construct the approved 1,000 unique nearby models.",
       call. = FALSE)
}

specification_table <- data.frame(
  Candidate_ID = sprintf("NEAR_%04d", seq_along(specifications)),
  Variables = vapply(specifications, function(selected) {
    if (length(selected)) paste(selected, collapse = " + ") else
      "(Intercept only)"
  }, character(1)),
  Predictor_Count = lengths(specifications),
  Legacy_Terms_Retained = vapply(specifications, function(selected) {
    sum(legacy_base_terms %in% selected)
  }, integer(1)),
  Edit_Distance_From_Legacy = vapply(specifications, function(selected) {
    sum(!legacy_base_terms %in% selected) +
      sum(!selected %in% legacy_base_terms)
  }, integer(1)),
  Is_Legacy_Baseline = vapply(specifications, function(selected) {
    setequal(selected, legacy_base_terms)
  }, logical(1)),
  stringsAsFactors = FALSE
)
utils::write.csv(
  specification_table,
  file.path(output_dir, "ii_expanded_candidate_neighborhood_1000_specs.csv"),
  row.names = FALSE
)

maximum_vif <- function(training, selected) {
  if (!length(selected)) return(NA_real_)
  predictors <- training[, selected, drop = FALSE]
  if (ncol(predictors) == 1L) return(1)
  correlation <- suppressWarnings(stats::cor(predictors))
  if (any(!is.finite(correlation))) return(Inf)
  vif_values <- tryCatch(diag(solve(correlation)), error = function(e) {
    rep(Inf, ncol(predictors))
  })
  if (any(!is.finite(vif_values))) return(Inf)
  max(vif_values)
}

score_conditional_model <- function(model_number) {
  selected <- specifications[[model_number]]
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
    max_vif[origin_number] <- maximum_vif(training, selected)
    warning_count <- 0L

    result <- withCallingHandlers(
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
        exogenous_terms <- setdiff(selected, "II_lag")

        for (horizon_step in seq_len(forecast_horizon)) {
          # Conditional ex-post experiment: use the realized predictor row
          # for this future training quarter. II_lag remains recursive.
          future_row_index <- future_rows[horizon_step]
          new_data <- if (length(exogenous_terms)) {
            model_data[future_row_index, exogenous_terms, drop = FALSE]
          } else {
            data.frame(row.names = 1L)
          }
          if ("II_lag" %in% selected) new_data$II_lag <- recursive_ii

          prediction <- if (length(selected)) {
            as.numeric(stats::predict(fitted_model, newdata = new_data))
          } else {
            unname(stats::coef(fitted_model)[["(Intercept)"]])
          }
          if (length(prediction) != 1L || !is.finite(prediction)) {
            stop("OLS produced a non-finite II forecast.", call. = FALSE)
          }
          actual <- model_data$II[future_row_index]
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

    failed_origin[origin_number] <- !result$success
    warned_origin[origin_number] <- warning_count > 0L
    if (!result$success && !nzchar(first_error)) first_error <- result$error
  }

  all_origins_valid <- !any(failed_origin)
  row <- specification_table[model_number, , drop = FALSE]
  row$Average_MAPE_All <- if (all_origins_valid) {
    mean(absolute_percentage_error)
  } else {
    NA_real_
  }
  row$Average_MAE_Billions_All <- if (all_origins_valid) {
    mean(absolute_error) / 1e6
  } else {
    NA_real_
  }
  row$Mean_Training_R_Squared <- if (any(is.finite(training_r_squared))) {
    mean(training_r_squared[is.finite(training_r_squared)])
  } else {
    NA_real_
  }
  row$Max_VIF <- if (all(is.na(max_vif))) NA_real_ else
    max(max_vif, na.rm = TRUE)
  row$Failed_Origins <- sum(failed_origin)
  row$Warned_Origins <- sum(warned_origin)
  row$First_Error <- first_error
  for (horizon_step in seq_len(forecast_horizon)) {
    row[[paste0("MAPE_H", horizon_step)]] <-
      if (all_origins_valid) mean(absolute_percentage_error[, horizon_step]) else
        NA_real_
  }
  row
}

requested_workers <- suppressWarnings(as.integer(
  Sys.getenv("PPNR_II_WORKERS", "8")
))
if (length(requested_workers) != 1L || is.na(requested_workers) ||
    requested_workers < 1L) {
  stop("PPNR_II_WORKERS must be a positive integer.", call. = FALSE)
}
workers <- min(8L, requested_workers)
progress_file <- file.path(output_dir, "ii_conditional_neighborhood_progress.log")
checkpoint_file <- file.path(
  output_dir, "ii_conditional_neighborhood_checkpoint.csv"
)
if (file.exists(checkpoint_file)) unlink(checkpoint_file)
writeLines("Conditional II neighborhood search started.", progress_file)

batch_size <- 50L
batch_starts <- seq.int(1L, length(specifications), by = batch_size)
all_results <- vector("list", length(specifications))
completed <- 0L
for (batch_start in batch_starts) {
  batch_end <- min(batch_start + batch_size - 1L, length(specifications))
  batch_indices <- seq.int(batch_start, batch_end)
  score_one <- function(i) score_conditional_model(i)
  batch_results <- if (.Platform$OS.type == "unix" && workers > 1L) {
    parallel::mclapply(
      batch_indices, score_one,
      mc.cores = min(workers, length(batch_indices)),
      mc.preschedule = TRUE, mc.set.seed = FALSE
    )
  } else {
    lapply(batch_indices, score_one)
  }
  if (any(vapply(batch_results, inherits, logical(1), "try-error"))) {
    stop("A worker failed in conditional neighborhood batch starting at ",
         batch_start, ".", call. = FALSE)
  }
  all_results[batch_indices] <- batch_results
  batch_frame <- do.call(rbind, batch_results)
  utils::write.table(
    batch_frame, checkpoint_file, sep = ",", row.names = FALSE,
    col.names = !file.exists(checkpoint_file), append = file.exists(checkpoint_file),
    qmethod = "double"
  )
  completed <- completed + length(batch_indices)
  progress_line <- sprintf(
    "Conditional neighborhood: %.1f%% (%d/%d models; %d/%d model-origin fits; %d workers)",
    completed / length(specifications) * 100,
    completed, length(specifications),
    completed * length(origin_indices),
    length(specifications) * length(origin_indices),
    min(workers, length(batch_indices))
  )
  message(progress_line)
  cat(progress_line, "\n", file = progress_file, append = TRUE)
}

expanded_results <- do.call(rbind, all_results)
expanded_results <- expanded_results[
  order(expanded_results$Average_MAPE_All, na.last = TRUE), , drop = FALSE
]
rownames(expanded_results) <- NULL
utils::write.csv(
  expanded_results,
  file.path(output_dir, "ii_expanded_candidate_neighborhood_1000_results.csv"),
  row.names = FALSE
)
utils::write.csv(
  utils::head(expanded_results, 50L),
  file.path(output_dir, "ii_expanded_candidate_neighborhood_top50_mape.csv"),
  row.names = FALSE
)
low_vif_results <- expanded_results[
  is.finite(expanded_results$Max_VIF) & expanded_results$Max_VIF <= 5 &
    is.finite(expanded_results$Average_MAPE_All), , drop = FALSE
]
utils::write.csv(
  utils::head(low_vif_results, 50L),
  file.path(output_dir, "ii_expanded_candidate_neighborhood_top50_vif5.csv"),
  row.names = FALSE
)

archive_baseline <- legacy_results_all[
  legacy_results_all$Window == window_size &
    vapply(legacy_results_all$Variables, function(x) {
      setequal(split_terms(x), legacy_variables)
    }, logical(1)), , drop = FALSE
]
current_baseline <- expanded_results[expanded_results$Is_Legacy_Baseline, ,
                                      drop = FALSE]
if (nrow(archive_baseline) != 1L || nrow(current_baseline) != 1L) {
  stop("Could not identify the unique legacy baseline in both result sets.",
       call. = FALSE)
}

legacy_filtered <- legacy_nearest_1000[
  is.finite(legacy_nearest_1000$Max_VIF) &
    legacy_nearest_1000$Max_VIF <= 5, , drop = FALSE
]
best_legacy_vif5 <- legacy_filtered[
  which.min(legacy_filtered$Average_MAPE_Common), , drop = FALSE
]
best_expanded_vif5 <- if (nrow(low_vif_results)) {
  low_vif_results[which.min(low_vif_results$Average_MAPE_All), , drop = FALSE]
} else {
  expanded_results[0, , drop = FALSE]
}

summary_rows <- data.frame(
  Search = c("Previous saved W32 nearest 1,000", "New expanded candidate neighborhood"),
  Candidate_Models = c(nrow(legacy_nearest_1000), nrow(expanded_results)),
  Training_Origins = length(origin_indices),
  Forecast_Horizon_Quarters = forecast_horizon,
  Average_MAPE_Best = c(
    min(legacy_nearest_1000$Average_MAPE_Common, na.rm = TRUE),
    min(expanded_results$Average_MAPE_All, na.rm = TRUE)
  ),
  Count_MAPE_Under_20 = c(
    sum(legacy_nearest_1000$Average_MAPE_Common < 20, na.rm = TRUE),
    sum(expanded_results$Average_MAPE_All < 20, na.rm = TRUE)
  ),
  Count_VIF_At_Most_5 = c(
    sum(legacy_nearest_1000$Max_VIF <= 5, na.rm = TRUE),
    sum(expanded_results$Max_VIF <= 5, na.rm = TRUE)
  ),
  Count_Both_MAPE_Under_20_And_VIF_At_Most_5 = c(
    sum(legacy_nearest_1000$Average_MAPE_Common < 20 &
          legacy_nearest_1000$Max_VIF <= 5, na.rm = TRUE),
    sum(expanded_results$Average_MAPE_All < 20 &
          expanded_results$Max_VIF <= 5, na.rm = TRUE)
  ),
  Failed_Origins_Total = c(
    sum(legacy_nearest_1000$Failed_Origins_Common, na.rm = TRUE),
    sum(expanded_results$Failed_Origins, na.rm = TRUE)
  ),
  Warned_Models = c(
    sum(legacy_nearest_1000$Warned_Origins_All > 0, na.rm = TRUE),
    sum(expanded_results$Warned_Origins > 0, na.rm = TRUE)
  ),
  Information_Set = c(
    "Realized future predictors within the training period; conditional",
    "Realized future predictors within the training period; conditional"
  ),
  Holdout_Used = FALSE,
  Workers = workers,
  stringsAsFactors = FALSE
)
summary_rows$Legacy_Baseline_MAPE <- NA_real_
summary_rows$Legacy_Baseline_Max_VIF <- NA_real_
summary_rows$Best_VIF5_MAPE <- NA_real_
summary_rows$Best_VIF5_Max_VIF <- NA_real_
summary_rows$Best_VIF5_Variables <- NA_character_
summary_rows$Baseline_Replication_Difference <- NA_real_

summary_rows$Legacy_Baseline_MAPE[1L] <-
  archive_baseline$Average_MAPE_Common[1L]
summary_rows$Legacy_Baseline_Max_VIF[1L] <- archive_baseline$Max_VIF[1L]
summary_rows$Best_VIF5_MAPE[1L] <- best_legacy_vif5$Average_MAPE_Common[1L]
summary_rows$Best_VIF5_Max_VIF[1L] <- best_legacy_vif5$Max_VIF[1L]
summary_rows$Best_VIF5_Variables[1L] <- best_legacy_vif5$Variables[1L]

summary_rows$Legacy_Baseline_MAPE[2L] <-
  current_baseline$Average_MAPE_All[1L]
summary_rows$Legacy_Baseline_Max_VIF[2L] <- current_baseline$Max_VIF[1L]
summary_rows$Best_VIF5_MAPE[2L] <- if (nrow(best_expanded_vif5)) {
  best_expanded_vif5$Average_MAPE_All[1L]
} else NA_real_
summary_rows$Best_VIF5_Max_VIF[2L] <- if (nrow(best_expanded_vif5)) {
  best_expanded_vif5$Max_VIF[1L]
} else NA_real_
summary_rows$Best_VIF5_Variables[2L] <- if (nrow(best_expanded_vif5)) {
  best_expanded_vif5$Variables[1L]
} else NA_character_
summary_rows$Baseline_Replication_Difference[2L] <-
  current_baseline$Average_MAPE_All[1L] - archive_baseline$Average_MAPE_Common[1L]

utils::write.csv(
  summary_rows,
  file.path(output_dir, "ii_legacy_neighborhood_summary.csv"),
  row.names = FALSE
)
utils::write.csv(
  archive_baseline,
  file.path(output_dir, "ii_previous_exact_baseline.csv"),
  row.names = FALSE
)
utils::write.csv(
  current_baseline,
  file.path(output_dir, "ii_expanded_exact_baseline_reproduction.csv"),
  row.names = FALSE
)

message("Legacy II neighborhood analysis completed. Results are in ", output_dir, ".")
