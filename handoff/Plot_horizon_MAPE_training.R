# Compare selected OLS and VAR models by forecast horizon.
#
# Plotting-only: reads saved training-only rolling backtest outputs; it does
# not refit models and does not load the holdout. Each point is the mean
# absolute percentage error across 20 rolling origins for one horizon.

if (!dir.exists("results")) {
  stop("Open the project folder as the working directory.", call. = FALSE)
}
if (!requireNamespace("ggplot2", quietly = TRUE)) {
  stop("The ggplot2 package is required.", call. = FALSE)
}

input_files <- c(
  ols = file.path("results", "ols_ppnr_training_20261120",
                  "ols_ppnr_component_forecasts_training_only.csv"),
  ols_models = file.path("results", "ols_ppnr_training_20261120",
                         "selected_component_models.csv"),
  ii_neighborhood = file.path("results", "ii_legacy_neighborhood_training_20261120",
                              "ii_expanded_candidate_neighborhood_1000_results.csv"),
  var = file.path("results", "var_window_sensitivity_training_20261116",
                  "ppnr_component_composite_backtest_forecasts.csv"),
  var_models = file.path("results", "var_window_sensitivity_training_20261116",
                         "selected_pair_models_by_window.csv")
)
missing_files <- input_files[!file.exists(input_files)]
if (length(missing_files)) {
  stop("Missing saved input(s): ", paste(missing_files, collapse = ", "),
       call. = FALSE)
}

output_dir <- file.path("results", "horizon_mape_ols_var_training_20261120")
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

# Convert labels like 2017 Q2 into consecutive quarter indexes (2009 Q1 = 1).
quarter_index <- function(x) {
  x <- trimws(gsub("\u00a0", " ", as.character(x), fixed = TRUE))
  parts <- regmatches(x, regexec("^(\\d{4})\\s+Q([1-4])$", x))
  if (any(lengths(parts) != 3L)) {
    stop("Could not parse one or more quarter labels.", call. = FALSE)
  }
  year <- as.integer(vapply(parts, `[[`, character(1), 2L))
  quarter <- as.integer(vapply(parts, `[[`, character(1), 3L))
  (year - 2009L) * 4L + quarter
}

# Load only the previously saved training-period model results.
ols <- read.csv(input_files[["ols"]], check.names = FALSE,
                stringsAsFactors = FALSE)
ols_models <- read.csv(input_files[["ols_models"]], check.names = FALSE,
                       stringsAsFactors = FALSE)
ii_candidates <- read.csv(input_files[["ii_neighborhood"]], check.names = FALSE,
                          stringsAsFactors = FALSE)
var <- read.csv(input_files[["var"]], check.names = FALSE,
                stringsAsFactors = FALSE)
var_models <- read.csv(input_files[["var_models"]], check.names = FALSE,
                       stringsAsFactors = FALSE)

ols <- ols[ols$Scenario == "Component MAPE champions", , drop = FALSE]
var <- var[var$Window == 32L, , drop = FALSE]
if (nrow(ols) != 180L || length(unique(ols$Origin)) != 20L ||
    !setequal(unique(ols$Horizon), 1:9)) {
  stop("Expected 20 OLS rolling origins with nine horizons.", call. = FALSE)
}
if (nrow(var) != 180L || length(unique(var$Origin_Index)) != 20L ||
    !setequal(unique(var$Horizon), 1:9)) {
  stop("Expected 20 W32 VAR rolling origins with nine horizons.", call. = FALSE)
}
ols$Origin_Index <- quarter_index(ols$Origin)
if (!identical(sort(unique(ols$Origin_Index)),
               sort(unique(var$Origin_Index)))) {
  stop("OLS and VAR origins do not match.", call. = FALSE)
}
training_end <- quarter_index("2024 Q2")
if (max(quarter_index(ols$Quarter)) > training_end ||
    max(quarter_index(var$Quarter)) > training_end) {
  stop("A forecast extends beyond the 2024 Q2 training cutoff.", call. = FALSE)
}

components <- list(
  II = list(label = "Interest income (II)",
            ols_f = "Forecast_II_Billions", actual = "Actual_II_Billions",
            var_f = "Forecast_II", var_actual = "Actual_II"),
  IE = list(label = "Interest expense (IE)",
            ols_f = "Forecast_IE_Billions", actual = "Actual_IE_Billions",
            var_f = "Forecast_IE", var_actual = "Actual_IE"),
  NII = list(label = "Non-interest income (NII / NIR)",
             ols_f = "Forecast_NIR_Billions", actual = "Actual_NIR_Billions",
             var_f = "Forecast_NIR", var_actual = "Actual_NIR"),
  NIE = list(label = "Non-interest expense (NIE)",
             ols_f = "Forecast_NIE_Billions", actual = "Actual_NIE_Billions",
             var_f = "Forecast_NIE", var_actual = "Actual_NIE")
)

get_ols_model <- function(component, variant) {
  row <- ols_models[ols_models$Component == component &
                      ols_models$Variant == variant, , drop = FALSE]
  if (nrow(row) != 1L) {
    stop("Could not uniquely identify OLS model ", component, "/", variant,
         call. = FALSE)
  }
  row
}

# Use the lowest-MAPE candidate from the latest 1,000-model II neighborhood.
ii_candidates <- ii_candidates[is.finite(ii_candidates$Average_MAPE_All), ,
                               drop = FALSE]
ii_best <- ii_candidates[which.min(ii_candidates$Average_MAPE_All), ,
                          drop = FALSE]
ii_horizon_cols <- paste0("MAPE_H", 1:9)
if (!all(ii_horizon_cols %in% names(ii_best))) {
  stop("The selected II model has no saved horizon-MAPE profile.", call. = FALSE)
}
ii_horizon_mape <- as.numeric(ii_best[1L, ii_horizon_cols])
if (any(!is.finite(ii_horizon_mape)) ||
    abs(mean(ii_horizon_mape) - ii_best$Average_MAPE_All) > 1e-6) {
  stop("The selected II horizon scores do not reconcile to its overall MAPE.",
       call. = FALSE)
}

profile_rows <- list()
manifest_rows <- list()
for (component in names(components)) {
  spec <- components[[component]]

  if (component == "II") {
    ols_mape <- ii_horizon_mape
    ols_counts <- rep(20L, 9L)
    ols_model_id <- ii_best$Candidate_ID
    ols_predictors <- ii_best$Variables
    ols_vif <- ii_best$Max_VIF
    ols_basis <- "Lowest MAPE in the 1,000-model legacy neighborhood"
  } else {
    model_key <- if (component == "NII") "NIR" else component
    variant <- switch(component, IE = "IE_champion",
                      NII = "NIR_MAPE_champion", NIE = "NIE_MAPE_champion")
    model <- get_ols_model(model_key, variant)
    ape <- abs(ols[[spec$ols_f]] - ols[[spec$actual]]) /
      abs(ols[[spec$actual]]) * 100
    ols_mape <- vapply(1:9, function(h) {
      mean(ape[ols$Horizon == h], na.rm = TRUE)
    }, numeric(1))
    ols_counts <- vapply(1:9, function(h) {
      sum(ols$Horizon == h & is.finite(ape))
    }, integer(1))
    ols_model_id <- model$Model_ID
    ols_predictors <- model$Predictors
    ols_vif <- model$Max_Rolling_VIF
    ols_basis <- "Previously selected component MAPE champion"
  }

  var_ape <- abs(var[[spec$var_f]] - var[[spec$var_actual]]) /
    abs(var[[spec$var_actual]]) * 100
  var_mape <- vapply(1:9, function(h) {
    mean(var_ape[var$Horizon == h], na.rm = TRUE)
  }, numeric(1))
  var_counts <- vapply(1:9, function(h) {
    sum(var$Horizon == h & is.finite(var_ape))
  }, integer(1))
  if (any(ols_counts != 20L) || any(var_counts != 20L) ||
      any(!is.finite(ols_mape)) || any(!is.finite(var_mape))) {
    stop("Every horizon must have 20 finite errors for ", component,
         call. = FALSE)
  }

  profile_rows[[length(profile_rows) + 1L]] <- data.frame(
    Component = component, Component_Label = spec$label,
    Method = "OLS (conditional)", Horizon = 1:9,
    MAPE_pct = ols_mape, Origin_Count = ols_counts,
    stringsAsFactors = FALSE
  )
  profile_rows[[length(profile_rows) + 1L]] <- data.frame(
    Component = component, Component_Label = spec$label,
    Method = "VAR (recursive)", Horizon = 1:9,
    MAPE_pct = var_mape, Origin_Count = var_counts,
    stringsAsFactors = FALSE
  )

  pair <- if (component %in% c("II", "IE")) "Interest" else "Noninterest"
  selected_var <- var_models[var_models$Window == 32L &
                                var_models$Pair == pair, , drop = FALSE]
  if (nrow(selected_var) != 1L) {
    stop("Could not uniquely identify selected W32 VAR pair: ", pair,
         call. = FALSE)
  }
  manifest_rows[[length(manifest_rows) + 1L]] <- data.frame(
    Component = component, Method = "OLS", Model_ID = ols_model_id,
    Predictors = ols_predictors, Overall_MAPE_pct = mean(ols_mape),
    Max_Rolling_VIF = ols_vif, Pair_Joint_MASE = NA_real_,
    Selection_Basis = ols_basis, stringsAsFactors = FALSE
  )
  manifest_rows[[length(manifest_rows) + 1L]] <- data.frame(
    Component = component, Method = "VAR", Model_ID = selected_var$Model_ID,
    Predictors = NA_character_, Overall_MAPE_pct = mean(var_mape),
    Max_Rolling_VIF = NA_real_,
    Pair_Joint_MASE = selected_var$Pair_Joint_MASE,
    Selection_Basis = selected_var$Selection_Rule,
    stringsAsFactors = FALSE
  )
}

horizon_profile <- do.call(rbind, profile_rows)
model_manifest <- do.call(rbind, manifest_rows)
write.csv(horizon_profile, file.path(output_dir, "horizon_mape_profiles.csv"),
          row.names = FALSE)
write.csv(model_manifest, file.path(output_dir, "selected_model_manifest.csv"),
          row.names = FALSE)

caption <- paste0(
  "Training only: W32, 20 common origins (2017 Q2 to 2022 Q1), nine quarters.\n",
  "OLS uses realized future predictors; VAR is recursive, so the lines are not a fair same-information-set contest.\n",
  "VAR pairs were selected by joint MASE among stable feasible models. Dashed line: 25%."
)
colors <- c("OLS (conditional)" = "#2864A8", "VAR (recursive)" = "#D27A27")
plots <- list()
for (component in names(components)) {
  spec <- components[[component]]
  plot_data <- horizon_profile[horizon_profile$Component == component, ,
                               drop = FALSE]
  subtitle <- "Horizon-specific MAPE averaged across 20 rolling origins"
  title <- spec$label
  if (component == "II") {
    title <- paste0(title, " - lowest-MAPE OLS candidate")
    subtitle <- paste0(subtitle, "; OLS max rolling VIF = ",
                       round(ii_best$Max_VIF, 1))
  }
  plots[[component]] <- ggplot2::ggplot(
    plot_data,
    ggplot2::aes(x = Horizon, y = MAPE_pct, color = Method, group = Method)
  ) +
    ggplot2::geom_hline(yintercept = 25, color = "#9B4A36",
                        linewidth = 0.7, linetype = "dashed") +
    ggplot2::geom_line(linewidth = 1.05) +
    ggplot2::geom_point(size = 2.4) +
    ggplot2::scale_color_manual(values = colors, name = NULL) +
    ggplot2::scale_x_continuous(breaks = 1:9, limits = c(1, 9)) +
    ggplot2::labs(
      title = title, subtitle = subtitle,
      x = "Forecast horizon (quarters ahead)",
      y = "Mean absolute percentage error (%)", caption = caption
    ) +
    ggplot2::theme_minimal(base_size = 12) +
    ggplot2::theme(
      plot.title = ggplot2::element_text(face = "bold", size = 15),
      plot.subtitle = ggplot2::element_text(color = "#444444"),
      plot.caption = ggplot2::element_text(hjust = 0, size = 8.5,
                                           color = "#555555"),
      legend.position = "top",
      panel.grid.minor = ggplot2::element_blank()
    )

  ggplot2::ggsave(file.path(output_dir, paste0("horizon_mape_", component,
                                               ".png")),
                  plot = plots[[component]], width = 9, height = 6,
                  dpi = 300, bg = "white")
  ggplot2::ggsave(file.path(output_dir, paste0("horizon_mape_", component,
                                               ".pdf")),
                  plot = plots[[component]], width = 9, height = 6,
                  device = "pdf", bg = "white")
  print(plots[[component]])
}

# Save a compact 2-by-2 overview in addition to the requested four charts.
overview <- file.path(output_dir, "horizon_mape_all_components.png")
overview_plots <- lapply(plots, function(p) {
  p + ggplot2::theme(
    plot.title = ggplot2::element_text(face = "bold", size = 11),
    plot.subtitle = ggplot2::element_text(size = 8),
    plot.caption = ggplot2::element_text(size = 6, lineheight = 0.95),
    axis.title = ggplot2::element_text(size = 8),
    axis.text = ggplot2::element_text(size = 7),
    legend.text = ggplot2::element_text(size = 8)
  )
})
grDevices::png(overview, width = 3600, height = 2400, res = 300, bg = "white")
grid::grid.newpage()
grid::pushViewport(grid::viewport(layout = grid::grid.layout(2, 2)))
for (i in seq_along(overview_plots)) {
  grid::pushViewport(grid::viewport(layout.pos.row = ((i - 1L) %/% 2L) + 1L,
                                   layout.pos.col = ((i - 1L) %% 2L) + 1L))
  grid::grid.draw(ggplot2::ggplotGrob(overview_plots[[i]]))
  grid::popViewport()
}
grid::popViewport()
grDevices::dev.off()
message("Saved four charts, a 2-by-2 overview, MAPE profiles and model manifest in ",
        normalizePath(output_dir))
