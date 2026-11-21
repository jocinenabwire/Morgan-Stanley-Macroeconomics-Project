# Rank the origin-only OLS results, check the champion models' VIFs, and
# combine the four component champions into a training-only PPNR backtest.

Sys.setenv(PPNR_OLS_LIBRARY_ONLY = "TRUE")
source("Modeling_OLS_origin_only_all_components.R")

result_dir <- file.path("results", "ols_origin_only_stage2_expanded_timing_v2")
summary_dir <- result_dir
top_files <- list.files(result_dir, pattern = "^top100_.*\\.csv$", full.names = TRUE)
if (!length(top_files)) stop("Expanded stage-2 top-model files are missing.")
top_models <- do.call(rbind, lapply(top_files, read.csv, check.names = FALSE))
top_models <- top_models[is.finite(top_models$Average_MAPE_pct), , drop = FALSE]
top_models <- top_models[order(top_models$Target, top_models$Average_MAPE_pct,
                               top_models$Average_MAE_Billions), , drop = FALSE]
top_models$Rank_Within_Component <- ave(
  seq_len(nrow(top_models)), top_models$Target, FUN = seq_along
)

compute_max_vif <- function(row) {
  target <- as.character(row$Target)
  response_form <- as.character(row$Response_Form)
  target_lag <- paste0(target, "_", response_form, "_Lag")
  response <- switch(response_form,
    "Level" = outcomes[[target]],
    "Difference" = c(NA_real_, diff(outcomes[[target]])),
    "LogDifference" = c(NA_real_, 100 * diff(log(outcomes[[target]])))
  )
  panel[[target_lag]] <<- lag_one(response)
  selected <- if (row$Predictors == "(Intercept only)") character(0) else
    strsplit(as.character(row$Predictors), " + ", fixed = TRUE)[[1L]]
  if (!length(selected)) return(NA_real_)
  maxima <- numeric(length(origin_rows))
  for (i in seq_along(origin_rows)) {
    origin <- origin_rows[i]
    train_rows <- seq.int(origin - window_size + 1L, origin)
    x <- as.matrix(panel[train_rows, selected, drop = FALSE])
    if (ncol(x) == 1L) {
      maxima[i] <- 1
    } else if (any(!is.finite(x)) || any(apply(x, 2L, stats::sd) == 0)) {
      maxima[i] <- Inf
    } else {
      correlation <- suppressWarnings(stats::cor(x))
      vifs <- tryCatch(diag(solve(correlation)), error = function(e) rep(Inf, ncol(x)))
      maxima[i] <- if (any(!is.finite(vifs))) Inf else max(vifs)
    }
  }
  max(maxima)
}
top_models$Max_VIF_Across_Origins <- vapply(seq_len(nrow(top_models)), function(i) {
  compute_max_vif(top_models[i, , drop = FALSE])
}, numeric(1))
top5 <- top_models[top_models$Rank_Within_Component <= 5L, , drop = FALSE]
write.csv(top5, file.path(summary_dir, "top5_training_models_by_component.csv"), row.names = FALSE)
best <- do.call(rbind, lapply(split(top_models, top_models$Target), function(x) x[1L, ]))
best <- best[match(c("II", "IE", "NIR", "NIE"), best$Target), , drop = FALSE]
write.csv(best, file.path(summary_dir, "best_component_models.csv"), row.names = FALSE)
vif5 <- top_models[is.finite(top_models$Max_VIF_Across_Origins) &
  top_models$Max_VIF_Across_Origins <= 5, , drop = FALSE]
vif5_rows <- lapply(c("II", "IE", "NIR", "NIE"), function(target) {
  candidates <- vif5[vif5$Target == target, , drop = FALSE]
  if (nrow(candidates)) {
    candidates <- candidates[order(candidates$Average_MAPE_pct,
      candidates$Average_MAE_Billions), , drop = FALSE]
    winner <- candidates[1L, , drop = FALSE]
    winner$VIF_5_Status <- "Top-100 candidate passed max VIF <= 5"
  } else {
    winner <- top_models[top_models$Target == target, , drop = FALSE][1L, , drop = FALSE]
    winner[,] <- NA
    winner$Target <- target
    winner$VIF_5_Status <- "No top-100 candidate passed max VIF <= 5"
  }
  winner
})
vif5 <- do.call(rbind, vif5_rows)
write.csv(vif5, file.path(summary_dir, "best_top100_models_vif_le5.csv"), row.names = FALSE)
write.csv(top_models, file.path(summary_dir, "top100_model_vif_diagnostics.csv"), row.names = FALSE)

forecast_selected <- function(row) {
  target <- as.character(row$Target)
  response_form <- as.character(row$Response_Form)
  method <- as.character(row$Path_Method)
  target_lag <- paste0(target, "_", response_form, "_Lag")
  target_values <- outcomes[[target]]
  response <- switch(response_form,
    "Level" = target_values,
    "Difference" = c(NA_real_, diff(target_values)),
    "LogDifference" = c(NA_real_, 100 * diff(log(target_values)))
  )
  response_lag <- lag_one(response)
  panel[[target_lag]] <<- response_lag
  selected <- if (row$Predictors == "(Intercept only)") character(0) else
    strsplit(as.character(row$Predictors), " + ", fixed = TRUE)[[1L]]
  exogenous <- setdiff(selected, target_lag)
  future_paths <- setNames(lapply(origin_rows, make_future_features, method = method),
                           as.character(origin_rows))
  forecasts <- vector("list", length(origin_rows) * forecast_horizon)
  out_i <- 0L
  for (origin_i in seq_along(origin_rows)) {
    origin <- origin_rows[origin_i]
    train_rows <- seq.int(origin - window_size + 1L, origin)
    xtrain <- if (length(exogenous)) {
      as.matrix(panel[train_rows, exogenous, drop = FALSE])
    } else matrix(numeric(0), nrow = length(train_rows), ncol = 0L)
    if (target_lag %in% selected) xtrain <- cbind(xtrain, response_lag[train_rows])
    xtrain <- cbind(`(Intercept)` = 1, xtrain)
    fit <- stats::lm.fit(xtrain, response[train_rows], tol = 1e-8)
    beta <- fit$coefficients
    beta[!is.finite(beta)] <- 0
    previous_response <- response[origin]
    previous_level <- target_values[origin]
    future <- future_paths[[as.character(origin)]]
    for (h in seq_len(forecast_horizon)) {
      values <- if (length(exogenous)) as.numeric(future[h, exogenous]) else numeric(0)
      if (target_lag %in% selected) values <- c(values, previous_response)
      prediction_response <- sum(c(1, values) * beta)
      prediction_level <- switch(response_form,
        "Level" = prediction_response,
        "Difference" = previous_level + prediction_response,
        "LogDifference" = previous_level * exp(prediction_response / 100)
      )
      out_i <- out_i + 1L
      forecasts[[out_i]] <- data.frame(
        Target = target,
        Origin_Cutoff_Quarter = panel$Quarter[origin],
        Forecast_Quarter = panel$Quarter[origin + h],
        Horizon = h,
        Actual = target_values[origin + h],
        Forecast = prediction_level,
        stringsAsFactors = FALSE
      )
      previous_response <- prediction_response
      previous_level <- prediction_level
    }
  }
  do.call(rbind, forecasts)
}

forecast_frames <- lapply(seq_len(nrow(best)), function(i) forecast_selected(best[i, , drop = FALSE]))
names(forecast_frames) <- best$Target
forecast_wide <- NULL
for (target in names(forecast_frames)) {
  d <- forecast_frames[[target]]
  names(d)[names(d) == "Actual"] <- paste0("Actual_", target)
  names(d)[names(d) == "Forecast"] <- paste0("Forecast_", target)
  d$Target <- NULL
  key <- c("Origin_Cutoff_Quarter", "Forecast_Quarter", "Horizon")
  forecast_wide <- if (is.null(forecast_wide)) d else merge(forecast_wide, d, by = key)
}
forecast_wide$Actual_PPNR <- with(forecast_wide,
  Actual_II - Actual_IE + Actual_NIR - Actual_NIE)
forecast_wide$Forecast_PPNR <- with(forecast_wide,
  Forecast_II - Forecast_IE + Forecast_NIR - Forecast_NIE)
forecast_wide$PPNR_Absolute_Error_Billions <-
  abs(forecast_wide$Actual_PPNR - forecast_wide$Forecast_PPNR) / 1e6
forecast_wide$PPNR_Absolute_Percentage_Error_pct <-
  abs(forecast_wide$Actual_PPNR - forecast_wide$Forecast_PPNR) /
  abs(forecast_wide$Actual_PPNR) * 100
write.csv(forecast_wide, file.path(summary_dir,
  "best_component_models_ppnr_origin_forecasts.csv"), row.names = FALSE)

ppnr_by_horizon <- do.call(rbind, lapply(seq_len(forecast_horizon), function(h) {
  x <- forecast_wide[forecast_wide$Horizon == h, , drop = FALSE]
  data.frame(
    Horizon = h,
    Origins = nrow(x),
    Mean_MAPE_pct = mean(x$PPNR_Absolute_Percentage_Error_pct, na.rm = TRUE),
    Mean_MAE_Billions = mean(x$PPNR_Absolute_Error_Billions, na.rm = TRUE),
    stringsAsFactors = FALSE
  )
}))
ppnr_summary <- data.frame(
  Origins = length(origin_rows),
  Origin_Horizon_Forecasts = nrow(forecast_wide),
  Mean_MAPE_pct = mean(forecast_wide$PPNR_Absolute_Percentage_Error_pct, na.rm = TRUE),
  Mean_MAE_Billions = mean(forecast_wide$PPNR_Absolute_Error_Billions, na.rm = TRUE),
  Maximum_Accounting_Reconciliation_Error = max(abs(
    outcomes$II - outcomes$IE + outcomes$NIR - outcomes$NIE -
      outcomes_raw[[grep("^PPNR\\s*$", names(outcomes_raw), value = TRUE)[1L]]]
  ), na.rm = TRUE),
  Selection_Scope = "Four component champions selected separately on the same training rolling-origin results; this is not a joint PPNR model search.",
  Holdout_Loaded = FALSE,
  stringsAsFactors = FALSE
)
write.csv(ppnr_by_horizon, file.path(summary_dir,
  "ppnr_best_components_mape_by_horizon.csv"), row.names = FALSE)
write.csv(ppnr_summary, file.path(summary_dir,
  "ppnr_best_components_summary.csv"), row.names = FALSE)

cat("\nBest origin-only training models by component:\n")
print(best[, c("Target", "Response_Form", "Path_Method", "Predictors",
               "Average_MAPE_pct", "Average_MAE_Billions",
               "Max_VIF_Across_Origins")], row.names = FALSE)
cat("\nCombined PPNR from separate component champions:\n")
print(ppnr_summary, row.names = FALSE)
