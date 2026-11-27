# Origin-only, training-only OLS search across all four PPNR components.
# This is a separate exploratory run; it does not replace the prior searches.
# At every rolling origin, all predictors are known only through the cutoff.
# Forecasts cover the current quarter plus eight more quarters (H=9).

options(stringsAsFactors = FALSE)
source("OLS_origin_predictors.R")
library_only <- identical(Sys.getenv("PPNR_OLS_LIBRARY_ONLY"), "TRUE")

training_end <- "2024 Q2"
window_size <- 32L
forecast_horizon <- 9L
maximum_terms <- 6L                 # Includes the optional own-target lag.
stage1_maximum_terms <- 3L
shortlist_size <- 10L
path_methods <- c("AR1", "LastValue")
workers <- min(8L, suppressWarnings(as.integer(
  Sys.getenv("PPNR_OLS_WORKERS", "8")
)))
time_budget_minutes <- suppressWarnings(as.numeric(
  Sys.getenv("PPNR_OLS_TIME_BUDGET_MINUTES", "55")
))
run_started <- Sys.time()
output_dir <- file.path("results", "ols_origin_only_exploration_timing_v2")
progress_file <- file.path(output_dir, "progress.log")
if (!library_only) {
  dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
  writeLines("Origin-only OLS search initialized.", progress_file)
}

if (is.na(workers) || workers < 1L) stop("PPNR_OLS_WORKERS must be positive.")

quarter_from_date <- function(x) {
  d <- as.Date(x)
  q <- (as.integer(format(d, "%m")) - 1L) %/% 3L + 1L
  paste0(format(d, "%Y"), " Q", q)
}

quarter_index <- function(x) {
  parts <- regmatches(x, regexec("^(\\d{4}) Q([1-4])$", x))
  if (any(lengths(parts) != 3L)) stop("Unexpected quarter label.")
  vapply(parts, function(z) as.integer(z[2L]) * 4L + as.integer(z[3L]), integer(1))
}

lag_one <- function(x) c(NA_real_, head(as.numeric(x), -1L))

write_progress <- function(line) {
  cat(line, "\n", file = progress_file, append = TRUE)
  message(line)
}

check_budget <- function() {
  elapsed <- as.numeric(difftime(Sys.time(), run_started, units = "mins"))
  if (elapsed >= time_budget_minutes) stop("RUN_TIME_BUDGET_REACHED")
}

# The candidate pool and transformed source series were built from training
# rows only by the prior approved input-preparation script.
prep_dir <- file.path("results", "ii_origin_only_preparation_20261120")
panel_file <- file.path(prep_dir, "ii_candidate_panel_training.csv")
pool_file <- file.path(prep_dir, "ii_all_source_candidate_pool.csv")
origin_file <- file.path(prep_dir, "ii_rolling_origin_grid_training.csv")
outcome_file <- file.path("data_splits", "train_y9c_outcomes_2009Q1_2024Q2.csv")
required <- c(panel_file, pool_file, origin_file, outcome_file)
if (any(!file.exists(required))) stop("Missing required training-only input file.")

panel <- read.csv(panel_file, check.names = FALSE)
pool <- read.csv(pool_file, check.names = FALSE)
origin_grid <- read.csv(origin_file, check.names = FALSE)
outcomes_raw <- read.csv(outcome_file, check.names = FALSE)
outcomes <- data.frame(
  Quarter = quarter_from_date(outcomes_raw$Date),
  II = as.numeric(outcomes_raw[["Total interest income"]]),
  IE = as.numeric(outcomes_raw[["Total interest expense"]]),
  NIR = as.numeric(outcomes_raw[["Total noninterest income"]]),
  NIE = as.numeric(outcomes_raw[["Total noninterest expense"]]),
  stringsAsFactors = FALSE
)
outcomes <- outcomes[outcomes$Quarter <= training_end, , drop = FALSE]
if (nrow(outcomes) != 62L || tail(outcomes$Quarter, 1L) != training_end) {
  stop("Expected exactly 62 training quarters ending 2024 Q2.")
}
if (anyDuplicated(panel$Quarter) || anyDuplicated(outcomes$Quarter)) {
  stop("Duplicate training quarter found.")
}
if (!identical(as.character(panel$Quarter), as.character(outcomes$Quarter))) {
  stop("Candidate panel and outcome quarters do not align exactly.")
}

candidate_names <- as.character(pool$Candidate_Name)
if (!all(candidate_names %in% names(panel))) stop("Candidate panel is incomplete.")
series_ids <- unique(as.character(pool$Series_ID))
# The fitting panel is already lagged by one quarter. Load source-quarter
# observations separately, so the first forecast uses the origin's value.
sources <- read_ppnr_origin_sources(panel$Quarter)
raw_levels <- setNames(vector("list", length(series_ids)), series_ids)
level_rows <- unique(pool[c("Series_ID", "Source_Class", "Original_Variable")])
for (i in seq_len(nrow(level_rows))) {
  row <- level_rows[i, ]
  if (row$Source_Class == "Rate x balance interaction") next
  source <- if (row$Source_Class == "Macroeconomic") sources$Macroeconomic else sources$Balance
  stopifnot(row$Original_Variable %in% names(source))
  raw_levels[[row$Series_ID]] <- as.numeric(source[[row$Original_Variable]])
}

# Build known interest-rate x balance-sheet interactions from forecasts of
# their two underlying series, rather than forecasting the product directly.
interaction_rows <- unique(pool[
  pool$Source_Class == "Rate x balance interaction",
  c("Series_ID", "Original_Variable"), drop = FALSE
])
rate_rows <- unique(pool[
  pool$Source_Class == "Macroeconomic" &
    pool$Original_Variable == "3-month Treasury rate",
  c("Series_ID", "Original_Variable"), drop = FALSE
])
if (nrow(rate_rows) != 1L) stop("Could not identify the 3-month rate series.")
rate_id <- as.character(rate_rows$Series_ID[1L])
balance_alias <- c(
  TradingAssets = "Trading assets",
  ReverseRepos = "Reverse repos",
  Loans = "Loans held for investment"
)
interaction_map <- list()
for (i in seq_len(nrow(interaction_rows))) {
  interaction_id <- as.character(interaction_rows$Series_ID[i])
  suffix <- sub("^Rate3M_x_", "", as.character(interaction_rows$Original_Variable[i]))
  balance_name <- unname(balance_alias[suffix])
  balance_rows <- unique(pool[
    pool$Source_Class == "Y9C balance sheet" & pool$Original_Variable == balance_name,
    "Series_ID", drop = TRUE
  ])
  if (length(balance_rows) != 1L || is.na(balance_name)) {
    stop("Could not identify interaction component for ", interaction_id)
  }
  interaction_map[[interaction_id]] <- c(rate_id, as.character(balance_rows))
}

# Make the same 20 overlapping W32/H9 origins as the approved II search.
origin_rows <- match(as.character(origin_grid$Information_Cutoff_Quarter), panel$Quarter)
if (anyNA(origin_rows) || length(origin_rows) != 20L) {
  stop("Expected the 20 approved common rolling origins.")
}
if (tail(as.character(panel$Quarter), 1L) != training_end) stop("Unexpected cutoff.")

# Alternative transformations of one source series are mutually exclusive.
alternative_groups <- split(pool$Candidate_Name, pool$Series_ID)
alternative_groups <- Filter(function(x) length(x) > 1L, alternative_groups)

make_future_features <- function(origin_row, method) {
  interaction_ids <- names(interaction_map)
  base_ids <- setdiff(series_ids, interaction_ids)
  raw_paths <- build_ppnr_origin_paths(
    raw_levels[base_ids], origin_row, forecast_horizon - 1L, method, window_size
  )
  for (id in interaction_ids) {
    constituents <- interaction_map[[id]]
    raw_paths[[id]] <- raw_paths[[constituents[1L]]] * raw_paths[[constituents[2L]]]
  }
  features <- matrix(NA_real_, nrow = forecast_horizon, ncol = length(candidate_names),
                     dimnames = list(NULL, candidate_names))
  for (i in seq_len(nrow(pool))) {
    features[, pool$Candidate_Name[i]] <- ppnr_future_feature(
      raw_paths[[pool$Series_ID[i]]], pool$Form[i], forecast_horizon, lag_quarters = 1L
    )
  }
  features
}

make_candidate_sets <- function(pool_names, target_lag, maximum_size) {
  all_names <- c(pool_names, target_lag)
  sets <- list(character(0))
  for (size in seq_len(min(maximum_size, length(all_names)))) {
    combinations <- utils::combn(all_names, size, simplify = FALSE)
    keep <- vapply(combinations, function(selected) {
      all(vapply(alternative_groups, function(group) sum(group %in% selected) <= 1L,
                 logical(1)))
    }, logical(1))
    sets <- c(sets, combinations[keep])
  }
  sets
}

score_model <- function(selected, target, response_form, path_method,
                        future_paths, candidate_id) {
  actual_target <- outcomes[[target]]
  response <- switch(response_form,
    "Level" = actual_target,
    "Difference" = c(NA_real_, diff(actual_target)),
    "LogDifference" = c(NA_real_, 100 * diff(log(actual_target)))
  )
  target_lag <- paste0(target, "_", response_form, "_Lag")
  response_lag <- lag_one(response)
  all_ape <- matrix(NA_real_, nrow = length(origin_rows), ncol = forecast_horizon)
  all_ae <- matrix(NA_real_, nrow = length(origin_rows), ncol = forecast_horizon)
  failed <- 0L
  rank_deficient <- 0L
  for (oi in seq_along(origin_rows)) {
    origin <- origin_rows[oi]
    train_rows <- seq.int(origin - window_size + 1L, origin)
    y <- response[train_rows]
    if (any(!is.finite(y))) { failed <- failed + 1L; next }
    exogenous <- setdiff(selected, target_lag)
    xtrain <- if (length(exogenous)) {
      as.matrix(panel[train_rows, exogenous, drop = FALSE])
    } else matrix(numeric(0), nrow = length(train_rows), ncol = 0L)
    has_target_lag <- target_lag %in% selected
    lag_train <- if (has_target_lag) response_lag[train_rows] else numeric(0)
    if (has_target_lag) xtrain <- cbind(xtrain, lag_train)
    xtrain <- cbind(`(Intercept)` = 1, xtrain)
    if (any(!is.finite(xtrain))) { failed <- failed + 1L; next }
    fit <- tryCatch(stats::lm.fit(xtrain, y, tol = 1e-8), error = function(e) NULL)
    if (is.null(fit)) { failed <- failed + 1L; next }
    if (fit$rank < ncol(xtrain)) rank_deficient <- rank_deficient + 1L
    beta <- fit$coefficients
    beta[!is.finite(beta)] <- 0
    future <- future_paths[[as.character(origin)] ]
    previous_response <- response[origin]
    previous_level <- actual_target[origin]
    ok <- TRUE
    for (h in seq_len(forecast_horizon)) {
      values <- if (length(exogenous)) as.numeric(future[h, exogenous]) else numeric(0)
      if (has_target_lag) values <- c(values, previous_response)
      design <- c(1, values)
      if (length(design) != length(beta) || any(!is.finite(design))) { ok <- FALSE; break }
      predicted_response <- sum(design * beta)
      if (!is.finite(predicted_response)) { ok <- FALSE; break }
      predicted_level <- switch(response_form,
        "Level" = predicted_response,
        "Difference" = previous_level + predicted_response,
        "LogDifference" = previous_level * exp(predicted_response / 100)
      )
      actual <- actual_target[origin + h]
      if (!is.finite(predicted_level) || !is.finite(actual) || actual == 0) {
        ok <- FALSE; break
      }
      all_ape[oi, h] <- abs(actual - predicted_level) / abs(actual) * 100
      all_ae[oi, h] <- abs(actual - predicted_level)
      previous_response <- predicted_response
      previous_level <- predicted_level
    }
    if (!ok) failed <- failed + 1L
  }
  valid <- failed == 0L && all(is.finite(all_ape))
  result <- data.frame(
    Candidate_ID = candidate_id,
    Target = target,
    Response_Form = response_form,
    Path_Method = path_method,
    Predictor_Count = length(selected),
    Predictors = if (length(selected)) paste(selected, collapse = " + ") else "(Intercept only)",
    Average_MAPE_pct = if (valid) mean(all_ape) else NA_real_,
    Average_MAE_Billions = if (valid) mean(all_ae) / 1e6 else NA_real_,
    Failed_Origins = failed,
    Rank_Deficient_Origins = rank_deficient,
    stringsAsFactors = FALSE
  )
  for (h in seq_len(forecast_horizon)) {
    result[[paste0("MAPE_H", h)]] <- if (valid) mean(all_ape[, h]) else NA_real_
    result[[paste0("MAE_Billions_H", h)]] <- if (valid) mean(all_ae[, h]) / 1e6 else NA_real_
  }
  result
}

run_stage <- function(target, response_form, method, sets, target_lag,
                      stage_name, future_paths) {
  n <- length(sets)
  stage_file <- file.path(output_dir, paste0(stage_name, "_", target, "_",
    response_form, "_", method, ".csv"))
  checkpoint_file <- paste0(stage_file, ".checkpoint")
  if (file.exists(checkpoint_file)) unlink(checkpoint_file)
  batch_size <- max(50L, as.integer(ceiling(n / 100)))
  starts <- seq.int(1L, n, by = batch_size)
  done <- 0L
  for (b in seq_along(starts)) {
    check_budget()
    lo <- starts[b]
    hi <- min(lo + batch_size - 1L, n)
    ids <- seq.int(lo, hi)
    one <- function(i) score_model(sets[[i]], target, response_form, method,
      future_paths, sprintf("%s_%s_%s_%s_%06d", stage_name, target,
                            response_form, method, i))
    scores <- if (.Platform$OS.type == "unix" && workers > 1L) {
      parallel::mclapply(ids, one, mc.cores = min(workers, length(ids)),
                         mc.preschedule = TRUE, mc.set.seed = FALSE)
    } else lapply(ids, one)
    chunk <- do.call(rbind, scores)
    write.table(chunk, checkpoint_file, sep = ",", row.names = FALSE,
      col.names = !file.exists(checkpoint_file), append = file.exists(checkpoint_file),
      qmethod = "double")
    done <- done + length(ids)
    if (b == 1L || b == length(starts) || b %% max(1L, floor(length(starts) / 20L)) == 0L) {
      pct <- 100 * done / n
      line <- sprintf("%s %s %s / %s: %.1f%% (%d/%d models; %d origins/model; %d workers)",
        target, response_form, method, stage_name, pct, done, n,
        length(origin_rows), workers)
      write_progress(line)
    }
  }
  file.rename(checkpoint_file, stage_file)
  read.csv(stage_file, check.names = FALSE)
}

models_per_stage1 <- length(make_candidate_sets(candidate_names,
  "II_Level_Lag", stage1_maximum_terms))
metadata <- data.frame(
  Training_Start = "2009 Q1", Training_End = training_end,
  Training_Observations = nrow(outcomes), Window_Quarters = window_size,
  Forecast_Horizon = forecast_horizon, Rolling_Origins = length(origin_rows),
  Origin_First = origin_grid$Information_Cutoff_Quarter[1L],
  Origin_Last = tail(origin_grid$Information_Cutoff_Quarter, 1L),
  Candidate_Terms = length(candidate_names), Stage1_Maximum_Terms = stage1_maximum_terms,
  Stage2_Shortlist_Size = shortlist_size, Maximum_Terms_Including_Target_Lag = maximum_terms,
  Predictor_Path_Methods = paste(path_methods, collapse = ", "),
  Workers = workers, Holdout_Loaded = FALSE, Realized_Future_Predictors_Used = FALSE,
  stringsAsFactors = FALSE
)
if (!library_only) {
  write.csv(metadata, file.path(output_dir, "run_metadata.csv"), row.names = FALSE)
  write.csv(pool, file.path(output_dir, "candidate_pool.csv"), row.names = FALSE)
}

all_stage1 <- list()
all_stage2 <- list()
task_grid <- expand.grid(
  Target = c("II", "IE", "NIR", "NIE"),
  Response_Form = c("Level", "Difference", "LogDifference"),
  Path_Method = path_methods,
  stringsAsFactors = FALSE
)
task_grid <- task_grid[
  !(task_grid$Target %in% c("II", "IE") & task_grid$Response_Form != "Level") &
  !(task_grid$Target %in% c("NIR", "NIE") & task_grid$Response_Form == "Level"),
  , drop = FALSE
]
task_grid$Task_Order <- match(paste(task_grid$Target, task_grid$Response_Form), c(
  "II Level", "IE Level", "NIR Difference", "NIE Difference",
  "NIR LogDifference", "NIE LogDifference"
))
task_grid <- task_grid[order(task_grid$Task_Order, task_grid$Path_Method), , drop = FALSE]

if (!library_only) {
interrupted_by_budget <- FALSE
tryCatch({
  for (task in seq_len(nrow(task_grid))) {
    target <- task_grid$Target[task]
    response_form <- task_grid$Response_Form[task]
    method <- task_grid$Path_Method[task]
    target_lag <- paste0(target, "_", response_form, "_Lag")
    response <- switch(response_form,
      "Level" = outcomes[[target]],
      "Difference" = c(NA_real_, diff(outcomes[[target]])),
      "LogDifference" = c(NA_real_, 100 * diff(log(outcomes[[target]])))
    )
    panel[[target_lag]] <- lag_one(response)
    future_paths <- setNames(lapply(origin_rows, make_future_features, method = method),
                             as.character(origin_rows))
    stage1_sets <- make_candidate_sets(candidate_names, target_lag,
                                       stage1_maximum_terms)
    stage1 <- run_stage(target, response_form, method, stage1_sets, target_lag,
                        "stage1_0to3", future_paths)
    all_stage1[[paste(target, response_form, method, sep = "_")]] <- stage1
    feature_terms <- lapply(stage1$Predictors, function(s) {
      if (is.na(s) || s == "(Intercept only)") character(0) else strsplit(s, " + ", fixed = TRUE)[[1L]]
    })
    ranking <- lapply(candidate_names, function(term) {
      contains <- vapply(feature_terms, function(x) term %in% x, logical(1))
      scores <- stage1$Average_MAPE_pct[contains & is.finite(stage1$Average_MAPE_pct)]
      data.frame(Predictor = term, Models_Containing = sum(contains),
        Best_MAPE_pct = if (length(scores)) min(scores) else Inf,
        Median_MAPE_pct = if (length(scores)) median(scores) else Inf,
        stringsAsFactors = FALSE)
    })
    ranking <- do.call(rbind, ranking)
    ranking <- ranking[order(ranking$Best_MAPE_pct, ranking$Median_MAPE_pct), , drop = FALSE]
    shortlist <- head(ranking$Predictor, shortlist_size)
    write.csv(ranking, file.path(output_dir, paste0("predictor_ranking_", target, "_",
      response_form, "_", method, ".csv")), row.names = FALSE)
    write.csv(data.frame(Rank = seq_along(shortlist), Predictor = shortlist),
      file.path(output_dir, paste0("shortlist_", target, "_", response_form, "_",
        method, ".csv")), row.names = FALSE)
    stage2_sets <- make_candidate_sets(shortlist, target_lag, maximum_terms)
    stage2 <- run_stage(target, response_form, method, stage2_sets, target_lag,
                        "stage2_0to6_shortlist10", future_paths)
    stage2 <- stage2[order(stage2$Average_MAPE_pct, stage2$Average_MAE_Billions,
                           na.last = TRUE), , drop = FALSE]
    all_stage2[[paste(target, response_form, method, sep = "_")]] <- stage2
    write.csv(head(stage1[order(stage1$Average_MAPE_pct, na.last = TRUE), ], 100L),
      file.path(output_dir, paste0("top100_stage1_", target, "_", response_form,
        "_", method, ".csv")), row.names = FALSE)
    write.csv(head(stage2, 100L), file.path(output_dir, paste0("top100_stage2_",
      target, "_", response_form, "_", method, ".csv")), row.names = FALSE)
  }
}, error = function(e) {
  if (identical(conditionMessage(e), "RUN_TIME_BUDGET_REACHED")) {
    interrupted_by_budget <<- TRUE
    write_progress("Stopped cleanly at the 55-minute compute budget; completed batches are checkpointed.")
  } else {
    write_progress(paste("ERROR:", conditionMessage(e)))
    stop(e)
  }
})

elapsed <- as.numeric(difftime(Sys.time(), run_started, units = "mins"))
completion <- data.frame(
  Completed_Tasks = length(all_stage1), Total_Tasks = nrow(task_grid),
  Completed_Stage2_Tasks = length(all_stage2),
  Runtime_Minutes = elapsed, Stopped_At_Budget = interrupted_by_budget,
  Holdout_Loaded = FALSE, stringsAsFactors = FALSE
)
write.csv(completion, file.path(output_dir, "completion_status.csv"), row.names = FALSE)
write_progress(sprintf("Run ended after %.1f minutes; completed %d/%d task families.",
  elapsed, length(all_stage1), nrow(task_grid)))
} else {
  message("Origin-only OLS helpers loaded; search execution skipped.")
}
