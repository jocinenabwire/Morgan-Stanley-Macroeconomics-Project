# Plot one nine-quarter holdout's component and total PPNR errors.
# This script reads the already saved recursive VAR forecast and test outcomes;
# it does not refit or select a model using holdout performance.

if (!requireNamespace("ggplot2", quietly = TRUE)) {
  stop("The ggplot2 package is required.", call. = FALSE)
}

input_file <- file.path(
  "results", "ppnr_holdout_var_composite_20261120",
  "ppnr_9q_holdout_component_and_total_forecasts.csv"
)
if (!file.exists(input_file)) {
  stop("Run Forecast_PPNR_holdout_VAR.R first.", call. = FALSE)
}

output_dir <- dirname(input_file)
forecast_data <- read.csv(input_file, check.names = FALSE,
                          stringsAsFactors = FALSE)
expected_quarters <- c(
  "2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4",
  "2026 Q1", "2026 Q2", "2026 Q3"
)
if (nrow(forecast_data) != 9L ||
    !identical(forecast_data$Quarter, expected_quarters)) {
  stop("Expected exactly the 2024 Q3–2026 Q3 holdout forecasts.",
       call. = FALSE)
}

components <- list(
  II = list(label = "Interest income (II)",
            actual = "Actual_II_Billions",
            forecast = "Forecast_II_Billions"),
  IE = list(label = "Interest expense (IE)",
            actual = "Actual_IE_Billions",
            forecast = "Forecast_IE_Billions"),
  NII = list(label = "Non-interest income (NII / NIR)",
             actual = "Actual_NIR_Billions",
             forecast = "Forecast_NIR_Billions"),
  NIE = list(label = "Non-interest expense (NIE)",
             actual = "Actual_NIE_Billions",
             forecast = "Forecast_NIE_Billions")
)
series <- c(
  components,
  list(PPNR = list(label = "Total PPNR",
                   actual = "Actual_PPNR_Billions",
                   forecast = "Forecast_PPNR_Billions"))
)

error_rows <- list()
plots <- list()
for (series_name in names(series)) {
  spec <- series[[series_name]]
  actual <- as.numeric(forecast_data[[spec$actual]])
  forecast <- as.numeric(forecast_data[[spec$forecast]])
  if (any(!is.finite(actual)) || any(!is.finite(forecast)) ||
      any(actual == 0)) {
    stop("Invalid actual or forecast values for ", series_name, ".",
         call. = FALSE)
  }

  plot_data <- data.frame(
    Quarter = forecast_data$Quarter,
    Horizon = seq_len(nrow(forecast_data)),
    Actual = actual,
    Forecast = forecast,
    Absolute_Percent_Error = abs(forecast - actual) / abs(actual) * 100,
    stringsAsFactors = FALSE
  )
  component_mape <- mean(plot_data$Absolute_Percent_Error)
  plot_data$Method <- "VAR (recursive)"

  error_rows[[series_name]] <- data.frame(
    Series = series_name,
    Quarter = plot_data$Quarter,
    Horizon = plot_data$Horizon,
    Actual_Billions = plot_data$Actual,
    Forecast_Billions = plot_data$Forecast,
    Absolute_Percent_Error = plot_data$Absolute_Percent_Error,
    Holdout_MAPE_pct = component_mape,
    stringsAsFactors = FALSE
  )

  plots[[series_name]] <- ggplot2::ggplot(
    plot_data,
    ggplot2::aes(x = Horizon, y = Absolute_Percent_Error,
                 color = Method, group = Method)
  ) +
    ggplot2::geom_hline(yintercept = 25, color = "#9B4A36",
                        linewidth = 0.7, linetype = "dashed") +
    ggplot2::geom_line(linewidth = 1.05) +
    ggplot2::geom_point(size = 2.4) +
    ggplot2::scale_color_manual(
      values = c("VAR (recursive)" = "#D27A27"), name = NULL
    ) +
    ggplot2::scale_x_continuous(breaks = 1:9, limits = c(1, 9)) +
    ggplot2::labs(
      title = spec$label,
      subtitle = paste0("Nine-quarter holdout MAPE: ",
                        round(component_mape, 1), "%"),
      x = "Forecast horizon (quarters ahead)",
      y = "Absolute percentage error (%)"
    ) +
    ggplot2::theme_minimal(base_size = 12) +
    ggplot2::theme(
      plot.title = ggplot2::element_text(face = "bold", size = 15),
      plot.subtitle = ggplot2::element_text(color = "#444444"),
      plot.caption = ggplot2::element_blank(),
      legend.position = "top",
      panel.grid.minor = ggplot2::element_blank()
    )
}

series_errors <- do.call(rbind, error_rows)
write.csv(
  series_errors,
  file.path(output_dir, "ppnr_9q_holdout_component_and_total_errors.csv"),
  row.names = FALSE
)

# Save one image with the four components and complete PPNR total.
overview_plots <- lapply(plots, function(plot) {
  plot + ggplot2::theme(
    plot.title = ggplot2::element_text(face = "bold", size = 11),
    plot.subtitle = ggplot2::element_text(size = 8),
    axis.title = ggplot2::element_text(size = 8),
    axis.text = ggplot2::element_text(size = 7),
    legend.text = ggplot2::element_text(size = 8)
  )
})
image_file <- file.path(output_dir, "ppnr_9q_holdout_components_and_total.png")
grDevices::png(image_file, width = 3600, height = 3000, res = 300,
               bg = "white")
grid::grid.newpage()
grid::pushViewport(grid::viewport(layout = grid::grid.layout(
  5, 2,
  heights = grid::unit.c(grid::unit(0.48, "in"), grid::unit(1, "null"),
                         grid::unit(1, "null"), grid::unit(1.2, "null"),
                         grid::unit(0.45, "in"))
)))
grid::pushViewport(grid::viewport(layout.pos.row = 1, layout.pos.col = 1:2))
grid::grid.text(
  "Morgan Stanley: component and total PPNR holdout errors",
  x = 0.01, y = 0.55, just = c("left", "center"),
  gp = grid::gpar(fontsize = 20, fontface = "bold")
)
grid::popViewport()
for (i in seq_len(4L)) {
  grid::pushViewport(grid::viewport(
    layout.pos.row = ((i - 1L) %/% 2L) + 2L,
    layout.pos.col = ((i - 1L) %% 2L) + 1L
  ))
  grid::grid.draw(ggplot2::ggplotGrob(overview_plots[[i]]))
  grid::popViewport()
}
grid::pushViewport(grid::viewport(layout.pos.row = 4, layout.pos.col = 1:2))
grid::grid.draw(ggplot2::ggplotGrob(overview_plots[["PPNR"]]))
grid::popViewport()
grid::pushViewport(grid::viewport(layout.pos.row = 5, layout.pos.col = 1:2))
grid::grid.text(
  paste0(
    "Single holdout origin: 2024 Q2; test period: 2024 Q3–2026 Q3. Orange line: training-selected W32 recursive VAR; dashed line: 25% reference.\n",
    "The 25% project target applies to total PPNR, not each component. OLS is omitted because a full-horizon ex-ante forecast requires future predictor forecasts not available here."
  ),
  x = 0.01, y = 0.78, just = c("left", "center"),
  gp = grid::gpar(fontsize = 9, col = "#555555")
)
grid::popViewport()
grid::popViewport()
grDevices::dev.off()

message("Saved the five-panel holdout figure to ", normalizePath(image_file))
