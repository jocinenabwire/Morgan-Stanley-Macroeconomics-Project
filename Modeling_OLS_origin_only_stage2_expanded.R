# Expand the origin-only OLS search from a 20-series training-ranked shortlist.
# The full-pool 0-3-term screen is read from the previous run; this script
# exhaustively checks all valid 0-6-term formulas in the shortlist.

Sys.setenv(PPNR_OLS_LIBRARY_ONLY = "TRUE")
source("Modeling_OLS_origin_only_all_components.R")

output_dir <- file.path("results", "ols_origin_only_stage2_expanded_timing_v2")
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
progress_file <- file.path(output_dir, "progress.log")
writeLines("Expanded origin-only 0-6-term search initialized.", progress_file)
shortlist_size <- 20L
maximum_terms <- 6L

completed <- 0L
task_total <- nrow(task_grid)
completion_note <- "completed"
tryCatch({
  for (task in seq_len(task_total)) {
    check_budget()
    target <- task_grid$Target[task]
    response_form <- task_grid$Response_Form[task]
    method <- task_grid$Path_Method[task]
    ranking_file <- file.path(
      "results", "ols_origin_only_exploration_timing_v2",
      paste0("predictor_ranking_", target, "_", response_form, "_", method, ".csv")
    )
    if (!file.exists(ranking_file)) {
      stop("Missing completed Stage 1 ranking: ", ranking_file)
    }
    ranking <- read.csv(ranking_file, check.names = FALSE)
    shortlist <- head(as.character(ranking$Predictor), shortlist_size)
    target_lag <- paste0(target, "_", response_form, "_Lag")
    response <- switch(response_form,
      "Level" = outcomes[[target]],
      "Difference" = c(NA_real_, diff(outcomes[[target]])),
      "LogDifference" = c(NA_real_, 100 * diff(log(outcomes[[target]])))
    )
    panel[[target_lag]] <- lag_one(response)
    future_paths <- setNames(
      lapply(origin_rows, make_future_features, method = method),
      as.character(origin_rows)
    )
    candidate_sets <- make_candidate_sets(shortlist, target_lag, maximum_terms)
    stage2 <- run_stage(target, response_form, method, candidate_sets,
      target_lag, "stage2_0to6_shortlist20", future_paths)
    stage2 <- stage2[order(stage2$Average_MAPE_pct,
      stage2$Average_MAE_Billions, na.last = TRUE), , drop = FALSE]
    write.csv(data.frame(
      Target = target,
      Response_Form = response_form,
      Path_Method = method,
      Shortlist_Size = shortlist_size,
      Candidate_Models = length(candidate_sets),
      Rolling_Origins = length(origin_rows),
      Model_Origin_Fits = length(candidate_sets) * length(origin_rows),
      Maximum_Terms_Including_Target_Lag = maximum_terms,
      Holdout_Loaded = FALSE,
      Realized_Future_Predictors_Used = FALSE,
      stringsAsFactors = FALSE
    ), file.path(output_dir, paste0("metadata_", target, "_", response_form,
      "_", method, ".csv")), row.names = FALSE)
    write.csv(head(stage2, 100L), file.path(output_dir, paste0("top100_",
      target, "_", response_form, "_", method, ".csv")), row.names = FALSE)
    completed <- completed + 1L
    cat(sprintf("Finished %s / %s / %s; %d valid formulas.\n",
      target, response_form, method, length(candidate_sets)),
      file = progress_file, append = TRUE)
    rm(stage2, candidate_sets, future_paths)
    invisible(gc())
  }
}, error = function(e) {
  if (identical(conditionMessage(e), "RUN_TIME_BUDGET_REACHED")) {
    completion_note <<- "stopped at time budget; partial checkpoint retained"
  } else {
    completion_note <<- paste("error:", conditionMessage(e))
    cat(completion_note, "\n", file = progress_file, append = TRUE)
    stop(e)
  }
})

completion <- data.frame(
  Completed_Tasks = completed,
  Total_Tasks = task_total,
  Runtime_Minutes = as.numeric(difftime(Sys.time(), run_started, units = "mins")),
  Status = completion_note,
  Holdout_Loaded = FALSE,
  stringsAsFactors = FALSE
)
write.csv(completion, file.path(output_dir, "completion_status.csv"), row.names = FALSE)
cat(sprintf("Expanded search %s (%d/%d tasks).\n",
  completion_note, completed, task_total), file = progress_file, append = TRUE)
