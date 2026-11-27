# Forecast the four OLS components and compare every OLS/VAR component mix
# on the single 2024 Q3–2026 Q3 holdout.
#
# The existing holdout script produced VAR forecasts only. OLS needs future
# explanatory-variable paths, so this script projects those inputs from the
# 32-quarter training history using both AR(1) and last-value paths. It does
# not use realized holdout predictors or outcomes to create forecasts.
#
# The best mixture is ranked on the same nine-quarter holdout and is therefore
# exploratory only. Do not present that holdout-ranked mixture as an untouched
# test result.

training_end <- "2024 Q2"
forecast_start <- "2024 Q3"
window_size <- 32L
forecast_horizon <- 9L
methods <- c("AR1", "LastValue")
output_dir <- file.path("results", "ppnr_holdout_ols_hybrid_20261120")
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

required_packages <- c("ggplot2")
missing_packages <- required_packages[
  !vapply(required_packages, requireNamespace, logical(1), quietly = TRUE)
]
if (length(missing_packages)) {
  stop("Missing required package(s): ", paste(missing_packages, collapse = ", "),
       call. = FALSE)
}

quarter_from_date <- function(x) {
  date <- as.Date(x)
  paste0(format(date, "%Y"), " Q", ((as.integer(format(date, "%m")) - 1L) %/% 3L) + 1L)
}

quarter_index <- function(x) {
  parts <- regmatches(as.character(x), regexec("^([0-9]{4}) Q([1-4])$", x))
  if (any(lengths(parts) != 3L)) {
    stop("Unexpected quarter label.", call. = FALSE)
  }
  as.integer(vapply(parts, `[[`, character(1), 2L)) * 4L +
    as.integer(vapply(parts, `[[`, character(1), 3L)) - 1L
}

quarter_label <- function(index) {
  paste0(index %/% 4L, " Q", index %% 4L + 1L)
}

lag_one <- function(x) c(NA_real_, head(as.numeric(x), -1L))
difference <- function(x) c(NA_real_, diff(as.numeric(x)))
log_growth <- function(x) {
  x <- as.numeric(x)
  result <- rep(NA_real_, length(x))
  valid <- x[-1L] > 0 & x[-length(x)] > 0 &
    is.finite(x[-1L]) & is.finite(x[-length(x)])
  result[which(valid) + 1L] <- 100 * diff(log(x))[valid]
  result
}

forecast_feature <- function(history, steps, method, window = window_size) {
  history <- as.numeric(history)
  if (length(history) < window || any(!is.finite(tail(history, window)))) {
    stop("A predictor path needs a finite, contiguous W32 history.",
         call. = FALSE)
  }
  history <- tail(history, window)
  if (method == "LastValue") return(rep(tail(history, 1L), steps))
  if (method != "AR1") stop("Unknown predictor path method.", call. = FALSE)
  if (stats::sd(history) < sqrt(.Machine$double.eps)) {
    return(rep(tail(history, 1L), steps))
  }
  fit <- stats::lm(tail(history, -1L) ~ head(history, -1L))
  coefficients <- stats::coef(fit)
  if (length(coefficients) != 2L || any(!is.finite(coefficients))) {
    stop("AR(1) returned non-finite coefficients.", call. = FALSE)
  }
  result <- numeric(steps)
  previous <- tail(history, 1L)
  for (i in seq_len(steps)) {
    result[i] <- coefficients[1L] + coefficients[2L] * previous
    if (!is.finite(result[i])) stop("AR(1) produced a non-finite value.")
    previous <- result[i]
  }
  result
}

# 1. Load outcomes. Only training outcomes are used to fit OLS; test outcomes
#    below are joined after all forecasts have been created.
train_raw <- read.csv(
  file.path("data_splits", "train_y9c_outcomes_2009Q1_2024Q2.csv"),
  check.names = FALSE
)
test_raw <- read.csv(
  file.path("data_splits", "test_y9c_outcomes_2024Q3_2026Q3.csv"),
  check.names = FALSE
)
training <- data.frame(
  Quarter = quarter_from_date(train_raw$Date),
  II = as.numeric(train_raw[["Total interest income"]]) / 1e6,
  IE = as.numeric(train_raw[["Total interest expense"]]) / 1e6,
  NIR = as.numeric(train_raw[["Total noninterest income"]]) / 1e6,
  NIE = as.numeric(train_raw[["Total noninterest expense"]]) / 1e6,
  PPNR_reported = as.numeric(train_raw$PPNR) / 1e6,
  stringsAsFactors = FALSE
)
test <- data.frame(
  Quarter = quarter_from_date(test_raw$Date),
  II = as.numeric(test_raw[["Total interest income"]]) / 1e6,
  IE = as.numeric(test_raw[["Total interest expense"]]) / 1e6,
  NIR = as.numeric(test_raw[["Total noninterest income"]]) / 1e6,
  NIE = as.numeric(test_raw[["Total noninterest expense"]]) / 1e6,
  PPNR_reported = as.numeric(test_raw$PPNR) / 1e6,
  stringsAsFactors = FALSE
)
training$PPNR <- training$II - training$IE + training$NIR - training$NIE
test$PPNR <- test$II - test$IE + test$NIR - test$NIE
expected_test_quarters <- quarter_label(
  quarter_index(forecast_start) + seq_len(forecast_horizon) - 1L
)
if (nrow(training) != 62L || tail(training$Quarter, 1L) != training_end ||
    nrow(test) != forecast_horizon ||
    !identical(test$Quarter, expected_test_quarters) ||
    max(abs(test$PPNR - test$PPNR_reported)) > 1e-8) {
  stop("Training/test spans or PPNR accounting identity failed verification.",
       call. = FALSE)
}

# 2. Read the saved test VAR forecast as the unchanged benchmark.
var_file <- file.path(
  "results", "ppnr_holdout_var_composite_20261120",
  "ppnr_9q_holdout_component_and_total_forecasts.csv"
)
var_raw <- read.csv(var_file, check.names = FALSE)
if (nrow(var_raw) != forecast_horizon ||
    !identical(as.character(var_raw$Quarter), expected_test_quarters)) {
  stop("Saved VAR output does not cover the expected nine holdout quarters.",
       call. = FALSE)
}
var_forecast <- data.frame(
  Quarter = as.character(var_raw$Quarter),
  II = as.numeric(var_raw$Forecast_II_Billions),
  IE = as.numeric(var_raw$Forecast_IE_Billions),
  NIR = as.numeric(var_raw$Forecast_NIR_Billions),
  NIE = as.numeric(var_raw$Forecast_NIE_Billions),
  PPNR = as.numeric(var_raw$Forecast_PPNR_Billions),
  stringsAsFactors = FALSE
)
var_forecast$PPNR_identity <- var_forecast$II - var_forecast$IE +
  var_forecast$NIR - var_forecast$NIE
if (max(abs(var_forecast$PPNR - var_forecast$PPNR_identity)) > 1e-8) {
  stop("Saved VAR PPNR does not equal the four forecast components.",
       call. = FALSE)
}

# 3. Recover the two interest-income OLS candidates. NEAR_0233 is the lowest
#    training MAPE candidate; NEAR_0242 is the best candidate with rolling VIF
#    at or below five. The origin-only search supplies a separate ex-ante model
#    selected under each predictor-path method.
ii_env <- new.env(parent = globalenv())
old_search_setting <- Sys.getenv("PPNR_RUN_II_SEARCH", unset = NA_character_)
Sys.setenv(PPNR_RUN_II_SEARCH = "FALSE")
sys.source("Modeling_II_origin_only_training.R", envir = ii_env)
if (is.na(old_search_setting)) {
  Sys.unsetenv("PPNR_RUN_II_SEARCH")
} else {
  Sys.setenv(PPNR_RUN_II_SEARCH = old_search_setting)
}

ii_top_mape <- read.csv(
  file.path("results", "ii_legacy_neighborhood_training_20261120",
            "ii_expanded_candidate_neighborhood_top50_mape.csv"),
  check.names = FALSE
)
ii_top_vif5 <- read.csv(
  file.path("results", "ii_legacy_neighborhood_training_20261120",
            "ii_expanded_candidate_neighborhood_top50_vif5.csv"),
  check.names = FALSE
)
ii_origin_ar1 <- read.csv(
  file.path("results", "ii_origin_only_preparation_20261120",
            "top50_mape_AR1.csv"), check.names = FALSE
)
ii_origin_last <- read.csv(
  file.path("results", "ii_origin_only_preparation_20261120",
            "top50_mape_LastValue.csv"), check.names = FALSE
)

parse_terms <- function(x) {
  if (is.na(x) || !nzchar(x) || x == "(Intercept only)") {
    return(character(0))
  }
  trimws(strsplit(x, " + ", fixed = TRUE)[[1L]])
}

forecast_ii <- function(selected, method, model_label) {
  data <- ii_env$model_data
  complete <- stats::complete.cases(data[, c("II", selected), drop = FALSE])
  rows <- which(complete & data$Quarter <= training_end)
  fit_rows <- tail(rows, window_size)
  fit_data <- data[fit_rows, , drop = FALSE]
  if (nrow(fit_data) != window_size || tail(fit_data$Quarter, 1L) != training_end ||
      any(diff(quarter_index(fit_data$Quarter)) != 1L)) {
    stop("II OLS fit did not get the final contiguous W32 training window.",
         call. = FALSE)
  }
  formula <- if (length(selected)) stats::reformulate(selected, response = "II") else II ~ 1
  fitted_model <- stats::lm(formula, data = fit_data)
  future <- ii_env$make_future_candidate_paths(forecast_start, method)
  result <- numeric(forecast_horizon)
  recursive_ii <- tail(fit_data$II, 1L)
  for (h in seq_len(forecast_horizon)) {
    new_data <- future[h, , drop = FALSE]
    if ("II_lag" %in% selected) new_data$II_lag <- recursive_ii
    prediction <- as.numeric(stats::predict(fitted_model, newdata = new_data))
    if (length(prediction) != 1L || !is.finite(prediction)) {
      stop("II OLS produced a non-finite forecast: ", model_label)
    }
    result[h] <- prediction / 1e6
    recursive_ii <- prediction
  }
  names(result) <- expected_test_quarters
  result
}

ii_specs <- list(
  Conditional_Champion = list(
    predictors = parse_terms(ii_top_mape$Variables[1L]),
    training_mape = ii_top_mape$Average_MAPE_All[1L],
    max_vif = ii_top_mape$Max_VIF[1L],
    source = ii_top_mape$Candidate_ID[1L]
  ),
  VIF5_Alternative = list(
    predictors = parse_terms(ii_top_vif5$Variables[1L]),
    training_mape = ii_top_vif5$Average_MAPE_All[1L],
    max_vif = ii_top_vif5$Max_VIF[1L],
    source = ii_top_vif5$Candidate_ID[1L]
  ),
  OriginOnly_AR1 = list(
    predictors = parse_terms(ii_origin_ar1$Predictors[1L]),
    training_mape = ii_origin_ar1$Average_MAPE_All[1L],
    max_vif = ii_origin_ar1$Max_VIF[1L],
    source = ii_origin_ar1$Candidate_ID[1L]
  ),
  OriginOnly_LastValue = list(
    predictors = parse_terms(ii_origin_last$Predictors[1L]),
    training_mape = ii_origin_last$Average_MAPE_All[1L],
    max_vif = ii_origin_last$Max_VIF[1L],
    source = ii_origin_last$Candidate_ID[1L]
  )
)

ii_forecasts <- list()
for (variant in c("Conditional_Champion", "VIF5_Alternative")) {
  for (method in methods) {
    id <- paste("II", variant, method, sep = "__")
    ii_forecasts[[id]] <- forecast_ii(
      ii_specs[[variant]]$predictors, method, id
    )
  }
}
ii_forecasts[["II__OriginOnly_AR1__AR1"]] <- forecast_ii(
  ii_specs$OriginOnly_AR1$predictors, "AR1", "II__OriginOnly_AR1__AR1"
)
ii_forecasts[["II__OriginOnly_LastValue__LastValue"]] <- forecast_ii(
  ii_specs$OriginOnly_LastValue$predictors, "LastValue",
  "II__OriginOnly_LastValue__LastValue"
)

# 4. Prepare the saved top training OLS equations for IE, NIR, and NIE. For
#    test quarters, every contemporaneous explanatory input is projected from
#    the training cutoff, and outcome lags are recursive forecasts.
macro_raw <- read.csv("2025-Table_1A_Historic_Domestic.csv", check.names = FALSE)
macro <- macro_raw[
  macro_raw[["Scenario Name"]] == "Actual" & macro_raw$Date <= training_end,
  , drop = FALSE
]
macro <- macro[match(training$Quarter, macro$Date), , drop = FALSE]
balance <- read.csv("Morgan_Stanley_Balance_Sheet.csv", check.names = FALSE)
balance <- balance[match(training$Quarter, balance$Date), , drop = FALSE]
if (anyNA(macro$Date) || anyNA(balance$Date)) {
  stop("Fed or Y-9C explanatory history does not fully match training quarters.",
       call. = FALSE)
}

feature <- data.frame(
  Quarter = training$Quarter,
  IE_lag = lag_one(training$IE),
  Repos = as.numeric(balance$Repos),
  Subordinated_Debt = as.numeric(balance[["Subordinated debt"]]),
  Trading_Liabilities = as.numeric(balance[["Trading liabilities"]]),
  BBB_Yield = as.numeric(macro[["BBB corporate yield"]]),
  Rate_Borrowing = as.numeric(macro[["3-month Treasury rate"]]) *
    as.numeric(balance[["Other borrowed money"]]),
  Macro_Real_disposable_income_growth_Level =
    as.numeric(macro[["Real disposable income growth"]]),
  Balance_Reverse_repos_Difference = difference(balance[["Reverse repos"]]),
  Macro_Dow_Jones_Total_Stock_Market_Index_Level_LogGrowth =
    log_growth(macro[["Dow Jones Total Stock Market Index (Level)"]]),
  Macro_5_year_Treasury_yield_Difference =
    difference(macro[["5-year Treasury yield"]]),
  Macro_CPI_inflation_rate_Difference =
    difference(macro[["CPI inflation rate"]]),
  Balance_Interest_bearing_balances_foreign_LogGrowth =
    log_growth(balance[["Interest-bearing balances foreign"]]),
  Balance_Loans_held_for_investment_Difference =
    difference(balance[["Loans held for investment"]]),
  Balance_Trading_assets_Difference = difference(balance[["Trading assets"]]),
  Macro_Commercial_Real_Estate_Price_Index_Level_Difference =
    difference(macro[["Commercial Real Estate Price Index (Level)"]]),
  Balance_Subordinated_debt_Difference =
    difference(balance[["Subordinated debt"]]),
  Balance_Interest_bearing_balances_foreign_Difference =
    difference(balance[["Interest-bearing balances foreign"]]),
  stringsAsFactors = FALSE
)
feature$NIR_Difference <- difference(training$NIR)
feature$NIE_Difference <- difference(training$NIE)
feature$NIE_Difference_Lag <- lag_one(feature$NIE_Difference)

model_specs <- read.csv(
  file.path("results", "horizon_mape_ols_var_training_20261120",
            "selected_model_manifest.csv"),
  check.names = FALSE
)
model_specs <- model_specs[model_specs$Method == "OLS", , drop = FALSE]
get_spec <- function(component) {
  manifest_component <- if (component == "NIR") "NII" else component
  row <- model_specs[model_specs$Component == manifest_component, , drop = FALSE]
  if (nrow(row) != 1L) stop("Expected one selected OLS row for ", component)
  parse_terms(row$Predictors[1L])
}

forecast_noninterest_component <- function(component, method) {
  selected <- get_spec(component)
  response <- switch(component,
    IE = "IE",
    NIR = "NIR_Difference",
    NIE = "NIE_Difference",
    stop("Unsupported component.")
  )
  outcome_name <- component
  panel <- cbind(training[, c("Quarter", "IE", "NIR", "NIE"), drop = FALSE],
                 feature[, setdiff(names(feature), "Quarter"), drop = FALSE])
  required <- unique(c("Quarter", outcome_name, response, selected))
  complete <- stats::complete.cases(panel[, required, drop = FALSE])
  rows <- which(complete & panel$Quarter <= training_end)
  fit_rows <- tail(rows, window_size)
  fit_data <- panel[fit_rows, , drop = FALSE]
  if (nrow(fit_data) != window_size || tail(fit_data$Quarter, 1L) != training_end ||
      any(diff(quarter_index(fit_data$Quarter)) != 1L)) {
    stop(component, " OLS fit did not get the final contiguous W32 training window.")
  }
  fitted_model <- stats::lm(stats::reformulate(selected, response = response),
                            data = fit_data)
  exogenous <- setdiff(selected, c("IE_lag", "NIE_Difference_Lag"))
  future_x <- data.frame(row.names = seq_len(forecast_horizon))
  for (term in exogenous) {
    history <- feature[[term]]
    future_x[[term]] <- forecast_feature(
      history[feature$Quarter <= training_end], forecast_horizon, method
    )
  }

  levels <- numeric(forecast_horizon)
  previous_level <- tail(training[[component]], 1L)
  previous_difference <- if (component == "NIE") {
    tail(feature$NIE_Difference[is.finite(feature$NIE_Difference)], 1L)
  } else NA_real_
  for (h in seq_len(forecast_horizon)) {
    new_data <- future_x[h, , drop = FALSE]
    if ("IE_lag" %in% selected) new_data$IE_lag <- previous_level
    if ("NIE_Difference_Lag" %in% selected) {
      new_data$NIE_Difference_Lag <- previous_difference
    }
    prediction <- as.numeric(stats::predict(fitted_model, newdata = new_data))
    if (length(prediction) != 1L || !is.finite(prediction)) {
      stop(component, " OLS produced a non-finite forecast at horizon ", h)
    }
    if (component == "IE") {
      levels[h] <- prediction
      previous_level <- prediction
    } else {
      levels[h] <- previous_level + prediction
      previous_level <- levels[h]
      if (component == "NIE") previous_difference <- prediction
    }
  }
  names(levels) <- expected_test_quarters
  levels
}

ols_component_forecasts <- list()
for (method in methods) {
  ols_component_forecasts[[paste0("IE__", method)]] <-
    forecast_noninterest_component("IE", method)
  ols_component_forecasts[[paste0("NIR__", method)]] <-
    forecast_noninterest_component("NIR", method)
  ols_component_forecasts[[paste0("NIE__", method)]] <-
    forecast_noninterest_component("NIE", method)
}

# 5. Build the full component forecast table and component-level scores.
actual_matrix <- test[, c("II", "IE", "NIR", "NIE", "PPNR"), drop = FALSE]
rownames(actual_matrix) <- test$Quarter
var_matrix <- var_forecast[, c("II", "IE", "NIR", "NIE", "PPNR"), drop = FALSE]
rownames(var_matrix) <- var_forecast$Quarter

component_forecast_list <- list()
for (name in names(ii_forecasts)) {
  component_forecast_list[[name]] <- data.frame(
    Component = "II", Model = name, Path_Method = sub("^.*__", "", name),
    Quarter = expected_test_quarters,
    Forecast_Billions = as.numeric(ii_forecasts[[name]]),
    stringsAsFactors = FALSE
  )
}
for (name in names(ols_component_forecasts)) {
  component <- sub("__.*$", "", name)
  component_forecast_list[[name]] <- data.frame(
    Component = component, Model = paste0("OLS_Selected_", name),
    Path_Method = sub("^.*__", "", name),
    Quarter = expected_test_quarters,
    Forecast_Billions = as.numeric(ols_component_forecasts[[name]]),
    stringsAsFactors = FALSE
  )
}
for (component in c("II", "IE", "NIR", "NIE")) {
  component_forecast_list[[paste0("VAR__", component)]] <- data.frame(
    Component = component, Model = "VAR_Selected",
    Path_Method = "Recursive_VAR", Quarter = expected_test_quarters,
    Forecast_Billions = as.numeric(var_matrix[[component]]),
    stringsAsFactors = FALSE
  )
}
component_forecasts <- do.call(rbind, component_forecast_list)
component_actual_long <- do.call(rbind, lapply(
  c("II", "IE", "NIR", "NIE"), function(component) {
    data.frame(Component = component, Quarter = expected_test_quarters,
               Actual_Billions = actual_matrix[[component]])
  }
))
component_forecasts <- merge(component_forecasts, component_actual_long,
                              by = c("Component", "Quarter"), all.x = TRUE)
component_forecasts$APE_pct <- abs(
  component_forecasts$Forecast_Billions - component_forecasts$Actual_Billions
) / abs(component_forecasts$Actual_Billions) * 100

# 6. Evaluate all 16 component-level OLS/VAR choices for each OLS model set
#    and each feasible predictor-path method. This is a holdout exploration,
#    not a new untouched test after selecting a winner.
scenario_sets <- c("Conditional_Champion", "VIF5_Alternative", "OriginOnly")
mix_score_rows <- list()
mix_forecast_rows <- list()
for (scenario_set in scenario_sets) {
  for (method in methods) {
    if (scenario_set == "OriginOnly" && method == "AR1") {
      ii_key <- "II__OriginOnly_AR1__AR1"
    } else if (scenario_set == "OriginOnly") {
      ii_key <- "II__OriginOnly_LastValue__LastValue"
    } else {
      ii_key <- paste("II", scenario_set, method, sep = "__")
    }
    ols_matrix <- list(
      II = as.numeric(ii_forecasts[[ii_key]]),
      IE = as.numeric(ols_component_forecasts[[paste0("IE__", method)]]),
      NIR = as.numeric(ols_component_forecasts[[paste0("NIR__", method)]]),
      NIE = as.numeric(ols_component_forecasts[[paste0("NIE__", method)]])
    )
    for (mask in 0:15) {
      use_ols <- as.logical(intToBits(mask)[seq_len(4L)])
      names(use_ols) <- c("II", "IE", "NIR", "NIE")
      forecast_parts <- lapply(names(use_ols), function(component) {
        if (use_ols[[component]]) ols_matrix[[component]] else
          as.numeric(var_matrix[[component]])
      })
      names(forecast_parts) <- names(use_ols)
      ppnr <- forecast_parts$II - forecast_parts$IE +
        forecast_parts$NIR - forecast_parts$NIE
      ape <- abs(ppnr - actual_matrix$PPNR) / abs(actual_matrix$PPNR) * 100
      mae <- abs(ppnr - actual_matrix$PPNR)
      model_id <- paste0(
        scenario_set, "__", method, "__",
        paste(ifelse(use_ols, "OLS", "VAR"), collapse = "_")
      )
      mix_score_rows[[length(mix_score_rows) + 1L]] <- data.frame(
        Model_ID = model_id,
        OLS_II_Variant = ii_key,
        Predictor_Path = method,
        II_Method = ifelse(use_ols["II"], "OLS", "VAR"),
        IE_Method = ifelse(use_ols["IE"], "OLS", "VAR"),
        NIR_Method = ifelse(use_ols["NIR"], "OLS", "VAR"),
        NIE_Method = ifelse(use_ols["NIE"], "OLS", "VAR"),
        PPNR_MAPE_pct = mean(ape),
        PPNR_MAE_Billions = mean(mae),
        PPNR_RMSE_Billions = sqrt(mean((ppnr - actual_matrix$PPNR)^2)),
        PPNR_Max_APE_pct = max(ape),
        PPNR_Within_25pct_Count = sum(ape <= 25),
        PPNR_Within_25pct_Share_pct = mean(ape <= 25) * 100,
        stringsAsFactors = FALSE
      )
      mix_forecast_rows[[length(mix_forecast_rows) + 1L]] <- data.frame(
        Model_ID = model_id,
        Quarter = expected_test_quarters,
        Horizon = seq_len(forecast_horizon),
        Actual_PPNR_Billions = actual_matrix$PPNR,
        Forecast_II_Billions = forecast_parts$II,
        Forecast_IE_Billions = forecast_parts$IE,
        Forecast_NIR_Billions = forecast_parts$NIR,
        Forecast_NIE_Billions = forecast_parts$NIE,
        Forecast_PPNR_Billions = ppnr,
        Absolute_Percent_Error_pct = ape,
        stringsAsFactors = FALSE
      )
    }
  }
}
mix_scores <- do.call(rbind, mix_score_rows)
mix_scores <- mix_scores[order(mix_scores$PPNR_MAPE_pct,
                               mix_scores$PPNR_MAE_Billions), ]
mix_scores$Holdout_Rank <- seq_len(nrow(mix_scores))
mix_forecasts <- do.call(rbind, mix_forecast_rows)

# Add the unaltered VAR benchmark and the corresponding all-OLS candidate rows
# are already present as the all-OLS mask in each scenario set.
if (nrow(mix_scores) != length(scenario_sets) * length(methods) * 16L) {
  stop("Not all OLS/VAR component mixes were scored.", call. = FALSE)
}

# 7. Write audit-friendly outputs and a chart that shows actual, OLS paths,
#    the existing VAR path, and the best test-ranked mixture.
write.csv(component_forecasts,
          file.path(output_dir, "component_ols_var_holdout_forecasts.csv"),
          row.names = FALSE)
write.csv(mix_scores,
          file.path(output_dir, "all_ols_var_ppnr_component_mixes.csv"),
          row.names = FALSE)
write.csv(mix_forecasts,
          file.path(output_dir, "all_ols_var_ppnr_mix_forecasts_by_quarter.csv"),
          row.names = FALSE)

best_mix_id <- mix_scores$Model_ID[1L]
best_mix <- mix_forecasts[mix_forecasts$Model_ID == best_mix_id, , drop = FALSE]
vif5_scores <- mix_scores[
  mix_scores$OLS_II_Variant == "II__VIF5_Alternative__AR1", , drop = FALSE
]
best_vif5_score <- vif5_scores[which.min(vif5_scores$PPNR_MAPE_pct), , drop = FALSE]
best_vif5_id <- best_vif5_score$Model_ID[1L]
best_vif5_mix <- mix_forecasts[
  mix_forecasts$Model_ID == best_vif5_id, , drop = FALSE
]
var_ppnr_ape <- abs(var_matrix$PPNR - actual_matrix$PPNR) /
  abs(actual_matrix$PPNR) * 100
if (abs(mean(var_ppnr_ape) - 40.8272802021672) > 0.01) {
  stop("VAR benchmark did not reproduce the saved 40.83% PPNR MAPE.",
       call. = FALSE)
}

ols_plot_variant <- "Conditional_Champion"
plot_rows <- list()
for (component in c("II", "IE", "NIR", "NIE")) {
  plot_rows[[length(plot_rows) + 1L]] <- data.frame(
    Component = component, Quarter = expected_test_quarters,
    Model = "Actual", Value = actual_matrix[[component]]
  )
  plot_rows[[length(plot_rows) + 1L]] <- data.frame(
    Component = component, Quarter = expected_test_quarters,
    Model = "VAR", Value = var_matrix[[component]]
  )
}
plot_rows[[length(plot_rows) + 1L]] <- data.frame(
  Component = "PPNR", Quarter = expected_test_quarters,
  Model = "Actual", Value = actual_matrix$PPNR
)
plot_rows[[length(plot_rows) + 1L]] <- data.frame(
  Component = "PPNR", Quarter = expected_test_quarters,
  Model = "VAR", Value = var_matrix$PPNR
)
for (method in methods) {
  for (component in c("II", "IE", "NIR", "NIE")) {
    value <- if (component == "II") {
      as.numeric(ii_forecasts[[paste("II", ols_plot_variant, method, sep = "__")]])
    } else {
      as.numeric(ols_component_forecasts[[paste0(component, "__", method)]])
    }
    plot_rows[[length(plot_rows) + 1L]] <- data.frame(
      Component = component, Quarter = expected_test_quarters,
      Model = paste0("OLS (", method, ")"), Value = value
    )
  }
  all_ols_id <- paste0(scenario_sets[1L], "__", method,
                       "__OLS_OLS_OLS_OLS")
  all_ols <- mix_forecasts[mix_forecasts$Model_ID == all_ols_id, , drop = FALSE]
  plot_rows[[length(plot_rows) + 1L]] <- data.frame(
    Component = "PPNR", Quarter = expected_test_quarters,
    Model = paste0("All OLS (", method, ")"),
    Value = all_ols$Forecast_PPNR_Billions
  )
}
best_hybrid_components <- data.frame(
  Component = c("II", "IE", "NIR", "NIE", "PPNR"),
  Value = c(best_mix$Forecast_II_Billions[1L],
            best_mix$Forecast_IE_Billions[1L],
            best_mix$Forecast_NIR_Billions[1L],
            best_mix$Forecast_NIE_Billions[1L],
            best_mix$Forecast_PPNR_Billions[1L])
)
for (component in c("II", "IE", "NIR", "NIE", "PPNR")) {
  values <- switch(component,
    II = best_mix$Forecast_II_Billions,
    IE = best_mix$Forecast_IE_Billions,
    NIR = best_mix$Forecast_NIR_Billions,
    NIE = best_mix$Forecast_NIE_Billions,
    PPNR = best_mix$Forecast_PPNR_Billions
  )
  plot_rows[[length(plot_rows) + 1L]] <- data.frame(
    Component = component, Quarter = expected_test_quarters,
    Model = "Lowest holdout MAPE mix (exploratory)", Value = values
  )
  vif5_values <- switch(component,
    II = best_vif5_mix$Forecast_II_Billions,
    IE = best_vif5_mix$Forecast_IE_Billions,
    NIR = best_vif5_mix$Forecast_NIR_Billions,
    NIE = best_vif5_mix$Forecast_NIE_Billions,
    PPNR = best_vif5_mix$Forecast_PPNR_Billions
  )
  plot_rows[[length(plot_rows) + 1L]] <- data.frame(
    Component = component, Quarter = expected_test_quarters,
    Model = "Best mix (II VIF <= 5)", Value = vif5_values
  )
}
plot_data <- do.call(rbind, plot_rows)
plot_data$Quarter <- factor(plot_data$Quarter, levels = expected_test_quarters)
plot_data$Component <- factor(plot_data$Component,
                              levels = c("II", "IE", "NIR", "NIE", "PPNR"))
plot_data$Model <- factor(plot_data$Model, levels = c(
  "Actual", "VAR", "OLS (AR1)", "OLS (LastValue)",
  "All OLS (AR1)", "All OLS (LastValue)",
  "Lowest holdout MAPE mix (exploratory)", "Best mix (II VIF <= 5)"
))

chart <- ggplot2::ggplot(
  plot_data,
  ggplot2::aes(x = Quarter, y = Value, colour = Model, group = Model,
               linetype = Model)
) +
  ggplot2::geom_line(linewidth = 0.85, na.rm = TRUE) +
  ggplot2::geom_point(size = 1.8, na.rm = TRUE) +
  ggplot2::facet_wrap(~Component, scales = "free_y", ncol = 2) +
  ggplot2::scale_colour_manual(values = c(
    "Actual" = "#202124", "VAR" = "#C7651A", "OLS (AR1)" = "#275AA5",
    "OLS (LastValue)" = "#2A7F62", "All OLS (AR1)" = "#6986B8",
    "All OLS (LastValue)" = "#77A897",
    "Lowest holdout MAPE mix (exploratory)" = "#8B4FA3",
    "Best mix (II VIF <= 5)" = "#B23A48"
  )) +
  ggplot2::scale_linetype_manual(values = c(
    "Actual" = "solid", "VAR" = "dashed", "OLS (AR1)" = "solid",
    "OLS (LastValue)" = "dotted", "All OLS (AR1)" = "longdash",
    "All OLS (LastValue)" = "dotdash",
    "Lowest holdout MAPE mix (exploratory)" = "twodash",
    "Best mix (II VIF <= 5)" = "dashed"
  )) +
  ggplot2::labs(
    title = "Morgan Stanley PPNR: OLS, VAR, and component mixes",
    subtitle = paste0(
      "Holdout: 2024 Q3–2026 Q3; OLS inputs projected from 2024 Q2 using AR(1) or last value. ",
      "Best test-ranked mix: ", best_mix_id, " (MAPE ",
      sprintf("%.1f%%", mix_scores$PPNR_MAPE_pct[1L]), "); best with II VIF <= 5: ",
      best_vif5_id, " (MAPE ", sprintf("%.1f%%", best_vif5_score$PPNR_MAPE_pct), ")"
    ),
    x = "Quarter", y = "USD billions", colour = NULL, linetype = NULL,
    caption = paste0(
      "Forecasts use training information through 2024 Q2 only; OLS own-lags are recursive. ",
      "The test-ranked hybrid uses the same nine holdout quarters for ranking and scoring, so it is exploratory, not an untouched test result."
    )
  ) +
  ggplot2::theme_minimal(base_size = 11) +
  ggplot2::theme(
    legend.position = "bottom",
    axis.text.x = ggplot2::element_text(angle = 45, hjust = 1),
    panel.grid.minor = ggplot2::element_blank(),
    plot.caption = ggplot2::element_text(hjust = 0)
  )

ggplot2::ggsave(
  file.path(output_dir, "ppnr_ols_var_hybrid_holdout.png"), chart,
  width = 13, height = 10, dpi = 220
)

# A compact comparison table contains both the best heldout-ranked mix and the
# all-VAR/all-OLS baselines for each model set/path, without hiding the ranking.
summary_rows <- list()
for (id in c("Conditional_Champion__AR1__OLS_OLS_OLS_OLS",
             "Conditional_Champion__LastValue__OLS_OLS_OLS_OLS",
             "VIF5_Alternative__AR1__OLS_OLS_OLS_OLS",
             "VIF5_Alternative__LastValue__OLS_OLS_OLS_OLS",
             "OriginOnly__AR1__OLS_OLS_OLS_OLS",
             "OriginOnly__LastValue__OLS_OLS_OLS_OLS")) {
  summary_rows[[length(summary_rows) + 1L]] <- mix_scores[
    mix_scores$Model_ID == id, , drop = FALSE
  ]
}
summary_rows[[length(summary_rows) + 1L]] <- mix_scores[
  mix_scores$II_Method == "VAR" & mix_scores$IE_Method == "VAR" &
    mix_scores$NIR_Method == "VAR" & mix_scores$NIE_Method == "VAR", , drop = FALSE
][1L, , drop = FALSE]
summary_rows[[length(summary_rows) + 1L]] <- mix_scores[1L, , drop = FALSE]
summary_rows[[length(summary_rows) + 1L]] <- best_vif5_score
summary_table <- unique(do.call(rbind, summary_rows))
summary_table <- summary_table[order(summary_table$PPNR_MAPE_pct), ]
write.csv(summary_table,
          file.path(output_dir, "key_ppnr_comparisons.csv"), row.names = FALSE)

component_model_summary <- aggregate(
  APE_pct ~ Component + Model + Path_Method,
  data = component_forecasts,
  FUN = mean
)
names(component_model_summary)[names(component_model_summary) == "APE_pct"] <-
  "Holdout_MAPE_pct"
write.csv(component_model_summary,
          file.path(output_dir, "component_model_holdout_mape.csv"),
          row.names = FALSE)

best_mix_export <- best_mix
best_mix_export$Holdout_Rank <- 1L
write.csv(best_mix_export,
          file.path(output_dir, "lowest_holdout_mape_mix_by_quarter.csv"),
          row.names = FALSE)

writeLines(c(
  "# OLS, VAR, and mixed-component PPNR holdout comparison",
  "",
  "Test period: 2024 Q3–2026 Q3 (one nine-quarter origin at 2024 Q2). The earlier holdout script ran the selected VAR systems only; it did not fit or forecast OLS.",
  "",
  "For OLS, future same-quarter macro and balance-sheet predictors are unknown at the 2024 Q2 origin. This run forecasts each selected OLS input path using either an AR(1) fitted to the last 32 training observations or a last-value path. OLS outcome lags are forecast recursively. The existing II origin-only models retain their approved lagged-input timing: the latest known source values are used at horizon 1 and projected paths thereafter.",
  "",
  "The VAR forecasts are unchanged from the previously saved test run. No test-period predictor or outcome is used to generate OLS forecasts. Test outcomes are used only after forecasting for evaluation.",
  "",
  "All 16 component-level choices (OLS or VAR for each of II, IE, NIR, and NIE) were scored for three II model sets and two predictor-path methods. The lowest-MAPE mixture is selected on these same nine holdout outcomes. It is an exploratory winner and must not be reported as an independent validated forecast. Once model/path selection uses this holdout, it is no longer untouched for further claims.",
  "",
  "The OLS component models for IE, NIR, and NIE were selected in prior training searches that used realized future predictors within their rolling validation. Their saved training MAPE scores therefore do not represent ex-ante accuracy. This run addresses test-time information availability by projecting predictors, but does not retroactively remove that training-selection optimism.",
  "",
  paste0("Saved VAR-only PPNR MAPE reproduced: ", sprintf("%.3f%%", mean(var_ppnr_ape)), "."),
  paste0("Lowest holdout-ranked mixture: ", best_mix_id, "; PPNR MAPE ",
         sprintf("%.3f%%", mix_scores$PPNR_MAPE_pct[1L]), "; MAE $",
         sprintf("%.3fbn", mix_scores$PPNR_MAE_Billions[1L]), "; quarters within 25%: ",
         mix_scores$PPNR_Within_25pct_Count[1L], "/9."),
  paste0("Best mixture with an II OLS candidate whose training rolling VIF is at most 5: ",
         best_vif5_id, "; PPNR MAPE ", sprintf("%.3f%%", best_vif5_score$PPNR_MAPE_pct),
         "; MAE $", sprintf("%.3fbn", best_vif5_score$PPNR_MAE_Billions),
         "; quarters within 25%: ", best_vif5_score$PPNR_Within_25pct_Count, "/9."),
  paste0("The unconstrained II training winner is ", ii_specs$Conditional_Champion$source,
         " (W32 rolling MAPE ", sprintf("%.3f%%", ii_specs$Conditional_Champion$training_mape),
         "; max rolling VIF ", sprintf("%.1f", ii_specs$Conditional_Champion$max_vif),
         "). The lower-VIF alternative is ", ii_specs$VIF5_Alternative$source,
         " (W32 rolling MAPE ", sprintf("%.3f%%", ii_specs$VIF5_Alternative$training_mape),
         "; max rolling VIF ", sprintf("%.2f", ii_specs$VIF5_Alternative$max_vif), ")."),
  "",
  "Files: component_ols_var_holdout_forecasts.csv; component_model_holdout_mape.csv; all_ols_var_ppnr_component_mixes.csv; all_ols_var_ppnr_mix_forecasts_by_quarter.csv; key_ppnr_comparisons.csv; lowest_holdout_mape_mix_by_quarter.csv; ppnr_ols_var_hybrid_holdout.png."
), file.path(output_dir, "README.md"))

cat("Saved OLS component forecasts, all component mixes, metrics, README, and chart to ",
    output_dir, "\n", sep = "")
cat("Lowest holdout-ranked PPNR mix: ", best_mix_id,
    " | MAPE = ", sprintf("%.3f%%", mix_scores$PPNR_MAPE_pct[1L]),
    " | MAE = $", sprintf("%.3fbn", mix_scores$PPNR_MAE_Billions[1L]),
    " | within 25% = ", mix_scores$PPNR_Within_25pct_Count[1L], "/9\n", sep = "")
print(utils::head(mix_scores[, c(
  "Holdout_Rank", "Model_ID", "PPNR_MAPE_pct", "PPNR_MAE_Billions",
  "PPNR_RMSE_Billions", "PPNR_Within_25pct_Count"
)], 10L), row.names = FALSE)
