# Combine the top-ranked training VAR for each PPNR component.
# This is a component-wise composite, not one jointly estimated four-variable VAR.

project_root <- normalizePath(getwd(), mustWork = TRUE)
interest_file <- file.path(
  project_root,
  "results", "var_stationary_training_20261116", "all_origin_forecasts.csv"
)
noninterest_file <- file.path(
  project_root,
  "results", "var_noninterest_training_20261116", "all_origin_forecasts.csv"
)

if (!file.exists(interest_file) || !file.exists(noninterest_file)) {
  stop(
    "Set the working directory to the Morgan-Stanley-Macroeconomics-Project folder.",
    call. = FALSE
  )
}

output_dir <- file.path(
  project_root, "results", "ppnr_top_component_vars_training_20261120"
)
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

# These are the rank-1 VARs from the component-level training MAPE lists.
selected_models <- c(
  II = "II_D__IE_G2__Base__VAR1",
  IE = "II_D__IE_G2__d_Rate_10Y__VAR2",
  NIR = "NIR_D__NIE_D__d_Rate_10Y__VAR3",
  NIE = "NIR_D__NIE_G__d_Rate_10Y__VAR3"
)

read_component_forecast <- function(path, model_id, target, output_name) {
  forecasts <- read.csv(path, stringsAsFactors = FALSE)
  selected <- forecasts[
    forecasts$Model_ID == model_id & forecasts$Target == target,
    c(
      "Origin_Index", "Origin_Quarter", "Horizon",
      "Actual_Billions", "Forecast_Billions"
    ),
    drop = FALSE
  ]

  if (!nrow(selected)) {
    stop(sprintf("No forecasts found for %s (%s).", target, model_id), call. = FALSE)
  }
  keys <- paste(selected$Origin_Index, selected$Horizon, sep = "_")
  if (anyDuplicated(keys)) {
    stop(sprintf("Duplicate origin-horizon rows found for %s.", target), call. = FALSE)
  }

  names(selected)[names(selected) == "Actual_Billions"] <- paste0("Actual_", output_name)
  names(selected)[names(selected) == "Forecast_Billions"] <- paste0("Forecast_", output_name)
  selected
}

components <- list(
  II = read_component_forecast(interest_file, selected_models[["II"]], "II", "II"),
  IE = read_component_forecast(interest_file, selected_models[["IE"]], "IE", "IE"),
  NIR = read_component_forecast(noninterest_file, selected_models[["NIR"]], "NIR", "NIR"),
  NIE = read_component_forecast(noninterest_file, selected_models[["NIE"]], "NIE", "NIE")
)

key_columns <- c("Origin_Index", "Origin_Quarter", "Horizon")
common_keys <- Reduce(
  intersect,
  lapply(components, function(x) do.call(paste, c(x[key_columns], sep = "_")))
)
if (!length(common_keys)) stop("The four forecasts have no common origins.", call. = FALSE)

# Keep only identical origin-horizon pairs before summing the four components.
for (name in names(components)) {
  keys <- do.call(paste, c(components[[name]][key_columns], sep = "_"))
  components[[name]] <- components[[name]][keys %in% common_keys, , drop = FALSE]
}

combined <- Reduce(
  function(x, y) merge(x, y, by = key_columns, all = FALSE, sort = TRUE),
  components
)

# Check the expected 20 rolling origins and 9 forecast horizons.
if (nrow(combined) != 180L || length(unique(combined$Origin_Index)) != 20L ||
    !identical(sort(unique(as.integer(combined$Horizon))), 1:9)) {
  stop("Expected 180 common forecasts (20 origins x 9 horizons).", call. = FALSE)
}

# PPNR = interest income - interest expense + non-interest income - non-interest expense.
combined$Actual_PPNR_Billions <-
  combined$Actual_II - combined$Actual_IE + combined$Actual_NIR - combined$Actual_NIE
combined$Forecast_PPNR_Billions <-
  combined$Forecast_II - combined$Forecast_IE +
  combined$Forecast_NIR - combined$Forecast_NIE
combined$Error_Billions <- combined$Forecast_PPNR_Billions - combined$Actual_PPNR_Billions
combined$Absolute_Percent_Error <-
  abs(combined$Error_Billions) / abs(combined$Actual_PPNR_Billions) * 100

if (any(!is.finite(combined$Absolute_Percent_Error))) {
  stop("A non-finite PPNR percentage error was found.", call. = FALSE)
}

overall_mape <- mean(combined$Absolute_Percent_Error)
under_25_count <- sum(combined$Absolute_Percent_Error < 25)
horizon_summary <- aggregate(
  Absolute_Percent_Error ~ Horizon,
  data = combined,
  FUN = mean
)
names(horizon_summary)[names(horizon_summary) == "Absolute_Percent_Error"] <- "MAPE_pct"
horizon_summary$Forecasts <- as.integer(
  table(factor(combined$Horizon, levels = horizon_summary$Horizon))
)

write.csv(
  combined,
  file.path(output_dir, "ppnr_origin_forecasts.csv"),
  row.names = FALSE
)
write.csv(
  horizon_summary,
  file.path(output_dir, "ppnr_mape_by_horizon.csv"),
  row.names = FALSE
)
write.csv(
  data.frame(
    Origins = length(unique(combined$Origin_Index)),
    Forecasts = nrow(combined),
    Overall_MAPE_pct = overall_mape,
    Forecasts_below_25pct = under_25_count,
    Forecasts_below_25pct_share = under_25_count / nrow(combined)
  ),
  file.path(output_dir, "ppnr_mape_summary.csv"),
  row.names = FALSE
)

if (!requireNamespace("ggplot2", quietly = TRUE)) {
  stop("Package ggplot2 is required to draw this figure.", call. = FALSE)
}

max_y <- max(100, ceiling(max(horizon_summary$MAPE_pct) / 20) * 20)
subtitle <- sprintf(
  "Training rolling backtest | W32 | 20 origins | 9-quarter horizon | pooled MAPE %.1f%%",
  overall_mape
)
caption <- paste(
  "PPNR = II - IE + NIR - NIE. Each point averages the 20 origin-specific errors at that horizon.",
  sprintf("%d of 180 individual forecasts are below 25%%.", under_25_count),
  "The component VARs were ranked on this same training backtest, so this is not held-out test performance.",
  sep = "\n"
)

figure <- ggplot2::ggplot(
  horizon_summary,
  ggplot2::aes(x = as.integer(Horizon), y = MAPE_pct)
) +
  ggplot2::geom_hline(
    yintercept = 25, color = "#9A3F32", linewidth = 1,
    linetype = "dashed"
  ) +
  ggplot2::geom_line(color = "#2456A6", linewidth = 1.3) +
  ggplot2::geom_point(color = "#2456A6", size = 3.3) +
  ggplot2::geom_text(
    ggplot2::aes(label = sprintf("%.1f%%", MAPE_pct)),
    color = "#243B53", nudge_y = 3.5, size = 4
  ) +
  ggplot2::annotate(
    "text", x = 9.15, y = 27.5, label = "25% target",
    color = "#9A3F32", hjust = 1, size = 4
  ) +
  ggplot2::scale_x_continuous(breaks = 1:9, limits = c(0.7, 9.3)) +
  ggplot2::scale_y_continuous(
    breaks = seq(0, max_y, by = 20),
    expand = ggplot2::expansion(mult = c(0, 0.04))
  ) +
  ggplot2::coord_cartesian(ylim = c(0, max_y), clip = "off") +
  ggplot2::labs(
    title = "Composite PPNR from the top VAR for each component",
    subtitle = subtitle,
    x = "Forecast horizon (quarters ahead)",
    y = "Mean absolute percentage error (%)",
    caption = caption
  ) +
  ggplot2::theme_minimal(base_size = 14) +
  ggplot2::theme(
    plot.title = ggplot2::element_text(face = "bold", size = 19),
    plot.subtitle = ggplot2::element_text(color = "#444444"),
    plot.caption = ggplot2::element_text(hjust = 0, color = "#555555", size = 9),
    panel.grid.minor = ggplot2::element_blank(),
    plot.margin = ggplot2::margin(12, 18, 12, 12)
  )

# Display the figure in RStudio when this script is sourced interactively.
print(figure)

ggplot2::ggsave(
  file.path(output_dir, "ppnr_mape_by_horizon.png"),
  plot = figure,
  width = 12,
  height = 8,
  dpi = 300,
  bg = "white"
)

cat(sprintf(
  "Composite PPNR training MAPE: %.3f%% (%d/%d forecasts below 25%%).\n",
  overall_mape, under_25_count, nrow(combined)
))
cat(sprintf("Saved figure and forecast tables to: %s\n", output_dir))
