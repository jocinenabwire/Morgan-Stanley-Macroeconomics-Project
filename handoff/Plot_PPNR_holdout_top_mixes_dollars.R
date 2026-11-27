# Plot actual test-period PPNR against the three best OLS/VAR mixtures,
# the VAR-only model, and the best all-OLS path on a readable dollar scale.
# The mixed models are ranked on the same holdout shown here, so those lines
# are exploratory rather than independent final validation.

suppressPackageStartupMessages(library(ggplot2))

output_dir <- file.path(
  "results", "ppnr_holdout_ols_hybrid_20261120"
)
forecast_file <- file.path(
  output_dir, "all_ols_var_ppnr_mix_forecasts_by_quarter.csv"
)
mix_summary_file <- file.path(
  output_dir, "all_ols_var_ppnr_component_mixes.csv"
)

if (!file.exists(forecast_file) || !file.exists(mix_summary_file)) {
  stop("Run Forecast_PPNR_holdout_OLS_and_mixes.R first.")
}

forecasts <- read.csv(forecast_file, check.names = FALSE)
mix_summary <- read.csv(mix_summary_file, check.names = FALSE)

model_ids <- c(
  "Conditional_Champion__AR1__OLS_VAR_OLS_OLS",
  "OriginOnly__AR1__OLS_VAR_OLS_OLS",
  "Conditional_Champion__AR1__OLS_VAR_VAR_VAR",
  "Conditional_Champion__AR1__VAR_VAR_VAR_VAR",
  "Conditional_Champion__AR1__OLS_OLS_OLS_OLS"
)

labels <- c(
  "Mix 1: II OLS champion; IE VAR; NIR OLS; NIE OLS (7.2% test MAPE)",
  "Mix 2: II OLS origin-only; IE VAR; NIR OLS; NIE OLS (11.5% test MAPE)",
  "Mix 3: II OLS champion; IE VAR; NIR VAR; NIE VAR (12.3% test MAPE)",
  "VAR only: II, IE, NIR, NIE all VAR (40.8% test MAPE)",
  "OLS only: II, IE, NIR, NIE all OLS; AR(1) inputs (47.8% test MAPE)"
)
names(labels) <- model_ids

actual <- unique(forecasts[, c("Quarter", "Actual_PPNR_Billions")])
actual$Series <- "Actual PPNR"
actual$Forecast_Billions <- actual$Actual_PPNR_Billions
actual$Model_ID <- "Actual"

plot_forecasts <- forecasts[forecasts$Model_ID %in% model_ids, , drop = FALSE]
if (!setequal(unique(plot_forecasts$Model_ID), model_ids)) {
  stop("One or more requested forecast series are missing.")
}
plot_forecasts$Series <- unname(labels[plot_forecasts$Model_ID])
plot_forecasts$Forecast_Billions <- plot_forecasts$Forecast_PPNR_Billions
plot_forecasts <- plot_forecasts[
  , c("Quarter", "Series", "Forecast_Billions", "Model_ID")
]
plot_data <- rbind(
  actual[, c("Quarter", "Series", "Forecast_Billions", "Model_ID")],
  plot_forecasts
)

quarter_order <- unique(actual$Quarter)
plot_data$Quarter <- factor(plot_data$Quarter, levels = quarter_order)
plot_data$Series <- factor(
  plot_data$Series,
  levels = c("Actual PPNR", unname(labels))
)

line_colors <- c(
  "Actual PPNR" = "#202124",
  "Mix 1: II OLS champion; IE VAR; NIR OLS; NIE OLS (7.2% test MAPE)" = "#7B2CBF",
  "Mix 2: II OLS origin-only; IE VAR; NIR OLS; NIE OLS (11.5% test MAPE)" = "#008C72",
  "Mix 3: II OLS champion; IE VAR; NIR VAR; NIE VAR (12.3% test MAPE)" = "#D55E00",
  "VAR only: II, IE, NIR, NIE all VAR (40.8% test MAPE)" = "#0072B2",
  "OLS only: II, IE, NIR, NIE all OLS; AR(1) inputs (47.8% test MAPE)" = "#CC6677"
)

plot <- ggplot(
  plot_data,
  aes(x = Quarter, y = Forecast_Billions, color = Series,
      group = Series)
) +
  geom_line(aes(linewidth = Series == "Actual PPNR",
                linetype = Series == "Actual PPNR")) +
  geom_point(aes(shape = Series == "Actual PPNR"), size = 2.7) +
  scale_color_manual(values = line_colors, drop = FALSE) +
  scale_linewidth_manual(values = c(`FALSE` = 0.9, `TRUE` = 1.35), guide = "none") +
  scale_linetype_manual(values = c(`FALSE` = "solid", `TRUE` = "solid"), guide = "none") +
  scale_shape_manual(values = c(`FALSE` = 16, `TRUE` = 18), guide = "none") +
  scale_y_continuous(
    breaks = seq(2, 8, by = 1),
    labels = function(x) paste0("$", x, "bn")
  ) +
  coord_cartesian(ylim = c(2, 8.5), expand = FALSE) +
  labs(
    title = "Morgan Stanley PPNR: actual versus OLS, VAR, and mixed forecasts",
    subtitle = paste(
      "Nine-quarter holdout: 2024 Q3–2026 Q3 | Forecast origin: 2024 Q2",
      "| OLS macro/balance inputs projected from training data using AR(1)"
    ),
    x = NULL,
    y = "PPNR (USD billions)",
    color = NULL,
    caption = paste(
      "Mixes are ranked on this same holdout and are exploratory, not independent validation.",
      "The all-OLS last-value-input path is omitted because it falls below the $2bn display range."
    )
  ) +
  theme_minimal(base_size = 12) +
  theme(
    plot.title = element_text(face = "bold", size = 17),
    plot.subtitle = element_text(color = "#444444"),
    plot.caption = element_text(hjust = 0, color = "#555555", size = 9),
    axis.text.x = element_text(angle = 35, hjust = 1),
    panel.grid.minor = element_blank(),
    legend.position = "bottom",
    legend.text = element_text(size = 9),
    legend.key.width = grid::unit(1.4, "cm"),
    legend.box = "vertical"
  ) +
  guides(color = guide_legend(ncol = 2, byrow = TRUE))

output_file <- file.path(
  output_dir, "ppnr_test_top_three_mixes_ols_var_dollars.png"
)
ggsave(output_file, plot, width = 15, height = 9, dpi = 300, bg = "white")

cat("Saved chart:", normalizePath(output_file), "\n")
cat("Displayed PPNR range: $2.0bn to $8.5bn.\n")
