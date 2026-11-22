# Forecast one nine-quarter PPNR holdout from the training-selected VAR pairs.
# The two selected VAR systems are fitted only through 2024 Q2, then forecast
# recursively for nine quarters. Holdout Y-9C outcomes are read only after the
# forecasts have been created, for evaluation and plotting.

required_packages <- c("readr", "vars", "ggplot2")
missing_packages <- required_packages[
  !vapply(required_packages, requireNamespace, logical(1), quietly = TRUE)
]
if (length(missing_packages)) {
  stop("Missing required package(s): ", paste(missing_packages, collapse = ", "),
       call. = FALSE)
}

train_file <- file.path("data_splits", "train_y9c_outcomes_2009Q1_2024Q2.csv")
test_file <- file.path("data_splits", "test_y9c_outcomes_2024Q3_2026Q3.csv")
macro_file <- "2025-Table_1A_Historic_Domestic.csv"
selection_file <- file.path(
  "results", "var_window_sensitivity_training_20261116",
  "selected_pair_models_by_window.csv"
)
interest_spec_file <- file.path(
  "results", "var_stationary_training_20261116", "candidate_specifications.csv"
)
noninterest_spec_file <- file.path(
  "results", "var_noninterest_training_20261116", "candidate_specifications.csv"
)
output_dir <- file.path("results", "ppnr_holdout_var_composite_20261120")
window_size <- 32L
forecast_horizon <- 9L
training_end <- "2024 Q2"

input_files <- c(train_file, macro_file, selection_file,
                 interest_spec_file, noninterest_spec_file)
if (any(!file.exists(input_files))) {
  stop("Missing required training/model input(s): ",
       paste(input_files[!file.exists(input_files)], collapse = ", "),
       call. = FALSE)
}
if (!dir.exists("data_splits") || !file.exists("data_splits/SPLIT_SPEC.md")) {
  stop("Run this script from the Morgan Stanley project root.", call. = FALSE)
}
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

quarter_from_date <- function(x) {
  date <- as.Date(x)
  paste0(format(date, "%Y"), " Q", ((as.integer(format(date, "%m")) - 1L) %/% 3L) + 1L)
}

quarter_index <- function(x) {
  parts <- regmatches(trimws(as.character(x)),
                      regexec("^([0-9]{4}) Q([1-4])$",
                              trimws(as.character(x))))
  if (any(lengths(parts) != 3L)) {
    stop("Unexpected quarter label in a model input.", call. = FALSE)
  }
  year <- as.integer(vapply(parts, `[[`, character(1), 2L))
  quarter <- as.integer(vapply(parts, `[[`, character(1), 3L))
  year * 4L + quarter
}

outcome_columns <- c(
  "Total interest income", "Total interest expense",
  "Total noninterest income", "Total noninterest expense", "PPNR"
)
train_raw <- readr::read_csv(train_file, show_col_types = FALSE)
if (!all(c("Date", outcome_columns) %in% names(train_raw))) {
  stop("Training outcomes are missing required Y-9C fields.", call. = FALSE)
}

training <- data.frame(
  Quarter = quarter_from_date(train_raw$Date),
  II = as.numeric(train_raw[["Total interest income"]]) / 1e6,
  IE = as.numeric(train_raw[["Total interest expense"]]) / 1e6,
  NIR = as.numeric(train_raw[["Total noninterest income"]]) / 1e6,
  NIE = as.numeric(train_raw[["Total noninterest expense"]]) / 1e6,
  PPNR_Reported = as.numeric(train_raw[["PPNR"]]) / 1e6,
  stringsAsFactors = FALSE
)
training$PPNR <- training$II - training$IE + training$NIR - training$NIE
if (nrow(training) != 62L || training$Quarter[1L] != "2009 Q1" ||
    tail(training$Quarter, 1L) != training_end ||
    anyDuplicated(training$Quarter) ||
    any(diff(quarter_index(training$Quarter)) != 1L)) {
  stop("Training Y-9C data do not match the approved 62-quarter span.",
       call. = FALSE)
}
if (max(abs(training$PPNR - training$PPNR_Reported)) > 1e-8) {
  stop("Training PPNR does not reconcile to its four components.", call. = FALSE)
}

# Use only Actual macro observations aligned to the training period.
macro_raw <- readr::read_csv(macro_file, show_col_types = FALSE)
macro_actual <- macro_raw[
  macro_raw[["Scenario Name"]] == "Actual" & macro_raw$Date <= training_end,
  , drop = FALSE
]
macro <- data.frame(
  Quarter = trimws(as.character(macro_actual$Date)),
  Rate_3M = as.numeric(macro_actual[["3-month Treasury rate"]]),
  Rate_10Y = as.numeric(macro_actual[["10-year Treasury yield"]]),
  BBB_Yield = as.numeric(macro_actual[["BBB corporate yield"]]),
  stringsAsFactors = FALSE
)
macro <- macro[match(training$Quarter, macro$Quarter), , drop = FALSE]
rownames(macro) <- NULL
if (anyNA(macro$Quarter) || any(macro$Quarter != training$Quarter) ||
    any(!is.finite(as.matrix(macro[, -1L, drop = FALSE])))) {
  stop("Historical Actual macro data do not cover the full training period.",
       call. = FALSE)
}

analysis_data <- cbind(training, macro[, c("Rate_3M", "Rate_10Y", "BBB_Yield")])
analysis_data$Term_Spread <- analysis_data$Rate_10Y - analysis_data$Rate_3M
analysis_data$BBB_Spread <- analysis_data$BBB_Yield - analysis_data$Rate_10Y
analysis_data$d_II <- c(NA_real_, diff(analysis_data$II))
analysis_data$ddlog_IE <- c(NA_real_, NA_real_,
                            diff(log(analysis_data$IE), differences = 2L))
analysis_data$d_NIR <- c(NA_real_, diff(analysis_data$NIR))
analysis_data$g_NIE <- c(NA_real_, diff(log(analysis_data$NIE)))
analysis_data$d_Term_Spread <- c(NA_real_, diff(analysis_data$Term_Spread))
analysis_data$d_BBB_Spread <- c(NA_real_, diff(analysis_data$BBB_Spread))
analysis_data$d_Rate_10Y <- c(NA_real_, diff(analysis_data$Rate_10Y))

# Freeze the model IDs chosen using training-only rolling results.
selected <- readr::read_csv(selection_file, show_col_types = FALSE)
selected_w32 <- selected[selected$Window == window_size, , drop = FALSE]
if (nrow(selected_w32) != 2L ||
    !setequal(selected_w32$Pair, c("Interest", "Noninterest"))) {
  stop("Expected one training-selected W32 model for each component pair.",
       call. = FALSE)
}
selected_interest_id <- selected_w32$Model_ID[selected_w32$Pair == "Interest"]
selected_noninterest_id <- selected_w32$Model_ID[
  selected_w32$Pair == "Noninterest"
]

interest_specs <- readr::read_csv(interest_spec_file, show_col_types = FALSE)
noninterest_specs <- readr::read_csv(noninterest_spec_file, show_col_types = FALSE)
interest_spec <- interest_specs[
  interest_specs$Model_ID == selected_interest_id, , drop = FALSE
]
noninterest_spec <- noninterest_specs[
  noninterest_specs$Model_ID == selected_noninterest_id, , drop = FALSE
]
if (nrow(interest_spec) != 1L || nrow(noninterest_spec) != 1L) {
  stop("Could not uniquely recover the two selected VAR specifications.",
       call. = FALSE)
}

parse_terms <- function(x) {
  x <- as.character(x)
  if (is.na(x) || !nzchar(x) || x == "None") return(character(0))
  trimws(strsplit(x, "\\+", perl = TRUE)[[1L]])
}

fit_selected_pair <- function(pair, spec, predictors, endog_columns,
                              transform_info) {
  origin <- nrow(analysis_data)
  training_rows <- seq.int(origin - window_size + 1L, origin)
  model_data <- as.data.frame(
    analysis_data[training_rows, endog_columns, drop = FALSE]
  )
  if (any(!is.finite(as.matrix(model_data)))) {
    stop(pair, " VAR training window has non-finite observations.",
         call. = FALSE)
  }

  model <- vars::VAR(model_data, p = as.integer(spec$P), type = "const")
  prediction <- stats::predict(model, n.ahead = forecast_horizon)
  max_root <- max(Mod(vars::roots(model)))

  transformed_forecasts <- vapply(endog_columns, function(variable) {
    as.numeric(prediction$fcst[[variable]][, 1L])
  }, numeric(forecast_horizon))
  colnames(transformed_forecasts) <- endog_columns

  forecast_component <- function(variable_id, values) {
    info <- transform_info[[variable_id]]
    level <- analysis_data[[info$raw]][origin]
    if (info$transform == "Difference") {
      return(level + cumsum(values))
    }
    if (info$transform == "LogDifference") {
      return(exp(log(level) + cumsum(values)))
    }
    if (info$transform == "SecondLogDifference") {
      prior_level <- analysis_data[[info$raw]][origin - 1L]
      prior_growth <- log(level) - log(prior_level)
      forecast_growth <- prior_growth + cumsum(values)
      return(exp(log(level) + cumsum(forecast_growth)))
    }
    stop("Unsupported forecast transformation: ", info$transform,
         call. = FALSE)
  }

  a_values <- transformed_forecasts[, predictors[["a_column"]]]
  b_values <- transformed_forecasts[, predictors[["b_column"]]]
  a_forecast <- forecast_component(predictors[["a_id"]], a_values)
  b_forecast <- forecast_component(predictors[["b_id"]], b_values)

  list(
    forecast_a = a_forecast,
    forecast_b = b_forecast,
    max_root = max_root,
    stable = is.finite(max_root) && max_root < 1,
    model = model
  )
}

interest_transform_info <- list(
  II_D = list(raw = "II", transform = "Difference"),
  IE_G2 = list(raw = "IE", transform = "SecondLogDifference")
)
noninterest_transform_info <- list(
  NIR_D = list(raw = "NIR", transform = "Difference"),
  NIE_G = list(raw = "NIE", transform = "LogDifference")
)

interest_predictors <- list(
  a_id = interest_spec$II_Transform,
  b_id = interest_spec$IE_Transform,
  a_column = "d_II",
  b_column = "ddlog_IE"
)
interest_macro <- parse_terms(interest_spec$Macro_Variables)
interest_endog <- c(interest_predictors$a_column,
                    interest_predictors$b_column, interest_macro)
if (!identical(interest_macro, c("d_Term_Spread", "d_BBB_Spread")) ||
    !identical(as.integer(interest_spec$P), 2L)) {
  stop("The W32 Interest model specification differs from the reviewed model.",
       call. = FALSE)
}

noninterest_predictors <- list(
  a_id = noninterest_spec$NIR_Transform,
  b_id = noninterest_spec$NIE_Transform,
  a_column = "d_NIR",
  b_column = "g_NIE"
)
noninterest_macro <- parse_terms(noninterest_spec$Macro_Variables)
noninterest_endog <- c(noninterest_predictors$a_column,
                       noninterest_predictors$b_column, noninterest_macro)
if (!identical(noninterest_macro, "d_Rate_10Y") ||
    !identical(as.integer(noninterest_spec$P), 3L)) {
  stop("The W32 Noninterest model specification differs from the reviewed model.",
       call. = FALSE)
}

# Fit the selected systems on the final 32 training quarters and forecast ahead.
interest_fit <- fit_selected_pair(
  "Interest", interest_spec, interest_predictors, interest_endog,
  interest_transform_info
)
noninterest_fit <- fit_selected_pair(
  "Noninterest", noninterest_spec, noninterest_predictors, noninterest_endog,
  noninterest_transform_info
)

forecast_quarters <- paste0(
  rep(2024L:2026L, times = c(2L, 4L, 3L)),
  " Q", c(3L, 4L, 1L, 2L, 3L, 4L, 1L, 2L, 3L)
)
forecast <- data.frame(
  Quarter = forecast_quarters,
  Forecast_II_Billions = interest_fit$forecast_a,
  Forecast_IE_Billions = interest_fit$forecast_b,
  Forecast_NIR_Billions = noninterest_fit$forecast_a,
  Forecast_NIE_Billions = noninterest_fit$forecast_b,
  stringsAsFactors = FALSE
)
forecast$Forecast_NII_Billions <- forecast$Forecast_II_Billions -
  forecast$Forecast_IE_Billions
forecast$Forecast_PPNR_Billions <- forecast$Forecast_NII_Billions +
  forecast$Forecast_NIR_Billions - forecast$Forecast_NIE_Billions
if (nrow(forecast) != forecast_horizon ||
    forecast$Quarter[1L] != "2024 Q3" || tail(forecast$Quarter, 1L) != "2026 Q3" ||
    any(!is.finite(as.matrix(forecast[, -1L, drop = FALSE])))) {
  stop("The final PPNR forecast is not complete for all nine quarters.",
       call. = FALSE)
}

# The holdout outcomes are opened only after model fitting and forecasting.
test_raw <- readr::read_csv(test_file, show_col_types = FALSE)
if (!all(c("Date", outcome_columns) %in% names(test_raw))) {
  stop("Holdout file is missing required Y-9C outcomes.", call. = FALSE)
}
actual <- data.frame(
  Quarter = quarter_from_date(test_raw$Date),
  Actual_II_Billions = as.numeric(test_raw[["Total interest income"]]) / 1e6,
  Actual_IE_Billions = as.numeric(test_raw[["Total interest expense"]]) / 1e6,
  Actual_NIR_Billions = as.numeric(test_raw[["Total noninterest income"]]) / 1e6,
  Actual_NIE_Billions = as.numeric(test_raw[["Total noninterest expense"]]) / 1e6,
  Actual_PPNR_Reported_Billions = as.numeric(test_raw[["PPNR"]]) / 1e6,
  stringsAsFactors = FALSE
)
actual$Actual_NII_Billions <- actual$Actual_II_Billions - actual$Actual_IE_Billions
actual$Actual_PPNR_Billions <- actual$Actual_NII_Billions +
  actual$Actual_NIR_Billions - actual$Actual_NIE_Billions
if (nrow(actual) != forecast_horizon || actual$Quarter[1L] != "2024 Q3" ||
    tail(actual$Quarter, 1L) != "2026 Q3" ||
    !identical(actual$Quarter, forecast$Quarter)) {
  stop("Holdout outcomes do not align one-to-one with the nine forecast quarters.",
       call. = FALSE)
}
if (max(abs(actual$Actual_PPNR_Billions -
            actual$Actual_PPNR_Reported_Billions)) > 1e-8) {
  stop("Holdout PPNR does not reconcile to the four actual Y-9C components.",
       call. = FALSE)
}

forecast <- cbind(actual, forecast[, -1L, drop = FALSE])
forecast$Error_PPNR_Billions <- forecast$Forecast_PPNR_Billions -
  forecast$Actual_PPNR_Billions
forecast$Absolute_Percent_Error <- abs(forecast$Error_PPNR_Billions) /
  abs(forecast$Actual_PPNR_Billions) * 100
forecast$Absolute_Error_Billions <- abs(forecast$Error_PPNR_Billions)
forecast$Within_25pct_Error <- forecast$Absolute_Percent_Error <= 25

ppnr_mape <- mean(forecast$Absolute_Percent_Error)
summary <- data.frame(
  Holdout_Start = forecast$Quarter[1L],
  Holdout_End = tail(forecast$Quarter, 1L),
  Forecast_Quarters = nrow(forecast),
  Window_Quarters = window_size,
  Interest_Model_ID = selected_interest_id,
  Interest_Pair_Joint_MASE_Training = selected_w32$Pair_Joint_MASE[
    selected_w32$Pair == "Interest"
  ],
  Interest_Final_Fit_Max_Root = interest_fit$max_root,
  Interest_Final_Fit_Stable = interest_fit$stable,
  Noninterest_Model_ID = selected_noninterest_id,
  Noninterest_Pair_Joint_MASE_Training = selected_w32$Pair_Joint_MASE[
    selected_w32$Pair == "Noninterest"
  ],
  Noninterest_Final_Fit_Max_Root = noninterest_fit$max_root,
  Noninterest_Final_Fit_Stable = noninterest_fit$stable,
  PPNR_MAPE_pct = ppnr_mape,
  PPNR_MAE_Billions = mean(forecast$Absolute_Error_Billions),
  PPNR_RMSE_Billions = sqrt(mean(forecast$Error_PPNR_Billions^2)),
  Quarters_Within_25pct = sum(forecast$Within_25pct_Error),
  Share_Quarters_Within_25pct = mean(forecast$Within_25pct_Error),
  Meets_25pct_MAPE_Target = ppnr_mape <= 25,
  stringsAsFactors = FALSE
)

# Save forecasts, evaluation, model record, and the single requested figure.
readr::write_csv(
  forecast,
  file.path(output_dir, "ppnr_9q_holdout_component_and_total_forecasts.csv")
)
readr::write_csv(summary, file.path(output_dir, "ppnr_9q_holdout_summary.csv"))

plot_data <- rbind(
  data.frame(Quarter = forecast$Quarter, Series = "Actual PPNR",
             Value_Billions = forecast$Actual_PPNR_Billions,
             APE = NA_real_, stringsAsFactors = FALSE),
  data.frame(Quarter = forecast$Quarter, Series = "VAR composite forecast",
             Value_Billions = forecast$Forecast_PPNR_Billions,
             APE = forecast$Absolute_Percent_Error, stringsAsFactors = FALSE)
)
plot_data$Quarter_Index <- quarter_index(plot_data$Quarter)
plot_data <- plot_data[order(plot_data$Series, plot_data$Quarter_Index), ]
quarter_labels <- unique(forecast$Quarter)
label_positions <- quarter_index(quarter_labels)

chart <- ggplot2::ggplot(
  plot_data,
  ggplot2::aes(x = Quarter_Index, y = Value_Billions,
               color = Series, linetype = Series, group = Series)
) +
  ggplot2::geom_line(linewidth = 1.15) +
  ggplot2::geom_point(size = 2.8) +
  ggplot2::geom_text(
    data = plot_data[plot_data$Series == "VAR composite forecast", ],
    ggplot2::aes(label = sprintf("%.0f%%", APE)),
    color = "#B35516", size = 3.1, vjust = -1.05, show.legend = FALSE
  ) +
  ggplot2::scale_x_continuous(breaks = label_positions,
                              labels = quarter_labels) +
  ggplot2::scale_color_manual(
    values = c("Actual PPNR" = "#243B53",
               "VAR composite forecast" = "#D97721"),
    name = NULL
  ) +
  ggplot2::scale_linetype_manual(
    values = c("Actual PPNR" = "solid",
               "VAR composite forecast" = "dashed"),
    name = NULL
  ) +
  ggplot2::labs(
    title = "Morgan Stanley PPNR: nine-quarter holdout forecast",
    subtitle = sprintf(
      "W32 recursive VAR composite | Holdout PPNR MAPE: %.1f%% | %d/9 quarters within 25%% error",
      ppnr_mape, sum(forecast$Within_25pct_Error)
    ),
    x = NULL,
    y = "PPNR (USD billions)",
    caption = paste(
      "Forecasts are based only on data through 2024 Q2; holdout outcomes were used only for evaluation.",
      "Labels show absolute percentage error by quarter.",
      "Composite combines two separately forecast VAR pairs; each pair forecasts its own macro path.",
      sep = "\n"
    )
  ) +
  ggplot2::theme_minimal(base_size = 12) +
  ggplot2::theme(
    legend.position = "top",
    plot.title = ggplot2::element_text(face = "bold", size = 15),
    axis.text.x = ggplot2::element_text(angle = 45, hjust = 1),
    plot.caption = ggplot2::element_text(hjust = 0, size = 9)
  )

ggplot2::ggsave(
  filename = file.path(output_dir, "ppnr_9q_holdout_actual_vs_forecast.png"),
  plot = chart, width = 11.5, height = 7.2, dpi = 180, bg = "white"
)

manifest <- data.frame(
  Pair = c("Interest", "Noninterest"),
  Model_ID = c(selected_interest_id, selected_noninterest_id),
  Endogenous_Variables = c(
    paste(interest_endog, collapse = " + "),
    paste(noninterest_endog, collapse = " + ")
  ),
  VAR_Lag_Order = c(as.integer(interest_spec$P),
                    as.integer(noninterest_spec$P)),
  Training_Window = window_size,
  Training_Origin = training_end,
  Final_Fit_Max_Root = c(interest_fit$max_root,
                         noninterest_fit$max_root),
  Final_Fit_Stable = c(interest_fit$stable,
                       noninterest_fit$stable),
  Training_Selection_Rule = c(
    selected_w32$Selection_Rule[selected_w32$Pair == "Interest"],
    selected_w32$Selection_Rule[selected_w32$Pair == "Noninterest"]
  ),
  stringsAsFactors = FALSE
)
readr::write_csv(manifest, file.path(output_dir, "selected_model_manifest.csv"))

writeLines(c(
  "# Nine-quarter holdout PPNR forecast",
  "",
  "This output forecasts 2024 Q3–2026 Q3 using two W32 VAR models selected from the training-only rolling evaluation.",
  "Both VARs are re-estimated on the last 32 training quarters ending 2024 Q2. The holdout outcomes are read only after the forecasts are produced, to score and graph them.",
  "The interest pair forecasts II and IE with a VAR(2) containing changes in the term spread and BBB spread. The non-interest pair forecasts NIR and NIE with a VAR(3) containing the 10-year yield change.",
  "The final PPNR forecast is assembled using II - IE + NIR - NIE. This is a component-wise VAR composite, not one jointly estimated four-component VAR; the two pairs forecast their macro paths separately.",
  "The macro Actual input ends at 2024 Q4. No missing test-period macro observations were searched for or filled; the selected VARs forecast their included macro variables recursively.",
  "The full component and PPNR forecasts, holdout comparisons, and percentage errors are in ppnr_9q_holdout_component_and_total_forecasts.csv. Overall holdout metrics are in ppnr_9q_holdout_summary.csv.",
  "The chart is ppnr_9q_holdout_actual_vs_forecast.png. The chart labels show absolute percentage error for each holdout quarter.",
  "A model selected from training remains fixed for this single holdout; no holdout-based model selection or refitting was performed."
), file.path(output_dir, "README.md"))

cat(sprintf(
  "Saved 9-quarter holdout forecast and chart. PPNR MAPE = %.2f%%; %d/9 quarters within 25%%.\n",
  ppnr_mape, sum(forecast$Within_25pct_Error)
))
cat(sprintf("Final fit root moduli: Interest %.4f; Noninterest %.4f.\n",
            interest_fit$max_root, noninterest_fit$max_root))
